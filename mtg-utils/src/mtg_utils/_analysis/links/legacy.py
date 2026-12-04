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
of :data:`DRAW` (29 rows): its flag (the departure census's,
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
Horizons), and an activation cost's creature in ``sacrifices``, the use
facts' (``deaths.unit_use_facts``, the removal slice's: 65 links on 63
cards). Every other departure is a row.

Slice 3: mana. The mana links (``links.mana``) read ``conditional``,
``own_condition``, ``cast_elsewhere``, ``optional``, ``opponent_pays``
(:func:`terms.decided`) and the resolving part of ``sacrifices`` off the same
literal views at the key of the instruction each is built from (a keyword's
own link, firebending's, at its keyword's record); :func:`mana_facts` applies
:data:`MANA` (29 rows) as :func:`draw_facts` applies :data:`DRAW`, its rows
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
never both; and the facts the record does not hold, read in ``mana`` as
before: who receives (``whose`` other than yours on 130 links, 31 of them a
token's; ``chosen`` on 42), how much (``amount`` ``None`` on 279: counted,
open or not parsed; ``counts`` on 40), what the mana pays for
(``restricted``, 200), how long it lasts (``lasts`` past a step, 50), when
it starts and stops (``delay`` 1, ``temporary`` 4), what a use asks
(``mana_in`` on 575, ``spends`` on 87) and the count-once words of its cost,
delivery and amount (``deaths.ability_blockers``, ``deaths.delivery_blockers``,
``mana._link_words``). Two kinds of them are no settled design, by the
verification of slice 3's fix round 1 (``drafts/verify-terms-3-fix1.md``;
both older than the slice, neither moved by it, both in the backlog): a use's
mana (``mana_in``), ``spends`` and the activation cost's creatures are costs
the record also holds as payments, the same trap as ``lands_lost``: the mana
number reads the link's fact and never the record's, and the four are to be
settled together before a number reads the record's payments (on 23 of the 24
creature links the counts agree; Springjack Pasture's "Sacrifice X Goats" is
3 on the link and has no count in the record); and ``whose`` is wrong by the
text on three cards (Tempting Contract's opponents' Treasure reads yours,
Rootweaver Druid's search theirs where "They each put one of those cards onto
the battlefield tapped under your control", and Demolition Field's one search
link, the opponent's, yours, with no link for its "You may search"). The
chain walk (``mana._chain_gate``) stays in ``mana``: ``delay`` reads it. The
derived facts read it only through rows:
its verdict (``ManaRead.gate``) in L4 and L7 to L7h, the wrappers it reads
(``ManaRead.chain``) in L7, L7d, L7f, L7g, L55, L58 and L58b.

Slice 4: removal. The leave and death links (``links.deaths``, every
builder: an instruction or cost leaf, a made object, a planeswalker or battle
damaged, the legend rule, a clause phase left unparsed, a static or handed-out
toughness reduction, a keyword's or a rule's own sacrifice) read
``conditional``, ``own_condition``, ``cast_elsewhere``, ``certain`` (the
record's :func:`terms.decided` turned over, on a route that is certain at
all), the resolving part of ``sacrifices`` (:func:`terms.creatures_given`) and
``random_modes`` (:func:`random_modes`) off the literal views at the key of
the instruction each is built from (a keyword's at its keyword's record, a
token's keyword at the instruction that makes the token, a Saga's at its
rule's); :func:`death_facts` applies :data:`DEATH` (30 rows) on a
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
the ability, where the record files that condition on each instruction:
4,110 abilities on 3,567 cards); the restriction, event, limit, card and
delivery words (use facts, the design check's change 2); the card-draw and
mana links' ``random_modes`` (the use facts', 3 card-draw links on 3 cards);
another player's decision on a route that is not certain (damage, fight,
shrink, loyalty, defense: ``certain`` is False there whatever it is, 8 link
builds on 5 cards); and an exclusive outcome no derived fact reads (an
"instead", a die's row, a vote, an "if not", labels, an "otherwise" the link
reads as no condition: 219 link builds), the same gap as L5's.

ADR-0070's amendment "a ruling reaches its reason, and the terms of an
instruction", sections "slice 2: card draw reads the record", "slice 3:
mana reads the record" and "slice 4: removal reads the record".
"""

from __future__ import annotations

import dataclasses
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, cast

from mtg_utils._analysis.links import terms as tm
from mtg_utils._analysis.links.supplies import cost_word
from mtg_utils._card_ir.crosswalk.reads import (
    MISSING,
    TypedMirrorNode,
    activation_restriction_conditions,
    choice_before,
    condition_owned,
    counted_read,
    effect_decided_by_another,
    effect_doer,
    effect_owner_optional,
    effect_owner_player_scope,
    effect_wrapper_field,
    filter_controller,
    filter_predicates,
    find_owner_wrapper,
    gating_reads,
    gating_wrappers,
    instruction_player,
    is_flip_coin,
    iter_cost_leaves,
    iter_typed_nodes,
    list_field,
    memo_on,
    offered_to_controller,
    plain_creatures,
    present,
    punisher_choice,
    reflexive_holds,
    restricting_conditions,
    tag_of,
)
from mtg_utils._card_ir.mirror.runtime import MirrorVariant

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
    body the unit hands out), whether it is a static's play permission."""

    site: tm.Site
    unit: AbilityUnit | None
    root: object
    node: object
    verb: str
    own_unit: bool
    static: bool = False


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
}

#: The deciders of an option that may be the controller's or another
#: player's (:attr:`terms.After.decider`).
MAYBE_YOURS: frozenset[str] = frozenset(
    {"each_player", "chosen_player", "any_player", "either_player", "target_controller"}
)
#: Where the record writes a "may" the instruction's own clause gives
#: (:attr:`terms.Decider.written`).
OWN_WRAPPER: frozenset[str] = frozenset({"instruction", "named_player"})
#: The activation restrictions that name the card's own state: every one but
#: a ``RequiresCondition`` (:data:`terms.RESTRICTION_CONDITIONS`).
STATE_RESTRICTIONS: frozenset[str] = tm.RESTRICTION_CONDITIONS - {"RequiresCondition"}
#: The free choices that are a mode (:attr:`terms.Choice.kind`).
MODE_CHOICES: frozenset[str] = frozenset({"spell_mode", "trigger_mode", "ability_mode"})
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


def _chance(d: DrawRead) -> bool:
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


#: The mode chosen as the permanent entered that card draw read as a
#: condition (``reads.condition_owned``'s ``ChosenLabelIs``: "As this Siege
#: enters, choose Khans or Dragons" — Outpost Siege), and the Ring-bearer
#: chosen the record files with it (:data:`terms.MODE_AS_ENTERED`).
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


def _otherwise_condition(c: tm.Condition) -> bool:
    return c.placed == "otherwise_of"


def _otherwise_after(rec: tm.Terms) -> bool:
    return rec.after is not None and rec.after.relation == "otherwise_of"


def _otherwise_of(d: DrawRead) -> bool:
    rec = d.site.record
    return any(map(_otherwise_condition, rec.conditions)) or _otherwise_after(rec)


def _no_otherwise(rec: tm.Terms, _d: DrawRead) -> tm.Terms:
    """The record without an "otherwise" arm's flipped "if", and without the
    "if you do" an "otherwise" arm is the rest of."""
    rec = _without(rec, _otherwise_condition)
    return dataclasses.replace(rec, after=None) if _otherwise_after(rec) else rec


def _granting(d: Read) -> bool:
    return any(c.placed == "granting" for c in d.site.record.conditions)


def _unplaced_condition(d: Read) -> bool:
    return any(
        u in tm.UNPLACED_CONDITIONS.values() or u.startswith(_GUESSED)
        for u in d.site.record.unplaced
    )


def _unplaced_as_condition(rec: tm.Terms, _d: Read) -> tm.Terms:
    return _with(rec, tm.Condition("unread", "unplaced", "game", "clause", "open"))


def _state_restriction(c: tm.Condition) -> bool:
    return c.placed == "restriction" and _tag(c.leaf) in STATE_RESTRICTIONS


def _activation_condition(c: tm.Condition) -> bool:
    """An open "Activate only if" condition (``RequiresCondition``), not one
    of the card's own state (:data:`STATE_RESTRICTIONS`)."""
    return (
        c.placed == "restriction"
        and c.settled == "open"
        and _tag(c.leaf) not in STATE_RESTRICTIONS
    )


def _activation_as_the_games(rec: tm.Terms, _d: DrawRead) -> tm.Terms:
    return dataclasses.replace(
        rec,
        conditions=tuple(
            dataclasses.replace(c, whose="game") if _activation_condition(c) else c
            for c in rec.conditions
        ),
    )


def _unread_condition(c: tm.Condition) -> bool:
    return c.placed == "unread" and c.leaf == tm.UNREAD_CONDITION


def _never_met(d: DrawRead) -> bool:
    return any(c.settled == "never" for c in d.site.record.conditions)


def _never_as_open(rec: tm.Terms, _d: DrawRead) -> tm.Terms:
    return _with(
        rec,
        *(
            dataclasses.replace(c, settled="open")
            for c in rec.conditions
            if c.settled == "never"
        ),
    )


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


def _after_maybe_yours(d: DrawRead) -> bool:
    a = d.site.record.after
    return (
        a is not None and a.relation in ("did", "when_did") and a.decider in MAYBE_YOURS
    )


def _after_decider(who: tm.Who | None) -> Callable[[tm.Terms, Read], tm.Terms]:
    def read(rec: tm.Terms, _d: Read) -> tm.Terms:
        assert rec.after is not None
        return dataclasses.replace(
            rec, after=dataclasses.replace(rec.after, decider=who)
        )

    return read


def _mode_chain_unread(d: DrawRead) -> bool:
    """An "if you do" on an option of the controller's that sits inside a
    chosen mode with it, which card draw looked for from the ability's root
    (``reads.choice_before``) and never found (Lord Skitter's Butcher)."""
    a = d.site.record.after
    if a is None or a.on is None or a.decider != "you":
        return False
    option = d.site.terms.get(a.on)
    if option is None or not any(c.kind in MODE_CHOICES for c in option.choice):
        return False
    wrapper = find_owner_wrapper(d.root, d.node)
    return wrapper is not None and choice_before(d.root, wrapper) is None


def _may_of_another(*written: str) -> Callable[[tm.Decider], bool]:
    """Another player's "may", where the record writes it ``written``."""

    def test(x: tm.Decider) -> bool:
        return x.who != "you" and x.how == "may" and x.written in written

    return test


_wrapper_may_of_another = _may_of_another(*OWN_WRAPPER)
_carried_may_of_another = _may_of_another("carried")
_up_to_of_another = _may_of_another("up_to")


def _wrapper_may_yours(rec: tm.Terms, _d: DrawRead) -> tm.Terms:
    return dataclasses.replace(
        rec,
        decides=tuple(
            dataclasses.replace(x, who="you") if _wrapper_may_of_another(x) else x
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
_your_replacement_may = _your_may("replacement")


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


def _opponent_pays(unit: AbilityUnit) -> bool:
    """Whether another player can pay anywhere in a unit to keep its ability
    from the controller: an ``unless_pay`` (Rhystic Study) or a ``PayCost``
    whose payer is not the controller (card draw's reading before slice 2)."""
    for node in iter_typed_nodes(unit.node):
        tax = getattr(node, "unless_pay", MISSING)
        if isinstance(tax, TypedMirrorNode) and tag_of(
            getattr(tax, "payer", None)
        ) not in (None, "Controller"):
            return True
        if tag_of(node) == "PayCost" and tag_of(getattr(node, "payer", None)) not in (
            None,
            "Controller",
        ):
            return True
    return False


def _units_another_pays(tree: ConceptTree) -> frozenset[tuple[str, int]]:
    """The units of a tree (origin, index) another player can pay in."""
    return frozenset((u.origin, u.index) for u in tree.units if _opponent_pays(u))


def _another_pays(d: DrawRead) -> bool:
    return (
        d.unit is not None
        and d.own_unit
        and (d.unit.origin, d.unit.index)
        in memo_on(d.site.tree, "_xw_legacy_pays", _units_another_pays)
    )


def _another_draws(d: DrawRead) -> bool:
    return (
        d.unit is not None
        and d.verb == "Draw"
        and instruction_player(
            d.unit, d.root, d.node, getattr(d.node, "target", None), d.site.tree
        ).opponent_decides
    )


# ── the table ──────────────────────────────────────────────────────────────────

#: What blocks deleting L45b, and L20 on that card.
_HORN = (
    "Horn of Plenty: 'If the player does, they draw a card at the beginning of"
    " the next end step' — the record's \"if the player does\" does not reach"
    " into the delayed trigger's body (the draw's record has no After), so"
    " with L45b and L20 deleted the draw would be certain and no one's"
    " decision"
)

#: Every departure of card draw's reading from the record: the rewrites of
#: what it read (each on the facts it names), then the values it set, then the
#: words it adds.
DRAW: tuple[Departure, ...] = (
    Departure(
        "L5",
        ("conditional", "own_condition", "cast_elsewhere"),
        "an 'otherwise' arm is weighed against its 'if' as an exclusive outcome"
        " (its branch), not read as a condition too: its flipped 'if' and the"
        " 'if you do' it is the rest of are no condition (the design's L5: card"
        " draw weighs every exclusive outcome)",
        17,
        _otherwise_of,
        reads=_no_otherwise,
    ),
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
        "L12",
        ("conditional", "own_condition"),
        "a mode chosen as the permanent entered (a chosen label) is an own"
        " condition (reads.condition_owned's ChosenLabelIs), not a free choice",
        7,
        lambda d: bool(_entered_modes(d, CHOSEN_LABEL)),
        reads=_mode_condition(CHOSEN_LABEL),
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
        "L27",
        ("conditional", "own_condition"),
        "a granted, token or emblem ability is read from its own body: the"
        " static's 'as long as' or the granting instruction's conditions unread",
        15,
        _granting,
        reads=lambda rec, _d: _without(rec, lambda c: c.placed == "granting"),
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
        "L31",
        ("conditional", "own_condition"),
        "an activation restriction on the card's own state (a class level, level"
        " counters, a counter threshold, solved) is no condition"
        " (reads.restricting_conditions reads RequiresCondition only)",
        5,
        lambda d: any(_state_restriction(c) for c in d.site.record.conditions),
        reads=lambda rec, _d: _without(rec, _state_restriction),
    ),
    Departure(
        "L9b",
        ("own_condition",),
        "an 'Activate only if' condition the record gives the controller"
        " ('Activate only if you attacked this turn') is never their own: the"
        " game's state at activation (draws._gated before slice 2)",
        1,
        lambda d: any(
            _activation_condition(c) and c.whose == "yours"
            for c in d.site.record.conditions
        ),
        reads=_activation_as_the_games,
    ),
    Departure(
        "L33",
        ("conditional",),
        "a condition the text states and no node carries (the recovery stage's"
        " 'a condition' mark) is unread",
        5,
        lambda d: any(_unread_condition(c) for c in d.site.record.conditions),
        reads=lambda rec, _d: _without(rec, _unread_condition),
    ),
    Departure(
        "L34",
        ("conditional", "own_condition"),
        "a condition the counted cast never meets is an open condition too"
        " (reads._gating_pairs keeps it), beside cast_elsewhere",
        5,
        _never_met,
        reads=_never_as_open,
    ),
    Departure(
        "L48",
        ("conditional", "own_condition"),
        "a trigger's event written as a condition (EventTime, MinCoAttackers,"
        " ExceptFirstDrawInDrawStep) is an intervening 'if'",
        39,
        lambda d: _event_condition(d) is not MISSING,
        reads=_event_as_intervening,
        # undoes L27 on four Station cards (H.M.S. Bounty, Unlikely Timeship;
        # Starship Enterprise): L27 drops the condition of the static that
        # grants the trigger, L48 reads the trigger's event as one; L48
        # deleted alone, the draw is unconditional where both readings say
        # conditional
        delete_with=("L27",),
    ),
    Departure(
        "L53",
        ("own_condition",),
        "an 'if you do' on an option that may be the controller's or another"
        " player's (each player's, a chosen player's, any player's) is an own"
        " condition",
        3,
        _after_maybe_yours,
        reads=_after_decider("you"),
    ),
    Departure(
        "L25",
        ("opponent_decides", "optional"),
        "another player's 'may' written on the instruction's own clause (its"
        " own or a named player's) is the controller's 'you may' (the clause's"
        " optional flag), no other player's decision",
        39,
        lambda d: any(_wrapper_may_of_another(x) for x in d.site.record.decides),
        reads=_wrapper_may_yours,
    ),
    Departure(
        "L25b",
        ("opponent_decides",),
        "a 'may' carried from an earlier clause of the sentence whose decider"
        " is not the controller alone (each player's, either player's) is no"
        " other player's decision",
        9,
        lambda d: any(_carried_may_of_another(x) for x in d.site.record.decides),
        reads=_dropping(_carried_may_of_another),
        blocked_by="the record's decider of a 'may' that may be the controller's"
        " (each_player: 'Each player may discard their hand and draw five"
        " cards' — Snort; 'Each player may exile their hand and draw …' —"
        " Wheel of Potential; either_player on Oath of Scholars) is never"
        " resolved against the link's own player: the link is the"
        " controller's own draw (whose 'yours'), so with L25b deleted the"
        " views give opponent_decides True and optional False for the"
        " controller's own discard-and-draw",
    ),
    Departure(
        "L49",
        ("opponent_decides",),
        "another player's 'up to' (how many of the cards to take) is no other"
        " player's decision: no link module reads the effect's up_to",
        1,
        lambda d: any(_up_to_of_another(x) for x in d.site.record.decides),
        reads=_dropping(_up_to_of_another),
    ),
    Departure(
        "L43",
        ("opponent_decides",),
        "an instruction after another player's option ('if a player does /"
        " doesn't') is decided by no one else",
        13,
        _after_another,
        reads=_after_decider(None),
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
        "L10b",
        ("optional",),
        "cascade's 'You may cast that card' (CR 702.85a), the keyword's own"
        " record, is no option of the link's",
        37,
        lambda d: (
            d.site.record.role == "keyword"
            and any(_your_keyword_may(x) for x in d.site.record.decides)
        ),
        reads=_dropping(_your_keyword_may),
    ),
    Departure(
        "L10c",
        ("optional",),
        "the 'you may' of the card's own optional keyword action (exploit, CR"
        " 702.110a: 'you may sacrifice a creature'; exert, CR 701.43a: 'you"
        " choose to have it not untap'), which the record puts on the"
        " instructions its trigger buys, is no option of the link's",
        8,
        lambda d: (
            d.site.record.role != "keyword"
            and any(_your_keyword_may(x) for x in d.site.record.decides)
        ),
        reads=_dropping(_your_keyword_may),
        # L2 reads the finished link's optional: deleted alone, L10c hands L2's
        # count-once word to three exert triggers neither reading words
        # (Anep, Vizier of Hazoret; Clockwork Droid; Watchful Naga)
        delete_with=("L2",),
    ),
    Departure(
        "L10d",
        ("optional",),
        "a replacement's 'you may … instead' (dredge, CR 702.52a: 'you may"
        " instead mill N cards'; Abundance) is no option of the link's",
        17,
        lambda d: any(_your_replacement_may(x) for x in d.site.record.decides),
        reads=_dropping(_your_replacement_may),
    ),
    Departure(
        "L45",
        ("optional",),
        "a trigger's own 'you may' is read on every instruction of the trigger,"
        " where the record holds it once and an 'if you do' waits on it",
        237,
        lambda d: _trigger_may(d) and _trigger_may_whose(d) == "you",
        reads=_trigger_may_here,
        # undoes L10 (Trail of Crumbs) and L10c (Battlefield Scavenger): each
        # drops the record's "you may" on the instruction, L45 adds the
        # trigger's; L45 deleted alone, the link is not optional where
        # both readings say optional
        delete_with=("L10", "L10c"),
    ),
    Departure(
        "L45b",
        ("optional",),
        "another player's 'may' on a trigger ('they may pay {1}') is read as"
        " the controller's 'you may' on every instruction of the trigger",
        1,
        lambda d: _trigger_may(d) and _trigger_may_whose(d) != "you",
        reads=_trigger_may_here,
        blocked_by=_HORN,
    ),
    Departure(
        "L19",
        ("conditional",),
        "a gift's delivery is conditional by its verb (CR 702.174b: 'If this"
        " spell's gift cost was paid, [effect]'); the record's keyword option"
        " is no condition",
        11,
        lambda d: d.verb == "GiftDelivery",
        sets=True,
        blocked_by="the gift delivery's record holds no 'if its gift cost was"
        " paid' (Peerless Recycling, Dawn's Truce), though the same card's"
        " 'instead' arm carries the payment (AdditionalCostPaidInstead)",
    ),
    Departure(
        "L19b",
        ("conditional",),
        "a hideaway's link (keyed at its trigger's exile) is conditional by its verb",
        16,
        lambda d: d.verb == "HideawayConceal",
        sets=True,
        blocked_by="the link is keyed at the hideaway trigger's"
        " HideawayConceal, not at the play ability whose condition the record"
        " holds (Mosswort Bridge's 'if creatures you control have total power"
        " 10 or greater'), so the link's key never reads it, nor the play"
        " ability's own option ('You may play the exiled card'): the link is"
        " not optional",
    ),
    Departure(
        "L41",
        ("own_condition",),
        "a static play permission's condition is never the controller's own"
        " (it holds on every static play link, 67 cards, and changes one: on"
        " the rest it sets the value the record already gives)",
        1,
        lambda d: d.static,
        sets=False,
    ),
    Departure(
        "L54",
        ("own_condition",),
        "an 'if you do' on an option of the controller's inside a chosen mode is"
        " no own condition: the read reaches no mode's clause chain",
        1,
        _mode_chain_unread,
        sets=False,
    ),
    Departure(
        "L20",
        ("opponent_decides",),
        "another player decides every instruction of a unit that holds a"
        " payment of another's anywhere (an 'unless [a player] pays', a payment"
        " another player makes)",
        7,
        _another_pays,
        sets=True,
        blocked_by=_HORN,
        # undoes L43 on Gix, Yawgmoth Praetor and Unifying Theory: L43 makes
        # the draw after another player's payment no one else's decision, L20
        # sets it back; L20 deleted alone, it is no other player's decision
        # where both readings say it is
        delete_with=("L43",),
    ),
    Departure(
        "L20b",
        ("opponent_decides",),
        "another player decides a draw the shared player read"
        " (reads.instruction_player) says another player decides",
        4,
        _another_draws,
        sets=True,
        # undoes L25 on all four of its cards (Tell Me What You See, Palantír
        # of Orthanc, Combustible Gearhulk, Bane, Lord of Darkness): L25 reads
        # the clause's other-player "may" as the controller's, L20b sets the
        # decision back to the other player's, as the record has it; alone on
        # an empty table it changes nothing
        delete_with=("L25",),
    ),
    Departure(
        "L2",
        ("unpriced",),
        "an optional repeating trigger with a measured rate is held back to one"
        " use: the count-once word 'an optional trigger (plan E35 R6)'",
        210,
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


def draw_facts(d: DrawRead) -> dict[str, Any]:
    """The card-draw facts of one link (:data:`DERIVED`): each derived from
    the record as every row of :data:`DRAW` whose predicate holds and that
    names the fact reads it, then the rows' values in table order."""
    rows = [dep for dep in DRAW if dep.words is None and dep.applies(d)]
    facts: dict[str, Any] = {
        name: derive(_read_for(name, rows, d)) for name, derive in DERIVED.items()
    }
    for dep in rows:
        if dep.sets is not UNSET:
            facts.update(dict.fromkeys(dep.facts, dep.sets))
    return facts


def draw_outcomes(s: tm.Site, root: object, node: object) -> tuple[tm.Outcome, ...]:
    """The exclusive outcomes of one card-draw instruction (``DrawLink.branch``,
    read as its step is walked, before any link): the record's
    (:func:`terms.outcomes`) as every row of :data:`DRAW` that names
    ``branch`` reads it. Such a row's predicate reads the record, the root and
    the instruction only."""
    d = DrawRead(s, s.unit, root, node, tag_of(node) or "", own_unit=True)
    rows = [dep for dep in DRAW if "branch" in dep.facts and dep.applies(d)]
    return tm.outcomes(_read_for("branch", rows, d))


def _read_for(fact: str, rows: list[Departure], d: Read) -> tm.Site:
    """The link's site with its record as ``rows`` (each holding on the link)
    that name ``fact`` rewrite it, in table order."""
    rec = d.site.record
    for dep in rows:
        if dep.reads is not None and fact in dep.facts:
            rec = dep.reads(rec, d)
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


#: Each mana fact the record derives, by the link field it fills. The
#: activation cost's creatures (``deaths.creatures_sacrificed``, a use fact)
#: are added to ``sacrifices`` by ``mana`` (the legacy docstring's "outside
#: the table").
MANA_DERIVED: Mapping[str, Callable[[tm.Site], Any]] = {
    "conditional": tm.conditional,
    "own_condition": tm.own_condition,
    "cast_elsewhere": tm.cast_elsewhere,
    "optional": tm.optional,
    "opponent_pays": tm.decided,
    "sacrifices": tm.creatures_given,
}


def _trigger_own(d: ManaRead) -> bool:
    """A link its trigger delivers itself."""
    return d.own and d.unit is not None and d.unit.origin == "trigger"


def _flip(d: Read) -> bool:
    return any(o.kind in ("flip", "won") for o in d.site.record.outcome)


def _flip_condition(rec: tm.Terms, _d: Read) -> tm.Terms:
    """The flip read as a condition of chance beside its outcome."""
    return _with(
        rec, tm.Condition("random_or_revealed", "flip", "chance", "clause", "open")
    )


def _granted_trigger_if(c: tm.Condition) -> bool:
    return c.placed == "intervening"


def _nested(d: ManaRead) -> bool:
    """The record's ability is one the card's unit hands out (a granted,
    token or emblem ability), not the unit itself."""
    ab = d.site.record.ability
    return ab is not None and ab.path != ()


def _maybe_yours_may(x: tm.Decider) -> bool:
    """A "may" of a player who may be the controller."""
    return x.how == "may" and x.who in MAYBE_YOURS


def _others_unless(x: tm.Decider) -> bool:
    return x.how == "unless" and x.who != "you"


def _your_may_not_up_to(x: tm.Decider) -> bool:
    return tm.your_option(x) and x.written != "up_to"


def _opponents_turn_only(d: ManaRead) -> bool:
    """ "Activate only during an opponent's turn" on the unit's ability."""
    return d.unit is not None and any(
        tag_of(cond) == "IsOpponentsTurn"
        for cond in activation_restriction_conditions(d.unit.node)
    )


def _off_chain_may(d: ManaRead) -> Callable[[tm.Decider], bool]:
    """A "you may" of the controller's on the instruction itself where the
    trigger's clause chain, read to its first mana instruction, does not
    reach the instruction (a mode's, a die's row)."""
    reached = any(getattr(w, "effect", None) is d.node for w in d.chain)

    def test(x: tm.Decider) -> bool:
        return tm.your_option(x) and x.written == "instruction" and not reached

    return test


def may_by_its_controller(root: object, node: object) -> bool:
    """Whether an optional instruction is done by the controller of the
    object it names, not the ability's controller ("Its controller may exile
    it": phase's ``actor`` of ``ParentTargetController``). Moved from
    ``links.deaths`` in slice 4: the mana family's chain option
    (:func:`_controllers_option`) and the removal family's L17 read it, no
    link module."""
    player = getattr(node, "actor", None)
    while isinstance(player, MirrorVariant):
        player = player.inner
    if tag_of(player) != "ParentTargetController":
        return False
    for holder in iter_typed_nodes(root):
        if getattr(holder, "effect", None) is node:
            return getattr(holder, "optional", None) is True
    return False


def _controllers_option(root: object, effect: object) -> bool:
    """Whether ``effect`` is an option the mana family read as its
    controller's own: its wrapper is optional (``reads.effect_owner_optional``)
    and names no player to act (``reads.effect_owner_player_scope``), no
    other player decides it (``reads.effect_decided_by_another``), and
    phase's actor names no other player (:func:`may_by_its_controller`,
    ``reads.effect_doer``)."""
    return (
        effect_owner_optional(root, effect)
        and effect_owner_player_scope(root, effect) is None
        and not effect_decided_by_another(root, effect)
        and not may_by_its_controller(root, effect)
        and effect_doer(effect) in (None, "You")
    )


def _chain_option(d: ManaRead, *, yours: bool) -> bool:
    """An option on the trigger's clause chain at or before its first mana
    instruction that the mana family read as the controller's own
    (:func:`_controllers_option`), whose own record gives it to the
    controller (``yours``: a "you may" of theirs, :func:`terms.your_option`)
    or not."""
    root = d.unit.node if d.unit is not None else None
    for w in d.chain:
        effect = getattr(w, "effect", None)
        if effect is None or not _controllers_option(root, effect):
            continue
        found = tm.site(d.site.tree, effect)
        mine = found is not None and any(map(tm.your_option, found.record.decides))
        if mine is yours:
            return True
    return False


def _trigger_may_offered(d: ManaRead) -> bool:
    """The trigger's own "may" (:func:`_trigger_may`), offered to no other
    player (``reads.offered_to_controller``)."""
    return _trigger_may(d) and d.unit is not None and offered_to_controller(d.unit.node)


def _given_once(d: ManaRead) -> bool:
    """An "if you do" / "when you do" on a plain creature of the
    controller's given up as the unit's option resolves, on a link the unit
    delivers, where the record prices none (:func:`terms.creatures_given`
    prices one only on a repeating trigger)."""
    a = d.site.record.after
    return (
        d.own
        and a is not None
        and a.relation in ("did", "when_did")
        and a.what == ("plain_creature",)
        and not tm.creatures_given(d.site)
    )


def _given_count(d: ManaRead) -> int:
    """The creatures the option an "if you do" waits on gives up: its
    payment's count, one where the record holds none (the count
    :func:`terms.creatures_given` reads for a repeating trigger)."""
    a = d.site.record.after
    op = d.site.terms.payments.get(a.on) if a is not None and a.on else None
    return (op.count or 1) if op is not None else 1


def _chain_other(d: ManaRead) -> bool:
    """The mana family's chain walk read a condition on the unit's clause
    chain that gates every link the unit delivers (``mana._chain_gate``
    ``other``), on a link its unit delivers and not a gift's delivery (L19's).
    The rows L7 and L7d to L7g each name one shape of it."""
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


def _free_decline(d: ManaRead) -> bool:
    """L7d: an "if you don't" on the chain after an option of the
    controller's, which the link's record says waits on a free option of
    theirs (``reads.free_decline``)."""
    a = d.site.record.after
    return (
        _chain_other(d)
        and a is not None
        and a.relation == "did_not"
        and a.waits_on == "free_option"
        and a.decider == "you"
        and any(
            tag_of(cond) == "Not"
            and tag_of(getattr(cond, "condition", None)) == "EffectOutcome"
            and _yours_to_decide(previous)
            for _place, cond, previous in _chain_conditions(d)
        )
    )


def _cast_always_meets(d: ManaRead) -> bool:
    """L7e: a condition the record settles as always met by the counted
    cast (``Condition.settled`` ``always``)."""
    return _chain_other(d) and any(
        c.settled == "always" for c in d.site.record.conditions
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


def _condition_after_link(d: ManaRead) -> bool:
    """L7g: a condition on a clause after the link's own instruction (the walk
    reads the chain to the first instruction of the mana family's verbs, and
    the link's is none of them)."""
    own = next(
        (i for i, w in enumerate(d.chain) if getattr(w, "effect", None) is d.node),
        None,
    )
    return (
        _chain_other(d)
        and own is not None
        and any(place > own for place, _cond, _previous in _chain_conditions(d))
    )


#: Every departure of the mana family's reading from the record: the
#: rewrites of what it read (each on the facts it names), then the values it
#: set, in the order the mana links set them before slice 3.
MANA: tuple[Departure, ...] = (
    Departure(
        "L5",
        ("conditional", "own_condition"),
        "a coin flip's arm or an 'if you win' is a condition of chance"
        " (reads.effect_conditional reads the flip's outcome; the design's L5:"
        " mana reads a flip as the one condition value), beside its outcome",
        1,
        _flip,
        reads=_flip_condition,
        blocked_by="ManaLink holds no outcome fact and MANA_DERIVED reads none"
        " (card draw's branch has no mana counterpart): with L5 deleted, The"
        " Gold Saucer's '{2}, {T}: Flip a coin. If you win the flip, create a"
        " Treasure token.' would read as certain. The same gap covers a die"
        " roll's row, which no row stands for, so it reads as certain with the"
        " table or without it: Journey to the Lost City's '1—9 | You may put a"
        " land card from among those cards onto the battlefield.' (the"
        " record's outcome kind 'die', share 0.45)",
    ),
    Departure(
        "L12",
        ("conditional", "own_condition"),
        "a mode chosen as the permanent entered (a chosen label) is an own"
        " condition (reads.condition_owned's ChosenLabelIs), not a free choice",
        1,
        lambda d: d.root is not None and bool(_entered_modes(d, CHOSEN_LABEL)),
        reads=_mode_condition(CHOSEN_LABEL),
    ),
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
        "L27",
        ("conditional", "own_condition"),
        "a granted, token or emblem ability is read from its own body: the"
        " static's 'as long as' or the granting instruction's conditions unread",
        6,
        _granting,
        reads=lambda rec, _d: _without(rec, lambda c: c.placed == "granting"),
    ),
    Departure(
        "L39",
        ("conditional", "own_condition"),
        "a granted trigger is read from its body: its own intervening 'if' unread",
        1,
        lambda d: (
            _nested(d) and any(map(_granted_trigger_if, d.site.record.conditions))
        ),
        reads=lambda rec, _d: _without(rec, _granted_trigger_if),
    ),
    Departure(
        "L31",
        ("conditional", "own_condition"),
        "an activation restriction on the card's own state (a station or level"
        " threshold) is no condition (reads.restricting_conditions reads"
        " RequiresCondition only)",
        4,
        lambda d: any(_state_restriction(c) for c in d.site.record.conditions),
        reads=lambda rec, _d: _without(rec, _state_restriction),
    ),
    Departure(
        "L42",
        ("conditional", "own_condition"),
        "an 'Activate only if' is read only on a Mana effect of the ability"
        " (mana._mana_link's _gated before slice 3): a token or a land the"
        " ability makes reads none",
        3,
        lambda d: (
            d.ability is None
            and any(_activation_condition(c) for c in d.site.record.conditions)
        ),
        reads=lambda rec, _d: _without(rec, _activation_condition),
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
        20,
        lambda d: _trigger_own(d) and _trigger_may_offered(d),
        reads=_trigger_may_here,
        # undoes L10 on Rampant Frogantua and The Gitrog, Ravenous Ride: L10
        # drops the record's "up to" on the put, L45 adds the trigger's "you
        # may"; L45 deleted alone, the put is not optional where both
        # readings say optional
        delete_with=("L10",),
    ),
    Departure(
        "L55",
        ("optional",),
        "a 'you may' on an instruction the trigger's clause chain, read to its"
        " first mana instruction, does not reach (a mode's, a die's row) is no"
        " option of the link's",
        2,
        lambda d: (
            _trigger_own(d) and any(map(_off_chain_may(d), d.site.record.decides))
        ),
        reads=lambda rec, d: _dropping(_off_chain_may(d))(rec, d),
    ),
    Departure(
        "L25",
        ("opponent_pays",),
        "a 'may' of a player who may be the controller (each player's, either"
        " player's, a target's controller's) is no other player's decision",
        9,
        lambda d: any(_maybe_yours_may(x) for x in d.site.record.decides),
        reads=_dropping(_maybe_yours_may),
        blocked_by="the record's decider who may be the controller is never"
        " resolved against the link's own player, as card draw's L25b:"
        " Kynaios and Tiro of Meletis's 'Each player may put a land card from"
        " their hand onto the battlefield' (each_player), Oath of Lieges's"
        " 'The first player may search' (either_player) and Natural Balance's"
        " 'Each player who controls four or fewer lands may search'"
        " (each_player, on the controller's own search) would be another"
        " player's decision for the player who decides it",
        # the row also turns Demolition Field, where its reason is not true:
        # "That land's controller may search" names the controller of "target
        # nonbasic land an opponent controls", always an opponent, so the
        # record's target_controller decider is right by the text; what is
        # wrong there is outside the record, the link's whose (yours) and no
        # link for "You may search your library for a basic land card, put it
        # onto the battlefield" (the backlog)
    ),
    Departure(
        "L44",
        ("opponent_pays",),
        "an 'unless' another player pays on the spell's first clause is no"
        " other player's decision: mana reads another player's payment only on"
        " the unit's clause chain (L7b)",
        1,
        lambda d: any(_others_unless(x) for x in d.site.record.decides),
        reads=_dropping(_others_unless),
    ),
    Departure(
        "L19",
        ("conditional",),
        "a gift's delivery is conditional by its verb (CR 702.174b: 'If this"
        " spell's gift cost was paid, [effect]')",
        2,
        lambda d: d.link.verb == "GiftDelivery",
        sets=True,
        blocked_by="the gift delivery's record holds no 'if its gift cost was"
        " paid' (Bilbo's Gambit, Blooming Blast), as card draw's L19",
    ),
    Departure(
        "L56",
        ("conditional", "own_condition"),
        "an ability a grant with a condition of its own hands out is"
        " conditional and never the controller's own (mana._grant_links read"
        " the static's condition, whatever it is)",
        5,
        lambda d: d.granting,
        sets={"conditional": True, "own_condition": False},
        # undoes L27 on four cards (Alchemist's Talent, Joraga Treespeaker,
        # Sorcerer Class, The World Tree): L27 drops the grant's condition the
        # record holds, L56 sets it back; L56 deleted alone, the link is
        # unconditional where both readings say conditional
        delete_with=("L27",),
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
        "L7d",
        ("conditional",),
        "an 'if you don't' after the controller's own free option, on the"
        " unit's clause chain ('You may cast it. If you don't, create a"
        " Treasure token.' — Vaan, Street Thief), is a condition of every link"
        " the unit delivers (mana._chain_gate 'other'); the record reads it as"
        " none (reads.free_decline)",
        2,
        _free_decline,
        sets=True,
    ),
    Departure(
        "L7e",
        ("conditional",),
        "a condition the counted cast always meets ('If this spell was cast"
        " from your hand, add ten mana of any one color.' — Apex of Power) is a"
        " condition of every link the unit delivers (mana._chain_gate 'other');"
        " the record settles it as met",
        1,
        _cast_always_meets,
        sets=True,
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
        "L7g",
        ("conditional",),
        "a condition on a clause after the link's own instruction gates the"
        " link (mana._chain_gate 'other': the walk reads the chain to the"
        " first instruction of the mana family's verbs, and a reveal-until is"
        " none: Recross the Paths's 'Clash with an opponent. If you win, return"
        " Recross the Paths to its owner's hand.' after its land is put)",
        1,
        _condition_after_link,
        sets=True,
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
        "L4",
        ("conditional",),
        "a reflexive 'when you do' after an instruction that is no choice, on"
        " the unit's clause chain, is read as holding whenever the ability"
        " resolves (reads.reflexive_holds: a mandatory instruction is read as"
        " occurring, and CR 603.12's reflexive triggers 'trigger based on"
        " whether the trigger event or events occurred earlier during the"
        " resolution'): every link the unit delivers is unconditional"
        " (mana._chain_gate 'holds', with no activation restriction)",
        6,
        lambda d: (
            d.own
            and d.gate == "holds"
            and d.unit is not None
            and next(restricting_conditions(d.unit.node), MISSING) is MISSING
        ),
        sets=False,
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
    Departure(
        "L21",
        ("conditional",),
        "'Activate only during an opponent's turn' is a timing, no condition",
        1,
        lambda d: d.own and _opponents_turn_only(d),
        sets=False,
        blocked_by="ManaLink.lasts ('opponent_turn') and its count-once word,"
        " outside the record, read the same restriction: Lavinia, Foil to"
        " Conspiracy's mana would be both an opponent's-turn mana and a"
        " condition",
    ),
    Departure(
        "L57",
        ("optional",),
        "a 'you may' (not an 'up to') is read only on a link its trigger"
        " delivers itself: a spell's, an activated or loyalty ability's (CR"
        " 117.1b: 'A player may activate an activated ability any time they"
        " have priority'; the number reads the choice off its delivery), a"
        " delayed or granted body's is no option of the link's",
        33,
        lambda d: (
            not _trigger_own(d) and any(map(_your_may_not_up_to, d.site.record.decides))
        ),
        sets=False,
    ),
    Departure(
        "L58",
        ("optional",),
        "an option of the controller's on the trigger's clause chain at or"
        " before its first mana instruction is read on every link the trigger"
        " delivers (where the trigger has no 'may' of its own, L45's, and no"
        " creature is priced for it, L59's)",
        3,
        lambda d: (
            _trigger_own(d)
            and not _trigger_may_offered(d)
            and not tm.creatures_given(d.site)
            and _chain_option(d, yours=True)
        ),
        sets=True,
    ),
    Departure(
        "L58b",
        ("optional",),
        "another player's option on the trigger's clause chain at or before"
        " its first mana instruction, which the record gives that player"
        " ('that player may pay', 'its controller may add'), is read as the"
        " controller's option on every link the trigger delivers",
        2,
        lambda d: (
            _trigger_own(d)
            and not _trigger_may_offered(d)
            and not tm.creatures_given(d.site)
            and not _chain_option(d, yours=True)
            and _chain_option(d, yours=False)
        ),
        sets=True,
    ),
    Departure(
        "L59",
        ("optional",),
        "the option a creature is given up for as a repeating trigger"
        " resolves, which the record prices as a cost and no option"
        " (terms.optional), is the link's option",
        3,
        lambda d: _trigger_own(d) and tm.creatures_given(d.site) > 0,
        sets=True,
    ),
    Departure(
        "L29",
        ("sacrifices",),
        "a creature given up as any unit's option resolves ('you may"
        " sacrifice a creature. If you do') is a sacrifice, not only on a"
        " repeating trigger",
        2,
        _given_once,
        sets=_given_count,
    ),
)


def mana_facts(d: ManaRead) -> dict[str, Any]:
    """The mana facts of one link (:data:`MANA_DERIVED`): each derived from
    the record as every row of :data:`MANA` whose predicate holds and that
    names the fact reads it, then the rows' values in table order (one value
    for every fact a row names, a value per fact, or one a row computes from
    the read)."""
    rows = [dep for dep in MANA if dep.applies(d)]
    facts: dict[str, Any] = {
        name: derive(_read_for(name, rows, d)) for name, derive in MANA_DERIVED.items()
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


def random_modes(s: tm.Site) -> int:
    """The modes of a mode chosen at random the instruction is one of (the
    record's ``random`` outcome, its ``arms``), 0 for none: the removal
    link's ``random_modes`` (the design's §4.3)."""
    return next((o.arms for o in s.record.outcome if o.kind == "random"), 0)


#: Each removal fact the record derives, by the name :func:`death_facts`
#: gives it: ``decided`` is the link's ``certain`` turned over (on a route
#: that is certain at all, ``deaths.ROUTES``), ``sacrifices`` the resolving
#: part (an activation cost's are the use facts', :func:`use_facts`).
DEATH_DERIVED: Mapping[str, Callable[[tm.Site], Any]] = {
    "conditional": tm.conditional,
    "own_condition": tm.own_condition,
    "cast_elsewhere": tm.cast_elsewhere,
    "decided": tm.decided,
    "sacrifices": tm.creatures_given,
    "random_modes": random_modes,
}

#: The builders that read the shared condition reads (``reads.effect_conditional``
#: and its kin) at an instruction of the card's own unit or of a granted body.
_READS_CONDITIONS: frozenset[str] = frozenset(
    {VIA_INSTRUCTION, VIA_MADE, VIA_DAMAGE_TO}
)

#: The conditions on a spell's first wrapper that say how it was paid for: an
#: alternative cost (CR 118.9) or an additional one (CR 118.8: a kicker,
#: CR 702.33a).
COST_RIDERS: frozenset[str] = frozenset(
    {"AlternativeManaCostPaid", "AdditionalCostPaid"}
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


def _restriction(c: tm.Condition) -> bool:
    return c.placed == "restriction"


def _unread(c: tm.Condition) -> bool:
    return c.placed == "unread"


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


def _wrapper_before(root: object, node: object) -> object | None:
    """The ability wrapper whose ``sub_ability`` is the one that owns ``node``
    (the instruction a reflexive "When you do" follows), or ``None``."""
    wrapper = getattr(root, "execute", None) or root
    while isinstance(wrapper, TypedMirrorNode):
        sub = getattr(wrapper, "sub_ability", None)
        if isinstance(sub, TypedMirrorNode) and getattr(sub, "effect", None) is node:
            return wrapper
        wrapper = sub
    return None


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


def _reflexive_holds(d: DeathRead) -> bool:
    """L4: the instruction's "when you do" (its own wrapper's, or carried to
    it) follows an instruction that is no choice and under no condition of
    its own (``reads.reflexive_holds``), with no other condition on the
    ability."""
    if d.via != VIA_INSTRUCTION or d.root is None:
        return False
    cond, clause = _own_wrapper_condition(d)
    return (
        tag_of(cond) == "WhenYouDo"
        and not _outer_condition(d, cond)
        and reflexive_holds(cond, _wrapper_before(d.root, clause))
    )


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


def _cost_rider(d: DeathRead) -> bool:
    """L8d: how a spell or an ability was paid for, on its first wrapper,
    read as a rider of that first instruction only, for an instruction after
    it with no condition of its own: an alternative cost (CR 118.9: "a cost
    ... that its controller may pay rather than paying the spell's mana
    cost"; Baleful Mastery's "You may pay {1}{B} rather than pay this
    spell's mana cost. If the {1}{B} cost was paid, an opponent draws a card.
    Exile target creature or planeswalker.") or an additional one (CR 118.8;
    a kicker, CR 702.33a: "You may pay an additional [cost] as you cast this
    spell")."""
    if d.via != VIA_INSTRUCTION or d.root is None:
        return False
    return (
        getattr(d.root, "execute", None) is None
        and getattr(d.root, "effect", None) is not d.node
        and tag_of(getattr(d.root, "condition", None)) in COST_RIDERS
        and _own_wrapper_condition(d)[0] is None
    )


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


def _conditions_over_a_cost(d: DeathRead) -> list[tuple[object, object]]:
    """The conditions the shared read finds for a cost leaf of the card's own
    ability, read from the ability's root (``reads.gating_reads`` as the
    per-card numbers ask it, ``reads.counted_read``; a condition every cast
    from the hand meets left out): the ability's own and its first clause's,
    which reach no instruction of the cost. Each with the instruction it is
    read for."""
    if d.via != VIA_INSTRUCTION or d.role != "cost" or d.root is None:
        return []
    counted = counted_read(d.site.tree)
    return [
        (subject, cond)
        for subject, cond, held in gating_reads(
            d.root,
            d.node,
            as_written=counted["as_written"],
            otherwise=True,
            chosen_zones=counted["chosen_zones"],
            met_scopes=counted["met_scopes"],
            paid_clauses=counted["paid_clauses"],
        )
        if held is not True
    ]


def _ability_conditions(rec: tm.Terms, d: DeathRead) -> tm.Terms:
    """The record with the conditions :func:`_conditions_over_a_cost` finds,
    each the controller's own where ``reads.condition_owned`` says so (what
    the condition asks is not read: the views read whose, where and whether
    it is settled)."""
    return _with(
        rec,
        *(
            tm.Condition(
                "mixed",
                tm.condition_leaf(cond),
                "yours" if condition_owned(d.root, subject, cond) else "game",
                "clause",
                "open",
            )
            for subject, cond in _conditions_over_a_cost(d)
        ),
    )


def _ability_condition_unplaced(d: DeathRead) -> bool:
    """L28b: the condition of the ability itself (the root's own: a
    replacement's, a trigger's, a static's) has a leaf the record cannot place
    (:data:`terms.UNPLACED_CONDITIONS`: "If damage would be dealt to Outfitted
    Jouster while it's equipped", phase's ``OnlyIfStatic``), which the record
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


def _after_open_flip(d: DeathRead) -> bool:
    """L16: a clause phase left unparsed after a coin flip phase typed with no
    outcome, read as that flip's outcome (``deaths._recovered_link``; Goblin
    Assassin's "Each player whose coin comes up tails sacrifices a
    creature")."""
    if d.via != VIA_RECOVERED or d.unit is None:
        return False
    for cnode in d.unit.effects:
        if cnode.node is d.node:
            return False
        if is_flip_coin(cnode.node) and not any(
            getattr(cnode.node, f, None) is not None
            for f in ("win_effect", "lose_effect")
        ):
            return True
    return False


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


def _after_relation(rec: tm.Terms, relation: tm.Relation) -> tm.Terms:
    """The record with its "if you do" read as ``relation``."""
    assert rec.after is not None
    return dataclasses.replace(
        rec, after=dataclasses.replace(rec.after, relation=relation)
    )


def _another_decides_on_its_wrapper(x: tm.Decider) -> bool:
    return (
        x.who != "you"
        and x.how == "may"
        and x.written in ("instruction", "named_player")
    )


#: What blocks deleting L17 and L17b: the record's decider of "its controller
#: may".
_ITS_CONTROLLER = (
    " the record writes the 'may' of the controller of the object an"
    " instruction names (phase's actor ParentTargetController) as the"
    " controller's own 'you may', so with the row deleted it would be no other"
    " player's decision"
)

#: Every departure of removal's reading from the record: the rewrites of what
#: it read (each on the facts it names), then the values it set, in table
#: order. ``cards`` and the table's exhaustiveness are measured by
#: ``impact/terms-4/shadow.py``, ``delete_with`` by ``impact/terms-4/pairscan.py``.
DEATH: tuple[Departure, ...] = (
    Departure(
        "L5",
        ("conditional", "own_condition"),
        "a coin flip's or a clash's arm (an 'if you win') is a condition of"
        " chance (reads.effect_conditional reads the flip's outcome), beside"
        " its outcome",
        19,
        lambda d: _reads_conditions(d) and _flip(d),
        reads=_flip_condition,
        blocked_by="DeathLink holds no outcome fact and DEATH_DERIVED reads"
        " none: with L5 deleted, Boompile's '{T}: Flip a coin. If you win the"
        " flip, destroy all nonland permanents.' would read as certain",
    ),
    Departure(
        "L48",
        ("conditional", "own_condition"),
        "a trigger's event written as a condition (EventTime, MinCoAttackers,"
        " ExceptFirstDrawInDrawStep) is an intervening 'if'",
        51,
        lambda d: _reads_conditions(d) and _event_condition(d) is not MISSING,
        reads=_event_as_intervening,
        # undoes L27 on two Station cards (D-7 Battle Cruiser; Dawnsire,
        # Sunstar Dreadnought): L27 drops the condition of the static that
        # grants the trigger, L48 reads the trigger's event as one; L48
        # deleted alone, the link is unconditional where both readings say
        # conditional
        delete_with=("L27",),
    ),
    Departure(
        "L12",
        ("conditional", "own_condition"),
        "a mode chosen as the permanent entered (a chosen label) is an own"
        " condition (reads.condition_owned's ChosenLabelIs), not a free choice",
        5,
        lambda d: _reads_conditions(d) and bool(_entered_modes(d, CHOSEN_LABEL)),
        reads=_mode_condition(CHOSEN_LABEL),
    ),
    Departure(
        "L3",
        ("conditional", "own_condition"),
        "an activation restriction is no condition: the count-once whitelist"
        " reads it as a restriction word or prices it"
        " (deaths._restriction_blockers)",
        70,
        lambda d: (
            _reads_conditions(d) and any(map(_restriction, d.site.record.conditions))
        ),
        reads=lambda rec, _d: _without(rec, _restriction),
        blocked_by="the restriction is read outside the record by the count-once"
        " whitelist, as its word (deaths._restriction_blockers: Greater"
        " Gargadon's 'Activate only if this card is suspended' is 'the"
        " restriction RequiresCondition') or priced (an attack restriction is"
        " deaths.ability_cost's attacked: Ancient Hellkite's 'Activate only if"
        " this creature is attacking' is used at the attack rate); with L3"
        " deleted the restriction would also be a condition, the same text read"
        " twice: settle first which one owns an activation restriction",
    ),
    Departure(
        "L27",
        ("conditional", "own_condition"),
        "a granted, token or emblem ability is read from its own body: the"
        " static's 'as long as' or the granting instruction's conditions unread",
        19,
        lambda d: _reads_conditions(d) and _granting(d),
        reads=lambda rec, _d: _without(rec, lambda c: c.placed == "granting"),
    ),
    Departure(
        "L4",
        ("conditional", "own_condition"),
        "a reflexive 'when you do' after an instruction that is no choice and"
        " under no condition of its own is read as holding whenever the ability"
        " resolves (reads.reflexive_holds)",
        25,
        _reflexive_holds,
        reads=lambda rec, _d: dataclasses.replace(rec, after=None),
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
        "L8d",
        ("conditional", "own_condition"),
        "how a spell was paid for, on its first clause (an alternative cost, CR"
        " 118.9, or an additional one), is a rider of that first instruction"
        " only, no condition of the instructions after it",
        1,
        _cost_rider,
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
        "L26",
        ("conditional", "own_condition"),
        "a cost leaf of the card's own ability is read under the conditions the"
        " shared read finds for it from the ability's root (its first clause's)",
        3,
        lambda d: bool(_conditions_over_a_cost(d)),
        reads=_ability_conditions,
    ),
    Departure(
        "L61",
        ("conditional", "own_condition"),
        "a condition the text states and no node carries (the recovery stage's"
        " 'a condition' mark) is read on the instruction's own link only, not"
        " on its planeswalker or battle damage",
        6,
        lambda d: (
            d.via == VIA_DAMAGE_TO and any(map(_unread, d.site.record.conditions))
        ),
        reads=lambda rec, _d: _without(rec, _unread),
    ),
    Departure(
        "L62",
        ("conditional", "own_condition", "cast_elsewhere", "decided"),
        "an ability the card hands out reads no terms on its cost and on its"
        " planeswalker or battle damage (deaths._granted_links builds them with"
        " no root)",
        10,
        lambda d: d.via in _READS_CONDITIONS and d.root is None,
        sets=_NO_TERMS,
    ),
    Departure(
        "L15",
        ("conditional", "own_condition", "cast_elsewhere", "decided"),
        "the legend rule's link (CR 704.5j) is built with no condition and no"
        " other player's decision",
        13,
        lambda d: d.via == VIA_LEGEND,
        sets=_NO_TERMS,
    ),
    Departure(
        "L32",
        ("conditional", "own_condition", "cast_elsewhere", "decided"),
        "a static toughness reduction, its own or one an effect hands out,"
        " reads no condition (the static's 'as long as', 'otherwise')",
        13,
        lambda d: d.via in (VIA_STATIC, VIA_HANDED_OUT),
        sets=_NO_TERMS,
    ),
    Departure(
        "L16",
        ("conditional", "own_condition", "cast_elsewhere", "decided"),
        "a clause phase left unparsed (the recovery stage's reading) reads none"
        " of the record's terms but a condition the text states and no node"
        " carries",
        7,
        lambda d: d.via == VIA_RECOVERED,
        reads=lambda rec, _d: dataclasses.replace(
            _without(rec, lambda c: not (_unread(c) and c.leaf == tm.UNREAD_CONDITION)),
            decides=(),
            after=None,
            outcome=(),
        ),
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
        "L36",
        ("own_condition",),
        "the 'otherwise' of an 'if you do' on an option the record gives the"
        " controller is their own condition (reads.condition_owned on the"
        " clause's EffectOutcome, reached from its else arm)",
        2,
        lambda d: (
            _reads_conditions(d)
            and d.site.record.after is not None
            and d.site.record.after.relation == "otherwise_of"
        ),
        reads=lambda rec, _d: _after_relation(rec, "did"),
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
        "the ability's own condition the record cannot place (a replacement's"
        " 'while it's equipped', phase's OnlyIfStatic), kept on the ability's"
        " record only, is a condition of its instructions",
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
        "L25",
        ("decided",),
        "another player's 'may' on the instruction's own clause (its own or a"
        " named player's) is no other player's decision"
        " (reads.effect_decided_by_another reads only unless_pay and"
        " optional_for)",
        3,
        lambda d: (
            _reads_conditions(d)
            and any(map(_another_decides_on_its_wrapper, d.site.record.decides))
        ),
        reads=_dropping(_another_decides_on_its_wrapper),
    ),
    Departure(
        "L37",
        ("decided",),
        "a pile another player splits is no other player's decision",
        2,
        lambda d: (
            _reads_conditions(d)
            and any(x.how == "splits_pile" for x in d.site.record.decides)
        ),
        reads=_dropping(lambda x: x.how == "splits_pile"),
    ),
    Departure(
        "L43",
        ("decided",),
        "an instruction after another player's option declined ('if no one"
        " does', 'if that player doesn't') is decided by no one else"
        " (reads.effect_decided_by_another reads only 'if a player does')",
        2,
        lambda d: (
            _reads_conditions(d)
            and d.site.record.after is not None
            and d.site.record.after.relation == "did_not"
            and d.site.record.after.decider not in (None, "you")
        ),
        reads=_after_decider(None),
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
        "a sacrifice another player may decline at a penalty"
        " (reads.punisher_choice: an optional sacrifice whose next step goes"
        " off only if it was not made, by each opponent, a target opponent,"
        " each player on their upkeep, or the controller of a permanent the"
        " ability names) is another player's decision",
        6,
        lambda d: _punisher(d) and not _your_own_punisher(d),
        sets=True,
        blocked_by="Star Athlete's 'choose up to one target nonland permanent."
        " Its controller may sacrifice it. If they don't, …':" + _ITS_CONTROLLER,
        # undoes L25 on five cards (Braids's Frightful Return; Braids, Arisen
        # Nightmare; Fandaniel, Telophoroi Ascian; Pillar Tombs of Aku; Rakdos,
        # Patron of Chaos): L25 drops the record's other-player "may", L17b
        # sets the decision back; L17b deleted alone, the sacrifice is no
        # other player's decision where both readings say it is
        delete_with=("L25",),
    ),
    Departure(
        "L17c",
        ("decided",),
        "a sacrifice of the controller's own permanent that the controller may"
        " decline at a penalty ('you may sacrifice an artifact. If you don't,"
        " tap this creature': reads.punisher_choice) is another player's"
        " decision",
        2,
        _your_own_punisher,
        sets=True,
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


def death_facts(d: DeathRead) -> dict[str, Any]:
    """The removal facts of one leave link (:data:`DEATH_DERIVED`): each
    derived from the record as every row of :data:`DEATH` whose predicate
    holds and that names the fact reads it, then the rows' values in table
    order (one value for every fact a row names, a value per fact, or one a
    row computes from the read)."""
    rows = [dep for dep in DEATH if dep.applies(d)]
    facts: dict[str, Any] = {
        name: derive(_read_for(name, rows, d)) for name, derive in DEATH_DERIVED.items()
    }
    return _settle(rows, d, facts)
