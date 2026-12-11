"""The legacy departures: every place a link module's reading departs from the
terms record, kept by name until the table step deletes them one by one.

Slice 2: card draw. The card-draw links (``links.draws``) read their
condition, option, decider, resolving-cost and exclusive-outcome facts off
the record through ``links.terms``' views (:func:`terms.conditional`,
:func:`terms.own_condition`, :func:`terms.cast_elsewhere`,
:func:`terms.optional`, :func:`terms.decided`, :func:`terms.creatures_given`,
:func:`terms.outcomes`; the design's §4.3). Those views are literal and
family-neutral: each says what the record says and holds no card-draw rule.
Each place card draw's reading before slice 2 departed from them is ONE row
of :data:`DRAW` (29 rows as built): its flag (the departure census's,
``~/mtg/tuner-work/cause-graph/impact/terms-1/flags.py``, a letter added
where one census flag is several shapes: L10 to L10d, L12b, L19b, L20b,
L25b, L45b; L9b is the design's L9 activation-restriction gate, L5 its
exclusive outcomes), the facts it turns, its predicate (``applies``, code
here, one shape), a one-line reason, the Commander-legal cards whose links
it changes (``cards``: removing the row alone changes a fact of a link of
theirs, measured by ``impact/terms-2-fix1/shadow.py``), what blocks its
deletion (``blocked_by``: a gap in the record or the link's key, seven rows)
and the rows it must be deleted with or after (``delete_with``, six rows:
deleting it alone would give a fact that is neither card draw's reading nor
the record's; :func:`deleted_with`).
A row says what card draw read in place of the record for its facts
(``reads``: the record rewritten), or a value it set (``sets``), or (L2) a
count-once word it adds to a finished link (``words``). :func:`draw_facts`
derives each fact from the record as every row whose predicate holds and
that names the fact rewrites it, then applies the rows' values in table
order; :func:`draw_outcomes` reads ``branch`` the same way. With
:data:`DRAW` empty, the facts the views derive are the literal views' alone
(on the Commander-legal pool, 1,055 field differences from the table's on
771 cards, every one named by a row). Two departures from the record live
outside the table, by design until their own slices (measured by patching
each away, ``impact/terms-2-fix2/outside.py``): a search's ``branch`` taken
from the put that decides where its card goes
(``draws._deciding_put_branch``, the census's L35: 2 links' ``branch`` and
1 card's link count, on Distant Memories, Loyal Inventor and Scholar of New
Horizons; since either/or outcomes' S2 its test is ``outcomes.decides``,
which the mana searches share and which moved no card-draw link), and an
activation cost's creature in ``sacrifices``, the use
facts' (``deaths.unit_use_facts``, the removal slice's: 65 links on 63
cards). Every other departure is a row.

Slice 3: mana. The mana links (``links.mana``) read ``conditional``,
``own_condition``, ``cast_elsewhere``, ``optional``, ``opponent_pays``
(:func:`terms.decided`) and the resolving part of ``sacrifices`` off the same
literal views at the key of the instruction each is built from (a keyword's
own link, firebending's, at its keyword's record); :func:`mana_facts` applies
:data:`MANA` (29 rows as built) as :func:`draw_facts` applies :data:`DRAW`, its rows
read on a :class:`ManaRead`. A flag is the census's where it filed the shape
for mana (L4, L7 to L7c, L12, L19, L21, L25, L27, L29, L31, L39, L42, L44,
L48), with a letter added where one census flag is several shapes (L7d to
L7g: the census's L7, the chain walk's "other" verdict, is five shapes, one
row each; on the 53 other cards the walk reads "other" the record already
reads the link conditional, so no row stands for them; L7h: the census's
L7b turns ``opponent_pays`` apart from the condition), the census's
card-draw flag where mana departs the same way (L10, L45), the design's L5
for a flip read as a condition, and a new number where the census compared
no such fact (``optional``: L55, L57 to L59; a grant's own condition: L56).
Each row's ``cards`` and the table's exhaustiveness are measured by
``impact/terms-3/shadow.py`` (run again on the split rows,
``impact/terms-3-fix1/``): with :data:`MANA` empty, 170 field differences
from the table's on 126 Commander-legal cards' 3,668 mana links, every one
named by a row whose removal alone moves it, one of them by two (Oath of
Lieges's count-once word "a condition": L7f set the condition it needs, L25
dropped the ``opponent_pays`` that would withhold it; L7f was deleted by record
fixes, part three, the record holding that condition); its pair scan,
``impact/terms-3/pairscan.py``.
No row of one table turns a link of the other family (each family reads its
own table). Outside :data:`MANA` (counts on the Commander-legal
pool, ``impact/terms-3/outside.py``): an activation cost's creatures in
``sacrifices`` (``deaths.creatures_sacrificed``, a use fact ``mana`` adds to
the record's resolving ones, as card draw's: 24 links on 24 cards, measured
by patching it away); the lands a use takes (``ManaLink.lands_lost``), the
owner of a land the record also holds as a payment (15 links on 15 cards:
Springbloom Druid's "you may sacrifice a land. If you do", Harrow's
additional cost, Knight of the Reliquary's activation cost), which no fact
:data:`MANA_DERIVED` names reads as a cost, so the mana number subtracts it
once and a table step that prices a land by supply reads one of the two,
never both; a search's ``branch``, ``conditional`` and ``own_condition``
read at the put that decides where its land goes, where that put's outcomes
decide the search's (``mana._deciding_put``, ``mana._decided_facts``;
either/or outcomes' S2, as card draw's L35: 5 links on 5 cards of the whole
bulk, the condition not taken where it asks what was revealed: Archdruid's
Charm); and the facts the record does not hold, read in ``mana`` as
before: who receives (``whose`` other than yours on 137 links, 32 of them a
token's; ``chosen`` on 42), how much (``amount`` ``None`` on 279: counted,
open or not parsed; ``counts`` on 40), what the mana pays for
(``restricted``, 200), how long it lasts (``lasts`` past a step, 50), when
it starts and stops (``delay`` 1, ``temporary`` 4), what a use asks
(``mana_in`` on 577, ``spends`` on 87) and the count-once words of its cost,
delivery and amount (``deaths.ability_blockers``, ``deaths.delivery_blockers``,
``mana._link_words``). Two kinds of them are no settled design, by the
verification of slice 3's fix round 1 (``drafts/verify-terms-3-fix1.md``;
both older than the slice, neither moved by it, both in the backlog): a use's
mana (``mana_in``), ``spends`` and the activation cost's creatures are costs
the record also holds as payments, the same trap as ``lands_lost``: the mana
number reads the link's fact and never the record's, and the four are to be
settled together before a number reads the record's payments (on 23 of the 24
creature links the counts agree; Springjack Pasture's "Sacrifice X Goats" is
3 on the link and has no count in the record); ``whose`` is read by the
shared read of an instruction's player (ADR-0070's amendment "who receives
the land, the token or the mana"). The
chain walk (``mana._chain_gate``) stays in ``mana``: ``delay`` reads it. The
derived facts read it only through rows:
its verdict in L7 to L7h but L7d, L7e and L7g
(deleted by the table step's C4, A3 and C1; as built also in L4, which its
C5 deleted), the wrappers it reads in L7 (as built also in L7f, which
record fixes, part three deleted, in L7d and L7g, which the table step's C4
and C1 deleted, and in L55, L58 and L58b, which its A2 deleted); L7 and L7b,
the last rows reading them, went with record fixes, part five, fixes 5 and
8, and ``ManaRead`` carries neither since.

Slice 4: removal. The leave and death links (``links.deaths``, every
builder: an instruction or cost leaf, a made object, a planeswalker or battle
damaged, the legend rule, a clause phase left unparsed, a static or handed-out
toughness reduction, a keyword's or a rule's own sacrifice) read
``conditional``, ``own_condition``, ``cast_elsewhere``, ``certain`` (the
record's :func:`terms.decided` turned over, on a route that is certain at
all) and the resolving part of ``sacrifices`` (:func:`terms.creatures_given`)
(as built also ``random_modes``, which retired with either/or outcomes' S3: a
mode chosen at random is the link's ``branch``) off the literal views at the key of
the instruction each is built from (a keyword's at its keyword's record, a
token's keyword at the instruction that makes the token, a Saga's at its
rule's); :func:`death_facts` applies :data:`DEATH` (30 rows as built) on a
:class:`DeathRead` as :func:`mana_facts` applies :data:`MANA`. A flag is the
census's where it filed the shape for removal (L3, L4, L8, L12, L13, L15 to
L17, L25 to L28, L32, L36, L37, L43, L48; the design's L5), with a letter
added where one census flag is several shapes (L8b to L8e: the census's L8,
``deaths._conditional``'s private exemptions, is five, L8c and L8e the two
shapes of its "instead" exemption; L16b to L16d; L17b and L17c, the
punisher sacrifice another player's option or the controller's own),
and a new number where the census filed the shape under another flag (L61,
L62; L60, a use row; L28b, the census's L28 where the condition is the
ability's own). A row's ``cards`` counts every card the bulk holds whose links
it changes (35,454 cards, one an oracle id, Commander-legal or not: the tuner
also serves Brawl, Historic Brawl and Competitive Brawl, so the proofs run over
the whole bulk since slice 4's first fix round, which found Outfitted Jouster's
link, legal in Historic and Competitive Brawl, moved with no row; the
Commander-legal counts stated before it differ on L3, L4, L5, L12, L15, L16,
L36, L48 and L60, and L28b turns no Commander-legal card). With :data:`DEATH`
empty, the facts the views derive are the literal views' alone (668 field
differences from the table's on 291 cards' 13,626 leave links, every one
named by a row whose removal alone moves it, each row's removal alone moving
exactly its ``cards``: ``impact/review-terms-4/scan.py --all``, run in
``impact/terms-4-fix1/``); its pair scan in the same run (two rows to delete
with another: L48 with L27, L17b with L25). The
count-once whitelist's cost reads, which the card-draw and mana links share
(``deaths.ability_blockers``, ``deaths.unit_use_facts``), read the record of
the card's own activated ability (``deaths.use_record_facts``): its measured
supplies (``spends``, :func:`terms.supplies_spent`: no departure for the
removal and card-draw links) and its unmeasured payments, in the whitelist's
words (:func:`terms.unmeasured_costs`), with :data:`USES` (2 rows, each naming
the families it turns: L30 the mana number's lands of any land type, 1 card;
L60 a cost leaf phase could not parse, 13 cards across the three families;
:func:`use_facts`, which puts a row's word in its cost leaf's place among the
record's, so the words and their order are the whitelist's on all 26,024
activated-ability readings of the bulk, ``impact/terms-4-fix1/wordsorder.py``).
No row of one table turns a link of another family but the :data:`USES` rows
(``impact/terms-4/usescan.py``: 2,578 trees with links of two or more
families). Outside the tables (counts on the Commander-legal
pool, ``impact/terms-4/outside.py``), each with its one owner: an activation
cost's creatures (``deaths.creatures_sacrificed``, the use fact, read by the
removal, card-draw and mana numbers; the record's plain-creature payments,
:func:`terms.creatures_paid`, are the other side and no number reads them:
they agree on 12,111 of 12,256 activated abilities and differ on 145 abilities
of 140 cards, carried by 199 leave, 15 card-draw and 8 mana links: a sacrifice
named by a type or quality the use fact counts, an X or "any number" count, an
untyped filter the record files as a plain creature); a loyalty ability's cost
(``DeathLink.loyalty``, ``deaths.ability_cost``, the owner: the record holds a
minus ability's payment and nothing for a plus or zero one; a -X is -1 on the
link and no count in the record, 15 links on 9 cards); the whitelist's "a
condition" for an ability's own condition (``deaths._condition_blockers``, on
the ability, where the record files that condition on each instruction,
and not reading a label chosen as the permanent entered, which the record
files as a free choice: 4,072 abilities on 3,550 cards); the restriction,
event, limit, card and delivery words (use facts, the design check's change
2); the card-draw and mana links' ``random_modes`` (the use facts', 3
card-draw links on 3 cards); another player's decision on a route that is not
certain (damage, fight, shrink, loyalty, defense: ``certain`` is False there
whatever it is, 8 link builds on 5 cards); and an exclusive outcome no number
reads (an "instead", a die's row, a vote, an "if not", labels, an
"otherwise" the link reads as no condition: 219 link builds; the link carries
it as ``branch`` since either/or outcomes' S0, ``legacy.branches``, which the
removal and mana numbers weigh for a die, an "otherwise", a vote and a coin
flip since S4 to S7, ``impact.WEIGHED``; an "instead" and an "if not" not
yet).

The table step deletes the rows, one decision at a time; the slices above
describe the tables as built. Phase A deletes or splits rows with no per-card
number moving on any card the bulk holds (35,454): A1, whose a condition is
is read for no value (the owner's ruling "one value for every condition":
the link facts ``own_condition`` and ``gives_up`` stay as facts, nothing reads
them for a value), deleted DRAW L9b, L53, L41 and L54 and DEATH L8d and L36;
A2, an option is no condition (the same ruling: "A choice the controller
makes ("you may") is NOT a condition"), deleted DRAW L10b and L10d and MANA L55,
L57, L58 and L58b (it kept L59: :data:`MANA`'s row says why); A3, a condition
the counted cast or its sentence settles (the record's place for a condition,
the amendment "a condition is read where the text puts it", and its counted
cast), deleted DRAW L34, MANA
L7e and DEATH L26, L61 and L62; A4, piles are certain (the owner's ruling of
2026-12-04: :func:`terms.decided` reads no pile's splitter), deleted DEATH
L37; A5 split the rows that held two shapes, deleting none: DRAW L25 into
L25 (another player's "may") and L25c (the "may" of a player who may be the
controller: each player, either player, a player the controller picks, the
controller of an object the ability names; :data:`MAY_BE_YOU`, which since
the phase's fix round 1 holds that controller too, as the decider design's
rule 4 reads it), DEATH L25 and L43 likewise (L25c, L43c; any player's "may"
stays with another player's, the design's rule 3), and DEATH L4 into L4 (a
"when you do" after a mandatory instruction) and L4x (after an optional
action of the controller's). L25c and L43c are blocked by the undecided
decider (as L25b), and DEATH L17b is now deleted with L25 and L25c. DEATH
L25 was blocked by its one card's decider the record named another player
(Chain of Vapor); the table step's B1-0 d named that permanent's controller,
the card went to L25c, and L25, turning no fact on any card, was deleted
(L17b is now deleted with L25c alone). DRAW L25 is blocked by nothing since
main's fix of who gains (ADR-0070's amendment "who gains: the trigger's
player and the defending player": Harbor Guardian's and Sibilant Spirit's
"defending player may draw a card" read as the defending player's draw).
The table step's B1-3 turned the share on (ADR-0070's amendment "the table
step, B1-3: the share, turned on"): each family reads the record on the share
of the player its link is counted for (card draw by who gains,
``draws.counted_share``; mana by who receives, ``mana.counted_share``; removal
by the side asked, ``impact.side_share``, the removal and wipe rows on another
player's), so a decider who may be the controller and is the instruction's own
player is the controller's own option on the controller's share and another
player's decision on another's (:func:`terms.resolved`). It deleted the rows
that read such a decider as the controller's on every share: DRAW L25c, L25b
and L49, MANA L25, DEATH L25c and L43c. DRAW L20 no longer undoes L43 and
DEATH L17b no longer undoes L25c (their ``delete_with`` went), and DRAW L43
turns 10 cards (13 before). A removal row's ``cards`` counts a card whose
links it changes on any share's build: DEATH L17b turns Pillar Tombs of Aku
on the controller's share only (2 cards; a scan of the build with no share
counts 1). (The tables' counts are stated once, after phase C below.) An
"unless" of the controller of an object the ability names is that player's
option like any other (CR 118.12a), so it reads on the share too (Crystal
Shard's "unless its controller pays {1}" on the controller's share: the
controller's own option, no row).

Phase C deletes the rows the owner has ruled on, each moving per-card numbers,
from the smallest effect up; its part one: C1, a condition gates what its
sentence says (the amendment "a condition is read where the text puts it"),
deleted MANA L7g (Recross the Paths's land, no longer under the clash's "if
you win", which gates the return alone); C2, the controller's own "you may" is
no condition (the ruling "one value for every condition"), deleted nothing:
DEATH L17c's one mover, Devouring Sugarmaw, would read a creature of yours
sacrificed at every upkeep, which its text does not support, so the row stays,
blocked by the link's missing narrowing (its ``blocked_by``); C4, a free
decline is no condition (the amendment "a condition is read where the text
puts it", fix round 1), deleted MANA L7d (Vaan, Street Thief's Treasure and
Kellan, the Kid's land after the controller's own "you may cast" declined);
C7, a static's or a granted trigger's own condition on a state of the game is
a condition (the same ruling, "a state of the game"), deleted MANA L39 (Guild
Artisan's granted "if no opponent has more life than that player") and split
DEATH L32 by what the static's condition asks, deleting the state of the game
(Precipitous Drop's dungeon, Patriarch's Desire's threshold, five Djinns'
most common colour) and keeping L32b, a condition on what the creature it
applies to is (Gift of Fangs's "as long as it's a Vampire. Otherwise",
blocked: ``DeathLink.narrowed`` reads the same text), and L32c, a condition on
whose turn it is (Vibrating Sphere's "During turns other than yours", which no
ruling yet reads as a condition: the owner's rulings make an activation
restriction on timing none); C8, a mode chosen as the permanent enters is a
free choice (the ruling of 2026-12-04), deleted DRAW L12 and MANA L12 and the
Sieges' and Phenomenon Investigators's DEATH L12, keeping DEATH L12c for a
label another player chooses in the ability itself (Feed the Machine's "target
opponent chooses self or others"), which the record files as the
controller's mode (blocked); C9, the legend rule's link reads the copy's
terms (the ruling "one value for every condition"), deleted DEATH L15. The
tables now: :data:`DRAW` 22 rows (eight blocked), :data:`MANA` 20,
:data:`DEATH` 26 (seventeen blocked), :data:`USES` 2. Its fix round 1 split
L32d out of the deleted state shape: an "instead" upgrade's condition
(Precipitous Drop's "-5/-5 instead as long as you've completed a dungeon"),
which the removal number, taking the better link and weighing no "instead",
would read as if the dungeon were never completed, so it reads no condition
until the number weighs one (blocked). The tables then (without B1-3's deletions above):
:data:`DRAW` 22 rows (eight blocked), :data:`MANA` 20, :data:`DEATH` 27
(eighteen blocked), :data:`USES` 2.

Phase C, part two: C-G53, a level, a station tier or "Solved" is a condition
for now (the owner's ruling of 2026-12-04: the ability waits on a payment
made earlier that the numbers do not price), deleted DRAW L31 and MANA L31
(Enclave Cryptologist's "LEVEL 3+ ... {T}: Draw a card", Hearthhull, the
Worldseed's "2+ | {1}, {T}, Sacrifice a land: Draw two cards", Case of the
Stashed Skeleton's "Solved — {1}{B}, Sacrifice this Case: Search your
library", Joraga Treespeaker's "LEVEL 1-4 ... {T}: Add {G}{G}"). The tables
now: :data:`DRAW` 21 rows (eight blocked), :data:`MANA` 19, :data:`DEATH` 27
(eighteen blocked), :data:`USES` 2. C11, a stated condition the recovery
stage marks is a condition (the ruling "one value for every condition"),
deleted DRAW L33 for a limit the typed ability lacks (Holistic Wisdom's
"Return target card from your graveyard to your hand if it shares a card
type with the card exiled this way") and kept L33b for the mark on the arm
after a parked "Otherwise" (Candles of Leng's "Otherwise, draw a card":
blocked, the record holding no outcome for it); it deleted DEATH L16 for a
clause phase left unparsed whose record holds a condition or another
player's decision (Arcum's Whistle's "destroy it if it didn't attack this
turn", Giant Albatross's "unless its controller pays 2 life", My Forces Are
Innumerable's opponents' "they may sacrifice") and kept, each
blocked, L16e (an "if you do" of the controller's own: Ib Halfheart, Goblin
Tactician's "sacrifice it. If you do") and L16g (damage to players read as
damage to every creature: Olórin's Searing Light, whose exile spell mastery
does not gate). The tables now: :data:`DRAW` 21 rows (nine blocked),
:data:`MANA` 19, :data:`DEATH` 28 (twenty blocked), :data:`USES` 2. C12,
what grants an ability: its condition is the ability's (the same ruling),
deleted DRAW L27, MANA L27 with MANA L56 and DEATH L27 for a granting
condition on a state of the game (threshold's "seven or more cards in your
graveyard", lieutenant's "As long as you control your commander", Mul Daya
Channelers's "As long as the top card of your library is a land card", a
level or a station tier), and split out, each blocked, L27b (a condition on
the granting card's own state: Kellan, Planar Trailblazer's "If Kellan is a
Scout"), L27c (on the target or the event: backup's "If that's another
creature") and L27d (on whose turn it is: Bello, Bard of the Brambles's
"During your turn"). The L48 rows, deleted with L27 until then, are deleted
alone. The tables now: :data:`DRAW` 23 rows (twelve blocked), :data:`MANA` 19
(twelve blocked), :data:`DEATH` 30 (twenty-three blocked), :data:`USES` 2.
Those are phase C's counts on their own; with B1-3's six deletions above, the
tables hold :data:`DRAW` 20 rows (ten blocked), :data:`MANA` 18 (eleven
blocked), :data:`DEATH` 28 (twenty-one blocked), :data:`USES` 2 (one blocked).

Phase C, part three: P1, a granting condition on the card's own state is an
ordinary condition (the owner's ruling of 2026-12-04) and so is a trigger's
own state condition (the ruling on a trigger's state condition), narrowed
DRAW L27b to a filter on the card its printed type meets (Kellan, Planar
Trailblazer's "If Kellan is a Scout") and MANA L27b, unchanged in what it
holds, to one naming a quality beside a plain form (Orochi Merge-Keeper's
"modified"; :func:`_a_quality`), narrowed DRAW L27d to a static's
whose-turn condition (Bello, Bard of the Brambles), and deleted DEATH L27b
and L27d, whose cards (Freewind Equenaut's "As long as this creature is
enchanted", Mirage Phalanx's soulbond pairing, Zurzoth, Chaos Rider's "if
it's not their turn") read the record's condition now, as do Doom Weaver's
and Tandem Lookout's pairing and Ascendant Spirit's "If this creature is an
Angel" in card draw. The tables now: :data:`DRAW` 23 rows (twelve blocked),
:data:`MANA` 19 (twelve blocked), :data:`DEATH` 28 (twenty-one blocked),
:data:`USES` 2.
P3, damage dealt to players and measured by creatures is no damage to
creatures (a misread older than phase C: ``deaths._recovered_link`` read a
parked clause naming each player and counting creatures as a sweep),
deleted DEATH L16g once its one card's misread link was gone (Olórin's
Searing Light's "deals damage to each opponent equal to the power of the
creature they exiled", as Mjölnir, Storm Hammer's and Searing Rays's). The
tables now: :data:`DRAW` 23 rows (twelve blocked), :data:`MANA` 19 (twelve
blocked), :data:`DEATH` 27 (twenty blocked), :data:`USES` 2.
P2, an activation restriction on a state is a condition in every number and
one on timing is none (the owner's ruling of 2026-12-04), gave the
restriction one owner and deleted DEATH L3, MANA L42 and MANA L21: the record
holds a restriction's parts that are a state (:func:`terms.restriction_parts`),
never a timing (:data:`terms.TIMING_RESTRICTIONS`: Desert's "Activate only
during the end of combat step", Lavinia, Foil to Conspiracy's "only during an
opponent's turn") nor an attack the numbers price
(:data:`terms.ATTACK_RESTRICTIONS`: boast, Ancient Hellkite's "only if this
creature is attacking"), and ``deaths._restriction_blockers`` adds no word for
a restriction the record holds open (its "a condition" word holds the use
once) nor for a timing or a priced attack. It split out DEATH L3b, blocked:
an "or" of the zones the ability works from, which the record holds open
where it settles one zone (Skyblade's Boon's "Activate only if Skyblade's
Boon is on the battlefield or in your graveyard"; no number moves either
way). The tables now: :data:`DRAW` 23 rows (twelve blocked), :data:`MANA` 17
(eleven blocked), :data:`DEATH` 27 (twenty blocked), :data:`USES` 2 (one
blocked).
Phase C, part four: C3, another player's choice reads the one value (the
ruling "one value for every condition"), deleted DRAW L25 for a gain on the
controller's share (Shakedown Heavy's "defending player may have you draw a
card") with L20b, DRAW L43 for an "if a player does / doesn't" (Browbeat's
"If no one does"), MANA L44 (Divert Disaster's "unless its controller pays
{2}. If they do") and DEATH L43 (Breaking Point's "If no one does"), and kept,
each blocked, L25d (a gain that is the deciding player's own, read on their
share: Harbor Guardian's "defending player may draw a card") and L43b (an
"otherwise" arm the card-draw number already weighs at the rest of the other
player's option: Zur's Weirding). C5, "Do X. When you do, Y" with X
mandatory is no condition (the owner's ruling of 2026-12-04), gave the
record's view the rows' reading (:func:`terms.reflexive_on_mandatory`: a
"when you do" after a mandatory instruction is no condition, an "if you do"
after one still is) and deleted MANA L4 and DEATH L4, which then turned
nothing (Brokers Hideout's "sacrifice it. When you do, search", Back for
More's "When you do, it fights"); DEATH L4x, after an optional action of the
controller's, stays for the slice on costs.
Costs, part one (ADR-0070's amendment "costs, part one: what a card makes its
controller give up on resolution"): item 2, a plain creature given up at the
controller's option is a cost on any unit (:func:`terms._priced_wait`), deleted
MANA L29 and L59 (the mana links' ``optional`` read off
:func:`terms.may_decline`); item 3, a mandatory "Do X. If you do, Y" whose X the
board prices is no condition (:func:`terms.paid_mandatory`), with the record's
errors on another player's choice fixed first (an "unless" makes the "if
they do" the payer's option; an instruction phase could not parse is a wait
the record cannot read; a player action's player is its target), and added
DRAW L63 and DEATH L63, blocked: such a cost on a repeating ability no link
fact caps by its supply (Dawn of a New Age's hope counters, Clockwork Hydra's
+1/+1 counters) keeps its condition; item 4, a plain creature a mandatory
instruction gives up before a "when you do" is carried on the link too (Tip
the Scales; not yet on the links of an activated or loyalty ability, whose
``sacrifices`` is the activation cost's alone: Minsc & Boo, Timeless Heroes's
-2), and DEATH L4x went: the
optional action it read as holding is a cost the board does not price, the
one condition value (Ambergris, Agent of Tyranny's whole hand, Gilded
Ambusher's nonland permanent).
Costs, part two (ADR-0070's amendment "costs, part two: a cost paid as an
ability resolves is priced as an activation cost is"): an option of the
controller's own whose every payment as it is done the board prices
(:func:`terms.priced_option`: the card itself, a discard, life, a land, cards
from a graveyard, untapped creatures, the card's own counters; not mana on a
trigger or a spell) is a cost, its supply on the links (``spends``,
``counter_uses``: :func:`terms.supplies_given`, :func:`terms.counters_given`),
what waits on giving up the card itself once (:func:`terms.ends_its_card`), and
an activated or loyalty ability's links carry its resolving creature beside the
cost's; DRAW L63 and DEATH L63, whose cost is now capped, were deleted.
Record fixes, part one (ADR-0070's amendment "record fixes, part one: a
delayed trigger's wait, a gift's delivery, hideaway's key"): fix 1, an "if [a
player] does" on the clause that creates a delayed triggered ability reaches
its body (``reads.gating_wrappers(..., delayed=True)``, :attr:`terms.After.
delayed`; CR 603.7a), deleted DRAW L45b and L20 (Horn of Plenty's delayed draw
waits on the casting player's payment; Compulsive Research's, Swallowed by
Leviathan's and Wesley Crusher, Starfleet Cadet's draws are no other player's
decision, the "unless" gating its own sentence) and added DRAW L64 and DEATH
L64, blocked: such a wait on the controller's own free option, on a mandatory
instruction or on one the record cannot read keeps the reading before (Lat-Nam's
Legacy; Hazoret's Favor, Junkyo Bell, Winter's Chill). Fix 2, gift's delivery
holds the gift cost, the controller's own optional additional cost (CR
702.174a, 702.174b; :data:`terms.KEYWORD_DELIVERIES`), deleted DRAW L19 and
MANA L19: an option of the controller's, no condition (the delivery is the
opponent's gain, which no number reads); DRAW L10c reads the keyword's "may"
only where the trigger that buys the instruction holds it (exploit, exert).
Fix 3, a hideaway's link reads its record at the card's linked play (CR
607.2a; ``reads.linked_exile_uses``, ``draws._play_link``): its condition and
option; every such condition is one the board cannot read, the one condition
value DRAW L19b gave by the verb, so no number moved, and L19b narrowed (16
cards to 4) to the links with no linked play the record reads (Evercoat
Ursine, The Dragon-Kami Reborn) or whose play's only gate is its own trigger's
event (Smuggler's Buggy, Watcher for Tomorrow).
Either/or outcomes, S5 and S7 (ADR-0070's amendment "either/or outcomes:
dice, "otherwise", votes and coin flips, weighed"): the record's view drops an
"otherwise" arm's flipped "if" where the record holds the outcome
(:func:`terms.weighed_otherwise`), so DRAW L5 turned nothing and was deleted;
the removal and mana numbers weigh a typed coin flip at its half, so MANA L5
turned nothing and was deleted and DEATH L5 was narrowed to an "if you win"
whose chance nobody knows (a clash's), 19 cards to 6; DEATH L16b stayed
(deleted by record fixes, part three, fix 8).
Their fix round 1: DEATH L5b holds a coin flip the record holds in part (an
outcome the text gives holding no instruction, ``terms.Outcome.missing``) at
removal's reading before S7, 2 cards; DEATH L5c holds an "otherwise" whose
"if" is an option on a trigger at a step of every player's turn at
removal's reading before S5 until the owner rules on such a decision, 1 card.
Record fixes, part two (ADR-0070's amendment "record fixes, part two: eight
one-card gaps in the record"): fix 1, a Ring-bearer chosen is a condition
(CR 701.54a; :data:`terms.MODE_AS_ENTERED` holds the chosen label alone, Call
of the Ring's choice its trigger's event, which DRAW L48 now also reads),
deleted DRAW L12b; fix 2, a label another player chooses in the ability is
their decision (``terms.Decider`` ``chooses``), deleted DEATH L12c; fix 3, a
guessed outcome is the guessing player's condition, deleted DRAW L28 and
DEATH L28; fix 4, an ability's own condition the record cannot place is
carried to its instructions (``terms._unplaced_held``), deleted DEATH L28b and
added DEATH L28c, blocked, for a static reduction under one (Tahngarth's
Rage); fix 5, the opponent who picked what a parked clause reaches decides it
(``reads.picked_by_an_opponent``), deleted DEATH L16d; fix 6, "its controller
may" is the controller of the object the ability targets
(``terms._Builder._object_controller``), deleted DEATH L17b and narrowed L17
to an object the parse names as the controller's own (Disorienting Choice);
fix 7, an "or" of the zones an ability works from is its zone fact
(``reads.is_zone_fact``), deleted DEATH L3b. Fix 8 (MANA L10) stopped: the
parse types "Put a land card from among them" and "You may put a land card
from among them" alike, so the record cannot take an option only from the
text without a ``misparsed_shapes`` row.
Its fix round 1: DEATH L17b is back, narrowed and blocked, to hold Pillar
Tombs of Aku at main's reading (a punisher sacrifice on a trigger at a step
of every player's turn whose decline removes the card itself,
``reads.declining_removes_its_card``) until the removal number reads the
card's own exit on another player's decline (the owner's ruling G67); MANA
L10 is deleted (the owner's ruling G69): the record's ``optional`` from
phase's ``up_to`` is right by the text on 17 of its 19 cards and wrong on
Cavalier of Thorns and Hit It! (no "may" in their text) until a
``misparsed_shapes`` row tells the two forms apart; no number reads it
there (``mana_impact.chooses``' floor is nothing for a land put onto the
battlefield), and L45 is deleted alone.
Either/or outcomes' S8 weighs an "instead" and an "if you don't" in the
removal and mana numbers: DEATH L8e went, its two cards whose groups the
numbers hold kept by DEATH L8f (blocked); L32d now waits on the record's
outcome for a static's "instead".
Five rulings built (ADR-0070's amendment "five rulings built"): DEATH L5c
went (G61: the "otherwise" an active player declines that ends Fraying Line is
the controller's own decline, never met on the use counted,
``terms._Builder._declined_once``), DEATH L17b went (G67: the card's own stay
ends at another player's decline, ``impact.own_stay``), and DRAW L64 went (G63:
a card shuffled from the hand is a discard's payment,
``supplies.from_hand_to_library``); DEATH L64's ``blocked_by`` no longer names
Lat-Nam's Legacy. Its follow-ups changed no row: the removal row's floor in events
reads ``outcomes.never`` (G64), and a vote whose every outcome removes is never
"never" for a row's label (G76).
The table step's C13, part one (an optional trigger is no count-once
reason): a word row reads the records its link was read at (S0); DRAW L2 is
narrowed to nine families, L2a to L2i, held by structure on the option as the
table read it before (``tabled_option``), L2a to L2c ruled (G72), L2h reading
the condition value (G73); DRAW L10, L45, L10c and MANA L45 went (S2, S3 and
S5, exploit's and exert's give-up a cost in the record, G44, G74).
Small fixes, part one: DRAW L2h went, its word ("a condition", G73) given by
the shared whitelist to every Equipment's trigger on its equipped creature,
with a "may" or without, in the three numbers
(``deaths.waits_for_its_carrier``).
A free "you may" and what waits on it (ADR-0070's amendment of that name, G62):
the record holds a give-up of the controller's as a payment
(``terms._action_what``) and reads a wait on their own free option as no
condition (``terms.free_choice``); DEATH L64 and L16e lost their free-option
part (2 and 3 cards, blocked); the card itself exiled from a graveyard is the
card given up (G81) and a discard or life of a player who may be the
controller is priced on their share (G82); DRAW L2j holds, blocked, a free
option that needs an object of the controller's no input measures (G84:
Lynde, Cheerful Tormentor, once).
Record fixes, part three (ADR-0070's amendment "record fixes, part three: one
owner per text, and four one-card gaps"): a condition whose words a link fact
reads is marked in the record with that fact (:attr:`terms.Condition.read_as`,
by one shared read each) and a link that carries the fact reads no condition
there (:func:`terms.carried`), which deleted DEATH L8 (``x_needed``), L8b
(``narrowed``) and L13 (``creature``: a condition every creature the target
can be meets) and MANA L7c (``delay``); the record holds a target only some
games hold as a condition of every instruction (CR 603.3d), deleting MANA L7f;
an ability an instruction hands out waits on what that instruction waits on
(``terms._Builder._carry_granting_waits``), leaving MANA L7 one card, held
(Canoptek Wraith's "Then search"); a clause phase parks as what each object's
coin does is one side of that coin, a half (``reads.parked_flip_outcome``),
deleting DEATH L16b. By the coordinator's ruling G91 a static reduction's
check of the creature it applies to is what the creature it takes has to be
(``deaths._recipient_narrowing`` over ``reads.recipient_check``, marked
``narrowed``), deleting DEATH L32b; MANA L7 keeps Canoptek Wraith by G92.
Costs, part three: no row moved; an activation cost the card supplies
itself (a delay), its own return to hand, exert, a card exiled from the hand
and a plain creature exiled are priced by the count-once whitelist the
record's payments read (``supplies.cost_blockers``), USES L30 and L60 kept.
Record fixes, part four (ADR-0070's amendment "record fixes, part four:
outcomes the record lacked, deciders it could not name, and granting
conditions"): a clause phase parks as "Otherwise" after an "if" sentence
whose condition it drops is one "otherwise" outcome
(``reads.parked_otherwise_weighed``), narrowing DRAW L33b to the parked
"Otherwise"s the record holds no outcome for (a step both arms share, a
player's option, a die or a parked clause before it); an "instead" that
changes only an amount its one typed instruction does is the amount's
(``reads.instead_sizes_alone``, :attr:`terms.Condition.read_as` ``amount``),
deleting DEATH L8c; a static's "instead" is one outcome
(``reads.static_arms``), deleting DEATH L32d; a parked "Otherwise" after a
coin flip typed with one outcome is the flip's other side
(``reads.parked_flip_otherwise``), narrowing DEATH L5b to Crooked Scales;
the opponents who took an option decide the amount it counts
(``reads.counted_takers``), deleting MANA L7h (L7b stays, blocked on the
mana number's reading of another player's decision and a per-opponent
count); "that player controls" under "for each opponent", written as yours
before "its controller may", is rewritten by a ``misparsed_shapes`` row,
deleting DEATH L17; card draw reads the shared
``reads.once_with_its_removal``, deleting DRAW L2f; and a granting
condition the controller's own pick or the counted event settles is
settled in the record (``reads.met_by_own_pick``,
``reads.met_by_its_own_event``), deleting DRAW, MANA and DEATH L27c.

Slice 5: the token links. The body links (``links.bodies``) read
``conditional``, ``own_condition``, ``cast_elsewhere``, ``optional``
(:func:`terms.optional`), ``opponent_decides`` (:func:`terms.decided`), the
resolving part of ``sacrifices`` (:func:`terms.creatures_given`) and
``branch`` (:func:`branches`) off the literal views at the key of the
instruction that makes the token (the walk ``bodies.body_links`` takes: an
instruction of one of the card's own units, a keyword's own trigger among
them, each found by ``terms.site``), read on the controller's share, whose
tokens a body link counts (on every body link of the bulk the record reads
the same on either share). The token count (``impact.bodies``) reads none of
them yet: :func:`body_facts` applies :data:`BODY` (27 rows then, L1a to L1aa: the
census's L1, "bodies reads no terms", one letter a shape) on a
:class:`BodyRead`, and every row turns its shape back to
:data:`NO_BODY_TERMS`, split by the ruling the next slice applies to it
(the comment above each row). With :data:`BODY` empty, 723 field
differences on 482 cards' 3,063 body links (``conditional`` 428,
``own_condition`` 152, ``optional`` 46, ``opponent_decides`` 11,
``cast_elsewhere`` 2, ``sacrifices`` 2, ``branch`` 82), every one turned by
a row whose removal alone moves it, each row's removal alone moving exactly
its ``cards`` (the kit's table scan with :data:`BODY` added,
``impact/terms-5-tokens/tablescan5.py``); its pair scan finds two rows to
delete with another (L1d with L1c: 4 links; L1c with L1z: 1 link, Coiling
Rebirth). No row of another table turns
a body link, :data:`USES` included, and no :data:`BODY` row turns a link of
another family. No body link of the bulk is loose. Outside :data:`BODY`
(counts over the whole bulk, ``impact/terms-5-tokens/outside.py``), each
with its one owner: how many tokens a use makes (``BodyLink.count``; the
record holds no amount: ``None``, an X or a count, on 355 links of 345
cards); the delivery and use facts a body link shares with a death link
(``deaths.unit_delivery``, ``reads.unit_repeats``, with the removal links'
``deaths.goes_once_with_its_card`` and ``reads.triggers_once_an_object``
since the token count's slice 4, ``deaths.event_facts``:
a step on 229 links, landfall 28, a rate event 32, the card's own combat
41, summoning sickness 211, an ability that works only from the graveyard
46; ``deaths.ability_cost``: a loyalty cost on 115 links, 61 of them a
minus, X shards 9, a boast's attack 3; ``deaths.ability_mana`` 571; a use
rate's kind 447), the link's own facts, where the record holds an
activated ability's payments (517 links) and the zone fact of a graveyard
ability, which no derived fact reads, as for the removal links; exert kept
as a cost (``deaths.ability_use_kind(exert_is_cost=True)``, 3 links: the
coordinator's G88, "which rate", keeps the token count's reading); the
token's own stay (a leave link of the same unit that takes only the tokens
it made, ``DeathLink.tokens_only``: 117 links on 116 cards), the removal
links'; the route that skips summoning sickness (``impact.wait_routes`` on
``sick`` with ``skip_wait``, ``deaths.wait_skipped_by``: 3 links), a
condition the number makes for itself at the one condition value that
``terms.NUMBERS_OWN_CONDITIONS`` does not list (the backlog); a mode chosen
at random as a use fact (``deaths.event_facts``' ``random_modes``, 1 link,
not on ``BodyLink``: the record's ``random`` outcome is the link's
``branch``, L1q); and the record's own facts at the instruction that no
derived fact reads, its free choices (``Terms.choice``, 139 links) and the
payments on cast or resolution it gives up (64 links: the views read them
for ``optional`` and the wait); an activated ability's own cost creatures
(``deaths.creatures_sacrificed``, the use fact the other families add to
their ``sacrifices``: 18 body links on 17 cards; ``BodyLink.sacrifices`` was
the resolving part alone, and adds them since the token count's slice 5, as
the other families do). Two shapes the rulings hold have no row: a
trigger's event written as a condition (the L48 shape, 7 links on 7 cards:
the record reads no condition for the event,
:data:`terms.TRIGGER_EVENT_CONDITIONS`; 2 of them, D-7 Battle Cruiser's and
Type-03 Borg Vessel's, carry a station tier of their own under L1c) and an
Equipment's trigger on its carrier (``deaths.waits_for_its_carrier``, 19
links on 18 cards: no condition in the record for the carrier, the
count-once whitelist's word in the other numbers; 6 of them carry conditions
of their own under L1c, L1e, L1w or L1y: Andúril, Flame of the West,
Avacyn's Collar, Fishing Gear, Fishing Pole, Gisa's Favorite Shovel,
Slayer's Plate). The record and the token count agree on the event and the
carrier (no term), so nothing departs; the rulings that hold them (G48: an
event's qualifier keeps the condition value; G51 and G73: an Equipment's
carried ability and its own trigger on its carrier) give a condition neither
reads, which the next slice adds as rows on the predicates the other tables
already hold (:func:`_event_condition` with :func:`_event_as_intervening`, the other
tables' L48; ``deaths.waits_for_its_carrier``), not by deleting one.
Its fix round 1 (on main 6f9ac633, where record fixes, part four gave the
Tempt with Reflections and Tempt with Vengeance "For each opponent who
does" links a decider, so L1h turns 7 links): L1a is unblocked (reading the
trigger's condition is G46's prerequisite) and goes with L1c; L1e split into
L1e, L1v (the card itself, blocked), L1w (another player's sacrifice) and L1x
(a dropped "up to", blocked); L1f into L1f and L1y (an "if you don't", a
free decline the view misses, blocked); L1z (a condition another family's
link fact owns, blocked) split off L1c. Its fix round 2: L1z is a check of
what the caster aims or pays by structure (five links from L1c; L1c is now
deleted with L1z), L1aa (a first clause's condition carried onto a token
with none of its own: Springheart Nantuko, blocked) split off L1c, and
Valentin, Dean of the Vein's wait moved from L1f to L1d.
Record fixes, part five (ADR-0070's amendment "record fixes, part five:
whose turn, whose gain, and six more one-card gaps"): a static's condition
on whose turn it is is settled in the record (the coordinator's G96,
``reads.names_whose_turn_only``), deleting DEATH L32c and DRAW L27d; another
player's "may" on a gain that is that player's own reads on
their share as their own option (:func:`terms.resolved`'s ``gains``),
deleting DRAW L25d; the "otherwise" of another player's option is no
decider of its arm apart (:func:`terms.decided`), deleting DRAW L43b; a
type the card prints is met (``reads.met_by_its_printed_type``), deleting
DRAW L27b and narrowing MANA L27b to Orochi Merge-Keeper's quality; an
instruction acting on what a waiting clause made waits on that wait
(``terms._Builder._carry_result_waits``), deleting MANA L7 and narrowing
DRAW L2e to an unmeasured give-up, held with the new DRAW L65; a cast's own
constraint and alternative cost are read (``terms._Builder._cast_terms``,
:func:`terms.own_cost_paid`), narrowing DRAW L2g to a pool of exiled cards;
a punisher sacrifice naming no creature reads the record, narrowing DEATH
L17c; the mana number reads ``opponent_pays`` at the one condition value,
deleting MANA L7b. DRAW L2e and L65 hold Ardent Dustspeaker and Neera,
Wild Mage by the coordinator's G97 and G98, DEATH L17c Devouring Sugarmaw by
G99.
The token count, slice 0 (ADR-0070's amendment "the token count, slice 0:
the machinery, and the rows that move nothing"): ``impact.bodies`` reads a
body link's facts through the pieces the other numbers share (a chance at
the one condition value, the count-once ceiling on the word "a condition"
alone, ``BodyLink.unpriced``, the weighed outcomes, an "instead" upgrade,
an arm held, the creatures given up priced by supply), every fact still
turned back by :data:`BODY` where a number would move; L1i (an option),
L1k (a creature given up as it resolves), L1m (an "if you don't"), L1r (a
label) and L1s (an "if you win") are deleted, no number moving with them
gone, and L1my keeps L1m on L1y's three links, blocked with L1y (deleted
with it).
Record fixes, part six (ADR-0070's amendment "record fixes, part six: a
misread exile, a ruled cost, and six more one-card gaps"): a carried give-up
G72's words do not name reads the record's condition (G98 as revised),
narrowing DRAW L2e and L65 to Ardent Dustspeaker; a hideaway's linked play in
a trigger reads that trigger's event as a condition
(:func:`terms.gated_by_its_trigger`), narrowing DRAW L19b to the plays the
record does not link; ``misparsed_shapes`` writes a mass verb's "instead"
typed as its one-object form as the mass verb, deleting DEATH L8f; the
shared clause grammar reads Ion Storm's counter removal
(``supplies.unparsed_cost_read``) and ``misparsed_shapes`` writes the
grandeur cards' cut names whole, narrowing USES L60 to seven cards legal
nowhere, with Soul Diviner's list fragments split off as L60b.
The token count, slice 1 (ADR-0070's amendment "the token count, slice 1:
the small rows"): L1j is deleted (A3, with the owner's G70 for its reason:
a cast from a graveyard is never the cast the number counts, so Increasing
Devotion's "If this spell was cast from a graveyard, create ten of those
tokens instead" never comes); L48 is added, the other tables' row on their
predicate and reading (the owner's G48: an event's qualifier keeps the
condition value, a state written on a trigger is a condition), so the
token count reads a trigger's event written as a condition as the removal,
mana and card-draw numbers do (Mongrel Pack's "dies during combat", Haazda
Marshal's "and at least two other creatures attack", Xyris, the Writhing
Storm's "except the first one", Dark Depths' state trigger; on D-7 Battle
Cruiser and Type-03 Borg Vessel the EventTime is their station tier, a
condition by G53, which L1c holds on the granting static: one condition);
a body link on an Equipment's trigger on its carrier carries the word "a
condition" (``bodies._count_once_words`` over ``deaths.waits_for_its_carrier``,
the owner's G51 and G73), as the shared whitelist gives it the other
numbers: no row, a count-once word; L1b is deleted (the owner's G52: "An
activation restriction on a state is a condition in every number; one on
timing is none"; the record's restriction parts, ``terms.restriction_parts``,
hold no timing and no attack the cost prices, so Essence Anchor's "Activate
only during your turn and only if a card left your graveyard this turn"
reads its second part alone, a level or a station tier among them, G53);
L1e, L1w, L1f and L1g are deleted (the owner's G54, "Do X. If you do, Y"
with X mandatory a cost priced by its supply, "what the board cannot price
keeps the condition value", ONE-VALUE and COST): a sacrifice naming a
quality (Dreadfeast Demon), the card's own counters it does not enter with
(Fishing Pole), another player's sacrifice (a state of the game: Gisa's
Favorite Shovel), an option under a condition of its own (Wolf-Skull
Shaman's kinship), an option phase could not parse (Aether Refinery's
energy), each the one value; L1eg, split off L1e and held by the coordinator's
G105 (no condition), keeps Hofri Ghostforge's mandatory exile of the card
that died, a supply COST names as measured.
The token count, slice 2 (ADR-0070's amendment "the token count, slice 2:
the condition rows"): a held repeating maker has its repeating reading at
its own stated rate where the board measures none (``impact.repeat_reading``'s
``stated``: the owner's decision of 2026-12-08 builds no count-once reason
beyond a condition), no number moving with slice 1's table; L1a (a
trigger at every player's step, held whole), L1c (a condition the record
places), L1d (a payment the board does not price) and L1h (another player's
decision) are deleted (ONE-VALUE, COST: each at the one condition value);
L1z is read by the coordinator's G100 as revised:
an X its caster pays is the link's own fact (``bodies.BodyLink.x_needed``,
``terms.carried``), its use at the cast that pays it, a check of an
opposing target the one value, and the row holds only a check the
controller meets by picking their own object (no condition by G100); L1cn,
split off L1c, holds Currency Converter's two complementary "if"s at the
reading before (the coordinator's G103); L48's ``delete_with`` went with
L1c. Its fix round 1 (the owner's ruling of 2026-12-09, "Condition value,
no one-use cap"): the token count, alone of the four numbers, has no
count-once ceiling; a link that carries "a condition" reads the value on a
one-shot and the value times its stated-rate repeating reading on a
repeating maker (``impact.body_worth``: Georgiou, Terran Emperor 22.261 to
15.583 on Commander, not 5.785).
The token count, slice 3 (ADR-0070's amendment "the token count, slice 3:
the outcome rows"): L1l is deleted (R13 and either/or outcomes' S8: an
"instead" weighed, the arm its condition gives at the value and the one it
replaces at the rest; on a repeating maker the owner's G57 through
``impact.upgrade_worths``, the plain part in full and the add at the value,
whole: Conqueror's Pledge 6.865 to 8.336 and Skeletal Swarming 4.509 to
5.475 on Commander); L1lz, split off it and held with L1z, keeps Krothuss,
Lord of the Deep's "instead" off, whose condition L1z reads as none. L1n is
deleted (S5: an "otherwise", the arm its condition gives at the value and
the other at the rest; on a repeating maker the arm the condition does not
give at the rest of the value each use, the coordinator's G101: Faramir,
Prince of Ithilien 7.733 to 2.320); L1cn holds Currency Converter's
"otherwise" outcome beside its condition (G103). L1o, L1p and L1q are
deleted (S4: a die's row at the faces it covers, CR 706.1a: Swarming Goblins
2.580 to 1.376; G56: a coin flip at a half each flip, CR 705.1: Bottle of
Suleiman 0.834 to 0.417, Goblin Traprunner's three flips 0.712 to 1.068; S3:
a mode chosen at random at its share, Cult of Skaro 0.712 to 0.178); L1pn,
split off L1p and held by the coordinator's G102, keeps a flip the record
holds no share for at the reading before (Mirror March, Flock of Rabid
Sheep). An "if you win" no flip gives (Side to Side's arm-wrestle, legal
nowhere) still reads whole: the token count weighs no "won".
Record fixes, part seven (ADR-0070's amendment "record fixes, part seven: a
recovered discard, a keyrune's animation, a Goblin given up, and the facts
logged known wrong"): card draw reads a parked discard of a count its clause
states (``recovery.parked_discard``; L2d's W4 skips it, no card leaving); a
noncreature's own combat trigger carries its animation (``deaths.animated_by``;
L2i and W9 deleted); the trigger's own object given up is priced
(``event_object``; L16e narrowed to two cards). Its fix round 1 (the
coordinator's G110) reads a parked discard under an "unless" whose escape is
a condition as the "otherwise" of that escape (``reads.exclusive_arms``, the
gain read in each arm, ``draws._in_each_arm``), and one whose escape is a
check of the cost's own pick as met (``recovery.escaped_discard``): L2d
narrowed to three cards. Its fix round 2 (G110 as revised) reads an escape
that is the controller's own payment as it resolves as declined, the discard
in full (the owner's G58: ``reads.UNLESS_DECLINED``), and holds a
condition's escape on a repeating ability at main's reading, card draw having
no path for the owner's G57 (:func:`drawn_escaped_discard`): L2d back to four
cards.
The tables as the code has them now: :data:`DRAW` 12 rows (ten
blocked), :data:`MANA` 2 (one blocked), :data:`DEATH` 8 (six
blocked), :data:`USES` 3 (two blocked), :data:`BODY` 13 (twelve blocked).

ADR-0070's amendment "a ruling reaches its reason, and the terms of an
instruction", sections "slice 2: card draw reads the record", "slice 3:
mana reads the record" and "slice 4: removal reads the record"; its
amendments "the table step, phase A", "the table step, phase C, part one",
"the table step, phase C, part two", "the table step, phase C, part
three" and "the table step, phase C, part four"; its amendments "costs, part
one: what a card makes its controller give up on resolution", "costs, part
two: a cost paid as an ability resolves is priced as an activation cost is"
"record fixes, part one: a delayed trigger's wait, a gift's delivery,
hideaway's key", "record fixes, part two: eight one-card gaps in the
record", "five rulings built: escape, the active player's decision, a
card's own exit, a label's never-outcome, a shuffled card", "an optional
trigger is no count-once reason", "a free "you may" and what waits on it",
"record fixes, part three: one owner per text, and four one-card gaps",
"record fixes, part four: outcomes the record lacked, deciders it could not
name, and granting conditions", "the token links read the record" and
"record fixes, part five: whose turn, whose gain, and six more one-card
gaps".
"""

from __future__ import annotations

import dataclasses
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, cast

from mtg_utils._analysis.links import terms as tm
from mtg_utils._analysis.links.outcomes import Branch
from mtg_utils._analysis.links.supplies import cost_word
from mtg_utils._card_ir.crosswalk.boosts import named_object
from mtg_utils._card_ir.crosswalk.reads import (
    MISSING,
    PARKED_OTHERWISE,
    TypedMirrorNode,
    condition_owned,
    controller_side,
    effect_targets,
    filter_controller,
    filter_inzone_zones,
    filter_owners,
    filter_predicates,
    iter_cost_leaves,
    iter_typed_nodes,
    list_field,
    present,
    punisher_choice,
    tag_of,
    trigger_watched,
    unit_repeats,
)
from mtg_utils._card_ir.mirror.runtime import MirrorVariant
from mtg_utils._card_ir.recovery import EscapeRead, escaped_discard, parked_discard

if TYPE_CHECKING:
    from mtg_utils._analysis.links.draws import DrawLink
    from mtg_utils._analysis.links.mana import ManaLink
    from mtg_utils._card_ir.crosswalk.core import AbilityUnit, ConceptTree


@dataclass(frozen=True)
class DrawRead:
    """What a departure's predicate reads of one card-draw link: the record
    it is read at (``site``, with the tree), and what card draw's reading
    before slice 2 read the link off — the card's unit being read, the root its
    walk started from (a granted, token or emblem ability's own body), the
    instruction, its verb (``None`` unit, root and node for a keyword's own
    link), whether the instruction is the unit's own (not a
    body the unit hands out), whether it is a static's play permission
    (``draws`` sets it; no row reads it since the table step deleted L41),
    and the share the facts are read on (:func:`draw_facts` sets it: the
    player the link is counted for, by who gains, ``draws.counted_share``;
    L2j and :func:`tabled_option` read it). A count-once word row's predicate
    also reads the finished link (``link``: :func:`draw_words` sets it on
    each read the link's facts were read at)."""

    site: tm.Site
    unit: AbilityUnit | None
    root: object
    node: object
    verb: str
    own_unit: bool
    static: bool = False
    share: tm.Share | None = None
    link: DrawLink | None = None


#: What a row's predicate reads: one card-draw, mana, leave or body link (or,
#: for a removal use row, an ability), as the four tables read it.
type Read = DrawRead | ManaRead | DeathRead | BodyRead

#: A row that sets no value (:attr:`Departure.sets`).
UNSET: Any = object()


@dataclass(frozen=True)
class Departure:
    """One legacy departure, where ``applies`` holds (on a :class:`DrawRead`
    in :data:`DRAW`, a :class:`ManaRead` in :data:`MANA`): the record as the
    family read it for ``facts`` (``reads``), the value it set ``facts`` to
    after the derivation (``sets``: one value for every fact it names, a
    mapping of a value per fact, or a callable of the read), or the
    count-once words it adds to a finished link (``words``; card draw's,
    added where ``applies`` holds on one of the records the link's facts
    were read at, given the link, :func:`draw_words`; a :data:`USES` row's, each with
    the key of the cost leaf it stands for, so it takes that leaf's place
    among the record's words). ``blocked_by`` names what must
    be fixed before the row can be deleted without a wrong answer by the
    card's text (a gap in the record or in the link's key, or a fact kept
    outside the record that reads the same text), empty where the row can
    simply be deleted once it is ruled on. ``delete_with`` names the rows
    of its table this one must be deleted with or after: on some card,
    deleting this row alone gives a fact that is neither the family's
    reading (the whole table) nor the record's (no table), because the row
    undoes a named row there or a named row reads the fact it turns (L2
    reads the finished link's ``optional``). Deleted with them (closed,
    :func:`deleted_with`), no row gives such a fact on any Commander-legal
    card (``impact/terms-2-fix2/pairscan.py`` for card draw,
    ``impact/terms-3/pairscan.py`` for mana, each trying every pair of
    rows)."""

    flag: str
    facts: tuple[str, ...]
    reason: str
    cards: int
    applies: Callable[[Any], bool]
    reads: Callable[[tm.Terms, Any], tm.Terms] | None = None
    sets: object = UNSET
    words: Callable[[Any], tuple[Any, ...]] | None = None
    blocked_by: str = ""
    delete_with: tuple[str, ...] = ()
    #: The link families a row of :data:`USES` turns (``deaths
    #: .use_record_facts``: an activation cost's supplies and count-once words,
    #: read by the removal, card-draw and mana links); empty: its own table's
    #: family alone.
    families: tuple[str, ...] = ()


#: Each card-draw fact the record derives, by the link field it fills; the
#: exclusive outcomes (``branch``) are read apart (:func:`draw_outcomes`).
DERIVED: Mapping[str, Callable[[tm.Site], Any]] = {
    "conditional": tm.conditional,
    "own_condition": tm.own_condition,
    "cast_elsewhere": tm.cast_elsewhere,
    "optional": tm.optional,
    "opponent_decides": tm.decided,
    "sacrifices": tm.creatures_given,
    "spends": tm.supplies_given,
    "counter_uses": tm.counters_given,
}

#: The deciders who may be the controller (each player in turn, either
#: player, a player the controller picks, the controller of an object the
#: ability names, which may be the controller's own): the record's own set
#: (:data:`terms.MAY_BE_YOU`). A view reads one that is the instruction's own
#: player as the share's player, the player the link is counted for
#: (:func:`terms.resolved`; the table step's B1-3, its design
#: ``drafts/design-b1-decider.md`` §2, rule 4), so no row stands for them
#: (DRAW L25c, L25b, L49, MANA L25 and DEATH L25c, L43c went with B1-3);
#: another player's and any player's "may" (another player's decision on
#: every share, an opponent always able to take it: the design's rule 3) read
#: the one condition value since the table step's C3 deleted DRAW L25 and
#: DEATH L43, but on a gain that is the deciding player's own, read as that
#: player's own option on their share since record fixes, part five, fix 2
#: deleted DRAW L25d (:func:`terms.resolved`'s ``gains``).
MAY_BE_YOU: frozenset[str] = tm.MAY_BE_YOU
#: The count-once word card draw adds for an optional repeating trigger.
R6 = "an optional trigger (plan E35 R6)"
#: The count-once word card draw adds for a conditional link
#: (``draws._tree_links``).
A_CONDITION = "a condition"


def _tag(leaf: str) -> str:
    """A condition leaf's tag (:func:`terms.condition_leaf`'s first word)."""
    return leaf.partition("(")[0].partition("[")[0]


def _with(rec: tm.Terms, *more: tm.Condition) -> tm.Terms:
    return dataclasses.replace(rec, conditions=(*rec.conditions, *more))


def _without(rec: tm.Terms, drop: Callable[[tm.Condition], bool]) -> tm.Terms:
    return dataclasses.replace(
        rec, conditions=tuple(c for c in rec.conditions if not drop(c))
    )


# ── the predicates and readings, by flag ───────────────────────────────────────


def _chance(d: Read) -> bool:
    """An "if you win" written as a condition (a clash's, flips until a
    loss), or a coin flip whose chance the parse does not fix: an outcome no
    chance is read for."""
    return any(
        o.kind == "won" or (o.kind == "flip" and o.share is None)
        for o in d.site.record.outcome
    )


def _chance_condition(rec: tm.Terms, _d: DrawRead) -> tm.Terms:
    """The flip read as a condition of chance, in place of the record's "if
    you win" outcome."""
    return dataclasses.replace(
        _with(
            rec,
            tm.Condition("random_or_revealed", "flip", "chance", "clause", "open"),
        ),
        outcome=tuple(o for o in rec.outcome if o.kind != "won"),
    )


#: The granting conditions on the card's own state the owner's ruling of
#: 2026-12-04 makes a condition for now (a level, a station tier: a Class's
#: level, a Spacecraft's or Planet's charge counters, a leveler's level
#: counters; CR 716, 721.2a, 711.2a). ``HasCounters`` is on one card today,
#: Joraga Treespeaker's "LEVEL 5+" grant: a later grant "as long as it has a
#: counter" of another kind would be read as a level here, and must be told
#: apart by the counter then.
G53_CARD_STATES: frozenset[str] = frozenset(
    {"ClassLevelGE", "CounterThreshold", "HasCounters"}
)


def _granting_on(asks: str) -> Callable[[tm.Condition], bool]:
    """A condition of what grants the ability (``granting``) that asks
    ``asks`` (:attr:`terms.Condition.asks`); for ``the_card``, a state of the
    card other than a level or a station tier (:data:`G53_CARD_STATES`)."""

    excluded = G53_CARD_STATES if asks == "the_card" else frozenset()

    def test(c: tm.Condition) -> bool:
        return (
            c.placed == "granting" and c.asks == asks and _tag(c.leaf) not in excluded
        )

    return test


#: The granting conditions C12's split rows were cut from: on the card's own
#: state, on the target or the event, on whose turn it is.
_GRANTING_CARD = _granting_on("the_card")


def _granting_filters(d: Read) -> list[object]:
    """The ``SourceMatchesFilter`` filters of the unit that grants the
    ability (``Site.unit``): what a granting condition on the card's own
    characteristics names."""
    unit = d.site.unit
    if unit is None:
        return []
    return [
        getattr(node, "filter", None)
        for node in iter_typed_nodes(unit.node)
        if tag_of(node) == "SourceMatchesFilter"
    ]


def _a_quality(flt: object) -> bool:
    """Whether a filter on the card itself names a quality of it ("As long
    as this creature is modified" — Orochi Merge-Keeper, an upgrade beside
    its plain "{T}: Add {G}." that the number does not weigh yet: the owner's
    ruling G57 on a better version "instead"). A filter its printed type line
    meets ("If Kellan is a Scout") is settled met by the record since record
    fixes, part five, fix 4 (``reads.met_by_its_printed_type``, the owner's
    ruling G60); one naming a type the card does not print ("If this
    creature is an Angel" on a Snow Creature — Spirit, reached by its own
    earlier activations) is a condition (G60)."""
    # any filter with a property is kept as a quality, with no check that a
    # plain form of the same effect stands beside it: in phase C part three's
    # census of granting conditions that is Orochi Merge-Keeper alone, and
    # Taigam, Ojutai Master's "if Taigam attacked this turn", which gives a
    # spell rebound and carries no link of the families
    return bool(list_field(flt, "properties"))


def _granting_card_kept(d: Read, c: tm.Condition) -> bool:
    """A granting condition on the card's own state (:data:`_GRANTING_CARD`)
    that the owner's ruling of 2026-12-04 ("A granting condition on the
    card's own state is an ordinary condition") does not make one: a filter
    on the card naming a quality beside a plain form (:func:`_a_quality`).
    Its pairing, an Aura on it, a type it reaches by its own earlier
    activations are conditions, read by the record; a type it prints is
    settled met there (``reads.met_by_its_printed_type``)."""
    if not _GRANTING_CARD(c) or _tag(c.leaf) != "SourceMatchesFilter":
        return False
    found = _granting_filters(d)
    return bool(found) and all(map(_a_quality, found))


def _holds_kept(
    kept: Callable[[Read, tm.Condition], bool],
    gate: Callable[[Any], bool] | None = None,
) -> Callable[[Read], bool]:
    """A row's predicate: a condition of the record ``kept`` names on the
    read, on a read ``gate`` (if given) passes."""

    def applies(d: Read) -> bool:
        return (gate is None or gate(d)) and any(
            kept(d, c) for c in d.site.record.conditions
        )

    return applies


def _unread_kept(
    kept: Callable[[Read, tm.Condition], bool],
) -> Callable[[tm.Terms, Read], tm.Terms]:
    """A row's reading: the record without the conditions ``kept`` names on
    the read."""
    return lambda rec, d: _without(rec, lambda c: kept(d, c))


def _holds(
    test: Callable[[tm.Condition], bool], gate: Callable[[Any], bool] | None = None
) -> Callable[[Read], bool]:
    """A row's predicate: a condition of the record ``test`` names, on a read
    ``gate`` (if given) passes."""
    return _holds_kept(lambda _d, c: test(c), gate)


def _unread(
    test: Callable[[tm.Condition], bool],
) -> Callable[[tm.Terms, Read], tm.Terms]:
    """A row's reading: the record without the conditions ``test`` names."""
    return _unread_kept(lambda _d, c: test(c))


def _unread_condition(c: tm.Condition) -> bool:
    return c.placed == "unread" and c.leaf == tm.UNREAD_CONDITION


def _after_parked_otherwise(d: Read) -> bool:
    """The instruction follows, in its unit, a clause phase left unparsed as
    "Otherwise" (its ``name``): the recovery stage marks such an instruction
    "a condition" (``recovery._mark_untyped_shapes``), the text's alternative
    to the condition before it, which phase types as a plain next step
    ("Reveal the top card of your library. If it has the same name as a card
    in your graveyard, put it into your graveyard. Otherwise, draw a card." —
    Candles of Leng)."""
    return _earlier_in_unit(
        d,
        lambda c: (
            tag_of(c.node) == "Unimplemented"
            and not c.recovered_by
            and getattr(c.node, "name", None) == PARKED_OTHERWISE
        ),
    )


def _earlier_in_unit(d: Read, test: Callable[[Any], bool]) -> bool:
    """Whether an effect of the instruction's unit before it (a concept node
    of ``d.unit.effects``) passes ``test``."""
    if d.unit is None:
        return False
    for c in d.unit.effects:
        if c.node is d.node:
            return False
        if test(c):
            return True
    return False


def _event_condition(d: Read) -> object:
    """The condition of the trigger the walk started from, where it is the
    trigger's event (:func:`terms.trigger_event`), else ``MISSING``."""
    root = d.root
    if getattr(root, "execute", None) is None:
        return MISSING
    cond = getattr(root, "condition", MISSING)
    return cond if present(cond) and tm.trigger_event(cond) else MISSING


def _event_as_intervening(rec: tm.Terms, d: Read) -> tm.Terms:
    cond = _event_condition(d)
    whose = "yours" if condition_owned(d.root, d.node, cond) else "game"
    return _with(
        rec,
        tm.Condition(
            "action_this_turn", tm.condition_leaf(cond), whose, "intervening", "open"
        ),
    )


def _held_delayed_wait(d: Read) -> bool:
    """The instruction is in a delayed trigger's body and waits on the
    "if you do" of the clause that creates it (:attr:`terms.After.delayed`),
    on an instruction of the controller's own that gives nothing up the
    record reads (not :data:`terms.GIVING_UP_WAITS`) and is no free option of
    theirs: a mandatory instruction or one the record cannot read (an option
    phase could not parse, ``unknown``: Boulder Jockey's "you may pay {D}";
    a payer the record cannot name: Winter's Chill), an option under a
    condition of its own. A payment or an action of the controller's is read
    as the record reads the same wait outside a delayed trigger, and so,
    since G62's slice (item 3), is a free option of theirs: no condition
    (:func:`terms.free_choice`; the owner's ruling G62 of 2026-12-06,
    Hazoret's Favor and Junkyo Bell)."""
    a = d.site.record.after
    return (
        a is not None
        and a.delayed
        and a.decider in (None, "you")
        and a.waits_on not in tm.GIVING_UP_WAITS
        and not tm.free_choice(a)
    )


def _no_delayed_wait(rec: tm.Terms, _d: Read) -> tm.Terms:
    """The record with no wait: the reading before the record carried the
    creating clause's "if you do" into the delayed trigger's body."""
    return dataclasses.replace(rec, after=None)


def _dropping(
    test: Callable[[tm.Decider], bool],
) -> Callable[[tm.Terms, Read], tm.Terms]:
    """The record with no decider ``test`` names: none read (card draw's rows,
    the token count's)."""

    def read(rec: tm.Terms, _d: Read) -> tm.Terms:
        return dataclasses.replace(
            rec, decides=tuple(x for x in rec.decides if not test(x))
        )

    return read


def _your_may(*written: str) -> Callable[[tm.Decider], bool]:
    """A "you may" of the controller's the record writes ``written``, as
    :func:`terms.optional` counts it (:func:`terms.your_option`)."""

    def test(x: tm.Decider) -> bool:
        return tm.your_option(x) and x.written in written

    return test


_your_up_to = _your_may("up_to")
_your_keyword_may = _your_may("keyword")


def _up_to_here(d: DrawRead) -> bool:
    """L10's predicate: an "up to" of the controller's on the instruction."""
    return any(map(_your_up_to, d.site.record.decides))


def _bought_by_keyword_action(d: DrawRead) -> bool:
    """The instruction carries the "you may" of the card's own optional
    keyword action, which its trigger's own record holds (an exploit or exert
    trigger, ``terms.KEYWORD_ACTION_EVENTS``), not a keyword's option the
    instruction holds alone (gift's delivery, ``terms.KEYWORD_DELIVERIES``:
    the option of an additional cost paid as the spell was cast)."""
    rec = d.site.record
    if rec.role == "keyword" or not any(map(_your_keyword_may, rec.decides)):
        return False
    held = d.site.terms.get(rec.ability) if rec.ability is not None else None
    return held is not None and any(map(_your_keyword_may, held.decides))


def _hideaway_unread_gate(d: DrawRead) -> bool:
    """A hideaway's link (``draws._play_link``: read at its linked play, CR
    607.2a) with no linked play the record reads (the read is at the conceal
    itself). A linked play in a triggered ability reads its trigger's event as
    its gate since record fixes, part six, fix 3
    (:func:`terms.gated_by_its_trigger`)."""
    return d.verb == "HideawayConceal" and tag_of(d.node) == "HideawayConceal"


def _trigger_may(d: DrawRead) -> bool:
    return (
        d.unit is not None
        and d.unit.origin == "trigger"
        and getattr(d.unit.node, "optional", False) is True
    )


def _trigger_may_whose(d: DrawRead) -> str:
    """Who the record says decides the trigger's own "may" (its unit's
    record, :attr:`terms.Decider.written` ``trigger``), "you" where it holds
    none."""
    assert d.unit is not None
    rec = d.site.terms.get(
        tm.TermsKey(d.site.tree.name, d.unit.origin, d.unit.index, ())
    )
    return next(
        (x.who for x in (rec.decides if rec else ()) if x.written == "trigger"),
        "you",
    )


def _trigger_may_here(rec: tm.Terms, _d: DrawRead) -> tm.Terms:
    may = tm.Decider("you", "may", "taken", carried=False, written="trigger")
    return dataclasses.replace(rec, decides=(*rec.decides, may))


def _your_trigger_may(d: DrawRead) -> bool:
    """L45's predicate: the instruction is in a trigger whose own "may" is
    the controller's."""
    return _trigger_may(d) and _trigger_may_whose(d) == "you"


#: How card draw read the controller's option before the table step's C13
#: (rows L10, L10c and L45: their flags, predicates and readings), frozen for
#: the count-once word rows (:func:`tabled_option`), so deleting a row here
#: moves no word.
_TABLED_OPTION: tuple[
    tuple[str, Callable[[DrawRead], bool], Callable[[tm.Terms, Any], tm.Terms]], ...
] = (
    ("L10", _up_to_here, _dropping(_your_up_to)),
    ("L10c", _bought_by_keyword_action, _dropping(_your_keyword_may)),
    ("L45", _your_trigger_may, _trigger_may_here),
)


def tabled_option(d: DrawRead) -> bool:
    """Whether the link ``d`` reads is optional as the whole table read it
    before the table step's C13: its record read through every standing row
    of :data:`DRAW` that names ``optional`` and through L10's, L10c's and
    L45's readings (:data:`_TABLED_OPTION`, whether or not they still stand),
    on its share. The count-once word rows hold a link by it, not by the
    finished link's ``optional``, so deleting L10, L10c or L45 releases or
    catches no word (the design's §4, measured both ways)."""
    frozen = {flag for flag, _holds, _reading in _TABLED_OPTION}
    rec = d.site.record
    rows = [
        dep
        for dep in DRAW
        if dep.words is None
        and "optional" in dep.facts
        and dep.flag not in frozen
        and dep.applies(d)
    ]
    for dep in rows:
        if dep.reads is not None:
            rec = dep.reads(rec, d)
    for _flag, holds, reading in _TABLED_OPTION:
        if holds(d):
            rec = reading(rec, d)
    rec = tm.resolved(rec, d.share, gains=True)
    optional = tm.optional(dataclasses.replace(d.site, record=rec))
    for dep in rows:
        if dep.sets is not UNSET:
            optional = cast("bool", dep.sets)
    return optional


# ── an optional trigger's count-once word, held by family (C13) ────────────────


def _link_of(d: DrawRead) -> DrawLink:
    """The finished link a count-once word row reads (:func:`draw_words`
    sets it)."""
    assert d.link is not None
    return d.link


def _held_optional(
    family: Callable[[DrawRead], bool], *earlier: Callable[[DrawRead], bool]
) -> Callable[[DrawRead], bool]:
    """A count-once word row's predicate: a link of ``family`` that is
    optional as the table read it before C13 (:func:`tabled_option`) and in
    none of the ``earlier`` rows' families: a link two families hold is the
    first's, one row each, so every word is one row's (Elfhame Sanctuary's
    search is L2c's, not L2d's; Neyam Shai Murad's return L2a's, not L2d's;
    Intet, the Dreamer's play L2d's, not L2e's). Deleting the first row hands
    such a link to the later one's family: the slice that deletes it adds the
    later family's hold back."""

    def holds(d: DrawRead) -> bool:
        return family(d) and not any(test(d) for test in earlier) and tabled_option(d)

    return holds


def _returns_from(zone: str) -> Callable[[DrawRead], bool]:
    """A return of a card to a hand from ``zone`` (W1: a graveyard; W2:
    exile, the cards the card exiled itself)."""

    def test(d: DrawRead) -> bool:
        link = _link_of(d)
        return link.route == "to_hand" and link.from_zone == zone

    return test


def _found_in_library(d: DrawRead) -> bool:
    """W3: a search or reveal of a library for a named kind, put into a hand
    (a typed dig keeps its own reading: read as found)."""
    link = _link_of(d)
    return (
        link.route == "to_hand" and link.from_zone == "Library" and link.verb != "Dig"
    )


def drawn_escaped_discard(
    tree: ConceptTree, unit: AbilityUnit, node: object
) -> tuple[int, EscapeRead] | None:
    """Card draw's read of a discard phase parked under an "unless"
    (``recovery.escaped_discard``), except one whose escape is a condition in
    an ability that repeats (``reads.unit_repeats``), which card draw does not
    read: ``None``, so W4 (:func:`_parked_in_its_unit`) holds the ability and
    DRAW L2d its optional trigger to one use, main's reading (Oblivious
    Bookworm: "At the beginning of your end step, you may draw a card. If you
    do, discard a card unless a permanent entered the battlefield face down
    under your control this turn or you turned a permanent face up this
    turn.", 0.873 cards on Commander). The owner's G57 reads such an ability
    "the plain part in full, the ceiling on what the upgrade adds. A card
    never reads below what it does with no condition met" (the coordinator's
    G110 as revised (2)), and card draw has no path that gives it: the
    shared one, ``impact.upgrade_worths``, is the removal, mana and token
    numbers' and weighs an "instead", not an "otherwise". Read in each arm
    under the count-once ceiling, the escape's twin links fell below the loot
    the card is with the escape never met (record fixes, part seven, fix
    round 2). So the twins :func:`draws._in_each_arm` builds are only ever
    on a one-shot."""
    read = escaped_discard(unit, node)
    if (
        read is not None
        and read[1] == "condition"
        and unit_repeats(unit, tree, attacks_again=True)
    ):
        return None
    return read


def _parked_in_its_unit(d: DrawRead) -> bool:
    """W4: the ability holds a clause phase parked (``Unimplemented``) that
    card draw does not read: not a discard of a count the clause states alone
    (``recovery.parked_discard``, which the link's discards carry since record
    fixes, part seven, fix 1), nor one under an "unless" whose escape the
    rulings read (:func:`drawn_escaped_discard`, since its fix round 1: a
    condition on a one-shot, the discard in the arm it does not give;
    declined, the discard in full; or met)."""
    unit = d.unit
    return unit is not None and any(
        tag_of(n) == "Unimplemented"
        and parked_discard(unit, n) is None
        and drawn_escaped_discard(d.site.tree, unit, n) is None
        for n in iter_typed_nodes(unit.node)
    )


def _no_wait(rec: tm.Terms, _d: DrawRead) -> tm.Terms:
    """L65: the record with no wait (the reading before the carry)."""
    return dataclasses.replace(rec, after=None)


#: The give-ups the owner's ruling G72 names as a supply no input measures
#: ("a card of a named kind in a graveyard to return, in a library to find,
#: or in the card's own exile pile"), as the record writes them: a card of a
#: named kind put from your graveyard (``graveyard_cards`` unmeasured).
_G72_GIVE_UPS: frozenset[str] = frozenset({"graveyard_cards"})


def _carried_unmeasured(d: DrawRead) -> bool:
    """W5: the wait the record carries to the instruction from the clause
    whose result it acts on (record fixes, part five, fix 5:
    :attr:`terms.TreeTerms.result_carried`, not the instruction's own "if you
    do": "Then you may sacrifice another creature or artifact. If you do, you
    may play the exiled card this turn" — Reno and Rude) is a give-up of the
    controller's own whose supply the board does not measure, of a kind the
    owner's ruling G72 names (:data:`_G72_GIVE_UPS`: "you may put an instant
    or sorcery card from your graveyard on the bottom of your library. If you
    do, exile the top two cards of your library. You may play those cards
    this turn." — Ardent Dustspeaker). Any other such give-up reads the
    record's condition by the owner's COST ruling (record fixes, part six,
    fix 2: "you may put it on the bottom of its owner's library. If you do,
    reveal cards (...) You may cast that card" — Neera, Wild Mage, G98 as
    revised)."""
    a = d.site.record.after
    return (
        a is not None
        and a.decider == "you"
        and a.waits_on in tm.GIVING_UP_WAITS
        and "unmeasured" in a.supply
        and bool(_G72_GIVE_UPS & set(a.what))
        and d.site.key in d.site.terms.result_carried
    )


def _pool_constraint(d: DrawRead) -> bool:
    """W7: a cast that picks among the cards an earlier clause exiled
    (:func:`terms.casts_from_a_pool`) under a constraint on which of them may
    be cast, which the record does not read (a filter on a pool, no chance on
    one card: ``terms._Builder._cast_terms``)."""
    return tm.casts_from_a_pool(d.node) and present(getattr(d.node, "constraint", None))


#: The kinds of object the board measures a supply of, which an option
#: acting on one of the controller's own always finds (plain creatures and
#: lands; ``supplies.SUPPLIES``), and a filter's words that name no kind.
_MEASURED_OR_NO_KIND: frozenset[str] = frozenset(
    {"Creature", "Land", "Card", "Permanent"}
)


def _option_node(d: DrawRead, on: tm.TermsKey) -> object | None:
    """The instruction at ``on`` in the link's unit (the option an "if you
    do" waits on)."""
    if d.unit is None:
        return None
    tt = d.site.terms
    return next((n for n in iter_typed_nodes(d.unit.node) if tt.key_of(n) == on), None)


def _named_kind(flt: object) -> bool:
    """Whether a filter names a kind of object other than those
    :data:`_MEASURED_OR_NO_KIND` covers (a subtype, an artifact, an
    enchantment: "a Curse")."""
    if tag_of(flt) in ("Or", "And"):
        return any(_named_kind(arm) for arm in list_field(flt, "filters"))
    words = [
        w.inner if isinstance(w, MirrorVariant) else w
        for w in list_field(flt, "type_filters")
    ]
    return tag_of(flt) == "Typed" and any(
        isinstance(w, str) and w not in _MEASURED_OR_NO_KIND for w in words
    )


def _needs_an_object_of_yours(d: DrawRead) -> bool:
    """W10: the link waits on the controller's own free option
    (``terms.free_choice``, on its share) whose instruction acts on an object
    of a named kind the controller must already have, outside the supplies
    the board measures: one attached to them that they attach elsewhere
    (phase's ``Attach`` of an ``attachment``: "you may attach a Curse attached
    to you to one of your opponents. If you do, draw two cards." — Lynde,
    Cheerful Tormentor), or one under their control the instruction names
    (its target's controller ``You``). A plain creature or a land, which the
    board measures, and the card itself, always there, are none."""
    a = tm.resolved(d.site.record, d.share).after
    if a is None or a.on is None or not tm.free_choice(a):
        return False
    node = _option_node(d, a.on)
    if tag_of(node) == "Attach":
        return _named_kind(getattr(node, "attachment", None))
    target = getattr(node, "target", None)
    return filter_controller(target, d.unit) == "You" and _named_kind(target)


def _r6(_link: DrawLink) -> tuple[str, ...]:
    return (R6,)


#: What blocks deleting L2a, L2b and L2c: the owner's ruling G72 (2026-12-06)
#: holds them at main's reading until an input for the supply is measured.
_SUPPLY_NOT_MEASURED = (
    "RULED (the owner's G72, 2026-12-06: 'A repeating optional trigger that"
    " needs a supply no input measures counts once (...) a card of a named"
    " kind in a graveyard to return, in a library to find, or in the card's"
    " own exile pile (...) until an input for that supply is measured'):"
    " released by a measured input of "
)


#: The families of C13, in the table's order (W1 to W9 of the design; W8,
#: an Equipment's trigger on its equipped creature, went with L2h: its word
#: is the shared whitelist's, ``deaths.waits_for_its_carrier``; W6, an
#: instruction that happens only with the card's own removal, with L2f: card
#: draw reads the shared ``reads.once_with_its_removal``; W9, a noncreature's
#: trigger on its own combat, with L2i: the link carries the card's own
#: animation, ``deaths.animated_by``, and repeats at its use rate).
_W1 = _returns_from("Graveyard")
_W2 = _returns_from("Exile")
_W3 = _found_in_library
_W4 = _parked_in_its_unit
_W5 = _carried_unmeasured
_W7 = _pool_constraint
_W10 = _needs_an_object_of_yours


#: What blocks deleting L2e and L65 (record fixes, part five, fix 5; Neera,
#: Wild Mage's give-up, which G72's words do not reach, reads the record's
#: condition since part six, fix 2, by G98 as revised).
_UNMEASURED_CARRIED = (
    "RULED, at main's reading (the coordinator's G97, under the owner's"
    " delegation): Ardent Dustspeaker's 'you may put an instant or sorcery card"
    " from your graveyard on the bottom of your library. If you do (...) You"
    " may play those cards this turn.' stays one use in full by the owner's G72"
    " (its option needs a card of a named kind in your graveyard, a supply no"
    " input measures: 0.553 cards on Commander, not the condition value's"
    " 0.387), released by a measured input of the instant and sorcery cards in"
    " your graveyard by turn"
)

DRAW_HOLDS: tuple[Departure, ...] = (
    Departure(
        "L2a",
        ("unpriced",),
        "an optional repeating trigger returning a card from a graveyard ('At"
        " the beginning of your upkeep, you may return target creature card"
        " from your graveyard to your hand.' — Ravos, Soultender) is held to"
        " one use",
        17,
        _held_optional(_W1),
        words=_r6,
        blocked_by=_SUPPLY_NOT_MEASURED
        + "the count of cards of the named kind in your graveyard by turn (the"
        " board's graveyard_per_turn is a flow of every card, no stock by kind)",
    ),
    Departure(
        "L2b",
        ("unpriced",),
        "an optional repeating trigger returning a card the card exiled itself"
        " ('you may put a card you own exiled with this enchantment into your"
        " hand' — Endless Horizons) is held to one use",
        4,
        _held_optional(_W2, _W1),
        words=_r6,
        blocked_by=_SUPPLY_NOT_MEASURED
        + "the size of the card's own exile pile (Endless Horizons' Plains, a"
        " deck fact; the instants and sorceries Ethereal Forager's delve"
        " exiled, which nothing carries)",
    ),
    Departure(
        "L2c",
        ("unpriced",),
        "an optional repeating trigger searching or revealing a library for a"
        " named kind ('you may search your library for a Rat card' —"
        " Ratcatcher) is held to one use",
        10,
        _held_optional(_W3, _W1, _W2),
        words=_r6,
        blocked_by=_SUPPLY_NOT_MEASURED
        + "the deck's count of the kind or name (a Rat card, a card named"
        " Tempest Hawk, Elfhame Sanctuary's basic land: a DrawDeck's land share"
        " where a deck is given, none on the pool boards)",
    ),
    Departure(
        "L2d",
        ("unpriced",),
        "an optional repeating trigger whose ability holds a clause phase"
        " parked ('If you do, you skip your draw step this turn.' — Elfhame"
        " Sanctuary) is held to one use",
        # 3 in record fixes, part seven, fix round 1, which read Oblivious
        # Bookworm's "discard a card unless"; 4 again since its fix round 2
        # (drawn_escaped_discard: no G57 path in card draw)
        4,
        _held_optional(_W4, _W1, _W2, _W3),
        words=_r6,
        blocked_by="the parked clause read (phase, or the recovery grammar)."
        " Card draw reads a parked discard of a count the clause states alone"
        " (record fixes, part seven, fix 1: recovery.parked_discard) and one"
        " under an 'unless' whose escape the coordinator's G110 as revised"
        " reads (its fix rounds 1 and 2: recovery.escaped_discard, an"
        " additional cost paid or a state of this turn a condition, mana the"
        " controller pays as it resolves declined by the owner's G58, a check"
        " of the cost's own pick met). HELD: Oblivious Bookworm's 'If you do,"
        " discard a card unless a permanent entered the battlefield face down"
        " under your control this turn or you turned a permanent face up this"
        " turn', a condition's escape on a repeating trigger, which the owner's"
        " G57 reads as the loot in full and the ceiling on what the escape adds"
        " (about 1.330 on Commander) and card draw has no path for"
        " (drawn_escaped_discard: 0.873 held; the loot alone 0.676); Academy"
        " Loremaster's 'If they do, spells they cast this turn cost {2} more to"
        " cast', a tax no ruling prices"
        " (0.610 to 1.829 with the row deleted); Intet, the Dreamer's parked"
        " 'look at that card' (its play 0.220 cards on Commander, G111);"
        " Shanna, Purifying Blade's parked 'X can't be greater than the amount"
        " of life you gained this turn' (a limit on its X); Elfhame"
        " Sanctuary's 'you skip your draw step this turn' takes the step's"
        " card (CR 614.10, 504.1), which no link fact carries (held by L2c"
        " too)",
    ),
    Departure(
        "L2e",
        ("unpriced",),
        "an optional repeating trigger whose play or cast acts on what an"
        " earlier instruction made under an 'if you do' on a give-up of the"
        " controller's whose supply the board does not measure (the wait the"
        " record carries to it since record fixes, part five, fix 5, W5), of a"
        " kind the owner's G72 names ('you may put an instant or sorcery card"
        " from your graveyard on the bottom of your library. If you do, exile"
        " the top two cards of your library. You may play those cards this"
        " turn.' — Ardent Dustspeaker), is held to one use, as before the carry",
        # 4 before record fixes, part five, fix 5: the record carries the wait
        # to the play (Party Thrasher's discard, Redcap Gutter-Dweller's
        # creature: supplies the board measures, so they repeat capped by
        # them, the owner's ruling on costs); 2 before part six, fix 2: Neera,
        # Wild Mage's spell put on the bottom reads the record's condition
        # (the owner's COST ruling, G98 as revised)
        1,
        _held_optional(_W5, _W1, _W2, _W3, _W4),
        words=_r6,
        blocked_by=_UNMEASURED_CARRIED,
    ),
    Departure(
        "L2g",
        ("unpriced",),
        "an optional repeating trigger's cast that picks among the cards it"
        " exiled under a constraint on which may be cast (W7, :func:"
        "`_pool_constraint`: 'look at the top six cards of your library. You"
        " may cast a spell from among them with mana value less than or equal to"
        " the greatest power among attacking creatures you control' — Cosmic"
        " Cube) is held to one use",
        # 6 before record fixes, part five, fix 6: a cast of one card reads
        # its constraint as a condition and its alternative cost as a payment
        2,
        _held_optional(_W7, _W1, _W2, _W3, _W4, _W5),
        words=_r6,
        blocked_by="the record does not read a constraint on which of a pool of"
        " exiled cards may be cast (a filter on the pool, no chance on one card;"
        " no ruling reads it); with L2g deleted, Cosmic Cube's and Kiora,"
        " Sovereign of the Deep's casts would read a free repeating option, no"
        " number moving (Cosmic Cube's dig is its ability's better link, 1.928"
        " cards on Commander; Kiora's X is an amount counted off the board)",
    ),
    Departure(
        "L2j",
        ("unpriced",),
        "an optional repeating trigger whose free option acts on an object of a"
        " named kind the controller must already have, outside the supplies the"
        " board measures ('At the beginning of your upkeep, you may attach a"
        " Curse attached to you to one of your opponents. If you do, draw two"
        " cards.' — Lynde, Cheerful Tormentor) is held to one use",
        1,
        _held_optional(_W10, _W1, _W2, _W3, _W4, _W5, _W7),
        words=_r6,
        blocked_by="RULED (the coordinator's G84, 2026-12-06, under the owner's"
        " delegation: 'An optional repeating trigger whose option needs an"
        " object of the controller's that no input measures counts once, by"
        " G72's reason, even where the option gives nothing up'): released by"
        " a measured input of the objects of the named kind attached to the"
        " controller or under their control by turn (Lynde's Curses attached"
        " to you); with L2j deleted, Lynde would read every upkeep, 1.154 to"
        " 3.220 cards on Commander",
    ),
)


# ── the table ──────────────────────────────────────────────────────────────────

#: What blocks deleting DEATH L64 (the record fixes' part one carried a
#: delayed trigger's creating clause's "if you do" into its body; the row keeps
#: the reading before it where no record read settles the wait; DRAW L64 went
#: with G63, its free-option part with G62's slice).
_DELAYED_WAIT_GAP = (
    "a wait in a delayed trigger's body on an instruction the record cannot"
    " read: a payer the record cannot name (Winter's Chill's 'Choose X target"
    " attacking creatures. For each of those creatures, its controller may pay"
    " {1} or {2}. If that player doesn't, destroy that creature at end of"
    " combat', a wait on nothing the record places: another player's choice"
    " on their creature, 0.770 to 0.539 on Commander with the row deleted,"
    " and the controller's own option on their own, the 0.841 the row keeps),"
    " and an option phase could not parse (Boulder Jockey's 'you may pay {D}."
    " If you do, create a 3/3 (...) Boulder (...) Sacrifice that token at the"
    " beginning of the next end step', a land drop given up, legal nowhere):"
    " delete the row when the record names the payer and reads the option"
    " (a wait on the controller's own free option left the row with G62's"
    " slice: the record reads it as no condition, terms.free_choice)"
)

#: What blocks deleting L27b and L27d of the three tables (L27c went with
#: record fixes, part four, fix 8: the record settles a granting condition on
#: the controller's own pick of the target or on what the counted event
#: always is, ``reads.met_by_own_pick``, ``reads.met_by_its_own_event``) (the table
#: step's C12: the owner's ruling "one value for every condition" reads a
#: state of the game). The part's review read each card behind them: the
#: record holds every one as a plain condition, where the rulings read some as
#: none (a condition the counted use or event always meets; the controller's
#: own pick of the target, a free choice) and one waits on the number weighing
#: an upgrade beside its plain form (Orochi Merge-Keeper). Phase C part three
#: narrowed L27b and L27d to those, by the owner's ruling of 2026-12-04 ("A
#: granting condition on the card's own state is an ordinary condition") and
#: the ruling on a trigger's state condition: Freewind Equenaut's "As long as
#: this creature is enchanted", soulbond's "As long as [it] is paired with
#: another creature", Ascendant Spirit's "If this creature is an Angel" and
#: Zurzoth, Chaos Rider's "if it's not their turn" read the record's condition.
_GRANTING_CARD_GAP = (
    "the mana number weighs no upgrade beside a plain form across two"
    " abilities (impact.upgrade_worths weighs an 'instead' the record holds as"
    " one outcome): with the row deleted, Orochi Merge-Keeper's 'As long as"
    ' this creature is modified, it has "{T}: Add {G}{G}."\' would read the'
    " condition value under the count-once ceiling and its plain '{T}: Add"
    " {G}.' alone would count, 6.465 to 3.233 mana on Commander (5.197 to"
    " 2.598 limited, 5.671 to 2.836 Brawl), where the owner's ruling G60 reads"
    " it by G57, 'the plain part in full, the ceiling on what the upgrade"
    " adds': 3.233 + min(0.713, 0.70 x 3.233) = 3.945 (3.259 limited, 3.526"
    " Brawl; the once reading of the added {G} is the number's own, 0.713)."
    " Held at main's reading until the record holds the granted upgrade and"
    " the plain ability as one outcome (record fixes, part five, fix 4)"
)

#: Every departure of card draw's reading from the record: the rewrites of
#: what it read (each on the facts it names), then the values it set, then the
#: words it adds.
DRAW: tuple[Departure, ...] = (
    Departure(
        "L9",
        ("conditional", "own_condition", "branch"),
        "a coin flip whose chance the parse does not fix, or an 'if you win', is"
        " a condition (reads.effect_conditional reads the flip's outcome), and"
        " an 'if you win' no exclusive outcome",
        1,
        _chance,
        reads=_chance_condition,
    ),
    Departure(
        "L33b",
        ("conditional",),
        "the recovery stage's 'a condition' mark on an instruction after a"
        " clause phase left unparsed as 'Otherwise' (the alternative to the"
        " condition before it) that the record holds no outcome for"
        " (reads.parked_otherwise_weighed: the 'if' sentence holds a step both"
        " arms share or a player's option, or a die or a clause phase left"
        " unparsed comes before it) is unread: the arm reads no condition."
        " Where the record holds the outcome (record fixes, part four, fix 1)"
        " the mark is the arm's flipped 'if' (placed otherwise_of), weighed",
        # 4 before record fixes, part four, fix 1: Candles of Leng's and
        # Gandalf, Westward Voyager's draw are the weighed "otherwise" arm now
        2,
        lambda d: (
            any(map(_unread_condition, d.site.record.conditions))
            and _after_parked_otherwise(d)
        ),
        reads=_unread(_unread_condition),
        blocked_by="the record holds no outcome for these parked 'Otherwise's:"
        " Advice from the Fae's 'Look at the top five cards of your library. If"
        " you control more creatures than each other player, put two of those"
        " cards into your hand. Otherwise, put one of them into your hand.' is"
        " one Dig for the look both arms share and the 'if' arm's two cards, so"
        " weighed as the 'if' arm the 'otherwise' arm's one card would find no"
        " cards set aside (draws._from_library_before reads only an instruction"
        " that resolves with it) and read nothing; Matter Reshaper's 'You may"
        " put that card onto the battlefield if it's a permanent card with mana"
        " value 3 or less. Otherwise, put that card into your hand.' is a"
        " decline as well as a condition (its ruling: 'If you don't put the"
        " card onto the battlefield for any reason, you put the card into your"
        " hand'), the controller's free choice of outcome (the glossary's 'Free"
        " choice': the best for the thing counted, the one card the row reads),"
        " which no outcome kind of an 'otherwise' holds; Goblin Tutor's die and"
        " Spelling Bee's word (legal nowhere) come before a clause phase left"
        " unparsed",
    ),
    Departure(
        "L48",
        ("conditional", "own_condition"),
        "a trigger's event written as a condition (EventTime, MinCoAttackers,"
        " ExceptFirstDrawInDrawStep, ChoseRingBearer) is an intervening 'if'",
        # 35 before costs part two's discard: Akki Ronin's "attacks alone"
        # is the one condition left on its draw once the discard it waits on
        # is a cost; 36 before record fixes part two's fix 1, which files Call
        # of the Ring's "Whenever you choose a creature as your Ring-bearer"
        # as its trigger's event (the owner's ruling G48: an event's
        # qualifier keeps the condition value until the event's rate reads
        # it), the condition DRAW L12b gave it as a Ring-bearer chosen
        37,
        lambda d: _event_condition(d) is not MISSING,
        reads=_event_as_intervening,
        # was deleted with L27, which undid it on four Station cards (H.M.S.
        # Bounty, Unlikely Timeship; Infinite Guideline Station; Starship
        # Enterprise; Uthros Research Craft): the table step's C12 deleted L27
        # for a station tier, the record's condition of the static that grants
        # the trigger, so L48 alone turns no fact there now (39 cards to 35),
        # and it is deleted alone
    ),
    Departure(
        "L19b",
        ("conditional",),
        "a hideaway's link with no linked play the record reads (Evercoat"
        " Ursine; The Dragon-Kami Reborn's conceal) is conditional by its verb."
        " A linked play in a triggered ability reads its trigger's event as a"
        " condition since record fixes, part six, fix 3"
        " (terms.gated_by_its_trigger: Smuggler's Buggy's combat damage,"
        " Watcher for Tomorrow's leaving)",
        # 4 before record fixes, part six, fix 3
        2,
        _hideaway_unread_gate,
        sets=True,
        blocked_by="the record links no play to these exiles (Evercoat Ursine's"
        " 'you may play one of them' and Dragon-Kami's Egg's 'cast a creature"
        " spell from among cards you own in exile with hatching counters on"
        " them' name no ExiledBySource, reads.linked_exile_uses): with L19b"
        " deleted they would read as plays certain as the hideaway goes off,"
        " Evercoat Ursine 1.430 to 2.042 cards on Commander, The Dragon-Kami"
        " Reborn 1.387 to 1.982",
    ),
    Departure(
        "L65",
        ("conditional", "own_condition"),
        "the wait the record carries to an instruction acting on what an"
        " earlier one made (record fixes, part five, fix 5), where it is a"
        " give-up of the controller's whose supply the board does not measure,"
        " of a kind the owner's G72 names (W5, :func:`_carried_unmeasured`:"
        " Ardent Dustspeaker's graveyard card), is read as before the carry: no"
        " condition (L2e holds it to one use)",
        # 2 before record fixes, part six, fix 2: Neera, Wild Mage's spell put
        # on the bottom reads the record's condition, 0.589 to 0.412 cards on
        # Commander (the owner's COST ruling, G98 as revised)
        1,
        _carried_unmeasured,
        reads=_no_wait,
        blocked_by=_UNMEASURED_CARRIED,
    ),
    # L2 ("an optional repeating trigger with a measured rate is held back to
    # one use", 182 cards) narrowed by the table step's C13: a free "you may"
    # is no count-once reason; its nine families that would read wrong stand
    *DRAW_HOLDS,
)


def deleted_with(
    flag: str, table: tuple[Departure, ...] | None = None
) -> frozenset[str]:
    """The rows of ``table`` (:data:`DRAW` by default) deleted together when
    row ``flag`` is: the row and the rows its ``delete_with`` names, closed
    (card draw's L45 takes L10 and L10c, and they L2)."""
    rows = {dep.flag: dep for dep in (DRAW if table is None else table)}
    out: set[str] = set()
    todo = [flag]
    while todo:
        f = todo.pop()
        if f not in out:
            out.add(f)
            todo += rows[f].delete_with
    return frozenset(out)


def draw_facts(d: DrawRead, *, share: tm.Share | None = None) -> dict[str, Any]:
    """The card-draw facts of one link (:data:`DERIVED`): each derived from
    the record as every row of :data:`DRAW` whose predicate holds and that
    names the fact reads it, read on ``share`` (:func:`_read_for`), then the
    rows' values in table order. A row's predicate reads the share too
    (:attr:`DrawRead.share`)."""
    if d.share != share:
        d = dataclasses.replace(d, share=share)
    rows = [dep for dep in DRAW if dep.words is None and dep.applies(d)]
    facts: dict[str, Any] = {
        name: derive(_read_for(name, rows, d, share))
        for name, derive in DERIVED.items()
    }
    for dep in rows:
        if dep.sets is not UNSET:
            facts.update(dict.fromkeys(dep.facts, dep.sets))
    return facts


def branches(s: tm.Site) -> tuple[Branch, ...]:
    """The exclusive outcomes of the instruction ``s`` is read at, outermost
    first: the record's (:func:`terms.outcomes`), one ``outcomes.Branch``
    each, its group the record's key (an "if you win" written as a
    condition, whose group the record does not type, its ability's). The one
    conversion the three families share: the death and mana links' ``branch``
    (:data:`DEATH_DERIVED`, :data:`MANA_DERIVED`), card draw's through
    :func:`draw_outcomes`."""
    found = tm.outcomes(s)
    if not found:
        return ()
    ability = s.record.ability
    return tuple(
        Branch(
            group=o.group if o.group is not None else ability,
            kind=o.kind,
            arm=o.arm,
            arms=o.arms,
            share=o.share,
            own=o.own,
            times=o.times,
            held=o.held,
            voters=o.voters,
            tie_rule=o.tie_rule,
            tie_arm=o.tie_arm,
        )
        for o in found
    )


def draw_outcomes(s: tm.Site, root: object, node: object) -> tuple[Branch, ...]:
    """The exclusive outcomes of one card-draw instruction (``DrawLink.branch``,
    read as its step is walked, before any link): the record's, by the
    shared conversion (:func:`branches`), as every row of :data:`DRAW` that names
    ``branch`` reads it. Such a row's predicate reads the record, the root and
    the instruction only."""
    d = DrawRead(s, s.unit, root, node, tag_of(node) or "", own_unit=True)
    rows = [dep for dep in DRAW if "branch" in dep.facts and dep.applies(d)]
    return branches(_read_for("branch", rows, d))


def _read_for(
    fact: str, rows: list[Departure], d: Read, share: tm.Share | None = None
) -> tm.Site:
    """The link's site with its record as ``rows`` (each holding on the link)
    that name ``fact`` rewrite it, in table order, then read on ``share``
    (:func:`terms.resolved`: each aligned decider who may be the controller
    the share's player), after the rows, so a standing row still turns what
    it turned (the table step's B1-1; ``None`` reads the record as written:
    the lanes' and the removal labels' builds)."""
    rec = d.site.record
    for dep in rows:
        if dep.reads is not None and fact in dep.facts:
            rec = dep.reads(rec, d)
    rec = tm.resolved(rec, share, gains=isinstance(d, DrawRead))
    return d.site if rec is d.site.record else dataclasses.replace(d.site, record=rec)


def draw_words(link: DrawLink, reads: tuple[DrawRead, ...]) -> list[str]:
    """The count-once words the rows of :data:`DRAW` add to a finished
    card-draw link: a repeatable trigger with a measured rate
    (``draws._number_words`` asks). ``reads`` are the records the link's
    facts were read at (each on the share it was read on): a word row adds
    its words where its predicate holds on one of them, given the finished
    link (:attr:`DrawRead.link`), as every other row's predicate reads the
    link's record. A link read at no record raises, as one with no record
    does where its facts are read (``draws._record_facts``)."""
    if not reads:
        msg = f"{link.card}: a card-draw link ({link.verb}) read at no record"
        raise LookupError(msg)
    seen = tuple(dataclasses.replace(d, link=link) for d in reads)
    return [
        w
        for dep in DRAW
        if dep.words is not None and any(map(dep.applies, seen))
        for w in dep.words(link)
    ]


# ── slice 3: mana ──────────────────────────────────────────────────────────────


@dataclass(frozen=True)
class ManaRead:
    """What a departure's predicate reads of one mana link: the record it is
    read at (``site``), the card's unit whose walk built it (``None`` for a
    keyword's own link), the root the mana family's reading before slice 3
    read its conditions from (the unit's node, an activated ability, a
    granted body), the instruction (``None`` for a keyword's own link), the
    link as built (its derived facts not yet set), whether its unit
    delivers it (``own``: before slice 3 the unit's facts reached only such a
    link), the activated ability whose restrictions that reading read on a
    ``Mana`` effect (else ``None``), whether a static or an Aura's grant
    with a condition of its own hands it out (the chain walk's verdict and
    wrappers, ``mana._chain_gate``, which rows L7 to L7h read, went with the
    last of them, record fixes, part five, fixes 5 and 8)."""

    site: tm.Site
    unit: AbilityUnit | None
    root: object
    node: object
    link: ManaLink
    own: bool
    ability: object = None
    granting: bool = False
    #: The link facts the link carries that read a condition's words as what
    #: they are (:attr:`terms.Condition.read_as`; :attr:`DeathRead.carries`).
    carries: frozenset[str] = frozenset()


def _spends_but_lands(s: tm.Site) -> tuple[tuple[str, int], ...]:
    """The supplies given up as the ability resolves
    (:func:`terms.supplies_given`) on a mana link, a land excepted: the mana
    link owns a land a use gives up (``ManaLink.lands_lost``, which the mana
    number subtracts: Springbloom Druid's "you may sacrifice a land. If you
    do, search …"), so the record's land payment is not read again as a
    supply (the docstring's "outside the table": one owner each)."""
    return tuple((pool, n) for pool, n in tm.supplies_given(s) if pool != "lands")


#: Each mana fact the record derives, by the link field it fills. The
#: activation cost's creatures (``deaths.creatures_sacrificed``, a use fact)
#: are added to ``sacrifices`` by ``mana`` (the legacy docstring's "outside
#: the table"). ``branch`` is the exclusive outcomes (``legacy.branches``),
#: the kinds of ``mana_impact.WEIGHED`` weighed by the mana number.
MANA_DERIVED: Mapping[str, Callable[[tm.Site], Any]] = {
    "conditional": tm.conditional,
    "own_condition": tm.own_condition,
    "cast_elsewhere": tm.cast_elsewhere,
    "optional": tm.may_decline,
    "opponent_pays": tm.decided,
    "sacrifices": tm.creatures_given,
    "spends": _spends_but_lands,
    "counter_uses": tm.counters_given,
    "branch": branches,
}


def _flip_condition(rec: tm.Terms, _d: Read) -> tm.Terms:
    """An "if you win" read as a condition of chance beside its outcome."""
    return _with(
        rec, tm.Condition("random_or_revealed", "flip", "chance", "clause", "open")
    )


#: Every departure of the mana family's reading from the record: the
#: rewrites of what it read (each on the facts it names), then the values it
#: set, in the order the mana links set them before slice 3.
MANA: tuple[Departure, ...] = (
    Departure(
        "L48",
        ("conditional", "own_condition"),
        "a trigger's event written as a condition (EventTime: 'while you're"
        " the monarch') is an intervening 'if'",
        1,
        lambda d: d.root is not None and _event_condition(d) is not MISSING,
        reads=_event_as_intervening,
    ),
    Departure(
        "L27b",
        ("conditional", "own_condition"),
        "a granted ability under a condition on the granting card's own"
        " characteristics that names a quality of it (_a_quality: an upgrade"
        " beside a plain form) is read from its own body, that condition"
        " unread (a type its printed type line has is settled met by the"
        " record since record fixes, part five, fix 4: DRAW L27b went)",
        1,
        _holds_kept(_granting_card_kept),
        reads=_unread_kept(_granting_card_kept),
        blocked_by=_GRANTING_CARD_GAP,
    ),
)


def mana_facts(d: ManaRead, *, share: tm.Share | None = None) -> dict[str, Any]:
    """The mana facts of one link (:data:`MANA_DERIVED`): each derived from
    the record as every row of :data:`MANA` whose predicate holds and that
    names the fact reads it, read on ``share`` (:func:`_read_for`), then the
    rows' values in table order (one value for every fact a row names, a
    value per fact, or one a row computes from the read)."""
    rows = [dep for dep in MANA if dep.applies(d)]
    facts: dict[str, Any] = {
        name: derive(tm.carried(_read_for(name, rows, d, share), d.carries))
        for name, derive in MANA_DERIVED.items()
    }
    return _settle(rows, d, facts)


def _settle(rows: list[Departure], d: Read, facts: dict[str, Any]) -> dict[str, Any]:
    """``facts`` with the values ``rows`` set, in table order: one value for
    every fact a row names, a value per fact, or one a row computes from the
    read."""
    for dep in rows:
        if isinstance(dep.sets, Mapping):
            facts.update(dep.sets)
        elif callable(dep.sets):
            facts.update(dict.fromkeys(dep.facts, dep.sets(d)))
        elif dep.sets is not UNSET:
            facts.update(dict.fromkeys(dep.facts, dep.sets))
    return facts


# ── slice 4: removal (the leave and death links) ───────────────────────────────

#: The builders of ``links.deaths`` a leave link comes from (:attr:`DeathRead.via`).
VIA_INSTRUCTION = "instruction"  # deaths._link: an instruction or a cost leaf
VIA_MADE = "made"  # deaths._made_link: an instruction on what the ability made
VIA_DAMAGE_TO = "damage_to"  # deaths._counter_damage_links: a planeswalker / battle
VIA_LEGEND = "legend"  # deaths._legend_link: the legend rule (CR 704.5j)
VIA_RECOVERED = "recovered"  # deaths._recovered_link: a clause phase left unparsed
VIA_STATIC = "static"  # deaths._static_shrink: a static toughness reduction
VIA_HANDED_OUT = (
    "handed_out"  # deaths._conferred_links: a reduction an effect hands out
)
VIA_KEYWORD = "keyword"  # deaths._keyword_link: a keyword's own sacrifice
VIA_RULE = "rule"  # a rule's own link (a Saga's sacrifice, CR 704.5s)
#: Not a link: the card's own activated ability, read for its use facts
#: (:func:`use_facts`, ``deaths.use_record_facts``).
VIA_USE = "use"


@dataclass(frozen=True)
class DeathRead:
    """What a departure's predicate reads of one leave link: the record it is
    read at (``site``), the builder of ``links.deaths`` that made it
    (``via``), the card's unit whose walk built it (``None`` for an ability
    the card hands out and a keyword's or a rule's own link), the root the
    removal reading before slice 4 read its conditions from (the unit's node,
    a granted definition, ``None``), the instruction (``None`` for a keyword's
    or a rule's link), its role and route, and whether it names a creature
    (``hit``)."""

    site: tm.Site
    via: str
    unit: AbilityUnit | None = None
    root: object = None
    node: object = None
    role: str = "effect"
    route: str = ""
    hit: bool = True
    #: For a clause phase left unparsed, the recovery stage's reading of it
    #: (``ConceptNode.subject``).
    subject: tuple[str, ...] = ()
    #: For a use read (:data:`VIA_USE`), the mana number's read of a land
    #: given up (``supplies.lands_only``'s ``any_land_type``).
    any_land_type: bool = False
    #: The link facts the link carries that read a condition's words as what
    #: they are (:attr:`terms.Condition.read_as`): the record's view for the
    #: link reads no condition there (:func:`terms.carried`).
    carries: frozenset[str] = frozenset()


#: Each removal fact the record derives, by the name :func:`death_facts`
#: gives it: ``decided`` is the link's ``certain`` turned over (on a route
#: that is certain at all, ``deaths.ROUTES``), ``sacrifices`` the resolving
#: part (an activation cost's are the use facts', :func:`use_facts`),
#: ``branch`` the exclusive outcomes (``legacy.branches``), which no number
#: reads yet.
DEATH_DERIVED: Mapping[str, Callable[[tm.Site], Any]] = {
    "conditional": tm.conditional,
    "own_condition": tm.own_condition,
    "cast_elsewhere": tm.cast_elsewhere,
    "decided": tm.decided,
    "sacrifices": tm.creatures_given,
    "spends": tm.supplies_given,
    "counter_uses": tm.counters_given,
    "branch": branches,
}

#: The builders that read the shared condition reads (``reads.effect_conditional``
#: and its kin) at an instruction of the card's own unit or of a granted body.
_READS_CONDITIONS: frozenset[str] = frozenset(
    {VIA_INSTRUCTION, VIA_MADE, VIA_DAMAGE_TO}
)


def _reads_conditions(d: DeathRead) -> bool:
    """A builder that reads the shared condition reads, from a root it has."""
    return d.via in _READS_CONDITIONS and d.root is not None


def _drop_after(rec: tm.Terms, _d: Read) -> tm.Terms:
    """The record with no "if you do" / "when you do"."""
    return dataclasses.replace(rec, after=None)


def _unread_carried(c: tm.Condition) -> bool:
    """An ability's own condition the record cannot place, held as one it does
    not read (``terms._unplaced_held``: asks ``unread``, placed where the
    ability puts it, not the recovery stage's ``unread`` mark)."""
    return c.asks == "unread" and c.placed != "unread"


def _static_unread(d: DeathRead) -> bool:
    """L28c: a static toughness reduction (its own or one an effect hands
    out) whose record holds such a condition."""
    return d.via in (VIA_STATIC, VIA_HANDED_OUT) and any(
        map(_unread_carried, d.site.record.conditions)
    )


def _recovered_after_yours(d: DeathRead) -> bool:
    """L16e: a clause phase left unparsed whose record waits on an "if you
    do" of the controller's own instruction (the record's ``After`` decided
    by the controller or by no one: a payment, an action, a mandatory
    instruction), not a free option of theirs, which the record reads as no
    condition since G62's slice (:func:`terms.free_choice`: Lurking
    Spinecrawler's "you may choose a nonland card in your hand. If you
    do"), nor a mandatory one the board prices (:func:`terms.paid_mandatory`:
    since record fixes, part seven, fix 3, the trigger's own object given up,
    "sacrifice it. If you do" — Ib Halfheart, Goblin Tactician)."""
    a = d.site.record.after
    return (
        d.via == VIA_RECOVERED
        and a is not None
        and a.decider in (None, "you")
        and not tm.free_choice(a)
        and not tm.paid_mandatory(a)
    )


def _punisher(d: DeathRead) -> bool:
    """L17c: a sacrifice its player may decline at a penalty
    (``reads.punisher_choice``)."""
    return (
        d.via == VIA_INSTRUCTION
        and d.route == "sacrifice"
        and d.role == "effect"
        and d.unit is not None
        and punisher_choice(d.unit, cast("TypedMirrorNode", d.node))
    )


def _your_own_punisher(d: DeathRead) -> bool:
    """L17c: the punisher sacrifice is the controller's own option over
    permanents of theirs: the record's decider is the controller's "you may"
    on the clause and the sacrificed permanent is named as the controller's
    (``reads.filter_controller``: "At the beginning of your upkeep, you may
    sacrifice an artifact. If you don't, tap this creature and it deals 2
    damage to you." — Yawgmoth Demon). Star Athlete's "Its controller may
    sacrifice it" names the target (phase's ``ParentTarget``), whose
    controller the record names (record fixes, part two, fix 6)."""
    if not _punisher(d):
        return False
    target = getattr(d.node, "target", None)
    return (
        any(
            x.who == "you" and x.how == "may" and x.written == "instruction"
            for x in d.site.record.decides
        )
        and filter_controller(target, d.unit) == "You"
    )


def _flip_held_in_part(d: DeathRead) -> bool:
    """L5b: the instruction sits in a coin flip the record holds in part, an
    outcome the text gives holding no instruction
    (:attr:`terms.Outcome.missing`, ``reads.flip_outcomes_missing``: the
    loss phase types and the walk skips as the card's own drawback; the loss
    a clause parked as "Otherwise" gives is the flip's other outcome since
    record fixes, part four, fix 4, ``reads.parked_flip_otherwise``)."""
    return any(o.missing for o in d.site.record.outcome)


def _flip_as_before(rec: tm.Terms, d: DeathRead) -> tm.Terms:
    """A coin flip the record holds in part read as removal read every typed
    coin flip before either/or outcomes' S7: no outcome of it, so no number
    weighs it (the link's ``branch`` without it), and, where the builder
    reads the shared condition reads, its condition of chance (L5's)."""
    if _reads_conditions(d):
        rec = _flip_condition(rec, d)
    return dataclasses.replace(
        rec, outcome=tuple(o for o in rec.outcome if not o.missing)
    )


#: Every departure of removal's reading from the record: the rewrites of what
#: it read (each on the facts it names), then the values it set, in table
#: order. ``cards`` and the table's exhaustiveness are measured by
#: ``impact/terms-4/shadow.py``, ``delete_with`` by ``impact/terms-4/pairscan.py``.
DEATH: tuple[Departure, ...] = (
    Departure(
        "L5",
        ("conditional", "own_condition"),
        "an 'if you win' whose chance nobody knows (a clash's, CR 701.30d;"
        " flips until a loss) is a condition (reads.effect_conditional reads"
        " it), beside its outcome: the owner's ruling G56 keeps the one"
        " condition value for it; a typed coin flip is weighed at its half"
        " since either/or outcomes' S7, no condition",
        6,
        lambda d: _reads_conditions(d) and _chance(d),
        reads=_flip_condition,
        blocked_by="no number reads an 'if you win' outcome (impact.WEIGHED"
        " weighs no 'won'): with L5 deleted, Fire Juggler's 'Whenever this"
        " creature becomes blocked, clash with an opponent. If you win, this"
        " creature deals 4 damage to each creature blocking it.' would read"
        " as certain",
    ),
    Departure(
        "L5b",
        ("conditional", "own_condition", "branch"),
        "a coin flip the record holds in part (an outcome the text gives holds"
        " no instruction: terms.Outcome.missing) is read as before either/or"
        " outcomes' S7, its condition of chance and no outcome, so neither"
        " number weighs it: weighed, its typed outcome alone would read at its"
        " half beside the outcome it lacks (the slices' rule: a card the fact"
        " does not cover keeps today's reading)",
        # 2 before record fixes, part four, fix 4: Plasma Caster's "Otherwise,
        # this Equipment deals 1 damage to it", a parked "Otherwise" after a
        # flip typed with one outcome, is the flip's other outcome now
        # (reads.parked_flip_otherwise), weighed at its half
        1,
        _flip_held_in_part,
        reads=_flip_as_before,
        blocked_by="the record holds no instruction for Crooked Scales's lost"
        " flip, which phase types and the walk skips as the card's own drawback"
        " (reads.is_own_drawback): 'If you lose the flip, destroy target"
        " creature you control unless you pay {3} and repeat this process.'"
        " (its ruling: 'If you lose again, you get the same choice, and so on."
        " You can keep trying to destroy your opponent's creature as long as you"
        " have mana to pay'): with L5b deleted its win arm would read at a half"
        " alone (theirs 0.524 to 0.374 on Commander), where each {3} paid flips"
        " again (one more flip: 0.75 a win, 0.562), and your own creature lost"
        " is read nowhere: a question for the coordinator (how many repeats the"
        " mana a turn buys), the Outcome.missing hold kept",
    ),
    Departure(
        "L64",
        (
            "conditional",
            "own_condition",
            "decided",
            "sacrifices",
            "spends",
            "counter_uses",
        ),
        "an instruction in a delayed trigger's body reads no 'if you do' of the"
        " clause that creates it, where that wait is on a mandatory instruction"
        " or one the record cannot read",
        # 6 since G62's slice, item 1: Gyrus, Waker of Corpses's and Séance's
        # "you may exile target creature card from your graveyard. If you do"
        # gives up a named kind of card, a payment the record now holds, so
        # their tokens' delayed exile reads the record's wait; 2 since item 2:
        # the record reads a wait on the controller's own free option as no
        # condition (terms.free_choice), which is the row's reading for
        # Hazoret's Favor, Junkyo Bell, Attack-in-the-Box and Erica Ortegas;
        # item 3 narrowed the row to the waits the record cannot read, so it
        # no longer holds those four
        2,
        _held_delayed_wait,
        reads=_no_delayed_wait,
        blocked_by=_DELAYED_WAIT_GAP,
    ),
    Departure(
        "L48",
        ("conditional", "own_condition"),
        "a trigger's event written as a condition (EventTime, MinCoAttackers,"
        " ExceptFirstDrawInDrawStep) is an intervening 'if'",
        50,
        lambda d: _reads_conditions(d) and _event_condition(d) is not MISSING,
        reads=_event_as_intervening,
        # was deleted with L27, which undid it on two Station cards (D-7
        # Battle Cruiser; Dawnsire, Sunstar Dreadnought): the table step's C12
        # deleted L27 for a station tier, so L48 alone turns no fact there now
        # (51 cards to 49), and it is deleted alone. 50 since the table step's
        # C5: Craig Boone, Novac Guard's "When you do" after its mandatory
        # quest counters is no condition now, so the trigger's "Whenever you
        # attack with two or more creatures" (EventTime) is the link's one
        # condition, which L48 alone gives it
    ),
    Departure(
        "L28c",
        ("conditional", "own_condition"),
        "a static toughness reduction, its own or one an effect hands out, under"
        " the static's own condition the record cannot place (phase names it"
        " only by its text, terms._unplaced_held: 'Enchanted creature gets"
        " +3/+0 as long as it's attacking. Otherwise, it gets -2/-1.' —"
        " Tahngarth's Rage) reads no condition, as before the record carried"
        " such a condition (record fixes, part two, fix 4). On Tahngarth's"
        " Rage the reading is RULED (the owner's ruling G68): its -2/-1"
        " 'Otherwise' reads no condition, since not attacking is the"
        " creature's normal state and the controller chooses when to cast the"
        " Aura (0.516 of the opponents' creatures on Commander, not the"
        " condition value's 0.361 nor the rest of it, 0.155)",
        2,
        _static_unread,
        reads=_unread(_unread_carried),
        blocked_by="the record carries a condition there (terms._unplaced_held:"
        " it cannot say what a condition it does not place asks, so it cannot"
        " tell a state of the game from a condition on what the creature the"
        " static applies to is or does, DEATH L32b's shape, or on whose turn"
        " it is, L32c's): with L28c deleted, Tahngarth's Rage's -2/-1"
        " 'Otherwise' would read the condition value (theirs 0.516 to 0.361 on"
        " Commander) where the owner's ruling G68 reads none; Homarid's '-1/-1"
        " as long as there is exactly one tide counter on this creature' (its"
        " own counters, a condition by the owner's ruling G60) moves a link"
        " fact and no number",
    ),
    Departure(
        "L16e",
        ("conditional", "own_condition"),
        "a clause phase left unparsed that waits on an 'if you do' of the"
        " controller's own instruction (a payment, an action or a mandatory"
        " instruction the board does not price) reads no condition for it",
        # 3 since G62's slice, item 2: Lurking Spinecrawler's "you may choose
        # a nonland card in your hand. If you do" is the controller's own free
        # option, no condition by the record (terms.free_choice); item 3
        # narrowed the row's predicate to leave it. 2 since record fixes, part
        # seven, fix 3: Ib Halfheart, Goblin Tactician's "sacrifice it. If you
        # do" gives up the trigger's own object, priced by the record
        # (terms.paid_mandatory: the coordinator's G107, no condition by the
        # owner's ruling on "Do X. If you do, Y" with X mandatory), today's
        # reading, no number moving
        2,
        _recovered_after_yours,
        reads=_drop_after,
        blocked_by="a rate for mana paid as a trigger or a spell resolves: the"
        " row keeps Giant Albatross's 'When this creature dies, you may pay"
        " {1}{U}. If you do, for each creature that dealt damage to this"
        " creature this turn, destroy that creature unless its controller pays"
        " 2 life.' and Which of You Burns Brightest?'s 'you may pay {X}. If you"
        " do, this scheme deals X damage to target opponent ...' at main's"
        " reading (no condition), where the ruling on costs gives the"
        " condition value until such mana is priced (Commander 0.132 to about"
        " 0.092 on each side for Giant Albatross; no row; the use-rate table,"
        " measured on activated abilities, would read about 0.036): a number"
        " move left for its own slice, not a wrong answer",
    ),
    Departure(
        "L16c",
        ("conditional",),
        "a clause phase left unparsed that sacrifices the card itself, on a card"
        " that is no creature, is conditional (read as an Equipment's creature)",
        2,
        lambda d: (
            d.via == VIA_RECOVERED
            and d.route == "sacrifice"
            and "Self" in d.subject
            and not d.site.tree.is_type("Creature")
        ),
        sets=True,
    ),
    Departure(
        "L17c",
        ("decided",),
        "a sacrifice of the controller's own permanent that the controller may"
        " decline at a penalty, of permanents a creature can be among ('you may"
        " sacrifice an artifact, enchantment, or token. If you don't, tap this"
        " creature': reads.punisher_choice; DeathRead.hit) is another player's"
        " decision (removal's reading before slice 4, as L17b's; the record"
        " reads the controller's own 'you may'). One naming no creature (Yawgmoth"
        " Demon's 'you may sacrifice an artifact', no creature on its link) reads"
        " the record's since record fixes, part five, fix 7: certain, no number",
        # 2 before record fixes, part five, fix 7
        1,
        lambda d: _your_own_punisher(d) and d.hit,
        sets=True,
        blocked_by="RULED (the coordinator's G99, under the owner's delegation:"
        " Devouring Sugarmaw keeps its link and its 0.425 on your own side on"
        " Commander): a creature token is among what it can sacrifice, at the"
        " controller's own choice, so reading no creature of yours (0) would"
        " drop a real use; released by a measured supply of your creature"
        " tokens (how often one is the permanent given up). And"
        " the removal number reads what the sacrifice takes off the"
        " link, not the record: with L17c deleted, Devouring Sugarmaw's 'At the"
        " beginning of your upkeep, you may sacrifice an artifact, enchantment,"
        " or token. If you don't, tap this creature.' would count one creature"
        " of yours sacrificed at every upkeep it is out (0.425 to 1.695 on"
        " Commander, your side), because the link holds no narrowing for 'an"
        " artifact, enchantment, or token' (narrowed is empty) and"
        " impact.per_use counts the card itself among the creatures of yours a"
        " use can take (its out), though a nontoken Horror is none of the three:"
        " a creature is found at every upkeep, where by the text one leaves only"
        " when the controller picks an artifact or enchantment creature or a"
        " creature token",
    ),
)


def _cost_words(s: tm.Site) -> tuple[str, ...]:
    """The count-once whitelist's words for the cost leaves the record holds
    unmeasured (:func:`terms.unmeasured_costs`, ``supplies.COST_WORDS``)."""
    return tuple(dict.fromkeys(map(cost_word, tm.unmeasured_costs(s))))


def _cost_word_keys(s: tm.Site) -> tuple[tm.TermsKey, ...]:
    """The keys of the cost leaves :func:`_cost_words` reads, one a word, in
    its order (:func:`terms.unmeasured_costs`' payments)."""
    pay = s.terms.payments
    return tuple(
        k
        for k in s.record.gives_up
        if (p := pay.get(k)) is not None
        and p.when == "activation"
        and p.supply == "unmeasured"
    )


def _in_cost_order(
    d: DeathRead, s: tm.Site, added: list[tuple[tm.TermsKey, str]]
) -> tuple[str, ...]:
    """The record's count-once words (read at ``s``) and the words rows add
    at the cost leaves they name, in the order the whitelist wrote them: the
    order of the ability's cost leaves (``reads.iter_cost_leaves``, as
    ``supplies.cost_blockers`` walks them), each word once."""
    order = {
        key: i
        for i, key in enumerate(
            d.site.terms.key_of(leaf)
            for leaf in iter_cost_leaves(getattr(d.root, "cost", None))
        )
        if key is not None
    }
    words = [*zip(_cost_word_keys(s), tm.unmeasured_costs(s), strict=True)]
    pairs = [(k, cost_word(leaf)) for k, leaf in words] + added
    pairs.sort(key=lambda kw: order.get(kw[0], len(order)))
    return tuple(dict.fromkeys(w for _k, w in pairs))


#: Each use fact of the card's own activated ability the record derives, by
#: the name :func:`use_facts` gives it (``deaths.use_record_facts``).
USE_DERIVED: Mapping[str, Callable[[tm.Site], Any]] = {
    "cost_spends": tm.supplies_spent,
    "cost_words": _cost_words,
}


def _unmeasured_land(p: tm.Payment | None) -> bool:
    """A land given up whose supply the count-once whitelist does not measure
    (a land of a land type: "Sacrifice a Forest or Plains")."""
    return p is not None and p.what == "land" and p.supply == "unmeasured"


def _any_land_type(rec: tm.Terms, d: DeathRead) -> tm.Terms:
    """The record without the lands of a land type the mana number reads as a
    measured supply (``supplies.cost_spend`` with ``any_land_type``)."""
    pay = d.site.terms.payments
    return dataclasses.replace(
        rec, gives_up=tuple(k for k in rec.gives_up if not _unmeasured_land(pay.get(k)))
    )


def _lands_of_a_type(d: DeathRead) -> bool:
    return (
        d.via == VIA_USE
        and d.any_land_type
        and any(map(_unmeasured_land, tm.activation_payments(d.site)))
    )


#: What the record writes for a cost leaf phase could not parse.
_UNPARSED_COST = tm.UNPLACED_COSTS["Unimplemented"]


def _unparsed_costs(d: DeathRead) -> tuple[tuple[tm.TermsKey, str], ...]:
    """The cost leaves of the ability phase could not parse, each with the
    whitelist's word for it ('unimplemented', its tag): each leaf's own
    record holds the reason it is unplaced, and the ability's record gives it
    up as no payment (it is left out of the ability's ``gives_up``)."""
    ab = d.site.key
    return tuple(
        (key, cost_word("Unimplemented"))
        for key, rec in d.site.terms.items()
        if key.origin == ab.origin
        and key.unit == ab.unit
        and key.path[:1] == ("costs",)
        and rec.role == "cost"
        and _UNPARSED_COST in rec.unplaced
    )


def _removal_list_fragments(d: DeathRead) -> frozenset[tm.TermsKey]:
    """The keys of the cost leaves phase could not parse that continue a
    counter removal's filter, a list phase split at its commas ("Remove a
    counter from an artifact, creature, land, or planeswalker you control" —
    Soul Diviner: a ``RemoveCounter`` from an artifact, then ``creature``,
    ``land``, ``or planeswalker you control``)."""
    keys: set[tm.TermsKey] = set()
    continues = False
    for leaf in iter_cost_leaves(getattr(d.root, "cost", None)):
        tag = tag_of(leaf)
        if tag == "Unimplemented" and continues:
            key = d.site.terms.key_of(leaf)
            if key is not None:
                keys.add(key)
            continue
        continues = tag == "RemoveCounter"
    return frozenset(keys)


_Words = tuple[tuple[tm.TermsKey, str], ...]


def _unparsed_split(d: DeathRead) -> tuple[_Words, _Words]:
    """:func:`_unparsed_costs`, split into the leaves L60 holds and the
    removal's list fragments L60b holds (:func:`_removal_list_fragments`,
    walked only where a leaf is unparsed)."""
    costs = _unparsed_costs(d)
    if not costs:
        return (), ()
    cut = _removal_list_fragments(d)
    return (
        tuple(kw for kw in costs if kw[0] not in cut),
        tuple(kw for kw in costs if kw[0] in cut),
    )


def _unparsed_elsewhere(d: DeathRead) -> _Words:
    """L60's words: an unparsed leaf but a removal's list fragment."""
    return _unparsed_split(d)[0]


def _unparsed_fragments(d: DeathRead) -> _Words:
    """L60b's words: a removal's list fragment."""
    return _unparsed_split(d)[1]


USES: tuple[Departure, ...] = (
    Departure(
        "L30",
        ("cost_words",),
        "the mana number reads a land of any land type given up ('Sacrifice a"
        " Forest or Plains' — Knight of the Reliquary) as a measured supply,"
        " no count-once word (supplies.lands_only any_land_type)",
        1,
        _lands_of_a_type,
        reads=_any_land_type,
        families=("mana",),
    ),
    Departure(
        "L60",
        ("cost_words",),
        "a cost leaf phase could not parse, which the shared clause grammar"
        " does not read, is the count-once word 'unimplemented'"
        " (supplies.cost_blockers: its tag)",
        # 13 before record fixes, part six, fix 7: Ion Storm's counter removal
        # is read by the grammar (supplies.unparsed_cost_read), the grandeur
        # cards' cut name is written whole (misparsed_shapes), and Soul
        # Diviner's list fragments are L60b's
        7,
        lambda d: d.via == VIA_USE and bool(_unparsed_elsewhere(d)),
        words=_unparsed_elsewhere,
        blocked_by="the record holds no payment for these costs, each an act"
        " outside the game's own actions or a clause phase cut into the cost,"
        " on cards legal nowhere ('{A}' acorn counters, Acornelia, Fashionable"
        " Filcher; a throw, Clay Pigeon; a node marked, Gold Mine; a secret"
        " word, The Secret Lair; Built Bear's '2 points', Loopy Lobster's"
        " 'Vigilance.' and Mijo, the Bull's 'When ~ enters' read as costs): with"
        " L60 deleted Built Bear would read 0.919 to 4.151 mana on Commander,"
        " Loopy Lobster 1.712 to 1.766 cards and The Secret Lair 0.212 to 0.300"
        " cards, on costs no input measures",
        families=("removal", "card draw", "mana"),
    ),
    Departure(
        "L60b",
        ("cost_words",),
        "a cost leaf phase could not parse that continues a counter removal's"
        " filter, a list phase split at its commas ('Remove a counter from an"
        " artifact, creature, land, or planeswalker you control' — Soul"
        " Diviner), is the count-once word 'unimplemented'",
        1,
        lambda d: d.via == VIA_USE and bool(_unparsed_fragments(d)),
        words=_unparsed_fragments,
        blocked_by="the shared clause grammar reads no list of card types, so"
        " the removal's filter keeps phase's first type (an artifact) and the"
        " fragments stay unplaced; no number moves with L60b deleted (the"
        " removal's own word, 'counters it cannot count', holds the ability to"
        " one use, the owner's G85: 0.541 cards on Commander)",
        families=("card draw",),
    ),
)


def use_facts(d: DeathRead) -> dict[str, Any]:
    """The use facts of the card's own activated ability the record derives
    (:data:`USE_DERIVED`), each read as every row of :data:`USES` whose
    predicate holds and that names it rewrites the record, then the words
    the rows add at the cost leaves they name, each in its leaf's place among
    the record's (:func:`_in_cost_order`: the order the whitelist wrote them;
    on Mijo, the Bull's ability, whose first cost leaf phase could not parse,
    'unimplemented' before 'effectcost')."""
    rows = [dep for dep in USES if dep.applies(d)]
    facts: dict[str, Any] = {
        name: derive(_read_for(name, rows, d)) for name, derive in USE_DERIVED.items()
    }
    added = [kw for dep in rows if dep.words is not None for kw in dep.words(d)]
    if added:
        facts["cost_words"] = _in_cost_order(d, _read_for("cost_words", rows, d), added)
    return facts


def death_facts(d: DeathRead, *, share: tm.Share | None = None) -> dict[str, Any]:
    """The removal facts of one leave link (:data:`DEATH_DERIVED`): each
    derived from the record as every row of :data:`DEATH` whose predicate
    holds and that names the fact reads it, read on ``share``
    (:func:`_read_for`), then the rows' values in table order (one value for
    every fact a row names, a value per fact, or one a row computes from the
    read)."""
    rows = [dep for dep in DEATH if dep.applies(d)]
    facts: dict[str, Any] = {
        name: derive(tm.carried(_read_for(name, rows, d, share), d.carries))
        for name, derive in DEATH_DERIVED.items()
    }
    return _settle(rows, d, facts)


# ── slice 5: the token links (the body links) ──────────────────────────────────


@dataclass(frozen=True)
class BodyRead:
    """What a departure's predicate reads of one body link (``links.bodies``):
    the record it is read at (``site``: the instruction that makes the token),
    the card's unit whose walk built it, the root that walk starts from (the
    unit's node, which the shared trigger reads take: :func:`_event_condition`),
    that instruction, the share the facts are read on (:func:`body_facts`
    sets it: the controller's, whose tokens a body link counts), and the link
    facts the link carries that read a condition's words as what they are
    (:attr:`terms.Condition.read_as`: ``x_needed``, ``bodies.BodyLink
    .x_needed``)."""

    site: tm.Site
    unit: AbilityUnit
    root: object
    node: object
    share: tm.Share | None = None
    carries: frozenset[str] = frozenset()


#: Each token fact the record derives, by the link field it fills. The token
#: count (``impact.bodies``) reads none of them yet: :data:`BODY` turns each
#: back to what it reads.
BODY_DERIVED: Mapping[str, Callable[[tm.Site], Any]] = {
    "conditional": tm.conditional,
    "own_condition": tm.own_condition,
    "cast_elsewhere": tm.cast_elsewhere,
    "optional": tm.optional,
    "opponent_decides": tm.decided,
    "sacrifices": tm.creatures_given,
    "spends": tm.supplies_given,
    "counter_uses": tm.counters_given,
    "branch": branches,
}

#: What the token count reads of every fact (:data:`BODY_DERIVED`): no
#: condition, no decider, no option, no creature, supply or counter given up,
#: no outcome.
NO_BODY_TERMS: Mapping[str, Any] = {
    "conditional": False,
    "own_condition": False,
    "cast_elsewhere": False,
    "optional": False,
    "opponent_decides": False,
    "sacrifices": 0,
    "spends": (),
    "counter_uses": None,
    "branch": (),
}


def _on_share(d: BodyRead) -> tm.Site:
    """The link's site with its record read on the link's share."""
    return dataclasses.replace(d.site, record=tm.resolved(d.site.record, d.share))


#: Which row a condition the record places on a token instruction falls to:
#: an activation restriction (no row since the token count's slice 1 deleted
#: L1b: the number reads it, G52), the X its caster pays (no row since the
#: token count's slice 2: the link carries it as its X, ``BodyLink.x_needed``,
#: and reads no condition there, ``terms.carried``), a check its controller
#: meets by picking their own object (L1z), any other check of the
#: instruction's own chosen target (no row since the token count's slice 2:
#: the one condition value, G100), a first clause's condition the record
#: carries onto an instruction that has none of its own (L1aa), any other (no
#: row since the token count's slice 2 deleted L1c: the one condition value).
_RESTRICTION, _X_PAID, _OWN_PICK = "restriction", "x paid", "own pick"
_OWN_TARGET, _PLAIN = "own target", "plain"
_FIRST_CLAUSE_ONLY = "first clause only"


def _checks_a_target(leaf: object) -> bool:
    """A condition leaf that checks the object an instruction targets: phase's
    ``TargetMatchesFilter`` (what ``reads.target_check`` reads, whatever its
    filter's shape: "If that creature was blue or black" is an ``Or``), or a
    mana value of the ability's ``Recipient`` ("If its mana value is 2 or
    less")."""
    if tag_of(leaf) == "TargetMatchesFilter":
        return True
    if tag_of(leaf) not in ("QuantityCheck", "QuantityComparison"):
        return False
    lhs = getattr(leaf, "lhs", None)
    qty = getattr(lhs, "qty", None) if tag_of(lhs) == "Ref" else lhs
    return (
        tag_of(qty) == "ObjectManaValue"
        and tag_of(getattr(qty, "scope", None)) == "Recipient"
    )


def _own_target_checks(d: BodyRead) -> frozenset[str]:
    """The conditions (as :func:`terms.condition_leaf` writes them) in the
    link's unit that check what the unit's own instructions target: none
    where no instruction of the unit targets an object other than the card
    itself (``reads.effect_targets``: a trigger's "that creature" is the
    event's object, Andúril, Flame of the West; a cast trigger's "its mana
    value" the spell's, Obscura Ascendancy, whose own counter goes on the
    card)."""
    unit = d.unit
    if not any(
        effect_targets(unit.node, c.node, unit)
        and tag_of(getattr(c.node, "target", None)) != "SelfRef"
        for c in unit.effects
    ):
        return frozenset()
    return frozenset(
        tm.condition_leaf(node)
        for node in iter_typed_nodes(unit.node)
        if any(map(_checks_a_target, tm.condition_leaves(node)))
    )


def _aimed(unit: AbilityUnit) -> list[object]:
    """What the unit's instructions target other than the card itself and
    an object an earlier instruction named (``reads.effect_targets``)."""
    return [
        target
        for c in unit.effects
        if effect_targets(unit.node, c.node, unit)
        and tag_of(target := getattr(c.node, "target", None))
        not in ("SelfRef", "ParentTarget")
    ]


def _yours_to_pick(unit: AbilityUnit, target: object) -> bool:
    """Whether an object the unit aims is one its controller picks among
    their own or among the cards in a graveyard: a card in a graveyard
    (``reads.filter_inzone_zones``), an object they control (its filter's
    controller), or an attacking creature on a trigger on the card's own
    attack (CR 508.1a: "The active player chooses which creatures that they
    control, if any, will attack")."""
    return (
        "Graveyard" in filter_inzone_zones(target)
        or filter_controller(target, unit) == "You"
        or (
            "Attacking" in filter_predicates(target)
            and unit.trigger_event == "attacks"
            and tag_of(trigger_watched(unit.node)) == "SelfRef"
        )
    )


def _own_pick_checks(d: BodyRead) -> frozenset[str]:
    """The checks of a target (:func:`_checks_a_target`, as
    :func:`terms.condition_leaf` writes them) the controller meets by picking
    their own object, the coordinator's G100 as revised: where every object
    the unit aims is theirs to pick (:func:`_yours_to_pick`: "Return target
    creature card from your graveyard to the battlefield. If it's an Elf" —
    Return Upon the Tide; "Exile target card from an opponent's graveyard.
    If it was a creature card" — Ethereal Absolution), or the check itself
    asks that the target was theirs ("If you controlled that artifact" —
    Gleeful Demolition: the check's filter's controller)."""
    unit = d.unit
    aimed = _aimed(unit)
    every = bool(aimed) and all(_yours_to_pick(unit, t) for t in aimed)
    return frozenset(
        tm.condition_leaf(node)
        for node in iter_typed_nodes(unit.node)
        if any(
            _checks_a_target(leaf)
            and (every or filter_controller(getattr(leaf, "filter", None)) == "You")
            for leaf in tm.condition_leaves(node)
        )
    )


def _condition_kind(d: BodyRead, c: tm.Condition) -> str:
    """The row a condition falls to (:data:`_RESTRICTION` and the rest): one
    the record marks as an X the caster pays (:attr:`terms.Condition.read_as`
    ``x_needed``) is :data:`_X_PAID`; a check of the unit's own target, which
    the record marks (``narrowed``) or the structure shows
    (:func:`_own_target_checks`), is L1z's where the controller meets it by
    picking their own object (:func:`_own_pick_checks`) and
    :data:`_OWN_TARGET` otherwise; a first clause's condition carried onto an
    instruction whose every open condition is such a carry (``placed``
    ``first_clause``) is L1aa's."""
    if c.placed == "restriction":
        return _RESTRICTION
    if c.read_as == "x_needed":
        return _X_PAID
    if c.read_as == "narrowed" or c.leaf in _own_target_checks(d):
        return _OWN_PICK if c.leaf in _own_pick_checks(d) else _OWN_TARGET
    if c.placed == "first_clause" and all(
        o.placed == "first_clause" for o in tm.open_conditions(d.site)
    ):
        return _FIRST_CLAUSE_ONLY
    return _PLAIN


def _open_condition(kind: str) -> Callable[[BodyRead], bool]:
    """An open condition gating the instruction (:func:`terms.open_conditions`)
    of the row ``kind`` (:func:`_condition_kind`)."""
    return lambda d: any(
        _condition_kind(d, c) == kind for c in tm.open_conditions(d.site)
    )


def _without_condition(kind: str) -> Callable[[tm.Terms, BodyRead], tm.Terms]:
    """The record without its conditions of the row ``kind``."""
    return lambda rec, d: _without(rec, lambda c: _condition_kind(d, c) == kind)


def _waits_on(*waits: str) -> Callable[[BodyRead], bool]:
    """An "if you do" the record reads as a condition
    (:func:`terms.after_is_condition`) on an instruction of the controller's
    own or of no one's that waits on one of ``waits``
    (:attr:`terms.After.waits_on`), read on the link's share."""

    def test(d: BodyRead) -> bool:
        s = _on_share(d)
        a = s.record.after
        return (
            a is not None
            and a.decider in (None, "you")
            and a.waits_on in waits
            and tm.after_is_condition(s)
        )

    return test


def _waited_on(d: BodyRead) -> object:
    """The instruction the link's "if you do" waits on (the record's
    ``After.on``), found among the nodes of the link's unit; ``None`` where
    the record names none or it is not there."""
    a = d.site.record.after
    if a is None or a.on is None:
        return None
    key_of = d.site.terms.key_of
    return next((x for x in iter_typed_nodes(d.unit.node) if key_of(x) == a.on), None)


#: What an "if you do" after a mandatory instruction the board does not price
#: waits on, where the record names nothing given up (``After.what`` empty):
#: the card itself, another player's sacrifice, a card of another player's.
_ITSELF, _THEIR_SACRIFICE, _THEIR_CARD = "itself", "their sacrifice", "their card"


def _mandatory_shape(d: BodyRead) -> str:
    """Which shape a mandatory wait with nothing given up named is
    (:data:`_ITSELF` and the rest), ``""`` for any other: the instruction
    waited on acts on the card itself (``boosts.named_object``: the card, or
    an "it" the shared read places nowhere, which on such a trigger is the
    card: "return it to its owner's hand. If you do" — Riders of the Mark),
    is a sacrifice of another player's permanent, which its controller makes
    (CR 701.21a: "its controller moves it from the battlefield directly to its
    owner's graveyard"), or moves a card another player owns or controls."""
    a = _on_share(d).record.after
    if a is None or a.waits_on != "mandatory" or a.what:
        return ""
    on = _waited_on(d)
    if on is None:
        return ""
    target = getattr(on, "target", None)
    named = named_object(d.unit, on)
    if tag_of(named) == "SelfRef" or (
        named is None and tag_of(target) == "ParentTarget"
    ):
        return _ITSELF
    if any(controller_side(o) == "opponents" for o in filter_owners(target)):
        return _THEIR_SACRIFICE if tag_of(on) == "Sacrifice" else _THEIR_CARD
    return ""


def _mandatory(shape: str) -> Callable[[BodyRead], bool]:
    """An "if you do" the record reads as a condition after a mandatory
    instruction, of the shape ``shape`` (:func:`_mandatory_shape`): the rows
    split off L1e (L1v, L1x, L1eg; L1e and L1w were deleted in the token
    count's slice 1)."""
    waits = _waits_on("mandatory")
    return lambda d: waits(d) and _mandatory_shape(d) == shape


def _mandatory_from_a_graveyard(d: BodyRead) -> bool:
    """L1eg: an "if you do" the record reads as a condition after a mandatory
    instruction that gives up cards from a graveyard (``After.what``
    ``graveyard_cards``)."""
    a = _on_share(d).record.after
    return _mandatory("")(d) and a is not None and "graveyard_cards" in a.what


def _pays_after_a_mandatory_reflexive(d: BodyRead) -> bool:
    """An "if you do" the record reads as a condition after an option under a
    condition of its own, where that option is the controller's own "you may
    pay" (phase's ``PayCost``) and its only condition is a "when you do"
    after a mandatory instruction, which G47 reads as none
    (:func:`terms.reflexive_on_mandatory`: "exile it instead. When you do,
    you may pay {2}. If you do, create" — Valentin, Dean of the Vein): what
    is left is a payment (the shape L1d held until the token count's slice 2
    deleted it), not L1y's."""
    if not _waits_on("conditional_option")(d):
        return False
    a = d.site.record.after
    on = d.site.terms.get(a.on) if a is not None and a.on is not None else None
    return (
        on is not None
        and a is not None
        and a.relation == "did"
        and not on.conditions
        and on.after is not None
        and tm.reflexive_on_mandatory(on.after)
        and any(tm.your_option(x, share=d.share) for x in on.decides)
        and tag_of(_waited_on(d)) == "PayCost"
    )


def _after_option_under_a_condition(relation: str) -> Callable[[BodyRead], bool]:
    """An "if you do" (``did``) or "if you don't" (``did_not``) the record
    reads as a condition after an option under a condition of its own
    (:attr:`terms.After.waits_on` ``conditional_option``): L1y's shape (L1f's,
    "if you do", deleted in the token count's slice 1)."""
    waits = _waits_on("conditional_option")

    def test(d: BodyRead) -> bool:
        a = d.site.record.after
        return (
            waits(d)
            and a is not None
            and a.relation == relation
            and not _pays_after_a_mandatory_reflexive(d)
        )

    return test


def _carried_unless(x: tm.Decider) -> bool:
    """Another player's "unless" the record carries to the instruction from
    an earlier one ("Counter target spell unless its controller pays {1}.
    You create a 1/1 colorless Eldrazi Scion creature token." — Abstruse
    Interference: phase writes a spell's "unless" on its first clause, the
    root wrapper, and the record reads it per instruction)."""
    return x.how == "unless" and x.carried and x.who != "you"


def _either_players_trigger_unless(x: tm.Decider) -> bool:
    """An "unless" on the trigger whose payer the record names as either
    player ("When this creature enters, create a 1/1 blue Wizard creature
    token with "{1}, Sacrifice this token: Counter target noncreature spell
    unless its controller pays {1}."" — Mage's Attendant: phase writes the
    made token's own "unless" on the trigger that makes it)."""
    return (
        x.how == "unless" and x.written == "unless_trigger" and x.who == "either_player"
    )


def _holds_decider(
    test: Callable[[tm.Decider], bool],
) -> Callable[[BodyRead], bool]:
    """A row's predicate: the record, on the link's share, holds a decider
    ``test`` names."""
    return lambda d: any(map(test, _on_share(d).record.decides))


def _no_option_of_yours(rec: tm.Terms, d: BodyRead) -> tm.Terms:
    """The record with no "you may" of the controller's taken for it
    (:func:`terms.your_option`, on the link's share)."""
    return dataclasses.replace(
        rec,
        decides=tuple(x for x in rec.decides if not tm.your_option(x, share=d.share)),
    )


def _in_outcome(kind: str) -> Callable[[BodyRead], bool]:
    """The instruction sits in an exclusive outcome of ``kind``
    (:attr:`terms.Outcome.kind`)."""
    return lambda d: any(o.kind == kind for o in d.site.record.outcome)


def _no_outcome(kind: str) -> Callable[[tm.Terms, BodyRead], tm.Terms]:
    """The record without its exclusive outcomes of ``kind``."""
    return lambda rec, _d: dataclasses.replace(
        rec, outcome=tuple(o for o in rec.outcome if o.kind != kind)
    )


def _flip_with_no_share(d: BodyRead) -> bool:
    """L1pn: the instruction sits in a coin flip whose chance the record does
    not fix (:attr:`terms.Outcome.share` ``None``): "flip a coin until you
    lose a flip. For each flip you won, create a token that's a copy of that
    creature." (Mirror March); "Flip X coins. For each flip you win, create a
    2/2 green Sheep creature token named Rabid Sheep." (Flock of Rabid
    Sheep)."""
    return any(o.kind == "flip" and o.share is None for o in d.site.record.outcome)


def _own_pick_instead(d: BodyRead) -> bool:
    """L1lz: the instruction sits in an "instead" and the record places on it
    a check its controller meets by picking their own object (L1z's
    :data:`_OWN_PICK`): "create a tapped and attacking token that's a copy of
    another target attacking creature. If that creature is a Kraken,
    Leviathan, Octopus, or Serpent, create two of those tokens instead."
    (Krothuss, Lord of the Deep)."""
    return _in_outcome("instead")(d) and _open_condition(_OWN_PICK)(d)


def _without_condition_and_otherwise(rec: tm.Terms, d: BodyRead) -> tm.Terms:
    """L1cn's reading: the record without its :data:`_PLAIN` conditions and
    without its "otherwise" outcome (the token count's reading before its
    slice 2, the coordinator's G103)."""
    return _no_outcome("otherwise")(_without_condition(_PLAIN)(rec, d), d)


def _condition_beside_a_weighed_otherwise(d: BodyRead) -> bool:
    """L1cn: the instruction sits in the arm of an "otherwise" its condition
    does not give (:func:`terms.weighed_otherwise`) and the record also
    places a condition of its own on it (:data:`_PLAIN`): two complementary
    "if"s read as an "otherwise" and a condition ("If it's a land card,
    create a Treasure token. If it's a nonland card, create a 2/2 black Rogue
    creature token." — Currency Converter)."""
    return tm.weighed_otherwise(d.site) and _open_condition(_PLAIN)(d)


#: The token count reads no term (the census's L1: ``bodies.BodyLink`` had no
#: field for one): every place the record's literal views give a token link a
#: term is one row here, turning it back to :data:`NO_BODY_TERMS`, one shape
#: a row, split by what the rulings do with the shape (the comment above each
#: row: the ruling the next slice applies, or the ruling that holds it). The
#: rows rewrite what the derivation reads, so a link with two shapes is turned
#: by either row deleted alone. Since the token count's slice 0 the token count
#: reads every fact through the shared pieces (``impact.bodies``), and the
#: rows whose deletion moved no number are gone (L1i, L1k, L1m but L1my, L1r,
#: L1s). The token count's slice 1 deletes L1j (a cast elsewhere, never the
#: counted cast), L1b (an activation restriction on a state, G52) and the
#: small "if you do" rows, L1e, L1w, L1f and L1g (G54, ONE-VALUE, COST),
#: holding Hofri Ghostforge behind L1eg, split off L1e, and adds L48, the one
#: row that gives a fact the record does not (the other tables' L48: a
#: trigger's event written as a condition, G48). Its slice 2 deletes the
#: condition rows, L1a (a trigger at every player's step, held whole), L1c (a
#: condition the record places), L1d (a payment the board does not price)
#: and L1h (another player's decision): ONE-VALUE, COST and G55, each at the
#: one condition value, a repeating maker under the count-once ceiling; it
#: reads an X its caster pays as the link's X (``BodyLink.x_needed``) and a
#: check of an opposing target at the one value (the coordinator's G100 as
#: revised), keeps L1z for a check the controller meets by picking their own
#: object (G100: no condition), and holds Currency Converter behind L1cn
#: (G103). Its slice 3 deletes the outcome rows: L1l (an "instead", R13 and
#: either/or outcomes' S8; on a repeating maker G57, its add read whole at
#: the value, no one-use cap), keeping it on L1z's links as L1lz, held with
#: L1z; L1n (an "otherwise", S5; the arm its condition does not give at the
#: rest of the value each use, the coordinator's G101), L1cn holding
#: Currency Converter's outcome too (G103); L1o (a die's row at the faces it
#: covers, S4), L1p (a coin flip at a half each flip, G56) and L1q (a mode
#: chosen at random at its share, S3), keeping a flip the record holds no
#: share for at the reading before as L1pn (G102).
#: ``cards`` counts every card the bulk holds whose links the row alone turns
#: (35,454; ``impact/terms-5-tokens/tablescan5.py``, the kit's table scan with
#: this table added).
BODY: tuple[Departure, ...] = (
    # held by the coordinator's G100 as revised: a check of the controller's
    # own card or permanent they choose, or of a card in a graveyard to
    # exile, reads no condition (the number the token count read before)
    Departure(
        "L1z",
        ("conditional", "own_condition"),
        "a check of the instruction's own chosen target that its controller"
        " meets by picking their own object (a card in a graveyard, an object"
        " they control, an attacker in the card's own attack, a check that the"
        " target was theirs) is no condition of the token count",
        8,
        _open_condition(_OWN_PICK),
        reads=_without_condition(_OWN_PICK),
        blocked_by="held by G100 as revised (no condition) until the record"
        " settles a check its controller meets by picking their own object for"
        " every number, as it settles backup's 'If that's another creature'"
        " (reads.met_by_own_pick): with L1z deleted, a token the controller"
        " gets by picking their own would read the condition value (Gleeful"
        " Demolition's 'If you controlled that artifact' 2.582 to 1.807 on"
        " Commander, Return Upon the Tide's 'If it's an Elf' 1.635 to 1.144)",
        # the "instead" its check gives on its links (L1lz) goes with it:
        # deleted first, the arm it replaces would be weighed at the rest of a
        # condition L1z reads as none
        delete_with=("L1lz",),
    ),
    # held: a condition gates the clause it opens (WHERE-PUT; CR 608.2c: "read
    # the whole text and apply the rules of English to the text")
    Departure(
        "L1aa",
        ("conditional", "own_condition"),
        "a first clause's condition the record carries onto a token instruction"
        " with no condition of its own is no condition of the token count",
        1,
        _open_condition(_FIRST_CLAUSE_ONLY),
        reads=_without_condition(_FIRST_CLAUSE_ONLY),
        blocked_by="the record carries the condition of a sentence's first clause"
        " onto every instruction of the sentence, and of the sentences after"
        " it, where the text gates only the clause it opens (Springheart"
        " Nantuko's 'you may pay {1}{G} if this permanent is attached to a"
        " creature you control. If you do, create a token that's a copy of that"
        " creature. If you didn't create a token this way, create a 1/1 green"
        " Insect creature token': the attachment gates the payment, the Insect"
        " comes whenever no copy was made): with L1aa deleted, a token the text"
        " gives unconditionally would read the condition value",
    ),
    # held, split off L1e in the token count's slice 1: a mandatory move of a
    # card out of the controller's graveyard ("Whenever another nontoken
    # creature you control dies, exile it. If you do, create a token that's a
    # copy of that creature" — Hofri Ghostforge), whose supply the owner's COST
    # names as measured ("cards in the graveyard") and the record reads as a
    # condition (terms.paid_mandatory prices the card itself and the
    # whitelist's supplies alone)
    Departure(
        "L1eg",
        ("conditional", "own_condition"),
        "an 'if you do' after a mandatory move of a card out of a graveyard is"
        " no condition of the token count",
        1,
        _mandatory_from_a_graveyard,
        reads=_drop_after,
        blocked_by="held by G105 (no condition, 1.141 on Commander) until the"
        " record prices a graveyard card given up on resolution: the owner's COST names"
        " 'cards in the graveyard' a measured supply ('A cost is priced by"
        " supply where the board measures it, and is a condition where it does"
        " not'), and the card Hofri Ghostforge exiles is the one whose death"
        " set the trigger off (G54's reason for the card itself: 'always"
        " payable'), while the record reads the wait as a condition"
        " (terms.paid_mandatory): with L1eg deleted, Hofri Ghostforge reads"
        " the condition value under the ceiling (1.141 to 0.602 on Commander,"
        " 0.698 to 0.489 limited, 0.495 to 0.347 Brawl)",
    ),
    # G54: "Giving up the card itself is always payable and is no condition"
    Departure(
        "L1v",
        ("conditional", "own_condition"),
        "an 'if you do' after a mandatory instruction on the card itself (exile,"
        " return or convert it) is no condition of the token count",
        # 3 before the token count's slice 2: Riders of the Mark's intervening
        # "if this creature attacked this turn" is read since (L1c deleted),
        # so L1v alone no longer moves its condition
        2,
        _mandatory(_ITSELF),
        reads=_drop_after,
        blocked_by="the record names nothing given up for the wait (After.what"
        " empty, not the card itself), so terms.paid_mandatory does not read"
        " G54's card itself there (Liliana, Heretical Healer's 'exile Liliana"
        " (...) If you do', Soundwave, Sonic Spy's 'convert Soundwave. If you"
        " do'; Riders of the Mark's 'return it', an 'it' the shared read cannot"
        " place): with L1v deleted, these would read the condition value",
    ),
    # held: "exile up to one target creature card from an opponent's graveyard.
    # If you do" is the controller's option, which phase's parse drops
    Departure(
        "L1x",
        ("conditional", "own_condition"),
        "an 'if you do' after a mandatory move of a card another player owns"
        " is no condition of the token count",
        1,
        _mandatory(_THEIR_CARD),
        reads=_drop_after,
        blocked_by="phase's parse drops the 'up to' of Uchuulon's 'exile up to"
        " one target creature card from an opponent's graveyard. If you do'"
        " (no up_to, no TargetOnly), so the record reads the wait as on a"
        " mandatory instruction where the text gives the controller's option"
        " (G62, G84): with L1x deleted, it would read the condition value",
    ),
    # FREE-DECLINE: "An 'if you don't' after the controller's own free option
    # is no condition": declining is open whether or not the option's own
    # condition holds
    Departure(
        "L1y",
        ("conditional", "own_condition"),
        "an 'if you don't' after an option of the controller's under a"
        " condition of its own is no condition of the token count",
        3,
        _after_option_under_a_condition("did_not"),
        reads=_drop_after,
        blocked_by="terms.after_is_condition reads a free decline only after a"
        " free option or an action of the controller's, decided by the"
        " controller, not after an option under a condition of its own (the"
        " wait's waits_on 'conditional_option' and its decider None on every"
        " such link: Fishing Gear's 'If it's a permanent card, you may put it"
        " onto the battlefield (...) If you don't, create'): with L1y deleted,"
        " a token the controller always gets by declining would read the"
        " condition value",
        # its "if you don't" outcome (L1my) goes with it: deleted first, the
        # arm would be weighed beside L1y's condition
        delete_with=("L1my",),
    ),
    # held by the coordinator's G103: two complementary "if"s the record reads
    # as an "otherwise" AND a condition keep the token count's reading before
    # its slice 2 (Currency Converter): the condition and, since L1n was
    # deleted in its slice 3, the "otherwise" outcome too, or the arm would
    # read the rest of the condition's value each use besides
    Departure(
        "L1cn",
        ("conditional", "own_condition", "branch"),
        "a condition the record places on an instruction in the arm of an"
        " 'otherwise' its condition does not give, and that outcome, are no"
        " condition and no exclusive outcome of the token count",
        1,
        _condition_beside_a_weighed_otherwise,
        reads=_without_condition_and_otherwise,
        blocked_by="held by G103 at the token count's reading before its slice 2"
        " (2.447 on Commander) until the record reads two complementary 'if's"
        " as one condition each: Currency Converter's 'If it's a land card,"
        " create a Treasure token. If it's a nonland card, create a 2/2 black"
        " Rogue creature token' is read as an 'otherwise' whose arm also"
        " carries the second 'if' as a condition, so with L1cn deleted it"
        " would read the condition value and the rest of the 'otherwise''s"
        " value every use, 0.70 x 0.30 x 2.447 = 0.514 (no one-use cap, the"
        " owner's ruling of 2026-12-09)",
    ),
    # G48: "An event's qualifier keeps the condition value until the event's
    # rate reads it (...) A state condition written on a trigger stays a
    # condition for good": the other tables' L48, the same predicate and
    # reading (the trigger's own condition that is its event, added as an
    # intervening "if"), so one deletion, when the event's rate reads the
    # qualifier, reaches the four numbers. It ADDS a condition the record
    # does not place (the record reads the event as no terms,
    # terms.TRIGGER_EVENT_CONDITIONS), as the other three tables' L48 does;
    # it comes after the rows that drop a condition (L1z, L1aa, L1cn), which
    # would drop it too. A station tier phase writes as the trigger's
    # EventTime (D-7 Battle Cruiser's "3+ | At the beginning of combat on
    # your turn", Type-03 Borg Vessel; terms._station_tier) is such a state
    # (G53: a station tier is a condition), which the record also places on
    # the granting static: added here beside it, it is one condition, read
    # once (its delete_with, L1c, went with L1c in the token count's slice
    # 2: with L1c gone the record's own tier is read, so L48 deleted alone
    # leaves the condition the record gives).
    Departure(
        "L48",
        ("conditional", "own_condition"),
        "a trigger's event written as a condition (EventTime, MinCoAttackers,"
        " ExceptFirstDrawInDrawStep) is an intervening 'if'",
        # 7 before the token count's slice 2: on D-7 Battle Cruiser and Type-03
        # Borg Vessel the record's own station tier is read since (L1c
        # deleted), so L48 alone no longer moves their condition
        5,
        lambda d: _event_condition(d) is not MISSING,
        reads=_event_as_intervening,
    ),
    # held: the "unless" gates its own sentence (WHERE-PUT), not the token
    Departure(
        "L1t",
        ("opponent_decides",),
        "another player's 'unless' the record carries to the token instruction"
        " from an earlier sentence is no decider of the token count",
        2,
        _holds_decider(_carried_unless),
        reads=_dropping(_carried_unless),
        blocked_by="the record carries a spell's first-clause 'unless' to every"
        " instruction after it (Abstruse Interference's and Flip the Switch's"
        " 'Counter target spell unless its controller pays …', then 'create'),"
        " where the text gates only its own sentence (WHERE-PUT): with L1t"
        " deleted, a token made whatever that player does would read as their"
        " decision",
    ),
    # held: the "unless" is the made token's own ability's, not the trigger's
    Departure(
        "L1u",
        ("opponent_decides",),
        "an 'unless' of either player on the trigger that makes the token is no"
        " decider of the token count",
        1,
        _holds_decider(_either_players_trigger_unless),
        reads=_dropping(_either_players_trigger_unless),
        blocked_by="phase writes the made token's own 'unless its controller"
        " pays {1}' on the trigger that makes it (Mage's Attendant), a misparse"
        " no misparsed_shapes row reads yet: with L1u deleted, a token made"
        " every time would read as another player's decision",
    ),
    # held with L1z, split off L1l in the token count's slice 3: on L1z's
    # links the condition of an "instead" is a check the controller meets by
    # picking their own object, which L1z reads as none (G100 as revised); the
    # arm it gives is then read whole, so weighing the arm it replaces at the
    # rest of the value as well would read more than the text can make
    Departure(
        "L1lz",
        ("branch",),
        "an 'instead' whose condition is a check the controller meets by"
        " picking their own object (L1z's links) is no exclusive outcome of the"
        " token count",
        1,
        _own_pick_instead,
        reads=_no_outcome("instead"),
        blocked_by="L1z's gap (the record does not settle a check its"
        " controller meets by picking their own object): with L1lz deleted"
        " before it, Krothuss, Lord of the Deep's 'If that creature is a"
        " Kraken, Leviathan, Octopus, or Serpent, create two of those tokens"
        " instead' would read the two whole (L1z: no condition) and the one"
        " it replaces at the rest of the value besides, 1.529 to 1.758 on"
        " Commander, above the two every attack the text can make",
    ),
    # held with L1y: on L1y's links the "if you don't" sits after an option
    # under a condition of its own, which the record's view reads as a
    # condition (L1y); weighing the arm too would read that condition twice,
    # so the outcome stays off those links until L1y goes (R13, either/or
    # outcomes' S8 and FREE-DECLINE then read it: the better arm)
    Departure(
        "L1my",
        ("branch",),
        "an 'if you don't' after an option of the controller's under a"
        " condition of its own (L1y's links) is no exclusive outcome of the"
        " token count",
        3,
        lambda d: (
            _after_option_under_a_condition("did_not")(d) and _in_outcome("if_not")(d)
        ),
        reads=_no_outcome("if_not"),
        blocked_by="L1y's gap (terms.after_is_condition reads no free decline"
        " after an option under a condition of its own): with L1my deleted"
        " before it, the 'if you don't' arm of Fishing Gear, Rulik Mons,"
        " Warren Chief and Springheart Nantuko would be weighed at the rest of"
        " a condition the text does not give, beside L1y's",
    ),
    # held by the coordinator's G102, split off L1p in the token count's
    # slice 3: a coin flip the record holds no share for (flips until a loss,
    # X flips) keeps the token count's reading before (the link whole), as the
    # owner left Fiery Gambit's flips until a loss (DRAW L9)
    Departure(
        "L1pn",
        ("branch",),
        "a coin flip the record holds no share for is no exclusive outcome of"
        " the token count",
        2,
        _flip_with_no_share,
        reads=_no_outcome("flip"),
        blocked_by="held by G102 at the token count's reading before (Mirror"
        " March 1.420, Flock of Rabid Sheep 0.867 on Commander) until the"
        " record reads the share of flips until a loss or of X flips (CR"
        " 705.1: 'two possible outcomes of equal likelihood'): the shared"
        " weighing takes the smaller outcome where no share is read, and the"
        " lost flip makes nothing, so with L1pn deleted both would read 0",
    ),
)


def body_facts(d: BodyRead, *, share: tm.Share | None = None) -> dict[str, Any]:
    """The token facts of one body link (:data:`BODY_DERIVED`): each derived
    from the record as every row of :data:`BODY` whose predicate holds and
    that names the fact reads it, read on ``share`` (:func:`_read_for`)
    without the conditions a fact the link carries reads
    (:attr:`BodyRead.carries`, :func:`terms.carried`), then the rows' values
    in table order. A row's predicate reads the share too
    (:attr:`BodyRead.share`)."""
    if d.share != share:
        d = dataclasses.replace(d, share=share)
    rows = [dep for dep in BODY if dep.applies(d)]
    facts: dict[str, Any] = {
        name: derive(tm.carried(_read_for(name, rows, d, share), d.carries))
        for name, derive in BODY_DERIVED.items()
    }
    return _settle(rows, d, facts)
