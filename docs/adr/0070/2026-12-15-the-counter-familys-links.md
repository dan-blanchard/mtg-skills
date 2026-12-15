## Amendment, 2026-12-15: the counter family's links

The sixth family, built the way the life family's links were (the amendment "the life
family's links"): `links/countering.py` gives one `CounteringLink` per way a card's own
text counters a spell or ability, as facts and no verdict. It is a slice of the
plan-value direction (ADR-0073): the coverage census found counterspells the largest
effect with no family (155 played abilities in its uncovered `effect:Counter` group).
This slice is the FACTS; the number is the next slice. **No number, row, search, lane or
need page reads the links**: the views over them are read by nothing.

**The name.** The module and the link are named for the event, *countering* (the keyword
action of CR 701.6): `links/countering.py`, `CounteringLink`, `card_countering_links`,
`countering_links`. In this code base "counter" also names the markers of CR 122
(`PutCounter`, `counter_uses`, `counters_given`); no read of a marker is called
"countering", and no countering read is called "counters", so the two cannot be confused
by a name. (`counter_uses` on the link is the shared use fact of a marker supply, as on
every family's link.)

**The rules**, each looked up with `rules-lookup` (the 2026-06-19 Comprehensive Rules;
`--term counter` points at 701.6 and 122):

- CR 701.6a: "To counter a spell or ability means to cancel it, removing it from the
  stack. It doesn't resolve and none of its effects occur. A countered spell is put into
  its owner's graveyard." 701.6b: "The player who cast a countered spell or activated a
  countered ability doesn't get a 'refund' of any costs that were paid." Every link rests
  on 701.6a (`countering.RULE`).
- CR 113.9: "Activated and triggered abilities on the stack aren't spells, and therefore
  can't be countered by anything that counters only spells. Activated and triggered
  abilities on the stack can be countered by effects that specifically counter
  abilities. Static abilities don't use the stack and thus can't be countered at all."
  605.3b: "An activated mana ability doesn't go on the stack, so it can't be targeted,
  countered, or otherwise responded to." Hence `what`: spell, activated, triggered.
- CR 112.1: a spell "remains on the stack as a spell until it resolves …, is countered
  (see rule 701.6), or otherwise leaves the stack". An exile of a spell is no counter
  (Mindbreak Trap's "Exile any number of target spells": no link).
- CR 608.2b: "If all its targets, for every instance of the word 'target,' are now
  illegal, the spell or ability doesn't resolve. It's removed from the stack and, if it's
  a spell, put into its owner's graveyard." A spell that fizzles is not countered: no
  link reads it.
- "Can't be countered": CR 113.6g: "An object's ability that states it can't be countered
  or can't be copied functions on the stack."; 101.2: "When a rule or effect allows or
  directs something to happen, and another effect states that it can't happen, the
  'can't' effect takes precedence." It stops a counter and makes none: not this family
  (counted only, below).
- CR 118.12a: "Some spells, activated abilities, and triggered abilities read, '[Do
  something] unless [a player does something else].' This means the same thing as '[A
  player may do something else]. If [that player doesn't], [do something].'" (118.12: the
  action is "a cost, paid when the spell or ability resolves".) "Counter target spell
  unless its controller pays {3}" is that player's decision.
- Where a countered spell goes: 701.6a (its owner's graveyard), unless the text says
  "instead": 614.1a: "Effects that use the word 'instead' are replacement effects."
- CR 115.1 (targets are chosen as a spell or ability is put on the stack) for `targeted`.
- Ward, left (below): 702.21a: "Ward [cost] means 'Whenever this permanent becomes the
  target of a spell or ability an opponent controls, counter that spell or ability
  unless that player pays [cost].'"

**A link's facts** (the fields of `CounteringLink`): `verb` (phase's `Counter` or
`CounterAll`) and `reach` (`one`, `all`); `what` it can counter (`spell`, `activated`,
`triggered`, by the new shared read `reads.stack_object_kinds`: phase's `StackSpell`, a
card in the Stack zone (Disallow), `StackAbility` by its `kind`; `()` where the tree
names nothing on the stack); `types`, the card types the spell must have, any one of them
(`reads.filter_core_types`: Essence Scatter `Creature`, Swan Song three); `narrowed`,
what else it must be, in the removal links' own tokens through the same read
(`deaths._narrowing`, as `DeathLink.narrowed`: `Non:Creature`, `Cmc:GE:4`,
`HasColor:…`, `Targets`); `whose` (`theirs`, `any`, `yours`, `self`, by the new shared
`reads.stack_object_side`: a typed filter's controller or a `StackAbility`'s own
`controller`; for a watched spell, the player the trigger watches, the shared
`reads.triggering_actor_side` for the card's own trigger ("Whenever an opponent casts a
spell": theirs; "Whenever you cast a noncreature spell, counter that spell unless you
sacrifice a creature": yours) and a handed-out trigger's `valid_target`; a cast trigger
watching the card itself counters its own spell, `self`); `targeted` (the shared `reads.effect_targets`, of
the instruction that chose the object); `named_by` (`target`; `earlier`, an earlier
instruction chose it, a `ParentTarget`: Denied!, Bring the Ending's "Counter that spell
instead"; `trigger`, the spell the trigger watched (`SpellCast`'s `valid_card`) or the
spell or ability that targets (`BecomesTarget`'s `valid_source`, none naming any of the
three); `chosen`; `self`, the card's own spell; `all`; `unread`); the "unless" (the new
shared `reads.unless_pay_of`, an instruction's own wrapper or the ability's head:
`unless_cost`, the cost's tag, and `unless_mana`, its generic mana; `unless_payer`, the
terms record's decider of `how` `unless`: `target_controller` for "its controller",
`either_player` for a trigger's `TriggeringSpellController`); `destination` (the new
shared `reads.countered_spell_destination`: phase's `countered_spell_zone`, `hand`
(Remand), `library_top` (Memory Lapse), `library_bottom` (Spell Crumple), or `exile`
where a later instruction exiles the countered spell, the form `misparsed_shapes` writes
"exile it instead" in (Dissipate, Force of Negation, the read `diverts_from_graveyard`
already made); `graveyard` by the rule; `""` for a counter of abilities only: an ability
is no card); `source_rider` (phase's rider on the counter: Green Slime's `Destroy`);
`with_effects`, the other instructions of the same ability, NAMED and never re-read (a
draw or scry is the card family's link, a gain or loss the life family's, a token the
token count's: see the census); `delivery`, `repeatable` (as the life links:
`deaths.unit_delivery`, `reads.unit_repeats`, `terms.ends_its_card_at`,
`reads.once_with_its_removal`, a use that spends the card none: Glen Elendra Archmage),
the record facts from `links.terms` at the counter instruction (`conditional`,
`own_condition`, `cast_elsewhere`, `optional`, `opponent_decides`, the creatures and
supplies given up, `branch` by `legacy.branches`; no departure table), read on the
share of the countered object's controller (another player's unless the object is only
ever yours: `countering.counted_share`), the use facts of the link's own unit, `mana_in`,
`tap`, `spends_itself`, `from_hand`, `mode`, `ability`, `unit`, `back_face`, `cast` and
`unpriced`. A link with no terms record raises `LookupError`, as every family's does:
none on the whole bulk. The handed-out abilities (an Aura's grant, a static's, an
emblem's, a made token's) are walked by the life links' walk made shared
(`life.granted_roots`; the life links are unchanged).

**The roster gate** (`test_links_countering::test_every_phase_effect_is_classified`):
every `EFFECT_VARIANTS` entry (241) is in exactly one of `EFFECT_READS` (2: `Counter`,
`CounterAll`), `UNREAD_COUNTER_EFFECTS` (34, each with why: an unparsed clause, a grant
for a while, copies (a copied counterspell, CR 707.10), control changes, the casts,
digital-only instructions, a boon, phase's runtime instructions) or `NO_COUNTER_EFFECTS`
(205: a container's contents are read as instructions; an exile or return of a spell
moves it off the stack without countering it, 112.1; a change of targets is 115.7's; a
"can't" restriction counters nothing, 101.2). A new phase effect fails until classified.

**Three views** (`links/labels.py`), conditions on facts, read by nothing:
`counters_a_spell` (a spell another player controls can be countered: `spell` in `what`,
`whose` theirs or any; every counter is by an effect, 701.6a), `counters_hard` (in
`counters_a_spell`, with no "unless", no type, no narrowing and no condition of its own),
`counters_an_ability` (an activated or triggered ability another player controls, CR
113.9).

**The census** (the whole bulk, 35,447 cards, one record per oracle_id;
`~/mtg/tuner-work/cause-graph/impact/counter-links/census.py`, output in `census/`;
`classes.py` and `played.py` beside it): 537 links on 518 cards (505 legal somewhere); 0
loose, 0 errors. By what: spell 479, activated+spell+triggered 25, activated+triggered
14, activated 11, spell+triggered 2, none 6. By whose: any 508, theirs 22, self 5,
yours 2. By
narrowing: 98 narrowed (`Non` 37, `Targets` 22, `Cmc` 17, `HasColor` 12, `ColorCount` 4,
`Either` 4), 439 not; 93 with card types (`Creature` 31, `Instant`+`Sorcery` 20). By
"unless": none 385, `Mana` 113, `ManaDynamic` 33, `Sacrifice` 2, `Discard` 2,
`EffectCost` 1, `PayLife` 1; payer `target_controller` 136, `either_player` 9,
`each_player` 4, `you` 2, `another` 1. By destination: graveyard 481, exile 21,
library_top 2, hand 1, library_bottom 1, none (abilities only) 31. By how named: target
466, trigger 37, earlier 17, all 6, self 5, unread 6. By delivery: spell 392, activated
70, triggered 70, granted 4, emblem 1; repeatable 85; targeted 483; `opponent_decides`
156, `conditional` 37, `branch` 25. In the views: `counters_a_spell` 484 cards,
`counters_hard` 176, `counters_an_ability` 52. The same ability's other instructions
(`with_effects`, the commonest): `Draw` 39, `ChangeZone` 27 (an "exile it instead"
among them, read as `destination`), `Counter` 22, `Token` 21, `Unimplemented` 17; the
other families holding a link on the same ability key (a cost included: Abjure's
sacrificed permanent): the card family's 84, the leave links' 76, the life family's 25,
the mana family's 9 (the token count's links carry no ability key; its `Token` is named
in `with_effects`).

**The key against the link** (the `counter_control` key, `_counter_control` over each
card's signal trees, read live): 511 cards hold the key, 518 a link; they differ on 9
cards, all read by hand (`census/classes.txt`), fewer than twenty a side because there
are no more:

- link, no key (8): the key leaves a counter only of spells cast with no mana spent (a
  hoser, its 2026-11-02 decision), the link keeps it with its condition (`own_condition`):
  Boromir, Warden of the Tower; Lavinia, Azorius Renegade; Vexing Bauble. The key reads no
  handed-out ability and no emblem, the link does: Equinox, Sunken Field (an Aura's grant
  to a land), Kira, Great Glass-Spinner (a granted trigger), Psychic Trance (a grant until
  end of turn), Jace, Unraveler of Secrets (an emblem).
- key, no link (1): Mage's Attendant: the token's "{1}, Sacrifice this token: Counter
  target noncreature spell unless its controller pays {1}" is carried by the signal trees
  (a synthesised token tree), not by the concept tree's `Token` node the links walk.

**No link.** 115 cards (100 legal) whose text says "counter" a spell or ability (the
census's own text test) hold no link, by class (`census/classes.txt`): ward 71 (the
keyword's own counter, 702.21a, not read: below; 219 cards carry the keyword, 218 with no
link), ward a static or an animation grants 19 (Chains of Custody, Plate Armor, Hall of
Storm Giants), a parked clause 10 (phase's `Unimplemented`: Cephalid Shrine, Grip of
Amnesia, Repulsive Mutation, Thassa's Intervention, Whirlwind Denial; the review: Dragon's
Disciple, listed here by the census, is a ward grant and belongs with the 19 before it),
no counter at all 9 (a payoff on countering, a "would counter" replacement or cost
change, a marker counter: Baral, Chief of Compliance; Guile; Tawnos's Coffin), no trees 2
(not legal), the shared walk's own-drawback flip outcome 1 (Goblin Artisans, whose lost
flip counters your own artifact spell: `reads.effect_child_items` leaves it), a made
token's ability 1 (Mage's Attendant), an emblem object 1, a face of a five-face card 1
(not legal). The parse-gap list for the backlog: the 10 parked clauses, Mage's Attendant,
and the 6 links whose object is `unread` (below).

**"Can't be countered"**, not this family, counted only: 120 cards (117 legal) say it;
114 of them have no counter link, 6 also counter (Dovin's Veto).

**The played pool** (`~/mtg/tuner-work/cause-graph/coverage/out/abilities.parquet`):
207 played abilities on 204 cards hold a `Counter` or `CounterAll` node (play weight
0.0339); every one now has a counter link (matched by face and unit), 155 of them on 152
cards in the coverage census's uncovered group `effect:Counter`. The most played:
Counterspell, Three Steps Ahead, Tale's End, Memory Lapse, Force of Negation, Mana Leak,
Negate, Cryptic Command. (A link is no number: the coverage census counts an ability
covered only with a number, the next slice.)

**The proof.** Tests on real cards from the testkit
(`test_links_countering.py`): a hard counter (Counterspell), an "unless its controller
pays" (Mana Leak), narrowed ones (Negate, Disdainful Stroke, Essence Scatter, Swan
Song), the four destinations (Dissipate, Remand, Memory Lapse, Spell Crumple), a counter
of abilities (Stifle), a permanent's repeatable counter of an activated ability
(Azorius Guildmage), one that sacrifices its card (Glen Elendra Archmage), two modal
counters (Cryptic Command, Three Steps Ahead's spree), two "can't be countered" cards
with no link (Carnage Tyrant, Abrupt Decay), a cast trigger (Counterbalance), a
becomes-target trigger (Frost Titan), the card's own spell (Brain Gorgers; Mana Vortex's
cast trigger), a trigger on your own cast (Blood Funnel), a handed-out trigger (Kira,
Great Glass-Spinner), the same ability's other instruction named (Absorb): twenty-five.
Twenty-five scripted mutations, one fact each
(`counter-links/mutate.py`, `mutations.txt`): every one fails its test.
`test_links_terms`' reader gate names `links.countering`. The life links are unchanged by
the shared walk (every card's, byte for byte against main 2213a1c8:
`counter-links/lifecmp.py`, `life-links-unchanged.txt`). The quick comparison against
main's baseline: nothing the tuner reads moved (`counter-links/quick-verdict.txt`).

**What stays known wrong** (the backlog):

- Hinder's "put that card on your choice of the top or bottom of its owner's library
  instead" is typed as a `ChangeZone` to the graveyard: its link reads `graveyard`. A
  `misparsed_shapes` row would fix it in the tree; not built here.
- Swallowed by Leviathan's "counter the chosen spell" is typed with an `Any` target and
  Verdant Command's "Counter target loyalty ability of a planeswalker" with an untyped
  `Typed`: both links read `what` `()`, `named_by` `unread`; so do Nullstone Gargoyle
  (its trigger mode is phase's `Unknown`), Strict Proctor (a `ChangesZone` trigger whose
  "that ability" names nothing), Mages' Contest (its bidding parked; legal) and Common
  Courtesy (not legal).
- Reality Smasher's "a spell an opponent controls": phase's `valid_source` drops the
  controller, so `whose` reads `any`.
- A counter's narrowing phase leaves out: Equinox's "if it would destroy a land you
  control", Grimoire Thief's "with those names"; both read as unnarrowed.
- A grant until end of turn (Psychic Trance) reads as a lasting handed-out ability,
  `repeatable`.
- Three Steps Ahead's counter mode reads the card's mana value ({U}), not its spree cost.
- Ward (702.21a) on 219 cards and ward granted to others are not read (an odd offer).
- Mage's Attendant's token ability: the concept tree's `Token` node carries none.

**Odd offers (both readings; nothing decided).**

1. *Ward.* (a) As built: no link; ward is protection, a later family's (as the life
   family left ward's life). (b) A keyword link of this family (`delivery` `keyword`,
   `whose` theirs, `what` all three, `narrowed` `Targets`, the ward cost as the "unless"),
   kept out of `counters_a_spell` by its `delivery`.
2. *`whose` `any` in `counters_a_spell`* (511 links: "Counter target spell" can take your
   own). (a) As built: in (it can counter an opponent's spell). (b) Only `theirs`.
3. *`counters_hard`.* (a) As built: no "unless", no type, no narrowing, no condition
   (Negate and Force of Negation are not hard; Counterbalance is not). (b) Hard means no
   "unless" alone (the usual player's sense: Negate is a hard counter of noncreature
   spells).
4. *A counter only of spells cast with no mana spent* (Lavinia, Boromir, Vexing Bauble:
   the key's hoser exclusion). (a) As built: a link with its condition, in
   `counters_a_spell`. (b) Out of the view, as the key decided.
5. *A counter of the card's own spell* (Brain Gorgers, Dash Hopes, Phantasmagorian,
   Temporal Extortion, Mana Vortex: a drawback, another player's choice or an "unless
   you"). (a) As built: a link, `whose` `self`, out of every view. (b) No link.
6. *A counter of your own spells only* (Blood Funnel's drawback; Grandmother Goby, which
   counters your noncreature spells and makes Merfolk tokens for their mana). (a) As built: a link, `whose` `yours`, out of every view. (b) No link.

**What the number will need** (not built, not measured): a counterspell's worth is the
opponent's spell it stops, so the number reads (1) how often an opponent casts a spell of
each kind the link admits (card type, mana value, colour, "targets you") on a turn you
hold the counter with its mana open, (2) the share of those you would spend it on, (3)
for an "unless", whether the payer has the mana (an opponent's untapped mana as they
cast), (4) for a trigger, the opponents' cast rate (the board has your own cast-trigger
rates by group, `DrawLink.spells`, not an opponent's casts by kind), (5) what a counter
removes: the spell's own worth (its family's number) and, for a hand or library
destination, the tempo of a recast, (6) for an ability counter, the opponents' activation
and trigger rates (the use-rate table is yours). The board has none of (1) to (4) and (6)
measured; the replay tables' trap "a flash permanent cast on the opponent's turn looks
never cast" (`TRAPS.md`) bears on (1), and limited's replays record instants cast but not
the mana a player held open.

The review added eight inputs the number will also need: alternative and pitch costs (Force
of Will, Daze, Force of Negation, Pact of Negation: `mana_in` reads the printed cost); the
once-each-turn and first-spell limits (Jin-Gitaxias, Kira, Erayo's Essence, the Jace emblem,
Nullstone Gargoyle); the opponents' rate of targeting your permanents, for becomes-target
triggers; the share of opponents' spells that can't be countered; the board counts behind a
counted narrowing (Chalice of the Void, Spellstutter Sprite, Kozilek); copies and repeated
modes (replicate on Lose Focus, Mystic Confluence's repeated mode); what a counter that lets
you cast the spell gains (Spelljack, Kheru Spellsnatcher); the share of opponents' spells cast
with no mana spent, for the hosers.

## The review, the merge gate and the merge (the coordinator, 2026-12-15)

The independent review (`~/mtg/tuner-work/cause-graph/drafts/review-counter-links.md`) read
thirty cards in full, about 300 facts: 12 wrong, one a card, four already listed above and
eight new. Its verdict: MERGE AFTER TEXT FIXES, since nothing reads the links, with this bar:
THE COUNTERSPELL NUMBER MUST NOT READ `narrowed`, `repeatable` OR `counters_hard` UNTIL THESE
ARE FIXED (the next slice, before the number):

- A narrowing inside one arm of an `Or` target is dropped (`deaths._narrowing` of an `Or`
  reads `()`): Tale's End, Consign to Memory and Louisoix's Sacrifice read as unnarrowed hard
  counters; Nullify and Icy Reception read creature-only.
- Phase drops an ability counter's source ("from an artifact source"): Brown Ouphe, Ouphe
  Vandals, Ayesha Tanaka, Green Slime, Interdict; and Denied!'s "if a card with the chosen
  name is revealed" (no condition, in `counters_hard`).
- A trigger that happens once per object (cycling, turning face up) reads `repeatable`: 8
  links (Kadena's Silencer, Nimble Obstructionist, Decree of Silence's cycling;
  `reads.triggers_once_an_object` is not read here).
- A becomes-target trigger carries no `Targets` narrowing and no "first time each turn"
  limit: Kira, Glyph Keeper and the two Glasskites sit in `counters_hard`.
- Thrull Wizard's "{B} or {3}" reads {B} alone.
- Counterflux's overload (702.96a) and Chancellor of the Annex's opening-hand counter have
  no link. Goblin Artisans' lost-flip counter is dropped by `reads.effect_child_items`.
- `UNREAD_COUNTER_EFFECTS["GenericEffect"]`'s reason is wrong as written: a grant for a while
  is walked as a handed-out ability (Psychic Trance); only a GenericEffect whose grant phase
  does not type is unread.
- `unless_payer` holds the record's raw decider: `target_controller`, `either_player`,
  `each_player` and `another` all name the countered object's controller in today's cards.

The coordinator's readings of the six odd offers (G176, the reviewer's recommendations): ward
is a later keyword link, out of every view (702.21a; Frost Titan's printed copy of it is a
link already), and becomes-target triggers leave `counters_a_spell` (protection, not
interaction); `whose` `any` stays in `counters_a_spell` (its controller aims it); `counters_hard`
is to exclude a hand or library destination (the spell returns: Remand, Memory Lapse, Lapse of
Certainty, Spell Crumple, Delay) and becomes-target triggers; no-mana-spent counters are
counters, their condition carrying the value; a counter of the card's own spell and of your own
spells keeps its link, out of the views. The view changes are code and go with the next slice.

The review's own two mutations each failed a named test; the shared reads and the life links'
factored walk were read as safe (the life links byte-identical on the whole bulk). The merge
gate on `9834a7ae`: the whole pool compared with main's baseline: no number, link fact, link
value, lane or need page moved on any of 35,447 cards (no scoring run); the source stamp
equal; CI's checks passed (16,643 tests in the main suite).
