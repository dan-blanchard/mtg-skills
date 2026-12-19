## Amendment, 2026-12-19: the quick pass: the generic events family

The effects no family reads are counted as events, QUICK PASS (decision 82), only on units the
coverage classes put in E without this family, read from the registry at call time
(`families.effect_event_links`: `card_row` over the registry less this family, then
`ability_classes.classify`, class E). A later batch that links a unit takes it away by itself.
Work order `~/mtg/tuner-work/cause-graph/drafts/work-order-quick-pass-events.md`; plan files
`~/mtg/tuner-work/cause-graph/impact/quick-pass/events/`; ruling G312 (the six odd offers, each (a)).

### The owner's decisions it builds

82 (the generic events family; statics and replacements keep E with "a static no family reads"),
74, 75, 13, 14 (every board on its own timing), 84 (self-fuel and unlocks are no-value), 85, 88;
G263 (5) self-fuel no-value and (8) `life_impact.uses` (the taps and mill path); G265 (the status
quick pass); G291/G296 (`quick_pass.admits`); G306 (an untap of ANOTHER permanent is IN; the card's
own untap is slice A4b's).

### The facts (EffectEventLink)

`links/effect_events.py`, `card_effect_event_links` (`@card_read("effect_event_links")`). Fields:
`card`, `verb` (the effect's kind), `side` (yours, theirs, each, target player), `one_player`,
`count` (the typed fixed count, 1 where none), `how_many` (fixed or group), `conditional`,
`condition`, `condition_reads`, `unit`, `ability`, `back_face`, `delivery`, `repeatable`, `mana_in`,
`on_host`, `reach`; the use facts by name as `MillLink`. The table `data/effect_events.json` takes 48
kinds IN (four of them, `BlightEffect`, `EmpowerJace`, `GivePlayerCounter` and `MoveCounters`, read as one
event a resolution: their `count` is counters), one UNSIZED with a word (`Meld`) and 84 OUT, a why a row.

### The rules

| CR | what |
|---|---|
| 500.7 | extra turns |
| 500.8 | extra phases |
| 707.10 | a copy of a spell |
| 114.1 | emblems |
| 701.26b | untap |
| 701.34a | proliferate |
| 701.15a | goad |
| 701.38a | vote |
| 701.54a | the Ring tempts |
| 724.1 | another's next turn |
| 725.1 | ending the turn |
| 701.56a | time travel |
| 604.1 | statics |
| 702.56a | replicate: "if a replicate cost was paid", a copy for each time |
| 702.144a | demonstrate: the chosen opponent copies the spell |
| 702.151a | reconfigure: two activated abilities, attach and unattach |
| 701.42a, 713.1a, 713.1c | meld: the counterpart, the deck's other card; meld cards cannot be transformed or converted |
| 705.1 | flipping a coin |

Each was printed by `rules-lookup --rule` by the planner (`rules.txt` in the plan folder); the last five rows by the fix round, each in the repo's own rules file (`rules-lawyer/comprehensive-rules-20260619.txt`).

### Built from the shared reads, extended, never cloned

`reads` (`fixed_count`, `effect_target_count`, `effect_player_reach`, `effect_actor_scope`,
`triggering_player_side`), `boosts._condition` / `_condition_reads` / `_record_facts` /
`_with_use_facts`, `taps._stated_condition` / `_decided`. The number `events(card, board)` in
`links/effect_events_impact.py`: yours = sum over turns of q(t) x N x c; theirs adds x P (the
opponents on the board; 1 for one player). q(t) is `life_impact.uses`; N the typed count (a group
untap read as one, with its word); c `Board.conditional` on the link with its condition lifted
(`quick_pass.lifted`), only where `quick_pass.admits` takes it in. Each part is QUICK PASS; the
modules hold no number but 0 and 1.

### The registry and the coverage words

ONE `Family(EFFECT_EVENTS, ...)` row after mill; unit `EVENTS`; `card_row(..., *, families=None)`; the
class test's re-entry guard `_READING` (the protection number's "can't be countered" reads every
family, this one among them: offer 3 (a)). `ability_classes.STATIC_NO_FAMILY` ("E a static no family
reads") is the sub of a static or replacement E unit. Words (`effect_events_impact.WORDS`), 0 each:
a condition the quick pass does not read, an unread side, a counted number, X, another player decides,
an effect in an ability the card grants (`GRANTED`), a meld's other card (`COUNTERPART`: "needs the other
card of its meld pair: the deck's other card").

### The census (the gate confirms)

At the build head (`9eb1e2850`) the review reproduced the build's figures by its own script
(`review-quick-pass-events.md`: nonland +330 cards, +2.089 points; lands +19, +1.472; none lost). The fix
round (G322) took 20 nonland cards out of them, the review's findings: counted repeats, a unit read whole
through its nested instructions, a heist, a meld. RECOUNTED on the fix round's head by the reviewer's
`rows.py` and `analyse.py` (`impact/quick-pass/events/fix1/analyse.txt`): nonland covered 5,644 -> 5,954 cards,
+310 cards, +1.947 points (58.467% -> 60.414% of play weight), all on the quick-pass line; lands 494 -> 513,
+19 cards, +1.472 points; lost 0. Cards with a sized events part (limited): nonland 480, lands 24. Moved
besides: the card family `second cast` on 5 cards (decision 83) and `protection` on 1 (Emrakul, the Aeons
Torn: offer 3), both as at the build. `slice-kit census` of the fix head against the build head moves the
generic events family alone (118 cells on 85 cards a board). Not scored.

### Hand examples (limited / Brawl / Commander, events per seen copy)

| card, effect | hand |
|---|---|
| Part the Waterveil, extra turn | 0.657830 / 0.433305 / 0.566602 |
| Full Throttle, additional phase ("two") | 1.315660 / 0.866609 / 1.133205 |
| Full Throttle, untap (a group, read as one) | 0.657830 / 0.433305 / 0.566602 |
| Staff of Compleation, proliferate | 0.851573 / 0.725785 / 0.927963 |
| Formidable Speaker, untap | 0.504077 / 0.506219 / 0.480732 |
| Final Act, counters removed (theirs, every opponent) | 0.657830 / 0.433300 / 1.699810 |
| Fear of Missing Out, additional phase (delirium) | 0.570064 / 0.539115 / 0.476087 |

### Left out

Statics and replacements (decision 82: "a static no family reads"); a permanent's line phase types
as a spell's effect (CR 604.1; Frenzied Baloth, Questing Beast); an untap or tap of the card itself
(G306); a unit typing any OUT or unknown kind beside an IN one, anywhere under it (74 units on 72 played
cards; 75 on 73 counting nested instructions: Mana Crypt's upkeep flip; recounted on the fix round's head; offer 1 (a)); every OUT kind (harness, offer 2 (a); another
batch's kinds, offer 6 (a); the fix round's: `Heist`, a card conjured (G312.6), `Intensify` and a card's own
counters multiplied (decision 84), `Vote`, whose outcomes the shared effect walk cannot reach to read the
unit whole); `Meld`, unsized with its own word; reconfigure's unattach half; a restriction or a copy whose
player the tree does not name (side unread, with its word).

### The fix round (G322, 2026-12-19)

One, a repeat by X or a count (`repeat_for` on the ability wrapper, by `draws.repeated_amount`, the cards'
and life links' shared read; a coin flip's outcome for each heads) is unsized with the family's own
words; a fixed repeat multiplies the count (Contagion Engine's "proliferate twice", Mister Fantastic,
The Tenth Doctor: 2, 2, 3 events a use). Two, the whole-unit test reads the instructions nested under an IN
one (`reads.effect_child_items`, a coin flip's lost-flip outcome kept). Three, `Intensify` OUT; a multiply of
the card's own counters is no event. Four, an emblem of only "no maximum hand size" is decision 85's key
(`families.unit_row`'s `emblem`, `ability_classes`); `Meld` is unsized with `COUNTERPART` (CR 713.1a), never a
no-value key (CR 713.1c). Five, `Heist` OUT. Six, a player an effect names comes from the tree
(`reads.restriction_player_reach`, a copy's `copier`, a handed-out static's "that player"). Seven, a count of
counters is one event a resolution. Eight, reconfigure's unattach half (CR 702.151a) is the attach half's
pair (`families._reconfigure_unattach`). Not reached: Show of Confidence's "copy it for each other instant
and sorcery spell you've cast" is NOT typed by phase (no `repeat_for`, no count on its `CopySpell`): its copy
still reads one event, counted once, until a correction-layer row types the repeat (backlog).

### BEFORE ANYTHING READS THIS NUMBER

1. Events of 48 kinds are not comparable and are never added. An event count is not a worth: nothing here
   says what an event is worth.
2. "Yours" on an object effect (Hall Monitor's "can't block") means the controller's event, not a
   player it reaches (offer 5 (a)).
3. A group is read as one event.
4. A trigger on an event no board reads is counted once (a floor).
5. A spree or modal mode reads its ability's whole uses (offer 4 (a)): HIGH (as taps and mill read modes
   today).
6. A unit whose other effect is unread stays open, so a unit read here hides no instruction it resolves: the test
   reads the instructions nested under an IN effect too (a coin flip's outcomes; a vote's cannot be
   reached, so `Vote` is OUT). An ability it HANDS OUT (an emblem's, a boon's, a perpetual or granted
   ability or trigger) is counted as ONE event and its contents are not read: 57 played cards carry such a
   sized part (24 of them covered), part of the floor (item 8; G331). A card's other units are not promised.
7. Virulent Silencer's kind (combat damage to "a player") is left unread, not theirs.
8. COVERED on the meter for these cards means an event was counted, not that its value was read: the
   generic family is the floor (480 nonland cards and 24 lands carry a sized part, limited). THE FLOOR named
   (G322.10, decision 82): the heaviest cards an event count alone covers though their value is plainly
   another family's: Rogue's Passage (evasion: boosts), Nesting Grounds (counters: boosts), Teferi, Hero of
   Dominaria (an emblem that removes), Case of the Uneaten Feast (graveyard casts), Evolution Sage
   (proliferate), Vorinclex, Voice of Hunger (a land kept down: taps), Paradox Engine and Wilderness
   Reclamation (untaps that are mana): the review's ten without Heist's two. Each is taken over by its
   family's batch when that batch reads it.
9. Waterbend's exhaust ("Waterbend {20}", The Legend of Kuruk) is counted once, about 0.98 a seen copy: the
   shared machinery's unpriced convention reads it HIGH (taps does the same).
10. Nicol Bolas, Dragon-God's -8 condition (an opponent's board) is admitted; the card stays unread by its
    parked unit (G313.2's kind, batch Q3's fix).
11. A restriction or a copy whose player the tree does not name (damage prevention turned off, Mirrorwing
    Dragon's "that player copies", Stigma Lasher's "that player") is unsized, side unread, not yours.
12. An optional instruction ("you may") is read as taken: HIGH. Demonstrate's opponent copy follows yours
    (CR 702.144a: "If you copy the spell, choose an opponent. That player copies the spell"), so its
    theirs part is as high as your copy's.

## Merged (2026-12-19)

- The merge gate on `1930431b748f9aac67de77cd10eb9f796f5072c5` (on main `73892863d`) passed: VERDICT: nothing the tuner reads moved (no scoring run needed).
  - NUMBERS: 35447 cards, 850728 cells; cards moved per value: none
  - CARD BASICS: type line, mana value and formats differ on 0 cards []
  - LINK FACTS: cards differing 12065; boost 10806, protection 2366; loose or errored: 0
  - LINK VALUES: cards differing 0; none; loose or errored: 0 (the pieces of the numbers above: printed, not counted again)
  - FAMILY VALUES: cards differing 4583; arrivals 931 cards, 1935 cells (changed status 3, changed word 931, gained a figure 589, moved 2); bodies made (no token) 109 cards, 132 cells (changed word 65, gained a figure 44); boosts 2075 cards, 4685 cells (changed status 77, changed word 2057, gained a figure 1027, lost a figure 7, moved 85); counterspells 61 cards, 343 cells (changed word 61, gained a figure 54); effect events 1467 cards, 4461 cells (changed word 110, gained a figure 1370); protection 28 cards, 87 cells (changed status 1, changed word 14, gained a figure 15, lost a figure 3, moved 1); second cast 20 cards, 75 cells (changed word 18, gained a figure 20); cards whose readout raised: base 0, head 4 (every family's figures, the five families the lines above count among them: printed, not counted again; the tuner never reads the readout)
  - LANES: 35447 cards; changed 0 []; cards with an ERR value in base 0, in head 0
  - NEED PAGES (Commander board): 503 needs; needs on one side only 0; pages changed in order 0; per-card values changed 0; commanders' need lists differ False
  - NEED PAGES (Historic Brawl board): 342 needs; needs on one side only 0; pages changed in order 0; per-card values changed 0; commanders' need lists differ False
  - source stamp: equal (8857d25410ca)
- CI's checks (run the way CI sees the machine): 9 suites done, 22922 tests passed (19444, 10, 23, 6, 13, 210, 3023, 181, 12); none failed.
- Coverage (`proof-kit coverage --summary --against` the baseline):
  - nonland, cards (11,142): covered 57.0% (6,354), the land drop 0.3% (32), partly 36.7% (4,090), unread 6.0% (666), other 0.0% (0)
  - nonland, play-weighted: covered 62.3%, the land drop 1.8%, partly 30.8%, unread 5.2%, other 0.0%
  - lands, cards (726): covered 1.4% (10), the land drop 69.3% (503), partly 26.0% (189), unread 3.3% (24), other 0.0% (0)
  - lands, play-weighted: covered 1.3%, the land drop 85.2%, partly 11.4%, unread 2.1%, other 0.0%
  - nonland: 753 cards changed class (5.73% of play weight); covered +663 (5.12%), -1 (0.07%)
  - lands: 22 cards changed class (1.51% of play weight); covered +19 (1.47%), -0 (0.00%)
- Unscored: nothing the tuner reads moved, so no scoring run was needed.
- Merged as one of seven batches stacked on main 73892863d (arrivals, one-turn boosts, counters, bodies no number read, lasting boosts, cast locks, the generic events family; the stack's own review: drafts/review-stack2.md, G340); the gate's figures are the whole stack's, against the baseline e73334c6.
