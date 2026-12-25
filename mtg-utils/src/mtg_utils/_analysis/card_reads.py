"""Per-card reads off a card's trees, persisted beside the bulk.

A tune asks a few facts of every candidate it pages: whether a rock's mana is
spendable (``roles.DeckMana.dead_mana``) or gated (``roles.is_reliable_ramp``),
whether the card has trees at all (``roles.is_interaction``'s text degrade), how
a creature comes back from the graveyard (``lanes.card_advantage``), and the
deck's own signals without the membership floor (``signals.read_deck_signals``).
Building the trees to answer them was the largest share of a warm tune (backlog
(l), 2026-10-25: about 4,000 cards' trees under Eldrazi Unbound). Each read here
is a pure function of the card (its phase records and bulk record) and the code,
so :func:`card_read` memoizes it per oracle_id and, with the sidecar attached
(:func:`attach_card_read_sidecar`), persists it in ``<bulk>.card-reads.pkl``
(``write_back``): a warm tune answers it without building the card's trees.
``ident_provenance`` persists its attribution the same way, in its own sidecar.

An entry holds for the same code: the signal path's content hash, walked from
every module defining a read here (:data:`_READERS`), and
:data:`CARD_READS_SIDECAR_VERSION`. Only a card whose phase records are known is
persisted, so a process with no phase data never stores its empty answers.
"""

from __future__ import annotations

import functools
import weakref
from typing import TYPE_CHECKING, Any, cast

from mtg_utils._analysis.write_back import MISSING, WriteBackSidecar, content_key
from mtg_utils._card_ir.crosswalk.boosts import keyword_grant_deliveries
from mtg_utils._card_ir.crosswalk.core import iter_nested_token_effects
from mtg_utils._card_ir.crosswalk.reads import (
    KEYWORD_ACTION_TOKEN_SUBTYPES,
    keyword_action_events,
    unit_repeats,
)
from mtg_utils._card_ir.paid_costs import split_id
from mtg_utils._card_ir.trees import (
    has_phase_records,
    read_source,
    trees_for,
)

if TYPE_CHECKING:
    from collections.abc import Callable, Iterator
    from pathlib import Path

    from mtg_utils._card_ir.crosswalk import AbilityUnit, ConceptTree

#: Bumped for a change in what a persisted value means.
CARD_READS_SIDECAR_VERSION = 1

#: The modules that define reads persisted here: the key walks their imports too
#: (``write_back.content_key``), not only the signal path's that holds them today.
_READERS = (
    "mtg_utils._analysis.card_reads",
    "mtg_utils._analysis.roles",
    "mtg_utils._analysis.signals",
    "mtg_utils._analysis.lanes.card_advantage",
    "mtg_utils._analysis.links.deaths",
    "mtg_utils._analysis.links.mana",
    "mtg_utils._analysis.links.creature_body",
    "mtg_utils._analysis.links.wants",
)

#: ``<bulk>.card-reads.pkl``: one namespace per read.
CARD_READS = WriteBackSidecar(
    ".card-reads.pkl",
    lambda: content_key(f"card_reads_version:{CARD_READS_SIDECAR_VERSION}", *_READERS),
)


def attach_card_read_sidecar(bulk_path: Path | None) -> bool:
    """Serve the reads from ``<bulk_path>.card-reads.pkl`` and write back, at
    process exit, what this process computes. ``False`` (no bulk) leaves them
    in-process only."""
    return CARD_READS.attach(bulk_path)


#: How many askings a memo kept in memory holds before it starts over.
KEPT_MOST = 4096
# the key under which a memo of :func:`kept_in_hand` names the card it holds
_IN_HAND = "card in hand"


def card_mark(card: dict) -> tuple:
    """What a card record holds, as the key of a memo in memory: its oracle_id by
    itself (a way's is a new string each time), its fields' names, and each other
    value by the object. The memo's entry holds ``tuple(card.values())``, so no later
    object takes the number of one of them."""
    fields = dict(card)
    oid = fields.pop("oracle_id", None)
    return oid, tuple(fields), tuple(map(id, fields.values()))


def kept_in_hand[T](
    memo: dict, card: dict, asked: tuple, holds: object, read: Callable[[], T]
) -> T:
    """``read()``, kept while ``card``'s own card is in hand (the whole pool's answers
    are not to be held): under ``asked`` and every field of the card as passed
    (:func:`card_mark`: its way, its part, its hidden lines), while its trees are
    the same objects. ``holds``: what ``asked`` names by number. A card with no
    oracle_id is read every time.

    One card in hand is all its faces and ways: a face's id is ``<card>|front``, so
    a card that turns over is not let go of at each change of face."""
    oid = str(card.get("oracle_id") or "")
    if not oid:
        return read()
    own = split_id(oid)[0]
    in_hand = own.partition("|")[0]
    if memo.get(_IN_HAND) != in_hand or len(memo) >= KEPT_MOST:
        memo.clear()
        memo[_IN_HAND] = in_hand
    trees = trees_for(card)
    printed = trees if own == oid else trees_for({**card, "oracle_id": own})
    key = card_mark(card), *asked
    held = memo.get(key)
    if held is None or held[1] is not trees or held[2] is not printed:
        entry = tuple(card.values()), holds
        held = memo[key] = entry, trees, printed, read()
    return held[3]


def kept_on(memo: dict, held_by: object) -> dict:
    """The answers ``memo`` keeps on this OBJECT (a board: its tables are too long to
    be hashed), a dict that goes when the object does; the caller bounds it by
    :data:`KEPT_MOST`."""
    at = id(held_by)
    held = memo.get(at)
    if held is None or held[0]() is not held_by:
        gone = weakref.ref(held_by, lambda _ref: memo.pop(at, None))
        held = memo[at] = gone, {}
    return held[1]


#: The key of a card record read for one part of its text (:func:`part_of`).
PART = "_part_read"


def part_of(card: dict, option: object) -> dict:
    """``card`` read for one part of its text: every read that gives the card's links
    gives those of ``option`` alone (a link's own ``option``,
    ``links.choices.Option``), or with ``None`` those of no option (what happens
    whatever is chosen), so a number that takes the card reads that part by its own
    rules. A set of options (``None`` among them: no option) gives the links of any
    of them. The links are the whole card's, built once: none of their facts changes.
    A read that gives no tuple (a body's facts) gives the whole card's."""
    return {**card, PART: option}


def whole(card: dict) -> dict:
    """The card a part was read from (:func:`part_of`), or ``card`` itself."""
    return {k: v for k, v in card.items() if k != PART} if PART in card else card


def of_part[T](card: dict, items: tuple[T, ...]) -> tuple[T, ...]:
    """``items`` (a card's links) that ``card``'s part holds: all of them for a whole
    card."""
    if PART not in card:
        return items
    held = card[PART]
    held = held if isinstance(held, frozenset) else (held,)
    return tuple(i for i in items if getattr(i, "option", None) in held)


def card_read[F: Callable[[Any], object]](
    namespace: str, *, sidecar: WriteBackSidecar = CARD_READS
) -> Callable[[F], F]:
    """Memoize a per-card read of the card's trees by oracle_id, persisted in
    ``sidecar`` under ``namespace``. A value this process computed is kept with
    the trees it was read from, and read again if they are replaced (the testkit
    seeding real trees over the empty ones a phase-less process memoized); a
    served value holds without them. A card with no oracle_id is read live every
    time."""

    def wrap(read: F) -> F:
        memo = sidecar.memo(namespace)

        def held_whole(card: dict) -> object:
            oid = card.get("oracle_id") or ""
            if not oid:
                return read(card)
            held = cast("tuple[object, object] | None", memo.local.get(oid))
            if held is not None:
                source, value = held
                if source is None or source is read_source(oid):
                    return value
            else:
                served = memo.persisted(oid)
                if served is not MISSING:
                    memo.local[oid] = (None, served)
                    return served
            value = read(card)
            memo.local[oid] = (read_source(oid), value)
            if has_phase_records(oid):
                memo.record(oid, value)
            return value

        @functools.wraps(read)
        def cached(card: dict) -> object:
            if PART not in card:
                return held_whole(card)
            value = held_whole(whole(card))
            return of_part(card, value) if isinstance(value, tuple) else value

        return cast("F", cached)

    return wrap


@card_read("has_trees")
def has_trees(card: dict) -> bool:
    """Whether phase has concept trees for the card, read with its bulk faces as
    the signal path reads it: a card with none (a set newer than the phase pin) is
    one the readers degrade on (``roles.is_interaction``, ``swaps._does_the_job``)."""
    return bool(trees_for(card, bulk=card))


@card_read("grants_keyword_by_spell")
def grants_keyword_by_spell(card: dict) -> bool:
    """Whether an instant's or sorcery's own spell gives a chosen creature of
    yours a keyword (``crosswalk.keyword_grant_deliveries``): Gods Willing, Jump.
    Not Dirge of Dread, whose targeted grant is its cycling trigger's. The
    spell-only targeting page reads it (ADR-0065)."""
    return any(
        "spell" in keyword_grant_deliveries(tree) for tree in trees_for(card, bulk=card)
    )


@card_read("grants_keyword_by_ability")
def grants_keyword_by_ability(card: dict) -> bool:
    """Whether an activated or triggered ability gives a chosen creature of yours
    a keyword (``crosswalk.keyword_grant_deliveries``): a creature's grant
    ability, Dirge of Dread's cycling trigger. The ability-only targeting page
    reads it (ADR-0065)."""
    return any(
        "ability" in keyword_grant_deliveries(tree)
        for tree in trees_for(card, bulk=card)
    )


@card_read("makes_tokens_repeatedly")
def makes_tokens_repeatedly(card: dict) -> bool:
    """Whether one of the card's abilities makes a creature token and can go off
    again while the card stays on the battlefield (``crosswalk.unit_repeats``):
    Bitterblossom's upkeep Faerie, Loyal Apprentice's combat Thopter, Young
    Pyromancer's cast trigger, Kher Keep's Kobold, Dreadhorde Invasion's upkeep
    amass. Not a spell (Raise the Alarm), an enters trigger (Marionette
    Apprentice's fabricate), a death trigger (Chasm Skulker) or a sacrifice
    (Idol of Oblivion). The polymorph fodder page orders by it and admits a
    creature card by it (``signal_specs`` ``wants_fodder``)."""
    return any(
        next(repeating_creature_tokens(tree), None) is not None
        for tree in trees_for(card, bulk=card)
    )


def repeating_creature_tokens(
    tree: ConceptTree,
) -> Iterator[tuple[AbilityUnit, tuple[object, ...]]]:
    """Each ability of the card that makes a creature token and can go off again
    (:func:`makes_tokens_repeatedly`'s read), with the token effect nodes it holds:
    empty for a keyword action that makes the token (amass's Army), whose body
    the node doesn't state."""
    action_units = {
        id(e.unit)
        for e in keyword_action_events(tree)
        if e.yours and e.tag in KEYWORD_ACTION_TOKEN_SUBTYPES
    }
    for unit in tree.units:
        tokens = tuple(
            c.node
            for c in (
                *unit.effect_concepts("make_token"),
                *iter_nested_token_effects(unit.node),
            )
            if "Creature" in c.subject
        )
        if (tokens or id(unit) in action_units) and unit_repeats(unit, tree):
            yield unit, tokens


@card_read("plays_extra_lands")
def plays_extra_lands(card: dict) -> bool:
    """Whether the card lets you play additional lands turn after turn
    (``lanes.core_makers.additional_land_play_units`` on a unit that repeats,
    ``crosswalk.unit_repeats``): Exploration's, Azusa's and Oracle of Mul Daya's
    statics, not Explore's or Escape to the Wilds' one turn. The landfall lane
    folds the read into its umbrella key, so a need for extra land drops reads
    it here: a land-sacrificing commander's deck replays what it sacrifices
    (``commander_need``)."""
    from mtg_utils._analysis.lanes.core_makers import additional_land_play_units

    return any(
        unit_repeats(unit, tree)
        for tree in trees_for(card, bulk=card)
        for unit in additional_land_play_units(tree)
    )
