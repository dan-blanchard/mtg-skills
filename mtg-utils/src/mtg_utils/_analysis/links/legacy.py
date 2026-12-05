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
Lieges's count-once word "a condition": L7f sets the condition it needs, L25
drops the ``opponent_pays`` that would withhold it); its pair scan,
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
its verdict (``ManaRead.gate``) in L7 to L7h but L7d, L7e and L7g
(deleted by the table step's C4, A3 and C1; as built also in L4, which its
C5 deleted), the wrappers it reads
(``ManaRead.chain``) in L7 and L7f (as built also in L7d and L7g, which
the table step's C4 and C1 deleted, and in L55, L58 and L58b, which its A2
deleted).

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
"modified"; :func:`_met_or_a_quality`), narrowed DRAW L27d to a static's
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
whose chance nobody knows (a clash's), 19 cards to 6; DEATH L16b stays.
Their fix round 1: DEATH L5b holds a coin flip the record holds in part (an
outcome the text gives holding no instruction, ``terms.Outcome.missing``) at
removal's reading before S7, 2 cards; DEATH L5c holds an "otherwise" whose
"if" is an option on a trigger at a step of every player's turn at
removal's reading before S5 until the owner rules on such a decision, 1 card.
The tables as the code has them now: :data:`DRAW` 16 rows (ten blocked),
:data:`MANA` 10 (eight blocked), :data:`DEATH` 25 (twenty-one blocked),
:data:`USES` 2 (one blocked).

ADR-0070's amendment "a ruling reaches its reason, and the terms of an
instruction", sections "slice 2: card draw reads the record", "slice 3:
mana reads the record" and "slice 4: removal reads the record"; its
amendments "the table step, phase A", "the table step, phase C, part one",
"the table step, phase C, part two", "the table step, phase C, part
three" and "the table step, phase C, part four"; its amendments "costs, part
one: what a card makes its controller give up on resolution", "costs, part
two: a cost paid as an ability resolves is priced as an activation cost is"
and "record fixes, part one: a delayed trigger's wait, a gift's delivery,
hideaway's key".
"""

from __future__ import annotations

import dataclasses
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, cast

from mtg_utils._analysis.links import terms as tm
from mtg_utils._analysis.links.outcomes import Branch
from mtg_utils._analysis.links.supplies import cost_word
from mtg_utils._card_ir.crosswalk.reads import (
    MISSING,
    TypedMirrorNode,
    condition_owned,
    counted_read,
    effect_wrapper_field,
    every_players_step,
    filter_controller,
    filter_predicates,
    gating_reads,
    gating_wrappers,
    is_flip_coin,
    iter_cost_leaves,
    iter_static_defs,
    iter_typed_nodes,
    list_field,
    offered_to_controller,
    plain_creatures,
    present,
    punisher_choice,
    static_affected,
    tag_of,
)
from mtg_utils._card_ir.mirror.runtime import MirrorVariant

if TYPE_CHECKING:
    from mtg_utils._analysis.links.draws import DrawLink
    from mtg_utils._analysis.links.mana import ManaLink
    from mtg_utils._card_ir.crosswalk.core import AbilityUnit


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
    L25d reads it)."""

    site: tm.Site
    unit: AbilityUnit | None
    root: object
    node: object
    verb: str
    own_unit: bool
    static: bool = False
    share: tm.Share | None = None


#: What a row's predicate reads: one card-draw, mana or leave link (or, for a
#: removal use row, an ability), as the three tables read it.
type Read = DrawRead | ManaRead | DeathRead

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
    read on every link, ``applies`` unasked; a :data:`USES` row's, each with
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
#: DEATH L43, but on a gain that is the deciding player's own (DRAW L25d).
MAY_BE_YOU: frozenset[str] = tm.MAY_BE_YOU
#: Where the record writes a "may" the instruction's own clause gives
#: (:attr:`terms.Decider.written`).
OWN_WRAPPER: frozenset[str] = frozenset({"instruction", "named_player"})
#: How the record's ``unplaced`` names a guessed outcome (``terms._guessed``).
_GUESSED = "a guessed outcome"
#: The count-once word card draw adds for an optional repeating trigger.
R6 = "an optional trigger (plan E35 R6)"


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


#: A chosen label (``reads.condition_owned``'s ``ChosenLabelIs``: "As this
#: Siege enters, choose Khans or Dragons" — Outpost Siege, a free choice since
#: the table step's C8 deleted the L12 rows; read as a condition only where
#: another player chooses it, DEATH L12c), and the Ring-bearer chosen the
#: record files with it (:data:`terms.MODE_AS_ENTERED`).
CHOSEN_LABEL: frozenset[str] = frozenset({"ChosenLabelIs"})
RING_BEARER: frozenset[str] = tm.MODE_AS_ENTERED - CHOSEN_LABEL


def _entered_modes(d: Read, tags: frozenset[str]) -> list[object]:
    """The modes chosen as the permanent entered (of ``tags``) that gate the
    instruction as the shared reads find them (``reads.gating_reads``), on a
    record that holds such a choice."""
    if not any(c.kind == "mode_as_entered" for c in d.site.record.choice):
        return []
    counted = counted_read(d.site.tree)
    return [
        cond
        for _slot, cond, _held in gating_reads(
            d.root,
            d.node,
            as_written=counted["as_written"],
            otherwise=False,
            chosen_zones=counted["chosen_zones"],
            met_scopes=counted["met_scopes"],
            paid_clauses=counted["paid_clauses"],
        )
        if _tag(tm.condition_leaf(cond)) in tags
    ]


def _mode_condition(
    tags: frozenset[str],
) -> Callable[[tm.Terms, Read], tm.Terms]:
    """The modes of ``tags`` read as conditions where they gate the
    instruction: the controller's own for a chosen label, the game's for a
    Ring-bearer chosen (``reads.condition_owned``)."""

    def read(rec: tm.Terms, d: Read) -> tm.Terms:
        return _with(
            rec,
            *(
                tm.Condition(
                    "the_card",
                    tm.condition_leaf(cond),
                    "yours" if condition_owned(d.root, d.node, cond) else "game",
                    "clause",
                    "open",
                )
                for cond in _entered_modes(d, tags)
            ),
        )

    return read


def _label_chosen_by_another(d: Read) -> bool:
    """The unit the instruction is in chooses its label itself, by a player
    other than the controller (phase's ``Choose`` with a ``chooser``:
    "target opponent chooses self or others" — Feed the Machine), not as the
    permanent entered (a Siege's "As this enchantment enters, choose", a
    replacement of its own with no chooser). The read belongs in the record,
    where ``terms`` files every such label as ``Choice("mode_as_entered",
    "you")``: once it reads the chooser there, this helper and L12c go."""
    if d.unit is None:
        return False
    for node in iter_typed_nodes(d.unit.node):
        if tag_of(node) != "Choose":
            continue
        chooser = getattr(node, "chooser", MISSING)
        name = chooser if isinstance(chooser, str) else tag_of(chooser)
        if name not in (None, "Controller"):
            return True
    return False


def _otherwise_after(rec: tm.Terms) -> bool:
    return rec.after is not None and rec.after.relation == "otherwise_of"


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
_GRANTING_TARGET = _granting_on("target_or_event")
_GRANTING_TURN = _granting_on("turn_or_phase")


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


def _met_or_a_quality(d: Read, flt: object) -> bool:
    """Whether a filter on the card itself is met by its printed type line
    (types alone, each one the card prints: "If Kellan is a Scout" on a
    Human Faerie Scout, met on the use the number counts; the Opal cycle's
    "if this enchantment is an enchantment") or names a quality of the card
    ("As long as this creature is modified" — Orochi Merge-Keeper, an upgrade
    beside its plain "{T}: Add {G}." that the number does not weigh yet: the
    owner's ruling on a better version "instead"). A filter naming a type the
    card does not print ("If this creature is an Angel" on a Snow Creature —
    Spirit, reached by its own earlier activations) is neither."""
    if list_field(flt, "properties"):
        # any filter with a property is kept as a quality, with no check that
        # a plain form of the same effect stands beside it: in phase C part
        # three's census of granting conditions that is Orochi Merge-Keeper
        # alone, and Taigam, Ojutai Master's "if Taigam attacked this turn",
        # which gives a spell rebound and carries no link of the families
        return True
    words = list_field(flt, "type_filters")
    tree = d.site.tree
    return bool(words) and all(
        (isinstance(w, str) and w in tree.card_types)
        or (
            isinstance(w, MirrorVariant)
            and w.key == "Subtype"
            and w.inner in tree.card_subtypes
        )
        for w in words
    )


def _granting_card_kept(d: Read, c: tm.Condition) -> bool:
    """A granting condition on the card's own state (:data:`_GRANTING_CARD`)
    that the owner's ruling of 2026-12-04 ("A granting condition on the
    card's own state is an ordinary condition") does not make one: a filter
    on the card met by its printed type, or naming a quality beside a plain
    form (:func:`_met_or_a_quality`). Its pairing, an Aura on it, a type it
    reaches by its own earlier activations are conditions, read by the
    record."""
    if not _GRANTING_CARD(c) or _tag(c.leaf) != "SourceMatchesFilter":
        return False
    found = _granting_filters(d)
    return bool(found) and all(_met_or_a_quality(d, f) for f in found)


def _granting_turn_kept(d: Read, c: tm.Condition) -> bool:
    """A granting condition on whose turn it is (:data:`_GRANTING_TURN`)
    from a static ("During your turn, each non-Equipment artifact (...) has
    "Whenever this creature deals combat damage to a player, draw a card.""
    — Bello, Bard of the Brambles: met whenever the granted trigger can go
    off), not a trigger's own intervening "if" ("Whenever an opponent draws
    their first card each turn, if it's not their turn, you create a 1/1 red
    Devil (...)" — Zurzoth, Chaos Rider), which the owner's ruling on a
    trigger's state condition makes a condition for good."""
    if not _GRANTING_TURN(c):
        return False
    unit = d.site.unit
    if unit is None or unit.origin != "trigger":
        return True
    own = getattr(unit.node, "condition", None)
    return not (present(own) and tm.condition_leaf(own) == c.leaf)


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


def _unplaced_condition(d: Read) -> bool:
    return any(
        u in tm.UNPLACED_CONDITIONS.values() or u.startswith(_GUESSED)
        for u in d.site.record.unplaced
    )


def _unplaced_as_condition(rec: tm.Terms, _d: Read) -> tm.Terms:
    return _with(rec, tm.Condition("unread", "unplaced", "game", "clause", "open"))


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
            and getattr(c.node, "name", None) == "otherwise"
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


def _after_no_decider(rec: tm.Terms, _d: Read) -> tm.Terms:
    """The record with its "if you do" decided by no one."""
    assert rec.after is not None
    return dataclasses.replace(rec, after=dataclasses.replace(rec.after, decider=None))


def _held_delayed_wait(d: Read) -> bool:
    """The instruction is in a delayed trigger's body and waits on the
    "if you do" of the clause that creates it (:attr:`terms.After.delayed`),
    on an instruction of the controller's own that gives nothing up the
    record reads (not :data:`terms.GIVING_UP_WAITS`): a free option (no
    ruling reads an "if you do" after the controller's own free option), a
    mandatory instruction or one the record cannot read, an option under a
    condition of its own. A payment or an action of the controller's is read
    as the record reads the same wait outside a delayed trigger."""
    a = d.site.record.after
    return (
        a is not None
        and a.delayed
        and a.decider in (None, "you")
        and a.waits_on not in tm.GIVING_UP_WAITS
    )


def _no_delayed_wait(rec: tm.Terms, _d: Read) -> tm.Terms:
    """The record with no wait: the reading before the record carried the
    creating clause's "if you do" into the delayed trigger's body."""
    return dataclasses.replace(rec, after=None)


def _wrapper_may_another(x: tm.Decider) -> bool:
    """Another player's "may" on the instruction's own clause (written
    ``OWN_WRAPPER``) whose decider cannot be the controller (not
    :data:`MAY_BE_YOU`: the share reads those)."""
    return (
        x.who != "you"
        and x.how == "may"
        and x.written in OWN_WRAPPER
        and x.who not in MAY_BE_YOU
    )


def _another_may_yours(rec: tm.Terms, _d: DrawRead) -> tm.Terms:
    """L25d: the record with each such "may" read as the controller's "you
    may"."""
    return dataclasses.replace(
        rec,
        decides=tuple(
            dataclasses.replace(x, who="you") if _wrapper_may_another(x) else x
            for x in rec.decides
        ),
    )


def _dropping(
    test: Callable[[tm.Decider], bool],
) -> Callable[[tm.Terms, Read], tm.Terms]:
    """The record with no decider ``test`` names: card draw read none."""

    def read(rec: tm.Terms, _d: Read) -> tm.Terms:
        return dataclasses.replace(
            rec, decides=tuple(x for x in rec.decides if not test(x))
        )

    return read


def _after_another(d: DrawRead) -> bool:
    a = d.site.record.after
    return a is not None and a.decider not in (None, "you")


def _your_may(*written: str) -> Callable[[tm.Decider], bool]:
    """A "you may" of the controller's the record writes ``written``, as
    :func:`terms.optional` counts it (:func:`terms.your_option`)."""

    def test(x: tm.Decider) -> bool:
        return tm.your_option(x) and x.written in written

    return test


_your_up_to = _your_may("up_to")
_your_keyword_may = _your_may("keyword")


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
    itself), or whose linked play sits in a triggered ability and the record
    holds no condition for it: its trigger's event is its only gate, and the
    link's delivery (the hideaway's own trigger) does not read it."""
    if d.verb != "HideawayConceal":
        return False
    if tag_of(d.node) == "HideawayConceal":
        return True
    return (
        d.unit is not None and d.unit.origin == "trigger" and not tm.conditional(d.site)
    )


def _trigger_may(d: DrawRead | ManaRead) -> bool:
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


def _trigger_may_here(rec: tm.Terms, _d: DrawRead | ManaRead) -> tm.Terms:
    may = tm.Decider("you", "may", "taken", carried=False, written="trigger")
    return dataclasses.replace(rec, decides=(*rec.decides, may))


# ── the table ──────────────────────────────────────────────────────────────────

#: What blocks deleting L25d (the table step's C3 split L25 by whose the gain
#: is, deleting the part on the controller's share).
_GAINERS_OWN_MAY = (
    "the record holds another player's 'may' as that player's decision on"
    " every share, the gaining player's own included (terms.resolved reads"
    " on the share only a decider who may be the controller): with L25d"
    " deleted, Harbor Guardian's 'Whenever this creature attacks, defending"
    " player may draw a card.' would be, on the defending player's own share,"
    " another player's decision and no option of theirs, where it is their"
    " own 'may'"
)
#: What blocks deleting L43b (the table step's C3 split L43 by the wait's
#: relation, deleting the "if a player does / doesn't").
_OTHERWISE_READ_TWICE = (
    "the card-draw number weighs an 'otherwise' arm at the rest of its"
    " condition's value (the owner's ruling on exclusive outcomes,"
    " outcomes.combine), the condition being the other player's option"
    " here, and reads opponent_decides at the condition value too"
    " (draw_impact.delivered_share), exempting only an 'if you don't' from"
    " the second reading (outcomes.weighed): with L43b deleted, Zur's"
    " Weirding's 'Then any other player may pay 2 life. If a player does, put"
    " that card into its owner's graveyard. Otherwise, that player draws a"
    " card.' would read the other players' option twice (0.30 x 0.70 of each"
    " draw: 0.2377 to 0.1664 cards on Commander), where the ruling reads it"
    " once"
)

#: What blocks deleting L64 of card draw and of removal (the record fixes'
#: part one carried a delayed trigger's creating clause's "if you do" into its
#: body; the rows keep the reading before it where no ruling or no record
#: read settles the wait).
_DELAYED_WAIT_GAP = (
    "the owner has not been asked how an 'if you do' after the controller's"
    " own free option reads: the record reads it as the controller's own"
    " condition, the glossary's 'Free choice' reads declining an option at"
    " the outcome best for the thing counted (with the row deleted,"
    " Hazoret's Favor's 'you may have target"
    " creature you control get +2/+0 and gain haste until end of turn. If you"
    " do, sacrifice it at the beginning of the next end step.' would read your"
    " creatures leaving at the condition value, 0.629 to 0.440 on Commander;"
    " Junkyo Bell 0.604 to 0.423); a card shuffled from the hand, which the"
    " record holds as no payment and the ruling on costs names no supply for"
    " (Lat-Nam's Legacy, 'Shuffle a card from your hand into your library. If"
    " you do, draw two cards at the beginning of the next turn's upkeep.':"
    " 1.648 to 1.153 cards on Commander); and a payer the record cannot name"
    " (Winter's Chill's 'its controller may pay {1} or {2}. If that player"
    " doesn't, destroy that creature at end of combat', a wait on nothing the"
    " record places: another player's choice on their creature, 0.770 to"
    " 0.539 on Commander with the row deleted, and the controller's own"
    " option on their own, the 0.841 the row keeps)"
)

#: What blocks deleting L27b, L27c and L27d of the three tables (the table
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
    "the record holds a condition on the granting card's own state as a plain"
    " condition, whatever it asks: with the row deleted, Kellan, Planar"
    " Trailblazer's '{1}{R}: If Kellan is a Scout, it becomes a Human Faerie"
    ' Detective and gains "Whenever Kellan deals combat damage to a player,'
    " exile the top card of your library. You may play that card this turn.\"'"
    " would read the condition value though the card's printed type, Scout,"
    " meets it on the use the number counts (the owner's ruling of 2026-12-04:"
    " a condition the counted use always meets is none), and Orochi"
    " Merge-Keeper's 'As long as this creature is modified, it has \"{T}: Add"
    " {G}{G}.\"' would read below its plain '{T}: Add {G}.' plus what the"
    " upgrade adds, which the number does not weigh yet (the owner's ruling on"
    " a better version 'instead')"
)
_GRANTING_TARGET_GAP = (
    "the record holds a granting condition on the target or the event as a"
    " plain condition, where the controller's own pick of a target is a free"
    " choice and a condition the counted event always meets is none: with the"
    " row deleted, backup's 'If that's another"
    " creature, it also gains the non-backup abilities of this creature printed"
    " below this one until end of turn' (CR 702.165a; Doomskar Warrior) would"
    " read the controller's own pick of the target at"
    " the condition value, and Harold and Bob, First Numens's 'When Harold and"
    " Bob dies, if it was a creature, return it to the battlefield.' the"
    " condition value though the creature card meets it on the death the number"
    " counts"
)
_GRANTING_TURN_GAP = (
    "the record holds a static's condition on whose turn it is as a plain"
    " condition (DEATH L32c's question): with the row deleted, Bello, Bard"
    " of the Brambles's 'During your turn, each"
    " non-Equipment artifact and non-Aura enchantment you control with mana"
    ' value 4 or greater is a 4/4 Elemental creature (...) and has "Whenever'
    " this creature deals combat damage to a player, draw a card.\"' would read"
    " the condition value though the trigger can go off only on that turn"
    " (it is a creature only then, and attacks then)"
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
        "L12b",
        ("conditional", "own_condition"),
        "a Ring-bearer chosen, which the record files as a mode chosen as the"
        " permanent entered, is a condition of the game's"
        " (reads.condition_owned)",
        3,
        lambda d: bool(_entered_modes(d, RING_BEARER)),
        reads=_mode_condition(RING_BEARER),
        blocked_by="the record files a Ring-bearer chosen as a mode chosen as the"
        " permanent entered (a Choice) and no Condition: Galadriel of"
        " Lothlórien's and Gandalf, Friend of the Shire's intervening 'if you"
        " chose a creature other than ~ as your Ring-bearer' would be no"
        " condition (Call of the Ring's is the trigger's event)",
    ),
    Departure(
        "L27b",
        ("conditional", "own_condition"),
        "a granted ability under a condition on the granting card's own"
        " characteristics that its printed type line meets or that names a"
        " quality of it (_met_or_a_quality) is read from its own body, that"
        " condition unread",
        2,
        _holds_kept(_granting_card_kept),
        reads=_unread_kept(_granting_card_kept),
        blocked_by=_GRANTING_CARD_GAP,
    ),
    Departure(
        "L27c",
        ("conditional", "own_condition"),
        "a granted ability under a condition on the target or the event (what"
        " the backup creature is, what the dying object was) is read from its"
        " own body, that condition unread",
        3,
        _holds(_GRANTING_TARGET),
        reads=_unread(_GRANTING_TARGET),
        blocked_by=_GRANTING_TARGET_GAP,
    ),
    Departure(
        "L27d",
        ("conditional", "own_condition"),
        "a granted ability under a static's condition on whose turn it is is"
        " read from its own body, that condition unread",
        1,
        _holds_kept(_granting_turn_kept),
        reads=_unread_kept(_granting_turn_kept),
        blocked_by=_GRANTING_TURN_GAP,
    ),
    Departure(
        "L28",
        ("conditional",),
        "a condition the record cannot place (phase could not parse it, a"
        " guessed outcome) is a condition",
        1,
        _unplaced_condition,
        reads=_unplaced_as_condition,
        blocked_by="The Toymaker's Trap's 'If they guessed wrong … you draw a"
        " card' is unplaced (a guessed outcome): the record holds no condition"
        " or outcome for it, so the draw would be certain",
    ),
    Departure(
        "L33b",
        ("conditional",),
        "the recovery stage's 'a condition' mark on an instruction after a"
        " clause phase left unparsed as 'Otherwise' (the alternative to the"
        " condition before it) is unread: the arm reads no condition",
        4,
        lambda d: (
            any(map(_unread_condition, d.site.record.conditions))
            and _after_parked_otherwise(d)
        ),
        reads=_unread(_unread_condition),
        blocked_by="the record holds a parked 'Otherwise' as a plain condition"
        " on the arm after it and no exclusive outcome, while the 'if' arm"
        " before it reads no condition at all: with L33b deleted, Advice from"
        " the Fae's 'If you control more creatures than each other player, put"
        " two of those cards into your hand. Otherwise, put one of them into"
        " your hand.' would read its plain one card at the condition value and"
        " its two cards at none, and Candles of Leng's 'Otherwise, draw a card'"
        " the condition value where the owner's ruling on exclusive outcomes"
        " weighs an 'otherwise' arm at the rest of its condition's value (as"
        " DRAW L5 holds for a typed one): settle first how the record carries"
        " a parked 'Otherwise' as an outcome",
    ),
    Departure(
        "L48",
        ("conditional", "own_condition"),
        "a trigger's event written as a condition (EventTime, MinCoAttackers,"
        " ExceptFirstDrawInDrawStep) is an intervening 'if'",
        # 35 before costs part two's discard: Akki Ronin's "attacks alone"
        # is the one condition left on its draw once the discard it waits on
        # is a cost
        36,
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
        "L25d",
        ("opponent_decides", "optional"),
        "another player's 'may' written on the instruction's own clause (its"
        " own or a named player's: a target opponent's, each opponent's, each"
        " other player's, the defending player's), on a gain that is that"
        " player's own (the link counted on another player's share:"
        " 'defending player may draw a card' — Harbor Guardian; 'Target"
        " opponent may draw a card.' — Phelddagrif; 'Then each opponent may"
        " scry 1.' — Myr Custodian), is the gaining player's own 'may' (the"
        " clause's optional flag), no other player's decision",
        15,
        lambda d: (
            d.share == "another"
            and any(map(_wrapper_may_another, d.site.record.decides))
        ),
        reads=_another_may_yours,
        blocked_by=_GAINERS_OWN_MAY,
    ),
    Departure(
        "L43b",
        ("opponent_decides",),
        "an 'otherwise' arm after another player's option ('If a player does,"
        " put that card into its owner's graveyard. Otherwise, that player"
        " draws a card.' — Zur's Weirding) is decided by no one else",
        1,
        lambda d: _after_another(d) and _otherwise_after(d.site.record),
        reads=_after_no_decider,
        blocked_by=_OTHERWISE_READ_TWICE,
    ),
    Departure(
        "L10",
        ("optional",),
        "an 'up to' of the controller's ('You may reveal a land card from among"
        " them and put it into your hand' — Contagious Vorrac) is no option of"
        " the link's: card draw's optional reads the instruction's own 'may'"
        " and the trigger's only",
        178,
        lambda d: any(_your_up_to(x) for x in d.site.record.decides),
        reads=_dropping(_your_up_to),
        # L2 reads the finished link's optional: deleted alone, L10 hands L2's
        # count-once word to fifteen "up to" digs on a rated trigger that
        # neither reading words (Weatherlight)
        delete_with=("L2",),
    ),
    Departure(
        "L10c",
        ("optional",),
        "the 'you may' of the card's own optional keyword action (exploit, CR"
        " 702.110a: 'you may sacrifice a creature'; exert, CR 701.43a: 'you"
        " choose to have it not untap'), which the record puts on the"
        " instructions its trigger buys, is no option of the link's",
        8,
        _bought_by_keyword_action,
        reads=_dropping(_your_keyword_may),
        # L2 reads the finished link's optional: deleted alone, L10c hands L2's
        # count-once word to three exert triggers neither reading words
        # (Anep, Vizier of Hazoret; Clockwork Droid; Watchful Naga)
        delete_with=("L2",),
    ),
    Departure(
        "L45",
        ("optional",),
        "a trigger's own 'you may' is read on every instruction of the trigger,"
        " where the record holds it once and an 'if you do' waits on it",
        # 237 before costs part one's item 2, whose cost priced on any unit is
        # no option of terms.optional's (Disciple of Freyalise, Undercity
        # Scavenger, Unscrupulous Contractor); 234 before costs part two's
        # item 3, whose option giving up the card itself is a cost too (Blood
        # Speaker, Curse of Silence, Dreamcatcher, Impaler Shrike, Pitchstone
        # Wall, Sanctum of Ugin, Servant of the Stinger); 227 before its
        # discard priced by spare cards (54 cards: Akki Ronin, Big Wheel,
        # Bitter Reunion, Erebos's Titan, Keldon Raider, …), 173 before its
        # life priced above the quartile (8 cards: Bringer of the Black Dawn,
        # Seymour Flux, Voracious Tome-Skimmer, …), 165 before its land
        # (Excavating Anurid, Yuma, Proud Protector), 163 before its counters
        # (Ingenious Prodigy)
        162,
        lambda d: _trigger_may(d) and _trigger_may_whose(d) == "you",
        reads=_trigger_may_here,
        # undoes L10 (Trail of Crumbs) and L10c (Battlefield Scavenger, until
        # costs part two priced its discard as a cost, no option): each
        # drops the record's "you may" on the instruction, L45 adds the
        # trigger's; L45 deleted alone, the link is not optional where
        # both readings say optional
        delete_with=("L10", "L10c"),
    ),
    Departure(
        "L64",
        (
            "conditional",
            "own_condition",
            "optional",
            "opponent_decides",
            "sacrifices",
            "spends",
            "counter_uses",
        ),
        "an instruction in a delayed trigger's body reads no 'if you do' of the"
        " clause that creates it, where that wait is on the controller's own"
        " free option, a mandatory instruction or one the record cannot read",
        1,
        _held_delayed_wait,
        reads=_no_delayed_wait,
        blocked_by=_DELAYED_WAIT_GAP,
    ),
    Departure(
        "L19b",
        ("conditional",),
        "a hideaway's link with no linked play (Evercoat Ursine; The Dragon-Kami"
        " Reborn's conceal) or whose linked play is gated only by its own"
        " trigger's event, which the link, delivered as the hideaway goes off,"
        " does not read (Smuggler's Buggy's combat damage, Watcher for"
        " Tomorrow's leaving), is conditional by its verb",
        4,
        _hideaway_unread_gate,
        sets=True,
        blocked_by="the link is delivered as the hideaway trigger goes off, and"
        " its linked play's gate is that play's own trigger event, which no fact"
        " of the link carries (or the card has no linked play the record"
        " reads): with L19b deleted, Smuggler's Buggy's 'Whenever this Vehicle"
        " deals combat damage to a player, you may cast the exiled card without"
        " paying its mana cost.' would read as a play certain as the Vehicle"
        " enters, 0.832 to 1.189 cards on Commander, where it needs the Vehicle"
        " crewed and connecting (Watcher for Tomorrow 0.917 to 1.309, its card"
        " put into your hand only as it leaves; Evercoat Ursine 1.430 to 2.042,"
        " The Dragon-Kami Reborn 1.387 to 1.982, whose plays the record does"
        " not link)",
    ),
    Departure(
        "L2",
        ("unpriced",),
        "an optional repeating trigger with a measured rate is held back to one"
        " use: the count-once word 'an optional trigger (plan E35 R6)'",
        # 210 before the table step's C3, whose L25 made Shakedown Heavy's,
        # Bane, Lord of Darkness's and Palantír of Orthanc's draws optional;
        # 207 before costs part two's item 3, whose option giving up the card
        # itself is no option and goes off once (Blood Speaker, Sanctum of
        # Ugin, Servant of the Stinger); 204 before its discard priced by
        # spare cards (16 cards: Akki Ronin, Artist's Talent, Wandering
        # Champion, …), 188 before its life (5 cards: Bringer of the Black
        # Dawn, Erebos, Bleak-Hearted, Seymour Flux, Shessra, Death's Whisper,
        # Voracious Tome-Skimmer), 183 before its counters (Ingenious
        # Prodigy)
        182,
        lambda _d: True,
        words=lambda link: (R6,) if link.optional else (),
    ),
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
    rec = tm.resolved(rec, share)
    return d.site if rec is d.site.record else dataclasses.replace(d.site, record=rec)


def draw_words(link: DrawLink) -> list[str]:
    """The count-once words the rows of :data:`DRAW` add to a finished
    card-draw link: a repeatable trigger with a measured rate
    (``draws._number_words`` asks)."""
    return [w for dep in DRAW if dep.words is not None for w in dep.words(link)]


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
    with a condition of its own hands it out, and the mana family's walk of
    the unit's clause chain (``gate``: ``mana._chain_gate``, which ``mana``
    keeps for ``ManaLink.delay``; ``chain``: the wrappers it reads,
    ``mana._chain_to_mana``)."""

    site: tm.Site
    unit: AbilityUnit | None
    root: object
    node: object
    link: ManaLink
    own: bool
    ability: object = None
    granting: bool = False
    gate: str = ""
    chain: tuple[object, ...] = ()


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


def _trigger_own(d: ManaRead) -> bool:
    """A link its trigger delivers itself."""
    return d.own and d.unit is not None and d.unit.origin == "trigger"


def _flip_condition(rec: tm.Terms, _d: Read) -> tm.Terms:
    """An "if you win" read as a condition of chance beside its outcome."""
    return _with(
        rec, tm.Condition("random_or_revealed", "flip", "chance", "clause", "open")
    )


def may_by_its_controller(root: object, node: object) -> bool:
    """Whether an optional instruction is done by the controller of the
    object it names, not the ability's controller ("Its controller may exile
    it": phase's ``actor`` of ``ParentTargetController``). Moved from
    ``links.deaths`` in slice 4: the removal family's L17 reads it (and the
    mana family's chain option, rows L58 and L58b, until the table step's A2
    deleted them), no link module."""
    player = getattr(node, "actor", None)
    while isinstance(player, MirrorVariant):
        player = player.inner
    if tag_of(player) != "ParentTargetController":
        return False
    for holder in iter_typed_nodes(root):
        if getattr(holder, "effect", None) is node:
            return getattr(holder, "optional", None) is True
    return False


def _trigger_may_offered(d: ManaRead) -> bool:
    """The trigger's own "may" (:func:`_trigger_may`), offered to no other
    player (``reads.offered_to_controller``)."""
    return _trigger_may(d) and d.unit is not None and offered_to_controller(d.unit.node)


def _chain_other(d: ManaRead) -> bool:
    """The mana family's chain walk read a condition on the unit's clause
    chain that gates every link the unit delivers (``mana._chain_gate``
    ``other``), on a link its unit delivers and not a gift's delivery (L19's).
    The rows L7 and L7f each name one shape of it (L7e went with the table
    step's A3, L7g with its C1, L7d with its C4)."""
    return d.own and d.gate == "other" and d.link.verb != "GiftDelivery"


def _chain_conditions(d: ManaRead) -> list[tuple[int, object, object]]:
    """The conditions on the unit's clause chain (``ManaRead.chain``) the
    chain walk counts, each with its wrapper's place in the chain and the
    wrapper before it: a clause given up as a repeating trigger resolves
    (``reads.paid_on_resolution``) is no condition to the walk."""
    paid = counted_read(d.site.tree)["paid_clauses"]
    out: list[tuple[int, object, object]] = []
    previous: object = None
    for place, wrapper in enumerate(d.chain):
        cond = getattr(wrapper, "condition", None)
        if isinstance(cond, TypedMirrorNode) and id(wrapper) not in paid:
            out.append((place, cond, previous))
        previous = wrapper
    return out


def _yours_to_decide(previous: object) -> bool:
    """The option a wrapper's "if you do / don't" waits on is no payment of
    another player's (``mana._condition_kind``'s payer test)."""
    effect = getattr(previous, "effect", None)
    return tag_of(getattr(effect, "payer", None)) in (None, "Controller")


def _unheld_if_you_do(d: ManaRead) -> bool:
    """L7: an "if you do" on the chain after an instruction no other player
    pays (:func:`_yours_to_decide`; whether that instruction is optional is
    not asked: both of the row's cards say "you may pay"), where the link's
    own record waits on nothing (no ``After``)."""
    return (
        _chain_other(d)
        and d.site.record.after is None
        and any(
            tag_of(cond) == "EffectOutcome" and _yours_to_decide(previous)
            for _place, cond, previous in _chain_conditions(d)
        )
    )


def _controls_count_target(d: ManaRead) -> bool:
    """L7f: a target on the chain chosen by a count of what a player
    controls (a ``TargetOnly`` counting with ``ControlsCount``, of any
    permanent; the row's one card counts lands)."""
    return _chain_other(d) and any(
        tag_of(getattr(w, "effect", None)) == "TargetOnly"
        and any(
            tag_of(n) == "ControlsCount"
            for n in iter_typed_nodes(getattr(w, "effect", None))
        )
        for w in d.chain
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
        " characteristics that its printed type line meets or that names a"
        " quality of it (_met_or_a_quality) is read from its own body, that"
        " condition unread",
        1,
        _holds_kept(_granting_card_kept),
        reads=_unread_kept(_granting_card_kept),
        blocked_by=_GRANTING_CARD_GAP,
    ),
    Departure(
        "L27c",
        ("conditional", "own_condition"),
        "a granted ability under a condition on the target or the event (what"
        " the backup creature is, what the dying object was) is read from its"
        " own body, that condition unread",
        3,
        _holds(_GRANTING_TARGET),
        reads=_unread(_GRANTING_TARGET),
        blocked_by=_GRANTING_TARGET_GAP,
    ),
    Departure(
        "L10",
        ("optional",),
        "an 'up to' of the controller's (phase's effect-level up_to) is no"
        " option of the link's: mana's optional reads the trigger's 'may' and"
        " an option on its clause chain",
        19,
        lambda d: any(_your_up_to(x) for x in d.site.record.decides),
        reads=_dropping(_your_up_to),
        blocked_by="the record writes phase's effect-level up_to as an option"
        " of the controller's where the text has no 'may' or 'up to': Cavalier"
        " of Thorns's 'Put a land card from among them onto the battlefield and"
        " the rest into your graveyard' and Hit It!'s 'Put a land card from"
        " among them onto the battlefield tapped and the rest into your"
        " graveyard' would be optional",
        # on eight of its 19 cards the text says "You may put" for the land
        # (Bounty of Skemfar, Eivor, Wolf-Kissed, Elvish Rejuvenator,
        # Freestrider Lookout, Ignis Scientia, Kaslem's Stonetree, Shigeki,
        # Jukai Visionary, Silverback Elder): there the record's optional
        # (True) is the right one by the text, the mana reading's False not
    ),
    Departure(
        "L45",
        ("optional",),
        "a trigger's own 'you may', offered to its controller, is read on every"
        " link the trigger delivers, where the record holds it once",
        # 20 before costs part one's item 2, whose cost priced on any unit is
        # read by terms.may_decline whatever the row (Ruthless Technomancer);
        # 19 before costs part two's life, priced as a cost the same way
        # (Zhentarim Bandit), 18 before its land (Springbloom Druid), 17
        # before its counters (Purestrain Genestealer)
        16,
        lambda d: _trigger_own(d) and _trigger_may_offered(d),
        reads=_trigger_may_here,
        # undoes L10 on Rampant Frogantua and The Gitrog, Ravenous Ride: L10
        # drops the record's "up to" on the put, L45 adds the trigger's "you
        # may"; L45 deleted alone, the put is not optional where both
        # readings say optional
        delete_with=("L10",),
    ),
    Departure(
        "L7",
        ("conditional",),
        "an 'if you do' after an instruction no other player pays, on the"
        " unit's clause chain (both its cards: 'you may pay'), gates every link"
        " the unit delivers, where the link's own record waits on nothing"
        " (mana._chain_gate 'other')",
        2,
        _unheld_if_you_do,
        sets=True,
        blocked_by="the record does not carry the 'if you do' to every link it"
        " gates: Canoptek Wraith's 'If you do, choose a land you control. Then"
        " search your library …' reaches no instruction past 'Then' (two"
        " readings of the text: the search is in the 'if you do' or not); Vile"
        " Redeemer's 'If you do, create … tokens … Those tokens have"
        " \"Sacrifice this token: Add {C}.\"' does not reach the tokens'"
        " ability, so their mana would be certain",
    ),
    Departure(
        "L7f",
        ("conditional",),
        "a target chosen by a count of what a player controls (ControlsCount),"
        " on the unit's clause chain ('target player who controls more lands"
        " than they do' — Oath of Lieges, its one card), is a condition of"
        " every link the unit delivers (mana._chain_gate 'other'): a target"
        " only some games hold",
        1,
        _controls_count_target,
        sets=True,
        blocked_by="the record holds no condition for a target only some games"
        " hold: CR 603.3d, 'If a choice is required when the triggered ability"
        " goes on the stack but no legal choices can be made for it, … the"
        " ability is simply removed from the stack', so with L7f deleted Oath"
        " of Lieges's search would be certain",
    ),
    Departure(
        "L7b",
        ("conditional", "own_condition"),
        "another player's option on the unit's clause chain ('each opponent"
        " may search their library' — Old-Growth Dryads; 'target opponent may"
        " have you create two Lander tokens' — Terrapact Intimidator) is a"
        " condition of every link the unit delivers, not the controller's own"
        " (mana._chain_gate 'opponent'); the record reads that option as the"
        " other player's decision, no condition",
        5,
        lambda d: d.own and d.gate == "opponent",
        sets={"conditional": True, "own_condition": False},
        blocked_by="the record holds no condition on an amount other players'"
        " choices count: with L7b deleted, Tempting Contract's 'For each"
        " opponent who does, you create a Treasure token.' would read"
        " unconditional; and neither the derived conditional nor the mana"
        " number reads another player's decision as a condition (mana_impact's"
        " made() takes the condition value only on conditional, and reads"
        " opponent_pays only in its plain-repeat test): with L7b deleted,"
        " Terrapact Intimidator's Landers ('target opponent may have you"
        " create two Lander tokens', the controller's, the record holding the"
        " opponent's decision and no condition) would read unconditional and"
        " be counted as certain",
    ),
    Departure(
        "L7h",
        ("opponent_pays",),
        "another player's option on the unit's clause chain makes every link"
        " the unit delivers that player's to decline (mana._chain_gate"
        " 'opponent'), the controller's own Treasure that counts it included"
        " ('For each opponent who does, you create a Treasure token.' —"
        " Tempting Contract; it holds where L7b's predicate holds, 6 cards, and"
        " changes one: on the rest it sets the value the record already"
        " gives)",
        1,
        lambda d: d.own and d.gate == "opponent",
        sets=True,
        blocked_by="the record holds no decider for an amount other players'"
        " choices count: with L7h deleted, Tempting Contract's 'For each"
        " opponent who does, you create a Treasure token.' would be no other"
        " player's decision",
        # L7b's condition is read with it: mana._link_words adds "a condition"
        # to a conditional link no other player decides, so with L7h deleted
        # alone Tempting Contract's Treasure takes a count-once word neither
        # reading gives it (both rows: none, conditional; no row: none,
        # unconditional)
        delete_with=("L7b",),
    ),
    Departure(
        "L7c",
        ("conditional", "own_condition"),
        "a counter threshold the card's own step trigger counts up to is a"
        " delay (ManaLink.delay), no condition",
        1,
        lambda d: d.own and d.gate.startswith("delay:"),
        sets=False,
        blocked_by="ManaLink.delay, outside the record, reads the same"
        " condition as the turns before the first use: Replicating Ring's"
        " 'Then if it has eight or more night counters on it' would be both a"
        " delay and a condition",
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
        name: derive(_read_for(name, rows, d, share))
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
    #: (``ConceptNode.subject``), and whether an opponent picks which of
    #: theirs it reaches (``deaths._recovered_link``'s ``picked``).
    subject: tuple[str, ...] = ()
    picked: bool = False
    #: For a use read (:data:`VIA_USE`), the mana number's read of a land
    #: given up (``supplies.lands_only``'s ``any_land_type``).
    any_land_type: bool = False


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

_NO_TERMS: Mapping[str, Any] = {
    "conditional": False,
    "own_condition": False,
    "cast_elsewhere": False,
    "decided": False,
}


def _reads_conditions(d: DeathRead) -> bool:
    """A builder that reads the shared condition reads, from a root it has."""
    return d.via in _READS_CONDITIONS and d.root is not None


def _own_wrapper_condition(d: DeathRead) -> tuple[object, object]:
    """The condition on the instruction's own wrapper, else the condition of
    the nearest clause before it in its sentence that reaches it
    (``reads.gating_wrappers``, the ability's and the trigger's own aside),
    with that clause's instruction: what removal's reading before slice 4
    tested its exemptions on (``deaths._conditional``)."""
    cond = effect_wrapper_field(d.root, d.node, "condition")
    if cond is not None:
        return cond, d.node
    head = getattr(d.root, "execute", None)
    gate = next(
        (
            w
            for w in gating_wrappers(d.root, d.node).wrappers[1:]
            if w is not d.root
            and w is not head
            and isinstance(getattr(w, "condition", None), TypedMirrorNode)
        ),
        None,
    )
    if gate is None:
        return None, d.node
    return getattr(gate, "condition", None), getattr(gate, "effect", None)


def _outer_condition(d: DeathRead, cond: object) -> bool:
    """A condition on the ability or its trigger's ``execute`` other than
    ``cond`` (``deaths._conditional``'s ``outer``)."""
    head = getattr(d.root, "execute", None)
    return any(
        isinstance(getattr(h, "condition", None), TypedMirrorNode)
        and getattr(h, "condition", None) is not cond
        for h in (d.root, head)
        if h is not None
    )


def _drop_after(rec: tm.Terms, _d: DeathRead) -> tm.Terms:
    """The record with no "if you do" / "when you do"."""
    return dataclasses.replace(rec, after=None)


def _x_needed(d: DeathRead) -> bool:
    """L8: "If X is N or more" on the instruction's own wrapper (phase's
    ``QuantityCheck`` greater or equal over ``CostXPaid``): the X its caster
    pays (``DeathLink.x_needed``)."""
    if d.via != VIA_INSTRUCTION or d.root is None:
        return False
    cond = effect_wrapper_field(d.root, d.node, "condition")
    return (
        tag_of(cond) == "QuantityCheck"
        and getattr(cond, "comparator", None) == "GE"
        and tag_of(getattr(getattr(cond, "lhs", None), "qty", None)) == "CostXPaid"
        and _nonzero_int(getattr(getattr(cond, "rhs", None), "value", None))
    )


def _nonzero_int(value: object) -> bool:
    """A number other than 0 (``deaths._x_needed`` gives 0 for none)."""
    return isinstance(value, int) and value != 0


def _target_checked(d: DeathRead) -> bool:
    """L8b: the instruction's own wrapper checks its target against a filter
    before it acts (phase's ``TargetMatchesFilter`` over a ``Typed`` filter:
    "If it's an artifact, destroy it" — Topple the Statue), with no other
    condition on the ability: read as a narrowing of the target
    (``deaths._target_check``)."""
    if d.via != VIA_INSTRUCTION or d.root is None or d.role != "effect":
        return False
    own = effect_wrapper_field(d.root, d.node, "condition")
    return (
        tag_of(own) == "TargetMatchesFilter"
        and tag_of(getattr(own, "filter", None)) == "Typed"
        and not _outer_condition(d, own)
    )


def _single_instead(d: DeathRead) -> object | None:
    """The clause of an "instead" phase types as the only instruction of its
    verb in the unit (the old reading's tag count), with no other condition
    on the ability, else ``None``: L8c and L8e tell its two shapes apart."""
    if d.via != VIA_INSTRUCTION or d.root is None or d.unit is None:
        return None
    cond, clause = _own_wrapper_condition(d)
    tag = tag_of(cond) or ""
    if (
        tag.endswith("Instead")
        and not _outer_condition(d, cond)
        and sum(tag_of(c.node) == tag_of(clause) for c in d.unit.effects) <= 1
    ):
        return clause
    return None


def _beside_the_instead(d: DeathRead, clause: object) -> bool:
    """Whether the unit holds an instruction beside the "instead" clause
    other than the target it names (phase's ``TargetOnly``): the base form,
    under another verb."""
    assert d.unit is not None
    return any(
        c.node is not clause and tag_of(c.node) != "TargetOnly" for c in d.unit.effects
    )


def _instead_alone(d: DeathRead) -> bool:
    """L8c: an "instead" phase types with no base form beside it (the unit's
    one instruction, beside the target it names: "Target creature deals
    damage to itself equal to its power. If that creature has flying, it
    deals twice that much damage to itself instead" — Cut Propulsion: one
    ``DealDamage`` under ``TargetHasKeywordInstead``): it stands for the
    instruction either way."""
    clause = _single_instead(d)
    return clause is not None and not _beside_the_instead(d, clause)


def _instead_of_another_verb(d: DeathRead) -> bool:
    """L8e: an "instead" whose base form is another instruction of the unit,
    under another verb ("Dark Temper deals 2 damage to target creature. If
    you control a black permanent, destroy the creature instead": the
    ``Destroy`` under ``ConditionInstead`` beside the ``DealDamage``), which
    the old reading's tag count took for an "instead" with no base form."""
    clause = _single_instead(d)
    return clause is not None and _beside_the_instead(d, clause)


def _holds_for_a_creature(d: DeathRead) -> bool:
    """L13: the condition on the instruction's own ability holds whenever its
    target is a creature ("Destroy target nonland permanent if it's a
    creature or if {G}{W} was spent to cast this spell" — Mythos of Nethroi:
    phase's ``Or`` with a ``TargetMatchesFilter`` arm naming creatures), on a
    link that names a creature."""
    if d.via != VIA_INSTRUCTION or d.root is None or not d.hit:
        return False
    if getattr(d.root, "effect", None) is not d.node:
        return False
    cond = getattr(d.root, "condition", None)
    arms = list_field(cond, "conditions") if tag_of(cond) == "Or" else [cond]
    return any(
        tag_of(arm) == "TargetMatchesFilter"
        and plain_creatures(getattr(arm, "filter", None))
        and "Another" not in filter_predicates(getattr(arm, "filter", None))
        for arm in arms
    )


def _ability_condition_unplaced(d: DeathRead) -> bool:
    """L28b: the condition of the ability itself (the root's own: a
    replacement's, a trigger's, a static's) has a leaf the record cannot place
    (:data:`terms.UNPLACED_CONDITIONS`: "If damage would be dealt to Outfitted
    Jouster while it's equipped, prevent that damage", a prevention effect by
    CR 615.1a, "Effects that use the word 'prevent' are prevention effects",
    which phase writes as a replacement with ``OnlyIfStatic``), which the record
    keeps on the ability's own record only (``unplaced``) and carries to none
    of its instructions, as it carries a condition it places."""
    if not _reads_conditions(d):
        return False
    ab = d.site.record.ability
    if ab is None or ab not in d.site.terms:
        return False
    held = d.site.terms[ab].unplaced
    return any(
        f"{tm.UNPLACED_CONDITIONS[tag]} ({tag})" in held
        for tag in map(tag_of, tm.condition_leaves(getattr(d.root, "condition", None)))
        if tag is not None and tag in tm.UNPLACED_CONDITIONS
    )


def _static_under(d: DeathRead, asks: str) -> bool:
    """L32b and L32c: a static toughness reduction (its own or one an effect
    hands out) whose record holds a condition that asks ``asks``
    (:attr:`terms.Condition.asks`): ``target_or_event``, what the creature it
    applies to is; ``turn_or_phase``, whose turn it is."""
    return d.via in (VIA_STATIC, VIA_HANDED_OUT) and any(
        c.asks == asks for c in d.site.record.conditions
    )


def _toughness_taken(sdef: object) -> int | None:
    """The fixed toughness a static's modifications take away, a positive
    number; ``None`` where they take none or any part is counted."""
    values = [
        getattr(mod, "value", None)
        for mod in list_field(sdef, "modifications")
        if tag_of(mod) == "AddToughness"
    ]
    fixed = [value for value in values if isinstance(value, int)]
    if not values or len(fixed) != len(values):
        return None
    taken = -sum(fixed)
    return taken if taken > 0 else None


def _upgrades_a_plain_reduction(d: DeathRead) -> bool:
    """L32d: a static toughness reduction under a condition on a state of the
    game (no condition of its record asks what the creature is or whose turn
    it is) that takes more toughness than a reduction of the same creatures
    beside it on the card with no condition: the shape of an "instead"
    upgrade ("Enchanted creature gets -2/-2. It gets -5/-5 instead as long as
    you've completed a dungeon." — Precipitous Drop: phase types two statics
    on the enchanted creature, the -5/-5 under ``CompletedADungeon``). phase
    types an "additional" reduction the same way (Patriarch's Desire's
    threshold +2/-2 beside its +2/-2), which takes no more than the plain
    one, so the number's better link is the plain one either way and the
    row leaves it."""
    if d.via != VIA_STATIC or d.unit is None:
        return False
    conditions = d.site.record.conditions
    if not conditions or any(
        c.asks in ("target_or_event", "turn_or_phase") for c in conditions
    ):
        return False
    taken = _toughness_taken(d.node)
    if taken is None:
        return False
    affected = static_affected(d.node, d.unit)
    for unit in d.site.tree.iter_units("static"):
        for other in iter_static_defs(unit.node):
            plain = _toughness_taken(other)
            site = tm.site(d.site.tree, other)
            if (
                other is not d.node
                and plain is not None
                and plain < taken
                and site is not None
                and not site.record.conditions
                and static_affected(other, unit) == affected
            ):
                return True
    return False


def _recovered_after_yours(d: DeathRead) -> bool:
    """L16e: a clause phase left unparsed whose record waits on an "if you
    do" of the controller's own instruction (the record's ``After`` decided
    by the controller or by no one: a payment, an action, a free option, a
    mandatory instruction)."""
    a = d.site.record.after
    return d.via == VIA_RECOVERED and a is not None and a.decider in (None, "you")


def _after_open_flip(d: DeathRead) -> bool:
    """L16: a clause phase left unparsed after a coin flip phase typed with no
    outcome, read as that flip's outcome (``deaths._recovered_link``; Goblin
    Assassin's "Each player whose coin comes up tails sacrifices a
    creature")."""
    return d.via == VIA_RECOVERED and _earlier_in_unit(
        d,
        lambda c: (
            is_flip_coin(c.node)
            and not any(
                getattr(c.node, f, None) is not None
                for f in ("win_effect", "lose_effect")
            )
        ),
    )


def _punisher(d: DeathRead) -> bool:
    """L17b and L17c: a sacrifice its player may decline at a penalty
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
    sacrifice it", which the record also writes as "you may"
    (:data:`_ITS_CONTROLLER`), names the target (phase's ``ParentTarget``),
    not a permanent of the controller's."""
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


#: What blocks deleting L17 and L17b: the record's decider of "its controller
#: may".
_ITS_CONTROLLER = (
    " the record writes the 'may' of the controller of the object an"
    " instruction names (phase's actor ParentTargetController) as the"
    " controller's own 'you may', so with the row deleted it would be no other"
    " player's decision"
)


def _flip_held_in_part(d: DeathRead) -> bool:
    """L5b: the instruction sits in a coin flip the record holds in part, an
    outcome the text gives holding no instruction
    (:attr:`terms.Outcome.missing`, ``reads.flip_outcomes_missing``: the
    loss phase types and the walk skips as the card's own drawback, or the
    loss a clause parked as "Otherwise" gives)."""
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


#: What an "if you do" waits on where it is an option (``terms.WaitsOn``).
_OPTIONS: frozenset[str] = frozenset({"free_option", "payment", "action"})


def _every_step_option_otherwise(d: DeathRead) -> bool:
    """L5c: an "otherwise" arm the record weighs (:func:`terms.weighed_otherwise`)
    whose "if" is an option (the "if you do" it is the rest of waits on an
    option: "that player may pay {2}. If they do, … Otherwise, …"), on a
    trigger at a step of every player's turn (``reads.every_players_step``):
    the option is the step's player's, the controller's own on their own turn
    and another player's on each other turn."""
    a = d.site.record.after
    return (
        d.unit is not None
        and a is not None
        and a.relation == "otherwise_of"
        and a.waits_on in _OPTIONS
        and tm.weighed_otherwise(d.site)
        and every_players_step(d.site.tree, d.unit)
    )


def _otherwise_as_before(rec: tm.Terms, _d: DeathRead) -> tm.Terms:
    """An "otherwise" arm read as removal read it before either/or outcomes'
    S5: no "otherwise" outcome, so no number weighs it, and the "if you do"
    it is the rest of a condition again (:func:`terms.after_is_condition`)."""
    return dataclasses.replace(
        rec, outcome=tuple(o for o in rec.outcome if o.kind != "otherwise")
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
        2,
        _flip_held_in_part,
        reads=_flip_as_before,
        blocked_by="the record holds no outcome for the flip's other outcome:"
        " with L5b deleted, Plasma Caster's 'Flip a coin. If you win the flip,"
        " exile the chosen creature. Otherwise, this Equipment deals 1 damage"
        " to it.' would read its exile at a half, its 1 damage outside the"
        " flip at the condition value",
    ),
    Departure(
        "L5c",
        ("conditional", "own_condition", "cast_elsewhere", "branch"),
        "an 'otherwise' whose 'if' is an option on a trigger at a step of every"
        " player's turn (the step's player's option: the controller's own on"
        " their turn, another player's on the others) is read as before"
        " either/or outcomes' S5, the 'if you do' it is the rest of a"
        " condition and no outcome, so neither number weighs it: whether such"
        " a decision is the controller's own on their own turn, for a link that"
        " is not that player's own, is an open question no ruling answers",
        1,
        _every_step_option_otherwise,
        reads=_otherwise_as_before,
        blocked_by="no ruling says whether one link whose decider is each"
        " turn's active player reads the controller's own turns as the"
        " controller's choice (the share design's first question, open since"
        " the table step's B1-3), and the"
        " record writes the step's player's option as the controller's (phase's"
        " payer Controller): with L5c deleted, Fraying Line's 'At the beginning"
        " of each player's upkeep, that player may pay {2}. If they do, they put"
        " a rope counter on a creature they control. Otherwise, exile this"
        " artifact and each creature without a rope counter on it' would read"
        " its exile at the rest of the condition value on every upkeep, its"
        " controller's own included",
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
        " clause that creates it, where that wait is on the controller's own"
        " free option, a mandatory instruction or one the record cannot read",
        8,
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
        "L12c",
        ("conditional", "own_condition"),
        "a label another player chooses, which the record files as a mode"
        " the controller chose as the permanent entered ('target opponent"
        " chooses self or others. If that player chooses self, the player"
        " sacrifices two creatures of their choice.' — Feed the Machine), is"
        " an own condition (reads.condition_owned's ChosenLabelIs)",
        2,
        lambda d: (
            _reads_conditions(d)
            and bool(_entered_modes(d, CHOSEN_LABEL))
            and _label_chosen_by_another(d)
        ),
        reads=_mode_condition(CHOSEN_LABEL),
        blocked_by="the record files a label another player chooses (phase's"
        " Choose with a chooser, TargetOpponent, in the unit itself) as a mode"
        " the controller chose as the permanent entered, a free choice: with"
        " L12c deleted, Feed the Machine's 'If that player chooses self, the"
        " player sacrifices two creatures of their choice.' would be no"
        " condition and no other player's decision, where the target"
        " opponent's choice is another player's (the one condition value)",
    ),
    Departure(
        "L3b",
        ("conditional", "own_condition"),
        "an activation restriction on the ability's own zones joined by 'or' is"
        " no condition (the count-once whitelist's restriction word holds it)",
        1,
        _holds(tm.restriction_on_own_zones, _reads_conditions),
        reads=_unread(tm.restriction_on_own_zones),
        blocked_by="the record settles an activation restriction on one zone"
        " the ability works from (reads.is_zone_fact: 'Activate only if this"
        " card is in your graveyard' is no condition) but holds an 'or' of two"
        " such zones open: with L3b deleted, Skyblade's Boon's '{2}{W}: Return"
        " Skyblade's Boon to its owner's hand. Activate only if Skyblade's Boon"
        " is on the battlefield or in your graveyard.' would read a condition"
        " on where the card is, which neither the owner's ruling on"
        " activation restrictions (a state of the game, or a timing) nor the"
        " ruling on a zone the ability's own (settled) plainly covers",
    ),
    Departure(
        "L27c",
        ("conditional", "own_condition"),
        "a granted ability under a condition on the target or the event (what"
        " the backup creature is, what the dying object was) is read from its"
        " own body, that condition unread",
        2,
        _holds(_GRANTING_TARGET, _reads_conditions),
        reads=_unread(_GRANTING_TARGET),
        blocked_by=_GRANTING_TARGET_GAP,
    ),
    Departure(
        "L8",
        ("conditional", "own_condition"),
        "'If X is N or more' on the instruction's own clause (phase's"
        " QuantityCheck over CostXPaid) is the X its caster pays"
        " (DeathLink.x_needed), no condition",
        4,
        _x_needed,
        sets={"conditional": False, "own_condition": False},
        blocked_by="DeathLink.x_needed reads the same text outside the record"
        " (deaths._x_needed, the turn cast_turn waits for the X): with L8"
        " deleted, Martial Coup's 'If X is 5 or more, destroy all other"
        " creatures.' would wait for an X of 5 and also be conditional, the"
        " same text read twice: settle first which one owns 'If X is N or more'",
    ),
    Departure(
        "L8b",
        ("conditional", "own_condition"),
        "a check of the instruction's target on its own clause (phase's"
        " TargetMatchesFilter over a typed filter: 'If it's an artifact,"
        " destroy it') is a narrowing of the target (deaths._target_check), no"
        " condition",
        15,
        _target_checked,
        reads=lambda rec, _d: _without(
            rec, lambda c: _tag(c.leaf) == "TargetMatchesFilter"
        ),
        blocked_by="DeathLink.narrowed reads the same check outside the record"
        " (deaths._target_check): with L8b deleted, Hydroblast's 'Destroy"
        " target permanent if it's red.' would be narrowed to red and also"
        " conditional, the same text read twice: settle first which one owns a"
        " check of the target on its own clause",
    ),
    Departure(
        "L8c",
        ("conditional", "own_condition"),
        "an 'instead' phase types with no base form beside it (the unit's one"
        " instruction beside the target it names) stands for the instruction"
        " either way, no condition",
        1,
        _instead_alone,
        sets={"conditional": False, "own_condition": False},
        blocked_by="the record holds the 'instead' as a condition of the one"
        " instruction phase types for both forms: with L8c deleted, Cut"
        " Propulsion's 'Target creature deals damage to itself equal to its"
        " power. If that creature has flying, it deals twice that much damage"
        " to itself instead.' would read as conditional damage, though damage"
        " is dealt with flying or without",
    ),
    Departure(
        "L8e",
        ("conditional", "own_condition"),
        "an 'instead' whose base form is another instruction of the unit, under"
        " another verb ('deals 2 damage to target creature. If you control a"
        " black permanent, destroy the creature instead'), read as one with no"
        " base form (the old tag count): no condition",
        14,
        _instead_of_another_verb,
        sets={"conditional": False, "own_condition": False},
    ),
    Departure(
        "L13",
        ("conditional", "own_condition"),
        "a condition that holds whenever the target is a creature ('if it's a"
        " creature or …') is no condition of a link that names a creature",
        1,
        _holds_for_a_creature,
        sets={"conditional": False, "own_condition": False},
        blocked_by="DeathLink holds one condition for every permanent it names"
        " (its types and creature are read apart from it, no condition per"
        " type): with L13 deleted, Mythos of Nethroi's 'Destroy target nonland"
        " permanent if it's a creature or if {G}{W} was spent to cast this"
        " spell.' would be conditional on a creature too, which always meets"
        " 'if it's a creature': settle first how a link holds a condition that"
        " some of the permanents it names always meet",
    ),
    Departure(
        "L32b",
        ("conditional", "own_condition", "cast_elsewhere", "decided"),
        "a static toughness reduction, its own or one an effect hands out,"
        " under a condition on what the creature it applies to is (the"
        " record's target_or_event: 'Enchanted creature gets +2/+2 as long as"
        " it's a Vampire. Otherwise, it gets -2/-2.' — Gift of Fangs), reads"
        " no condition",
        5,
        lambda d: _static_under(d, "target_or_event"),
        sets=_NO_TERMS,
        blocked_by="DeathLink.narrowed is the reading of what a creature a"
        " link takes has to be, and the static's own 'as long as it's a"
        " Vampire. Otherwise' is that, the kind of creature the caster puts"
        " the Aura on: with L32b deleted, Gift of Fangs's -2/-2 would be read"
        " as a condition of the game (0.665 to 0.465 on Commander, theirs) and"
        " never as the narrowing it is (a non-Vampire: 0.665), the same text"
        " read twice once narrowed reads it: settle first which one owns a"
        " condition on the creature a static applies to (as L8b's check of a"
        " target)",
    ),
    Departure(
        "L32c",
        ("conditional", "own_condition", "cast_elsewhere", "decided"),
        "a static toughness reduction under a condition on whose turn it is"
        " (the record's turn_or_phase: 'During turns other than yours,"
        " creatures you control get -0/-2.' — Vibrating Sphere) reads no"
        " condition: it applies on every turn the text names",
        1,
        lambda d: (
            _static_under(d, "turn_or_phase")
            and not _static_under(d, "target_or_event")
        ),
        sets=_NO_TERMS,
    ),
    Departure(
        "L32d",
        ("conditional", "own_condition", "cast_elsewhere", "decided"),
        "a static toughness reduction under a condition on a state of the game"
        " that takes more than a plain reduction of the same creatures beside"
        " it, an 'instead' upgrade ('Enchanted creature gets -2/-2. It gets"
        " -5/-5 instead as long as you've completed a dungeon.' — Precipitous"
        " Drop), reads no condition",
        1,
        _upgrades_a_plain_reduction,
        sets=_NO_TERMS,
        blocked_by="the removal number takes the better of the two links under"
        " one ability key and weighs no 'instead' (the table step's B9; the"
        " owner's ruling G57: 'the plain part in full, the ceiling on what the"
        " upgrade adds'): with L32d deleted, Precipitous Drop's -5/-5 reads the"
        " condition value and the number takes the -2/-2 alone (theirs 0.784"
        " to 0.649 on Commander), as if no dungeon were ever completed, below"
        " the weighed reading (0.743) and further from it than with the row:"
        " delete it with the weighing of an 'instead'",
    ),
    Departure(
        "L16e",
        ("conditional", "own_condition"),
        "a clause phase left unparsed that waits on an 'if you do' of the"
        " controller's own instruction (a payment, an action, a free option or"
        " a mandatory instruction) reads no condition for it",
        4,
        _recovered_after_yours,
        reads=_drop_after,
        blocked_by="the record reads an 'if you do' after the controller's own"
        " instruction as a condition, where the owner's rulings price a cost by"
        " its supply (mana, a measured supply; 'Do X. If you do, Y' with X"
        " mandatory, a cost priced by its supply: CR 118.12) and read a 'you"
        " may' of the controller's that gives nothing up as an option, no"
        " condition: with L16e deleted, Ib Halfheart, Goblin"
        " Tactician's 'Whenever another Goblin you control becomes blocked,"
        " sacrifice it. If you do, it deals 4 damage to each creature blocking"
        " it.' would read the condition value though the Goblin it sacrifices"
        " is the one the trigger names, there to sacrifice (theirs 0.181 to"
        " 0.127 on Commander, out of the limited and Brawl removal rows), and"
        " Lurking"
        " Spinecrawler's 'you may choose a nonland card in your hand. If you"
        " do, ...' its free option as a condition",
    ),
    Departure(
        "L16b",
        ("conditional",),
        "a clause phase left unparsed after a coin flip phase typed with no"
        " outcome is that flip's outcome: a condition",
        2,
        _after_open_flip,
        sets=True,
        blocked_by="the record holds no outcome for a coin flip phase typed"
        " with none: with L16b deleted, Goblin Assassin's 'each player flips a"
        " coin. Each player whose coin comes up tails sacrifices a creature of"
        " their choice.' would read as certain",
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
        "L16d",
        ("decided",),
        "a clause phase left unparsed that reaches the permanents an opponent"
        " chose is that opponent's decision",
        1,
        lambda d: d.via == VIA_RECOVERED and d.picked,
        sets=True,
        blocked_by="the record holds no decider for an opponent's choice of which"
        " of their creatures a parked clause reaches: with L16d deleted, Oracle"
        " en-Vec's 'Target opponent chooses any number of creatures they"
        " control. … destroy each of the chosen creatures that didn't attack"
        " this turn.' would be no other player's decision",
    ),
    Departure(
        "L28",
        ("conditional",),
        "a condition the record cannot place (phase could not parse it, a"
        " guessed outcome) is a condition",
        1,
        lambda d: _reads_conditions(d) and _unplaced_condition(d),
        reads=_unplaced_as_condition,
        blocked_by="The Toymaker's Trap's 'If they guessed right, sacrifice"
        " this enchantment' is unplaced (a guessed outcome): the record holds"
        " no condition or outcome for it, so the sacrifice would be certain",
    ),
    Departure(
        "L28b",
        ("conditional",),
        "the ability's own condition the record cannot place (a prevention"
        " effect's 'while it's equipped', CR 615.1a, which phase writes as a"
        " replacement with OnlyIfStatic), kept on the ability's record only, is"
        " a condition of its instructions",
        1,
        _ability_condition_unplaced,
        reads=_unplaced_as_condition,
        blocked_by="the record carries an ability's own conditions to its"
        " instructions but not one it cannot place (kept in the ability"
        " record's unplaced): with L28b deleted, Outfitted Jouster's 'If damage"
        " would be dealt to Outfitted Jouster while it's equipped, prevent that"
        " damage. When damage is prevented this way, sacrifice an Equipment"
        " attached to Outfitted Jouster.' would read as a sacrifice under no"
        " condition, while its count-once word still says 'a condition'",
    ),
    Departure(
        "L17",
        ("decided",),
        "an optional instruction the controller of the object it names does"
        " ('Its controller may exile it': phase's actor ParentTargetController)"
        " is that player's decision",
        2,
        lambda d: (
            d.via == VIA_INSTRUCTION
            and d.role == "effect"
            and d.root is not None
            and may_by_its_controller(d.root, d.node)
        ),
        sets=True,
        blocked_by="Livio, Oathsworn Sentinel's 'Choose another target"
        " creature. Its controller may exile it':" + _ITS_CONTROLLER,
    ),
    Departure(
        "L17b",
        ("decided",),
        "a sacrifice a player may decline at a penalty"
        " (reads.punisher_choice: an optional sacrifice whose next step goes"
        " off only if it was not made, by each opponent, a target opponent,"
        " each player on their upkeep, or the controller of a permanent the"
        " ability names) is another player's decision (removal's reading"
        " before slice 4; on Pillar Tombs of Aku, 'At the beginning of each"
        " player's upkeep, that player may sacrifice a creature of their"
        " choice', the option on the controller's own upkeep is the"
        " controller's, which that reading does not tell apart). It turns two"
        " cards (Pillar Tombs of Aku, Star Athlete): on the four whose other"
        " player's 'may' the record already names (Braids, Arisen Nightmare;"
        " Braids's Frightful Return; Fandaniel, Telophoroi Ascian; Rakdos,"
        " Patron of Chaos) it sets the decision the record gives since DEATH"
        " L25 went (the table step's B1-0 d)",
        2,
        lambda d: _punisher(d) and not _your_own_punisher(d),
        sets=True,
        blocked_by="Star Athlete's 'choose up to one target nonland permanent."
        " Its controller may sacrifice it. If they don't, …':" + _ITS_CONTROLLER,
    ),
    Departure(
        "L17c",
        ("decided",),
        "a sacrifice of the controller's own permanent that the controller may"
        " decline at a penalty ('you may sacrifice an artifact. If you don't,"
        " tap this creature': reads.punisher_choice) is another player's"
        " decision (removal's reading before slice 4, as L17b's; the record"
        " reads the controller's own 'you may')",
        2,
        _your_own_punisher,
        sets=True,
        blocked_by="the removal number reads what the sacrifice takes off the"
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
        "a cost leaf phase could not parse is the count-once word"
        " 'unimplemented' (supplies.cost_blockers: its tag)",
        13,
        lambda d: d.via == VIA_USE and bool(_unparsed_costs(d)),
        words=_unparsed_costs,
        blocked_by="the record holds no payment for a cost leaf phase could not"
        " parse (unplaced: 'a cost phase could not parse'), so with L60 deleted"
        " the ability would read as priced",
        families=("removal", "card draw", "mana"),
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
        name: derive(_read_for(name, rows, d, share))
        for name, derive in DEATH_DERIVED.items()
    }
    return _settle(rows, d, facts)
