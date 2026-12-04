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

ADR-0070's amendment "a ruling reaches its reason, and the terms of an
instruction", sections "slice 2: card draw reads the record" and "slice 3:
mana reads the record".
"""

from __future__ import annotations

import dataclasses
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any

from mtg_utils._analysis.links import terms as tm
from mtg_utils._analysis.links.deaths import may_by_its_controller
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
    find_owner_wrapper,
    gating_reads,
    instruction_player,
    iter_typed_nodes,
    memo_on,
    offered_to_controller,
    present,
    restricting_conditions,
    tag_of,
)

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
    read on every link, ``applies`` unasked). ``blocked_by`` names what must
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
    words: Callable[[DrawLink], tuple[str, ...]] | None = None
    blocked_by: str = ""
    delete_with: tuple[str, ...] = ()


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


def _entered_modes(d: DrawRead | ManaRead, tags: frozenset[str]) -> list[object]:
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
) -> Callable[[tm.Terms, DrawRead | ManaRead], tm.Terms]:
    """The modes of ``tags`` read as conditions where they gate the
    instruction: the controller's own for a chosen label, the game's for a
    Ring-bearer chosen (``reads.condition_owned``)."""

    def read(rec: tm.Terms, d: DrawRead | ManaRead) -> tm.Terms:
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


def _granting(d: DrawRead | ManaRead) -> bool:
    return any(c.placed == "granting" for c in d.site.record.conditions)


def _unplaced_condition(d: DrawRead) -> bool:
    return any(
        u in tm.UNPLACED_CONDITIONS.values() or u.startswith(_GUESSED)
        for u in d.site.record.unplaced
    )


def _unplaced_as_condition(rec: tm.Terms, _d: DrawRead) -> tm.Terms:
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


def _event_condition(d: DrawRead | ManaRead) -> object:
    """The condition of the trigger the walk started from, where it is the
    trigger's event (:func:`terms.trigger_event`), else ``MISSING``."""
    root = d.root
    if getattr(root, "execute", None) is None:
        return MISSING
    cond = getattr(root, "condition", MISSING)
    return cond if present(cond) and tm.trigger_event(cond) else MISSING


def _event_as_intervening(rec: tm.Terms, d: DrawRead | ManaRead) -> tm.Terms:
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


def _after_decider(who: tm.Who | None) -> Callable[[tm.Terms, DrawRead], tm.Terms]:
    def read(rec: tm.Terms, _d: DrawRead) -> tm.Terms:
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
) -> Callable[[tm.Terms, DrawRead | ManaRead], tm.Terms]:
    """The record with no decider ``test`` names: card draw read none."""

    def read(rec: tm.Terms, _d: DrawRead | ManaRead) -> tm.Terms:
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


def _read_for(fact: str, rows: list[Departure], d: DrawRead | ManaRead) -> tm.Site:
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


def _flip(d: ManaRead) -> bool:
    return any(o.kind in ("flip", "won") for o in d.site.record.outcome)


def _flip_condition(rec: tm.Terms, _d: ManaRead) -> tm.Terms:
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


def _controllers_option(root: object, effect: object) -> bool:
    """Whether ``effect`` is an option the mana family read as its
    controller's own: its wrapper is optional (``reads.effect_owner_optional``)
    and names no player to act (``reads.effect_owner_player_scope``), no
    other player decides it (``reads.effect_decided_by_another``), and
    phase's actor names no other player (``deaths.may_by_its_controller``,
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
    for dep in rows:
        if isinstance(dep.sets, Mapping):
            facts.update(dep.sets)
        elif callable(dep.sets):
            facts.update(dict.fromkeys(dep.facts, dep.sets(d)))
        elif dep.sets is not UNSET:
            facts.update(dict.fromkeys(dep.facts, dep.sets))
    return facts
