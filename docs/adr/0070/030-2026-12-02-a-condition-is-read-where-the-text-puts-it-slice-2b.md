## Amendment, 2026-12-02: a condition is read where the text puts it (slice 2b)

The second of the misread-link slices (the work list
`~/mtg/tuner-work/cause-graph/drafts/prep-step2-misreads.md`, rows A5 and D3, and the backlog
entry "What one value for every condition left", items (d), (f), (j), (k), (l)): whether a
link's effect happens, as the card's own sentences say, in the shared condition reads every
per-card number uses. Each cause moves only the cards it covers (the pool before and after each
commit, its scripts and outputs in `~/mtg/tuner-work/cause-graph/impact/slice-2b/`). The value
of a condition is unchanged (the one 0.70); what changes is which links it gates.

**A condition gates what its sentence says it gates** (A5). The controller follows a spell's
or ability's instructions in the order written and reads "the whole text" by "the rules of
English" (CR 608.2c), so a condition gates the clause it opens and what that clause goes on to
do in the same sentence, and no more. The shared walk `reads.gating_wrappers` finds, for an
instruction, the clauses whose condition reaches it: the clause that owns it, each clause it
continues in the same sentence (up a `sub_ability` that does not start a new sentence, phase's
`sub_link: SequentialSibling`, the mark `reads.exclusive_arms` already reads, through
`reads.starts_sentence`), and the "if" an "otherwise" is the other arm of (an "instead"'s
`else_ability` is the replaced instruction's continuation and is not gated). The links read
it through `reads.effect_conditional` / `effect_gated` / `effect_condition_owned` with
`as_written=True`; the default, which the signal lanes, `card_classify` and
`_arena_crosscheck` call, is unchanged (the lane guard at the end of this amendment). (i) A condition reaches the
instructions chained after it: Invoke Despair's "If they can't, they lose 2 life and you draw
a card", Domri Rade's "If it's a creature card, you may reveal it and put it into your hand",
Stillness in Motion's "Then if your library has no cards in it, exile this enchantment and put
five cards …", Magmasaur's sweep after "If you don't, sacrifice this creature" (since the fix
round no condition: a free decline of its controller's own, below), Itzquinth,
Firstborn of Gishath's bite chained after its reflexive target, and Selfcraft Mechan's draw
after "When you do, put a +1/+1 counter on target creature", now read as Buzzard-Wasp
Colony's "If you do, draw a card" (the backlog's (g), second half). A conditional repeatable
link counts once by the count-once rule, so Domri Rade's +1 is 0.536 / 0.555 / 0.578 cards
(it read 2.307 / 1.989 / 2.904, a card every turn) and Stillness in Motion 0.670 (from 2.772
on limited). (ii) A spell's or an activated ability's condition on its first instruction
stops at a new sentence: Plan the Heist's "Surveil 3 if you have no cards in hand. Then draw
three cards." draws three unconditionally (1.841 to 2.472 on limited), as Silver Scrutiny
and Fervent Mastery; the removal number read so already (`deaths._a_later_sentence`, now the
shared read's, deleted) and Wolf Strike does not move. A trigger's first instruction keeps
gating the whole ability, as phase also writes an intervening "if" there (Planar Collapse),
so the stop is not read for triggers (a limit). (iii) "Each player who controls …" is a
condition on each player's share (phase's `player_scope: ControlsCount`): Depopulate's and
Shatter the Sky's draw, No Witnesses' Clue, Scholarship Sponsor's and Natural Balance's lands
and Natural Balance's sweep. In the card-draw number an "otherwise" is weighed against its
"if" (R13) and reads no condition of that clause's (`otherwise=False`): before, the arm of a
spell's first-instruction "if … Otherwise" read the condition as well as the rest (0.70 x
0.30), and five cards' rest arms now read the rest alone (Accumulate Wisdom 0.754 to 0.855,
Behold the Unspeakable, Flow State, Follow the Lumarets, Regal Sliver). Over the 32,573
Commander-legal cards, 728 have an instruction the read changes; 42 move in the card-draw
number, 5 in the removal number on each side (Fraying Line 0.887 / 0.852 / 3.283 to 0.621 /
0.596 / 2.298, Magmasaur 0.664 to 0.465 and back to 0.664 in the fix round, Itzquinth 0.871 to 0.610, Searing Blaze's and Rancid
Earth's "instead" chains), 4 in the mana number (Scholarship Sponsor 2.767 to 1.937, Natural
Balance, Mari, the Killing Quill's Treasure after "If you do, you draw a card", Bill Ferny,
Bree Swindler's three Treasures, 0.611 to 1.758: gated, its link now counts once in the games
that reach it, more than its blocked trigger's rate gave), none in `bodies`; Replicating
Ring's tokens, chained after "Then if it has eight or more night counters on it", keep that
condition read once, as the turns its counters take (`ManaLink.delay`), not again as the value.
Magmasaur left
the Brawl wipe row here and is back on it after the fix round; no card crosses the removal line. Up by the count-once rule, as the
backlog's ablation found of it: Bonder's Ornament (0.398 to 0.458; "each player who controls
a permanent named Bonder's Ornament" always holds for the player who activated it: fixed in
the fix round, 0.398 again),
Vivien's Grizzly. Not moved, each explained: Neheb, Dreadhorde Champion's mana (the mana
family's own walk read "if you do" after a "you may" as no condition, the next cause);
Pillar Tombs of Aku (the chained sacrifice is of the card itself, read by no number); Veil of
Summer (its condition is the draw's own). The mana family keeps its own chain walk
(`mana._chain_gate`), which still carries a condition across a new sentence (two mana links:
Canoptek Wraith's land search after "If you do, choose a land you control. Then search …",
Oath of Lieges'; a limit). Impossible Inferno moves up (0.336 to 0.481) by (ii) though its "You may
play it" plays the card the gated instruction exiled: a play reads only its own clause's
conditions, not those of the instruction that took its cards (reading those too would move 12
more cards, not all rightly: Burning Curiosity plays from either arm of its kicker; a limit,
in the backlog).

**A reflexive "when you do" after the controller's own option** (the backlog's (d) and (g)).
"These reflexive triggered abilities … trigger based on whether the trigger event or events
occurred earlier during the resolution of the spell or ability that created them" (CR 603.12),
and an "if you do" "checks whether the player chose to pay an optional cost" (CR 118.12): after
the controller's own "you may" both ask the same thing, and the owner's ruling reads the "if you
do" as a condition (the thing has to be there to give up). One structure, one read, in every
family: the shared `reads.reflexive_holds` is the one exception, a "when you do" after an
instruction that is no choice and under no condition of its own, which holds whenever the
ability resolves (Back for More's fight; the removal number's reading, moved there from
`deaths._conditional`). The mana family read an "if you do" or "when you do" after a "you may"
as a choice and no condition (`mana._condition_kind`'s `choice`, Springbloom Druid's own
example, the second review's reading of 2026-11-30, which the owner's ruling of 2026-12-02
supersedes); it now reads them as the other families do, the land or creature given up still
taken with what it buys (`mana._waits_on`). The walk of cause 1 also goes from a
mode to the clause that chooses it, so a reflexive "When you do, choose one —" gates each mode
(Gorbag of Minas Morgul's draw read 0.8277 with its Treasure already gated in the mana walk).
17 cards move in the mana number (Springbloom Druid 3.387 / 4.017 / 4.857 to 2.371 / 2.812 /
3.400, Neheb, Dreadhorde Champion 0.789 to 0.552, Larval Scoutlander, Ashnod, Flesh
Mechanist; Ziatora, the Incinerator 3.848 / 6.465 / 6.678 to 1.247 / 1.545 / 1.735 and
Scuzzback Scrounger 1.939 to 0.586, repeatable triggers now gated and counted once by the
count-once rule; Purestrain Genestealer up on limited, 1.819 to 1.937, by the same rule), 4 in
the card-draw number (Gorbag 0.8277 to 0.5794, Caesar, Legion's Emperor, Hylda of the Icy
Crown, Hawkeye, Master Marksman), none in the removal number (Cornered Crook read so already)
or `bodies`; no row crossing, no top-40 change. Selfcraft Mechan's draw moved with cause 1, its
"when you do" reaching the chained draw. Left: a "when you do" after an instruction that is no
choice reads as no condition in the removal and mana numbers and as a condition in the
card-draw number (no ruling covers it; in the backlog).

**A condition on where the spell was cast from** (D3; the backlog's (k)). A spell is cast from
"where it is (usually the hand)" (CR 601.2), and the numbers count that cast (`impact.cast_by`).
So a condition on the zone the card was cast from is settled by it: the shared
`reads.cast_zone_holds` reads "if you cast it" and "if you cast it from your hand" (phase's
`WasCast` with no zone or the hand, `CastFromZone` Hand: the Myojin cycle) as met on every
counted cast, and a cast from another zone ("If this spell was cast from a graveyard", a
flashback cast, CR 702.34a; exile; a library) as met on none, through a "not", an "instead",
an "and" or an "or", and only where the condition asks about the card's own cast
(`reads.casts_its_card`: a spell, or a trigger watching the card; Breathless Knight's "another
creature … you cast it from a graveyard" keeps reading as a condition). The links ask
`effect_conditional` for it with `cast_from_hand=True` (`reads.counted_read(tree)`, the reading
the numbers ask for), so a met condition is none, and read a never-met one through
`reads.effect_cast_elsewhere` as a link fact, `cast_elsewhere` (`DeathLink`, `DrawLink`,
`ManaLink`): the removal number's `_chance` and the mana number give it 0, the card-draw
number's delivered share 0; and an "instead" or "otherwise" on such a condition
(`ExclusiveArm.held`, `Branch.held`) gives its arm 1 or 0 and the other arm the rest, 0 or 1,
in place of the one value (`draw_impact._arm_value`). The removal number's own exemption,
`deaths._holds_when_cast`, which took any `WasCast` as met, graveyard casts included, is now
the shared read's (since the fix round through `reads.cast_held`, below). 96 Commander-legal
cards have such a condition on an instruction; as the code settles them after the fix round, 63
are met on a cast from the hand (64 with The Tarrasque's static "as long as it was cast"), 22
never, 4 read as a condition (the foretold arms, below), and 7 watch another object and keep
their condition (Wild Pair, Light-Paws, Emperor's Voice, Mirror of Life Trapping, The Sibsig
Ceremony, Chainer, Nightmare Adept, Preston, the Vanisher, Rapid Augmenter; the first count
here, 67 and 29, took `cast_zone_holds` alone). 14 move: Coal Stoker's mana 1.656 / 1.771 / 1.855 to 2.366
/ 2.530 / 2.649 and Iridescent Tiger's, and the card-draw number's "if you cast it" triggers
(Tiamat 2.045 to 2.921, Marina Vendrell's Grimoire, Weftwalking, Geological Appraiser,
Retriever Phoenix) whole; Plunder the Trollshaws 1.263 to 0.743, Increasing Ambition 1.089 to
0.641 and Secrets of the Key 0.881 to 0.518 (one arm), From Father to Son 0.223 to 0.743 (the
tutor to the hand, now the whole arm), Ruthless Negotiation 0.519 and Nibelheim Aflame 0.472 to
0 (their draws only on a graveyard cast); Delayed Blast Fireball's removal 1.207 / 3.665 to 0.950
/ 2.385 on limited and Commander (its 5-damage sweep only when cast from exile; undone by the
fix round, a foretold arm reading the one value). No row crossing;
Tiamat and Marina Vendrell's Grimoire enter the card-draw top 40. The flashback cast itself (a
second use of the card from the graveyard) is not read: the numbers count the cast from the
hand only (in the backlog).

**A static play off the top of a library reads its condition** (the backlog's (j)). The
card-draw number read such a play (Future Sight's "You may play lands and cast spells from the
top of your library") at the stated cards a turn and no delivered share, and never read a
condition on it. It now goes through the same helper every draw link does,
`draw_impact.delivered_share`, which gives it no delivered share and the one value where a
condition gates it. The seven cards the slice-D review listed move and no other: The Lunar
Whale ("As long as The Lunar Whale attacked this turn, you may play the top card of your
library") 0.344 / 0.391 / 0.417 to 0.241 / 0.274 / 0.292, Verge Rangers, The Reality Chip,
Fortune Teller's Talent, Ranger Class and Summoning Materia likewise (x 0.70: a gated
repeatable link counted once already), Augur of Autumn 1.554 to 1.429 (only its coven creature
casts are gated, its lands each turn as before); Future Sight does not move.

**Two corrections that move no number** (the backlog's (l) and (f)).
`draw_impact.input_status("condition")` marks the value measured only for a one-shot draw or a
library search to the hand that a cast or the card's enters trigger delivers, E39's
population: returns (Deliver Unto Evil) and digs (Impulse) read it carried, as E39 left them
out. The unit gap of the slice-D amendment (the value measured against the kill level by the
cast's timing, multiplied by the flat level) is stated in `data/general_inputs.json`'s
`condition` `reads_rule` (written by `impact/general_inputs.py`, regenerated; the pinned digest
updated) and in `Board.conditional`'s comment. The pool is unchanged by this commit.

**The rebase onto slice 2a's fix round, and the first fix round** (2026-12-02; the independent
review `~/mtg/tuner-work/cause-graph/drafts/review-slice-2b.md`, the owner's rulings of
2026-12-02; scripts and outputs `~/mtg/tuner-work/cause-graph/impact/slice-2b-fix1/`). The slice
was rebased onto main 56851164 with `reads.is_zone_fact` kept in `_gating_reads` on both paths:
over the 32,573 Commander-legal cards on the three boards, the 290 (card, board, number) movers
from main to the rebased head are the slice's own movers from 791b54ac, each at the same ratio,
no card moved by both, and all 264 of main's fix-round movers keep their values
(`rebase-proof.txt`). Then four fixes, each moving only the cards it covers:

- *A foretold arm reads the one value, as a kicker's* (the owner's ruling, "Like kicker: 0.70").
  Foretell casts the same card from exile for its foretell cost (CR 702.143a), a choice of how to
  cast the copy counted, where flashback is a second cast from a graveyard (CR 702.34a), still
  never on a counted cast. `reads.counted_cast_zones` reads the zone off the card's own
  alternative casts (`ConceptTree.card_alt_costs`: foretell, Exile), carried with the rest of
  the links' read by `reads.counted_read(tree)`; `cast_zone_holds` reads a condition on it as a
  condition. Delayed Blast Fireball's removal is 1.207 / 0.894 / 3.665 again (0.70 x its
  5-damage arm; Brawl keeps its plain arm); Lifestream's Blessing and Ultimate Magic: Holy and
  Meteor carry it in no number. No other route to a cast from exile (plot, suspend, an
  adventure, madness) has such a condition in the pool.
- *An "if you don't" after the controller's own free option is no condition* (the owner's
  ruling, "No condition: a free choice"). `reads.free_decline`: phase's `Not` of
  `EffectOutcome` after the option `reads._choice_before` finds (the controller's own "you may",
  under no condition), that option no payment (phase's `PayCost`: CR 118.1 calls a cost "an
  action or payment"), and not a trigger acting for "that player" on other players' turns. The
  links' read drops it, in every number, so it holds back no repeating use, and the card-draw
  number reads its arm whole (`ExclusiveArm.held`, the field a cast from the hand settles too).
  Another player's (Fraying Line; Pillar Tombs of Aku, Web of Inertia) or
  one after a payment (Smothering Tithe, Mind Whip and 12 more) stays a condition; so does
  Slicer, Hired Muscle's own "you may have that player gain control … If you don't", kept
  only by the "that player" guard.
  36 cards carry one; 15 move: Magmasaur's sweep (0.664 /
  0.695 / 2.824, back on Brawl's wipe row; yours 1.200 to 1.459 on limited) and 14 in the
  card-draw number (In Search of Greatness 0.134 to 0.554, its scry repeating again; Lim-Dûl's
  Paladin 0.485 to 0.693, Yennett, Cryptic Sovereign, Synth Eradicator, Cosima, God of the
  Voyage, Ziatora's Envoy, Break Out, Hakbal of the Surging Soul, Discover the Impossible,
  Origin of the Avengers, Black Widow, Super Spy, Dakra Mystic, Rashmi, Eternities Crafter
  (down on limited, 1.086 to 1.044, its rate below the one use), Spark of Creativity). An option
  that is a discard or a sacrifice is read as free (Lim-Dûl's Paladin moves; the four sacrifice
  options of the controller's own move no number), a reading of the ruling's "payment" for the
  owner to confirm. The read takes an option the tree gives no actor as the controller's
  (the verification's finding 1): Brazen Bluff's, Charismatic Conqueror's and Star Athlete's
  are another player's, Kuroki, Thief of Talents's "if they don't" is pinned to its own "you
  may cast", and Preferred Selection's option includes a payment; all five read as free and
  move no number today (in the backlog). Where
  the option is a play (Rashmi, Yennett, Discover the Impossible), the play keeps its own
  window's share beside the whole "if you don't" arm, more than one card a use (in the backlog).
- *The removal number asks the one shared cast read*: `deaths._holds_when_cast` asks
  `reads.cast_held`, so a trigger watching another object keeps its "if you cast it". The review
  expected no mover; one moves by it: The Sibsig Ceremony ("Whenever a creature you control
  enters, if you cast it, destroy that creature …"), now conditional and counted once, yours
  1.358 / 1.158 / 1.669 to 0.460 / 0.350 / 0.440.
- *"Each player who controls a permanent named [the card]" holds for its controller*
  (`reads.scopes_you_meet`, through `reads.named_permanent_refs` and `filter_takes_in_card`): of
  the 11 cards with a `ControlsCount` scope only Bonder's Ornament names itself; it reads 0.398 /
  0.599 / 0.769 again.

*The count-once rule, as it stands.* The newly read conditions meet the count-once rule (a
conditional repeatable link counts once) both ways; main 56851164 to this slice, limited /
Brawl / Commander: down, Ziatora, the Incinerator's mana 3.848 / 6.465 / 6.678 to 1.247 /
1.545 / 1.735, Thomil, the Destroyer's 1.509 / 1.911 / 4.403 to 1.404 / 1.612 / 1.751,
Scuzzback Scrounger's 1.939 / 2.338 / 1.926 to 0.586 / 0.613 / 0.631, Ashnod, Flesh
Mechanist's 2.782 / 4.067 / 3.353 to 1.455 / 2.056 / 2.384, Domri Rade's cards 2.307 / 1.989 /
2.904 to 0.536 / 0.555 / 0.578, Herald's Horn's 2.012 / 2.327 / 2.785 to 0.458 / 0.521 / 0.555,
Vraska, Golgari Queen's 1.857 / 1.793 / 2.647 to 0.458 / 0.521 / 0.555, Stillness in Motion's
2.772 / 3.209 / 3.726 to 0.670 / 0.694 / 0.722, Zhentarim Bandit's mana 0.814 / 0.982 / 0.809
to 0.586 / 0.613 / 0.631, The Sibsig Ceremony's (above), and, on limited (the verification's
list, `impact/verify-slice-2b-fix1/once-*.txt`), Egon, God of Death's 1.401 to 0.795, Cabaretti
Ascendancy's 1.107 to 0.640, Gathering Stone's 0.645 to 0.271, Bison Whistle's 0.890 to 0.552,
Scrying Sheets's 0.689 to 0.552, Caesar, Legion's Emperor's 0.768 to 0.524, Omnath, Locus of
All's 0.658 to 0.513, Dryad Greenseeker's 0.751 to 0.557, Territory Culler's 0.130 to 0.118
and Bucolic Ranch's 0.312 to 0.303; up, Dakra Mystic's draw on Commander (it repeats again by
the free decline, and its use rate there gives 0.654 uses against the one counted before), Bill Ferny, Bree Swindler's
mana 0.611 / 0.736 / 0.607 to 1.758 / 1.840 / 1.893, Vivien's Grizzly's cards 0.143 / 0.277 /
0.257 to 0.222 / 0.294 / 0.293, Purestrain Genestealer's mana 1.819 to 1.937 on limited (3.040
/ 3.076 to 2.431 / 3.009 on the others). The owner's two rulings of 2026-12-02 that the next
slice builds, not built here: counting once is a ceiling (a held-back ability reads the smaller
of one use and what it would read repeating at its own rate times the condition value), and an
optional cost paid on resolution reads as the cost it is where that cost is a creature given up
(it repeats, capped by your supply of creatures, with no condition value), any other optional
payment still counting once.

*No tuner read through the mana number.* Nothing outside `_analysis/links/` calls `mana_made`,
`card_mana_links` or `ramp_links`, so this slice's mana movers move no tuner read; the removal
number's movers (Fraying Line, Itzquinth, Searing Blaze, Rancid Earth, The Sibsig Ceremony on
yours) are the ones the tuner reads.

*The lane guard.* Production `extract_signals` (27,810 served signals) and `card_classify`'s
`own_land_colors(strict=True)`, `mana_source` and `color_sources` on 4,269 cards (the review's
2,418 covered and moving cards, every card the fixes cover, and 2,000 seeded Commander-legal
cards): 0 signal and 0 `card_classify` differences from main 56851164 to this slice, and 0 and
0 with `effect_conditional` / `effect_gated` / `effect_condition_owned` defaulted to the
corrected reading (`as_written`, `cast_from_hand`), so no card's lanes would differ if they took
it (`lane-guard.txt`).

*The whole slice against main.* Movers on each board: 4 in the removal number on the opponents'
side, 5 on yours, 23 in the mana number, 76 in the card-draw number, none in `bodies`; no card
crosses `Board.removal_line` or `Board.wipe_line`; the card-draw top 40 gains Tiamat (every
board) and Marina Vendrell's Grimoire (Brawl) and loses Blood for the Blood God! (limited),
Calix, Destiny's Hand and Stillness in Motion (Brawl) and The Five Doctors (Commander); the mana
top 40 and Commander's top 100 on either side do not change.
