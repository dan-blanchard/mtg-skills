## Amendment, 2026-12-18: The digital draws (slice P0)

The card-draw number reads Arena's digital-only seek, conjure and draft from a spellbook into
YOUR OWN hand as cards gained, one card a card, STATED, as a draw is. phase already types the
three (`Seek`, `Conjure`, `DraftFromSpellbook`); until now the draws family listed them as gaps
(`UNREAD_DRAW_EFFECTS`). A heist stays out. Read by nothing the tuner uses (no lane, row, preset
or need page reads the card links or `cards_gained`); not scored.

### The owner's decisions it builds

Decision 70 (2026-12-18): a card put into your own hand by conjure, draft or seek is one card
gained, stated, as a draw does; heist stays out. Decision 25 (a number's status is its worst
input at least 1% of its value: the stated reading carries the whole of every such link). The
card family's rulings of 2026-12-01 (1: cards gained, net of what the same use takes from the
hand; 2: yours only; 3: a filtered card at the stated quarter) and of 2026-12-02 (one delivered
share; one condition value).

### The facts (`DrawLink`)

No new field. A seek, conjure or draft whose `destination` is `Hand` is a `to_hand` link
(`draws.DIGITAL_TO_HAND`): `verb` phase's tag; `rule` `CR 121.5 + DD3.1` (seek), `DD2.1`
(conjure), `DD5.1 + DD6.1` (draft); `from_zone` `Library` (a seek takes the card from the seeking
player's own library), `Created` (a conjure: a new value of the field, the card made by the
instruction) or `Outside` (a draft: a spellbook's cards exist outside the game); `amount` a
seek's own count, a conjure's entries added (`draws._conjured`), a draft's one; `whose` the
instruction's player (`draws._whose`): "the exiled card's owner seeks" (Cackling Observer,
Darkstar Banisher) is `theirs`, not counted. Every other fact is the existing path's: the
delivery and its use facts, a discard before or after it in the same ability
(`draws._gain_facts`: a rummage, a loot), a card put back (Seek New Knowledge), a cost, a
condition, an "instead" or "otherwise" arm.

No link where the card goes elsewhere: a conjure into a library (Oracle of the Alpha, Mine
Security), a graveyard (Bend Mortal Limits) or onto the battlefield (Rusko, Clockmaker); a draft
onto the battlefield (Garruk, Wrath of the Wilds); and none where a later put of the same body
moves the cards it set aside (`draws._search_puts`, its targets `_ASIDE_TARGETS` or
`LastCreated`) elsewhere than a hand: "seek a land card and put it onto the battlefield tapped"
(an arrival: the enters and mana families' gap), "draft a card ..., then exile it. Until end of
turn, you may play that card" (a play the play route does not follow yet).

### The unit and the formula

Cards gained, per seen copy over a game, the number's own machinery unchanged: one use's cards
(the amount, less what the same use takes from the hand, a filtered card at the quarter) x the
one delivered share (0.95) x the uses over a game by delivery (a cast, an enters trigger, an
activated ability's use-rate table, a trigger the board has no rate for once) x the condition
value where a condition gates it. The one new input is the reading itself: `draw_impact.
DIGITAL_CARD` ("a digital card gained"), noted on every such link, `stated` on every board
(`draw_impact._ELSEWHERE`), so each link's status is stated whatever its delivered share's.

### Rules (as `rules-lookup --rules-file comprehensive-rules-20260619.txt` returns them)

| rule | text |
|---|---|
| CR 121.1 | "A player draws a card by putting the top card of their library into their hand." |
| CR 121.5 | "If an effect moves cards from a player's library to that player's hand without using the word "draw," the player has not drawn those cards." |
| DD2.1 | "Conjure is a keyword action that creates one or more actual cards that were not in the player's deck or sideboard. A conjured object is a real card for all rules purposes — not a token and not a copy of a spell." |
| DD2.2 | "A conjured card may be created into any zone the effect specifies (hand, library, graveyard, or directly onto the battlefield) and behaves like any other card thereafter." |
| DD3.1 | "Seek is a keyword action: the game automatically chooses, at random, a card matching the specified criteria from the seeking player's library and puts it into that player's hand." |
| DD3.2 | "Seek is a digital twist on a tutor, but it is RANDOM and NOT a player choice — ... the library is NOT shuffled afterward." |
| DD5.1 | "A spellbook is a curated list of up to fifteen flavor-resonant cards that exist outside the game and are associated with a specific card. Spellbook cards are accessed by the conjure or draft keyword actions." |
| DD6.1 | "As a designed-for-digital keyword action, draft presents the player with three cards chosen at random from an associated spellbook; the player selects one. (Contrast conjure, which may take one chosen card from the entire spellbook.) Drafting from a spellbook can occur as part of a spell or an activated or triggered ability." |

The DD rules are the rules file's digital supplement; the Comprehensive Rules have none for these
actions. None is a draw (CR 121.1); each puts a card into its player's hand, the number's unit.

### Built from the shared reads, extended, never cloned

`draws._search_puts` (a search's puts, read as they are), `_ASIDE_TARGETS`, `_whose`
(`reads.instruction_player`), `_base`, `_gain_facts`, `count_amount`, `reads.list_field`. No
change to `_card_ir/`, no new clause read (`test_links_read_the_tree_guard.py` unchanged).

### The registry and the coverage words

No change to `links/families.py`: the draws declaration reads `card_draw_links` and
`counted_links`, so a unit with a sized seek, conjure or draft link is covered (A) and stops
printing `effect:Seek`, `effect:Conjure` or `effect:DraftFromSpellbook`. A unit whose card goes
elsewhere keeps phase's name (`effect:Conjure` for a conjure into a library: no family reads
it); another player's seek prints `Z ... not counted`.

### The census (played pool, base `63b741903`)

| where the card goes (phase's typed node) | cards | nonland weight | read |
|---|---|---|---|
| your hand, kept | 109 | 1.024% | IN: one card gained a card |
| your hand, then a later put moves it (battlefield, graveyard, exile) | 20 | 0.264% | out (the arrival or play) |
| another player's hand | 2 | 0.010% | out (not yours) |
| your library | 13 | 0.136% | out (no card gained now) |
| the battlefield | 35 | 0.371% | out (the enters family's gap) |
| your graveyard | 9 | 0.031% | out |
| exile | 1 | 0.001% | out |
| a heist only | 7 | 0.203% | out (decision 70) |

The census from the units (`impact/digital-draws/plan/predict.txt`, `cover_cmp.py`): on each
board 106 played cards' card-draw figure moves (1.019% of nonland weight), 101 from 0, five
changed (Cathartic Operation 1.2814 -> 2.5628, Nantuko Slicer 0.7491 -> 1.2735, Pirate's Landing
0.2225 -> 0.7418, Pool Resources 0.4348 -> 1.4492, Excogitator Sphinx 0.5231 -> 0.5154), none
lost. The kit's census over the whole played pool (`impact/digital-draws/census.txt`, before the fix
round) read 115 cards differing on each board, 108 gained, 0 lost, 2 word-only; AFTER the fix
round (`impact/digital-draws/fix-round/census-main.txt`) it reads 115 cards differing on each
board, 107 gained (Chaos Balor's seek is no longer counted), 0 lost, 3 word-only (Chaos Balor
joins Cackling Observer and Darkstar Banisher), and against the pre-fix head 14 cards moved on
each board (the seven double-team cards, Sapphire Collector, five temporary cards, Chaos Balor;
`census-prefix.txt`, every other family unchanged). The 106 nonland cards above
plus 7 LANDS the plan's prediction did not count (Echoing Cavern, Gate of the Black Dragon, Gate
to Manorborn, Gate to Seatower, Gate to Tumbledown, Gate to the Citadel: each 0 -> 0.6544 on
limited, a seek on entering; Phyrexian Scrapyard 0 -> 0.218), and, before the fix round, the 2 word-only cells were
Cackling Observer and Darkstar Banisher (a new `not counted` row, no value). Three kept cards' figures do not move, each for its own reason (checked with `slice-kit card`): Emerald Collector (its conjure is a
unit of its own, `|2`, a trigger on "you draw your third card" with no measured rate, held at no more than the card's other
ability, the combat-damage draw, 0.58), Scalesoul Gnome (its conjure on a play from exile has no
measured rate; the discover, 0.483, is the larger) and Slayer's Bounty (its draft on a sacrifice
has no measured rate; the activated draw, 0.788, is the larger); every new sized
link reads `stated`. Coverage, from the merge gate's dump
(`coverage-f0c622390.txt`, against main's baseline after the flash ambush): nonland covered
43.7% of cards (4,867), 49.6% of play weight (49.3% before); 55 nonland cards changed class
(0.45%): 32 partly -> covered (0.22%), 10 unread -> covered (0.13%), 13 unread -> partly
(0.10%), none lost; one land (Echoing Cavern) partly -> covered. Over every card, played or
not, the gate reads 180 cards differing in card draw alone (168 gained a figure).

### Hand examples (limited; `impact/digital-draws/plan/hand.py`, equal to the code to 1e-15)

| card | reading | cards |
|---|---|---|
| Brave Meadowguard | conjure 1 as it enters: 1 x 0.95 x cast(2, creature) | 0.8277 |
| Ominous Traveler | draft 1 as it enters | 0.8277 |
| Adherent's Heirloom | seek 1 as it enters: 1 x 0.95 x cast(3, other) | 0.7654 |
| Surge of Acclaim | the better of two one-seek modes | 0.7431 |
| Bounty of the Deep | two seeks in either arm of an if / otherwise | 1.4492 |
| Chomping Mastasaur | discard 1 then seek 1, once: 0.25 x 0.95 x cast(6, creature) | 0.1410 |
| Tome of the Infinite | a draft a use at the use-rate table | 0.8156 |
| Cackling Observer, Mine Security, Infestation, Wildgrove Summoner, Grenzo, Crooked Jailer | another player's; a library; the battlefield; a later put; a heist | 0 |

### The odd offers as decided

(The coordinator's decisions before the build; the code builds the recommended (a) of each.)

1. Several digital instructions followed by a put of "one of them" (Song of Seasons): each
   instruction a later put of its body follows reads as moved: 0 cards, 1 by the text (the
   conservative reading).
2. A later put under a condition (Traverse Valley: "If this spell was kicked, put that card onto
   the battlefield tapped"): read as always: 0.
3. A drafted or sought card exiled, then playable (Arms Scavenger, Kayla's Kindling, Tibalt,
   Wicked Tormentor, Ghitu Embercoiler, Kardum, Patron of Flames, Signature Spells): no card
   gained here; the play is the play route's, unread.
4. A conjure's `from_zone`: the new value `Created`.
5. Kami of Bamboo Groves' channel cost: read by the existing path (a hand card taken); the
   correction is the backlog's.

### Left out

A heist (decision 70); a conjure or draft elsewhere than a hand; the parked conjures and drafts
(slice PC1 types them into phase's forms, which this read takes as written); the perpetual
riders (decisions 71 and 72); a play of a drafted or sought card from exile.

### BEFORE ANYTHING READS THIS NUMBER

1. Every seek, conjure and draft into your hand is ONE CARD, whatever the card: a conjured
   Forest, a duplicate of an opponent's creature and a random spellbook card count alike (the
   unit is cards; stated, decision 70).
2. A seek finds a card matching its criteria at random (DD3.1); one that finds none still reads
   one card.
3. Several digital instructions followed by a put of "one of them" read every instruction it
   follows as moved (Song of Seasons: 0 for 1); a later put under a condition reads as always
   (Traverse Valley: 0).
4. Kami of Bamboo Groves (0.159% of weight, the heaviest card read): phase types its channel
   cost "Discard Kami of Bamboo Groves" as a discard of one card with no filter, so the number
   reads 2 conjured less 1 taken plus a filtered quarter (1.25 a use) where the card gives 2 (the
   backlog). The card is read KNOWN LOW, about 0.64 on limited where
   about 1.03 is right: a parser misread of its channel cost, its own correction slice.
5. Excogitator Sphinx reads lower (0.5154 from 0.5231): a trigger with no measured rate is held at
   no more than the face's main effect (`impact.sum_by_ability`), now its seek ability; its Clue
   trigger no longer adds to it.
6. Bind to Secrecy's conjure mode and its conditional draft are separate units under one
   `spell` key: the shared summing rule reads the better of them, not both (an under-read of
   the rule's, the backlog).
7. Chaos Balor's "Target player discards all the cards in their hand, then seeks that many
   nonland cards": phase types the seek's count as a fixed one and the discarding player as a
   chosen one, so the parse does not carry "that many". AS BUILT: UNSIZED (a seek that follows a
   discard of a whole hand in its own body and outcome is `whose` `either`, out of the gaining
   label, with the word `draws.SEEKS_AS_MANY`): no card gained for you is read; the card's own
   unit stays covered by the removal and life numbers' other modes, as on main (fix round, F4).
8. A trigger that says "This ability triggers only once" (phase's `OncePerGame` constraint:
   Sapphire Collector 1.331 -> 0.7954 on limited) and double team (DD10.1: the duplicate is
   conjured once, "then both ... perpetually lose double team"; the correction row now writes the
   same `OncePerGame` constraint on the trigger it builds) are read ONCE, digital gains only
   (`reads.triggers_only_once`, read by `draws._digital_link`). A PRINTED draw under the same
   words, and another family's trigger, still read repeating (the backlog). Ruby, Jet and Pearl
   Collector do not move; Emerald Collector's conjure is its own unit and does not move (0.58).
   Sapphire Collector stays KNOWN HIGH: phase's tree drops "your second noncreature spell in a
   turn" (the trigger watches any spell you cast), and the once reading fires on the arrival turn.
   Seven double-team cards fall: Tiefling Outcasts and Echogoyfs 1.009 -> 0.6382, Terrors of the
   Track, Thoughtsteal Sprites, Dragonblood Twins and Amber-Plate Ainok 0.7737 -> 0.5625,
   Champions of Tyr 0.4681 -> 0.4342 (limited).
9. A card sought or conjured and discarded at the next end step ("Discard that card at the
   beginning of the next end step": a delayed `DiscardCard` of the parent's target) reads the
   family's own `discarded_later` fact, at the stated impulse share (a half): Arius, Flyby
   Trawler 0.7737 -> 0.3868, Sigardian Evangel, Killian, Spotlight Chaser and Mothlight
   Processionist 0.8277 -> 0.4139, Phyrexian Harvester 0.7491 -> 0.3746. Phyrexian Harvester's
   is "At the beginning of YOUR next end step, discard those cards" (typed
   `AtNextPhaseForPlayer`): dealt damage on an opponent's turn the cards are kept through your
   next turn, so the half is a floor there (no word built); and its "seek that many" is typed as
   one card: KNOWN LOW. Perilous Iteration
   ("Discard those cards at the beginning of your next turn's end step") is NOT fixed: phase
   parks that discard as an `Unimplemented` clause, so the tree has no delayed discard to read
   (1.49, KNOWN HIGH; the backlog); the share a "your next turn's end step" would read (a floor,
   the same half) has no typed case to carry its word yet.
10. The temporary card's impulse share is stated for a window of this turn; a discard at the end
    step of your next turn (a longer window) would read it as a floor. A card sought on an
    opponent's turn (Killian, Spotlight Chaser) is kept at instant speed only: the half is a
    ceiling there.
11. Settle the Wilds reads covered while its first seek, a basic land put onto the battlefield, is
    counted by no number: the unit is covered by its second seek (the backlog).
12. A drafted card exiled and playable this turn stays no card gained, known LOW against the
    temporary card's reading (item 9 reads a half of a card for the same kind of card).
13. The once reading of an attack trigger is the shared one-shot rule (`impact.use_turns` ->
    `once_after`): the first attack is taken as sure on the first turn the creature can attack,
    the attack share (`Board.attack_rate`) unread: an UPPER END (Tiefling Outcasts 0.638 where a
    first attack at 0.42 a turn reads 0.487; Champions of Tyr 0.434 against 0.287, limited;
    `verify-digital-draws/verify_hand.txt`). Three unplayed double-team cards read higher once
    than repeating on limited (Warriors of Tiamat 0.644 -> 0.693, Gnoll Hunting Party and Ranger
    Squadron 0.287 -> 0.296): KNOWN HIGH (the backlog: shared machinery, its own slice).
14. Hamza, Might of the Yathan ("seek a creature card and manifest it"): phase parks "manifest
    it", so the sought card reads kept (0.433 on limited) where it goes onto the battlefield (CR
    701.40a): KNOWN HIGH, a tree correction of its own (the backlog).

## Merged (2026-12-18)

- The merge gate on `f0c622390` (on main `05b9df617`) passed: VERDICT: nothing the tuner reads moved (no scoring run needed).
  - NUMBERS: 35447 cards, 850728 cells; cards moved per value: gained 177
  - CARD BASICS: type line, mana value and formats differ on 0 cards []
  - LINK FACTS: cards differing 186; draw 186; loose or errored: 0
  - LINK VALUES: cards differing 183; draw 183; loose or errored: 0 (the pieces of the numbers above: printed, not counted again)
  - FAMILY VALUES: cards differing 180; card draw 180 cards, 531 cells (changed word 3, gained a figure 168, moved 9); cards whose readout raised: base 0, head 0 (every family's figures, the five families the lines above count among them: printed, not counted again; the tuner never reads the readout)
  - LANES: 35447 cards; changed 0 []; cards with an ERR value in base 0, in head 0
  - NEED PAGES (Commander board): 503 needs; needs on one side only 0; pages changed in order 0; per-card values changed 0; commanders' need lists differ False
  - NEED PAGES (Historic Brawl board): 342 needs; needs on one side only 0; pages changed in order 0; per-card values changed 0; commanders' need lists differ False
  - source stamp: equal (90f397b40b7b)
- CI's checks (run the way CI sees the machine): 9 suites done, 22048 tests passed (18570, 10, 23, 6, 13, 210, 3023, 181, 12); none failed.
- Coverage (`proof-kit coverage --summary --against` the baseline):
  - nonland, cards (11,142): covered 43.7% (4,867), the land drop 0.3% (29), partly 47.2% (5,255), unread 8.9% (991), other 0.0% (0)
  - nonland, play-weighted: covered 49.6%, the land drop 1.7%, partly 40.2%, unread 8.4%, other 0.0%
  - lands, cards (726): covered 1.2% (9), the land drop 65.3% (474), partly 29.8% (216), unread 3.7% (27), other 0.0% (0)
  - lands, play-weighted: covered 0.9%, the land drop 83.0%, partly 13.9%, unread 2.1%, other 0.0%
  - nonland: 55 cards changed class (0.45% of play weight); covered +42 (0.35%), -0 (0.00%)
  - lands: 1 cards changed class (0.08% of play weight); covered +1 (0.08%), -0 (0.00%)
- Unscored: nothing the tuner reads moved, so no scoring run was needed.
- conjure, seek and draft into your hand read as one card gained each (decision 70), stated; a once-only trigger read once (the double team); a delayed discard of the instruction's own cards read; Heist and the perpetual changes out; the lanes not switched
