## Amendment, 2026-12-21: a choice counts as its best option

A card that prints a CHOICE keeps each option's FULL number, and each option's links are
MARKED as alternatives: the modes of a modal spell or ability, and a planeswalker's plus and
zero loyalty abilities, of which it uses one a turn. Nothing is divided among the options,
and no family adds them. This REPLACES the amendment "a walker's turns are shared"
(`2026-12-20-a-walkers-turns-are-shared.md`, the owner's decision 113): the walkers' figures
are what they were on main `148b8ddf3`, to the bit. What a whole card is worth over its
options is said by no number yet: the owner's decision 125 asks for the best option THAT
WORKS at each point, turn by turn, and that total is its own later piece (section "What the
total will need"); this slice gives it the facts. Slice best-option; scored: the removal,
mana, token and card-draw numbers the tuner reads move back on the walkers with two or more
plus or zero abilities.

### The owner's decisions it builds

122 (2026-12-21: each option of a modal spell or ability, and each plus and zero loyalty
ability, keeps its full number and is marked as an alternative; removal counts keep a modal
removal spell; it replaces decision 113 and withdraws the coordinator's G410, an even split of
a cast among its modes, never merged). 125 (the same day: the card's total is the best option
that works then, averaged over the turns the card would be used: later, not here). 25 (a
figure's status is its worst input's): no share, so no status is worsened. The "best of one
ability's links" rule of 2026-11-30 inside ONE family (`impact.sum_by_ability`) stays.

WHY: the player picks the option that suits the moment, so a card is worth at least its best
single option. An even split is below that floor (Heartless Act's removal would have halved;
71 cards, 48 of them played, would have left the Commander removal row), and the sum of every
option is above what one cast can do.

### The fact (`choices.Option`)

`links/choices.py`. `Option(choice, option, chosen, printed)`: which choice (`<face>|modes`,
`<face>|loyalty`, `<face>|<unit>`), which of its options, how many of them one use takes, how
many are printed. `choices.option_of(tree, unit, mode=, node=)` reads it from the tree;
`choices.card_options(card)` lists every option a card prints, those no family reads among
them. Every link class but the locks' (statics alone) and the waits' (the trigger that holds
the choice, no option of it) carries it as `option`, `None` for a part
that happens whatever is chosen: a static or triggered ability of the card, a cost, a spell's
instruction outside its modes.

- A MODAL SPELL: its modes, one spell unit each (`choices.spell_modes`, moved from `draws`).
- A MODAL ACTIVATED OR TRIGGERED ABILITY: the mode an instruction sits in, off the shared owner
  walk (`reads.owner_index`'s `mode_parents`).
- A WALKER: the plus and zero abilities of a face are the options of one choice, one a turn;
  each MINUS ability, used once a game as before, is a choice of its own with one option, so it
  is no alternative of the plus ones. A face reached by transforming is read alike.
- HOW MANY one use takes (`core.modal_choices`; `ConceptTree.card_modal_choices` for a spell)
  is what it takes for its own cost alone. phase writes `max_choices` as the count that needs
  nothing more and holds the raised one in a `ConditionalMaxChoices` constraint (its
  `otherwise_max_choices` equals it), so a kicker's and a condition's wider choice (24 played
  spells, 0.243% of nonland play weight: Inscription of Ruin, Akroma's Will) reads the unraised
  count. Spree, escalate and entwine ask a cost for a further mode: the fewest. A mode that may
  repeat counts as one of them; the removal links read it as often as a cast may choose it
  (`card_mode_times`), every other family once: 13 played cards, 0.125% of nonland play weight
  (Mystic Confluence's draw once of three, its bounce three times), a lower end. All of these are LOWER ENDS. A choice another player makes: 0. A mode chosen at random
  is chance, no choice: no option (its links read each mode at its share, as before).

### The figures by option (`value_readout.option_readouts`)

`option_readouts(card, board, deck=None)`: one `OptionReadout` for what happens whatever is
chosen (`option` `None`; the card's body and flash ambush in it), then one for each option of
each choice, each holding every family's own figures for that option ALONE. Nothing in it is
added, ranked or divided. A card with no choice has one group: its own figures.

How: `card_reads.part_of(card, option)` is the card read for one part of its text; every read
that gives a card's links (`card_reads.card_read`, `bodies.card_made_body_links`) gives that
part's, off the same links built once for the whole card, so each family's number reads the
part by its own rules and every link reads what it reads on the whole card. Two readings differ
on purpose, and only here: a modal SWEEP takes no share of casts (`impact.as_chosen`; the whole
card reads `Board.modal_sweep_share`, the measured share of casts that take that mode), and a
modal PUMP takes no share of its modes (the quick pass's 1 / n, `trick_impact._alone`). An
option of which the whole card's number leaves the link unsized stays unsized
(`ability_boost_impact`'s words are the whole card's).

`uses` beside the figures: when each sized link of the option is used, `(own turn, uses,
takes)`, by the family's own read (`families.Family.turns`): removal, card draw, mana, life,
taps and mill. `takes` is the removal number's reading of one use on that turn
(`impact.per_use`): for one target, the chance that a creature it can take is there. No other
family hands its uses over (the section "What the total will need").

### The rules

| CR | what `rules-lookup` returned | read here as |
|---|---|---|
| 700.2 | "A spell or ability is modal if it has two or more options in a bulleted list preceded by instructions for a player to choose a number of those options ... Each of those options is a mode." | the modes are the options |
| 700.2a | "The controller of a modal spell or activated ability chooses the mode(s) as part of casting that spell or activating that ability. If one of the modes would be illegal (due to an inability to choose legal targets, for example), that mode can't be chosen." | a use takes the modes it chose, no others; an option with no target is none |
| 700.2b | "The controller of a modal triggered ability chooses the mode(s) as part of putting that ability on the stack." | a trigger's modes alike |
| 700.2d | "If a player is allowed to choose more than one mode ... that player normally can't choose the same mode more than once ... If a particular mode is chosen multiple times, the spell is treated as if that mode appeared that many times in sequence." | "choose two" takes two different options; a mode that may repeat counts as one of them: the removal links read it as often as a cast may choose it (`card_mode_times`), every other family once, a lower end |
| 700.2e | "Some spells and abilities specify that a player other than their controller chooses a mode for it." | its controller takes 0 of them |
| 606.3 | "... only if no player has previously activated a loyalty ability of that permanent that turn." | a walker's abilities are alternatives turn by turn |
| 606.4 | "The cost to activate a loyalty ability of a permanent is to put on or remove from that permanent a certain number of loyalty counters ..." | plus, zero and minus from the typed cost |
| 702.33d | "If a spell's controller declares the intention to pay any of that spell's kicker costs, that spell has been 'kicked.'" | a kicker's wider choice is a cost no number reads |
| 702.42a | "Entwine [cost] means 'You may choose all modes of this spell instead of just the number specified. If you do, you pay an additional [cost].'" | the number specified |
| 702.120a | "Escalate [cost] means 'For each mode you choose beyond the first as you cast this spell, you pay an additional [cost].'" | the first mode alone |
| 702.172a | "Spree means 'Choose one or more modes. As an additional cost to cast this spell, pay the costs associated with those modes.'" | one mode |

That a minus ability is used once a game and takes no turn from the plus ones is the owner's
decision (2026-11-29; 122), not a rule.

### Built from the shared reads, extended, never cloned

`reads.owner_index` (the modes' clause), `supplies.loyalty_cost`, `card_reads.card_read` (one
filter for every family's links), `noncreature_impact._uses`, `life_impact.uses`,
`draw_impact.uses`, `mana_impact.uses` (each already the read its number adds up). The walker
slice's field `loyalty_sharers`, its argument of `impact.use_turns` / `times`,
`families.shares_turns` and the readout's `shared` are gone.

### The census

The quick comparison against baseline `7b5d9816c`, its lines as printed:

```
NUMBERS: 35447 cards, 850728 cells; cards moved per value: bodies 20, events 5, gained 27, mana 12, theirs 5, yours 9
LINK FACTS: cards differing 27247; body 2856, boost 10917, death 6254, draw 8008, labels (link facts under a label only) 1258, leave 9888, mana 3445, protection 2366; loose or errored: 0
NEED-READ NUMBERS: not in head (quick): not compared (no difference)
FAMILY VALUES: cards differing 60; arrivals 1 cards, 3 cells (moved 1); boosts 4 cards, 24 cells (changed status 4, moved 4); card draw 27 cards, 81 cells (moved 27); effect events 9 cards, 27 cells (moved 9); graveyard 2 cards, 6 cells (changed status 2, moved 2); life 8 cards, 27 cells (gained a figure 1, lost a figure 1, moved 8); mana 13 cards, 67 cells (changed status 13, moved 13); mill 2 cards, 9 cells (changed status 1, moved 2); removal 13 cards, 41 cells (changed status 13, changed word 1, moved 11); tokens 21 cards, 60 cells (changed status 21, moved 20); cards whose readout raised: base 4, head 4 (every family's figures, the five families the lines above count among them: printed, not counted again; the tuner never reads the readout)
LANES: 35447 cards; changed 0 []; cards with an ERR value in base 0, in head 0
NEED PAGES (Commander board): 503 needs; needs on one side only 0; pages changed in order 312; per-card values changed 316; commanders' need lists differ False
NEED PAGES (Historic Brawl board): 342 needs; needs on one side only 0; pages changed in order 187; per-card values changed 189; commanders' need lists differ False
```

The removal and wipe rows: no card differs on limited, Brawl or Commander. Every card whose
value moved has a loyalty ability.

`slice-kit census 38d93efcb <the build> --played`: 46 cards, every one on the planner's
list of walkers. By family and board:

```
cells compared 105913, differ 303
family         board      cells  differ  cards  med_rel  max_rel  gained  lost  status_chg  word_chg
boosts         brawl      4895   4       2      1        1        0       0     2           0
boosts         commander  4895   4       2      1        1        0       0     2           0
boosts         limited    4895   4       2      1        1        0       0     2           0
card draw      brawl      3599   20      20     1        1        0       0     0           0
card draw      commander  3600   20      20     1        1        0       0     0           0
card draw      limited    3600   20      20     1        1        0       0     0           0
effect events  brawl      596    6       6      1        2        0       0     0           0
effect events  commander  596    6       6      1        2        0       0     0           0
effect events  limited    596    6       6      1        2        0       0     0           0
graveyard      brawl      283    1       1      1        1        0       0     1           0
graveyard      commander  283    1       1      1        1        0       0     1           0
graveyard      limited    283    1       1      0.9983   0.998    0       0     1           0
life           brawl      2257   8       7      1        1        0       0     0           0
life           commander  2258   9       8      1        1        0       0     0           0
life           limited    2258   10      8      1        1        1       1     0           0
mana           brawl      2911   22      12     1        1        0       0     19          0
mana           commander  2913   22      12     1        1        0       0     19          0
mana           limited    2912   22      12     1        1        0       0     18          0
mill           brawl      335    2       1      1        1        0       0     0           0
mill           commander  335    2       1      1        1        0       0     0           0
mill           limited    335    2       1      1        1        0       0     0           0
removal        brawl      7476   21      10     0.2522   1        0       0     20          0
removal        commander  7476   21      10     0        1        0       0     20          2
removal        limited    8045   21      10     0        1        0       0     20          0
tokens         brawl      1408   16      16     1        1        0       0     16          0
tokens         commander  1408   16      16     1        1        0       0     16          0
tokens         limited    1408   16      16     1        1        0       0     16          0
```

`slice-kit census 148b8ddf3 <the build> --played` (against the figures before decision 113):
only `cost changes` moves, parts gained and words changed by decision 114's slice.

```
cells compared 105912, differ 978
family        board      cells  differ  cards  med_rel  max_rel  gained  lost  status_chg  word_chg
cost changes  brawl      675    326     163    0        0        163     0     0           326
cost changes  commander  675    326     163    0        0        163     0     0           326
cost changes  limited    675    326     163    0        0        163     0     0           326
```

Planned on main `38d93efcb` (`impact/best-option/`): 707 played cards print a choice; 52 have a
walker's face with two or more plus or zero abilities. 46 played cards move a figure or a
status, every one a walker, each back to its figure at `148b8ddf3` to the bit, status included
(card draw 20 cards, tokens 16, mana 12, removal 10, life 8, effect events 6, boosts 2, mill 1,
graveyard 1). No modal card's figure for the whole card moves. By option, a link
reads what it reads on the whole card (6,046 links over limited and Brawl,
`impact/best-option/link_check.txt`), save the modal sweeps (30 on limited) and pumps (23) read
at each use as above, and four links at 0 both ways whose word alone changes.

### The hand examples

By option, limited / Brawl (`impact/best-option/hand.txt`; the code gives each to the fourth
figure). T(mv): a walker's turns out; C(mv): a spell's casts a seen copy; D: the delivered
share, 0.95.

- Chandra, Torch of Defiance (T(4) = 1.9544 / 1.3401). One a turn: the +1's 2 damage to each
  opponent, life theirs 2 T D = 3.7134 / 2.5463, OR, where the card is cast, its cards gained
  0.9284 / 0.6366; OR the
  +1's {R}{R}, mana made 2 T = 3.9088 / 2.6803. Beside them the -3, removal 0.6150 / 0.4917,
  and the -7, life aimed 3.2718 / 2.7515.
- Elspeth, Storm Slayer. One a turn: the +1's Soldier, tokens T(5) = 1.7960 / 1.1443; OR the
  0's counters, 9.9035 / 4.5719 points. Beside them the -3, removal 0.6106 / 0.4677.
- Liliana, Dreadhorde General (one plus). Tokens T(6) = 1.3830 / 0.9966; the -4, removal
  0.8878 / 0.7177; the -9, creatures 0.2625 / 0.1144; whatever is used, her trigger's cards
  0.6082 / 0.1913. Her removal figure for the whole card stays the -4's.
- Mardu Charm, one of three (C(3) = 0.7628 / 0.5950): removal 0.6810 / 0.5050; OR two Warriors,
  2 C = 1.5255 / 1.1899; OR cards lost 0.3595 / 0.3149.
- Prismari Command, two of four: 2 damage, removal 0.5180 / 0.4408 OR life aimed 2 C D =
  1.4492 / 1.1304; the loot, 0.3623 / 0.2826 cards; the Treasure, mana made C = 0.7628 / 0.5950;
  an artifact, 0.2350 / 0.1101.
- Heartless Act, one of two: removal 0.7220 / 0.5492 (casts 0.7891 / 0.6003 times 0.9150); OR
  up to three counters off a creature, which no family reads. Its removal figure is the first's.

### What the total will need

Decision 125's total, turn by turn, needs for each option of a choice: on which turns it would
be used, what one use on that turn does, and whether it can be used then. What each family's
number holds today (line numbers of this slice's tree), as facts and no design:

| family | what its number holds by turn | how it reads "usable then" | what it does not hold |
|---|---|---|---|
| removal (creatures) | the uses by own turn (`impact.uses_by_turn` :4255) and what one use takes on that turn (`impact.per_use` :2763), both handed over by `noncreature_impact.card_use_turns` :770 | an untimed use: the chance a creature it can take is there on that turn, from the measured spread of counts (`Board.none_named` :1962). A timed use (:4489: a spell, a minus): held for a target, ONE measured share a cast on every turn (`Board.timed_takes` :1981), the kill level in it. A sweep: the board of its cast turn (`_timed_sweep` :4437). A condition: one stated value (`_chance` :2652) | for a held use, the chance of a target on the very turn of the cast: the hold is inside the share, so a turn on which it would wait is not told from one on which it works. A use whose turn is unknown (`_turn_known` :4924) reads every turn pooled |
| removal (noncreature) | the uses by own turn, alike | the share of boards holding a permanent of its kind on that turn (`one_board` :542, `data/noncreature_supply.json`); held for a target on limited alone (`held_board` :826) | the same split; no held share on Brawl or Commander |
| card draw | the uses (`draw_impact.card_use_turns` :765) and the cards a use gives on a turn (`link_cards` :333) | always usable; the delivered share and the condition value, the same on every turn (`_delivered` :735) | a discard's empty hand (`cards_lost` :1114 reads the opponent's hand by turn) as a chance apart from its amount |
| mana | the uses (`mana_impact.card_use_turns` :1221) and a use's mana on a turn (`_each_use` :611) | the share of the mana that had a use, by turn and amount (`mana_use._Shares` :400, `data/mana_use_share.json`): the one number whose "usable then" is a worth and not a target | nothing by option: the share is of a turn's whole mana |
| tokens | the uses by turn, inside `impact._body_routes` :4698 | always usable; a condition's value | hands none of it over: it returns the tokens of a route |
| life | the uses (`life_impact.card_use_turns` :601) and the life a use moves on a turn (`link_life` :344) | always usable; `chance` :386, the same on every turn | whether a drain's or a gain's life matters then |
| counterspells | the casts of a curve by the opponent's and your own turns (`counter_impact.Curve` :294, lifted by `lifted_casts` :577) | in the curve: a cast had a spell to counter; the stop share a cast (`link_parts` :686) | uses it can hand over: the curve is the pool's or the cell's casts, not one card's turns |
| arrivals | the uses by turn (`arrivals_impact._plan` :720, `arrival_rows` :603) | the share of graveyards that hold a card it can take on that turn (`_read` :529, its `held`; `data/graveyard_supply.json`) | hands none of it over: the cap runs across the card's links |
| graveyard | the uses by turn (`graveyard_impact.link_moved` :241) | the cards there that turn, as an amount | a chance apart from the amount |
| boosts, lasting | a stock from the turn it lands (`boost_impact.stock_gain` :899), turns out (`_on_itself` :1009) | a creature to carry it is assumed | a chance that one is there |
| boosts, one turn | nothing: measured events a seen copy (`trick_impact._read` :450) or a round out (`ability_boost_impact.link_ability_boost` :680) | inside the measured figure: the casts players made | any turn at all |
| protection | saves: measured events a cast (`save_impact.per_seen` :325), the board's casts by turn beside (`impact.cast_turns` :3247); a lasting keyword: the body's turns out | inside the measured figure | the chance that a removal or a combat to answer comes on a turn |
| taps | the uses (`tap_impact._profile` :193, handed over) | an untimed tap: the chance a creature is there that turn (`_tapped` :286); a timed one: the removal number's held share | the chance handed over beside the uses |
| mill, effect events | the uses (`mill_impact._profile` :138, handed over; `effect_events_impact._used` :136, summed) | always usable; the condition value | the worth of an event, on any turn |
| cost changes | the uses or turns out (`cost_impact` :321, :554) | the spells it cuts, cast that turn | hands none over |
| locks, bodies made | an Aura's cast held for a target (`lock_impact.link_locked` :171); a stock (`made_body_impact.link_value` :161) | one event a cast; always | the turn |
| a second cast | every number again on its own board (`families._second_cast_read`) | as each number does | that the option of the second cast may differ from the first's |

Held by no family: the chance that TWO options are both unusable on the same turn (each number
reads its own chance, so nothing says whether one option works when another does not); the
turn a minus ability takes from the plus ones (it is read once beside every turn of theirs);
the loyalty a use gains or spends (`DeathLink.loyalty`, `loyalty_wait` say only when a minus
can first be paid); which turn of a modal trigger's or a repeated activation's uses follows
which. Figures of different options are added in TWO places in the repo, neither changed here. In
the tuner, `need_reads.death_impact` (`_analysis/need_reads.py:239`) orders a death need's page
by the deaths a card causes plus the bodies it makes: 23 played cards (0.15% of nonland play
weight: Aether Channeler, Umbral Juke, Will of the Mardu; recounted by the review,
`impact/best-option/review/census27b.py`) have the two on different options of one choice. In the readout's plan column, `plan_value._worths` (:279) adds every sized link of a
wait's own ability, by family and part: 22 played payoffs have a modal ability, one (Salacinder
and Soot, Rascals) two options in the same family and part. Every other read of a number in the
tuner takes one family's (`impact.impact`, `bodies`, best within an ability), the readout keeps
every figure apart, and the value tests' score, outside the repo, adds a card's figures.

### Left out

The total itself (its own piece). A choice inside one instruction ("X or Y", phase's
`ChooseOneOf`: 50 played cards, 0.48%), a word chosen as a permanent enters, two faces of one
card, two abilities that share the card's tap (CR 107.5): alternatives too, unmarked. A face
whose modes are not one spell unit each (Bind to Secrecy, Blood on the Snow, Lonely End): no
mark. Four cards whose link comes from a recovered or handed-out instruction the walk cannot
place in its mode (By Elspeth's Command, Chaos Balor, Callous Bloodmage, Judith, Carnage
Connoisseur): read as happening whatever is chosen.

### BEFORE ANYTHING READS THIS NUMBER

1. The figures by option are ALTERNATIVES: adding them for a card, or a card's figures across
   families for a card with a choice, counts what one use cannot do. Inside one option too: a
   creature or a player for "any target", an "if you don't", "yours, if aimed at your own",
   "alternative to its creature" are not added either.
2. `chosen` is a LOWER END for a kicker's, a condition's, a spree's, an escalate's, an entwine
   card and a mode that may repeat. A repeating mode's own figure stands on two different
   counts: the removal links read it as often as a cast may choose it, every other family once
   (13 played cards), so two options of one such card do not compare.
3. A family's whole-card figure takes the best link of one ability, a drawback included: Black
   Market Connections' life is its first mode's -2.01 where all three modes may happen
   (-12.07 by option). The options say it; the figure is unchanged.
4. A modal sweep and a modal pump read a share of casts for the whole card and none by option.
5. A walker's plus ability is read on every turn it is out, the turn a minus is used among
   them, and each minus beside it once. The total takes that turn's plus back (decision 126).
6. The boost family reads a walker's ability as an activated one (no loyalty cost on its
   links): its minus abilities are read every turn, as before.
7. `None` on seven played cards is a MODE's, not what happens whatever is chosen: Judith,
   Carnage Connoisseur (life theirs 1.3867 / 0.9722, her second mode's Imp), Callous Bloodmage
   (life 0.7954 / 0.6212, its first mode's Pest), Blood on the Snow (both of its sweeps, still
   at the 0.747 share), Bind to Secrecy and Lonely End; unsized on Chaos Balor and By
   Elspeth's Command. A total reads these first.

## Merged (2026-12-21)

- The merge gate on `4bc0fb1a2` (on main `38d93efcb`) passed: VERDICT: TUNER-READ VALUES MOVED (scoring run needed): bodies on 20 cards; events on 5 cards; theirs on 5 cards; yours on 9 cards; need pages (Commander board): 312 in order, 316 in values, 0 needs on one side only; need pages (Historic Brawl board): 187 in order, 189 in values, 0 needs on one side only.
  - NUMBERS: 35447 cards, 850728 cells; cards moved per value: bodies 20, events 5, gained 27, mana 12, theirs 5, yours 9
  - CARD BASICS: type line, mana value and formats differ on 0 cards []
  - LINK FACTS: cards differing 27247; body 2856, boost 10917, death 6254, draw 8008, labels (link facts under a label only) 1258, leave 9888, mana 3445, protection 2366; loose or errored: 0
  - LINK VALUES: cards differing 56; body 21, draw 30, mana 13, removal 10; loose or errored: 0 (the pieces of the numbers above: printed, not counted again)
  - FAMILY VALUES: cards differing 60; arrivals 1 cards, 3 cells (moved 1); boosts 4 cards, 24 cells (changed status 4, moved 4); card draw 27 cards, 81 cells (moved 27); effect events 9 cards, 27 cells (moved 9); graveyard 2 cards, 6 cells (changed status 2, moved 2); life 8 cards, 27 cells (gained a figure 1, lost a figure 1, moved 8); mana 13 cards, 67 cells (changed status 13, moved 13); mill 2 cards, 9 cells (changed status 1, moved 2); removal 13 cards, 41 cells (changed status 13, changed word 1, moved 11); tokens 21 cards, 60 cells (changed status 21, moved 20); cards whose readout raised: base 4, head 4 (every family's figures, the five families the lines above count among them: printed, not counted again; the tuner never reads the readout)
  - LANES: 35447 cards; changed 0 []; cards with an ERR value in base 0, in head 0
  - NEED PAGES (Commander board): 503 needs; needs on one side only 0; pages changed in order 312; per-card values changed 316; commanders' need lists differ False
  - NEED PAGES (Historic Brawl board): 342 needs; needs on one side only 0; pages changed in order 187; per-card values changed 189; commanders' need lists differ False
  - source stamp: equal (123a20c607f4)
- CI's checks (run the way CI sees the machine): 9 suites done, 23276 tests passed (19798, 10, 23, 6, 13, 210, 3023, 181, 12); none failed.
- Coverage (`proof-kit coverage --summary --against` the baseline):
  - nonland, cards (11,142): covered 58.0% (6,461), the land drop 0.3% (33), partly 36.1% (4,020), unread 5.6% (628), other 0.0% (0)
  - nonland, play-weighted: covered 63.5%, the land drop 1.8%, partly 30.1%, unread 4.6%, other 0.0%
  - lands, cards (726): covered 1.4% (10), the land drop 69.3% (503), partly 26.0% (189), unread 3.3% (24), other 0.0% (0)
  - lands, play-weighted: covered 1.3%, the land drop 85.2%, partly 11.4%, unread 2.1%, other 0.0%
  - nonland: 0 cards changed class (0.00% of play weight); covered +0 (0.00%), -0 (0.00%)
  - lands: 0 cards changed class (0.00% of play weight); covered +0 (0.00%), -0 (0.00%)
- The slice is SCORED: its scoring run (`precon-score`) is reported beside this section.
- Independent review (Opus): every one of the 717 played cards that print a choice counted from its oracle text, no wrong count; three cards by hand; MERGE AFTER FIXES, seven text fixes (the coordinator's round, the review's words). Scored N221 against N220: the three swaps the walkers' shares had caused are undone, every deck of the four sets back to N219's swaps, nothing else changed.
