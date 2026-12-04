## Amendment, 2026-12-04: the table step, phase A

The plan for deleting the tables' rows (`~/mtg/tuner-work/cause-graph/drafts/plan-table-step.md`,
section 4) splits the work into three phases: A deletes or splits rows with no per-card number
moving, B fixes the record, keys and numbers that block rows, C deletes the ruled rows from the
smallest effect up. This section is phase A, one commit a slice. Each slice was proved against
the commit before it on every card the bulk holds (35,454, one an oracle id; scripts and outputs
in `~/mtg/tuner-work/cause-graph/impact/table-a/`): the removal number theirs and yours,
`mana_made`, `bodies` and `cards_gained` on the three boards and the removal and wipe row
answers are equal on every card (`poolall.py`, the Commander-legal `terms-1/pool.py` widened to
the whole bulk; `pooldiff.py`); every field of every leave, death, card-draw, mana and body link
moves only on the slice's cards, in the facts the slice names, and every wait and label is
unchanged (the review's `facts.py`, `factdiff.py`); no lane value moves (`terms-1/lanes.py`,
`lanediff.py`); and the tables still hold (`tablescan.py`, the four tables over the whole bulk:
every difference of the table from the literal views is explained by a row whose removal
alone moves it (but one card-draw atom on Tarnation, legal nowhere, which two rows, L25 and
L45b, each set, so neither alone moves it), each row's removal alone moves exactly its stated
cards, every row's closure and every pair of closures gives no fact
that is neither the table's nor the record's).

### A1: whose a condition is (rows deleted: DRAW L9b, L53, L41, L54; DEATH L8d, L36)

**The ruling** ("one value for every condition", 2026-12-02): every condition reads one value
whoever's it is, and "the link facts (`own_condition`, `gives_up`, `Branch.own`) stay as facts;
nothing reads them for a value." The six rows set whose a condition is against the record, so
they go, and the record's own reading stands.

**What moved** (`table-a/out/factdiff-A1.txt`), exactly the plan's 9 cards: `own_condition` on
Repeating Barrage (L9b; "Raid — {3}{R}{R}: Return this card from your graveyard to your hand.
Activate only if you attacked this turn.", now the controller's own), Curse of Chaos, Gix,
Yawgmoth Praetor and Unifying Theory (L53; "that attacking player may discard a card. If the
player does, they draw a card.", now no own condition), Pick Up the Pace (L41; "You may play
cards exiled with this enchantment as long as you attacked this turn.", own), Lord Skitter's
Butcher (L54; its mode "You may sacrifice another creature. If you do, scry 2, then draw a
card.", own, on the scry and the draw), Fraying Line and Tunnel of Love (L36; Fraying Line's
"At the beginning of each player's upkeep, that player may pay {2}. ... Otherwise, exile this
artifact and each creature without a rope counter on it", no own condition, the record reading
no "otherwise" arm as an own condition; on Tunnel of Love, "You may exile the chosen creatures.
... Otherwise, the chosen creatures fight each other.", the option is the controller's own,
which `own_condition` False does not say: the fix round's backlog entry); and on Devastating
Mastery (L8d; "You may pay {2}{W}{W} rather than pay this spell's mana cost. If the {2}{W}{W}
cost was paid, an opponent chooses up to two nonland permanents they control and returns them
to their owner's hand.") the return is now conditional, and the controller's own, as the plan's
row scan measured: the one fact of the slice that is not whose, on a link no number reads for
that card (the destroy-all of the same ability is the larger). No number moved on any card;
no count-once word, label, wait, lane or commander need page moved. The tables hold DRAW 25
rows, MANA 29, DEATH 28, USES 2; every remaining row's recount equals its stated cards.

### A2: an option is no condition (rows deleted: DRAW L10b, L10d; MANA L55, L57, L58, L58b; L59 deleted and put back, below)

**The ruling** (the same amendment): "A choice the controller makes ("you may") is NOT a
condition: an optional effect reads as unconditional." Each row set the link's `optional`
against the record's reading of the option the text writes; none is deleted with another row
(none names a `delete_with`, and no row names one of them).

**What moved** (`factdiff-A2.txt`), exactly the plan's 98 cards as the slice was built (with
L59 put back, 95 on main 074c60d5, and 96 on main 0e718855, where Demolition Field's second
search, a link main added, sits under L57: the fix round's `table-a-fix1/out/fix0-a2count.txt`),
in `optional` alone: false to
true on 37 cascade cards (L10b: "You may cast it without paying its mana cost", the keyword's
own record; CR 702.85a: "You may cast that card without paying its mana cost if the resulting
spell's mana value is less than this spell's mana value") and 18 dredge or "you may ...
instead" replacements (L10d: Life from the Loam's "Dredge 3 (If you would draw a card, you may
mill three cards instead. ...)"; CR 702.52a: "“Dredge N” means “As long as you have at least N
cards in your library, if you would draw a card, you may instead mill N cards and return this
card from your graveyard to your hand.”"), on 2 options inside a mode or a die's row (L55: Scaretiller's "choose one — • You may put a land card from your hand onto the
battlefield tapped.") and on 33 spells', activated and delayed abilities' "you may" (L57:
Aminatou's Augury's "You may put a land card from among them onto the battlefield."); true to
false on the 3 links an option earlier on the trigger's chain does not reach (L58: Vaan, Street
Thief's "You may cast it. If you don't, create a Treasure token.", the Treasure no option of
its own), the 2 whose option is another player's or each player's (L58b: Smothering Tithe's
"that player may pay {2}. If the player doesn't, you create a Treasure token.", an opponent's;
Snowfall's "its controller may add an additional {U}", each player's, the controller's own on
their own Islands, which now reads as nobody's option: the backlog) and the 3 whose creature given up is
a cost the record prices (L59: Fire Lord Ozai's "you may sacrifice another creature. If you
do, add an amount of {R} equal to the sacrificed creature's power"; the owner's ruling "an
optional creature cost is a cost"). No number, count-once word, leave or death link, label,
wait or lane moved (the need pages read no card-draw or mana link). The tables hold DRAW 23
rows, MANA 24, DEATH 28, USES 2.

### A3: a condition the counted cast or its sentence settles (rows deleted: DRAW L34; MANA L7e; DEATH L26, L61, L62)

**The rulings**: the amendment "a condition is read where the text puts it" (a condition gates
the clause it opens and what that clause goes on to do in the same sentence, and a condition on
the zone the card was cast from is settled by the cast counted, from the hand) and "one value
for every condition". Each row read a condition the record settles or places, so they go.

**What moved** (`factdiff-A3.txt`), exactly the plan's 25 cards, in `conditional` and
`own_condition`, and the count-once word "a condition" that reads `conditional`: five card-draw
links whose condition the counted cast never meets, now `cast_elsewhere` alone and no open
condition too (L34: Increasing Ambition's "If this spell was cast from a graveyard, instead
search your library for two cards"); Apex of Power's mana, whose condition the counted cast
always meets (L7e: "If this spell was cast from your hand, add ten mana of any one color.");
three cost sacrifices no longer under the condition written on the effect (L26: Lyzolda, the
Blood Witch's "{2}, Sacrifice a creature: Lyzolda deals 2 damage to any target if the
sacrificed creature was red."; Edge of Autumn, Roadside Reliquary); the planeswalker and
battle damage of six cards now under the condition the text states, as their creature damage
already was (L61: Cursed Scroll's "If that card has the chosen name, this artifact deals 2
damage to any target."; Rose Room Treasurer's turns the controller's own condition to none);
and ten abilities the cards hand out, whose cost and planeswalker and battle damage now read the
record's terms (L62: Spare Dagger's granted "you may sacrifice Spare Dagger. When you do, this
creature deals 1 damage to any target."). The card-level labels are unchanged (the outlet links
of Alchemist's Talent, Gourmand's Talent and Lyzolda carry their moved facts, the same three
cards are outlets); no number, row answer, lane or commander need page moved (the need pages
compared with A1's: A2 moved no leave or death link). The tables hold DRAW 22 rows, MANA 23,
DEATH 25, USES 2.

### A4: piles are certain (row deleted: DEATH L37; the view `terms.decided` changed)

**The ruling** ("rulings for the table step", 2026-12-04): "Piles are certain; the other player
shapes how many. ... No "another player decides" and no condition value ... Row L37 goes by a
view that does not read a pile's splitter or picker as deciding WHETHER." `terms.decided` now
reads no decider whose `how` is `splits_pile` (the record's splitter of a `SeparateIntoPiles`);
the picker is the record's `pile` choice, which no view reads as a decider. With the view, L37
(which dropped the splitter for the removal links) turned nothing, so it goes.

**What moved**: nothing. Every field of every leave, death, card-draw, mana and body link is
equal on all 35,454 cards (`factdiff-A4.txt`: Make an Example's and Boneyard Parley's links
were already certain by L37, and no card-draw or mana link's record holds a pile's splitter),
and so are the numbers, row answers, labels, waits, lanes and commander need pages. The tables
hold DRAW 22 rows, MANA 23, DEATH 24, USES 2.

### A5: the rows that held two shapes, split (no row deleted)

Each split row's predicate is cut in two by the record's decider or wait, so the two rows
together turn exactly what the one did (the reads compose in table order); each new row has its
own reason, count (`tablescan.py`, each removal alone), `blocked_by` and `delete_with`.

- **DRAW L25** (39 Commander-legal cards, the plan's census): **L25**, another player's "may"
  on the clause, a target opponent's, each opponent's or each other player's, the defending
  player's (15 cards since the fix round below: Shakedown Heavy's "defending player may have you
  draw a card"; Tempt with Bunnies's "Then each opponent may draw a card"), blocked by nothing:
  on main since the amendment "who gains: the trigger's player and the defending player", Harbor
  Guardian's and Sibilant Spirit's "Whenever this creature attacks, defending player may draw a
  card." is the defending player's draw (`whose` "theirs"), so no decision of theirs reaches the
  controller's number (the fix round's `table-a-fix1/out/l25-ff0ceabd.txt`: deleted alone today,
  L25 moves one number, Shakedown Heavy's `cards_gained` from 0.492 / 0.625 / 0.595 to 0.344 /
  0.438 / 0.416 on the limited, Brawl and Commander boards, as another player's decision at the
  one condition value; that deletion is the plan's C3); and **L25c**, the "may" of a player who
  may be the controller, each player, either player, a player the controller picks or the
  controller of an object the ability names (`legacy.MAY_BE_YOU`; 24 cards since the fix round:
  Weird Harvest's "Each player may search their library for up to X creature cards"; Arcane
  Denial's "Counter target spell. Its controller may draw up to two cards ...", whose countered
  spell may be its controller's own), blocked by that decider, never resolved against the
  link's player (as L25b). Five of L25c's cards are there by a record error, not their text:
  Kuroki, Thief of Talents; Phelddagrif; Questing Phelddagrif; Soldevi Heretic and Tataru Taru
  write "target opponent may draw", which the record names `chosen_player` (a player the
  controller picks); the next slice, B1, fixes the record.
- **DEATH L25** (3): **L25**, a "may" the record gives another player (1 since the fix round:
  Chain of Vapor's "Then that permanent's controller may sacrifice a land of their choice.",
  there by a record error, `another` where the text names the controller of the returned
  permanent, which may be the controller's own; blocked by it); **L25c**, a player who may be
  the controller (2 since the fix round: Curse of the Cabal's "At the beginning of each player's
  upkeep, if this card is suspended, that player may sacrifice a permanent of their choice.";
  Chain of Silence's "That creature's controller may sacrifice a land of their choice."; blocked
  as DRAW L25c). L17b names both in `delete_with`: it undoes L25 on four cards and L25c on Pillar
  Tombs of Aku, whose "that player may sacrifice" is each player's (with L25 alone in its
  closure, 4 facts on Pillar Tombs are neither reading's: `out/scan-A5-l17b-only-L25.txt`).
- **DEATH L43** (2): **L43**, Breaking Point's "Any player may have Breaking Point deal 6
  damage to them. If no one does, destroy all creatures." (1; any player's, which the plan
  places with another player's: the creatures are destroyed only if no player takes the damage,
  and each opponent may take it, so it is never the controller's choice alone); **L43c**, Pillar
  Tombs of Aku's "If that player doesn't, they lose 5 life and you sacrifice this enchantment."
  (1, blocked as L25c; it also holds on Mind Whip, whose "that player" is the enchanted
  creature's controller, without moving it).
- **DEATH L4** (25): **L4**, a "when you do" after a mandatory instruction (23: Caldera
  Breaker's "When Caldera Breaker enters, exile all Mountain cards from your library. When you
  do, Caldera Breaker deals that much damage to target creature or planeswalker an opponent
  controls.", Back for More); **L4x**, after an optional action of the controller's that gives something up, which
  `reads.reflexive_holds` takes as no choice (2: Ambergris, Agent of Tyranny's "you may discard
  your hand and draw two cards. When you do, target creature an opponent controls gets -X/-X";
  Gilded Ambusher's "you may sacrifice another nonland permanent. When you do"). The plan's C5
  deletes L4 by the owner's ruling on a mandatory "when you do", its C10 L4x by the ruling on
  costs.

**What moved**: nothing (`factdiff-A5.txt`, `pooldiff-A5.txt`, `lanediff-A5.txt`: every link
field, number, row answer, label, wait and lane equal on all 35,454 cards). The tables hold DRAW
23 rows (eight blocked: L25's blocker went in the fix round below), MANA 23, DEATH 27 (fifteen
blocked since the fix round), USES 2; every row's recount equals
its stated cards and every closure and pair of closures gives no fact that is neither reading's
(`scan-A5.txt`).

### MANA L59 put back

CI's suite, run after A5, found what the per-slice tests of the table did not:
`test_a_may_before_the_mana_is_the_controllers_choice` (the amendment on what a use is worth)
pins Fire Lord Ozai's "Whenever Fire Lord Ozai attacks, you may sacrifice another creature. If
you do, add an amount of {R} equal to the sacrificed creature's power." as its controller's
choice: `mana_impact.chooses` reads the link's `optional` (a use its controller may decline is
worth no less than declining it). A2 deleted L59, which set that `optional`, so the record's
reading (the creature a cost the record prices, no option) took over on its 3 cards. No number
moved on any card either way, but two readings now disagree on the fact a number reads, which
is the owner's to settle (the plan's C10 deletes L59 with the ruling on costs), so L59 is back
as it was, with a note saying why. The tables hold DRAW 23 rows, MANA 24, DEATH 27, USES 2.

### The wording the verification of slice 4's fix round left (its own commit)

L17b's reason says its reading is removal's before slice 4, and that on Pillar Tombs of Aku ("At
the beginning of each player's upkeep, that player may sacrifice a creature of their choice.")
the option on the controller's own upkeep is the controller's, which that reading does not tell
apart; L17c's says its reading is removal's before slice 4; L28b's reason, its predicate's
docstring and the sentence above (slice 4's fix round 1) call Outfitted Jouster's ability a
prevention effect (CR 615.1a: "Effects that use the word “prevent” are prevention effects"),
which phase writes as a replacement, where they said "a replacement's". No code moved.

### Fix round 1 (the review's findings, `drafts/review-table-a.md`)

Proofs in `~/mtg/tuner-work/cause-graph/impact/table-a-fix1/`. The branch was rebased onto main
0e718855 before the round; on it, against that main, no number or row answer moves on any of
the 35,454 cards (`out/pooldiff-main0e71-vs-ff0ceabd.txt`), the link facts move on 130 cards,
the review's 129 and Demolition Field, whose second search ("You may search your library for a
basic land card, put it onto the battlefield, then shuffle.", a link main added) A2's deletion
of MANA L57 turns optional (`out/fix0-cards.txt`, `out/demolition-main0e71.txt`), and every
row's recount equals its stated cards (`out/scan-ff0ceabd.txt`).

- **DRAW L25 is blocked by nothing.** Its `blocked_by` named who gains, which main has read
  since the amendment "who gains: the trigger's player and the defending player"; the blocker,
  and every statement of it, went. Deleted alone today it moves Shakedown Heavy's
  `cards_gained` only (`out/l25-ff0ceabd.txt`); the deletion is the plan's C3.

- **The split follows who can be the controller** (the decider design, `drafts/design-b1-decider.md`
  §2: "any player may" is another player's decision on every share, rule 3; each player, either
  player, a player the controller picks and the controller of an object the ability names are
  deciders who may be the controller, rule 4). `legacy.MAY_BE_YOU` now holds
  `target_controller`, so its "may" moves from the base rows to L25c: DRAW L25 18 to 15
  Commander-legal cards and L25c 21 to 24 (70,000 Light-Years from Home, Arcane Denial, Vex),
  DEATH L25 2 to 1 and L25c 1 to 2 (Chain of Silence); L43 and L43c hold no such decider and
  stay. Chain of Vapor stays in DEATH L25, its "that permanent's controller" recorded
  `another`, a record error named in the row, which is now blocked by it (DEATH: fifteen rows
  blocked). Breaking Point's L43 says why any player's option is another player's decision;
  DRAW L25c names its five "target opponent may draw" cards as a record error. Every row keeps
  one shape; the `delete_with` rows are unchanged (`out/scan-wip2.txt`). No fact moves.

- **The docs say what is true**: DEATH L4's example is Caldera Breaker, a card of the row
  (Brokers Hideout is MANA L4's); A2's heading keeps L59 and its count is given as measured now;
  CR 702.52a is quoted whole; A1 and A2 name the two facts the review found reading against the
  text, Tunnel of Love's `own_condition` and Snowfall's `optional`, and the backlog holds them
  with DRAW L53's three cards (`out/probe-fix4-head.txt`; no number reads those facts there).
