"""Layer-2 crosswalk — pure reader helpers over the typed mirror substrate.

Split out of the former monolithic ``crosswalk.py`` (package split, pure
mechanical move — see ``core.py``'s module docstring for the crosswalk's
design). This module holds the pure reader family: functions that read the
typed substrate (``isinstance`` / typed attribute access) and return scalars,
tuples, or ``Iterator``s over the substrate's OWN typed nodes — never
construct a :class:`~mtg_utils._card_ir.crosswalk.core.ConceptNode` /
:class:`~mtg_utils._card_ir.crosswalk.core.AbilityUnit` /
:class:`~mtg_utils._card_ir.crosswalk.core.ConceptTree`. ``core.py`` imports
from this module (one-directional); this module imports nothing from
``core.py`` at runtime — the return-type annotations that mention those
three classes are inert strings under ``from __future__ import annotations``
(PEP 563), guarded here under ``TYPE_CHECKING`` for static-analysis only.
"""

from __future__ import annotations

import re
from collections.abc import Callable, Iterable, Iterator, Mapping
from dataclasses import fields
from functools import cache, partial
from types import MappingProxyType
from typing import (
    TYPE_CHECKING,
    Any,
    Literal,
    NamedTuple,
    Protocol,
    TypedDict,
    cast,
    get_args,
)

from mtg_utils._card_ir.branches import (
    BRANCH_LISTS,
    natural_top_only,
    uncertain_list,
)
from mtg_utils._card_ir.card_subtypes import (
    ARTIFACT_TYPES,
    BATTLE_TYPES,
    ENCHANTMENT_TYPES,
    PLANESWALKER_TYPES,
    SPELL_TYPES,
)
from mtg_utils._card_ir.clause_grammar import (
    TargetingPayoff,
    TargetingShield,
    UnlessDiscard,
    repeats_the_process,
    targeting_payoffs,
    targeting_shield,
    unless_discard,
)
from mtg_utils._card_ir.creature_types import CREATURE_TYPES
from mtg_utils._card_ir.mirror.runtime import (
    MISSING,
    MirrorVariant,
    TypedMirrorNode,
    to_plain,
)

if TYPE_CHECKING:
    from mtg_utils._card_ir.crosswalk.core import AbilityUnit, ConceptNode, ConceptTree


#: "The object or player an earlier clause named" — a :class:`FieldCorrection`
#: value for a field phase stamped as the card itself or as you, and the
#: ``ConceptNode.subject`` mark the overlay corrections put on an effect whose
#: ``SelfRef`` target is such an object (phase's own ``Anaphoric`` quantity scope
#: is the same back-reference).
ANAPHORIC = "Anaphoric"
#: The ``ConceptNode.subject`` mark for an effect whose target also admits a
#: suspended card (CR 702.62b), the alternative phase dropped.
SUSPENDED_CARD = "suspended card"


# ── scalar/typed-node helpers ─────────────────────────────────────────────────


def present(v: object) -> bool:
    """A built optional field that is neither absent (MISSING) nor JSON-null."""
    return v is not MISSING and v is not None


#: The old name, kept (:func:`present`).
_present = present


def tag_of(node: object) -> str | None:
    """The discriminator tag of a typed tagged node (``None`` for struct/scalar)."""
    if isinstance(node, TypedMirrorNode):
        # ``_tag`` is the generated node's documented discriminator ClassVar (the
        # same field ``to_dict`` re-emits as ``"type"``) — the intended read.
        return type(node)._tag  # noqa: SLF001
    return None


def spells_cast_this_turn(node: object) -> bool:
    """Whether ``node`` is a count of spells cast this turn ("if you've cast two
    or more spells this turn"): phase's ``SpellsCast`` quantity with a ``scope``
    and no ``window`` (``SpellsCastThisTurn`` before v0.131.0). The werewolves'
    "last turn" count carries ``window: LastTurn``; a ``TurnJournal``'s
    ``SpellsCast`` journal has no scope."""
    return (
        tag_of(node) == "SpellsCast"
        and _present(getattr(node, "scope", None))
        and not _present(getattr(node, "window", None))
    )


def residue_is(node: object, name: str) -> bool:
    """Whether an ``Unimplemented`` residue is the one a read keys on by ``name``.

    Through v0.66.0 phase named a parked clause by its HEAD WORD ("turn", "flip",
    "look", "create", "reveal", "creatures" …) or by a structural category
    ("static_structure", "unbound_subject", "Unsupported unless clause"). v0.86.0
    keeps the categories but files every head-word residue under a generic one
    (``unrecognized_clause_head`` / ``unparsed_verb_arguments`` / ``unparsed_quantity``
    …), so a verb-keyed read matches the phase name OR the description's first word —
    the same word the old name was. ``~`` (the card's own name) is a head word too."""
    if tag_of(node) != "Unimplemented":
        return False
    if getattr(node, "name", None) == name:
        return True
    desc = str(getattr(node, "description", "") or "")
    head = desc.split(None, 1)[0].lower() if desc.strip() else ""
    return head == name


# Recipient-bearing sub-fields an effect/trigger uses to name a player. Read in
# order; the first present one decides scope.
_SCOPE_FIELDS = ("target", "player", "owner", "recipient", "valid_target")

# The player-reference tags naming the opponents, and every player, on a
# recipient or a wrapper's ``player_scope``. A ``player_scope`` may also read
# ``All`` (Garruk, Veiled Butcher's -2), which only :func:`effect_player_reach`
# accepts.
OPPONENT_ACTOR_TAGS: frozenset[str] = frozenset(
    {"Opponent", "Opponents", "EachOpponent"}
)
_EACH_ACTOR_TAGS: frozenset[str] = frozenset({"Each", "AllPlayers", "EachPlayer"})
#: The ``chooser`` phase writes on a choice (``Choose``, ``ChooseFromZone``)
#: that names an opponent ("target opponent chooses self or others" — Feed
#: the Machine; "an opponent chooses one of those piles").
OPPONENT_CHOOSERS: frozenset[str] = frozenset(
    {"Opponent", "AnOpponent", "TargetOpponent"}
)


def chooser_tag(node: object) -> str | None:
    """Who a choice's ``chooser`` names, as phase writes it (a plain name or a
    tagged node), ``None`` where it names no one: the controller chooses."""
    value = getattr(node, "chooser", None)
    return value if isinstance(value, str) else tag_of(value)


#: "That player": the player an earlier clause of the ability named ("Target
#: player discards a card. ~ deals damage to that player …" — Hellhole Rats).
#: A player slot (a sub-ability's ``target`` / ``player`` / ``owner`` /
#: ``optional_player``) carries ``DeclaredPlayer{group}``, the group pointing at
#: the clause's ``declares_chosen_group``; other slots keep ``ParentTarget``. A
#: player set that holds the one holds the other.
PLAYER_BACK_REFERENCES: frozenset[str] = frozenset({"ParentTarget", "DeclaredPlayer"})
#: A group's controller whose effect you direct: yours, or the target player's
#: (you choose the target, CR 601.2c — Early Harvest's "Target player untaps all
#: basic lands they control").
YOUR_CHOSEN_CONTROLLERS: frozenset[str] = frozenset({"You", "TargetPlayer"})
#: A player the card picks out on a player slot: a target player (``Player`` /
#: ``Target``) or a back-reference to one (:data:`PLAYER_BACK_REFERENCES`). Not
#: ``TargetPlayer``, the tag a filter's ``controller`` takes for "target player's
#: creatures" — a set reading filter controllers adds it itself.
TARGETED_PLAYER_TAGS: frozenset[str] = PLAYER_BACK_REFERENCES | {"Player", "Target"}


def _unwrap_role_target(sub: object) -> object:
    """A scope field's effective player node.

    Since phase v0.40.0 reified targeting intent, an effect's ``target`` may be
    an untagged role-wrapper struct instead of the player node itself — at
    v0.45.0 exactly ``{role: "Recipient", recipient: <player>}`` (54 corpus
    nodes; Mana Flare's "that player adds") and ``{role: "CountSource",
    count_source: …}`` (4 nodes, not a recipient). Descend into ``recipient``
    when present; any other wrapper passes through unchanged and stays
    tag-less, so the walkers skip it as before.
    """
    if tag_of(sub) is None:
        rec = getattr(sub, "recipient", MISSING)
        if _present(rec):
            return rec
    elif tag_of(sub) == "Shared":
        # v0.66.0: an ``EachSourceDealsDamage`` recipient shared by every
        # source in the batch wraps the player/filter node under ``data``.
        data = getattr(sub, "data", MISSING)
        if _present(data):
            return data
    return sub


def _scope_from_player_tag(t: object) -> str | None:
    """Map a player-reference tag to a Signal scope, or None if unknown — the
    node's discriminator (:func:`_scope_from_player_node`) or the bare player
    string some fields carry (``ZoneCardCount.scope``, a search restriction's
    ``cause`` / ``who``)."""
    if t in ("Controller", "SelfRef", "You"):
        return "you"
    if t in OPPONENT_ACTOR_TAGS:
        return "opponents"
    if t in _EACH_ACTOR_TAGS:
        return "each"
    # A chosen/targeted player (``ParentTarget`` / ``Player`` / ``Any``) is NOT a
    # self resource — "target player draws, then discards" is a targeted effect,
    # not a self-loot outlet; the live self-loot lane scopes it out. Map to "any"
    # so a maker lane gated to you/each does not over-fire on it.
    if t in TARGETED_PLAYER_TAGS or t == "Any":
        return "any"
    return None


def _scope_from_player_node(node: object) -> str | None:
    """Map a player-reference typed node to a Signal scope, or None if unknown.

    Reads the node's discriminator tag (``Controller`` / ``Opponent`` / …,
    :func:`_scope_from_player_tag`) and, for a ``Typed`` filter, its
    ``controller`` — never oracle text.
    """
    t = tag_of(node)
    if (scope := _scope_from_player_tag(t)) is not None:
        return scope
    if t == "Typed":
        ctrl = getattr(node, "controller", None)
        if ctrl == "You":
            return "you"
        if ctrl == "Opponent":
            return "opponents"
        return "each"
    return None


def _effect_scope(node: TypedMirrorNode) -> str:
    """Derive a concept-node scope from an effect's recipient sub-fields."""
    for fname in _SCOPE_FIELDS:
        sub = getattr(node, fname, MISSING)
        if _present(sub):
            sc = _scope_from_player_node(_unwrap_role_target(sub))
            if sc is not None:
                return sc
    return "you"


def explicit_recipient_scope(node: TypedMirrorNode) -> str | None:
    """The scope of an effect's EXPLICIT recipient field, or ``None`` if none present.

    Distinct from :func:`_effect_scope` (which defaults to "you" when phase carries
    no recipient): the self-loss-sustain lane must NOT read a default-"you" as a
    genuine self target (Gray Merchant's ``LoseLife`` has no ``target`` — the "each
    opponent loses" recipient lives on the trigger, not the node — so its scope is
    *unknown*, not self). ``None`` here means "no recipient on the node".
    """
    for fname in _SCOPE_FIELDS:
        sub = getattr(node, fname, MISSING)
        if _present(sub):
            return _scope_from_player_node(_unwrap_role_target(sub))
    return None


# Recipient tags naming a player OTHER than the ability's controller: the
# triggering object's controller (``ParentTargetController``; phase v0.86.0 also
# emits ``EventTargetController`` — "that creature's controller" resolved off the
# TRIGGERING EVENT's target, Bellowing Fiend), the triggering player
# (``TriggeringPlayer``), or a chosen/targeted player (``ParentTarget`` / ``Player``
# / ``Target`` / ``Any``). A loss aimed at one of these is a DIRECTED loss at
# another player (CR 119.3), never a self-loss.
_DIRECTED_PLAYER_TAGS: frozenset[str] = TARGETED_PLAYER_TAGS | {
    "ParentTargetController",
    "EventTargetController",
    "TriggeringPlayer",
    "Any",
}


def lifeloss_recipient_scope(node: TypedMirrorNode) -> str | None:
    """The DIRECTION of a life-loss effect (who loses) from its recipient node.

    Reads a ``LoseLife`` node's recipient/target player STRUCTURALLY (CR 119.3), so
    direction never rides phase's ``trigger_scope`` — which it MIS-scopes to ``you``
    for an ability triggered off an OPPONENT's object (Archfiend of the Dross
    "whenever a creature an opponent controls dies, its controller loses 2 life" —
    recipient ``ParentTargetController``; Ashenmoor Liege "that player loses 4 life"
    — recipient ``TriggeringPlayer``; phase bug [P5]). A controller/self recipient →
    ``you``; an each/all-player recipient → ``each``; an opponent recipient, or a
    RELATIVE/targeted one (the triggering object's controller / the triggering
    player / a targeted player) → ``opponents`` (a directed loss). ``None`` when the
    node carries NO recipient field — a bare self-loss (Agent Venom "you draw a card
    and lose 1 life", Dark Confidant's upkeep self-loss), so the caller falls back to
    the wrapper ``player_scope`` (Gray Merchant's "each opponent loses").
    """
    for fname in _SCOPE_FIELDS:
        sub = getattr(node, fname, MISSING)
        if not _present(sub) or tag_of(sub) is None:
            continue
        if tag_of(sub) in _DIRECTED_PLAYER_TAGS:
            return "opponents"
        sc = _scope_from_player_node(sub)
        if sc == "you":
            return "you"
        if sc == "each":
            return "each"
        return "opponents"
    return None


def lifeloss_recipient_is_degraded_typed(node: TypedMirrorNode) -> bool:
    """Whether :func:`lifeloss_recipient_scope`'s ``"each"`` read for ``node``
    rests on a COMPLETELY uninformative ``Typed`` recipient filter
    (``controller=None``, no ``properties``, no ``type_filters`` — ADR-0038
    W5b). A genuine each/all-player ``LoseLife`` never reaches phase's
    ``Typed`` branch at all (its recipient field is MISSING entirely, the
    each-scope living on the wrapping ability's ``player_scope`` instead —
    corpus-verified across 43 unconditional "each opponent loses" instances,
    all ``target=MISSING``); this exact empty shape is instead phase's
    degraded structuring of "each opponent loses N life" when the clause
    sits under a CONDITION or optional "you may have" wrapper (Baba Lysaga,
    Night Witch's "If there were three or more card types ..., each opponent
    loses 3 life"; Vohar, Vodalian Desecrator's "If you discarded ..., each
    opponent loses 1 life"; Faerie Tauntings' "you may have each opponent
    lose 1 life") — corpus-verified narrow (9 of 252 Typed-recipient
    instances, ALL under this exact ``(None, (), ())`` shape). The lane
    calling this should treat an ``"each"`` read backed by this shape as
    UNRESOLVED and fall through to its own text-based disambiguation rather
    than trust the shared :func:`_scope_from_player_node` Typed-filter
    default (which stays ``"each"`` for every OTHER caller — this function
    changes no existing caller's behavior, it only lets the lifeloss lane
    distrust its own already-narrow recipient read for this one shape)."""
    for fname in _SCOPE_FIELDS:
        sub = getattr(node, fname, MISSING)
        if not _present(sub) or tag_of(sub) is None:
            continue
        if tag_of(sub) != "Typed":
            return False
        return (
            getattr(sub, "controller", None) is None
            and not (getattr(sub, "properties", None) or None)
            and not (getattr(sub, "type_filters", None) or None)
        )
    return False


# The union of every "names a player other than the controller" tag family
# independently rediscovered by :func:`lifeloss_recipient_scope`
# (``_DIRECTED_PLAYER_TAGS``) and :func:`discard_recipient_scope`
# (``_DISCARD_OPP_TAGS``, defined further below), plus the explicit
# opponent/defending-player tags (CR 506.2 — the b11 tap_down precedent).
_DETRIMENT_DIRECTED_TAGS: frozenset[str] = (
    _DIRECTED_PLAYER_TAGS
    | OPPONENT_ACTOR_TAGS
    | frozenset({"DefendingPlayer", "TargetPlayer", "TargetOpponent"})
)


def detriment_directed_scope(node: TypedMirrorNode) -> str | None:
    """The DIRECTION of an unambiguously DETRIMENTAL effect from its recipient
    node — Dan's **detriment-directed-targeting** principle (2026-07-10):
    a "target player" / "target creature's controller" recipient on an
    unambiguously detrimental effect (skip-untap/tap-down, life loss,
    discard/reveal-strip, sacrifice — grows per consumer, never assume
    beyond what's measured) is OPPONENT-DIRECTED for deck-building SIGNAL
    purposes. CR 603.3d's targeting freedom (a spell/ability's controller
    may legally target themself) is acknowledged, never contradicted —
    this is a deck-building read of intent, not a rules claim about legal
    targets. "each player" stays a DIFFERENT, symmetric signal class
    (``"each"``), never folded into ``"opponents"``; a beneficial
    self-target COMBO shape (a card that WANTS its own detriment) is its
    own structural pattern elsewhere, never a reason to mute this mainline
    read.

    Generalizes the identical ad-hoc dispatch independently grown by
    :func:`lifeloss_recipient_scope` and :func:`discard_recipient_scope`
    into one reusable predicate for NEW consumers (tap_down's
    ``SkipNextStep``, hand_disruption's ``RevealHand``) — those two keep
    their own bespoke tag sets (a few extra structural-recipient tags each
    doesn't share), so this is additive, not a replacement.

    Returns ``"you"`` for a controller/self recipient, ``"each"`` for a
    symmetric all-player recipient, ``"opponents"`` for everything else
    present (an explicit opponent tag OR a targeted/relative recipient),
    ``None`` when the node carries NO recipient field at all (the caller
    falls back to the wrapper ``player_scope``). See
    ``deck-forge/CONTEXT.md``'s "Detriment-directed targeting" entry.
    """
    for fname in _SCOPE_FIELDS:
        sub = getattr(node, fname, MISSING)
        if not _present(sub) or tag_of(sub) is None:
            continue
        if tag_of(sub) in _DETRIMENT_DIRECTED_TAGS:
            return "opponents"
        sc = _scope_from_player_node(sub)
        if sc == "you":
            return "you"
        if sc == "each":
            return "each"
        return "opponents"
    return None


def trigger_constraint_tag(trig: TypedMirrorNode) -> str | None:
    """The discriminator tag of a trigger's ``constraint`` node, or ``None``.

    phase gates a trigger with a typed ``constraint``: the per-turn restrictions
    (``OnlyDuringYourTurn`` / ``OnlyDuringOpponentsTurn``) and the spell-velocity
    ``NthSpellThisTurn`` ("whenever you cast your second spell each turn" —
    Cori-Steel Cutter; the qualifier the OLD lossy projection dropped, forcing
    the live path onto a byte word-mirror). The batch-10 second-spell lane reads
    this tag + :func:`trigger_constraint_n` — a pure typed read (CR 603.2).
    """
    return tag_of(getattr(trig, "constraint", None))


def trigger_constraint_n(trig: TypedMirrorNode) -> int | None:
    """The ``n`` of a trigger's constraint (``NthSpellThisTurn`` → 2 for the
    second-spell form, 1 for "your first spell during each opponent's turn" —
    Alela, Cunning Conqueror, which the second-spell lane must NOT read as a
    velocity payoff). ``None`` when the constraint carries no ``n``.
    """
    n = getattr(getattr(trig, "constraint", None), "n", None)
    return n if isinstance(n, int) else None


def trigger_turn_constraint(trig: TypedMirrorNode) -> str | None:
    """The turn-restriction tag of a trigger's ``constraint`` (``OnlyDuringYourTurn``
    / ``OnlyDuringOpponentsTurn`` / ``None``).

    phase gates a per-turn trigger with a ``constraint`` node: an "each opponent's
    upkeep" trigger carries ``OnlyDuringOpponentsTurn`` (Sheoldred, Whispering One),
    a "your upkeep" trigger ``OnlyDuringYourTurn`` (Archfiend of the Dross), and an
    "each player's upkeep" trigger no constraint (Braids, Cabal Minion; Smokestack).
    The edict scope of a ``ScopedPlayer`` ("that player sacrifices") reads it to tell
    a symmetric each-player wrath from an opponent-only edict (CR 701.21a).
    """
    return trigger_constraint_tag(trig)


def trigger_phase(trig: TypedMirrorNode) -> str | None:
    """The step / phase a phase-trigger fires at the beginning of (``"Upkeep"`` /
    ``"Draw"`` / ``"BeginCombat"`` / ``"End"`` …), or ``None`` for any other
    trigger. phase carries it as a bare string on the trigger's ``phase`` field
    beside ``mode: "Phase"`` (the ``trigger_event == "phase"`` units)."""
    p = getattr(trig, "phase", MISSING)
    return p if isinstance(p, str) else None


def scoped_player_scope(unit: AbilityUnit | None) -> str | None:
    """Resolve a ``ScopedPlayer`` reference ("that player") to a lane scope via the
    owning trigger's turn constraint (CR 701.21a for the edict case).

    phase tags a triggered "that player sacrifices / draws / is dealt damage" with
    ``ScopedPlayer`` — the scoped player is whoever the trigger references, which
    the constraint disambiguates: ``OnlyDuringOpponentsTurn`` (Sheoldred — "each
    opponent's upkeep") → opponents; no constraint (Braids, Cabal Minion;
    Smokestack — "each player's upkeep, that player sacrifices") → each, a
    SYMMETRIC self-inclusive effect that hits YOU too; ``OnlyDuringYourTurn`` (a
    "your upkeep, you sacrifice" self-sac) → ``None``. A non-trigger ScopedPlayer
    keeps the opponent default. The player a creature of yours dealt combat damage
    to is an opponent (:func:`combat_damage_hits_opponent` — Demon of Loathing's
    "that player sacrifices a creature of their choice"), as is the one who took
    a choice only an opponent is offered (:func:`_an_opponent_may`).
    """
    if unit is None or getattr(unit, "origin", None) != "trigger":
        return "opponents"
    if combat_damage_hits_opponent(unit.node) or _an_opponent_may(unit.node):
        return "opponents"
    c = trigger_turn_constraint(unit.node)
    if c == "OnlyDuringOpponentsTurn":
        return "opponents"
    if c == "OnlyDuringYourTurn":
        return None
    return "each"


def _an_opponent_may(trigger: object) -> bool:
    """Whether a trigger offers its choice to an opponent ("Any opponent may
    have you put that card into your graveyard. If a player does, ~ deals
    damage to that player" — Sin Prodder): the player who took it is one."""
    return any(
        getattr(n, "optional_for", None) == "AnyOpponent"
        for n in iter_typed_nodes(trigger)
    )


def refers_to_scoped_player(node: object) -> bool:
    """Whether anything under ``node`` (a trigger unit's node: its condition,
    effect chain and operands) refers to the trigger's ``ScopedPlayer`` — "that
    player" / "that opponent" bound by an "each player's / each opponent's
    [step]" trigger. A deep walk, so an intervening-if on the scoped player
    (Lavaborn Muse: "if that player has two or fewer cards in hand") counts, as
    does a filter controlled by them (Braids: "that player sacrifices"). CR
    805.4d keys a Two-Headed Giant step trigger's per-player firing on exactly
    this reference.

    A reference under a wrapper that binds its own ``player_scope`` is that
    scope's player, not the step's: Wound Reflection's "at the beginning of each
    end step, each opponent loses life equal to the life they lost this turn"
    names each opponent of the effect (phase writes both as ``ScopedPlayer``),
    so the trigger fires once."""
    return _scoped_player_outside_scopes(node, root=node)


def _scoped_player_outside_scopes(node: object, *, root: object) -> bool:
    """The :func:`refers_to_scoped_player` walk: :func:`_names_scoped_player`
    anywhere under ``node``, pruning every subtree (below ``root``) whose
    wrapper carries a ``player_scope`` of its own."""
    seen: set[int] = set()
    stack: list[object] = [node]
    while stack:
        cur = stack.pop()
        if id(cur) in seen:
            continue
        seen.add(id(cur))
        if isinstance(cur, TypedMirrorNode):
            if cur is not root and _present(getattr(cur, "player_scope", MISSING)):
                continue
            if _names_scoped_player(cur):
                return True
            stack.extend(getattr(cur, f) for f in _field_names(type(cur)))
        elif isinstance(cur, MirrorVariant):
            stack.append(cur.inner)
        elif isinstance(cur, list):
            stack.extend(cur)
    return False


def _names_scoped_player(n: TypedMirrorNode) -> bool:
    """Whether one node is the ``ScopedPlayer`` or a filter they control."""
    return (
        tag_of(n) == "ScopedPlayer" or getattr(n, "controller", None) == "ScopedPlayer"
    )


def trigger_damage_kind(trig: TypedMirrorNode) -> str:
    """The ``damage_kind`` of a damage trigger (``"CombatOnly"`` / ``"Any"``),
    ``""`` when absent.

    phase stamps every trigger with a ``damage_kind`` (default ``"Any"``); it is
    meaningful only on a ``DamageDone``-mode trigger, where it discriminates the
    combat-connect payoff ("deals combat damage to an opponent" — Coastal Piracy,
    CR 510.1b) from the any-damage connect ("deals damage to an opponent" —
    Hypnotic Specter, CR 120.3). The caller gates on the mode first.
    """
    dk = getattr(trig, "damage_kind", MISSING)
    return dk if isinstance(dk, str) else ""


def mana_restrictions(node: TypedMirrorNode) -> tuple[str, ...]:
    """The spend-restriction strings of a ``Mana`` effect (CR 106.4 / 106.6).

    phase carries "Spend this mana only …" as ``Mana.restrictions`` —
    ``"XCostOnly"`` (Rosheen Meanderer's "only on costs that contain {X}", the
    xspell-enabler arm), ``"ActivateOnly"``, ``"ChosenCreatureType"``,
    ``"SpellOnly"``. Empty when unrestricted.
    """
    rs = getattr(node, "restrictions", MISSING)
    if _present(rs) and isinstance(rs, (list, tuple)):
        return tuple(r for r in rs if isinstance(r, str))
    return ()


def mana_restriction_kinds(node: TypedMirrorNode) -> tuple[str, ...]:
    """Every kind of spend restriction a ``Mana`` effect carries (CR 106.6),
    sorted: the strings :func:`mana_restrictions` reads and the keys of the
    typed ones :func:`mana_spell_type_restriction` opens (``SpellType`` —
    Delighted Halfling's legendary spells; ``SpellTypeOrAbilityActivation`` —
    The Mightstone and Weakstone). Empty when unrestricted."""
    rs = getattr(node, "restrictions", MISSING)
    typed = (
        {r.key for r in rs if isinstance(r, MirrorVariant)}
        if _present(rs) and isinstance(rs, (list, tuple))
        else set()
    )
    return tuple(sorted({*mana_restrictions(node), *typed}))


def mana_spell_type_restriction(node: TypedMirrorNode) -> str:
    """The spell type a ``Mana`` effect's mana is limited to (CR 106.6), or ``""``.

    phase carries the typed restrictions as variants beside the string ones
    :func:`mana_restrictions` reads: ``SpellTypeOrAbilityActivation`` with a
    ``spell_type`` ("Artifact": The Mightstone and Weakstone's "can't be spent to
    cast nonartifact spells"; "Colorless Eldrazi": Eldrazi Temple), and
    ``SpellType`` with a bare string ("Multicolored": Pillar of the Paruns).
    """
    rs = getattr(node, "restrictions", MISSING)
    if not (_present(rs) and isinstance(rs, (list, tuple))):
        return ""
    for r in rs:
        if not isinstance(r, MirrorVariant):
            continue
        if r.key == "SpellTypeOrAbilityActivation":
            spell_type = getattr(r.inner, "spell_type", None)
        elif r.key == "SpellType":
            spell_type = r.inner
        else:
            continue
        if isinstance(spell_type, str) and spell_type:
            return spell_type
    return ""


def mana_spell_types(node: TypedMirrorNode, *, any_of: bool = False) -> tuple[str, ...]:
    """The spell types a ``Mana`` effect's mana may be spent on (CR 106.6), one
    entry per alternative: ``("Artifact",)`` (Grand Architect), ``("Artifact",
    "Creature")`` for "artifact or creature spells" (Geosurge), ``()`` when
    unrestricted (:func:`mana_spell_type_restriction`'s string, split at its
    "or"). With ``any_of`` a spell type that is one choice of an ``Any`` list
    reads too ("Spend this mana only to cast an enchantment spell, unlock a
    door, or turn a permanent face up" — Creeping Peeper): the mana MAY go to
    that type, though it isn't limited to it."""
    spell_type = mana_spell_type_restriction(node)
    if spell_type:
        return tuple(t.strip() for t in spell_type.split(" or "))
    rs = getattr(node, "restrictions", MISSING)
    if not (any_of and _present(rs) and isinstance(rs, (list, tuple))):
        return ()
    for r in rs:
        if (
            isinstance(r, MirrorVariant)
            and r.key == "Any"
            and isinstance(r.inner, list)
        ):
            for alt in r.inner:
                if (
                    isinstance(alt, MirrorVariant)
                    and alt.key == "SpellType"
                    and isinstance(alt.inner, str)
                    and alt.inner
                ):
                    return (alt.inner,)
    return ()


#: An alternative of a spend restriction (:func:`mana_spend_alternatives`):
#: activating an ability ("Spend this mana only to activate abilities").
SPEND_ABILITY = "ability"
#: An alternative of a spend restriction: casting a spell, its spell type after
#: the prefix (``"spell:Creature"``), any spell with none (``"spell:"``:
#: "Spend this mana only to cast spells").
SPEND_SPELL = "spell:"


def _restriction_key(r: object) -> str:
    """A restriction's own key: a string restriction itself, a variant's key."""
    return r if isinstance(r, str) else str(getattr(r, "key", "") or tag_of(r) or "")


def _spend_alternatives(r: object) -> tuple[str, ...]:
    """One restriction's alternatives (:func:`mana_spend_alternatives`)."""
    if r == "SpellOnly":
        return (SPEND_SPELL,)
    if r == "ActivateOnly":
        return (SPEND_ABILITY,)
    if isinstance(r, MirrorVariant) and r.key == "Any" and isinstance(r.inner, list):
        return tuple(alt for one in r.inner for alt in _spend_alternatives(one))
    if isinstance(r, MirrorVariant) and r.key in (
        "SpellType",
        "SpellTypeOrAbilityActivation",
    ):
        spell_type = (
            r.inner if r.key == "SpellType" else getattr(r.inner, "spell_type", None)
        )
        if not (isinstance(spell_type, str) and spell_type):
            return (r.key,)
        spells = tuple(
            f"{SPEND_SPELL}{one.strip()}" for one in spell_type.split(" or ")
        )
        return spells if r.key == "SpellType" else (*spells, SPEND_ABILITY)
    return (_restriction_key(r),)


def mana_spend_alternatives(node: TypedMirrorNode) -> tuple[str, ...]:
    """What a ``Mana`` effect's restricted mana may be spent on (CR 106.6), one
    entry an alternative, any one sufficing: ``"spell:<type>"`` for each spell
    type a ``SpellType`` or ``SpellTypeOrAbilityActivation`` names (its string
    split at its "or", as :func:`mana_spell_types` splits it: ``"spell:Creature"``
    for Herd Heirloom), :data:`SPEND_SPELL` alone for any spell (``SpellOnly``),
    :data:`SPEND_ABILITY` for activating an ability (``ActivateOnly``; a
    ``SpellTypeOrAbilityActivation``'s ability arm: Gwenna, Eyes of Gaea's
    "creature spells or activate abilities of creature sources"), each choice of
    an ``Any`` list (Automated Artificer's "to activate an ability or cast an
    artifact spell"), and any other restriction as its own key
    (``ChosenCreatureType``, ``XCostOnly``, ``SpellWithManaValue`` …). Of more
    than one restriction together (each must hold) every one's key, none an
    alternative. Empty when unrestricted."""
    rs = getattr(node, "restrictions", MISSING)
    if not (_present(rs) and isinstance(rs, (list, tuple)) and rs):
        return ()
    if len(rs) > 1:
        return tuple(_restriction_key(r) for r in rs)
    return _spend_alternatives(rs[0])


def mana_spend_criteria(node: TypedMirrorNode) -> tuple[str, ...]:
    """The bare criteria of a ``Mana`` effect's ``SpellMatchingCostCriteria``
    restriction (CR 106.6): the spells its mana may be spent on, any one
    sufficing — ``"HasXInCost"`` for Troyan, Gutsy Explorer's "spells with mana
    value 5 or greater or spells with {X} in their mana costs" (the mana-value
    criterion is a struct, not a string, and is left out)."""
    rs = getattr(node, "restrictions", MISSING)
    if not (_present(rs) and isinstance(rs, (list, tuple))):
        return ()
    out: list[str] = []
    for r in rs:
        if not (isinstance(r, MirrorVariant) and r.key == "SpellMatchingCostCriteria"):
            continue
        # A bare list (Troyan) or a struct beside a ``spell_type`` (Helga,
        # Skittish Seer's "creature spells with …").
        crit = r.inner
        if isinstance(crit, MirrorVariant):
            crit = crit.inner
        elif isinstance(crit, TypedMirrorNode):
            crit = getattr(crit, "criteria", None)
        if isinstance(crit, (list, tuple)):
            out.extend(c for c in crit if isinstance(c, str))
    return tuple(out)


def cost_mana_value(cost: object) -> int | None:
    """Mana value (CR 202.3) of a phase ``Cost`` node: its ``generic`` plus one per
    shard, an ``X`` shard counting 0 (CR 202.3e). ``None`` for anything else."""
    if tag_of(cost) != "Cost":
        return None
    generic = getattr(cost, "generic", MISSING)
    shards = getattr(cost, "shards", MISSING)
    if not (isinstance(generic, int) and isinstance(shards, (list, tuple))):
        return None
    return generic + sum(1 for s in shards if s != "X")


def cost_mana_asked(cost: object) -> int:
    """The mana an ability's cost asks each use: every ``Mana`` leaf's generic
    plus one per shard (a Phyrexian or hybrid shard one each; an X one, unlike
    its mana value of 0 — CR 202.3e — since an X activation asks at least one
    mana each use). 0 when the cost holds no mana ({T} alone: Llanowar Elves;
    "{1}, {T}" is 1: Prophetic Prism)."""
    total = 0
    for leaf in iter_cost_leaves(cost):
        if tag_of(leaf) == "Mana":
            c = getattr(leaf, "cost", None)
            generic = getattr(c, "generic", 0)
            shards = getattr(c, "shards", None)
            total += (generic if isinstance(generic, int) else 0) + (
                len(shards) if isinstance(shards, (list, tuple)) else 0
            )
    return total


class AbilityCost(NamedTuple):
    """What an ability's cost asks each use (:func:`ability_cost`)."""

    #: The mana it asks (:func:`cost_mana_asked`).
    mana: int
    #: Whether it taps the object that has the ability ({T}).
    tap: bool
    #: Whether it sacrifices, exiles, discards or returns that object itself
    #: (Lotus Petal, Simian Spirit Guide, a channel card): one use.
    spends_itself: bool
    #: Whether it needs something else the board may not have: another
    #: permanent sacrificed, another card discarded or exiled, other creatures
    #: tapped, counters removed (Ashnod's Altar, Skirge Familiar).
    needs_other: bool
    #: Whether it puts on or removes loyalty counters (a loyalty ability, CR
    #: 606.4).
    loyalty: bool


def _names_the_source(leaf: object) -> bool:
    """Whether a cost leaf names the object that has the ability: a
    ``SelfRef`` target or filter, or a discard marked ``self_ref``. "Discard a
    card" (Skirge Familiar) names no card: another card from your hand."""
    if getattr(leaf, "self_ref", None) is True:
        return True
    return any(
        tag_of(getattr(leaf, field, None)) == "SelfRef"
        for field in ("target", "filter")
    )


def ability_cost(cost: object) -> AbilityCost:
    """What an ability's cost asks each use. CR 602.2b: an ability is activated
    by the process for casting a spell; CR 601.2f: "Costs may include paying
    mana, tapping permanents, sacrificing permanents, discarding cards, and so
    on." """
    tap = spends = other = loyalty = False
    for leaf in iter_cost_leaves(cost):
        tag = tag_of(leaf)
        if tag == "Tap":
            tap = True
        elif tag == "Loyalty":
            loyalty = True
        elif tag in ("Sacrifice", "Exile", "Discard", "ReturnToHand"):
            if _names_the_source(leaf):
                spends = True
            else:
                other = True
        elif tag in ("TapCreatures", "RemoveCounter"):
            other = True
    return AbilityCost(
        mana=cost_mana_asked(cost),
        tap=tap,
        spends_itself=spends,
        needs_other=other,
        loyalty=loyalty,
    )


def mana_value_paying_life(parts: Iterable[tuple[str, int | None]]) -> int | None:
    """The mana value of a cost made of mana and life payments, or ``None`` when a
    part is neither (an exile or sacrifice is a condition a deck can't always
    meet). ``parts`` are ``("mana", mana value)`` / ``("life", None)`` /
    ``("other", None)`` — Infestation's "Evoke—{1}{B}{B}, Pay 3 life" is 3."""
    total = 0
    for kind, mv in parts:
        if kind == "mana" and mv is not None:
            total += mv
        elif kind != "life":
            return None
    return total


def _composite_mana_value(cost: object) -> int | None:
    """:func:`mana_value_paying_life` over a ``Composite`` cost node."""
    parts = getattr(cost, "costs", MISSING)
    if tag_of(cost) != "Composite" or not isinstance(parts, (list, tuple)):
        return None
    return mana_value_paying_life(
        ("mana", cost_mana_value(getattr(part, "cost", MISSING)))
        if tag_of(part) == "Mana"
        else ("life" if tag_of(part) == "PayLife" else "other", None)
        for part in parts
    )


# The keywords that cast the card itself, from hand, for a different payment that
# takes effect now — the cost a deck plays the card for on curve. Evoke (CR 702.74a),
# dash (702.109a), blitz (702.152a), warp (702.185a) and impending (702.176a) are paid
# instead of the mana cost; prototype (702.160a) casts it with an alternative set of
# characteristics, mana cost included. Suspend and plot are not here: their payment
# exiles the card to cast it on a later turn.
CURVE_COST_KEYWORDS = frozenset(
    {"Warp", "Evoke", "Dash", "Blitz", "Prototype", "Impending"}
)


def keyword_cost(keyword: object) -> object | None:
    """The cost node a parameterized keyword carries, unwrapped, or ``None``.

    Phase's keyword payloads come in four shapes: the ``Cost`` itself (Warp, Dash,
    Foretell, Morph …); a ``Mana`` / ``NonMana`` wrapper whose ``data`` is a
    ``Cost`` or a non-mana cost such as a ``Composite`` (Evoke, Flashback,
    Escape, Buyback); a struct with a ``cost`` field beside its other parameters
    (Suspend's ``count``, Prototype's power and toughness, Impending's
    ``counters``); or Emerge's ``mana_cost`` beside its ``sacrifice_filter``."""
    if not isinstance(keyword, MirrorVariant):
        return None
    inner = keyword.inner
    tag = tag_of(inner)
    if tag == "Cost":
        return inner
    if tag in ("Mana", "NonMana"):
        data = getattr(inner, "data", MISSING)
        return data if _present(data) else None
    for field in ("cost", "mana_cost"):
        sub = getattr(inner, field, MISSING)
        if _present(sub):
            return sub
    return None


def keyword_curve_cost(keyword: object) -> int | None:
    """The mana value of a :data:`CURVE_COST_KEYWORDS` keyword's cost, or ``None``.

    Read off :func:`keyword_cost`: a ``Cost`` (Warp, Dash, Blitz, Prototype,
    Impending, a mana Evoke), or a mana-and-life ``Composite`` (Infestation's
    evoke). Fury's "Exile a red card from your hand" has no mana cost to plan on."""
    if not isinstance(keyword, MirrorVariant) or keyword.key not in CURVE_COST_KEYWORDS:
        return None
    cost = keyword_cost(keyword)
    if tag_of(cost) == "Composite":
        return _composite_mana_value(cost)
    return cost_mana_value(cost)


class ObjectFacts(NamedTuple):
    """What a card IS, for asking whether a filter can describe it: its own core
    types, subtypes and supertypes (phase's capitalized words), its colors
    (``W``/``U``/``B``/``R``/``G``), and whether it is every creature type
    (:func:`is_every_creature_type` — changeling, CR 702.73a), which no printed
    ``subtypes`` set spells out. Built from a card's trees by
    ``_card_ir.trees.object_facts``. Ask it through :meth:`has_type` /
    :meth:`has_supertype` / :meth:`has_subtype` (any case), never the raw sets:
    only :meth:`has_subtype` knows what changeling adds."""

    types: frozenset[str]
    subtypes: frozenset[str]
    supertypes: frozenset[str]
    colors: frozenset[str]
    every_creature_type: bool = False
    #: Its mana value (CR 202.3), ``None`` when unknown; and whether its mana cost
    #: has {X} (CR 107.3).
    mana_value: int | None = None
    x_cost: bool = False
    #: Its printed keywords, folded (:func:`normalised_keyword_name`) — for what a
    #: filter asks of a spell's casting ("a kicked spell" needs kicker).
    keywords: frozenset[str] = frozenset()
    #: The core types and subtypes its own static adds only while it isn't on the
    #: battlefield (:func:`off_battlefield_types` — Grist, the Hunger Tide), which
    #: :meth:`off_battlefield` folds in.
    off_battlefield_types: frozenset[str] = frozenset()
    off_battlefield_subtypes: frozenset[str] = frozenset()

    def off_battlefield(self) -> ObjectFacts:
        """The object as a card or a spell — anywhere but the battlefield, where
        the types :func:`off_battlefield_types` reads are its own too. Grist's
        ruling: "Anywhere but on the battlefield, Grist is a Legendary
        Planeswalker Creature — Grist Insect" (a creature spell Essence Scatter
        counters, a creature card Chord of Calling finds)."""
        if not (self.off_battlefield_types or self.off_battlefield_subtypes):
            return self
        return self._replace(
            types=self.types | self.off_battlefield_types,
            subtypes=self.subtypes | self.off_battlefield_subtypes,
            off_battlefield_types=frozenset(),
            off_battlefield_subtypes=frozenset(),
        )

    def has_type(self, word: str) -> bool:
        return _fold(word) in {_fold(t) for t in self.types}

    def has_supertype(self, word: str) -> bool:
        return _fold(word) in {_fold(t) for t in self.supertypes}

    def has_subtype(self, word: str) -> bool:
        """Whether the object has subtype ``word``: printed, or — for an object
        that is every creature type — any of CR 205.3m's creature types. A
        changeling is no Equipment, Aura or Forest."""
        w = _fold(word)
        if w in {_fold(t) for t in self.subtypes}:
            return True
        return self.every_creature_type and w in CREATURE_TYPES


def _fold(word: str) -> str:
    return word.lower().replace("\u2019", "'")


def _is_off_battlefield_condition(cond: object) -> bool:
    """A static's ``Not(SourceInZone Battlefield)`` condition — "as long as ~
    isn't on the battlefield"."""
    if tag_of(cond) != "Not":
        return False
    inner = getattr(cond, "condition", None)
    return tag_of(inner) == "SourceInZone" and getattr(inner, "zone", None) == (
        "Battlefield"
    )


def off_battlefield_types(tree: ConceptTree) -> tuple[frozenset[str], frozenset[str]]:
    """``(core types, subtypes)`` the card's own static adds to it while it isn't
    on the battlefield: Grist, the Hunger Tide's "As long as Grist isn't on the
    battlefield, it's a 1/1 Insect creature in addition to its other types" —
    ``Creature`` and ``Insect``. An ability that states which zones it functions
    in functions only there (CR 113.6b), so on the battlefield Grist is "just a
    planeswalker" (its ruling) and these types aren't its own."""
    types: set[str] = set()
    subtypes: set[str] = set()
    for unit in tree.iter_units("static"):
        for sdef, mod in iter_mod_sites(unit.node):
            if tag_of(getattr(sdef, "affected", None)) != "SelfRef":
                continue
            if not _is_off_battlefield_condition(getattr(sdef, "condition", None)):
                continue
            tag = tag_of(mod)
            if tag == "AddType" and isinstance(
                core := getattr(mod, "core_type", None), str
            ):
                types.add(core)
            elif tag == "AddSubtype" and isinstance(
                sub := getattr(mod, "subtype", None), str
            ):
                subtypes.add(sub)
    return frozenset(types), frozenset(subtypes)


#: Where :func:`object_facts_of` reads a card: ``"battlefield"`` (printed types
#: only — a permanent), ``"elsewhere"`` (a card or a spell, with the types it has
#: only off the battlefield folded in — :meth:`ObjectFacts.off_battlefield`), or
#: ``"any"`` (both kept apart, so :func:`filter_admits` picks per filter).
FactsZone = Literal["any", "battlefield", "elsewhere"]


def object_facts_of(
    trees: Iterable[ConceptTree],
    *,
    zone: FactsZone = "any",
    colors: frozenset[str] = frozenset(),
    mana_value: int | None = None,
    x_cost: bool = False,
) -> ObjectFacts:
    """The :class:`ObjectFacts` a card's trees (every face) say: its types,
    subtypes and supertypes, whether it is every creature type
    (:func:`is_every_creature_type`), its keywords, and — unless ``zone`` is
    ``"battlefield"`` — the types it has only off the battlefield
    (:func:`off_battlefield_types`), folded in for ``"elsewhere"``. Colors, mana
    value and {X} come from the record (``_card_ir.trees.object_facts``) when the
    caller has one."""
    trees = tuple(trees)
    elsewhere = (
        [] if zone == "battlefield" else [off_battlefield_types(t) for t in trees]
    )
    facts = ObjectFacts(
        types=frozenset(t for tree in trees for t in tree.card_types),
        subtypes=frozenset(t for tree in trees for t in tree.card_subtypes),
        supertypes=frozenset(t for tree in trees for t in tree.card_supertypes),
        colors=colors,
        every_creature_type=any(is_every_creature_type(tree) for tree in trees),
        mana_value=mana_value,
        x_cost=x_cost,
        keywords=frozenset(
            normalised_keyword_name(k) for tree in trees for k in tree.card_keywords
        ),
        off_battlefield_types=frozenset(t for types, _ in elsewhere for t in types),
        off_battlefield_subtypes=frozenset(t for _, subs in elsewhere for t in subs),
    )
    return facts.off_battlefield() if zone == "elsewhere" else facts


def _describes_off_battlefield(filt: object) -> bool:
    """Whether a filter describes an object off the battlefield: a spell (an
    ``And`` holding ``StackSpell`` — Double Major's "target creature spell you
    control") or a card in a zone its ``InZone`` property names. Reading the
    filter's zone as the card's is this read's own decision, so a card whose type
    holds only off the battlefield (Grist's ruling: "Anywhere but on the
    battlefield, Grist is a Legendary Planeswalker Creature"; CR 113.6b) is
    judged as it is there."""
    tag = tag_of(filt)
    if tag == "And" and any(
        tag_of(f) == "StackSpell" for f in getattr(filt, "filters", ()) or ()
    ):
        return True
    zones = filter_inzone_zones(filt) if tag == "Typed" else ()
    return bool(zones) and "Battlefield" not in zones


class LoggedObject(NamedTuple):
    """What a game log shows of an object beside its card facts, for asking
    :func:`filter_admits` whether a filter matches THIS object (not whether it
    can describe the card): whether it is the filter's own card's object
    (``SelfRef``; "another"), whether it is a token, and the sides of its
    controller and owner relative to the filter's card's controller
    (``"you"`` / ``"opponents"``)."""

    is_source: bool
    token: bool
    controller_side: str
    owner_side: str


#: Phase's color words (``HasColor``) → the letters :class:`ObjectFacts` holds.
_COLOR_LETTERS = {
    "White": "W",
    "Blue": "U",
    "Black": "B",
    "Red": "R",
    "Green": "G",
}

#: The letters a card record's ``colors`` holds → phase's color words
#: (``links.deaths``' colour narrowings read against the card itself).
COLOR_WORDS: dict[str, str] = {letter: word for word, letter in _COLOR_LETTERS.items()}

#: A filter's player word (a ``controller`` or ``Owned``) → the side it names.
_PLAYER_SIDES = {"You": "you", "Opponent": "opponents"}


def _logged_property(
    prop: object, facts: ObjectFacts, logged: LoggedObject
) -> bool | None:
    """One filter property against a logged object (:func:`filter_admits`
    with ``logged``): ``None`` for one the log can't show (power, "attacking",
    "with a counter", a keyword) or a bound this read can't fix."""
    ptag = tag_of(prop)
    if ptag in ("Another", "Other"):
        return not logged.is_source
    if ptag == "Token":
        return logged.token
    if ptag == "NonToken":
        return not logged.token
    if ptag in ("HasSupertype", "NotSupertype"):
        has = facts.has_supertype(str(getattr(prop, "value", "")))
        return has if ptag == "HasSupertype" else not has
    if ptag == "HasColor":
        letter = _COLOR_LETTERS.get(str(getattr(prop, "color", "")))
        return None if letter is None else letter in facts.colors
    if ptag == "ColorCount":
        op, count = getattr(prop, "comparator", None), getattr(prop, "count", None)
        if op not in _COMPARE or not isinstance(count, int):
            return None
        return _COMPARE[op](len(facts.colors), count)
    if ptag == "Cmc":
        bound = _fixed_cmc(prop)
        if facts.mana_value is None or facts.x_cost or bound is None:
            return None
        if bound[0] not in _COMPARE:
            return None
        return _COMPARE[bound[0]](facts.mana_value, bound[1])
    if ptag == "Owned":
        side = _PLAYER_SIDES.get(str(getattr(prop, "controller", "")))
        return None if side is None else side == logged.owner_side
    return None


def filter_admits(
    filt: object, facts: ObjectFacts, logged: LoggedObject | None = None
) -> bool | None:
    """Whether a phase object filter can describe the card ``facts`` describes.

    Reads the type words (``Permanent`` and ``Card`` admit any type), the negated
    ones ("noncreature"), subtypes, the
    supertype / token / colorless properties, and recurses ``Or`` (any) / ``And``
    (all). ``SelfRef`` (the filter's own card) is ``False``. ``None`` when the filter
    is a reference this read can't resolve (``ParentTarget``, ``AttachedTo``, …) —
    the caller resolves those against their own context. A filter describing a
    spell or a card in another zone (:func:`_describes_off_battlefield`) sees the
    card as it is there (:meth:`ObjectFacts.off_battlefield`).

    Given ``logged`` (:class:`LoggedObject`), it asks instead whether the
    filter matches one object a game log shows, strictly: ``SelfRef`` is the
    filter's own card's object, the filter's controller and the ``Owned`` /
    token / "another" / color / mana value properties are read off the object,
    and ``None`` answers anything else (a property the log can't show, a
    player this read can't place) unless another part of the filter already
    rules the object out (``False``)."""
    tag = tag_of(filt)
    if tag == "SelfRef":
        return logged.is_source if logged is not None else False
    if tag == "StackSpell":
        return True  # "a spell" — the And beside it carries the constraint
    if (
        facts.off_battlefield_types or facts.off_battlefield_subtypes
    ) and _describes_off_battlefield(filt):
        facts = facts.off_battlefield()
    if tag in ("Or", "And"):
        answers = [
            filter_admits(f, facts, logged) for f in getattr(filt, "filters", ()) or ()
        ]
        if not answers:
            return None
        if logged is not None:
            if tag == "Or" and True in answers:
                return True
            if tag == "And" and False in answers:
                return False
        if None in answers:
            return None
        return any(answers) if tag == "Or" else all(answers)
    if tag != "Typed":
        return None
    cores = set(filter_core_types(filt))
    if cores and not (
        {"Permanent", "Card"} & cores or any(facts.has_type(c) for c in cores)
    ):
        return False
    for word in filter_non_types(filt):  # "noncreature permanent" (Astral Dragon)
        if facts.has_type(word) or facts.has_supertype(word) or facts.has_subtype(word):
            return False
    subtypes = set(filter_subtypes(filt))
    if subtypes and not any(facts.has_subtype(s) for s in subtypes):
        return False
    if logged is not None:
        answers: list[bool | None] = []
        if getattr(filt, "controller", None) is not None:
            side = _PLAYER_SIDES.get(str(filter_controller(filt)))
            answers.append(None if side is None else side == logged.controller_side)
        answers += [
            _logged_property(prop, facts, logged)
            for prop in getattr(filt, "properties", ()) or ()
        ]
        if False in answers:
            return False
        return None if None in answers else True
    for prop in getattr(filt, "properties", ()) or ():
        ptag = tag_of(prop)
        value = getattr(prop, "value", MISSING)
        if ptag == "Token":
            return False  # a card is never a token
        if ptag == "HasSupertype" and not facts.has_supertype(str(value)):
            return False
        if ptag == "NotSupertype" and facts.has_supertype(str(value)):
            return False
        if ptag == "WasKicked" and not facts.keywords & {"kicker", "multikicker"}:
            return False  # "a kicked spell" (Verazol): only one with kicker, 702.33a
        if ptag == "HasXInManaCost" and not facts.x_cost:
            return False  # "a spell with {X} in its mana cost" (Owlin Spiralmancer)
        if ptag == "Cmc" and not _mana_value_admits(prop, facts.mana_value):
            return False  # "a spell with mana value 5 or greater" (Gandalf)
        if (
            ptag == "ColorCount"
            and getattr(prop, "comparator", MISSING) == "EQ"
            and getattr(prop, "count", MISSING) == 0
            and facts.colors
        ):
            return False  # "colorless" (CR 105.2c)
    return True


def filter_takes_in_card(filt: object, tree: ConceptTree) -> bool:
    """Whether a group or target filter takes in the card itself: "All Slivers" on
    a Sliver, "target creature you control" on a creature (CR 115.5: only a spell
    or ability is an illegal target for itself) — never "other Slivers", "another
    target creature" or an opponent's. The read a grant the card falls under goes
    through (Hibernation Sliver's ruling: a Sliver is affected by its own
    ability); an ``Or`` takes it in when an arm does ("Henry Wu and other Human
    creatures you control")."""
    tag = tag_of(filt)
    if tag == "SelfRef":
        return True
    if tag == "Or":
        return any(
            filter_takes_in_card(f, tree) for f in getattr(filt, "filters", ()) or ()
        )
    if filter_controller(filt) == "Opponent":
        return False
    if {"Another", "Other"} & set(filter_predicates(filt)):
        return False
    return filter_admits(filt, object_facts_of((tree,))) is True


_COMPARE: dict[str, Callable[[int, int], bool]] = {
    "EQ": lambda a, b: a == b,
    "NE": lambda a, b: a != b,
    "GE": lambda a, b: a >= b,
    "GT": lambda a, b: a > b,
    "LE": lambda a, b: a <= b,
    "LT": lambda a, b: a < b,
}


def _mana_value_admits(prop: object, mana_value: int | None) -> bool:
    """A ``Cmc`` filter property (:func:`_fixed_cmc`) against a known mana value;
    a bound the read can't fix (X, a chosen number) admits."""
    bound = _fixed_cmc(prop)
    if mana_value is None or bound is None or bound[0] not in _COMPARE:
        return True
    return _COMPARE[bound[0]](mana_value, bound[1])


def copied_ability_kind(node: object) -> str | None:
    """Which abilities a ``CopySpell`` of a ``StackAbility`` copies (CR 707.10):
    ``"Triggered"`` (Strionic Resonator: "Copy target triggered ability you
    control"), ``"Activated"``, or ``"Any"`` when the target names no kind
    (Lithoform Engine: "Copy target activated or triggered ability"). ``None`` for
    anything else — a spell copier (Twincast) copies no ability."""
    if tag_of(node) != "CopySpell":
        return None
    target = getattr(node, "target", MISSING)
    if tag_of(target) != "StackAbility":
        return None
    kind = getattr(target, "kind", MISSING)
    return kind if isinstance(kind, str) else "Any"


#: The trigger events of an ability being activated (CR 602.2): a copy of
#: "that ability" in such a trigger copies the activated ability (Rings of
#: Brighthearth, Illusionist's Bracers; Rowan's Talent's loyalty ability).
ACTIVATION_TRIGGER_EVENTS = frozenset({"abilityactivated", "loyaltyabilityactivated"})


def unit_copied_ability_kind(unit: AbilityUnit, node: object) -> str | None:
    """:func:`copied_ability_kind`, and ``"Activated"`` for a ``CopySpell`` in a
    trigger on an ability being activated (:data:`ACTIVATION_TRIGGER_EVENTS`),
    whose "copy that ability" names the ability that triggered it — Rings of
    Brighthearth's "Whenever you activate an ability, if it isn't a mana
    ability, … copy that ability" (CR 707.10: a copy of an ability is an
    ability, never a spell). ``None`` for a spell copy (Twincast)."""
    kind = copied_ability_kind(node)
    if kind is not None:
        return kind
    if tag_of(node) == "CopySpell" and unit.trigger_event in ACTIVATION_TRIGGER_EVENTS:
        return "Activated"
    return None


def double_triggers_cause(node: object) -> tuple[str, tuple[str, ...]] | None:
    """The cause a ``DoubleTriggers`` static scopes its doubling to, or ``None``.

    ``("Any", ())`` doubles every trigger of the affected permanents (Roaming
    Throne, Echoes of Eternity); ``("EntersBattlefield", core types)`` only those an
    entering object of those types causes (Panharmonicon: Artifact, Creature;
    Ancient Greenwarden: Land); ``("CreatureDying", ())`` (Teysa Karlov) and
    ``("CreatureAttacking", ())`` (Isshin) the dying / attacking ones."""
    if static_mode_tag(node) != "DoubleTriggers":
        return None
    cause = static_mode_field(node, "cause")
    if isinstance(cause, str):
        return cause, ()
    if isinstance(cause, MirrorVariant):
        inner = cause.inner
        types = inner.inner if isinstance(inner, MirrorVariant) else inner
        if not isinstance(types, (list, tuple)):
            types = ()
        return cause.key, tuple(t for t in types if isinstance(t, str))
    return None


def produced_kind(node: TypedMirrorNode) -> str:
    """The tag of a ``Mana`` effect's ``produced`` spec, or ``""`` when absent.

    ``Colorless`` / ``AnyOneColor`` / ``ChosenColor`` / ``OpponentLandColors``, and
    the deck-colored kinds: ``AnyInCommandersColorIdentity`` (Arcane Signet),
    ``AnyOneColorAmongPermanents`` (Mox Amber), ``ChoiceAmongExiledColors``
    (Chrome Mox).
    """
    p = getattr(node, "produced", MISSING)
    if not _present(p):
        return ""
    return tag_of(p) or ""


# phase v0.66.0 pin bump: the per-source batch damage effect. "Each <X> you
# control deals damage equal to its power to target creature" (Moonlight
# Hunt, Bartz and Boko, Kamahl's Will; Sarkhan the Mad's "… to target
# player") is an ``EachSourceDealsDamage{sources: <filter>, amount:
# Ref(Power, scope: BatchSource), recipient: Shared{data: <target>}}`` since
# v0.53.0 (#7322) — a ``DealDamage{amount: Ref(Power, Anaphoric)}`` through
# v0.45.0 (7 fixed-amount nodes then, 17 nodes / 14 commander-legal cards
# now). The recipient sits under a ``Shared`` wrapper (one target shared by
# every source; ``EachController`` / ``OtherBatchSource`` for the
# each-creature-hits-its-controller / another-batch-member forms).
DAMAGE_EFFECT_TAGS: frozenset[str] = frozenset(
    {"DealDamage", "DamageAll", "DamageEachPlayer", "EachSourceDealsDamage"}
)


def damage_recipient(node: object) -> object:
    """The recipient node of a damage effect — ``target`` for the
    ``DealDamage`` / ``DamageAll`` shapes, the ``Shared``-unwrapped
    ``recipient`` of an ``EachSourceDealsDamage`` — or ``None``."""
    if tag_of(node) == "EachSourceDealsDamage":
        rec = getattr(node, "recipient", MISSING)
        if not _present(rec):
            return None
        if tag_of(rec) == "Shared":
            data = getattr(rec, "data", MISSING)
            return data if _present(data) else None
        return rec
    tgt = getattr(node, "target", MISSING)
    return tgt if _present(tgt) else None


#: Which side of CR 120.1 a damage read asks about: a ``"player"`` (CR 120.3a —
#: loses life) or a ``"permanent"`` (a battle, creature or planeswalker — CR
#: 120.3c/e/h — the removal half).
DamageRecipient = Literal["player", "permanent"]

# The permanents damage can be dealt to (CR 120.1: "battles, creatures,
# planeswalkers, and players"), plus phase's generic ``Permanent`` word — the one
# board-type set every damage-reach read (and the removal walks) shares.
DAMAGE_PERMANENT_TYPES: frozenset[str] = frozenset(
    {"Battle", "Creature", "Planeswalker", "Permanent"}
)


def _effect_reaches(
    node: TypedMirrorNode, root: object | None, recipient: DamageRecipient
) -> bool:
    """Whether a damage EFFECT can reach RECIPIENT (CR 120.1), read structurally —
    the one dispatch :func:`effect_reaches_player` and
    :func:`effect_reaches_permanent` share.

    * ``DamageEachPlayer`` hits players only.
    * ``DamageAll`` hits players when it carries a ``player_filter`` (Pestilence
      pings creatures AND each player; Pyroclasm-as-``DamageAll`` has none);
      otherwise, and for the permanent side always, its ``target`` decides via
      :func:`_damage_target_reaches` (ADR-0038 W6 endgame: a multi-target "any
      number of target creatures and/or players" burn spell — Firestorm, Meteor
      Blast, Comet Storm — and a "deals N damage to each of your opponents"
      ability with no fixed permanent-type restriction — Aurelia, the Law Above,
      Chandra planeswalkers — both serialize their recipient into ``target``
      rather than ``player_filter``; Pyroclasm's own
      ``target=Typed(type_filters=['Creature'])`` reaches only permanents).
      Full-corpus scan at W6: 253 commander-legal ``DamageAll`` nodes with no
      ``player_filter``, 238 creature-typed sweeps, 15 player-reaching.
    * ``DealDamage`` defers to :func:`_damage_target_reaches` on its ``target``
      (no reach when absent). ``root`` — the enclosing ability unit's node, when
      the caller has it — resolves a bare ``ParentTarget`` recipient (see that
      function's docstring); omitting it is conservative (never reaches).
    * ``EachSourceDealsDamage``: ``EachController`` (each source hits its own
      controller) is a player, ``OtherBatchSource`` (another creature in the
      batch) a permanent; any other recipient defers to the target read.
    """
    player = recipient == "player"
    t = tag_of(node)
    if t == "DamageEachPlayer":
        return player
    if t in ("DamageAll", "DealDamage"):
        if (
            player
            and t == "DamageAll"
            and _present(getattr(node, "player_filter", MISSING))
        ):
            return True
        tgt = getattr(node, "target", MISSING)
        return _present(tgt) and _damage_target_reaches(tgt, root, recipient)
    if t == "EachSourceDealsDamage":
        rec = damage_recipient(node)
        if rec is None:
            return False
        if tag_of(rec) == "EachController":
            return player
        if tag_of(rec) == "OtherBatchSource":
            return not player
        return _damage_target_reaches(rec, root, recipient)
    return False


def effect_reaches_player(node: TypedMirrorNode, root: object | None = None) -> bool:
    """Whether a damage EFFECT reaches a PLAYER (CR 120.1) — the direct-damage /
    burn gate: a creature-only bite ("4 damage to target creature" — Flame Slash;
    "2 to each creature" — Pyroclasm) is removal, not burn. See
    :func:`_effect_reaches`."""
    return _effect_reaches(node, root, "player")


def effect_reaches_permanent(node: TypedMirrorNode, root: object | None = None) -> bool:
    """Whether a damage EFFECT can reach a PERMANENT — a battle, creature or
    planeswalker (CR 120.1) — the removal half of a damage effect: "any target"
    (CR 115.4 — Lightning Bolt), a creature / planeswalker bite, a sweep, as
    against damage that only ever reaches a player ("each opponent" —
    Guttersnipe; "that player" — Mogis; "that creature's controller" —
    Repercussion), which makes that player lose life (CR 120.3a) and removes
    nothing. See :func:`_effect_reaches`."""
    return _effect_reaches(node, root, "permanent")


def damage_target_names_a_player(tgt: object) -> bool:
    """Whether a damage TARGET filter names a player and no permanent: phase's
    bare ``Typed`` with no type word, no property and a controller ("deals 1
    damage to target opponent" — Lotleth Giant; "deals 5 damage to target
    opponent unless that player sacrifices a creature" — Demanding Dragon),
    the controller-scoped player of :func:`_damage_target_reaches`'s ``Typed``
    arm, which reaches a player and no permanent (CR 120.1). A bare ``Typed``
    with no controller ("any other target" — Arc Trail) reaches both, and a
    filter with a type word names a permanent."""
    return (
        tag_of(tgt) == "Typed"
        and not _filter_type_words(tgt)
        and not list_field(tgt, "properties")
        and not _damage_target_reaches(tgt, None, "permanent")
    )


def _damage_target_reaches(
    tgt: object, root: object | None, recipient: DamageRecipient
) -> bool:
    """Whether a damage TARGET node names a recipient that can be RECIPIENT
    (CR 120.1 / 115.4), recursing through an ``Or`` alternation — the one target
    read :func:`effect_reaches_player` and :func:`effect_reaches_permanent` share.

    * ``Typed`` with a NON-EMPTY ``type_filters`` is a creature/permanent/
      battle-typed bite ("target creature" — Flame Slash; "target attacking
      creature" — Femeref Archers): it reaches a permanent, and a player only
      when the words include "Player" explicitly. An EMPTY ``type_filters``
      carries NO card-type restriction at all — phase uses this bare shape both
      for a controller-scoped player ("target opponent" — controller='Opponent';
      Lava Axe's sibling Aragorn, the Uniter) and for a fully unrestricted
      recipient ("any other target" — Self-Destruct, Screaming Nemesis;
      controller=None). Both reach a player; only the unrestricted one reaches a
      permanent.
    * ``Any`` / ``Target`` (bare "any target") reach both.
    * ``SourceChosenPlayer`` / ``TriggeringPlayer`` chosen/triggering player
      forms (CR 120.1), ``ScopedPlayer`` ("that player" — a per-player-loop
      back-reference, Ancient Runes "each player's upkeep ... deals damage to
      that player"), ``ParentTargetController`` ("that creature's/permanent's/
      land's controller" — a controller is always a player, CR 102.1; Ankh of
      Mishra, Backfire), and ``DefendingPlayer`` ("defending player" — the
      attacked player, CR 506.2; Falkenrath Perforator) are bare zero-field
      player-designator marker tags: a player, never a permanent. A bare
      ``Controller`` (the SOURCE's OWN controller — "deals 2 damage to you",
      Voltaic Visionary) stays the incidental SELF-damage exclusion
      (``_scope_from_player_node`` maps it "you", excluded below) — distinct
      from ``ParentTargetController``, which names a DIFFERENT (targeted/
      tracked) object's controller.
    * ``ParentTarget`` (bare — no ``Controller`` suffix) is POSITION-relative
      (the ADR-0038 boundary lesson): it binds to whatever EARLIER clause in the
      SAME ability produced the target, so the tag is ambiguous read alone. A
      modal "instead" amendment clause that re-quotes an earlier "target
      creature" (Fiery Impulse "deals 2 damage to target creature. ... it deals
      3 damage instead", Thermal Blast, Unholy Heat — pure creature removal)
      carries the SAME ``ParentTarget`` tag as a genuine player back-reference
      (Aggressive Sabotage's "Target player discards two cards. If this spell
      was kicked, it deals 3 damage to that player."; Curse of Shaken Faith's
      "Enchant player" + "... deals 2 damage to them"), and as Comet Storm's
      "Choose any target … deals X damage to each of them". When ``root`` (the
      enclosing ability unit) is supplied, resolve it by asking whether that
      SAME ability establishes an explicit (non-``ParentTarget``) RECIPIENT
      target anywhere else (:func:`_unit_has_target`) — the producer a genuine
      back-reference binds to. With no ``root``, conservative: never reaches
      (matches every corpus member that DOESN'T need it — the creature-removal
      modal tail above).
    * ``Or`` recurses into each alternative filter ("target player or
      planeswalker" — Lava Axe's post-2020 template, CR 115.4): the whole
      target reaches iff ANY alternative does.
    """
    player = recipient == "player"
    tt = tag_of(tgt)
    if tt == "Typed":
        words = _filter_type_words(tgt)
        if words:
            # creature/permanent typed → removal; "Player" → a player
            return ("Player" in words) if player else any(map(_damageable_word, words))
        # no type restriction: a player either way; a permanent only unrestricted
        return player or getattr(tgt, "controller", None) is None
    if tt in ("Any", "Target"):
        return True
    if tt == "AttackedPlayerOrPlaneswalker":
        # "the player or planeswalker it's attacking" (Hellrider, Myr
        # Battlesphere): whichever the creature attacks (CR 508.1b), the
        # recipient its combat damage has anyway. It reaches a player; as the
        # removal half (``effect_reaches_permanent``) it reaches no permanent:
        # the card picks none, it hits what the attack already does.
        return player
    if tt in _CHOSEN_PLAYER_TARGETS or tt in (
        "ScopedPlayer",
        "ParentTargetController",
        "EventTargetController",
        "DefendingPlayer",
    ):
        return player
    if tt == "Or":
        return any(
            _damage_target_reaches(f, root, recipient)
            for f in (getattr(tgt, "filters", None) or ())
        )
    if tt in PLAYER_BACK_REFERENCES:
        # Deliberately excluded from the generic ``_scope_from_player_node``
        # fallback: that helper maps bare ``ParentTarget`` to scope "any"
        # for OTHER lanes' purposes (a chosen/targeted-object read), which
        # would silently readmit the position-relative over-fire documented
        # in the docstring. Resolved via sibling context when available; conservative
        # (no reach) otherwise.
        return root is not None and _unit_has_target(root, recipient)
    if not player:
        return False
    sc = _scope_from_player_node(tgt)  # a direct player node
    return sc in ("opponents", "each", "any")


#: The subtypes of the permanent types damage can be dealt to (CR 120.1; CR
#: 205.3m creature, 205.3j planeswalker and 205.3q battle types), lowercased.
_DAMAGEABLE_SUBTYPES: frozenset[str] = (
    CREATURE_TYPES | PLANESWALKER_TYPES | BATTLE_TYPES
)


def _damageable_word(word: str) -> bool:
    """Whether a filter type word names a permanent damage can be dealt to (CR
    120.1: "battles, creatures, planeswalkers, and players") — one of those
    types, phase's generic ``Permanent``, or one of their subtypes ("target
    Goblin"). A land, artifact or enchantment word alone names none: Monsoon's
    "tap all untapped Islands that player controls" chain, whose "deals X damage
    to the player" phase binds back to the Islands, deals no damage to a land."""
    return word in DAMAGE_PERMANENT_TYPES or word.lower() in _DAMAGEABLE_SUBTYPES


# Player-reference target tags that name a specific chosen / triggering player —
# a valid direct-damage recipient (CR 120.1) though not a fixed-scope node.
_CHOSEN_PLAYER_TARGETS: frozenset[str] = frozenset(
    {"SourceChosenPlayer", "TriggeringPlayer"}
)


def _unit_has_target(root: object, recipient: DamageRecipient) -> bool:
    """Whether ability ``root`` establishes an explicit (non-``ParentTarget``)
    RECIPIENT-reaching TARGET anywhere in its own structure — the producer a bare
    ``ParentTarget`` damage recipient can legitimately bind back to within the
    SAME ability (a player: Aggressive Sabotage's "Target player discards two
    cards. If this spell was kicked, it deals 3 damage to that player."; Blood
    Oath's "Target opponent reveals their hand. ... deals 3 damage to that player
    ..."; a permanent: Comet Storm's "Choose any target"). Scans every
    ``_SCOPE_FIELDS`` slot on every typed node reachable under ``root``
    (:func:`_iter_typed_nodes`) — cost/target/static fields alike, since the
    producer can be a non-damage effect (Discard, RevealHand) or the ability's
    own enchant/attach target.

    ADR-0039 W7 (the player side only): also recognizes a bare ``optional_for``
    STRING marker ("AnyOpponent" / "AnyPlayer") a sibling node carries — phase's
    "may have you <effect>" optional-choice shape (Sin Prodder's "Any opponent
    may have you put that card into your graveyard. If a player does, ~ deals
    damage to that player...") names the CHOOSING player only as this raw
    string, never a typed player node, so it never populates any
    ``_SCOPE_FIELDS`` slot. Corpus-verified: 26 commander-legal nodes carry
    ``optional_for`` (18 ``AnyPlayer`` / 8 ``AnyOpponent``), and Sin Prodder is
    the ONLY one whose ``direct_damage`` membership actually turns on this read
    — every other hit is already served via its own explicit typed target. A
    bare string always names a player (never a creature/permanent).
    """
    for n in _iter_typed_nodes(root):
        for fname in _SCOPE_FIELDS:
            sub = getattr(n, fname, MISSING)
            if (
                _present(sub)
                and tag_of(sub) not in PLAYER_BACK_REFERENCES
                and _damage_target_reaches(sub, None, recipient)
            ):
                return True
        if recipient == "player":
            opt = getattr(n, "optional_for", MISSING)
            if _present(opt) and opt in _OPTIONAL_FOR_PLAYER_VALUES:
                return True
    return False


# The two observed string values of a bare ``optional_for`` marker (a raw
# str field, never a typed player node) — both always name a player.
_OPTIONAL_FOR_PLAYER_VALUES = frozenset({"AnyOpponent", "AnyPlayer"})


def has_nested_damage_reaching(
    node: object,
    recipient: DamageRecipient,
    *,
    tags: frozenset[str] = DAMAGE_EFFECT_TAGS,
) -> bool:
    """Whether a damage node (one of TAGS) that can reach RECIPIENT (CR 120.1)
    is reachable ANYWHERE under ``node`` — a damage effect buried inside a
    granted activated/static ability's ``GrantAbility``/``GrantStaticAbility``
    ``.definition`` (Barbed Field's "Enchanted land has '{T}: ... deals 1
    damage to any target.'", Acidic Sliver's lord-granted "All Slivers have
    '{2}, Sacrifice ...: ... deals 2 damage to any target.'"), a
    ``CreateToken`` token-ability definition (Dance with Devils's "When this
    token dies, it deals 1 damage to any target") or a coin-flip / modal
    branch (Goblin Bangchuckers) — none of which the flat per-unit
    ``effect_concepts`` walk ever surfaces as its own top-level concept. The
    :func:`has_nested_fight` sibling. ``node`` doubles as the ``root``
    :func:`_effect_reaches` resolves a bare ``ParentTarget`` recipient against
    (the SAME ability owns both the grant and its nested damage).
    """
    return any(
        tag_of(n) in tags and _effect_reaches(n, node, recipient)
        for n in _iter_typed_nodes(node)
    )


def has_nested_damage_reaching_player(node: object) -> bool:
    """:func:`has_nested_damage_reaching` a PLAYER — the ``direct_damage``
    lane's structural fallback."""
    return has_nested_damage_reaching(node, "player")


def _type_filter_words(entries: object) -> list[str]:
    """Flatten one ``type_filters`` list to plain positive type words.

    Handles each entry kind: a bare ``str`` (``"Creature"``); a ``{Subtype: X}``
    wrapper (surfaced as ``X``); a ``{AnyOf: [...]}`` disjunction (recursed, so an
    "Assassin, Mercenary, … you control dies" — Rakish Crew — surfaces its inner
    creature subtypes, parallel to the ``Or`` recursion below); and a ``{Non: X}``
    NEGATION (CR 207.2c type words / 400.7), whose inner word is DROPPED — never
    flattened to the positive it negates (the reanimator-on-Astelli-Reclaimer,
    landfall-on-Brainstealer-Dragon / Builder's-Talent over-fires all stemmed from
    flattening ``{Non: Land}`` / ``{Non: Creature}`` to the positive type word).
    """
    out: list[str] = []
    if not isinstance(entries, (list, tuple)):
        return out
    for tf in entries:
        if isinstance(tf, str):
            out.append(tf)
        elif isinstance(tf, MirrorVariant):
            if tf.key == "Non":
                continue  # negation — drop the inner word
            if tf.key == "AnyOf" and isinstance(tf.inner, list):
                out.extend(_type_filter_words(tf.inner))  # disjunction — recurse
                continue
            inner = tf.inner
            out.append(inner if isinstance(inner, str) else tf.key)
    return out


def _filter_type_words(filt: object) -> tuple[str, ...]:
    """Flatten a typed filter's ``type_filters`` (str / ``{Subtype: X}`` / ``{AnyOf:
    [...]}`` / ``{Non: X}``) words.

    Recurses through ``Or`` / ``And`` filter nodes so a dual ``Creature``+``Land``
    or a ``{Subtype: Goblin}`` is surfaced as plain strings — the type-membership
    granularity reads these, not oracle text. Per-entry handling (Subtype / AnyOf /
    Non) lives in :func:`_type_filter_words`.
    """
    out: list[str] = []
    t = tag_of(filt)
    if t == "Typed":
        out.extend(_type_filter_words(getattr(filt, "type_filters", ())))
    elif t in ("Or", "And"):
        for sub in getattr(filt, "filters", ()) or ():
            out.extend(_filter_type_words(sub))
    return tuple(out)


def _effect_subject(node: TypedMirrorNode) -> tuple[str, ...]:
    """The type/subtype words an effect names (its filter or token types).

    A ``Token`` effect carries the token's ``types`` directly; other effects carry
    a ``subject`` / ``filter`` / ``target`` typed filter. Empty when none.
    """
    types = getattr(node, "types", MISSING)
    if _present(types) and isinstance(types, list):
        return tuple(t for t in types if isinstance(t, str))
    for fname in ("subject", "filter", "target", "affected"):
        sub = getattr(node, fname, MISSING)
        if _present(sub):
            words = _filter_type_words(sub)
            if words:
                return words
    return ()


def _node_raw(node: TypedMirrorNode) -> str:
    """A grounding clause for a node — its ``description`` if present, else ``""``.

    Not identity-bearing (the diff keys on key/scope/subject); kept so a lane can
    surface a human-readable quote.
    """
    desc = getattr(node, "description", MISSING)
    return desc if isinstance(desc, str) else ""


# ── trigger-event derivation (provenance: phase ``mode`` + zone/recipient) ─────


#: The derived trigger events that fire as a permanent enters (CR 603.6a: "When
#: [this object] enters, ..." / "Whenever a [type] enters, ..."): a plain enters
#: event, and the compound ``entersorattacks`` ("Whenever this creature enters or
#: attacks" -- its enters event is an ETB per 603.6a).
ENTERS_EVENTS: frozenset[str] = frozenset({"enters", "entersorattacks"})


def _watches_a_permanent(trig: TypedMirrorNode) -> bool:
    """Whether a graveyard-arrival trigger with no origin watches an object that
    can only arrive from the battlefield, so its event is a death (CR 700.4).

    Phase writes ``origin: Battlefield`` for "dies" / "from the battlefield" and
    leaves ``origin`` unset both for "from anywhere" and for a watched object it
    needs no zone for. The watched filter tells the two apart: a card has an owner
    but no controller unless it is a permanent or spell (CR 108.4), and a permanent
    is on the battlefield (CR 110.1). So a filter naming only an owner (``Owned``
    — "a land card is put into your graveyard from anywhere", The Gitrog Monster;
    "creature cards … from anywhere", Sefris) or no player at all ("another card",
    Planar Void) watches a card from anywhere; one naming a controller ("a
    permanent you control", Aetherworks Marvel) or the object its Aura is attached
    to ("enchanted artifact", Tezzeret's Touch; the bare ``AttachedTo``, Genju of
    the Cedars) watches a permanent. The card itself (``SelfRef``) is a permanent
    only when the trigger works from the battlefield; Emrakul's "is put into a
    graveyard from anywhere" works from the graveyard. ("A permanent is put into
    an opponent's graveyard" — Patron of the Nezumi — is owner-scoped like
    Moonshadow's "permanent cards"; phase writes its battlefield origin.)
    """
    vc = getattr(trig, "valid_card", MISSING)
    if not _present(vc):
        return True
    tag = tag_of(vc)
    if tag == "SelfRef":
        zones = getattr(trig, "trigger_zones", None) or ()
        return tuple(zones) == ("Battlefield",)
    if tag == "AttachedTo":
        return True
    if tag in ("Or", "And"):
        arms = list(getattr(vc, "filters", ()) or ())
        return bool(arms) and all(_filter_names_permanent(arm) for arm in arms)
    return _filter_names_permanent(vc)


def _filter_names_permanent(filt: object) -> bool:
    if tag_of(filt) == "SelfRef":
        return True
    if filter_owned_controller(filt) is not None:
        return False
    if filter_controller(filt) is not None:
        return True
    return bool(set(filter_predicates(filt)) & ATTACHED_OBJECT_PREDICATES)


def trigger_def_event(trig: TypedMirrorNode) -> str:
    """Derive a normalized trigger event from a phase trigger DEFINITION's typed
    shape — the spelling ``AbilityUnit.trigger_event`` carries for a unit's own
    trigger, read here for any definition (a granted or a delayed one too).

    Reads ``mode`` (a string discriminator) plus ``destination`` / ``origin`` for
    the overloaded ``ChangesZone`` mode — never oracle text.
    """
    mode = getattr(trig, "mode", None)
    mode = mode if isinstance(mode, str) else tag_of(mode) or "other"
    # ``ChangesZoneAll`` is the mass form of the same watcher ("whenever one
    # or more … are put into …" — The Gitrog Monster's land watcher);
    # the zone derivation is identical (CR 603.6c).
    if mode in ("ChangesZone", "ChangesZoneAll"):
        dest = getattr(trig, "destination", None)
        origin = getattr(trig, "origin", None)
        if dest == "Battlefield":
            return "enters"
        if dest == "Graveyard" and (
            origin == "Battlefield" or (origin is None and _watches_a_permanent(trig))
        ):
            return "dies"
        # Into a graveyard "from anywhere" is never a leaves-the-battlefield
        # ability (CR 603.6c), so never a death.
        return "changes_zone"
    return {
        "Drawn": "drawn",
        "Discarded": "discarded",
        # CR 702.29a: cycling IS "[Cost], Discard this card: Draw a card" —
        # a cycle is a discard, so the combined mode joins the discard event
        # (Archfiend of Ifnir); ``DiscardedAll`` is the mass watcher.
        "CycledOrDiscarded": "discarded",
        "DiscardedAll": "discarded",
        "LeavesBattlefield": "leaves",  # CR 603.6c — broader than dies
        "Explored": "explored",  # CR 701.44 — the explore PAYOFF watcher
        "RolledDie": "rolled_die",  # CR 706 — the roll PAYOFF watcher
        "RolledDieOnce": "rolled_die",
        "Attacks": "attacks",
        "YouAttack": "attacks",
        "SpellCast": "cast_spell",
        "DamageDone": "deals_damage",
        # CR 510.1b batched form — "whenever one or more [creatures you
        # control] deal (combat) damage to …" (Anowon, the Ruin Thief). Same
        # valid_target / valid_source / damage_kind shape as ``DamageDone``;
        # the live path fires the same combat-connect lanes on it (b10
        # follow-up d).
        "DamageDoneOnceByController": "deals_damage",
        "DamageReceived": "damage_received",  # the "is dealt damage" reflector
        "CounterAdded": "counter_added",
        "LifeGained": "life_gained",
        "LifeLost": "life_lost",  # lifeloss_matters (CR 119.3)
        "Taps": "taps",
        "Sacrificed": "sacrificed",
        "Exploited": "exploited",  # CR 702.110 — exploit IS a sacrifice payoff
        "BecomesTarget": "becomes_target",
        "BecomesBlocked": "becomes_blocked",
        "Blocks": "blocks",
    }.get(mode, mode.lower())


#: The trigger events (:func:`trigger_def_event`'s spelling) that happen in the
#: combat phase (CR 506.1): an attack (CR 508.3a: as the creature is declared an
#: attacker), an attacker left unblocked, a block, being blocked, either, an exert as
#: it attacks.
COMBAT_PHASE_EVENTS: frozenset[str] = frozenset(
    {
        "attacks",
        "attackerunblocked",
        "attacksorblocks",
        "blocks",
        "becomes_blocked",
        "blocksorbecomesblocked",
        "exerted",
    }
)


def trigger_fires_in_combat(trig: object) -> bool:
    """Whether a trigger DEFINITION fires in the combat phase (CR 506.1): an event of
    :data:`COMBAT_PHASE_EVENTS`, or combat damage dealt or received (a damage mode
    whose ``damage_kind`` is ``CombatOnly``, :func:`trigger_damage_kind`). What it
    does resolves in that step, so mana it adds empties there (CR 106.4) unless
    something keeps it."""
    if not isinstance(trig, TypedMirrorNode):
        return False
    event = trigger_def_event(trig)
    if event in COMBAT_PHASE_EVENTS:
        return True
    return (
        event in ("deals_damage", "damage_received")
        and trigger_damage_kind(trig) == "CombatOnly"
    )


def trigger_zone_changes(trig: object) -> tuple[tuple[str | None, str | None], ...]:
    """The ``(origin, destination)`` of each zone change a ``ChangesZone`` trigger
    watches. Phase v0.104.0 folds "whenever a creature dies or a creature card is
    put into a graveyard from a library" (Dreadhound) into one trigger whose
    ``zone_change_clauses`` each carry an origin predicate: ``Equals`` names the
    zone; ``NotEquals`` / ``OneOf`` ("from anywhere other than the battlefield")
    read as an unrestricted ``None``, phase's own shape for "from anywhere". A
    single-move trigger is its own ``origin`` / ``destination``."""
    clauses = getattr(trig, "zone_change_clauses", MISSING)
    if not (_present(clauses) and isinstance(clauses, list) and clauses):
        return ((getattr(trig, "origin", None), getattr(trig, "destination", None)),)
    out: list[tuple[str | None, str | None]] = []
    for clause in clauses:
        pred = getattr(clause, "origin", None)
        origin = getattr(pred, "data", None) if tag_of(pred) == "Equals" else None
        dest = getattr(clause, "destination", None)
        out.append(
            (
                origin if isinstance(origin, str) else None,
                dest if isinstance(dest, str) else None,
            )
        )
    return tuple(out)


def trigger_scope(trig: TypedMirrorNode) -> str:
    """The scope a trigger watches (you/opponents/each) from its recipient field.

    For a player-event trigger (Drawn / Discarded / …) phase carries the watched
    player on ``valid_target``; ``you`` is the default when unmarked.
    """
    vt = getattr(trig, "valid_target", MISSING)
    if _present(vt):
        sc = _scope_from_player_node(vt)
        if sc is not None:
            return sc
    return "you"


def _names_itself(filt: object, *, among_others: bool) -> bool:
    tag = tag_of(filt)
    if among_others and tag in ("Or", "And"):
        return any(
            _names_itself(f, among_others=True)
            for f in getattr(filt, "filters", ()) or ()
        )
    return tag == "SelfRef"


def trigger_watched(trig: object) -> object:
    """The object a trigger watches: its ``valid_card``, or a damage trigger's
    ``valid_source`` ("Whenever this artifact deals combat damage to a
    player"); ``None`` where it names neither."""
    watched = getattr(trig, "valid_card", None)
    return getattr(trig, "valid_source", None) if watched is None else watched


def watches_itself(trig: object, *, among_others: bool = False) -> bool:
    """Whether a trigger or replacement watches the card itself: its
    ``valid_card`` is ``SelfRef`` ("When ~ dies"), or — ``among_others`` — a
    ``SelfRef`` branch of an ``Or`` / ``And`` beside other objects (Forgeborn
    Phoenix's "Whenever ~ or equipped creature dies"). Without ``among_others``
    a shared watcher (Blood Artist's "~ or another creature") doesn't count."""
    return _names_itself(getattr(trig, "valid_card", None), among_others=among_others)


#: The fields of a trigger definition that say which event it watches
#: (:func:`trigger_def_event`, :func:`trigger_zone_changes`,
#: :func:`watches_itself`) or what it does, never whether it goes on the stack:
#: a "may" (``optional``) or an "unless" (``unless_pay``) is decided as the
#: ability resolves (CR 603.5).
_TRIGGER_UNGATED_FIELDS = frozenset(
    {
        "mode",
        "valid_card",
        "origin",
        "destination",
        "zone_change_clauses",
        "trigger_zones",
        "description",
        "execute",
        "batched",
        "damage_kind",
        "phase",
        "optional",
        "unless_pay",
    }
)
#: The values a trigger field holds when it sets nothing.
_TRIGGER_FIELD_UNSET = (None, False, "Any", [], ())


def trigger_gates(trig: object) -> tuple[str, ...]:
    """What can keep a trigger from triggering each time its event happens, by
    field name: an intervening "if" (``condition``, CR 603.4), a ``constraint``
    ("This ability triggers only once each turn"), and any other field phase
    sets beyond the event it watches (an attack's target, a counter's kind, …:
    every field but :data:`_TRIGGER_UNGATED_FIELDS`); then ``"effect
    condition"`` for a condition at the head of its effect and ``"residue"``
    for a clause phase parked (``Unimplemented``) anywhere in it, either of
    which may be a trigger condition phase didn't type. ``()`` for a trigger
    that triggers every time its event happens."""
    if not isinstance(trig, TypedMirrorNode):
        return ()
    out = [
        name
        for name in _field_names(type(trig))
        if name not in _TRIGGER_UNGATED_FIELDS
        and not name.startswith("_")
        and _present(value := getattr(trig, name))
        and value not in _TRIGGER_FIELD_UNSET
    ]
    if _present(getattr(getattr(trig, "execute", None), "condition", None)):
        out.append("effect condition")
    if any(tag_of(n) == "Unimplemented" for n in _typed_nodes(trig)):
        out.append("residue")
    return tuple(out)


def trigger_subject(trig: TypedMirrorNode) -> tuple[str, ...]:
    """Type-words of the OBJECT a trigger watches (its ``valid_card`` filter).

    Parallel to :func:`trigger_scope` (which reads the watched *player*): the
    death/landfall/token-ETB lanes need the watched OBJECT's types — "a creature
    dies", "a land you control enters", "a token you control enters". A bare
    ``SelfRef`` (When THIS dies) yields ``()`` so the self-death payoff stays out of
    the aristocrats lane. Recurses ``Or`` / ``And`` (Blood Artist's "this or another
    creature") so the real creature filter surfaces past the SelfRef arm.
    """
    vc = getattr(trig, "valid_card", MISSING)
    return _filter_type_words(vc) if _present(vc) else ()


def trigger_subject_scope(trig: TypedMirrorNode) -> str:
    """The watched OBJECT's controller scope (you/opponents/any) for a trigger.

    Reads ``valid_card``'s ``controller`` (a creature-you-control death vs an
    opponent's creature vs the symmetric any). An ``Or``/``And`` (Blood Artist —
    SelfRef OR another creature) or an unscoped filter is "any". Mirrors the old
    projection's ``trig.scope`` for the death lane (You→you, Opponent→opponents,
    null/mixed→any).
    """
    vc = getattr(trig, "valid_card", MISSING)
    if _present(vc):
        t = tag_of(vc)
        if t == "Typed":
            ctrl = getattr(vc, "controller", None)
            if ctrl == "You":
                return "you"
            if ctrl == "Opponent":
                return "opponents"
    return "any"


def filter_predicates(filt: object) -> tuple[str, ...]:
    """The PREDICATE tags of a typed filter (``Token`` / ``Counters`` / ``Tapped`` /
    ``Attacking`` / ``Another`` / ``NonToken`` …), read off its ``properties`` list.

    Distinct from :func:`_filter_type_words` (which flattens ``type_filters`` —
    Creature / Land): the token / go-wide lanes gate on the *property* a filter
    carries, not its card type ("Creature tokens you control", "creatures with a
    +1/+1 counter"). Recurses ``Or`` / ``And`` like the type-word read. Generic and
    reusable (the Tapped / Attacking / Counters predicates land here for later
    batches).
    """
    out: list[str] = []
    t = tag_of(filt)
    if t == "Typed":
        for prop in getattr(filt, "properties", ()) or ():
            pt = tag_of(prop)
            if pt == "AttachedTo":
                # ``AttachedTo{to}`` names what the object is attached to
                # (Champion of the Flame's
                # "each Aura and Equipment attached to it"): the predicate keeps
                # its per-object name — ``AttachedTo`` + the ``to`` tag (new
                # objects: ``Host``, ``DeclaredTarget``).
                pt = "AttachedTo" + (tag_of(getattr(prop, "to", None)) or "")
            if pt is not None:
                out.append(pt)
    elif t in ("Or", "And"):
        for sub in getattr(filt, "filters", ()) or ():
            out.extend(filter_predicates(sub))
    return tuple(out)


def filter_keywords(filt: object) -> tuple[str, ...]:
    """The ability-keyword names a typed filter REQUIRES via ``WithKeyword``
    properties ("creatures you control with flying" → ``("Flying",)``; the
    keyword-tribe payoff population, CR 109.3 / 702). Recurses ``Or`` / ``And``
    like the other filter reads.
    """
    out: list[str] = []
    t = tag_of(filt)
    if t == "Typed":
        for prop in getattr(filt, "properties", ()) or ():
            if tag_of(prop) == "WithKeyword":
                v = getattr(prop, "value", None)
                if isinstance(v, str):
                    out.append(v)
    elif t in ("Or", "And"):
        for sub in getattr(filt, "filters", ()) or ():
            out.extend(filter_keywords(sub))
    return tuple(out)


def effect_filter(node: TypedMirrorNode) -> object | None:
    """The typed FILTER node an effect names (``subject`` / ``filter`` / ``target`` /
    ``affected``), or ``None``.

    Distinct from :func:`_effect_subject` (which flattens a filter to plain type
    words and special-cases a token's ``types`` list): the type-payoff / predicate
    lanes need the filter NODE itself to read its controller, core-vs-subtype split,
    and predicates (:func:`filter_controller` / :func:`filter_core_types` /
    :func:`filter_subtypes` / :func:`filter_predicates`).
    """
    for fname in ("subject", "filter", "target", "affected"):
        sub = getattr(node, fname, MISSING)
        if _present(sub):
            return sub
    return None


def count_operand_filter(node: TypedMirrorNode) -> object | None:
    """The FILTER of an effect's dynamic count operand (``Ref`` → ``ObjectCount``).

    A scaling value ("draw a card for each artifact you control" — Inspiring Call;
    "+X/+X where X is the number of creatures you control" — Craterhoof) carries the
    counted population on ``amount`` / ``count`` / ``value`` as a ``Ref`` whose
    ``qty`` is an ``ObjectCount`` with a ``filter``. The type/counter-matters lanes
    read that counted set's filter — the operand the old projection dropped.
    ``announced_x`` joins the field list at phase v0.35.2: an announce-locked X
    (CR 601.2b / 602.2b, the v0.25.0 channel) moves the computed operand off
    ``amount`` (now a bare ``Variable`` Ref) onto its own field.
    """
    for fname in ("amount", "count", "value", "announced_x"):
        q = getattr(node, fname, MISSING)
        if not _present(q) or tag_of(q) != "Ref":
            continue
        qty = getattr(q, "qty", None)
        if tag_of(qty) == "ObjectCount":
            filt = getattr(qty, "filter", None)
            if filt is not None:
                return filt
    return None


def count_distinct_operand_filter(node: TypedMirrorNode) -> object | None:
    """The FILTER of a DISTINCT-count operand (``Ref`` → ``ObjectCountDistinct``).

    The sibling of :func:`count_operand_filter` for the "for each **differently
    named** ~ you control" scaler (Audience with Trostani — draw = the number of
    differently-named creature tokens you control). phase carries the counted
    population on the same ``amount`` / ``count`` / ``value`` ``Ref`` but under an
    ``ObjectCountDistinct`` qty (a distinct ``qualities`` dimension). Kept a SEPARATE
    helper so widening it never moves the lanes that read the plain ObjectCount form.
    """
    for fname in ("amount", "count", "value"):
        q = getattr(node, fname, MISSING)
        if not _present(q) or tag_of(q) != "Ref":
            continue
        qty = getattr(q, "qty", None)
        if tag_of(qty) == "ObjectCountDistinct":
            filt = getattr(qty, "filter", None)
            if filt is not None:
                return filt
    return None


def filter_controller(filt: object, unit: AbilityUnit | None = None) -> str | None:
    """The phase ``controller`` of a typed filter (``"You"`` / ``"Opponent"`` /
    ``None``), recursing ``Or`` / ``And`` to the first that names one. A chosen
    player's permanents ("Choose an opponent. That player sacrifices a creature"
    — Myrkul's Edict's d20 row) carry a variant controller, read as its key
    (``"ChosenPlayer"``), never as unset. Given the filter's ``unit``, a
    controller the overlay corrections re-read wins (:data:`ANAPHORIC` for
    Delirium's "that player controls", which phase stamps ``You``).
    """
    t = tag_of(filt)
    if t == "Typed":
        fc = unit.correction(filt, "controller") if unit is not None else None
        c = fc.value if fc is not None else getattr(filt, "controller", None)
        if isinstance(c, MirrorVariant):
            return c.key
        return c if isinstance(c, str) else None
    if t in ("Or", "And"):
        for sub in getattr(filt, "filters", ()) or ():
            c = filter_controller(sub, unit)
            if c is not None:
                return c
    return None


def filter_owners(filt: object) -> list[str | None]:
    """The owner each part of a graveyard filter names — its ``Owned`` property,
    else its controller — one per ``Or`` / ``And`` arm ("… from your graveyard and
    … from an opponent's graveyard" — Spelltwine), ``None`` where an arm names
    none."""
    parts = getattr(filt, "filters", None) if tag_of(filt) in ("Or", "And") else None
    return [
        filter_owned_controller(p) or filter_controller(p) for p in (parts or (filt,))
    ]


#: Filter predicates naming the one object an Equipment or Aura is attached to:
#: "equipped creature" (CR 301.5a), "enchanted creature" (an Aura is attached
#: to one object, CR 303.4).
ATTACHED_OBJECT_PREDICATES: frozenset[str] = frozenset({"EquippedBy", "EnchantedBy"})


def names_attached_object(filt: object) -> bool:
    """Whether a filter is the object its Equipment or Aura is attached to
    (:data:`ATTACHED_OBJECT_PREDICATES`) — one creature, never a population. An
    ``And`` is when any member is (the intersection is that one object); an
    ``Or`` only when every member is ("enchanted creature or each creature that
    shares a type with it" is a population)."""
    tag = tag_of(filt)
    if tag in ("Or", "And"):
        parts = getattr(filt, "filters", None) or ()
        test = all if tag == "Or" else any
        return bool(parts) and test(names_attached_object(p) for p in parts)
    return not ATTACHED_OBJECT_PREDICATES.isdisjoint(filter_predicates(filt))


#: The rider a filter can be (:func:`sweep_rider`): the permanents with the
#: same name as the object the ability targeted, and those attached to one
#: object or player.
RIDER_SAME_NAME = "same_name"
RIDER_ATTACHED = "attached"

#: phase's predicate for "with the same name as that [object]", the object the
#: ability targeted (CR 201.2a): the filter tag a :data:`RIDER_SAME_NAME` rider
#: is read off, and the narrowing token a typed one writes on its link
#: (``deaths._narrowing``: a predicate's token is its tag).
SAME_NAME_PREDICATE = "SameNameAsParentTarget"

#: phase's predicate for "other than" an object the ability names
#: (``DistinctFrom``): beside :data:`SAME_NAME_PREDICATE` it is the "other" of
#: "and all other permanents with the same name as that permanent", which
#: every same-name rider says (CR 201.2a), typed on some cards and not others.
DISTINCT_FROM_PREDICATE = "DistinctFrom"

#: What an ``AttachedTo`` predicate's ``to`` names where it is ONE object or
#: player: a target the ability chose ("Destroy all Equipment attached to that
#: creature" — Turn to Slag: ``DeclaredTarget``), the card itself ("Destroy
#: all Auras attached to Hakim" — Hakim, Loreweaver: ``Source``), a player
#: ("destroy all Curses attached to you" — Witchbane Orb: ``Player``), the
#: object the ability is given to (``Recipient``). An Equipment or an Aura is
#: attached to one object or player (CR 301.5c, 303.4d). A ``Host`` names one
#: only where its filter is a reference to one object (:func:`_attached_to_one`).
_ONE_ATTACHMENT_HOLDERS: frozenset[str] = frozenset(
    {"DeclaredTarget", "Source", "Player", "Recipient"}
)


def _attached_to_one(prop: object) -> bool:
    """Whether an ``AttachedTo`` predicate names what is attached to one
    object or player (:data:`_ONE_ATTACHMENT_HOLDERS`), a ``Host`` whose filter
    is a reference ("and all Equipment attached to that creature" — Eaten by
    Spiders: ``Host{ParentTarget}``) and not a population ("all permanents
    attached to creatures" — End Hostilities: ``Host{Typed}``, every
    creature's)."""
    to = getattr(prop, "to", None)
    kind = tag_of(to)
    if kind == "Host":
        host = tag_of(getattr(to, "filter", None))
        return host is not None and host not in OBJECT_FILTER_TAGS
    return kind in _ONE_ATTACHMENT_HOLDERS


def _by_its_arms(filt: object, test: Callable[[object], bool]) -> bool:
    """Whether ``test`` holds of a filter by its arms: of every arm of an
    ``Or`` (each names only such creatures), of any arm of an ``And`` (the
    intersection does), of a ``Typed`` filter itself; of no other filter."""
    tag = tag_of(filt)
    if tag in ("Or", "And"):
        arms = [_by_its_arms(arm, test) for arm in list_field(filt, "filters")]
        return bool(arms) and (all(arms) if tag == "Or" else any(arms))
    return tag == "Typed" and test(filt)


#: The objects a ``CombatRelation`` names, each ONE object the ability names:
#: its source ("all creatures blocking or blocked by it" — Abu Ja'far), its
#: target ("all creatures blocking or blocked by target creature" — Trial //
#: Error) and the target an earlier instruction chose ("all creatures that
#: were blocked by that creature this turn" — Glyph of Doom).
_ONE_COMBAT_SUBJECTS: frozenset[str] = frozenset(
    {"Source", "ParentTarget", "AnaphoricTarget"}
)


def _in_combat_with_one_object(filt: object) -> bool:
    return any(
        tag_of(prop) == "BlockingSource"
        or (
            tag_of(prop) == "CombatRelation"
            and getattr(prop, "subject", None) in _ONE_COMBAT_SUBJECTS
        )
        for prop in list_field(filt, "properties")
    )


def combat_with_one_object(filt: object) -> bool:
    """Whether a filter names only creatures by their combat with ONE object
    the ability names: phase's ``BlockingSource`` ("each creature blocking
    it" — Battle-Scarred Goblin) or ``CombatRelation`` on one object
    (:data:`_ONE_COMBAT_SUBJECTS`): the ability's source ("all creatures
    blocked by this creature" — Wall of Nets), its target ("Return all
    creatures blocking or blocked by target creature to their owner's hand" —
    Trial // Error) or an earlier instruction's target ("Choose target
    creature. At this turn's next end of combat, destroy all creatures that
    blocked or were blocked by it this turn" — Venomous Breath). A blocking
    creature blocks the attacking creatures chosen for it, and an attacking
    creature with blockers declared for it is a blocked creature, and remains
    one even if all the creatures blocking it are removed from combat (CR
    509.1g, 509.1h). Every attacking or blocking creature (phase's
    ``Attacking`` / ``Blocking``: "Exile all attacking creatures target player
    controls" — Settle the Wreckage) is no such filter."""
    return _by_its_arms(filt, _in_combat_with_one_object)


def sweep_rider(filt: object) -> str:
    """The rider a filter is, the permanents it names being only those that
    ride on one object: :data:`RIDER_SAME_NAME` for the other permanents with
    the same name as the object the ability targeted ("Destroy target artifact
    and all other artifacts with the same name as that artifact" — Echoing
    Ruin: ``SameNameAsParentTarget``), :data:`RIDER_ATTACHED` for the
    permanents attached to one object or player (:func:`_attached_to_one`);
    ``""`` for any other filter. An ``Or`` is a rider only where every arm is
    (End Hostilities' "all creatures and all permanents attached to
    creatures" is none, its creatures a population), of its first arm's kind;
    an ``And`` where any arm is (the intersection rides on that object)."""
    tag = tag_of(filt)
    if tag in ("Or", "And"):
        kinds = [sweep_rider(part) for part in getattr(filt, "filters", None) or ()]
        if tag == "And":
            return next((kind for kind in kinds if kind), "")
        return kinds[0] if kinds and all(kinds) else ""
    if tag != "Typed":
        return ""
    props = getattr(filt, "properties", None) or ()
    if any(tag_of(prop) == SAME_NAME_PREDICATE for prop in props):
        return RIDER_SAME_NAME
    if any(tag_of(prop) == "AttachedTo" and _attached_to_one(prop) for prop in props):
        return RIDER_ATTACHED
    return ""


#: The attachment kind each "the object it's attached to" predicate names.
_ATTACHED_OBJECT_KIND: dict[str, str] = {
    "EnchantedBy": "Aura",
    "EquippedBy": "Equipment",
}


def attachment_kinds(filt: object) -> frozenset[str]:
    """The kinds of attachment (``Aura`` / ``Equipment``) one typed filter asks its
    object to carry, read off its attachment predicates: ``HasAttachment``
    ("creatures that are enchanted by an Aura you control" — Killian, Decisive
    Mentor), ``HasAnyAttachmentOf`` ("enchanted or equipped" — Koll, the
    Forgemaster: each kind it lists) and ``EnchantedBy`` / ``EquippedBy`` ("an
    enchanted creature" — Hateful Eidolon). An attachment an opponent controls is
    left out. One filter: the caller walks an ``Or`` / ``And``. On an Aura's or an
    Equipment's own text ``EnchantedBy`` / ``EquippedBy`` is the one object it is
    attached to (:func:`names_attached_object`), which the caller tells apart."""
    out: set[str] = set()
    for prop in getattr(filt, "properties", None) or ():
        tag = tag_of(prop) or ""
        if tag in _ATTACHED_OBJECT_KIND:
            out.add(_ATTACHED_OBJECT_KIND[tag])
        elif tag == "HasAttachment":
            kind = getattr(prop, "kind", None)
            if isinstance(kind, str) and getattr(prop, "controller", None) != (
                "Opponent"
            ):
                out.add(kind)
        elif tag == "HasAnyAttachmentOf":
            out.update(
                k for k in getattr(prop, "kinds", None) or () if isinstance(k, str)
            )
    return frozenset(out)


def static_affected(sdef: object, unit: AbilityUnit | None = None) -> object:
    """A static def's ``affected`` set — the one the overlay corrections re-read
    when its ``unit`` carries one (Tsabo's Web's "each land …" phase stamps
    ``SelfRef``): a filter node or a tag string."""
    if unit is not None:
        return unit.corrected(sdef, "affected")
    return getattr(sdef, "affected", None)


def affected_tag(sdef: object, unit: AbilityUnit | None = None) -> str | None:
    """The tag of :func:`static_affected` (a corrected tag string as is)."""
    value = static_affected(sdef, unit)
    return value if isinstance(value, str) else tag_of(value)


def corrected_scope(cnode: ConceptNode) -> str | None:
    """The ``scope`` an overlay stage re-read for an effect concept, or ``None``
    when the scope is the substrate's own derivation from the node's recipient
    (:func:`_effect_scope`) — so a reader can honour a correction without
    mistaking the substrate's default for one (Skullsnatcher's ownerless "from
    that player's graveyard" exile: substrate ``each``, corrected
    ``opponents``)."""
    return None if cnode.scope == _effect_scope(cnode.node) else cnode.scope


def targets_the_card(cnode: ConceptNode) -> bool:
    """Whether an effect concept's target is the card itself: phase's ``SelfRef``,
    unless the overlay corrections marked it the object an earlier clause named
    (:data:`ANAPHORIC` — Jace, Architect of Thought's "whenever a creature an
    opponent controls attacks, it gets -1/-0")."""
    return (
        tag_of(getattr(cnode.node, "target", None)) == "SelfRef"
        and ANAPHORIC not in cnode.subject
    )


def _fixed_cmc(prop: object) -> tuple[str, int] | None:
    """A ``Cmc`` filter property's ``(comparator, value)`` when the value is a
    fixed number (``"GE"``, 5 — "mana value 5 or greater"), else ``None`` (X, a
    chosen number)."""
    if tag_of(prop) != "Cmc":
        return None
    value = getattr(prop, "value", None)
    n = getattr(value, "value", None) if tag_of(value) == "Fixed" else None
    comparator = getattr(prop, "comparator", None)
    if not isinstance(n, int) or not isinstance(comparator, str):
        return None
    return comparator, n


def filter_mana_value_floor(filt: object) -> int | None:
    """The lowest mana value a typed filter admits, from its ``Cmc`` ``GE`` / ``GT``
    predicates ("target creature or planeswalker with mana value 3 or greater" —
    Your Fate Ends Here → 3), or ``None`` when it sets no floor. An ``Or`` floors
    at its lowest arm (any arm without a floor → ``None``); an ``And`` at its
    highest. A ceiling (``LE`` — Solitary Cell's "3 or less") is not a floor."""
    t = tag_of(filt)
    if t == "Typed":
        floors: list[int] = []
        for prop in getattr(filt, "properties", ()) or ():
            bound = _fixed_cmc(prop)
            if bound is None:
                continue
            comparator, n = bound
            if comparator == "GE":
                floors.append(n)
            elif comparator == "GT":
                floors.append(n + 1)
        return max(floors) if floors else None
    if t in ("Or", "And"):
        arms = [filter_mana_value_floor(s) for s in getattr(filt, "filters", ()) or ()]
        if not arms:
            return None
        if t == "Or":
            return None if None in arms else min(a for a in arms if a is not None)
        present = [a for a in arms if a is not None]
        return max(present) if present else None
    return None


def filter_mana_value_ceiling(filt: object) -> int | None:
    """The highest mana value a TYPED filter admits, from its ``Cmc`` ``LE`` / ``LT``
    predicates ("a nonland card from it with mana value 3 or less" — Inquisition
    of Kozilek → 3), or ``None`` when it sets no ceiling or is not ``Typed``: the
    ceiling twin of :func:`filter_mana_value_floor`, the one ``Cmc`` read
    (:func:`_fixed_cmc`)."""
    if tag_of(filt) != "Typed":
        return None
    ceilings: list[int] = []
    for prop in getattr(filt, "properties", ()) or ():
        bound = _fixed_cmc(prop)
        if bound is None:
            continue
        comparator, n = bound
        if comparator == "LE":
            ceilings.append(n)
        elif comparator == "LT":
            ceilings.append(n - 1)
    return min(ceilings) if ceilings else None


def or_arms(filt: object) -> tuple[object, ...]:
    """An ``Or`` filter's member filters (none for an empty one); any other
    filter, ``None`` included, as its one arm. One level: a nested ``Or`` is
    one arm."""
    if tag_of(filt) == "Or":
        return tuple(getattr(filt, "filters", None) or ())
    return (filt,)


def filter_core_types(filt: object) -> tuple[str, ...]:
    """The CORE card-type words of a typed filter (bare strings — ``Creature`` /
    ``Artifact`` / ``Permanent``), EXCLUDING subtype / ``Non`` / ``AnyOf`` wrappers.

    The complement of :func:`filter_subtypes`. The generic-board / type-matters gates
    read core types (no subtype) — a ``{Subtype: Equipment}`` entry is NOT a core
    type. Recurses ``Or`` / ``And``.
    """
    out: list[str] = []
    t = tag_of(filt)
    if t == "Typed":
        for tf in getattr(filt, "type_filters", ()) or ():
            if isinstance(tf, str):
                out.append(tf)
    elif t in ("Or", "And"):
        for sub in getattr(filt, "filters", ()) or ():
            out.extend(filter_core_types(sub))
    return tuple(out)


def filter_subtypes(filt: object) -> tuple[str, ...]:
    """The SUBTYPE words of a typed filter (``{Subtype: Equipment}`` → ``Equipment``;
    ``{AnyOf: [...]}`` recursed), EXCLUDING bare core types and ``Non`` negations.

    The voltron / tribal gates read subtypes; the generic-board gate requires the
    subtype set EMPTY. Recurses ``Or`` / ``And``.
    """
    out: list[str] = []
    t = tag_of(filt)
    if t == "Typed":
        for tf in getattr(filt, "type_filters", ()) or ():
            if isinstance(tf, MirrorVariant):
                if tf.key == "Subtype":
                    inner = tf.inner
                    out.append(inner if isinstance(inner, str) else tf.key)
                elif tf.key == "AnyOf" and isinstance(tf.inner, list):
                    for e in tf.inner:
                        if isinstance(e, MirrorVariant) and e.key == "Subtype":
                            out.append(e.inner if isinstance(e.inner, str) else e.key)
    elif t in ("Or", "And"):
        for sub in getattr(filt, "filters", ()) or ():
            out.extend(filter_subtypes(sub))
    return tuple(out)


def named_filter_subtypes(root: object) -> frozenset[str]:
    """The lowercased subtypes named by the filters under ``root`` (a unit node)
    that no ``Sacrifice`` consumes and no opponent controls (an ``Opponent`` or
    ``DefendingPlayer`` controller — the defending player is the one attacked,
    CR 506.2: Bloodvial Purveyor's "for each Blood token defending player
    controls" counts an opponent's tokens) — the token kinds a
    card counts, watches or grants to ("for each Clue you control", "Clues you
    control have exalted", "whenever you sacrifice a Food"'s watched subject).
    A sacrificed filter is left to the caller's sacrifice read, which knows who
    pays. One pass over the unit, memoized on the node."""
    if isinstance(root, TypedMirrorNode):
        cached = root.__dict__.get(_NAMED_FILTER_SUBTYPES_ATTR)
        if cached is not None:
            return cached
    typed: list[TypedMirrorNode] = []
    consumed: set[int] = set()
    for n in iter_typed_nodes(root):
        tag = tag_of(n)
        if tag == "Typed":
            typed.append(n)
        elif tag == "Sacrifice":
            consumed.update(map(id, iter_typed_nodes(getattr(n, "target", None))))
    out = frozenset(
        st.lower()
        for n in typed
        if id(n) not in consumed and filter_controller_side(n) != "opponents"
        for st in filter_subtypes(n)
    )
    if isinstance(root, TypedMirrorNode):
        object.__setattr__(root, _NAMED_FILTER_SUBTYPES_ATTR, out)
    return out


_NAMED_FILTER_SUBTYPES_ATTR = "_xw_named_filter_subtypes"


def counter_pred_kinds(filt: object) -> tuple[str, ...]:
    """The counter KINDS a filter's ``Counters`` predicates reference (``"P1P1"`` /
    ``"M1M1"`` / ``"Any"`` …), EXCLUDING the ``EQ 0`` "with NO counter" inverse.

    Mirrors the legacy regex engine's counter-kind read over the typed
    predicate: a ``Counters`` property carries ``comparator`` + ``count`` + ``counters``
    (``{OfType: <kind>}`` for a named kind, else the kind-agnostic "any counter"
    form → ``"Any"``). The +1/+1 / -1/-1 / any-counter payoff lanes route by kind.
    Recurses ``Or`` / ``And``.
    """
    out: list[str] = []
    t = tag_of(filt)
    if t == "Typed":
        for prop in getattr(filt, "properties", ()) or ():
            if tag_of(prop) != "Counters":
                continue
            cmp_ = getattr(prop, "comparator", None)
            cnt = getattr(prop, "count", None)
            val = getattr(cnt, "value", None) if cnt is not None else None
            if cmp_ == "EQ" and val == 0:
                continue  # "with NO counter" — the inverse, not a payoff
            counters = getattr(prop, "counters", None)
            if tag_of(counters) == "OfType":
                data = getattr(counters, "data", None)
                out.append(data if isinstance(data, str) else "Any")
            else:
                out.append("Any")
    elif t in ("Or", "And"):
        for sub in getattr(filt, "filters", ()) or ():
            out.extend(counter_pred_kinds(sub))
    return tuple(out)


def _counter_kind_refs(root: object, kind: str) -> tuple[str, ...]:
    """Every ``kind`` counter reference reachable ANYWHERE under ``root``
    (deep walk) — the structural-read sibling of :func:`counter_pred_kinds`
    for a counter-kind reference phase buries inside a scaling operand
    (Kuldotha Cackler's ``Pump.power`` Ref->ObjectCount), a cost-reduction
    ``dynamic_count`` (Cinderslash Ravager's ``ModifyCost``), a sub-
    ability's gating ``QuantityCheck`` (Oil-Gorger Troll's conditional
    draw), or an ability's OWN ``condition`` (Armored Scrapgorger / Ichor
    Synthesizer's static "as long as it has N oil counters" self-check;
    the Kamigawa flip cycle's triggered "if there are two or more ki
    counters on ~" self-check — Faithful Squire, Callow Jushi, Hired
    Muscle, Cunning Bandit, Budoka Pupil) — none of which the flat
    per-concept-node walk reaches (that node IS the AddPower/AddToughness
    modification or the trigger's own effect, never the containing
    ability, whose ``condition``/``affected`` fields live one level up).

    Two typed shapes, kind-filtered to ``kind``: a ``Typed`` filter's
    ``Counters`` property (controller-gated — an Opponent-controlled
    filter is excluded, checklist #6), OR a ``HasCounters`` CONDITION
    (always self-referencing to the ability's own permanent, so no
    controller gate applies). CR 122.1.
    """
    out: list[str] = []
    for n in _iter_typed_nodes(root):
        t = tag_of(n)
        if t == "Typed":
            if getattr(n, "controller", None) == "Opponent":
                continue
            out.extend(k for k in counter_pred_kinds(n) if k.lower() == kind)
        elif t == "HasCounters":
            counters = getattr(n, "counters", None)
            if tag_of(counters) == "OfType" and getattr(counters, "data", None) == kind:
                out.append(kind)
    return tuple(out)


def oil_counter_kind_refs(root: object) -> tuple[str, ...]:
    """Every "oil" counter reference reachable ANYWHERE under ``root``
    (deep walk). This key's ADR-0038 batch-2 scope — see
    :func:`_counter_kind_refs` for the shared deep-walk shapes. shield/rad
    stay on :func:`counter_pred_kinds`'s narrower flat read until their own
    corpus measurement widens them; ki has its own
    :func:`ki_counter_kind_refs` sibling (ADR-0039 W8)."""
    return _counter_kind_refs(root, "oil")


def ki_counter_kind_refs(root: object) -> tuple[str, ...]:
    """Every "ki" counter reference reachable ANYWHERE under ``root``
    (deep walk) — the ADR-0039 W8 sibling of :func:`oil_counter_kind_refs`,
    added for the Kamigawa flip cycle's triggered ``HasCounters`` self-check
    ("At the beginning of the end step, if there are two or more ki
    counters on ~, you may flip it." — Faithful Squire, Callow Jushi,
    Hired Muscle, Cunning Bandit, Budoka Pupil), which lives on the
    TRIGGER's own ``condition`` field, one level above the flat
    per-concept-node walk's ``Unimplemented(name='flip')`` effect node.
    CR 122.1."""
    return _counter_kind_refs(root, "ki")


def color_count_preds(filt: object) -> tuple[tuple[str, int], ...]:
    """The ``(comparator, count)`` pairs of a filter's ``ColorCount`` predicates.

    Mirrors the OLD-IR ``ColorCount:<CMP>:<N>`` predicate string (CR 105.2): a
    ``ColorCount`` property carries ``comparator`` (``GE`` / ``EQ`` / …) + ``count``
    (an int). The multicolor (``GE``≥2 / ``EQ``≥2) and colorless (``EQ`` 0)
    build-around lanes route by it. Recurses ``Or`` / ``And``.
    """
    out: list[tuple[str, int]] = []
    t = tag_of(filt)
    if t == "Typed":
        for prop in getattr(filt, "properties", ()) or ():
            if tag_of(prop) != "ColorCount":
                continue
            cmp_ = getattr(prop, "comparator", None)
            cnt = getattr(prop, "count", None)
            if isinstance(cmp_, str) and isinstance(cnt, int):
                out.append((cmp_, cnt))
    elif t in ("Or", "And"):
        for sub in getattr(filt, "filters", ()) or ():
            out.extend(color_count_preds(sub))
    return tuple(out)


def _own_color_counts(filt: object) -> tuple[tuple[str, int], ...] | None:
    """The ``ColorCount`` pairs on a filter's own object (a ``Typed`` filter's
    properties), or ``None`` where the filter is an ``Or`` / ``And`` or a
    comparator is one :data:`_COMPARE` lacks."""
    if tag_of(filt) != "Typed":
        return None
    pairs = color_count_preds(filt)
    return pairs if all(op in _COMPARE for op, _ in pairs) else None


def spares_only_colorless(filt: object) -> bool:
    """Whether a filter's colour count admits every coloured object and no
    colorless one: "permanents … that are one or more colors" (All Is Dust;
    Ugin, the Spirit Dragon's -X). An object is one or more of the five colors
    or no color at all (CR 105.2), a colorless object having none (CR 105.2c),
    so such a count is no slice of the colours: it leaves out the colorless
    alone. Read by structure: each ``ColorCount`` on the filter's own object
    refuses an object of no colour and takes one of any number of them, one
    to all five (``_COLOR_LETTERS``); "multicolored" (two or more) and
    "monocolored" (exactly one) refuse a coloured object and are slices."""
    pairs = _own_color_counts(filt)
    every = range(1, len(_COLOR_LETTERS) + 1)
    return bool(pairs) and all(
        not _COMPARE[op](0, count) and all(_COMPARE[op](n, count) for n in every)
        for op, count in pairs or ()
    )


def color_count_admits(filt: object, colors: Iterable[str]) -> bool | None:
    """Whether an object of ``colors`` (a record's ``colors``: its cost, colour
    indicator or a characteristic-defining ability, CR 105.2, devoid's "This
    object is colorless" among them, CR 702.114a) meets every ``ColorCount`` on
    a filter's own object; ``None`` where the filter has none this reads
    (:func:`_own_color_counts`)."""
    pairs = _own_color_counts(filt)
    if not pairs:
        return None
    count_of = len(frozenset(colors))
    return all(_COMPARE[op](count_of, count) for op, count in pairs)


def power_threshold_preds(filt: object) -> tuple[tuple[str, str, int], ...]:
    """The ``(stat, comparator, value)`` triples of a filter's FIXED ``PtComparison``
    predicates (CR 208.1).

    Mirrors the OLD-IR ``PtComparison:Power:GE:4`` predicate string but EXCLUDES the
    dynamic form (the old ``:*`` tail — a relative "power less than this creature's"
    fight-style check, whose ``value`` is a ``Ref``/``Difference``, not a ``Fixed``).
    Only a ``Fixed`` value yields a triple; the high-power (GE/GT) and low-power
    (LE/LT) lanes split on the comparator direction. Recurses ``Or`` / ``And``.
    """
    out: list[tuple[str, str, int]] = []
    t = tag_of(filt)
    if t == "Typed":
        for prop in getattr(filt, "properties", ()) or ():
            if tag_of(prop) != "PtComparison":
                continue
            val = getattr(prop, "value", None)
            if tag_of(val) != "Fixed":
                continue  # dynamic / relative comparison — not a fixed theme floor
            stat = getattr(prop, "stat", None)
            cmp_ = getattr(prop, "comparator", None)
            v = getattr(val, "value", None)
            if isinstance(stat, str) and isinstance(cmp_, str) and isinstance(v, int):
                out.append((stat, cmp_, v))
    elif t in ("Or", "And"):
        for sub in getattr(filt, "filters", ()) or ():
            out.extend(power_threshold_preds(sub))
    return tuple(out)


def player_counter_kind(node: TypedMirrorNode) -> str:
    """The ``counter_kind`` of a ``GivePlayerCounter`` effect (``"Rad"`` /
    ``"Experience"`` / ``"Poison"`` …), normalized to a string (``""`` when absent).

    A player-resource counter (CR 122.1 / 728) is given to a PLAYER, not placed on a
    permanent — phase carries the kind directly on ``GivePlayerCounter.counter_kind``.
    The rad / experience maker lanes route by it (the OLD lossy IR split the giver
    into per-kind effect categories; this reads the kind off the typed node).
    """
    ck = getattr(node, "counter_kind", MISSING)
    return ck if isinstance(ck, str) else ""


def count_operand_qty(
    node: TypedMirrorNode,
    *,
    fields: tuple[str, ...] = ("amount", "count", "value", "announced_x"),
    wrappers: tuple[str, ...] = ("Multiply",),
) -> object | None:
    """The QTY node of an effect's dynamic count operand, or ``None``.

    Two shapes carry a named scaler (CR 700.5 devotion / 700.6 domain / 700.8 party,
    or a player-counter count): a ``Ref``-wrapped operand on ``amount`` / ``count`` /
    ``value`` (``Ref.qty`` — the same path :func:`count_operand_filter` reads, but
    returning the qty itself rather than its ``ObjectCount`` filter), and a direct
    ``dynamic_count`` on a static P/T modification (``AddDynamicPower`` — "+X/+X where
    X is your devotion"). A scaled multiplier ("-1/-1 for each EACH of N counters" —
    Withering Hex, Toxrill's ``AddDynamicPower(value=Multiply(factor, inner=Ref(qty=
    …)))``) wraps the ``Ref`` one level deeper under ``Multiply.inner``; unwrapped the
    same way (ADR-0038 W3 batch 3). Returns the qty node so a lane can read its
    discriminator tag (:func:`tag_of`) plus its ``controller`` / ``player`` / ``kind``
    fields. ``announced_x`` joins the field list at phase v0.35.2: an
    announce-locked X (CR 601.2b / 602.2b, the v0.25.0 channel) moves the computed
    operand off ``amount`` (now a bare ``Variable`` Ref) onto its own field
    (Monstrous Onslaught's Max-Power Aggregate).

    ``fields`` names the operand fields read (a P/T change reads ``toughness``);
    ``wrappers`` the scalar wrappers stepped through, in order, each at most once:
    a mass shrink's "-X/-X where X is …" is ``Quantity(value=Multiply(-1,
    inner=Ref(…)))``, and Drag to the Bottom's "1 plus" puts an ``Offset`` inside
    that (``("Quantity", "Multiply", "Offset")``).
    """
    for fname in fields:
        q = getattr(node, fname, MISSING)
        if not _present(q):
            continue
        for wrapper in wrappers:
            if tag_of(q) == wrapper:
                q = getattr(q, "value" if wrapper == "Quantity" else "inner", None)
        if tag_of(q) == "Ref":
            qty = getattr(q, "qty", None)
            if isinstance(qty, TypedMirrorNode):
                return qty
    dc = getattr(node, "dynamic_count", MISSING)
    if isinstance(dc, TypedMirrorNode):
        return dc
    return None


def quantity_scope(qty: object) -> str | None:
    """Whose things a count quantity counts, as a Signal scope (``"you"`` /
    ``"opponents"`` / ``"each"`` / ``"any"``), or ``None`` when it names no player
    (a tracked set, the source's own power). An ``ObjectCount`` reads its filter's
    controller (``"each"`` for no controller: every player's); a player-resource
    or zone count its ``player`` / ``controller`` / ``scope`` field or its
    source's (``HandSize.player``, ``BasicLandTypeCount.controller``,
    ``ZoneCardCount.scope``, ``DistinctCardTypes``' graveyard ``Zone.scope``),
    through :func:`_scope_from_player_tag`."""
    if tag_of(qty) == "ObjectCount":
        return _scope_from_player_node(getattr(qty, "filter", None))
    for fname in ("player", "controller", "scope"):
        v = getattr(qty, fname, MISSING)
        if _present(v):
            scope = _scope_from_player_tag(v if isinstance(v, str) else tag_of(v))
            if scope is not None:
                return scope
    source = getattr(qty, "source", MISSING)
    return quantity_scope(source) if _present(source) else None


# Recipient tags marking a discard DIRECTED at another player (CR 701.9): a targeted
# player ("target player / opponent discards" — Mind Rot, Stupor), or an explicit
# opponent. A you/controller recipient is a self-loot (the ported ``discard_makers``
# lane), not this hand-attack.
_DISCARD_OPP_TAGS: frozenset[str] = (
    TARGETED_PLAYER_TAGS
    | OPPONENT_ACTOR_TAGS
    | {"Any", "TargetPlayer", "TriggeringPlayer", "ParentTargetController"}
)


def recipient_tag(node: TypedMirrorNode) -> str | None:
    """The discriminator tag of an effect's FIRST present recipient sub-field, or
    ``None``.

    The raw tag (``ParentTarget`` / ``Player`` / ``Controller`` / ``Opponent`` …)
    behind :func:`_effect_scope` — exposed so a lane can tell a directed-player loot
    (a "target player draws, then discards" whose draw + discard share the SAME
    targeted player — Cephalid Looter) from a one-sided hand attack.
    """
    for fname in _SCOPE_FIELDS:
        sub = getattr(node, fname, MISSING)
        if not _present(sub):
            continue
        sub = _unwrap_role_target(sub)
        if tag_of(sub) is not None:
            return tag_of(sub)
    return None


def _typed_player_recipient(node: TypedMirrorNode) -> str | None:
    """The controller tag of an effect's first present recipient when that
    recipient is a ``Typed`` filter naming no types — phase's shape for "target
    opponent" / "target player" written as a filter rather than a player tag
    (Ms. Bumbleflower's "target opponent draws a card"); ``None`` otherwise."""
    for fname in _SCOPE_FIELDS:
        sub = getattr(node, fname, MISSING)
        if not _present(sub):
            continue
        sub = _unwrap_role_target(sub)
        if tag_of(sub) != "Typed":
            return None
        if getattr(sub, "type_filters", None) or getattr(sub, "properties", None):
            return None
        ctrl = getattr(sub, "controller", None)
        return str(ctrl) if ctrl is not None else None
    return None


def modal_mode_description(
    unit: AbilityUnit, node: TypedMirrorNode, tree: ConceptTree
) -> str:
    """The REAL per-mode English for a typed node living inside a modal
    ability (CR 700.2 "choose one"), when the owning unit's own (frozen,
    unwritable) ``description`` field carries nothing usable — ``None`` for
    a modal SPELL's per-mode ability entry (Fatal Lore, Season of the
    Burrow), or a synthetic trigger-condition label ("When ~ enters" /
    "Whenever ~ attacks") for a modal TRIGGER (Ertai Resurrected, Balor).
    Phase carries the real text in two positionally-paired shapes:

    * a modal SPELL's card-ROOT ``modal.mode_descriptions``, paired with
      ``root.abilities`` by INDEX — the caller's own ``unit`` IS one
      ``abilities[i]`` entry, so ``unit.index`` is the position;
      :data:`ConceptTree.card_modal_mode_descriptions` carries the
      card-root list (populated at build time — no root access needed
      here).
    * a modal TRIGGER's ``execute.modal.mode_descriptions``, paired with
      ``execute.mode_abilities`` by INDEX — reachable directly off
      ``unit.node`` (the trigger carries its own ``execute``), so this
      branch walks ``mode_abilities`` looking for the ONE mode whose typed
      subtree contains ``node`` (object IDENTITY — the same frozen node
      the caller is asking about) and returns its paired description.

    Returns ``""`` when neither modal shape is present or ``node`` isn't
    found inside either — never a guess (CR 121.1/608.2h still needs a
    REAL same-clause attribution, not an inference).
    """
    if unit.origin == "ability" and tree.card_modal_mode_descriptions:
        descs = tree.card_modal_mode_descriptions
        if 0 <= unit.index < len(descs):
            return descs[unit.index]
        return ""
    execute = getattr(unit.node, "execute", MISSING)
    modal = getattr(execute, "modal", MISSING) if _present(execute) else MISSING
    mode_abilities = (
        getattr(execute, "mode_abilities", MISSING) if _present(execute) else MISSING
    )
    if (
        not _present(modal)
        or not _present(mode_abilities)
        or not isinstance(mode_abilities, list)
    ):
        return ""
    descs2 = getattr(modal, "mode_descriptions", None)
    if not isinstance(descs2, list):
        return ""
    for j, mode_ab in enumerate(mode_abilities):
        if j >= len(descs2):
            break
        if any(n is node for n in _iter_typed_nodes(mode_ab)):
            d = descs2[j]
            return d if isinstance(d, str) else ""
    return ""


def discard_is_random(node: object) -> bool:
    """Whether a ``Discard`` node discards at random (CR 701.9b: by default the
    discarding player chooses the card; some effects require a random discard).

    Phase carries the choice on the node's own ``random`` flag, on an effect
    (Goblin Lore's "discard three cards at random") and a cost (Flowstone Flood's
    "Buyback—Pay 3 life, Discard a card at random") alike; an absent flag is a
    chosen discard.
    """
    return getattr(node, "random", False) is True


def count_down_to_fewest(node: object) -> bool:
    """Whether an effect's ``count`` is "as many as you have beyond the player
    with the fewest" — a ``Difference`` whose subtrahend is a ``Min`` over the
    players ("Players discard cards … the same way" — Balance, Restore Balance:
    each player discards down to the smallest hand). Whoever holds the fewest
    loses nothing, so it is an equaliser, not an effect a player sizes."""
    count = getattr(node, "count", None)
    if tag_of(count) != "Difference":
        return False
    return any(
        getattr(n, "aggregate", None) == "Min"
        for n in _iter_typed_nodes(getattr(count, "right", None))
    )


def event_source_side(trig: object) -> ControllerSide | None:
    """The side controlling the spell or ability whose event a trigger watches
    — phase's ``EventSourceControlledBy`` constraint ("When a spell or ability
    an opponent controls causes you to discard this card" — Guerrilla Tactics,
    Psychic Purge; its ruling: discarding as a cost won't trigger it, only an
    effect an opponent controls) — or ``None`` when the trigger names none."""
    constraint = getattr(trig, "constraint", None)
    if tag_of(constraint) != "EventSourceControlledBy":
        return None
    return controller_side(getattr(constraint, "controller", None))


def opponents_activate(unit: AbilityUnit) -> bool:
    """Whether only an opponent may activate ``unit`` ("Only your opponents may
    activate this ability" — Oft-Nabbed Goat; phase's ``activator_filter:
    Opponent``). For an activated ability "you" is the player who activated it
    (CR 109.5), so "Gain control of this creature" there hands the card to an
    opponent."""
    return tag_of(getattr(unit.node, "activator_filter", None)) == "Opponent"


#: The effects that put a card into its owner's library (a library-position put,
#: a zone change to the library).
_LIBRARY_PUT_TAGS: frozenset[str] = frozenset(
    {"PutAtLibraryPosition", "ChangeZone", "ChangeZoneAll"}
)


def puts_away_a_card_you_dont_own(tree: ConceptTree) -> bool:
    """Whether the card puts a card an opponent owns into its owner's library
    (Sentinel of Lost Lore: "Put target card you don't own in exile … on the
    bottom of its owner's library"): its "you don't own" names the card it
    hoses (``Owned: Opponent`` on the effect's target, CR 108.3), not one you
    stole and play."""
    for n in tree.iter_typed():
        tag = tag_of(n)
        if tag not in _LIBRARY_PUT_TAGS:
            continue
        if tag != "PutAtLibraryPosition" and getattr(n, "destination", None) != (
            "Library"
        ):
            continue
        if filter_owned_controller(getattr(n, "target", None)) == "Opponent":
            return True
    return False


def discard_recipient_scope(node: TypedMirrorNode) -> str | None:
    """The DIRECTION of a ``Discard`` effect (who discards) from its recipient node.

    The ``opponent_discard`` gate (CR 701.9). Mirrors the OLD-IR ``_discard_player_
    scope`` promotion: a targeted "target player discards" (recipient ``Player``) is a
    forced opponent-hand attack → ``opponents``; an explicit opponent recipient →
    ``opponents``; a symmetric "each player discards" wheel → ``each`` (it hits
    opponents too); a you/controller recipient (a self-loot — Faithless Looting) →
    ``you`` (NOT this lane); ``None`` when the node carries no recipient field. Reads
    the discard's OWN recipient STRUCTURALLY, never phase's mis-scoped trigger scope.
    """
    for fname in _SCOPE_FIELDS:
        sub = getattr(node, fname, MISSING)
        if not _present(sub) or tag_of(sub) is None:
            continue
        t = tag_of(sub)
        if t in _EACH_ACTOR_TAGS:
            return "each"
        if t in _DISCARD_OPP_TAGS:
            return "opponents"
        if t == "Typed":
            ctrl = getattr(sub, "controller", None)
            if ctrl == "Opponent":
                return "opponents"
            if ctrl == "You":
                return "you"
            return "each"
        sc = _scope_from_player_node(sub)
        if sc == "you":
            return "you"
        if sc == "each":
            return "each"
        return "opponents"
    return None


def change_zone_dirs(node: TypedMirrorNode) -> tuple[str | None, str | None]:
    """``(origin, destination)`` of a ``ChangeZone`` EFFECT, the same fields
    :func:`trigger_def_event` reads on the trigger side.

    Reanimation is ``(Graveyard, Battlefield)``; a blink exile is
    ``(_, Exile)`` and its return ``(_, Battlefield)``. Exposing them on the effect
    side lets the GY-engine / flicker lanes read the zone change STRUCTURALLY rather
    than from a post-hoc recovered field.
    """
    return (
        getattr(node, "origin", None),
        getattr(node, "destination", None),
    )


#: The zones a graveyard recursion puts the card into; the recursion's subject
#: is the zone, lower-cased.
GRAVEYARD_RECURSION_ZONES: frozenset[str] = frozenset(
    {"Battlefield", "Hand", "Library"}
)


def enters_under_you(node: object) -> bool:
    """Whether an effect says its object enters "under your control"
    (``enters_under: You``)."""
    return getattr(node, "enters_under", None) == "You"


def puts_under_your_control(node: object, *, actor: str | None = None) -> bool:
    """Whether an object ``node`` puts onto the battlefield enters under your
    control. CR 110.2a: "If an effect instructs a player to put an object onto
    the battlefield, that object enters the battlefield under that player's
    control unless the effect states otherwise" — so an effect you perform puts
    it under yours whoever owns it (Ashen Powder's "from an opponent's
    graveyard"), "under your control" says so outright (``enters_under: You``),
    and a stated other player (``enters_under`` another player — Xantcha) or
    an ``actor`` the effect names among your opponents (``OPPONENT_ACTOR_TAGS``)
    does not."""
    if enters_under_you(node):
        return True
    entering = getattr(node, "enters_under", None)
    if _present(entering) and entering is not None:
        return False
    return actor not in OPPONENT_ACTOR_TAGS


#: The effects that put a card onto the battlefield face down (CR 701.40a
#: manifest, 701.62a manifest dread, 701.58a cloak).
FACE_DOWN_PUT_TAGS: frozenset[str] = frozenset({"Manifest", "ManifestDread", "Cloak"})


def manifests_for_you(node: object) -> bool:
    """Whether a manifest / cloak effect puts the card onto the battlefield under
    YOUR control: "manifest the top card of your library" (``target:
    Controller``; Whisperwood Elemental), "manifest dread" (always yours), or
    one stated so (``enters_under: You``) — not Reality Shift's "Its controller
    manifests the top card of their library" (``ParentTargetController``)."""
    tag = tag_of(node)
    if tag not in FACE_DOWN_PUT_TAGS:
        return False
    if tag == "ManifestDread" or enters_under_you(node):
        return True
    return tag_of(getattr(node, "target", None)) in (None, "Controller")


class RecursionHit(NamedTuple):
    """A :func:`graveyard_recursion`: where the card goes (``"battlefield"``,
    ``"hand"``, ``"library"``) and the moved filter; asked ``whoever``, also
    whose graveyard it comes from (``yours``, ``theirs``, ``any``) and whether
    a card put onto the battlefield enters under your control (``under_you``;
    always ``True`` for a hit read without ``whoever``)."""

    dest: str
    filter: object
    whose: str = ""
    under_you: bool = True


def graveyard_recursion(node: object, *, whoever: bool = False) -> RecursionHit | None:
    """The :class:`RecursionHit` of an effect that returns a card from a
    graveyard, or ``None``. The shared walk the recursion lanes type-gate
    (``creature_recursion``'s creature cards, ``permanent_recast``'s permanent
    and land cards).

    * a ``ChangeZone`` / ``ChangeZoneAll`` out of a graveyard: the node's
      ``origin``, or, where phase leaves it unset, the moved filter's
      ``InZone`` (Ashen Powder's "Put target creature card from an opponent's
      graveyard onto the battlefield under your control"), to the battlefield,
      a hand or a library;
    * the legacy shapes (the Advocate cycle): a ``Bounce`` (→ hand) or
      ``PutAtLibraryPosition`` (→ library) whose subject carries ``InZone:
      Graveyard``.

    A pull of an opponent's card is graveyard hate, not a recursion of yours:
    an ``Opponent``-controlled filter, or opponent owners for a return to a
    hand or library (it goes to its owner's). One put onto the battlefield is
    yours unless the effect says otherwise (:func:`puts_under_your_control`).

    ``whoever`` (the enters links, ``links.enters``) keeps those two as
    facts: a pull from any graveyard, an opponent's included ("Put target
    creature card from a graveyard onto the battlefield under your control" —
    Reanimate), and a put under another player's control, each hit saying
    whose graveyard (``whose``) and whose control (``under_you``). Every other
    caller reads it without, as before."""
    if not isinstance(node, TypedMirrorNode):
        return None
    sub = effect_filter(node)
    theirs = filter_controller(sub) == "Opponent"
    if theirs and not whoever:
        return None
    tag = tag_of(node)
    if tag in ("Bounce", "PutAtLibraryPosition"):
        dest = "Hand" if tag == "Bounce" else "Library"
        if "Graveyard" not in filter_inzone_zones(sub):
            return None
    elif tag in ("ChangeZone", "ChangeZoneAll"):
        origin, dest = change_zone_dirs(node)
        # "from your hand or graveyard" (Swift Warkite) is an ``InAnyZone``
        # choice that a graveyard is among.
        if origin is None and "Graveyard" in filter_named_zones(sub):
            origin = "Graveyard"
        if origin != "Graveyard" or dest not in GRAVEYARD_RECURSION_ZONES:
            return None
    else:
        return None
    owners = filter_owners(sub)
    if dest == "Battlefield":
        under_you = puts_under_your_control(node)
        if not under_you and not whoever:
            return None
    else:
        under_you = True
        if owners and all(o == "Opponent" for o in owners):
            if not whoever:
                return None
            theirs = True
    if not whoever:
        return RecursionHit(str(dest).lower(), sub)
    if owners and all(o == "Opponent" for o in owners):
        theirs = True
    yours = filter_controller(sub) == "You" or (
        bool(owners) and all(o == "You" for o in owners)
    )
    whose = "theirs" if theirs else "yours" if yours else "any"
    return RecursionHit(str(dest).lower(), sub, whose, under_you)


#: The node tags an object filter takes: one population (``Typed``) or a list
#: of them (``Or`` / ``And``) — the shapes a filter the reads type-gate takes.
OBJECT_FILTER_TAGS: frozenset[str] = frozenset({"Typed", "Or", "And"})


def iter_node_filters(node: object) -> Iterator[tuple[str, object]]:
    """Each object filter ONE node holds directly, as ``(field, filter)``: a
    count's ``filter``, a static's ``affected``, a trigger's ``valid_card``, an
    effect's ``target``, a restriction's ``source_filter`` (an
    :data:`OBJECT_FILTER_TAGS` node). A variant-wrapped or listed filter is
    unwrapped; a filter nested inside another (an ``Or``'s arms) is that node's
    own, reached by walking it. An ``AttachedTo`` back-reference ("enchanted
    creature") is out: it names the one object the card is attached to, not a
    population, and carries no type of its own."""
    if not isinstance(node, TypedMirrorNode):
        return
    for name in _field_names(type(node)):
        val = getattr(node, name, MISSING)
        for item in val if isinstance(val, list) else (val,):
            v = item.inner if isinstance(item, MirrorVariant) else item
            if isinstance(v, TypedMirrorNode) and tag_of(v) in OBJECT_FILTER_TAGS:
                yield name, v


def recursion_card_types(
    tree: ConceptTree, node: object, sub: object, unit: AbilityUnit | None = None
) -> tuple[str, ...]:
    """The card types a :func:`graveyard_recursion` moves: its filter's core
    types; for a reanimation Aura's own reattach (Animate Dead's "Return
    enchanted creature card to the battlefield", an ``AttachedTo()`` target
    naming no type of its own), the card types the Aura's printed Enchant
    keyword names (:attr:`ConceptTree.card_enchant_core_types`) — the read's
    own decision; and, given its ``unit``, for a typeless filter that names the
    card an earlier clause chose ("Choose up to one target artifact or creature
    card in your graveyard … return it" — Jolted Awake; "Return those cards" —
    Revivify: an ``And`` holding a ``ParentTarget`` / ``TrackedSet``, or one
    alone), the types of the graveyard card that clause chose."""
    types = filter_core_types(sub)
    if types:
        return types
    if tag_of(node) in ("ChangeZone", "ChangeZoneAll") and tag_of(sub) == "AttachedTo":
        return tuple(tree.card_enchant_core_types)
    if unit is None:
        return types
    # "Return any number of artifact creature cards with total mana value 6 or
    # less from your graveyard to the battlefield" (Technomancer): a
    # ``ChooseFromZone`` picks the cards and the ``ChangeZone`` moves its bare
    # ``ParentTarget``.
    arms = getattr(sub, "filters", None) or () if tag_of(sub) == "And" else (sub,)
    if not any(tag_of(arm) in ("ParentTarget", "TrackedSet") for arm in arms):
        return types
    for other in unit.iter_typed():
        if other is node:
            continue
        for _field, filt in iter_node_filters(other):
            chosen = filter_core_types(filt)
            if chosen and "Graveyard" in filter_inzone_zones(filt):
                return chosen
    return types


#: The back-references a return binds to the card an earlier clause chose.
_CHOSEN_CARD_REFS: frozenset[str] = frozenset(
    {"ParentTarget", "TrackedSet", "TrackedSetFiltered"}
)


def chosen_graveyard_recursion(unit: AbilityUnit, node: object) -> RecursionHit | None:
    """The :class:`RecursionHit` of a return that moves a card an earlier clause of
    ``unit`` chose in a graveyard, which :func:`graveyard_recursion` can't see:
    phase puts the choice on a ``TargetOnly`` ("choose target creature card in
    your graveyard" — Meren of Clan Nel Toth's end-step trigger, Victimize) and
    binds the ``ChangeZone`` that returns it, origin unset, to that choice
    (``ParentTarget`` / ``TrackedSet``). The hit's filter is the chosen card's;
    the gates are :func:`graveyard_recursion`'s (not an opponent's card, onto
    the battlefield under your control)."""
    if tag_of(node) not in ("ChangeZone", "ChangeZoneAll"):
        return None
    origin, dest = change_zone_dirs(cast("TypedMirrorNode", node))
    if origin is not None or dest not in GRAVEYARD_RECURSION_ZONES:
        return None
    if tag_of(getattr(node, "target", None)) not in _CHOSEN_CARD_REFS:
        return None
    if dest == "Battlefield" and not puts_under_your_control(node):
        return None
    for other in unit.iter_typed():
        if tag_of(other) != "TargetOnly":
            continue
        filt = getattr(other, "target", None)
        if (
            tag_of(filt) in OBJECT_FILTER_TAGS
            and "Graveyard" in filter_inzone_zones(filt)
            and filter_controller(filt) != "Opponent"
        ):
            return RecursionHit(str(dest).lower(), filt)
    return None


#: A whole added PHASE (``segment: Phase``) → the step-name kind the readers key
#: on: an added combat phase is ``"begincombat"`` (its first step), an added
#: beginning phase ``"untap"`` (CR 501.1: untap, upkeep, draw), an added ending
#: phase ``"end"``.
_ADDED_PHASE_KIND: dict[str, str] = {
    "combat": "begincombat",
    "beginning": "untap",
    "ending": "end",
}


def additional_phase_kind(node: TypedMirrorNode) -> str:
    """The lowercased kind of an ``AdditionalPhase`` effect's added phase or step
    (CR 500.8), or ``""`` when absent: ``"begincombat"`` for an added combat phase
    (Aurelia, Moraug, Combat Celebrant), ``"untap"`` for an added beginning phase
    (Sphinx of the Second Sun), ``"upkeep"`` / ``"draw"`` / ``"end"`` for an added
    step (Paradox Haze, Y'shtola Rhul).

    Phase v0.104.0 replaced the flat ``phase: "BeginCombat"`` string with a tagged
    ``segment``: ``Phase`` (a whole phase — ``Combat`` / ``Beginning`` / ``Ending``),
    ``Step`` (one step — ``Upkeep`` / ``End`` …) or ``CreatedPhase`` (Obeka's
    "additional upkeep steps"), each carrying its name on ``data``. Both read to the
    same step-name kinds the ``extra_combats`` and extra-phase lanes key on.
    """
    seg = getattr(node, "segment", MISSING)
    data = getattr(seg, "data", None)
    if isinstance(data, str):
        name = data.lower()
        if tag_of(seg) == "Phase":
            return _ADDED_PHASE_KIND.get(name, name)
        return name
    return ""


def modify_cost_mode(static_node: TypedMirrorNode) -> str | None:
    """The ``mode`` of a static ability's ``ModifyCost`` (``"Reduce"`` / ``"Raise"`` /
    ``"Minimum"``), or ``None`` when the static is not a cost modifier.

    Phase models a cost modifier (CR 601.2f / 118.7) as a ``static_ability`` whose
    ``mode`` field is a ``{ModifyCost: S_ModifyCost}`` variant (the ``modifications``
    list is empty — the cost change rides ``mode``, not a P/T modification). The
    ``cost_reduction`` lane reads the inner ``S_ModifyCost.mode`` STRUCTURALLY to
    gate direction — a ``Raise`` tax (Thalia) is excluded without the live path's raw
    ``_COST_INCREASE`` screen. ``None`` for any non-``ModifyCost`` static. A
    granted mode reads through :func:`added_static_mode`.
    """
    mode = getattr(_mode_carrier(static_node), "mode", MISSING)
    if isinstance(mode, MirrorVariant) and mode.key == "ModifyCost":
        inner_mode = getattr(mode.inner, "mode", None)
        return inner_mode if isinstance(inner_mode, str) else None
    return None


# Dynamically-bound player-reference tags a ``GiveControl.recipient`` carries
# that :func:`_scope_from_player_node` doesn't resolve (that resolver is
# shared by 13 OTHER call sites — a corpus-wide behavior change is out of
# THIS key's scope, so the mapping is local to :func:`control_recipient_scope`
# only). All three are "that player" back-references bound by the ability's
# OWN context, never "you" — CR 110.2 lets control pass to any other player:
#   * ``ScopedPlayer`` — "each player's upkeep, THAT PLAYER gains control"
#     (Alexios, Risky Move's hot-potato cycle) — symmetric, "each".
#   * ``TriggeringPlayer`` — "whenever X deals damage to/is triggered by A
#     PLAYER, THAT PLAYER gains control" (Blim, Drooling Ogre, Kain) — the
#     triggering player is context-dependent, "any".
#   * ``ParentTargetController`` — "choose a/another player. THAT PLAYER
#     gains control" (Discerning Financier, Goblin Festival) — the chosen
#     player, "any".
_DONATE_RECIPIENT_SCOPES: dict[str, str] = {
    "ScopedPlayer": "each",
    "TriggeringPlayer": "any",
    "ParentTargetController": "any",
}


def control_recipient_scope(node: TypedMirrorNode) -> str | None:
    """The scope of a control-change effect's ``recipient`` (who GAINS control), or
    ``None`` when the node carries no recipient.

    A ``GiveControl`` (CR 110.2) hands a permanent YOU control to ``recipient`` — a
    targeted player (``Player`` → ``"any"`` — Donate, Bazaar Trader), an explicit
    opponent (``Typed controller=Opponent`` → ``"opponents"`` — Harmless Offering),
    or a dynamically-bound "that player" back-reference (:data:`_DONATE_RECIPIENT_
    SCOPES`). The ``donate_makers`` give-away gate (checklist #2) reads the
    ``recipient`` node directly — NOT :func:`explicit_recipient_scope`, which reads
    the donated permanent's own ``target`` filter first and mis-returns ``"you"``.
    Reading the recipient SPECIFICALLY isolates the beneficiary the OLD lossy IR
    dropped.
    """
    rcp = getattr(node, "recipient", MISSING)
    if not _present(rcp):
        return None
    t = tag_of(rcp)
    if t in _DONATE_RECIPIENT_SCOPES:
        return _DONATE_RECIPIENT_SCOPES[t]
    return _scope_from_player_node(rcp)


def counter_kind(node: TypedMirrorNode) -> str:
    """The ``counter_type`` of a counter-placing effect (``"P1P1"`` / ``"Loyalty"`` /
    ``"Oil"`` …), normalized to a string (``""`` when absent).

    The discriminator that keeps a +1/+1 placement (``plus_one_makers``) apart from
    loyalty / oil / shield / charge placements (their own lanes). CR 122.1.
    """
    ck = getattr(node, "counter_type", MISSING)
    return ck if isinstance(ck, str) else ""


def chosen_x_sign(node: TypedMirrorNode, field: str = "amount") -> int | None:
    """``1`` / ``-1`` when an effect's ``field`` is the X its own spell or
    ability was cast or activated with, as phase leaves it — an amount or count
    that refers to the variable X ("~ deals X damage"), a power or toughness of
    "X" or "-X" ("gets -X/+X") — else ``None``: a fixed number, a count of
    something, X doubled or halved. CR 107.3a: the controller chooses X as they
    cast or activate. An X the card's own text defines ("where X is …") is a
    different quantity where phase resolves it; a caller holds this read to a
    spell whose X was announced. The X paid for a permanent's spell, which its
    enters ability reads (CR 107.3m), is ``ref_qty_tag``'s ``CostXPaid``."""
    amount = getattr(node, field, MISSING)
    if not _present(amount):
        return None
    if tag_of(amount) == "Quantity":  # a power / toughness wrapping a quantity
        amount = getattr(amount, "value", None)
    if tag_of(amount) == "Ref":
        qty = getattr(amount, "qty", None)
        named_x = tag_of(qty) == "Variable" and getattr(qty, "name", None) == "X"
        return 1 if named_x else None
    if tag_of(amount) == "Variable":
        return {"X": 1, "-X": -1}.get(getattr(amount, "value", None))
    return None


def amount_is_scaling(node: TypedMirrorNode, field: str = "amount") -> bool:
    """Whether an effect's ``field`` (``amount`` / ``count``) is a DYNAMIC quantity.

    A ``Fixed`` value is a constant magnitude; anything else (``Ref`` over a
    devotion / power / object-count / multiply) scales with the board — the
    "significant engine" signal a one-shot fixed rider lacks (Dark Confidant's
    lose-life-equal-to-mana-value vs Infernal Grasp's fixed "lose 2 life").
    """
    q = getattr(node, field, MISSING)
    if not _present(q):
        return False
    return tag_of(q) not in ("Fixed", None)


def amount_factor(node: TypedMirrorNode, field: str = "amount") -> int:
    """The fixed magnitude of an effect's ``field`` (``1`` when dynamic/absent).

    The acceleration / upkeep-bleed gates read it (Sol Ring's ``{C}{C}`` count 2,
    a recurring upkeep loss ≥ 2). A dynamic quantity returns ``1`` (its magnitude
    is read via :func:`amount_is_scaling` instead).
    """
    q = getattr(node, field, MISSING)
    if _present(q) and tag_of(q) == "Fixed":
        v = getattr(q, "value", None)
        if isinstance(v, int):
            return v
    return 1


def has_fixed_count(node: TypedMirrorNode, field: str = "amount") -> bool:
    """Whether ``field`` is EXPLICITLY present and tagged ``Fixed`` — the
    presence check :func:`amount_factor`/:func:`amount_is_scaling`
    deliberately don't make (both fold "field absent" into the same
    default their genuine-``Fixed(1)`` case returns: ``amount_factor``
    defaults to ``1``, ``amount_is_scaling`` defaults to ``False`` — the
    same numbers a real ``Fixed(1)`` produces). That conflation is
    harmless for the acceleration/upkeep-bleed callers (an absent count
    correctly reads as "no extra magnitude"), but a gate that needs to
    tell "genuinely draws exactly one card" (Illusion of Choice's typed
    ``Draw`` with ``count=Fixed(1)``) apart from "an Unimplemented
    residue with NO count field at all" (Arcane Endeavor's "Draw cards
    equal to that result" — a die-roll-computed amount phase's grammar
    never structures, recovered via ``recovery.py``'s ``"draw"`` ALLOWLIST
    row with no count of its own) needs the field's PRESENCE, not just its
    resolved magnitude — see :func:`mtg_utils._deck_forge.crosswalk_
    signals._cantrip`, whose "draws exactly one card" gate this closes.
    """
    q = getattr(node, field, MISSING)
    return _present(q) and tag_of(q) == "Fixed"


#: The effects whose fixed number a trigger multiplier multiplies: damage, life
#: gained, tokens made, cards drawn — tag → the field holding the number.
_MULTIPLIABLE_FIELDS: dict[str, str] = {
    "LoseLife": "amount",
    "DealDamage": "amount",
    "DamageEachPlayer": "amount",
    "DamageAll": "amount",
    "GainLife": "amount",
    "Token": "count",
    "Draw": "count",
}


class FixedAmount(NamedTuple):
    """The first fixed number an ability yields (:func:`fixed_amount`): ``value``,
    and ``per_opponent`` when it is damage or life loss dealt to each opponent."""

    value: int
    per_opponent: bool


def fixed_amount(unit: AbilityUnit) -> FixedAmount | None:
    """The first fixed damage, life loss dealt to opponents, life gain, token or card
    count an ability yields (:func:`has_fixed_count` + :func:`amount_factor`), or
    ``None``. Kokusho's "each opponent loses 5 life" is 5 per opponent. An amount that
    scales — "gain life equal to the life lost this way" (Kokusho), "tokens equal
    to its power" — isn't a fixed number. Damage that reaches each opponent
    (:func:`effect_player_reach`) is marked, so a caller can count it per opponent
    (Purphoros, God of the Forge's 2)."""
    for concept in unit.effects:
        node = concept.node
        tag = tag_of(node) or ""
        field = _MULTIPLIABLE_FIELDS.get(tag)
        if field is None or not has_fixed_count(node, field):
            continue
        reach = effect_player_reach(unit.node, node)
        per_opponent = reach in ("opponents", "per_opponent")
        if tag == "LoseLife" and not (per_opponent or reach == "target"):
            continue  # your own life payment (Phyrexian Arena) is no yield
        if tag not in DAMAGE_EFFECT_TAGS and tag != "LoseLife":
            per_opponent = False
        return FixedAmount(amount_factor(node, field), per_opponent)
    return None


def pump_is_negative(node: TypedMirrorNode) -> bool:
    """Whether a ``Pump`` / ``PumpAll`` effect is a SHRINK (CR 613.4c) — a negative
    fixed ``power`` or ``toughness`` (Bile Blight's -3/-3, a -X/-X mass shrink).

    The ``Pump`` effect carries ``power`` / ``toughness`` as ``Fixed`` sub-nodes
    (distinct from the static ``AddPower`` mod's plain-int ``value``); a negative
    value is a debuff (CR 613.4c), a positive one a buff (an anthem). A dynamic /
    variable amount is NOT read here (it has no fixed sign to gate on).
    """
    for fname in ("power", "toughness"):
        sub = getattr(node, fname, MISSING)
        if _present(sub) and tag_of(sub) == "Fixed":
            v = getattr(sub, "value", None)
            if isinstance(v, int) and v < 0:
                return True
    return False


def negative_pt_field(node: TypedMirrorNode, field: str) -> bool:
    """Whether a Pump-style node's P/T ``field`` (``toughness``) is NEGATIVE —
    a shrink's lethality tell (CR 704.5f: a creature with toughness 0 or less
    dies; a "-2/-0" power dip never kills). Reads THREE shapes phase emits for a
    shrink: ``Fixed N`` (Languish's "-4/-4", Drown in Sorrow's "-2/-2" — the
    literal magnitude); ``Variable "-X"`` (Toxic Deluge's "-X/-X" — the
    magnitude is unknown at parse time, but the Variable's own string carries
    the sign); and ``Quantity`` wrapping a ``Multiply`` whose OUTERMOST
    ``factor`` is negative (Cloudkill / Mutilate / Olivia's Wrath's mass "-X/-X
    where X is <count>", Death Wind / Nightmarish End / Flunk's single-target
    kill class — a genuinely negative sign whatever the inner expression, since
    every corpus ``inner`` resolves a non-negative count; Flunk's clamp under a
    second ``Multiply(-1, ...)`` only floors the count at 0, it never flips the
    outer sign). Reading only the outermost factor is deliberately shallow: no
    corpus card double-negates via nested ``Multiply`` factors."""
    p = getattr(node, field, None)
    tag = tag_of(p)
    if tag == "Fixed":
        v = getattr(p, "value", None)
        return isinstance(v, int) and v < 0
    if tag == "Quantity":
        val = getattr(p, "value", None)
        if tag_of(val) == "Multiply":
            factor = getattr(val, "factor", None)
            if isinstance(factor, int) and factor < 0:
                return True
    if tag == "Variable":
        v = getattr(p, "value", None)
        return isinstance(v, str) and v.strip().startswith("-")
    return False


def pump_raises(node: TypedMirrorNode) -> bool:
    """Whether a ``Pump`` / ``PumpAll`` effect raises power or toughness: a
    field that is there, isn't negative (:func:`negative_pt_field`, every shape
    phase writes a shrink in) and isn't a fixed zero. "+1/-2" raises (Cave
    People); "-1/-1" and "-1/-0" don't, nor does "-1/-1 for each creature
    blocking it beyond the first" (Jungle Wurm's negative ``Multiply``). The
    effect-side twin of ``max(pt_mod_signs(static)) > 0``."""
    for fname in ("power", "toughness"):
        sub = getattr(node, fname, MISSING)
        if not _present(sub) or negative_pt_field(node, fname):
            continue
        if tag_of(sub) == "Fixed" and not getattr(sub, "value", 0):
            continue
        return True
    return False


def mod_value(node: TypedMirrorNode) -> int | None:
    """The plain-int ``value`` of a static P/T modification (``AddPower`` /
    ``SetToughness`` …), or ``None`` when absent/dynamic.

    The static mods carry a bare-int ``value`` (Glorious Anthem's +1, Humility's
    set-to-1), unlike the ``Pump`` effect's ``Fixed``-wrapped ``power``/``toughness``.
    The base-P/T-shrink debuff gate (a SET ≤ 2 on opponents/symmetric) reads it.
    """
    v = getattr(node, "value", MISSING)
    return v if isinstance(v, int) else None


# Cost component tags that constitute a self life-payment (CR 118.8) — "Pay N life".
_PAYLIFE_COST_TAGS: frozenset[str] = frozenset({"PayLife"})


#: The effects by which an ability of yours costs you life: damage dealt to
#: you, life you lose.
_HARM_EFFECTS = frozenset({"DealDamage", "LoseLife"})


def harm_to_you(unit: AbilityUnit) -> int | None:
    """The life one use of an ability of yours costs you: the life paid in its
    cost (Mana Confluence's 1) plus the fixed damage it deals to you and the
    life it makes you lose (a pain land's 1, Tarnished Citadel's 3); a trigger
    unit counts its effects only (City of Brass's "whenever this land becomes
    tapped, it deals 1 damage to you"). ``None`` when one of those amounts is not
    a fixed number."""
    total = 0
    cost = getattr(unit.node, "cost", None)
    for leaf in iter_cost_leaves(cost) if unit.origin == "ability" else ():
        if tag_of(leaf) == "PayLife":
            value = _fixed_count(getattr(leaf, "amount", None))
            if value is None:
                return None
            total += value
    for concept in unit.effects:
        node = concept.node
        if tag_of(node) not in _HARM_EFFECTS:
            continue
        if tag_of(getattr(node, "target", None)) != "Controller":
            continue
        value = _fixed_count(getattr(node, "amount", None))
        if value is None:
            return None
        total += value
    return total


def cost_has_paylife(node: object, *, depth: int = 0) -> bool:
    """Whether an activation-cost node pays life (CR 118.8), recursing ``Composite``.

    Phase nests a ``Pay N life`` cost as a ``PayLife`` node, often inside a
    ``Composite`` cost (mana + life — Erebos's ``{1}{B}, Pay 2 life``). The
    lifeloss-maker cost arm reads it through the composite the single top-level
    cost-concept decoration does not flatten.
    """
    if depth > 8 or not isinstance(node, TypedMirrorNode):
        return False
    if tag_of(node) in _PAYLIFE_COST_TAGS:
        return True
    costs = getattr(node, "costs", MISSING)
    if _present(costs) and isinstance(costs, list):
        return any(cost_has_paylife(c, depth=depth + 1) for c in costs)
    return False


def damage_recipient_is_player(vt: object, *, aimed: bool = False) -> bool:
    """Whether a combat-damage TRIGGER's recipient (``valid_target``) is a PLAYER an
    aggressor reaches — an OPPONENT / generic / targeted player (CR 510.1c).

    The ``combat_damage_to_opp`` gate. A ``Player`` / planeswalker / opponent / generic
    targeted player IS a reachable player; a ``Typed`` filter naming ``Creature`` (or
    any core type that is not Player/Planeswalker) is a CREATURE recipient (Ohran
    Viper's first trigger → the to-creature lane). A ``Controller`` / ``You`` /
    ``SelfRef`` recipient is "deals combat damage to YOU" — a DEFENSIVE trigger
    (Contested War Zone, Norn's Decree; phase also MISLABELS some "to a player"
    triggers as ``Controller``, a phase-parse bug the live path excludes too), NOT this
    aggressive lane. A bare ``Typed`` filter with no core type words (a controller-only
    reference — Coastal Piracy's "an opponent") IS a reachable player.

    ``aimed`` asks the narrower question of a damage EFFECT's target (the reach
    read, :func:`reach_amount`): can the effect be pointed at a player? A
    ``ParentTarget`` / ``Target`` is "that creature" an earlier clause targeted
    (Abyssal Hunter's tapped creature), and a planeswalker arm is not a player
    (Bite Down's "creature or planeswalker"); "target player" (``TargetPlayer``)
    is one.
    """
    t = tag_of(vt)
    back_reference = t in ("Target", "ParentTarget")
    if aimed and back_reference:
        return False
    if (
        t in OPPONENT_ACTOR_TAGS
        or t in _EACH_ACTOR_TAGS
        or t in ("Player", "Any")
        or back_reference
        or (aimed and t == "TargetPlayer")
    ):
        return True
    if t == "Typed":
        ctrl = getattr(vt, "controller", None)
        if ctrl == "You":
            return False
        cores = filter_core_types(vt)
        if not cores:
            return True
        return "Player" in cores or (not aimed and "Planeswalker" in cores)
    if t == "Or":
        # ADR-0038 W3 batch 2 unit 6: "deals combat damage to a player or
        # planeswalker/battle" (Flitterwing Nuisance, Zurgo and Ojutai)
        # reaches a player in the Player branch even though the OTHER
        # branch is object-typed; ANY reachable branch is enough.
        return any(
            damage_recipient_is_player(f, aimed=aimed)
            for f in getattr(vt, "filters", ()) or ()
        )
    return False


# Static-restriction modes that force a creature to be blocked (CR 509.1c lure).
_LURE_MODES: frozenset[str] = frozenset({"MustBeBlocked", "MustBeBlockedByAll"})


def permission_tag(node: TypedMirrorNode) -> str | None:
    """The tag of a ``GrantCastingPermission`` effect's ``permission`` sub-node.

    Phase models "you may play those cards" / plot as a ``GrantCastingPermission``
    effect carrying a ``permission`` node — ``PlayFromExile`` (impulse exile-and-
    play — Act on Impulse, Abbot of Keral Keep) or ``Plotted`` (CR 702.170 plot —
    Aloe Alchemist). The cast-from-exile lane reads that tag STRUCTURALLY (the live
    path kept a byte-identical word-mirror; this is the fidelity gain of batch 5).
    """
    return tag_of(getattr(node, "permission", None))


# Condition-wrapper fields that nest an inner condition (CR boolean glue):
# ``Not`` carries ``condition``; ``ConditionInstead`` carries ``inner``; an
# ``And`` / ``Or`` of conditions carries ``conditions``. Walked so a leaf
# condition tag (``IsMonarch`` …) buried under a wrapper still surfaces.
_CONDITION_INNER_FIELDS = ("inner", "condition", "conditions")
# Ability-wrapper fields a ``condition`` can hang off, recursively: a trigger's
# ``execute`` Spell, a sequential ``sub_ability``, a nested ``effect``, modal
# ``mode_abilities`` arms, a ``GenericEffect``'s ``static_abilities``.
_CONDITION_CARRIER_FIELDS = ("effect", "sub_ability", "execute")


def _walk_condition_subtree(cond: object, depth: int, seen: set[int]) -> Iterator[str]:
    """Yield every condition-node tag reachable from one ``condition`` value."""
    if depth > 20 or not isinstance(cond, TypedMirrorNode) or id(cond) in seen:
        return
    seen.add(id(cond))
    t = tag_of(cond)
    if t is not None:
        yield t
    for fname in _CONDITION_INNER_FIELDS:
        child = getattr(cond, fname, MISSING)
        if isinstance(child, TypedMirrorNode):
            yield from _walk_condition_subtree(child, depth + 1, seen)
        elif _present(child) and isinstance(child, list):
            for c in child:
                yield from _walk_condition_subtree(c, depth + 1, seen)


def _walk_unit_conditions(node: object, depth: int, seen: set[int]) -> Iterator[str]:
    """Yield condition-node tags from every ``condition`` field under one unit node.

    Descends the ability-wrapper chain (``effect`` / ``sub_ability`` / ``execute``
    / ``mode_abilities`` / nested ``static_abilities``) so a condition on a
    trigger's ``execute`` Spell (Court of Ambition, Sauron) or a continuous
    ability (Gloom Stalker, Nadaar) surfaces alongside one on the wrapper itself
    (Brimstone Vandal, Imoen). Cycle-safe (id-set + depth cap).
    """
    if depth > 40 or not isinstance(node, TypedMirrorNode) or id(node) in seen:
        return
    seen.add(id(node))
    cond = getattr(node, "condition", MISSING)
    if isinstance(cond, TypedMirrorNode):
        yield from _walk_condition_subtree(cond, 0, set())
    for fname in (*_CONDITION_CARRIER_FIELDS, "mode_abilities", "static_abilities"):
        child = getattr(node, fname, MISSING)
        if isinstance(child, TypedMirrorNode):
            yield from _walk_unit_conditions(child, depth + 1, seen)
        elif _present(child) and isinstance(child, list):
            for m in child:
                yield from _walk_unit_conditions(m, depth + 1, seen)


def condition_tags(tree: ConceptTree) -> frozenset[str]:
    """Every condition-node tag present anywhere on the card (whole-card scan).

    The additive primitive the batch-5 ``*_matters`` lanes read: a payoff GATED on
    a designation/state (``IsMonarch`` / ``CompletedADungeon`` / ``IsInitiative`` /
    ``IsRingBearer`` …) carries a typed ``condition`` node the crosswalk's
    effect/cost/static decoration does not surface. These leaf tags are unique to
    conditions (no effect shares the name), so a tag-membership scan is precise.
    """
    out: set[str] = set()
    for unit in tree.units:
        out.update(_walk_unit_conditions(unit.node, 0, set()))
    return frozenset(out)


def node_lure_mode(node: object) -> bool:
    """Whether a typed node carries a "must be blocked" lure mode (CR 509.1c).

    Phase encodes Lure as a static ability whose ``mode`` is ``MustBeBlockedByAll``,
    conferred via an ``AddStaticMode`` modification carrying the same ``mode``. Either
    surface marks the all-creatures-must-block requirement the lure lane reads (a
    single-creature ``ForceBlock`` — Academic Dispute — is a narrower provoke-style
    effect, NOT this lane).
    """
    if not isinstance(node, TypedMirrorNode):
        return False
    mode = getattr(node, "mode", None)
    return isinstance(mode, str) and mode in _LURE_MODES


# ── Batch-8 typed accessors (removal / card-flow / library-top cluster) ──────


def added_static_mode(mod: object) -> object | None:
    """The node carrying the static MODE a modification hands the object it
    lands on, or ``None`` when it hands none: an ``AddStaticMode`` (the mode is
    its own), or a ``GrantStaticAbility`` whose granted static is about that
    object (``affected: SelfRef``) — the whole definition, with what it carries
    beside the mode (its ``active_zones``, ``description``, ``condition``,
    ``origin``: a resolving spell's or ability's own continuous effect).
    Phase v0.133.0 writes a quoted static ("gains 'This creature
    can't block'", "Enchanted land has 'Untap this land during each other
    player's untap step'") that second way, where it collapsed one with no
    condition and no modifications to ``AddStaticMode`` before (phase #11286).
    The one accessor every read of a granted mode goes through, so both forms
    read alike; :func:`static_mode_tag` and :func:`static_mode_field` look
    through it. A granted static about other objects ("Equipped creature has
    'Other creatures you control get +1/+1'") hands this object no mode."""
    tag = tag_of(mod)
    if tag == "AddStaticMode":
        return mod
    if tag == "GrantStaticAbility":
        definition = getattr(mod, "definition", None)
        if tag_of(getattr(definition, "affected", None)) == "SelfRef":
            return definition
    return None


def _mode_carrier(node: object) -> object:
    """``node``, or the granted static a ``GrantStaticAbility`` carries
    (:func:`added_static_mode`), whose ``mode`` is the one read."""
    if tag_of(node) == "GrantStaticAbility":
        return added_static_mode(node)
    return node


def static_mode_tag(node: object) -> str | None:
    """The MODE discriminator of a static ability (CR 604.3), across shapes.

    Phase's static ``mode`` is a plain string for the common forms
    (``"Continuous"`` / ``"MayLookAtTopOfLibrary"``) and a variant wrapper for
    the parameterized ones (``{TopOfLibraryCastPermission: …}`` — Bolas's
    Citadel, Future Sight; ``{ModifyCost: …}`` — the cost_reduction seam). The
    play_from_top lane reads the variant KEY so the ongoing top-play permission
    is a pure typed read (the live path needed a recovered ``from:library``
    zone marker). A modification's mode is read through
    :func:`added_static_mode`: an ``AddStaticMode``'s own, or a whole granted
    static's.
    """
    mode = getattr(_mode_carrier(node), "mode", MISSING)
    if isinstance(mode, str):
        return mode
    if isinstance(mode, MirrorVariant):
        return mode.key
    if isinstance(mode, TypedMirrorNode):
        return tag_of(mode)
    return None


def mana_replacement_multiplier(node: TypedMirrorNode) -> int:
    """The ``Multiply`` factor of a ``ProduceMana`` replacement's
    ``mana_modification`` (CR 106.4 / 614.1) — Mana Reflection x2, Virtue of
    Strength x3. ``0`` when the node is not a mana-multiplier replacement, so
    the mana_amplifier lane can gate on ``>= 2``.
    """
    mm = getattr(node, "mana_modification", MISSING)
    if _present(mm) and tag_of(mm) == "Multiply":
        f = getattr(mm, "factor", None)
        return f if isinstance(f, int) else 2
    return 0


class ProducedAmount(NamedTuple):
    """How much one ``Mana`` effect adds (CR 106.3: the effect "instructs a
    player to add that mana")."""

    #: The fixed number: Sol Ring's {C}{C} is 2, Dark Ritual's {B}{B}{B} 3.
    #: ``None`` where it is counted off the board or X.
    amount: int | None
    #: Whether it scales with a count of something: Gaea's Cradle's creatures,
    #: Everflowing Chalice's charge counters.
    counted: bool
    #: Whether the count is of counters on the card itself, one mana each
    #: (Everflowing Chalice's "{C} for each charge counter on this artifact").
    per_own_counter: bool = False


def produced_amount(node: object) -> ProducedAmount:
    """How much a ``Mana`` effect adds: a ``Fixed`` count, a colours list's
    length (Dark Ritual's three Blacks), ``Mixed``'s colours plus colorless; a
    ``Ref`` count (a creature count, X) or a colours-among-permanents count is
    counted, with no number; a choice among fixed combinations is one
    combination's size. An effect with no ``produced`` adds nothing.

    The ramp job read's amount (``job_quality.ramp._mana_amount``) is this
    read: it once read every ``ChoiceAmongCombinations`` as 1, and since this
    read it is the combination's size — 2 for the filter lands (Cascade Bluffs)
    and for Firemind Vessel, Component Pouch, Interplanar Beacon, Cadaverous
    Bloom and Guild Globe, 4 for Open the Omenpaths."""
    p = getattr(node, "produced", None)
    if not _present(p):
        return ProducedAmount(amount=0, counted=False)
    cnt = getattr(p, "count", None)
    if _present(cnt):
        if tag_of(cnt) == "Fixed":
            v = getattr(cnt, "value", None)
            return ProducedAmount(amount=v if isinstance(v, int) else 1, counted=False)
        qty = getattr(cnt, "qty", None)
        own = tag_of(qty) == "CountersOn" and tag_of(getattr(qty, "scope", None)) == (
            "Source"
        )
        return ProducedAmount(amount=None, counted=True, per_own_counter=own)
    if tag_of(p) == "Mixed":
        cl = getattr(p, "colorless_count", 0)
        colors = getattr(p, "colors", None) or []
        return ProducedAmount(
            amount=len(colors) + (cl if isinstance(cl, int) else 0), counted=False
        )
    colors = getattr(p, "colors", None)
    if isinstance(colors, list) and colors:
        return ProducedAmount(amount=len(colors), counted=False)
    options = getattr(p, "options", None)
    if tag_of(p) == "ChoiceAmongCombinations" and isinstance(options, list):
        # a filter land's "{U}{U}, {U}{R}, or {R}{R}" (Cascade Bluffs): each
        # option is one combination, all of one size
        sizes = {len(o) for o in options if isinstance(o, list)}
        if len(sizes) == 1:
            return ProducedAmount(amount=sizes.pop(), counted=False)
    if tag_of(p) == "DistinctColorsAmongPermanents":
        return ProducedAmount(amount=None, counted=True)
    return ProducedAmount(amount=1, counted=False)


def produced_contribution(node: TypedMirrorNode) -> str:
    """The ``contribution`` of a ``Mana`` effect's ``produced`` spec (CR 106.4).

    Phase marks the triggered "whenever you tap a <land> for mana, add an
    additional {B}" doublers (Crypt Ghast, Nirkana Revenant) with
    ``produced.contribution == "Additional"`` — the extra mana rides ON TOP of
    the tap's own production. ``""`` when absent (a plain producer).
    """
    p = getattr(node, "produced", MISSING)
    if not _present(p):
        return ""
    c = getattr(p, "contribution", MISSING)
    return c if isinstance(c, str) else ""


def counter_kind_any(node: TypedMirrorNode) -> str:
    """``counter_type`` normalized UPPER across BOTH phase shapes (CR 122.1).

    An EFFECT-side counter node carries a plain string kind (``"M1M1"`` /
    ``"fade"``); a COST-side ``RemoveCounter`` carries a tagged node —
    ``{OfType: "P1P1"}`` (Walking Ballista's remove-as-cost) or the kindless
    ``{Any}`` (Power Conduit) → ``"ANY"``. ``""`` when absent. The
    counter_manipulation lane routes by the normalized kind.
    """
    ck = getattr(node, "counter_type", MISSING)
    if isinstance(ck, str):
        return ck.upper()
    if isinstance(ck, TypedMirrorNode):
        t = tag_of(ck)
        if t == "OfType":
            data = getattr(ck, "data", None)
            return data.upper() if isinstance(data, str) else ""
        return (t or "").upper()
    return ""


def iter_cost_leaves(node: object, *, depth: int = 0) -> Iterator[TypedMirrorNode]:
    """Leaf cost nodes of an activation cost, recursing ``Composite`` /
    ``OneOf`` ``costs`` lists (the same nesting :func:`cost_has_paylife`
    walks). A ``{B}, Remove a -1/-1 counter from ~:`` composite (Carnifex
    Demon) yields its ``Mana`` AND ``RemoveCounter`` leaves; a bare cost
    yields itself.
    """
    if depth > 8 or not isinstance(node, TypedMirrorNode):
        return
    costs = getattr(node, "costs", MISSING)
    if _present(costs) and isinstance(costs, list):
        for c in costs:
            yield from iter_cost_leaves(c, depth=depth + 1)
        return
    yield node


def self_graveyard_fills(unit: AbilityUnit) -> tuple[TypedMirrorNode, ...]:
    """The nodes of one unit that put your own cards into your graveyard
    without a ``Mill`` effect: the shapes the graveyard lane's effect walk
    can't see.

    * a ``Surveil`` action anywhere under the unit, a granted ability's
      included (Tocasia's "{T}: Surveil 1"). CR 701.25a: to surveil N is to
      look at the top N cards of *your* library and put any number of them
      into your graveyard, so phase's ``Controller`` target (or none) is the
      only reading.
    * a ``ManifestDread`` action: CR 701.62a looks at the top two cards of
      your library, manifests one and puts the other into your graveyard.
    * a ``Mill`` leaf of a cost the unit's controller pays
      (:func:`controller_paid_cost_leaves`): the unit's own activation cost
      (Millikin's "{T}, Mill a card:"), a granted ability's cost, a spell's
      merged additional cost (``unit.costs``), or a "you may pay" cost. A
      milled card goes from the top of that player's library into their
      graveyard (CR 701.17a); counting a mill paid as a cost as filling your
      graveyard is this read's decision. A tax is left out: Deep Spawn's
      "sacrifice ~ unless you mill two cards" and Masticore's "unless you
      discard a card" are payments to keep the permanent, not an engine a
      deck builds on (Dan's upkeep-payment verdict). A cost another player
      pays mills *their* library, so it is skipped.
    * a ``Discard`` leaf of such a cost: "{G}, {T}, Discard a creature card:"
      (Fauna Shaman), "Discard your hand, Sacrifice ~:" (Lion's Eye
      Diamond). CR 701.9a: to discard a card is to move it from its owner's
      hand to that player's graveyard. Two leaves are left out, as
      ``discard_outlet`` leaves them out: a random discard (CR 701.9b — the
      card isn't yours to choose) and a ``self_ref`` "Discard this card"
      (cycling and channel fodder, not a graveyard engine).
    """
    out: dict[int, TypedMirrorNode] = {}
    for n in unit.iter_typed():
        if tag_of(n) not in ("Surveil", "ManifestDread") or acted_by_opponents(unit, n):
            # Another player's surveil or manifest dread fills their own
            # graveyard ("the exiled card's owner manifests dread" —
            # Unidentified Hovership).
            continue
        if tag_of(n) == "Surveil":
            if tag_of(getattr(n, "target", None)) in (None, "Controller"):
                out[id(n)] = n
        else:
            out[id(n)] = n
    for leaf, how in controller_paid_cost_leaves(unit):
        if how != "tax" and (
            tag_of(leaf) == "Mill" or is_self_discard_cost(leaf, random=False)
        ):
            out[id(leaf)] = leaf
    return tuple(out.values())


# The MAX/MIN-over-a-population quantity node, across phase shapes. Through
# v0.45.0 phase emitted ``Aggregate{function, property, filter}``; the v0.65.0
# "opponent controlled count extrema" rework (#7967) reified it as
# ``PropertyAggregate{function, property, source}`` where ``source`` is either
# ``Objects{filter}`` (the same filtered population, one level deeper — 245
# corpus nodes at v0.66.0) or ``TrackedSet{id}`` (an aggregate over an earlier
# effect's tracked objects, no filter at all — 25 nodes). Every reader that
# used to test ``tag_of(qty) == "Aggregate"`` and read ``qty.filter`` goes
# through this pair so the rename lands in ONE place.
AGGREGATE_QTY_TAGS: frozenset[str] = frozenset({"Aggregate", "PropertyAggregate"})


def aggregate_filter(qty: object) -> object | None:
    """The population filter of an ``Aggregate`` / ``PropertyAggregate`` qty
    node (Monstrous Onslaught's "greatest power among creatures you control"),
    or ``None`` when ``qty`` is neither, or aggregates a ``TrackedSet`` rather
    than a filtered population. CR 107.3."""
    t = tag_of(qty)
    if t == "Aggregate":
        filt = getattr(qty, "filter", MISSING)
        return filt if _present(filt) else None
    if t == "PropertyAggregate":
        source = getattr(qty, "source", MISSING)
        if tag_of(source) == "Objects":
            filt = getattr(source, "filter", MISSING)
            return filt if _present(filt) else None
    return None


def ref_qty_tag(node: TypedMirrorNode, field: str) -> str | None:
    """The qty-node discriminator tag of a ``Ref``-wrapped ``field``, or
    ``None`` when the field is absent / not a ``Ref``.

    The scaling-count lanes (draw_for_each / scaling_pump / count_anthem) read
    the tag to tell a board-count scaler (``ObjectCount`` — Shamanic
    Revelation, Craterhoof) from a bare X-spell (``Variable`` — Braingeyser,
    CR 107.3).
    """
    q = getattr(node, field, MISSING)
    if _present(q) and tag_of(q) == "Ref":
        qty = getattr(q, "qty", None)
        return tag_of(qty)
    return None


def ref_count_qty(node: TypedMirrorNode, field: str) -> str | None:
    """The board-count qty tag of a ``Ref`` value, unwrapping a ``Multiply``.

    A dynamic P/T modification can hide its counted-object ``Ref`` under a
    ``Multiply`` scalar: "gets +2/+2 for each Aura attached to it" projects
    ``Multiply(factor=2, inner=Ref(ObjectCount(...)))`` (Champion of the Flame,
    Auramancer's Guise). :func:`ref_qty_tag` reads only a bare ``Ref``; this
    variant unwraps the scalar first so the scaling-pump read reaches the count.
    ``None`` when ``field`` is not a (possibly scaled) ``Ref``.
    """
    q = getattr(node, field, MISSING)
    if _present(q) and tag_of(q) == "Multiply":
        q = getattr(q, "inner", None)
    if _present(q) and tag_of(q) == "Ref":
        return tag_of(getattr(q, "qty", None))
    return None


def ref_count_filter(node: object, field: str) -> object | None:
    """The counted-object filter inside a (``Multiply``-wrapped) ``Ref`` →
    ``ObjectCount`` value at ``node.field``, or ``None``.

    The voltron read of a dynamic self-pump ("+X/+X for each Aura/Equipment
    attached to it" — Champion of the Flame) needs the ``AttachedToRecipient``
    ``ObjectCount`` filter, which the value's ``Multiply`` scalar hides from
    :func:`effect_filter` / :func:`count_operand_filter`. Returns ``None``
    unless the value resolves to a ``Ref`` over an ``ObjectCount``.
    """
    q = getattr(node, field, MISSING)
    if _present(q) and tag_of(q) == "Multiply":
        q = getattr(q, "inner", None)
    if _present(q) and tag_of(q) == "Ref":
        qty = getattr(q, "qty", None)
        if tag_of(qty) == "ObjectCount":
            return getattr(qty, "filter", None)
    return None


# Effect-bearing child fields a node nests further effects through. Phase chains
# sequential siblings ("draw two cards, then discard two") via ``sub_ability``,
# wraps a delayed/granted effect in ``effect`` / ``execute`` (a replacement's
# ``execute``, Final Fortune's nested end-step loss), and branches modes through
# ``mode_abilities`` (Demonic Pact). A faithful unit aggregates them all — the same
# flattening the old projection's ``ab.effects`` did.
# ``chosen_pile_effect`` / ``unchosen_pile_effect``: phase v0.23.0's
# ``SeparateIntoPiles`` restructure (task #84) moved the Fact or Fiction
# family's per-pile outcomes (the chosen pile → hand, the rest → graveyard)
# out of the old ``sub_ability`` chain into these two dedicated
# ability-shaped fields — same flattening rationale, 6 carriers at the bump
# census (Fact or Fiction, Sphinx of Clear Skies, Sphinx of Uthuun, Unesh,
# Boneyard Parley, Make an Example).
# ``else_ability``: phase v0.94.0's "Otherwise, …" branch of a conditional
# (Bogardan Phoenix's "Otherwise, return it to the battlefield"; Sphinx
# Sovereign's "Otherwise, each opponent loses 3 life") — one of the two
# outcomes the ability can have, so a faithful unit aggregates it too.
# ``win_effect`` / ``lose_effect``: a ``FlipCoins`` outcome — The
# Gold Saucer's Treasure, Invert Polarity's theft or counter, Winter Sky's sweep.
# Like a die-roll row, each is one possible outcome; the walk skips an outcome
# that is the card's own drawback (:func:`is_own_drawback`).
# ``replacement_effect``: what a ``CreateDrawReplacement`` does in place of your
# next draw (the Words cycle, typed since phase v0.131.0 — "The next time you
# would draw a card this turn, each opponent discards a card instead", Words of
# Waste, CR 614.1a): the ability's payoff, under its own ``player_scope``.
#: A coin flip's outcomes, the win and then the loss (CR 705.2 defines
#: winning and losing a flip; reading the win first is the read's own
#: decision).
FLIP_OUTCOME_FIELDS = ("win_effect", "lose_effect")
_EFFECT_CHILD_FIELDS = (
    "effect",
    "sub_ability",
    "execute",
    "chosen_pile_effect",
    "unchosen_pile_effect",
    "else_ability",
    "replacement_effect",
    *FLIP_OUTCOME_FIELDS,
)
# The LIST-valued branch fields, each entry one alternative outcome of the
# node that carries it: a modal ability's ``mode_abilities`` (Demonic Pact), a
# ``ChooseOneOf``'s ``branches`` (an unbulleted "X or Y" choice — Endling's "~
# gets +1/-1 or -1/+1", fabricate's counters or Servos), a ``Vote``'s
# ``per_choice_effect`` (Tyrant's Choice, CR 701.38a), and a ``RollDie``'s
# ``results`` table rows (Farideh's Fireball's d20, CR 706 — each row an
# untyped ``{min, max, effect}`` struct whose ``effect`` is the row's ability).
_EFFECT_LIST_FIELDS = ("mode_abilities", *BRANCH_LISTS.values())
# Every field a walk over an ability's effects descends, single and list alike.
EFFECT_WALK_FIELDS = (*_EFFECT_CHILD_FIELDS, *_EFFECT_LIST_FIELDS)
#: The old name, kept (:data:`EFFECT_WALK_FIELDS`).
_EFFECT_WALK_FIELDS = EFFECT_WALK_FIELDS


def effect_child_items(
    node: object, *, cast_by_you: bool = False, drawbacks: bool = False
) -> Iterator[tuple[str, int | None, object]]:
    """``(field, list index or None, child)`` for each child a walk over the card's
    OWN effects descends from ``node``: every "otherwise" branch, choice branch,
    vote outcome and die-roll row. (The certain trees leave out the branches the
    controller doesn't decide by pruning them from the records before load —
    ``_card_ir.branches.certain_records`` — so no walk needs to know.)

    A "sacrifice it unless you …" choice is always skipped, the choice and its
    "otherwise, sacrifice it" branch: champion's "sacrifice it unless you exile
    another [object] you control" (CR 702.72a — Changeling Hero, Mistbind
    Clique) is a drawback the controller pays to keep the card, so neither
    alternative is something the card does for them.

    ``drawbacks`` keeps a coin flip's outcome that is the card's own drawback
    (``is_own_drawback``: "If you lose the flip, counter target artifact spell
    you control" — Goblin Artisans) for a walk that reads drawbacks as facts
    (the counter links); every other walk leaves it."""
    tag = tag_of(node)
    for fname in _EFFECT_WALK_FIELDS:
        child = getattr(node, fname, MISSING)
        if fname == "else_ability" and is_self_sacrifice(child):
            continue
        if (
            not drawbacks
            and fname in FLIP_OUTCOME_FIELDS
            and is_own_drawback(child, node, cast_by_you=cast_by_you)
        ):
            continue
        if (
            fname == BRANCH_LISTS["ChooseOneOf"]
            and tag == "ChooseOneOf"
            and _present(child)
            and isinstance(child, list)
            and any(is_self_sacrifice(b) for b in child)
        ):
            continue
        if isinstance(child, TypedMirrorNode):
            yield fname, None, child
        elif _present(child) and isinstance(child, list):
            for i, m in enumerate(child):
                yield fname, i, m


#: phase's conditions of an "instead" sub-ability: where it holds, the
#: sub-ability and its own chain resolve in place of the instruction before
#: it, whose continuation phase hangs on the sub-ability's ``else_ability``
#: where the text has one ("Draw a card. If it entered from your library …,
#: draw two cards instead" — Fblthp, the Lost; "If this spell was kicked,
#: instead search …" — Aang's Journey).
INSTEAD_CONDITIONS: frozenset[str] = frozenset(
    {
        "ConditionInstead",
        "AdditionalCostPaidInstead",
        "CastVariantPaidInstead",
        "TargetHasKeywordInstead",
    }
)


class ExclusiveArm(NamedTuple):
    """One outcome of a set of exclusive outcomes of one ability that a walk
    from ``node`` down ``field`` enters (:func:`exclusive_arms`)."""

    #: The node the outcomes hang on: one group, its arms exclusive.
    group: object
    #: ``die`` (a results table's row, CR 706.3a), ``flip`` (a coin flip's
    #: win or loss, CR 705.2), ``vote`` (the choice that gets the most votes:
    #: will of the council's own text; CR 701.38a defines voting only),
    #: ``labels`` (friend or foe: no vote, CR 701.38c, the controller labels
    #: each player, each label its own outcome), ``random`` (a mode chosen at
    #: random), ``instead`` (an "instead" sub-ability and the instruction it
    #: replaces), ``otherwise`` (an "if" and its "otherwise"), ``if_not`` (an
    #: "if you don't" and the instruction whose doing it asks about).
    kind: str
    #: Which outcome: a die row's, vote choice's or mode's index; ``win_effect``
    #: / ``lose_effect``; ``taken`` (the arm its condition gives) or ``rest``.
    arm: str
    #: How many outcomes the group has.
    arms: int
    #: The outcome's chance by the rules, where the tree fixes it: a row of a
    #: plain d``N`` the faces it covers over ``N`` (CR 706.1a: "the die must
    #: have N equally likely outcomes"), a coin flip's win or loss a half
    #: each flip (CR 705.1: "equal likelihood that either side lands face
    #: up"), a mode chosen at random among ``arms`` its share; ``None``
    #: otherwise (a vote, a die with a modifier or more than one die, flips
    #: whose number the tree does not give, a condition).
    share: float | None
    #: For ``instead`` and ``otherwise``: whether the condition is its
    #: controller's own (:func:`condition_owned`, the read
    #: :func:`effect_condition_owned` is made of).
    own: bool = False
    #: How many times the group's outcome is drawn, each its own chance and
    #: the arm it gives resolving each time: several coin flips at once, a
    #: flip each (:func:`flip_count`: "For each flip you win, draw a card" —
    #: Yusri, Fortune's Flame); 1 for any other group.
    times: int = 1
    #: For ``instead``, ``otherwise`` and ``if_not``: whether the arm its
    #: condition gives is settled on every use the per-card numbers count —
    #: ``True`` always, ``False`` never, ``None`` a condition: a cast from the
    #: hand meets its condition or never does (:func:`cast_held`), and an "if
    #: you don't" after a free option of the controller's own is their choice
    #: of outcome, no condition (:func:`free_decline`: ``True``).
    held: bool | None = None
    #: For a coin flip: the outcomes the text gives that the walk enters no
    #: node for, so no instruction sits in them (:func:`flip_outcomes_missing`);
    #: ``()`` for every other group.
    missing: tuple[str, ...] = ()


def instead_kind(wrapper: object) -> str:
    """``instead`` for a sub-ability under an "instead" condition
    (:data:`INSTEAD_CONDITIONS`), ``if_not`` for one under an "if you don't"
    (phase's ``Not`` of ``EffectOutcome``: "If you didn't put a card into your
    hand this way, draw a card" — Inscribed Tablet), else ``""``."""
    cond = getattr(wrapper, "condition", None)
    tag = tag_of(cond)
    if tag in INSTEAD_CONDITIONS:
        return "instead"
    if tag == "Not" and tag_of(getattr(cond, "condition", None)) == "EffectOutcome":
        return "if_not"
    return ""


#: The old name, kept (:func:`instead_kind`).
_instead_kind = instead_kind


def starts_sentence(wrapper: object) -> bool:
    """Whether phase marks a sub-ability as a sentence after the one before it
    (``sub_link: SequentialSibling``): in an "instead"'s chain, where its
    replacement ends and what follows both arms begins ("It gets -4/-0 until
    end of turn instead if you control an outlaw. Draw a card." — Take the
    Fall's draw; Spirit Water Revival's "instead shuffle …, draw seven
    cards" carries no such mark). A heuristic: Aang's Journey's new sentence
    carries no mark (it reads right only because phase copies the
    continuation into ``else_ability``), and Burning Curiosity's both-arm
    instruction names "those cards", whose count depends on the arm."""
    return getattr(wrapper, "sub_link", None) == "SequentialSibling"


def _die_share(roll: object, row: object) -> float | None:
    """The chance of one row of a die's results table (CR 706.3a: "If the
    result was in this range"): the faces of one plain d``N`` it covers over
    ``N`` (CR 706.1a); ``None`` for a roll with a modifier (CR 706.2) or of
    more than one die."""
    sides = getattr(roll, "sides", None)
    count = getattr(roll, "count", None)
    modifier = getattr(roll, "modifier", MISSING)
    if not isinstance(sides, int) or sides <= 0 or _present(modifier):
        return None
    if tag_of(count) != "Fixed" or getattr(count, "value", None) != 1:
        return None
    lo, hi = getattr(row, "min", None), getattr(row, "max", None)
    if not isinstance(lo, int) or not isinstance(hi, int):
        return None
    return max(min(hi, sides) - max(lo, 1) + 1, 0) / sides


def flip_count(root: object, flip: object) -> int | None:
    """How many coins a coin flip under ``root`` flips at once, each flip won
    or lost at a half (CR 705.1): an ``Exactly`` fixed number; "Flip that
    many coins" after the ability's own choice of a number in a range
    (``Choose`` of a ``NumberRange``: Yusri, Fortune's Flame's 1 to 5) the
    most it can choose — a count the player chooses reads the best for the
    thing counted (the owner's ruling G12 of 2026-12-02: Yusri's five flips,
    the damage a lost flip deals a cost fact); ``None`` for flips until a
    loss and any other count."""
    flips = getattr(flip, "flips", None)
    if tag_of(flips) != "Exactly":
        return None
    count = getattr(flips, "count", None)
    if tag_of(count) == "Fixed":
        value = getattr(count, "value", None)
        return value if isinstance(value, int) and value > 0 else None
    if (
        tag_of(count) != "Ref"
        or tag_of(getattr(count, "qty", None)) != "EventContextAmount"
    ):
        return None
    for node in _iter_typed_nodes(root):
        if not chooses(node, "NumberRange"):
            continue
        choice = getattr(node, "choice_type", None)
        most = getattr(getattr(choice, "inner", None), "max", None)
        return most if isinstance(most, int) and most > 0 else None
    return None


#: phase's name for a clause it parks as "Otherwise" (an ``Unimplemented``
#: node's ``name``), the mark the recovery stage reads for the instruction
#: after it (``recovery._mark_untyped_shapes``: "a condition").
PARKED_OTHERWISE = "otherwise"

#: phase's name for a clause it parks as what each object's own coin does
#: after a coin flip it types with no outcome (an ``Unimplemented`` node's
#: ``name``): "each player flips a coin. Each player whose coin comes up
#: tails sacrifices a creature of their choice." (Goblin Assassin); "flip a
#: coin for each creature that isn't a Demon, Devil, or Imp. Destroy each
#: creature whose coin comes up tails." (Rakdos, the Showstopper). The
#: clause is one outcome of each object's coin (:func:`exclusive_arms`).
PARKED_FLIP_OUTCOME = "per_object_coin_flip_outcome"
#: The outcome of each object's coin such a parked clause gives
#: (:data:`PARKED_FLIP_OUTCOME`), beside the flip's other side, which the
#: text gives nothing for.
PER_OBJECT_FLIP_ARM = "per_object"

#: phase's name for a clause it parks with an "unless" it could not attach
#: (an ``Unimplemented`` node's ``name``): "discard a card unless this spell
#: was cast using teamwork" (Timeline Inquiry).
PARKED_UNLESS = "Unsupported unless clause"

#: The escapes of a parked discard's "unless" read as a condition at the one
#: condition value (the coordinator's G110 as revised, under the owner's
#: delegation, by the owner's ONE-VALUE: "An additional-cost condition reads
#: the same value"): an additional cost of the card's paid, a state of this
#: turn (``clause_grammar.UnlessEscape``).
UNLESS_CONDITIONS: frozenset[str] = frozenset({"additional_cost", "this_turn"})
#: The escapes of a parked discard's "unless" that are an action of the
#: controller's own as the ability resolves ("unless you waterbend {2}" —
#: Waterbending Lesson; CR 701.67a: "Waterbend [cost]" means "Pay [cost]"),
#: read as declined: the discard happens (the owner's G58: "an "unless [you
#: do something else]" of the controller's own is the controller's option,
#: declined", the declined discard not priced at the condition value; G110
#: as revised).
UNLESS_DECLINED: frozenset[str] = frozenset({"paid"})


def parked_unless_discard(node: object) -> UnlessDiscard | None:
    """A discard phase parked with its "unless" (an ``Unimplemented`` node
    named :data:`PARKED_UNLESS`, read on its name), as the shared clause
    grammar reads its description (``clause_grammar.unless_discard``: its
    count and what its escape is); ``None`` for any other node."""
    if tag_of(node) != "Unimplemented" or getattr(node, "name", None) != PARKED_UNLESS:
        return None
    description = getattr(node, "description", None)
    return unless_discard(description) if isinstance(description, str) else None


def parked_flip_outcome(wrapper: object) -> object | None:
    """The coin flip a clause's chain types with no outcome and whose next
    clause is parked as what each object's coin does
    (:data:`PARKED_FLIP_OUTCOME`): ``wrapper``'s own instruction, a coin flip
    with no win or loss typed, whose ``sub_ability`` holds that parked
    clause; ``None`` for any other clause."""
    flip = getattr(wrapper, "effect", None)
    sub = getattr(wrapper, "sub_ability", None)
    parked = getattr(sub, "effect", None)
    if (
        not is_flip_coin(flip)
        or _typed_flip_outcomes(flip)
        or tag_of(parked) != "Unimplemented"
        or getattr(parked, "name", None) != PARKED_FLIP_OUTCOME
    ):
        return None
    return flip


def flip_outcomes_missing(root: object, flip: object) -> tuple[str, ...]:
    """The outcomes of the coin flip ``flip`` under ``root``
    (:data:`FLIP_OUTCOME_FIELDS`) the text gives that the walk over the
    ability's effects (:func:`effect_child_items`, as :func:`effect_arms`
    walks) enters no node for, so no instruction sits in them: one phase
    types and the walk skips as the card's own drawback
    (:func:`is_own_drawback`: Crooked Scales's "If you lose the flip, destroy
    target creature you control unless you pay {3} and repeat this
    process"), and one phase leaves untyped where the flip's chain after it
    holds a clause parked as "Otherwise" (:data:`PARKED_OTHERWISE`: Plasma
    Caster's "Otherwise, this Equipment deals 1 damage to it", typed as a
    plain next step after a flip with no ``lose_effect``). A flip whose text
    gives one outcome only (Creepy Doll's "If you win the flip, destroy that
    creature") misses none."""
    entered = {field for field, _i, _child in effect_child_items(flip)} & set(
        FLIP_OUTCOME_FIELDS
    )
    typed = _typed_flip_outcomes(flip)
    missing = typed - entered
    parked = _parked_otherwise_after(root, flip)
    if (
        len(typed) < len(FLIP_OUTCOME_FIELDS)
        and parked is not None
        and parked_flip_otherwise(root, parked) is not flip
    ):
        missing |= _untyped_flip_outcomes(flip)
    return tuple(field for field in FLIP_OUTCOME_FIELDS if field in missing)


def _flip_arm(
    root: object, flip: object, which: str, *, missing: tuple[str, ...] = ()
) -> ExclusiveArm:
    """One outcome of a coin flip (``which``: :data:`FLIP_OUTCOME_FIELDS`),
    a half each flip where the tree gives how many coins (CR 705.1;
    :func:`flip_count`), drawn that many times."""
    flips = flip_count(root, flip)
    return ExclusiveArm(
        flip,
        "flip",
        which,
        len(FLIP_OUTCOME_FIELDS),
        1 / len(FLIP_OUTCOME_FIELDS) if flips else None,
        times=flips or 1,
        missing=missing,
    )


def _untyped_flip_outcomes(flip: object) -> set[str]:
    """The outcomes of a coin flip phase types no instruction for."""
    return set(FLIP_OUTCOME_FIELDS) - _typed_flip_outcomes(flip)


def _typed_flip_outcomes(flip: object) -> set[str]:
    """The outcomes of a coin flip (:data:`FLIP_OUTCOME_FIELDS`) phase types
    an instruction for."""
    return {
        field
        for field in FLIP_OUTCOME_FIELDS
        if isinstance(getattr(flip, field, None), TypedMirrorNode)
    }


def _parked_otherwise_after(root: object, node: object) -> object | None:
    """The first clause phase parked as "Otherwise" (:data:`PARKED_OTHERWISE`)
    on the chain of instructions after ``node`` (its wrapper's
    ``sub_ability`` and theirs), else ``None``."""
    sub = getattr(_find_owner_wrapper(root, node), "sub_ability", None)
    for _ in range(40):
        if not isinstance(sub, TypedMirrorNode):
            return None
        if is_parked_otherwise(sub):
            return sub
        sub = getattr(sub, "sub_ability", None)
    return None


def parked_flip_otherwise(root: object, parked: object) -> object | None:
    """The coin flip a parked "Otherwise" (``parked``) is the other outcome
    of: the "if" sentence before it (:func:`_sentence_before`) holds a coin
    flip phase types one outcome for ("Flip a coin. If you win the flip,
    exile the chosen creature. Otherwise, this Equipment deals 1 damage to
    it." — Plasma Caster: a flip with a ``win_effect`` alone, the damage a
    plain next step), so the sentence after it is the flip's untyped outcome
    (:func:`exclusive_arms`; CR 705.1); ``None`` otherwise."""
    for wrapper in reversed(_sentence_before(root, parked) or []):
        effect = getattr(wrapper, "effect", None)
        if is_flip_coin(effect) and len(_typed_flip_outcomes(effect)) == 1:
            return effect
    return None


def parked_arm(arm: object) -> bool:
    """Whether an exclusive outcome a walk carries was entered through a
    parked "Otherwise" (:func:`is_parked_otherwise`): an "otherwise" whose
    group is the parked clause, or a coin flip's outcome phase types no
    instruction for (:func:`parked_flip_otherwise`). Such an arm ends at the
    next new sentence (:func:`open_arms`), and the recovery stage's "a
    condition" mark on its instructions is the "if" it is the rest of."""
    group = getattr(arm, "group", None)
    kind = getattr(arm, "kind", None)
    if kind == "otherwise":
        return is_parked_otherwise(group)
    return kind == "flip" and getattr(arm, "arm", None) in _untyped_flip_outcomes(group)


def is_parked_otherwise(wrapper: object) -> bool:
    """Whether a clause's instruction is one phase parked as "Otherwise"
    (an ``Unimplemented`` node named :data:`PARKED_OTHERWISE`), read on its
    ``name``, never its text."""
    effect = getattr(wrapper, "effect", None)
    return (
        tag_of(effect) == "Unimplemented"
        and getattr(effect, "name", None) == PARKED_OTHERWISE
    )


#: The instructions that look at or set aside cards a later instruction names
#: ("those cards", "them"): in the "if" sentence before a parked "Otherwise"
#: such a step is one both arms share, typed as one node with the "if" arm's
#: own move ("Look at the top five cards of your library. If you control more
#: creatures than each other player, put two of those cards into your hand.
#: Otherwise, put one of them into your hand." — Advice from the Fae, one
#: ``Dig`` keeping two), so the sentence is no arm of its own
#: (:func:`parked_otherwise_weighed`).
_SHARED_SETUP_TAGS: frozenset[str] = frozenset(
    {"Dig", "RevealTop", "RevealUntil", "ExileTop", "ExileFromTopUntil"}
)


#: How many clauses of an ability's own chain the walks below follow.
_CLAUSE_CAP = 40


def _ability_clauses(root: object) -> Iterator[object]:
    """The clauses of an ability's own chain: its head (a trigger's
    ``execute``, else the ability itself), then each ``sub_ability``, at most
    :data:`_CLAUSE_CAP`."""
    head = getattr(root, "execute", None)
    clause = head if isinstance(head, TypedMirrorNode) else root
    for _ in range(_CLAUSE_CAP):
        if not isinstance(clause, TypedMirrorNode):
            return
        yield clause
        clause = getattr(clause, "sub_ability", None)


def _clauses_before(root: object, parked: object) -> list[object] | None:
    """The clauses of the ability's own chain (:func:`_ability_clauses`)
    before ``parked``; ``None`` where the chain does not reach it."""
    before: list[object] = []
    for clause in _ability_clauses(root):
        if clause is parked:
            return before
        before.append(clause)
    return None


def _sentence_before(root: object, parked: object) -> list[object] | None:
    """The clauses of the sentence a parked "Otherwise" (``parked``) follows
    on the ability's own chain: from the last clause phase marks as a new
    sentence (:func:`starts_sentence`), or the head, to the clause before it;
    ``None`` where the chain does not reach it."""
    before = _clauses_before(root, parked)
    if before is None:
        return None
    starts = [i for i, clause in enumerate(before) if starts_sentence(clause)]
    return before[starts[-1] if starts else 0 :]


def _clause_option(wrapper: object) -> bool:
    """Whether a clause holds a player's option on its own instruction (a
    "you may", phase's ``optional`` on the clause or its instruction, an "up
    to", another player's ``optional_for``)."""
    effect = getattr(wrapper, "effect", None)
    return (
        getattr(wrapper, "optional", None) is True
        or isinstance(getattr(wrapper, "optional_for", None), str)
        or getattr(effect, "optional", None) is True
        or getattr(effect, "up_to", None) is True
    )


def parked_otherwise_weighed(root: object, parked: object) -> bool:
    """Whether a parked "Otherwise" (``parked``, :func:`is_parked_otherwise`)
    is an "if" and its "otherwise" the record holds as one exclusive outcome
    (:func:`exclusive_arms`): phase drops the "if" of the sentence before it
    and types both sentences as plain steps ("If it has the same name as a
    card in your graveyard, put it into your graveyard. Otherwise, draw a
    card." — Candles of Leng). Not where the ability's chain before it holds
    a clause phase left unparsed (the "if" may ask what that clause did:
    Spelling Bee's word, Vault 11: Voter's Dilemma's votes), a die, a coin
    flip or a vote (an outcome with a chance of its own: Poultrygeist's "If
    you roll a 1"; Plasma Caster's flip, ``flip_outcomes_missing``), where
    the "if" sentence holds a step both arms share (:data:`_SHARED_SETUP_TAGS`:
    Advice from the Fae's one ``Dig``), nor where
    a clause of the "if" sentence is a player's option (:func:`_clause_option`:
    "You may put that card onto the battlefield if it's a permanent card
    with mana value 3 or less. Otherwise, put that card into your hand." —
    Matter Reshaper, whose ruling reads "If you don't put the card onto the
    battlefield for any reason, you put the card into your hand": a decline
    as well as a condition, which no outcome kind holds)."""
    before = _clauses_before(root, parked)
    sentence = _sentence_before(root, parked)
    if not before or not sentence:
        return False
    for clause in before:
        for node in _iter_typed_nodes(getattr(clause, "effect", None)):
            if (
                tag_of(node) == "Unimplemented"
                or tag_of(node) in _CHANCE_TAGS
                or is_flip_coin(node)
            ):
                return False
    return not any(
        _clause_option(w) or tag_of(getattr(w, "effect", None)) in _SHARED_SETUP_TAGS
        for w in sentence
    )


def _parked_otherwise_of(root: object, wrapper: object) -> object | None:
    """The parked "Otherwise" whose "if" sentence ``wrapper``'s instruction
    is in (the clauses after it reach the parked clause with no new sentence
    between), where the record holds the two as one outcome
    (:func:`parked_otherwise_weighed`); ``None`` otherwise."""
    sub = getattr(wrapper, "sub_ability", None)
    for _ in range(40):
        if not isinstance(sub, TypedMirrorNode):
            return None
        if is_parked_otherwise(sub):
            return sub if parked_otherwise_weighed(root, sub) else None
        if starts_sentence(sub):
            return None
        sub = getattr(sub, "sub_ability", None)
    return None


def random_mode_count(node: object) -> int:
    """How many modes a modal ability chooses one of at random (``modal``
    with ``selection: Random`` on the ability or its trigger's ``execute`` —
    Umaro, Raging Yeti's three), 0 for any other ability."""
    for holder in (node, getattr(node, "execute", None)):
        modal = getattr(holder, "modal", None)
        if not isinstance(modal, TypedMirrorNode):
            continue
        if tag_of(getattr(modal, "selection", None)) != "Random":
            continue
        count = getattr(modal, "mode_count", 0)
        chosen = getattr(modal, "max_choices", 1)
        if isinstance(count, int) and isinstance(chosen, int) and count > chosen:
            return count // max(1, chosen)
    return 0


def exclusive_arms(
    root: object,
    node: object,
    field: str,
    index: int | None,
    *,
    chosen_zones: frozenset[str] = frozenset(),
) -> tuple[ExclusiveArm, ...]:
    """The exclusive outcomes a walk over ``root``'s effects
    (:func:`effect_child_items`) enters going from ``node`` down ``field``
    (``index`` for a list): one row of a die's results table, one coin flip's
    win or loss, one vote choice, and the two arms of an "instead" or an
    "otherwise". phase types an "instead" as a sub-ability under an
    :data:`INSTEAD_CONDITIONS` condition: its own instruction and chain (up
    to a new sentence, :func:`starts_sentence`) are the ``taken`` arm, the
    instruction before it (and the sub-ability's ``else_ability``, the
    continuation phase gives that one) the ``rest``; an "if you don't"
    sub-ability likewise, its own instruction and chain to a new sentence the
    ``taken`` arm ("If they don't, put those cards into your graveyard and
    draw five cards" — Covenant of Minds); an "if"
    with an ``else_ability`` its own instruction ``taken``, the "otherwise"
    the ``rest``. A vote's choices are arms only where the choice with the
    most votes happens (``TopVotes``: will of the council); a vote whose every
    vote has its effect (council's dilemma, ``PerVote``) has none. The modes
    of an ability that chooses at random are arms (:func:`random_mode_count`).
    A discard phase parks under an "unless" whose escape is a condition
    (:data:`UNLESS_CONDITIONS`) is the ``rest`` of an "otherwise" whose
    ``taken`` arm holds no instruction (:func:`parked_unless_discard`).
    The controller's own choices (modes, "or") are no arms here.
    ``chosen_zones``: :func:`counted_cast_zones`, for an arm's ``cast``."""
    out: list[ExclusiveArm] = []
    tag = tag_of(node)
    if tag == "RollDie" and field == BRANCH_LISTS["RollDie"] and index is not None:
        rows = list_field(node, field)
        out.append(
            ExclusiveArm(
                node, "die", str(index), len(rows), _die_share(node, rows[index])
            )
        )
    elif tag == "Vote" and field == BRANCH_LISTS["Vote"] and index is not None:
        arms = len(list_field(node, "choices")) or len(list_field(node, field))
        scope = tag_of(getattr(node, "voter_scope", None))
        if scope == "ControllerLabels":
            out.append(ExclusiveArm(node, "labels", str(index), arms, None))
        elif tag_of(getattr(node, "tally_mode", None)) == "TopVotes":
            out.append(ExclusiveArm(node, "vote", str(index), arms, None))
    elif is_flip_coin(node) and field in FLIP_OUTCOME_FIELDS:
        out.append(
            _flip_arm(root, node, field, missing=flip_outcomes_missing(root, node))
        )
    elif field == "mode_abilities" and index is not None:
        modes = random_mode_count(node)
        if modes:
            out.append(ExclusiveArm(node, "random", str(index), modes, 1 / modes))
    elif field == "sub_ability" and (flip := parked_flip_outcome(node)) is not None:
        # each object's own coin (CR 705.1: "equal likelihood that either
        # side lands face up"; Goblin Assassin's ruling: "This coin flip has
        # no winner or loser"): the parked clause is what one side does to
        # that object, a half each object, the other side nothing
        out.append(
            ExclusiveArm(
                flip,
                "flip",
                PER_OBJECT_FLIP_ARM,
                len(FLIP_OUTCOME_FIELDS),
                1 / len(FLIP_OUTCOME_FIELDS),
            )
        )
    escaped = (
        parked_unless_discard(getattr(node, "effect", None))
        if field == "effect"
        else None
    )
    if escaped is not None and escaped.escape in UNLESS_CONDITIONS:
        # a discard under an "unless" whose escape is a condition (CR
        # 118.12a: "[Do something] unless [a player does something else]"
        # means "[A player may do something else]. If [that player doesn't],
        # [do something]"): the discard is the arm the escape's condition does
        # not give, the "otherwise" of it; the arm it gives holds no
        # instruction (G110 as revised; an escape the controller declines,
        # :data:`UNLESS_DECLINED`, is no outcome: the discard happens)
        out.append(
            ExclusiveArm(
                node,
                "otherwise",
                "rest",
                2,
                None,
                own=escaped.escape == "additional_cost",
            )
        )
    if field == "effect" and (parked := _parked_otherwise_of(root, node)) is not None:
        # the "if" sentence before a parked "Otherwise" (:func:`parked_
        # otherwise_weighed`): the arm its dropped condition gives
        out.append(ExclusiveArm(parked, "otherwise", "taken", 2, None))
    elif (
        field == "sub_ability"
        and is_parked_otherwise(node)
        and not starts_sentence(getattr(node, "sub_ability", None))
    ):
        if parked_otherwise_weighed(root, node):
            # the "otherwise" sentence after it, to the next new sentence
            # (:func:`open_arms`): the rest
            out.append(ExclusiveArm(node, "otherwise", "rest", 2, None))
        elif (flip := parked_flip_otherwise(root, node)) is not None:
            # the coin flip's outcome phase types nothing for (CR 705.1:
            # "equal likelihood that either side lands face up")
            (other,) = _untyped_flip_outcomes(flip)
            out.append(_flip_arm(root, flip, other))

    def arm(wrapper: object, kind: str, which: str) -> ExclusiveArm:
        cond = getattr(wrapper, "condition", None)
        effect = getattr(wrapper, "effect", None)
        own = cond is not None and condition_owned(root, effect, cond)
        held = (
            True
            if kind == "if_not" and free_decline(root, wrapper)
            else cast_held(root, cond, chosen_zones)
        )
        return ExclusiveArm(wrapper, kind, which, 2, None, own, held=held)

    kind = _instead_kind(node)
    cond = getattr(node, "condition", MISSING)
    other = getattr(node, "else_ability", MISSING)
    sub = getattr(node, "sub_ability", None)
    if kind and (
        field == "effect" or (field == "sub_ability" and not starts_sentence(sub))
    ):
        out.append(arm(node, kind, "taken"))
    elif kind == "instead" and field == "else_ability":
        out.append(arm(node, kind, "rest"))
    elif (
        not kind
        and _present(cond)
        and cond is not None
        and isinstance(other, TypedMirrorNode)
        and field in ("effect", "else_ability")
    ):
        out.append(arm(node, "otherwise", "taken" if field == "effect" else "rest"))
    if field == "effect" and isinstance(sub, TypedMirrorNode):
        sub_kind = _instead_kind(sub)
        if (
            sub_kind
            and not _asks_this_way(sub)
            and not (sub_kind == "instead" and _replaces_its_else(node, sub))
        ):
            out.append(arm(sub, sub_kind, "rest"))
    return tuple(out)


def _replaces_its_else(body: object, sub: object) -> bool:
    """Whether an "instead" sub-ability of ``body`` replaces the head of its
    own ``else_ability`` rather than ``body``'s instruction: its instruction is
    of another kind than ``body``'s and the ``else_ability`` begins with one
    of its own kind ("Target player sacrifices a creature of their choice. If
    they do, you create a Food token. You create two Food tokens instead if
    the sacrificed creature's toughness was 4 or greater" — The Wilds;
    "Sacrifice a land. Search … If you control a creature with power 4 or
    greater, instead search …" — Entish Restoration). ``body``'s instruction
    resolves in either arm, as under :func:`_asks_this_way`: an "instead"
    replaces only the event it names (CR 614.1a, 614.6)."""
    other = getattr(sub, "else_ability", None)
    own = tag_of(getattr(sub, "effect", None))
    return (
        isinstance(other, TypedMirrorNode)
        and tag_of(getattr(body, "effect", None)) != own
        and tag_of(getattr(other, "effect", None)) == own
    )


#: Conditions on what an earlier instruction of the ability did ("If you do";
#: "If a creature card was discarded this way").
_THIS_WAY_CONDITIONS: frozenset[str] = frozenset(
    {"EffectOutcome", "WhenYouDo", "ZoneChangedThisWay"}
)


def _asks_this_way(wrapper: object) -> bool:
    """Whether an "instead" asks what the instruction before it did ("You may
    discard a card. If you do, draw a card. If a creature card was discarded
    this way, draw two cards instead" — Lukka, Wayward Bonder): that
    instruction resolves in either arm, and what the "instead" replaces is
    the ``else_ability`` phase gives it. "If you don't" asks it too, its own
    instruction against that one's doing (:func:`exclusive_arms`)."""
    cond = getattr(wrapper, "condition", None)
    if tag_of(cond) == "Not":
        return False
    inner = getattr(cond, "inner", None) if tag_of(cond) == "ConditionInstead" else cond
    return tag_of(inner) in _THIS_WAY_CONDITIONS


class _Arm(Protocol):
    """An exclusive outcome as a walk carries it: :class:`ExclusiveArm`, or a
    lane's own record of one with the same ``kind`` and ``arm``."""

    @property
    def kind(self) -> str: ...
    @property
    def arm(self) -> str: ...


def open_arms[A: _Arm](path: tuple[A, ...], field: str, child: object) -> tuple[A, ...]:
    """The exclusive outcomes of ``path`` a walk over an ability's effects
    (:func:`effect_child_items`) is still inside as it enters ``child`` down
    ``field``: a new sentence (:func:`starts_sentence`) ends an "instead"'s
    replacement or an "if you don't"'s chain, and the "otherwise" sentence
    after a parked "Otherwise" (:func:`is_parked_otherwise`, the group of the
    arm a walk's own record carries), so what follows resolves in either arm
    (:func:`exclusive_arms`)."""
    if field == "sub_ability" and starts_sentence(child):
        return tuple(
            a
            for a in path
            if not (a.kind in ("instead", "if_not") and a.arm == "taken")
            and not (a.arm != "taken" and parked_arm(a))
        )
    return path


def effect_arms(root: object) -> dict[int, tuple[ExclusiveArm, ...]]:
    """Each node under ``root``'s effects (:func:`effect_child_items`), by
    ``id``, with the exclusive outcomes it sits in (:func:`exclusive_arms`,
    kept by :func:`open_arms`): ``()`` for one that happens whichever outcome
    comes. Memoized on ``root``."""
    if isinstance(root, TypedMirrorNode):
        return memo_on(root, "_xw_effect_arms", _effect_arms)
    return _effect_arms(root)


def _effect_arms(root: object) -> dict[int, tuple[ExclusiveArm, ...]]:
    """:func:`effect_arms`' walk."""
    out: dict[int, tuple[ExclusiveArm, ...]] = {}

    def walk(node: object, path: tuple[ExclusiveArm, ...], depth: int) -> None:
        if depth > 40:
            return
        for field, index, child in effect_child_items(node):
            if not isinstance(child, TypedMirrorNode):
                continue
            here = open_arms(path, field, child) + exclusive_arms(
                root, node, field, index
            )
            out.setdefault(id(child), here)
            walk(child, here, depth + 1)

    walk(root, (), 0)
    return out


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


def static_arms(tree: ConceptTree) -> dict[int, ExclusiveArm]:
    """The static abilities of a card that are the two arms of an "instead",
    by the ``id`` of each static definition: the walk over an ability's
    effects (:func:`effect_arms`) enters no static's modifications, so a
    static's "instead" is read here. phase types "Enchanted creature gets
    -2/-2. It gets -5/-5 instead as long as you've completed a dungeon."
    (Precipitous Drop) as two statics on the enchanted creature, the -5/-5
    under its condition: a static under a condition (not a check of the
    creature it applies to, :func:`recipient_check`, which is that creature's
    narrowing) that takes more toughness (:func:`_toughness_taken`) than a
    static of the same objects beside it with no condition is the arm its
    condition gives (``taken``, the group its own definition), the plain one
    the rest (CR 614.1a: an "instead" is a replacement effect; the owner's
    ruling G57 reads such an upgrade). phase types an "additional" reduction
    the same way ("Enchanted creature gets an additional +2/-2 as long as
    there are seven or more cards in your graveyard." — Patriarch's Desire),
    which takes no more than the plain one, so is no arm. Memoized on
    ``tree``."""
    return memo_on(tree, "_xw_static_arms", _static_arms)


def _unconditioned(sdef: object) -> bool:
    cond = getattr(sdef, "condition", None)
    return cond is None or not _present(cond)


def _static_arms(tree: ConceptTree) -> dict[int, ExclusiveArm]:
    """:func:`static_arms`' read."""
    defs = [
        (unit, sdef)
        for unit in tree.iter_units("static")
        for sdef in iter_static_defs(unit.node)
    ]
    out: dict[int, ExclusiveArm] = {}
    for unit, upgrade in defs:
        taken = _toughness_taken(upgrade)
        cond = getattr(upgrade, "condition", None)
        if _unconditioned(upgrade) or taken is None or recipient_check(cond):
            continue
        affected = static_affected(upgrade, unit)
        for other_unit, plain in defs:
            plain_taken = _toughness_taken(plain)
            if (
                plain is not upgrade
                and _unconditioned(plain)
                and plain_taken is not None
                and plain_taken < taken
                and static_affected(plain, other_unit) == affected
            ):
                out[id(upgrade)] = ExclusiveArm(upgrade, "instead", "taken", 2, None)
                out[id(plain)] = ExclusiveArm(upgrade, "instead", "rest", 2, None)
    return out


def effect_children(node: object, *, cast_by_you: bool = False) -> Iterator[object]:
    """The child nodes :func:`effect_child_items` names. ``cast_by_you``: the
    walk started at a trigger watching spells you cast, so its triggering spell
    is yours (:func:`is_own_drawback`)."""
    for _fname, _i, child in effect_child_items(node, cast_by_you=cast_by_you):
        yield child


#: Effects that take the card itself out of play or out of combat when aimed at
#: ``SelfRef``: sacrificing, bouncing, exiling or moving it, turning it face down,
#: removing it from combat.
_SELF_DRAWBACK_TAGS: frozenset[str] = frozenset(
    {"Sacrifice", "Bounce", "ChangeZone", "TurnFaceDown", "RemoveFromCombat"}
)
#: Effects that cost you when aimed at you (``Controller``).
_SELF_HARM_TAGS: frozenset[str] = frozenset({"DealDamage", "LoseLife"})


#: Effects that answer or move the objects their filter names — a drawback
#: when every one they name is yours.
_OBJECT_ANSWER_TAGS: frozenset[str] = frozenset(
    {"Counter", "Bounce", "Destroy", "DestroyAll", "Sacrifice", "ChangeZone"}
)


def is_own_drawback(
    ability_like: object, flip: object = None, *, cast_by_you: bool = False
) -> bool:
    """Whether a coin flip's outcome branch works against the card's controller —
    the effect walk's own decision: a drawback outcome is not what the card does
    for you, so it adds nothing to the unit's effects. Three shapes:

    * it sacrifices, bounces, exiles or otherwise removes the card itself
      (Scoria Wurm's and Viashino Sandswimmer's return to hand, Ral, Monsoon
      Mage's and Frenetic Sliver's exile-and-return);
    * it damages you or makes you lose life (Mana Crypt);
    * it counters, bounces, destroys or moves only objects that are yours:
      every object filter it names is controlled by you (Goblin Artisans'
      "counter target artifact spell you control") or names a token the same
      flip's other outcome creates (Wirefly Hive's "destroy all permanents named
      Wirefly"), or it aims at the triggering spell of a trigger that watches
      spells you cast (``cast_by_you`` — Krark, the Thumbless's "return that
      spell to its owner's hand"). Invert Polarity's "counter that spell" names
      anyone's spell, so it stays;
    * it shrinks the creature the other outcome pumps up
      (:func:`_shrinks_the_pumped_target` — Orcish Captain's "If you win the
      flip, target Orc creature gets +2/+0 … If you lose the flip, it gets
      -0/-2"): you chose that creature for the buff;
    * it prevents the damage of the source the other outcome doubles
      (:func:`_prevents_the_doubled_source` — Desperate Gambit's "If you win
      the flip, the next time that source would deal damage this turn, it deals
      double that damage instead. If you lose the flip, … prevent that
      damage"): you chose that source to deal more."""
    eff = getattr(ability_like, "effect", None)
    tag = tag_of(eff)
    target = getattr(eff, "target", None)
    if tag in _SELF_DRAWBACK_TAGS and tag_of(target) == "SelfRef":
        return True
    # "If you lose the flip, sacrifice that creature" (Goblin Kites): a player
    # sacrifices only a permanent they control (CR 701.21a), so the chosen
    # creature the outcome sacrifices with no player named is yours.
    if (
        tag == "Sacrifice"
        and tag_of(target) == "ParentTarget"
        and getattr(ability_like, "player_scope", MISSING) in (MISSING, None)
    ):
        return True
    # "If you lose the flip, an opponent gains control of ~" (Fickle Efreet):
    # the card leaves your control, wherever in the outcome's chain.
    if any(
        tag_of(n) == "GainControl" and tag_of(getattr(n, "target", None)) == "SelfRef"
        for n in _iter_typed_nodes(ability_like)
    ):
        return True
    if _shrinks_the_pumped_target(ability_like, flip) or _prevents_the_doubled_source(
        ability_like, flip
    ):
        return True
    if tag in _SELF_HARM_TAGS and tag_of(target) == "Controller":
        return True
    if tag not in _OBJECT_ANSWER_TAGS:
        return False
    if tag_of(target) == "TriggeringSource":
        return cast_by_you
    own_tokens = {
        getattr(n, "name", None)
        for field in FLIP_OUTCOME_FIELDS
        if getattr(flip, field, None) is not ability_like
        for n in _iter_typed_nodes(getattr(flip, field, None))
        if tag_of(n) == "Token"
    }
    filters = [n for n in _iter_typed_nodes(target) if tag_of(n) == "Typed"]
    return bool(filters) and all(
        getattr(f, "controller", None) == "You"
        or any(
            tag_of(p) == "Named" and getattr(p, "name", None) in own_tokens
            for p in getattr(f, "properties", None) or ()
        )
        for f in filters
    )


#: The back-references a flip outcome's "it" can bind to the creature its other
#: outcome targets: ``ParentTarget``, and the ``SelfRef`` phase stamps on it
#: (Orcish Captain; ``retirement_canary``:
#: ``test_flip_outcome_anaphor_stamped_selfref_canary``).
_FLIP_ANAPHOR_TAGS = frozenset({"ParentTarget", "SelfRef"})


def _shrinks_the_pumped_target(ability_like: object, flip: object) -> bool:
    """Whether a flip outcome is a ``Pump`` shrink (:func:`pump_is_negative`) of
    "it" (:data:`_FLIP_ANAPHOR_TAGS`) while the flip's other outcome pumps a
    creature it targets up — the one creature the ability chose."""
    eff = getattr(ability_like, "effect", None)
    if not isinstance(eff, TypedMirrorNode) or tag_of(eff) != "Pump":
        return False
    if not pump_is_negative(eff):
        return False
    if tag_of(getattr(eff, "target", None)) not in _FLIP_ANAPHOR_TAGS:
        return False
    for field in FLIP_OUTCOME_FIELDS:
        other = getattr(flip, field, None)
        if other is ability_like:
            continue
        buff = getattr(other, "effect", None)
        if (
            isinstance(buff, TypedMirrorNode)
            and tag_of(buff) == "Pump"
            and not pump_is_negative(buff)
            and tag_of(getattr(buff, "target", None)) in OBJECT_FILTER_TAGS
        ):
            return True
    return False


def drawback_outcome_node_ids(node: object) -> frozenset[int]:
    """The ids of every typed node inside a coin flip outcome under ``node``
    that is the card's own drawback (:func:`is_own_drawback`) — what a deep walk
    over a unit leaves out when the effect walk does (Desperate Gambit's losing
    prevention is no shield)."""
    out: set[int] = set()
    for n in _iter_typed_nodes(node):
        if tag_of(n) != "FlipCoins":
            continue
        for field in FLIP_OUTCOME_FIELDS:
            outcome = getattr(n, field, None)
            if outcome is not None and is_own_drawback(outcome, n):
                out.update(id(m) for m in _iter_typed_nodes(outcome))
    return frozenset(out)


def _prevents_the_doubled_source(ability_like: object, flip: object) -> bool:
    """Whether a flip outcome prevents the damage of the chosen source
    (``damage_source_filter: ChosenDamageSource``) while the flip's other
    outcome doubles that source's damage (a ``CreateDamageReplacement`` of the
    ``ChosenDamageSource`` with a ``Double`` modification)."""
    eff = getattr(ability_like, "effect", None)
    if tag_of(eff) != "PreventDamage":
        return False
    if tag_of(getattr(eff, "damage_source_filter", None)) != "ChosenDamageSource":
        return False
    for field in FLIP_OUTCOME_FIELDS:
        other = getattr(flip, field, None)
        if other is ability_like:
            continue
        boost = getattr(other, "effect", None)
        if (
            tag_of(boost) == "CreateDamageReplacement"
            and tag_of(getattr(boost, "source_filter", None)) == "ChosenDamageSource"
            and tag_of(getattr(boost, "modification", None)) == "Double"
        ):
            return True
    return False


def is_self_sacrifice(ability_like: object) -> bool:
    """Whether an ability wrapper's effect is "sacrifice this permanent" (a
    ``Sacrifice`` of ``SelfRef``) — the drawback half of "sacrifice it unless"."""
    eff = getattr(ability_like, "effect", None)
    return (
        tag_of(eff) == "Sacrifice" and tag_of(getattr(eff, "target", None)) == "SelfRef"
    )


_MOD_SITES_CACHE_ATTR = "_xw_mod_sites"


def iter_mod_sites(
    root: object, *, deep: bool = False
) -> Iterator[tuple[TypedMirrorNode, TypedMirrorNode]]:
    """``(static_def, modification)`` pairs reachable from one unit node.

    ``deep`` widens the walk to EVERY typed node under ``root`` (the generic
    deep walk, :func:`iter_typed_nodes`): a ``ChooseOneOf``'s ``branches``
    (Apostle's Blessing's and Giver of Runes' protection choices), a token's
    definition, a granted ability's body, an emblem — the board-protection
    reads (``crosswalk.protection``) need every grant wherever phase nests it;
    the default walk stays the anthem / team-buff lanes' narrower one.

    Covers BOTH continuous-ability shapes: a top-level static (the unit node
    itself carries ``modifications`` — Glorious Anthem, Commander's Insignia)
    and the one-shot ``GenericEffect``-nested static defs a spell/trigger
    confers (Craterhoof's "gain trample and get +X/+X" — nested
    ``static_abilities`` whose defs carry their OWN ``affected``). The
    anthem / scaling-pump / team-buff lanes read the def's ``affected`` filter
    together with each modification (granularity b). Cycle-safe, depth-capped.
    Iterates a per-root memoized walk like :func:`_iter_typed_nodes` — many
    lanes re-scan the same unit node.
    """
    if deep:
        yield from _deep_mod_sites(root)
        return
    yield from _mod_sites(root)


_DEEP_MOD_SITES_CACHE_ATTR = "_xw_deep_mod_sites"


def _deep_mod_sites(
    root: object,
) -> tuple[tuple[TypedMirrorNode, TypedMirrorNode], ...]:
    def walk() -> Iterator[tuple[TypedMirrorNode, TypedMirrorNode]]:
        for node in _iter_typed_nodes(root):
            mods = getattr(node, "modifications", MISSING)
            if _present(mods) and isinstance(mods, list):
                for mod in mods:
                    if isinstance(mod, TypedMirrorNode):
                        yield node, mod

    if isinstance(root, TypedMirrorNode):
        cached = root.__dict__.get(_DEEP_MOD_SITES_CACHE_ATTR)
        if cached is None:
            cached = tuple(walk())
            object.__setattr__(root, _DEEP_MOD_SITES_CACHE_ATTR, cached)
        return cached
    return tuple(walk())


def _mod_sites(
    root: object,
) -> tuple[tuple[TypedMirrorNode, TypedMirrorNode], ...]:
    if isinstance(root, TypedMirrorNode):
        cached = root.__dict__.get(_MOD_SITES_CACHE_ATTR)
        if cached is None:
            cached = tuple(_walk_mod_sites(root))
            object.__setattr__(root, _MOD_SITES_CACHE_ATTR, cached)
        return cached
    return tuple(_walk_mod_sites(root))


def _walk_mod_sites(
    root: object,
) -> Iterator[tuple[TypedMirrorNode, TypedMirrorNode]]:
    seen: set[int] = set()
    stack: list[object] = [root]
    while stack:
        node = stack.pop()
        if not isinstance(node, TypedMirrorNode) or id(node) in seen:
            continue
        seen.add(id(node))
        mods = getattr(node, "modifications", MISSING)
        if _present(mods) and isinstance(mods, list):
            for mod in mods:
                if isinstance(mod, TypedMirrorNode):
                    yield node, mod
        stack.extend(effect_children(node))
        child = getattr(node, "static_abilities", MISSING)
        if isinstance(child, TypedMirrorNode):
            stack.append(child)
        elif _present(child) and isinstance(child, list):
            stack.extend(child)


def filter_inzone_zones(filt: object) -> tuple[str, ...]:
    """The zones named by a filter's ``InZone`` properties (CR 400.7),
    recursing ``Or`` / ``And``. The exile_removal zone gate reads them: an
    "exile … from a graveyard" subject carries ``InZone: Graveyard`` — GY-hate,
    not battlefield removal.
    """
    out: list[str] = []
    t = tag_of(filt)
    if t == "Typed":
        for prop in getattr(filt, "properties", ()) or ():
            if tag_of(prop) == "InZone":
                z = getattr(prop, "zone", None)
                if isinstance(z, str):
                    out.append(z)
    elif t in ("Or", "And"):
        for sub in getattr(filt, "filters", ()) or ():
            out.extend(filter_inzone_zones(sub))
    return tuple(out)


def filter_named_zones(filt: object) -> tuple[str, ...]:
    """Every zone a filter says its objects are in: its ``InZone`` properties
    (:func:`filter_inzone_zones`) and the zones an ``InAnyZone`` lists
    (:func:`filter_inanyzone_zones` — "each creature card you own in exile and
    in your graveyard", Huskburster Swarm)."""
    return (*filter_inzone_zones(filt), *filter_inanyzone_zones(filt))


def zone_change_origins(
    node: TypedMirrorNode, root: object | None = None
) -> tuple[str, ...]:
    """The zones a zone-change effect takes its object from: its own
    ``origin``, or, when phase names none, the zones the object's filter says
    it is in (:func:`filter_named_zones` — "from your hand or from the command
    zone", Next of Kin; "from your hand or graveyard", Swift Warkite). Given
    the ability's ``root``, the cards of a tracked set an earlier mill of the
    chain made (:func:`milled_set`) are in the zone that mill put them in, a
    graveyard (CR 701.17a: "that player puts that many cards from the top of
    their library into their graveyard"): "you may put a creature or land
    card from among the milled cards on top of your library" (Lluwen,
    Imperfect Naturalist's put as the correction layer writes it)."""
    origin = getattr(node, "origin", None)
    if isinstance(origin, str):
        return (origin,)
    zones = filter_named_zones(effect_filter(node))
    if zones or root is None:
        return zones
    destination = getattr(milled_set(root, node), "destination", None)
    return (destination,) if isinstance(destination, str) else ()


#: What a tracked set may be stamped as caused by for it to be the cards a
#: mill put into a graveyard: nothing ("from among the milled cards" —
#: Dredger's Insight) or the mill ("milled this way" — Blanchwood Prowler).
_MILLED_CAUSES: frozenset[object] = frozenset({None, MISSING, "Milled"})


def milled_set(root: object, effect_node: object) -> TypedMirrorNode | None:
    """The ``Mill`` whose cards ``effect_node`` acts on, where its target is a
    tracked set (``TrackedSet`` / ``TrackedSetFiltered``) of the nearest
    earlier clause of its chain (:func:`acts_on_earlier_result`) and that
    clause is a mill into a graveyard (CR 701.17a; a ``Mill`` to another zone
    is no mill: Scroll Rack's swap): "mill four cards. You may put an
    artifact, creature, or land card from among the milled cards into your
    hand" (Dredger's Insight). ``None`` otherwise, or where phase stamps the
    set as caused by something else."""
    target = getattr(effect_node, "target", None)
    if tag_of(target) not in _TRACKED_SET_TAGS:
        return None
    if getattr(target, "caused_by", None) not in _MILLED_CAUSES:
        return None
    earlier = acts_on_earlier_result(root, effect_node)
    if tag_of(earlier) != "Mill" or getattr(earlier, "destination", None) != (
        "Graveyard"
    ):
        return None
    return cast("TypedMirrorNode", earlier)


# The card types a ``Typed`` filter must not carry for its ``Named`` property to name a
# permanent: ``Card`` is a card in a zone (a tutor, a grandeur discard, a graveyard
# count), and an empty type list is the "a card named X" of a search or seek.
_NAMED_CARD_TYPES = frozenset({"Card"})


def named_permanent_refs(nodes: Iterable[object]) -> tuple[str, ...]:
    """The names the typed ``nodes`` (a tree's or unit's ``iter_typed()``) refer to
    as permanents on the battlefield: each positive ``Named`` property of a
    ``Typed`` filter over a permanent type with no ``InZone`` outside the
    battlefield ("each other creature named Brothers Yamazaki", "if you control a
    creature named Bogbrew Witch", "artifacts named Crown of Empires", a meld
    partner). Such a filter matches every object with that name, unlike a
    self-reference by name (CR 201.5). Not a card named in a library, graveyard or
    hand (a tutor, a grandeur discard, "cards named Kindle in all graveyards"), a
    spell named in a cast count, nor a ``Not`` wrapper ("a creature not named
    Ebondeath")."""
    out: list[str] = []
    for n in nodes:
        if tag_of(n) != "Typed":
            continue
        types = getattr(n, "type_filters", ()) or ()
        if not types or _NAMED_CARD_TYPES.intersection(filter_core_types(n)):
            continue
        if any(z != "Battlefield" for z in filter_inzone_zones(n)):
            continue
        for prop in getattr(n, "properties", ()) or ():
            name = getattr(prop, "name", None) if tag_of(prop) == "Named" else None
            if isinstance(name, str) and name not in out:
                out.append(name)
    return tuple(out)


def filter_excluded_zones(filt: object) -> tuple[str, ...]:
    """The zones a filter's ``Not{InZone}`` properties rule out, recursing
    ``Or`` / ``And`` — "from anywhere other than your hand" (Spider-Man 2099's
    ``Not{InZone: Hand}``, phase v0.131.0; an ``InAnyZone`` of the other zones
    before)."""
    out: list[str] = []
    t = tag_of(filt)
    if t == "Typed":
        for prop in getattr(filt, "properties", ()) or ():
            inner = getattr(prop, "prop", None) if tag_of(prop) == "Not" else None
            zone = getattr(inner, "zone", None) if tag_of(inner) == "InZone" else None
            if isinstance(zone, str):
                out.append(zone)
    elif t in ("Or", "And"):
        for sub in getattr(filt, "filters", ()) or ():
            out.extend(filter_excluded_zones(sub))
    return tuple(out)


def filter_inanyzone_zones(filt: object) -> tuple[str, ...]:
    """The zones named by a filter's ``InAnyZone`` properties, recursing
    ``Or`` / ``And``. Parameterized since phase v0.35.2: the same-is-true
    type-changer rider spans ``[Library, Hand, Graveyard, Stack, Exile,
    Command]`` while Ashes of the Fallen's graveyard grant carries exactly
    ``[Graveyard]`` — the payload, not the property's presence, decides the
    reach."""
    out: list[str] = []
    t = tag_of(filt)
    if t == "Typed":
        for prop in getattr(filt, "properties", ()) or ():
            if tag_of(prop) == "InAnyZone":
                for z in getattr(prop, "zones", ()) or ():
                    if isinstance(z, str):
                        out.append(z)
    elif t in ("Or", "And"):
        for sub in getattr(filt, "filters", ()) or ():
            out.extend(filter_inanyzone_zones(sub))
    return tuple(out)


def filter_owned_controller(filt: object) -> str | None:
    """The ``controller`` of a filter's ``Owned`` property (CR 108.3), or
    ``None``. ``Owned: You`` marks an exile of YOUR OWN object — the
    blink-your-own tell the exile_removal lane must exclude (the object comes
    back, CR 603.6e). Recurses ``Or`` / ``And``.
    """
    t = tag_of(filt)
    if t == "Typed":
        for prop in getattr(filt, "properties", ()) or ():
            if tag_of(prop) == "Owned":
                c = getattr(prop, "controller", None)
                return c if isinstance(c, str) else ""
    elif t in ("Or", "And"):
        for sub in getattr(filt, "filters", ()) or ():
            c = filter_owned_controller(sub)
            if c is not None:
                return c
    return None


def mod_keyword_name(mod: TypedMirrorNode) -> str | None:
    """The keyword NAME of an ``AddKeyword`` modification, across both shapes.

    A plain evergreen grant carries a bare string (``"Trample"`` — the
    team_boost_or_grant read); a PARAMETERIZED grant carries a variant wrapper whose key
    is the keyword name (``{Flashback: <cost>}`` — Snapcaster Mage's targeted
    flashback grant, CR 702.34). ``None`` when absent / not a keyword node.
    """
    return _keyword_entry_name(getattr(mod, "keyword", MISSING))


def _keyword_entry_name(kw: object) -> str | None:
    """The keyword NAME of one keyword entry: a bare string (``"Flying"``) or a
    parameterized variant's key (``{Ward: <cost>}``); ``None`` for anything
    else."""
    if isinstance(kw, str):
        return kw
    if isinstance(kw, MirrorVariant):
        return kw.key
    if isinstance(kw, TypedMirrorNode):
        return tag_of(kw)
    return None


def token_profile_keywords(node: object) -> tuple[str, ...]:
    """The keyword NAMES a ``Token`` effect's profile carries (CR 111.3: the
    spell or ability that creates a token defines its characteristics, its
    abilities among them).

    A token profile's ``keywords`` list mixes bare strings (``"Flying"``)
    with parameterized variants whose KEY is the keyword name (Dragon
    Broodmother's ``{Devour: 2}``, Chromanticore's bestow token) — the same
    two shapes :func:`mod_keyword_name` normalizes. ``()`` for a non-Token
    node. The has_devour / has_changeling token-profile tails read this
    (grow-on-demand: only the batch-13 lanes consume it today).
    """
    if not isinstance(node, TypedMirrorNode) or tag_of(node) != "Token":
        return ()
    kws = getattr(node, "keywords", MISSING)
    if not _present(kws) or not isinstance(kws, list):
        return ()
    out: list[str] = []
    for kw in kws:
        name = _keyword_entry_name(kw)
        if name is not None:
            out.append(name)
    return tuple(out)


# task #87 — the keyword-mechanic names whose placement effect is ONLY ever
# a +1/+1 counter when it places one at all (CR 702.54 Bloodthirst, 702.82
# Devour, 702.97 Scavenge, 702.103 Dethrone, 702.106 Evolve, 702.134 Mentor,
# 702.149 Training — each verified via ``rules-lookup``). Sunburst (CR
# 702.44) is deliberately EXCLUDED — it branches +1/+1 vs CHARGE counters
# depending on whether the affected permanent is a creature, a fork the
# granting site (a bare ``TriggeringSource``/``ParentTarget`` affected-ref,
# no type filter of its own) can't resolve reliably. Riot (CR 702.136) is
# also EXCLUDED — a haste-OR-counter CHOICE, never a guaranteed placement
# (and native Riot isn't in the plus-one-counters Preset's own keyword list
# either — this set doesn't reopen that call). The other seven mirror the
# Preset's existing native-keyword precedent (Devour/Dethrone/Training/
# Scavenge/Evolve/Mentor already listed there as sufficient-on-their-own).
_PLUS_ONE_KEYWORD_NAMES = frozenset(
    {"Bloodthirst", "Devour", "Scavenge", "Dethrone", "Evolve", "Training", "Mentor"}
)


def nested_plus_one_keyword_grant(unit_node: object) -> bool:
    """True if ``unit_node`` grants one of :data:`_PLUS_ONE_KEYWORD_NAMES`
    to something other than the card's own top-level keyword list (which
    Scryfall/MTGJSON's ``keywords`` field already exposes directly) — task
    #87's ``plus_one_makers`` token-body/granted-keyword gap. Three
    corpus-verified shapes, all read via already-established shared
    descents (no new traversal):

    * a static's ``AddKeyword`` modification, top-level or nested inside a
      one-shot ``GenericEffect`` (:func:`iter_mod_sites` — Twins of
      Discord's "Each other colorless creature you control has
      bloodthirst 2", Varolz / Young Deathclaws's "creature cards in your
      graveyard have scavenge", Propagator Drone's "Creature tokens you
      control have evolve", Elder Arthur Maxson's "Creature tokens you
      control have training", Aegis of the Legion's Equip-granted
      "Equipped creature gets +1/+1 and has mentor" — the ``EquippedBy``
      predicate isn't excluded here the way the SEPARATE ``pacify_makers``
      concept excludes it; a granted keyword is a maker fact regardless of
      the attach mechanism, CR 301/303 both read the same);
    * a ``BecomeCopy``/``CopyTokenOf`` replacement's ``additional_
      modifications`` list — a copy-EXCEPTION grant riding the copy node
      itself, not its ``modifications`` field (Dack's Duplicate's "...
      except it has haste and dethrone" — the SAME field
      ``crosswalk_signals._b13_conferred_grant_lanes`` already reads for
      its Myriad copy-exception, generalized to this keyword set here);
    * a CREATED TOKEN's OWN keyword profile (:func:`token_profile_keywords`
      — Dragon Broodmother's Dragon token's ``{Devour: 2}``; CR 111.3: the
      effect that creates a token defines its abilities).

    The Mutagen-token cycle (April O'Neil, Mutagen Man, Genghis Frog, ...)
    and the Young Hero Role cycle (Cut In, Embereth Veteran, ...) stay OUT
    — verified against the raw phase record: a predefined token's OWN
    activated/triggered ability carries NO body at all in card-data.json
    (Mutagen Man's ``Token`` effect node has an empty ``keywords`` list
    and no ``static_abilities`` field; same for Cut In's Young Hero Role).
    The actual reminder-text ability lives only in phase's engine-side
    ``known-tokens.toml``, a different data source this crosswalk never
    reads — a genuine substrate gap, not a missed structural read.
    """
    for _sdef, mod in iter_mod_sites(unit_node):
        if (
            tag_of(mod) == "AddKeyword"
            and mod_keyword_name(mod) in _PLUS_ONE_KEYWORD_NAMES
        ):
            return True
    for n in iter_typed_nodes(unit_node):
        amods = getattr(n, "additional_modifications", None)
        if isinstance(amods, list):
            for m in amods:
                if (
                    isinstance(m, TypedMirrorNode)
                    and tag_of(m) == "AddKeyword"
                    and mod_keyword_name(m) in _PLUS_ONE_KEYWORD_NAMES
                ):
                    return True
        if any(k in _PLUS_ONE_KEYWORD_NAMES for k in token_profile_keywords(n)):
            return True
    return False


#: The keyword ACTIONS whose own definition puts counters on a permanent, by
#: phase's effect tag, with the counter kind each places (``counter_kind``'s
#: spelling). Each verified via ``rules-lookup``: bolster (CR 701.39a, "Put N
#: +1/+1 counters on that creature"), adapt (701.46a), monstrosity (701.37a),
#: explore (701.44a, when the revealed card isn't a land), connive (701.50a,
#: when a nonland card is discarded), endure (701.63a, unless its controller
#: creates the Spirit instead), amass (701.47a, on an Army), incubate (701.53a,
#: the Incubator token enters with them), empower Jace (701.71a, loyalty
#: counters on a Jace token), and the renown trigger (702.112a). phase types
#: each as its own effect node, never a ``PutCounter`` the counter lanes read.
KEYWORD_ACTION_COUNTER_KINDS: dict[str, str] = {
    "Bolster": "P1P1",
    "Adapt": "P1P1",
    "Monstrosity": "P1P1",
    "Explore": "P1P1",
    "ExploreAll": "P1P1",
    "Connive": "P1P1",
    "Endure": "P1P1",
    "Amass": "P1P1",
    "Incubate": "P1P1",
    "Renown": "P1P1",
    "EmpowerJace": "Loyalty",
}
#: Printed keyword abilities phase keeps on ``root.keywords`` with no effect
#: node, folded (:func:`normalised_keyword_name`): awaken's spell ability puts
#: N +1/+1 counters on target land you control (CR 702.113a); a ravenous
#: permanent enters with X +1/+1 counters on it (702.156a). Tribute (702.104a)
#: stays out: the opponent chooses whether its counters are put.
KEYWORD_ABILITY_COUNTER_KINDS: dict[str, str] = {"awaken": "P1P1", "ravenous": "P1P1"}
#: What a recovered residue (``ConceptNode.recovered_by``, the recovery stage's
#: allowlisted token) means to the three keyword reads, by token:
#: ``("action", phase tag)`` — a keyword action :func:`keyword_action_events`
#: counts like phase's typed node; ``("counter", counter kind)`` — a keyword
#: ability :func:`keyword_counter_placements` counts like a printed one;
#: ``("resource", resource, side)`` — a :class:`ResourceEvent` of
#: :func:`keyword_resource_events`. Each event sits in the residue's own unit.
_RECOVERED_TOKEN_READS: dict[str, tuple[str, ...]] = {
    "connive": ("action", "Connive"),
    "amass": ("action", "Amass"),
    "devour": ("counter", "P1P1"),
    "gain_energy": ("resource", "energy", "makers"),
    "energy_payment": ("resource", "energy", "matters"),
    "foretell": ("resource", "foretell", "makers"),
}


def _recovered_reads(
    unit: AbilityUnit, kind: str
) -> Iterator[tuple[ConceptNode, tuple[str, ...]]]:
    """Each recovered effect of ``unit`` whose token reads as ``kind``
    (:data:`_RECOVERED_TOKEN_READS`), with the rest of its entry."""
    for c in unit.effects:
        read = _RECOVERED_TOKEN_READS.get(c.recovered_by)
        if read is not None and read[0] == kind:
            yield c, read[1:]


def keyword_counter_placements(
    tree: ConceptTree, *, granted: bool = True
) -> tuple[tuple[str, str], ...]:
    """Every counter placement a keyword action you perform or a keyword ability
    puts on the card: ``(keyword, counter kind)`` per occurrence, the keyword as
    phase tags it (``"Bolster"``, ``"EmpowerJace"``; ``"awaken"`` folded, read
    off ``card_keywords``) and the kind in :func:`counter_kind`'s spelling
    (``"P1P1"``, ``"Loyalty"``). A view over :func:`keyword_action_events`.

    With ``granted`` (the default) a keyword action inside an ability the card
    grants counts (Gleam of Authority's granted bolster, Security Bypass's
    granted connive); ``granted=False`` reads only each unit's own effect chain.
    Explore is read off its effect node only: phase's ``Explore`` keyword also
    marks the "whenever a creature you control explores" payoffs (Wildgrowth
    Walker).
    """
    printed = tuple(
        (folded, KEYWORD_ABILITY_COUNTER_KINDS[folded])
        for folded in map(normalised_keyword_name, tree.card_keywords)
        if folded in KEYWORD_ABILITY_COUNTER_KINDS
    )
    actions = tuple(
        (e.tag, KEYWORD_ACTION_COUNTER_KINDS[e.tag])
        for e in keyword_action_events(tree)
        if e.tag in KEYWORD_ACTION_COUNTER_KINDS and e.yours and (granted or e.own)
    )
    recovered = tuple(
        (c.recovered_by, kind)
        for unit in tree.units
        for c, (kind,) in _recovered_reads(unit, "counter")
    )
    return actions + printed + recovered


def cast_with_keyword_name(static_node: TypedMirrorNode) -> str | None:
    """The keyword a ``CastWithKeyword`` static confers on casts, or ``None``.

    Phase models "you may cast spells as though they had flash" / "<class>
    spells you cast have <keyword>" as a static whose ``mode`` is a
    ``{CastWithKeyword: {keyword: …}}`` variant (Leyline of Anticipation —
    ``Flash``; Chief Engineer — ``Convoke``). The keyword itself is a plain
    string or a parameterized variant (``{Affinity: …}``) — the KEY is the
    name. Flash has its own bare mode since v0.131.0, ``"CastWithFlash"``
    (Vedalken Orrery, Leyline of Anticipation). ``None`` for any other static
    mode (CR 601.3e).
    """
    mode = getattr(static_node, "mode", MISSING)
    if mode == "CastWithFlash":
        return "Flash"
    if not (isinstance(mode, MirrorVariant) and mode.key == "CastWithKeyword"):
        return None
    kw = _variant_field(mode.inner, "keyword")
    if isinstance(kw, str):
        return kw
    if isinstance(kw, MirrorVariant):
        return kw.key
    if isinstance(kw, TypedMirrorNode):
        return tag_of(kw)
    return None


def granted_next_spell_keyword(node: object) -> str | None:
    """The keyword name a ``GrantNextSpellAbility`` effect confers on the
    NEXT spell a player casts this turn, or ``None`` — Wand of the
    Worldsoul's "The next spell you cast this turn has convoke." (a
    ONE-SHOT ability grant, distinct from :func:`cast_with_keyword_name`'s
    always-on static form). ``modifier`` carries a ``HasKeyword`` node
    whose own ``keyword`` field is the same bare-string/variant shape
    :func:`mod_keyword_name` reads (CR 702.51 / 601.3e). The flash form phase
    writes as its own modifier — "The next sorcery spell you cast this turn
    can be cast as though it had flash" (Quicken), a ``CastAsThoughFlash``
    modifier — reads ``"Flash"`` (CR 702.8a).
    """
    if not isinstance(node, TypedMirrorNode) or tag_of(node) != "GrantNextSpellAbility":
        return None
    modifier = getattr(node, "modifier", MISSING)
    if tag_of(modifier) == "CastAsThoughFlash":
        return "Flash"
    if not (isinstance(modifier, TypedMirrorNode) and tag_of(modifier) == "HasKeyword"):
        return None
    kw = getattr(modifier, "keyword", None)
    if isinstance(kw, str):
        return kw
    if isinstance(kw, MirrorVariant):
        return kw.key
    if isinstance(kw, TypedMirrorNode):
        return tag_of(kw)
    return None


def cast_keyword_type_words(node: object) -> tuple[str | None, tuple[str, ...]]:
    """``(keyword, type words)`` of a keyword a node confers on spells: an
    always-on ``CastWithKeyword`` static (:func:`cast_with_keyword_name` —
    "Spells you cast have affinity for artifacts", Sami, Wildcat Captain) or the
    next spell's (:func:`granted_next_spell_keyword` — Archway of Innovation's
    improvise). The type words are a parameterized keyword's own filter
    (affinity's "for artifacts" / "for Equipment", CR 702.41a); ``()`` for a
    bare keyword. ``(None, ())`` when the node confers none."""
    if not isinstance(node, TypedMirrorNode):
        return None, ()
    name = cast_with_keyword_name(node)
    if name is not None:
        mode = getattr(node, "mode", MISSING)
        kw = _variant_field(getattr(mode, "inner", None), "keyword")
    else:
        name = granted_next_spell_keyword(node)
        if name is None:
            return None, ()
        kw = getattr(getattr(node, "modifier", None), "keyword", None)
    param = kw.inner if isinstance(kw, MirrorVariant) else None
    return name, tuple(_type_filter_words(getattr(param, "type_filters", None)))


def yours_cast_keywords(tree: ConceptTree) -> frozenset[str]:
    """The keywords the card's always-on ``CastWithKeyword`` statics give spells
    that aren't an opponent's (:func:`cast_with_keyword_name`), normalised
    (:func:`normalised_keyword_name`) — Zhulodok, Void Gorger's ``cascade``."""
    return frozenset(
        normalised_keyword_name(name)
        for unit in tree.iter_units("static")
        if (name := cast_with_keyword_name(unit.node))
        and filter_controller(getattr(unit.node, "affected", None)) != "Opponent"
    )


def plays_lands_from_graveyard(unit: AbilityUnit) -> bool:
    """Whether a unit lets you play land cards from your graveyard (CR 116.2a:
    playing a land puts it onto the battlefield "from the zone it was in" —
    Crucible of Worlds, Ramunap Excavator): a ``GraveyardCastPermission``
    naming lands, on the static unit itself or a concept node it holds (a
    granted or chapter permission).

    Or the same permission phase's static parser failed on, parked whole and
    recovered as a ``cast_from_zone`` residue whose clause names a land and your
    graveyard, not the card itself (Serra Paragon's "Once during each of your
    turns, you may play a land from your graveyard or cast a permanent spell with
    mana value 3 or less from your graveyard"; Eye of Duskmantle).
    ``test_graveyard_land_play_is_still_a_residue_canary`` retires it."""
    from mtg_utils._card_ir.recovery import SELF, YOURS

    nodes = [c.node for c in unit.iter_concepts()]
    if unit.origin == "static":
        nodes.append(unit.node)
    return any(
        static_mode_tag(n) == "GraveyardCastPermission"
        and "Land" in filter_core_types(getattr(n, "affected", None))
        for n in nodes
    ) or any(
        c.recovered_by == "cast_from_zone"
        and "Graveyard" in c.zones
        and {"Land", YOURS} <= set(c.subject)
        and SELF not in c.subject
        for c in unit.iter_concepts()
    )


def replays_own_permanent(unit: AbilityUnit, c: ConceptNode) -> bool:
    """Whether a ``bounce`` concept returns a permanent you control other than
    this one from the battlefield to its owner's hand (CR 400.7: cast again,
    it is a new object): Whitemane Lion's "return a creature you control",
    Chulane's activated bounce. The card returning only itself is a self-bounce
    (``SelfRef``), a graveyard card is a recall, and a foe returning a
    permanent they control (Zndrsplt's Judgment) replays nothing of yours."""
    if c.concept != "bounce" or not isinstance(c.node, TypedMirrorNode):
        return False
    target = effect_filter(c.node)
    if tag_of(target) == "SelfRef" or filter_controller(target) != "You":
        return False
    if set(filter_inzone_zones(target)) - {"Battlefield"}:
        return False
    return effect_owner_player_scope(unit.node, c.node) not in OPPONENT_ACTOR_TAGS


def _variant_field(inner: object, field: str) -> object:
    """One named field of a variant's INNER payload, across both loads.

    A single-field payload loads as a nested ``MirrorVariant`` whose key IS
    the field name (``{RevealHand: {who: "Opponents"}}`` →
    ``MirrorVariant(key="who", inner="Opponents")``); a multi-field payload
    loads as a typed struct read by attribute. ``None`` when absent.
    """
    if isinstance(inner, MirrorVariant):
        return inner.inner if inner.key == field else None
    v = getattr(inner, field, MISSING)
    return v if _present(v) else None


def static_reveal_who(static_node: TypedMirrorNode) -> str | None:
    """The revealed PLAYER of a ``RevealHand`` static mode, or ``None``.

    Phase models "players play with their hands revealed" as a static whose
    ``mode`` is ``{RevealHand: {who: …}}`` — ``who`` ∈ ``Controller`` (Enduring
    Renewal's self-reveal) / ``Opponents`` (Telepathy) / ``AllPlayers`` (Zur's
    Weirding). The hand_disruption lane gates on the reveal reaching an
    opponent's hand (CR 402.3).
    """
    mode = getattr(static_node, "mode", MISSING)
    if isinstance(mode, MirrorVariant) and mode.key == "RevealHand":
        who = _variant_field(mode.inner, "who")
        return who if isinstance(who, str) else None
    return None


# ── Batch-10 typed accessors (trigger-event / grant / static-mode cluster) ───


def double_triggers_cause_core_types(
    static_node: TypedMirrorNode,
) -> tuple[str, ...] | None:
    """The ``core_types`` of a ``DoubleTriggers`` static's ``EntersBattlefield``
    cause, or ``None`` when the static is not an ETB-cause trigger doubler.

    phase models "an [artifact or creature / permanent] entering … causes a
    triggered ability … to trigger an additional time" as a static whose ``mode``
    is ``{DoubleTriggers: {cause: {EntersBattlefield: {core_types: […]}}}}``
    (Panharmonicon — ``["Artifact", "Creature"]``; Yarok / Elesh Norn — ``[]``,
    the any-PERMANENT form, which subsumes creatures). A non-ETB cause (``Any`` —
    Strionic Resonator; ``CreatureDying`` — Teysa Karlov) and any other static
    return ``None`` — those still open ``trigger_doubling`` via
    :func:`static_mode_tag`, but carry no creature-ETB evidence. CR 603.2 +
    Panharmonicon's 2021-03-19 ruling.
    """
    mode = getattr(static_node, "mode", MISSING)
    if not (isinstance(mode, MirrorVariant) and mode.key == "DoubleTriggers"):
        return None
    cause = _variant_field(mode.inner, "cause")
    if not (isinstance(cause, MirrorVariant) and cause.key == "EntersBattlefield"):
        return None
    cores = _variant_field(cause.inner, "core_types")
    if isinstance(cores, (list, tuple)):
        return tuple(c for c in cores if isinstance(c, str))
    return ()


def is_static_def(node: object) -> bool:
    """Whether a typed node is a static-ability DEF (carries the ``affected`` +
    ``modifications`` field pair — a trigger/ability wrapper carries neither)."""
    return (
        isinstance(node, TypedMirrorNode)
        and getattr(node, "affected", MISSING) is not MISSING
        and getattr(node, "modifications", MISSING) is not MISSING
    )


#: The old name, kept (:func:`is_static_def`).
_is_static_def = is_static_def

_STATIC_DEFS_CACHE_ATTR = "_xw_static_defs"
_EMBLEM_STATIC_DEFS_CACHE_ATTR = "_xw_emblem_static_defs"


def iter_static_defs(
    root: object, *, emblem: bool = False, granted: bool = False
) -> Iterator[TypedMirrorNode]:
    """Every static-ability DEF node reachable from one unit node.

    Yields the unit node itself when it IS a def (a top-level continuous
    ability — Warmonger Hellkite's "All creatures attack each combat if able")
    plus every def inside a nested ``GenericEffect.static_abilities`` list (the
    one-shot conferred form) or a ``CreateEmblem.statics`` list (an emblem's
    granted continuous ability — Narset Transcendent's "Your opponents can't
    cast noncreature spells" ultimate). The modification-less MODE statics
    (``MustAttack`` / ``DoubleTriggers`` / ``CantBeCountered``) never surface
    through :func:`iter_mod_sites` (no modifications to pair with), so the
    mode-read lanes walk defs directly via :func:`static_mode_tag`.
    Cycle-safe, same traversal as :func:`iter_mod_sites`; iterates a per-root
    memoized walk.

    ``emblem`` keeps only the defs an emblem carries (Elspeth, Sun's
    Champion's "You get an emblem with 'Creatures you control get +2/+2 and
    have flying.'"). CR 114.4: "Abilities of emblems function in the command
    zone", so an emblem's static lasts the rest of the game, unlike a one-shot
    ``GenericEffect`` grant (CR 611.2a: those last "as long as stated").
    ``granted`` adds the static defs a ``GrantAbility`` / ``GrantStaticAbility``
    grants inside the walk (:func:`iter_nested_granted_bodies` — The Book of
    Exalted Deeds' "It gains 'You can't lose the game …'"), which the plain
    walk does not descend.
    """
    defs = _static_defs(root, emblem=emblem)
    yield from defs
    if granted:
        seen = {id(d) for d in defs}
        for kind, body in iter_nested_granted_bodies(root):
            if kind == "ability" and _is_static_def(body) and id(body) not in seen:
                seen.add(id(body))
                yield body


def adds_creature_type(static_def: object) -> bool:
    """Whether a continuous effect's modifications make its objects creatures
    (CR 613.1d, layer 4): an ``AddType{core_type: Creature}`` ("is a creature in
    addition to its other types"), or a ``SetCardTypes`` naming Creature
    ("becomes a green Elk creature" — Oko, Thief of Crowns's +1, which replaces
    the other types). The animation read; an anthem over the same set is not a
    payoff of its card type."""
    for mod in getattr(static_def, "modifications", None) or ():
        tag = tag_of(mod)
        if tag == "AddType" and getattr(mod, "core_type", None) == "Creature":
            return True
        if tag == "SetCardTypes" and "Creature" in (
            getattr(mod, "core_types", None) or ()
        ):
            return True
    return False


def granted_card_types(static_def: object) -> tuple[str, ...]:
    """The card types a continuous effect gives its objects without making them
    creatures: an ``AddType`` keeping the prior types (CR 205.1b: "becomes an
    artifact in addition to its other types" — Memnarchitect, Neurok
    Transmuter), or a ``SetCardTypes`` replacing them (CR 205.1a: a Licid's
    "becomes an Aura enchantment", Vraska, Betrayal's Sting's Treasure
    artifact). Empty for an animation (:func:`adds_creature_type`,
    CR 613.1d — Karn's Touch's "becomes an artifact creature"), which this read
    leaves to the animation lanes."""
    if adds_creature_type(static_def):
        return ()
    out: list[str] = []
    for mod in getattr(static_def, "modifications", None) or ():
        tag = tag_of(mod)
        if tag == "AddType":
            types = [getattr(mod, "core_type", None)]
        elif tag == "SetCardTypes":
            types = list(getattr(mod, "core_types", None) or ())
        else:
            continue
        out.extend(t for t in types if isinstance(t, str) and t not in out)
    return tuple(out)


def _static_defs(root: object, *, emblem: bool = False) -> tuple[TypedMirrorNode, ...]:
    if isinstance(root, TypedMirrorNode):
        attr = _EMBLEM_STATIC_DEFS_CACHE_ATTR if emblem else _STATIC_DEFS_CACHE_ATTR
        cached = root.__dict__.get(attr)
        if cached is None:
            cached = tuple(_walk_static_defs(root, emblem=emblem))
            object.__setattr__(root, attr, cached)
        return cached
    return tuple(_walk_static_defs(root, emblem=emblem))


def _walk_static_defs(
    root: object, *, emblem: bool = False
) -> Iterator[TypedMirrorNode]:
    """The static-def walk; with ``emblem``, only the defs under a
    ``CreateEmblem.statics`` list."""
    seen: set[int] = set()
    stack: list[tuple[object, bool]] = [(root, False)]
    while stack:
        node, in_emblem = stack.pop()
        if not isinstance(node, TypedMirrorNode) or id(node) in seen:
            continue
        seen.add(id(node))
        if _is_static_def(node) and (in_emblem or not emblem):
            yield node
        stack.extend((child, in_emblem) for child in effect_children(node))
        for fname in ("static_abilities", "statics"):
            child = getattr(node, fname, MISSING)
            under = in_emblem or (fname == "statics" and tag_of(node) == "CreateEmblem")
            if isinstance(child, TypedMirrorNode):
                stack.append((child, under))
            elif _present(child) and isinstance(child, list):
                stack.extend((c, under) for c in child)


# ``dataclasses.fields()`` rebuilds its tuple on every call; the deep walk
# visits millions of nodes across the 256-lane extraction, so field names are
# cached per node class.
_FIELD_NAMES_BY_CLS: dict[type, tuple[str, ...]] = {}


def _field_names(cls: type[Any]) -> tuple[str, ...]:
    names = _FIELD_NAMES_BY_CLS.get(cls)
    if names is None:
        names = tuple(f.name for f in fields(cls))
        _FIELD_NAMES_BY_CLS[cls] = names
    return names


# Memoized flat walk, stored OUTSIDE the dataclass fields so ``to_dict`` /
# ``__eq__`` / the sidecar JSON never see it. Sound because a mirror tree is
# frozen after build — corrections/synthesis produce new nodes via ``replace``
# rather than mutating, so a subtree's walk can never go stale.
_WALK_CACHE_ATTR = "_xw_typed_walk"


def _typed_nodes(root: object) -> tuple[TypedMirrorNode, ...]:
    """The flat walk behind :func:`_iter_typed_nodes`, as a memoized tuple:
    computed once per ``TypedMirrorNode`` root — the lane extraction
    re-queries the same immutable subtree hundreds of times per card, so the
    repeat traversals collapse to a cached-tuple read."""
    if isinstance(root, TypedMirrorNode):
        cached = root.__dict__.get(_WALK_CACHE_ATTR)
        if cached is None:
            cached = tuple(_walk_typed_nodes(root))
            object.__setattr__(root, _WALK_CACHE_ATTR, cached)
        return cached
    return tuple(_walk_typed_nodes(root))


def _iter_typed_nodes(root: object) -> Iterator[TypedMirrorNode]:
    """Every typed node reachable from ``root`` via dataclass fields /
    variant payloads / lists — the generic deep walk behind the narrow
    unique-tag scans (cycle-safe, field-order agnostic). Iterates the
    memoized flat walk (see :func:`_typed_nodes`)."""
    yield from _typed_nodes(root)


def _walk_typed_nodes(root: object) -> Iterator[TypedMirrorNode]:
    seen: set[int] = set()
    stack: list[object] = [root]
    while stack:
        node = stack.pop()
        if id(node) in seen:
            continue
        seen.add(id(node))
        if isinstance(node, TypedMirrorNode):
            yield node
            for fname in _field_names(type(node)):
                child = getattr(node, fname)
                # Scalar leaves can't recurse — keep them off the stack.
                if isinstance(child, (TypedMirrorNode, MirrorVariant, list)):
                    stack.append(child)
        elif isinstance(node, MirrorVariant):
            stack.append(node.inner)
        elif isinstance(node, list):
            stack.extend(
                c for c in node if isinstance(c, (TypedMirrorNode, MirrorVariant, list))
            )


def has_nested_roll_die(node: object) -> bool:
    """Whether a ``RollDie`` tag (CR 706) is reachable ANYWHERE under
    ``node`` — a die roll buried inside a ``Composite`` cost's
    ``EffectCost`` (Clay Golem's "{6}, Roll a d8: Monstrosity X") or a
    granted quoted ability's chained ``sub_ability`` (Captain Rex Nebula's
    "Crash Land — … roll a six-sided die …" grant) that the flat per-unit
    concept-node walk never surfaces as its own node (both cards' OWN
    top-level nodes decorate ``other`` with no grounding raw). The
    dice_makers lane's structural fallback; :func:`_iter_typed_nodes`'s
    deep field-walk reaches the nested node regardless of which container
    (cost / static / granted-ability chain) carries it.
    """
    return any(tag_of(n) == "RollDie" for n in _iter_typed_nodes(node))


#: The effect tags phase types a coin flip with (CR 705.1):
#: ``FlipCoins{flips: Exactly{count} | UntilLoss}``. The concept map
#: (``core.EFFECT_CONCEPTS``) maps each to ``flip_coin``.
FLIP_COIN_TAGS: frozenset[str] = frozenset({"FlipCoins"})


def is_flip_coin(node: object) -> bool:
    """Whether ``node`` is a coin flip (:data:`FLIP_COIN_TAGS`)."""
    return tag_of(node) in FLIP_COIN_TAGS


def has_nested_flip_coin(node: object) -> bool:
    """Whether a ``FlipCoins`` tag (CR 705.1) is reachable ANYWHERE under
    ``node`` — a coin flip buried inside a granted activated ability's
    ``GrantAbility.definition`` (Frenetic Sliver's "All Slivers have
    '{0}: ... flip a coin ...'") that the flat per-unit concept-node walk
    never surfaces as its own node (the concept node IS the GrantAbility
    modification itself, carrying no ``flip_coin``-mapped tag of its own).
    The ``coin_flip`` lane's structural fallback, the
    :func:`has_nested_roll_die` sibling.
    """
    return any(is_flip_coin(n) for n in _iter_typed_nodes(node))


def iter_flip_outcomes(node: object) -> Iterator[TypedMirrorNode]:
    """Each outcome of every coin flip under ``node`` (a
    ``FlipCoins`` ``win_effect`` / ``lose_effect``, CR 705.2), granted bodies
    included — the drawback outcomes too, which the effect walk leaves out
    (:func:`is_own_drawback`: Frenetic Sliver's "If you win the flip, exile ~
    and return it to the battlefield")."""
    for n in _iter_typed_nodes(node):
        if not is_flip_coin(n):
            continue
        for field in FLIP_OUTCOME_FIELDS:
            outcome = getattr(n, field, None)
            if isinstance(outcome, TypedMirrorNode):
                yield outcome


def has_nested_fight(node: object) -> bool:
    """Whether a ``Fight`` tag (CR 701.14a) is reachable ANYWHERE under
    ``node`` — a fight buried inside a granted trigger (Cherished
    Hatchling's cast-a-Dinosaur grant, Grothama's "Other creatures have
    '... it fights Grothama.'"), a granted activated ability (Setessan
    Tactics' "gain '{T}: ... fights ...'"), a ``CreateEmblem`` (Kiora,
    Master of the Depths' -8), or a token-copy EXCEPTION clause
    (Aggressive Biomancy / Mythos of Illuna's "... except they have
    'When this token enters, ... it fights ...'") — none of which the
    flat per-unit concept-node walk ever surfaces as its own node. The
    ``fight_makers`` lane's structural fallback, the
    :func:`has_nested_roll_die` sibling.
    """
    return any(tag_of(n) == "Fight" for n in _iter_typed_nodes(node))


def fights_between_blockers(node: object) -> bool:
    """Whether every ``Fight`` under ``node`` is between two blocking creatures
    (Dissension in the Ranks: "Target blocking creature fights another target
    blocking creature"). Each defending player blocks with creatures they
    control (CR 509.1a), so with one defending player both fighters are an
    opponent's on your turn and yours on theirs: no creature of yours fights one
    of theirs, as it does when you pick each side (Prey Upon) or two free
    targets (Blood Feud). An attack on two players at once can put your blocker
    beside another player's; leaving that out is this read's own call."""
    fights = [n for n in _iter_typed_nodes(node) if tag_of(n) == "Fight"]
    return bool(fights) and all(
        "Blocking" in filter_predicates(getattr(f, "subject", None))
        and "Blocking" in filter_predicates(getattr(f, "target", None))
        for f in fights
    )


def has_nested_extra_turn(node: object) -> bool:
    """Whether an ``ExtraTurn`` tag (CR 500.7) is reachable ANYWHERE under
    ``node`` — an extra-turn grant buried inside a ``Vote``'s
    ``per_choice_effect`` branch (Expropriate, Plea for Power's "time"
    vote outcome), a ``FlipCoins`` ``win_effect`` (Stitch in
    Time, Ral Zarek's -7), or a static ability's ``GrantAbility.
    definition`` (Ichormoon Gauntlet's granted planeswalker loyalty
    ability) — a modification's ``definition`` is past the reach of
    ``_walk_effects`` (:data:`_EFFECT_WALK_FIELDS`), and the deep walk
    covers every nesting at once. The ``extra_turns`` lane's structural fallback,
    the :func:`has_nested_roll_die` sibling (task #85, phase v0.23.0).

    Also a ``ControlNextTurn`` whose ``grant_extra_turn_after`` is set: Emrakul,
    the Promised End's "After that turn, that player takes an extra turn" rides
    the control effect as a flag, not an ``ExtraTurn`` node. Its rulings confirm
    the extra turn is real ("each ability's effect will create an extra turn"),
    added after the controlled turn (CR 500.7).
    """
    return any(
        tag_of(n) == "ExtraTurn"
        or (
            tag_of(n) == "ControlNextTurn"
            and getattr(n, "grant_extra_turn_after", None) is True
        )
        for n in _iter_typed_nodes(node)
    )


# ── ADR-0037/0038 W1 batch-3 / task #86 — the granted-ability shared descent ─
# ``connive_makers`` and ``opponent_cast_matters`` share one gap shape: the
# card's real trigger lives NESTED inside a GRANTED-ability construct the
# flat per-unit ``AbilityUnit`` walk never surfaces as its own unit. Two
# corpus-verified shapes carry a trigger DEFINITION this way (a node with the
# same ``S_trigger``/``S_triggers`` field shape as a top-level trigger unit's
# own ``.node``, so any predicate written for a top-level trigger — e.g.
# :func:`is_dies_return_trigger`'s sibling — applies unchanged):
#
# * a ``GrantTrigger`` modification's ``trigger`` field — a static ability's
#   granted triggered ability (Security Bypass's Aura grant, Hunting
#   Grounds's Threshold grant, Copycrook's copy-exception grant, Blink's
#   Alien Angel token grant, Tyrant's Familiar's Lieutenant-granted attack
#   trigger, Showstopper's until-end-of-turn dies-trigger grant);
# * a ``CreateEmblem`` effect's ``triggers`` list (Jace, Unraveler of
#   Secrets's -8 ultimate, Garruk, Caller of Beasts's -7 ultimate).
#
# task #86 adds the SIBLING shape a bare ``GrantAbility``/``GrantStaticAbility``
# modification carries — an ABILITY-shaped body (its own ``.definition``
# field, never a trigger def) that phase v0.23.0 now emits fully typed: Arc
# Spitter's Equip-granted "{1}: ~ deals 1 damage to target creature that's
# blocking it.", Deadeye Navigator's soulbond-granted "{1}{U}: Exile ~, then
# return it to the battlefield under your control." Both shapes (trigger and
# ability) now share ONE deep walk + tag dispatch
# (:func:`iter_nested_granted_bodies`) instead of two independent tag-scans —
# :func:`iter_nested_trigger_defs` is now a thin filter over it (the trigger-
# shaped bodies only), and :func:`iter_nested_granted_effect_concepts` walks
# EVERY yielded body (trigger AND ability alike) through the same effect/
# sub_ability/execute chain a top-level unit's own effects walk uses
# (:func:`walk_effect_chain`) — so a granted trigger's ``execute.effect``
# and a granted ability's ``definition.effect`` decorate identically, tagged
# "granted" only by way of never appearing in ``unit.effects`` otherwise.
#
# Soulbond with NO node at all (Thundering Mightmare's soulbond-paired
# grant — ``modifications: []``) stays a no-residue synthesis case, not a
# structural one; see ``tree_synthesis.has_structural_opponent_cast_matters``.
GRANTED_TRIGGER_TAGS = frozenset({"GrantTrigger"})
#: The old name, kept (:data:`GRANTED_TRIGGER_TAGS`).
_GRANTED_TRIGGER_TAGS = GRANTED_TRIGGER_TAGS
GRANTED_ABILITY_TAGS = frozenset({"GrantAbility", "GrantStaticAbility"})
#: The old name, kept (:data:`GRANTED_ABILITY_TAGS`).
_GRANTED_ABILITY_TAGS = GRANTED_ABILITY_TAGS


def iter_nested_granted_bodies(
    node: object,
) -> Iterator[tuple[str, TypedMirrorNode]]:
    """Every ``(kind, body)`` pair reachable under ``node`` via a granted-
    ability-shaped modification (see module note above): ``kind`` is
    ``"trigger"`` for a ``GrantTrigger``'s ``trigger`` field or a
    ``CreateEmblem``'s ``triggers`` list entries (trigger-DEFINITION shaped
    — the same ``.mode``/``.execute`` field shape as a top-level trigger
    unit's own node), or ``"ability"`` for a ``GrantAbility``/
    ``GrantStaticAbility``'s ``definition`` field (ability-DEFINITION
    shaped — ``.effect``/``.cost``/``.sub_ability``, never a trigger's
    ``.mode``). ONE deep walk (:func:`_iter_typed_nodes`), ONE tag dispatch
    — every "read something buried inside a static's grant" lane in this
    module shares this single descent (:func:`iter_nested_trigger_defs`,
    :func:`iter_nested_granted_effect_concepts`) instead of re-deriving its
    own tag-scan.
    """
    for n in _iter_typed_nodes(node):
        t = tag_of(n)
        if t in _GRANTED_TRIGGER_TAGS:
            trig = getattr(n, "trigger", None)
            if isinstance(trig, TypedMirrorNode):
                yield ("trigger", trig)
        elif t == "CreateEmblem":
            trigs = getattr(n, "triggers", MISSING)
            if _present(trigs) and isinstance(trigs, list):
                for trig in trigs:
                    if isinstance(trig, TypedMirrorNode):
                        yield ("trigger", trig)
        elif t in _GRANTED_ABILITY_TAGS:
            definition = getattr(n, "definition", None)
            if isinstance(definition, TypedMirrorNode):
                yield ("ability", definition)


def iter_nested_trigger_defs(node: object) -> Iterator[TypedMirrorNode]:
    """Every trigger DEFINITION node reachable under ``node`` via a
    ``GrantTrigger``/``CreateEmblem`` granted-ability shape (see module note
    above). The connive_makers / opponent_cast_matters shared descent — each
    lane applies its own predicate to the yielded nested trigger defs, the
    same predicate it already applies to a top-level trigger unit's node.
    A thin filter over :func:`iter_nested_granted_bodies` — deliberately
    excludes the ``"ability"`` bodies a bare ``GrantAbility``/
    ``GrantStaticAbility`` yields (no corpus card in the original W1 batch-3
    census wires a TRIGGER through one — only activated/static abilities;
    see :func:`iter_nested_granted_effect_concepts` for the sibling lane
    that DOES want those).
    """
    for kind, body in iter_nested_granted_bodies(node):
        if kind == "trigger":
            yield body


# ADR-0038 W3 batch 2 unit 5 — a NARROW sibling of
# :func:`iter_nested_trigger_defs`, scoped separately (not folded into
# that shared helper — it feeds 4 OTHER already-promoted lanes this batch
# must not perturb) for the ``CreateDelayedTrigger.condition.trigger``
# watcher shape (:func:`is_damage_reflect_trigger_def`'s module note):
# Subira, Tulzidi Caravanner's "Until end of turn, whenever a creature you
# control with power 2 or less deals combat damage to a player, draw a
# card" — the delayed ability's WATCHER trigger def, not co-located with
# its top-level activated-ability unit.
def iter_delayed_trigger_condition_defs(
    node: object, *, next_event: bool = False
) -> Iterator[TypedMirrorNode]:
    """Every trigger DEFINITION node reachable under ``node`` via a
    ``CreateDelayedTrigger`` effect's ``condition {WheneverEvent: trigger}``
    watcher field — with ``next_event`` the one-shot ``WhenNextEvent`` watcher
    too ("When you next cast a spell with {X} in its mana cost this turn" —
    Brass Infiniscope)."""
    tags = ("WheneverEvent", "WhenNextEvent") if next_event else ("WheneverEvent",)
    for n in _iter_typed_nodes(node):
        if tag_of(n) != "CreateDelayedTrigger":
            continue
        cond = getattr(n, "condition", MISSING)
        if not (isinstance(cond, TypedMirrorNode) and tag_of(cond) in tags):
            continue
        trig = getattr(cond, "trigger", MISSING)
        if isinstance(trig, TypedMirrorNode):
            yield trig


def iter_unit_trigger_defs(
    unit: AbilityUnit, *, delayed: bool = False
) -> Iterator[TypedMirrorNode]:
    """Every trigger DEFINITION ``unit`` carries: its own node when the unit is
    a trigger, each trigger it grants (:func:`iter_nested_trigger_defs` — an
    Aura's or Equipment's "Whenever … ", an emblem's), and with ``delayed``
    each delayed trigger's watcher (:func:`iter_delayed_trigger_condition_defs`
    — "Until your next turn, whenever you cast an instant or sorcery spell"). A
    lane applies the same predicate to each."""
    if unit.origin == "trigger":
        yield unit.node
    yield from iter_nested_trigger_defs(unit.node)
    if delayed:
        yield from iter_delayed_trigger_condition_defs(unit.node)


class GrantedTrigger(NamedTuple):
    """A trigger one unit grants, with the object(s) it is granted to."""

    trigger: TypedMirrorNode  # the granted trigger definition
    grantee: object  # the granting def's ``affected``: a filter node or a tag
    chosen: bool  # the grantee is a target the ability chooses


def iter_granted_triggers(unit: AbilityUnit) -> Iterator[GrantedTrigger]:
    """Every trigger ``unit`` grants through a ``GrantTrigger`` modification
    (CR 113.1a: "Abilities can also be granted to objects by rules or
    effects"), paired with who gets it: the granting def's ``affected`` set
    ("Creatures you control gain '…'" — Showstopper; "Enchanted creature has
    '…'" — Infernal Scarring; a soulbond pair — Doom Weaver), or, for "It gains
    '…'" / "those creatures gain '…'", the chosen target the chain threads to it
    (:func:`threaded_grantees` — Clavileño's attacking Vampire, Rabid
    Attack's "target creatures you control"; ``chosen`` marks those). A
    back-reference the thread can't follow stays its tag. The deep mod-site walk
    (:func:`iter_mod_sites`), so a modal arm's or a created token's grant is
    read too (a Pest token's own "When this creature dies" — ``SelfRef``)."""
    chosen = threaded_grantees(unit.node, unit)
    for sdef, mod in iter_mod_sites(unit.node, deep=True):
        if tag_of(mod) not in _GRANTED_TRIGGER_TAGS:
            continue
        trig = getattr(mod, "trigger", None)
        if not isinstance(trig, TypedMirrorNode):
            continue
        target = chosen.get(id(sdef))
        if target is not None:
            yield GrantedTrigger(trig, target, chosen=True)
        else:
            yield GrantedTrigger(trig, static_affected(sdef, unit), chosen=False)


# ADR-0038 W3 batch 2 unit 2 — the typed_spellcast lane's shared nested-mode
# descent. A tribal cast-cost-modifier static (CR 601.2f / 702.2's
# keyword-spell grants: Freerunning, Prowl, Cascade, "costs {N} less") can
# live at three tree positions phase carries with the SAME ``S_static_
# abilities``/``S_definition`` field shape (``.mode`` / ``.affected``):
# top-level (the plain Banneret family — Ballyrush Banneret), nested inside
# a ``GrantStaticAbility`` modification's ``.definition`` (Acolyte of
# Bahamut's "Commander creatures you own have '... Dragon spell ... costs
# {2} less ...'"), or nested inside a created TOKEN's own
# ``static_abilities`` list (The Eleventh Hour's Human token granting
# "Doctor spells you cast cost {1} less"). One predicate over
# :func:`_iter_typed_nodes`'s deep walk covers all three tree positions.
def iter_nested_spellcast_static_modes(node: object) -> Iterator[TypedMirrorNode]:
    """Every node reachable under ``node`` whose ``.mode`` field is a
    ``CastWithKeyword`` or ``ModifyCost`` variant, or the bare
    ``"CastWithFlash"`` (:func:`cast_with_keyword_name`) — the typed_spellcast
    lane's structural source (see module note above)."""
    for n in _iter_typed_nodes(node):
        if static_mode_tag(n) in ("CastWithKeyword", "CastWithFlash", "ModifyCost"):
            yield n


def has_nested_connive(node: object) -> bool:
    """Whether a ``Connive`` tag (CR 701.50a) is reachable inside a nested
    trigger definition under ``node`` — :func:`iter_nested_trigger_defs`'s
    Security Bypass ("Enchanted creature has '... it connives.'") / Copycrook
    (the copy-exception grant) shape, a granted "it connives" trigger the
    flat per-unit concept-node walk never surfaces as its own node. The
    connive_makers lane's structural fallback.
    """
    return any(
        tag_of(m) == "Connive"
        for trig in iter_nested_trigger_defs(node)
        for m in _iter_typed_nodes(trig)
    )


def is_opponent_cast_trigger_def(trig: object) -> bool:
    """Whether a trigger DEFINITION node — a top-level trigger unit's own
    ``.node`` OR a nested def from :func:`iter_nested_trigger_defs` — is CR
    102.2/102.3's opponent-cast punisher shape: a ``SpellCast`` /
    ``SpellCastOrCopy`` mode whose recipient names an opponent. One
    predicate for both tree positions (the opponent_cast_matters lane's own
    top-level read, reused unchanged on the nested shape — Hunting Grounds's
    Threshold grant, Jace's -8 emblem, Blink's Alien Angel token grant).
    """
    if not isinstance(trig, TypedMirrorNode):
        return False
    if trigger_def_event(trig) not in ("cast_spell", "spellcastorcopy"):
        return False
    vt = getattr(trig, "valid_target", None)
    return tag_of(vt) in OPPONENT_ACTOR_TAGS or (
        tag_of(vt) == "Typed" and filter_controller(vt) == "Opponent"
    )


def is_creature_cast_trigger_def(trig: object) -> bool:
    """Whether a trigger DEFINITION node — a top-level trigger unit's own
    ``.node`` OR a nested def from :func:`iter_nested_trigger_defs` — is CR
    701.5a/603.2's creature-spell cast payoff shape: a ``SpellCast`` mode
    whose watched-spell filter carries the Creature core type. One
    predicate for both tree positions (the creature_cast_trigger lane's own
    top-level read, reused unchanged on the nested shape — Garruk, Caller
    of Beasts's -7 emblem, Blink's Alien Angel token grant). Scope-blind by
    design (an opponent-cast watcher and a self-cast watcher both count —
    the lane hard-emits scope "any").
    """
    if not isinstance(trig, TypedMirrorNode):
        return False
    if trigger_def_event(trig) != "cast_spell":
        return False
    return "Creature" in filter_core_types(getattr(trig, "valid_card", None))


def is_creature_etb_trigger_def(trig: object) -> bool:
    """Whether a trigger DEFINITION node — a top-level trigger unit's own
    ``.node`` OR a nested def from :func:`iter_nested_trigger_defs` /
    :func:`iter_delayed_trigger_condition_defs` — is CR 603.6a's creature-ETB
    payoff shape: a ``ChangesZone``/``ChangesZoneAll`` mode landing on the
    battlefield (``trigger_def_event`` normalizes both to ``"enters"``) whose
    watched-object filter carries the Creature core type, OR the compound
    ``entersorattacks`` event (Kindred Discovery's "enters or attacks" —
    still genuinely an ETB payoff for the enters half; CR 603.2's "whenever"
    condition names two alternative events, and this predicate only asserts
    the entering one applies). One predicate for FOUR tree positions
    (mirroring :func:`is_creature_cast_trigger_def`'s shared-descent
    precedent): a top-level trigger unit, a ``GrantTrigger``/``CreateEmblem``
    nested def (Nurturing Presence's Aura grant; Kiora/Huatli/Mila's
    emblems), and a ``CreateDelayedTrigger``'s ``WheneverEvent`` watcher
    (First Day of Class/Rite of Harmony/Theoretical Duplication's "this
    turn" delayed trigger — an Instant/Sorcery installing a temporary ETB
    watcher, not itself an enters event).
    """
    if not isinstance(trig, TypedMirrorNode):
        return False
    if trigger_def_event(trig) not in ENTERS_EVENTS:
        return False
    return "Creature" in filter_core_types(getattr(trig, "valid_card", None))


def combat_damage_hits_opponent(trig: object) -> bool:
    """Whether a trigger DEFINITION fires on combat damage to a player from a
    creature you control — the card itself, one of your creatures, or the
    creature its Equipment or Aura is attached to (:func:`names_attached_object`,
    the caster's own creature, as :func:`damage_to_player_trigger_kind`'s
    callers read it). Only an attacking creature deals combat damage to a player
    (CR 510.1c-d: a blocking creature assigns its damage to the creatures it
    blocks), and it attacks one of its controller's opponents (CR 506.2, 802.2:
    the attacking player's opponents are the defending players), so "that
    player" is an opponent. A trigger on any player's creature ("whenever a
    creature deals combat damage to a player") names no side."""
    if damage_to_player_trigger_kind(trig) != "CombatOnly":
        return False
    src = getattr(trig, "valid_source", None)
    return (
        tag_of(src) == "SelfRef"
        or filter_controller(src) == "You"
        or names_attached_object(src)
    )


def damage_to_player_trigger_kind(trig: object) -> str | None:
    """Whether a trigger DEFINITION node — a top-level trigger unit's own
    ``.node`` OR a nested def from :func:`iter_nested_trigger_defs` — is CR
    119.3/510.1b's damage-connect payoff shape: a ``DamageDone`` mode whose
    recipient (:func:`damage_recipient_is_player`) reaches a player, no
    SUBTYPE-carrying recipient (an object, not a player). ``None`` when not
    this shape; else the typed ``damage_kind`` (``"CombatOnly"`` routes
    combat_damage_matters, anything else damage_to_opp_matters — the SAME
    split :func:`~mtg_utils._analysis.lanes._combat_damage_lanes`
    applies at its top-level read, now shared with the granted-ability
    nested position (Snake Umbra's Aura grant, Talon of Pain's static
    grant, Sword of War and Peace's Equipment grant, Stormbreath Dragon's
    monstrosity grant).
    """
    if not isinstance(trig, TypedMirrorNode):
        return None
    if trigger_def_event(trig) != "deals_damage":
        return None
    vt = getattr(trig, "valid_target", None)
    if vt is None or not damage_recipient_is_player(vt):
        return None
    if filter_subtypes(vt):
        return None  # a SUBTYPE-carrying recipient is an object, not a player
    return trigger_damage_kind(trig)


# ``DamageReceived``-shaped trigger DEFS carry a "reflection" execute tag
# (CR 120.3): ``DealDamage`` (a single target) or ``DamageAll`` (Arcbond's
# "each other creature and each player"). ``DamageEachPlayer`` is excluded —
# a distinct "everyone loses life together" edict, not a reflection.
_DAMAGE_REFLECT_EXECUTE_TAGS: frozenset[str] = frozenset({"DealDamage", "DamageAll"})


def _is_damage_received_mode(mode: object) -> bool:
    """Whether a trigger def's ``mode`` field is CR 120.3's "is dealt
    damage" watcher — the native ``DamageReceived`` tag (Boros Reckoner) OR
    phase's own ``Unknown``-mode fallback wrapping the raw phrase (Donna
    Noble's compound "~ or a creature it's paired with" subject defeats
    phase's mode derivation)."""
    return mode == "DamageReceived" or (
        isinstance(mode, MirrorVariant)
        and mode.key == "Unknown"
        and isinstance(mode.inner, str)
        and "dealt damage" in mode.inner.lower()
    )


def is_damage_reflect_trigger_def(node: object) -> bool:
    """Whether ``node`` is CR 120.3 damage-reflection: "whenever [it] is
    dealt damage, it deals that much damage to X", in either of the two
    shapes phase carries it in:

    * A trigger DEF whose OWN ``mode``/``execute`` are co-located — a
      top-level trigger unit's own node (Donna Noble; the SAME shape
      Boros Reckoner's native top-level form already reads) or a static's
      ``GrantTrigger`` modification's ``trigger`` field (Spiteful Sliver's
      tribal grant).
    * A ``CreateDelayedTrigger`` EFFECT node, whose watcher (``mode``) lives
      on ``condition.trigger`` and whose resulting ability lives on a
      SIBLING ``effect`` field, not co-located with the watcher (Arcbond's
      targeted "whenever THAT creature is dealt damage, it deals that much
      damage to each other creature and each player" — a delayed trigger
      the spell creates, not a trigger the permanent itself carries).

    Reads ``mode``/``execute`` directly — bypassing :func:`trigger_def_event`'s
    normalization (which folds the ``Unknown``-mode case to ``"other"``) —
    so the SAME predicate applies at any nesting depth via
    :func:`_iter_typed_nodes`'s deep walk.
    """
    if not isinstance(node, TypedMirrorNode):
        return False
    if tag_of(node) == "CreateDelayedTrigger":
        cond = getattr(node, "condition", MISSING)
        if not (isinstance(cond, TypedMirrorNode) and tag_of(cond) == "WheneverEvent"):
            return False
        trig = getattr(cond, "trigger", MISSING)
        if not (
            isinstance(trig, TypedMirrorNode)
            and _is_damage_received_mode(getattr(trig, "mode", MISSING))
        ):
            return False
        wrapper = getattr(node, "effect", MISSING)
        if not isinstance(wrapper, TypedMirrorNode):
            return False
        return tag_of(getattr(wrapper, "effect", None)) in _DAMAGE_REFLECT_EXECUTE_TAGS
    if not _is_damage_received_mode(getattr(node, "mode", MISSING)):
        return False
    execute = getattr(node, "execute", MISSING)
    if not isinstance(execute, TypedMirrorNode):
        return False
    return tag_of(getattr(execute, "effect", None)) in _DAMAGE_REFLECT_EXECUTE_TAGS


def mana_restricted_to_multicolored(node: object) -> bool:
    """Whether a ``Mana`` effect's mana is restricted to multicolored spells (CR
    105.2b) — "Spend this mana only to cast a multicolored spell" (Obsidian Obelisk,
    Pillar of the Paruns): :func:`mana_spell_type_restriction` reads ``SpellType:
    Multicolored``."""
    return (
        tag_of(node) == "Mana"
        and isinstance(node, TypedMirrorNode)
        and mana_spell_type_restriction(node) == "Multicolored"
    )


def iter_threaded_target_statics(
    ability_like: object,
    *,
    affected_tag: str = "ParentTarget",
    resets_thread: Callable[[TypedMirrorNode], bool] | None = None,
    effect_tags: frozenset[str] = frozenset(),
) -> Iterator[tuple[object, TypedMirrorNode]]:
    """``(resolved_target_filter, static_def)`` pairs for every
    ``affected_tag``-affected (default ``ParentTarget``) nested static in one
    ability/trigger chain, the target THREADED through the chain.

    ``effect_tags`` also yields ``(resolved_target_filter, effect)`` for each
    effect of one of those tags whose own ``target`` is ``affected_tag`` — an
    effect's back-reference resolved by the same thread ("Target creature you
    control gets +2/+2 until end of turn. Return it to its owner's hand at the
    beginning of the next end step" — Dragon Mask). The thread is followed into a
    delayed trigger's effect ("Whenever that creature attacks the monarch this
    turn, it gains double strike" — Okoye, Mighty and Adored).

    Mirrors the live v14 tracked-target walk over the typed substrate: phase
    parses "target creature gains <kw> / becomes a 1/1" as a ``GenericEffect``
    whose nested static's ``affected`` is ``ParentTarget``, with the real
    target riding the ``GenericEffect``'s own ``target`` (Jump, Gods Willing)
    or an EARLIER effect's target the static re-references — the "It gains X"
    / "It becomes a 0/0" idiom ("Untap target creature. It gains reach" — Aim
    High; Cyclone Sire's land animate), resolved by threading the most recent
    non-ParentTarget filter through the ``effect`` / ``sub_ability`` /
    ``execute`` chain. Callers apply their own gates on the resolved filter.

    ``affected_tag="TrackedSet"`` reads the plural back-reference instead —
    "those creatures gain X" over the chain's own targets (phase v0.94.0's
    Arm the Cathars). ``resets_thread`` names the effects that END the thread
    (the caller's call: e.g. a token producer or a mass effect, after which
    "it" / "those" no longer names a chosen target); such an effect clears
    the tracked target instead of supplying one. :func:`ends_group_thread`
    threads the other half: only the group a mass effect acted on.
    """
    tracked: object | None = None
    seen: set[int] = set()
    queue: list[object] = [ability_like]
    while queue:
        node = queue.pop(0)
        if not isinstance(node, TypedMirrorNode) or id(node) in seen:
            continue
        seen.add(id(node))
        execute = getattr(node, "execute", MISSING)
        if isinstance(execute, TypedMirrorNode):
            queue.append(execute)
        eff = getattr(node, "effect", MISSING)
        if isinstance(eff, TypedMirrorNode) and id(eff) not in seen:
            seen.add(id(eff))
            tgt = getattr(eff, "target", MISSING)
            if resets_thread is not None and resets_thread(eff):
                tracked = None
            elif _names_objects(tgt):
                tracked = tgt
            if (
                tag_of(eff) in effect_tags
                and tracked is not None
                and tag_of(tgt) == affected_tag
            ):
                yield tracked, eff
            if tag_of(eff) == "CreateDelayedTrigger":
                delayed = getattr(eff, "effect", MISSING)
                if isinstance(delayed, TypedMirrorNode):
                    queue.append(delayed)
            if tag_of(eff) == "GenericEffect" and tracked is not None:
                nested = getattr(eff, "static_abilities", MISSING)
                sts = nested if _present(nested) and isinstance(nested, list) else []
                for st in sts:
                    if tag_of(getattr(st, "affected", None)) == affected_tag:
                        yield tracked, st
            sub2 = getattr(eff, "sub_ability", MISSING)
            if isinstance(sub2, TypedMirrorNode):
                queue.append(sub2)
            # "Target creature gains your choice of vigilance, lifelink, or
            # indestructible" (Gideon Blackblade, Orcish Medicine): each choice
            # is a ``ChooseOneOf`` branch granting to the threaded target.
            if tag_of(eff) == "ChooseOneOf":
                branches = getattr(eff, "branches", MISSING)
                if _present(branches) and isinstance(branches, list):
                    queue.extend(branches)
        sub = getattr(node, "sub_ability", MISSING)
        if isinstance(sub, TypedMirrorNode):
            queue.append(sub)


def _chosen_target_statics(
    ability_like: object, unit: AbilityUnit | None = None
) -> tuple[tuple[object, TypedMirrorNode], ...]:
    """The ``(chosen target, static def)`` pairs behind :func:`threaded_grantees`,
    walked once per ability node: "it" (``ParentTarget`` — Snakeskin Veil,
    Jump), then "those creatures" over the chain's own targets (``TrackedSet``:
    phase v0.94.0 parses Arm the Cathars' "target creature gets +3/+3, up to
    one other target creature gets +2/+2, … Those creatures gain vigilance" as
    a Pump chain ending in a ``GenericEffect`` whose static is
    ``TrackedSet``-affected). A token producer or a mass effect ends that
    second thread (:func:`ends_target_thread`): "create a token. It gains
    haste" tracks the made token, and "put a +1/+1 counter on each creature
    you control. Those creatures gain vigilance" (Ajani Goldmane, a
    ``PutCounterAll``) tracks a board filter, never a chosen target; given the
    ``unit`` whose node ``ability_like`` is, so does a population mark. CR
    115.1 / 613.1f."""
    if not isinstance(ability_like, TypedMirrorNode):
        return ()
    return memo_on(
        ability_like,
        "_xw_chosen_target_statics"
        if unit is None
        else "_xw_chosen_target_statics_unit",
        lambda node: (
            *iter_threaded_target_statics(node),
            *iter_threaded_target_statics(
                node,
                affected_tag="TrackedSet",
                resets_thread=lambda eff: ends_target_thread(eff, unit),
            ),
        ),
    )


def threaded_grantees(
    ability_like: object, unit: AbilityUnit | None = None
) -> dict[int, object]:
    """The chosen target each back-referencing static of one ability lands on,
    as ``{id(static def): target filter}``: "Untap target creature. It gains
    reach" (Aim High), "Those creatures gain vigilance" after two targeted pumps
    (Arm the Cathars). A static with its own ``affected`` filter, or one whose
    back-reference the thread can't follow, has no entry: the caller falls back
    to the def's ``affected``. The mass-effect half ("each creature you control
    … those creatures gain") is :func:`group_grant_statics`; ``unit`` as
    there."""
    out: dict[int, object] = {}
    for target, static_def in _chosen_target_statics(ability_like, unit):
        out.setdefault(id(static_def), target)
    return out


#: The modifications that hand an object a quoted ability (CR 613.1f: layer 6,
#: ability-adding effects): a triggered one (Feign Death's "When this creature
#: dies, return it …") or an activated / static one ("{T}: Return target nonland
#: permanent …"). The ``mod_tags`` a caller hands :func:`unit_keyword_grants` for
#: a quoted ability rather than a keyword.
ABILITY_GRANT_MOD_TAGS: frozenset[str] = _GRANTED_TRIGGER_TAGS | _GRANTED_ABILITY_TAGS
_ADD_KEYWORD: frozenset[str] = frozenset({"AddKeyword"})


def iter_deep_target_grants(
    root: object, *, mod_tags: frozenset[str] = _ADD_KEYWORD
) -> Iterator[tuple[object, TypedMirrorNode]]:
    """``(local_target_filter, AddKeyword_mod)`` pairs for every
    ``GenericEffect`` leaf under ``root`` with a LOCAL Typed target and a
    ``ParentTarget``-affected AddKeyword static.

    Mirrors the live DEEP marker (``project._deep_single_target_grant``
    shapes): the same leaf phase structures for a trigger-conferred grant
    ("target artifact creature you control … gains indestructible" —
    Aethershield Artificer), a modal arm, a Saga chapter, or a quoted
    GrantAbility definition — the flat threaded walk
    (:func:`threaded_grantees`) never descends there. LOCAL target
    only (the "It gains X" tracked idiom stays with the flat walk, exactly
    the live split). CR 700.2.
    """
    for n in _iter_typed_nodes(root):
        if tag_of(n) != "GenericEffect":
            continue
        tgt = getattr(n, "target", MISSING)
        if not _present(tgt) or tag_of(tgt) not in ("Typed", "Or", "And"):
            continue
        nested = getattr(n, "static_abilities", MISSING)
        for st in nested if _present(nested) and isinstance(nested, list) else []:
            if tag_of(getattr(st, "affected", None)) != "ParentTarget":
                continue
            mods = getattr(st, "modifications", MISSING)
            for mod in mods if _present(mods) and isinstance(mods, list) else []:
                if tag_of(mod) in mod_tags:
                    yield tgt, mod


def spell_count_at_least(root: object) -> int:
    """The largest ``count`` of any ``YouCastSpellCountAtLeast`` condition on
    the card (``0`` when none).

    phase gates "Activate only if you've cast two or more spells this turn"
    (Xerex Strobe-Knight) as an activation-restriction condition ``{type:
    YouCastSpellCountAtLeast, count: 2}`` — the CONDITION form of the
    second-spell velocity payoff (the trigger form rides the
    ``NthSpellThisTurn`` constraint, :func:`trigger_constraint_tag`). The tag
    is unique to conditions, so the deep typed scan is precise. CR 601.
    """
    best = 0
    for n in _iter_typed_nodes(root):
        if tag_of(n) == "YouCastSpellCountAtLeast":
            c = getattr(n, "count", None)
            if isinstance(c, int) and c > best:
                best = c
    return best


def counts_behind_another_player(root: object) -> frozenset[int]:
    """The ids of the ``ObjectCount`` nodes under ``root`` that count your own
    objects in a comparison another player wins: "each opponent who controls
    more artifacts than you" (Ward of Bones), "if an opponent controls more
    lands than you". The check is for having FEWER of them, so the count is no
    reason to play more."""
    out: set[int] = set()
    for n in _iter_typed_nodes(root):
        if tag_of(n) != "QuantityComparison":
            continue
        sides = []
        for side in (getattr(n, "lhs", None), getattr(n, "rhs", None)):
            qty = getattr(side, "qty", None) if tag_of(side) == "Ref" else None
            if tag_of(qty) != "ObjectCount":
                break
            sides.append((qty, filter_controller(getattr(qty, "filter", None))))
        if len(sides) != 2:
            continue
        (lq, lc), (rq, rc) = sides
        comp = getattr(n, "comparator", None)
        if comp in ("GT", "GE") and rc == "You" and lc not in (None, "You"):
            out.add(id(rq))
        elif comp in ("LT", "LE") and lc == "You" and rc not in (None, "You"):
            out.add(id(lq))
    return frozenset(out)


def spell_velocity_static_two(root: object) -> bool:
    """True when a ``QuantityComparison`` (or the ``OnlyIfQuantity`` replacement-
    condition variant sharing the identical comparator/lhs/rhs shape — Effortless
    Master's ETB "enters with two +1/+1 counters if you've cast two or more spells
    this turn") gates a payoff on "you've cast two or more spells this turn" —
    ``lhs`` a ``Ref`` over this turn's ``SpellsCast`` (``scope: Controller``),
    comparator ``GE`` with ``rhs == 2`` (or the equivalent ``GT`` / ``rhs == 1``).

    The STATIC-CONDITION form of second_spell_matters (b3 recall): Brightspear
    Zealot's "gets +2/+0 as long as you've cast two or more spells this turn"
    hangs the count on a continuous-ability ``condition`` — a
    ``QuantityComparison`` — distinct from the ``YouCastSpellCountAtLeast``
    activation restriction (:func:`spell_count_at_least`, the Xerex Strobe-Knight
    "activate only if" form) and the ``NthSpellThisTurn`` trigger constraint
    (:func:`trigger_constraint_tag`, the Cori-Steel Cutter "your second spell"
    form). The threshold is pinned to exactly two-or-more so a "three or more
    spells" velocity payoff (Arclight Phoenix — a broader lane, not the
    second-spell counter) never fires, and the ``Controller`` scope excludes an
    opponent-cast watcher (Captain Mar-Vell). CR 603.2.
    """
    for n in _iter_typed_nodes(root):
        if tag_of(n) not in ("QuantityComparison", "OnlyIfQuantity"):
            continue
        lhs = getattr(n, "lhs", None)
        qty = getattr(lhs, "qty", None) if lhs is not None else None
        if qty is None or not spells_cast_this_turn(qty):
            continue
        if getattr(qty, "scope", None) != "Controller":
            continue
        comp = getattr(n, "comparator", None)
        rhs = getattr(n, "rhs", None)
        rv = getattr(rhs, "value", None) if rhs is not None else None
        if (comp == "GE" and rv == 2) or (comp == "GT" and rv == 1):
            return True
    return False


# ── Batch-11 typed accessors (replacement / damage-trigger / tap / library) ──


def replacement_event_tag(node: TypedMirrorNode) -> str:
    """The ``event`` of a replacement node (``"CreateToken"`` / ``"AddCounter"``
    / ``"DamageDone"`` / ``"Moved"`` …), ``""`` when absent. CR 614.1a — the
    event discriminator splits the token / counter / damage doubler lanes.
    """
    ev = getattr(node, "event", MISSING)
    return ev if isinstance(ev, str) else ""


def replacement_qty_mod(node: TypedMirrorNode) -> tuple[str, int] | None:
    """``(kind, n)`` of a replacement's ``quantity_modification``, or ``None``.

    phase types the CR 614 quantity rewrites as a tagged node — ``Times``
    (factor: Doubling Season x2), ``Plus`` (value: Hardened Scales +1),
    ``Minus`` (Vizier of Remedies), ``Prevent``, ``Half``. The doubler lanes
    gate on the INCREASE kinds; a reducer/denial never fires.
    """
    qm = getattr(node, "quantity_modification", MISSING)
    if not _present(qm):
        return None
    t = tag_of(qm)
    if t is None:
        return None
    f = getattr(qm, "factor", None)
    v = getattr(qm, "value", None)
    n = f if isinstance(f, int) else (v if isinstance(v, int) else 0)
    return (t, n)


def replacement_damage_mod(node: TypedMirrorNode) -> str | None:
    """The tag of a replacement's ``damage_modification`` (``Double`` /
    ``Triple`` / ``Plus`` / ``Minus`` / ``LifeFloor`` …), or ``None`` when the
    node carries none (a pure prevention/redirect shield — Palisade Giant).
    CR 614.1a + 120.3.
    """
    return tag_of(getattr(node, "damage_modification", None))


def replacement_counter_match(node: TypedMirrorNode) -> str:
    """The counter KIND a replacement's ``counter_match`` names (``"P1P1"`` /
    ``"M1M1"``), ``""`` when kindless/absent. CR 122.1.
    """
    cm = getattr(node, "counter_match", MISSING)
    if _present(cm) and tag_of(cm) == "OfType":
        d = getattr(cm, "data", None)
        return d if isinstance(d, str) else ""
    return ""


def replacement_shield_kind(node: TypedMirrorNode) -> str | None:
    """The tag of a replacement's ``shield_kind`` (``Prevention`` — the CR 615
    prevention-shield membership on a DamageDone replacement, Palisade Giant
    family), or ``None``. Deliberately does NOT read ``redirect_target`` —
    the redirect lane is a settled KEPT (phase drops the redirect side on all
    but 8 corpus replacements).
    """
    sk = getattr(node, "shield_kind", MISSING)
    if isinstance(sk, MirrorVariant):
        return sk.key
    if isinstance(sk, TypedMirrorNode):
        return tag_of(sk)
    return None


def replacement_token_owner_scope(node: TypedMirrorNode) -> str:
    """The ``token_owner_scope`` of a ``CreateToken`` replacement (``"You"``
    — Doubling Season / Parallel Lives; ``""`` for the symmetric Primal
    Vigor form). The give-away gate (checklist #2) reads it.
    """
    s = getattr(node, "token_owner_scope", MISSING)
    return s if isinstance(s, str) else ""


#: The ``quantity_modification`` kinds that raise a replacement's count (CR
#: 614.1a): Doubling Season's ``Times 2``, Hardened Scales' ``Plus 1``. A
#: ``Minus`` reducer (Vizier of Remedies, Halving Season) is none.
INCREASE_QTY_MODS: frozenset[str] = frozenset({"Times", "Plus"})


def token_doubler_kinds(
    tree: ConceptTree,
) -> tuple[tuple[tuple[str, ...], tuple[str, ...]], ...]:
    """The token kinds each of a card's token-count increases is restricted to
    (:func:`replacement_token_types`): one entry per ``CreateToken`` replacement
    with an increase (:data:`INCREASE_QTY_MODS`) that no opponent alone gets
    (CR 111.2: the creator owns the token). ``((), ())`` doubles every token
    (Doubling Season, Primal Vigor), ``((), ("Creature",))`` creature tokens only
    (Ojer Taq), ``(("Treasure",), ())`` one subtype. Empty for a card with none:
    a doubler an effect sets up for a turn (Kaya, Geist Hunter's -2) is an
    effect, not a static replacement, and names no kind; Xorn's extra Treasure
    carries no count change."""
    out: list[tuple[tuple[str, ...], tuple[str, ...]]] = []
    for unit in tree.units:
        if unit.origin != "replacement":
            continue
        node = unit.node
        if (
            replacement_event_tag(node) != "CreateToken"
            or replacement_token_owner_scope(node) == "Opponent"
        ):
            continue
        qm = replacement_qty_mod(node)
        if qm is not None and qm[0] in INCREASE_QTY_MODS:
            out.append(replacement_token_types(node))
    return tuple(out)


def replacement_token_types(
    node: TypedMirrorNode,
) -> tuple[tuple[str, ...], tuple[str, ...]]:
    """``(subtypes, core_types)`` a ``CreateToken`` replacement is restricted to,
    read off its ``condition``: the ``TokenSubtypeMatches`` subtypes ("If you would
    create a Treasure token" — Xorn; Academy Manufactor's Clue / Food / Treasure)
    and the ``TokenCoreTypeMatches`` core types ("one or more artifact tokens" —
    Stridehangar Automaton), through ``And`` / ``Or`` (Fisher's Talent's
    ``And[ClassLevelGE, TokenSubtypeMatches]``). A ``Not`` is not entered: a negated
    kind is not the kind the card watches. Both empty for an unrestricted
    replacement (Doubling Season), which watches every token. (Not
    ``lanes._shared._condition_leaves``: the lanes import this module, and that
    walk keeps ``Not``-wrapped leaves.)
    """
    subtypes: list[str] = []
    cores: list[str] = []

    def walk(cond: object) -> None:
        t = tag_of(cond)
        if t in ("And", "Or"):
            for c in getattr(cond, "conditions", ()) or ():
                walk(c)
            return
        if t == "TokenSubtypeMatches":
            acc, vals = subtypes, getattr(cond, "subtypes", ())
        elif t == "TokenCoreTypeMatches":
            acc, vals = cores, getattr(cond, "core_types", ())
        else:
            return
        for v in vals or ():
            if isinstance(v, str) and v not in acc:
                acc.append(v)

    walk(getattr(node, "condition", None))
    return tuple(subtypes), tuple(cores)


def damage_filter_scope(node: TypedMirrorNode, field: str) -> str | None:
    """The player scope of a DamageDone replacement's ``damage_target_filter``
    / ``damage_source_filter``, or ``None`` when absent.

    Three phase shapes: a bare string (``"CreatureOnly"`` — Blind Fury) →
    ``"objects"`` (no player reach); a variant ``{Player: {player}}`` /
    ``{PlayerOrPermanentsControlledBy: {player}}`` → the named player's scope
    (Gisela: Opponent → ``"opponents"``; Ali from Cairo: Controller →
    ``"you"``); a ``Typed`` object filter (Gratuitous Violence's creature
    source) → ``"objects"``. Checklist #5: direction reads the filter's OWN
    player node, never a summary scope.
    """
    f = getattr(node, field, MISSING)
    if not _present(f):
        return None
    if isinstance(f, str):
        return "objects"
    if isinstance(f, MirrorVariant):
        if f.key in ("Player", "PlayerOrPermanentsControlledBy"):
            ply = _variant_field(f.inner, "player")
            return _scope_from_player_node(ply) or "any"
        return "objects"
    if isinstance(f, TypedMirrorNode):
        if tag_of(f) in ("Typed", "Or", "And"):
            return "objects"
        return _scope_from_player_node(f) or "objects"
    return None


def redirects_damage_from_you(node: TypedMirrorNode) -> bool:
    """Whether ``node`` is a redirection effect shielding you (CR 614.9: a
    redirection effect replaces damage dealt to one battle, creature,
    planeswalker or player with the same damage dealt to another). Two
    phase shapes:

    * a ``CreateDamageReplacement`` effect whose ``target_filter`` names you
      (alone, or you and permanents you control) and whose ``redirect_to``
      sends the damage elsewhere — Gideon's Sacrifice, Harm's Way, Saving
      Grace, Nova Pentacle;
    * the static form, a ``DamageDone`` replacement whose
      ``damage_target_filter`` names you and whose ``redirect_target`` is the
      new recipient — "All damage that would be dealt to you is dealt to
      enchanted creature instead" (Pariah, Pariah's Shield, With Great
      Power . . .), "… to you and other permanents you control is dealt to ~
      instead" (Palisade Giant, Ancient Adamantoise), the Bodyguard
      soldiers. phase also stamps a ``Prevention`` shield kind on it, which
      is why ``damage_prevention`` reads it too.

    A redirect watching an opponent (Soltari Guerrillas' "would deal combat
    damage to an opponent") or a creature (Treacherous Link's curse) is not
    one. A life floor (Worship: "damage that would reduce your life total to
    less than 1 reduces it to 1 instead") moves no damage anywhere — its
    rulings say the damage is still dealt — so it is ``board_protection``,
    never a redirect.
    """
    if tag_of(node) == "CreateDamageReplacement":
        return (
            _present(getattr(node, "redirect_to", MISSING))
            and damage_filter_scope(node, "target_filter") == "you"
        )
    return (
        replacement_event_tag(node) == "DamageDone"
        and _present(getattr(node, "redirect_target", MISSING))
        and damage_filter_scope(node, "damage_target_filter") == "you"
    )


def trigger_counter_filter(trig: TypedMirrorNode) -> tuple[str, int]:
    """``(counter_type, threshold)`` of a ``CounterAdded`` trigger's
    ``counter_filter`` (``("lore", 3)`` — a Saga chapter, CR 714.2b;
    ``("P1P1", 0)`` — Scurry Oak; ``("", 0)`` when kindless/absent).

    The typed Saga gate: 723 of the 798 CounterAdded triggers are Saga
    chapters, and the ``lore`` counter_type is a CLEANER discriminator than
    live's type_line sniff.

    ADR-0038 W4 giant batch: a THRESHOLD-less filter (no chapter number —
    a bare "whenever a +1/+1 counter is put on ~" trigger, Fathom Mage /
    Enduring Scalelord / Knighted Myr) loads the mirror runtime's untagged
    single-field collapse (:class:`MirrorVariant`, ``key="counter_type"``)
    instead of the full ``counter_filter`` struct — the struct shape only
    survives loading when a SECOND field (``threshold``) is also present.
    Both encodings are read here so the P1P1-specific placement-trigger arm
    (``_plus_one_matters``) and the Saga gate see the SAME kind regardless
    of which shape a given filter loaded as.
    """
    cf = getattr(trig, "counter_filter", MISSING)
    if not _present(cf):
        return ("", 0)
    if isinstance(cf, MirrorVariant):
        if cf.key == "counter_type" and isinstance(cf.inner, str):
            return (cf.inner, 0)
        return ("", 0)
    ct = getattr(cf, "counter_type", None)
    th = getattr(cf, "threshold", None)
    return (
        ct if isinstance(ct, str) else "",
        th if isinstance(th, int) else 0,
    )


def trigger_caster_scope(trig: TypedMirrorNode) -> str | None:
    """The cast-PLAYER scope of a ``SpellCast`` trigger's ``valid_target`` —
    ``"you"`` for the "whenever YOU cast" form (Lys Alana — ``Controller``),
    ``"opponents"`` for the opponent punisher, ``None`` for the symmetric
    "a player casts" hoser (Elvish Handservant — no valid_target). The typed
    you-cast discriminator that replaces live's ``_self_cast_oracle`` regex
    gate. CR 603.2 + 102.2.
    """
    vt = getattr(trig, "valid_target", MISSING)
    if not _present(vt):
        return None
    return _scope_from_player_node(vt)


def settap_state(node: TypedMirrorNode) -> str | None:
    """The ``state`` tag of a ``SetTapState`` effect (``Tap`` / ``Untap``),
    or ``None``. CR 701.26a.
    """
    return tag_of(getattr(node, "state", None))


def skipped_step(node: TypedMirrorNode) -> str | None:
    """The step or phase a ``SkipNextStep`` effect skips: the step's name for a
    ``Step`` (``Untap``, ``Draw``), else the phase's tag (``CombatPhase``), or
    ``None``. CR 500.1 (a turn's phases and steps), 502.3 (the untap step)."""
    step = getattr(node, "step", None)
    if tag_of(step) == "Step":
        return getattr(step, "data", None)
    return tag_of(step)


def player_filter_tag(node: TypedMirrorNode) -> str | None:
    """The ``player_filter`` tag of a ``DamageAll`` / ``DamageEachPlayer``
    effect (``All`` — the symmetric Pestilence form; ``Opponent`` — the
    one-sided Witty Roastmaster form), or ``None`` when the sweep never
    reaches players (Pyroclasm). CR 102.2/102.3 — the each-PLAYER vs
    each-OPPONENT split is the whole gate.
    """
    return tag_of(getattr(node, "player_filter", None))


def double_target_kind(node: TypedMirrorNode) -> str | None:
    """The ``target_kind`` tag of a one-shot ``Double`` effect (``Counters``
    — Vorel; ``LifeTotal``; ``ManaPool``; ``None`` for the power doublers).
    The counter_doubling arm gates on ``Counters`` exactly. CR 122.1.
    """
    return tag_of(getattr(node, "target_kind", None))


def node_duration(node: object) -> str | None:
    """The ``duration`` of an ability/effect wrapper, normalized to its tag
    string (``"UntilHostLeavesPlay"`` — the O-Ring exile duration, CR 611.2b;
    ``"UntilEndOfTurn"``; the parameterized ``{UntilNextStepOf: …}`` → its
    KEY). ``None`` when absent.
    """
    d = getattr(node, "duration", MISSING)
    if isinstance(d, str):
        return d
    if isinstance(d, MirrorVariant):
        return d.key
    if isinstance(d, TypedMirrorNode):
        return tag_of(d)
    return None


def _player_scope_tag(ps: object) -> str | None:
    """The actor tag of a ``player_scope`` value (tagged node / variant / string)."""
    if isinstance(ps, TypedMirrorNode):
        return tag_of(ps)
    if isinstance(ps, MirrorVariant):
        return ps.key
    return ps if isinstance(ps, str) else None


#: ``AllExcept.exclude`` tags naming the ability's own controller.
_SELF_EXCLUDE_TAGS: frozenset[str] = frozenset({"Controller", "You"})


#: "each other player": an ``AllExcept`` ``player_scope`` that excludes the
#: ability's controller. CR 102.3 makes a teammate one of the other players, so
#: each read decides what it means (reach: ``"each"``).
OTHERS_SCOPE = "Others"

#: "You and that player each …": a ``player_scope`` naming you and one other
#: player (``AnyOf[Controller, X]``; the other is an opponent on every card that
#: prints it — "you and target opponent", "you and that player" off combat
#: damage to a player, "an opponent" — Farsight Adept, Black Widow, Intel
#: Expert, Infernal Offering). Two players act, never every player: its reach
#: (:func:`effect_player_reach`) is an opponent's, and you act too
#: (:data:`YOUR_ACTORS`).
YOU_AND_OPPONENT_SCOPE = "YouAndOpponent"

#: every player's option ("any player may …"): reach reads it as ``"each"``; no
#: one is forced, so it is no edict actor.
ANY_PLAYER_SCOPE = "AnyPlayer"

#: a player the card picks out — the players who chose a vote's outcome (Master of
#: Ceremonies' "for each player who chose money"), a villainous choice's "that
#: player" (Damocles Base). Nobody is targeted; reach reads it as ``"target"`` (a
#: player the card chooses) and an edict as opponents.
CHOSEN_PLAYER_SCOPE = "ChosenPlayer"


def _any_of_members(ps: object) -> tuple[str, ...]:
    """The players an ``AnyOf`` ``player_scope`` names, each as its tag ("you and
    target opponent each draw a card" — Farsight Adept: one effect on
    ``ScopedPlayer`` under ``AnyOf[Controller, TargetPlayer]``), else ``()``."""
    if tag_of(ps) != "AnyOf":
        return ()
    return tuple(
        t for f in getattr(ps, "filters", None) or () if (t := _player_scope_tag(f))
    )


def _owner_scope_tag(ps: object, root: object) -> str | None:
    """A wrapper's ``player_scope`` tag, with "each other player" — an
    ``AllExcept`` that excludes the ability's controller — resolved to
    ``"Others"``. Phase v0.104.0 writes Oft-Nabbed Goat's "its owner draws … and
    each other player loses that much life" as ``AllExcept{exclude:
    ParentObjectTargetOwner}`` on the card's own dies trigger, whose parent
    object is the card itself; on any other trigger that object is a target
    (Fractured Identity), so it stays ``AllExcept``.

    Two relational scopes that name only opponents read as ``"Opponent"``: the
    players the source attacked this turn (``OpponentAttacked`` — Angel of
    Destiny; a player attacked is a defending player, one of the attacking
    player's opponents — CR 506.2, 506.2a) and "each
    opponent who controls / doesn't control …" (``ControlsCount`` over the
    opponents — Nicol Bolas, Dragon-God; Thornbow Archer). ``ControlsCount``
    over every player keeps its tag ("each player who controls the most lands"
    — Tectonic Hellion), which the edict read takes for each player."""
    if isinstance(ps, str):  # an actor the owner walk resolved (a choice, a label)
        return None if ps == "You" else ps
    members = _any_of_members(ps)
    if len(members) == 2 and any(m in _SELF_EXCLUDE_TAGS for m in members):
        return YOU_AND_OPPONENT_SCOPE  # "you and that player each draw two cards"
    tag = _player_scope_tag(ps)
    if tag == "OpponentAttacked" or (
        tag == "ControlsCount"
        and _player_scope_tag(getattr(ps, "relation", None)) in OPPONENT_ACTOR_TAGS
    ):
        return "Opponent"
    if tag == "VotedFor":
        # the players who chose a vote's outcome, outside friend-or-foe (whose
        # side the owner walk reads off its label).
        return CHOSEN_PLAYER_SCOPE
    if tag != "AllExcept":
        return tag
    excluded = tag_of(getattr(ps, "exclude", None))
    if excluded in _SELF_EXCLUDE_TAGS or (
        excluded == "ParentObjectTargetOwner"
        and tag_of(getattr(root, "valid_card", None)) == "SelfRef"
    ):
        return OTHERS_SCOPE
    return tag


# Effect nodes that pick one of several alternatives (``_EFFECT_LIST_FIELDS``
# minus the modes): the alternatives are still the clause that holds the node,
# so a branch wrapper with no ``player_scope`` of its own is done by whoever
# does that clause.
_BRANCHING_EFFECT_TAGS = frozenset(BRANCH_LISTS)
_BRANCH_LIST_FIELDS = tuple(f for f in _EFFECT_LIST_FIELDS if f != "mode_abilities")

_OWNER_INDEX_CACHE_ATTR = "_xw_owner_index"


class _OwnerIndex(NamedTuple):
    """id(effect node) → (owner wrapper, its actor: a ``player_scope`` node or an
    actor tag string); id(any node) → the alternatives it sits in ({id of the
    choosing node: which alternative})."""

    owners: dict[int, tuple[TypedMirrorNode, object]]
    paths: dict[int, dict[int, object]]
    #: ids of the nodes inside a branch the controller doesn't decide, or only a
    #: natural top die face reaches (``branches.uncertain_list`` /
    #: ``branches.natural_top_only`` — the branches the certain records prune).
    uncertain: set[int]
    #: id(node) → the actor facing the choice it sits in, when another player
    #: makes that choice (:data:`_CHOOSER_ACTORS`).
    facing: dict[int, str]
    #: id(a ``sub_ability`` wrapper) → the clause it continues.
    sub_parents: dict[int, TypedMirrorNode]
    #: id(an ``else_ability`` wrapper) → the conditional clause it is the
    #: "otherwise" of.
    else_parents: dict[int, TypedMirrorNode]
    #: id(a mode's wrapper, ``mode_abilities``) → the clause that chooses it.
    mode_parents: dict[int, TypedMirrorNode]


# The player facing a choice another player makes — a ``ChooseOneOf``'s
# non-controller ``chooser`` (a villainous choice, CR 701.55a). Its branches name
# that player as ``ScopedPlayer`` ("They sacrifice a nontoken creature of their
# choice" — Damocles Base); :func:`effect_facing_player` hands the reads that
# resolve ``ScopedPlayer`` this side. Damocles Base's "that player" and a target's
# controller or owner are a player the card picks out (:data:`CHOSEN_PLAYER_SCOPE`);
# a defending player (CR 506.2) and "each opponent who lost 3 or more life"
# (Davros's ``PlayerAttribute``) are opponents.
_CHOOSER_ACTORS: dict[str, str] = {
    "Opponent": "Opponent",
    "DefendingPlayer": "Opponent",
    "PlayerAttribute": "Opponent",
    "ChosenPlayer": CHOSEN_PLAYER_SCOPE,
    "ParentObjectTargetController": CHOSEN_PLAYER_SCOPE,
    "ParentObjectTargetOwner": CHOSEN_PLAYER_SCOPE,
}
# The actor of a choice its holding wrapper offers to more players than the
# controller (``optional_for``): "any player may sacrifice two lands … or have this
# deal 5 damage to that player" (Worms of the Earth) — every player's option, not an
# each-player instruction (:data:`ANY_PLAYER_SCOPE`).
_OPTION_ACTORS: dict[str, str] = {
    "AnyPlayer": ANY_PLAYER_SCOPE,
    "AnyOpponent": "Opponent",
    "AnyOtherPlayer": OTHERS_SCOPE,
}


def _option_actor(holder: object, scope: object) -> object:
    """The actor a ``ChooseOneOf``'s branches inherit: the "any player" option of
    the wrapper holding it (:data:`_OPTION_ACTORS`), else the holding clause's."""
    option = getattr(holder, "optional_for", None)
    if isinstance(option, str) and option in _OPTION_ACTORS:
        return _OPTION_ACTORS[option]
    return scope


def owner_index(root: object) -> _OwnerIndex:
    """One walk over ``root``'s effects (:func:`effect_child_items` — the same
    branches and champion skip as every other effect walk), noting for each
    effect node the wrapper that owns it (the one whose ``.effect`` IS it) with
    that wrapper's actor, and for every node the alternatives it sits in.
    Memoized on ``root``.

    The actor is the wrapper's own ``player_scope`` or — for a branch wrapper that
    carries none — the one of the clause whose ``effect`` holds the branching
    node: Osseous Sticktwister's "each opponent may sacrifice a nonland permanent
    or discard a card" hangs ``player_scope: Opponent`` on the trigger's
    ``execute``, and its two branches carry none. A choice offered to "any player"
    hands its branches that option (:func:`_option_actor`); a choice another player
    makes notes the facing player (:func:`effect_facing_player`); a friend-or-foe
    outcome its label's side (:func:`_friend_or_foe_actor`). A sequential
    ``sub_ability`` or an ``else_ability`` is its own clause and inherits nothing.
    An alternative is a conditional wrapper's ``"then"`` (its ``effect``) or
    ``"else"`` (its ``else_ability``), or a branching node's list index."""
    if isinstance(root, TypedMirrorNode):
        cached = root.__dict__.get(_OWNER_INDEX_CACHE_ATTR)
        if cached is not None:
            return cached
    owners: dict[int, tuple[TypedMirrorNode, object]] = {}
    paths: dict[int, dict[int, object]] = {}
    uncertain: set[int] = set()
    facing: dict[int, str] = {}
    sub_parents: dict[int, TypedMirrorNode] = {}
    else_parents: dict[int, TypedMirrorNode] = {}
    mode_parents: dict[int, TypedMirrorNode] = {}
    seen: set[int] = set()

    def walk(
        node: object,
        inherited: object,
        path: dict,
        depth: int,
        *,
        row: bool,
        vote: object = None,
        holder: object = None,
        in_uncertain: bool = False,
        facing_actor: str | None = None,
    ) -> None:
        if depth > 40 or not isinstance(node, TypedMirrorNode) or id(node) in seen:
            return
        seen.add(id(node))
        paths.setdefault(id(node), path)
        if in_uncertain:
            uncertain.add(id(node))
        if facing_actor is not None:
            facing.setdefault(id(node), facing_actor)
        own = getattr(node, "player_scope", MISSING)
        scope = own if _present(own) else inherited
        if vote is not None:
            scope = _friend_or_foe_actor(vote, scope)
        eff = getattr(node, "effect", MISSING)
        if not row and isinstance(eff, TypedMirrorNode):
            owners.setdefault(id(eff), (node, scope))
        tag = tag_of(node)
        branching = tag in _BRANCHING_EFFECT_TAGS
        branch_scope = _option_actor(holder, scope) if tag == "ChooseOneOf" else scope
        chooser = (
            tag_of(getattr(node, "chooser", None)) if tag == "ChooseOneOf" else None
        )
        branch_facing = (
            _CHOOSER_ACTORS.get(chooser, CHOSEN_PLAYER_SCOPE)
            if tag == "ChooseOneOf" and chooser not in (None, "Controller")
            else facing_actor
        )
        others_pick = branching and uncertain_list(node, holder)
        has_else = isinstance(getattr(node, "else_ability", MISSING), TypedMirrorNode)
        for fname, i, child in effect_child_items(node):
            if fname == "sub_ability" and isinstance(child, TypedMirrorNode):
                sub_parents.setdefault(id(child), node)
            if fname == "else_ability" and isinstance(child, TypedMirrorNode):
                else_parents.setdefault(id(child), node)
            if fname == "mode_abilities" and isinstance(child, TypedMirrorNode):
                mode_parents.setdefault(id(child), node)
            if fname == "effect":
                # a d20 row's ``effect`` is the row's ability wrapper
                keep = row or tag_of(child) in _BRANCHING_EFFECT_TAGS
                passed = scope if keep else None
            else:
                in_branch = branching and fname in _BRANCH_LIST_FIELDS
                passed = branch_scope if in_branch else None
            step = path
            if has_else and fname in ("effect", "else_ability"):
                step = {**path, id(node): "else" if fname == "else_ability" else "then"}
            elif branching and i is not None and fname in _BRANCH_LIST_FIELDS:
                step = {**path, id(node): i}
            walk(
                child,
                passed,
                step,
                depth + 1,
                row=branching and fname == BRANCH_LISTS["RollDie"],
                vote=node if fname == BRANCH_LISTS["Vote"] else None,
                holder=node if fname == "effect" else None,
                facing_actor=branch_facing
                if branching and fname in _BRANCH_LIST_FIELDS
                else facing_actor,
                in_uncertain=in_uncertain
                or (
                    branching
                    and fname in _BRANCH_LIST_FIELDS
                    and (
                        others_pick
                        or (
                            fname == BRANCH_LISTS["RollDie"]
                            and natural_top_only(node, child)
                        )
                    )
                ),
            )

    walk(root, None, {}, 0, row=False)
    out = _OwnerIndex(
        owners, paths, uncertain, facing, sub_parents, else_parents, mode_parents
    )
    if isinstance(root, TypedMirrorNode):
        object.__setattr__(root, _OWNER_INDEX_CACHE_ATTR, out)
    return out


#: The old name, kept (:func:`owner_index`).
_owner_index = owner_index

# Friend-or-foe's two labels (``Vote.choices`` under ``voter_scope:
# ControllerLabels``) and the side each lands on. The controller labels every
# player, themselves included — "You make this choice for yourself as well as each
# other player" (Pir's Whim's ruling) — so a friend reads as the controller and a
# foe as an opponent: the lane's own decision (a friend "doesn't become your
# teammate", the same ruling set says).
_FRIEND_OR_FOE_ACTORS = {"friend": "You", "foe": "Opponent"}


def _friend_or_foe_actor(vote: object, scope: object) -> object:
    """A friend-or-foe outcome's actor: the branch's ``player_scope: VotedFor``
    names its label by ``choice_index`` into the vote's ``choices`` (Pir's
    Whim: ``["friend", "foe"]`` — the friends search for a land, the foes
    sacrifice). Any other scope or vote is returned unchanged."""
    if tag_of(getattr(vote, "voter_scope", None)) != "ControllerLabels":
        return scope
    if tag_of(scope) != "VotedFor":
        return scope
    index = getattr(scope, "choice_index", None)
    choices = getattr(vote, "choices", None)
    if not isinstance(choices, list):
        return scope
    i = index if isinstance(index, int) else 0
    label = choices[i] if 0 <= i < len(choices) else None
    return _FRIEND_OR_FOE_ACTORS.get(label, scope) if isinstance(label, str) else scope


def find_owner_wrapper(root: object, target: object) -> TypedMirrorNode | None:
    """The ability wrapper whose ``.effect`` IS ``target``, or ``None``."""
    found = _owner_index(root).owners.get(id(target))
    return found[0] if found is not None else None


#: The old name, kept (:func:`find_owner_wrapper`).
_find_owner_wrapper = find_owner_wrapper


def effect_target_constraints(root: object, effect_node: object) -> tuple[object, ...]:
    """The ``target_constraints`` phase hangs on the ability wrapper whose
    ``.effect`` is ``effect_node`` (:func:`find_owner_wrapper`) and on ``root``,
    whose rule binds every target of its ability (a spree's: Lively Dirge's
    "up to two creature cards with total mana value 4 or less" sits on the
    spell, its mode's wrapper states none): a rule over the targets together
    (``TotalManaValue``; "from a single graveyard" — Push // Pull:
    ``SameZoneOwner``), ``()`` where they state none."""
    out: list[object] = []
    wrapper = find_owner_wrapper(root, effect_node)
    for holder in (wrapper, root) if wrapper is not root else (root,):
        constraints = getattr(holder, "target_constraints", None)
        if isinstance(constraints, (list, tuple)):
            out.extend(c for c in constraints if c not in out)
    return tuple(out)


def effect_wrapper_field(root: object, effect_node: object, name: str) -> object:
    """A field of the ability wrapper that directly owns ``effect_node`` (the
    one whose ``.effect`` IS it: a trigger's ``execute``, a ``sub_ability``, a
    mode): its ``condition``, its ``target_selection_mode`` ("any target
    chosen at random" — Goblin Test Pilot: ``Random``). ``None`` where no
    wrapper owns the node or the field is unset."""
    owner = _find_owner_wrapper(root, effect_node)
    value = getattr(owner, name, None) if owner is not None else None
    return value if _present(value) else None


def effect_scope_failed(root: object, effect_node: object) -> str | None:
    """``None`` unless ``effect_node`` is the arm for the players who could NOT
    do the instruction before it ("Each player who can't discards a card" —
    Plaguecrafter: phase's owner wrapper condition, an ``And`` of a ``Not`` of
    ``EffectOutcome`` ``CurrentScopeSucceeded`` and a ``ScopedPlayerMatches``);
    then the tag of the players it matches (``All``, ``Opponent``), ``""`` where
    the wrapper names none."""
    cond = effect_wrapper_field(root, effect_node, "condition")
    parts = list_field(cond, "conditions") if tag_of(cond) == "And" else [cond]
    failed = any(
        tag_of(part) == "Not"
        and tag_of(getattr(part, "condition", None)) == "EffectOutcome"
        and getattr(part.condition, "signal", None) == "CurrentScopeSucceeded"
        for part in parts
    )
    if not failed:
        return None
    for part in parts:
        if tag_of(part) == "ScopedPlayerMatches":
            return str(tag_of(getattr(part, "filter", None)) or "")
    return ""


def effect_in_choice(root: object, effect_node: object) -> bool:
    """Whether ``effect_node`` is one arm of a ``ChooseOneOf`` under ``root``
    ("You may sacrifice a land or discard a card"; "each opponent may discard a
    card or sacrifice a permanent"): the one who chooses takes one arm, never
    every one."""
    for choice in _iter_typed_nodes(root):
        if tag_of(choice) != "ChooseOneOf":
            continue
        for arm in list_field(choice, BRANCH_LISTS["ChooseOneOf"]):
            if any(node is effect_node for node in _iter_typed_nodes(arm)):
                return True
    return False


def effect_delayed_on_attack(root: object, effect_node: object) -> bool:
    """Whether ``effect_node`` sits in a delayed triggered ability that
    watches an OPPONENT's creatures attack ("Until your next turn, whenever an
    opponent attacks you … they discard a card" — Davriel, Soul Broker): it
    happens only if they attack (:func:`attack_trigger_side`)."""
    cond = delayed_trigger_conditions(root).get(id(effect_node))
    if tag_of(cond) != "WheneverEvent":
        return False
    trig = getattr(cond, "trigger", None)
    if getattr(trig, "mode", None) == "AttackersDeclared":
        # "whenever an opponent attacks you": an opponent's creatures, or the
        # watched attack aimed at you (``valid_target`` the controller)
        return (
            filter_controller(getattr(trig, "valid_source", None)) == "Opponent"
            or tag_of(getattr(trig, "valid_target", None)) == "Controller"
        )
    return attack_trigger_side(trig) == "opponents"


def effect_reflexive_condition(root: object, effect_node: object) -> object:
    """The condition of the REFLEXIVE clause ("When you do, if ...", CR 603.12) an
    instruction sits inside, though a later sentence of that clause owns it ("When
    you do, if it has four or more quest counters on it, put a +1/+1 counter on
    target creature you control. It gains trample until end of turn." — Earthbender
    Ascension: phase hangs the trample grant under the conditional clause as a
    sentence of its own): the nearest clause above the one that owns
    ``effect_node`` whose condition is a ``WhenYouDo`` AND another condition. A bare
    "When you do" is the instruction's own outcome (the terms record's, not a gate
    read here). ``None`` where none does, or where the owning wrapper states a
    condition of its own (that one is :func:`effect_wrapper_field`'s)."""
    index = _owner_index(root)
    found = index.owners.get(id(effect_node))
    wrapper = found[0] if found is not None else None
    if wrapper is None or _present(getattr(wrapper, "condition", None)):
        return None
    parent = index.sub_parents.get(id(wrapper))
    for _ in range(_MAX_CLAUSES):
        if parent is None:
            return None
        cond = getattr(parent, "condition", None)
        if tag_of(cond) == "And":
            arms = list_field(cond, "conditions")
            if any(tag_of(a) == "WhenYouDo" for a in arms) and any(
                tag_of(a) != "WhenYouDo" for a in arms
            ):
                return cond
        parent = index.sub_parents.get(id(parent))
    return None


def effect_owner_player_scope(root: object, effect_node: object) -> str | None:
    """The actor tag on the ability wrapper that DIRECTLY owns ``effect_node``
    (the wrapper whose ``.effect`` IS it — :func:`_owner_index`), or ``None``
    when that wrapper names none (the controller).

    phase hangs ``player_scope`` ("each player / an opponent <does X>") on the
    wrapper whose ``effect`` is the resolving action — a trigger ``execute``, a
    sequential ``sub_ability``, a modal ``mode_abilities`` arm, a vote's or a
    ``ChooseOneOf``'s branch (which takes the actor of the choice when it carries
    none: "each opponent may sacrifice … or discard …"), an "otherwise"
    ``else_ability`` — NOT on the inner effect node the overlay decorates.
    Reading the scope of the wrapper that owns THIS effect (not a sibling's)
    tells a give-away / edict ("each player gains control", "each opponent
    sacrifices an enchantment") from a you-effect that merely shares a unit with
    an unrelated each-player action — Nihiloor's per-opponent tap loop (a
    ``repeat_for`` on the OUTER trigger, not the gain-control's wrapper),
    Garland's monarch vote. ``OTHERS_SCOPE`` == "each other player" and
    ``CHOSEN_PLAYER_SCOPE`` == a player the card picks out
    (:func:`_owner_scope_tag`): each lane decides what they mean."""
    found = _owner_index(root).owners.get(id(effect_node))
    return _owner_scope_tag(found[1], root) if found is not None else None


#: "The exiled card's owner": the wrapper actor phase hangs on the consolation a
#: card gives back when it leaves the battlefield ("the exiled card's owner
#: creates an X/X blue Illusion creature token" — Skyclave Apparition; "… may
#: cast that card without paying its mana cost" — Spell Queller; "… seeks" —
#: Darkstar Banisher), whose own effect stays Controller-relative. The cards the
#: source exiled are the ones it answered, so their owner is the answered player
#: (CR 111.2: the player who creates a token is its owner), read as the opponents
#: as an answered target's "its controller creates" is (Beast Within).
EXILED_CARDS_OWNERS_SCOPE = "OwnersOfCardsExiledBySource"

#: Wrapper actors (:func:`effect_owner_player_scope`) naming the opponents: the
#: opponent ``player_scope`` tags, "each other player", and the owner of the
#: cards the source exiled.
OPPONENT_WRAPPER_ACTORS: frozenset[str] = frozenset(
    {*OPPONENT_ACTOR_TAGS, OTHERS_SCOPE, EXILED_CARDS_OWNERS_SCOPE}
)
#: Wrapper actors (:func:`effect_owner_player_scope`) under which you act: none
#: named (the controller), or you beside an opponent.
YOUR_ACTORS: frozenset[str | None] = frozenset({None, YOU_AND_OPPONENT_SCOPE})

#: An Aura's enchanted player. CR 303.4: an Aura enters the battlefield attached
#: to an object or player, so it names no side; each read decides what it means.
ENCHANTED_PLAYER_SCOPE = "EnchantedPlayer"


def effect_actor_scope(unit: AbilityUnit, node: object) -> str | None:
    """The player a player-recipient effect ``node`` of ``unit`` (a mill, a
    discard, a draw) really acts on, when phase names it outside the effect's
    own recipient — else ``None``, and the caller keeps its own scope (the
    concept's, or :func:`explicit_recipient_scope`). phase writes these effects
    Controller-relative, so the recipient alone reads "you":

    * the owning wrapper's ``player_scope``: "Each opponent mills eight cards"
      (Maddening Cacophony) hangs ``Opponent`` on the wrapper and targets the
      mill at ``Controller`` → ``"opponents"`` (a granted trigger's wrapper
      too — Imperious Mindbreaker);
    * a replacement's ``valid_player``: "If an opponent would mill one or more
      cards, they mill twice that many cards instead" (Bruvac the
      Grandiloquent) → ``"opponents"``;
    * an Aura's enchanted player: an ``AttachedTo`` recipient ("enchanted
      player mills X cards" — Fraying Sanity), or the ``TriggeringPlayer`` of
      a trigger watching ``AttachedTo`` ("At the beginning of enchanted
      player's upkeep, that player mills two cards" — Curse of the Bloody
      Tome) → :data:`ENCHANTED_PLAYER_SCOPE`;
    * the ``TriggeringPlayer`` of a trigger watching opponents ("Whenever an
      opponent loses life, that player mills that many cards" — Mindcrank)
      → ``"opponents"`` (:func:`triggering_player_side`);
    * "that player" of a replacement of your creatures' combat damage
      (``PostReplacementDamageTarget`` — Szadek, Lord of Secrets)
      → ``"opponents"`` (:func:`_replaces_your_combat_damage`).
    """
    owner = effect_owner_player_scope(unit.node, node)
    if owner is None and id(node) not in _owner_index(unit.node).owners:
        # A granted trigger's body (Imperious Mindbreaker's "each opponent mills
        # cards equal to its toughness") sits in a static's ``modifications``,
        # past the owner index's walk: find the wrapper whose ``.effect`` IS it.
        wrapper = next(
            (
                w
                for w in iter_typed_nodes(unit.node)
                if getattr(w, "effect", None) is node
            ),
            None,
        )
        if wrapper is not None:
            owner = _owner_scope_tag(getattr(wrapper, "player_scope", None), unit.node)
    if owner in OPPONENT_WRAPPER_ACTORS:
        return "opponents"
    if unit.origin == "replacement" and (
        _player_scope_tag(getattr(unit.node, "valid_player", None))
        in OPPONENT_ACTOR_TAGS
    ):
        return "opponents"
    recipient = tag_of(getattr(node, "target", None))
    if recipient == "AttachedTo" or (
        recipient == "TriggeringPlayer"
        and tag_of(getattr(unit.node, "valid_target", None)) == "AttachedTo"
    ):
        return ENCHANTED_PLAYER_SCOPE
    if recipient == "TriggeringPlayer" and triggering_player_side(unit) == "opponents":
        return "opponents"
    if recipient == "PostReplacementDamageTarget" and _replaces_your_combat_damage(
        unit
    ):
        return "opponents"
    return None


def _replaces_your_combat_damage(unit: AbilityUnit) -> bool:
    """Whether ``unit`` replaces combat damage the card itself or a creature
    you control would deal ("If Szadek would deal combat damage to a player,
    instead … that player mills that many cards" — Szadek, Lord of Secrets;
    Undead Alchemist's Zombies): its "that player" is the player that creature
    attacked (CR 510.1b), another player (CR 508.1b)."""
    if unit.origin != "replacement" or (
        getattr(unit.node, "combat_scope", None) != "CombatOnly"
    ):
        return False
    source = getattr(unit.node, "damage_source_filter", None)
    return tag_of(source) == "SelfRef" or filter_controller_side(source) == "you"


def effects_by_actor(
    tree: ConceptTree, *, concept: str | None = None, tags: frozenset[str] = frozenset()
) -> tuple[tuple[ConceptNode, ...], tuple[ConceptNode, ...]]:
    """The card's role=effect concept nodes named ``concept`` (or whose node tag
    is one of ``tags``), split into ``(yours, the opponents')`` by who performs
    each (:func:`effect_actor_scope`): "the exiled card's owner seeks" (Darkstar
    Banisher), "… may cast that card without paying its mana cost" (Spell
    Queller), "… manifests dread" (Unidentified Hovership) are the answered
    player's (:data:`EXILED_CARDS_OWNERS_SCOPE`), as "each opponent mills" is;
    so is "Its controller manifests the top card of their library" after the
    chain exiles its target (Reality Shift: :func:`acts_for_answered_target`).
    The read a whole-card doer lane asks before it calls the effect yours."""
    yours: list[ConceptNode] = []
    theirs: list[ConceptNode] = []
    for unit in tree.units:
        for c in unit.effects:
            if not (c.concept == concept or tag_of(c.node) in tags):
                continue
            side = theirs if acted_by_opponents(unit, c.node) else yours
            side.append(c)
    return tuple(yours), tuple(theirs)


def acted_by_opponents(unit: AbilityUnit, node: object) -> bool:
    """Whether another player performs effect ``node`` of ``unit``: an
    opponent actor (:func:`effect_actor_scope`), or the controller / owner of
    the object the chain answers (:func:`acts_for_answered_target`)."""
    return effect_actor_scope(unit, node) == "opponents" or acts_for_answered_target(
        unit, node
    )


def acts_for_answered_target(unit: AbilityUnit, node: object) -> bool:
    """Whether effect ``node`` is done by the controller or owner of the object
    its chain answers: its player slot names the chain's target
    (``ParentTargetController`` / ``ParentTargetOwner``) and the effect that
    targets that object counters, destroys or exiles it
    (:func:`answers_its_target`) other than from a graveyard. "Exile target
    creature. Its controller manifests the top card of their library" (Reality
    Shift) is the answered player's consolation, read as the opponents' as
    Beast Within's "Its controller creates a 3/3 green Beast creature token"
    is; a target that must be yours (a blink) is not answered. The player may
    also sit on the effect's ability as ``player_scope:
    ParentObjectTargetController`` — "Destroy target creature or planeswalker.
    Its controller investigates" (Fateful Absence), "… manifests dread"
    (Unwanted Remake)."""
    if not isinstance(node, TypedMirrorNode):
        return False
    if (
        recipient_tag(node)
        not in (
            "ParentTargetController",
            "ParentTargetOwner",
        )
        and effect_owner_player_scope(unit.node, node) != "ParentObjectTargetController"
    ):
        return False
    filt = root_target_filter(unit)
    if filt is None or filter_controller_side(filt) == "you":
        return False
    root = next(
        (e.node for e in unit.effects if getattr(e.node, "target", None) is filt),
        None,
    )
    if root is None or not answers_its_target(root):
        return False
    return (
        tag_of(root) not in ("ChangeZone", "ChangeZoneAll")
        or change_zone_dirs(root)[0] != "Graveyard"
    )


def optional_clause_actor(root: object, effect_node: object) -> str | None:
    """The actor of an optional "each player may <X> and <Y>" clause, read for
    its second action ``effect_node`` — the wrapper actor tag
    (:func:`effect_owner_player_scope`'s vocabulary) — or ``None`` when
    ``effect_node`` is not that shape.

    phase v0.104.0 writes "Each player may discard their hand and draw seven
    cards" (Ruin Grinder, Snort, Will of the Jeskai) as an ``optional`` wrapper
    carrying ``player_scope: All`` over the ``Discard``, whose ``sub_ability``
    holds the ``Draw`` with no ``player_scope`` and no ``sub_link`` of its own,
    so :func:`effect_owner_player_scope` reads the draw as the controller's.
    The mandatory wheel (Wheel of Fortune) repeats ``player_scope: All`` on the
    sub-ability. The draw is the second half of the one choice each player
    makes, so it takes the optional wrapper's actor. A sub-ability that names
    its own actor or carries a ``sub_link`` (a separate sentence — Snort's
    "Then ~ deals 5 damage") is not this shape. Guarded by a
    ``retirement_canary`` test: once phase writes the actor on the
    sub-ability, the owner read answers directly. Read off the owner index
    (:func:`_owner_index`): the wrapper owning ``effect_node`` and the clause
    that wrapper continues."""
    index = _owner_index(root)
    found = index.owners.get(id(effect_node))
    if found is None:
        return None
    sub = found[0]
    n = index.sub_parents.get(id(sub))
    if (
        n is None
        or _present(getattr(sub, "player_scope", MISSING))
        or _present(getattr(sub, "sub_link", MISSING))
        or getattr(n, "optional", None) is not True
    ):
        return None
    return _owner_scope_tag(getattr(n, "player_scope", None), root)


def effect_owner_is_friend(root: object, effect_node: object) -> bool:
    """Whether ``effect_node`` is a friend-or-foe outcome labelled friend — the
    controller's side (:func:`_friend_or_foe_actor`): Pir's Whim's "each friend
    searches their library for a land card"."""
    return (
        effect_owner_voted_for(root, effect_node)
        and _owner_index(root).owners[id(effect_node)][1] == "You"
    )


def effect_owner_voted_for(root: object, effect_node: object) -> bool:
    """Whether ``effect_node`` is carried out by the players a vote or a
    friend-or-foe label picked (its owning wrapper's ``player_scope`` is
    ``VotedFor``): any player, its controller included — "You make this choice
    for yourself as well as each other player" (Virtus's Maneuver's ruling), so
    a foe can be you. :func:`effect_owner_player_scope` reads the label's side
    (:func:`_friend_or_foe_actor`); this read is the label itself."""
    found = _owner_index(root).owners.get(id(effect_node))
    return (
        found is not None
        and tag_of(getattr(found[0], "player_scope", None)) == "VotedFor"
    )


def effect_facing_player(root: object, node: object) -> str | None:
    """The actor tag of the player facing the choice ``node`` sits in, when
    another player makes it — the player a branch's ``ScopedPlayer`` names
    ("That player sacrifices a creature of their choice" — Midnight Crusader
    Shuttle's defending player, an opponent) — else ``None``."""
    return _owner_index(root).facing.get(id(node))


def in_uncertain_branch(root: object, node: object) -> bool:
    """Whether ``node`` sits in a branch under ``root`` the controller doesn't
    decide, or only a natural top die face reaches — what the certain records
    prune (``_card_ir.branches``), read on a full tree."""
    return id(node) in _owner_index(root).uncertain


def effects_exclusive(root: object, a: object, b: object) -> bool:
    """Whether two effects under ``root`` are alternatives that can't both
    happen: one in a conditional's main branch and one in its "otherwise"
    branch (Search for Survivors' "If it's a creature card, put it onto the
    battlefield. Otherwise, exile it."), or in different branches of one
    ``ChooseOneOf`` / vote / die-roll row. A lane pairing two effects of one
    unit (an exile with its return) checks this now that the effect walk reads
    every branch. ``False`` when either isn't under ``root``."""
    paths = _owner_index(root).paths
    pa, pb = paths.get(id(a)), paths.get(id(b))
    if pa is None or pb is None:
        return False
    return any(k in pb and pb[k] != v for k, v in pa.items())


def effect_owner_rebinds_kind(root: object, effect_node: object) -> bool:
    """Whether the wrapper that owns ``effect_node`` carries phase's
    ``iteration_kind_binding`` marker: a "for each kind of counter on target
    permanent, put another counter of that kind on it or remove one from it"
    branch (Quarry Hauler, Dramatist's Puppet), whose typed counter kind is a
    loop placeholder, not the kind the card names."""
    owner = _find_owner_wrapper(root, effect_node)
    return _present(getattr(owner, "iteration_kind_binding", MISSING))


def effect_owner_optional(root: object, effect_node: object) -> bool:
    """Whether the wrapper that owns ``effect_node`` is optional — "that
    permanent's controller MAY sacrifice a land" (Chain of Vapor), a choice the
    actor can decline, not a forced action."""
    owner = _find_owner_wrapper(root, effect_node)
    return getattr(owner, "optional", None) is True


def effect_chosen_on_resolution(root: object, effect_node: object) -> bool:
    """Whether the object ``effect_node`` acts on is chosen as it resolves, not
    targeted (CR 115.10a): phase's ``target_choice_timing: Resolution`` on the
    wrapper that owns it ("each player may put two +1/+1 counters on a creature
    they control" — Agitator Ant; "Put a +1/+1 counter on enchanted creature" —
    Daily Regimen), or the effect's own ``selection: at_resolution`` — the same
    tells :func:`has_variable_target_count` reads."""
    owner = _find_owner_wrapper(root, effect_node)
    selection = getattr(effect_node, "selection", None)
    if isinstance(selection, MirrorVariant):
        selection = selection.key
    return (
        getattr(owner, "target_choice_timing", None) == "Resolution"
        or selection == "at_resolution"
    )


#: The conditions on a spell's first wrapper that check that instruction alone
#: (:func:`effect_conditional`): a kicker's rider, a test of its target.
_OWN_INSTRUCTION_CONDITIONS: frozenset[str] = frozenset(
    {"AdditionalCostPaid", "TargetMatchesFilter"}
)


def replaces_mana_on_land_drop(root: object, effect_node: object) -> bool:
    """Whether a ``Mana`` effect replaces its ability's mana "if you played a
    land this turn" (River of Tears: "Add {U}. If you played a land this turn,
    add {B} instead"): its wrapper's condition is a ``ConditionInstead`` on
    the lands you played this turn."""
    owner = _find_owner_wrapper(root, effect_node)
    cond = getattr(owner, "condition", None)
    if tag_of(cond) != "ConditionInstead":
        return False
    return any(tag_of(n) == "LandsPlayedThisTurn" for n in iter_typed_nodes(cond))


#: A bound on the clauses one walk climbs, a guard only: the parent maps
#: come from one walk of the tree and hold no cycle.
_MAX_CLAUSES = 64


class GatingChain(NamedTuple):
    """The clauses whose condition reaches an instruction where the text puts
    it (:func:`gating_wrappers`)."""

    #: The wrapper that owns the instruction, then each clause it continues
    #: in the same sentence, nearest first.
    wrappers: tuple[object, ...]
    #: ids of the conditional clauses reached from their "otherwise": the
    #: instruction is in the arm their condition does not give.
    otherwise_of: frozenset[int]
    #: Whether a new sentence ended the walk (else it ran out of clauses).
    crossed: bool


def gating_wrappers(
    root: object, effect_node: object, *, delayed: bool = False
) -> GatingChain:
    """The wrappers under ``root`` whose condition reaches ``effect_node``
    where the text puts it: the wrapper that owns it, then each clause it
    continues in the same sentence — up a ``sub_ability`` that starts no new
    sentence (:func:`starts_sentence`, the mark :func:`exclusive_arms` reads:
    "Then if your library has no cards in it, exile ~ and put five cards …"
    — Stillness in Motion's put), and from an "otherwise" (``else_ability``)
    to the conditional clause it is the other arm of ("If they do, they put a
    rope counter …. Otherwise, exile ~ and each creature without a rope
    counter" — Fraying Line), and from a mode to the clause that chooses it
    ("you may sacrifice it. When you do, choose one — • Draw a card. • Create
    a Treasure token." — Gorbag of Minas Morgul). An "instead"'s
    ``else_ability`` is the replaced instruction's continuation
    (:func:`exclusive_arms`' ``rest``), not gated by it: the walk ends there,
    as at a clause with no parent (a delayed trigger's body). Empty where no
    wrapper owns the node.

    ``delayed``: the walk goes on from a delayed trigger's body to the clause
    that creates it, and up from there (:func:`_delayed_creator`). A delayed
    triggered ability is created by an instruction of the resolving ability
    (CR 603.7a: "Delayed triggered abilities are created during the
    resolution of spells or abilities"), so what gates that instruction gates
    whether the body can ever happen ("they may pay {1}. If the player does,
    they draw a card at the beginning of the next end step" — Horn of Plenty:
    the draw waits on the payment). The record's "if you do" read
    (``links.terms``) asks it; the condition reads do not."""
    index = _owner_index(root)
    found = index.owners.get(id(effect_node))
    if found is None:
        return GatingChain((), frozenset(), crossed=False)
    wrapper: TypedMirrorNode = found[0]
    out: list[object] = [wrapper]
    otherwise: set[int] = set()
    crossed = False
    while len(out) < _MAX_CLAUSES:
        parent = index.sub_parents.get(id(wrapper))
        if parent is not None:
            if starts_sentence(wrapper):
                crossed = True
                break
        elif (parent := index.mode_parents.get(id(wrapper))) is None:
            parent = index.else_parents.get(id(wrapper))
            if parent is not None and _instead_kind(parent) != "instead":
                otherwise.add(id(parent))
            elif parent is None and delayed:
                parent = _delayed_creator(index, wrapper)
                if parent is None:
                    break
            else:
                break
        out.append(parent)
        wrapper = parent
    return GatingChain(tuple(out), frozenset(otherwise), crossed=crossed)


def _delayed_creator(index: _OwnerIndex, body: object) -> TypedMirrorNode | None:
    """The clause whose instruction creates the delayed triggered ability
    ``body`` is the first clause of (phase's ``CreateDelayedTrigger``, whose
    ``effect`` is ``body``: the owner index notes it as ``body``'s owner),
    else ``None``."""
    held = index.owners.get(id(body))
    if held is None or tag_of(held[0]) != "CreateDelayedTrigger":
        return None
    creator = index.owners.get(id(held[0]))
    return creator[0] if creator is not None else None


def scope_condition(wrapper: object) -> object | None:
    """A wrapper's ``player_scope`` that is a condition on each player's share
    ("Each player who controls a multicolored creature draws a card" —
    Depopulate: ``ControlsCount``), else ``None``."""
    scope = getattr(wrapper, "player_scope", MISSING)
    return scope if tag_of(scope) == "ControlsCount" else None


#: The old name, kept (:func:`scope_condition`).
_scope_condition = scope_condition

#: The card's own alternative casts (``AltCost.kind``) that cast the very
#: copy the per-card numbers count from a zone other than the hand, by its
#: controller's choice, with the zone phase's ``WasCast`` names: foretell
#: (CR 702.143a: the card is exiled from its owner's hand face down, and cast
#: from exile on a later turn "by paying any foretell cost it has rather than
#: paying that spell's mana cost"). Flashback is not one: it casts from a
#: graveyard a card already cast (CR 702.34a), a second cast no number counts.
_SAME_COPY_CASTS: Mapping[str, str] = MappingProxyType({"foretell": "Exile"})

#: phase's cast variants (a ``CastVariantPaid`` condition's ``variant``)
#: whose cost paid means the card was cast from another zone than the hand,
#: with that zone as phase's ``WasCast`` names it: mayhem (CR 702.187b: "you
#: may cast it from your graveyard by paying [cost] rather than paying its
#: mana cost", as long as you discarded it this turn) and escape (CR
#: 702.138a: "You may cast this card from your graveyard by paying [cost]
#: rather than paying its mana cost"). "If this spell's mayhem cost was
#: paid" and "unless it escaped" are then conditions on the cast's zone
#: (:func:`cast_zone_holds`), never met on the cast from the hand the
#: per-card numbers count, as a flashback cast's is not (the owner's rulings
#: of 2026-12-06: "Never, like flashback"; "Never, like mayhem").
_VARIANT_CAST_ZONES: Mapping[str, str] = MappingProxyType(
    {"Mayhem": "Graveyard", "Escape": "Graveyard"}
)

#: phase's condition tags that name one cast variant by the tag alone (no
#: ``variant`` field), with the variant :data:`_VARIANT_CAST_ZONES` keys:
#: "[This permanent] escapes with …" means "If this permanent escaped, …"
#: (CR 702.138c, 702.138d), phase's ``CastViaEscape``.
_VARIANT_TAGS: Mapping[str, str] = MappingProxyType({"CastViaEscape": "Escape"})


def counted_cast_zones(tree: ConceptTree) -> frozenset[str]:
    """The zones besides the hand the copy the per-card numbers count may be
    cast from by its controller's choice of the card's own alternative cast
    (:data:`_SAME_COPY_CASTS`, read off ``ConceptTree.card_alt_costs``): a
    condition on one of them ("If this spell was cast from exile" on a card
    with foretell — Delayed Blast Fireball) is that choice, read as a
    condition, as a kicker's is (:func:`cast_zone_holds`; the owner's ruling
    of 2026-12-02). Memoized on ``tree``."""
    return memo_on(tree, "_xw_counted_cast_zones", _counted_cast_zones)


def _counted_cast_zones(tree: ConceptTree) -> frozenset[str]:
    """:func:`counted_cast_zones`' read."""
    return frozenset(
        zone
        for alt in tree.card_alt_costs
        if (zone := _SAME_COPY_CASTS.get(alt.kind)) is not None
    )


class CountedRead(TypedDict):
    """The reading the per-card numbers ask of :func:`effect_conditional`,
    :func:`effect_gated` and :func:`effect_condition_owned` for one card
    (:func:`counted_read`)."""

    as_written: bool
    cast_from_hand: bool
    chosen_zones: frozenset[str]
    met_scopes: frozenset[int]
    paid_clauses: frozenset[int]


def counted_read(tree: ConceptTree) -> CountedRead:
    """The reading the per-card numbers ask of the condition reads for one
    card: a condition where the text puts it, for the cast they count, from
    the hand (ADR-0070's amendment "a condition is read where the text puts
    it"), or from a zone its own foretell casts it from
    (:func:`counted_cast_zones`), an "each player who controls …" its
    controller always meets (:func:`scopes_you_meet`), and an "if you do" /
    "when you do" on a creature of yours given up as a repeating trigger
    resolves, a cost and no condition (:func:`paid_on_resolution`). Spread as keyword
    arguments at each link call site (never mutated), so no default caller
    takes it. Memoized on ``tree``."""
    return memo_on(tree, "_xw_counted_read", _counted_read)


def _counted_read(tree: ConceptTree) -> CountedRead:
    """:func:`counted_read`'s mapping."""
    return CountedRead(
        as_written=True,
        cast_from_hand=True,
        chosen_zones=counted_cast_zones(tree),
        met_scopes=scopes_you_meet(tree),
        paid_clauses=frozenset(paid_on_resolution(tree)),
    )


def scopes_you_meet(tree: ConceptTree) -> frozenset[int]:
    """The ``id`` of each "each player who controls a permanent named [the
    card]" scope (phase's ``ControlsCount`` ``player_scope``, at least one,
    its filter naming the card itself and taking it in,
    :func:`filter_takes_in_card`) on an ability of a permanent card that it
    uses from the battlefield (an activated or triggered ability, not a
    spell's): its controller controls the card, so the scope holds for
    their share ("{4}, {T}: Each player who controls a permanent named
    Bonder's Ornament draws a card"). Memoized on ``tree``."""
    return memo_on(tree, "_xw_scopes_you_meet", _scopes_you_meet)


def _scopes_you_meet(tree: ConceptTree) -> frozenset[int]:
    """:func:`scopes_you_meet`' walk."""
    if not PERMANENT_CARD_TYPES & set(tree.card_types):
        return frozenset()
    out: set[int] = set()
    for unit in tree.units:
        if unit.kind == "Spell" and unit.origin != "trigger":
            continue
        for node in iter_typed_nodes(unit.node):
            scope = _scope_condition(node)
            if scope is None:
                continue
            filt = getattr(scope, "filter", None)
            count = getattr(scope, "count", None)
            if (
                tree.name in named_permanent_refs((filt,))
                and getattr(scope, "comparator", None) == "GE"
                and tag_of(count) == "Fixed"
                and getattr(count, "value", None) == 1
                and filter_takes_in_card(filt, tree)
            ):
                out.add(id(scope))
    return frozenset(out)


def effect_conditional(
    root: object,
    effect_node: object,
    *,
    as_written: bool = False,
    otherwise: bool = True,
    cast_from_hand: bool = False,
    chosen_zones: frozenset[str] = frozenset(),
    met_scopes: frozenset[int] = frozenset(),
    paid_clauses: frozenset[int] = frozenset(),
) -> bool:
    """Whether ``effect_node`` happens only under a condition: its own wrapper's
    ("When you do, …"; "If that spell is countered this way, …"), its whole
    ability's (a trigger's "unless it escaped", its intervening "if"), or a
    coin flip's result it is
    an outcome of ("flip a coin. If you win the flip, destroy that creature" —
    Creepy Doll; CR 705.2: the call matches the result or it doesn't).

    ``as_written`` (the per-card numbers' read, ADR-0070's amendment "a
    condition is read where the text puts it"): a condition gates what its
    sentence says it gates (:func:`gating_wrappers`): carried down the
    instructions chained after it in the same sentence and into its
    "otherwise"; a spell's or an activated ability's condition on its first
    instruction stops at a new sentence ("Surveil 3 if you have no cards in
    hand. Then draw three cards." — Plan the Heist; a trigger's first
    instruction keeps gating the whole ability, where phase also writes an
    intervening "if": Planar Collapse); and "each player who controls …" is
    a condition on each player's share (:func:`_scope_condition`). The
    default is the reading the signal lanes and ``card_classify`` take.
    ``otherwise=False``: an "otherwise" reads no condition of the clause it
    is the other arm of, for a read that weighs the two arms as exclusive
    outcomes (:func:`exclusive_arms`: the card-draw number).
    ``cast_from_hand``: read for the cast the per-card numbers count, from
    its owner's hand: a condition every such cast meets is none
    (:func:`cast_zone_holds`: "if you cast it from your hand").
    ``chosen_zones``: the zones the counted copy may also be cast from by its
    controller's choice (:func:`counted_cast_zones`), a condition on which
    is read as a condition."""
    # A trigger's own intervening "if" sits on its ``execute`` and holds for
    # every instruction of the ability ("At the beginning of your upkeep, if
    # there are four or more creatures on the battlefield, sacrifice this
    # enchantment and destroy all creatures" — Planar Collapse; CR 603.4).
    # A spell's or an activated ability's condition on its first wrapper
    # gates the chain after it too ("If you have at least 15 life more …,
    # exile Ajani and each artifact and creature your opponents control"),
    # except where it is a check of that first instruction alone: a kicker's
    # rider ("If this spell was kicked, put a +1/+1 counter … All creatures
    # get -2/-2" — Choking Miasma; Fires of Victory), a test of its target
    # ("Put a +1/+1 counter on target creature you control if its power is 4
    # or greater. Then …" — Ent's Fury), or a clause phase left unparsed (a
    # cost reduction: "This spell costs {1} less … Destroy target creature or
    # planeswalker" — Assassin's Ink; CR 601.2f).
    return effect_gated(
        root,
        effect_node,
        as_written=as_written,
        otherwise=otherwise,
        cast_from_hand=cast_from_hand,
        chosen_zones=chosen_zones,
        met_scopes=met_scopes,
        paid_clauses=paid_clauses,
    ) or _a_flip_outcome(root, effect_node)


def effect_gated(
    root: object,
    effect_node: object,
    *,
    as_written: bool = False,
    otherwise: bool = True,
    cast_from_hand: bool = False,
    chosen_zones: frozenset[str] = frozenset(),
    met_scopes: frozenset[int] = frozenset(),
    paid_clauses: frozenset[int] = frozenset(),
) -> bool:
    """Whether a condition gates ``effect_node`` (:func:`effect_conditional`
    less a coin flip's outcome: a walk that weighs the flip by its chance,
    :func:`exclusive_arms`, reads the rest of its conditions here)."""
    return bool(
        _gating_pairs(
            root,
            effect_node,
            as_written=as_written,
            otherwise=otherwise,
            cast_from_hand=cast_from_hand,
            chosen_zones=chosen_zones,
            met_scopes=met_scopes,
            paid_clauses=paid_clauses,
        )
    )


def _gating_pairs(
    root: object,
    effect_node: object,
    *,
    as_written: bool = False,
    otherwise: bool = True,
    cast_from_hand: bool = False,
    chosen_zones: frozenset[str] = frozenset(),
    met_scopes: frozenset[int] = frozenset(),
    paid_clauses: frozenset[int] = frozenset(),
) -> list[tuple[object, object]]:
    """The conditions :func:`effect_conditional` reads for ``effect_node`` —
    its owner wrapper's, its ability's and the trigger's ``execute``'s, less a
    first wrapper's check of its own instruction; ``as_written``, the clauses
    :func:`gating_wrappers` finds — each with the instruction whose wrapper
    states it (``effect_node`` for its own wrapper's, the ability's and the
    trigger's; a clause's own effect for a condition carried down to
    ``effect_node``), the node :func:`condition_owned` reads it for.
    ``cast_from_hand``: less a condition every cast from the hand meets
    (:func:`cast_zone_holds`, with ``chosen_zones``)."""
    return [
        (subject, cond)
        for subject, cond, held in _gating_reads(
            root,
            effect_node,
            as_written=as_written,
            otherwise=otherwise,
            chosen_zones=chosen_zones,
            met_scopes=met_scopes,
            paid_clauses=paid_clauses,
        )
        if not (cast_from_hand and held is True)
    ]


def gating_reads(
    root: object,
    effect_node: object,
    *,
    as_written: bool,
    otherwise: bool,
    chosen_zones: frozenset[str] = frozenset(),
    met_scopes: frozenset[int] = frozenset(),
    paid_clauses: frozenset[int] = frozenset(),
) -> list[tuple[object, object, bool | None]]:
    """:func:`_gating_pairs`' conditions, each with whether a cast from the
    hand meets it (:func:`cast_zone_holds`; an "otherwise" reached from its
    "if" meets it where the "if"'s condition fails)."""
    owner = _find_owner_wrapper(root, effect_node)
    head = getattr(root, "execute", None)
    root_condition = getattr(root, "condition", MISSING)
    own_check = (
        head is None
        and owner is not root
        and (
            tag_of(root_condition) in _OWN_INSTRUCTION_CONDITIONS
            or tag_of(getattr(root, "effect", None)) == "Unimplemented"
        )
    )
    holders: list[object] = [owner, root, head]
    carried: set[int] = set()
    flipped: frozenset[int] = frozenset()
    if as_written:
        chain = gating_wrappers(root, effect_node)
        carried = {id(w) for w in chain.wrappers[1:]}
        holders = list(chain.wrappers)
        if head is not None or not chain.crossed:
            holders += [root, head]
        flipped = chain.otherwise_of
    out: list[tuple[object, object, bool | None]] = []
    seen: set[int] = set()
    for node in holders:
        if node is None or id(node) in seen or (node is root and own_check):
            continue
        seen.add(id(node))
        subject = getattr(node, "effect", None) if id(node) in carried else effect_node
        cond = getattr(node, "condition", MISSING)
        if (
            _present(cond)
            and cond is not None
            and (otherwise or id(node) not in flipped)
            # "if this card is in your graveyard" on an ability that works
            # only from there: the zone fact, no condition
            and not ((node is root or node is head) and is_zone_fact(root, cond))
            # "If you don't" after a free option of the controller's own: their
            # choice of outcome, no condition (the links' read only)
            and not (
                as_written and id(node) not in flipped and free_decline(root, node)
            )
            # "if you do" / "when you do" on a creature of yours given up as a
            # repeating trigger resolves: a cost, no condition (the links' read)
            and not (id(node) in paid_clauses and id(node) not in flipped)
        ):
            held = cast_held(root, cond, chosen_zones)
            if held is not None and id(node) in flipped:
                held = not held
            out.append((subject, cond, held))
        if (
            as_written
            and (scope := _scope_condition(node)) is not None
            and id(scope) not in met_scopes
        ):
            out.append((subject, scope, None))
    return out


#: The old name, kept (:func:`gating_reads`).
_gating_reads = gating_reads


def effect_cast_elsewhere(
    root: object,
    effect_node: object,
    *,
    otherwise: bool = True,
    chosen_zones: frozenset[str] = frozenset(),
) -> bool:
    """Whether a condition gating ``effect_node`` where the text puts it asks
    for a cast from another zone than the hand ("If this spell was cast from
    a graveyard, draw two cards instead" — Plunder the Trollshaws: a
    flashback cast, CR 702.34a), which the cast the per-card numbers count, a
    cast from the hand, never is (:func:`cast_zone_holds`). ``otherwise`` and
    ``chosen_zones``: :func:`effect_conditional`'s."""
    return any(
        held is False
        for _subject, _cond, held in _gating_reads(
            root,
            effect_node,
            as_written=True,
            otherwise=otherwise,
            chosen_zones=chosen_zones,
        )
    )


def cast_held(
    root: object, condition: object, chosen_zones: frozenset[str] = frozenset()
) -> bool | None:
    """:func:`cast_zone_holds` where the condition asks about the card's own
    cast (:func:`casts_its_card`), else ``None``."""
    return cast_zone_holds(condition, chosen_zones) if casts_its_card(root) else None


def casts_its_card(root: object) -> bool:
    """Whether a condition on how "it" was cast, under ``root``, asks about
    the card's own cast: a spell's or an ability's, or a trigger watching the
    card itself ("When Coal Stoker enters, if you cast it from your hand"),
    not one watching another object ("Whenever this creature or another
    creature you control enters, if … you cast it from a graveyard" —
    Breathless Knight)."""
    if getattr(root, "execute", None) is None:
        return True
    return tag_of(getattr(root, "valid_card", None)) == "SelfRef"


def cast_zone_holds(
    condition: object, chosen_zones: frozenset[str] = frozenset()
) -> bool | None:
    """Whether a condition on the zone the card was cast from holds on a cast
    from its owner's hand (CR 601.2: a spell is cast from "where it is
    (usually the hand)"), the cast the per-card numbers count: ``True`` for
    "if you cast it" and "if you cast it from your hand" (phase's ``WasCast``
    with no zone or ``Hand`` — Coal Stoker), ``False`` for a cast from
    another zone ("If this spell was cast from a graveyard" — ``WasCast``
    ``Graveyard``: From Father to Son's flashback; a cast variant's cost
    paid where that variant casts from another zone,
    :data:`_VARIANT_CAST_ZONES`: "If this spell's mayhem cost was paid" —
    Sandman's Quicksand; "unless it escaped" — Phlage, Titan of Fire's
    Fury; an "escapes with", :data:`_VARIANT_TAGS`), through a ``Not``, an
    "instead", an "and" or an
    "or"; ``None`` for any other condition, and for a cast from one of
    ``chosen_zones``, where the counted copy may be cast by its controller's
    choice of its own alternative cast (:func:`counted_cast_zones`: "If this
    spell was cast from exile" on a card with foretell — Delayed Blast
    Fireball — a condition, as a kicker's)."""
    tag = tag_of(condition)
    if tag in ("CastVariantPaid", "CastVariantPaidInstead") or tag in _VARIANT_TAGS:
        variant = _VARIANT_TAGS.get(tag or "") or getattr(condition, "variant", None)
        zone = _VARIANT_CAST_ZONES.get(variant)
        return None if zone is None or zone in chosen_zones else False
    if tag in ("WasCast", "CastFromZone"):
        zone = getattr(condition, "zone", MISSING)
        if zone in chosen_zones:
            return None
        return not _present(zone) or zone is None or zone == "Hand"
    if tag == "ConditionInstead":
        return cast_zone_holds(getattr(condition, "inner", None), chosen_zones)
    if tag == "Not":
        inner = cast_zone_holds(getattr(condition, "condition", None), chosen_zones)
        return None if inner is None else not inner
    if tag in ("And", "Or"):
        parts = [
            cast_zone_holds(p, chosen_zones)
            for p in list_field(condition, "conditions")
        ]
        if not parts:
            return None
        decisive = tag == "Or"  # an "or" holds by one part, an "and" fails by one
        if decisive in parts:
            return decisive
        if all(part is (not decisive) for part in parts):
            return not decisive
    return None


def _a_flip_outcome(root: object, effect_node: object) -> bool:
    """Whether ``effect_node`` is an outcome of a coin flip (CR 705.2)."""
    return any(
        node is effect_node
        for outcome in iter_flip_outcomes(root)
        for node in _iter_typed_nodes(outcome)
    )


#: The conditions on how the card was cast or paid for, each a choice of the
#: card's controller: an additional or alternative cost paid (CR 118.8, 118.9:
#: kicker, evoke, escape, bargain), a cast variant, the mana spent to cast it
#: ("if {R} was spent to cast this spell" — Firespout), a face-up cost paid,
#: and "if you cast it" / "if you cast it from your hand".
_PAID_CONDITIONS: frozenset[str] = frozenset(
    {
        "AdditionalCostPaid",
        "AdditionalCostPaidInstead",
        "AlternativeManaCostPaid",
        "CastVariantPaid",
        "CastVariantPaidInstead",
        "CastVariantPaidPersistent",
        "CastViaEscape",
        "CastViaKicker",
        "CastingAsVariant",
        "ManaColorSpent",
        "ManaSpentCondition",
        "TurnUpCostSourcePaid",
        "WasCast",
        "WasPlayed",
        "CastFromZone",
        # "If you cast this spell during your main phase" (Sulfurous Blast):
        # when the card is cast is its caster's choice
        "CastDuringPhase",
        # a mode the controller chose as the card entered ("As this Siege
        # enters, choose Khans or Dragons" — Frontier Siege)
        "ChosenLabelIs",
    }
)

#: The conditions on an earlier instruction of the same ability having
#: happened ("If you do, …"; a reflexive "When you do, …", CR 603.12).
DONE_CONDITIONS: frozenset[str] = frozenset({"EffectOutcome", "WhenYouDo"})
#: The old name, kept (:data:`DONE_CONDITIONS`).
_DONE_CONDITIONS = DONE_CONDITIONS


def condition_owned(root: object, effect_node: object, cond: object) -> bool:
    """Whether a condition gating ``effect_node`` is the card's controller's
    own to meet, the kinds phase's tree tells apart (Dan's decision,
    2026-11-30: "an optional cost or action of their own"): how the card was
    cast or paid for, when it was cast, a mode chosen as it entered
    (:data:`_PAID_CONDITIONS`); "attacks alone"; "if you attacked this turn"
    (raid: ``YouAttackedThisTurn``, or a count of your attacks this turn at
    one or more); "if you do" / "when you do" after a "you may" of its
    controller's that is under no condition of its own
    (:func:`_after_your_choice`); and "when you discard a nonland card this
    way" after such a "you may discard". An ``And`` is its own when every
    part is, a ``ConditionInstead`` when its inner condition is. Every other
    kind (the state of the game, a count, a flip, a property of the target,
    a "not", an "or", another player's choice, whether an instruction no one
    chose could be carried out) is not: a kind the tree does not tell apart
    is not either."""
    tag = tag_of(cond) or ""
    if tag == "And":
        parts = [p for p in getattr(cond, "conditions", None) or [] if p is not None]
        return bool(parts) and all(condition_owned(root, effect_node, p) for p in parts)
    if tag == "ConditionInstead":
        inner = getattr(cond, "inner", None)
        return inner is not None and condition_owned(root, effect_node, inner)
    if tag in _PAID_CONDITIONS or tag == "YouAttackedThisTurn":
        return True
    if tag == "Not" and tag_of(getattr(cond, "condition", None)) == "MinCoAttackers":
        # "Whenever ~ attacks alone" (Nefarox, Overlord of Grixis): its
        # controller declares the attackers
        return getattr(getattr(cond, "condition", None), "minimum", None) == 1
    if tag in ("QuantityComparison", "QuantityCheck"):
        return _counts_your_attacks(cond)
    if tag in _DONE_CONDITIONS:
        return _after_your_choice(root, effect_node) is not None
    if tag == "ZoneChangedThisWay":
        before = _after_your_choice(root, effect_node)
        return (
            tag_of(before) == "Discard"
            and getattr(before, "random", False) is not True
            and tag_of(getattr(before, "target", None)) in (None, "Controller")
        )
    return False


def _counts_your_attacks(cond: object) -> bool:
    """Whether a quantity condition is raid's "if you attacked this turn": a
    count of your attacks this turn at one or more."""
    lhs = getattr(cond, "lhs", None)
    qty = getattr(lhs, "qty", None)
    rhs = getattr(cond, "rhs", None)
    return (
        tag_of(lhs) == "Ref"
        and tag_of(qty) == "AttackedThisTurn"
        and getattr(qty, "scope", None) in ("Controller", "You")
        and (
            (getattr(cond, "comparator", None), getattr(rhs, "value", None))
            in (("GE", 1), ("GT", 0))
        )
    )


def _after_your_choice(root: object, effect_node: object) -> object | None:
    """The instruction an "if you do" / "when you do" on ``effect_node``'s
    wrapper refers to (the wrapper before it in the chain), where it is a
    "you may" of the card's controller ("you may sacrifice another creature.
    When you do, …" — Cavalier of Night; "you may pay {2}{U}. If you do, …"
    — Dromar, the Banisher) under no condition of its own; else ``None``: a
    mandatory instruction ("Sacrifice a Mountain. If you do" — The First
    Eruption: whether it could be carried out), a choice another player is
    offered ("Its owner may put it on top of their library. If they do" —
    Clash of Elements), or a choice that waits on a condition of its own
    ("if it shares a creature type with this creature, you may reveal it. If
    you do" — Pyroclast Consul)."""
    return _choice_before(root, _find_owner_wrapper(root, effect_node))


def reflexive_holds(condition: object, before: object) -> bool:
    """Whether a condition is a reflexive "When you do" that holds whenever
    its ability resolves: one after an instruction that is no choice and under
    no condition of its own ("Return target creature card from your graveyard
    to the battlefield. When you do, it fights …" — Back for More). A
    reflexive trigger "trigger[s] based on whether the trigger event or events
    occurred earlier during the resolution" (CR 603.12), and a mandatory
    instruction occurs. After a "you may" of the controller's (Cornered
    Crook's "you may sacrifice an artifact. When you do, …") it is a
    condition, read as the "if you do" of the same structure (the owner's
    ruling of 2026-12-02: the thing has to be there to give up). ``before`` is
    the wrapper the reflexive's clause continues."""
    return (
        tag_of(condition) == "WhenYouDo"
        and before is not None
        and getattr(before, "optional", False) is not True
        and not isinstance(getattr(before, "condition", None), TypedMirrorNode)
    )


#: The options whose doing is a payment the controller may be unable to make
#: (CR 118.3: "A player can't pay a cost without having the necessary
#: resources to pay it fully"): "you may pay {2}. If you don't, …". An "if you
#: don't" after one stays a condition (the owner's ruling of 2026-12-02).
_PAYMENT_OPTIONS: frozenset[str] = frozenset({"PayCost"})


def free_decline(root: object, wrapper: object) -> bool:
    """Whether ``wrapper``'s condition is an "if you don't" (phase's ``Not``
    of ``EffectOutcome``, :func:`_instead_kind` ``if_not``) after an option
    of the card's controller's own under no condition (:func:`_choice_before`)
    that costs nothing to decline: no payment (:data:`_PAYMENT_OPTIONS`).
    The controller chooses which outcome happens, so the "if you don't" is no
    condition ("At the beginning of your upkeep, you may remove a +1/+1
    counter from this creature. If you don't, sacrifice this creature and it
    deals damage …" — Magmasaur; the owner's ruling of 2026-12-02, "No
    condition: a free choice"). One another player decides ("that player may
    pay {2}. … Otherwise" — Fraying Line; "At the beginning of each player's
    upkeep, that player may sacrifice a creature … If that player doesn't" —
    Pillar Tombs of Aku: :func:`refers_to_scoped_player` on a trigger not
    only on your turn), or after a payment, stays a condition."""
    if _instead_kind(wrapper) != "if_not":
        return False
    option = _choice_before(root, wrapper)
    if option is None or tag_of(option) in _PAYMENT_OPTIONS:
        return False
    return not (
        isinstance(root, TypedMirrorNode)
        and getattr(root, "execute", None) is not None
        and trigger_turn_constraint(root) != "OnlyDuringYourTurn"
        and refers_to_scoped_player(root)
    )


def choice_before(root: object, owner: object) -> object | None:
    """:func:`_after_your_choice` for the wrapper ``owner``: phase's "if you
    do" (``EffectOutcome``'s ``OptionalEffectPerformed``) and "when you do"
    refer to the last optional instruction before them in the chain, past
    any mandatory one between ("you may pay {1}{R} and discard a card. If you
    do" — Wolf of Devil's Breach) and past one under an "if you do" of its
    own ("When you do, put a +1/+1 counter on ~, then it fights" — Ace,
    Fearless Rebel). That instruction, where it is the controller's and under
    no condition; else ``None``."""
    chain: list[TypedMirrorNode] = []
    wrapper = getattr(root, "execute", None) or root
    while isinstance(wrapper, TypedMirrorNode) and wrapper is not owner:
        chain.append(wrapper)
        wrapper = getattr(wrapper, "sub_ability", None)
    if wrapper is not owner or owner is None:
        return None
    for before in reversed(chain):
        condition = getattr(before, "condition", MISSING)
        if getattr(before, "optional", None) is not True:
            if _present(condition) and tag_of(condition) not in _DONE_CONDITIONS:
                return None  # a condition of another kind on the way
            continue
        effect = getattr(before, "effect", None)
        mine = (
            effect is not None
            and offered_to_controller(before)
            and not _present(condition)
            and effect_owner_player_scope(root, effect) in YOUR_ACTORS
            and not effect_decided_by_another(root, effect)
        )
        return effect if mine else None
    return None


#: The old name, kept (:func:`choice_before`).
_choice_before = choice_before


def offered_to_controller(holder: object) -> bool:
    """Whether an option phase writes on ``holder`` (its ``optional_for``) is
    offered to no other player: none named, or the controller ("any opponent
    may" is ``AnyOpponent``, :data:`_OPTION_ACTORS`)."""
    offered = getattr(holder, "optional_for", None)
    return not isinstance(offered, str) or offered in _CONTROLLER_PAYERS


def plain_creatures(filt: object) -> bool:
    """Whether a filter names creatures and nothing narrower the number would
    have to read: ``Creature`` (or no type) with at most "another", whoever
    controls them. "An Angel you control", "a creature with deathtouch", "a
    nontoken creature" are narrower."""
    if tag_of(filt) != "Typed":
        return False
    words = list_field(filt, "type_filters")
    if not all(isinstance(w, str) and w == "Creature" for w in words):
        return False
    return set(filter_predicates(filt)) <= {"Another"}


class PaidClause(NamedTuple):
    """An "if you do" / "when you do" whose doing is a creature of yours given
    up (:func:`paid_on_resolution`): how many creatures, and the ``id`` of
    the sacrifice that gives them up."""

    creatures: int
    option: int


def creatures_given_up(
    root: object, wrapper: object, *, up_to: bool = False
) -> PaidClause | None:
    """Whether ``wrapper``'s condition is an "if you do" or a "when you do"
    (:data:`_DONE_CONDITIONS`) on the controller's own option
    (:func:`_choice_before`: a "you may" of theirs under no condition of its
    own) to sacrifice plain creatures of theirs ("you may sacrifice another
    creature. When you do, …" — Ziatora, the Incinerator; "[0]: You may
    sacrifice a creature. If you do, add {B}{B}{B}" — Thomil, the Destroyer;
    :func:`plain_creatures`): that option is a cost paid as the ability
    resolves (CR 118.12: "The action [do something] is a cost, paid when the
    spell or ability resolves"). The one walk for a creature of yours given
    up for what follows: the links' repeating triggers
    (:func:`paid_on_resolution`) and the mana family's ``_creatures_given``
    before the terms record (now ``links.legacy``'s L29, off the record).
    ``None`` for any other option: a sacrifice that names a type or quality,
    an "artifact or creature", a payment of mana, a discard, life, or one
    another player performs.

    The creatures counted: a fixed count, else one; ``up_to`` reads an "up to
    N" as N (the mana family's answer) where the links read it as one (none
    in the pool today)."""
    if tag_of(getattr(wrapper, "condition", None)) not in _DONE_CONDITIONS:
        return None
    option = _choice_before(root, wrapper)
    target = getattr(option, "target", None)
    if not (
        tag_of(option) == "Sacrifice"
        and plain_creatures(target)
        # the option is the controller's own (``_choice_before``), and "to
        # sacrifice a permanent, its controller moves it" (CR 701.21a): a
        # target whose controller phase leaves untyped is theirs ("you may
        # sacrifice another creature" — Caesar, Legion's Emperor)
        and filter_controller(target) in ("You", None)
    ):
        return None
    return PaidClause(
        fixed_count(getattr(option, "count", 1), up_to=up_to) or 1, id(option)
    )


def fixed_count(value: object, *, up_to: bool = True) -> int | None:
    """A count as a number: an int or ``Fixed``, and with ``up_to``
    ``UpTo``'s fixed max, below :data:`SEARCH_COUNT_CAP`; else ``None``."""
    if up_to and tag_of(value) == "UpTo":
        value = getattr(value, "max", None)
    if tag_of(value) == "Fixed":
        value = getattr(value, "value", None)
    if isinstance(value, int) and 0 < value < SEARCH_COUNT_CAP:
        return value
    return None


def paid_on_resolution(tree: ConceptTree) -> Mapping[int, PaidClause]:
    """The clauses of the card's own repeating triggers (:func:`unit_repeats`)
    whose "if you do" / "when you do" asks for a creature of yours given up
    as the trigger resolves (:func:`creatures_given_up`), by the clause's
    ``id``: the owner's ruling of 2026-12-02, "an optional cost paid as a
    repeating trigger resolves is read as the cost it is, where that cost is
    a creature given up" — no condition, the trigger capped by your supply
    of creatures as the same sacrifice in an activation cost is. A one-shot
    (a spell, an enters trigger) and an activated ability are not read.
    Memoized on ``tree``."""
    return memo_on(tree, "_xw_paid_on_resolution", _paid_on_resolution)


def _paid_on_resolution(tree: ConceptTree) -> Mapping[int, PaidClause]:
    """:func:`paid_on_resolution`'s walk."""
    out: dict[int, PaidClause] = {}
    for unit in tree.iter_units("trigger"):
        if not unit_repeats(unit, tree, attacks_again=True):
            continue
        for node in iter_typed_nodes(unit.node):
            paid = creatures_given_up(unit.node, node)
            if paid is not None:
                out[id(node)] = paid
    return MappingProxyType(out)


def creatures_paid_for(tree: ConceptTree, root: object, effect_node: object) -> int:
    """The creatures of yours given up for ``effect_node`` as a repeating
    trigger resolves (:func:`paid_on_resolution`): the sacrifice itself, or
    an instruction an "if you do" / "when you do" on that sacrifice gates
    where the text puts it (:func:`gating_wrappers`, not its "otherwise");
    0 for any other."""
    paid = paid_on_resolution(tree)
    if not paid:
        return 0
    for clause in paid.values():
        if clause.option == id(effect_node):
            return clause.creatures
    chain = gating_wrappers(root, effect_node)
    return next(
        (
            paid[id(wrapper)].creatures
            for wrapper in chain.wrappers
            if id(wrapper) in paid and id(wrapper) not in chain.otherwise_of
        ),
        0,
    )


def effect_condition_owned(
    root: object,
    effect_node: object,
    *,
    as_written: bool = False,
    otherwise: bool = True,
    cast_from_hand: bool = False,
    chosen_zones: frozenset[str] = frozenset(),
    met_scopes: frozenset[int] = frozenset(),
    paid_clauses: frozenset[int] = frozenset(),
) -> bool:
    """Whether ``effect_node`` is conditional (:func:`effect_conditional`) and
    every condition gating it is its controller's own to meet
    (:func:`condition_owned`); a coin flip's outcome is not (CR 705.2).
    ``as_written``, ``otherwise``, ``cast_from_hand`` and ``chosen_zones``:
    :func:`effect_conditional`'s."""
    pairs = _gating_pairs(
        root,
        effect_node,
        as_written=as_written,
        otherwise=otherwise,
        cast_from_hand=cast_from_hand,
        chosen_zones=chosen_zones,
        met_scopes=met_scopes,
        paid_clauses=paid_clauses,
    )
    if not pairs or _a_flip_outcome(root, effect_node):
        return False
    return all(condition_owned(root, subject, c) for subject, c in pairs)


def effect_offered_to(root: object, effect_node: object) -> str | None:
    """The actor of the choice ``effect_node``'s wrapper offers players other
    than its controller (``optional_for``, :data:`_OPTION_ACTORS`): "any player
    may sacrifice a creature" (Brain Gorgers) → :data:`ANY_PLAYER_SCOPE`, "any
    opponent may …" → ``"Opponent"``; ``None`` for the controller's own "may" or
    no choice."""
    owner = _find_owner_wrapper(root, effect_node)
    option = getattr(owner, "optional_for", None)
    return _OPTION_ACTORS.get(option) if isinstance(option, str) else None


#: The ``unless_pay`` payers that are the ability's controller: an "unless you
#: pay" its controller decides.
_CONTROLLER_PAYERS: frozenset[str] = frozenset({"Controller", "You"})


def effect_decided_by_another(root: object, effect_node: object) -> bool:
    """Whether ``effect_node`` happens only as another player than the
    ability's controller decides: an "unless [that player] pays" on its wrapper
    or its ability whose payer isn't the controller (Aether Barrier's "that
    player sacrifices a permanent … unless they pay {1}"), a choice its wrapper
    offers another player (``optional_for``: "any opponent may …"), or a step
    that follows one only if that choice was taken (Vexing Devil's "any
    opponent may have it deal 4 damage to them. If a player does, sacrifice
    this creature"). A condition the controller decides (evoke's "if its evoke
    cost was paid", an "unless you pay") is not another's."""
    owner = _find_owner_wrapper(root, effect_node)
    for holder in (owner, root):
        tax = getattr(holder, "unless_pay", None)
        if isinstance(tax, TypedMirrorNode) and (
            tag_of(getattr(tax, "payer", None)) not in _CONTROLLER_PAYERS
        ):
            return True
    if owner is None:
        return False
    if effect_offered_to(root, effect_node) is not None:
        return True
    cond = getattr(owner, "condition", None)
    if not (
        tag_of(cond) == "EffectOutcome"
        and getattr(cond, "signal", None) == "OptionalEffectPerformed"
    ):
        return False
    return any(
        getattr(w, "sub_ability", None) is owner
        and getattr(w, "optional_for", None) in _OPTION_ACTORS
        for w in iter_typed_nodes(root)
    )


def _delayed_effect_ids(root: object) -> frozenset[int]:
    return frozenset(
        id(inner)
        for delayed in iter_typed_nodes(root)
        if tag_of(delayed) == "CreateDelayedTrigger"
        for inner in iter_typed_nodes(delayed)
        if inner is not delayed
    )


def effect_is_delayed(root: object, effect_node: object) -> bool:
    """Whether ``effect_node`` belongs to a delayed trigger ``root`` sets up
    ("when you next cast a creature spell this turn, …", "at the beginning of
    the next end step, …"): it happens when that trigger resolves, if it ever
    fires, not as ``root`` does (CR 603.7). The delayed nodes are walked once
    per ``root``."""
    if not isinstance(root, TypedMirrorNode):
        return id(effect_node) in _delayed_effect_ids(root)
    return id(effect_node) in memo_on(
        root, "_xw_delayed_effect_ids", _delayed_effect_ids
    )


def _owner_multi_target(root: object, effect_node: object) -> object:
    """The ``multi_target`` range of the wrapper that directly owns
    ``effect_node`` (phase's ``{min, max}`` of how many objects it takes), or
    ``None``."""
    return getattr(_find_owner_wrapper(root, effect_node), "multi_target", None)


def effect_targets_optional(root: object, effect_node: object) -> bool:
    """Whether ``effect_node`` may have no target: "up to one target creature"
    (the effect's own ``up_to``, or its wrapper's ``multi_target`` range starting
    at zero: Summon: Bahamut's "destroy up to one target nonland permanent") or
    a wrapper whose targeting is optional, so the effect can do nothing at all."""
    if getattr(effect_node, "up_to", None) is True:
        return True
    owner = _find_owner_wrapper(root, effect_node)
    if getattr(owner, "optional_targeting", None) is True:
        return True
    return getattr(_owner_multi_target(root, effect_node), "min", None) == 0


def effect_target_count(root: object, effect_node: object) -> int:
    """How many targets ``effect_node``'s wrapper chooses, as a fixed number
    its ``multi_target`` states ("Destroy six target creatures" — Hex: 6;
    "up to two": 2), 1 where it states none or a counted one."""
    most = getattr(_owner_multi_target(root, effect_node), "max", None)
    value = getattr(most, "value", None) if tag_of(most) == "Fixed" else None
    return value if isinstance(value, int) and value > 1 else 1


def effect_takes_any_number(root: object, effect_node: object) -> bool:
    """Whether ``effect_node``'s wrapper takes as many of the objects it names
    as its controller picks, with no most: phase's ``multi_target`` range with
    no ``max``, of targets ("Exile any number of target creatures you
    control" — Eerie Interlude; CR 601.2c: "If the spell has a variable
    number of targets, the player announces how many targets they will
    choose") or of a choice made on resolution ("Exile any number of
    creatures you control" — Another Round). A count its controller chooses:
    no sweep, and no fixed number (:func:`effect_target_count` reads 1)."""
    taken = _owner_multi_target(root, effect_node)
    return isinstance(taken, TypedMirrorNode) and getattr(taken, "max", None) is None


def effect_targets_x(root: object, effect_node: object) -> bool:
    """Whether ``effect_node``'s wrapper takes X targets ("tap X target
    creatures": phase's ``multi_target`` max is a ``Ref`` of the X its
    spell or ability was cast or activated with, ``CostXPaid`` or a named
    ``Variable``; CR 107.3a, 601.2c). A count the controller chooses as they
    cast it: :func:`effect_target_count` reads 1."""
    most = getattr(_owner_multi_target(root, effect_node), "max", None)
    return tag_of(most) == "Ref" and tag_of(getattr(most, "qty", None)) in (
        "CostXPaid",
        "Variable",
    )


def sacrifices_every_match(node: object) -> bool:
    """Whether a sacrifice takes EVERY permanent its filter matches ("Each
    player sacrifices all creatures they control" — Living Death, All Is Dust):
    its count is the number of objects matching its own filter. Never a fixed
    number (Innocent Blood), a share (Pox), or a count of something else ("a
    creature of their choice for each black creature you control" — Din of the
    Fireherd)."""
    count = getattr(node, "count", None)
    counted = getattr(count, "qty", None)
    if tag_of(count) != "Ref" or tag_of(counted) != "ObjectCount":
        return False
    return to_plain(getattr(counted, "filter", None)) == to_plain(
        getattr(node, "target", None)
    )


def sacrifice_names_no_player(root: object, node: TypedMirrorNode) -> bool:
    """Whether a ``Sacrifice`` effect of a typed permanent names no player at all:
    no controller on the sacrificed filter, no ``player_scope`` on the wrapper
    that owns it — the shape of a sacrifice you make yourself, and the shape phase
    leaves when it drops the forcing player ("each opponent … sacrifices",
    "…, then sacrifices")."""
    return (
        tag_of(getattr(node, "target", None)) == "Typed"
        and filter_controller(effect_filter(node)) is None
        and effect_owner_player_scope(root, node) is None
    )


def effect_owner_raw(root: object, effect_node: object) -> str:
    """The ``description`` grounding clause on the wrapper that DIRECTLY owns
    ``effect_node`` (mirrors :func:`effect_owner_duration`'s walk, but reads
    the CLAUSE text instead of the duration tag) — the isolated single-clause
    text a ``ParentTarget``/``TrackedSet`` backreference's real target
    filter is described by, one level closer than the unit's own top-level
    description (which spans every sibling clause and so cannot
    disambiguate WHICH one names an opponent — Mind Spiral / Snaremaster
    Sprite / Stunning Shot / Crashing Wave's stun-counter tail: "tap target
    creature an opponent controls and put a stun counter on it" lives on
    the wrapper owning the ``SetTapState``, not on a sibling "you control"
    clause elsewhere in the same ability). ``""`` when the owner is
    unresolvable or carries no description of its own.
    """
    owner = _find_owner_wrapper(root, effect_node)
    return _node_raw(owner) if owner is not None else ""


def effect_owner_targets_per_opponent(root: object, effect_node: object) -> bool:
    """Whether the wrapper that DIRECTLY owns ``effect_node`` carries a
    ``multi_target`` count that scales by opponent count — phase's
    structural form of "for each opponent, <single-target effect>" (Juvenile
    Mist Dragon: ``multi_target.max`` is a ``PlayerCount`` qty filtered to
    ``Opponent``), or a one-target body ``repeat_for`` that count (Mega Flare's
    "For each opponent, choose up to one target creature that player
    controls"). This is a DIFFERENT tell from the effect's own target
    filter's ``controller`` (which reads the loop's bound iteration
    variable, e.g. ``TargetPlayer`` — ambiguous on its own); the wrapper's
    per-opponent CARDINALITY is unambiguous: one target per opponent,
    the lane's own reading.
    """
    owner = _find_owner_wrapper(root, effect_node)
    if owner is None:
        return False
    mt = getattr(owner, "multi_target", MISSING)
    counts = [
        getattr(mt, "max", None) if isinstance(mt, TypedMirrorNode) else None,
        # "For each opponent, choose up to one target creature that player
        # controls" (Mega Flare, Shellshock): one target, repeated per opponent
        getattr(owner, "repeat_for", None),
    ]
    return any(_counts_opponents(count) for count in counts)


def _counts_opponents(count: object) -> bool:
    """Whether a count is a ``Ref`` of ``PlayerCount`` over opponents."""
    if not isinstance(count, TypedMirrorNode) or tag_of(count) != "Ref":
        return False
    qty = getattr(count, "qty", None)
    if not isinstance(qty, TypedMirrorNode) or tag_of(qty) != "PlayerCount":
        return False
    return tag_of(getattr(qty, "filter", None)) == "Opponent"


def effect_owner_reads_chosen_group(root: object, effect_node: object) -> bool:
    """Whether the wrapper that DIRECTLY owns ``effect_node`` acts on a group an
    earlier clause chose (phase's ``reads_chosen_group`` index — The Eagles Are
    Coming!'s "return each chosen creature")."""
    owner = _find_owner_wrapper(root, effect_node)
    return isinstance(getattr(owner, "reads_chosen_group", None), int)


def effect_owner_duration(root: object, effect_node: object) -> str | None:
    """The ``duration`` tag on the wrapper that DIRECTLY owns ``effect_node``
    (Banisher Priest's exile execute carries ``UntilHostLeavesPlay`` on the
    Spell wrapper, not on the ``ChangeZone`` node itself), or ``None``.
    CR 611.2b.
    """
    owner = _find_owner_wrapper(root, effect_node)
    return node_duration(owner) if owner is not None else None


def exiles_until_host_leaves(
    tree: ConceptTree | None, unit: AbilityUnit, effect_node: object
) -> bool:
    """Whether an exile lasts until the card that made it leaves the battlefield
    (CR 610.3: a zone change "until" a specified event): the wrapper owning it
    carries ``UntilHostLeavesPlay`` ("until this creature leaves the
    battlefield" — Banisher Priest), or another ability of the card returns
    what the card exiled, which phase types as a ``ChangeZoneAll`` of
    ``ExiledBySource`` since v0.131.0: the older wording's leaves trigger,
    beside an enters trigger ("When this enchantment leaves the battlefield,
    return the exiled card to the battlefield under its owner's control" —
    Oblivion Ring, Fiend Hunter, Journey to Nowhere) or an activated or other
    triggered exile (Parallax Wave, Admonition Angel's landfall, Helvault's
    "When Helvault is put into a graveyard from the battlefield"), or an
    ability that sacrifices the card to return them (Synod Sanctum, Safe
    Haven)."""
    if effect_owner_duration(unit.node, effect_node) == "UntilHostLeavesPlay":
        return True
    return linked_return(tree, unit) is not None


def linked_return(
    tree: ConceptTree | None, unit: AbilityUnit
) -> TypedMirrorNode | None:
    """The instruction of another ability of the card that returns what
    ``unit`` exiled to the battlefield (a ``ChangeZoneAll`` of
    ``ExiledBySource`` among :func:`linked_exile_uses`: "When this enchantment
    leaves the battlefield, return the exiled card to the battlefield under
    its owner's control" — Oblivion Ring), or ``None``: the older wording of
    :func:`exiles_until_host_leaves`, whose return states its own controller
    (:func:`return_control`)."""
    if tree is None:
        return None
    return next(
        (
            node
            for _other, node in linked_exile_uses(tree, unit)
            if tag_of(node) == "ChangeZoneAll"
            and getattr(node, "destination", None) == "Battlefield"
        ),
        None,
    )


def linked_exile_uses(
    tree: ConceptTree, unit: AbilityUnit
) -> tuple[tuple[AbilityUnit, TypedMirrorNode], ...]:
    """The instructions of the card's other abilities that act on the cards
    it exiled (phase's ``ExiledBySource`` target, v0.131.0), each with its
    unit, in the tree's order: the abilities linked to ``unit``'s exile (CR
    607.2a: "If an object has an activated or triggered ability printed on it
    that instructs a player to exile one or more cards and an ability printed
    on it that refers either to "the exiled cards" or to cards "exiled with
    [this object]," these abilities are linked."): Oblivion Ring's return,
    Mosswort Bridge's "{G}, {T}: You may play the exiled card without paying
    its mana cost if …" after its hideaway (CR 702.75a). The instructions
    are found once per tree (:func:`memo_on`)."""
    found = memo_on(tree, "_xw_linked_exile_uses", _exiled_by_source_uses)
    return tuple((other, node) for other, node in found if other is not unit)


def _exiled_by_source_uses(
    tree: ConceptTree,
) -> tuple[tuple[AbilityUnit, TypedMirrorNode], ...]:
    """:func:`linked_exile_uses`' walk: every instruction of the tree on
    ``ExiledBySource``, with its unit."""
    return tuple(
        (other, c.node)
        for other in tree.units
        for c in other.effects
        if isinstance(c.node, TypedMirrorNode)
        and tag_of(getattr(c.node, "target", None)) == "ExiledBySource"
    )


# A chosen player the caster may aim anywhere — at an opponent, themself or
# (in Two-Headed Giant) their teammate. ``TargetOpponent`` is deliberately
# absent: "target opponent" can't be pointed at a teammate.
_TARGET_PLAYER_TAGS = frozenset({"Player", "TargetPlayer"})
# The mass/symmetric effect tags: "all"/"each" names no single chosen object
# (the lanes read these through ``_analysis/lanes/_shared.py``).
MASS_EFFECT_TAGS: frozenset[str] = frozenset(
    {"DestroyAll", "ChangeZoneAll", "PutCounterAll", "DamageAll", "DamageEachPlayer"}
)
# The mass-effect tags whose object filter's controller decides who is hit —
# :data:`MASS_EFFECT_TAGS` plus ``PumpAll`` ("creatures your opponents control
# get -2/-2"; "all creatures get -3/-3").
_MASS_REACH_TAGS = MASS_EFFECT_TAGS | {"PumpAll"}


def effect_player_reach(root: object, effect_node: TypedMirrorNode) -> str | None:
    """WHICH players an effect reaches, read from the structure around it:
    ``"per_opponent"`` (a "for each opponent, <targeted effect>" loop),
    ``"opponents"`` (each opponent / your opponents' permanents), ``"each"``
    (each player / every permanent), ``"target"`` (a player the caster chooses),
    ``"scoped"`` (a trigger's "that player" — resolve with
    :func:`scoped_player_scope`), or ``None`` (you, or no player reach).

    The concept node's own ``scope`` is unreliable for this question (Rank Rat's
    discard and Gray Merchant's drain read "you"; Murder reads "each"), so the
    read checks, in order: the owner wrapper's per-opponent ``multi_target``
    (:func:`effect_owner_targets_per_opponent` — first, because the loop's
    bound player reads ``TargetPlayer``); the owner wrapper's ``player_scope``
    (Rank Rat → Opponent, Garruk's -2 → All); a ``player_filter`` (Pestilence
    All, Witty Roastmaster Opponent); the recipient (target player / scoped
    player); an object filter controlled by a target or scoped player (Twisted
    Fates' "each creature target player controls", Face Yourself's
    ``source_filter``, Braids); and, for a mass effect only, its object
    filter's controller (Wrath of God → each; Massacre Wurm → opponents).
    phase can't yet tell "each other player" from "each opponent" — both are
    ``player_scope: Opponent`` (Grave Pact, Syphon Mind)."""
    if effect_owner_targets_per_opponent(root, effect_node):
        return "per_opponent"
    actor = effect_owner_player_scope(root, effect_node)
    if actor == CHOSEN_PLAYER_SCOPE:
        return "target"
    if actor == ANY_PLAYER_SCOPE:
        return "each"
    if actor in OPPONENT_ACTOR_TAGS or actor == YOU_AND_OPPONENT_SCOPE:
        return "opponents"  # (beside you, for the pair)
    # "each other player" (``Others``) reaches your teammate too (CR 102.3), the
    # same call as twohg_scan's veto on phase's ``Opponent`` reading of it.
    if actor in _EACH_ACTOR_TAGS or actor in ("All", OTHERS_SCOPE):
        return "each"
    pf = player_filter_tag(effect_node)
    if pf == "All":
        return "each"
    if pf == "Opponent":
        return "opponents"
    rt = recipient_tag(effect_node)
    if rt in _TARGET_PLAYER_TAGS:
        return "target"
    if rt == "ScopedPlayer":
        return "scoped"
    if rt == "Typed" and _typed_player_recipient(effect_node) in OPPONENT_ACTOR_TAGS:
        # "target opponent draws a card" (Ms. Bumbleflower): phase writes the
        # player as a typeless ``Typed`` filter controlled by an opponent — a
        # player the caster chooses, like a ``Player`` recipient.
        return "target"
    filt = effect_filter(effect_node)
    for f in (filt, getattr(effect_node, "source_filter", None)):
        ctrl = filter_controller(f)
        if ctrl == "ScopedPlayer":
            return "scoped"
        if ctrl in _TARGET_PLAYER_TAGS:
            return "target"
    # Phase-misparse workaround: phase drops the narrowing clause of some mass
    # effects and leaves a typeless filter, which would read as every
    # permanent — v0.94.0's Predictive Preparations ("each of one or two target
    # creatures"; a ``put_counter_tail`` residue since v0.104.0) and Saproling
    # Burst's "destroy all tokens created with this enchantment" (a bare
    # ``Token`` filter). Retire the ``filter_core_types`` condition when
    # test_typeless_mass_filter_canary fails RETIRE-READY.
    if tag_of(effect_node) in _MASS_REACH_TAGS and filter_core_types(filt):
        ctrl = filter_controller(filt)
        if ctrl is None:
            return "each"
        if ctrl in OPPONENT_ACTOR_TAGS:
            return "opponents"
    return None


_TARGET_OPPONENT_MAY = "target opponent may"


def opponent_scope_clause(root: object, effect_node: object) -> str:
    """The clause that speaks for an opponent-scoped effect's ``player_scope``:
    the clause phase parked on the wrapper that owns it, else the whole
    ability's, but only when no other effect of the ability is opponent-scoped
    too (Grave Pact's trigger ``execute`` has no clause of its own), so a
    sibling's words are never pinned on it; ``""`` when neither speaks. The
    phase-misparse reads over ``player_scope: Opponent`` (:func:`targets_one_opponent`,
    twohg_scan's "each other player" veto) read this clause."""
    own = effect_owner_raw(root, effect_node)
    if own:
        return own
    owners = _owner_index(root).owners
    if any(
        key != id(effect_node) and _owner_scope_tag(actor, root) == "Opponent"
        for key, (_, actor) in owners.items()
    ):
        return ""
    ability = getattr(root, "description", None)
    return ability if isinstance(ability, str) else ""


def targets_one_opponent(root: object, effect_node: TypedMirrorNode) -> bool:
    """Whether the one player ``effect_node`` reaches is a target opponent:
    a single opponent the caster chooses, never a teammate (CR 102.3), so
    "target opponent" is neither every opponent nor a player the caster can aim
    at anyone. :func:`effect_player_reach` reads both shapes below as a reach
    of their own (``"target"``, ``"opponents"``); this read tells them apart.

    * Phase writes "target opponent" as a typeless ``Typed`` recipient an
      opponent controls (Armus, Skin of Evil's "target opponent discards two
      cards"; 503 clauses at v0.118.0), and "target player" as a ``Player``
      recipient (Make It So; 728).
    * Phase-misparse workaround: "target opponent may have you draw a card. If
      they don't, …" (Tell Me What You See, Risk Factor, Combustible Gearhulk;
      13 abilities at v0.118.0) is written with the wrapper's ``player_scope:
      Opponent`` — phase's "each opponent" — and no target. Phase has no form
      for one opponent's option, so :func:`opponent_scope_clause` is read for
      "target opponent may", unless it also says "each opponent".
      ``test_target_opponent_may_canary`` fails once phase types the target.
    """
    if _typed_player_recipient(effect_node) in OPPONENT_ACTOR_TAGS:
        return True
    if effect_owner_player_scope(root, effect_node) != "Opponent":
        return False
    clause = opponent_scope_clause(root, effect_node).lower()
    return _TARGET_OPPONENT_MAY in clause and "each opponent" not in clause


def reveal_until_player(node: TypedMirrorNode) -> str | None:
    """The DIGGER of a ``RevealUntil`` effect from its ``player`` node —
    ``"you"`` for an own-library dig (Hermit Druid — ``Controller``); the
    opponent-library digs carry ``ParentTargetController`` /
    ``TriggeringPlayer`` / ``Typed`` → not-you ([P16]-adjacent direction
    gate). ``None`` when unresolvable. CR 701.20a.
    """
    return _scope_from_player_node(getattr(node, "player", None))


def filter_non_types(filt: object) -> tuple[str, ...]:
    """The words a typed filter NEGATES via ``{Non: X}`` entries ("noncreature
    spell" — Ruric Thar → ``("Creature",)``; "non-Zombie" → ``("Zombie",)``).

    The complement of :func:`_type_filter_words` (which DROPS the negation):
    the noncreature-cast punisher gates on the ``Non`` entry itself being
    present. Recurses ``Or`` / ``And``. CR 207.2c / 400.7.
    """
    out: list[str] = []
    t = tag_of(filt)
    if t == "Typed":
        for tf in getattr(filt, "type_filters", ()) or ():
            if isinstance(tf, MirrorVariant) and tf.key == "Non":
                inner = tf.inner
                if isinstance(inner, str):
                    out.append(inner)
                elif isinstance(inner, MirrorVariant):
                    out.append(
                        inner.inner if isinstance(inner.inner, str) else inner.key
                    )
    elif t in ("Or", "And"):
        for sub in getattr(filt, "filters", ()) or ():
            out.extend(filter_non_types(sub))
    return tuple(out)


def has_filter_property(root: object, tag: str, value: str | None = None) -> bool:
    """Whether ANY typed node under ``root`` carries the property ``tag``
    (optionally with ``value``) — the whole-card predicate scan behind the
    legends_matter / historic_matters build-arounds (``HasSupertype:
    Legendary`` — Reki; ``Historic`` — Jhoira). The property tags are unique
    to filter ``properties`` entries, so the deep scan is precise. CR 205.4d
    / 700.6.
    """
    for n in _iter_typed_nodes(root):
        if tag_of(n) != tag:
            continue
        if value is None or getattr(n, "value", None) == value:
            return True
    return False


def zone_change_count_reads(
    root: object,
) -> Iterator[tuple[str | None, str | None, object]]:
    """``(from, to, filter)`` for every ``ZoneChangeCountThisTurn`` qty node
    under ``root`` — the "a permanent left the battlefield this turn"
    condition family (CR 603.10-adjacent state checks). Revolt carries
    ``from: Battlefield`` with NO ``to`` (Airdrop Aeronauts); Morbid carries
    ``to: Graveyard`` (Tragic Slip) — zone-precise, the two must not blur.
    """
    for n in _iter_typed_nodes(root):
        if tag_of(n) != "ZoneChangeCountThisTurn":
            continue
        frm = getattr(n, "from_", MISSING)
        to = getattr(n, "to", MISSING)
        yield (
            frm if isinstance(frm, str) else None,
            to if isinstance(to, str) else None,
            getattr(n, "filter", None),
        )


def entered_this_turn_filters(root: object) -> Iterator[object]:
    """The ``filter`` of every entered-this-turn QTY node under ``root`` —
    the "if a creature entered the battlefield under your control this turn"
    condition family (Bellowing Elk; CR 603.6a-adjacent state check). A
    filterless node (Cactuar's self-check) yields nothing.

    Two shapes: the legacy ``EnteredThisTurn`` qty (controller rides the
    filter itself), and phase v0.32.0's entry-ledger ``BattlefieldEntries
    ThisTurn`` (BB-FU10 — the controller moved to the qty's own ``player``
    field, the filter's controller is null). The ledger shape yields only
    when ``player`` is the Controller, so consumers may accept a None
    filter-controller for it.
    """
    for n in _iter_typed_nodes(root):
        t = tag_of(n)
        if t == "EnteredThisTurn":
            f = getattr(n, "filter", MISSING)
            if _present(f):
                yield f
        elif t == "BattlefieldEntriesThisTurn":
            if tag_of(getattr(n, "player", None)) != "Controller":
                continue
            f = getattr(n, "filter", MISSING)
            if _present(f):
                yield f


# ── Batch-12 typed accessors (life / stax / protection / condition cluster) ──


def protection_cardtype(mod: TypedMirrorNode) -> str | None:
    """The CardType ARGUMENT of an ``AddKeyword {Protection: {CardType: X}}``
    modification (Gor Muldrak — ``"salamanders"``), or ``None`` for any other
    keyword / a protection-from-COLOR payload (White Knight). CR 702.16: the
    type_change lane vocab-validates the argument upstream.
    """
    kw = getattr(mod, "keyword", MISSING)
    if not (isinstance(kw, MirrorVariant) and kw.key == "Protection"):
        return None
    arg = _variant_field(kw.inner, "CardType")
    return arg if isinstance(arg, str) else None


def modify_cost_spell_filter(static_node: TypedMirrorNode) -> object | None:
    """The ``spell_filter`` of a ``{ModifyCost: …}`` static mode, or ``None``.

    The typed_spellcast static arm (b11 follow-up a) reads its subtypes: a
    "<Subtype> spells you cast cost {N} less" static (Goblin Warchief) carries
    the tribe on ``spell_filter`` — CR 601.2f couples the discount to the cast
    event, so the tribal reducer is a cast payoff, subject-bearing.
    """
    mode = getattr(static_node, "mode", MISSING)
    if isinstance(mode, MirrorVariant) and mode.key == "ModifyCost":
        return _variant_field(mode.inner, "spell_filter")
    return None


def cost_reduction_count_filters(node: object) -> Iterator[object]:
    """The filters of the objects a cost reduction counts (CR 601.2f, 602.2b):
    a ``ModifyCost`` static's ``dynamic_count`` ("costs {1} less to cast for
    each creature you control with a +1/+1 counter on it" — Hamza, Guardian of
    Arashin), and an activated ability's own ``cost_reduction`` — its scaling
    ``count`` or the ``condition`` that turns it on ("costs {2} less to activate
    if you control a creature with a +1/+1 counter on it" — Starport
    Security)."""
    mode = getattr(node, "mode", MISSING)
    if isinstance(mode, MirrorVariant) and mode.key == "ModifyCost":
        count = _variant_field(mode.inner, "dynamic_count")
        if tag_of(count) == "ObjectCount":
            filt = getattr(count, "filter", None)
            if filt is not None:
                yield filt
    reduction = getattr(node, "cost_reduction", MISSING)
    if not isinstance(reduction, TypedMirrorNode):
        return
    cond = getattr(reduction, "condition", None)
    for site, field in ((reduction, "count"), (cond, "lhs"), (cond, "rhs")):
        filt = ref_count_filter(site, field)
        if filt is not None:
            yield filt


def cost_reduction_counters(node: object) -> str | None:
    """The kind of counter an activated ability's own ``cost_reduction`` counts
    across objects that aren't an opponent's (a ``CountersOnObjects`` count —
    "This ability costs {1} less to activate for each +1/+1 counter on creatures
    you control", Deepwood Denizen), or ``None``. CR 602.2b."""
    reduction = getattr(node, "cost_reduction", MISSING)
    if not isinstance(reduction, TypedMirrorNode):
        return None
    return counters_on_your_objects(count_operand_qty(reduction, fields=("count",)))


def counters_on_your_objects(qty: object) -> str | None:
    """The counter kind a ``CountersOnObjects`` quantity counts across objects
    that aren't an opponent's ("for each +1/+1 counter on other creatures you
    control" — Gleam of Authority), or ``None`` for any other quantity."""
    if tag_of(qty) != "CountersOnObjects":
        return None
    if filter_controller(getattr(qty, "filter", None)) == "Opponent":
        return None
    kind = getattr(qty, "counter_type", None)
    return kind if isinstance(kind, str) else None


def static_mode_field(node: object, field: str) -> object:
    """One named field of a parameterized static MODE's payload, or ``None``.

    The stax census reads discriminating sub-fields off the variant modes the
    b12 port added — ``who`` (``CantBeActivated`` / ``CantBeCast`` /
    ``PerTurnCastLimit`` …), ``source_filter`` (the Arrest pacify veto),
    ``defender`` (``MaxAttackersEachCombat``). ``None`` for a plain-string
    mode or an absent field.
    """
    mode = getattr(_mode_carrier(node), "mode", MISSING)
    if isinstance(mode, MirrorVariant):
        return _variant_field(mode.inner, field)
    return None


def exile_pile_counter_kind(node: object) -> str | None:
    """The counter kind marking the pile in exile a play-from-exile static lets
    you play from ("you may play cards you don't own with stash counters on them
    from exile" — Tinybones, Bauble Burglar: phase v0.133.0's
    ``ExileCastPermission`` over a ``CounterLinked`` pool), or ``None`` when
    ``node`` is no such static. The exile zone is the mode's own, so the
    affected filter names none."""
    if static_mode_tag(node) != "ExileCastPermission":
        return None
    pool = static_mode_field(node, "pool")
    if not (isinstance(pool, MirrorVariant) and pool.key == "CounterLinked"):
        return None
    matcher = pool.inner
    if isinstance(matcher, MirrorVariant):
        matcher = matcher.inner
    kind = getattr(matcher, "data", None)
    return kind if isinstance(kind, str) else ""


def distribute_counter_kind(node: TypedMirrorNode) -> str:
    """The counter kind of a ``PutCounter`` effect's ``distribute`` marker
    (Verdurous Gearhulk — ``{Counters: "P1P1"}`` → ``"P1P1"``), ``""`` when the
    placement is not a distribute-among (CR 601.2d). v0.9.0 DOES carry the
    marker — the earlier "[P-fold]" note was stale.
    """
    d = getattr(node, "distribute", MISSING)
    if _present(d) and tag_of(d) == "Counters":
        data = getattr(d, "data", None)
        return data if isinstance(data, str) else ""
    return ""


def iter_typed_nodes(root: object) -> Iterator[TypedMirrorNode]:
    """Public deep walk over every typed node reachable from ``root`` (the
    generic scan behind narrow unique-tag reads — the b12 saga CountersOn
    and big-hand HandSize operand arms). Cycle-safe, field-order agnostic.
    Iterates the memoized flat walk (see :func:`_typed_nodes`).
    """
    yield from _typed_nodes(root)


def iter_condition_sites(root: object) -> Iterator[TypedMirrorNode]:
    """Every CONDITION-site subtree root under one unit node: each ``condition``
    field plus each ``activation_restrictions`` entry (Companion of the Trials'
    ``RequiresCondition``). The superfriends lane scans ONLY these sites — an
    effect TARGET filter naming a Planeswalker is removal, not synergy
    (checklist gate; CR 306.5).
    """
    for n in _iter_typed_nodes(root):
        cond = getattr(n, "condition", MISSING)
        if isinstance(cond, TypedMirrorNode):
            yield cond
        ars = getattr(n, "activation_restrictions", MISSING)
        if _present(ars) and isinstance(ars, list):
            for ar in ars:
                if isinstance(ar, TypedMirrorNode):
                    yield ar


def requires_condition_inner(node: object) -> object | None:
    """The condition a ``RequiresCondition`` activation restriction carries ("Activate
    only if …", CR 602.5), unwrapped from its ``data`` variant; ``None`` for the
    empty marker phase leaves when it couldn't structure the condition."""
    data = getattr(node, "data", None)
    return data.inner if isinstance(data, MirrorVariant) else data


def activation_restriction_conditions(node: object) -> Iterator[object | None]:
    """The condition of each ``RequiresCondition`` activation restriction on one
    ability node (:func:`requires_condition_inner`; ``None`` for an empty marker).
    Timing and per-turn restrictions ("as a sorcery", "once each turn") aren't
    conditions and are skipped."""
    ars = getattr(node, "activation_restrictions", MISSING)
    if not (_present(ars) and isinstance(ars, list)):
        return
    for ar in ars:
        if tag_of(ar) == "RequiresCondition":
            yield requires_condition_inner(ar)


def restricting_conditions(node: object) -> Iterator[object | None]:
    """The conditions of an ability's activation restrictions
    (:func:`activation_restriction_conditions`) less a zone fact
    (:func:`is_zone_fact`: "Activate only if this card is in your graveyard"
    on an ability that works only from there): the conditions that gate it
    (CR 602.1b)."""
    for cond in activation_restriction_conditions(node):
        if not is_zone_fact(node, cond):
            yield cond


def hand_size_scopes(root: object) -> tuple[str, ...]:
    """The player scope of every ``HandSize`` / ``HandSizeExact`` /
    ``HandSizeOneOf`` QTY operand under one unit node (Maro's dynamic-P/T
    pair, Akki Underling's threshold condition). The big_hand_matters lane
    fires only on a ``"you"`` scope ([P5] — an opponent-hand count is not
    your grip payoff). A player-less operand reports ``"you"`` (phase's
    implicit controller). CR 402.2.
    """
    out: list[str] = []
    for n in _iter_typed_nodes(root):
        if tag_of(n) in ("HandSize", "HandSizeExact", "HandSizeOneOf"):
            player = getattr(n, "player", MISSING)
            if not _present(player):
                out.append("you")
                continue
            out.append(_scope_from_player_node(player) or "any")
    return tuple(out)


# ── self searches (CR 701.23a) ────────────────────────────────────────────────
# The shared search-your-library walks: the tutor / ramp lanes
# (``tree_synthesis.mana_ramp_lands``) and card_classify's land-search reads both
# go through them.

_TUTOR_DIRECTED_PLAYER_TAGS = TARGETED_PLAYER_TAGS | {
    "Opponent",
    "Opponents",
    "EachOpponent",
    "TriggeringPlayer",
    "ScopedPlayer",
    "ParentTargetController",
    "ParentObjectTargetController",
}
_TUTOR_NON_SELF_ABILITY_SCOPE = frozenset(
    {
        "All",
        "AllExcept",
        "EachPlayer",
        "Opponent",
        "Opponents",
        "EachOpponent",
        "ParentTargetController",
        "ParentObjectTargetController",
    }
)
_TUTOR_SIBLING_RECIPIENT_CONCEPTS = frozenset(
    {"gain_life", "lose_life", "draw", "discard"}
)
# A bespoke non-SearchLibrary effect tag phase uses for a still-genuine own-
# library search (Teacher's Pet's Augment-combine); mapped to concept "tutor"
# in the crosswalk (crosswalk.EFFECT_CONCEPTS) alongside SearchLibrary.
TUTOR_EFFECT_TAGS = frozenset({"SearchLibrary", "ChooseAugmentAndCombineWithHost"})


def tutor_ability_body(unit: AbilityUnit) -> TypedMirrorNode | None:
    """The execute-shaped ability body carrying ``ability_tag`` /
    ``player_scope`` -- a trigger/replacement unit wraps its real ability body
    one level down in ``.execute`` (``AbilityUnit.node`` is the OUTER trigger/
    replacement wrapper for those origins); an ``ability``-origin unit's own
    node already IS that body."""
    if unit.origin in ("trigger", "replacement"):
        ex = getattr(unit.node, "execute", MISSING)
        return ex if isinstance(ex, TypedMirrorNode) else None
    return unit.node


def _searcher_is_self(tp: object) -> bool | None:
    """Whose library a ``SearchLibrary``'s own ``target_player`` names: ``True``
    for you (``Typed`` You/Controller), ``False`` for another player (Player/
    Target/Opponent(s)/TriggeringPlayer/ScopedPlayer/ParentTarget(Controller)),
    ``None`` when it names nobody (absent -- the default searcher is you) or an
    unknown shape."""
    if tp is MISSING or tp is None:
        return None
    t = tag_of(tp)
    if t in _TUTOR_DIRECTED_PLAYER_TAGS:
        return False
    if t == "Typed":
        return getattr(tp, "controller", None) in ("You", "Controller")
    return None


def _players_you_chose(unit: AbilityUnit, tp: object) -> bool:
    """Whether a search's ``target_player`` is the players the ability's
    controller chose as its heading targets ("Choose two target players. Each
    of them searches their library" — Scheming Symmetry, its searchers written
    by ``misparsed_shapes``): a ``DeclaredPlayer`` of the group a heading
    ``TargetOnly`` of players declares. The target is any ``Player``, no
    filter keeping you out (CR 115.1: targets are "object(s) and/or
    player(s)"), so such a search can be of your own library: read as yours,
    the reading the card had before its searchers were written."""
    if tag_of(tp) != "DeclaredPlayer":
        return False
    head = unit.node
    first = getattr(head, "effect", None)
    return (
        tag_of(first) == "TargetOnly"
        and tag_of(getattr(first, "target", None)) == "Player"
        and getattr(head, "declares_chosen_group", None) == getattr(tp, "group", None)
    )


def _unit_search_vetoed(unit: AbilityUnit) -> bool:
    """The whole-unit vetoes on a self search: a symmetric/opponent-scoped
    ability (``player_scope`` on the execute body -- Old-Growth Dryads'
    ``Opponent``, Weird Harvest's ``All``), or a sibling gain_life/lose_life/
    draw/discard effect naming another player (Restorative Technique's "target
    player gains 2 life, then searches their library" -- the search itself
    carries no recipient, inheriting the preceding effect's)."""
    body = tutor_ability_body(unit)
    ps_tag = tag_of(getattr(body, "player_scope", None)) if body else None
    if ps_tag in _TUTOR_NON_SELF_ABILITY_SCOPE:
        return True
    return any(
        c.concept in _TUTOR_SIBLING_RECIPIENT_CONCEPTS
        and explicit_recipient_scope(c.node) in ("opponents", "each", "any")
        for c in unit.effects
    )


def _is_cycling_search(unit: AbilityUnit) -> bool:
    """A Cycling/Landcycling/Typecycling reminder-granted search (``ability_tag``
    Cycling -- CR 702.29e: "[Type]cycling" searches for a [type] card and puts it
    into your hand; CR 702.29a: it functions only from your hand)."""
    return tag_of(getattr(tutor_ability_body(unit), "ability_tag", None)) == "Cycling"


def unit_is_self_tutor(unit: AbilityUnit) -> bool | None:
    """Whether THIS unit's tutor concept(s) search YOUR OWN library (CR
    701.23a), or ``None`` if the unit carries no tutor concept at all.

    Four vetoes, all typed: (1) a Cycling/Landcycling/Typecycling reminder-
    granted search (:func:`_is_cycling_search` -- a keyword reminder is not a
    deliberate tutor); (2)/(3) :func:`_unit_search_vetoed`; (4) the search's
    own ``target_player`` (:func:`_searcher_is_self`). A unit MAY carry more
    than one SearchLibrary (Sadistic Sacrament's directed find-and-exile chains
    a second, recipient-less SearchLibrary for "the rest") -- if ANY search in
    the unit is directed, the WHOLE unit is (they share one targeted-player
    action chain). :func:`land_searches` judges each search on its own."""
    tutors = [
        c
        for c in unit.effects
        if c.concept == "tutor" and tag_of(c.node) in TUTOR_EFFECT_TAGS
    ]
    if not tutors:
        return None
    if _is_cycling_search(unit) or _unit_search_vetoed(unit):
        return False
    saw_self = False
    for c in tutors:
        tp = getattr(c.node, "target_player", MISSING)
        verdict = True if _players_you_chose(unit, tp) else _searcher_is_self(tp)
        if verdict is False:
            return False
        if verdict is True or tp is MISSING or tp is None:
            saw_self = True
        # unknown target_player shape -- never guess either way for THIS node
    return saw_self or None


def self_tutor_found_types(tree: ConceptTree) -> tuple[str, ...]:
    """The card types the card's own-library searches find, sorted: in a self
    tutor's unit (:func:`unit_is_self_tutor`), each search of your library
    (:func:`self_searches`) by its filter's card types (CR 205.2a; CR 701.23a:
    a search finds "a card that matches the given description") — Fabricate
    ``("Artifact",)``, Enlightened Tutor ``("Artifact", "Enchantment")``, Call
    the Gatewatch ``("Planeswalker",)``. A search for any card (Demonic Tutor)
    names none."""
    card_types = PERMANENT_CARD_TYPES | {"Instant", "Sorcery"}
    found: set[str] = set()
    for unit in tree.units:
        if unit_is_self_tutor(unit) is not True:
            continue
        for search in self_searches(unit):
            found.update(
                t
                for t in filter_core_types(getattr(search, "filter", None))
                if t in card_types
            )
    return tuple(sorted(found))


#: CR 205.3i's full land-type list, lowercased. The one copy: the land-animate
#: lanes' narrower set (``lanes/_shared._LAND_SUBTYPE_WORDS``) is derived from it.
LAND_SUBTYPE_WORDS: frozenset[str] = frozenset(
    {
        "cave",
        "desert",
        "forest",
        "gate",
        "island",
        "lair",
        "locus",
        "mine",
        "mountain",
        "plains",
        "planet",
        "power-plant",
        "sphere",
        "swamp",
        "tower",
        "town",
        "urza's",
    }
)


def _has_basic_supertype(filt: object) -> bool:
    return any(
        tag_of(p) == "HasSupertype" and getattr(p, "value", None) == "Basic"
        for p in (getattr(filt, "properties", None) or ())
    )


def search_filter_land_facts(f: object) -> tuple[bool, bool] | None:
    """``(can_fetch_land, fetches_only_lands)`` for a ``SearchLibrary``
    filter, or ``None`` when phase left the filter unresolved (a bare ``Any``
    -- Planar Engineering's "four basic land cards"; an empty ``Typed`` --
    Wild Endeavor's dice-scaled count). Landish = a ``Land`` core type, a CR
    205.3i land-subtype word, or a ``HasSupertype Basic`` property (CR
    305.6); land-ONLY additionally requires no nonland core type / nonland
    subtype disjunct (Archdruid's Charm's Or(Creature, Land) can fetch a
    creature, so it is landish but never land-only)."""
    t = tag_of(f)
    if t in ("Or", "And"):
        subs = [
            search_filter_land_facts(x) for x in (getattr(f, "filters", None) or ())
        ]
        subs = [s for s in subs if s is not None]
        if not subs:
            return None
        can = any(c for c, _ in subs)
        only = all(o for _, o in subs) if t == "Or" else any(o for _, o in subs)
        return can, only
    if t != "Typed":
        return None
    cores = set(filter_core_types(f))
    subtys = {s.lower() for s in filter_subtypes(f)}
    basic = _has_basic_supertype(f)
    if not cores and not subtys and not basic:
        return None
    landish = bool("Land" in cores or (subtys & LAND_SUBTYPE_WORDS) or basic)
    only = (
        landish and not (cores - {"Land", "Card"}) and not (subtys - LAND_SUBTYPE_WORDS)
    )
    return landish, only


def iter_search_landings(unit: AbilityUnit) -> Iterator[tuple[str, bool]]:
    """``(destination, enters_tapped)`` for every place the UNIT's searched
    card(s) can land: the search node's own ``split`` (Cultivate's
    one-to-battlefield-tapped / rest-to-hand) plus every ``ChangeZone`` in the
    unit that puts the searched card (:func:`puts_searched_card`)."""
    for n in iter_typed_nodes(unit.node):
        t = tag_of(n)
        if t == "SearchLibrary":
            split = getattr(n, "split", MISSING)
            if split is not MISSING and split is not None:
                primary = getattr(split, "primary_destination", None)
                if isinstance(primary, str):
                    yield primary, getattr(split, "primary_enter_tapped", None) is True
                rest = getattr(split, "rest_destination", None)
                if isinstance(rest, str):
                    yield rest, False
        elif t == "ChangeZone" and puts_searched_card(n):
            d = getattr(n, "destination", None)
            if isinstance(d, str):
                yield d, getattr(n, "enter_tapped", None) is True


def puts_searched_card(node: object) -> bool:
    """Whether a ``ChangeZone`` puts the card a search of its unit found: one
    whose origin is ``Library`` (the plain "put that card into X"
    continuation) or absent with an ``Any`` / ``ParentTarget`` target (the
    conditional-continuation shape phase emits for "put it onto the
    battlefield tapped if it's a land card" -- an origin-less ChangeZone
    chained onto the search's own result)."""
    if tag_of(node) != "ChangeZone":
        return False
    origin = getattr(node, "origin", MISSING)
    if origin is not MISSING and origin is not None:
        return origin == "Library"
    return tag_of(getattr(node, "target", None)) in ("Any", "ParentTarget")


# ── land searches and mana colours (card_classify's IR reads) ─────────────────
# ``card_classify.color_sources`` / ``land_fetch_profile`` / ``is_fixing_land``
# and the tuner's fixing read go through these, never oracle text.

#: The basic land types and the mana each one's intrinsic ability adds (CR 305.6:
#: "An object with the land card type and a basic land type has the intrinsic
#: ability '{T}: Add [mana symbol]'" -- Plains {W}, Island {U}, Swamp {B},
#: Mountain {R}, Forest {G}).
BASIC_LAND_TYPE_COLORS: dict[str, str] = {
    "Plains": "W",
    "Island": "U",
    "Swamp": "B",
    "Mountain": "R",
    "Forest": "G",
}
_MANA_COLOR_LETTER: dict[str, str] = {
    "White": "W",
    "Blue": "U",
    "Black": "B",
    "Red": "R",
    "Green": "G",
    "Colorless": "C",
}
_FIVE_COLORS: frozenset[str] = frozenset("WUBRG")

#: What a land search can find, colour-wise: the colours its basic land types
#: name, ``"any_basic"`` for a basic land of any type (resolved against the
#: deck's own basics), or ``"any"`` for any land card.
type LandColors = frozenset[str] | Literal["any", "any_basic"]


def _merge_land_colors(
    parts: Iterable[LandColors],
) -> LandColors:
    """The union of several :data:`LandColors` (``"any"`` > ``"any_basic"`` > the
    named colours)."""
    named: set[str] = set()
    basic = False
    for p in parts:
        if p == "any":
            return "any"
        if p == "any_basic":
            basic = True
        elif isinstance(p, frozenset):
            named |= p
    return "any_basic" if basic else frozenset(named)


def land_search_colors(filt: object) -> LandColors | None:
    """The colours of mana a land found by a ``SearchLibrary`` filter can make,
    or ``None`` when the filter can't find a land (or phase left it unresolved
    -- see :func:`search_filter_land_facts`).

    A filter naming basic land types (Wood Elves' "Forest card", Farseek's
    "Plains, Island, Swamp, or Mountain card", Krosan Verge's "a Forest card and
    a Plains card") reads those types' colours (CR 305.6); a basic land with no
    type named (Evolving Wilds, Cultivate) is ``"any_basic"`` (CR 205.4c: a basic
    land is one with the basic supertype); any land card (Sylvan Scrying, Knight
    of the Reliquary) is ``"any"``. A filter naming only non-basic land types
    (a Gate, a Desert) names no colour: an empty set. ``Or`` / ``And`` widen to
    the broadest arm (Archdruid's Charm's creature-or-land reads its land arm)."""
    t = tag_of(filt)
    if t in ("Or", "And"):
        arms = [land_search_colors(x) for x in (getattr(filt, "filters", None) or ())]
        found = [a for a in arms if a is not None]
        return _merge_land_colors(found) if found else None
    facts = search_filter_land_facts(filt)
    if facts is None or not facts[0]:
        return None
    subtypes = filter_subtypes(filt)
    if subtypes:
        return frozenset(
            BASIC_LAND_TYPE_COLORS[s] for s in subtypes if s in BASIC_LAND_TYPE_COLORS
        )
    return "any_basic" if _has_basic_supertype(filt) else "any"


#: Phase's "any number" search count is i32::MAX (Nissa, Who Shakes the World's
#: -8: "any number of Forest cards"); a read caps it at a whole deck's worth.
SEARCH_COUNT_CAP = 99


def _count_value(node: object, field: str = "count") -> int | None:
    """``field``'s fixed magnitude (:func:`amount_factor`), unwrapping an ``UpTo``
    to its ``max``; None when dynamic or absent."""
    if not isinstance(node, TypedMirrorNode):
        return None
    if has_fixed_count(node, field):
        return amount_factor(node, field)
    q = getattr(node, field, MISSING)
    if _present(q) and tag_of(q) == "UpTo":
        return _count_value(q, "max")
    return None


def search_count(node: TypedMirrorNode) -> int:
    """How many cards a ``SearchLibrary`` puts where it puts them: a ``split``'s
    primary count when only the primary pile goes to the battlefield (Cultivate's
    one of two), else the search's own count (``Fixed`` / ``UpTo`` max). A
    dynamic count (Settle the Wreckage's "that many") reads 1; "any number"
    reads :data:`SEARCH_COUNT_CAP`."""
    split = getattr(node, "split", MISSING)
    if _present(split) and getattr(split, "rest_destination", None) != getattr(
        split, "primary_destination", None
    ):
        primary = getattr(split, "primary_count", None)
        if isinstance(primary, int) and getattr(split, "primary_destination", None) == (
            "Battlefield"
        ):
            return min(primary, SEARCH_COUNT_CAP)
    n = _count_value(node)
    return min(n, SEARCH_COUNT_CAP) if n is not None and n > 0 else 1


def search_count_is_counted(node: TypedMirrorNode) -> bool:
    """Whether a ``SearchLibrary``'s count is X or counted off the board, so
    :func:`search_count`'s number is a stand-in: no fixed count and no fixed
    split pile ("up to that many" — Scapeshift)."""
    split = getattr(node, "split", MISSING)
    if _present(split) and isinstance(getattr(split, "primary_count", None), int):
        return False
    return _count_value(node) is None


def is_self_enters_trigger(unit: AbilityUnit) -> bool:
    """Whether UNIT is a trigger that fires when the card ITSELF enters: an
    enters event watching ``SelfRef`` -- never another permanent entering (Deep
    Gnome Terramancer's "whenever one or more lands enter under an opponent's
    control", a landfall trigger)."""
    if unit.origin != "trigger" or unit.trigger_event not in ENTERS_EVENTS:
        return False
    return tag_of(getattr(unit.node, "valid_card", None)) == "SelfRef"


def set_off_by_its_cast(unit: AbilityUnit) -> bool:
    """Whether a trigger on the card itself entering
    (:func:`is_self_enters_trigger`) goes off as the card cast from its
    owner's hand enters: a spell is put on the stack from where it is (CR
    601.2a) and a permanent spell enters the battlefield as it resolves (CR
    608.3a), from the stack, so the trigger names no other zone the card must
    come from (phase's ``origin``: "When this creature enters from a
    graveyard" — Treacherous Pit-Dweller, ``Graveyard``; "enters from your
    hand", put there by ninjutsu — Thousand-Faced Shadow, ``Hand``)."""
    return is_self_enters_trigger(unit) and not _present(
        getattr(unit.node, "origin", None)
    )


def is_self_cast_trigger(unit: AbilityUnit) -> bool:
    """Whether UNIT is a trigger on the card ITSELF being cast ("When you cast
    this spell, draw four cards" — Kozilek, Butcher of Truth): a cast event
    watching ``SelfRef``, which triggers as the card becomes cast (CR
    601.2i), once a cast — never a trigger on other spells, nor heroic's
    "a spell that targets ~"."""
    if unit.origin != "trigger" or unit.trigger_event not in (
        "cast_spell",
        "spellcastorcopy",
    ):
        return False
    return tag_of(getattr(unit.node, "valid_card", None)) == "SelfRef"


#: The trigger events of the card itself (``valid_card`` ``SelfRef``) that the
#: rules let happen to one object once (:func:`triggers_once_an_object`):
#: it is turned face up, cycled, discarded, or the creature it haunts dies.
_ONCE_AN_OBJECT_EVENTS: frozenset[str] = frozenset(
    {"turnfaceup", "cycled", "discarded", "hauntedcreaturedies"}
)


def triggers_once_an_object(unit: AbilityUnit, *, own_moves: bool = False) -> bool:
    """Whether UNIT is a trigger on an event of the card's own that the rules
    let happen to one object once, so the trigger goes off once a copy as
    its enters trigger does: its own cast (:func:`is_self_cast_trigger`, CR
    601.2i: it triggers as the spell becomes cast); its being turned face up
    ("When this creature is turned face up" — Thelonite Hermit; CR 702.37e
    and 702.168d: only a face-down permanent is turned face up); its own door
    unlocked (phase's ``UnlockDoor`` mode, which names no other object: every
    such trigger on the bulk is "When you unlock this door"; CR 709.5e: the
    unlock cost of a locked half; 709.5d: the cast half unlocks as it
    enters); its cycling (CR 702.29a: "Discard this card"); its discard (CR
    701.9a: moved from its owner's hand to their graveyard); the creature it
    haunts dying (CR 702.55b: the object its haunt ability targeted). Only
    another card's effect makes such an event happen to it again (a card
    turned face down again, a door locked again, CR 709.5g; a card back in a
    hand is a new object, CR 400.7), as a blink makes its enters trigger go
    off again. Not one that also watches other objects ("Whenever ~ or
    another creature you control is turned face up" — Printlifter Ooze),
    nor one the event can come back to ("Whenever this creature mutates",
    CR 702.140d). ``own_moves`` (the enters links) also takes the card's own
    move between two zones off the battlefield
    (:func:`_own_move_off_the_battlefield`); every other caller reads it
    without."""
    if is_self_cast_trigger(unit):
        return True
    if unit.origin != "trigger":
        return False
    watched = tag_of(getattr(unit.node, "valid_card", None))
    if own_moves and watched == "SelfRef" and _own_move_off_the_battlefield(unit):
        return True
    if unit.trigger_event == "unlockdoor":
        return watched in (None, "SelfRef")
    return watched == "SelfRef" and unit.trigger_event in _ONCE_AN_OBJECT_EVENTS


def _own_move_off_the_battlefield(unit: AbilityUnit) -> bool:
    """Whether a trigger watches the card itself move between two zones other
    than the battlefield ("When this card is put into your graveyard from your
    library" — Narcomoeba): once a copy, since the card that arrives in the zone
    is a new object (CR 400.7) and only another card's effect moves it back.
    Read for :func:`triggers_once_an_object`'s ``own_moves`` (the enters links
    only)."""
    origin = getattr(unit.node, "origin", None)
    dest = getattr(unit.node, "destination", None)
    return (
        unit.trigger_event == "changes_zone"
        and isinstance(origin, str)
        and isinstance(dest, str)
        and "Battlefield" not in (origin, dest)
    )


#: The derived trigger events a permanent's own leaving fires (CR 603.6c, a
#: leaves-the-battlefield ability): its death, its sacrifice, any leaving.
SELF_LEAVE_EVENTS: frozenset[str] = frozenset({"dies", "leaves", "sacrificed"})


def drawing_players(unit: AbilityUnit, *, controller_is_you: bool = False) -> str:
    """Whose drawing a card a trigger waits for, where the trigger names a
    player and nothing narrower: ``"opponents"`` ("Whenever an opponent draws
    a card" — Smothering Tithe), ``"you"``, ``"each"`` (a player); ``""`` for
    any other unit. Phase's ``Drawn`` mode keeps the drawing player as its
    ``valid_target``. CR 504.1: in each draw step "the active player draws a
    card", so each such player draws at least once on each of their turns.
    ``controller_is_you``: phase's ``Controller`` player ("Whenever you draw
    a card" — Sheoldred, the Apocalypse) read as ``"you"``, the life links'
    reading (the card-draw and mana links keep ``""`` for it until a slice of
    their own moves their numbers)."""
    if unit.origin != "trigger" or unit.trigger_event != "drawn":
        return ""
    if getattr(unit.node, "constraint", None) is not None:
        # "draws their second card each turn" (Gleaming Splendor): a draw the
        # rules give no rate for
        return ""
    player = getattr(unit.node, "valid_target", None)
    if player is None:
        return "each"
    if controller_is_you and tag_of(player) == "Controller":
        return "you"
    if (
        tag_of(player) != "Typed"
        or list_field(player, "properties")
        or list_field(player, "type_filters")
    ):
        return ""
    side = getattr(player, "controller", None)
    return {"Opponent": "opponents", "You": "you", None: "each"}.get(side, "")


#: The replacement modes that leave it to the player: "you may have this land
#: enter tapped as a copy of …" (``Optional`` — Echoing Deeps, Vesuva) and "you
#: may pay 2 life. If you don't, it enters tapped" (``MayCost`` — a shock land).
_DECLINABLE_MODES = frozenset({"Optional", "MayCost"})


def taps_itself_entering(unit: AbilityUnit, *, declinable: bool = False) -> bool:
    """Whether ``unit`` is a replacement of the card's own that has it enter the
    battlefield tapped ("This artifact enters tapped" — Worn Powerstone; CR
    614.1d: a replacement effect): a ``Moved`` replacement whose instruction
    taps the card itself (``SetTapState`` ``Tap`` of ``SelfRef``), and that the
    player may not decline (:data:`_DECLINABLE_MODES`). Never one that taps or
    untaps other permanents ("Gates you control enter untapped" — Gond
    Gate). With ``declinable``, one the player may decline too, where the tap is
    what declining it does ("you may pay 2 life. If you don't, it enters
    tapped" — Hallowed Fountain: the ``MayCost`` mode's ``decline`` effect, or
    an instruction its ``sub_ability`` chain carries after it: Multiversal
    Passage's "choose a basic land type. Then you may pay 2 life. If you
    don't, it enters tapped", whose decline repeats the choice and taps the
    land in its sub ability)."""
    if unit.origin != "replacement" or replacement_event_tag(unit.node) != "Moved":
        return False
    mode = getattr(unit.node, "mode", None)
    if tag_of(mode) in _DECLINABLE_MODES:
        if not declinable:
            return False
        step = getattr(mode, "decline", None)
        while step is not None:
            if _self_tap_node(getattr(step, "effect", None)):
                return True
            step = getattr(step, "sub_ability", None)
    return any(_self_tap_node(c.node) for c in unit.effects)


def _self_tap_node(node: object) -> bool:
    """A ``SetTapState`` ``Tap`` of the card itself (``SelfRef``)."""
    return (
        tag_of(node) == "SetTapState"
        and tag_of(getattr(node, "state", None)) == "Tap"
        and tag_of(getattr(node, "target", None)) == "SelfRef"
    )


def life_to_enter_untapped(unit: AbilityUnit) -> int | None:
    """The life a player may pay to have the card enter untapped, where
    declining taps it ("As this land enters, you may pay 2 life. If you don't,
    it enters tapped" — Hallowed Fountain; 3 — The Black Gate; CR 119.4: a
    player pays life only with the life to pay): a ``MayCost`` replacement
    (:func:`taps_itself_entering` with ``declinable``) whose cost is a
    ``PayLife`` of a fixed amount, read from the tree. ``None`` for any other
    (a behold, a sacrifice)."""
    mode = getattr(unit.node, "mode", None)
    if tag_of(mode) != "MayCost" or not taps_itself_entering(unit, declinable=True):
        return None
    cost = getattr(mode, "cost", None)
    if tag_of(cost) != "PayLife":
        return None
    amount = getattr(cost, "amount", None)
    value = getattr(amount, "value", None)
    return value if tag_of(amount) == "Fixed" and isinstance(value, int) else None


def entry_condition(unit: AbilityUnit) -> object | None:
    """The condition a replacement states, its own or else its instruction's
    ("enters tapped unless you control two or more basic lands" — Vernal Fen),
    ``None`` for none."""
    condition = getattr(unit.node, "condition", None)
    if _present(condition):
        return condition
    inner = getattr(getattr(unit.node, "execute", None), "condition", None)
    return inner if _present(inner) else None


def self_tap_conditions(tree: ConceptTree) -> Iterator[object | None]:
    """The condition (:func:`entry_condition`) of each replacement of the card's
    own that has it enter tapped (:func:`taps_itself_entering`), ``None`` for
    one that states none."""
    for unit in tree.units:
        if taps_itself_entering(unit):
            yield entry_condition(unit)


def enters_tapped_itself(tree: ConceptTree) -> bool:
    """Whether the card itself enters the battlefield tapped whatever else
    holds: one of :func:`self_tap_conditions` states no condition."""
    return any(cond is None for cond in self_tap_conditions(tree))


def is_self_leaves_trigger(unit: AbilityUnit) -> bool:
    """Whether UNIT is a trigger that fires when the card ITSELF leaves the
    battlefield (CR 603.6c): a leave event watching ``SelfRef`` -- Chasm
    Skulker's Squids, Hangarback Walker's Thopters -- never another permanent's
    death (a "whenever another creature you control dies" trigger)."""
    if unit.origin != "trigger" or unit.trigger_event not in SELF_LEAVE_EVENTS:
        return False
    return tag_of(getattr(unit.node, "valid_card", None)) == "SelfRef"


def works_only_from_graveyard(unit: AbilityUnit) -> bool:
    """Whether an ability works only while its card is in a graveyard (its
    zones, :func:`unit_zones`, are the graveyard alone; CR 113.6b: "An
    ability that states which zones it functions in functions only from
    those zones"), and is no trigger on the card's own arrival there (its own
    death, cycling or discard, ``valid_card`` ``SelfRef``, read as those
    events are). Embalm and eternalize (CR 702.128a, 702.129a: "functions
    while the card with embalm is in a graveyard"), "{1}{W}, Exile this card
    from your graveyard: …" (Dauntless Cathar, CR 113.6m), "{3}{B}: Return
    this card from your graveyard to your hand" (Deathless Pilot)."""
    if unit_zones(unit) != {"Graveyard"}:
        return False
    return not (
        unit.origin == "trigger"
        and tag_of(getattr(unit.node, "valid_card", None)) == "SelfRef"
    )


#: What a blink's return puts back: the object the same ability exiled.
BLINK_RETURNS: frozenset[str] = frozenset({"TrackedSet", "ParentTarget"})

#: The references that name one object wherever they stand in an ability: the
#: card itself and the object the ability's trigger event happened to.
_ONE_OBJECT_REFERENCES: frozenset[str] = frozenset({"SelfRef", "TriggeringSource"})


def returns_what_it_took(
    took: str | None,
    returned: str | None,
    origin: str | None = None,
    to: str = "",
    under: str | None = None,
) -> bool:
    """Whether a return to the battlefield whose target is tagged
    ``returned`` puts back what a move of the same ability took off it, whose
    target is tagged ``took``: a back-reference to it (:data:`BLINK_RETURNS`:
    "Exile target creature you control, then return that card" — Cloudshift;
    "return it" — Obzedat, Ghost Council), or the same reference to the one
    object the move named, which phase writes both times (the card itself:
    "Exile this creature. Return it to the battlefield …" — Aetherling,
    Flickering Spirit; the trigger's own object: "you may exile it, then
    return it to the battlefield" — Gossip's Talent), from the zone the move
    put it in (``to``, where the caller names it) or from no zone the return
    states (``origin``):
    unearth's "Return this card from your graveyard to the battlefield. …
    Exile it at the beginning of the next end step" (Dregscape Zombie)
    returns the card from the graveyard before the exile, no blink. What
    returns is a new object (CR 400.7: "An object that moves from one zone to
    another becomes a new object with no memory of, or relation to, its
    previous existence").

    A return the effect states is under an opponent's control (``under``,
    the return's ``enters_under``, among :data:`OPPONENT_ACTOR_TAGS`; CR
    110.2a: "that object enters the battlefield under that player's control
    unless the effect states otherwise") gives the permanent to another
    player: it does not come back to its controller, so it puts back nothing
    of theirs ("Exile Sol'Kanar, then return it to the battlefield under an
    opponent's control." — Sol'Kanar the Tainted; Zuko, Conflicted: the
    coordinator's G124)."""
    if under in OPPONENT_ACTOR_TAGS:
        return False
    if returned in BLINK_RETURNS:
        return True
    return (
        returned in _ONE_OBJECT_REFERENCES
        and returned == took
        and (not to or origin in (None, to))
    )


def blink_return(
    effects: Iterable[ConceptNode], took: str | None, to: str = "Exile"
) -> TypedMirrorNode | None:
    """The instruction of an ability's chain (``effects``) that puts back on
    the battlefield what a move of the same ability took, whose target is
    tagged ``took``, from ``to`` (:func:`returns_what_it_took`): the first
    that returns it to its controller, else the first that returns it under
    an opponent's control (Sol'Kanar the Tainted, which
    :func:`returns_what_it_took` refuses), else ``None``. The one walk behind
    a leave link's ``back`` and the facts of its return
    (:func:`return_timing`, :func:`return_control`, ``enter_transformed``)."""
    under_an_opponent = None
    for cnode in effects:
        node = cnode.node
        if (
            tag_of(node) not in ("ChangeZone", "ChangeZoneAll")
            or getattr(node, "destination", None) != "Battlefield"
        ):
            continue
        returned = tag_of(getattr(node, "target", None))
        origin = getattr(node, "origin", None)
        under = getattr(node, "enters_under", None)
        if returns_what_it_took(took, returned, origin, to, under):
            return node
        if under_an_opponent is None and returns_what_it_took(
            took, returned, origin, to
        ):
            under_an_opponent = node
    return under_an_opponent


#: When a returned permanent comes back (:func:`return_timing`): in the same
#: resolution as it left (CR 608.2: "Cloudshift"), on an event a delayed
#: triggered ability waits for (CR 603.7a), or when the card that exiled it
#: leaves the battlefield (CR 610.3: an exile "until"). A return at a step is
#: ``<whose>:<step>`` (:data:`_STEP_TURNS`).
RETURNS_NOW = "now"
RETURNS_EVENT = "event"
RETURNS_LEAVES = "leaves"

#: Whose step a delayed return at "the beginning of the next [step]" waits
#: for, by phase's condition and its ``binding``: ``next`` the next such step
#: of any player's turn (``AtNextPhase``: "at the beginning of the next end
#: step" — Flickerwisp), ``yours`` the controller's next (``AtNextPhaseForPlayer``
#: with no binding: "at the beginning of your next upkeep" — Obzedat, Ghost
#: Council), ``owners`` the returned card's owner's next
#: (``ParentTargetOwner``: "at the beginning of that player's next end step"
#: — The Eternal Wanderer).
_STEP_TURNS: dict[tuple[str, str | None], str] = {
    ("AtNextPhase", None): "next",
    ("AtNextPhaseForPlayer", None): "yours",
    ("AtNextPhaseForPlayer", "ParentTargetOwner"): "owners",
}


def return_timing(root: object, took: object, returned: object) -> str:
    """When ``returned``, the instruction of ability ``root`` that puts back
    what instruction ``took`` exiled (:func:`blink_return`), does so: the
    delayed triggered ability each sits in (:func:`delayed_trigger_conditions`,
    CR 603.7a) told apart. :data:`RETURNS_NOW` where the return sits in the
    same one as the exile, or in none ("Exile target creature you control,
    then return that card to the battlefield under your control" —
    Cloudshift; "you may exile it. If you do, return it" inside Long River
    Lurker's "Whenever that creature deals combat damage this turn");
    ``<whose>:<step>`` at the beginning of a step (:data:`_STEP_TURNS`, the
    step as phase names it: ``next:End`` — Flickerwisp, ``yours:Upkeep`` —
    Obzedat, Ghost Council, ``owners:DeclareAttackers`` — Noctis, Heir
    Apparent, ``next:EndCombat``); :data:`RETURNS_EVENT` on any other event
    ("When this artifact leaves the battlefield or becomes untapped, return
    that exiled card" — Tawnos's Coffin)."""
    conditions = delayed_trigger_conditions(root)
    condition = conditions.get(id(returned))
    if condition is None or condition is conditions.get(id(took)):
        return RETURNS_NOW
    binding = getattr(condition, "binding", None)
    if not isinstance(binding, str):
        binding = tag_of(binding)
    turns = _STEP_TURNS.get((tag_of(condition) or "", binding))
    step = getattr(condition, "phase", None)
    if turns is None or not isinstance(step, str):
        return RETURNS_EVENT
    return f"{turns}:{step}"


#: Under whose control a returned permanent comes back (:func:`return_control`).
UNDER_OWNER = "owner"
UNDER_YOU = "you"
UNDER_EACH = "redistributed"
UNDER_OPPONENT = "opponent"

#: The ``enters_under`` tags of a return that names its controller.
_RETURN_CONTROLLERS: dict[str, str] = {
    "You": UNDER_YOU,
    # "each player … puts it onto the battlefield … under their control"
    "ScopedPlayer": UNDER_EACH,
    **dict.fromkeys(OPPONENT_ACTOR_TAGS, UNDER_OPPONENT),
}


def return_control(returned: object) -> str:
    """Under whose control the instruction ``returned`` puts a permanent back
    (its ``enters_under``): :data:`UNDER_YOU` ("return that card to the
    battlefield under your control" — Cloudshift), :data:`UNDER_EACH` where
    each player puts one of the exiled cards onto the battlefield under their
    own control (Thieves' Auction, Gerrymandering), :data:`UNDER_OPPONENT`
    ("under an opponent's control" — Sol'Kanar the Tainted, which
    :func:`returns_what_it_took` refuses), else :data:`UNDER_OWNER`: phase
    writes no ``enters_under`` for "under its owner's control" (Flickerwisp;
    CR 610.3c: "An object returned to the battlefield this way returns under
    its owner's control unless otherwise specified"), nor for a return that
    states none ("exile any number of other nonland permanents you own and
    control. Return those cards to the battlefield at the beginning of the
    next end step." — Yorion, Sky Nomad), which CR 110.2a puts under the
    control of the player told to put it there, the ability's controller:
    the owner for a permanent its controller owns. A tag the table does not
    name is kept as it is."""
    under = getattr(returned, "enters_under", None)
    if not isinstance(under, str):
        under = tag_of(under)
    if under is None:
        return UNDER_OWNER
    return _RETURN_CONTROLLERS.get(under, under)


#: The instructions that take a permanent off the battlefield for good when
#: they name the card itself (``SelfRef``).
_SELF_REMOVALS: frozenset[str] = frozenset(
    {
        "Sacrifice",
        "Destroy",
        "ChangeZone",
        "Exile",
        "Bounce",
        "PutAtLibraryPosition",
        "GiveControl",
        # a cost's "Return this to its owner's hand" (Shigeki, Jukai
        # Visionary): it goes off once, as the card's own sacrifice or exile
        # in a cost does (ADR-0070's amendment "costs, part three")
        "ReturnToHand",
    }
)


def removes_its_card(unit: AbilityUnit) -> bool | None:
    """Whether an ability removes its own card from the battlefield, and
    under a condition: its cost sacrifices or exiles it ("{5}, {T}, Exile
    Perilous Vault"), or one of its instructions sacrifices, destroys, exiles
    or returns it ("sacrifice Planar Collapse and destroy all creatures";
    "If you don't, sacrifice Magmasaur and it deals damage …"). ``False``:
    always; ``True``: under a condition the ability states, in one of its
    exclusive outcomes (:func:`effect_arms`: a vote's choice — Coercive
    Portal's carnage; an "if that player doesn't" — Pillar Tombs of Aku) or
    unless a player pays (``unless_pay`` — Icy Prison's "sacrifice this
    enchantment unless any player pays {3}"); ``None``: it doesn't, or puts
    the card straight back: a blink of itself, or an exile paid as its cost
    that the same ability returns to the battlefield ("{6}, Exile Tatsumasa:
    … Return Tatsumasa to the battlefield under its owner's control when
    that token dies")."""
    back = [
        (tag_of(getattr(c.node, "target", None)), getattr(c.node, "enters_under", None))
        for c in unit.effects
        if tag_of(c.node) in ("ChangeZone", "ChangeZoneAll")
        and getattr(c.node, "destination", None) == "Battlefield"
    ]
    for cnode in unit.costs:
        for leaf in iter_cost_leaves(cnode.node):
            if _removes_self(leaf) or (
                # "{R}, Sacrifice enchanted creature: …" (Bloodfire Infusion):
                # the Aura is put into its owner's graveyard with nothing to
                # enchant (CR 704.5m)
                tag_of(leaf) == "Sacrifice"
                and ATTACHED_OBJECT_PREDICATES
                & set(filter_predicates(getattr(leaf, "target", None)))
            ):
                return None if any(tag == "SelfRef" for tag, _ in back) else False
    if any(returns_what_it_took("SelfRef", tag, under=under) for tag, under in back):
        return None  # it comes back (a blink of itself)
    found: bool | None = None
    arms: dict[int, tuple[ExclusiveArm, ...]] | None = None
    for cnode in unit.effects:
        if _removes_self(cnode.node):
            if arms is None:
                arms = effect_arms(unit.node)
            conditional = (
                effect_conditional(unit.node, cnode.node)
                or bool(arms.get(id(cnode.node)))
                or _unless_paid(unit.node, cnode.node)
            )
            found = conditional if found is None else found and conditional
    return found


def leaves_as_it_enters(tree: ConceptTree) -> bool:
    """Whether the card, cast from its owner's hand (the cast the per-card
    numbers count), leaves the battlefield or its controller's hands as it
    enters: an enters trigger of its own that the cast sets off
    (:func:`set_off_by_its_cast`; CR 603.6a: not "When this creature enters
    from a graveyard" — Treacherous Pit-Dweller) removes it
    (:func:`_removes_self`) with no "may", no "unless" a player pays or
    discards for (CR 118.12a: a player's option), in no exclusive outcome,
    and under no condition that cast leaves open (:func:`effect_conditional`
    read for the counted cast). "When Phlage enters, sacrifice it unless it
    escaped": escape casts the card from the graveyard (CR 702.138a), never
    the cast counted (:func:`cast_zone_holds`; the owner's ruling of
    2026-12-06, "Never, like mayhem"), so the titan cast from the hand is
    sacrificed as it enters.

    What it is for: :func:`unit_repeats` reads it on the card's own "enters
    or attacks" trigger, which goes off again for its controller only while
    the card stays on the battlefield under their control. So a gain of
    control by another player as it enters counts ("When this creature
    enters, target opponent gains control of it" — Sleeper Agent: CR 603.3a,
    "A triggered ability is controlled by the player who controlled its
    source at the time it triggered").
    Known over-read (the backlog; no number moves, since only an "enters or
    attacks" trigger reads it and the card has none): Stangg's "Sacrifice
    Stangg when that token leaves the battlefield", which phase types as the
    enters trigger's own instruction, with no delayed trigger (it writes no
    such form anywhere on its card data). Memoized on ``tree``."""
    return memo_on(tree, "_xw_leaves_as_it_enters", _leaves_as_it_enters)


def _leaves_as_it_enters(tree: ConceptTree) -> bool:
    """:func:`leaves_as_it_enters`' walk."""
    zones = counted_cast_zones(tree)
    for unit in tree.iter_units("trigger"):
        if not set_off_by_its_cast(unit) or getattr(unit.node, "optional", None):
            continue
        arms: dict[int, tuple[ExclusiveArm, ...]] | None = None
        for cnode in unit.effects:
            node = cnode.node
            if (
                not _removes_self(node)
                or effect_wrapper_field(unit.node, node, "optional") is True
                or _unless_paid(unit.node, node)
            ):
                continue
            if arms is None:
                arms = effect_arms(unit.node)
            if arms.get(id(node)) or effect_conditional(
                unit.node,
                node,
                as_written=True,
                cast_from_hand=True,
                chosen_zones=zones,
            ):
                continue
            return True
    return False


def with_its_removal(unit: AbilityUnit) -> frozenset[int]:
    """The ``id`` of each instruction of an ability that happens only as the
    ability removes its own card (:func:`removes_its_card` ``True``): the
    instructions of the exclusive outcome its removal is in (Coercive Portal's
    "destroy all nonland permanents" beside its carnage sacrifice), every one
    where an "unless" holds the whole ability back, and those of the wrapper
    the "unless" is on otherwise. They go off once, as the removal does."""
    removals = [c.node for c in unit.effects if _removes_self(c.node)]
    if not removals:
        return frozenset()
    root = unit.node
    nodes = [c.node for c in unit.effects]
    if _held_by_unless(root):
        return frozenset(map(id, nodes))
    arms = effect_arms(root)
    taken = {(id(a.group), a.arm) for node in removals for a in arms.get(id(node), ())}
    owners = {
        id(_find_owner_wrapper(root, node))
        for node in removals
        if effect_wrapper_field(root, node, "unless_pay") is not None
    }
    return frozenset(
        id(node)
        for node in nodes
        if any((id(a.group), a.arm) in taken for a in arms.get(id(node), ()))
        or id(_find_owner_wrapper(root, node)) in owners
    )


def once_with_its_removal(unit: AbilityUnit) -> frozenset[int]:
    """The ``id`` of each instruction of an ability that goes off once,
    because it happens only as the ability removes its own card under a
    condition (:func:`removes_its_card` ``True``, :func:`with_its_removal`):
    "At the beginning of your upkeep, you may discard a card. If you don't,
    sacrifice this creature and draw a card." (Lim-Dûl's Paladin: the draw).
    The one read the removal links and the card-draw links make of it; an
    ability that always removes its card does not repeat at all
    (:func:`unit_repeats`)."""
    return with_its_removal(unit) if removes_its_card(unit) else frozenset()


def _ability_heads(root: object) -> tuple[object, ...]:
    """An ability's own wrapper and, for a trigger, its ``execute``: where a
    condition or an "unless" holds back every instruction of it."""
    head = getattr(root, "execute", None)
    return (root,) if head is None else (root, head)


def _held_by_unless(root: object) -> bool:
    """Whether an "unless" holds back every instruction of an ability (an
    ``unless_pay`` on it or its trigger's ``execute``)."""
    return any(_present(getattr(h, "unless_pay", None)) for h in _ability_heads(root))


def _unless_paid(root: object, node: object) -> bool:
    """Whether ``node`` happens only unless a player pays (an ``unless_pay``
    on its own wrapper or on the ability: Icy Prison's "sacrifice this
    enchantment unless any player pays {3}"), or unless its player discards
    what it names (``unless_filter``)."""
    return (
        effect_wrapper_field(root, node, "unless_pay") is not None
        or _present(getattr(node, "unless_filter", None))
        or _held_by_unless(root)
    )


def _removes_self(node: object) -> bool:
    """Whether an instruction or cost takes the card itself away from where its
    ability works (a cost's "Exile this artifact" names it as its
    ``filter``)."""
    tag = tag_of(node)
    if tag not in _SELF_REMOVALS:
        return False
    target = getattr(node, "target", None) or getattr(node, "filter", None)
    # "Shuffle Floodpits Drowner and target creature … into their owners'
    # libraries": the card among the objects it moves
    if not any(tag_of(arm) == "SelfRef" for arm in or_arms(target)):
        return False
    if tag == "GiveControl":
        # "That permanent's controller gains control of Starke of Rath": the
        # card is no longer yours to use
        return True
    if tag == "ChangeZone":
        # off the battlefield, or exiled from where the ability works ("you
        # may exile Kozilek's Return from your graveyard. If you do, it deals
        # 5 damage to each creature"); a return of the card to your hand is
        # no end of it (Metalwork Colossus comes back again)
        destination = getattr(node, "destination", None)
        origin = getattr(node, "origin", None)
        return destination == "Exile" or (
            origin in (None, "Battlefield") and destination not in (None, "Battlefield")
        )
    return True


def triggers_only_once(unit: AbilityUnit) -> bool:
    """Whether a triggered ability's own text limits it to one trigger a game
    ("This ability triggers only once"): phase types it as the trigger's
    ``constraint`` ``OncePerGame``. :func:`unit_repeats` does not read it (its
    callers' printed gains keep their reading); a caller that sizes a once-only
    trigger reads this beside it."""
    return unit.origin == "trigger" and (
        tag_of(getattr(unit.node, "constraint", None)) == "OncePerGame"
    )


def unit_repeats(
    unit: AbilityUnit, tree: ConceptTree, *, attacks_again: bool = False
) -> bool:
    """Whether the ability can go off again while its source stays on the
    battlefield -- what tells a repeatable token maker (Bitterblossom's upkeep
    Faerie, Loyal Apprentice's combat Thopter, Kher Keep's Kobold) from a
    one-shot (Raise the Alarm, Marionette Apprentice's fabricate, Chasm
    Skulker's death Squids, Idol of Oblivion's sacrifice).

    A triggered ability repeats unless it is the source's own enters
    (:func:`is_self_enters_trigger`) or leaves (:func:`is_self_leaves_trigger`)
    trigger, its own "exploits a creature" trigger (CR 702.110b: it fires as the
    exploit ability that triggered on its entering resolves), or a Saga's
    chapter (CR 715.2b: it triggers as the lore counters
    reach its number, so each chapter fires once). The source's own "enters or
    attacks" trigger (``entersorattacks``) reads as its enters unless
    ``attacks_again``: then it repeats, firing on each attack, except on a
    card that leaves as it enters (:func:`leaves_as_it_enters`: the titan
    cast from the hand, sacrificed as it enters, never attacks). An activated
    ability repeats. Neither does where the ability spends its own card
    whenever it is used (:func:`removes_its_card` ``False``): its cost
    sacrifices or exiles it (CR 602.2b: the cost is paid as a spell's is; CR
    601.2f: a cost may include sacrificing permanents; "{1}{W}, Exile this
    card from your graveyard: …" — Dauntless Cathar, CR 113.6m), or an
    instruction removes it with no condition ("sacrifice this enchantment. If
    you do, create four 1/1 …" — Promise of Bunrei; "you may sacrifice ~. If
    you do, …" — The Fantasticar: a choice of the controller's is no
    condition), unless the removal is that choice and the ability does
    something without it (:func:`_used_again_when_declined`). An instant's
    or sorcery's own effect never does (CR 608.2n: the spell goes to its
    owner's graveyard as the last part of its resolution); a permanent
    spell's abilities are read as the units above. A static ability's granted
    body repeats with the grant; a replacement or keyword payload is not read.
    An ability that works only from the graveyard
    (:func:`works_only_from_graveyard`) never goes off while its card is on
    the battlefield: it does not repeat.
    """
    if getattr(unit.node, "consumes_source", None) is True:
        # "{2}{B}, Discard this card: …" (Ultimo, Civilization's End): the
        # card is gone with the first use
        return False
    if works_only_from_graveyard(unit):
        return False
    if (
        unit.origin in ("trigger", "ability")
        and removes_its_card(unit) is False
        and not _used_again_when_declined(unit)
    ):
        return False
    if unit.origin == "trigger":
        modal = getattr(getattr(unit.node, "execute", None), "modal", None)
        if any(
            tag_of(c) == "NoRepeatThisGame" for c in list_field(modal, "constraints")
        ):
            # "choose one that hasn't been chosen" (Henrika Domnathi): each
            # mode once a game
            return False
        attacks = (
            attacks_again
            and unit.trigger_event == "entersorattacks"
            and not leaves_as_it_enters(tree)
        )
        if (is_self_enters_trigger(unit) and not attacks) or is_self_leaves_trigger(
            unit
        ):
            return False
        own = tag_of(getattr(unit.node, "valid_card", None)) in (None, "SelfRef")
        if own and unit.trigger_event == "becomemonstrous":
            # "When this creature becomes monstrous" (Hythonia the Cruel)
            # fires once: it stays monstrous until it leaves (CR 701.37b)
            return False
        if own and unit.trigger_event == "transformed" and not _turns_itself_over(tree):
            # a face's own "when this transforms into …" (Thing in the Ice's
            # Awoken Horror, Avacyn, the Purifier) fires as the card turns
            # over to it (CR 701.27a): once, where that face has no way to
            # turn over again (a werewolf's does — Huntmaster of the Fells)
            return False
        if unit.trigger_event == "exploited" and (
            tag_of(getattr(unit.node, "valid_source", None)) == "SelfRef"
        ):
            # "When this creature exploits a creature" (Rot-Tide Gargantua)
            # fires only as its own exploit ability resolves (CR 702.110b),
            # and that triggers as the card enters (CR 702.110a): once.
            return False
        return not (
            unit.trigger_event == "counter_added"
            and "Saga" in tree.card_subtypes
            and tag_of(getattr(unit.node, "valid_card", None)) == "SelfRef"
        )
    if unit.origin == "ability":
        if unit.kind != "Activated":
            return False
        # "Activate only once" — exhaust (CR 702.177a: Winter, Cursed Rider)
        return not any(
            tag_of(r) == "OnlyOnce"
            for r in list_field(unit.node, "activation_restrictions")
        )
    return unit.origin == "static"


def _used_again_when_declined(unit: AbilityUnit) -> bool:
    """Whether an ability that removes its own card (:func:`removes_its_card`)
    can be used again: the removal is in its effect and is the controller's
    choice ("you may"), and something of the ability happens whether or not
    they take it ("At the beginning of your upkeep, look at the top two cards
    of your library. You may sacrifice Preferred Selection and pay {2}{G}. If
    you do, …": the look). A cost that removes it, a removal no choice
    gates, or a choice nothing else happens without (The Fantasticar's "you
    may sacrifice ~. If you do, create four …") ends it."""
    if any(
        _removes_self(leaf) for c in unit.costs for leaf in iter_cost_leaves(c.node)
    ):
        return False
    removals = [c.node for c in unit.effects if _removes_self(c.node)]
    if not removals or not all(
        effect_wrapper_field(unit.node, node, "optional") is True for node in removals
    ):
        return False
    return any(
        not effect_conditional(unit.node, c.node)
        for c in unit.effects
        if c.node not in removals
    )


def _turns_itself_over(tree: ConceptTree) -> bool:
    """Whether a face can transform again: daybound or nightbound, or an
    ability of its own that transforms the card (``Transform`` of
    ``SelfRef``)."""
    if {"Daybound", "Nightbound"} & set(tree.card_keywords):
        return True
    return any(
        tag_of(n) == "Transform"
        and tag_of(getattr(n, "target", None)) in (None, "SelfRef")
        for u in tree.units
        for n in iter_typed_nodes(u.node)
    )


class LandSearch(NamedTuple):
    """One of YOUR land searches (CR 701.23a), one per ability unit."""

    colors: LandColors  # what it can find (see land_search_colors)
    count: int  # lands it puts onto your battlefield (see _battlefield_count)
    to_battlefield: bool  # some found land can enter the battlefield
    enters_tapped: bool  # a land it puts onto the battlefield enters tapped
    on_self_etb: bool  # it rides the card's own enters trigger
    cycling: bool  # a landcycling search: from your hand, into your hand
    #: The count is X or counted off the board ("up to that many" — Scapeshift;
    #: "up to X, where X is the number of lands you control" — Boundless
    #: Realms): ``count`` then holds :func:`search_count`'s reading of 1, which
    #: the land-count callers (the goldfish fetch, the ramp job read) keep.
    counted: bool = False
    #: Every land it can find must be basic (CR 205.4c: a land with the
    #: supertype "basic"): Bant Panorama's "basic Forest, Plains, or Island
    #: card", Evolving Wilds' "basic land card" — never Polluted Delta's
    #: "Island or Swamp card", which finds a nonbasic land with either type.
    basic: bool = False


def _finds_only_basic(filt: object) -> bool:
    """Whether every land a ``SearchLibrary`` filter can find has the basic
    supertype: a ``Typed`` arm with ``HasSupertype Basic``; an ``Or`` when every
    arm that can find a land does; an ``And`` when one arm does."""
    t = tag_of(filt)
    if t in ("Or", "And"):
        arms = [
            x
            for x in (getattr(filt, "filters", None) or ())
            if land_search_colors(x) is not None
        ]
        if not arms:
            return False
        test = all if t == "Or" else any
        return test(_finds_only_basic(x) for x in arms)
    return _has_basic_supertype(filt)


def self_searches(unit: AbilityUnit) -> list[TypedMirrorNode]:
    """The unit's ``SearchLibrary`` effects that search YOUR library, judged one
    search at a time along the effect chain. A search's own ``target_player``
    decides (:func:`_searcher_is_self`); a recipient-less search is read off the
    ``Shuffle`` that closes its leg (Demolition Field's "You may search your
    library ..., then shuffle" closes on ``Controller``, after the opponent's
    ``ParentTargetController`` leg); with neither it continues the leg before it
    (Sadistic Sacrament's kicked "instead search that player's library" -- the
    whole-unit continuation :func:`unit_is_self_tutor` describes). The first leg
    with no recipient defaults to you."""
    out: list[TypedMirrorNode] = []
    verdict = True
    current: TypedMirrorNode | None = None
    pending: bool | None = None

    def close() -> None:
        nonlocal verdict
        if current is None:
            return
        verdict = verdict if pending is None else pending
        if verdict:
            out.append(current)

    for c in unit.effects:
        t = tag_of(c.node)
        if t == "SearchLibrary":
            close()
            current = c.node
            tp = getattr(c.node, "target_player", MISSING)
            pending = True if _players_you_chose(unit, tp) else _searcher_is_self(tp)
        elif t == "Shuffle" and current is not None and pending is None:
            tgt = tag_of(getattr(c.node, "target", None))
            if tgt in _TUTOR_DIRECTED_PLAYER_TAGS:
                pending = False
            elif tgt in ("Controller", "You"):
                pending = True
    close()
    return out


def _rolled_battlefield_count(roll: TypedMirrorNode, found: int) -> int:
    """The EXPECTED number of found lands a die roll's result rows put onto the
    battlefield, rounded (Druid of the Emerald Grove's d20: 1-9 none, 10-19 one,
    20 both -- 0.45x0 + 0.50x1 + 0.05x2 = 0.6, so 1). A row's single-card
    ``ChangeZone`` moves one land, a ``ChangeZoneAll`` every land found. Rows
    phase left unreadable count 1."""
    sides = getattr(roll, "sides", None)
    rows = getattr(roll, "results", None)
    if not isinstance(sides, int) or sides <= 0 or not isinstance(rows, list):
        return 1
    expected = 0.0
    for row in rows:
        lo, hi = getattr(row, "min", MISSING), getattr(row, "max", MISSING)
        lo = lo if isinstance(lo, int) else 1
        if not isinstance(hi, int):
            return 1
        faces = max(0, min(hi, sides) - max(lo, 1) + 1)
        landed = 0
        for n in iter_typed_nodes(getattr(row, "effect", None)):
            if getattr(n, "destination", None) != "Battlefield":
                continue
            if tag_of(n) == "ChangeZoneAll":
                landed += found
            elif tag_of(n) == "ChangeZone":
                landed += 1
        expected += faces / sides * min(landed, found)
    return round(expected)


#: Phase v0.94.0 loses Verdant Mastery's piles: "Put one of them onto the
#: battlefield tapped under an opponent's control if the {3}{G} cost was paid.
#: Put two of them onto the battlefield tapped under your control and the rest
#: into your hand" parses as uncounted battlefield moves plus a ``ChangeZoneAll``
#: of the revealed cards onto YOUR battlefield (the hand pile). The size of your
#: pile survives only in the ability's own text. Gated on that shape;
#: guarded by ``test_verdant_mastery_piles_are_still_lost_canary``.
_YOUR_PILE_RE = re.compile(
    r"\bput (one|two|three|four|five) of them onto the battlefield tapped "
    r"under your control",
    re.IGNORECASE,
)
_PILE_WORDS = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5}


def lost_pile_count(unit: AbilityUnit) -> int | None:
    """Your battlefield pile's size where phase lost it (see ``_YOUR_PILE_RE``):
    a ``ChangeZoneAll`` of the revealed cards (``TrackedSet``) onto the
    battlefield under you, beside a library ``ChangeZone`` onto the battlefield
    under you, read from the ability's own description. None otherwise."""
    nodes = list(iter_typed_nodes(unit.node))
    rest_onto_yours = any(
        tag_of(n) == "ChangeZoneAll"
        and tag_of(getattr(n, "target", None)) == "TrackedSet"
        and getattr(n, "destination", None) == "Battlefield"
        and enters_under_you(n)
        for n in nodes
    )
    library_onto_yours = any(
        tag_of(n) == "ChangeZone"
        and getattr(n, "origin", None) == "Library"
        and getattr(n, "destination", None) == "Battlefield"
        and enters_under_you(n)
        for n in nodes
    )
    if not (rest_onto_yours and library_onto_yours):
        return None
    m = _YOUR_PILE_RE.search(str(getattr(unit.node, "description", "") or ""))
    return _PILE_WORDS[m.group(1).lower()] if m else None


def _battlefield_count(unit: AbilityUnit, search: TypedMirrorNode) -> int:
    """How many found lands ``search`` puts onto YOUR battlefield: a die roll's
    expected rows (:func:`_rolled_battlefield_count`), a pile phase lost
    (:func:`lost_pile_count`), else :func:`search_count`."""
    found = search_count(search)
    roll = next(
        (n for n in iter_typed_nodes(unit.node) if tag_of(n) == "RollDie"), None
    )
    if roll is not None:
        return _rolled_battlefield_count(roll, found)
    pile = lost_pile_count(unit)
    return pile if pile is not None else found


def land_searches(tree: ConceptTree) -> tuple[LandSearch, ...]:
    """Every unit of TREE that searches YOUR library for a land.

    Each search is judged on its own (:func:`self_searches`): an opponent's
    compensation search (Path to Exile, Assassin's Trophy, Ghost Quarter, Settle
    the Wreckage) is not yours, while Demolition Field's own search after the
    opponent's is. A symmetric or another-player-scoped ability is vetoed whole
    (:func:`_unit_search_vetoed`). A landcycling search is yours but flagged
    ``cycling`` (CR 702.29a/e: from your hand, into your hand). The count is the
    unit's FIRST self search, the base clause: Primal Growth's "if this spell was
    kicked, instead search for up to two" rides a later, condition-gated search."""
    return tuple(
        search for unit in tree.units if (search := unit_land_search(unit)) is not None
    )


def unit_land_search(unit: AbilityUnit) -> LandSearch | None:
    """One unit's search of YOUR library for a land (:func:`land_searches`),
    or ``None``: so a reader that needs how the search is delivered (a spell,
    an enters trigger, an activation) has the unit beside it."""
    if not any(tag_of(c.node) == "SearchLibrary" for c in unit.effects):
        return None
    if _unit_search_vetoed(unit):
        return None
    found = [
        (node, colors)
        for node in self_searches(unit)
        if (colors := land_search_colors(getattr(node, "filter", None))) is not None
    ]
    if not found:
        return None
    landings = list(iter_search_landings(unit))
    return LandSearch(
        colors=_merge_land_colors(colors for _n, colors in found),
        count=_battlefield_count(unit, found[0][0]),
        to_battlefield=any(d == "Battlefield" for d, _t in landings),
        enters_tapped=any(d == "Battlefield" and t for d, t in landings),
        on_self_etb=is_self_enters_trigger(unit),
        cycling=_is_cycling_search(unit),
        counted=search_count_is_counted(found[0][0]),
        basic=all(
            _finds_only_basic(getattr(node, "filter", None)) for node, _c in found
        ),
    )


def produced_colors(node: TypedMirrorNode) -> frozenset[str] | Literal["any"]:
    """The mana a ``Mana`` effect's ``produced`` spec can add, as colour letters
    (``"C"`` for colorless -- CR 106.1b's six types), or ``"any"``.

    ``Fixed`` / ``Mixed`` name their colours; ``AnyOneColor`` / ``AnyCombination``
    their ``color_options`` (Arcane Sanctum's {W}, {U}, or {B}; all five reads
    ``"any"``); a filter land's ``ChoiceAmongCombinations`` (Cascade Bluffs'
    {U}{U}, {U}{R}, or {R}{R}) the union of its options. A chosen colour and
    every deck- or board-dependent kind (Command Tower's commander identity,
    Exotic Orchard, Mox Amber, Chrome Mox, Reflecting Pool) read ``"any"``.
    ``TriggerEventManaType`` (Mana Flare's "one mana of any type that land
    produced") only repeats the triggering mana, so it names no colour."""
    p = getattr(node, "produced", MISSING)
    if not _present(p):
        return frozenset()
    t = tag_of(p)

    def letters(names: object) -> frozenset[str]:
        out = {
            _MANA_COLOR_LETTER[n]
            for n in (names if isinstance(names, list) else ())
            if isinstance(n, str) and n in _MANA_COLOR_LETTER
        }
        return frozenset(out)

    if t == "Fixed":
        return letters(getattr(p, "colors", None))
    if t == "Mixed":
        cl = getattr(p, "colorless_count", 0)
        return letters(getattr(p, "colors", None)) | (
            frozenset("C") if isinstance(cl, int) and cl > 0 else frozenset()
        )
    if t == "Colorless":
        return frozenset("C")
    if t in ("AnyOneColor", "AnyCombination"):
        got = letters(getattr(p, "color_options", None))
        return "any" if got >= _FIVE_COLORS else got
    if t == "ChoiceAmongCombinations":
        opts = getattr(p, "options", None) or []
        got = frozenset().union(*(letters(o) for o in opts if isinstance(o, list)))
        return "any" if got >= _FIVE_COLORS else got
    if t == "TriggerEventManaType":
        return frozenset()
    return "any"


def mana_colors(tree: ConceptTree) -> frozenset[str] | Literal["any"]:
    """Every colour of mana the card's own ``Mana`` effects add (see
    :func:`produced_colors`). Reads each unit's resolved effects only, so an
    activation cost's ``Mana`` payment (Cascade Bluffs' {U/R}) and a created
    token's own ability are never the card's: a Treasure maker (Smothering Tithe,
    Dockside Extortionist) is not a mana source of its own -- CR 111.10a: the
    Treasure token is the object with the "Add one mana of any color" ability.
    See :func:`_own_mana_effects`."""
    out: set[str] = set()
    for node in _own_mana_effects(tree):
        got = produced_colors(node)
        if got == "any":
            return "any"
        out |= got
    if not out and any(CIRCLED_COLORS_RESIDUE in r for r in tree.residues()):
        return "any"
    return frozenset(out)


#: Phase v0.94.0 parks Cryptic Spires' mana ability ("Add one mana of either of the
#: circled colors") as an ``Unimplemented`` residue, so its trees carry no ``Mana``
#: node. Its rulings: "You circle two colors as you put Cryptic Spires into your deck
#: before any games begin" — a deck-dependent producer, read ``"any"`` like Command
#: Tower. Guarded by ``test_cryptic_spires_mana_is_still_a_residue_canary``.
CIRCLED_COLORS_RESIDUE = "Add one mana of either of the circled colors"


def unit_own_mana(
    unit: AbilityUnit,
) -> Iterator[tuple[TypedMirrorNode, TypedMirrorNode]]:
    """``(Mana effect, the ability node carrying it)`` for one unit: the unit's own
    effect chain (carried by ``unit.node``), plus a mana ability the card grants
    ITSELF (a static def ``affected: SelfRef`` -- Urza's Saga's chapter I "This
    Saga gains '{T}: Add {C}.'", carried by the granted body). A grant to other
    permanents (The World Tree's lands, Sachi's Shamans) is theirs, not the
    card's."""
    for c in unit.effects:
        if tag_of(c.node) == "Mana":
            yield c.node, unit.node
    for sdef in unit.static_defs():
        if tag_of(getattr(sdef, "affected", None)) != "SelfRef":
            continue
        for kind, body in iter_nested_granted_bodies(sdef):
            eff = getattr(body, "effect", None)
            if (
                kind == "ability"
                and isinstance(eff, TypedMirrorNode)
                and tag_of(eff) == "Mana"
            ):
                yield eff, body


def _own_mana_effects(tree: ConceptTree) -> Iterator[TypedMirrorNode]:
    """The ``Mana`` effects the card's own abilities resolve (:func:`unit_own_mana`
    over every unit)."""
    for unit in tree.units:
        for eff, _ability in unit_own_mana(unit):
            yield eff


#: Phase v0.104.0 stops modelling a prevention whose TARGET is the damage source
#: (or both source and recipient) and parks the effect as a residue named for the
#: shape — Resistance Fighter's "Prevent all combat damage target creature would
#: deal" (``prevent_damage_recipient_target_role``), Safeguard's "… dealt by
#: target creature" (``prevent_damage_dealt_by_target``), Dovin, Hand of
#: Control's "… dealt to and dealt by target permanent an opponent controls"
#: (``bidirectional_prevent_declared_target``), and one whose damage source is
#: scoped to a relation (``prevention_source_scope``: Wall of Shadows'
#: "… dealt to ~ by creatures it's blocking", Chromatic Armor's "… by sources of
#: the last chosen color"). Each is still a prevention effect
#: (CR 615.1a: effects that use the word "prevent"), so the ``damage_prevention``
#: lane and ``protection.protective_saves`` read the residue's name. Guarded by
#: ``test_parked_prevention_residues_canary``. Phase v0.131.0 adds a prevention
#: followed by a listed rider (``prevention_listed_rider``: Bloatfly Swarm's and
#: Sekki, Seasons' Guide's "If damage would be dealt to ~, prevent that damage,
#: remove that many +1/+1 counters from it, …"), a shield of the card alone.
PARKED_PREVENTION_RESIDUES: frozenset[str] = frozenset(
    {
        "prevent_damage_recipient_target_role",
        "prevent_damage_dealt_by_target",
        "bidirectional_prevent_declared_target",
        "prevention_source_scope",
        "prevention_listed_rider",
    }
)


def parked_prevention(node: object) -> str | None:
    """The :data:`PARKED_PREVENTION_RESIDUES` name ``node`` is parked under, or
    ``None``."""
    if tag_of(node) != "Unimplemented":
        return None
    name = getattr(node, "name", None)
    return name if name in PARKED_PREVENTION_RESIDUES else None


def _unit_activation_gated(unit: AbilityUnit) -> bool:
    """Whether an ability may be activated only while a condition holds ("Activate
    only if you control three or more artifacts", "… during an opponent's turn"):
    a ``RequiresCondition`` activation restriction (CR 602.5 — a player can't begin
    to activate a prohibited ability). Phase files a max speed ability the same
    way; by the rules it is a static that grants the ability only while your speed
    is 4 (CR 702.178a), which comes to the same thing here. Timing-only and per-turn
    limits ("as a sorcery", "once each turn") aren't conditions."""
    return next(activation_restriction_conditions(unit.node), MISSING) is not MISSING


def mana_ability_gates(tree: ConceptTree) -> tuple[bool, ...]:
    """One entry per ability of the card's that adds mana or makes a Treasure: whether
    it is gated on a condition (:func:`_unit_activation_gated` — Mox Opal's
    metalcraft, Mox Jasper's Dragon, Tablet of Compleation's oil counters). A card
    whose every entry is gated (Mox Opal) ramps only when the condition holds; one
    with an ungated sibling (Fanatic of Rhonas' {T}: Add {G}) always ramps. A mana
    ability the card grants itself is one entry (:func:`unit_own_mana`). A fact
    about the card, no policy: the tuner's ramp SOURCING reads it
    (``roles.is_reliable_ramp``); COUNTING a deck's ramp (``roles.is_ramp``)
    deliberately doesn't."""
    out: list[bool] = []
    for unit in tree.units:
        abilities = {id(ab): ab for _eff, ab in unit_own_mana(unit)}
        if any(
            c.concept == "make_token" and "Treasure" in c.subject for c in unit.effects
        ):
            abilities.setdefault(id(unit.node), unit.node)
        out.extend(
            _unit_activation_gated(unit)
            if ab is unit.node
            else next(activation_restriction_conditions(ab), MISSING) is not MISSING
            for ab in abilities.values()
        )
    return tuple(out)


# ── Mass land denial (Commander Brackets) ──────────────────────────────────────
# Wizards' Commander Brackets define mass land denial as "cards that regularly
# destroy, exile, and bounce other lands, keep lands tapped, or change what mana
# is produced by four or more lands per player without replacing them" (examples:
# Armageddon, Ruination, Sunder, Winter Orb, Blood Moon). The CR has no bracket
# rule; this read is the definition's shapes over phase's trees, and its calls
# (four lands, "regularly", "without replacing them") are the lane's own reading
# of that definition.

#: How a card denies lands in bulk — the ``mass_land_denial`` signal's subject.
LandDenialKind = Literal[
    "destroy", "exile", "bounce", "sacrifice", "untap_lock", "mana_change"
]
LAND_DENIAL_KINDS: tuple[LandDenialKind, ...] = get_args(LandDenialKind)

#: The basic land types (CR 205.3i, 305.6).
_BASIC_LAND_TYPES: frozenset[str] = frozenset(BASIC_LAND_TYPE_COLORS)
# The filter properties a "lands as a class" filter may carry: a basic or
# nonbasic restriction (Ruination's nonbasic lands) and the battlefield zone.
# Anything narrower (Wake of Destruction's "same name", Tsabo's Web's lands
# with an activated ability, Freyalise's Radiance's snow permanents) is not
# every land a player controls.
_MASS_LAND_SUPERTYPE_PROPS = frozenset({"NotSupertype", "HasSupertype"})
_MASS_LAND_REMOVAL_KIND: dict[str, LandDenialKind] = {
    "DestroyAll": "destroy",
    "BounceAll": "bounce",
    "ChangeZoneAll": "exile",
}
# The players a land sacrifice can reach and still be "other lands": every
# player, each opponent, a chosen player (Epicenter's "target player").
_DENIAL_REACH = frozenset({"each", "opponents", "per_opponent", "target", "scoped"})
# The durations that end by the next turn (CR 514.2's "until end of turn", a next
# step or turn): a lock that short is not "regularly" keeping lands tapped
# (Nightcreep's one turn of Swamps). Any other duration lasts — and a resolving
# effect that states none "lasts until the end of the game" (CR 611.2a).
_SHORT_DURATIONS = frozenset(
    {
        "UntilEndOfTurn",
        "UntilNextStepOf",
        "UntilNextTurnOf",
        "UntilControllersNextTurn",
        "UntilEndOfNextTurnOf",
    }
)

#: Phase drops the narrowing clause from two "permanents" sweeps and parses each as
#: every permanent: Eye of Singularity ("each permanent with the same name as
#: another permanent, except for basic lands") and Herald of Vengeance ("each
#: permanent you don't control that has the same name as …"). (End Hostilities'
#: "all permanents attached to creatures" was the third until v0.104.0, which
#: parks it as an ``attached_to_qualifier`` residue.) Every other all-permanents
#: sweep in the legal corpus is a true one (Apocalypse, Upheaval, Worldfire,
#: Worldpurge, Dimensional Breach, Soulscour, Bearer of the Heavens). An
#: every-permanent sweep on a card whose text names one of these narrowings is
#: vetoed. Guarded by
#: ``test_narrowed_permanent_sweeps_canary``.
NARROWED_PERMANENT_SWEEPS = ("same name as",)


def _land_class_arm(
    filt: object,
    *,
    battlefield_default: bool,
    own_ok: bool,
    permanents: bool,
    another_ok: bool = False,
) -> bool:
    """Whether one ``Typed`` filter arm names lands as a class: a ``Land`` core
    type, a basic land type (Choke's Islands), or, with ``permanents``, every
    permanent (Apocalypse, Upheaval) unless it excludes lands (a "nonland
    permanent" sweep). ``battlefield_default``: whether an arm without an
    ``InZone`` reads the battlefield (the effect's own origin is the battlefield
    or unset). ``another_ok``: an ``Another`` property leaves out only the
    object with the ability ("destroy all permanents other than this
    Equipment" — Worldslayer), not a group chosen before it."""
    if tag_of(filt) != "Typed":
        return False
    if not own_ok and getattr(filt, "controller", None) == "You":
        return False
    zone: object = None
    for prop in getattr(filt, "properties", None) or ():
        ptag = tag_of(prop)
        if ptag == "InZone":
            zone = getattr(prop, "zone", None)
        elif ptag == "Another" and another_ok:
            continue
        elif not (
            ptag in _MASS_LAND_SUPERTYPE_PROPS
            and getattr(prop, "value", None) == "Basic"
        ):
            return False
    if zone is None and not battlefield_default:
        return False
    if zone is not None and zone != "Battlefield":
        return False
    cores = set(filter_core_types(filt))
    if "Land" in cores or set(filter_subtypes(filt)) & _BASIC_LAND_TYPES:
        return True
    return permanents and "Permanent" in cores and "Land" not in filter_non_types(filt)


def _names_land_class(
    filt: object,
    *,
    battlefield_default: bool = True,
    own_ok: bool = False,
    permanents: bool = True,
    another_ok: bool = False,
) -> bool:
    """Whether ``filt`` (or any arm of an ``Or``) names lands as a class on the
    battlefield, not limited to your own (``own_ok`` lifts that last check for a
    sacrifice whose player scope already says who sacrifices). ``permanents``
    admits "all permanents", which take the lands with them (Apocalypse, Static
    Orb); a sacrifice turns it off, since each player picks which permanents
    (Smokestack). See :func:`_land_class_arm`."""
    return any(
        _land_class_arm(
            f,
            battlefield_default=battlefield_default,
            own_ok=own_ok,
            permanents=permanents,
            another_ok=another_ok,
        )
        for f in or_arms(filt)
    )


def _sacrifices_four_or_more(count: object) -> bool:
    """Whether a sacrifice's ``count`` reaches the definition's "four or more
    lands per player": a fixed four or more (Wildfire's four, not Ember
    Swallower's three), or a count that grows with the board — X (Death Cloud,
    Tectonic Break), every land (Epicenter's threshold, Keldon Firebombers), the
    rest after a choice (Restore Balance). A fraction is not: Pox's "a third of
    the lands they control, rounded up" reaches four only at ten lands."""
    if isinstance(count, int):
        return count >= 4
    if tag_of(count) == "Fixed":
        value = getattr(count, "value", 0)
        return isinstance(value, int) and value >= 4
    return tag_of(count) not in (None, "DivideRounded")


#: The most permanents a "choose N permanents, then sacrifice the rest" may
#: leave each player for it to sacrifice "every land but a few" (Razia's
#: Purification's three: a player keeping three permanents loses every land
#: past them, four or more once they hold seven). Stated, the lane's own reading
#: of "four or more lands per player": Limited Resources's and Natural
#: Balance's five lands, Planetary Annihilation's six, leave a mid-game mana
#: base standing.
_KEEPS_A_FEW = 3


def _keeps_a_few(node: object) -> bool:
    """Whether a ``ChooseAndSacrificeRest`` keeps each player a fixed number of
    permanents, at most :data:`_KEEPS_A_FEW`, and sacrifices the rest."""
    count = getattr(getattr(node, "keeper_constraint", None), "count", None)
    value = getattr(count, "value", None) if tag_of(count) == "Fixed" else None
    return isinstance(value, int) and value <= _KEEPS_A_FEW


#: What removing the land that set a trigger off is, by the effect's tag.
_TRIGGERING_LAND_REMOVAL: dict[str, LandDenialKind] = {
    "Destroy": "destroy",
    "Bounce": "bounce",
}


def _watched_land_denial(unit: AbilityUnit) -> LandDenialKind | None:
    """The denial a permanent's trigger deals the land that set it off, where
    the trigger watches lands as a class, not only yours: "Whenever a land is
    tapped for mana, return it to its owner's hand" (Storm Cauldron);
    "Whenever an opponent taps a land for mana, that land doesn't untap during
    its controller's next untap step" (Vorinclex, Voice of Hunger). Each lock
    lasts one untap step, and the trigger sets it again every time a land is
    tapped: that is "regularly" keeping lands tapped. A filter narrower than
    lands as a class stays out (Mine Layer's lands with a mine counter, Winter's
    Night's snow lands)."""
    if unit.origin != "trigger" or not _names_land_class(
        getattr(unit.node, "valid_card", None), permanents=False
    ):
        return None
    for c in unit.effects:
        n = c.node
        if tag_of(getattr(n, "target", None)) != "TriggeringSource":
            continue
        tag = tag_of(n)
        if tag in _TRIGGERING_LAND_REMOVAL:
            return _TRIGGERING_LAND_REMOVAL[tag]
        destination = getattr(n, "destination", None)
        if tag == "ChangeZone" and destination in ("Exile", "Hand"):
            return "exile" if destination == "Exile" else "bounce"
        if tag == "GenericEffect" and any(
            static_mode_tag(sdef) == "CantUntap"
            for sdef in getattr(n, "static_abilities", None) or ()
        ):
            return "untap_lock"
    return None


def _gives_lands_back(unit: AbilityUnit) -> bool:
    """Whether the same ability lets the players who lost lands search for lands
    to put back (From the Ashes, Wave of Vitriol: "its controller may search
    their library for a basic land card") — the definition's "without replacing
    them". Fall of the Thran's returns sit on later chapters, two lands each,
    and do not count."""
    for n in unit.iter_typed():
        if tag_of(n) != "SearchLibrary":
            continue
        facts = search_filter_land_facts(getattr(n, "filter", None))
        searcher = _searcher_is_self(getattr(n, "target_player", MISSING))
        if facts is not None and facts[0] and searcher is False:
            return True
    return False


def _lasting_static_defs(
    unit: AbilityUnit, *, permanent_card: bool
) -> Iterator[TypedMirrorNode]:
    """The static defs of ``unit`` that last: a permanent's own statics, and a
    resolving effect's statics unless its duration ends by the next turn
    (:data:`_SHORT_DURATIONS`). An instant's or sorcery's top-level static never
    lasts: an instant or sorcery spell's abilities usually function only while it
    is on the stack (CR 113.6), so a static one prints is a one-shot effect it
    applies as it resolves (Ethereal Grasp's perpetual "doesn't untap" grant)."""
    if unit.origin == "static":
        if permanent_card:
            yield from unit.static_defs()
        return
    for n in unit.iter_typed():
        if tag_of(n) != "GenericEffect" or node_duration(n) in _SHORT_DURATIONS:
            continue
        for sdef in getattr(n, "static_abilities", None) or ():
            if isinstance(sdef, TypedMirrorNode):
                yield sdef


def _unit_land_denial(
    unit: AbilityUnit, *, permanent_card: bool, oracle: str
) -> LandDenialKind | None:
    """The mass-land-denial shape one ability carries, or ``None``."""
    for sdef in _lasting_static_defs(unit, permanent_card=permanent_card):
        mode = static_mode_tag(sdef)
        affected = static_affected(sdef, unit)
        if mode == "CantUntap" and _names_land_class(affected):
            return "untap_lock"  # Back to Basics, Choke, Mist of Stagnation
        if mode == "MaxUntapPerType" and _names_land_class(
            static_mode_field(sdef, "filter")
        ):
            return "untap_lock"  # Winter Orb, Static Orb
        if (
            mode == "SkipStep"
            and static_mode_field(sdef, "step") == "Untap"
            and _present(affected)
            and _scope_from_player_node(affected) != "you"
        ):
            return "untap_lock"  # Stasis: players skip their untap steps
        if mode == "Continuous" and _names_land_class(affected, permanents=False):
            mods = getattr(sdef, "modifications", None) or ()
            if any(tag_of(m) == "SetBasicLandType" for m in mods):
                # Blood Moon: a land set to a basic land type loses its other
                # abilities and makes only that type's mana (CR 305.7).
                return "mana_change"
    if (
        unit.origin == "replacement"
        and permanent_card
        and replacement_event_tag(unit.node) == "ProduceMana"
        and tag_of(getattr(unit.node, "mana_modification", None)) == "ReplaceWith"
        and _names_land_class(getattr(unit.node, "valid_card", None), permanents=False)
    ):
        return "mana_change"  # Contamination, Ritual of Subdual
    if permanent_card and (watched := _watched_land_denial(unit)) is not None:
        return watched
    if _gives_lands_back(unit):
        return None
    narrowed = any(phrase in oracle for phrase in NARROWED_PERMANENT_SWEEPS)
    # "All other permanents" leaves out only the card itself unless the ability
    # chose a group first (Urza's Sylex's six lands, Disciple of Caelus Nin's
    # five permanents: the chosen ones are the "other" it spares).
    chooses = any(tag_of(n) == "TargetOnly" for n in unit.iter_typed())
    found: list[LandDenialKind] = []
    for n in unit.iter_typed():
        tag = tag_of(n)
        if tag in _MASS_LAND_REMOVAL_KIND:
            destination = getattr(n, "destination", None)
            if destination == "Battlefield":
                continue  # Planar Birth, Second Sunrise put lands back
            target = getattr(n, "target", None)
            origin_ok = getattr(n, "origin", None) in (None, "Battlefield")
            if _names_land_class(
                target,
                battlefield_default=origin_ok,
                permanents=not narrowed,
                another_ok=not chooses,
            ):
                if tag == "ChangeZoneAll" and destination == "Hand":
                    found.append("bounce")
                else:
                    found.append(_MASS_LAND_REMOVAL_KIND[tag])
        elif tag == "Sacrifice":
            if (
                effect_player_reach(unit.node, n) in _DENIAL_REACH
                and _names_land_class(
                    getattr(n, "target", None), own_ok=True, permanents=False
                )
                and _sacrifices_four_or_more(getattr(n, "count", None))
            ):
                found.append("sacrifice")
        elif tag == "ChooseAndSacrificeRest":
            if "Land" in (getattr(n, "categories", None) or ()):
                found.append("sacrifice")  # Cataclysm: one land kept, the rest go
            elif _keeps_a_few(n) and _names_land_class(
                getattr(n, "sacrifice_filter", None), own_ok=True
            ):
                found.append("sacrifice")  # Razia's Purification: three kept
    # A destroy over lands as a class that phase parks (Raiding Party's "destroy
    # all Plains that weren't chosen this way by any player").
    if any(recovered_land_sweep(c) for c in unit.effects):
        found.append("destroy")
    # The removal first, in LAND_DENIAL_KINDS order (the deep walk's order is not
    # the card's): Omen of Fire bounces every Island before its Plains sacrifice.
    return min(found, key=LAND_DENIAL_KINDS.index, default=None)


def recovered_each_permanent(
    c: ConceptNode, *, verbs: frozenset[str], types: frozenset[str]
) -> bool:
    """A recovered residue (one of the ``verbs`` tokens) whose own object is
    every permanent of one of ``types`` (the seam's ``EACH_PERMANENT`` mark:
    "Destroy all creatures that aren't of a type chosen this way" — Harsh
    Mercy; "destroy all Plains that weren't chosen this way" — Raiding Party):
    the read takes a sweep to reach every object its text describes, none of
    them a target (CR 115.10a). Not one naming only your own objects."""
    if c.recovered_by not in verbs:
        return False
    from mtg_utils._card_ir.recovery import EACH_PERMANENT, YOURS

    subject = set(c.subject)
    return EACH_PERMANENT in subject and YOURS not in subject and bool(subject & types)


def recovered_land_sweep(c: ConceptNode) -> bool:
    """A parked destroy over lands as a class (:func:`recovered_each_permanent`:
    "destroy all Plains that weren't chosen this way by any player" — Raiding
    Party), read by :func:`mass_land_denial` (the ``land_destruction`` lane
    reads the leave links since ADR-0070's "the removal lanes become labels,
    part two")."""
    return recovered_each_permanent(
        c, verbs=frozenset({"destroy"}), types=frozenset({"Land"})
    )


def mass_land_denial(tree: ConceptTree) -> LandDenialKind | None:
    """How the card denies lands in bulk, per the Commander Brackets' definition
    of mass land denial (see the section comment), or ``None``:

    * ``"destroy"`` / ``"exile"`` / ``"bounce"`` — removes lands as a class, not
      only your own (Armageddon, Ruination, Boil; Apocalypse's and Worldfire's
      exile; Sunder's, Upheaval's and Omen of Fire's bounce; Worldslayer's
      "all permanents other than" itself), or each land as a trigger watching
      lands sees it (Storm Cauldron's bounce);
    * ``"sacrifice"`` — makes players sacrifice four or more lands each, or every
      land but a few (Wildfire, Death Cloud's X, Cataclysm, Restore Balance,
      Razia's Purification's three permanents kept: :data:`_KEEPS_A_FEW`);
    * ``"untap_lock"`` — keeps lands tapped, lastingly (Winter Orb, Static Orb,
      Back to Basics, Choke, Stasis; Vorinclex, Voice of Hunger's trigger on
      every land an opponent taps) — not for one untap step (Exhaustion);
    * ``"mana_change"`` — changes the mana lands produce, lastingly (Blood Moon,
      Contamination) — not for one turn (Nightcreep).

    The lane's own readings of the definition: a one-land edict is not mass
    denial (Yawning Fissure, Tremble), nor a destruction its own ability gives
    back (From the Ashes), nor a lock on your own lands only (Mungha Wurm,
    Celestial Dawn), nor a planeswalker's ultimate (:func:`is_ultimate`: Ajani
    Vengeant's [-7], Liliana, Dreadhorde General's [-9]; Dan's decision,
    2026-11-30, ADR-0030)."""
    permanent_card = not is_spell_card(tree)
    for unit in tree.units:
        if is_ultimate(unit, tree):
            continue
        kind = _unit_land_denial(
            unit, permanent_card=permanent_card, oracle=tree.oracle or ""
        )
        if kind is not None:
            return kind
    return None


# ── Closers: game wins and reach ───────────────────────────────────────────────


def ends_the_game(tree: ConceptTree) -> bool:
    """Whether the card can end the game in your favour by its own effect: you win
    (CR 104.2b — Felidar Sovereign, Thassa's Oracle, Laboratory Maniac) or
    another player loses (CR 104.3e — Door to Nothingness, Phage's combat-damage
    trigger). A loss aimed at you is a drawback (Pact of Negation's upkeep
    payment, Phage's own enters trigger), and "can't win / can't lose" statics
    (Platinum Angel) are protection, not effects.

    The player is the node's ``target``, else the ``player_scope`` of the ability
    that owns it (:func:`_game_end_player`): "each player Angel of Destiny
    attacked this turn loses the game" (``OpponentAttacked``; a player attacked
    is a defending player, one of the attacking player's opponents — CR 506.2,
    506.2a) and Nicol Bolas, Dragon-God's "each
    opponent who doesn't control a legendary creature or planeswalker"
    (``ControlsCount`` over the opponents). A node with neither names its
    controller ("You win the game")."""
    for unit in tree.units:
        for n in unit.iter_typed():
            tag = tag_of(n)
            if tag not in ("WinTheGame", "LoseTheGame"):
                continue
            target = getattr(n, "target", MISSING)
            if _present(target):
                yours = _scope_from_player_node(target) == "you"
                if (tag == "WinTheGame") == yours:
                    return True
            elif _game_end_player(unit.node, n) == (
                "you" if tag == "WinTheGame" else "opponents"
            ):
                return True
    return False


def _game_end_player(root: object, node: object) -> str:
    """Who a target-less win / loss names, off the ``player_scope`` of the
    ability that owns it (:func:`effect_owner_player_scope`): ``"you"`` (none
    named: the controller), ``"opponents"`` (:data:`OPPONENT_WRAPPER_ACTORS`),
    else ``"each"``."""
    actor = effect_owner_player_scope(root, node)
    if actor is None:
        return "you"
    return "opponents" if actor in OPPONENT_WRAPPER_ACTORS else "each"


def _hits_one_other_player(node: TypedMirrorNode) -> bool:
    """Whether a life loss is directed at another player (a target or relative
    player — :func:`lifeloss_recipient_scope`) or a damage effect can be aimed at a
    player (:func:`damage_recipient_is_player` with ``aimed``)."""
    if tag_of(node) == "LoseLife":
        return lifeloss_recipient_scope(node) == "opponents"
    if tag_of(node) == "DealDamage":
        target = _unwrap_role_target(getattr(node, "target", MISSING))
        return damage_recipient_is_player(target, aimed=True)
    return False


#: The effects that take life from players: life loss (CR 119.3) and damage.
_REACH_EFFECT_TAGS: frozenset[str] = frozenset(
    {"LoseLife", "DealDamage", "DamageEachPlayer", "DamageAll"}
)


def reach_amount(
    root: object, node: TypedMirrorNode
) -> tuple[Literal["group", "single"], int | None] | None:
    """Who a burn / drain effect reaches and how much it takes, or ``None``.

    ``"group"`` — each opponent (Exsanguinate, Gray Merchant of Asphodel,
    Kokusho, Fanatic of Mogis); ``"single"`` — one chosen player or any target
    (Blood Artist, Sanguine Bond's target opponent, Aetherflux Reservoir,
    Fireball). A symmetric "each player" effect (Earthquake, Crypt Rats) and a
    loss you take are neither. The amount is the fixed number, or ``None`` when
    it scales — X, a count, a devotion, a doubled X (Debt to the Deathless), or a
    fixed loss repeated X times (Torment of Hailfire)."""
    tag = tag_of(node)
    if tag not in _REACH_EFFECT_TAGS:
        return None
    scope: Literal["group", "single"]
    if effect_player_reach(root, node) in ("opponents", "per_opponent"):
        scope = "group"
    elif _hits_one_other_player(node):
        scope = "single"
    else:
        return None
    owner = _find_owner_wrapper(root, node)
    repeated = owner is not None and _present(getattr(owner, "repeat_for", MISSING))
    if repeated or amount_is_scaling(node):
        return scope, None
    return scope, amount_factor(node)


#: Phase v0.94.0 replaces an effect whose amount is "X, where X is <a count>" with
#: a ``where_x_binding`` residue that keeps only the binding (Insatiable
#: Hemophage's "each opponent loses X life …, where X is the number of times ~ has
#: mutated", Zenith Flare's "deals X damage to any target …"), so no LoseLife /
#: DealDamage node is left to read. Gated on that residue, the card's own "where X
#: is" line says who loses the X; its amount scales. Guarded by
#: ``test_unbound_x_reach_canary``.
_UNBOUND_X_GROUP_RE = re.compile(
    r"each opponent loses X life|deals X damage to each opponent", re.IGNORECASE
)
_UNBOUND_X_SINGLE_RE = re.compile(
    r"deals X damage to (?:any target|target (?:player|opponent))"
    r"|target (?:player|opponent) loses X life",
    re.IGNORECASE,
)


def unbound_x_reach(tree: ConceptTree) -> Literal["group", "single"] | None:
    """The reach scope of an effect phase parked as a ``where_x_binding`` residue
    (see :data:`_UNBOUND_X_GROUP_RE`), or ``None``; its amount always scales."""
    if next(tree.effect_residues("where_x_binding"), None) is None:
        return None
    lines = [ln for ln in (tree.oracle or "").splitlines() if "where X is" in ln]
    if any(_UNBOUND_X_GROUP_RE.search(ln) for ln in lines):
        return "group"
    if any(_UNBOUND_X_SINGLE_RE.search(ln) for ln in lines):
        return "single"
    return None


def parked_search_puts_onto_battlefield(tree: ConceptTree) -> bool:
    """Whether phase parked a library search as a ``where_x_binding`` residue and
    kept only its put: an ability holding the residue whose searched card lands
    on the battlefield (:func:`iter_search_landings`). Surveyor's Scope's "Search
    your library for up to X basic land cards, where X is … Put those cards onto
    the battlefield" (phase v0.104.0): the ``SearchLibrary`` node is gone, so the
    put is the only structure left. A workaround: ``test_parked_search_put_canary``
    fails once phase reads the search."""
    if next(tree.effect_residues("where_x_binding"), None) is None:
        return False
    return any(
        any(residue_is(c.node, "where_x_binding") for c in unit.effects)
        and any(dest == "Battlefield" for dest, _ in iter_search_landings(unit))
        for unit in tree.iter_units()
    )


#: The blocking restrictions an attacker can carry on itself — evasion abilities
#: in CR 509.1b's sense ("a static ability an attacking creature has that
#: restricts what can block it"): "can't be blocked" (Phantom Warrior), "can't be
#: blocked except by three or more creatures" (Pathrazer of Ulamog), "can't be
#: blocked by creatures with power 2 or less" (Rust-Shield Rampager), "can't be
#: blocked unless all creatures defending player controls block it" (Tromokratis)
#: — the modes :data:`_EVASION_MODE_KINDS` gives a kind. "Can't be blocked by more
#: than one creature" (Charging Rhino) limits how many block, not what can: any
#: one creature still blocks it, so it is no evasive body (the same verdict).
_SELF_EVASION_MODES: frozenset[str] = frozenset(
    {
        "CantBeBlocked",
        "CantBeBlockedExceptBy",
        "CantBeBlockedBy",
        "CantBeBlockedUnlessAllBlock",
    }
)


def is_evasive_body(tree: ConceptTree) -> bool:
    """Whether the card restricts what can block it by a static on itself (see
    :data:`_SELF_EVASION_MODES`) — the static half of "an evasive body"; the keyword
    half is ``card_classify.EVASION_KEYWORDS``. Not the ``evasion_self`` lane: that
    one also fires on cards that GRANT evasion to others, and leaves flying out as
    soft evasion, so it can't say whether the card itself is hard to block."""
    return any(
        static_mode_tag(sdef) in _SELF_EVASION_MODES
        and tag_of(getattr(sdef, "affected", None)) == "SelfRef"
        for unit in tree.units
        for sdef in unit.static_defs()
    )


# ── Team buffs ──────────────────────────────────────────────────────────────

# Evergreen team-anthem keywords (CR 702), in phase's spaceless lowercase spelling
# (a keyword name normalized via lower + strip spaces: "doublestrike").
TEAM_BOOST_OR_GRANT_GRANT_KW: frozenset[str] = frozenset(
    {
        "flying",
        "trample",
        "menace",
        "hexproof",
        "indestructible",
        "protection",
        "deathtouch",
        "lifelink",
        "doublestrike",
        "firststrike",
        "vigilance",
        "haste",
        "ward",
        "reach",
    }
)
# Predicates a GENERIC your-team anthem subject may carry (Always Watching's
# NonToken, "each OTHER creature you control") — mirrors
# ``_TEAM_BOOST_OR_GRANT_OK_PREDS``.
_TEAM_BOOST_OR_GRANT_OK_PREDS: frozenset[str] = frozenset(
    {"NonToken", "Another", "Other"}
)


def _team_narrowing_predicates(filt: object) -> set[str]:
    """A filter's predicates less "each other" beside a chosen one, which
    leaves the rest of the team: a ``DistinctFrom`` the ability's target
    ("Target creature you control gets +2/+1 until end of turn. Each other
    creature you control gets +1/+1" — Phalanx Tactics; phase wrote ``Another``
    through v0.118.0)."""
    preds = set(filter_predicates(filt))
    if "DistinctFrom" in preds and all(
        tag_of(getattr(n, "reference", None)) == "ParentTarget"
        for n in iter_typed_nodes(filt)
        if tag_of(n) == "DistinctFrom"
    ):
        preds.discard("DistinctFrom")
    return preds


def _names_every_creature(filt: object) -> bool:
    """Whether a filter holds creatures as a whole: a ``Typed`` whose only core
    type is Creature, or an ``Or`` with such an arm ("creatures and
    planeswalkers you control" — Sorin, Vengeful Bloodlord). A second core type
    in the same ``Typed`` narrows it ("artifact creatures" — Tempered Steel,
    Thopter Engineer)."""
    if tag_of(filt) == "Or":
        return any(_names_every_creature(f) for f in getattr(filt, "filters", ()) or ())
    return tag_of(filt) == "Typed" and filter_core_types(filt) == ("Creature",)


def is_team_boost_or_grant_filter(filt: object) -> bool:
    """The team_boost_or_grant anthem subject (CR 604.3): GENERIC creatures YOU control
    — every creature, not a card-type subset (:func:`_names_every_creature`),
    no subtypes (tribal is type_matters), predicates at most
    NonToken/Another/Other or "each other" beside the ability's target
    (:func:`_team_narrowing_predicates`; Always Watching stays in; an
    Attacking / colour / chosen-type / keyword / equipped narrowing fails). The
    one whole-team test,
    for a keyword grant and a static anthem alike."""
    return (
        filter_controller(filt) == "You"
        and _names_every_creature(filt)
        and not filter_subtypes(filt)
        and _team_narrowing_predicates(filt) <= _TEAM_BOOST_OR_GRANT_OK_PREDS
    )


def is_attacking_team_filter(filt: object) -> bool:
    """The attacking part of your team as a group (CR 508.1k: a declared attacker
    "remains an attacking creature until" it leaves combat): "attacking creatures
    you control" (Jazal Goldmane, Tears of Rage), "other attacking creatures"
    (Qala, Ajani's Pridemate), "attacking tokens you control" (Waystone's
    Guidance, Neyali, Suns' Vanguard) — no subtype, colour or other narrowing
    (:func:`is_team_boost_or_grant_filter`'s whole team, attacking)."""
    return _team_part_filter(filt, "Attacking")


def is_token_team_filter(filt: object) -> bool:
    """Your creature tokens as a group: "creature tokens you control"
    (Intangible Virtue), "tokens you control" — no subtype, colour or other
    narrowing (:func:`is_team_boost_or_grant_filter`'s whole team, its tokens)."""
    return _team_part_filter(filt, "Token")


def _team_part_filter(filt: object, part: str) -> bool:
    """Whether a filter is your whole team narrowed only by ``part`` (a
    predicate: ``Attacking``, ``Token``) — tokens of no named type count, a
    token being a creature or not."""
    preds = set(filter_predicates(filt))
    if (
        filter_controller(filt) != "You"
        or part not in preds
        or filter_subtypes(filt)
        or not preds - {part, "Token"} <= _TEAM_BOOST_OR_GRANT_OK_PREDS
    ):
        return False
    if "Token" in preds and not filter_core_types(filt):
        return True
    return _names_every_creature(filt)


def team_boost_or_grant_sites(
    tree: ConceptTree,
) -> Iterator[tuple[AbilityUnit, TypedMirrorNode]]:
    """Every ``(unit, static def)`` granting the team an evergreen keyword — the
    one walk behind the ``team_boost_or_grant`` lane and the tuner's closer read, which
    asks
    the unit's ``origin`` (a one-shot pump vs a static anthem). The team is the
    static's own ``affected`` or the group a mass effect before it acted on
    (:func:`group_grant_statics`)."""
    for unit in tree.units:
        for sdef, mod in iter_mod_sites(unit.node):
            if tag_of(mod) not in ("AddKeyword", "AddKeywordUntilEndOfTurn"):
                continue
            kw = getattr(mod, "keyword", None)
            if not isinstance(kw, str):
                continue
            if kw.lower().replace(" ", "") not in TEAM_BOOST_OR_GRANT_GRANT_KW:
                continue
            # "Those creatures", after a mass effect over your team, is the team.
            grantee = group_grant_statics(unit.node, unit).get(
                id(sdef), getattr(sdef, "affected", None)
            )
            if is_team_boost_or_grant_filter(grantee):
                yield unit, sdef


def pump_keyword_grants(
    tree: ConceptTree,
) -> Iterator[tuple[AbilityUnit, ConceptNode, str]]:
    """``(unit, pump concept, keyword)`` per keyword a pump's own description
    grants that phase dropped beside it — the recovery stage's partly-read grant
    on a ``Pump`` / ``PumpAll`` (``ConceptNode.body_keywords``): "creatures you
    control gain trample and get +1/+1 for each basic land type" typed as a bare
    ``PumpAll`` (Tromp the Domains), "other Elves you control gain vigilance and
    get +1/+1" (Haldir, Lórien Lieutenant). The grantee is the pump's own object
    (:func:`effect_filter`); the keyword is in :func:`keyword_subject` spelling."""
    for unit in tree.units:
        for c in unit.effects:
            if tag_of(c.node) in ("Pump", "PumpAll"):
                for kw in c.body_keywords:
                    yield unit, c, kw


# ── Keyword grants and protective keywords ─────────────────────────────────────
# Shared by the AddKeyword grant lanes (``lanes.triggers_damage``) and the
# board-protection reads (``crosswalk.protection``), so the two walk one way.

#: The protective keywords (normalised — :func:`normalised_keyword_name`):
#: hexproof (CR 702.11b-c), shroud (702.18a), indestructible (702.12b),
#: protection (702.16b) and ward (702.21a).
PROTECTIVE_KEYWORDS: frozenset[str] = frozenset(
    # Umbra armor (phase's ``TotemArmor``): "If enchanted permanent would be
    # destroyed, instead remove all damage marked on it and destroy this Aura"
    # (CR 702.89a) — a save from destruction, as indestructible is.
    {"hexproof", "shroud", "indestructible", "ward", "protection", "totemarmor"}
)


#: The kind a targeting shield (:func:`targeting_shields`) that is no protective
#: keyword reads as: "can't be the target of spells" (Anti-Magic Aura), "of
#: abilities from artifact sources" (Artifact Ward).
UNTARGETABLE = "untargetable"


def targeting_shields(
    tree: ConceptTree,
) -> tuple[tuple[AbilityUnit, TypedMirrorNode, TargetingShield], ...]:
    """``(unit, static def, shield)`` for every "can't be the target of [some]
    spells" line phase parks as an ``Other`` static mode, read by the shared
    clause grammar (:func:`~mtg_utils._card_ir.clause_grammar.targeting_shield`):
    who it shields, which spells and abilities can't target it (a colour, a
    type, a source's quality) and whose (your opponents' only, or anyone's).
    Fiendslayer Paladin's "can't be the target of black or red spells your
    opponents control", Spellbane Centaur's "Creatures you control can't be the
    targets of blue spells or abilities from blue sources", Lurker's "unless it
    attacked or blocked this turn"; 18 legal cards at v0.133.0 (Tomik's lands
    and Wall of Shadows's "spells that can target only Walls" are not read).
    Memoized on the tree: four lanes ask it."""
    return memo_on(tree, "_xw_targeting_shields", _read_targeting_shields)


def _read_targeting_shields(
    tree: ConceptTree,
) -> tuple[tuple[AbilityUnit, TypedMirrorNode, TargetingShield], ...]:
    out: list[tuple[AbilityUnit, TypedMirrorNode, TargetingShield]] = []
    for unit in tree.units:
        for sdef in unit.static_defs():
            mode = getattr(sdef, "mode", None)
            if not (
                isinstance(mode, MirrorVariant)
                and mode.key == "Other"
                and isinstance(mode.inner, str)
            ):
                continue
            shield = targeting_shield(mode.inner)
            if shield is not None:
                out.append((unit, sdef, shield))
    return tuple(out)


#: The shield subjects that are creatures other than the card itself: the
#: attached creature, your creatures, every creature (not lands).
CREATURE_SHIELD_SUBJECTS = frozenset({"attached", "yours", "all"})


def shield_kind(shield: TargetingShield) -> str:
    """The protective keyword a targeting shield is, folded as
    :func:`protective_keyword` folds a typed grant ("hexproof from blue" is
    ``"hexproof"``, CR 702.11d), else :data:`UNTARGETABLE`."""
    if not shield.keyword:
        return UNTARGETABLE
    folded = normalised_keyword_name(shield.keyword)
    return "hexproof" if folded == "hexprooffrom" else folded


def normalised_keyword_name(kw: str) -> str:
    """A phase keyword spelling folded for set membership: lower case, no
    spaces, no hyphens (``JumpStart`` → ``jumpstart``, ``TotemArmor`` →
    ``totemarmor``)."""
    return kw.lower().replace(" ", "").replace("-", "")


def normalised_keyword(mod: object) -> str:
    """The normalised keyword name an ``AddKeyword`` modification carries (``""``
    for none) — :func:`mod_keyword_name` folded by
    :func:`normalised_keyword_name`."""
    if not isinstance(mod, TypedMirrorNode) or tag_of(mod) != "AddKeyword":
        return ""
    return normalised_keyword_name(mod_keyword_name(mod) or "")


def protective_keyword(mod: object) -> str | None:
    """The protective keyword an ``AddKeyword`` modification grants (one of
    :data:`PROTECTIVE_KEYWORDS`), or ``None``. "Hexproof from [quality]" is a
    hexproof ability (CR 702.11d), so it reads as ``"hexproof"``."""
    name = normalised_keyword(mod)
    if name == "hexprooffrom":
        name = "hexproof"
    return name if name in PROTECTIVE_KEYWORDS else None


_TRACKED_SET_PRODUCER_TAGS: frozenset[str] = frozenset({"Token", "CopyTokenOf"})
#: Every ``*All`` Effect variant phase declares (v0.94.0) — each acts on EVERY
# object its filter matches, never on a chosen target, so a "those creatures"
# after one names a board filter, not the chain's targets. Wider than
# :data:`MASS_EFFECT_TAGS` (the mass effects whose object filter decides who a
# removal / reach read hits): this set only ends a target thread.
ALL_VARIANT_EFFECT_TAGS: frozenset[str] = frozenset(
    {
        "BounceAll",
        "ChangeZoneAll",
        "CounterAll",
        "DamageAll",
        "DestroyAll",
        "DoublePTAll",
        "ExploreAll",
        "GainControlAll",
        "GoadAll",
        "PumpAll",
        "PutCounterAll",
        "UnattachAll",
    }
)


def iter_named_object_statics(
    ability_like: object,
) -> Iterator[tuple[object, TypedMirrorNode]]:
    """``(object filter, static def)`` per static an ability lands on an object
    it named earlier: a chosen target's "it" (``ParentTarget`` —
    :func:`iter_threaded_target_statics`: "target Forest becomes a 4/5
    creature", Awakener Druid) and a mass effect's "they" (``TrackedSet`` —
    :func:`group_grant_statics`: "untap all Forests put onto the battlefield
    this way. They become 3/3 green creatures", Hunting Wilds)."""
    yield from iter_threaded_target_statics(ability_like)
    yield from _group_statics(ability_like)


def ends_target_thread(eff: TypedMirrorNode, unit: AbilityUnit | None = None) -> bool:
    """A token producer or a mass effect (:func:`acts_on_a_group`, given the
    ``unit`` holding ``eff`` so a population mark counts) ends the chosen-target
    thread."""
    return tag_of(eff) in _TRACKED_SET_PRODUCER_TAGS or acts_on_a_group(eff, unit)


def _names_objects(target: object) -> bool:
    """Whether an effect's ``target`` is an object filter of its own, not a
    back-reference."""
    return _present(target) and tag_of(target) in ("Typed", "Or", "And")


def ends_group_thread(eff: TypedMirrorNode, unit: AbilityUnit | None = None) -> bool:
    """A token producer or a chosen target ends the thread of the group a mass
    effect acted on ("Put a +1/+1 counter on each creature you control. Those
    creatures gain vigilance" — Ajani Goldmane): the mirror of
    :func:`ends_target_thread`, with the same ``unit``."""
    return tag_of(eff) in _TRACKED_SET_PRODUCER_TAGS or (
        _names_objects(getattr(eff, "target", None)) and not acts_on_a_group(eff, unit)
    )


def earthbend_effects(unit: AbilityUnit) -> frozenset[int]:
    """The ids of the effect nodes of ``unit`` that are an earthbend's own (CR
    701.66a: "Target land you control becomes a 0/0 land creature with haste …
    Put N +1/+1 counters on it. When that land dies or is put into exile, return
    it …"): phase writes the keyword action as an ``Animate`` of a land, the
    ``PutCounter`` on it, the delayed return, and a closing
    ``RegisterBending{kind: Earth}`` — each node from the ``Animate`` through the
    marker, and a counter put on "that land" right after it. Earthbend is its
    own thing, no boost of another creature and no
    target of yours for the spell-targeting reads (Dan's ruling, 2026-11-27); a
    clause of the same unit outside the earthbend keeps its reading."""
    return memo_on(unit, "_xw_earthbend_effects", _read_earthbend_effects)


def _read_earthbend_effects(unit: AbilityUnit) -> frozenset[int]:
    out: set[int] = set()
    effects = [c.node for c in unit.effects]
    for at, node in enumerate(effects):
        if tag_of(node) != "RegisterBending" or getattr(node, "kind", None) != "Earth":
            continue
        start = next(
            (
                i
                for i in range(at - 1, -1, -1)
                if tag_of(effects[i]) == "Animate"
                and "Land" in filter_core_types(getattr(effects[i], "target", None))
            ),
            None,
        )
        if start is None:
            continue
        out.update(id(n) for n in effects[start : at + 1])
        # "put an additional +1/+1 counter on that land" right after it (Toph,
        # Hardheaded Teacher): the earthbent land's ``ParentTarget``
        for later in effects[at + 1 :]:
            if tag_of(later) != "PutCounter" or (
                tag_of(getattr(later, "target", None)) != "ParentTarget"
            ):
                break
            out.add(id(later))
    return frozenset(out)


def acts_on_a_group(eff: object, unit: AbilityUnit | None = None) -> bool:
    """Whether an effect acts on every object its filter matches, never a
    chosen target: an ``*All`` variant (``PutCounterAll``, ``PumpAll``), one
    phase scopes ``All`` ("Untap all creatures you control" — Join Shields'
    ``SetTapState``), or — given its ``unit`` — one the recovery stage marked as
    a population phase types as one object (``ConceptNode.population``:
    "Regenerate each creature you control" — Wrap in Vigor)."""
    if tag_of(eff) in ALL_VARIANT_EFFECT_TAGS:
        return True
    if unit is not None and any(c.population and c.node is eff for c in unit.effects):
        return True
    # ``ChangeTargets`` scopes ``All`` too, meaning every target of one spell
    # ("change the targets of target spell" — Redirect), no group of objects.
    return (
        tag_of(getattr(eff, "scope", None)) == "All" and tag_of(eff) != "ChangeTargets"
    )


def names_tokens_it_made(eff: object, unit: AbilityUnit | None) -> bool:
    """Whether an effect of ``unit`` acts only on tokens created with the card
    itself, as the recovery stage marked it (``ConceptNode.created_with_it``:
    "destroy all tokens created with this enchantment" — Tombstone
    Stairwell). CR 607.2c: such an ability is linked to the card's ability
    that made them and refers only to the objects that ability put onto the
    battlefield."""
    return unit is not None and any(
        c.created_with_it and c.node is eff for c in unit.effects
    )


def group_grant_statics(
    ability_like: object, unit: AbilityUnit | None = None
) -> dict[int, object]:
    """The group each "those creatures gain X" static of one ability lands on,
    as ``{id(static def): the mass effect's filter}``: a ``TrackedSet``-affected
    static after a mass effect ("Put a +1/+1 counter on each creature you
    control. Those creatures gain vigilance" — Ajani Goldmane; "Untap all
    creatures you control. They gain hexproof and indestructible" — Join
    Shields). The chosen-target half is :func:`threaded_grantees`. Given the
    ``unit`` whose node ``ability_like`` is, a population mark counts as a mass
    effect (:func:`acts_on_a_group`)."""
    return {id(st): group for group, st in _group_statics(ability_like, unit)}


def _group_statics(
    ability_like: object, unit: AbilityUnit | None = None
) -> tuple[tuple[object, TypedMirrorNode], ...]:
    """The ``(group filter, static def)`` pairs behind
    :func:`group_grant_statics`, walked once per ability node (and once more
    with its ``unit``)."""
    if not isinstance(ability_like, TypedMirrorNode):
        return ()
    return memo_on(
        ability_like,
        "_xw_group_statics" if unit is None else "_xw_group_statics_unit",
        lambda node: tuple(
            iter_threaded_target_statics(
                node,
                affected_tag="TrackedSet",
                resets_thread=lambda eff: ends_group_thread(eff, unit),
            )
        ),
    )


def unit_keyword_grants(
    unit: AbilityUnit, *, mod_tags: frozenset[str] = _ADD_KEYWORD
) -> list[tuple[object, TypedMirrorNode]]:
    """``(chosen_target_filter, AddKeyword_mod)`` for every keyword grant to a
    chosen target in one unit: the DEEP local-target leaf on any unit (a
    trigger, a modal arm, a Saga chapter — :func:`iter_deep_target_grants`),
    plus, on an ability or trigger, the threaded "It gains X" and "those
    creatures gain X" grants (:func:`threaded_grantees`'s pairs). The
    ``keyword_grant_target`` /
    ``protection_grant`` lane and ``crosswalk.protection`` read this one walk;
    ``mod_tags`` projects it to another grant (:data:`ABILITY_GRANT_MOD_TAGS`:
    a quoted ability — Feign Death, Retraction Helix; a granted static only
    where :func:`grants_an_ability`). CR 613.1f (layer 6, ability-adding
    effects)."""
    grants = list(iter_deep_target_grants(unit.node, mod_tags=mod_tags))
    if unit.origin in ("ability", "trigger"):
        grants.extend(
            (target, mod)
            for target, static_def in _chosen_target_statics(unit.node)
            for mod in getattr(static_def, "modifications", None) or ()
            if tag_of(mod) in mod_tags
        )
    # A granted static is a grant only where it serves the creature
    # (:func:`grants_an_ability`), never a restriction or a drawback.
    return [
        (target, mod)
        for target, mod in grants
        if tag_of(mod) != "GrantStaticAbility" or grants_an_ability(mod)
    ]


def is_spell_card(tree: ConceptTree) -> bool:
    """Whether the card is an instant or sorcery (no permanent face)."""
    return bool(tree.card_types) and set(tree.card_types) <= {"Instant", "Sorcery"}


def redirects_stack_object(node: object) -> bool:
    """Whether a ``ChangeTargets`` node retargets a spell or ability on the stack
    (CR 115.7: "Some effects allow a player to change the target(s) of a spell
    or ability"): Misdirection, Deflecting Swat, Spellskite, Reroute's "Change
    the target of target activated ability with a single target". A follow-on
    retarget of a stolen spell (Commandeer — its target is a back-reference, no
    stack leaf; :func:`steals_stack_spell` reads that case) and
    copy-with-new-targets (Fork — a field on its ``CopySpell``, CR 707.10c) are
    not."""
    if tag_of(node) != "ChangeTargets":
        return False
    return any(
        tag_of(x) in ("StackSpell", "StackAbility")
        for x in iter_typed_nodes(getattr(node, "target", None))
    )


def steals_stack_spell(unit: AbilityUnit) -> bool:
    """Whether a unit takes control of a spell on the stack — "Gain control of
    target noncreature spell. You may choose new targets for it" (Commandeer;
    its ruling: "After Commandeer resolves, you control the targeted spell"),
    Aethersnatch's "Gain control of target spell", and Perplexing Chimera's
    "exchange control of ~ and that spell" off its opponent-casts trigger, and
    Invert Polarity's "Choose target spell … gain control of that spell" (a
    back-reference to the spell the unit chose). A removal spell aimed at your
    board is answered by taking it."""
    nodes = list(iter_typed_nodes(unit.node))
    chooses_spell = any(
        tag_of(getattr(n, "target", None)) == "StackSpell" for n in nodes
    )
    for n in nodes:
        tag = tag_of(n)
        target = getattr(n, "target", None)
        if tag == "GainControl" and (
            any(tag_of(x) == "StackSpell" for x in iter_typed_nodes(target))
            or (
                chooses_spell and tag_of(target) in ("ParentTarget", "TriggeringSource")
            )
        ):
            return True
        if (
            tag == "ExchangeControl"
            and unit.origin == "trigger"
            and getattr(unit.node, "mode", None) == "SpellCast"
            and "TriggeringSource"
            in (
                tag_of(getattr(n, "target_a", None)),
                tag_of(getattr(n, "target_b", None)),
            )
        ):
            return True
    return False


# ── Activated abilities, blocking limits, combat-damage triggers ────────────────


def activation_zone(node: object) -> str | None:
    """The zone an activated ability says it works from (``activation_zone``:
    ``"Hand"`` for cycling, ``"Graveyard"`` for unearth or embalm), or ``None``
    when it names none — CR 113.6b: "An ability that states which zones it
    functions in functions only from those zones"."""
    zone = getattr(node, "activation_zone", MISSING)
    return zone if isinstance(zone, str) else None


def unit_zones(unit: AbilityUnit) -> frozenset[str]:
    """The zones a unit functions from when it says so (:func:`ability_zones` of
    its node)."""
    return ability_zones(unit.node)


def ability_zones(node: object) -> frozenset[str]:
    """The zones an ability functions from when it says so (CR 113.6b): a
    trigger's ``trigger_zones``, an activated ability's :func:`activation_zone`,
    and an "if this card is in your graveyard" ``SourceInZone`` condition
    (Ichorid) — on the ability, or as an activation restriction (Loathsome Troll's
    "Activate only if this card is in your graveyard"), alone or as one conjunct
    of an ``And`` (Diminished Returner's "Activate only if ~ is in your graveyard
    and its toughness is 2 or greater"). Takes a granted ability's body as well as
    a unit's node."""
    zones: set[str] = set()
    tz = getattr(node, "trigger_zones", None)
    if isinstance(tz, list):
        for raw in tz:
            z = raw.key if isinstance(raw, MirrorVariant) else raw
            if isinstance(z, str):
                zones.add(z)
    if (az := activation_zone(node)) is not None:
        zones.add(az)
    for cond in (
        getattr(node, "condition", None),
        *activation_restriction_conditions(node),
    ):
        conjuncts = list_field(cond, "conditions") if tag_of(cond) == "And" else [cond]
        for part in conjuncts:
            zone = getattr(part, "zone", None)
            if tag_of(part) == "SourceInZone" and isinstance(zone, str):
                zones.add(zone)
    return frozenset(zones)


def _either_zone(condition: object) -> frozenset[str]:
    """The zones an ``Or`` of ``SourceInZone`` names; empty for any other
    condition."""
    parts = list_field(condition, "conditions") if tag_of(condition) == "Or" else []
    zones = frozenset(getattr(p, "zone", None) for p in parts)
    if parts and all(tag_of(p) == "SourceInZone" for p in parts):
        return frozenset(z for z in zones if isinstance(z, str))
    return frozenset()


def is_zone_fact(node: object, condition: object) -> bool:
    """Whether a condition of an ability (its own, its trigger's ``execute``'s
    or an activation restriction's) only says the card is in the zone the
    ability works from: a ``SourceInZone`` of the one zone it functions in
    (:func:`ability_zones`, CR 113.6b) — "if this card is in your graveyard"
    on a trigger that works only from there (Genesis, Bridge from Below),
    "Activate only if this card is in your graveyard" (Loathsome Troll), or an
    ``Or`` of zones (:func:`_either_zone`) among which are all it is otherwise
    known to function in ("{2}{W}: Return Skyblade's Boon to its owner's hand.
    Activate only if Skyblade's Boon is on the battlefield or in your
    graveyard.": the ability states the zones it functions in, CR 113.6b: "An
    ability that states which zones it functions in functions only from those
    zones"). It is the zone fact the ability already carries, not a
    condition."""
    either = _either_zone(condition)
    if either:
        return ability_zones(node) <= either
    zone = getattr(condition, "zone", None)
    return (
        tag_of(condition) == "SourceInZone"
        and isinstance(zone, str)
        and ability_zones(node) == {zone}
    )


def x_paid_needed(condition: object) -> int:
    """The X an instruction's own "If X is N or more" needs (phase's
    ``QuantityCheck`` greater or equal over ``CostXPaid``, a fixed N: "Create
    X 1/1 white Soldier creature tokens. If X is 5 or more, destroy all other
    creatures." — Martial Coup, whose ruling reads "Martial Coup checks the
    number you chose for X"), else 0. The one read of that text: the removal
    links carry it as the X their caster pays (``DeathLink.x_needed``, the
    turn the X is paid for), and the terms record marks the condition as
    that fact's (``terms.Condition.read_as``)."""
    if tag_of(condition) != "QuantityCheck":
        return 0
    if getattr(condition, "comparator", None) != "GE":
        return 0
    if tag_of(getattr(getattr(condition, "lhs", None), "qty", None)) != "CostXPaid":
        return 0
    value = getattr(getattr(condition, "rhs", None), "value", None)
    return value if isinstance(value, int) else 0


def met_by_own_pick(root: object, condition: object) -> bool:
    """Whether a condition checks that the target its ability's controller
    picked is another object than the card itself (phase's ``Not`` of a
    ``TargetMatchesFilter`` of ``SelfRef``), no other player choosing a
    target there (no ``target_chooser``): backup's "If that's another
    creature, it also gains the non-backup abilities of this creature
    printed below this one until end of turn" (CR 702.165a). The pick is the
    controller's free choice, read at its best (the glossary's "Free
    choice"; the coordinator's G62 reads a free choice so): met. ``terms``
    settles it ``always``."""
    if tag_of(condition) != "Not":
        return False
    inner = getattr(condition, "condition", None)
    if (
        tag_of(inner) != "TargetMatchesFilter"
        or tag_of(getattr(inner, "filter", None)) != "SelfRef"
    ):
        return False
    return not any(
        _present(getattr(node, "target_chooser", MISSING))
        for node in _iter_typed_nodes(root)
    )


def _bare_type_words(flt: object) -> list | None:
    """A ``Typed`` filter's type words where it names nothing else (no
    controller, no property, at least one word), else ``None``."""
    words = list_field(flt, "type_filters")
    if (
        tag_of(flt) != "Typed"
        or getattr(flt, "controller", None) is not None
        or list_field(flt, "properties")
        or not words
    ):
        return None
    return words


def met_by_its_own_event(tree: ConceptTree, root: object, condition: object) -> bool:
    """Whether a trigger's own condition asks only what its watched event
    always gives on the event the per-card numbers count: a trigger on the
    card itself leaving the battlefield (``valid_card`` ``SelfRef``,
    ``origin`` ``Battlefield``) whose condition asks what the card was as it
    left, by types its printed type line meets ("When Harold and Bob dies,
    if it was a creature, return it to the battlefield." — phase's
    ``WasType``; "When Princess Yue dies, if she was a nonland creature" —
    ``ZoneChangeObjectMatchesFilter`` of a ``Typed`` filter: each type the
    card prints, each ``Non`` one it does not). CR 700.4: "The term dies
    means 'is put into a graveyard from the battlefield.'" The card counted
    dies as the card it is printed. ``terms`` settles it ``always``."""
    if getattr(root, "execute", None) is None:
        return False
    if (
        tag_of(getattr(root, "valid_card", None)) != "SelfRef"
        or getattr(root, "origin", None) != "Battlefield"
    ):
        return False
    printed = set(tree.card_types)
    tag = tag_of(condition)
    if tag == "WasType":
        return getattr(condition, "card_type", None) in printed
    if tag != "ZoneChangeObjectMatchesFilter":
        return False
    words = _bare_type_words(getattr(condition, "filter", None))
    if words is None:
        return False
    return all(
        (isinstance(w, str) and w in printed)
        or (
            isinstance(w, MirrorVariant)
            and w.key == "Non"
            and isinstance(w.inner, str)
            and w.inner not in printed
        )
        for w in words
    )


#: The conditions that name only whose turn it is, relative to the card's
#: controller (phase's tags: "During your turn", "As long as it's your turn",
#: "during an opponent's turn", "unless it's your turn").
WHOSE_TURN: frozenset[str] = frozenset(
    {"DuringYourTurn", "IsYourTurn", "IsOpponentsTurn", "UnlessYourTurn"}
)


def names_whose_turn_only(condition: object) -> bool:
    """Whether a condition names only whose turn it is (:data:`WHOSE_TURN`,
    or its ``Not``: "During turns other than yours, creatures you control get
    -0/-2." — Vibrating Sphere). On a static (or what a static grants) it is
    a fact of the turn structure: the static holds, certainly, on every turn
    it names, and the numbers count its uses on those turns (the
    coordinator's ruling G96, under the owner's delegation; G60's "a
    condition the counted use or event always meets (...) is none": "During
    your turn, (...) has "Whenever this creature deals combat damage to a
    player, draw a card."" — Bello, Bard of the Brambles, whose counted event,
    your own attack, falls on your turn). ``terms`` settles it ``always``
    there."""
    if tag_of(condition) == "Not":
        condition = getattr(condition, "condition", None)
    return tag_of(condition) in WHOSE_TURN


def met_by_its_printed_type(tree: ConceptTree, condition: object) -> bool:
    """Whether a condition on the card itself asks only for types its printed
    type line has (phase's ``SourceMatchesFilter`` of a ``Typed`` filter with
    no controller and no property, each word a card type or a subtype the
    card prints): "{1}{R}: If Kellan is a Scout, it becomes a Human Faerie
    Detective and gains ..." on a Human Faerie Scout (Kellan, Planar
    Trailblazer), "{1}: If Nog is a Rogue, he becomes a Ferengi Scout ..." on
    a Ferengi Rogue (Nog, Ambitious Cadet). The card the numbers count is the
    card as it is printed, so its first use meets it: the owner's ruling of
    2026-12-04 (G60), "Not this: a condition the counted use or event always
    meets (Kellan, Planar Trailblazer's printed type; ...), which is none". A
    type the card reaches only by its own earlier activations ("If this
    creature is an Angel" on a Snow Creature — Spirit, Ascendant Spirit) is
    not printed, and a quality ("As long as this creature is modified" —
    Orochi Merge-Keeper) is no type: both stay conditions. ``terms`` settles
    it ``always``."""
    if tag_of(condition) != "SourceMatchesFilter":
        return False
    words = _bare_type_words(getattr(condition, "filter", None))
    if words is None:
        return False
    return all(
        (isinstance(w, str) and w in tree.card_types)
        or (
            isinstance(w, MirrorVariant)
            and w.key == "Subtype"
            and w.inner in tree.card_subtypes
        )
        for w in words
    )


def counted_takers(wrapper: object) -> str | None:
    """The players a clause's instruction is repeated for, where it counts
    those who took an option an earlier instruction of the ability offered
    them ("At the beginning of your upkeep, each opponent may create a
    Treasure token. For each opponent who does, you create a Treasure
    token." — Tempting Contract: phase's ``repeat_for`` of a ``PlayerCount``
    of the players who ``PerformedActionThisWay`` the
    ``AcceptedOptionalEffect``): the relation phase names (``Opponent``),
    else ``None``. Each such player decides one repetition: whether it
    happens is theirs (``terms`` reads them as the instruction's deciders)."""
    count = getattr(getattr(wrapper, "repeat_for", None), "qty", None)
    if tag_of(count) != "PlayerCount":
        return None
    took = getattr(count, "filter", None)
    if (
        tag_of(took) != "PerformedActionThisWay"
        or getattr(took, "action", None) != "AcceptedOptionalEffect"
    ):
        return None
    return tag_of(getattr(took, "relation", None))


def instead_sizes_alone(root: object, wrapper: object) -> bool:
    """Whether an "instead" on ``wrapper`` (:data:`INSTEAD_CONDITIONS`)
    changes only how much its instruction does: phase types the instruction
    once, as its "instead" form, a multiple of an amount (``Multiply``: "twice
    that much"), and the ability's chain holds no other instruction but the
    target it names (``TargetOnly``), so its base form is the same
    instruction with the plain amount ("Target creature deals damage to
    itself equal to its power. If that creature has flying, it deals twice
    that much damage to itself instead." — Cut Propulsion: damage is dealt
    with flying or without; CR 614.1a: an "instead" replaces the event). The
    one read of that text: a removal link that reads no size from the amount
    carries it (``deaths``' ``amount`` fact), and the terms record marks the
    condition as the amount's (``terms.Condition.read_as`` ``amount``)."""
    if tag_of(getattr(wrapper, "condition", None)) not in INSTEAD_CONDITIONS:
        return False
    effect = getattr(wrapper, "effect", None)
    if tag_of(getattr(effect, "amount", None)) != "Multiply":
        return False
    for clause in _ability_clauses(root):
        other = getattr(clause, "effect", None)
        if other is not effect and tag_of(other) != "TargetOnly":
            return False
        if _present(getattr(clause, "else_ability", MISSING)):
            return False
    return True


def target_check(condition: object) -> object | None:
    """The filter an instruction's own "if it's ..." checks its target
    against before it acts (phase's ``TargetMatchesFilter`` over a ``Typed``
    filter): "Tap target permanent. If it's an artifact, destroy it" (Topple
    the Statue), "Destroy target permanent if it's red." (Hydroblast);
    ``None`` for any other condition. The one read of that text: the removal
    links carry it as what the target has to be (``DeathLink.narrowed``),
    and the terms record marks the condition as that fact's
    (``terms.Condition.read_as``)."""
    if tag_of(condition) != "TargetMatchesFilter":
        return None
    check = getattr(condition, "filter", None)
    return check if tag_of(check) == "Typed" else None


def delayed_object_check(root: object, effect_node: object) -> object | None:
    """The filter a delayed triggered ability's first instruction checks its
    own object against, where phase puts the check on the clause that
    creates the ability (CR 603.7a) and not on the ability's body ("At the
    beginning of the next end step, destroy that creature if it attacked
    this turn." — Berserk: ``TargetMatchesFilter`` on the
    ``CreateDelayedTrigger``'s clause, the ``Destroy`` on ``ParentTarget``):
    :func:`target_check` of the creating clause's condition, for an
    instruction that is the body's own clause (:func:`_delayed_creator`)
    and acts on the object that check names, the parent target. ``None``
    for any other instruction, a turned-over check ("if it didn't attack
    this turn") or any other condition of the creating clause. The one read
    of that text: the removal links carry it as what the object has to be
    (``DeathLink.narrowed``); the terms record marks the creating clause's
    condition as that fact's (``terms.Condition.read_as``), since it is
    that clause's own target check."""
    if tag_of(getattr(effect_node, "target", None)) != "ParentTarget":
        return None
    index = _owner_index(root)
    found = index.owners.get(id(effect_node))
    if found is None:
        return None
    creator = _delayed_creator(index, found[0])
    if creator is None:
        return None
    return target_check(getattr(creator, "condition", None))


def recipient_check(condition: object) -> tuple[object, bool] | None:
    """The check a static ability's own condition makes of the creature it
    applies to, as (the filter, whether the check is turned over): phase's
    ``RecipientMatchesFilter`` over a ``Typed`` filter, or its ``Not``
    ("Enchanted creature gets +2/+2 as long as it's a Vampire. Otherwise, it
    gets -2/-2." — Gift of Fangs: the -2/-2 under ``Not`` of the Vampire
    check); ``None`` for any other condition. The one read of that text: the
    removal links carry it as what the creature a static reduction takes has
    to be (``DeathLink.narrowed``: the controller picks what the Aura goes
    on, the owner's delegate's ruling G91), and the terms record marks the
    condition as that fact's (``terms.Condition.read_as``)."""
    negated = tag_of(condition) == "Not"
    inner = getattr(condition, "condition", None) if negated else condition
    if tag_of(inner) != "RecipientMatchesFilter":
        return None
    filt = getattr(inner, "filter", None)
    return (filt, negated) if tag_of(filt) == "Typed" else None


def target_some_games_hold(effect: object) -> bool:
    """Whether an instruction chooses a target only some games hold: a
    ``TargetOnly`` whose target is chosen by a count of what a player
    controls ("that player chooses target player who controls more lands than
    they do and is their opponent" — Oath of Lieges, whose ruling reads "A
    player can't be targeted by this ability unless it's true"). CR 603.3d:
    "If a choice is required when the triggered ability goes on the stack but
    no legal choices can be made for it, (...) the ability is simply removed
    from the stack": every instruction of the ability waits on such a target
    being there (``terms`` holds it as a condition of the game's on each;
    the mana family's chain walk reads it, ``mana._chain_gate``)."""
    return tag_of(effect) == "TargetOnly" and any(
        tag_of(n) == "ControlsCount" for n in iter_typed_nodes(effect)
    )


def met_by_a_creature(condition: object) -> bool:
    """Whether every creature an instruction's target can be meets its own
    clause's condition: the condition, or an arm of its "or", checks the
    target is a creature (phase's ``TargetMatchesFilter`` over a filter that
    names creatures and nothing narrower, :func:`plain_creatures`, not
    "another"): "Destroy target nonland permanent if it's a creature or if
    {G}{W} was spent to cast this spell." (Mythos of Nethroi; its ruling:
    "Determine as the spell resolves whether the permanent is destroyed,
    either because it's a creature at that time or because {G}{W} was spent
    to cast the spell."). The one read of that text: a removal link that
    names a creature (``DeathLink.creature``) reads no condition for it, and
    the terms record marks the condition as that fact's
    (``terms.Condition.read_as``); a permanent of another type it names
    still waits on the condition's other arm."""
    arms = (
        list_field(condition, "conditions")
        if tag_of(condition) == "Or"
        else [condition]
    )
    return any(
        tag_of(arm) == "TargetMatchesFilter"
        and plain_creatures(getattr(arm, "filter", None))
        and "Another" not in filter_predicates(getattr(arm, "filter", None))
        for arm in arms
    )


def counter_threshold(condition: object) -> tuple[str, int] | None:
    """The card's own counters reaching a fixed number ("Then if it has eight
    or more night counters on it" — Replicating Ring): phase's
    ``QuantityCheck`` greater or equal over ``CountersOn`` the ``Source``, as
    (the counter's kind, the number); ``None`` for any other condition."""
    if tag_of(condition) != "QuantityCheck":
        return None
    if getattr(condition, "comparator", None) != "GE":
        return None
    qty = getattr(getattr(condition, "lhs", None), "qty", None)
    need = getattr(getattr(condition, "rhs", None), "value", None)
    if (
        tag_of(qty) != "CountersOn"
        or tag_of(getattr(qty, "scope", None)) != "Source"
        or not isinstance(need, int)
    ):
        return None
    return str(getattr(qty, "counter_type", "")), need


def own_counter_delay(unit: AbilityUnit | None, condition: object) -> int | None:
    """The steps until the card's own step trigger has put on it the counters
    a threshold of its own counters asks for (:func:`counter_threshold`): the
    unit is a trigger at a step that puts a fixed number of counters of that
    kind on the card itself each time ("At the beginning of your upkeep, put
    a night counter on this artifact. Then if it has eight or more night
    counters on it, remove all of them and create eight colorless snow
    artifact tokens named Replicated Ring with "{T}: Add one mana of any
    color."" — Replicating Ring: 8), rounded up; ``None`` for any other unit
    or condition. The one read of that text: the mana links carry it as the
    turns before the first use (``ManaLink.delay``, ``mana._chain_gate``),
    and the terms record marks the condition as that fact's
    (``terms.Condition.read_as``)."""
    found = counter_threshold(condition)
    if found is None or unit is None or unit.trigger_event != "phase":
        return None
    kind, need = found
    each = next(
        (
            getattr(getattr(c.node, "count", None), "value", None)
            for c in unit.effects
            if tag_of(c.node) == "PutCounter"
            and tag_of(getattr(c.node, "target", None)) == "SelfRef"
            and str(getattr(c.node, "counter_type", "")) == kind
        ),
        None,
    )
    if not isinstance(each, int) or each <= 0:
        return None
    return -(-need // each)


def met_by_its_cost(node: object, condition: object) -> bool:
    """Whether an activation restriction's part is met by every use that pays
    the ability's own cost: "Activate only if enchanted land is untapped" on
    "Tap enchanted land: ..." (Tourach's Gate; Earthlore), phase's
    ``SourceUntappedAttachedTo`` of a type beside a cost that taps the object
    the card is attached to (:func:`names_attached_object`) of that type, by
    a ``SetTapState`` the cost carries or a ``Tap`` leaf of it. CR 118.3: "a
    permanent that's already tapped can't be tapped to pay a cost", so the
    object is untapped whenever the cost is paid: a condition the counted use
    always meets, no condition."""
    if tag_of(condition) != "SourceUntappedAttachedTo":
        return False
    kind = getattr(condition, "required_type", None)
    for leaf in iter_cost_leaves(getattr(node, "cost", None)):
        tap = getattr(leaf, "effect", None) if tag_of(leaf) == "EffectCost" else leaf
        target = getattr(tap, "target", None)
        if (
            (
                (
                    isinstance(tap, TypedMirrorNode)
                    and tag_of(tap) == "SetTapState"
                    and settap_state(tap) == "Tap"
                )
                or tag_of(tap) == "Tap"
            )
            and names_attached_object(target)
            and kind in list_field(target, "type_filters")
        ):
            return True
    return False


def _functions_on_battlefield(unit: AbilityUnit) -> bool:
    """Whether an activated ability can be activated while its object is on the
    battlefield: no other :func:`activation_zone` (cycling, CR 702.29a, "functions
    only while the card with cycling is in a player's hand"), and not ninjutsu,
    which names no zone but "functions only while the card with ninjutsu is in a
    player's hand" (CR 702.49a). Phase's synthesized suspend unit is a special
    action, not an ability at all (CR 116.2f), and carries the hand zone too."""
    if activation_zone(unit.node) not in (None, "Battlefield"):
        return False
    return tag_of(getattr(unit.node, "cost", None)) != "NinjutsuFamily"


def activated_ability_units(
    tree: ConceptTree, *, include_mana: bool = True
) -> Iterator[AbilityUnit]:
    """The card's activated abilities ("[Cost]: [Effect.]", CR 602.1) that work on
    the battlefield (:func:`_functions_on_battlefield`) — what a copier of the
    object's abilities or a commander borrowing them can use. Loyalty abilities are
    activated abilities (CR 606.1) and Equip is one (CR 702.6a), so both stay in.
    ``include_mana=False`` leaves out mana abilities (CR 605.1a), the caller's
    choice: an ability copier can't copy one (Rings of Brighthearth: "if it isn't
    a mana ability"), while a borrowed mana ability is often the best tool."""
    for unit in tree.iter_units("ability"):
        if unit.kind != "Activated" or not _functions_on_battlefield(unit):
            continue
        if not include_mana and getattr(unit.node, "is_mana_ability", None) is True:
            continue
        yield unit


def limits_blockers_to_one(tree: ConceptTree) -> bool:
    """Whether the card says a creature "can't be blocked by more than one
    creature" — on itself (Charging Rhino) or granted (Full Steam Ahead's
    quoted grant). Beside menace ("can't be blocked except by two or more
    creatures", CR 702.111b) no block is legal: the restrictions are cumulative
    (CR 509.1b)."""
    for unit in tree.units:
        for sdef in unit.static_defs():
            if (
                static_mode_tag(sdef) == "CantBeBlockedByMoreThan"
                and static_mode_field(sdef, "max") == 1
            ):
                return True
        for _sdef, mod in iter_mod_sites(unit.node, deep=True):
            if (
                added_static_mode(mod) is not None
                and static_mode_tag(mod) == "CantBeBlockedByMoreThan"
                and static_mode_field(mod, "max") == 1
            ):
                return True
    return False


def _is_combat_damage_trigger(trig: object) -> bool:
    """Whether a trigger definition fires on combat damage ("whenever ~ deals
    combat damage"): a ``DamageDone`` event phase marks ``CombatOnly``."""
    return (
        isinstance(trig, TypedMirrorNode)
        and trigger_def_event(trig) == "deals_damage"
        and trigger_damage_kind(trig) == "CombatOnly"
    )


def has_combat_damage_trigger(tree: ConceptTree) -> bool:
    """Whether the card has, or grants (Sword of Fire and Ice's equipped creature
    trigger, a quoted grant), a combat-damage trigger — the trigger double strike
    fires twice, since a double striker deals combat damage in both combat damage
    steps (CR 702.4b)."""
    for unit in tree.units:
        if unit.origin == "trigger" and _is_combat_damage_trigger(unit.node):
            return True
        if any(
            _is_combat_damage_trigger(d) for d in iter_nested_trigger_defs(unit.node)
        ):
            return True
    return False


#: Every name :func:`trigger_kinds` gives (cut-check's ``--trigger-type`` choices).
TRIGGER_KINDS: tuple[str, ...] = (
    "upkeep",
    "attack",
    "combat-damage",
    "death",
    "etb",
    "endstep",
)
#: The step a "beginning of [step]" trigger fires at (:func:`trigger_phase`) → its
#: :func:`trigger_kinds` name.
_STEP_KINDS = {"Upkeep": "upkeep", "End": "endstep"}


def trigger_kinds(unit: AbilityUnit) -> tuple[str, ...]:
    """What a trigger unit fires on, in cut-check's words: an enters trigger
    (CR 603.6a, :data:`ENTERS_EVENTS`) is ``etb``, "enters or attacks" (Sun Titan)
    both ``etb`` and ``attack``; a dies trigger (CR 700.4: put into a graveyard from
    the battlefield) is ``death``; a combat-damage trigger ``combat-damage``; "at
    the beginning of [your / each] upkeep / end step" ``upkeep`` / ``endstep``."""
    event = unit.trigger_event
    out: list[str] = []
    if event in ENTERS_EVENTS:
        out.append("etb")
    if event in ("attacks", "entersorattacks"):
        out.append("attack")
    if event == "dies":
        out.append("death")
    if _is_combat_damage_trigger(unit.node):
        out.append("combat-damage")
    if event == "phase":
        step = _STEP_KINDS.get(trigger_phase(unit.node) or "")
        if step:
            out.append(step)
    return tuple(out)


def has_structural_legend_rule_off(tree: ConceptTree) -> bool:
    """CR 704.5j: a ``LegendRuleDoesntApply`` static mode phase types directly
    (Mirror Gallery, Mirror Box, Sakashima; the Cadric-style bounded forms too)."""
    return tree.has_static_mode("LegendRuleDoesntApply")


def bypasses_legend_rule(tree: ConceptTree) -> bool:
    """Whether the card gets around the legend rule (CR 704.5j) for a copy: a copy
    "except it isn't legendary" (Helm of the Host, Spark Double, Double Major — a
    ``RemoveSupertype`` of Legendary, which becomes part of the copiable values,
    CR 707.9b), or a static saying the legend rule doesn't apply
    (:func:`has_structural_legend_rule_off`)."""
    if has_structural_legend_rule_off(tree):
        return True
    return any(
        tag_of(n) == "RemoveSupertype" and getattr(n, "supertype", None) == "Legendary"
        for n in tree.iter_typed()
    )


def is_every_creature_type(tree: ConceptTree) -> bool:
    """Whether the card is every creature type by its own static ability:
    changeling ("This object is every creature type", CR 702.73a — phase expands
    the keyword to this static) or Mistform Ultimus's printed ability. A
    characteristic-defining ability, so it works in every zone (CR 604.3) — a
    changeling card in a graveyard is an Elf card too. The card itself only: the
    ``has_changeling`` and ``type_changers`` lanes also read grants of every
    creature type to other objects (Maskwood Nexus, Mirror Entity's ability)."""
    for unit in tree.iter_units("static"):
        for sdef, mod in iter_mod_sites(unit.node):
            if (
                tag_of(mod) == "AddAllCreatureTypes"
                and tag_of(getattr(sdef, "affected", None)) == "SelfRef"
            ):
                return True
    return False


# ── Costs you pay ─────────────────────────────────────────────────────────────
# One walk over the costs a unit's controller pays, each leaf with the kind of
# payment it is, shared by ``self_graveyard_fills`` (a discard or mill cost fills
# your graveyard), the discard lanes and ``keyword_resource_events``' energy
# payments. Each caller gates on the kind.

#: How a cost is paid: ``"activation"`` (an activated ability's cost, a granted
#: one's included); ``"additional"`` (a cost of casting a spell — its additional
#: or keyword cost, an alternative cost, or the extra cost of casting it from a
#: graveyard); ``"optional"`` (a "you may pay …" the effect offers: a ``PayCost``
#: effect, a ``MayCost`` replacement); ``"tax"`` (an ``unless_pay`` the effect
#: imposes to keep a permanent or a board: echo, CR 702.30a; cumulative upkeep,
#: CR 702.24a; Masticore's upkeep; "sacrifice it unless you discard a card" on
#: entering).
CostKind = Literal["activation", "additional", "optional", "tax"]
_OPTIONAL_COST_TAGS = frozenset({"PayCost", "MayCost"})


class PaidCost(NamedTuple):
    """One leaf (:func:`iter_cost_leaves`) of a cost the controller pays."""

    leaf: TypedMirrorNode
    how: CostKind


def controller_paid_cost_leaves(unit: AbilityUnit) -> tuple[PaidCost, ...]:
    """Every leaf of a cost the unit's controller pays, with how it is paid
    (:data:`CostKind`): the unit's own activation cost, a granted ability's
    cost, a spell's merged additional and keyword costs (``unit.costs``), a
    graveyard-cast or alternative casting cost, and an ``unless_pay`` /
    ``PayCost`` / ``MayCost`` whose ``payer`` is the controller or unnamed. A
    cost another player pays is skipped: its discard or mill is theirs. A leaf
    two routes reach keeps the first kind found (the unit's own activation cost
    is also among ``unit.costs``)."""
    nodes = tuple(unit.iter_typed())
    taxes = {id(getattr(n, "unless_pay", None)) for n in nodes} - {id(None)}
    out: dict[int, PaidCost] = {}
    # Nodes inside a cost already read: a ``Mana`` cost carries its own
    # ``cost`` field (the mana symbols), which is no second cost.
    inside: set[int] = set()

    def add(cost: object, how: CostKind) -> None:
        inside.update(map(id, iter_typed_nodes(cost)))
        for leaf in iter_cost_leaves(cost):
            out.setdefault(id(leaf), PaidCost(leaf, how))

    for n in nodes:
        if id(n) in inside:
            continue
        cost = getattr(n, "cost", MISSING)
        if not _present(cost) or tag_of(getattr(n, "payer", None)) not in (
            None,
            "Controller",
        ):
            continue
        if id(n) in taxes:
            add(cost, "tax")
        elif tag_of(n) in _OPTIONAL_COST_TAGS:
            add(cost, "optional")
        elif getattr(n, "kind", None) == "Activated":
            add(cost, "activation")
        else:
            add(cost, "additional")
    for c in unit.costs:
        add(c.node, "additional")
    return tuple(out.values())


def is_self_discard_cost(leaf: object, *, random: bool = True) -> bool:
    """Whether a cost leaf discards cards from your hand other than the card
    itself (CR 701.9a: a discarded card moves from its owner's hand to that
    player's graveyard). A ``self_ref`` "Discard this card" is left out: it is
    the card's own keyword cost (cycling, CR 702.29a; channel), read by those
    lanes. ``random=False`` also leaves out a random discard (CR 701.9b), which
    the player can't aim: an outlet or a graveyard fill wants the card you
    choose; a "whenever you discard" payoff fires either way."""
    return (
        tag_of(leaf) == "Discard"
        and not getattr(leaf, "self_ref", False)
        and (random or not discard_is_random(leaf))
    )


# ── keyword action events (one walk: counters, tokens, connive) ──────────────

#: The keyword ACTIONS whose own definition creates a creature token, by phase's
#: effect tag, with the token's subtype as the token-maker lane spells a subject:
#: amass (CR 701.47a, "create a 0/0 black [subtype] Army creature token" when you
#: control no Army; Army is the token's last subtype), endure (701.63a, "creates
#: an N/N white Spirit creature token unless they put N +1/+1 counters on that
#: permanent"), populate (701.36a, a copy of a creature token you control: no
#: subtype of its own). The +1/+1 side is :data:`KEYWORD_ACTION_COUNTER_KINDS`.
KEYWORD_ACTION_TOKEN_SUBTYPES: dict[str, str] = {
    "Amass": "Army",
    "Endure": "Spirit",
    "Populate": "",
}

#: The keyword ABILITIES whose own definition creates a creature token, read
#: where a card grants them: afterlife (CR 702.135a: "create N 1/1 white and
#: black Spirit creature tokens with flying") and mobilize (CR 702.181a: "create
#: N 1/1 red Warrior creature tokens"). phase expands a PRINTED one into its own
#: trigger and Token node (Ministrant of Obligation); a GRANTED one stays the
#: keyword on an ``AddKeyword`` / ``AddDynamicKeyword`` modification.
GRANTED_KEYWORD_TOKEN_SUBTYPES: dict[str, str] = {
    "Afterlife": "Spirit",
    "Mobilize": "Warrior",
}

#: Every keyword-action tag :func:`keyword_action_events` reads.
KEYWORD_ACTION_TAGS: frozenset[str] = frozenset(
    {*KEYWORD_ACTION_COUNTER_KINDS, *KEYWORD_ACTION_TOKEN_SUBTYPES}
)

_UNSET = object()

#: Every attribute a read memoizes on a node or tree beside its fields
#: (:func:`memo_on` and the walks that cache the same way) is named with this
#: prefix: a memo is a pure function of its object, recomputed on demand, so the
#: trees store pickles a tree without them (``_card_ir.tree_store``) — some are
#: keyed by the ``id()`` of the nodes they index, which a loaded copy doesn't share.
MEMO_ATTR_PREFIX = "_xw_"


def memo_on[T](obj: object, attr: str, fn: Callable[[Any], T]) -> T:
    """``fn(obj)``, computed once and kept on ``obj`` under ``attr`` (set through
    ``object.__setattr__``, so a frozen tree or node takes it too). A re-seeded
    tree is a new object, so a memo never goes stale. THE per-tree cache: a
    lane walk that several readers share keeps its result here."""
    if not attr.startswith(MEMO_ATTR_PREFIX):
        msg = f"memo attribute {attr!r} must start with {MEMO_ATTR_PREFIX!r}"
        raise ValueError(msg)
    cached = obj.__dict__.get(attr, _UNSET)
    if cached is _UNSET:
        cached = fn(obj)
        object.__setattr__(obj, attr, cached)
    return cached


class KeywordActionEvent(NamedTuple):
    """One keyword-action node on a card."""

    tag: str
    unit: AbilityUnit
    #: In the unit's own effect chain; ``False`` inside an ability it grants.
    own: bool
    #: :func:`effect_actor_scope`: the player who really performs the action
    #: when phase names them outside the node (``"opponents"`` for "each
    #: opponent amasses"), else ``None`` — the unit's controller.
    actor_scope: str | None

    @property
    def yours(self) -> bool:
        """Whether the unit's controller (or a player they choose) performs it."""
        return self.actor_scope != "opponents"


def keyword_action_events(tree: ConceptTree) -> tuple[KeywordActionEvent, ...]:
    """Every keyword action on the card (:data:`KEYWORD_ACTION_TAGS`), one event
    per node, in walk order; granted abilities included. Memoized on the tree.
    The counter, token and connive reads are projections of it."""
    return memo_on(tree, "_xw_keyword_action_events", _keyword_action_events)


def _keyword_action_events(tree: ConceptTree) -> tuple[KeywordActionEvent, ...]:
    typed = tree.has_typed(*KEYWORD_ACTION_TAGS)
    out: list[KeywordActionEvent] = []
    for unit in tree.units:
        own = {id(c.node) for c in unit.effects}
        for n in unit.iter_typed() if typed else ():
            tag = tag_of(n) or ""
            if tag in KEYWORD_ACTION_TAGS:
                out.append(
                    KeywordActionEvent(
                        tag, unit, id(n) in own, effect_actor_scope(unit, n)
                    )
                )
        out.extend(
            KeywordActionEvent(
                tag, unit, own=True, actor_scope=effect_actor_scope(unit, c.node)
            )
            for c, (tag,) in _recovered_reads(unit, "action")
        )
    return tuple(out)


def keyword_token_creations(
    tree: ConceptTree, *, granted: bool = False
) -> tuple[tuple[str, str], ...]:
    """``(keyword, token subtype)`` per keyword action you perform that creates
    a creature token (:data:`KEYWORD_ACTION_TOKEN_SUBTYPES`). ``granted`` adds
    each token-making keyword ability the card grants to a permanent that isn't
    an opponent's (:data:`GRANTED_KEYWORD_TOKEN_SUBTYPES` — Afterlife
    Insurance's "Creatures you control gain afterlife 1", Infantry Shield's
    "Equipped creature has … mobilize X"); the token goes to that permanent's
    controller (CR 111.2). A grant is read wherever it sits (a spell's one-shot
    ``GenericEffect`` static, a static, a granted body)."""
    out = [
        (e.tag, KEYWORD_ACTION_TOKEN_SUBTYPES[e.tag])
        for e in keyword_action_events(tree)
        if e.tag in KEYWORD_ACTION_TOKEN_SUBTYPES and e.yours
    ]
    if granted:
        for name in yours_granted_keywords(tree):
            subtype = GRANTED_KEYWORD_TOKEN_SUBTYPES.get(name)
            if subtype is not None:
                out.append((name, subtype))
    return tuple(out)


def yours_granted_keywords(tree: ConceptTree) -> Iterator[str]:
    """The name of each keyword the card grants to a permanent or card that isn't
    an opponent's, in phase's spelling (``"Mobilize"``, ``"Encore"``), one per
    ``AddKeyword`` / ``AddDynamicKeyword`` modification, wherever it sits (a
    spell's one-shot ``GenericEffect`` static, a static, a granted body)."""
    for unit in tree.units:
        for sdef, mod in iter_mod_sites(unit.node, deep=True):
            tag = tag_of(mod)
            if tag == "AddKeyword":
                name = mod_keyword_name(mod) or ""
            elif tag == "AddDynamicKeyword":
                name = getattr(mod, "kind", None) or ""
            else:
                continue
            if (
                name
                and filter_controller(getattr(sdef, "affected", None)) != "Opponent"
            ):
                yield name


# ── end keyword action events ────────────────────────────────────────────────


# ── end-step sacrifices and ending the turn (CR 603.7, 724.1) ────────────────

#: The keyword abilities whose definition sets up a one-shot "at the beginning of
#: the next end step" sacrifice or exile of what the keyword puts onto the
#: battlefield (normalised, :func:`normalised_keyword_name`): mobilize (CR
#: 702.181a), encore (702.141a), blitz (702.152a), unearth (702.84a). phase
#: expands a printed mobilize or unearth into its own delayed trigger; a granted
#: one, an encore and a blitz stay the keyword. Dash returns its permanent to
#: hand (702.109a) and myriad exiles its tokens at end of combat (702.116a):
#: neither is one.
END_STEP_SACRIFICE_KEYWORDS = frozenset({"mobilize", "encore", "blitz", "unearth"})


def _end_step_sacrifice_node(node: object) -> bool:
    """A ``CreateDelayedTrigger`` that fires at the beginning of the next end step
    (``AtNextPhase`` ``End``) and sacrifices or exiles a permanent, its own
    controller doing it: Saheeli, Radiant Creator's and Kiki-Jiki's token copies,
    Sneak Attack's creature, an unearthed card."""
    if tag_of(node) != "CreateDelayedTrigger":
        return False
    cond = getattr(node, "condition", None)
    if tag_of(cond) != "AtNextPhase" or getattr(cond, "phase", None) != "End":
        return False
    ability = getattr(node, "effect", None)
    if tag_of(getattr(ability, "player_scope", None)) in ("Opponent", "All"):
        return False
    for n in iter_typed_nodes(ability):
        tag = tag_of(n)
        if tag == "Sacrifice" or (
            tag == "ChangeZone"
            and getattr(n, "origin", None) == "Battlefield"
            and getattr(n, "destination", None) == "Exile"
        ):
            return True
    return False


def end_step_sacrifices(tree: ConceptTree) -> bool:
    """Whether the card makes or returns permanents of yours that a one-shot
    delayed trigger sacrifices or exiles at the beginning of the next end step
    (CR 603.7: an effect creates it; 603.7b: it triggers only once): its own
    delayed trigger (:func:`_end_step_sacrifice_node`), or a printed or granted
    keyword whose definition holds one (:data:`END_STEP_SACRIFICE_KEYWORDS` —
    Sliver Gravemother's encore, Infantry Shield's mobilize). Ending the turn
    while that trigger waits on the stack exiles it (CR 724.1b) and the
    permanent stays (Sundial of the Infinite). A trigger printed on the
    permanent ("At the beginning of the end step, sacrifice ~" — Ball
    Lightning) fires again every turn, so it is not one. Memoized on the tree."""
    return memo_on(tree, "_xw_end_step_sacrifices", _end_step_sacrifices)


def _end_step_sacrifices(tree: ConceptTree) -> bool:
    if any(
        normalised_keyword_name(k) in END_STEP_SACRIFICE_KEYWORDS
        for k in tree.card_keywords
    ):
        return True
    if tree.has_typed("CreateDelayedTrigger") and any(
        _end_step_sacrifice_node(n) for n in tree.iter_typed()
    ):
        return True
    return any(
        normalised_keyword_name(k) in END_STEP_SACRIFICE_KEYWORDS
        for k in yours_granted_keywords(tree)
    )


def at_instant_speed(tree: ConceptTree, unit: AbilityUnit | None) -> bool:
    """Whether ``unit`` can go on the stack while another player's spell or
    ability waits there — the ONE instant-speed read, which the job reads
    (removal's and protection's ``instant``) and :func:`instant_end_turn_unit`
    ask. An activated ability is, unless held to sorcery timing (CR 117.1b;
    "Activate only as a sorcery", CR 602.5d); any ability of an instant (CR
    117.1a) or of a card with flash (CR 702.8a: cast "any time you could cast an
    instant") is — its spell, and the enters trigger a flash body brings, since
    the body itself is cast in response. A triggered or static ability of a
    sorcery-speed permanent is not: it works, but nothing was chosen in
    response. ``None`` (an effect none of the card's own units carries: a granted
    one) reads the card's own speed."""
    if unit is not None and unit.kind == "Activated":
        restrictions = getattr(unit.node, "activation_restrictions", None)
        return not (
            isinstance(restrictions, list)
            and any(tag_of(r) == "AsSorcery" for r in restrictions)
        )
    return (
        tree.is_type("Instant")
        or "flash" in {normalised_keyword_name(k) for k in tree.card_keywords}
        or casts_as_though_flash(tree)
    )


def casts_as_though_flash(tree: ConceptTree) -> bool:
    """Whether the card's own casting options let you cast it as though it had
    flash (CR 702.8a: "any time you could cast an instant"), always or on a
    condition: Necromancy's "You may cast this spell as though it had flash",
    Crashing Tide's "This spell has flash as long as you control a Merfolk",
    Molten Exhale's behold for flash (``ConceptTree.card_flash_options``). A
    conditional flash counts, as a conditional keyword grant to a body does in
    :func:`keyword_bodies`."""
    return bool(tree.card_flash_options)


def instant_end_turn_unit(
    tree: ConceptTree, *, repeatable: bool = False
) -> AbilityUnit | None:
    """The ability that lets the card end the turn (CR 724.1) while an ability
    waits on the stack, or ``None``: an ``end_the_turn`` effect in an activated
    ability that isn't sorcery-timed (CR 117.1b, 602.5d — Sundial of the
    Infinite) or in an instant or flash spell (CR 117.1a, 702.8a — Time Stop). A
    sorcery (Day's Undoing) can only be cast with the stack empty (CR 307.1).
    ``repeatable`` keeps the activated abilities only, usable again each turn: a
    spell is gone once it resolves (CR 608.2n) or the turn it ends exiles it (CR
    724.1b). An activation limited to your own turn (Sundial's "Activate only
    during your turn") still counts: the end step it acts in is yours, where your
    own next-end-step triggers wait — on the stack (exiled, CR 724.1b) or not yet
    put there (they cease to exist, 724.1a)."""
    for unit in tree.units:
        if not any(c.concept == "end_the_turn" for c in unit.effects):
            continue
        if (
            unit.kind == "Activated" or (not repeatable and unit.kind == "Spell")
        ) and at_instant_speed(tree, unit):
            return unit
    return None


def ends_turn_at_instant_speed(tree: ConceptTree, *, repeatable: bool = False) -> bool:
    """Whether the card has an :func:`instant_end_turn_unit`."""
    return instant_end_turn_unit(tree, repeatable=repeatable) is not None


# ── keyword_resource_events (the energy / venture / foretell serve slice) ──────


class ResourceEvent(NamedTuple):
    """One place a card makes or uses a keyword resource
    (:func:`keyword_resource_events`): ``resource`` is ``"energy"``,
    ``"venture"`` or ``"foretell"``; ``side`` is ``"makers"`` or ``"matters"``.
    ``unit`` is the unit it sits in (``None`` for a printed keyword); the
    energy lane reads it to skip a payment that buys only mana."""

    resource: str
    side: str
    unit: AbilityUnit | None


#: Node tags that make or use a resource, wherever they sit under a unit (a
#: granted ability's included). ``GainEnergy`` gets you {E};
#: ``ExileWithEnergyCost`` lets you cast a card by paying {E} (Amped Raptor) —
#: CR 107.14: to pay {E}, a player removes one energy counter from themselves.
#: ``VentureIntoDungeon`` (CR 701.49a) and ``TakeTheInitiative`` (CR 726.2: taking
#: the initiative makes that player venture into Undercity) move a venture marker.
#: ``Foretold`` is the filter property naming foretold cards (CR 702.143c —
#: Niko Defies Destiny, Alrund).
_RESOURCE_NODE_TAGS: dict[str, tuple[str, str]] = {
    "GainEnergy": ("energy", "makers"),
    "ExileWithEnergyCost": ("energy", "matters"),
    "VentureIntoDungeon": ("venture", "makers"),
    "TakeTheInitiative": ("venture", "makers"),
    "Foretold": ("foretell", "matters"),
}
#: Trigger modes that watch a resource event of the trigger's controller (a
#: ``Controller`` ``valid_target``). ``DungeonCompleted``: "whenever you complete a
#: dungeon" (CR 309.7).
_RESOURCE_TRIGGER_MODES: dict[str, tuple[str, str]] = {
    "DungeonCompleted": ("venture", "matters"),
}
#: The counter kinds a ``CounterPlayerAddedAll`` trigger ("whenever you get one
#: or more {E}" — Territorial Gorger) watches that are a resource. Phase drops the
#: kind from the trigger; the overlay's ``player_counter_kind`` arm re-reads it
#: off the trigger's clause (CR 107.14: {E} is an energy counter).
_PLAYER_COUNTER_RESOURCES: dict[str, tuple[str, str]] = {
    "energy": ("energy", "matters"),
}
#: Condition tags a venture payoff is gated on: "if you've completed a dungeon"
#: (Gloom Stalker), "if you completed <a named dungeon>" (Acererak), "if you have
#: the initiative" (Passageway Seer).
_VENTURE_CONDITION_TAGS: frozenset[str] = frozenset(
    {"CompletedADungeon", "CompletedDungeon", "IsInitiative"}
)

_RESOURCE_EVENTS_CACHE_ATTR = "_xw_keyword_resource_events"


def keyword_resource_events(tree: ConceptTree) -> tuple[ResourceEvent, ...]:
    """Every place the card makes or uses energy, the dungeon or foretell: the
    node tags, trigger modes and conditions in the tables above, a
    room-ability doubler (a ``DoubleTriggers`` caused by entering a room —
    Hama Pashar; CR 309.4c), the printed foretell keyword (CR 702.143a) or a
    grant of it (Bohn, Beguiling Balladeer), and a ``PayEnergy`` leaf of a cost
    the controller pays (:func:`controller_paid_cost_leaves`, ``unless_pay``
    included: a deck must hold energy to pay Lathnu Hellion's or Rush of
    Inspiration's "unless you pay {E}{E}", so the card wants energy makers).
    The caller decides what a payment buys. Memoized on the tree."""
    return memo_on(tree, _RESOURCE_EVENTS_CACHE_ATTR, _keyword_resource_events)


def _keyword_resource_events(tree: ConceptTree) -> tuple[ResourceEvent, ...]:
    out: list[ResourceEvent] = []
    if any(normalised_keyword_name(kw) == "foretell" for kw in tree.card_keywords):
        out.append(ResourceEvent("foretell", "makers", None))
    for unit in tree.units:
        out.extend(
            ResourceEvent(resource, side, unit)
            for _c, (resource, side) in _recovered_reads(unit, "resource")
        )
        for n in unit.iter_typed():
            tag = tag_of(n) or ""
            if tag in _RESOURCE_NODE_TAGS:
                out.append(ResourceEvent(*_RESOURCE_NODE_TAGS[tag], unit))
            elif tag == "AddKeyword" and mod_keyword_name(n) == "Foretell":
                out.append(ResourceEvent("foretell", "makers", unit))
            mode = getattr(n, "mode", None)
            if (
                isinstance(mode, str)
                and tag_of(getattr(n, "valid_target", None)) == "Controller"
            ):
                kind = unit.corrected(n, "counter_kind")
                if mode in _RESOURCE_TRIGGER_MODES:
                    out.append(ResourceEvent(*_RESOURCE_TRIGGER_MODES[mode], unit))
                elif (
                    mode == "CounterPlayerAddedAll"
                    and isinstance(kind, str)
                    and kind in _PLAYER_COUNTER_RESOURCES
                ):
                    out.append(ResourceEvent(*_PLAYER_COUNTER_RESOURCES[kind], unit))
            cause = double_triggers_cause(n)
            if cause is not None and cause[0] == "RoomEntered":
                out.append(ResourceEvent("venture", "matters", unit))
        if any(
            tag_of(leaf) == "PayEnergy"
            for leaf, _how in controller_paid_cost_leaves(unit)
        ):
            out.append(ResourceEvent("energy", "matters", unit))
        if _VENTURE_CONDITION_TAGS.intersection(
            _walk_unit_conditions(unit.node, 0, set())
        ):
            out.append(ResourceEvent("venture", "matters", unit))
    return tuple(out)


# ── end keyword_resource_events ──────────────────────────────────────────────


# ── answers_its_target / controller_side ────────────────────────────────────


def answers_its_target(node: TypedMirrorNode) -> bool:
    """Whether effect ``node`` answers the object its filter names: counters it
    (CR 701.6a — cancels it, removing it from the stack), destroys it (CR
    701.8a), or exiles it (a ``ChangeZone`` / ``ChangeZoneAll`` whose
    destination is Exile — :func:`change_zone_dirs`).

    The filter on such an effect describes what the card removes, not what it
    rewards: "Counter target colorless spell" (Ceremonious Rejection) is
    colorless hate, and "exile target player's graveyard" (Bojuka Bog) is
    graveyard hate. A lane that reads a filter as a build-around asks this
    first, and reads the filter's controller for the exception (exiling your
    own permanent is a blink, not an answer)."""
    tag = tag_of(node)
    if tag in ("Counter", "Destroy", "DestroyAll"):
        return True
    if tag in ("ChangeZone", "ChangeZoneAll"):
        return change_zone_dirs(node)[1] == "Exile"
    return False


ControllerSide = Literal["you", "opponents", "chosen"]

#: The controller / owner tags naming the opponents' side: the opponent actor
#: tags, a target opponent, and the players :data:`_CHOOSER_ACTORS` reads as an
#: opponent (a defending player, CR 506.2).
_OPPONENT_SIDE_TAGS: frozenset[str] = (
    OPPONENT_ACTOR_TAGS
    | {"TargetOpponent"}
    | {tag for tag, side in _CHOOSER_ACTORS.items() if side == "Opponent"}
)
#: The tags naming a player the card picks out, who may be you or an opponent:
#: a target player, a chosen player (now, or as the source entered), a
#: target's controller or owner.
_CHOSEN_SIDE_TAGS: frozenset[str] = frozenset(
    {"TargetPlayer", "SourceChosenPlayer"}
) | {tag for tag, side in _CHOOSER_ACTORS.items() if side == CHOSEN_PLAYER_SCOPE}


def controller_side(tag: str | None) -> ControllerSide | None:
    """The side a controller or owner tag names: ``"you"``, ``"opponents"``
    (an opponent, each opponent, a target opponent, the defending player), or
    ``"chosen"`` (a target / chosen player, a target's controller or owner —
    either side). ``None`` for no tag, or one this read can't place (``Any``,
    ``ScopedPlayer``, a triggering player)."""
    if tag == "You":
        return "you"
    if tag in _OPPONENT_SIDE_TAGS:
        return "opponents"
    if tag in _CHOSEN_SIDE_TAGS:
        return "chosen"
    return None


def filter_controller_side(filt: object) -> ControllerSide | None:
    """:func:`controller_side` of a filter's controller
    (:func:`filter_controller`) — the one read for "is this filter an
    opponent's?", so a ``DefendingPlayer`` filter never reads as yours."""
    return controller_side(filter_controller(filt))


def its_controllers(effect: object) -> bool:
    """Whether an instruction's own actor is the controller of the object the
    ability names ("Its controller may exile it": phase's ``actor`` of
    ``ParentTargetController``, under a ``Player`` variant)."""
    actor = getattr(effect, "actor", None)
    while isinstance(actor, MirrorVariant):
        actor = actor.inner
    return tag_of(actor) == "ParentTargetController"


def opponent_chose_before(unit: AbilityUnit, node: object) -> bool:
    """Whether an instruction of ``unit`` before ``node`` is a choice of
    permanents an opponent controls ("Target opponent chooses any number of
    creatures they control" — Oracle en-Vec: phase's ``TargetOnly`` of a
    filter an opponent controls) or names a target opponent's."""
    for cnode in unit.effects:
        if cnode.node is node:
            return False
        target = getattr(cnode.node, "target", None)
        if (
            tag_of(cnode.node) == "TargetOnly"
            and filter_controller_side(target) == "opponents"
        ) or filter_controller(target) == "TargetOpponent":
            return True
    return False


def picked_by_an_opponent(unit: AbilityUnit, cnode: ConceptNode) -> bool:
    """Whether a clause phase left unparsed (``Unimplemented``) reaches each of
    the permanents an opponent chose earlier in the ability (the recovery
    stage's ``Mass`` subject after :func:`opponent_chose_before`), and is no
    sacrifice of theirs: "Target opponent chooses any number of creatures they
    control. (...) destroy each of the chosen creatures that didn't attack
    this turn." (Oracle en-Vec). That opponent picks which of theirs it
    reaches, and may pick none: whether it happens is their decision."""
    return (
        tag_of(cnode.node) == "Unimplemented"
        and "Mass" in cnode.subject
        and cnode.concept != "sacrifice"
        and opponent_chose_before(unit, cnode.node)
    )


def triggering_player_side(unit: AbilityUnit) -> ControllerSide | None:
    """The side of a trigger's "that player" (phase's ``TriggeringPlayer``):
    the player the trigger watches, read off its ``valid_target``
    (:func:`trigger_scope`). "Whenever an opponent loses life, that player
    mills that many cards" (Mindcrank) and "Whenever an opponent casts a
    spell, that player creates a Blood token" (Bloodvial Purveyor) name an
    opponent; ``None`` when the unit isn't a trigger that names its player."""
    if unit.origin != "trigger" or not _present(
        getattr(unit.node, "valid_target", MISSING)
    ):
        return None
    scope = trigger_scope(unit.node)
    return scope if scope in ("you", "opponents") else None


class StepPlayer(NamedTuple):
    """The player whose step a step trigger watches (:func:`step_player`)."""

    #: ``you``, ``opponents`` or ``chosen`` (a player the card's controller
    #: picks: the player an "Enchant player" Aura is put on, the controller of
    #: the creature an "Enchant creature" Aura is put on, CR 303.4a).
    side: ControllerSide
    #: Whether it is ONE player's step, once a round ("enchanted player's
    #: upkeep"), rather than each such player's ("each other player's draw
    #: step").
    one: bool


def step_player(tree: ConceptTree, unit: AbilityUnit) -> StepPlayer | None:
    """The player whose step a step trigger watches, where phase's
    ``valid_target`` names one player or every other player; ``None`` for any
    other unit (no ``valid_target``, or ``Player``: every player's step —
    Asylum Visitor, Howling Mine).

    A step is part of every turn (CR 500.1: "Each of these phases takes place
    every turn"), and a turn is its active player's (CR 102.1: "The active
    player is the player whose turn it is"), so "enchanted player's upkeep"
    is the upkeep of that one player's turn: once a round. Its "that player"
    is that player, whoever controls the Aura (CR 303.4e: "An Aura's
    controller is separate from the enchanted object's controller or the
    enchanted player; the two need not be the same"). Whose: an Aura's
    printed enchant restriction ("Enchant opponent" — Tenuous Truce; "Enchant
    creature you control"), an Equipment's creature yours, the card's own
    choice of an opponent (Black Vise's "As this artifact enters, choose an
    opponent"), else a player the controller picks (``chosen``: "Enchant
    player", "Enchant creature"). "Each other player's draw step" (Well of
    Ideas: ``PlayerMatching`` of every player but you) is each opponent's."""
    if unit.origin != "trigger" or unit.trigger_event != "phase":
        return None
    watched = getattr(unit.node, "valid_target", None)
    tag = tag_of(watched)
    if tag == "PlayerMatching":
        player = getattr(watched, "player", None)
        if (
            tag_of(player) == "AllExcept"
            and tag_of(getattr(player, "exclude", None)) == "Controller"
        ):
            return StepPlayer("opponents", one=False)
        return None
    if tag not in _NAMED_STEP_PLAYERS:
        return None
    if tag == "SourceChosenPlayer":
        opponent = any(chooses(n, "Opponent") for n in tree.iter_typed())
        return StepPlayer("opponents" if opponent else "chosen", one=True)
    if "Equipment" in tree.card_subtypes:
        return StepPlayer("you", one=True)
    return StepPlayer(
        filter_controller_side(tree.card_enchant_filter) or "chosen", one=True
    )


def every_players_step(tree: ConceptTree, unit: AbilityUnit) -> bool:
    """Whether ``unit`` is a step trigger that goes off on every player's
    turn ("At the beginning of each player's upkeep" — Fraying Line, The
    Abyss): a phase trigger with no turn constraint whose ``valid_target``
    names no one player (:func:`step_player` ``None``), the trigger
    ``links.deaths`` writes ``turns`` ``"each"`` for. Each of those steps is
    its active player's ("The active player is the player whose turn it
    is", CR 102.1), so the step's player is the controller on their own turn
    and another player on each other turn."""
    return (
        unit.origin == "trigger"
        and unit.trigger_event == "phase"
        and getattr(unit.node, "constraint", None) is None
        and step_player(tree, unit) is None
    )


#: The derived trigger events of an attack, whose "that player" is the attacking
#: player: "Whenever a player attacks one of your opponents, … that attacking
#: player draws a card" (Breena, the Demagogue); "Whenever one or more creatures
#: an opponent controls attack you and aren't blocked, that player draws three
#: cards" (Coveted Jewel).
_ATTACKER_EVENTS: frozenset[str] = frozenset({"attacks", "youattackunblocked"})


#: Trigger events done to a player rather than by them: a player dealt damage
#: (Shocker's "that player") is whoever was hit, not whoever acts.
_DONE_TO_A_PLAYER: frozenset[str] = frozenset({"deals_damage", "damage_received"})


def _watched_object_side(unit: AbilityUnit) -> str:
    """The side of the object a trigger watches, other than the card itself
    ("that creature's controller": Fecundity's dying creature, Edric's
    attacker, Nessian Boar's blocker): an object ``valid_target``, else the
    ``valid_source``, else the ``valid_card``; its filter's side, ``any``
    where it names none; the card itself is yours."""
    target = getattr(unit.node, "valid_target", MISSING)
    names = ("valid_source", "valid_card")
    if tag_of(target) == "Typed" and getattr(target, "type_filters", None):
        names = ("valid_target", *names)
    for name in names:
        watched = getattr(unit.node, name, MISSING)
        if not _present(watched) or tag_of(watched) == "SelfRef":
            continue
        side = filter_controller_side(watched)
        return side if side in ("you", "opponents") else "any"
    return "you"


#: The public name of :func:`_watched_object_side`, read by the terms record
#: for whose an object a trigger's "it" names is (``links.terms``: a resolving
#: option that gives up the watched object of yours).
watched_object_side = _watched_object_side


def _names_the_watched_object(unit: AbilityUnit, node: object) -> bool:
    """Whether no instruction of a trigger's chain before ``node`` names an
    object, so an object ``node`` names by its controller ("its controller",
    "that creature's controller") can only be the object the trigger watches
    (Gix, Yawgmoth Praetor's "its controller may pay 1 life. If they do, they
    draw a card": a payment first)."""
    if unit.origin != "trigger":
        return False
    body = getattr(unit.node, "execute", None)
    while isinstance(body, TypedMirrorNode):
        effect = getattr(body, "effect", None)
        if effect is node:
            return True
        if tag_of(getattr(effect, "target", None)) in (
            "Typed",
            "Or",
            "And",
            "ParentTarget",
        ):
            # an earlier instruction names an object "its controller" may mean
            return False
        body = getattr(body, "sub_ability", None)
    return False


def names_no_watched_object(unit: AbilityUnit, node: object) -> bool:
    """Whether a trigger's instruction names by its controller ("its
    controller", "that player": phase's ``ParentTargetController``) an object
    neither an earlier instruction nor the trigger's own filters name: no
    instruction before it names an object (:func:`_names_the_watched_object`)
    and the trigger watches no object but the card itself (the fields
    :func:`_watched_object_side` reads, each absent or ``SelfRef``). On an
    Aura that object is the permanent it is attached to (CR 303.4: "An Aura
    enters the battlefield attached to an object or player"): Strangling
    Grasp's "At the beginning of your upkeep, enchanted permanent's
    controller sacrifices a nonland permanent of their choice"."""
    if not _names_the_watched_object(unit, node):
        return False
    target = getattr(unit.node, "valid_target", MISSING)
    names = ["valid_source", "valid_card"]
    if tag_of(target) == "Typed" and getattr(target, "type_filters", None):
        names.append("valid_target")
    return not any(
        _present(watched := getattr(unit.node, name, MISSING))
        and tag_of(watched) != "SelfRef"
        for name in names
    )


def _every_players_step(unit: AbilityUnit) -> bool:
    """Whether a step trigger watches every player's step: phase writes "at
    the beginning of each player's upkeep" as ``valid_target: Player``, where
    :func:`step_player` reads no one player (Asylum Visitor, Howling Mine).
    Each phase "takes place every turn" (CR 500.1) and "The active player is
    the player whose turn it is" (CR 102.1), so the step's "that player" is
    whichever player's turn it is: any player."""
    return (
        unit.trigger_event == "phase"
        and tag_of(getattr(unit.node, "valid_target", None)) == "Player"
    )


def attacking_player_side(unit: AbilityUnit) -> str | None:
    """The side of the player who controls the attacking creature a trigger
    is about, ``None`` where none says: on an attack, the attacking player
    (:func:`triggering_actor_side`); on a creature becoming blocked, which
    only an attacking creature does (CR 509.1h: "An attacking creature with
    one or more creatures declared as blockers for it becomes a blocked
    creature"), the controller of the creature the trigger watches
    (``valid_card``: the card itself is yours — Rakdos Roustabout). The
    player or planeswalker that creature attacks is then the defending
    player's (CR 506.2, 508.1b). Read by the life links alone."""
    if unit.origin == "trigger" and unit.trigger_event == "becomes_blocked":
        card = getattr(unit.node, "valid_card", MISSING)
        if tag_of(card) == "SelfRef":
            return "you"
        if _present(card):
            side = filter_controller_side(card)
            return side if side in ("you", "opponents") else None
        return None
    return triggering_actor_side(unit)


def triggering_actor_side(unit: AbilityUnit) -> str | None:
    """The side of a trigger's "that player" (phase's ``TriggeringPlayer``),
    read off the trigger's own filters, ``None`` where none says.

    On an attack it is the attacking player: the trigger's ``valid_source``
    player ("Whenever a player attacks one of your opponents" — Breena, the
    Demagogue: any player), else the controller of the attacking creatures it
    watches (``valid_card``: "creatures an opponent controls" — Coveted Jewel;
    the card itself is yours), else, for phase's ``YouAttack`` mode, the
    attacking player its ``valid_target`` names ("Whenever another player
    attacks" — Firemane Commando: an opponent). On any other event it is the
    watched player (:func:`triggering_player_side`), or any player where the
    trigger watches "a player" doing it ("Whenever a player casts …").

    What it adds that :func:`effect_player_reach` cannot give: that read
    stops at ``"scoped"`` for a trigger's "that player" and leaves the caller
    to resolve it against the trigger, which for an attack is the attacker,
    not the attacked player :func:`triggering_player_side` reads (Coveted
    Jewel's "that player draws three cards" is the attacking opponent).
    ``"you"``, ``"opponents"``, ``"any"`` (a player of either side), or
    ``None``."""
    if unit.origin != "trigger":
        return None
    if unit.trigger_event not in _ATTACKER_EVENTS:
        side = triggering_player_side(unit)
        watched = getattr(unit.node, "valid_target", MISSING)
        if (
            side is None
            and unit.trigger_event not in _DONE_TO_A_PLAYER
            and (
                not _present(watched)
                or _scope_from_player_node(watched) == "each"
                or _every_players_step(unit)
            )
        ):
            # a player's own act, whoever acts: phase writes "you" as
            # ``valid_target: Controller`` (Beast Whisperer) and "an opponent"
            # as ``Opponent`` (Rhystic Study), so a trigger with no
            # ``valid_target`` watches any player ("Whenever a player plays a
            # land, that player draws a card" — Horn of Greed); and every
            # player's step is any player's turn (:func:`_every_players_step`)
            return "any"
        return side
    source = getattr(unit.node, "valid_source", MISSING)
    if _present(source):
        if tag_of(source) in ("Player", "Any"):
            return "any"
        side = filter_controller_side(source)
        return side if side in ("you", "opponents") else None
    card = getattr(unit.node, "valid_card", MISSING)
    if _present(card):
        if tag_of(card) == "SelfRef":
            return "you"
        side = filter_controller_side(card)
        return side if side in ("you", "opponents") else "any"
    watched = getattr(unit.node, "valid_target", MISSING)
    if getattr(unit.node, "mode", None) == "YouAttack" and _present(watched):
        scope = _scope_from_player_node(watched)
        return {"you": "you", "opponents": "opponents"}.get(scope or "")
    return None


class InstructionPlayer(NamedTuple):
    """The player an instruction's player slot names (:func:`instruction_player`)."""

    #: ``you``; ``each`` (every player); ``opponents`` (only other players);
    #: ``chosen`` (a player the ability's controller picks — a target player);
    #: ``object_controller`` (the controller or owner of an object the ability
    #: names — a countered spell's, a destroyed creature's); ``any`` (a player
    #: the parse names with no side).
    side: str
    #: Whether another player decides it ("target opponent may have you draw a
    #: card" — Palantír of Orthanc).
    opponent_decides: bool = False
    #: Whether one opponent acts beside you ("You and target opponent each draw
    #: a card" — Loran of the Third Path).
    with_opponent: bool = False


#: Player-slot tags naming you.
_YOU_SLOT_TAGS: frozenset[str | None] = frozenset(
    {None, "Controller", "You", "AbilityController", "OriginalController", "Owner"}
)
#: Player-slot tags naming a player the controller picks.
_CHOSEN_SLOT_TAGS: frozenset[str] = frozenset(
    {"Player", "TargetPlayer", "DeclaredPlayer"}
)
#: Player-slot tags (and wrapper actors) naming the controller or owner of an
#: object the ability names.
OBJECT_CONTROLLER_TAGS: frozenset[str] = frozenset(
    {
        "ParentTargetController",
        "ParentTargetOwner",
        "ParentObjectTargetController",
        "TriggeringSourceController",
        "PostReplacementSourceController",
        "ObjectOwner",
    }
)
_OPPONENT_SLOT_TAGS: frozenset[str] = frozenset(
    {*OPPONENT_ACTOR_TAGS, "DefendingPlayer"}
)
_EVERY_PLAYER_TAGS: frozenset[str] = frozenset({"All", *_EACH_ACTOR_TAGS})


# player_scope actor tags that are NOT the ability's controller (an edict makes
# someone ELSE sacrifice; the controller never does). CR 701.21a: "A player can't
# sacrifice ... something that's a permanent they don't control."
# ``CHOSEN_PLAYER_SCOPE`` is a player the card picks out — the actor
# ``effect_owner_player_scope`` reads off a vote's "each player who chose X" or a
# villainous choice's "that player" (Damocles Base), an edict on whom lands on an
# opponent like a "target player sacrifices" filter. (Friend-or-foe's foes read
# ``Opponent``, its friends you.)
_EDICT_ACTORS: frozenset[str] = frozenset(
    {
        *OPPONENT_ACTOR_TAGS,
        "All",
        "EachPlayer",
        "Each",
        CHOSEN_PLAYER_SCOPE,
        YOU_AND_OPPONENT_SCOPE,
    }
)


def _edict_scope(owner_tag: str | None) -> str:
    """An edict actor tag → lane scope (CR 701.21a). An opponent actor → opponents; a
    symmetric each-player actor → each (mirrors ``_ir_scope`` opp/each); a player
    the card picks out → opponents, like a ``TargetPlayer`` controller."""
    if owner_tag in OPPONENT_ACTOR_TAGS or owner_tag in (
        CHOSEN_PLAYER_SCOPE,
        YOU_AND_OPPONENT_SCOPE,  # "You and that player each sacrifice"
    ):
        return "opponents"
    return "each"


def _sac_actor_scope(
    node: TypedMirrorNode, unit: AbilityUnit | None = None, *, rules: bool = False
) -> str | None:
    """The edict scope of a ``Sacrifice`` effect from its sacrificed filter's
    CONTROLLER (CR 701.21a — a player only sacrifices a permanent THEY control, so the
    controller IS the forced actor). An opponent / target-player controller →
    opponents; an each/all-player controller → each; a ``ScopedPlayer`` ("that player
    sacrifices") resolves by the trigger's turn constraint
    (:func:`scoped_player_scope`) so a symmetric each-player upkeep edict (Braids,
    Smokestack) scopes /each, not /opponents; a ``You`` controller (a you-sac outlet —
    Mycoloth) or none (an unscoped/bare-self sac) → ``None`` (not an edict via this
    arm).

    b3 recall — two more forced-actor controllers, both gated on a TRIGGER origin
    (the adjudicated "trigger-wrapped true edict" the direct opp/each arm misses):
    ``DefendingPlayer`` (Annihilator N — CR 702.86a, the defending player
    sacrifices N permanents of their choice: Breaker of Creation, Artisan of
    Kozilek) → opponents; ``ParentTargetController`` ("that [dying creature]'s
    controller sacrifices …" — Burning Sands) → each, matching the live IR scope
    (symmetric across whoever's permanent left). The trigger gate excludes an
    activated/spell OPTIONAL "may sacrifice a land" downside (Chain of Vapor —
    ParentTargetController, an optional bounce rider, not an edict)."""
    if rules and unit is not None and tag_of(effect_filter(node)) == "TrackedSet":
        source = _tracked_set_source(unit, node)
        if source is not None:
            return _tracked_set_actor(unit, source)
    ctrl = filter_controller(effect_filter(node))
    if ctrl == "ScopedPlayer":
        # a villainous choice's "They sacrifice …" names the facing player
        # (Damocles Base; Midnight Crusader Shuttle's defending player).
        facing = effect_facing_player(getattr(unit, "node", None), node)
        if facing is not None:
            return _edict_scope(facing)
        if rules:
            if unit is None or unit.origin != "trigger":
                return targeted_players(unit)
            if trigger_scope(unit.node) == "opponents":
                # "Whenever an opponent searches their library, that player
                # sacrifices …" (Ob Nixilis, Unshackled)
                return "opponents"
        return scoped_player_scope(unit)
    # phase v0.86.0: "target opponent" is its own ``TargetOpponent`` tag (283 → 285
    # TargetPlayer, 38 → 83 TargetOpponent across the card-data) — the same forced
    # actor as before, one tag narrower.
    if rules and ctrl == "TargetPlayer":
        return TARGETED_PLAYERS  # a target player can be you
    if ctrl in (
        "Opponent",
        "Opponents",
        "EachOpponent",
        "TargetPlayer",
        "TargetOpponent",
        # "that player … then sacrifices" after an effect aimed at them (Nicol
        # Bolas, Planeswalker's "that player … discards seven cards, then
        # sacrifices seven permanents"): phase v0.131.0 names the player on
        # the sacrificed filter.
        "DeclaredPlayer",
    ):
        return "opponents"
    if ctrl == "ChosenPlayer":
        # "Choose an opponent. That player sacrifices a creature of their
        # choice" (Myrkul's Edict's d20 row, the one Commander-legal card that
        # names a chosen player on a sacrificed filter, phase v0.133.0): the
        # chosen opponent's own creature (CR 701.21a). A card that let you
        # choose any player would need the choice's own filter read here.
        return "opponents"
    if ctrl in ("All", "EachPlayer", "Each"):
        return "each"
    if unit is not None and getattr(unit, "origin", None) == "trigger":
        if ctrl == "DefendingPlayer":
            return "opponents"
        if ctrl in ("ParentTargetController", "EventTargetController"):
            if (
                rules
                and ctrl == "ParentTargetController"
                and (_parent_is_an_opponents_watched_object(unit, node))
            ):
                # "Whenever a source an opponent controls deals damage to you,
                # that player sacrifices a permanent of their choice" (Michiko
                # Konda, Truth Seeker): the source's controller, an opponent
                return "opponents"
            return "each"
    elif unit is not None and ctrl == "ParentTargetController":
        # A spell's or ability's "its controller sacrifices" — the controller of
        # what it acted on (Feast of Worms' destroyed land, Liliana of the Veil's
        # piles) — unless they MAY (Chain of Vapor's bounce rider). A "for each
        # creature, its controller" loop is every player (Fade Away's ruling:
        # "each player counts up the number of creatures they control").
        if effect_owner_optional(unit.node, node):
            return None
        loops = getattr(unit.node, "repeat_for", MISSING) not in (MISSING, None)
        if loops:
            return "each"
        # the controller of what it acted on, who can be you (Liliana of the
        # Veil's "Separate all permanents target player controls")
        return TARGETED_PLAYERS if rules else "opponents"
    return None


def _tracked_set_source(
    unit: AbilityUnit, node: TypedMirrorNode
) -> TypedMirrorNode | None:
    """The instruction just before a sacrifice of "those" objects (phase's
    ``TrackedSet``) where it names them by a player of its own: a choice of
    targets or a sacrifice (:func:`_tracked_set_actor`); ``None`` for any
    other (a token made, a creature returned or pumped: Thatcher Revolt, Wake
    the Dead), read by the sacrificed filter as before."""
    prev = None
    for cnode in unit.effects:
        if cnode.node is node:
            break
        prev = cnode.node
    if isinstance(prev, TypedMirrorNode) and tag_of(prev) in (
        "TargetOnly",
        "Sacrifice",
    ):
        return prev
    return None


def _tracked_set_actor(unit: AbilityUnit, source: TypedMirrorNode) -> str | None:
    """Who sacrifices "those" objects that ``source``, the instruction just
    before the sacrifice (:func:`_tracked_set_source`), named: their
    controller (CR 701.21a: "A player can't sacrifice ... something that's a
    permanent they don't control"). A choice of targets names the targets'
    controller, any player's where its filter names none
    (:data:`TARGETED_PLAYERS`: "Choose two target creatures controlled by the
    same player. That player sacrifices one of them of their choice" —
    Incriminate; CR 115.1: targets are chosen as the spell is put on the
    stack); a sacrifice names its own sacrificer ("Target opponent sacrifices
    a creature ... that player sacrifices two of those creatures of their
    choice instead" — Gideon's Triumph)."""
    if tag_of(source) == "Sacrifice":
        return sacrifice_actor(unit, source, rules=True)
    chosen = effect_filter(source)
    if tag_of(chosen) in OBJECT_FILTER_TAGS and not filter_controller(chosen):
        return TARGETED_PLAYERS
    return _sac_actor_scope(source, unit, rules=True)


def _parent_is_an_opponents_watched_object(
    unit: AbilityUnit, node: TypedMirrorNode
) -> bool:
    """Whether the object a trigger's sacrifice names by its controller
    (phase's ``ParentTargetController``: "that player", "its controller") is
    the object the trigger watches, given to an opponent by the trigger's
    filter. No instruction before it names an object
    (:func:`_names_the_watched_object`; the ability has no target of its
    own), so its parent is the watched object, and that object's filter
    names an opponent's (:func:`_watched_object_side`, the read
    :func:`instruction_player` resolves the same player by): Michiko Konda,
    Truth Seeker's "a source an opponent controls". A watched object whose
    filter names no controller stays every player's ("Whenever a creature
    dies, that creature's controller sacrifices a land" — Burning Sands;
    "Whenever a source deals damage to this creature" — Phyrexian
    Obliterator), and so does a trigger that watches no object but the card
    (Lava Runner's "that spell or ability's controller"), which
    :func:`_watched_object_side` reads as yours by default."""
    return (
        _names_the_watched_object(unit, node)
        and _watched_object_side(unit) == "opponents"
    )


#: :func:`sacrificing_side`'s actor for a player the ability targets or picks
#: who can be you: "target player sacrifices", "any number of target players
#: each … sacrifice", the controller of a permanent the ability targeted.
TARGETED_PLAYERS = "targeted"


def targeted_players(unit: AbilityUnit | None) -> str:
    """Who a spell's or activated ability's "that player" is: the players it
    targets. Only opponents when every player head it chooses is an opponent
    ("Any number of target opponents each sacrifice …" — Will of the Abzan;
    "Target opponent exiles a creature they control" — Strategic Betrayal,
    read by ``links.deaths``), else :data:`TARGETED_PLAYERS` ("Any number of
    target players each lose 2 life and sacrifice …" — Priest of Forgotten
    Gods)."""
    chosen = {
        filter_controller(getattr(c.node, "target", None), unit)
        for c in (unit.effects if unit is not None else ())
        if tag_of(c.node) == "TargetOnly"
    }
    return "opponents" if chosen == {"Opponent"} else TARGETED_PLAYERS


def targets_a_player(unit: AbilityUnit) -> bool:
    """Whether an ability targets a player who can be an opponent (CR 115.1;
    CR 700.13 counts such a target toward a crime), the walk
    :func:`targeted_players` reads for whom, over every instruction of the
    unit: a target naming a player (:func:`names_a_targeted_player`: "Target
    opponent exiles a creature they control" — Strategic Betrayal; "deals 5
    damage to target player or planeswalker" — Lava Axe; a shared damage
    recipient's, "each Dragon creature you control deals damage equal to its
    power to target player or planeswalker" — Sarkhan the Mad), or an object
    a targeted player controls (:data:`TARGETED_PLAYER_CONTROLLERS`: "Target
    player sacrifices a creature" — Diabolic Edict; "Target opponent chooses
    a creature they control" — Imperial Edict). Never "any target" (``Any``)
    nor the controller of a targeted object ("that creature's controller").

    A player the instruction names is a target only as the instruction's own
    structure makes it one (CR 115.10a: "Unless that object or player is
    identified by the word 'target' … it's not a target"), so none of these
    is:

    * the player a "for each opponent" body is on, whose permanent is the
      target (:func:`effect_owner_targets_per_opponent`: "for each opponent,
      exile up to one target creature that player controls" — Haytham
      Kenway; phase's ``TargetPlayer`` there is the loop's opponent);
    * "that permanent or player" after "Choose any target" (a ``Player`` arm
      beside the back reference to that target: Blast of Genius), the earlier
      "any target" (CR 115.4), which this fact never counts;
    * the player who takes an option the instruction offers any player or
      opponent (:func:`effect_offered_to`: "any opponent may have it deal 4
      damage to them" — Vexing Devil; "Any player may have ~ deal 6 damage
      to them" — Breaking Point);
    * a player the ability chooses without targeting (phase's
      ``ChosenPlayer``, :func:`names_a_targeted_player`: "choose an opponent
      at random" — Vial Smasher the Fierce; "an opponent draws a card" —
      Baleful Mastery);
    * the player a trigger's damage was dealt to
      (:func:`_names_the_damaged_player`: "Whenever an instant or sorcery
      spell you control deals damage to an opponent, ~ deals that much damage
      to target creature that player controls" — Satyr Firedancer)."""
    root = unit.node
    damaged_player = _names_the_damaged_player(unit)
    for c in unit.effects:
        node = c.node
        target = (
            damage_recipient(node)
            if tag_of(node) == "EachSourceDealsDamage"
            else getattr(node, "target", None)
        )
        arms = or_arms(target)
        if effect_offered_to(root, node) is None and any(
            names_a_targeted_player(arm) and not _that_permanent_or_player(arm, arms)
            for arm in arms
        ):
            return True
        if (
            not damaged_player
            and not effect_owner_targets_per_opponent(root, node)
            and any(
                filter_controller(arm, unit) in TARGETED_PLAYER_CONTROLLERS
                for arm in arms
            )
        ):
            return True
    return False


def _that_permanent_or_player(arm: object, arms: tuple[object, ...]) -> bool:
    """Whether a ``Player`` arm stands beside a back reference to one of the
    ability's targets: "Choose any target. … ~ deals damage … to that
    permanent or player" (Blast of Genius, Erratic Explosion: phase's
    ``Or[ParentTarget, Player]``), the player half of the earlier "any
    target", no target of its own."""
    return tag_of(arm) == "Player" and any(
        tag_of(other) in _ONE_OF_THE_TARGETS for other in arms
    )


def _names_the_damaged_player(unit: AbilityUnit) -> bool:
    """Whether a trigger's "that player" is the player its damage event was
    dealt to: a trigger on damage dealt (:data:`_DONE_TO_A_PLAYER`) whose
    ``valid_target`` names a player ("Whenever one or more Cats you control
    deal combat damage to a player, destroy up to one target artifact or
    enchantment that player controls" — Feline Sovereign), which phase
    writes ``TargetPlayer`` though no player is a target."""
    if unit.origin != "trigger" or unit.trigger_event not in _DONE_TO_A_PLAYER:
        return False
    watched = getattr(unit.node, "valid_target", MISSING)
    return tag_of(watched) == "Player" or (
        tag_of(watched) == "Typed"
        and not _filter_type_words(watched)
        and filter_controller(watched) is not None
    )


def sacrifice_actor(
    unit: AbilityUnit, node: TypedMirrorNode, *, rules: bool
) -> str | None:
    """:func:`sacrifice_actor_scope`'s read; ``rules`` makes it
    :func:`sacrificing_side`'s (``"opponents"``, ``"each"``,
    :data:`TARGETED_PLAYERS` or ``None``)."""
    from mtg_utils._card_ir.recovery import IMPERATIVE, done_by_another, recovered_on

    # A sacrifice phase parks, recovered by the seam, is another player's when its
    # clause names them ("Each opponent who lost life this turn sacrifices a
    # creature …" — Papalymo Totolymo); any other reads as below.
    recovered = recovered_on(unit, node) if tag_of(node) == "Unimplemented" else None
    if recovered is not None and recovered.concept == "sacrifice":
        if done_by_another(recovered):
            return "opponents"
        # "each player sacrifices X creatures" (Gluttonous Hellkite's cast
        # trigger, parked whole as ``enters_with_clause``) — every player.
        if recovered.scope == "each" and IMPERATIVE not in recovered.reading:
            return "each"
    if not rules and _punisher_choice(unit, node):
        return None
    looped = _looped_object_controller(unit, node)
    if looped is not None:
        return looped
    if rules and effect_owner_voted_for(unit.node, node):
        return "each"
    owner = effect_owner_player_scope(getattr(unit, "node", None), node)
    if rules:
        offered = effect_offered_to(unit.node, node)
        if offered == ANY_PLAYER_SCOPE or owner == YOU_AND_OPPONENT_SCOPE:
            # any player may, you among them; you and that player both
            return "each"
        if offered is not None:
            return "opponents"  # "any opponent may sacrifice …"
    if owner in _EDICT_ACTORS:
        return _edict_scope(owner)
    if owner == "ControlsCount":
        # "each player who controls the most lands sacrifices two lands" (Tectonic
        # Hellion's ruling: "If everyone controls the same number of lands,
        # everyone sacrifices two lands") — you can be among them.
        return "each"
    return _sac_actor_scope(node, unit, rules=rules)


#: The old name, kept (:func:`sacrifice_actor`).
_sacrifice_actor = sacrifice_actor


def punisher_choice(unit: AbilityUnit, node: TypedMirrorNode) -> bool:
    """Whether a ``Sacrifice`` is the sacrificing player's choice with a
    penalty for declining (:func:`_punisher_choice`): a loss that player may
    decline."""
    return _punisher_choice(unit, node)


def _punisher_choice(unit: AbilityUnit, node: TypedMirrorNode) -> bool:
    """Whether a ``Sacrifice`` is the sacrificing player's choice with a
    penalty for declining — an optional sacrifice whose next step fires only
    when it was not performed: Braids, Arisen Nightmare's "each opponent may
    sacrifice a permanent … For each opponent who doesn't, that player loses
    2 life and you draw a card". The player picks the cheaper branch, so it
    forces nothing: no edict (Blood Rites, 2026-11-02). "You may have each
    opponent sacrifice" has no such branch and stays one."""
    return _punisher_decline(unit, node) is not None


def _punisher_decline(unit: AbilityUnit, node: TypedMirrorNode) -> object | None:
    """The step a punisher sacrifice's decline sets off (:func:`_punisher_choice`):
    the wrapper after the optional ``Sacrifice`` whose condition is that it was
    not performed (``Not`` an ``EffectOutcome`` ``OptionalEffectPerformed``);
    ``None`` where ``node`` is no such sacrifice."""
    for wrapper in iter_typed_nodes(getattr(unit, "node", None)):
        if getattr(wrapper, "effect", None) is not node:
            continue
        if getattr(wrapper, "optional", False) is not True:
            return None
        nxt = getattr(wrapper, "sub_ability", None)
        cond = getattr(nxt, "condition", None)
        declined = (
            tag_of(cond) == "Not"
            and tag_of(getattr(cond, "condition", None)) == "EffectOutcome"
            and getattr(getattr(cond, "condition", None), "signal", None)
            == "OptionalEffectPerformed"
        )
        return nxt if declined else None
    return None


def declining_removes_its_card(unit: AbilityUnit, node: TypedMirrorNode) -> bool:
    """Whether declining a punisher sacrifice (:func:`punisher_choice`) removes
    the ability's own card: the decline's instruction happens only as the
    ability removes its card (:func:`with_its_removal`). Pillar Tombs of Aku:
    "that player may sacrifice a creature of their choice. If that player
    doesn't, they lose 5 life and you sacrifice this enchantment." A decline
    whose penalty leaves the card in play (Star Athlete's 5 damage) is not
    one."""
    decline = _punisher_decline(unit, node)
    return decline is not None and id(getattr(decline, "effect", None)) in (
        with_its_removal(unit)
    )


def ends_on_another_decline(tree: ConceptTree) -> bool:
    """Whether the card's own stay ends when another player declines: a
    trigger at a step of every player's turn (:func:`every_players_step`)
    whose punisher sacrifice (:func:`punisher_choice`) removes the card
    itself where that step's player declines it
    (:func:`declining_removes_its_card`). Pillar Tombs of Aku: "At the
    beginning of each player's upkeep, that player may sacrifice a creature
    of their choice. If that player doesn't, they lose 5 life and you
    sacrifice this enchantment." On another player's step the choice is
    theirs, and their decline ends the card (the owner's ruling G67 of
    2026-12-06, "Ends when an opponent declines"); on the controller's own
    step it is the controller's own option (G61), which never ends it on the
    count of their creatures. The numbers read the stay that leaves
    (``impact.own_stay``). Memoized on ``tree``."""
    return memo_on(tree, "_xw_ends_on_another_decline", _ends_on_another_decline)


def _ends_on_another_decline(tree: ConceptTree) -> bool:
    """:func:`ends_on_another_decline`'s walk."""
    return any(
        every_players_step(tree, unit)
        and any(
            tag_of(c.node) == "Sacrifice"
            and punisher_choice(unit, c.node)
            and declining_removes_its_card(unit, c.node)
            for c in unit.effects
        )
        for unit in tree.iter_units("trigger")
    )


def looped_population(unit: AbilityUnit | None, node: object) -> object | None:
    """The population an ability repeats over where its instruction names
    each object of it as "it": "For each creature, its controller sacrifices
    it unless they pay X life" (Killing Wave: ``repeat_for`` an
    ``ObjectCount`` of creatures, the instruction's target the
    ``ParentTarget`` in hand), "For each attacking creature, its owner puts
    it on their choice of the top or bottom of their library"
    (Aetherspouts): the population's filter; else ``None``."""
    if unit is None or tag_of(getattr(node, "target", None)) != "ParentTarget":
        return None
    root = getattr(unit, "node", None)
    if getattr(root, "effect", None) is not node:
        return None
    repeat = getattr(root, "repeat_for", MISSING)
    qty = getattr(repeat, "qty", None) if isinstance(repeat, TypedMirrorNode) else None
    if tag_of(qty) != "ObjectCount":
        return None
    return getattr(qty, "filter", None)


def _looped_object_controller(unit: AbilityUnit, node: TypedMirrorNode) -> str | None:
    """The actor of a ``Sacrifice`` of "it" an ability repeats over each object
    of a population — "For each creature, its controller sacrifices it unless
    they pay X life" (Killing Wave: ``repeat_for`` an ``ObjectCount`` of
    creatures, the sacrifice's ``ParentTarget`` the object in hand). Each
    object's controller sacrifices it (CR 701.21a: a player sacrifices only a
    permanent they control), so the population's controller is the actor: any
    player's → ``"each"``, an opponent's → ``"opponents"``; yours, or no such
    loop → ``None``."""
    population = looped_population(unit, node)
    if population is None:
        return None
    ctrl = filter_controller(population)
    if ctrl is None or ctrl in ("All", "EachPlayer", "Each"):
        return "each"
    if ctrl in OPPONENT_ACTOR_TAGS:
        return "opponents"
    return None


#: The wrapper player scopes under which each player of the scope acts on
#: their own: each opponent, or every player.
EACH_PLAYER_SCOPES: frozenset[str] = frozenset({"Opponent", "All"})


def edict_targets_its_player(unit: AbilityUnit | None, sacrificed: object) -> bool:
    """Whether an edict's player is one the ability targets: the sacrificed
    filter's ``TargetPlayer`` / ``TargetOpponent`` controller, or the "that
    player" of a head that only chooses a player (``TargetOnly`` over a filter
    naming no card type — "Target opponent sacrifices a creature with the
    greatest power among creatures they control", Will of the Abzan)."""
    controller = filter_controller(sacrificed)
    if controller in ("TargetPlayer", "TargetOpponent"):
        return True
    return (
        unit is not None
        and controller == "ScopedPlayer"
        and any(
            tag_of(n) == "TargetOnly"
            and tag_of(chosen := getattr(n, "target", None)) == "Typed"
            and not filter_core_types(chosen)
            and not filter_subtypes(chosen)
            for n in unit.iter_typed()
        )
    )


def picked_on_resolution(node: object) -> bool:
    """Whether the player who controls the permanent picks it as the
    instruction resolves (phase's ``selection: at_resolution`` on a filter of
    that player's permanents)."""
    selection = getattr(node, "selection", None)
    key = selection.key if isinstance(selection, MirrorVariant) else selection
    return key == "at_resolution" and filter_controller(
        getattr(node, "target", None)
    ) in ("ScopedPlayer", "TriggeringPlayer")


def chosen_by_a_scoped_player(
    root: object, node: object, target: object, unit: AbilityUnit | None
) -> str | None:
    """Whose permanent an instruction takes where each player of the wrapper's
    player scope chooses one they control as it resolves ("each opponent
    chooses a creature they control and exiles it" — Sothera, the Supervoid:
    ``player_scope: Opponent``, ``target_choice_timing: Resolution``, the
    filter's ``controller: You`` the chooser): ``"theirs"`` under an opponent
    scope, ``"either"`` under each player's, else ``None``. A filter whose
    controller is the scoped player itself ("Each opponent returns a nonland
    permanent they control ... to its owner's hand" — Dispersal; "each
    opponent exiles a nonland, nontoken permanent they control" — Gilded
    Ambusher: ``controller: ScopedPlayer``) names that player's permanent
    however it is chosen. The players a vote or a friend-or-foe label picks
    can be the controller ("You make this choice for yourself as well as each
    other player" — Zndrsplt's Judgment's ruling): either side.

    Two more ways the record names the scoped player's own permanent:

    * a filter with no controller, chosen as it resolves, whose bound is
      over the scoped player's own permanents (:func:`bound_over_scoped`:
      "Each opponent exiles a creature with the greatest power among
      creatures that player controls" — Olórin's Searing Light);
    * the scoped player named through the player the ability targets (phase's
      ``actor`` ``ParentTarget`` over a ``TargetOnly`` of a player, no wrapper
      scope: "Target opponent exiles a creature they control" — Strategic
      Betrayal, Blot Out, Doomfall, Azula, Cunning Usurper): ``"theirs"`` when
      every player the ability targets is an opponent
      (:func:`targeted_players`, the edicts' read of "that player"), else
      ``"either"``."""
    if root is None:
        return None
    owner = filter_controller(target)
    if owner == "ScopedPlayer":
        if effect_owner_voted_for(root, node):
            return "either"
        if (
            effect_doer(node) == "ParentTarget"
            and effect_owner_player_scope(root, node) is None
        ):
            return "theirs" if targeted_players(unit) == "opponents" else "either"
    elif owner is None and bound_over_scoped(target):
        if effect_wrapper_field(root, node, "target_choice_timing") != "Resolution":
            return None
    elif owner != "You" or (
        effect_wrapper_field(root, node, "target_choice_timing") != "Resolution"
    ):
        return None
    scope = effect_owner_player_scope(root, node)
    if scope in OPPONENT_ACTOR_TAGS:
        return "theirs"
    if scope in EACH_PLAYER_SCOPES:
        return "either"
    return None


def chosen_by_each_player_of_their_own(root: object, choice: object) -> bool:
    """Whether a choice (phase's ``TargetOnly``) is one each player makes of a
    permanent they control: its filter's controller is the scoped player and
    the wrapper that owns it scopes every player (``player_scope: All``):
    "Each player chooses a creature they control" (Divine Reckoning). Not
    "Choose up to one creature" (Duneblast: the controller alone chooses, of
    any player's) nor "Choose a creature at random" (Last One Standing: one
    in all)."""
    return (
        root is not None
        and tag_of(choice) == "TargetOnly"
        and filter_controller(getattr(choice, "target", None)) == "ScopedPlayer"
        and effect_owner_player_scope(root, choice) == "All"
    )


def spares_tracked_set(target: object) -> bool:
    """Whether a mass instruction's filter leaves out the tracked set ("the
    rest": a ``Not InTrackedSet`` property; "Choose up to one creature.
    Destroy the rest." — Duneblast)."""
    return any(
        tag_of(p) == "Not" and tag_of(getattr(p, "prop", None)) == "InTrackedSet"
        for p in list_field(target, "properties")
    )


def total_power_kept(node: object) -> int | None:
    """The total power each player may keep under a "choose …, then sacrifice
    the rest" that bounds what is kept by power and not by a count: phase's
    ``ChooseAndSacrificeRest`` with a fixed ``total_power_cap`` ("Each player
    chooses any number of creatures they control with total power 4 or less,
    then sacrifices all other creatures they control" — Slaughter the Strong,
    Destined Confrontation: 4). Each player chooses as the instruction
    resolves (CR 608.2d), in turn order (CR 101.4), and sacrifices only what
    they control (CR 701.21a). ``None`` for any other node."""
    if tag_of(node) != "ChooseAndSacrificeRest":
        return None
    cap = getattr(node, "total_power_cap", None)
    value = getattr(cap, "value", None) if tag_of(cap) == "Fixed" else None
    return value if isinstance(value, int) and not isinstance(value, bool) else None


def kept_by_each_player(root: object, node: object) -> object | None:
    """The choice whose permanents a mass instruction spares, where each player
    made it of their own (:func:`chosen_by_each_player_of_their_own`): the
    instruction's filter leaves out the tracked set
    (:func:`spares_tracked_set`) and its nearest earlier clause
    (:func:`earlier_clause`) is that choice. "Each player chooses a creature
    they control. Destroy the rest." (Divine Reckoning): each player keeps the
    creature they chose. ``None`` for any other instruction (Duneblast's
    ``ChooseObjectsIntoTrackedSet``, which its controller alone makes)."""
    if root is None or not spares_tracked_set(getattr(node, "target", None)):
        return None
    choice = earlier_clause(root, node)
    return choice if chosen_by_each_player_of_their_own(root, choice) else None


def kept_by_its_controller(root: object, node: object) -> object | None:
    """The choice whose permanents a mass instruction spares, where the
    ability's controller alone made it, of any player's (CR 608.2d: a choice
    an effect offers is made as it resolves; CR 115.10a: no target): the
    instruction's filter leaves out the tracked set
    (:func:`spares_tracked_set`) and its nearest earlier clause
    (:func:`earlier_clause`) is phase's ``ChooseObjectsIntoTrackedSet`` with
    the ``Controller`` as its chooser, whose ``max`` is the most it keeps:
    "Choose up to one creature. Destroy the rest." (Duneblast: one); "Choose
    up to two creatures, then destroy the rest." (Mount Doom: two). One choice
    for the whole board, not one a player. ``None`` for any other instruction
    (Divine Reckoning's, which each player makes: :func:`kept_by_each_player`;
    Last One Standing's choice at random, which phase parks)."""
    if root is None or not spares_tracked_set(getattr(node, "target", None)):
        return None
    choice = earlier_clause(root, node)
    if (
        tag_of(choice) != "ChooseObjectsIntoTrackedSet"
        or tag_of(getattr(choice, "chooser", None)) != "Controller"
    ):
        return None
    return choice


def rest_sacrificed_by_opponents(unit: AbilityUnit | None, node: object) -> bool:
    """Whether the players who keep some and sacrifice the rest (phase's
    ``ChooseAndSacrificeRest``) are the opponents alone (CR 701.21a: a player
    sacrifices only a permanent they control): the wrapper that owns it
    scopes the opponents ("Each opponent chooses a permanent they control of
    each permanent type and sacrifices the rest" — Liliana, Dreadhorde
    General's -9), or a trigger's "that player" (phase's ``TriggeringPlayer``)
    whose trigger watches an opponent ("At the beginning of each opponent's
    end step, that player chooses up to two creatures they control, then
    sacrifices the rest" — Archfiend of Depravity: :func:`triggering_actor_side`).
    Not "Each player chooses …" (Cataclysm: you among them)."""
    if unit is None:
        return False
    owner = effect_owner_player_scope(getattr(unit, "node", None), node)
    if owner in OPPONENT_ACTOR_TAGS:
        return True
    return owner == "TriggeringPlayer" and triggering_actor_side(unit) == "opponents"


def moved_by_each_scoped_player(
    root: object, node: object, target: object, unit: AbilityUnit | None
) -> bool:
    """Whether each player of the wrapper's opponent or every-player scope
    moves one permanent they control and pick as the instruction resolves
    (CR 101.4: "If multiple players would make choices and/or take actions
    at the same time, the active player (...) makes any choices required,
    then the next player in turn order (...)"): the scoped player's own
    permanent (:func:`chosen_by_a_scoped_player`), chosen on resolution
    (phase's ``selection: at_resolution`` or ``target_choice_timing:
    Resolution``). "Each opponent exiles a creature with the greatest power
    among creatures that player controls" (Olórin's Searing Light), "Each
    player returns a creature they control to its owner's hand" (Curfew),
    "each opponent chooses a creature they control and exiles it" (Sothera,
    the Supervoid), "Each foe returns a creature they control" (Zndrsplt's
    Judgment). Not "For each player, exile up to one target nonland permanent
    that player controls" (Unexplained Absence: you pick the targets)."""
    if root is None or effect_owner_player_scope(root, node) not in EACH_PLAYER_SCOPES:
        return False
    if chosen_by_a_scoped_player(root, node, target, unit) is None:
        return False
    return picked_on_resolution(node) or (
        effect_wrapper_field(root, node, "target_choice_timing") == "Resolution"
    )


def bound_over_scoped(target: object) -> bool:
    """Whether a filter's bound is over the scoped player's own permanents: a
    comparison with a greatest or least among what that player controls
    (phase's ``PropertyAggregate`` whose population filter's controller is
    ``ScopedPlayer``: "a creature with the greatest power among creatures that
    player controls" — Olórin's Searing Light, whose ruling reads "If a player
    controls two or more creatures tied for the greatest power among creatures
    they control, that player chooses one of them to exile")."""
    for prop in list_field(target, "properties"):
        bound = getattr(prop, "value", None)
        population = aggregate_filter(getattr(bound, "qty", None))
        if population is not None and filter_controller(population) == "ScopedPlayer":
            return True
    return False


#: :func:`edict_giver`'s values: each opponent, or the opponent the text or its
#: event names; every player, you among them; a player the ability targets; a
#: player the controller picks without targeting them (the controller of a
#: permanent the ability targeted, a vote, a friend-or-foe label).
GIVER_OPPONENTS = "opponents"
GIVER_EACH = "each"
GIVER_TARGET = "target"
GIVER_CHOSEN = "chosen"
#: The sides (``DeathLink.whose``) a permanent another player gives up is on.
_GIVEN_UP_SIDES: frozenset[str] = frozenset({"theirs", "either"})
#: The players a pile's split names that are the opponents
#: (``SeparateIntoPiles.partition_subject``).
_OPPONENT_PARTITIONS: frozenset[str] = frozenset({"EachOpponent", "AnOpponent"})


def edict_giver(
    unit: AbilityUnit | None,
    node: TypedMirrorNode,
    *,
    side: str,
    root: object = None,
    target: object = None,
    one: bool = True,
    move: bool = False,
    holder: str = "",
) -> str:
    """Who has to give up the permanent ``node`` takes off the battlefield
    where that player picks it, or the text names it only by what it is (CR
    701.21a: "A player can't sacrifice ... something that's a permanent they
    don't control"; CR 608.2d: the choices an effect offers are announced
    "while applying the effect"; CR 115.10: objects a spell doesn't target
    "aren't chosen until the spell or ability resolves"; CR 101.4's example,
    "Each player sacrifices a creature.": each player chooses one they
    control). One of :data:`GIVER_OPPONENTS`, :data:`GIVER_EACH`,
    :data:`GIVER_TARGET` or :data:`GIVER_CHOSEN`; ``""`` where the permanent
    is the controller's own (``side`` is not another player's), or someone
    else names it: a target, an "it", the card itself, the creature an Aura is
    on, what a "choose …, then sacrifice the rest" leaves.

    ``side`` is whose the permanent is (``DeathLink.whose``); ``root`` the
    ability whose wrappers name who acts (``unit.node`` by default),
    ``target`` the filter the instruction takes once an "it" is resolved
    (``node``'s own by default), ``one`` whether it takes one permanent and
    not every match, ``move`` whether it moves the permanent to another zone
    than a graveyard (an exile, a return to hand, a tuck). ``holder`` is the
    giver where an ability the card hands out has its own controller give the
    permanent up: that player is the holder's controller (``"chosen"`` for
    the creature an Aura enchants, which the Aura's controller targeted: CR
    303.4a, "An Aura spell requires a target").

    The shapes:

    * a sacrifice of a filter, by its actor (:func:`sacrifice_actor`, the
      rules reading): a targeted player (:func:`edict_targets_its_player`:
      Diabolic Edict) ``target``; a player a vote or a friend-or-foe label
      picks, or the controller of a permanent the ability targeted (Feast of
      Worms, Pir's Whim) ``chosen``; every player ``each`` ("You and that
      player each sacrifice a creature" — Infernal Offering), the opponents
      where the permanent is theirs alone; an opponent ``opponents``;
    * a sacrifice of "one of them" among targets the spell chose
      (:func:`_tracked_set_source`: Incriminate) ``chosen``;
    * a sacrifice of each object a loop names as "it", each by its controller
      (:func:`_looped_object_controller`: Killing Wave);
    * a sacrifice of the pile you chose of those another player split of
      their own permanents ("Each opponent separates the creatures they
      control into two piles. For each opponent, you choose one of their
      piles." — Make an Example; its ruling: "'Their chosen pile' means the
      pile of their permanents that you chose") by that player;
    * a sacrifice phase left unparsed that every player it names makes ("each
      player sacrifices X creatures" — Gluttonous Hellkite);
    * a move of one permanent its controller picks as it resolves
      (:func:`picked_on_resolution`, :func:`moved_by_each_scoped_player`,
      :func:`chosen_by_a_scoped_player`: Curfew; Strategic Betrayal's
      targeted opponent ``target``);
    * an "it" each player of an opponent or every-player scope chose among
      their own as the ability resolves (Foreboding Steamboat's "each player
      chooses two creatures they control … Exile them").

    Read by the leave links (``DeathLink.giver``); the edict walk keeps its
    own actor read (held)."""
    if side not in _GIVEN_UP_SIDES:
        return ""
    tag = tag_of(node)
    if tag == "ChooseAndSacrificeRest":
        return ""  # a keep-N: the player picks what stays
    root = root if root is not None else getattr(unit, "node", None)
    by_side = GIVER_OPPONENTS if side == "theirs" else GIVER_EACH
    if tag == "Unimplemented":
        return by_side if _recovered_mass_sacrifice(unit, node) else ""
    filt = effect_filter(node)
    if move:
        return _move_giver(
            unit,
            node,
            root=root,
            target=target if target is not None else filt,
            one=one,
            by_side=by_side,
        ) or _chosen_it_giver(unit, node)
    if tag != "Sacrifice":
        return _chosen_it_giver(unit, node)
    if unit is not None and looped_population(unit, node) is not None:
        return _looped_object_controller(unit, node) or ""
    ftag = tag_of(filt)
    if ftag == "ParentTarget":
        return _pile_giver(unit, node) or _chosen_it_giver(unit, node)
    if ftag == "TrackedSet":
        source = _tracked_set_source(unit, node) if unit is not None else None
        if (
            unit is not None
            and source is not None
            and tag_of(source) == "TargetOnly"
            and _tracked_set_actor(unit, source) is not None
        ):
            return GIVER_CHOSEN
        return ""
    if ftag not in OBJECT_FILTER_TAGS:
        return ""
    if edict_targets_its_player(unit, filt):
        return GIVER_TARGET
    if unit is not None and effect_owner_voted_for(unit.node, node):
        return GIVER_CHOSEN
    actor = (
        sacrifice_actor(unit, node, rules=True)
        if unit is not None
        else _sac_actor_scope(node, None, rules=True)
    )
    if actor == TARGETED_PLAYERS:
        return GIVER_CHOSEN
    if actor == GIVER_OPPONENTS:
        return GIVER_OPPONENTS
    if actor == GIVER_EACH:
        return by_side
    # the side alone: an ability the card hands out, whose own controller
    # gives the permanent up (the holder's controller)
    return holder or by_side


def _recovered_mass_sacrifice(unit: AbilityUnit | None, node: object) -> bool:
    """Whether ``node`` is a sacrifice phase left unparsed that every player
    its clause names makes (the recovery stage's mass reading: "each player
    sacrifices X creatures" — Gluttonous Hellkite)."""
    from mtg_utils._card_ir.recovery import MASS, recovered_on

    recovered = recovered_on(unit, node) if unit is not None else None
    return (
        recovered is not None
        and recovered.concept == "sacrifice"
        and MASS in recovered.subject
    )


def _move_giver(
    unit: AbilityUnit | None,
    node: TypedMirrorNode,
    *,
    root: object,
    target: object,
    one: bool,
    by_side: str,
) -> str:
    """:func:`edict_giver` for a move of one permanent its controller picks
    as it resolves: the targeted player where phase names them as its doer
    ("Target opponent exiles a creature they control" — Strategic Betrayal),
    else the players the scope names (Curfew, Sothera, the Supervoid)."""
    if not one:
        return ""
    picked = (
        picked_on_resolution(node)
        or moved_by_each_scoped_player(root, node, target, unit)
        or (
            chosen_by_a_scoped_player(root, node, target, unit) is not None
            and (
                effect_wrapper_field(root, node, "target_choice_timing") == "Resolution"
                or effect_doer(node) is not None
            )
        )
    )
    if not picked:
        return ""
    return GIVER_TARGET if effect_doer(node) == "ParentTarget" else by_side


def _chosen_it_giver(unit: AbilityUnit | None, node: TypedMirrorNode) -> str:
    """:func:`edict_giver` for an "it" each player of an opponent or
    every-player scope chose among their own as the ability resolves: the
    ``TargetOnly`` just before it names the scoped player's permanent
    (``ScopedPlayer``), chosen on resolution (Foreboding Steamboat's "each
    player chooses two creatures they control … Exile them")."""
    if unit is None or tag_of(getattr(node, "target", None)) != "ParentTarget":
        return ""
    heading = None
    for c in unit.effects:
        if c.node is node:
            break
        if tag_of(c.node) == "TargetOnly":
            heading = c.node
    if heading is None:
        return ""
    if (
        filter_controller(getattr(heading, "target", None)) != "ScopedPlayer"
        or effect_wrapper_field(unit.node, heading, "target_choice_timing")
        != "Resolution"
    ):
        return ""
    scope = effect_owner_player_scope(unit.node, heading)
    if scope == "All":
        return GIVER_EACH
    return GIVER_OPPONENTS if scope == "Opponent" else ""


def _pile_giver(unit: AbilityUnit | None, node: TypedMirrorNode) -> str:
    """:func:`edict_giver` for a sacrifice of a pile: the player who split
    their own permanents into the piles (``SeparateIntoPiles`` over the
    battlefield, its ``partition_subject`` the opponents: Make an Example),
    whichever pile is sacrificed."""
    for pile in iter_typed_nodes(getattr(unit, "node", None)):
        if tag_of(pile) != "SeparateIntoPiles":
            continue
        arms = (
            getattr(getattr(pile, field, None), "effect", None)
            for field in ("chosen_pile_effect", "unchosen_pile_effect")
        )
        if not any(arm is node for arm in arms):
            continue
        if (
            tag_of(getattr(pile, "pile_source", None)) == "Battlefield"
            and tag_of(getattr(pile, "partition_subject", None)) in _OPPONENT_PARTITIONS
        ):
            return GIVER_OPPONENTS
    return ""


def _slot_tag(slot: object) -> str | None:
    """A player slot's tag; a typeless ``Typed`` filter ("target opponent")
    reads as the player its controller names."""
    tag = tag_of(slot)
    if tag == "Typed" and not getattr(slot, "type_filters", None):
        controller = getattr(slot, "controller", None)
        if controller == "Opponent":
            return "Opponent"
        if controller == "You":
            return "Controller"
        return "Player"
    return tag


def _side_word(side: str | None) -> str:
    return {"you": "you", "opponents": "opponents"}.get(side or "", "any")


def _trigger_player(
    tree: ConceptTree, unit: AbilityUnit, tag: str
) -> InstructionPlayer:
    """A trigger's "that player" (``tag`` one of :data:`THAT_PLAYER_TAGS`):
    at a step of one player's turn the player whose step it is
    (:func:`step_player`), else :func:`triggering_actor_side`'s player."""
    stepped = step_player(tree, unit)
    if stepped is not None:
        return InstructionPlayer(stepped.side)
    side = triggering_actor_side(unit)
    if side is None:
        return InstructionPlayer("each" if tag == "ScopedPlayer" else "any")
    if side == "any":
        # every player the trigger watches, whichever player acts ("that
        # attacking player draws a card" — Breena, the Demagogue)
        return InstructionPlayer("each")
    return InstructionPlayer(_side_word(side))


def instruction_player(
    unit: AbilityUnit,
    root: object,
    node: object,
    slot: object,
    tree: ConceptTree,
) -> InstructionPlayer:
    """Which player an instruction under ``root`` acts for, read off its
    player ``slot`` (a draw's ``target``, a dig's ``player`` …) together with
    the ``player_scope`` of the wrapper that owns it
    (:func:`effect_owner_player_scope`): phase writes "each other player draws
    a card" as a draw by ``Controller`` under ``player_scope: Opponent``, and
    "its controller investigates" as an investigate under
    ``ParentObjectTargetController``. In a replacement a ``Controller`` is the
    replacement's controller (Notion Thief), and the player whose event it
    replaced is its ``valid_player``'s side (Alms Collector's "that player");
    an ``OriginalController`` under an opponent scope is you, an opponent
    deciding (Palantír of Orthanc). A trigger's "that player" is
    :func:`triggering_actor_side`'s, and at a step of one player's turn the
    player whose step it is (:func:`step_player`:
    Tenuous Truce's "you and that player each draw a card" on enchanted
    opponent's end step), on a slot or on the wrapper over a
    ``Controller``-relative instruction ("The first player may return …" —
    Oath of Ghouls), as is the defending player ("defending player may draw
    a card" — Harbor Guardian: an opponent).

    What it adds that :func:`effect_player_reach` cannot give: that read
    answers which players a mass effect reaches and returns ``None`` both for
    "you" and for "no player", ``"target"`` for a chosen player and
    ``"scoped"`` unresolved; this one names the one player an instruction
    acts for, you included, resolves a trigger's "that player", reads a
    replacement's ``valid_player`` (Alms Collector's "that player draws") and
    an ``OriginalController`` under an opponent scope (Palantír of Orthanc:
    you draw, an opponent deciding), and tells the controller of an object the
    ability names (``object_controller``: Get Lost's "Its controller creates
    two Map tokens") from a target player."""
    tag = _slot_tag(slot)
    if unit.origin == "replacement":
        if tag in _YOU_SLOT_TAGS:
            return InstructionPlayer("you")
        if tag == "PostReplacementDamageTarget":
            # the player whose event it replaced: its ``valid_player``, any
            # player where it names none ("If a player would draw a card …,
            # that player discards a card instead" — Chains of Mephistopheles)
            replaced = getattr(unit.node, "valid_player", None)
            if replaced in (None, MISSING, "AnyPlayer", "Any"):
                return InstructionPlayer("each")
            return InstructionPlayer("opponents" if replaced == "Opponent" else "any")
    actor = effect_owner_player_scope(root, node)
    if actor is None:
        clause = optional_clause_actor(root, node)
        if clause in THAT_PLAYER_TAGS or clause in _EVERY_PLAYER_TAGS:
            # the second half of one player's one optional choice, whose draw
            # phase writes with no actor: the trigger's player's ("The first
            # player may discard their hand and draw three cards" — Oath of
            # Scholars) or every player's ("Each player may discard their hand
            # and draw seven cards" — Snort, Ruin Grinder: each player
            # chooses for themselves in turn order, CR 101.4), so the draw is
            # the player's who discards, as the card-advantage lane reads it
            # (``_draw_owner_scope``). Who decides the "may" is the record's.
            actor = clause
    if actor == YOU_AND_OPPONENT_SCOPE:
        return InstructionPlayer("you", with_opponent=True)
    if actor in OPPONENT_WRAPPER_ACTORS:
        if tag == "OriginalController":
            return InstructionPlayer("you", opponent_decides=True)
        return InstructionPlayer("opponents")
    if actor == CHOSEN_PLAYER_SCOPE:
        return InstructionPlayer("chosen")
    if tag in _YOU_SLOT_TAGS and tag != "OriginalController":
        # a wrapper naming the trigger's player or the defending player, the
        # instruction Controller-relative under it, as under every other
        # wrapper actor: "The first player may return a creature card from
        # their graveyard to their hand" (Oath of Ghouls), "defending player
        # may draw a card" (Harbor Guardian). "Defending player may have you
        # draw a card" (Shakedown Heavy: ``OriginalController``) stays yours.
        if actor == "DefendingPlayer":  # an opponent (CR 506.2)
            return InstructionPlayer("opponents")
        if actor in THAT_PLAYER_TAGS:
            return _trigger_player(tree, unit, actor)
    if (actor in OBJECT_CONTROLLER_TAGS or tag in OBJECT_CONTROLLER_TAGS) and (
        _names_the_watched_object(unit, node)
    ):
        # the controller of the object the trigger watches ("Whenever a
        # creature dies, that creature's controller may draw a card" —
        # Fecundity): whoever's it is, its side where the filter names one
        side = _watched_object_side(unit)
        return InstructionPlayer("each" if side == "any" else side)
    if actor in OBJECT_CONTROLLER_TAGS:
        return InstructionPlayer("object_controller")
    if actor in _EVERY_PLAYER_TAGS or actor in (ANY_PLAYER_SCOPE, "ControlsCount"):
        # every player, or each player meeting a count ("Each player who
        # controls the most creatures investigates" — No Witnesses)
        return InstructionPlayer("each")
    if tag in _YOU_SLOT_TAGS:
        return InstructionPlayer("you")
    if tag in THAT_PLAYER_TAGS:
        return _trigger_player(tree, unit, tag)
    if tag in _CHOSEN_SLOT_TAGS:
        return InstructionPlayer("chosen")
    if tag in _OPPONENT_SLOT_TAGS:
        return InstructionPlayer("opponents")
    if tag in OBJECT_CONTROLLER_TAGS:
        return InstructionPlayer("object_controller")
    if tag in _EVERY_PLAYER_TAGS:
        return InstructionPlayer("each")
    return InstructionPlayer("any")


# ── end answers_its_target / controller_side ─────────────────────────────────


# ── Tappers, tap triggers and P/T shrinks (the tapper_engine /
# ── tap_untap_matters / debuff_makers serve-ident pass) ─────────────────────

#: The target shapes of a ``SetTapState`` that name an object to tap (a filter
#: the controller chooses from), as opposed to a ``SelfRef`` self-tap or a
#: back-reference to an object an earlier clause chose.
_TAP_OBJECT_TARGET_TAGS: frozenset[str] = OBJECT_FILTER_TAGS


def taps_target_object(node: object) -> bool:
    """Whether ``node`` taps a permanent its controller picks: a ``SetTapState``
    whose state is ``Tap`` and whose target is an object filter (CR 701.26a: to
    tap a permanent is to turn it sideways). A self-tap (``SelfRef``) and an
    untap never count. A filter phase stamps ``controller: You`` still counts
    here: phase writes "tap target creature that player controls" (Delirium;
    Yosei, the Morning Star) that way too, and the overlay's
    ``tap_other_player`` correction (``AbilityUnit.corrected``) is what tells
    the two apart."""
    return (
        isinstance(node, TypedMirrorNode)
        and tag_of(node) == "SetTapState"
        and settap_state(node) == "Tap"
        and tag_of(getattr(node, "target", None)) in _TAP_OBJECT_TARGET_TAGS
    )


def granted_target_taps(node: object) -> tuple[TypedMirrorNode, ...]:
    """The :func:`taps_target_object` effects inside the abilities and triggers
    an ability under ``node`` grants (:func:`iter_nested_granted_bodies`, CR
    113.1a): an Equipment's "Equipped creature has '{2}, {T}: Tap target
    creature'" (Siren Song Lyre), a lord's "All Slivers have '{T}: Tap target
    permanent'" (Telekinetic Sliver), a token's own granted ability (Goldmeadow
    Lookout's Goldmeadow Harrier), a granted attack trigger (Web-Shooters)."""
    return granted_effect_nodes(node, taps_target_object)


def granted_effect_nodes(
    node: object, matches: Callable[[object], bool]
) -> tuple[TypedMirrorNode, ...]:
    """The nodes under ``node`` that ``matches`` accepts and that lie inside an
    ability or trigger an ability under ``node`` grants
    (:func:`iter_nested_granted_bodies`, CR 113.1a): a token's own granted
    ability, an emblem's trigger, a granted trigger or activated ability. The
    one walk the granted-tap and granted-mill reads share."""
    return tuple(
        n
        for _kind, body in iter_nested_granted_bodies(node)
        for n in _iter_typed_nodes(body)
        if matches(n)
    )


def _is_mill(node: object) -> bool:
    return tag_of(node) == "Mill"


def granted_mills(node: object) -> tuple[TypedMirrorNode, ...]:
    """The ``Mill`` effects inside the abilities and triggers an ability under
    ``node`` grants (:func:`granted_effect_nodes`): a token's "Whenever this
    token attacks, you may mill a card" (Mole Man, Moloid Master), an emblem's
    "Whenever you cast a spell, target opponent mills five cards" (Jace, Vryn's
    Prodigy)."""
    return granted_effect_nodes(node, _is_mill)


def granted_trigger_events(node: object) -> frozenset[str]:
    """The trigger events (:func:`trigger_def_event`'s spelling — ``"taps"``,
    ``"untaps"``, ``"attacks"`` …) of every trigger an ability under ``node``
    grants (:func:`iter_nested_trigger_defs`): "Elves you control have
    'Whenever this creature becomes tapped …'" (Dionus, Elvish Archdruid), an
    Aura's "Enchanted creature has 'Whenever this creature becomes untapped …'"
    (Well Rested), a token's granted trigger (Wildfire Awakener's Elementals),
    an emblem's (Tezzeret, Betrayer of Flesh). A top-level trigger unit's own
    event is :attr:`AbilityUnit.trigger_event`."""
    return frozenset(trigger_def_event(trig) for trig in iter_nested_trigger_defs(node))


#: The continuous P/T modifications (CR 613.4c, layer 7c) by the stat each
#: changes: a plain-int ``value`` (Clinging Darkness's -4/-1), or a dynamic
#: quantity (Kagemaro's Clutch's "-X/-X, where X is …").
_PT_MOD_FIELDS: dict[str, str] = {
    "AddPower": "power",
    "AddToughness": "toughness",
    "AddDynamicPower": "power",
    "AddDynamicToughness": "toughness",
}


def _pt_mod_sign(mod: object) -> int:
    value = getattr(mod, "value", MISSING)
    if isinstance(value, int):
        return (value > 0) - (value < 0)
    if tag_of(value) == "Multiply":
        factor = getattr(value, "factor", None)
        if isinstance(factor, int) and factor < 0:
            return -1
    # A dynamic quantity phase doesn't negate is a count: a raise.
    return 1 if _present(value) else 0


def pt_mod_signs(static_def: object) -> tuple[int, int]:
    """The direction of a continuous effect's P/T modifications (CR 613.4c,
    layer 7c) as ``(power, toughness)``: ``-1`` lowers the stat, ``1`` raises
    it, ``0`` leaves it (or the effect both raises and lowers it). Reads the
    plain-int ``AddPower`` / ``AddToughness`` mods and their dynamic forms, which
    phase writes negative as a ``Multiply`` with a negative ``factor``
    ("Creatures you don't control get -1/-1 for each slime counter on them" —
    Toxrill, the Corrosive; "All creatures get -X/-0, where X is …" — Meishin,
    the Mind Cage)."""
    signs: dict[str, set[int]] = {"power": set(), "toughness": set()}
    for mod in getattr(static_def, "modifications", None) or ():
        stat = _PT_MOD_FIELDS.get(tag_of(mod) or "")
        if stat is not None:
            signs[stat].add(_pt_mod_sign(mod))

    def net(found: set[int]) -> int:
        found = found - {0}
        return next(iter(found)) if len(found) == 1 else 0

    return net(signs["power"]), net(signs["toughness"])


# ── Granted alternative costs, time-counter references, modified permanents ──


def granted_alt_cost_kinds(unit: AbilityUnit) -> tuple[str, ...]:
    """The alternative-cost keywords one unit GRANTS, by
    :data:`~mtg_utils._card_ir.crosswalk.cost_text.ALT_COST_KEYWORDS` kind
    (``"sneak"``, ``"mayhem"``, ``"web-slinging"``, ``"flashback"`` …): an
    ``AddKeyword`` modification anywhere under the unit (Ninja Teen's "Creature
    cards in your graveyard have sneak {3}{B}", Green Goblin's "Each nonland card
    in your graveyard has mayhem") and a ``CastWithKeyword`` static ("Each
    legendary spell you cast … has web-slinging {G}{W}{U}" — Amazing
    Spider-Man). The printed keyword is :attr:`ConceptTree.card_alt_costs`'
    read; this is the grant of one, which phase keeps on the granting node."""
    from mtg_utils._card_ir.crosswalk.cost_text import ALT_COST_KEYWORDS

    out: list[str] = []
    for n in unit.iter_typed():
        if tag_of(n) == "AddKeyword":
            row = ALT_COST_KEYWORDS.get(mod_keyword_name(n) or "")
            if row is not None:
                out.append(row[0])
    for sdef in unit.static_defs():
        row = ALT_COST_KEYWORDS.get(cast_with_keyword_name(sdef) or "")
        if row is not None:
            out.append(row[0])
    return tuple(out)


def time_counter_kind_refs(root: object) -> tuple[str, ...]:
    """Every "time" counter reference reachable anywhere under ``root`` — the
    :func:`oil_counter_kind_refs` sibling for time counters: a filter naming a
    permanent with a time counter, or a suspended card (CR 702.62b: a card is
    suspended if it's in exile, has suspend and has a time counter on it —
    Clockspinning's "target permanent or suspended card"), or a ``HasCounters``
    condition on one. See :func:`_counter_kind_refs` for the shapes."""
    return _counter_kind_refs(root, "time")


def references_modified(unit: AbilityUnit) -> bool:
    """Whether one unit cares about modified permanents of yours (CR 700.9: a
    permanent is modified if it has a counter on it, is equipped, or is enchanted
    by an Aura its controller controls), read off phase's ``Modified`` filter
    predicate: on a filter you control at any depth, on the card's own condition
    ("as long as it's modified" — Skyward Spider), or on a continuous effect's
    unscoped affected set (Iron Man's "other attacking modified creatures"). An
    opponent's filter, or an unscoped effect target ("destroy target modified
    creature"), is not a payoff of your own modified creatures."""
    for n in unit.iter_typed():
        if (
            tag_of(n) == "Typed"
            and filter_controller(n) == "You"
            and "Modified" in filter_predicates(n)
        ):
            return True
    for site in iter_condition_sites(unit.node):
        for n in iter_typed_nodes(site):
            if (
                tag_of(n) == "Typed"
                and filter_controller_side(n) != "opponents"
                and "Modified" in filter_predicates(n)
            ):
                return True
    for sdef in unit.static_defs():
        aff = getattr(sdef, "affected", None)
        if filter_controller(aff) in (None, "You") and "Modified" in filter_predicates(
            aff
        ):
            return True
    return False


# ── CR 110.2: a permanent seated from an opponent's library ──────────────────
#: Library-access effects whose player field can name an opponent: a search
#: (``SearchLibrary.target_player`` — Bribery) and a reveal-until
#: (``RevealUntil.player`` — Telemin Performance).
_LIBRARY_ACCESS_PLAYER_FIELDS: dict[str, str] = {
    "SearchLibrary": "target_player",
    "RevealUntil": "player",
}


def seats_opponent_library_card(unit: AbilityUnit) -> bool:
    """Whether ``unit`` takes a card from an OPPONENT's library and puts it onto
    the battlefield under YOUR control — Bribery, Acquire, Inevitable Betrayal,
    Eternal Dominion, Dichotomancy (a search of that player's library), Telemin
    Performance (they reveal until a creature). You control a permanent you
    don't own (CR 110.2: a permanent's controller is, by default, the player
    under whose control it entered the battlefield; Bribery's ruling: "You put
    the creature onto the battlefield, so you control it").

    Two typed facts in the same ability: a library access whose player is a
    ``Typed`` opponent filter, and a ``ChangeZone`` / ``ChangeZoneAll`` onto
    the battlefield with ``enters_under: You``. A reanimation from any
    graveyard (Animate Dead) is not one: no opponent's library is accessed.
    """
    nodes = _typed_nodes(unit.node)

    def opponents_library(n: TypedMirrorNode) -> bool:
        field = _LIBRARY_ACCESS_PLAYER_FIELDS.get(tag_of(n) or "")
        ply = getattr(n, field, None) if field else None
        # Never a target player: "target player's library" may be your own.
        return tag_of(ply) == "Typed" and filter_controller_side(ply) == "opponents"

    return any(opponents_library(n) for n in nodes) and any(
        tag_of(n) in ("ChangeZone", "ChangeZoneAll")
        and getattr(n, "destination", None) == "Battlefield"
        and enters_under_you(n)
        for n in nodes
    )


def animates(static_def: object, root: object, *, retype: bool = True) -> bool:
    """Whether a continuous effect makes its objects creatures (CR 613.1d, layer
    4: type-changing effects): an ``AddType{core_type: Creature}`` over objects
    that aren't creatures already — "All Forests are 1/1 creatures that are
    still lands" (Living Lands), "Target snow land you control becomes a 4/4
    Elemental creature with hexproof and haste" (Avalanche Caller). Adding the
    Creature type to a creature ("target creature becomes a white Rabbit with
    base power and toughness 0/1" — Metamorphic Blast; Secret Identity's
    Citizen) animates nothing.

    With ``retype`` (the default) a ``SetCardTypes`` naming Creature counts
    whatever it applies to: the effect rewrites the object's card types
    outright (Darksteel Mutation's "is an Insect artifact creature"; Turn to
    Frog's "becomes a blue Frog"). A read that cares only whether a
    noncreature became a creature passes ``retype=False``.

    The objects are the def's ``affected`` filter, or — for a back-reference
    (``ParentTarget`` / ``TrackedSet``) — the target threaded through ``root``'s
    effect chain (:func:`threaded_grantees`); ``root`` is the unit node holding
    the def."""
    mods = getattr(static_def, "modifications", None) or ()
    if retype and any(
        tag_of(mod) == "SetCardTypes"
        and "Creature" in (getattr(mod, "core_types", None) or ())
        for mod in mods
    ):
        return True
    if not any(
        tag_of(mod) == "AddType" and getattr(mod, "core_type", None) == "Creature"
        for mod in mods
    ):
        return False
    objects = threaded_grantees(root).get(
        id(static_def), getattr(static_def, "affected", None)
    )
    return "Creature" not in filter_core_types(objects)


def static_pt_mods_on_others(
    unit: AbilityUnit,
) -> Iterator[tuple[TypedMirrorNode, object, tuple[int, int]]]:
    """``(static def, its affected filter, (power, toughness) signs)`` for each
    continuous P/T modification (CR 613.4c, layer 7c) the unit applies to
    creatures other than the card itself and not only yours (:func:`pt_mod_signs`
    gives the signs). An animation is skipped: the P/T it sets is the new
    creature's (CR 613.1d, 613.4b), never a shrink of one. The debuff walks start
    here — ``debuff_makers``' static arm, and the board-wipe role's population
    shrink, which further drops one object (an Equipment's or Aura's creature, a
    spell's target)."""
    for sdef in iter_static_defs(unit.node):
        if not animates(sdef, unit.node, retype=False) and static_on_others(sdef, unit):
            yield sdef, static_affected(sdef, unit), pt_mod_signs(sdef)


def static_on_others(sdef: object, unit: AbilityUnit) -> bool:
    """Whether a static def applies to objects other than the card itself and not
    only yours — :func:`static_pt_mods_on_others`' gate, for a walk over the
    unit's static defs that reads more than their P/T (``debuff_makers``)."""
    return (
        affected_tag(sdef, unit) != "SelfRef"
        and filter_controller(static_affected(sdef, unit), unit) != "You"
    )


def _overloaded(tree: ConceptTree) -> bool:
    """The card has overload (CR 702.96a): paying it changes every "target" in
    the spell's text to "each". phase v0.104.0 keeps overload as an alternative
    cost (``card_alt_costs``) and types only the targeted base mode — the
    overloaded sweep is the base mode's own effect on every object matching its
    description, legal target or not (CR 702.96b). Phase's intended shape: its
    engine applies overload at cast (vetting-2026-11-27;
    ``test_overload_sweep_is_read_from_the_base_mode`` pins it)."""
    return any(alt.kind == "overload" for alt in tree.card_alt_costs)


#: The six permanent types (CR 110.4); a "permanent card" is a card of one
#: (CR 110.4a).
PERMANENT_CARD_TYPES: frozenset[str] = frozenset(
    {"Artifact", "Battle", "Creature", "Enchantment", "Land", "Planeswalker"}
)
#: The permanent types a destroy or exile sweep reads as clearing — a sweep
#: affects every object it describes without targeting one (CR 115.10). Leaving
#: lands out is the lanes' own decision: a land sweep is land destruction, a
#: different job.
SWEPT_PERMANENT_TYPES: frozenset[str] = frozenset(
    {"Creature", "Permanent", "Artifact", "Enchantment", "Planeswalker"}
)
#: The core types a damage, bounce or shrink effect reaches creatures through:
#: "creature", or "permanent", which includes them.
CREATURE_OR_PERMANENT: frozenset[str] = frozenset({"Creature", "Permanent"})


def overload_sweep(tree: ConceptTree, unit: AbilityUnit, c: ConceptNode) -> str | None:
    """The sweep an overloaded spell's targeted effect becomes (CR 702.96a-b:
    "target" reads "each", legal target or not) — ``"destroy"`` (Damn),
    ``"exile"`` (Winds of Abandon), ``"damage"`` (Mizzium Mortars), ``"bounce"``
    (Cyclonic Rift) or ``"shrink"`` (a negative-toughness pump, CR 704.5f) —
    or ``None``: the card has no overload (:func:`_overloaded`), ``c`` isn't the
    spell's own, it reaches only your permanents, or it is no removal (a
    "+1/+0" pump, an exile from a graveyard). THE one read of "overload makes
    this a sweep": the ``mass_removal`` / ``mass_bounce`` lanes, the mass-death
    read and the board-wipe job read all ask it."""
    if unit.kind != "Spell" or not _overloaded(tree):
        return None
    sub = effect_filter(c.node)
    if filter_controller(sub) == "You":
        return None
    cores = set(filter_core_types(sub))
    tag = tag_of(c.node)
    if tag == "Destroy" and cores & SWEPT_PERMANENT_TYPES:
        return "destroy"
    if tag == "DealDamage" and cores & CREATURE_OR_PERMANENT:
        return "damage"
    if tag == "Bounce" and cores & CREATURE_OR_PERMANENT:
        return "bounce"
    if tag == "Pump" and "Creature" in cores and negative_pt_field(c.node, "toughness"):
        return "shrink"
    if tag == "ChangeZone":
        origin, dest = change_zone_dirs(c.node)
        if origin in ("Graveyard", "Hand"):
            return None
        if dest == "Exile" and cores & SWEPT_PERMANENT_TYPES:
            return "exile"
        if dest == "Hand" and cores & CREATURE_OR_PERMANENT:
            return "bounce"
    return None


# ── resource-token serve slice (Treasure / Food / Clue / Blood) ──────────────


def replacement_added_token_subtypes(node: TypedMirrorNode) -> tuple[str, ...]:
    """The subtypes of the tokens a ``CreateToken`` replacement creates on top of
    (or in place of) the replaced creation, read off its token specs: an
    ``additional_token_spec`` ("instead create those tokens plus an additional
    Food token" — Tippy-Toe, Terrific Partner; Bilbo, Fellow Conspirator's
    Treasure; Xorn's extra Treasure) and each ``ensure_token_specs`` entry
    ("instead create one of each" — Academy Manufactor's Clue, Food and
    Treasure). Empty for a replacement that only multiplies (Doubling Season)
    or swaps in copies. Pair with :func:`replacement_token_types` to tell a
    replacement that creates a kind it doesn't watch (a maker of that kind)
    from one that adds to the kind it watches (a payoff)."""
    out: list[str] = []
    for chars in replacement_token_specs(node):
        for st in getattr(chars, "subtypes", None) or ():
            if isinstance(st, str) and st not in out:
                out.append(st)
    return tuple(out)


def replacement_token_specs(node: object) -> Iterator[object]:
    """The ``characteristics`` of each token a ``CreateToken`` replacement
    creates beside or instead of the replaced creation: its
    ``additional_token_spec`` and each ``ensure_token_specs`` entry
    (:func:`replacement_added_token_subtypes`)."""
    for field in ("additional_token_spec", "ensure_token_specs"):
        specs = getattr(node, field, MISSING)
        if not _present(specs):
            continue
        for spec in specs if isinstance(specs, list) else (specs,):
            yield getattr(spec, "characteristics", None)


def forages(unit: AbilityUnit) -> bool:
    """Whether ``unit`` forages or watches you forage — the two forage shapes
    with no ``Sacrifice`` of a Food for a Food read to see. CR 701.61a: to
    forage means "Exile three cards from your graveyard or sacrifice a Food."

    * a ``Forage`` action anywhere under the unit, a granted ability's
      included ("At the beginning of combat on your turn, you may forage" —
      Corpseberry Cultivator);
    * a ``PlayerPerformedAction`` trigger watching ``Forage`` by its
      controller ("Whenever you forage, …").

    phase writes most forage costs and "you may forage. If you do" riders as a
    ``PayCost{OneOf[Exile three from your graveyard, Sacrifice a Food]}``
    (Treetop Sentries); that shape is a Food sacrifice the caller's sacrifice
    read already sees, so it is not repeated here."""
    for n in unit.iter_typed():
        if tag_of(n) == "Forage":
            return True
    return watches_own_action(unit, "Forage")


def watches_own_action(unit: AbilityUnit, action: str) -> bool:
    """Whether ``unit`` is a ``PlayerPerformedAction`` trigger watching its
    controller perform ``action`` — "Whenever you forage, …" (``Forage``),
    "Whenever you proliferate, …" (``Proliferate`` — Ezuri, Stalker of
    Spheres; Scheming Aspirant)."""
    node = unit.node
    actions = getattr(node, "player_actions", MISSING)
    return (
        unit.origin == "trigger"
        and isinstance(actions, list)
        and action in actions
        and tag_of(getattr(node, "valid_target", None)) in (None, "Controller")
    )


# ── end resource-token serve slice ───────────────────────────────────────────


# ── Token creators, damage drains and life lost this turn ──

#: The target tags a chain's root-target walk (:func:`root_target_filter`)
#: skips: back-references to an earlier object (``ParentTarget``, a tracked
#: set, the triggering source), the card itself, and player references — none
#: is the chain's own single-object choice.
TARGET_BACKREF_TAGS: frozenset[str] = PLAYER_BACK_REFERENCES | frozenset(
    {
        "ParentTargetOwner",
        "ParentTargetController",
        "SelfRef",
        "TriggeringSource",
        "TriggeringPlayer",
        "TrackedSet",
        "TrackedSetFiltered",
        "Any",
        "Controller",
        "OriginalController",
        "Player",
        "TargetPlayer",
        "Opponent",
        "Opponents",
        "EachOpponent",
        "ScopedPlayer",
        "AllPlayers",
        "Each",
        "EachPlayer",
    }
)


def root_target_filter(unit: AbilityUnit) -> object | None:
    """The FIRST real object-filter target in ``unit``'s effect chain — the
    object ``ParentTarget`` / ``ParentTargetOwner`` / ``ParentTargetController``
    resolve through — skipping a mass/symmetric effect
    (:data:`MASS_EFFECT_TAGS`, CR 601.2c: "all"/"each" names no single chosen
    object, so a later back-reference in the SAME chain can't mean IT) and any
    back-reference tag (:data:`TARGET_BACKREF_TAGS`). ``None`` when no unit
    effect names a genuine filter (Or/And/Typed) — a self-referencing chain
    (Mirror-Mad Phantasm's "this creature's owner shuffles IT into their
    library" — the SAME card, never a variable target)."""
    for c in unit.effects:
        if tag_of(c.node) in MASS_EFFECT_TAGS:
            continue
        tgt = getattr(c.node, "target", None)
        if tgt is None:
            continue
        tt = tag_of(tgt)
        if tt is None or tt in TARGET_BACKREF_TAGS:
            continue
        return tgt
    return None


def control_of_its_target(unit: AbilityUnit) -> str | None:
    """How long ``unit`` gives its controller control of the object its
    chain's first target names (:func:`root_target_filter`): a
    ``GainControl`` of that target or of a back-reference to it ("Gain control
    of target creature until end of turn. Untap that creature." — Furnace
    Reins; Grilka, Widowed Warrior's "gain control of target creature an
    opponent controls until end of turn. Untap it."). The duration of the
    wrapper that owns it (:func:`effect_owner_duration`; ``""`` for none
    stated, which lasts the game, CR 611.2a), ``None`` where the chain gains
    no control of it. CR 110.2: control is the player's under whose control
    the permanent entered "by default"; a gain of control is the effect that
    changes it."""
    first = root_target_filter(unit)
    if first is None:
        return None
    for c in unit.effects:
        node = c.node
        if tag_of(node) != "GainControl":
            continue
        target = getattr(node, "target", None)
        if target is first or tag_of(target) == "ParentTarget":
            return effect_owner_duration(unit.node, node) or ""
    return None


#: Who creates a token (:func:`token_creator_side`).
TokenCreatorSide = Literal["you", "opponents", "each", "chosen", "any"]
#: The token creators (:func:`token_creator_side`) whose token is yours to make:
#: you, each player (you among them), or a target player — "Target player
#: creates a Treasure token" (Prismari Command): reading it as yours (you may
#: target yourself) is the lanes' own decision. "any" (whoever controls the
#: object the effect points at) and an unplaced creator are not yours.
TOKEN_YOURS_SIDES: frozenset[str] = frozenset({"you", "each", "chosen"})
#: Token ``owner`` back-references to the object the chain targets: "its
#: controller / its owner / they create".
_TARGET_OWNER_REFS: frozenset[str] = PLAYER_BACK_REFERENCES | {
    "ParentTargetController",
    "ParentTargetOwner",
}


#: The derived trigger events of one block: the source becoming blocked, or
#: blocking (CR 509).
BLOCK_EVENTS: frozenset[str] = frozenset({"becomes_blocked", "blocks"})


def token_creator_side(unit: AbilityUnit, node: object) -> TokenCreatorSide | None:
    """The side of the player who creates the token a ``Token`` /
    ``CopyTokenOf`` effect ``node`` of ``unit`` makes — its owner and
    controller (CR 111.2: "The player who creates a token is its owner. The
    token enters the battlefield under that player's control."). Read off the
    effect's ``owner``, never its ``target``, which for a copy is the COPIED
    object, not its creator:

    * ``"you"`` — the controller (phase's default when the field is absent), a
      copied permanent's ``OriginalController``, and "that player" on a
      trigger that doesn't watch only opponents (Gonti, Night Minister; Jolene,
      Pain Distributor: a trigger you fire too);
    * ``"opponents"`` — a target opponent (Wedding Ring), "that player" on a
      trigger that watches only opponents ("Whenever an opponent casts a
      spell, that player creates a Blood token" — Bloodvial Purveyor,
      :func:`triggering_player_side`), "that player" on a combat-damage
      trigger of your own creatures (Varchild, Betrayer of Kjeldor; Relic
      Robber: an unblocked creature deals its combat damage to the player
      it's attacking, CR 510.1b, another player — CR 508.1b), and the scoped
      player of an "each opponent's [step]" trigger (Goblin Spymaster,
      :func:`scoped_player_scope`; ``"each"`` for an "each player's [step]",
      Infernal Genesis);
    * ``"chosen"`` — a target player the card picks, who may be you
      (Prismari Command, Echocasting Symposium);
    * "its controller / owner creates" (:data:`_TARGET_OWNER_REFS`): the side
      of the object the chain targets (:func:`root_target_filter` — Vraska,
      the Cutting Glare's "target permanent an opponent controls. They create
      a Treasure token" is ``"opponents"``), ``"you"`` when a trigger watching
      the card itself names its own owner (Yes Man, Personal Securitron), and
      ``"any"`` for an unrestricted target or none (Get Lost, An Offer You
      Can't Refuse, Saw in Half: the removed object's controller — whoever
      that is; Genesis Chamber's entering creature, March of Souls' destroyed
      ones);
    * "that attacking player" on an attack trigger: the attacker's side
      (``valid_source`` — "Whenever a player attacks one of your opponents",
      Combat Calligrapher: ``"you"``, a trigger you fire too);
    * otherwise the owner filter's own scope (``"each"`` for an unrestricted
      player filter), and ``None`` for an owner this read can't place (an
      Aura's enchanted player — Overencumbered's ``AttachedTo``).

    The wrapper's actor is not read: "each opponent creates" (Life of the
    Party) and "target opponent may have you create" (Terrapact Intimidator)
    hang the same opponent ``player_scope`` on it. Each lane decides what a
    side means for it."""
    owner = getattr(node, "owner", MISSING)
    if not _present(owner):
        return "you"
    tag = tag_of(owner)
    if tag in ("Controller", "OriginalController"):
        return "you"
    if (
        tag == "ScopedPlayer"
        and effect_owner_player_scope(unit.node, node) == YOU_AND_OPPONENT_SCOPE
    ):
        return "you"  # "you and target opponent each create" (Thran Spider)
    if tag == "ScopedPlayer":
        scoped = scoped_player_scope(unit)
        return "you" if scoped is None else cast("TokenCreatorSide", scoped)
    if tag == "TriggeringPlayer":
        if unit.origin == "trigger" and getattr(unit.node, "mode", None) == "Attacks":
            # "Whenever a player attacks one of your opponents, that attacking
            # player creates …" (Combat Calligrapher, Ellie, Brick Master): the
            # triggering player is the attacker (``valid_source``), not the
            # attacked player ``triggering_player_side`` reads.
            attacker = getattr(unit.node, "valid_source", None)
            return (
                "opponents"
                if _scope_from_player_node(attacker) == ("opponents")
                else "you"
            )
        if triggering_player_side(unit) == "opponents" or (
            _your_combat_damage_trigger(unit)
        ):
            return "opponents"
        return "you"
    if tag in ("Player", "TargetPlayer"):
        return "chosen"
    if tag in _TARGET_OWNER_REFS:
        root = root_target_filter(unit)
        if (
            root is None
            and tag in ("ParentTargetOwner", "ParentTargetController")
            and unit.origin == "trigger"
            and watches_itself(unit.node)
        ):
            if unit.trigger_event in BLOCK_EVENTS:
                # "Whenever ~ becomes blocked by a creature, that creature's
                # controller … create[s] a 0/2 … Wall" (Basalt Golem): "that
                # creature" is the one on the other side of the block, the
                # other player's (CR 509.1a: the defending player's creatures
                # block the creatures attacking them).
                return "opponents"
            # "When ~ leaves the battlefield, its owner creates …" (Yes Man,
            # Personal Securitron): "it" is the card itself, and it is yours.
            return "you"
        side = filter_controller_side(root)
        return side if side in ("you", "opponents") else "any"
    scope = _scope_from_player_node(owner)
    if scope in ("you", "opponents", "each", "any"):
        return cast("TokenCreatorSide", scope)
    return None


def object_controller_side(
    unit: AbilityUnit, *, enchant: object = None
) -> TokenCreatorSide:
    """The side of "its controller" in a mana effect (:func:`mana_recipient_side`'s
    ``ParentTargetController``; a parked add's "its controller adds"): an
    Aura's enchanted object by its enchant filter (``enchant``: "Enchant land"
    is ``"any"``; Wild Growth), else the chain's first target
    (:func:`root_target_filter`), else in a trigger the controller of what the
    trigger watches ("Whenever a Mountain is tapped for mana, its controller
    adds an additional {R}" — Gauntlet of Might: every player's where it names
    no side)."""
    named = enchant if enchant is not None else root_target_filter(unit)
    if named is None and unit.origin == "trigger":
        watched = getattr(unit.node, "valid_card", None)
        side = filter_controller_side(watched)
        return side if side in ("you", "opponents") else "each"
    side = filter_controller_side(named) if named is not None else None
    return side if side in ("you", "opponents") else "any"


def mana_recipient_side(
    unit: AbilityUnit,
    node: object,
    *,
    watch: object = None,
    enchant: object = None,
) -> TokenCreatorSide | None:
    """The side of the player who adds the mana a ``Mana`` effect ``node``
    makes (CR 106.3: the effect "instructs a player to add that mana"), in
    :func:`token_creator_side`'s words. Read off the effect's
    ``target.recipient``:

    * none, or ``Controller`` — ``"you"`` (Sol Ring);
    * ``TriggeringPlayer`` — the player who tapped the watched permanent: of
      the side its filter names, else ``"each"`` ("Whenever a player taps a
      land for mana, that player adds …" — Mana Flare; ``watch`` is the
      trigger whose event it is, when the effect sits in a trigger the unit
      sets up — High Tide's);
    * ``ScopedPlayer`` — the player of an "each player's [step]" trigger
      (:func:`scoped_player_scope`: Magus of the Vineyard is ``"each"``);
    * ``Player`` / ``TargetPlayer`` / a typed player filter naming no side —
      ``"chosen"``, a player the card picks (Bigger on the Inside);
    * ``ParentTargetController`` — the side of the object the chain names:
      an Aura's enchanted land by its enchant filter (``enchant``: "Enchant
      land" is ``"any"``; Wild Growth), else the chain's first target
      (:func:`root_target_filter`).

    ``None`` for a recipient this read can't place."""
    target = getattr(node, "target", MISSING)
    rec = (
        getattr(target, "recipient", MISSING)
        if _present(target) and target is not None
        else MISSING
    )
    if not _present(rec) or rec is None:
        return "you"
    tag = tag_of(rec)
    if tag == "Controller":
        return "you"
    if tag == "TriggeringPlayer":
        watched = getattr(watch if watch is not None else unit.node, "valid_card", None)
        side = filter_controller_side(watched)
        return side if side in ("you", "opponents") else "each"
    if tag == "ScopedPlayer":
        scoped = scoped_player_scope(unit)
        return "you" if scoped is None else cast("TokenCreatorSide", scoped)
    if tag in ("Player", "TargetPlayer"):
        return "chosen"
    if tag == "ParentTargetController":
        return object_controller_side(unit, enchant=enchant)
    if tag == "Typed":
        side = filter_controller_side(rec)
        return side if side in ("you", "opponents") else "chosen"
    return None


def _your_combat_damage_trigger(unit: AbilityUnit) -> bool:
    """Whether ``unit`` triggers on combat damage to a player dealt by the card
    itself or a creature you control ("Whenever ~ deals combat damage to a
    player" — Varchild, Betrayer of Kjeldor; "one or more Faeries you control"
    — Nettling Nuisance): its "that player" is the player that creature
    attacked (CR 510.1b), another player (CR 508.1b)."""
    if unit.origin != "trigger" or (
        damage_to_player_trigger_kind(unit.node) != "CombatOnly"
    ):
        return False
    source = getattr(unit.node, "valid_source", None)
    return tag_of(source) == "SelfRef" or filter_controller_side(source) == "you"


# A damage recipient a caster may point at a creature as readily as at a
# player: "any target" (CR 115.4 — ``Any`` / ``Target``), or an unrestricted
# ``Typed`` ("any other target"). Such damage is burn / removal (the
# ``direct_damage`` lane), not a drain.
_ANY_TARGET_RECIPIENT_TAGS: frozenset[str] = frozenset({"Any", "Target"})
_CREATURE_RECIPIENT_WORDS: frozenset[str] = frozenset(
    {"Creature", "Permanent", "Battle"}
)


def _recipient_can_be_own_board(rec: object) -> bool:
    """Whether a damage recipient filter may be a creature / battle / permanent
    of any side, or an unrestricted target — an ``Or`` when any alternative
    may be (Lightning Bolt's "any target"; "target creature or player"; Blast of
    Genius's "that permanent or player", a ``ParentTarget`` back to "any
    target")."""
    t = tag_of(rec)
    if t in _ANY_TARGET_RECIPIENT_TAGS or t == "ParentTarget":
        return True
    if t in ("Or", "And"):
        return any(
            _recipient_can_be_own_board(f) for f in getattr(rec, "filters", ()) or ()
        )
    if t == "Typed":
        words = _filter_type_words(rec)
        if not words:
            return getattr(rec, "controller", None) is None
        return any(w in _CREATURE_RECIPIENT_WORDS for w in words)
    return False


def _rides_a_targeted_object_effect(unit: AbilityUnit, node: TypedMirrorNode) -> bool:
    """Whether damage ``node`` to "that object's controller" follows an earlier
    effect of ``unit`` aimed at a target object — a rider on a removal spell or
    bite (Burn the Impure, Detonate, Blur of Blades), not a drain engine."""
    for c in unit.effects:
        if c.node is node:
            return False
        tgt = getattr(c.node, "target", None)
        if tag_of(tgt) == "Typed" and any(
            w != "Player" for w in _filter_type_words(tgt)
        ):
            return True
    return False


def damage_drains_opponent(unit: AbilityUnit, node: TypedMirrorNode) -> bool:
    """Whether a damage effect ``node`` of ``unit`` makes an opponent lose life
    — CR 120.3a: "Damage dealt to a player by a source without infect causes
    that player to lose that much life." The damage must reach a player
    (:func:`effect_reaches_player`) other than its controller alone:

    * a mass form (``DamageEachPlayer`` / ``DamageAll``) whose player reach
      (:func:`effect_player_reach`, its ``player_filter``) is the opponents, a
      target player, or every player ("each opponent" — Guttersnipe; "each
      player" — Sulfuric Vortex; "each opponent and each creature they
      control" — End the Festivities); not "you" (Hail Storm's ``Controller``),
      nor a symmetric sweeper whose player damage is a rider that hits you as
      hard ("each creature and each player" — Pestilence, Volcanic Fallout:
      mass removal);
    * a single recipient that is an opponent (``Typed{Opponent}`` — "target
      opponent", "target opponent or planeswalker"), a player ("target player
      or planeswalker" — Lava Axe), a player the trigger or effect names ("that
      player" — Eidolon of the Great Revel, Mogis; "that creature's controller"
      — Repercussion, Magnetic Mine, unless it rides a removal spell or bite
      on that object: Burn the Impure; the defending player), or a trigger's
      scoped player
      unless it is only you (:func:`scoped_player_scope` — Barbed Wire's "each
      player's upkeep").

    Not "any target" or another recipient that may be a creature of any side
    (Lightning Bolt, Arc Trail — burn / removal, ``direct_damage``'s), a back-
    reference to such a target (Burst Lightning's kicked "instead"), nor
    damage dealt to you (a painland's "deals 1 damage to you")."""
    if tag_of(node) not in DAMAGE_EFFECT_TAGS or not effect_reaches_player(
        node, unit.node
    ):
        return False
    if tag_of(node) in ("DamageEachPlayer", "DamageAll"):
        reach = effect_player_reach(unit.node, node)
        if reach == "each" and effect_reaches_permanent(node, unit.node):
            return False
        if reach is not None:
            return reach != "scoped" or scoped_player_scope(unit) is not None
        pf = player_filter_tag(node) or ""
        return pf == "All" or pf.startswith("Opponent")
    rec = damage_recipient(node)
    t = tag_of(rec)
    if t in ("Controller", "You", "SelfRef"):
        return False
    if t == "ScopedPlayer":
        # "for each player, ~ deals 1 damage to that player" (Lim-Dûl's Hex): the
        # loop's wrapper names the players even on your own upkeep.
        actor = effect_owner_player_scope(unit.node, node)
        if actor is not None and actor not in ("Controller", "You", "SelfRef"):
            return True
        return scoped_player_scope(unit) is not None
    if t == "ParentTarget":
        return not effect_reaches_permanent(node, unit.node)
    if t == "DeclaredPlayer":  # "that player" — a player, never a permanent
        return True
    if t in ("ParentTargetController", "EventTargetController"):
        return not _rides_a_targeted_object_effect(unit, node)
    if t in ("Typed", "Or", "And"):
        side = filter_controller_side(rec)
        if side == "you":
            return False
        return side == "opponents" or not _recipient_can_be_own_board(rec)
    return t not in _ANY_TARGET_RECIPIENT_TAGS


def life_lost_this_turn_sides(node: object) -> frozenset[str]:
    """The sides whose "life lost this turn" ``node`` reads (CR 119.3): every
    ``LifeLost`` quantity under it (this turn's, or with ``window: LastTurn`` the
    last turn's — Feast on the Fallen), by its ``player`` — ``"you"``
    ("the life you've lost this turn" — Children of Korlis), ``"opponents"``
    ("if an opponent lost life this turn" — Stromkirk Bloodthief, Bat
    Whisperer; "for each 1 life your opponents have lost this turn" — Rakdos,
    Lord of Riots), ``"each"`` for any other player — plus an
    ``OpponentLostLife`` player filter ("for each of your opponents who lost
    life this turn" — Belbe) → ``"opponents"``. A deep walk: the quantity sits
    in a trigger's intervening-if, a replacement's condition, an activation
    restriction, an effect amount or a cost reduction's count alike."""
    negated: set[int] = set()
    for n in _iter_typed_nodes(node):
        if _is_none_comparison(n):
            negated.update(id(q) for q in _iter_typed_nodes(getattr(n, "lhs", None)))
    out: set[str] = set()
    for n in _iter_typed_nodes(node):
        t = tag_of(n)
        if t == "OpponentLostLife":
            out.add("opponents")
        elif t == "LifeLost" and id(n) not in negated:
            out.add(_scope_from_player_node(getattr(n, "player", None)) or "each")
    return frozenset(out)


def _is_none_comparison(n: object) -> bool:
    """Whether ``n`` is a quantity comparison that holds only when its left
    side is zero — "if you didn't lose life this turn" (Luminarch Ascension:
    ``EQ 0``; also ``LE 0`` / ``LT 1``): a reward for NOT losing life."""
    comparator = getattr(n, "comparator", MISSING)
    rhs = getattr(n, "rhs", MISSING)
    if not isinstance(comparator, str) or tag_of(rhs) != "Fixed":
        return False
    value = getattr(rhs, "value", None)
    if not isinstance(value, int):
        return False
    return (comparator in ("EQ", "LE") and value <= 0) or (
        comparator == "LT" and value <= 1
    )


# ── end token creators, damage drains and life lost this turn ──


# ── Spell classes, granted keywords, land-type grants, graveyard exiles ──

#: What a spell filter names, as :func:`spell_filter_class` sorts it.
SpellClass = Literal[
    "instant_sorcery",
    "noncreature",
    "permanent_type",
    "subtype",
    "color",
    "historic",
    "mana_value",
    "other",
    "any",
]

#: Spell-filter predicates by the class they narrow a spell to: its colours
#: ("a white spell", "a multicolored spell"), being historic (CR 700.6), its
#: mana value or an X in its cost.
_SPELL_PRED_CLASSES: dict[str, SpellClass] = {
    "HasColor": "color",
    "ColorCount": "color",
    "NotColor": "color",
    "Historic": "historic",
    "Cmc": "mana_value",
    "HasXInManaCost": "mana_value",
}


def spell_filter_class(filt: object) -> SpellClass:
    """The class of spell a cast trigger watches or a cost reducer discounts,
    read off its spell filter (CR 601.2):

    * ``"instant_sorcery"`` — the filter names instant or sorcery, alone or
      beside another type or subtype ("an instant, sorcery, or Wizard spell" —
      Windrider Wizard; "artifact, instant, and sorcery spells" — Urza, Lord
      Protector);
    * ``"noncreature"`` — it negates creature and names no other type (the
      prowess idiom, CR 702.108a; "a noncreature or Otter spell");
    * ``"permanent_type"`` — permanent card types only (a creature,
      enchantment or artifact spell);
    * ``"subtype"`` — subtypes only (a Dragon spell, a Spirit or Arcane spell);
    * ``"color"`` / ``"historic"`` / ``"mana_value"`` — any spell narrowed by
      its colours, by being historic, or by its mana value or X;
    * ``"other"`` — any spell narrowed by another quality (kicked, a keyword,
      targeting, a legendary spell, a spell you don't own);
    * ``"any"`` — no filter, or none of the above ("whenever you cast a
      spell")."""
    cores = set(filter_core_types(filt)) - {"Card", "Any"}
    if cores & {"Instant", "Sorcery"}:
        return "instant_sorcery"
    if "Creature" in filter_non_types(filt) and not cores:
        return "noncreature"
    if cores:
        return "permanent_type"
    if filter_subtypes(filt):
        return "subtype"
    preds = filter_predicates(filt)
    for pred in preds:
        if pred in _SPELL_PRED_CLASSES:
            return _SPELL_PRED_CLASSES[pred]
    return "other" if preds else "any"


def _bare_arms(filt: object) -> bool:
    """Whether every arm of a spell filter is a ``Typed`` filter with no
    property, no controller and no subtype."""
    arms = list_field(filt, "filters") if tag_of(filt) == "Or" else [filt]
    return bool(arms) and all(
        tag_of(arm) == "Typed"
        and not list_field(arm, "properties")
        and filter_controller(arm) is None
        and not filter_subtypes(arm)
        for arm in arms
    )


def cast_trigger_breadth(trig: object) -> str:
    """How wide the spells are that a trigger on its controller's own cast
    (:func:`trigger_caster_scope` ``"you"``) watches (CR 603.2: it triggers
    whenever the event matches): ``broad`` for any spell (no spell filter), a
    noncreature spell or an instant or sorcery spell (:func:`spell_filter_class`,
    each arm bare: no property, controller, subtype or other type); ``narrow``
    for any other filter, a cast from a named zone (:func:`cast_trigger_origin`)
    or a trigger only on the second (or Nth) spell a turn (phase's
    ``NthSpellThisTurn`` constraint, whose spell filter is empty as for any
    spell); ``""`` for any other trigger."""
    if not isinstance(trig, TypedMirrorNode):
        return ""
    if trigger_def_event(trig) != "cast_spell" or trigger_caster_scope(trig) != "you":
        return ""
    if (
        trigger_constraint_tag(trig) == "NthSpellThisTurn"
        or cast_trigger_origin(trig) is not None
    ):
        return "narrow"
    filt = getattr(trig, "valid_card", None)
    if not _present(filt):
        return "broad"
    kind = spell_filter_class(filt)
    cores = sorted(filter_core_types(filt))
    broad = _bare_arms(filt) and (
        kind == "noncreature"
        or (kind == "instant_sorcery" and cores == ["Instant", "Sorcery"])
    )
    return "broad" if broad else "narrow"


_GRANTED_KEYWORDS_CACHE_ATTR = "_xw_granted_keyword_names"


def granted_keyword_names(node: object) -> frozenset[str]:
    """The lower-cased keyword names every grant under ``node`` hands out: an
    ``AddKeyword`` modification anywhere below it (a static, an Aura's or
    Equipment's grant, a one-shot "gains rebound" — CR 613.1f) and a created
    token's own keywords (Goblin Wizardry's prowess Wizards — CR 111.3: the
    effect that creates a token defines its characteristics, its abilities
    among them). The card's own printed keywords are the bulk keyword array's,
    not read here. Memoized on ``node``: several lanes ask it of each unit."""
    if isinstance(node, TypedMirrorNode):
        cached = node.__dict__.get(_GRANTED_KEYWORDS_CACHE_ATTR)
        if cached is not None:
            return cached
    out: set[str] = set()
    for _sdef, mod in iter_mod_sites(node, deep=True):
        if tag_of(mod) == "AddKeyword":
            name = mod_keyword_name(mod)
            if name:
                out.add(name.lower())
    for n in iter_typed_nodes(node):
        out.update(kw.lower() for kw in token_profile_keywords(n))
    result = frozenset(out)
    if isinstance(node, TypedMirrorNode):
        object.__setattr__(node, _GRANTED_KEYWORDS_CACHE_ATTR, result)
    return result


#: The modifications that give a land basic land types in addition to its own
#: (CR 305.7: "If a land gains one or more land types in addition to its own,
#: it keeps its land types and rules text, and it gains the new land types").
_ADDS_BASIC_LAND_TYPES: frozenset[str] = frozenset({"AddAllBasicLandTypes"})


def _adds_basic_land_types(mod: object) -> bool:
    tag = tag_of(mod)
    if tag in _ADDS_BASIC_LAND_TYPES:
        return True
    return tag == "AddChosenSubtype" and getattr(mod, "kind", None) == "BasicLandType"


def basic_land_type_grants(node: object) -> tuple[str | None, ...]:
    """The side of the lands each grant of basic land types under ``node``
    reaches: "Lands you control are every basic land type in addition to their
    other types" (Prismatic Omen, Dryad of the Ilysian Grove) and "target land
    you control becomes the basic land type of your choice in addition to its
    other types" (Navigator's Compass) read ``"you"``; an Aura's "Enchanted
    land is every basic land type" (Nylea's Presence) reads ``"attached"``; a
    land typing itself ("This land is the chosen type" — Thran Portal,
    Multiversal Passage) reads ``"self"``; otherwise
    :func:`filter_controller_side` of the affected lands (``None`` for every
    land). A one-shot grant to its effect's target
    (``ParentTarget``) reads that target. A type SET (Blood Moon's
    ``SetBasicLandType``) replaces the land's types and is not a grant."""
    parent: dict[int, object] = {}
    for n in iter_typed_nodes(node):
        if tag_of(n) == "GenericEffect":
            for sdef in getattr(n, "static_abilities", None) or ():
                parent[id(sdef)] = getattr(n, "target", None)
    out: list[str | None] = []
    for sdef, mod in iter_mod_sites(node, deep=True):
        if not _adds_basic_land_types(mod):
            continue
        affected = getattr(sdef, "affected", None)
        if tag_of(affected) == "ParentTarget":
            affected = parent.get(id(sdef))
        if tag_of(affected) == "SelfRef":
            out.append("self")
        elif set(filter_predicates(affected)) & ATTACHED_OBJECT_PREDICATES:
            out.append("attached")
        else:
            out.append(filter_controller_side(affected))
    return tuple(out)


def delayed_trigger_conditions(root: object) -> dict[int, object]:
    """``id(node) -> condition`` for every node inside a delayed triggered
    ability the ability ``root`` creates (CR 603.7: "An effect may create a
    delayed triggered ability that can do something at a later time"; phase's
    ``CreateDelayedTrigger``), the condition being that trigger's own:
    ``AtNextPhase`` for "sacrifice it at the beginning of the next end step"
    (Sneak Attack), ``WheneverEvent`` for "Whenever a creature dies this turn,
    each creature other than Massacre Girl gets -1/-1" (Massacre Girl). A delayed
    ability inside another keeps the outer one's condition."""
    out: dict[int, object] = {}
    for node in _iter_typed_nodes(root):
        if tag_of(node) != "CreateDelayedTrigger":
            continue
        condition = getattr(node, "condition", None)
        for inner in _iter_typed_nodes(getattr(node, "effect", None)):
            out.setdefault(id(inner), condition)
    return out


def exiles_what_it_hits_instead(unit: AbilityUnit) -> tuple[str, ...] | None:
    """The core types of the objects an ability's own replacement exiles
    instead of putting into a graveyard (CR 614.1a: "Effects that use the word
    'instead' are replacement effects"), ``()`` for any object it acts on, or
    ``None`` where it sets up no such replacement: "If that creature would die
    this turn, exile it instead" (Lava Coil: any it hits, ``()``); "If a
    creature dealt damage this way would die this turn, exile it instead"
    (Anger of the Gods, Annihilating Fire: ``("Creature",)``, so a planeswalker
    it damages still goes to the graveyard). phase types the clause as an
    ``AddTargetReplacement`` whose replacement watches a ``Moved`` event bound
    for a graveyard, on ``SelfRef`` (the object the replacement is on) or
    ``And[SelfRef, filter]``, and exiles the object instead. A card-wide
    replacement (Kalitas, Traitor of Ghet's static) is a unit of its own and
    is not this."""
    for node in unit.iter_typed():
        if tag_of(node) != "AddTargetReplacement":
            continue
        rep = getattr(node, "replacement", None)
        if (
            not isinstance(rep, TypedMirrorNode)
            or replacement_event_tag(rep) != "Moved"
            or getattr(rep, "destination_zone", None) != "Graveyard"
        ):
            continue
        body = getattr(getattr(rep, "execute", None), "effect", None)
        if (
            tag_of(body) in ("ChangeZone", "ChangeZoneAll")
            and getattr(body, "destination", None) == "Exile"
        ):
            valid = getattr(rep, "valid_card", None)
            parts = getattr(valid, "filters", None) if tag_of(valid) == "And" else ()
            return tuple(
                kind
                for part in parts or ()
                if tag_of(part) != "SelfRef"
                for kind in filter_core_types(part)
            )
    return None


def graveyard_exile_replacement_side(
    unit: AbilityUnit,
) -> Literal["you", "opponents", "any"] | None:
    """Whose graveyard a "would be put into a graveyard … exile it instead"
    replacement empties (CR 614.1a): "If a card would be put into an
    opponent's graveyard from anywhere, exile it instead" (Leyline of the
    Void, Dauthi Voidwalker) reads ``"opponents"``; any card's (Rest in
    Peace) ``"any"``; your own cards' ``"you"``. A graveyard is its owner's
    (CR 404.1), so the side is the card filter's ``Owned`` property: a "would
    die" replacement naming only the creature's CONTROLLER ("If a creature an
    opponent controls would die, exile it instead" — Kalitas, Gisa) keeps a
    creature off the battlefield-to-graveyard path, not out of a graveyard,
    and reads ``None``, as does any other unit and the card's own "if this
    would be put into a graveyard" replacement (a ``SelfRef`` card filter)."""
    if unit.origin != "replacement" or replacement_event_tag(unit.node) != "Moved":
        return None
    if getattr(unit.node, "destination_zone", None) != "Graveyard":
        return None
    if not any(
        tag_of(c.node) in ("ChangeZone", "ChangeZoneAll")
        and getattr(c.node, "destination", None) == "Exile"
        for c in unit.effects
    ):
        return None
    filt = getattr(unit.node, "valid_card", None)
    if not _present(filt) or filt is None:
        return "any"
    if tag_of(filt) not in ("Typed", "Or", "And"):
        return None
    parts = getattr(filt, "filters", None) if tag_of(filt) in ("Or", "And") else None
    owners = [filter_owned_controller(p) for p in (parts or (filt,))]
    if not any(owners):
        return None
    sides = {controller_side(o) for o in owners if o}
    if "you" in sides:
        return "you"
    if sides & {"opponents", "chosen"}:
        return "opponents"
    return "any"


#: What an exile out of a graveyard reads as (:func:`graveyard_exile_kind`):
#: graveyard hate at a scope, or an exile out of your own graveyard.
GraveyardExile = Literal["opponents", "any", "own"]


#: An ownerless graveyard exile's ``ConceptNode.scope`` the overlay's
#: ``graveyard_owner`` arm re-read off its clause, as what the exile reads as.
_GY_OWNER_SCOPE: dict[str, GraveyardExile] = {
    "you": "own",
    "opponents": "opponents",
    "any": "any",
}


def effect_doer(node: object) -> str | None:
    """The controller tag of the player an effect names as the one doing it
    ("That player exiles an instant or sorcery card from their graveyard" —
    Wildfire Devils' ``actor``, a ``ChosenPlayer``), the tag of a player
    reference that is no filter ("Target opponent exiles a creature they
    control" — Strategic Betrayal's ``ParentTarget``, the player the ability
    targets), or ``None`` when the effect's controller does it.
    (:func:`effect_actor_scope` is the player an effect acts ON, read off its
    wrapper.)"""
    actor = getattr(node, "actor", None)
    if not isinstance(actor, MirrorVariant) or actor.key != "Player":
        return None
    player = _variant_field(actor.inner, "player")
    if tag_of(player) in ("Typed", "Or", "And"):
        return filter_controller(player)
    return tag_of(player)


def graveyard_exile_kind(
    node: TypedMirrorNode, scope: str | None = None
) -> GraveyardExile | None:
    """What an effect that answers its target (:func:`answers_its_target`)
    reads as when it exiles out of a graveyard, or ``None`` when it doesn't:

    * ``"opponents"`` — hate on an opponent's graveyard, or a player's the
      card picks ("exile target player's graveyard" — Bojuka Bog, Angel of
      Finality; "exile all cards from target player's graveyard" —
      Necromancer's Covenant);
    * ``"any"`` — hate on a card from a graveyard, or all of them ("exile up
      to one target card from a graveyard" — Afterthought Sentry,
      Necrogenesis; "exile all graveyards" — Rest in Peace);
    * ``"own"`` — no hate: your own graveyard, a card an earlier clause named
      (the discarded card Necropotence exiles), or a player exiling from their
      own (Living Death's mass reanimation; the card of their choice a random
      player exiles for Wildfire Devils to copy — the player doing the
      exile is the graveyard's owner).

    Each half of a compound target names its own graveyard (Spelltwine: "…
    from your graveyard and … from an opponent's graveyard"); a half that is
    yours makes the exile ``"own"``. The owner is the filter's ``Owned``
    property, else its controller (:func:`controller_side`). A filter naming no
    owner reads ``scope``, its concept's corrected scope (:func:`corrected_scope`):
    the overlay's ``graveyard_owner`` re-read of the owner phase dropped ("from
    that player's graveyard" — Skullsnatcher; "from defending player's
    graveyard" — Grime Gorger; "from a graveyard" — Savior of Ollenbock)."""
    filt = effect_filter(node)
    origin, _ = change_zone_dirs(node)
    in_gy = "Graveyard" in filter_inzone_zones(filt)
    if origin != "Graveyard" and not in_gy:
        return None
    if tag_of(filt) == "Player":
        return "opponents"
    owners = filter_owners(filt)
    if not any(owners) and scope in _GY_OWNER_SCOPE:
        return _GY_OWNER_SCOPE[scope]
    if (doer := effect_doer(node)) is not None and set(owners) == {doer}:
        return "own"
    sides = {controller_side(o) for o in owners}
    if "you" in sides:
        return "own"
    if sides & {"opponents", "chosen"}:
        return "opponents"
    if (
        not any(owners)
        and tag_of(filt) in ("Typed", "Or", "And")
        and (in_gy or tag_of(node) == "ChangeZoneAll")
    ):
        return "any"
    return "own"


def cast_trigger_origin(trig: object) -> tuple[str, str] | None:
    """The zone condition a cast trigger puts on where the spell was cast from,
    as ``(comparator, zone)``: "Whenever you cast a spell from exile" (Faldorn,
    Dread Wolf Herald) is ``("Equals", "Exile")``; paradox's "from anywhere
    other than your hand" (Vega, the Watcher) ``("NotEquals", "Hand")``.
    ``None`` when the trigger names no origin. CR 601.2a."""
    origin = getattr(trig, "spell_cast_origin", MISSING)
    if not _present(origin) or origin is None:
        return None
    zone = getattr(origin, "data", None)
    comparator = tag_of(origin)
    if isinstance(zone, str) and comparator is not None:
        return comparator, zone
    return None


# ── end spell classes, granted keywords, land-type grants, graveyard exiles ──


# ── Keyword subjects, damage amplifiers, triggering-player punishers ──


def keyword_subject(kw: str) -> str:
    """phase's keyword spelling as a signal subject — lower case, one space
    between words (``DoubleStrike`` → ``"double strike"``, ``Haste`` →
    ``"haste"``): the granted keyword a keyword-grant ident names. ``""`` for
    none."""
    out: list[str] = []
    for i, ch in enumerate(kw):
        if ch.isupper() and i and kw[i - 1].islower():
            out.append(" ")
        out.append(ch.lower())
    return "".join(out).strip()


def effect_damage_amplifier(
    node: object,
) -> tuple[str, str | None, str | None] | None:
    """``(modification, recipient scope, source controller)`` of a damage
    replacement an EFFECT sets up for later (CR 614.1a: "Effects that use the
    word 'instead' are replacement effects"), or ``None``. Two phase shapes:

    * an ``AddTargetReplacement`` whose ``replacement`` is a ``DamageDone``
      replacement — the one-shot "this turn" doubler a spell or ability
      creates (Isengard Unleashed's triple, Goblin Goliath's activated
      double, a Saga chapter's);
    * a ``CreateDamageReplacement`` carrying a ``modification`` (Desperate
      Gambit's won flip: "the next time that source would deal damage this
      turn, it deals double that damage instead").

    The modification is the tag (``Double`` / ``Triple`` / ``Plus`` …), the
    recipient scope :func:`damage_filter_scope` of the recipient filter, the
    source controller :func:`filter_controller` of the source filter. A
    replacement with no modification (a redirect or prevention shield) is
    ``None``.
    """
    t = tag_of(node)
    if t == "AddTargetReplacement":
        rep = getattr(node, "replacement", None)
        if not isinstance(rep, TypedMirrorNode):
            return None
        if replacement_event_tag(rep) != "DamageDone":
            return None
        mod = replacement_damage_mod(rep)
        if mod is None:
            return None
        return (
            mod,
            damage_filter_scope(rep, "damage_target_filter"),
            filter_controller(getattr(rep, "damage_source_filter", None)),
        )
    if t == "CreateDamageReplacement":
        mod = tag_of(getattr(node, "modification", None))
        if mod is None or not isinstance(node, TypedMirrorNode):
            return None
        return (
            mod,
            damage_filter_scope(node, "target_filter"),
            filter_controller(getattr(node, "source_filter", None)),
        )
    return None


#: Player tags naming "that player" — a player an ability picked out of its
#: trigger event or its wrapper's player loop, resolved against the unit.
THAT_PLAYER_TAGS: frozenset[str] = frozenset({"TriggeringPlayer", "ScopedPlayer"})
#: The effects that hurt the player they name — damage (CR 120.3a: damage to
#: a player makes them lose that much life), life loss (119.3), a discard
#: (701.9a) and a mill (701.17a).
_HURTS_PLAYER_TAGS: frozenset[str] = frozenset(
    {"DealDamage", "LoseLife", "Discard", "Mill"}
)


def hurts_triggering_player(node: object) -> bool:
    """Whether an effect anywhere under ``node`` (a trigger's ``execute``) hurts
    the player the trigger names, phase's ``TriggeringPlayer``: damage, life
    loss, a discard or a mill aimed at that player
    (:data:`_HURTS_PLAYER_TAGS` — Eidolon of the Great Revel's damage,
    Phyrexian Tyranny's life loss), or "that player sacrifices" (a
    ``Sacrifice`` whose filter "that player" controls, :data:`THAT_PLAYER_TAGS`
    — Liesa, Oppression). The caller gates which trigger event it reads."""
    for n in _iter_typed_nodes(node):
        t = tag_of(n)
        if t in _HURTS_PLAYER_TAGS and recipient_tag(n) == "TriggeringPlayer":
            return True
        if t == "Sacrifice" and (
            filter_controller(getattr(n, "target", None)) in THAT_PLAYER_TAGS
        ):
            return True
    return False


def watches_enchanted_opponent(enchant: object, trig: object) -> bool:
    """Whether a trigger DEFINITION watches an Aura's enchanted player
    (``valid_target: AttachedTo``) and that player is an opponent. CR 303.4:
    an Aura names no side, so the card says it — an "Enchant opponent" filter
    (Psychic Possession's "Whenever enchanted opponent draws a card, you may
    draw a card"), or an "Enchant player" whose trigger hurts a player other
    than you (:data:`_HURTS_PLAYER_TAGS` — Curse of Fool's Wisdom's "Whenever
    enchanted player draws a card, they lose 2 life and you gain 2 life"). An
    "Enchant player" that only helps its player stays unsided (``False``)."""
    if tag_of(getattr(trig, "valid_target", None)) != "AttachedTo":
        return False
    etag = tag_of(enchant)
    if etag == "Typed":
        return filter_controller(enchant) in OPPONENT_ACTOR_TAGS
    if etag != "Player":
        return False
    return any(
        tag_of(n) in _HURTS_PLAYER_TAGS
        and recipient_tag(n) not in (None, "Controller", "You")
        for n in _iter_typed_nodes(getattr(trig, "execute", None))
    )


def punishes_triggering_caster(trig: object) -> bool:
    """Whether a trigger DEFINITION is the SYMMETRIC cast punisher: a
    ``SpellCast`` / ``SpellCastOrCopy`` trigger with no player restriction
    ("whenever a player casts …", no ``valid_target``) whose effect hurts the
    player who cast — damage, life loss, a discard or a mill aimed at
    ``TriggeringPlayer``, or "that player sacrifices" (Eidolon of the Great
    Revel, Pyrostatic Pillar, Liesa, Oppression, Aether Barrier). A
    symmetric trigger that pays you (Niv-Mizzet, Parun; the lifegain
    trinkets), helps the caster (Glademuse) or costs you (Ebon Drake) is
    not one (:func:`hurts_triggering_player`). The opponent-restricted form
    is :func:`is_opponent_cast_trigger_def`.
    """
    if not isinstance(trig, TypedMirrorNode):
        return False
    if trigger_def_event(trig) not in ("cast_spell", "spellcastorcopy"):
        return False
    vt = getattr(trig, "valid_target", None)
    if _present(vt) and tag_of(vt) is not None:
        return False
    return hurts_triggering_player(getattr(trig, "execute", None))


#: The combat-status predicates only a creature carries (CR 508.1a: creatures
#: attack; CR 506.4: an attacking, blocking or blocked object is a creature).
_COMBAT_CREATURE_PREDICATES: frozenset[str] = frozenset(
    {"Attacking", "Blocking", "Blocked", "Unblocked"}
)


def filter_names_creatures(filt: object) -> bool:
    """Whether a filter names creatures: the Creature core type, a creature type
    alone ("Other Spiders you control" — Cosmic Spider-Man; CR 205.3m: creatures
    and kindreds share their subtypes, the creature types), or a combat status
    only a creature has ("Attacking tokens you control" — Neyali, Suns'
    Vanguard; :data:`_COMBAT_CREATURE_PREDICATES`)."""
    if "Creature" in filter_core_types(filt):
        return True
    if any(s.lower() in CREATURE_TYPES for s in filter_subtypes(filt)):
        return True
    return bool(_COMBAT_CREATURE_PREDICATES & set(filter_predicates(filt)))


#: The core types a filter can name that are no creature by themselves: an
#: object filter naming only these ("target artifact", "a land") is read as no
#: creature, the noncreature permanents and spells.
NONCREATURE_CORE_TYPES: frozenset[str] = frozenset(
    {
        "Artifact",
        "Enchantment",
        "Land",
        "Planeswalker",
        "Battle",
        "Instant",
        "Sorcery",
        "Kindred",
    }
)

#: The filter tags that name a player, never an object on the battlefield.
_PLAYER_FILTER_TAGS: frozenset[str] = frozenset(
    {
        "Player",
        "Controller",
        "Opponent",
        "EachPlayer",
        "EachOpponent",
        "TargetPlayer",
        "DefendingPlayer",
        "Owner",
        "ScopedPlayer",
        # a player an earlier clause or the event names ("that creature's
        # controller", "that player")
        "ParentTargetController",
        "ParentTargetOwner",
        "TriggeringPlayer",
        "DeclaredPlayer",
        "SourceChosenPlayer",
        "EventTargetController",
        "TriggeringSpellController",
        "PostReplacementSourceController",
        "AttackedPlayerOrPlaneswalker",
    }
)


def filter_can_name_creature(filt: object, *, self_is_creature: bool) -> bool | None:
    """Whether an object filter can name a creature on the battlefield: ``True``
    for the Creature or Permanent type, a creature type (CR 205.3m), a filter
    with properties and no type, or any target; ``False`` for a "non-creature",
    a filter naming only :data:`NONCREATURE_CORE_TYPES`, only other subtypes
    ("a Swamp"), or a player; ``None`` when the filter alone can't say (a
    back-reference such as "it", or a filter phase left empty), for the caller
    to read off its own context. ``SelfRef`` is the card itself, a creature
    when ``self_is_creature``. ``Or`` names one when any arm does, ``And`` when
    no arm rules it out."""
    tag = tag_of(filt)
    if tag == "Typed":
        if "Creature" in filter_non_types(filt):
            return False
        cores = filter_core_types(filt)
        if "Creature" in cores or "Permanent" in cores:
            return True
        if any(c in NONCREATURE_CORE_TYPES for c in cores):
            return False
        if filter_subtypes(filt):
            # a creature type, or a combat status only a creature has
            return filter_names_creatures(filt)
        if not list_field(filt, "type_filters") and not list_field(filt, "properties"):
            return None
        return True
    if tag in ("Or", "And"):
        parts = [
            filter_can_name_creature(f, self_is_creature=self_is_creature)
            for f in list_field(filt, "filters")
        ]
        if tag == "Or":
            if any(parts):
                return True
            return None if None in parts else False
        if False in parts:
            return False
        return None if None in parts else True
    if tag == "SelfRef":
        return self_is_creature
    if tag in ("Any", "AnyTarget"):
        return True
    if tag in _PLAYER_FILTER_TAGS:
        return False
    return None


def attacks_your_opponents(filt: object) -> bool:
    """Whether a filter is the creatures attacking your opponents ("Creatures
    attacking your opponents have double strike" — Blast-Furnace Hellkite): an
    ``Attacking`` property whose defender is an opponent. Your attackers are
    among them, whoever else's are (CR 508.1a)."""
    return any(
        tag_of(prop) == "Attacking" and getattr(prop, "defender", None) == "Opponent"
        for prop in list_field(filt, "properties")
    )


# ── end keyword subjects, damage amplifiers, triggering-player punishers ──


# ── Borrow-and-cast theft and untap riders ──
# Two joins over one ability unit's effect chain. ``steals_card_to_cast``:
# the borrow-and-cast theft — a card another player owns leaves its zone into
# exile and the same unit lets YOU cast or play it (Court of Locthwain,
# Brainstealer Dragon, Daxos of Meletis, Gonti, Psychic Theft, Hostage Taker,
# Spelljack). CR 108.3: the card keeps its owner, so this is casting what you
# don't own, never a control change (CR 110.2). ``untap_rider_targets``: the
# untap of ONE creature the effect itself names — the enchanted / equipped
# creature (Freed from the Real, Instill Energy) or "untap it" after the
# effect's own pump / counter / attach on a target (Bull's Strength, Stony
# Strength), the shapes ``_iter_untap_targets`` leaves to its TargetOnly
# threading.

#: Library-to-exile effects whose ``player`` names whose library the card
#: leaves (:func:`exiled_library_side`): an exile from the top, a
#: look-and-exile dig, an exile-until.
LIBRARY_EXILE_TAGS: frozenset[str] = frozenset({"ExileTop", "Dig", "ExileFromTopUntil"})
#: ``player`` tags naming a player the card picks out, who may be you: a target
#: player, a back-reference to a target or its controller.
_PICKED_PLAYER_TAGS: frozenset[str] = TARGETED_PLAYER_TAGS | {"ParentTargetController"}
#: A ``GrantCastingPermission`` grantee that is not the controller: "its owner
#: may cast it" (Release to the Wind, Elite Spellbinder) returns the card.
_OTHER_PLAYER_GRANTEES: frozenset[str] = frozenset(
    {"ObjectOwner", "OriginalController"}
)


def _that_player_is_other(unit: AbilityUnit, node: object, tag: str | None) -> bool:
    """Whether a "that player" tag names someone other than you: a trigger
    watching opponents (:func:`triggering_player_side` — Mind's Dilation), a
    combat-damage-to-a-player trigger with no player restriction (a source of
    yours damages an opponent — Daxos, Ragavan, Thief of Sanity), or a
    ``ScopedPlayer`` bound by a wrapper's player loop
    (:func:`effect_owner_player_scope` — Ixhel's "each opponent who …")."""
    if tag == "TriggeringPlayer":
        side = triggering_player_side(unit)
        if side is not None:
            return side == "opponents"
        return unit.trigger_event == "deals_damage"
    if tag == "ScopedPlayer":
        return (
            unit.trigger_event == "deals_damage"
            or effect_owner_player_scope(unit.node, node) is not None
        )
    return False


#: Whose library a library-to-exile effect takes from (:func:`exiled_library_side`).
LibrarySide = Literal["you", "opponents", "each", "chosen"]


def exiled_library_side(
    root: object, node: object, unit: AbilityUnit | None = None
) -> LibrarySide:
    """Whose library a library-to-exile effect ``node`` (:data:`LIBRARY_EXILE_TAGS`)
    owned by ``root`` takes from, read off its ``player`` and the actor of the
    wrapper that owns it (:func:`effect_owner_player_scope`):

    * ``"opponents"`` — an opponent filter or actor tag ("the top card of
      target opponent's library" — Court of Locthwain, Gonti), "that player"
      when ``unit`` places them on the opponents' side
      (:func:`_that_player_is_other` — Thief of Sanity, Daxos), or a
      controller-relative ``player`` under an opponent wrapper (Brainstealer
      Dragon's "each opponent", phase v0.86.0);
    * ``"each"`` — a controller-relative ``player`` under an every-player
      wrapper (Extract Power, Share the Spoils): yours among the rest;
    * ``"chosen"`` — a player the card picks out, who may be you: a target
      player or a back-reference to a target (:data:`_PICKED_PLAYER_TAGS`), a
      target-player wrapper, a player filter naming no controller, or "that
      player" the unit doesn't place (no ``unit`` for a granted body);
    * ``"you"`` — your own library (Valakut Exploration, Act on Impulse).

    An impulse read wants ``"you"`` / ``"each"``; a theft read
    ``"opponents"`` / ``"each"``."""
    player = getattr(node, "player", None)
    tag = tag_of(player)
    if tag in THAT_PLAYER_TAGS:
        if unit is not None and _that_player_is_other(unit, node, tag):
            return "opponents"
        return "chosen"
    if tag == "Typed":
        side = filter_controller_side(player) or "chosen"
    else:
        side = controller_side(tag) or (
            "chosen" if tag in _PICKED_PLAYER_TAGS else "you"
        )
    if side != "you":
        return side
    wrapper = effect_owner_player_scope(root, node)
    if wrapper is None:
        return "you"
    if wrapper in OPPONENT_WRAPPER_ACTORS or controller_side(wrapper) == "opponents":
        return "opponents"
    return "chosen" if controller_side(wrapper) == "chosen" else "each"


def _picks_other_players_card(unit: AbilityUnit) -> bool:
    """Whether a sibling of the unit picks the card a back-referenced exile
    takes out of another player's hidden zone or off the stack: a hand reveal
    of a target / opposing player (Psychic Theft, Covetous Urge), a choice
    from a targeted player's or an opponent's zone, or a counterspell whose
    countered spell is then exiled (Spelljack, Kheru Spellsnatcher)."""
    for c in unit.effects:
        tag = tag_of(c.node)
        if tag == "RevealHand":
            target = getattr(c.node, "target", None)
            if tag_of(target) in ("Player", "TargetPlayer") or (
                filter_controller_side(target) in ("opponents", "chosen")
            ):
                return True
        if tag == "ChooseFromZone" and getattr(c.node, "zone_owner", None) in (
            "TargetedPlayer",
            "Opponent",
        ):
            return True
        if tag in ("Counter", "CounterAll"):
            return True
    return False


def _gathers_other_players_cards(unit: AbilityUnit) -> bool:
    """Whether the unit's tracked set ("those cards") is the cards a chain of
    choices gathered out of another player's zones: phase's ``ChooseFromZone``
    with a ``gather_role`` over a targeted player's or an opponent's zone
    ("target opponent exiles the top card of their library, a card at random
    from their graveyard, and a card at random from their hand" —
    Crabomination)."""
    return any(
        tag_of(c.node) == "ChooseFromZone"
        and getattr(c.node, "gather_role", None) is not None
        and getattr(c.node, "zone_owner", None) in ("TargetedPlayer", "Opponent")
        for c in unit.effects
    )


def _exiles_countered_spell(unit: AbilityUnit) -> bool:
    """Whether the unit counters a spell and exiles it instead of putting it into
    its owner's graveyard (Dissipate, Force of Negation): a ``Counter`` followed by
    a ``ChangeZone`` that exiles its ``ParentTarget`` from no named zone, the form
    ``misparsed_shapes`` writes the "instead" in. A countered spell goes to its
    owner's graveyard (CR 701.6a); "instead" replaces that (614.1a), so the
    clause's "graveyard" names a zone the spell never reaches."""
    first = next(
        (i for i, c in enumerate(unit.effects) if tag_of(c.node) == "Counter"), None
    )
    return first is not None and _exiles_its_spell(unit.effects[first + 1 :])


def _exiles_its_spell(effects: Iterable[ConceptNode]) -> bool:
    """A ``ChangeZone`` that exiles its ``ParentTarget`` (a countered or cast
    spell) from no named zone: the form ``misparsed_shapes`` writes an "exile it
    instead" in."""
    return any(exiles_its_spell(c.node) for c in effects)


def exiles_its_spell(node: object) -> bool:
    """Whether one instruction is a ``ChangeZone`` that exiles its
    ``ParentTarget`` from no named zone: the form ``misparsed_shapes`` writes
    an "exile it instead" in (Dissipate's countered spell)."""
    if tag_of(node) != "ChangeZone":
        return False
    origin, dest = change_zone_dirs(cast("TypedMirrorNode", node))
    return (
        dest == "Exile"
        and origin is None
        and tag_of(getattr(node, "target", None)) == "ParentTarget"
    )


#: phase's ``countered_spell_zone`` -> where a countered spell goes instead of
#: its owner's graveyard (CR 701.6a, 614.1a: "instead").
_COUNTERED_ZONES: dict[str, str] = {
    "Hand": "hand",
    "Exile": "exile",
    "Graveyard": "graveyard",
}


#: phase's counter kind of a time counter (CR 702.62a: suspend's counters).
_TIME_COUNTER = "time"


def countered_spell_destination(node: object, later: Iterable[object]) -> str:
    """Where a spell a ``Counter`` instruction counters goes (CR 701.6a: "A
    countered spell is put into its owner's graveyard"): ``graveyard`` by the
    rule, or where the text puts it "instead" (CR 614.1a): phase's
    ``countered_spell_zone`` (``hand`` — Remand; ``library_top`` — Memory
    Lapse; ``library_bottom`` — Spell Crumple; ``exile``), or ``exile`` where
    a later instruction of the same ability exiles the countered spell
    (:func:`exiles_its_spell`: Dissipate, Force of Negation), ``suspended``
    where that exile puts time counters on it (Delay). ``later`` is the
    ability's instructions after ``node``, in order."""
    zone = getattr(node, "countered_spell_zone", None)
    tag = tag_of(zone)
    if tag == "Library":
        position = tag_of(getattr(zone, "position", None))
        return "library_bottom" if position == "Bottom" else "library_top"
    if tag in _COUNTERED_ZONES:
        return _COUNTERED_ZONES[tag]
    exile = next((n for n in later if exiles_its_spell(n)), None)
    if exile is None:
        return "graveyard"
    counters = list_field(exile, "enter_with_counters")
    if any(
        isinstance(c, (list, tuple)) and c and c[0] == _TIME_COUNTER for c in counters
    ):
        # "exile it with three time counters on it … it gains suspend" (Delay):
        # a suspended card is cast again as its last time counter is removed
        # (CR 702.62a, 702.62b)
        return "suspended"
    return "exile"


def stack_object_kinds(filt: object) -> frozenset[str]:
    """What a filter can name on the stack: ``spell`` (phase's ``StackSpell``,
    or a card in the Stack zone — Disallow's "target spell, activated ability,
    or triggered ability"; CR 112.1: "A spell is a card on the stack"),
    ``activated`` and ``triggered`` (phase's ``StackAbility`` by its ``kind``;
    one with no kind names both, CR 113.9: "Activated and triggered abilities
    on the stack can be countered by effects that specifically counter
    abilities"). An ``Or`` or ``And`` names what its arms name; a filter that
    names nothing on the stack names nothing here."""
    tag = tag_of(filt)
    if tag in ("Or", "And"):
        return frozenset().union(
            *(stack_object_kinds(f) for f in list_field(filt, "filters"))
        )
    if tag == "StackSpell":
        return frozenset({"spell"})
    if tag == "StackAbility":
        kind = getattr(filt, "kind", None)
        if kind == "Activated":
            return frozenset({"activated"})
        if kind == "Triggered":
            return frozenset({"triggered"})
        return frozenset({"activated", "triggered"})
    if tag == "Typed" and "Stack" in filter_inzone_zones(filt):
        return frozenset({"spell"})
    return frozenset()


def stack_object_side(filt: object) -> TargetingSide:
    """Whose spell or ability a stack filter names: ``opponents`` or ``you``
    where its controller says (a typed filter's, :func:`filter_controller_side`;
    a ``StackAbility``'s own ``controller``: "activated ability an opponent
    controls"), else ``any``. An ``Or`` is one side only where every arm is;
    an ``And`` takes the side a part names."""
    tag = tag_of(filt)
    if tag in ("Or", "And"):
        sides = {stack_object_side(f) for f in list_field(filt, "filters")}
        if tag == "And":
            sides -= {"any"}
        return sides.pop() if len(sides) == 1 else "any"
    if tag == "StackAbility":
        side = controller_side(getattr(filt, "controller", None))
    elif tag == "Typed":
        side = filter_controller_side(filt)
    else:
        side = None
    return side if side in ("you", "opponents") else "any"


def unless_pay_of(root: object, node: object) -> object | None:
    """The "unless [a player] pays" an instruction is held by (CR 118.12a):
    the ``unless_pay`` of the wrapper that owns it (Mana Leak's "Counter target
    spell unless its controller pays {3}"), else of the ability itself or its
    trigger's ``execute`` (Frost Titan's "counter that spell or ability unless
    its controller pays {2}"); ``None`` for none."""
    own = effect_wrapper_field(root, node, "unless_pay")
    if own is not None:
        return own
    return next(
        (
            getattr(h, "unless_pay", None)
            for h in _ability_heads(root)
            if _present(getattr(h, "unless_pay", None))
        ),
        None,
    )


def diverts_from_graveyard(unit: AbilityUnit) -> bool:
    """Whether the unit's "graveyard" is one a card never reaches: a destination a
    replacement (CR 614.1a, "instead") takes its card or spell away from, not a
    graveyard the card plays with. A counterspell exiling what it counters
    (:func:`_exiles_countered_spell`), a cast trigger exiling the spell it watches
    "instead of putting it into your graveyard as it resolves" (Goliath
    Daydreamer), phase's ``ExileResolvingSpellInsteadOfGraveyard`` anywhere in the
    unit (Feather, the Redeemed) or the clause phase parks, as the recovery grammar
    reads it (``exile_instead``: Forger's Foundry's mana rider), and a replacement
    of this card's own discard ("put it onto the battlefield instead of putting it
    into your graveyard" — Loxodon Smiter; madness's own, which "exiles it instead
    of putting it into their graveyard", CR 702.35a). A replacement of any card's
    move to a graveyard (Rest in Peace, Leyline of the Void) is graveyard hate, not
    this."""
    if _exiles_countered_spell(unit):
        return True
    # the cast spell is the trigger's own object only for its first effect; a later
    # ParentTarget names that effect's object (Spellweaver Volute's enchanted card)
    if unit.trigger_event == "cast_spell" and _exiles_its_spell(unit.effects[:1]):
        return True
    if any(
        tag_of(n) == "ExileResolvingSpellInsteadOfGraveyard" for n in unit.iter_typed()
    ):
        return True
    if any(c.recovered_by == "exile_instead" for c in unit.effects):
        return True  # the same clause phase parked, read by the recovery grammar
    return (
        unit.origin == "replacement"
        and replacement_event_tag(unit.node) == "Discard"
        and tag_of(getattr(unit.node, "valid_card", None)) == "SelfRef"
    )


def _exiles_other_players_card(unit: AbilityUnit, node: TypedMirrorNode) -> bool:
    """Whether a ``ChangeZone`` / ``ChangeZoneAll`` to exile takes a card you
    don't own (or needn't own): out of an opponent's hand, graveyard or
    library (Author of Shadows, Fiend of the Shadows' "that player exiles a
    card from their hand"), a back-referenced card a sibling picked
    (:func:`_picks_other_players_card`), or a battlefield permanent the
    target filter doesn't restrict to yours (Hostage Taker, Abstruse
    Appropriation, Heartless Conscription). The source itself, a card in
    your own graveyard or hand (Savvy Trader) and the triggering spell
    (Possibility Storm) are not."""
    origin, dest = change_zone_dirs(node)
    if dest != "Exile":
        return False
    target = getattr(node, "target", None)
    tag = tag_of(target)
    if tag == "ParentTarget":
        return _picks_other_players_card(unit)
    if tag == "TrackedSet":
        return _gathers_other_players_cards(unit)
    if tag not in ("Typed", "Or", "And"):
        return False
    owner = filter_controller(target)
    if owner in THAT_PLAYER_TAGS:
        return _that_player_is_other(unit, node, owner)
    side = filter_controller_side(target)
    if side == "you":
        return False
    if origin in ("Hand", "Graveyard", "Library") or filter_inzone_zones(target):
        return side in ("opponents", "chosen")
    return origin in (None, "Battlefield")


def lets_you_play_exiled(c: ConceptNode) -> bool:
    """Whether an effect lets the CONTROLLER play or cast a card an effect of
    the same ability exiled: a ``PlayFromExile`` casting permission no other
    player is granted (:data:`_OTHER_PLAYER_GRANTEES` — not Release to the
    Wind's "its owner may cast it"), or a cast-from-zone permission ("you may
    cast a spell from among them" — Etali, Primal Storm) that doesn't name
    your own hand or graveyard (CR 601.2: casting a spell; the card exiled
    keeps its owner, CR 108.3). Typed nodes only: a permission phase parked
    as a residue doesn't say who may play the card ("that creature's
    controller may play that card" — Curse of Hospitality)."""
    tag = tag_of(c.node)
    if tag == "GrantCastingPermission":
        grantee = getattr(c.node, "grantee", MISSING)
        return permission_tag(c.node) == "PlayFromExile" and (
            not _present(grantee) or tag_of(grantee) not in _OTHER_PLAYER_GRANTEES
        )
    if tag == "CastFromZone":
        return filter_controller_side(getattr(c.node, "target", None)) != "you"
    return False


def steals_card_to_cast(unit: AbilityUnit) -> ConceptNode | None:
    """The effect of ``unit`` that takes a card another player owns into exile
    when the same unit lets you cast or play it — the borrow-and-cast theft
    (CR 108.3: you cast a card you don't own; no control change). The exile
    is a dig of a library that isn't yours alone (:func:`exiled_library_side`)
    or a zone change of a card you don't own
    (:func:`_exiles_other_players_card`); the permission is
    :func:`lets_you_play_exiled`. ``None`` for a self-impulse (Valakut
    Exploration: your own library), a "its owner may cast it" exile (Release
    to the Wind) and a cast from your own graveyard (Goblin Dark-Dwellers)."""
    if not any(lets_you_play_exiled(c) for c in unit.effects):
        return None
    for c in unit.effects:
        tag = tag_of(c.node)
        if tag in LIBRARY_EXILE_TAGS and exiled_library_side(
            unit.node, c.node, unit
        ) in ("opponents", "each"):
            return c
        if tag in ("ChangeZone", "ChangeZoneAll") and _exiles_other_players_card(
            unit, c.node
        ):
            return c
    return None


#: Effects on a target that an "untap it" (``ParentTarget``) rider follows:
#: a pump, a counter, an attach, a removal from combat (Reconnaissance), an
#: animation (Avatar Kyoshi, Earthbender's "earthbend 8, then untap that land").
_UNTAP_RIDER_HOSTS: frozenset[str] = frozenset(
    {"Pump", "GenericEffect", "PutCounter", "Attach", "RemoveFromCombat", "Animate"}
)
#: The static modifications a ``GenericEffect`` host carries besides a pump or a
#: keyword: a color change ("Target creature becomes blue" — Cerulean Wisps) or
#: an animation ("target noncreature artifact you control becomes a 0/0 artifact
#: creature … Untap it" — Living Brain, Mechanical Marvel).
_UNTAP_RIDER_HOST_MODS: frozenset[str] = frozenset(
    {"SetColor", "AddColor", "SetPower", "SetToughness", "AddType"}
)


def untap_rider_targets(unit: AbilityUnit) -> Iterator[tuple[object, TypedMirrorNode]]:
    """``(target filter, SetTapState node)`` for each Untap in ``unit`` whose
    target is ONE creature the effect names itself: the enchanted or
    equipped creature (Freed from the Real, Pemmin's Aura, Instill Energy —
    an ``EnchantedBy`` / ``EquippedBy`` filter), or "untap it" back-referring
    to the preceding host effect's target (:data:`_UNTAP_RIDER_HOSTS` —
    Bull's Strength's pump, Stony Strength's counter; a ``GenericEffect``
    host must carry a pump or keyword grant in the unit's statics). The
    caller decides what an opponent's creature means; a self-untap
    (``SelfRef`` — Thermo-Alchemist) is not one of these.

    Any rider back on the same object keeps the host ("Prevent all damage that
    would be dealt to it this turn. If it's renowned, untap it." — Enshrouding
    Mist), a color change hosts like a pump ("Target creature becomes blue
    until end of turn. Untap that creature." — Cerulean Wisps), and a "you may
    tap or untap that creature" choice untaps it too (Vedalken Anatomist's
    ``ChooseOneOf``)."""
    grants = any(
        c.concept in ("pump", "grant_keyword")
        or tag_of(c.node) in _UNTAP_RIDER_HOST_MODS
        for c in unit.statics
    )
    host: object | None = None
    for c in unit.effects:
        node = c.node
        tag = tag_of(node)
        target = getattr(node, "target", None)
        choices = (getattr(b, "effect", None) for b in list_field(node, "branches"))
        untap = next(
            (
                n
                for n in (node, *choices)
                if isinstance(n, TypedMirrorNode)
                and tag_of(n) == "SetTapState"
                and settap_state(n) == "Untap"
            ),
            None,
        )
        if untap is not None:
            utarget = getattr(untap, "target", None)
            if tag_of(utarget) == "Typed" and names_attached_object(utarget):
                yield utarget, untap
            elif tag_of(utarget) == "ParentTarget" and host is not None:
                yield host, untap
            continue
        if tag_of(target) not in ("Typed", "Or", "And"):
            # A second rider on the same object ("It gains reach … Untap it."
            # — Biosynthic Burst), or an effect naming no new object (a delayed
            # trigger, a draw, a back-reference), keeps the host.
            continue
        if tag in _UNTAP_RIDER_HOSTS and (tag != "GenericEffect" or grants):
            host = target
        else:
            host = None


# ── end borrow-and-cast theft and untap riders ──


# ── Evasion sites, land-type changers, subtype payoffs ──

#: The evasion keyword abilities (CR 509.1b: "a static ability an attacking
#: creature has that restricts what can block it") the ``evasion_self`` lane
#: names by kind, folded by :func:`normalised_keyword_name`: menace (CR
#: 702.111b), fear (702.36b), intimidate (702.13b), skulk (702.118b),
#: horsemanship (702.31b), shadow (702.28b) and landwalk in every spelling
#: phase writes (702.14c). Flying (702.9b) is left out as soft evasion.
EVASION_KEYWORD_KINDS: frozenset[str] = frozenset(
    {"menace", "fear", "intimidate", "skulk", "horsemanship", "shadow", "landwalk"}
)
#: The blocking-restriction static modes an attacker can carry, by kind:
#: "can't be blocked" is ``unblockable``; "can't be blocked except by …" /
#: "by …" / "unless all creatures defending player controls block it" leave
#: some blockers, so ``partial``. ``CantBeBlockedByMoreThan`` ("can't be
#: blocked by more than one creature") limits how MANY block, not what can, so
#: it maps to ``None``: seen, but no evasion.
_EVASION_MODE_KINDS: dict[str, str | None] = {
    "CantBeBlocked": "unblockable",
    "CantBeBlockedExceptBy": "partial",
    "CantBeBlockedBy": "partial",
    "CantBeBlockedUnlessAllBlock": "partial",
    "CantBeBlockedByMoreThan": None,
}
#: The ``affected`` shapes that name ONE creature: the card itself, a chosen
#: target, the triggering object, the tokens just made (each one a body of its
#: own). Any other filter is a population — a team, tribal or symmetric grant
#: (``team_evasion_grant`` / ``all_creatures_kw_grant``) — unless it is the
#: object an Equipment or Aura is attached to (:data:`ATTACHED_OBJECT_PREDICATES`).
_ONE_CREATURE_AFFECTED: frozenset[str] = frozenset(
    {"SelfRef", "ParentTarget", "TriggeringSource", "LastCreated", "TrackedSet"}
)
#: Conditions that never gate an attack: a creature only attacks during its
#: controller's turn (CR 506.2), so "During your turn, equipped creature … can't
#: be blocked" (Bilbo's Ring) is unconditional evasion.
_ATTACK_TURN_CONDITIONS: frozenset[str] = frozenset({"DuringYourTurn"})
#: Random-outcome nodes: evasion granted in one branch is chance, not a plan.
#: (Also read by :func:`parked_otherwise_weighed`, at this value: a die and a coin
#: flip, no vote.)
_CHANCE_TAGS: frozenset[str] = FLIP_COIN_TAGS | {"RollDie"}


class EvasionSite(NamedTuple):
    """One evasion a card carries or grants. ``kind`` is an
    :data:`EVASION_KEYWORD_KINDS` member, ``"unblockable"`` or ``"partial"``
    (``None`` for a blocking restriction that is not evasion); ``team`` marks a
    grant to a population rather than one creature; ``conditional`` marks one
    that holds only while a condition is met (an intervening-if trigger, a
    static's ``condition``, a level, a coin flip)."""

    kind: str | None
    team: bool
    conditional: bool


def list_field(node: object, name: str) -> list[Any]:
    """A node's list field, ``[]`` when absent or null — an absent optional field
    loads as the truthy :data:`MISSING` sentinel, so ``getattr(…) or ()`` would
    iterate it (``extra_keywords`` and some ``modifications`` default to it)."""
    value = getattr(node, name, None)
    return value if isinstance(value, list) else []


def evasion_keyword_kind(name: str) -> str | None:
    """The :data:`EVASION_KEYWORD_KINDS` kind a keyword spelling names — phase's
    or Scryfall's, folded by :func:`normalised_keyword_name` — or ``None``:
    every landwalk spelling ("Islandwalk", "Snow swampwalk", "Nonbasic
    landwalk", "Desertwalk" — CR 702.14c: a land type, or a type or supertype
    and "land") is ``"landwalk"``. A "… Walk" ability word (Bane's Invoker's
    "Wind Walk") names no land and is no landwalk."""
    kw = normalised_keyword_name(name)
    if kw in EVASION_KEYWORD_KINDS:
        return kw
    land = kw.removesuffix("walk")
    if land != kw and (
        land.endswith("land") or any(land.endswith(t) for t in LAND_SUBTYPE_WORDS)
    ):
        return "landwalk"
    return None


def _evasion_mode_kinds(sdef: TypedMirrorNode) -> list[str | None]:
    """The evasion kinds one static def confers: its own blocking-restriction
    mode, one it adds (:func:`added_static_mode`), and every evasion keyword it
    adds."""
    out: list[str | None] = []
    mode = static_mode_tag(sdef)
    if mode in _EVASION_MODE_KINDS:
        out.append(_EVASION_MODE_KINDS[mode])
    for mod in list_field(sdef, "modifications"):
        tag = tag_of(mod)
        if added_static_mode(mod) is not None:
            added = static_mode_tag(mod)
            if added in _EVASION_MODE_KINDS:
                out.append(_EVASION_MODE_KINDS[added])
        elif tag == "AddKeyword":
            kind = evasion_keyword_kind(mod_keyword_name(mod) or "")
            if kind is not None:
                out.append(kind)
    return out


def is_creature_population(affected: object) -> bool:
    """Whether a static def's ``affected`` set (a filter node, or a corrected tag
    string — :func:`static_affected`) is a population of creatures rather than
    one: none of :data:`_ONE_CREATURE_AFFECTED`, and not the object an Equipment
    or Aura is attached to (:func:`names_attached_object`)."""
    tag = affected if isinstance(affected, str) else tag_of(affected)
    return tag not in _ONE_CREATURE_AFFECTED and not names_attached_object(affected)


def _gating_condition(node: object) -> bool:
    cond = getattr(node, "condition", MISSING)
    return _present(cond) and tag_of(cond) not in _ATTACK_TURN_CONDITIONS


def evasion_sites(tree: ConceptTree) -> tuple[EvasionSite, ...]:
    """Every evasion the card carries or grants (CR 509.1b), read off phase's
    tree: its printed evasion keywords (``card_keywords``), every
    blocking-restriction or evasion-keyword static def at any depth — a
    printed static, a one-shot or activated "can't be blocked this turn", a
    token's own static —, the evasion keywords a created token or token copy
    is made with, and a keyword counter put on one creature (CR 122.1b).

    Each site says who gets it (one creature, or a population) and whether a
    condition gates it: the def's own ``condition`` (Relic Runner, Rayami), a
    trigger's intervening-if (Rapid Augmenter), or a coin flip / die roll.
    The ``evasion_self`` lane turns these into one subject per kind."""
    sites: list[EvasionSite] = [
        EvasionSite(kind, team=False, conditional=False)
        for name in tree.card_keywords
        if (kind := evasion_keyword_kind(name)) is not None
    ]
    for unit in tree.units:
        nodes = list(unit.iter_typed())
        chance: set[int] = set()
        for n in nodes:
            if tag_of(n) in _CHANCE_TAGS:
                chance.update(id(x) for x in iter_typed_nodes(n) if x is not n)
        unit_gated = unit.origin == "trigger" and _gating_condition(unit.node)
        for n in nodes:
            tag = tag_of(n)
            if tag in ("Token", "CopyTokenOf"):
                names = (
                    token_profile_keywords(n)
                    if tag == "Token"
                    else tuple(
                        k if isinstance(k, str) else getattr(k, "key", "")
                        for k in list_field(n, "extra_keywords")
                    )
                )
                gated = unit_gated or id(n) in chance
                sites.extend(
                    EvasionSite(kind, team=False, conditional=gated)
                    for name in names
                    if (kind := evasion_keyword_kind(name)) is not None
                )
                continue
            if tag in ("PutCounter", "PutCounterAll"):
                kind = evasion_keyword_kind(str(getattr(n, "counter_type", "")))
                if kind is not None:
                    gated = unit_gated or id(n) in chance
                    sites.append(
                        EvasionSite(
                            kind, team=tag == "PutCounterAll", conditional=gated
                        )
                    )
                continue
            if added_static_mode(n) is not None:
                continue  # read through its owning def
            kinds = _evasion_mode_kinds(n)
            if not kinds:
                continue
            affected = getattr(n, "affected", MISSING)
            # A conferred def with no ``affected`` applies to the object its
            # chain already names ("target creature gets +1/+0 and can't be
            # blocked this turn" — Distortion Strike's Pump target): one
            # creature, unless the chain is a mass effect.
            team = (
                is_creature_population(affected)
                if _present(affected)
                else any(tag_of(x) in ALL_VARIANT_EFFECT_TAGS for x in nodes)
            )
            gated = unit_gated or _gating_condition(n) or id(n) in chance
            sites.extend(
                EvasionSite(kind, team=team, conditional=gated) for kind in kinds
            )
    return tuple(sites)


def makes_lands_type(tree: ConceptTree, land_type: str) -> bool:
    """Whether the card makes lands into ``land_type`` (CR 305.7: an effect that
    sets a land's subtype, or adds one "in addition to its other types"): a
    continuous effect over lands — a printed static, an Aura's enchanted land,
    a one-shot on a target land — whose modification is ``SetBasicLandType``
    or ``AddSubtype`` of that type. "Nonbasic lands are Islands" (Harbinger of
    the Seas), "Enchanted land is an Island" (Spreading Seas), "target land
    becomes an Island" (Tide Shaper), "All lands are Islands in addition to
    their other types" (Stormtide Leviathan). A set of the lands you control
    only is left out: it reshapes your mana, not the opponents' board."""
    for unit in tree.units:
        for n in unit.iter_typed():
            affected = getattr(n, "affected", MISSING)
            if not _present(affected):
                continue
            changes = any(
                (
                    tag_of(m) == "SetBasicLandType"
                    and getattr(m, "land_type", None) == land_type
                )
                or (
                    tag_of(m) == "AddSubtype"
                    and getattr(m, "subtype", None) == land_type
                )
                for m in list_field(n, "modifications")
            )
            if not changes:
                continue
            if tag_of(affected) == "ParentTarget" or (
                "Land" in filter_core_types(affected)
                and filter_controller(affected) != "You"
            ):
                return True
    return False


def counts_opponents_draws(tree: ConceptTree) -> bool:
    """Whether the card scales with or checks the cards an opponent has drawn
    this turn (a ``CardsDrawnThisTurn`` quantity of an opponent's draws):
    Heliod, the Warped Eclipse's "Spells you cast cost {1} less to cast for each
    card your opponents have drawn this turn", Thought Sponge's counters, Even
    the Score's discount. A payoff for making the opponents draw, as a "whenever
    an opponent draws" trigger is."""
    return any(
        tag_of(n) == "CardsDrawnThisTurn"
        and _player_scope_tag(getattr(n, "player", None)) in OPPONENT_ACTOR_TAGS
        for n in tree.iter_typed()
    )


def counts_opponents_land_type(tree: ConceptTree, land_type: str) -> bool:
    """Whether the card rewards OTHER players controlling lands of ``land_type``:
    a count of them that is not limited to your own ("deals damage to each
    opponent equal to the number of Islands that player controls" — Typhoon;
    "five or more Islands on the battlefield" — Harbor Serpent) or a condition
    that an opponent controls one ("as long as an opponent controls an Island"
    — Tide Shaper). A count of your own lands of that type (Spectral Deluge,
    Vedalken Shackles) is a land-density payoff, not one an opponent's land
    of that type feeds."""
    for n in tree.iter_typed():
        tag = tag_of(n)
        if tag == "ObjectCount":
            filt = getattr(n, "filter", None)
            if land_type in filter_subtypes(filt) and filter_controller(filt) != "You":
                return True
        elif tag == "IsPresent":
            filt = getattr(n, "filter", None)
            if (
                land_type in filter_subtypes(filt)
                and filter_controller_side(filt) == "opponents"
            ):
                return True
    return False


#: Effects whose object filter names what the card takes from another player:
#: a revealed hand's pick (Psychic Spear's "You choose a Spirit or Arcane card
#: from it"), beside the answers :func:`answers_its_target` reads.
_TAKES_FROM_FILTER_FIELDS: dict[str, str] = {"RevealHand": "card_filter"}


def names_subtype_payoff(tree: ConceptTree, subtype: str) -> bool:
    """Whether the card rewards objects of spell or card ``subtype`` (CR 205.3k
    — Arcane is a spell type): a filter naming it on a cast trigger, a tutor, a
    recursion or cost reducer (Tallowisp, Eerie Procession, Hana Kami,
    Long-Forgotten Gohei), or a count of such cards in your graveyard (Ire of
    Kaminari's ``ZoneCardCount``). Left out: a filter an effect answers —
    counters, destroys or exiles (Hisoka's Defiance, CR 701.6a) — or takes from
    another player's hand (Psychic Spear), and a trigger watching an opponent's
    spells (Ishi-Ishi, Akki Crackshot): each is a hoser of that subtype."""
    for unit in tree.units:
        if triggering_player_side(unit) == "opponents":
            continue
        nodes = list(unit.iter_typed())
        hosed: set[int] = set()
        for n in nodes:
            if answers_its_target(n):
                hosed.update(
                    id(x) for x in iter_typed_nodes(getattr(n, "target", None))
                )
            field = _TAKES_FROM_FILTER_FIELDS.get(tag_of(n) or "")
            if field is not None:
                hosed.update(id(x) for x in iter_typed_nodes(getattr(n, field, None)))
        for n in nodes:
            if id(n) in hosed:
                continue
            tag = tag_of(n)
            if tag == "Typed" and subtype in filter_subtypes(n):
                return True
            if tag == "ZoneCardCount" and any(
                isinstance(ct, MirrorVariant)
                and ct.key == "Subtype"
                and ct.inner == subtype
                for ct in list_field(n, "card_types")
            ):
                return True
            if tag == "Splice" and getattr(n, "subtype", None) == subtype:
                return True
    return False


# ── end evasion sites, land-type changers, subtype payoffs ──


# ── Trigger reads ──

#: Filter tags naming an object (never a player) — the shapes a trigger's
#: ``valid_target`` / ``valid_card`` / ``valid_source`` take for "that creature",
#: the enchanted / equipped object among them ("When enchanted creature attacks,
#: return it" — Contempt).
_TRIGGER_OBJECT_TAGS: frozenset[str] = OBJECT_FILTER_TAGS | {"AttachedTo"}

#: What an effect's back-reference names (:func:`effect_back_reference`).
BackReferenceKind = Literal["chosen", "event", "self", "linked", "unknown"]

#: The back-reference targets :func:`effect_back_reference` resolves: "it" /
#: "those cards", and a trigger's "it" / "that permanent".
BACK_REFERENCE_TARGETS: frozenset[str] = frozenset(
    {"ParentTarget", "TrackedSet", "TriggeringSource", "EventTarget", "ExiledBySource"}
)


def filter_names_only_stack_objects(filt: object) -> bool:
    """Whether every object ``filt`` can name is a spell or an ability on the
    stack (CR 112.1: "A spell is a card on the stack"): ``StackSpell`` /
    ``StackAbility``, an ``And`` narrowing one ("target creature spell"), or an
    ``Or`` all of whose arms do. "Target spell or creature" (Unsubstantiate)
    names a permanent too, so it is not."""
    tag = tag_of(filt)
    if tag in ("StackSpell", "StackAbility"):
        return True
    filters = getattr(filt, "filters", None) or ()
    if tag == "And":
        return any(filter_names_only_stack_objects(f) for f in filters)
    if tag == "Or":
        return bool(filters) and all(
            filter_names_only_stack_objects(f) for f in filters
        )
    return False


def effect_back_reference(
    unit: AbilityUnit, node: TypedMirrorNode
) -> tuple[BackReferenceKind, object | None] | None:
    """What an effect's back-reference target (``ParentTarget`` "it" / "that
    creature", ``TrackedSet`` "those cards", a trigger's ``TriggeringSource`` /
    ``EventTarget`` — "whenever a creature you control becomes blocked, … return
    it", Cunning Evasion) names, as ``(kind, filter)``, or ``None`` when its
    target is no back-reference:

    * ``("chosen", filt)`` — a target the unit's chain chose earlier, threaded
      by :func:`iter_threaded_target_statics` (Dragon Mask's "Target creature
      you control … Return it", Narset's Reversal's copied spell);
    * ``("event", filt)`` — a trigger's or replacement's event object other
      than the card: the creature it blocks (Kaijin of the Vanishing Touch's
      "return that creature"), the creatures it watches deal damage (Kaito,
      Dancing Shadow's "one of them");
    * ``("self", None)`` — the card itself: a trigger or replacement that
      watches only the card, or a phase trigger with no event object (Cactuar's
      "return it to its owner's hand" at your end step);
    * ``("linked", None)`` — a ``TrackedSet`` no target of the unit fills, or
      phase's own ``ExiledBySource`` (v0.131.0): the cards another of the
      card's abilities set aside (Tidehollow Sculler's "return the exiled
      card"; CR 607.2a: "The second ability refers only to
      cards in the exile zone that were put there as a result of an
      instruction to exile them in the first ability");
    * ``("unknown", None)`` — an ability whose chain chose nothing the thread
      follows (Decoy Gambit's per-opponent choice)."""
    target = getattr(node, "target", None)
    tag = tag_of(target) or ""
    if tag not in BACK_REFERENCE_TARGETS:
        return None
    if tag in ("ParentTarget", "TrackedSet"):
        for tracked, eff in iter_threaded_target_statics(
            unit.node, affected_tag=tag, effect_tags=frozenset({tag_of(node) or ""})
        ):
            if eff is node:
                return "chosen", tracked
    if tag in ("TrackedSet", "ExiledBySource"):
        return "linked", None
    if unit.origin not in ("trigger", "replacement"):
        return "unknown", None
    # The watched object first, then a damage trigger's source, then the object
    # the card's own event touches ("Whenever this creature blocks a creature").
    for field in ("valid_card", "valid_source", "valid_target"):
        watched = getattr(unit.node, field, None)
        if tag_of(watched) in _TRIGGER_OBJECT_TAGS:
            return "event", watched
    return "self", None


def earlier_spell_target(
    tree: ConceptTree, unit: AbilityUnit, node: TypedMirrorNode
) -> object | None:
    """The object filter a spell's back-reference names when the ability holding
    it chose nothing (:func:`effect_back_reference` finds no thread): the target
    of the spell's nearest earlier ability. Phase writes an ability-word
    sentence of a spell as a ``Spell`` ability of its own ("Tap target creature.
    Metalcraft — If you control three or more artifacts, exile that creature." —
    Dispatch: the exile's ``ParentTarget`` is the tap's target), and the spell's
    instructions are followed in order and read as a whole (CR 608.2c). A mass
    effect or a token producer in between ends the thread
    (:func:`ends_target_thread`). ``None`` for any other unit or node."""
    if unit.origin != "ability" or unit.kind != "Spell":
        return None
    if tag_of(getattr(node, "target", None)) != "ParentTarget":
        return None
    back = effect_back_reference(unit, node)
    if back is not None and back[0] == "chosen":
        return None
    spells = [u for u in tree.units if u.origin == "ability" and u.kind == "Spell"]
    index = next((i for i, u in enumerate(spells) if u is unit), 0)
    for prev in reversed(spells[:index]):
        for c in reversed(prev.effects):
            if ends_target_thread(c.node, prev):
                return None
            target = getattr(c.node, "target", None)
            if tag_of(target) in OBJECT_FILTER_TAGS:
                return target
    return None


# ── Board-keyword reads ──

#: The aggregate functions a board-power threshold compares: the total power
#: ("creatures you control have total power 10 or greater" — Mosswort Bridge)
#: or the greatest power of the population.
_BOARD_POWER_FUNCTIONS: frozenset[str] = frozenset({"Sum", "Max"})


def _your_board_power(qty: object) -> bool:
    """Whether ``qty`` is the total or greatest power of YOUR creatures on the
    battlefield, or of the creatures a batched trigger watches (pack tactics'
    "you attacked with creatures with total power 6 or greater this combat"
    is a ``Sum`` over the ``TriggeringBatch`` — the attackers you declared)."""
    if tag_of(qty) not in AGGREGATE_QTY_TAGS:
        return False
    if getattr(qty, "property", None) != "Power":
        return False
    if getattr(qty, "function", None) not in _BOARD_POWER_FUNCTIONS:
        return False
    source = getattr(qty, "source", MISSING)
    if tag_of(source) == "TrackedSet":
        return getattr(source, "set", None) == "TriggeringBatch"
    filt = aggregate_filter(qty)
    return (
        filt is not None
        and filter_controller(filt) == "You"
        and "Graveyard" not in filter_inzone_zones(filt)
    )


def quantity_threshold(
    root: object, lhs_pred: Callable[[object], bool], floor: int | None = None
) -> bool:
    """True when a condition under ``root`` asks that a quantity reach a fixed
    floor: a trigger's intervening ``QuantityComparison`` or an ability's
    ``QuantityCheck`` comparing ``GE`` / ``GT`` an ``lhs`` that passes
    ``lhs_pred`` against a ``Fixed`` value — of at least ``floor`` when one is
    given. A quantity compared against another variable is a scaler, not a
    threshold."""
    for n in _iter_typed_nodes(root):
        if tag_of(n) not in ("QuantityComparison", "QuantityCheck"):
            continue
        if getattr(n, "comparator", None) not in ("GE", "GT"):
            continue
        rhs = getattr(n, "rhs", None)
        if tag_of(rhs) != "Fixed":
            continue
        if floor is not None:
            value = getattr(rhs, "value", None)
            if not isinstance(value, int) or value < floor:
                continue
        if lhs_pred(getattr(n, "lhs", None)):
            return True
    return False


def _is_your_board_power_ref(lhs: object) -> bool:
    return tag_of(lhs) == "Ref" and _your_board_power(getattr(lhs, "qty", None))


def board_power_threshold(root: object) -> bool:
    """True when a condition under ``root`` asks that the total or greatest
    power of your creatures reach a fixed floor (:func:`quantity_threshold`
    over a :func:`_your_board_power` aggregate). Pack tactics (Gnoll Hunter,
    Werewolf Pack Leader — an ability word, CR 207.2c), Owlbear Shepherd's
    end-step draw and Mosswort Bridge's hideaway gate. An aggregate compared
    against another variable (Vulpine Harvester's "mana value … less than or
    equal to their total power") is a scaler, not a threshold, and an
    aggregate over a graveyard (Carrion Grub) is not your board."""
    return quantity_threshold(root, _is_your_board_power_ref)


# ── Removal reads ──

#: A filter's colour predicates (CR 105.2): ``"has"`` for one naming objects of
#: a colour ("black creatures"), ``"not"`` for one naming objects that lack it
#: ("nonblack creatures"), ``"chosen"`` for one naming objects of a colour chosen
#: as the card resolves or enters ("permanents of the color of your choice" —
#: Wash Out; "creatures of the chosen color" — Gauntlet of Power).
ColorPredicate = Literal["has", "not", "chosen"]

_COLOR_PREDICATE_TAGS: dict[str, ColorPredicate] = {
    "HasColor": "has",
    "NotColor": "not",
    "IsChosenColor": "chosen",
}


def filter_color_predicates(filt: object) -> frozenset[ColorPredicate]:
    """The colour predicates a filter names anywhere inside it — a ``Typed``
    filter's own ``HasColor`` / ``NotColor`` / ``IsChosenColor`` properties and
    those of every ``And`` / ``Or`` member ("target green or white creature" —
    Deathmark). A filter naming no colour is empty."""
    return frozenset(
        _COLOR_PREDICATE_TAGS[t]
        for n in iter_typed_nodes(filt)
        if (t := tag_of(n)) in _COLOR_PREDICATE_TAGS
    )


#: The mass effects (CR 115.10's untargeted "each" / "all") that act on every
#: object their filter matches: destroy, exile or tuck, bounce, damage and a P/T
#: change. Unlike :data:`MASS_EFFECT_TAGS` (who a mass effect reaches, players
#: included), every member here moves or changes the objects its filter names, so
#: the filter alone decides what is hit.
MASS_FILTER_EFFECT_TAGS: frozenset[str] = frozenset(
    {"DestroyAll", "ChangeZoneAll", "BounceAll", "DamageAll", "PumpAll"}
)


class ColorKeyedSite(NamedTuple):
    """One place a card keys on colour (CR 105.2: an object's colour is a
    characteristic an effect can check): an ``"effect"`` whose object filter names
    a colour (``node`` is its :class:`ConceptNode`) or a ``"static"`` whose
    ``affected`` filter does (``node`` is the static def), on ``unit``. ``colors``
    is the filter's :func:`filter_color_predicates`."""

    unit: AbilityUnit
    kind: Literal["effect", "static"]
    node: Any
    filter: object
    colors: frozenset[ColorPredicate]


def color_keyed_sites(tree: ConceptTree) -> Iterator[ColorKeyedSite]:
    """Every effect and continuous effect of TREE's own abilities whose object
    filter names a colour (:class:`ColorKeyedSite`) — Perish's "destroy all green
    creatures", Light of Day's "Black creatures can't attack or block", Bad
    Moon's "Black creatures get +1/+1". The caller decides which sites it wants
    (a hoser's answer or restriction, a colour changer's mass payoff); an ability
    a card grants is not walked."""
    for unit in tree.units:
        for c in unit.effects:
            filt = effect_filter(c.node)
            colors = filter_color_predicates(filt)
            if colors:
                yield ColorKeyedSite(unit, "effect", c, filt, colors)
        for sdef in iter_static_defs(unit.node):
            affected = getattr(sdef, "affected", None)
            colors = filter_color_predicates(affected)
            if colors:
                yield ColorKeyedSite(unit, "static", sdef, affected, colors)


#: The spell properties of a cast trigger that make it watch a TARGETING spell:
#: "a spell that targets …" and "a spell that targets only …".
_TARGETS_PROPERTY_TAGS: frozenset[str] = frozenset({"Targets", "TargetsOnly"})

TargetingSide = Literal["you", "opponents", "any"]


def _object_side(filt: object) -> TargetingSide:
    """Whose object a filter names: the card itself or one you control is
    ``you``, an opponent's ``opponents``, anyone's ``any``."""
    if tag_of(filt) == "SelfRef":
        return "you"
    side = filter_controller_side(filt)
    return side if side in ("you", "opponents") else "any"


def _source_side(filt: object) -> TargetingSide:
    """Whose spell or ability a becomes-target trigger's source filter names."""
    sides = {
        _object_side(n)
        for n in iter_typed_nodes(filt)
        if tag_of(n) == "Typed" and getattr(n, "controller", None)
    }
    if "opponents" in sides:
        return "opponents"
    return "you" if sides == {"you"} else "any"


def targeting_trigger_side(trig: TypedMirrorNode) -> TargetingSide | None:
    """Whose targeting a trigger rewards, or ``None`` when it doesn't watch a
    target being chosen (CR 115.1: targets are chosen as a spell or ability is
    put on the stack):

    * ``"you"`` — your spell targets the card itself or your own permanent: a
      cast trigger (heroic's "a spell that targets this creature", Feather's "an
      instant or sorcery spell that targets a creature you control", Zada's
      "targets only Zada") or a becomes-target trigger on your object whose
      source is yours (valiant's "a spell or ability you control");
    * ``"opponents"`` — the target is an opponent's permanent (Legolas, Master
      Archer's second trigger, Willbreaker), or an opponent's spell or ability
      does the targeting (Reparations, Frost Titan);
    * ``"any"`` — either side (repartee's "targets a creature", Phantasmal
      Bear's "a spell or ability")."""
    mode = getattr(trig, "mode", None)
    if mode == "BecomesTarget":
        watched = _object_side(getattr(trig, "valid_card", None))
        source = _source_side(getattr(trig, "valid_source", None))
        if "opponents" in (watched, source):
            return "opponents"
        return "you" if watched == "you" and source == "you" else "any"
    if mode != "SpellCast":
        return None
    sides = {
        _object_side(getattr(n, "filter", None))
        for n in iter_typed_nodes(getattr(trig, "valid_card", None))
        if tag_of(n) in _TARGETS_PROPERTY_TAGS
    }
    if not sides:
        return None
    if trigger_scope(trig) == "opponents" or "opponents" in sides:
        return "opponents"
    return "you" if sides == {"you"} else "any"


TargetingSource = Literal["spell", "ability", ""]


def targeting_trigger_source(trig: TypedMirrorNode) -> TargetingSource | None:
    """What a targeting trigger (:func:`targeting_trigger_side`) watches do the
    targeting, or ``None`` when it watches no target being chosen:

    * ``"spell"`` — only a spell: a cast trigger ("Whenever you cast a spell
      that targets ~" — heroic's cards, Feather), or a becomes-target trigger
      whose source is a spell ("becomes the target of a spell" — Departed
      Deckhand; "of an instant or sorcery spell" — Wild Defiance; "of an Aura
      spell" — Fugitive Druid);
    * ``"ability"`` — only an ability ("of an activated ability" — Professor
      Hojo; "of an ability you control" — Loki, God of Mischief);
    * ``""`` — either ("a spell or ability" — Cephalid Illusionist, valiant).

    CR 115.1: a spell or an ability targets as it is put on the stack."""
    if targeting_trigger_side(trig) is None:
        return None
    if getattr(trig, "mode", None) == "SpellCast":
        return "spell"
    tags = {tag_of(n) for n in iter_typed_nodes(getattr(trig, "valid_source", None))}
    spell, ability = "StackSpell" in tags, "StackAbility" in tags
    if spell and not ability:
        return "spell"
    if ability and not spell:
        return "ability"
    return ""


#: The residues a targeting payoff phase parks whole sits in: "Whenever you
#: cast a spell that targets a creature you control, ~ gains …" (Iron Fist,
#: Living Weapon; Ms. Marvel, Kamala Khan) and an ability phase names but
#: doesn't model (Weird Angel Flame's heroic line).
_PARKED_TARGETING_RESIDUES = ("granter_reference_unreached", "unknown")


def parked_targeting_payoffs(tree: ConceptTree) -> frozenset[TargetingPayoff]:
    """The targeting payoffs phase parks, read by the shared clause grammar
    (:func:`~mtg_utils._card_ir.clause_grammar.targeting_payoffs`): a trigger
    whose mode phase leaves ``Unknown`` (Agrus Kos, Eternal Soldier; Skophos
    Maze-Warden; Dormant Gomazoa; Bill Potts's activation half), a residue
    holding the whole ability (:data:`_PARKED_TARGETING_RESIDUES`), and the half
    of a typed trigger's description phase dropped ("Whenever this Aura enters
    or enchanted creature becomes the target of an Aura spell", typed as the
    enters trigger alone — Brine Comber's back face; a quoted ability there is
    another object's, Niambi, Beloved Protector's). Memoized on the tree. The
    typed triggers are
    :func:`targeting_trigger_source` / :func:`targeting_trigger_side`'s."""
    return memo_on(tree, "_xw_parked_targeting_payoffs", _read_parked_targeting_payoffs)


def _read_parked_targeting_payoffs(tree: ConceptTree) -> frozenset[TargetingPayoff]:
    out: set[TargetingPayoff] = set()
    for text in tree.unknown_trigger_modes():
        out |= targeting_payoffs(text)
    for name in _PARKED_TARGETING_RESIDUES:
        for text in tree.residues(name):
            out |= targeting_payoffs(text)
    for unit in tree.units:
        mode = getattr(unit.node, "mode", None) if unit.origin == "trigger" else None
        if not isinstance(mode, str) or mode in ("BecomesTarget", "SpellCast"):
            continue
        description = getattr(unit.node, "description", None)
        if isinstance(description, str):
            out |= targeting_payoffs(description, quoted=False)
    return frozenset(out)


def attack_trigger_side(trig: object) -> TargetingSide | None:
    """Whose creatures an attack trigger watches attack, or ``None`` when the
    trigger watches no attack:

    * ``"opponents"`` — the attacked object is you ("Whenever a creature
      attacks you or a planeswalker you control" — Isperia, Supreme Judge;
      Tasha, Unholy Archmage's +1 watcher, ``valid_target`` Controller): the
      attacking player is an opponent (CR 508.1a: the active player declares
      attackers), or the watched creature is an opponent's;
    * ``"you"`` — the card itself or a creature you control attacks, the card
      under a condition ("Whenever this creature attacks while saddled" —
      Rambling Possum: an ``And`` with ``SelfRef``), or you attack ("Whenever
      you attack": phase's ``YouAttack``);
    * ``"any"`` — any creature attacking anyone."""
    if not isinstance(trig, TypedMirrorNode) or trigger_def_event(trig) != "attacks":
        return None
    if tag_of(getattr(trig, "valid_target", None)) == "Controller":
        return "opponents"
    if getattr(trig, "mode", None) == "YouAttack":
        return "you"
    watched = getattr(trig, "valid_card", None)
    if tag_of(watched) == "And" and any(
        tag_of(arm) == "SelfRef" for arm in list_field(watched, "filters")
    ):
        return "you"
    return _object_side(watched)


def effect_trigger_def(unit: AbilityUnit, node: object) -> TypedMirrorNode | None:
    """The trigger definition whose firing performs effect ``node`` of ``unit``:
    the watcher of a delayed trigger the unit creates when ``node`` sits in
    that delayed ability ("Until your next turn, whenever a creature attacks
    you or Tasha, put a -1/-1 counter on that creature" — Tasha, Unholy
    Archmage's +1), else the unit's own trigger, else ``None``."""
    for n in _iter_typed_nodes(unit.node):
        if tag_of(n) != "CreateDelayedTrigger":
            continue
        if any(m is node for m in _iter_typed_nodes(getattr(n, "effect", None))):
            trig = getattr(getattr(n, "condition", None), "trigger", None)
            return trig if isinstance(trig, TypedMirrorNode) else None
    return unit.node if unit.origin == "trigger" else None


# ── Protection reads ──
# The feeder reads behind four payoff lanes whose serves named cards no lane
# read: the players a "can't lose the game" static protects (Platinum Angel,
# Angel's Grace), your commander put into your hand from the command zone
# (Command Beacon), a static that stops entering creatures from triggering
# abilities (Torpor Orb), a spell whose number of targets is variable (Aurelia's
# Fury, Distorting Wake), and a {0} activation that targets your own creature
# (the en-Kor cycle, Shuko's equip {0}).

#: The player sets a player-affecting static mode names, by side: phase writes
#: "you" as ``Controller`` or a ``Typed`` filter whose controller is ``You``,
#: "your opponents" as ``Opponent``, and "players" as ``Player``. A ``Typed``
#: player filter with no controller and no type reads as every player
#: (``"each"``): Cloudsteel Kirin's quoted "You can't lose the game" granted to
#: the equipped creature is one phase leaves unscoped.
StaticPlayerSide = Literal["you", "opponents", "chosen", "each"]


def _player_static_side(sdef: object) -> StaticPlayerSide | None:
    affected = getattr(sdef, "affected", None)
    atag = tag_of(affected)
    if atag == "Typed":
        side = filter_controller_side(affected)
        if side is not None:
            return side
        if filter_controller(affected) is None and not filter_core_types(affected):
            return "each"
        return None
    if atag == "Player":
        return "each"  # a static chooses no player: its "players" are all of them
    scope = _scope_from_player_node(affected)
    return scope if scope in ("you", "opponents", "each") else None


def static_mode_player_sides(
    tree: ConceptTree, *modes: str
) -> frozenset[StaticPlayerSide]:
    """The sides of the players a player-affecting static of one of ``modes``
    applies to (:data:`StaticPlayerSide`), wherever the card carries it: a
    permanent's own static (Platinum Angel's ``CantLoseTheGame``), one a spell
    confers for a duration (Angel's Grace, Everybody Lives!), an emblem's
    (Gideon of the Trials), and one granted inside another ability (The Book of
    Exalted Deeds' "It gains 'You can't lose the game …'" — a
    ``GrantStaticAbility`` definition, which only :func:`iter_static_defs`'s
    ``granted`` walk descends). ``CantLoseTheGame`` for you is the can't-lose
    read (``life_payment_insurance|you|cant_lose``)."""
    wanted = set(modes)
    out: set[StaticPlayerSide] = set()
    for unit in tree.units:
        for sdef in iter_static_defs(unit.node, granted=True):
            if static_mode_tag(sdef) not in wanted:
                continue
            side = _player_static_side(sdef)
            if side is not None:
                out.add(side)
    return frozenset(out)


def puts_commander_into_hand(tree: ConceptTree) -> bool:
    """Whether the card puts your commander into your hand from the command
    zone (Command Beacon, Netherborn Altar, Road of Return's second mode,
    Campfire): a ``ChangeZone`` / ``ChangeZoneAll`` to ``Hand`` whose filter
    names a commander (``IsCommander``) and whose origin is the command zone —
    the node's ``origin``, or a zone property on the filter (Campfire's "from
    the command zone and from your graveyard": an ``InAnyZone`` of the two
    since phase v0.131.0). A commander put onto the battlefield from the command
    zone (Derevi, Hellkite Courser) is not cast, so it is not this read."""
    for node in tree.iter_typed():
        if tag_of(node) not in ("ChangeZone", "ChangeZoneAll"):
            continue
        if getattr(node, "destination", None) != "Hand":
            continue
        filt = getattr(node, "target", None)
        if "IsCommander" not in filter_predicates(filt):
            continue
        if "Command" in zone_change_origins(node):
            return True
    return False


class TriggerSuppression(NamedTuple):
    """One "[events] don't cause abilities to trigger" static (phase's
    ``SuppressTriggers`` mode): phase's names of the events it silences
    (``EntersBattlefield``, ``Dies``), the core types of the objects whose
    events they are (``()`` for any; its ``source_filter``), and the side of
    the permanents whose abilities it silences (its
    ``trigger_source_filter``: ``"opponents"`` for Elesh Norn, Mother of
    Machines; ``None`` for every permanent's, Hushbringer's)."""

    events: tuple[str, ...]
    source_types: tuple[str, ...]
    trigger_side: str | None


def trigger_suppressions(tree: ConceptTree) -> tuple[TriggerSuppression, ...]:
    """Each static of the card's own units that stops events from triggering
    abilities (:class:`TriggerSuppression`): Torpor Orb, Hushwing Gryff and
    Hushbringer (entering and dying), Elesh Norn, Mother of Machines."""
    out: list[TriggerSuppression] = []
    for unit in tree.units:
        for sdef in unit.static_defs():
            if static_mode_tag(sdef) != "SuppressTriggers":
                continue
            events = static_mode_field(sdef, "events")
            out.append(
                TriggerSuppression(
                    tuple(e for e in events if isinstance(e, str))
                    if isinstance(events, (list, tuple))
                    else (),
                    tuple(filter_core_types(static_mode_field(sdef, "source_filter"))),
                    filter_controller_side(
                        static_mode_field(sdef, "trigger_source_filter")
                    ),
                )
            )
    return tuple(out)


def next_spell_discount(node: object) -> str | None:
    """Whether an ability makes a one-shot discount on a later spell ("the
    next spell you cast this turn costs {N} less": Invasion of the Giants'
    chapter III, Peerless Samurai), CR 601.2f: ``"typed"`` for phase's
    ``ReduceNextSpellCost`` anywhere under ``node``, ``"parked"`` when phase
    parked a clause of it (an ``Unimplemented`` node: Will Kenrith,
    Elminster, Ral, Monsoon Mage park theirs), else ``None``."""
    tags = {tag_of(n) for n in _typed_nodes(node)}
    if "ReduceNextSpellCost" in tags:
        return "typed"
    return "parked" if "Unimplemented" in tags else None


def silences_own_enter_triggers(tree: ConceptTree) -> bool:
    """Whether a static stops creatures entering the battlefield from triggering
    YOUR permanents' abilities (:func:`trigger_suppressions`): one over the
    ``EntersBattlefield`` event whose source filter admits creatures (Torpor
    Orb, Hushwing Gryff, Hushbringer; Karn, Argent Defender's "artifacts and
    creatures") and whose trigger-source filter does not limit it to an
    opponent's permanents (Elesh Norn, Mother of Machines silences only theirs).
    """
    return any(
        "EntersBattlefield" in s.events
        and (not s.source_types or set(s.source_types) & {"Creature", "Permanent"})
        and s.trigger_side != "opponents"
        for s in trigger_suppressions(tree)
    )


def _fixed_count(qty: object) -> int | None:
    if isinstance(qty, int):
        return qty
    if tag_of(qty) == "Fixed":
        value = getattr(qty, "value", None)
        return value if isinstance(value, int) else None
    return None


#: Effects whose objects are a choice made without targeting: "each player
#: chooses any number of creatures …, then sacrifices the rest" (Destined
#: Confrontation, Slaughter the Strong), and any sacrifice — what a player
#: sacrifices is that player's own choice among their permanents (CR 701.21a:
#: its controller moves it), never a target (Liliana's Triumph, Balance).
_CHOSEN_NOT_TARGETED_EFFECTS = frozenset({"ChooseAndSacrificeRest", "Sacrifice"})
#: An effect over the objects an earlier clause named ("exile any number of
#: those cards" — Dimir Machinations) picks among them; it targets nothing.
_TRACKED_SET_TAGS = frozenset({"TrackedSet", "TrackedSetFiltered"})


def sacrifices_a_target(effect_node: object) -> bool:
    """Whether a sacrifice gives up an object an earlier clause of its ability
    named by an "it" (phase's ``ParentTarget`` / ``ParentTargetSlot``), not
    one its player picks: "Target creature's controller sacrifices it"
    (Mercy Killing, Sarkhan the Mad); "choose target creature that player
    controls. The player sacrifices that creature" (Ashling, the
    Extinguisher). Such a sacrifice is no choice made without targeting
    (:data:`_CHOSEN_NOT_TARGETED_EFFECTS`): whether the object is a target is
    the earlier clause's (CR 115.10a), as for any other "it"; "Target player
    sacrifices a creature" (Diabolic Edict) stays its player's pick (CR
    701.21a)."""
    return (
        tag_of(effect_node) == "Sacrifice"
        and tag_of(getattr(effect_node, "target", None)) in _ONE_OF_THE_TARGETS
    )


def effect_targets(
    root: object, effect_node: object, unit: AbilityUnit | None = None
) -> bool:
    """Whether ``effect_node``'s ``target`` field holds a target (CR 115.1: one
    chosen as the spell or ability is put on the stack; 115.10a: only an object
    "target" names, in the text or a keyword's rule): never an effect with no
    ``target`` field, a group (:func:`acts_on_a_group`: Basri's Solidarity's
    "each creature you control", Part the Veil's "all creatures you control";
    Redirect's ``ChangeTargets`` stays a target), a choice made without
    targeting (:data:`_CHOSEN_NOT_TARGETED_EFFECTS`: a sacrifice), the objects
    an earlier clause named (``TrackedSet``), an object chosen as the effect
    resolves (:func:`effect_chosen_on_resolution`: Clarion Ultimatum's "Choose
    five permanents you control"), or an "it" back to such a choice (Spry and
    Mighty's "the chosen creatures get +X/+X") or to a group (Pride of
    Conquerors' "those creatures"). Phase types "Regenerate each creature you
    control" (Wrap in Vigor) exactly as it types "Regenerate target creature"
    (Mending Touch), with no ``*All`` variant or ``All`` scope; given the
    ``unit``, the recovery stage's population mark makes it a group here."""
    target = getattr(effect_node, "target", MISSING)
    if not _present(target) or target is None:
        return False
    if acts_on_a_group(effect_node, unit) or (
        tag_of(effect_node) in _CHOSEN_NOT_TARGETED_EFFECTS
        and not sacrifices_a_target(effect_node)
    ):
        return False
    if tag_of(target) in _TRACKED_SET_TAGS:
        return False
    if effect_chosen_on_resolution(root, effect_node):
        return False
    return not (
        tag_of(target) == "ParentTarget"
        and _parent_names_no_target(root, effect_node, unit)
    )


#: The ``target`` tags that name an object by a description of their own, as
#: "target [something]" does (CR 115.1a: "the 'something' is a phrase that
#: describes an object and/or player"): a filter, or "any target" (CR 115.4).
_TARGET_DESCRIPTIONS: frozenset[str] = OBJECT_FILTER_TAGS | {"Any"}


def _parent_names_no_target(
    root: object, effect_node: object, unit: AbilityUnit | None = None
) -> bool:
    """Whether the earlier clause a ``ParentTarget`` names — the nearest clause
    before ``effect_node``'s that names objects of its own — chose them as it
    resolved (``target_choice_timing: Resolution``) or acts on a group
    (:func:`acts_on_a_group`: "Creatures you control get +1/+1 … those creatures
    get +2/+2 instead" — Pride of Conquerors, whose "those" phase types
    ``ParentTarget``), given the ``unit`` so a population mark counts."""
    index = _owner_index(root)
    found = index.owners.get(id(effect_node))
    wrapper = found[0] if found is not None else None
    while wrapper is not None:
        wrapper = index.sub_parents.get(id(wrapper))
        if wrapper is None:
            return False
        earlier = getattr(getattr(wrapper, "effect", None), "target", None)
        if tag_of(earlier) in _TARGET_DESCRIPTIONS:
            return getattr(
                wrapper, "target_choice_timing", None
            ) == "Resolution" or acts_on_a_group(getattr(wrapper, "effect", None), unit)
    return False


def effect_targets_object(
    root: object, effect_node: object, unit: AbilityUnit | None, named: object
) -> bool:
    """Whether the object ``effect_node`` acts on is a target of its ability
    (CR 115.1; 115.10a: "Unless that object or player is identified by the
    word 'target' … it's not a target"): its ``target`` field holds a target
    (:func:`effect_targets`), as a description of its own or an "it" back to
    one, and ``named`` — that object as the caller resolved the "it" — is a
    description too, or the objects an earlier clause targeted
    (``TrackedSet``). Never the card itself (``SelfRef``), each object of a
    population the ability repeats over (:func:`looped_population`), the object a
    trigger watched or its event happened to (``TriggeringSource``,
    ``EventTarget``: "Whenever a creature enters, this enchantment deals 2
    damage to it" — Aether Flash), the player or planeswalker a creature
    attacks (Hellrider), or an "it" the caller cannot resolve to a
    description. The object an Aura or Equipment is attached to is the
    caller's to rule out (CR 115.1b: "An Aura permanent doesn't target
    anything"), since "target enchanted creature" is a target. A mass verb
    over the targets an earlier clause chose acts on those targets ("Choose
    any target, then choose another target for each time this spell was
    kicked. Comet Storm deals X damage to each of them"), and so does an
    instruction over the objects an earlier clause targeted ("Twinstrike deals
    2 damage to each of two target creatures. Hellbent — Destroy those
    creatures instead"): the earlier clause's own read
    (:func:`acts_on_earlier_result`)."""
    if tag_of(effect_node) == "EachSourceDealsDamage":
        # one recipient every source shares ("each other Bird you control
        # deals damage equal to its power to target creature an opponent
        # controls" — Bartz and Boko): a target where phase writes it as a
        # description of its own
        return (
            tag_of(damage_recipient(effect_node)) in _TARGET_DESCRIPTIONS
            and tag_of(named) in _TARGET_DESCRIPTIONS
        )
    target = tag_of(getattr(effect_node, "target", None))
    if (
        target == "Any"
        and tag_of(effect_node) not in _DAMAGE_EFFECTS
        and not _chooses_a_target(root)
    ):
        # "any target" is a damage recipient (CR 115.4); phase writes ``Any``
        # for a target phrase it could not classify ("destroy the blocking
        # creature" — No Quarter; "Creatures of the creature type of your
        # choice get -3/-3" — Witch's Vengeance), no target. After a choice of
        # a target it is that target ("Choose target creature. (…) The
        # creature gets -1/-1 until end of turn for each {E} paid this way" —
        # Die Young)
        return False
    if target in _TRACKED_SET_TAGS:
        earlier = acts_on_earlier_result(root, effect_node)
        while (
            earlier is not None
            and tag_of(getattr(earlier, "target", None)) in _ONE_OF_THE_TARGETS
        ):
            # "Choose target creature you control and target creature you
            # don't control. If the creature you control entered this turn,
            # put a +1/+1 counter on it. Then those creatures fight each
            # other." (Malamet Battle Glyph): "those" are the targets chosen
            # before the clause that acts on one of them
            earlier = earlier_clause(root, earlier)
        return (
            earlier is not None
            and tag_of(getattr(earlier, "target", None)) in _TARGET_DESCRIPTIONS
            and effect_targets(root, earlier, unit)
        )
    if tag_of(named) not in _TARGET_DESCRIPTIONS:
        return False
    if _picked_by_a_targeted_player(root, named):
        # "Target opponent chooses a creature they control. Destroy that
        # creature." (Imperial Edict): the opponent is the target, and the
        # creature is their choice (CR 115.10a)
        return False
    if sacrifices_a_target(effect_node) and set(filter_inzone_zones(named)) - {
        "Battlefield"
    }:
        # "Return target creature card from a graveyard onto the battlefield
        # ... When it leaves, ... sacrifice it": the card targeted in the
        # graveyard is a new object on the battlefield (CR 400.7), no target
        # of the sacrifice
        return False
    if target in _TARGET_DESCRIPTIONS:
        return effect_targets(root, effect_node, unit)
    if target not in ("ParentTarget", "ParentTargetSlot"):
        return False
    if looped_population(unit, effect_node) is not None:
        # each object of a population the ability repeats over ("For each
        # land, destroy that land unless any player pays 1 life" — Cleansing)
        return False
    return effect_targets(root, effect_node, unit) or (
        acts_on_a_group(effect_node, unit)
        and not effect_chosen_on_resolution(root, effect_node)
        and not _parent_names_no_target(root, effect_node, unit)
    )


#: The damage instructions, whose ``Any`` is "any target" (CR 115.4).
_DAMAGE_EFFECTS: frozenset[str] = frozenset(
    {"DealDamage", "DamageAll", "EachSourceDealsDamage"}
)

#: The back references to one of an ability's targets: "it", the first or
#: second target ("put a +1/+1 counter on it" between two choices).
_ONE_OF_THE_TARGETS: frozenset[str] = frozenset({"ParentTarget", "ParentTargetSlot"})

#: The ``controller`` of an object filter naming a player the ability targets
#: ("a creature target opponent controls").
TARGETED_PLAYER_CONTROLLERS: frozenset[str] = frozenset(
    {"TargetPlayer", "TargetOpponent"}
)


def _chooses_a_target(root: object) -> bool:
    """Whether an ability chooses a target described by a filter of its own
    (a ``TargetOnly`` of a filter: "Choose target creature")."""
    return any(
        tag_of(node) == "TargetOnly"
        and tag_of(getattr(node, "target", None)) in OBJECT_FILTER_TAGS
        for node in iter_typed_nodes(root)
    )


def _picked_by_a_targeted_player(root: object, named: object) -> bool:
    """Whether ``named`` is a choice phase types as a target of an object a
    targeted player controls, where no earlier choice of the ability targets
    that player itself: "Target opponent chooses a creature they control"
    (Imperial Edict, Wei Assassins; phase's one ``TargetOnly`` of a creature
    of ``TargetOpponent``), the player the target and the object that
    player's choice, as against "Choose target opponent and target creature
    they control" (Mouth to Mouth: the opponent's own ``TargetOnly`` first,
    then the creature, a target too)."""
    if filter_controller(named) not in TARGETED_PLAYER_CONTROLLERS:
        return False
    for node in iter_typed_nodes(root):
        if tag_of(node) != "TargetOnly":
            continue
        target = getattr(node, "target", None)
        if target is named:
            return True
        if names_a_targeted_player(target):
            return False
    return False


def names_a_targeted_player(filt: object) -> bool:
    """Whether a target filter can name a player alone, an arm at a time: a
    ``Player`` ("target player or planeswalker" — Lava Axe), or phase's bare
    ``Typed`` of a player with no type word, no property and a controller
    ("target opponent" — Strategic Betrayal), never "any target" (``Any``, a
    bare ``Typed`` with no controller: "any other target") nor a player the
    ability chooses without targeting (a ``ChosenPlayer``: "choose an opponent
    at random" — Vial Smasher the Fierce; CR 115.10a)."""
    return any(
        tag_of(arm) == "Player"
        or (
            damage_target_names_a_player(arm)
            and filter_controller(arm) != CHOSEN_PLAYER_SCOPE
        )
        for arm in or_arms(filt)
    )


#: The back references by which an instruction acts on what an earlier clause
#: of its chain named or made: the objects it named or chose ("You may play
#: that card this turn." — Party Thrasher's ``TrackedSet``; "that creature" —
#: ``ParentTarget``) and a card with the same name as the one it chose ("search
#: your library for up to two basic land cards which have the same name as the
#: chosen land" — Canoptek Wraith's ``SameNameAsParentTarget``).
EARLIER_RESULTS: frozenset[str] = frozenset(
    {"TrackedSet", "TrackedSetFiltered", "ParentTarget", "SameNameAsParentTarget"}
)


def acts_on_earlier_result(root: object, effect_node: object) -> object | None:
    """The effect of the nearest earlier clause of ``effect_node``'s chain
    that can have named or made what it acts on (:func:`earlier_clause`),
    where ``effect_node`` acts on what an earlier clause named or made: its
    target, or a property of what it looks for, is a back reference
    (:data:`EARLIER_RESULTS`), never a player slot's (a player an earlier
    clause named is no object it made). "you may discard a card. If you do,
    exile the top two cards of your library, then choose one of them. You may
    play that card this turn." (Party Thrasher): the play acts on the card
    the choice made; "If you do, choose a land you control. Then search your
    library for up to two basic land cards which have the same name as the
    chosen land" (Canoptek Wraith): the search acts on the land chosen.
    ``None`` where it acts on no such reference or has no earlier clause."""
    if not _acts_on_a_result(effect_node):
        return None
    return earlier_clause(root, effect_node)


#: The instructions that move the objects a back reference names and make
#: nothing a later back reference can name (:func:`earlier_clause`): "put it
#: into your hand" (Break Out's ``ChangeZone``), "Put the rest on the bottom
#: of your library" (``PutAtLibraryPosition``).
_MOVES_WHAT_IT_NAMES: frozenset[str] = frozenset(
    {"ChangeZone", "ChangeZoneAll", "PutAtLibraryPosition", "PutOnTopOrBottom"}
)


def earlier_clause(root: object, effect_node: object) -> object | None:
    """The effect of the nearest earlier clause of ``effect_node``'s chain
    (the clause its ``sub_ability`` continues, ``owner_index``) that can have
    named or made what a back reference of a later clause names: the walk goes
    on past a clause that makes nothing, an instruction that only moves what
    a back reference of its own names (:data:`_MOVES_WHAT_IT_NAMES`: "If you
    didn't put the revealed card onto the battlefield this way, put it into
    your hand. Put the rest on the bottom of your library" — Break Out: the
    rest of the cards looked at, not the card put into the hand) or a parked
    "repeat this process" (``clause_grammar.repeats_the_process``: "You may
    pay {G}. If you do, repeat this process (...) Then put the last chosen
    card into your hand." — Forgotten Lore: the card the process chose,
    repeated or not). Not past an instruction that makes something of what a
    back reference names ("If you do, copy it. You may cast the copy." —
    Jacob Frye's ``CopySpell``), nor past any other parked clause ("that
    player reveals X cards from their hand and you choose one of them. That
    player discards that card." — Hollow Specter); the terms record walks on
    past a parked clause that holds no wait of its own
    (``terms._Builder._carry_result_waits``). ``None`` where there is none."""
    index = owner_index(root)
    wrapper = find_owner_wrapper(root, effect_node)
    parent = index.sub_parents.get(id(wrapper)) if wrapper is not None else None
    while parent is not None:
        earlier = getattr(parent, "effect", None)
        if not _makes_nothing(earlier):
            return earlier
        parent = index.sub_parents.get(id(parent))
    return None


def _makes_nothing(effect_node: object) -> bool:
    """Whether an earlier clause makes nothing a later back reference can
    name (:func:`earlier_clause`)."""
    if tag_of(effect_node) == "Unimplemented":
        description = getattr(effect_node, "description", None)
        return isinstance(description, str) and repeats_the_process(description)
    return tag_of(effect_node) in _MOVES_WHAT_IT_NAMES and _acts_on_a_result(
        effect_node
    )


def _acts_on_a_result(effect_node: object) -> bool:
    """Whether the effect's target, or a property of a filter it holds, is a
    back reference of :data:`EARLIER_RESULTS`."""
    target = getattr(effect_node, "target", None)
    if tag_of(target) in EARLIER_RESULTS:
        return True
    return any(
        tag_of(n) == "SameNameAsParentTarget" for n in iter_typed_nodes(effect_node)
    )


def has_variable_target_count(node: object) -> bool:
    """Whether one ability node's targets are a VARIABLE number of two or more
    (CR 601.2c: "If the spell has a variable number of targets, the player
    announces how many targets they will choose"): phase's ``multi_target``
    range with no maximum ("any number of target creatures" — Descent of the
    Dragons), a maximum or minimum that is a quantity ("X target nonland
    permanents" — Distorting Wake), or a fixed range of two or more ("one, two,
    or three targets" — Flames of the Firebrand; "up to two target creatures").
    A division among targets (CR 601.2d — Aurelia's Fury) rides the same range.
    A fixed count ("two target creatures") and "up to one" are not variable,
    and neither is a count chosen without targeting — phase puts the same
    range on "untap up to three lands" (Frantic Search) and "return any number
    of Plains you control" (Plow Through Reito), marking the choice as made on
    resolution (``target_choice_timing`` on the ability, ``selection`` on the
    effect), and a choice among the objects an earlier clause named or a
    choose-then-sacrifice is no target either."""
    rng = getattr(node, "multi_target", MISSING)
    if not isinstance(rng, TypedMirrorNode):
        return False
    effect = getattr(node, "effect", None)
    if (
        getattr(node, "target_choice_timing", None) == "Resolution"
        or getattr(effect, "selection", None) == "at_resolution"
        or tag_of(effect) in _CHOSEN_NOT_TARGETED_EFFECTS
        or tag_of(getattr(effect, "target", None)) in _TRACKED_SET_TAGS
    ):
        return False
    hi = getattr(rng, "max", None)
    lo = getattr(rng, "min", None)
    if hi is None:
        return True
    hi_n, lo_n = _fixed_count(hi), _fixed_count(lo)
    if hi_n is None or (lo is not None and lo_n is None):
        return True
    return hi_n >= 2 and (lo_n or 0) < hi_n


def spell_has_variable_target_count(tree: ConceptTree) -> bool:
    """Whether an instant or sorcery's own spell ability targets a variable
    number of objects or players (:func:`has_variable_target_count`), a later
    sentence or a mode of it included. A permanent's triggered or activated
    ability is not a spell, so a "cost {1} less for each target" spell
    discount (Hinata, Dawn-Crowned) never reaches it."""
    if not (tree.is_type("Instant") or tree.is_type("Sorcery")):
        return False
    return any(
        unit.origin == "ability"
        and getattr(unit.node, "kind", None) == "Spell"
        and any(has_variable_target_count(n) for n in unit.iter_typed())
        for unit in tree.units
    )


def _zero_mana_cost(cost: object) -> bool:
    if tag_of(cost) == "Mana":
        mana = getattr(cost, "cost", None)
        # {X} counts 0 toward mana value (CR 202.3e) but is no free activation.
        return cost_mana_value(mana) == 0 and not getattr(mana, "shards", None)
    parts = getattr(cost, "costs", MISSING)
    if tag_of(cost) == "Composite" and isinstance(parts, list) and parts:
        return all(_zero_mana_cost(p) for p in parts)
    return False


def targets_own_creature(
    effect: object, unit: AbilityUnit | None = None, *, any_type: bool = False
) -> bool:
    """Whether ``effect`` targets a creature or permanent you control on the
    battlefield (``any_type``: a permanent of any type — "target land you
    control") — never a mass ``*All`` effect, never a card in a graveyard or
    hand. Given the effect's ``unit``, the overlay-corrected controller reads
    (:func:`filter_controller`), and the target must be a real one
    (:func:`effect_targets`: no sacrifice, no choice made on resolution) and no
    per-opponent loop's (:func:`effect_owner_targets_per_opponent`: "For each
    opponent, choose up to one target creature that player controls" — Mega
    Flare, which phase types ``You``)."""
    if not _single_effect(effect):
        return False
    if unit is not None and (
        not effect_targets(unit.node, effect, unit)
        or effect_owner_targets_per_opponent(unit.node, effect)
    ):
        return False
    chosen = tag_of(getattr(effect, "redirect_to", None)) == "ChosenTarget"
    for field in ("target", "redirect_object_filter") if chosen else ("target",):
        filt = getattr(effect, field, None)
        if tag_of(filt) != "Typed" or filter_controller(filt, unit) != "You":
            continue
        # A card in a graveyard or hand is no creature you control (CR 110.1).
        if set(filter_inzone_zones(filt)) - {"Battlefield"}:
            continue
        if any_type or set(filter_core_types(filt)) & {"Creature", "Permanent"}:
            return True
    return False


class QuantityReferent(NamedTuple):
    """The object a size quantity (a ``Ref`` of ``Power``, ``Toughness``, …)
    reads off, resolved from phase's ``scope`` tag by :func:`quantity_referent`.

    ``kind`` is ``"self"`` (the card itself: ``Source``, or an ``Anaphoric``
    "its" with no earlier object in the ability), ``"target"`` (an object an
    earlier effect of the ability targets: ``Target``, or an ``Anaphoric`` "it"
    back to it — Chandra's Ignition, Nibelheim Aflame, Delirium), ``"that"`` (the
    object an earlier effect acts on: ``Demonstrative``, Rupture's "that
    creature's power" after its sacrifice), ``"cost"`` (an object paid as a cost
    — Fling), ``"event"`` (the triggering event's object — Warstorm Surge),
    ``"batch"`` (each source of a batch — Moonlight Hunt), else ``"other"``.
    ``scope`` is phase's tag and ``effect`` the earlier effect naming the
    object, for ``"target"`` and ``"that"`` when the ability holds one."""

    kind: str
    scope: str | None
    effect: ConceptNode | None


_REFERENT_KINDS: dict[str, str] = {
    "Source": "self",
    "CostPaidObject": "cost",
    "EventSource": "event",
    "BatchSource": "batch",
}


def _single_effect(node: object) -> bool:
    """Whether ``node`` is an effect on one object, never a mass ``*All`` one."""
    tag = tag_of(node)
    return tag is not None and not tag.endswith("All")


def _targets_one(node: object) -> bool:
    """Whether an effect targets a single object (a ``Typed`` filter)."""
    return _single_effect(node) and tag_of(getattr(node, "target", None)) == "Typed"


def quantity_referent(
    qty: object, unit: AbilityUnit | None = None, *, holder: object = None
) -> QuantityReferent:
    """Which object a size quantity reads off (:class:`QuantityReferent`): its
    ``scope`` tag, with a ``Target`` / ``Anaphoric`` / ``Demonstrative`` resolved
    to the earlier effect of ``unit`` that names the object — the first effect
    before ``holder`` (the effect the quantity sits in; every effect when it is
    not given) that targets one object, or for a ``Demonstrative`` also one that
    sacrifices."""
    scope = tag_of(getattr(qty, "scope", None))
    kind = _REFERENT_KINDS.get(scope or "")
    if kind is not None:
        return QuantityReferent(kind, scope, None)
    if scope not in ("Target", "Anaphoric", "Demonstrative"):
        return QuantityReferent("other", scope, None)
    named = "that" if scope == "Demonstrative" else "target"
    for c in unit.effects if unit is not None else ():
        if c.node is holder:
            break  # only an effect before the quantity's own names its object
        if _targets_one(c.node) or (
            scope == "Demonstrative" and c.concept == "sacrifice"
        ):
            return QuantityReferent(named, scope, c)
    return QuantityReferent("self" if scope == "Anaphoric" else named, scope, None)


def picked_by_caster(
    qty: object,
    unit: AbilityUnit,
    holder: object,
    *,
    sacrifice_actor: Callable[[AbilityUnit, TypedMirrorNode], str | None],
) -> bool:
    """Whether the caster picks the object a size quantity reads off
    (:func:`quantity_referent`): one paid as a cost; a target among the creatures
    they control, or "it" back to one (:func:`targets_own_creature` — Chandra's
    Ignition's "Target creature you control deals damage equal to its power",
    Nibelheim Aflame, Nova Flame): the target is chosen as the spell is put on
    the stack (CR 115.1) and its size read as it resolves (Chandra's Ignition's
    ruling); or "that creature" a sacrifice in the ability's own instructions
    takes (Rupture's "Sacrifice a creature"), when you are the one sacrificing:
    a player sacrifices only a permanent they control (CR 701.21a), and an
    instruction that names no player is the controller's to follow (CR 608.2c).
    ``sacrifice_actor`` is the lanes' actor read
    (``lanes._shared.sacrifice_actor_scope``, ``None`` for you), which every
    caller passes, so one card gets one answer."""
    ref = quantity_referent(qty, unit, holder=holder)
    if ref.kind == "cost":
        return True
    if ref.effect is None:
        return False
    if ref.kind == "target":
        return targets_own_creature(ref.effect.node, unit)
    if ref.kind != "that" or ref.effect.concept != "sacrifice":
        return False
    return sacrifice_actor(unit, ref.effect.node) is None


def beholds(unit: AbilityUnit) -> bool:
    """Whether ``unit`` pays a behold cost (CR 701.4a: "Behold a [quality]"
    means "Reveal a [quality] card from your hand or choose a [quality]
    permanent you control on the battlefield"), so phase's ``CostPaidObject``
    in it is a card in your hand or a permanent you control (Territorial
    Strike's "If a Dragon creature was beheld, it perpetually gets +2/+2")."""
    return any(tag_of(c.node) == "Behold" for c in unit.costs)


def deals_its_own_power(node: TypedMirrorNode, unit: AbilityUnit | None = None) -> bool:
    """Whether a damage effect deals damage equal to its dealer's own power ("deals
    damage equal to its power"): a ``Power``
    amount, bare or multiplied, read off the object that deals the damage — the
    card itself when no other object deals it (``damage_source`` unset), a
    target that deals it (``damage_source`` ``Target`` / ``EachTarget``: Ram
    Through, Chandra's Ignition), the triggering object (Warstorm Surge), each
    source of a batch (Moonlight Hunt), or an ``Anaphoric`` "its", the pronoun's
    own subject (Delirium's "That creature deals damage equal to its power",
    where phase drops the dealer). Never another object's power: a cost's (Fling)
    or the one an earlier effect sacrificed (Rupture)."""
    qty = count_operand_qty(node, fields=("amount",))
    if tag_of(qty) != "Power":
        return False
    ref = quantity_referent(qty, unit, holder=node)
    dealer = getattr(node, "damage_source", None)
    dealer = dealer if isinstance(dealer, str) else None
    if ref.kind == "self":
        return dealer is None or ref.scope == "Anaphoric"
    if ref.kind == "target":
        return ref.scope == "Anaphoric" or dealer in ("Target", "EachTarget")
    if ref.kind == "event":
        return dealer in (None, "TriggeringSource")
    return ref.kind == "batch"


def is_bite(
    node: TypedMirrorNode, unit: AbilityUnit, *, equipment: bool = False
) -> bool:
    """Whether a power-sized damage effect (:func:`iter_power_damage`) is a bite:
    a creature of yours deals damage equal to its own power to another object
    ("Target creature you control deals damage equal to its power to target
    creature you don't control" — Bite Down, Rocky Rebuke, Sylvan Smite's "that
    creature", Polliwallop's twice its power; Band Together's two biters; Abyssal
    Hunter, the card itself). The dealer is the creature, not the spell (Bite
    Down's ruling: "the creature you control won't deal damage"), so whatever
    the dealer has — deathtouch above all (CR 702.2b) — applies to the damage.

    A triggering dealer is yours when the trigger watches a creature you
    control ("Whenever another creature you control enters, … that creature
    deals damage equal to its power to target creature" — Halana, Kessig
    Ranger), and a batch's dealers when its sources are creatures you control
    ("Each creature you control deals damage equal to its power to that
    creature" — Moonlight Hunt, Kamahl's Will, Bartz and Boko). On an
    Equipment (``equipment``, the card's own subtype), a trigger watching the
    creature it's attached to (phase's ``AttachedTo``) watches the equipped
    creature (CR 301.5a), which equip attaches to "target creature you control"
    (CR 702.6a): "Whenever equipped creature attacks, it deals damage equal to
    its power to target creature defending player controls" (Lothlórien Blade)
    is your creature biting. An Aura's enchanted creature can be anyone's.

    Never a dealer an opponent controls (Mutiny), one dealing damage to itself
    (Repentance, Solar Blaze: a ``ParentTarget`` recipient of the targeted
    dealer), nor another object's power (Fling's cost, Dead Reckoning's card).
    The caller judges the recipient (a creature, not a player)."""
    if tag_of(node) in POWER_DAMAGE_TAGS:
        return filter_controller_side(getattr(node, "sources", None)) == "you"
    if not deals_its_own_power(node, unit):
        return False
    qty = count_operand_qty(node, fields=("amount",))
    ref = quantity_referent(qty, unit, holder=node)
    if ref.kind == "self":
        return True
    if ref.kind == "batch":
        return filter_controller_side(getattr(node, "sources", None)) == "you"
    if ref.kind == "event":
        watched = getattr(unit.node, "valid_card", None)
        return unit.origin == "trigger" and (
            filter_controller_side(watched) == "you"
            or (equipment and tag_of(watched) == "AttachedTo")
        )
    if ref.kind != "target" or ref.effect is None:
        return False
    if tag_of(damage_recipient(node)) == "ParentTarget":
        return False
    dealer = getattr(ref.effect.node, "target", None)
    return filter_controller_side(dealer) == "you"


def power_is_yours(
    node: TypedMirrorNode,
    unit: AbilityUnit,
    *,
    sacrifice_actor: Callable[[AbilityUnit, TypedMirrorNode], str | None],
    equipment: bool = False,
) -> bool:
    """Whether a power-sized damage effect (:func:`iter_power_damage`) is sized
    by a creature of yours: a bite (:func:`is_bite`, an Equipment's equipped
    creature among them — ``equipment``, CR 702.6a / 301.5a), a creature the caster
    picks (:func:`picked_by_caster`: Tiger-Tribe Hunter's sacrificed creature,
    Monstrous Emergence's chosen or revealed one, Corpse Explosion's exiled
    creature card, Bolg of the North's "that creature" you sacrifice), the Army
    you amassed (an Army creature you control, CR 701.47a — Foray of Orcs), or
    the greatest power among creatures you control (Bouncer's Beatdown,
    Triumphant Chomp's "2 or the greatest power among Dinosaurs you control").
    Never an opponent's creature's (Mutiny, Alpha Brawl), a creature any player
    controls (Repentance's "target creature", Solar Blaze's each creature), nor
    a card an effect moves (Dead Reckoning, Lie in Wait). ``sacrifice_actor`` is
    :func:`picked_by_caster`'s."""
    if is_bite(node, unit, equipment=equipment):
        return True
    if tag_of(node) in POWER_DAMAGE_TAGS:
        return False
    qty = count_operand_qty(node, fields=("amount",))
    if tag_of(qty) == "Power":
        if tag_of(getattr(qty, "scope", None)) == "AmassedArmy":
            return True
        return picked_by_caster(qty, unit, node, sacrifice_actor=sacrifice_actor)
    return any(
        tag_of(n) in AGGREGATE_QTY_TAGS
        and getattr(n, "property", None) == "Power"
        and filter_controller(getattr(getattr(n, "source", None), "filter", None))
        == "You"
        for n in iter_typed_nodes(getattr(node, "amount", None))
    )


def free_own_target_activations(tree: ConceptTree) -> bool:
    """Whether the card has (or grants) an activated ability that costs {0} and
    targets a creature or permanent you control — a free, repeatable way to
    target your own creature: the en-Kor cycle's "{0}: The next 1 damage … is
    dealt to target creature you control instead", equip {0} (Shuko, Lightning
    Greaves; CR 702.6a: "Attach to target creature you control"), and equip {0}
    granted to your Equipment (Puresteel Paladin's metalcraft) or to a token
    (Nahiri, the Lithomancer's Stoneforged Blade). A cost with any other part
    (tapping, sacrificing) or an {X} is not free. Equip is an ability of
    Equipment (CR 702.6a), so an equip ability on the card itself counts only
    when the card is an Equipment: phase writes Auriok Steelshaper's "Equip
    costs you pay cost {1} less" as an equip {0} of its own."""
    equipment = "Equipment" in tree.card_subtypes
    for unit in tree.units:
        for node in unit.iter_typed():
            if getattr(node, "kind", None) != "Activated":
                continue
            if (
                node is unit.node
                and not equipment
                and tag_of(getattr(node, "ability_tag", None)) == "Equip"
            ):
                continue
            if not _zero_mana_cost(getattr(node, "cost", None)):
                continue
            if targets_own_creature(getattr(node, "effect", None)):
                return True
    return False


# ── Stax reads ──

#: The modifications that SET power / toughness to a computed value — a
#: characteristic-defining */* (CR 604.3), in both phase spellings: Maro's
#: ``SetDynamicPower`` pair, Titania's Song's ``SetPowerDynamic`` pair.
DYNAMIC_PT_SET_MODS: frozenset[str] = frozenset(
    {
        "SetDynamicPower",
        "SetDynamicToughness",
        "SetPowerDynamic",
        "SetToughnessDynamic",
    }
)
#: Every dynamic P/T modification: the setting pair plus the computed bonus
#: ("+1/+1 for each card in your hand" — Empyrial Armor).
DYNAMIC_PT_MODS: frozenset[str] = DYNAMIC_PT_SET_MODS | {
    "AddDynamicPower",
    "AddDynamicToughness",
}


def dynamic_pt_mod_sites(
    root: object, *, setting_only: bool = False
) -> Iterator[tuple[TypedMirrorNode, TypedMirrorNode]]:
    """The ``(static_def, modification)`` pairs (:func:`iter_mod_sites`) under
    ``root`` whose modification is a dynamic P/T one (:data:`DYNAMIC_PT_MODS`,
    or only the setting pair with ``setting_only``)."""
    mods = DYNAMIC_PT_SET_MODS if setting_only else DYNAMIC_PT_MODS
    for sdef, mod in iter_mod_sites(root):
        if tag_of(mod) in mods:
            yield sdef, mod


def hand_count_scopes(root: object) -> tuple[str, ...]:
    """:func:`hand_size_scopes` widened to the ``ZoneCardCount{zone: Hand}``
    qty phase writes for "for each card in your hand" (Empyrial Armor's
    dynamic pump, Spontaneous Generation's token count, Gerrard's Wisdom's
    life gain), whose player is a bare ``scope`` string: ``"you"`` for your
    own hand, ``"opponents"`` / ``"any"`` otherwise. CR 402.1 (a player's
    hand)."""
    out = list(hand_size_scopes(root))
    for n in _iter_typed_nodes(root):
        if tag_of(n) != "ZoneCardCount" or getattr(n, "zone", None) != "Hand":
            continue
        scope = getattr(n, "scope", None)
        if not _present(scope):
            out.append("you")
        else:
            out.append(_scope_from_player_tag(scope) or "any")
    return tuple(out)


def own_hand_signs(operand: object, sign: int = 1) -> frozenset[int]:
    """The directions your own hand count moves an operand: ``1`` where a
    bigger hand makes it bigger, ``-1`` under a negative ``Multiply`` or a
    ``Subtract`` ("minus the number of cards in your hand" — Dark
    Suspicions, Mr. Foxglove; a die roll's "subtract", The Deck of Many
    Things), and both under a ``Difference`` (Damia's refill to seven, which
    shrinks as the hand grows toward it). Empty when the operand never reads
    your hand. CR 402.1 (a player's hand)."""
    tag = tag_of(operand)
    if tag == "Multiply":
        factor = getattr(operand, "factor", None)
        flip = -1 if isinstance(factor, int) and factor < 0 else 1
        return own_hand_signs(getattr(operand, "inner", None), sign * flip)
    if tag == "Subtract":
        return own_hand_signs(getattr(operand, "value", None), -sign)
    if tag == "Sum":
        out: frozenset[int] = frozenset()
        for expr in getattr(operand, "exprs", None) or ():
            out |= own_hand_signs(expr, sign)
        return out
    if tag == "Difference":
        if own_hand_signs(getattr(operand, "left", None)) or own_hand_signs(
            getattr(operand, "right", None)
        ):
            return frozenset({1, -1})
        return frozenset()
    if tag in ("Quantity", "Add"):
        return own_hand_signs(getattr(operand, "value", None), sign)
    if tag == "Offset":
        return own_hand_signs(getattr(operand, "inner", None), sign)
    if isinstance(operand, list):
        out = frozenset()
        for item in operand:
            out |= own_hand_signs(item, sign)
        return out
    if operand is None or "you" not in hand_count_scopes(operand):
        return frozenset()
    return frozenset({sign})


#: The modifications a pure color change may carry beside its color mods: a
#: keyword rider (the -Wisps cycle's haste). Any other modification makes the
#: color a rider on an animation or a reanimation ("is a black Zombie in
#: addition", "becomes a 0/4 Wall").
_COLOR_CHANGE_RIDER_MODS: frozenset[str] = frozenset({"AddKeyword", "RemoveKeyword"})


def _substitution_domains(mod: object) -> tuple[str, ...]:
    """The word domains a ``SubstituteTextWord`` lets you swap (``ColorWord``,
    ``BasicLandType``, ``CreatureType``)."""
    data = getattr(getattr(mod, "substitution", None), "data", None)
    if isinstance(data, MirrorVariant) and data.key == "domains":
        inner = data.inner
        if isinstance(inner, list):
            return tuple(d for d in inner if isinstance(d, str))
    return ()


def color_change_kinds(static_def: object) -> tuple[str, ...]:
    """How one continuous effect changes colors (CR 105.3: "Effects may change
    an object's color"): ``"set"`` (a new color replaces the old — Purelace,
    the -Wisps cycle, Shifting Sky), ``"add"`` ("in addition to its other
    colors" — Painter's Servant, Indigo Faerie) and ``"text"`` (a color word
    swapped in its rules text — Sleight of Mind, Mind Bend). Empty for a
    characteristic-defining color (devoid, CR 604.3), a change to colorless
    (Ancient Kavu — no new color), and a color that is a rider on another
    change (an animation, a base P/T or subtype set —
    :data:`_COLOR_CHANGE_RIDER_MODS`)."""
    if getattr(static_def, "characteristic_defining", None) is True:
        return ()
    kinds: list[str] = []
    for mod in getattr(static_def, "modifications", None) or ():
        tag = tag_of(mod)
        if tag == "SetColor":
            if not getattr(mod, "colors", None):
                return ()
            kinds.append("set")
        elif tag == "AddColor":
            kinds.append("add")
        elif tag == "AddChosenColor":
            kinds.append("set" if getattr(mod, "mode", None) == "Set" else "add")
        elif tag == "SubstituteTextWord":
            if "ColorWord" in _substitution_domains(mod):
                kinds.append("text")
        elif tag not in _COLOR_CHANGE_RIDER_MODS:
            return ()
    return tuple(kinds)


def creature_type_change_kinds(
    static_def: object,
) -> tuple[Literal["chosen", "all"], ...]:
    """How one continuous effect changes its objects' creature types, one entry
    per modification: ``"chosen"`` for the creature type you choose (CR 205.1a:
    a set subtype replaces the old ones) — "Target creature becomes the creature
    type of your choice" (Imagecrafter, Mistform Mutant, Unnatural Selection),
    "Each creature becomes that type" (Standardize); an ``AddChosenSubtype`` with
    no ``RemoveAllSubtypes`` keeps the old types ("in addition", CR 205.1b) and
    counts too — and ``"all"`` for every creature type ("gains all creature
    types" — Amoeboid Changeling; a granted changeling, CR 702.73a — Mirror
    Entity). The caller decides whose creatures it reaches."""
    kinds: list[Literal["chosen", "all"]] = []
    for mod in getattr(static_def, "modifications", None) or ():
        tag = tag_of(mod)
        if tag == "AddChosenSubtype" and getattr(mod, "kind", None) == "CreatureType":
            kinds.append("chosen")
        elif tag == "AddAllCreatureTypes" or (
            tag == "AddKeyword" and mod_keyword_name(mod) == "Changeling"
        ):
            kinds.append("all")
    return tuple(kinds)


def library_search_restriction_side(static_def: object) -> str | None:
    """Whom a library-search restriction binds (CR 701.23a): ``"opponents"`` or
    ``"each"``. ``CantSearchLibrary`` carries the player on ``cause``
    (Stranglehold, Ashiok, Dream Render: opponents; Mindlock Orb: every
    player); ``RestrictLibrarySearchToTop`` on ``who`` (Aven Mindcensor's "if
    an opponent would search a library, that player searches the top four
    cards of that library instead"). ``None`` for any other static."""
    mode = static_mode_tag(static_def)
    if mode == "CantSearchLibrary":
        who = static_mode_field(static_def, "cause")
    elif mode == "RestrictLibrarySearchToTop":
        who = static_mode_field(static_def, "who")
    else:
        return None
    side = _scope_from_player_tag(who)
    return side if side in ("opponents", "each") else None


# ── Voltron and counters reads ──

#: ``Mill`` recipients naming a player other than the effect's controller: the
#: defending player (Nemesis of Reason), the controller of an object an earlier
#: clause chose ("Counter target spell. Its controller mills four cards" —
#: Countermand; Grisly Spectacle), a target player (Millstone, Glimpse the
#: Unthinkable) and a back-reference to one (Demogorgon's Clutches' "Target
#: opponent discards two cards, mills two cards").
_OTHER_PLAYER_MILL_RECIPIENTS: frozenset[str] = PLAYER_BACK_REFERENCES | {
    "DefendingPlayer",
    "ParentTargetController",
    "Player",
}
#: :func:`effect_player_reach` answers that take in another player's library:
#: each opponent, each player (Extract from Darkness), a target player, a
#: per-player loop ("At the beginning of each player's upkeep, that player
#: mills" — Worry Beads).
_OPPONENT_MILL_REACH: frozenset[str] = frozenset(
    {"opponents", "per_opponent", "each", "target", "scoped"}
)


def mill_reaches_opponent(unit: AbilityUnit, node: TypedMirrorNode) -> bool:
    """Whether a ``Mill`` effect ``node`` of ``unit`` can mill a library other
    than its controller's (CR 701.17a: "For a player to mill a number of cards,
    that player puts that many cards from the top of their library into their
    graveyard" — the player named mills, into their own graveyard). phase
    writes most mills Controller-relative, so the recipient alone reads "you";
    the reach is read off the structure around it:

    * the actor :func:`effect_actor_scope` names — an opponent (Maddening
      Cacophony, Mindcrank, Bruvac) or an Aura's enchanted player (Fraying
      Sanity, Curse of the Bloody Tome);
    * the player reach :func:`effect_player_reach` names (each opponent, each
      player, a target player, a per-player loop);
    * the recipient itself (:data:`_OTHER_PLAYER_MILL_RECIPIENTS`), a
      ``Typed`` opponent ("target opponent mills" — Helm of Obedience), or a
      trigger's "that player" unless the trigger watches only you (combat
      damage to a player — Sword of Body and Mind, Captain N'ghathrod).

    A mill whose destination is not the graveyard is no mill (phase labels
    Scroll Rack's library↔hand swap ``Mill``)."""
    if tag_of(node) != "Mill" or getattr(node, "destination", None) != "Graveyard":
        return False
    if effect_actor_scope(unit, node) in ("opponents", ENCHANTED_PLAYER_SCOPE):
        return True
    if effect_player_reach(unit.node, node) in _OPPONENT_MILL_REACH:
        return True
    recipient = recipient_tag(node)
    if recipient in _OTHER_PLAYER_MILL_RECIPIENTS:
        return True
    if recipient == "TriggeringPlayer":
        return triggering_player_side(unit) != "you"
    return filter_controller(getattr(node, "target", None)) == "Opponent"


def mill_reaches_you(unit: AbilityUnit, node: TypedMirrorNode) -> bool:
    """Whether a ``Mill`` effect ``node`` of ``unit`` can mill its controller's
    own library, filling their graveyard (CR 701.17a): the mirror of
    :func:`mill_reaches_opponent`. A mill phase writes Controller-relative
    ("mill three cards" — Stitcher's Supplier), each player's (Extract from
    Darkness), a target player's (Millstone, which can be you) or a trigger's
    "that player" when the trigger watches you reaches you; an opponent's, an
    enchanted player's, a defending player's or one aimed at an opponent does
    not."""
    if tag_of(node) != "Mill" or getattr(node, "destination", None) != "Graveyard":
        return False
    if effect_actor_scope(unit, node) in ("opponents", ENCHANTED_PLAYER_SCOPE):
        return False
    reach = effect_player_reach(unit.node, node)
    if reach in ("opponents", "per_opponent"):
        return False
    if reach == "scoped" and triggering_player_side(unit) == "opponents":
        # "that player" of a trigger watching only opponents (Manic Scribe's
        # "each opponent's upkeep") is never you.
        return False
    recipient = recipient_tag(node)
    if recipient == "TriggeringPlayer":
        return triggering_player_side(unit) == "you"
    if recipient in _OTHER_PLAYER_MILL_RECIPIENTS and recipient != "Player":
        return False
    return filter_controller(getattr(node, "target", None)) != "Opponent"


def blight_placements(
    unit: AbilityUnit, *, costs: bool = True
) -> tuple[TypedMirrorNode, ...]:
    """The blight actions of one unit (CR 701.68a: "To 'blight N' means to put
    N -1/-1 counters on a creature you control"): phase's ``BlightEffect``
    anywhere under the unit, a granted ability's included — "each opponent
    blights 1" (High Perfect Morcant) too, whose counters land on that
    player's creature — and a ``Blight`` leaf of a cost the unit's controller
    pays (:func:`controller_paid_cost_leaves`: Gristle Glutton's "{T}, Blight
    1:", Evershrike's Gift's graveyard ability, a spell's merged additional
    cost). phase types neither as the ``PutCounter`` the counter lanes read. A
    blight phase parks is the residue the recovery grammar reads as ``blight``
    (Sinister Gnarlbark's "draw a card and blight 1"). Without ``costs``, only
    the blights the unit's effects perform."""
    out: dict[int, TypedMirrorNode] = {
        id(n): n for n in unit.iter_typed() if tag_of(n) == "BlightEffect"
    }
    for c in unit.effects:
        if c.recovered_by == "blight":
            out.setdefault(id(c.node), c.node)
    for paid in controller_paid_cost_leaves(unit) if costs else ():
        if tag_of(paid.leaf) == "Blight":
            out.setdefault(id(paid.leaf), paid.leaf)
    return tuple(out.values())


def role_tokens_attached(
    unit: AbilityUnit, *, opponents_too: bool = False
) -> tuple[TypedMirrorNode, ...]:
    """The Role tokens one unit makes you create attached to a creature (CR
    303.7: "Some Aura enchantments also have the subtype 'Role'"; CR 111.10j-r
    define the predefined Role tokens): a ``Token`` effect whose types name
    ``Role``, with an ``attach_to``, created by you (:func:`token_creator_side`
    — Monstrous Rage, Royal Treatment, Ellivere of the Wild Court). A Role put
    on a creature an opponent controls (a ``Typed`` opponent ``attach_to``) is
    left out unless ``opponents_too``: the Aura is yours either way. Which Role
    it is stays the caller's read: the token's ``name``."""
    return tuple(
        n
        for n in unit.iter_typed()
        if tag_of(n) == "Token"
        and "Role" in (getattr(n, "types", None) or ())
        and _present(getattr(n, "attach_to", None))
        and (
            opponents_too
            or filter_controller(getattr(n, "attach_to", None)) != "Opponent"
        )
        and token_creator_side(unit, n) == "you"
    )


def own_token_filters(unit: AbilityUnit) -> tuple[object, ...]:
    """The filters naming tokens YOU control that one unit cares about beyond
    an anthem's pump and a token-watching trigger (CR 111.1: a token is a
    marker used to represent a permanent that isn't a card) — each a filter
    carrying phase's ``Token`` predicate and controller you:

    * a static's ``affected`` set, whatever it does to them — a granted
      ability ("Tokens you control have '{T}: Add {G}.'" — Jaheira, Friend of
      the Forest; Insidious Roots), a rule change ("The 'legend rule' doesn't
      apply to tokens you control" — Cadric, Soul Kindler), damage prevention
      (Emmara Tandris); a granted static's included (Inspiring Leader);
    * a ``TapCreatures`` leaf of a cost you pay ("Tap two untapped tokens you
      control:" — Baylen, the Haymaker; Hazel of the Rootbloom);
    * a trigger's ``valid_source`` ("Whenever a creature token you control
      deals combat damage to a player" — Curiosity Crafter);
    * a cost reduction's count (:func:`cost_reduction_count_filters` —
      "cost {1} less to cast for each creature token you control", Magnus
      the Red).

    The caller turns each into the payoff signal of the kind it names."""

    def mine(filt: object) -> bool:
        return (
            filt is not None
            and "Token" in filter_predicates(filt)
            and filter_controller(filt) == "You"
        )

    out: list[object] = []
    for sdef in iter_static_defs(unit.node):
        aff = getattr(sdef, "affected", None)
        if mine(aff):
            out.append(aff)
    for paid in controller_paid_cost_leaves(unit):
        if tag_of(paid.leaf) == "TapCreatures":
            filt = getattr(paid.leaf, "filter", None)
            if mine(filt):
                out.append(filt)
    if unit.origin == "trigger":
        src = getattr(unit.node, "valid_source", None)
        if mine(src):
            out.append(src)
    out.extend(f for f in cost_reduction_count_filters(unit.node) if mine(f))
    return tuple(out)


# ── Card-advantage reads ──


#: The steps an added step of the same name re-runs (CR 500.9; an added beginning
#: phase holds an upkeep and a draw step, CR 501.1), whose
#: "at the beginning of …" triggers an extra-step card multiplies: upkeep (CR
#: 503), draw (CR 504) and end (CR 513).
EXTRA_STEP_TRIGGER_PHASES: tuple[str, ...] = ("Upkeep", "Draw", "End")


def own_turn_step_triggers(unit: AbilityUnit) -> frozenset[str]:
    """The steps (:data:`EXTRA_STEP_TRIGGER_PHASES`) at whose beginning a trigger
    the unit carries or grants (:func:`iter_unit_trigger_defs`) fires on your own
    turn — "at the beginning of your upkeep" (Phyrexian Arena), "… of each end
    step" (Wound Reflection), "… of your draw step" (Sylvan Library): a
    ``Phase``-mode trigger (:func:`trigger_phase`) not limited to an opponent's
    turn (:func:`trigger_turn_constraint`). An "each player's [step]" or
    "enchanted player's [step]" trigger whose effect falls on the player whose
    step it is (:func:`_aims_at_step_player` — Braids, Cabal Minion; Howling
    Mine) is left out: it treats every player alike rather than paying you
    off; so is one at a NAMED player's step (:data:`_NAMED_STEP_PLAYERS` — the
    enchanted creature's controller, an enchanted or chosen player: Soul Bleed,
    Curse of Thirst, Black Vise) and a pure drawback an added step makes worse
    (:func:`_only_costs_you` — Ball Lightning's end-step sacrifice, Juzám
    Djinn's ping). Keyword
    upkeep costs (cumulative upkeep, echo) are their own trigger modes, never
    ``Phase``; suspend's time-counter removal is one, and an added upkeep
    speeds it up."""
    steps: set[str] = set()
    for trig in iter_unit_trigger_defs(unit):
        if getattr(trig, "mode", None) != "Phase":
            continue
        step = trigger_phase(trig)
        if step not in EXTRA_STEP_TRIGGER_PHASES:
            continue
        constraint = trigger_turn_constraint(trig)
        if constraint == "OnlyDuringOpponentsTurn":
            continue
        if constraint is None and _aims_at_step_player(trig):
            continue
        if tag_of(getattr(trig, "valid_target", None)) in _NAMED_STEP_PLAYERS:
            continue
        if _only_costs_you(trig):
            continue
        steps.add(step)
    return frozenset(steps)


#: A step trigger's ``valid_target`` that names whose step it watches when that
#: is one player the card points at, not you: the enchanted permanent's
#: controller (Soul Bleed), the enchanted player (Curse of Thirst, Paradox Haze),
#: the chosen player (Black Vise).
_NAMED_STEP_PLAYERS: frozenset[str] = frozenset(
    {"ParentTargetController", "AttachedTo", "SourceChosenPlayer"}
)


#: The moves by which a step trigger takes its own card away — the "at the
#: beginning of the end step, sacrifice / return this" drawback (Ball Lightning,
#: Viashino Sandscout, Arc Runner).
_SELF_LEAVE_TAGS: frozenset[str] = frozenset(
    {"Sacrifice", "Bounce", "ChangeZone", "Destroy", "Exile", "ShuffleIntoLibrary"}
)


def _only_costs_you(trig: TypedMirrorNode) -> bool:
    """Whether a step trigger is a pure drawback — every effect of its chain
    (``execute`` and its ``sub_ability`` links) only costs you
    (:func:`_step_effect_cost`) or is bookkeeping on the card itself, so an
    added step makes it WORSE: the card taking itself away ("sacrifice ~ unless
    you pay" — Masticore; Ball Lightning), damage or life loss to you (Juzám
    Djinn; Force of Nature's "pay {G}{G}{G}{G} or take 8"), sacrificing or
    discarding your own things (Leviathan), handing the card over (Wild Dogs),
    a -1/-1 counter on itself (Magmaroth). A symmetric "each player discards"
    counts as a cost; an "each opponent loses" link is a drain. Any effect
    with an upside — a draw, a token, any other counter it builds up (a
    Thallid's spore, a Shrine's charge, Lotus Blossom's petal), a drain, mana
    — keeps the trigger (Phyrexian Arena, Bitterblossom). A trigger that
    works from the graveyard or exile (:func:`ability_zones`) brings the card
    BACK (Squee, Goblin Nabob; Nether Spirit) and stays."""
    if ability_zones(trig) & {"Graveyard", "Exile"}:
        return False
    kinds: list[str | None] = []
    ability = getattr(trig, "execute", None)
    while isinstance(ability, TypedMirrorNode):
        kind = _step_effect_cost(getattr(ability, "effect", None))
        if tag_of(getattr(ability, "player_scope", None)) == "Opponent":
            kind = None  # "each opponent loses …" is a drain, not a cost
        kinds.append(kind)
        ability = getattr(ability, "sub_ability", None)
    return bool(kinds) and all(kinds) and "cost" in kinds


#: Who an effect's ``target`` names when it hits you: the controller, or no
#: recipient at all (Phyrexian Arena's "lose 1 life" carries none).
_YOU_TARGETS: frozenset[str | None] = frozenset({None, "Controller"})


def _step_effect_cost(e: object) -> str | None:
    """``"cost"`` when an effect only costs you, ``"inert"`` when it is
    bookkeeping on the card itself (a shuffle, tapping or untapping it),
    ``None`` when it may help you."""
    t = tag_of(e)
    tgt = getattr(e, "target", None)
    ttag = tag_of(tgt)
    if t in _SELF_LEAVE_TAGS and ttag == "SelfRef":
        return "cost"
    if t in ("DealDamage", "LoseLife", "PayLife") and ttag in _YOU_TARGETS:
        return "cost"
    if t in ("Sacrifice", "Discard") and (
        ttag in ("SelfRef", "Controller") or filter_controller(tgt) == "You"
    ):
        return "cost"
    if t == "GiveControl" and ttag in (None, "SelfRef"):
        return "cost"
    if t == "Shuffle" or (t == "SetTapState" and ttag == "SelfRef"):
        return "inert"
    if t == "PutCounter" and ttag == "SelfRef":
        return "cost" if getattr(e, "counter_type", None) == "M1M1" else None
    return None


def _aims_at_step_player(trig: TypedMirrorNode) -> bool:
    """Whether a per-player step trigger acts on the player whose step it is —
    "that player sacrifices / draws / is dealt damage" (Braids, Cabal Minion;
    Howling Mine; Sulfuric Vortex): a :func:`refers_to_scoped_player` reference
    outside a counted quantity. One only inside a ``Ref`` amount counts the
    players an effect walks (Wound Reflection's "the life they lost this turn",
    Smuggler's Share's "each opponent who drew two or more cards") and keeps the
    trigger."""
    scoped = {id(n) for n in _iter_typed_nodes(trig) if _names_scoped_player(n)}
    if not scoped:
        return False
    counted = {
        id(n)
        for ref in _iter_typed_nodes(trig)
        if tag_of(ref) == "Ref"
        for n in _iter_typed_nodes(ref)
        if _names_scoped_player(n)
    }
    return bool(scoped - counted)


# ── Choices and ability-stripping statics ──


class Choice(NamedTuple):
    """What a ``Choose`` effect chooses (CR 608.2d / 614.12 — a choice made as
    the effect resolves or as a permanent enters): its ``kind`` (``"Opponent"``,
    ``"CreatureType"``, ``"CardType"``, ``"LandType"``, ``"CardName"`` …) and,
    for a restricted choice, the printed ``options`` (Dawn-Blessed Pennant's
    eight creature types); an open choice has none."""

    kind: str
    options: tuple[str, ...] = ()


def choice_of(node: object) -> Choice | None:
    """The :class:`Choice` a ``Choose`` effect node makes, or ``None`` for any
    other node. Phase carries an open choice as a bare tag ("choose a creature
    type": Door of Destinies) and a listed one as a keyed variant whose payload
    lists the options."""
    if tag_of(node) != "Choose":
        return None
    choice = getattr(node, "choice_type", None)
    if isinstance(choice, str):
        return Choice(choice)
    if not isinstance(choice, MirrorVariant):
        return None
    # a bare option list, or one beside a count ("choose two abilities from
    # among first strike, vigilance, and lifelink" — Greymond, Avacyn's Stalwart)
    listed = getattr(choice.inner, "inner", None)
    if not isinstance(listed, list):
        listed = getattr(choice.inner, "options", None)
    options = tuple(str(t) for t in listed) if isinstance(listed, list) else ()
    return Choice(str(choice.key), options)


def chooses(node: object, kind: str) -> bool:
    """Whether ``node`` is a ``Choose`` effect of ``kind`` (an opponent: Fervent
    Mastery, Fateful Handoff; a card name: Garth One-Eye)."""
    choice = choice_of(node)
    return choice is not None and choice.kind == kind


# ── Chosen creature type payoffs (task B-1; backlog (o)) ─────────────────────
# The chosen-type reference markers phase stamps into filters. A CreatureType
# choice made as the permanent enters (CR 614.12 — the Voice of All as-enters
# replacement shape) persists, and every payoff site that cares carries one of
# these filter properties. IsChosenCardType is the spell-cast form (Door of
# Destinies watches CAST SPELLS of the chosen type, a Card filter).
_CHOSEN_TYPE_PREDS = frozenset({"IsChosenCreatureType", "IsChosenCardType"})
#: The creature-type marker alone, for the sites a card type can't fill.
_CHOSEN_CREATURE_PRED = frozenset({"IsChosenCreatureType"})
# Static modes admitted by the marked-static arm: a plain continuous payload
# (Door's dynamic anthem, Adaptive Automaton's lord line) or a trigger-doubler
# over the chosen type (Roaming Throne). Default-deny keeps punisher-shaped
# statics out (An-Zerrin Ruins' marked "CantUntap" static).
_CHOSEN_STATIC_MODES = frozenset({"Continuous", "DoubleTriggers"})
#: The type choices that are not a creature type (CR 205.2a card types; land
#: types): a chosen-type marker read off one of these names no tribe.
_NON_CREATURE_TYPE_CHOICES = frozenset({"CardType", "LandType"})
#: Effects over your own cards that a chosen-type filter narrows: a dig, a
#: reveal-until, a library search, a grant to your next spell.
_CHOSEN_TYPE_SELF_EFFECTS: frozenset[str] = frozenset(
    {"Dig", "RevealUntil", "SearchLibrary", "GrantNextSpellAbility"}
)
#: The answers beside :func:`answers_its_target`'s (destroy, exile, counter)
#: whose filter names what they remove, not what they reward: a chosen-type
#: filter of yours under one is a sweeper's or a misparsed "that player
#: controls" (Tsabo's Decree's destroy), never a payoff.
_CHOSEN_TYPE_ANSWERS: frozenset[str] = frozenset(
    {"Sacrifice", "Bounce", "BounceAll", "DamageAll"}
)


class ChosenTypePayoffs(NamedTuple):
    """Where a card pays off a creature type chosen as it's cast, enters or
    resolves (:func:`chosen_type_payoffs`)."""

    #: The types a restricted chooser may pick (Dawn-Blessed Pennant's eight),
    #: else ``("",)``: an open choice serves whatever tribe a deck fields.
    subjects: tuple[str, ...]
    #: ``(scope, clause)`` per payoff site: ``"you"`` for your own objects or
    #: spells, ``"each"`` for a filter of every player's.
    sites: tuple[tuple[str, str], ...]


def _marked(filt: object, preds: frozenset[str] = _CHOSEN_TYPE_PREDS) -> bool:
    return bool(set(filter_predicates(filt)) & preds)


def _chosen_type_serve_statics(tree: ConceptTree) -> list[tuple[str, str]]:
    """(scope, raw) per marked static that SERVES the chosen type.

    Serve-vs-punish gates, in order: controller ``Opponent`` skips (Plague
    Engineer projects -1/-1 onto an opponent's chosen tribe); a mode outside
    ``_CHOSEN_STATIC_MODES`` skips (An-Zerrin Ruins' CantUntap); a negative
    literal AddPower/AddToughness payload skips (the valence gate — phase
    drops Engineered Plague's marker today, but once its parser structures
    the "-1/-1 to the chosen type" static this gate keeps it out). Controller
    You → scope "you"; unscoped (Cover of Darkness's symmetric Fear grant,
    Urza's-Incubator-style neutral filters) → "each"."""
    out: list[tuple[str, str]] = []
    for unit in tree.units:
        for node in iter_static_defs(unit.node):
            mode = static_mode_tag(node)
            affected = getattr(node, "affected", None)
            if affected is None:
                continue
            ctrl = filter_controller(affected)
            if ctrl == "Opponent":
                continue
            scope = "you" if ctrl == "You" else "each"
            # Cost-reduction rides the ModifyCost static mode: a Reduce whose
            # spell_filter is marked serves the chosen type (Herald's Horn /
            # Urza's Incubator); an Increase would be a tax, never a serve.
            if mode == "ModifyCost":
                inner = getattr(getattr(node, "mode", None), "inner", None)
                if getattr(inner, "mode", None) == "Reduce" and _marked(
                    getattr(inner, "spell_filter", None)
                ):
                    out.append((scope, _node_raw(node)))
                continue
            if not _marked(affected) or mode not in _CHOSEN_STATIC_MODES:
                continue
            if any(
                tag_of(m) in ("AddPower", "AddToughness")
                and isinstance(getattr(m, "value", None), int)
                and getattr(m, "value", 0) < 0
                for m in list_field(node, "modifications")
            ):
                continue
            out.append((scope, _node_raw(node)))
    return out


def _chosen_type_payoffs(tree: ConceptTree) -> ChosenTypePayoffs:
    """The card's payoffs for a chosen creature type (task B-1): Door of
    Destinies, Kindred Discovery, Herald's Horn, Urza's Incubator. The type is
    chosen at runtime, so the payoff serves whatever tribe the deck fields.

    The read keys on the payoff sites that REFERENCE the choice — the
    ``IsChosenCreatureType`` / ``IsChosenCardType`` filter properties — never
    on the ``Choose`` itself (punishers like Engineered Plague choose too).
    Type-GRANTS are the type changers' (CR 613.1d layer 4: granting membership
    is the enabler side; referencing the choice in a reward filter is the
    payoff side). The sites:

    * marked STATICS (:func:`_chosen_type_serve_statics`: continuous payloads,
      trigger-doublers, ModifyCost reductions);
    * marked TRIGGERS: a trigger whose watched card carries the marker
      (Kindred Discovery's enters-or-attacks draw) — scope "you" when the
      watched filter is yours or the trigger is a SpellCast (Door counts the
      spells you cast), "each" for an any-player watch (Species Specialist);
    * the one-shot value of an ability over your permanents of the type
      (Distant Melody), your library or next spell of the type (For the
      Ancestors' dig, Progenitor's Icon's flash), the top card put into your
      hand if it's of the type (Bloodline Shaman), and chosen-type mana
      (Cavern of Souls);
    * a count of creatures of the type, anyone's but an opponent's alone
      (Caller of the Hunt's power and toughness);
    * a creature of the type you sacrifice or tap as a cost (Doom Cannon);
    * damage your sources of the type deal, doubled or raised (Collective
      Inferno) — a prevention (Circle of Solace) guards against the type;
    * a mass effect that spares the type (:func:`spared_types`: Kindred
      Dominance).

    Replacement payoffs over entering creatures (Metallic Mimic) are a known
    not-served-yet class. A card that chooses a card or land type and no
    creature type (Cloud Key, Umori, Shimmer) is no tribal payoff, whatever its
    filter's marker reads. A RESTRICTED chooser (Dawn-Blessed Pennant picks from
    eight printed types) serves only those tribes."""
    choices = [
        choice
        for unit in tree.units
        for eff in unit.effects
        if (choice := choice_of(eff.node)) is not None
    ]
    kinds = {kind for kind, _ in choices}
    if kinds & _NON_CREATURE_TYPE_CHOICES and "CreatureType" not in kinds:
        # CR 205.3m: a card or land type chosen names no creature type.
        return ChosenTypePayoffs(("",), ())
    listed: list[str] = []
    for kind, options in choices:
        if kind != "CreatureType":
            continue
        if not options:
            listed = []
            break
        listed.extend(options)
    subjects = tuple(dict.fromkeys(listed)) or ("",)
    sites = _chosen_type_serve_statics(tree)
    for unit in tree.units:
        node = unit.node
        valid_card = getattr(node, "valid_card", None)
        if unit.origin == "trigger" and valid_card is not None and _marked(valid_card):
            ctrl = filter_controller(valid_card)
            if ctrl != "Opponent":
                mode = getattr(node, "mode", None)
                mode_tag = mode if isinstance(mode, str) else tag_of(mode)
                you = ctrl == "You" or mode_tag == "SpellCast"
                sites.append(("you" if you else "each", _node_raw(node)))
        # Damage your sources of the type would deal, raised (CR 614.1a).
        source = getattr(node, "damage_source_filter", None)
        if (
            unit.origin == "replacement"
            and _marked(source, _CHOSEN_CREATURE_PRED)
            and filter_controller(source) == "You"
        ):
            sites.append(("you", _node_raw(node)))
        # Every count of the type that isn't an opponent's alone.
        for n in unit.iter_typed():
            if (
                tag_of(n) == "ObjectCount"
                and _marked(filt := getattr(n, "filter", None))
                and filter_controller(filt) != "Opponent"
            ):
                sites.append(("you", _node_raw(node)))
                break
    for unit in tree.units if "CreatureType" in kinds else ():
        raw = _node_raw(unit.node)
        answered = {
            id(getattr(n, "target", None))
            for n in iter_typed_nodes(unit.node)
            if answers_its_target(n) or tag_of(n) in _CHOSEN_TYPE_ANSWERS
        }
        # A creature of the chosen type you sacrifice or tap as a cost.
        if any(
            _marked(getattr(leaf, "target", None), _CHOSEN_CREATURE_PRED)
            for c in unit.costs
            for leaf in iter_cost_leaves(c.node)
        ):
            sites.append(("you", raw))
        for n in iter_typed_nodes(unit.node):
            tag = tag_of(n)
            if (
                # Your library or your next spell, of the chosen type.
                (
                    tag in _CHOSEN_TYPE_SELF_EFFECTS
                    and any(
                        _marked(getattr(n, field, None), _CHOSEN_CREATURE_PRED)
                        for field in ("filter", "spell_filter")
                    )
                )
                # The revealed top card to your hand if it's of the type.
                or (
                    tag == "TargetMatchesFilter"
                    and _marked(getattr(n, "filter", None), _CHOSEN_CREATURE_PRED)
                )
                or (tag == "Mana" and "ChosenCreatureType" in mana_restrictions(n))
                or (
                    unit.origin in ("ability", "trigger")
                    and tag == "Typed"
                    and _marked(n, _CHOSEN_CREATURE_PRED)
                    and filter_controller(n) == "You"
                    and id(n) not in answered
                )
            ):
                sites.append(("you", raw))
                break
    if spared_types(tree).chosen:
        sites.append(("you", ""))
    return ChosenTypePayoffs(subjects, tuple(sites))


def chosen_type_payoffs(tree: ConceptTree) -> ChosenTypePayoffs:
    """:func:`_chosen_type_payoffs`, read once per tree."""
    return memo_on(tree, "_xw_chosen_type_payoffs", _chosen_type_payoffs)


def strips_abilities(static_def: object) -> bool:
    """Whether a static removes the abilities its affected object has from its
    rules text (CR 613.1f, layer 6): an explicit "loses all abilities"
    (Imprisoned in the Moon, Minimus Containment) or a land type set to a basic
    land type, which takes them with it (CR 305.7 — Song of the Dryads'
    "colorless Forest land"). A retype that leaves them (One with the Stars,
    Swift Reconfiguration — each keeps all its abilities, per its rulings) does
    not."""
    return any(
        tag_of(m) in ("RemoveAllAbilities", "SetBasicLandType")
        for m in getattr(static_def, "modifications", None) or ()
    )


# ── Planeswalkers named beside creatures ──


def _creature_or_planeswalker_pair(node: object) -> tuple[int, ...]:
    """The ids of the planeswalker arm of ``node`` when it is the bare pair
    "creature or planeswalker" — an ``Or`` of exactly a ``Typed`` Creature and a
    ``Typed`` Planeswalker under one controller and no qualifier past "another"
    ("target creature or planeswalker you control", "another creature or
    planeswalker you control enters", "creatures and/or planeswalkers you
    control"); ``()`` otherwise. A qualified pair ("legendary creatures and
    planeswalkers" — Mox Amber) or a wider list ("artifact, creature, land, or
    planeswalker" — Soul Diviner) is not the pair."""
    if tag_of(node) != "Or":
        return ()
    arms = getattr(node, "filters", None) or ()
    if len(arms) != 2 or any(tag_of(a) != "Typed" for a in arms):
        return ()
    words = [list(getattr(a, "type_filters", None) or ()) for a in arms]
    if not all(len(w) == 1 and isinstance(w[0], str) for w in words):
        return ()  # a subtype or a second type word qualifies the arm
    if sorted(w[0] for w in words) != ["Creature", "Planeswalker"]:
        return ()
    if len({filter_controller(a) for a in arms}) != 1:
        return ()
    for a in arms:
        if any(tag_of(p) != "Another" for p in getattr(a, "properties", None) or ()):
            return ()
    return tuple(id(a) for a in arms if "Planeswalker" in filter_core_types(a))


def planeswalkers_only_beside_creatures(tree: ConceptTree) -> bool:
    """Whether the card names planeswalkers only as half of "creature or
    planeswalker" and never their loyalty: every typed filter naming Planeswalker
    is an arm of the bare pair (:func:`_creature_or_planeswalker_pair`) or the
    card's ``Enchant`` restriction is that pair, and no node counts, adds or
    removes loyalty counters. Such a card protects, recurs or watches your board
    with planeswalkers on it — Angelic Intervention's protection, Kaya's
    Ghostform's return, Fey Steed's targeting trigger, The Western Cloud's
    prevention — rather than rewarding planeswalkers as a group. One that also
    touches loyalty keeps the planeswalker half (Spark Double's copy enters with
    an extra loyalty counter); one phase types no planeswalker filter for
    (Lae'zel, Vlaakith's Champion's counter replacement) is not this read's to
    decide."""
    planeswalker_arms: set[int] = set()
    paired: set[int] = set()
    for n in tree.iter_typed():
        if counter_kind_any(n) == "LOYALTY":
            return False
        if tag_of(n) == "Typed" and "Planeswalker" in filter_core_types(n):
            planeswalker_arms.add(id(n))
        paired.update(_creature_or_planeswalker_pair(n))
    enchants_pair = sorted(tree.card_enchant_core_types) == [
        "Creature",
        "Planeswalker",
    ]
    if not (paired or enchants_pair):
        return False
    return planeswalker_arms <= paired


# ── Theme-page reads (backlog (o), 2026-10-25) ───────────────────────────────
# The structures the last pattern-paged theme sub-avenues needed an ident for.


def _extra_blockers_count(mode: object) -> tuple[bool, int | None]:
    """Whether a static ``mode`` is ``ExtraBlockers``, and its count: N for "can
    block N additional creatures", ``None`` for "any number of creatures"."""
    if not (isinstance(mode, MirrorVariant) and mode.key == "ExtraBlockers"):
        return False, None
    count = mode.inner
    n = count.inner if isinstance(count, MirrorVariant) else count
    return True, n if isinstance(n, int) else None


def _extra_blocker_counts(sdef: object) -> Iterator[int | None]:
    """The ``ExtraBlockers`` counts one static definition carries: its own mode
    (Wall of Glare) or an ``AddStaticMode`` it hands the affected creature
    (Entangler, Echo Circlet)."""
    hit, n = _extra_blockers_count(getattr(sdef, "mode", MISSING))
    if hit:
        yield n
    for mod in list_field(sdef, "modifications"):
        if (carrier := added_static_mode(mod)) is not None:
            hit, n = _extra_blockers_count(getattr(carrier, "mode", MISSING))
            if hit:
                yield n


def iter_static_grant_sites(
    unit: AbilityUnit,
) -> Iterator[tuple[TypedMirrorNode, object]]:
    """``(static_def, host_target)`` for every static def one unit carries or
    hands out: its own (a static unit, a granted static list — ``host_target``
    ``None``) and a one-shot grant's (a ``GenericEffect``'s
    ``static_abilities`` — ``host_target`` the effect's ``target``, which a
    def's ``ParentTarget`` names: "Target creature can block any number of
    creatures this turn" — Valor Made Real; Touch of Vitae). Each def once."""
    granted: set[int] = set()
    for n in unit.iter_typed():
        statics = getattr(n, "static_abilities", None)
        if isinstance(statics, list):
            for sdef in statics:
                granted.add(id(sdef))
                yield sdef, getattr(n, "target", None)
        elif id(n) not in granted and _present(getattr(n, "affected", MISSING)):
            yield n, None


def _blocker_side(affected: object, target: object) -> str:
    """The side of the creature an extra-blockers static reaches: the card
    itself and the creature its Aura or Equipment is attached to are yours (you
    choose what it enchants or equips); a one-shot grant's ``ParentTarget`` is
    its target's controller's ("target creature defending player controls" —
    Blaze of Glory), a target with no controller yours (CR 601.2c: you choose
    the target); a group its filter's, ``"each"`` with no controller."""
    tag = tag_of(affected)
    if tag == "SelfRef" or names_attached_object(affected):
        return "you"
    if tag == "ParentTarget":
        return filter_controller_side(target) or "you"
    return filter_controller_side(affected) or "each"


class ExtraBlockers(NamedTuple):
    """One "can block additional creatures" the card has or grants."""

    side: str  # the blocker's side: "you" | "opponents" | "chosen" | "each"
    count: int | None  # the additional blocks; ``None`` for any number


def extra_blocker_grants(tree: ConceptTree) -> tuple[ExtraBlockers, ...]:
    """Every "can block an additional creature" / "can block any number of
    creatures" the card has or grants (CR 509.1a has each blocker block one
    attacker; these abilities let it block more): a static of the card's own
    (Wall of Glare), one it gives the creature it's attached to (Entangler, Echo
    Circlet), and a one-shot grant to a target (Valor Made Real, Give No
    Ground). The side is the blocker's (:func:`_blocker_side`)."""
    return tuple(
        ExtraBlockers(_blocker_side(getattr(sdef, "affected", None), host), c)
        for unit in tree.units
        for sdef, host in iter_static_grant_sites(unit)
        for c in _extra_blocker_counts(sdef)
    )


# The comparisons a "has N or fewer cards in hand" condition writes, as
# ``(comparator, largest N)`` with the hand count on the left: "no cards" (EQ 0),
# "one or fewer" (LE 1), "fewer than two" (LT 2).
_SMALL_HAND_BOUNDS: dict[str, int] = {"EQ": 0, "LE": 1, "LT": 2}
# The same comparison with the hand count on the right ("0 is at least …").
_FLIPPED_COMPARATORS: dict[str, str] = {"EQ": "EQ", "GE": "LE", "GT": "LT"}


def _hand_count_player(qty: object) -> object | None:
    """The player whose hand a quantity counts — ``HandSize``'s ``player``, or
    the target player of a ``TargetZoneCardCount`` over the hand (Bulwark's
    "the number of cards in that player's hand") — else ``None``."""
    tag = tag_of(qty)
    if tag in ("HandSize", "HandSizeExact"):
        return getattr(qty, "player", None)
    if tag == "TargetZoneCardCount" and getattr(qty, "zone", None) == "Hand":
        return "TargetPlayer"
    return None


#: The player recipients a "their hand" with no target of its own can mean.
_HAND_RECIPIENT_TAGS: frozenset[str] = frozenset(
    {"ScopedPlayer", "TriggeringPlayer", "SourceChosenPlayer", "DefendingPlayer"}
)


def _hand_player_side(
    player: object, unit: AbilityUnit, tree: ConceptTree
) -> str | None:
    """The side of the player whose hand is counted: an opponent, the each-
    opponent (or each-player) loop's "that player" (:func:`scoped_player_scope`),
    a trigger's player (:func:`triggering_player_side`), the opponent the card
    chose as it entered (The Rack: "choose an opponent"), and a target player by
    the side the unit's target filter names (Bulwark's "target opponent"). A
    "their hand" with no target to name is the player the unit deals with
    (Rackling's "deals X damage to that player, where X is 3 minus the number of
    cards in their hand")."""
    tag = player if isinstance(player, str) else tag_of(player)
    if tag == "TargetPlayer" and root_target_filter(unit) is None:
        recipient = next(
            (
                tag_of(t)
                for n in iter_typed_nodes(unit.node)
                if (t := getattr(n, "target", None)) is not None
                and tag_of(t) in _HAND_RECIPIENT_TAGS
            ),
            None,
        )
        if recipient is not None:
            return _hand_player_side(recipient, unit, tree)
    if tag in OPPONENT_ACTOR_TAGS or tag in ("DefendingPlayer", "TargetOpponent"):
        return "opponents"
    if tag == "ScopedPlayer":
        return scoped_player_scope(unit)
    if tag == "TriggeringPlayer":
        return triggering_player_side(unit)
    if tag == "SourceChosenPlayer":
        chooses_opponent = any(
            tag_of(n) == "Choose" and getattr(n, "choice_type", None) == "Opponent"
            for n in tree.iter_typed()
        )
        return "opponents" if chooses_opponent else None
    if tag in TARGETED_PLAYER_TAGS or tag == "TargetPlayer":
        return filter_controller_side(root_target_filter(unit))
    return None


def _small_hand_qtys(node: object) -> Iterator[object]:
    """The hand counts one node reads as small or negated: a condition "has N or
    fewer cards in hand" (:data:`_SMALL_HAND_BOUNDS`) and an amount "N minus the
    number of cards in their hand" (a ``Multiply`` by -1)."""
    tag = tag_of(node)
    if tag in ("QuantityComparison", "QuantityCheck"):
        comp = getattr(node, "comparator", None)
        lhs, rhs = getattr(node, "lhs", None), getattr(node, "rhs", None)
        if tag_of(lhs) != "Ref" and tag_of(rhs) == "Ref":
            lhs, rhs = rhs, lhs
            comp = _FLIPPED_COMPARATORS.get(comp) if isinstance(comp, str) else None
        bound = _SMALL_HAND_BOUNDS.get(comp) if isinstance(comp, str) else None
        value = getattr(rhs, "value", None) if tag_of(rhs) == "Fixed" else None
        if (
            tag_of(lhs) == "Ref"
            and bound is not None
            and isinstance(value, int)
            and value <= bound
        ):
            yield getattr(lhs, "qty", None)
    elif tag == "Multiply" and getattr(node, "factor", None) == -1:
        inner = getattr(node, "inner", None)
        if tag_of(inner) == "Ref":
            yield getattr(inner, "qty", None)


def rewards_opponent_small_hand(tree: ConceptTree) -> bool:
    """Whether the card pays off an opponent's small or empty hand (CR 402.1: a
    player's hand): a condition that an opponent has one or fewer / no cards in
    hand (Shrieking Affliction, Guul Draz Specter, Avatar of Will's discount), or
    damage scaled by "N minus the number of cards in their hand" (The Rack,
    Bulwark). An each-player loop counts its opponents too (Asylum Visitor),
    unless it hands "that player" the cards it checked for: a refill is no
    punisher (Ghirapur Orrery's "that player draws three cards")."""
    for unit in tree.units:
        nodes = list(iter_typed_nodes(unit.node))
        refill = any(
            tag_of(n) == "Draw" and tag_of(getattr(n, "target", None)) == "ScopedPlayer"
            for n in nodes
        )
        for n in nodes:
            for qty in _small_hand_qtys(n):
                player = _hand_count_player(qty)
                if player is None:
                    continue
                side = _hand_player_side(player, unit, tree)
                if side == "opponents" or (side == "each" and not refill):
                    return True
    return False


#: The predefined artifact tokens that make mana or fetch a land: Treasure, Gold,
#: Powerstone and Vibranium sacrifice or tap for mana, a Lander searches for a
#: basic land (CR 111.10a / 111.10c / 111.10h / 111.10w / 111.10u).
RAMP_TOKEN_SUBTYPES: frozenset[str] = frozenset(
    {"Treasure", "Gold", "Powerstone", "Vibranium", "Lander"}
)


def _token_ramps(node: object) -> bool:
    """Whether a ``Token`` effect makes a mana source: a predefined ramp token
    (:data:`RAMP_TOKEN_SUBTYPES`), or one whose own abilities add mana (Kibo's
    Banana)."""
    types = list_field(node, "types")
    if RAMP_TOKEN_SUBTYPES & {t for t in types if isinstance(t, str)}:
        return True
    return any(tag_of(n) == "Mana" for n in iter_typed_nodes(node))


def gives_each_player_ramp(tree: ConceptTree) -> bool:
    """Whether the card gives EVERY player a land or a mana source, as one
    ability every player performs (the wrapper's ``player_scope`` is ``All`` —
    :func:`effect_owner_player_scope`): each player searches for a land (New
    Frontiers, Collective Voyage's join forces, Jungle Wayfinder) or creates a
    Treasure-like token (Marching Duodrone, Descent into Avernus, Edge Rover's
    Lander, Kibo's Banana). The symmetric group-ramp half of a group-mana deck."""
    for unit in tree.units:
        for n in iter_typed_nodes(unit.node):
            tag = tag_of(n)
            if tag not in ("Token", "SearchLibrary"):
                continue
            if effect_owner_player_scope(unit.node, n) != "All":
                continue
            if tag == "Token" and _token_ramps(n):
                return True
            if (
                tag == "SearchLibrary"
                and land_search_colors(getattr(n, "filter", None)) is not None
            ):
                return True
    return False


def watches_each_players_land_taps(unit: AbilityUnit) -> bool:
    """Whether a trigger watches ANY player tapping a land for mana (CR 106.12a):
    "Whenever a player taps a land for mana" — the shared doublers and punishers (Mana
    Flare, Manabarbs, Price of Glory, Storm Cauldron's "a land is tapped for
    mana"). One limited to your lands or to an opponent's is one-sided."""
    if unit.origin != "trigger" or unit.trigger_event != "tapsformana":
        return False
    watched = getattr(unit.node, "valid_card", None)
    return "Land" in filter_core_types(watched) and filter_controller(watched) is None


#: The trigger events a token LEAVING the battlefield fires (CR 603.6c).
_TOKEN_LEAVE_EVENTS: frozenset[str] = frozenset({"sacrificed", "leaves", "dies"})


def watches_your_tokens(unit: AbilityUnit) -> bool:
    """Whether a trigger watches your tokens being made or leaving: "Whenever
    you create a token" (Mirkwood Bats — phase's ``TokenCreated`` with you as
    its player) or "whenever a token you control leaves the battlefield / you
    sacrifice a token" (Nadier's Nightblade, Sanguine Brushstroke's Blood
    tokens) — a ``Token`` property on a watched filter that's not an
    opponent's."""
    if unit.origin != "trigger":
        return False
    event = unit.trigger_event
    if event == "tokencreated":
        return trigger_scope(unit.node) == "you"
    if event in _TOKEN_LEAVE_EVENTS:
        watched = getattr(unit.node, "valid_card", None)
        return has_filter_property(watched, "Token") and (
            filter_controller_side(watched) != "opponents"
        )
    return False


def drains_opponents(
    unit: AbilityUnit, root: object = None, *, any_player_damage: bool = False
) -> bool:
    """Whether anything under ``root`` (default: the whole unit) makes an
    opponent lose life (CR 119.3): a ``LoseLife`` whose recipient is an opponent
    (:func:`lifeloss_recipient_scope`), or whose wrapper an opponent (or every
    player) performs ("each opponent loses 1 life" — Gray Merchant's shape), or
    damage that drains an opponent (:func:`damage_drains_opponent`) — with
    ``any_player_damage``, any damage that can reach a player ("any target")."""
    for n in iter_typed_nodes(unit.node if root is None else root):
        tag = tag_of(n)
        if tag in DAMAGE_EFFECT_TAGS:
            if damage_drains_opponent(unit, n) or (
                any_player_damage and effect_reaches_player(n, unit.node)
            ):
                return True
            continue
        if tag == "LoseLife":
            rs = lifeloss_recipient_scope(n)
            if rs == "opponents":
                return True
            if rs in (None, "each"):
                owner = effect_owner_player_scope(unit.node, n)
                if owner in OPPONENT_WRAPPER_ACTORS or owner == "All":
                    return True
    return False


def makes_creature_tokens_at_once(node: TypedMirrorNode) -> bool:
    """Whether a ``Token`` effect creates two or more CREATURE tokens at once
    — the read's own line for a go-wide maker: a fixed count that high, or a
    variable one (X, "for each …" — Secure the Wastes, Grand Crescendo)."""
    return (
        tag_of(node) == "Token"
        and "Creature" in list_field(node, "types")
        and (amount_is_scaling(node, "count") or amount_factor(node, "count") >= 2)
    )


def _amount_is_power_scaled(amount: object) -> bool:
    """Whether a damage amount is a creature's power, however scaled: its power
    (Fling), twice it (Polliwallop's ``Multiply``), or the greatest power among
    a group (Mega Flare's ``PropertyAggregate``, :data:`AGGREGATE_QTY_TAGS`) —
    CR 208.1 power."""
    return any(
        tag_of(n) == "Power"
        or (tag_of(n) in AGGREGATE_QTY_TAGS and getattr(n, "property", None) == "Power")
        for n in iter_typed_nodes(amount)
    )


def repeats_damage_to_players(unit: AbilityUnit) -> bool:
    """Whether a trigger on damage a source of yours deals deals THAT MUCH damage
    again to players (CR 120.3a: damage to a player makes them lose that much
    life): "whenever ~ deals combat damage to an opponent, it deals that much
    damage to each other opponent" (Hydra Omnivore, Kediss, Super State), "that
    Archer deals that much damage to that creature's controller" (Greatbow
    Doyen), "~ deals that much damage to each opponent" (Imodane). The amount
    is the triggering event's (``EventContextAmount``); a watched source of an
    opponent's never counts. The damage trigger may be one the unit grants
    (Kosei, Penitent Warlord's) or sets up for a turn (Human Torch's)."""
    if not any(
        trigger_def_event(n) == "deals_damage"
        and filter_controller_side(getattr(n, "valid_source", None)) != "opponents"
        for n in iter_unit_trigger_defs(unit, delayed=True)
    ):
        return False
    for n in iter_typed_nodes(unit.node):
        if tag_of(n) not in DAMAGE_EFFECT_TAGS:
            continue
        amount = getattr(n, "amount", None)
        if tag_of(amount) != "Ref" or tag_of(getattr(amount, "qty", None)) != (
            "EventContextAmount"
        ):
            continue
        if effect_reaches_player(n, unit.node):
            return True
    return False


def doubles_opponents_life_loss(unit: AbilityUnit) -> bool:
    """Whether a unit makes an opponent lose life equal to the life they already
    lost this turn — "each opponent loses life equal to the life they lost this
    turn" (Wound Reflection, Archfiend of Despair; CR 119.3): the loss pushed
    through is lost again."""
    for n in iter_typed_nodes(unit.node):
        if tag_of(n) != "LoseLife":
            continue
        if not life_lost_this_turn_sides(getattr(n, "amount", None)):
            continue
        rs = lifeloss_recipient_scope(n)
        owner = effect_owner_player_scope(unit.node, n)
        if rs == "opponents" or owner in OPPONENT_WRAPPER_ACTORS:
            return True
    return False


#: Damage effects whose amount IS the sources' power, with no amount field to
#: read: "Up to two target creatures you control each deal damage equal to their
#: power to another target creature" (Band Together, Allies at Last).
POWER_DAMAGE_TAGS: frozenset[str] = frozenset({"EachDealsDamageEqualToPower"})


def iter_power_damage(root: object) -> Iterator[tuple[TypedMirrorNode, object]]:
    """``(damage effect, recipient)`` for every damage under ``root`` a creature's
    power sizes (:func:`_amount_is_power_scaled`, :data:`POWER_DAMAGE_TAGS`) —
    nested ones included: a delayed trigger's (Judgment of Alexander), an
    ability a card grants (Burning Anger's "{T}: This creature deals damage equal
    to its power to any target")."""
    for n in iter_typed_nodes(root):
        if is_power_damage(n):
            yield (
                n,
                (
                    getattr(n, "recipient", None)
                    if tag_of(n) in POWER_DAMAGE_TAGS
                    else damage_recipient(n)
                ),
            )


def is_power_damage(n: object) -> bool:
    """Whether one node is damage a creature's power sizes
    (:func:`iter_power_damage`'s test)."""
    tag = tag_of(n)
    return tag in POWER_DAMAGE_TAGS or (
        tag in DAMAGE_EFFECT_TAGS
        and _amount_is_power_scaled(getattr(n, "amount", None))
    )


# ── Self drawbacks (backlog (o)) ─────────────────────────────────────────────
# A permanent's own downside: what an ability strip turns off (Abigale), what an
# enlist creature that can't attack anyway is tapped for (Aradesh), what a
# donate deck hands an opponent (Abyssal Persecutor, Demonic Taskmaster).

#: The static modes that keep the card itself out of combat (CR 508.1c / 509.1b:
#: restrictions on attacking and blocking).
COMBAT_RESTRICTION_MODES: frozenset[str] = frozenset(
    {"CantAttack", "CantBlock", "CantAttackOrBlock"}
)

#: The static modes that hold back the object they apply to: the attack and
#: block restrictions (CR 508.1c / 509.1b: a creature "can't attack", "can't
#: block", can block only some creatures), the requirements (CR 508.1d / 509.1c:
#: it attacks or blocks if able; goaded, CR 701.15a; it can't attack or block
#: alone; it attacks the opponent with the most life — Galactus), and the rest
#: that only take from it (it doesn't untap, can't be tapped, can't be
#: regenerated, can't phase in, keeps its damage, assigns no combat damage —
#: Carrion Rats; its activated abilities can't be activated — Arrest; it can't
#: crew — Revoke Privileges; it can't have a keyword — Archetype of Courage; it
#: can't be turned face up — Karlov Watchdog). Handed to a creature they are its
#: drawback.
HANDICAP_MODES: frozenset[str] = COMBAT_RESTRICTION_MODES | frozenset(
    {
        "BlockRestriction",
        "CombatAlone",
        "MustAttack",
        "MustAttackAwayFromSource",
        "MustAttackDefender",
        "MustBlock",
        "AssignNoCombatDamage",
        "CantBeActivated",
        "CantCrew",
        "CantHaveKeyword",
        "CantBeTurnedFaceUp",
        "Goaded",
        "CantUntap",
        "CantTap",
        "CantBeRegenerated",
        "CantPhaseIn",
        "DamageNotRemovedDuringCleanup",
    }
)


def grants_an_ability(mod: object) -> bool:
    """Whether a modification gives the object it lands on an ability that
    serves it: a granted activated or triggered ability, or a granted static
    (``GrantStaticAbility``) that phase types as the object's own ability —
    no ``origin: Resolution``, phase's mark (#11286) of a continuous effect a
    resolving spell or ability generates (CR 611.2c: "Target creature can't
    block this turn", Teferi, Time Raveler's "you may cast sorcery spells as
    though they had flash"), which is that effect, not an ability the object
    gains, so "loses all abilities" leaves it in place (CR 613.1f) — and that
    hands it no handicap
    (:data:`HANDICAP_MODES`: Incite Hysteria's "This creature can't block" is
    a drawback, Chomping Kavu's backup "can't be blocked by creatures with
    power 2 or less" a gift, CR 702.165a)."""
    tag = tag_of(mod)
    if tag != "GrantStaticAbility":
        return tag in ABILITY_GRANT_MOD_TAGS
    definition = getattr(mod, "definition", None)
    if getattr(definition, "origin", None) == "Resolution":
        return False
    return static_mode_tag(definition) not in HANDICAP_MODES


#: The fields a node names a zone in.
_ZONE_FIELDS: tuple[str, ...] = ("zone", "origin", "destination")


def _reads_a_graveyard(tree: ConceptTree) -> bool:
    """Whether a node of the card beyond a mill names the graveyard: a count of
    its cards (Splinterfright's power), a card put there (Sidisi, Brood
    Tyrant's trigger)."""
    return any(
        tag_of(n) != "Mill"
        and any(getattr(n, f, None) == "Graveyard" for f in _ZONE_FIELDS)
        for n in tree.iter_typed()
    )


#: The effects that can hurt their controller (:func:`_harms_you`).
_HARM_TAGS: frozenset[str] = frozenset(
    {
        "Sacrifice",
        "LoseLife",
        "DealDamage",
        "LoseTheGame",
        "Discard",
        "Mill",
        "ChangeZoneAll",
    }
)


def _harms_you(
    unit: AbilityUnit,
    n: TypedMirrorNode,
    *,
    mill_is_fuel: Callable[[], bool] = lambda: False,
) -> bool:
    """Whether one effect hurts the ability's controller beyond the card itself:
    you sacrifice another permanent you pick, lose life, are dealt damage,
    discard, mill or lose the game (CR 701.21a / 119.3 / 120.3 / 701.9a /
    701.17a / 104.3). A self-mill on a card that reads the graveyard is its
    fuel (``mill_is_fuel``, asked only on a mill — Splinterfright), not a
    drawback, the read's own call; what a trigger watching an opponent makes
    "that player" do (Ob Nixilis, Unshackled's sacrifice and life loss) is
    theirs, as is an enchanted player's (:func:`effect_actor_scope`)."""
    tag = tag_of(n)
    if tag not in _HARM_TAGS:
        return False
    owner = effect_owner_player_scope(unit.node, n)
    if owner in OPPONENT_WRAPPER_ACTORS or owner == "All":
        return False
    if effect_actor_scope(unit, n) is not None:
        return False
    theirs = triggering_player_side(unit) == "opponents"
    target = getattr(n, "target", None)
    if tag == "Sacrifice":
        # A permanent of yours you pick — never the card itself (its own
        # fragility, :func:`self_drawbacks`' restriction) or one an effect made
        # and names back ("Sacrifice that token" — Firion).
        return (
            tag_of(target) in OBJECT_FILTER_TAGS
            and filter_controller_side(target) not in ("opponents", "chosen")
            and not (theirs and filter_controller(target) == "ScopedPlayer")
        )
    if tag == "LoseLife":
        scope = lifeloss_recipient_scope(n)
        return scope == "you" or (scope is None and not theirs)
    if tag in ("DealDamage", "LoseTheGame", "Discard") or (
        tag == "Mill" and not mill_is_fuel()
    ):
        if tag == "DealDamage" and tag_of(target) == "ParentTargetController":
            # "deals 1 damage to that creature's controller" off a trigger
            # watching every player's creatures (Rampaging Ferocidon) hits you
            # for each of yours; one watching only an opponent's does not.
            watched = getattr(unit.node, "valid_card", None)
            return (
                unit.origin == "trigger"
                and filter_controller_side(watched) != "opponents"
            )
        return tag_of(target) in ("Controller", None)
    if tag == "ChangeZoneAll":
        # Your whole library exiled (Inverter of Truth, Leveler): the next
        # draw loses (CR 704.5b) unless the graveyard refills it.
        return (
            getattr(n, "origin", None) == "Library"
            and getattr(n, "destination", None) == "Exile"
            and filter_controller(target) == "You"
        )
    return False


def _loses_you_the_game(root: object) -> bool:
    """A "you lose the game" anywhere under ``root`` (a modal arm — Demonic
    Pact's last mode — included), never inside a token the ability makes. A
    target-less loss names its player on the owning ability's ``player_scope``
    (:func:`_game_end_player`: Angel of Destiny's attacked players)."""
    losses = [
        n
        for n in iter_typed_nodes(root)
        if tag_of(n) == "LoseTheGame"
        and (
            tag_of(getattr(n, "target", None)) == "Controller"
            or (
                not _present(getattr(n, "target", MISSING))
                and _game_end_player(root, n) == "you"
            )
        )
    ]
    if not losses:
        return False
    tokens = {
        id(m)
        for t in iter_typed_nodes(root)
        if tag_of(t) == "Token"
        for m in iter_typed_nodes(t)
    }
    return any(id(n) not in tokens for n in losses)


#: The keyword abilities that make a permanent pay to stay or arrive: each
#: sacrifices it unless its cost is paid (cumulative upkeep, CR 702.24a;
#: champion, CR 702.72a), whatever it is paid in.
UPKEEP_COST_KEYWORDS: frozenset[str] = frozenset({"CumulativeUpkeep", "Champion"})


#: The core type whose loss leaves a permanent no creature.
_CREATURE_TYPE = "Creature"
#: The condition nodes a permanent's controller meets only by their own
#: choice (:attr:`OwnHandicap.chosen`).
_CHOSEN_CONDITIONS: frozenset[str] = frozenset(
    {"CastVariantPaid", "SourceAttachedToCreature"}
)


class OwnHandicap(NamedTuple):
    """One static ability a permanent holds its own body back with
    (:func:`own_static_handicaps`)."""

    #: ``combat``: a restriction on its own attacking or blocking (CR 508.1c,
    #: 509.1b: "can't attack", "can't block", or either "unless some condition
    #: is met"); ``shrink``: a negative power or toughness change on itself;
    #: ``not a creature``: it loses the creature type ("As long as …, this
    #: isn't a creature": a ``RemoveType`` of ``Creature`` on itself).
    kind: str
    #: Whether a condition gates it ("as long as …", "unless …").
    conditional: bool
    #: A combat restriction's static mode (``CantAttack``, ``CantBlock``,
    #: ``CantAttackOrBlock``); ``""`` for the other kinds.
    mode: str = ""
    #: Whether a combat restriction names the one player or planeswalker it
    #: can't attack (``attack_defended``: "can't attack its owner"), so it
    #: still attacks the others.
    defended: bool = False
    #: Whether its condition holds only by its controller's own choice
    #: (:data:`_CHOSEN_CONDITIONS`): a cast variant paid (impending's "as
    #: long as it has a time counter", CR 702.176a), or being attached by its
    #: own reconfigure (CR 702.151b).
    chosen: bool = False


def own_static_handicaps(tree: ConceptTree) -> tuple[OwnHandicap, ...]:
    """The statics on ``tree`` that apply to the card itself (``SelfRef``) and
    hold its body back: a combat restriction mode
    (:data:`COMBAT_RESTRICTION_MODES`), a negative power or toughness change
    (:func:`pt_mod_signs`) or a loss of the creature type, each with whether a
    condition gates it. Defender is
    a keyword (CR 702.3b), not a static here. Read by :func:`self_drawbacks`
    and the creature-body facts (``_analysis/links/creature_body.py``)."""
    out: list[OwnHandicap] = []
    for unit in tree.units:
        node = unit.node
        if unit.origin != "static" or tag_of(getattr(node, "affected", None)) != (
            "SelfRef"
        ):
            continue
        condition = getattr(node, "condition", MISSING)
        conditional = _present(condition)
        chosen = conditional and any(
            tag_of(n) in _CHOSEN_CONDITIONS for n in iter_typed_nodes(condition)
        )
        mode = static_mode_tag(node)
        if mode in COMBAT_RESTRICTION_MODES:
            defended = _present(getattr(node, "attack_defended", MISSING))
            out.append(OwnHandicap("combat", conditional, mode, defended))
        if min(pt_mod_signs(node)) < 0:
            out.append(OwnHandicap("shrink", conditional))
        if any(
            tag_of(mod) == "RemoveType"
            and getattr(mod, "core_type", None) == _CREATURE_TYPE
            for mod in list_field(node, "modifications")
        ):
            out.append(OwnHandicap("not a creature", conditional, chosen=chosen))
    return tuple(out)


class SelfDrawbacks(NamedTuple):
    """The drawbacks a permanent puts on itself or its controller."""

    restriction: bool  # it fights, stays or arrives only on a condition
    harm: bool  # it hurts its controller
    #: A ``restriction`` that holds while it is on the battlefield — every one but
    #: a one-time cost of its own enters trigger (Carnage Interpreter's "discard
    #: your hand", Balduvian Horde's "sacrifice it unless you discard a card at
    #: random"): once paid, the body is free to fight.
    standing: bool = False


def _declinable_modes(trigger: object) -> tuple[object, ...]:
    """The modes of a modal trigger whose controller picks freely among them
    (CR 700.2b: "The controller of a modal triggered ability chooses the
    mode(s) as part of putting that ability on the stack"), or ``()``: it need
    not choose every mode, and no rule says every mode comes up in turn
    ("choose one that hasn't been chosen" — Demonic Pact, Captive Audience:
    ``NoRepeatThisGame``) or that an opponent picks."""
    execute = getattr(trigger, "execute", None)
    modal = getattr(execute, "modal", None)
    modes = getattr(execute, "mode_abilities", None)
    if not isinstance(modal, TypedMirrorNode) or not isinstance(modes, list):
        return ()
    # "Choose one or more" still lets a mode go unchosen; "choose both" does not.
    least = getattr(modal, "min_choices", None)
    if not isinstance(least, int) or least >= len(modes):
        return ()
    if tag_of(getattr(modal, "chooser", None)) != "Controller":
        return ()
    constraints = getattr(modal, "constraints", MISSING)
    if isinstance(constraints, list) and any(
        tag_of(c) == "NoRepeatThisGame" for c in constraints
    ):
        return ()
    return tuple(modes)


#: The digital-only instructions that put a card into a hand as a draw does
#: (DD2.1 conjure, DD3.1 seek, DD5.1 and DD6.1 a draft from a spellbook): the
#: three the draws family reads as a card gained (``links.draws.DIGITAL_TO_HAND``).
DIGITAL_GAINS = frozenset({"Seek", "Conjure", "DraftFromSpellbook"})


def gains_a_digital_card(node: object) -> bool:
    """Whether ``node`` is a seek, conjure or draft into a hand
    (:data:`DIGITAL_GAINS`): a card gained, which a discard beside it pays for
    as it pays for a draw ("draft a card from ~'s spellbook, then discard a
    card" — Key to the Archive, a loot)."""
    return (
        tag_of(node) in DIGITAL_GAINS and getattr(node, "destination", None) == "Hand"
    )


def self_drawbacks(tree: ConceptTree) -> SelfDrawbacks:
    """A permanent's own drawbacks.

    ``restriction`` — the card is held back: it can't attack or block unless a
    condition holds ("can't attack unless defending player controls an Island"
    — Sea Serpent; "can't attack or block unless you have seven or more cards in
    hand" — Kefnet the Mindful), it shrinks itself ("gets -1/-1 for each card in
    your hand" — Grim Strider), it has cumulative upkeep (CR 702.24a — Aboroth),
    it sacrifices itself unless you pay (Arcades Sabboth's upkeep, Balduvian
    Horde's enters cost, "When you control no Islands, sacrifice ~"), or it
    costs you a permanent as it enters (Spined Fluke). ``standing`` is the same
    without the costs of its own enters trigger (Balduvian Horde's, Spined
    Fluke's, Carnage Interpreter's "discard your hand"): those are paid once.

    ``harm`` — it hurts its controller every turn or on an event: a mandatory
    trigger that makes you sacrifice another permanent, lose life, take damage,
    discard or mill (Demonic Taskmaster's upkeep sacrifice, Benthic Djinn, Flesh
    Reaver's "deals that much damage to you", Jackal Pup), a "you lose the game"
    (Phage the Untouchable, Demonic Pact, Forbidden Crypt's replacement), or
    "You can't win the game" (Abyssal Persecutor). A loss that pays for a card
    drawn beside it (Dark Confidant's kin), or a card sought, conjured or
    drafted into your hand beside it (:func:`gains_a_digital_card`), is card
    advantage, not a drawback; a
    trigger watching another object enter is an engine's cost; an instant or
    sorcery (a pact's next-upkeep payment) is no permanent to strip or hand
    over; a downside the card hands other permanents (Pillory of the Sleepless,
    Magus of the Tabernacle) is a curse or a stax piece, not its own; a harm in
    a mode you need not choose (:func:`_declinable_modes`) is no drawback unless
    every mode has one."""
    if not set(tree.card_types) & PERMANENT_CARD_TYPES:
        return SelfDrawbacks(restriction=False, harm=False, standing=False)
    # Cumulative upkeep (CR 702.24a) and champion (CR 702.72a: sacrifice it
    # unless you exile another) — keyword costs phase may type only as a keyword.
    restriction = bool(UPKEEP_COST_KEYWORDS & set(tree.card_keywords))
    # a combat restriction on itself only under a condition; any shrink
    restriction = restriction or any(
        h.kind == "shrink" or (h.kind == "combat" and h.conditional)
        for h in own_static_handicaps(tree)
    )
    enters_only = False  # a restriction found only in its own enters trigger
    harm = False
    mill_is_fuel = cache(partial(_reads_a_graveyard, tree))
    for unit in tree.units:
        node = unit.node
        if unit.origin == "static":
            affected = getattr(node, "affected", None)
            if static_mode_tag(node) == "CantWinTheGame" and (
                filter_controller(affected) == "You"
            ):
                harm = True
            continue
        if unit.origin == "replacement":
            harm = harm or _loses_you_the_game(node)
            continue
        if unit.origin != "trigger" or getattr(node, "optional", False) is True:
            continue
        if getattr(node, "mode", None) == "PayCumulativeUpkeep":
            restriction = True
            continue
        if unit.trigger_event == "enters" and (
            tag_of(getattr(node, "valid_card", None)) != "SelfRef"
        ):
            # Another object entering is an engine's cost, not the card's —
            # unless it punishes whoever's creature entered, yours too:
            # Rampaging Ferocidon's "1 damage to that creature's controller".
            if any(
                tag_of(c.node) == "DealDamage"
                and tag_of(getattr(c.node, "target", None)) == "ParentTargetController"
                and _harms_you(unit, c.node)
                for c in unit.effects
            ):
                harm = True
            continue
        # A harm in a mode its controller need not pick is no drawback ("Choose
        # one — … • Investigate. You lose 2 life." — Commander Raffi Musiker).
        modes = _declinable_modes(node)
        if modes and not all(
            _loses_you_the_game(mode)
            or any(
                _harms_you(unit, n, mill_is_fuel=mill_is_fuel)
                for n in iter_typed_nodes(mode)
            )
            for mode in modes
        ):
            continue
        if _loses_you_the_game(node):
            harm = True
            continue
        # a draw the unit pays for, typed or one phase parks (Messenger Jays'
        # "draw a card for each quill vote. For each card drawn this way, discard
        # a card" — a loot); a parked conditional draw pays for nothing when its
        # condition fails (Mindstorm Crown's "draw a card if you had no cards in
        # hand … If you had a card in hand, ~ deals 1 damage to you")
        if any(
            tag_of(c.node) == "Draw"
            or gains_a_digital_card(c.node)
            or (c.concept == "draw" and not residue_is(c.node, "unparsed_condition"))
            for c in unit.effects
        ):
            continue
        if any(
            _harms_you(unit, c.node, mill_is_fuel=mill_is_fuel) for c in unit.effects
        ):
            if unit.trigger_event == "enters":
                enters_only = True
            elif unit.trigger_event == "statecondition":
                restriction = True
            else:
                harm = True
        elif any(
            tag_of(c.node) == "Sacrifice"
            and tag_of(getattr(c.node, "target", None)) == "SelfRef"
            for c in unit.effects
        ):
            if unit.trigger_event == "enters":
                enters_only = True
            else:
                restriction = True
    return SelfDrawbacks(restriction or enters_only, harm, standing=restriction)


# ── Subtype references (backlog (o)) ─────────────────────────────────────────


#: The card-type words a keyword's type parameter may carry beside a subtype.
_CORE_TYPE_WORDS: frozenset[str] = frozenset(
    {*PERMANENT_CARD_TYPES, "Instant", "Sorcery", "Kindred", "Card", "Permanent"}
)


class SparedTypes(NamedTuple):
    """The creature types a card's mass effects leave out (CR 205.3m)."""

    subtypes: frozenset[str]  # "Non-Elf creatures get -2/-2" (Eyeblight Massacre)
    chosen: bool  # "creatures that aren't of the chosen type" (Kindred Dominance)


def _excluded_creature_types(filt: object) -> tuple[set[str], bool]:
    """The creature types an object filter excludes — a ``Non`` subtype entry
    (:func:`filter_non_types`: "each non-Dragon creature") or a ``Not`` arm over
    a subtype or the chosen creature type — and whether the chosen type is one
    of them."""
    subs = {w for w in filter_non_types(filt) if w.lower() in CREATURE_TYPES}
    chosen = False
    for n in iter_typed_nodes(filt):
        if tag_of(n) == "Not":
            negated = getattr(n, "filter", None)
            chosen = chosen or "IsChosenCreatureType" in filter_predicates(negated)
            subs.update(
                s for s in filter_subtypes(negated) if s.lower() in CREATURE_TYPES
            )
    return subs, chosen


def _spared_types(tree: ConceptTree) -> SparedTypes:
    """The creature types the card's harmful mass effects spare: a sweeper, a
    mass shrink or a mass bounce over every object but a type
    (:data:`MASS_FILTER_EFFECT_TAGS`: "Non-Elf creatures get -2/-2 until end of
    turn" — Eyeblight Massacre; "deals 2 damage to each non-Dragon creature" —
    Breath Weapon; "Destroy all creatures that aren't of the chosen type" —
    Kindred Dominance) and an edict every player obeys ("each player sacrifices
    a non-Vampire creature" — Anowon, the Ruin Sage; "that player sacrifices a
    non-Zombie creature" at each player's upkeep — Call to the Grave). Each is
    one-sided against every other type, so a board of that type is what it
    rewards (the lane's call). Left out: a mass effect over an opponent's
    objects alone, which spares their tribe; a targeted effect that can't hit the
    type (Victim of Night's "destroy target non-Vampire, non-Werewolf,
    non-Zombie creature"), which spares no board; a mass pump ("Non-Human
    creatures you control get +3/+3" — Return of the Wildspeaker), which
    rewards the other types; a sacrifice only you make, as a cost or an
    upkeep drawback (Veko, Death's Doorkeeper; Archdemon of Unx); and a
    library dig's "put the rest on the bottom", which moves no permanent
    (Goblin Ringleader)."""
    subs: set[str] = set()
    chosen = False
    for unit in tree.units:
        for n in unit.iter_typed():
            tag = tag_of(n)
            if tag == "PumpAll":
                harms = pump_is_negative(n) or negative_pt_field(n, "toughness")
            elif tag == "ChangeZoneAll":
                harms = getattr(n, "origin", None) == "Battlefield"
            elif tag == "Sacrifice":
                reach = effect_player_reach(unit.node, n)
                if reach == "scoped":
                    reach = scoped_player_scope(unit)
                harms = reach == "each"
            else:
                harms = tag in MASS_FILTER_EFFECT_TAGS
            target = getattr(n, "target", None)
            # A sweep of an opponent's objects alone spares their tribe.
            if not harms or filter_controller_side(target) == "opponents":
                continue
            found, by_choice = _excluded_creature_types(target)
            subs |= found
            chosen = chosen or by_choice
    return SparedTypes(frozenset(subs), chosen)


def spared_types(tree: ConceptTree) -> SparedTypes:
    """:func:`_spared_types`, read once per tree."""
    return memo_on(tree, "_xw_spared_types", _spared_types)


#: Every subtype word of the CR (205.3): a type grant may hand an object only
#: one, and a filter names only one. A misparse's stray word names none: a
#: grant's ("except it's a 4/4 Dragon creature with flying" read as the subtypes
#: ``With`` and ``Flying`` — Will of the Temur) or a filter's (Hive Mind's "may
#: choose new targets for their copy" read as a ``New`` filter, phase v0.133.0).
_SUBTYPE_WORDS: frozenset[str] = (
    CREATURE_TYPES
    | ARTIFACT_TYPES
    | ENCHANTMENT_TYPES
    | PLANESWALKER_TYPES
    | BATTLE_TYPES
    | LAND_SUBTYPE_WORDS
    | SPELL_TYPES
)


#: The players a ``Discard`` names that are someone other than you: a target
#: player, an opponent, the player a reveal or trigger named, the defending
#: player, a target's controller or owner. Your own discard names ``Controller``
#: or no player; "each player discards" is a ``ScopedPlayer`` under a scope that
#: holds you.
_OTHER_DISCARDER_TAGS: frozenset[str] = frozenset(
    {
        "Player",
        "TriggeringPlayer",
        "DeclaredPlayer",
        "DefendingPlayer",
        "ParentTarget",
        "ParentTargetController",
        "ParentTargetOwner",
        "PostReplacementDamageTarget",
    }
)


def _another_players_discard(node: object) -> bool:
    """Whether ``node`` is a ``Discard`` another player makes (a hand attack:
    "Target opponent reveals their hand and discards all colorless nonland
    cards" — Shatter Assumptions; "Target player … discards all Trap cards" —
    Trapfinder's Trick)."""
    if tag_of(node) != "Discard":
        return False
    who = getattr(node, "target", None)
    return tag_of(who) in _OTHER_DISCARDER_TAGS or (
        tag_of(who) == "Typed" and filter_controller_side(who) == "opponents"
    )


def _discarded_card_nodes(discard: object) -> Iterator[object]:
    """The nodes of a ``Discard`` that name the cards discarded: its ``filter``,
    and a count of those cards in the discarder's hand ("discards all colorless
    nonland cards" counts them there). A count of anything else is the card's
    own ("discards a card for each Swamp you control" — Mind Sludge; "for each
    Shrine you control" — Honden of Night's Reach)."""
    yield from iter_typed_nodes(getattr(discard, "filter", None))
    count = getattr(discard, "count", None)
    if any(
        tag_of(q) == "ZoneCardCount" and getattr(q, "zone", None) == "Hand"
        for q in iter_typed_nodes(count)
    ):
        yield from iter_typed_nodes(count)


def _lands_on_opponents(target: object, mover: object) -> bool:
    """Whether a chosen object is an opponent's: a filter of their objects, or
    a card of theirs the ``mover`` puts onto the battlefield under its owner's
    control ("Return target creature card from an opponent's graveyard to the
    battlefield under their control" — Immortal Obligation)."""
    if filter_controller_side(target) == "opponents":
        return True
    return getattr(mover, "enters_under", None) == "ParentTargetOwner" and (
        "Opponent" in filter_owners(target)
    )


def _opponent_only_nodes(tree: ConceptTree) -> frozenset[int]:
    ids: set[int] = set()
    for unit in tree.units:
        for n in unit.iter_typed():
            if _another_players_discard(n):
                ids.update(id(m) for m in _discarded_card_nodes(n))
        if unit.origin not in ("ability", "trigger"):
            continue
        movers = {
            id(target): n
            for n in unit.iter_typed()
            if isinstance(target := getattr(n, "target", None), TypedMirrorNode)
        }
        for target, sdef in _chosen_target_statics(unit.node):
            if _lands_on_opponents(target, movers.get(id(target))):
                ids.update(id(m) for m in iter_typed_nodes(sdef))
    return frozenset(ids)


def opponent_only_nodes(tree: ConceptTree) -> frozenset[int]:
    """The ids of the nodes a card holds that can land only on another
    player's cards, so name nothing of yours: what a hand attack makes another
    player discard (the cards in their hand — a colour or type named only
    there is no plan of your deck's), and a static handed to an opponent's
    object (:func:`_lands_on_opponents`). The one read the "is it yours?"
    lanes ask of a filter that names no controller."""
    return memo_on(tree, "_xw_opponent_only_nodes", _opponent_only_nodes)


class SubtypeRefs(NamedTuple):
    """The subtypes a card's object filters name (CR 205.3: subtypes)."""

    any_side: frozenset[str]  # named by any filter ("Destroy target Goblin")
    yours: frozenset[str]  # named by a filter that isn't an opponent's
    shares_type: bool  # "shares a creature type" (Coat of Arms)
    # a creature type the card hands an object ("That creature is black and is
    # a Nightmare in addition to its other creature types" — Chainer, Dementia
    # Master), also in ``any_side``
    granted: frozenset[str] = frozenset()


def _subtype_refs(tree: ConceptTree) -> SubtypeRefs:
    """The subtypes the card's object filters name, wherever they sit — a lord's
    affected set ("Other Goblin creatures get +1/+1" — Goblin King; "Goblins you
    control have haste" — Goblin Warchief), a count ("for each Elf you
    control"), a cost ("Sacrifice a Goblin" — Skirk Prospector; "behold a
    Goblin" — Champion of the Weird), a spell filter ("Goblin spells you cast
    cost {1} less"), a search ("for a Goblin card"), a trigger's watched
    object, a casting condition ("Cast this spell only if you control two or
    more Vampires" — Feast of Blood), mana spendable only on a type's spells
    ("Spend this mana only to cast Dragon spells" — Crucible of the Spirit
    Dragon, CR 106.6), a creature type it adds to an object, a type its mass
    effects spare (:func:`spared_types`) — and whether a filter asks for a
    creature that shares a creature type with another (Coat of Arms, Shared
    Animosity, a kinship trigger's "If it shares a creature type with this
    creature" — Mudbutton Clanger, Path of Ancestry's commander: a payoff for
    any tribe). ``yours`` leaves out a filter of an opponent's objects
    ("creatures your opponents control"), which names their tribe, not yours,
    and a type the card grants, the tribe's enabler rather than its payoff,
    and one that can land only on another player's cards
    (:func:`opponent_only_nodes`: "discards all Trap cards" — Trapfinder's
    Trick).
    A token the card makes names its types on the token, not a filter
    (``token_maker``'s subject)."""
    # A keyword's own type parameter names its subtype too ("Goblin offering" —
    # Patron of the Akki; "Champion an Elf"), and so does a spell's additional or
    # kicker cost ("sacrifice a Goblin" — Goblin Grenade), which sits beside the
    # units.
    keyword_types = {w for _kw, words in tree.card_keyword_types for w in words}
    # A word that is no CR subtype names none (:data:`_SUBTYPE_WORDS`, the
    # check a filter's subtypes take): Icebreaker Kraken's "Snow land",
    # Banish to Another Universe's "Historic permanent", Hellspur Brute's
    # "affinity for outlaws" (outlaws are a term, CR 700.12, served by
    # ``outlaw_matters``).
    keyword_subs = {
        w
        for w in keyword_types
        if w not in _CORE_TYPE_WORDS and w.lower() in _SUBTYPE_WORDS
    }
    spared = spared_types(tree).subtypes
    # Named on every side alike; ``theirs`` only by an opponent's filter.
    named: set[str] = keyword_subs | spared
    theirs: set[str] = set()
    # A type the card hands an object names it too, on the main page only: a
    # grant is the tribe's enabler, not a payoff for a board of it.
    granted: set[str] = set()
    theirs_only = opponent_only_nodes(tree)
    cost_nodes = [
        m for unit in tree.units for c in unit.costs for m in iter_typed_nodes(c.node)
    ]
    cast_nodes = [
        m
        for cond in (*tree.card_cast_conditions, *tree.card_alt_cost_conditions)
        for m in iter_typed_nodes(cond)
    ]
    for n in (*tree.iter_typed(), *cost_nodes, *cast_nodes):
        tag = tag_of(n)
        # A creature type the card hands an object ("That creature is a black
        # Zombie in addition to its other colors and types" — Rise from the
        # Grave; "this artifact becomes a 4/4 … Dragon artifact creature" — the
        # Monuments; a token copy "except it's a 4/4 black Zombie").
        if tag == "AddSubtype":
            sub_type = getattr(n, "subtype", None)
            if isinstance(sub_type, str) and sub_type.lower() in _SUBTYPE_WORDS:
                granted.add(sub_type)
        elif tag == "Mana":
            named.update(
                w
                for w in mana_spell_type_restriction(n).split()
                if w.lower() in CREATURE_TYPES
            )
        elif tag == "Typed" and (
            subs := [s for s in filter_subtypes(n) if s.lower() in _SUBTYPE_WORDS]
        ):
            if filter_controller_side(n) == "opponents" or id(n) in theirs_only:
                theirs.update(subs)
            else:
                named.update(subs)
    # A "shares a creature type" filter that only picks what a mass effect
    # destroys, exiles or damages is a tribe's hoser, not its payoff: Endemic
    # Plague ("Destroy all creatures that share a creature type with the
    # sacrificed creature") went onto a Vampire deck's tribe page as a
    # Coat of Arms (Blood Rites, 2026-11-02).
    # Only a harmful mass effect — destroyed, damaged, or moved out of play
    # to exile or a graveyard; Resplendent Marshal's counters on "each
    # creature you control that shares a creature type" stay a payoff.
    swept = {
        id(m)
        for n in tree.iter_typed()
        if tag_of(n) in ("DestroyAll", "DamageAll")
        or (
            tag_of(n) == "ChangeZoneAll"
            and change_zone_dirs(n)[1] in ("Exile", "Graveyard")
        )
        for m in iter_typed_nodes(getattr(n, "target", None))
    }
    # Kinship ("if it shares a creature type with this creature" — Wolf-Skull
    # Shaman) compares against the card itself: a payoff for the card's own
    # creature types, not for any tribe — it went onto Squirreled Away's
    # Squirrel page as a Coat of Arms (2026-11-02). Coat of Arms and Shared
    # Animosity compare against another object.
    if any(
        tag_of(n) in ("SharesQuality", "ObjectsShareQuality")
        and getattr(n, "quality", None) == "CreatureType"
        and tag_of(getattr(n, "reference", None)) == "SelfRef"
        for n in tree.iter_typed()
    ):
        named.update(sub for sub in tree.card_subtypes if sub.lower() in CREATURE_TYPES)
    shares = any(
        (
            (
                tag_of(n) in ("SharesQuality", "ObjectsShareQuality")
                and getattr(n, "quality", None) == "CreatureType"
                and tag_of(getattr(n, "reference", None)) != "SelfRef"
            )
            or tag_of(n) == "SharesCreatureTypeWithCommander"
        )
        and id(n) not in swept
        for n in tree.iter_typed()
    )
    return SubtypeRefs(
        frozenset(named | theirs | granted),
        frozenset(named),
        shares,
        frozenset(granted),
    )


#: The most life a player starts a game with: Commander's 40 (CR 903.7).
#: A life payment above it can't be made on the way in (CR 119.4).
MOST_STARTING_LIFE = 40


def pays_beyond_starting_life(unit: AbilityUnit) -> bool:
    """Whether ``unit``'s cost pays more life than any player starts with
    (:data:`MOST_STARTING_LIFE`): a player may pay life only up to their life
    total (CR 119.4), so the ability waits on a life total the deck has to
    build first. Aetherflux Reservoir's "Pay 50 life: ... 50 damage to any
    target" read as removal and upgraded Living Energy's Duplicant
    (2026-11-02)."""
    for leaf in iter_cost_leaves(getattr(unit.node, "cost", None)):
        if tag_of(leaf) != "PayLife":
            continue
        amount = getattr(leaf, "amount", None)
        value = getattr(amount, "value", amount)
        if isinstance(value, int) and value > MOST_STARTING_LIFE:
            return True
    return False


def out_of_reach(unit: AbilityUnit, tree: ConceptTree) -> bool:
    """Whether ``unit`` is an ability the deck can't count on for a job: a
    planeswalker's ultimate (:func:`is_ultimate`) or a cost of more life than
    a player starts with (:func:`pays_beyond_starting_life`)."""
    return is_ultimate(unit, tree) or pays_beyond_starting_life(unit)


def entering_put(
    tree: ConceptTree, kind: str | None, *, chosen: bool = False
) -> object | None:
    """The first instruction of the card's own replacements that puts
    counters of ``kind`` on it as it enters ("This creature enters with X
    +1/+1 counters on it"; CR 614.1c: "[This permanent] enters with ..." is a
    replacement effect), or ``None``. ``kind`` ``None`` is a counter of any
    kind. ``chosen``: only a replacement its controller may choose
    (:func:`_a_choice_as_it_enters`)."""
    for unit in tree.iter_units("replacement"):
        if chosen and not _a_choice_as_it_enters(unit.node):
            continue
        for cnode in unit.effects:
            node = cnode.node
            if (
                tag_of(node) != "PutCounter"
                or tag_of(getattr(node, "target", None)) != "SelfRef"
                or (kind is not None and getattr(node, "counter_type", None) != kind)
            ):
                continue
            return node
    return None


def _a_choice_as_it_enters(node: object) -> bool:
    """Whether a replacement is its controller's option on the card's own
    entering: phase's ``Optional`` mode on a ``Moved`` of the card itself
    (``SelfRef``) to the battlefield."""
    return (
        tag_of(getattr(node, "mode", None)) == "Optional"
        and getattr(node, "destination_zone", None) == "Battlefield"
        and tag_of(getattr(node, "valid_card", None)) == "SelfRef"
    )


def is_ultimate(unit: AbilityUnit, tree: ConceptTree) -> bool:
    """Whether ``unit`` is a planeswalker's ultimate: a loyalty ability whose
    cost takes more loyalty than the card enters with (``card_loyalty``, CR
    306.5b), so it cannot be activated the turn the planeswalker arrives (the
    cost removes counters, CR 606.4, and a cost can't be paid without them,
    CR 118.3) and needs turns of plussing first. Its effect is a payoff for keeping the
    walker alive, not the card's job: Sorin, Lord of Innistrad's [-6]
    "destroy up to three target creatures" made him an interaction card,
    and Liliana, Death's Majesty's [-7] sweep a board wipe (Blood Rites,
    Enduring Enchantments, 2026-11-02). A loyalty ability the walker can pay
    on arrival (Karn Liberated's [-3]) is its job.

    A walker printed with no loyalty of its own, whose own replacement puts
    every loyalty counter on it as it enters (:func:`entering_put`), starts
    with no fixed number, so none of its abilities is an ultimate by this
    read: "Dakkon enters with a number of loyalty counters on him equal to
    the number of lands you control" (Dakkon, Shadow Slayer, printed loyalty
    0, whose [-3] "Exile target creature" was read as one). A walker printed
    above 0 that enters with ADDITIONAL counters keeps its ultimate (Ral,
    Leyline Prodigy, printed 2: his [-8] needs six instant or sorcery spells
    cast that turn to be paid on arrival)."""
    if tree.card_loyalty is None:
        return False
    if not tree.card_loyalty and entering_put(tree, "loyalty") is not None:
        return False
    for cost in unit.costs:
        node = cost.node
        if tag_of(node) != "Loyalty":
            continue
        amount = getattr(node, "amount", None)
        if isinstance(amount, int) and amount < 0 and -amount > tree.card_loyalty:
            return True
    return False


def subtype_refs(tree: ConceptTree) -> SubtypeRefs:
    """:func:`_subtype_refs`, read once per tree."""
    return memo_on(tree, "_xw_subtype_refs", _subtype_refs)


def _watches_creatures(watched: object) -> bool:
    """Whether a trigger's watched filter names creatures, an ``Or`` arm included
    ("Whenever this creature or another Ally you control enters" — Kalastria
    Healer)."""
    return any(
        tag_of(f) in OBJECT_FILTER_TAGS and filter_names_creatures(f)
        for f in or_arms(watched)
    )


def punishes_creatures_entering(unit: AbilityUnit) -> bool:
    """Whether one unit has an enters trigger that burns or drains a player as a
    creature of yours (or any player's) enters — Impact Tremors, Purphoros,
    Corpse Knight, a tribe's (Vigilante Justice's Humans, Scourge of Valkas's
    Dragons) — the trigger's own payload (:func:`drains_opponents`, any player
    reached by damage). The unit's own trigger, a granted or an emblem's one,
    and one an effect sets up for a turn (a ``CreateDelayedTrigger`` —
    Thunder of Unity's chapters) each count; an opponent's creature entering
    (Suture Priest's second trigger) is a punisher of theirs, and so is a
    curse's, watching its enchanted player's creatures (Trespasser's Curse)."""
    for n in unit.iter_typed():
        if tag_of(n) == "CreateDelayedTrigger":
            cond = getattr(n, "condition", None)
            trig, body = getattr(cond, "trigger", None), n
        elif _present(getattr(n, "trigger_zones", MISSING)):
            trig, body = n, n
        else:
            continue
        if not isinstance(trig, TypedMirrorNode) or trigger_def_event(trig) != "enters":
            continue
        watched = getattr(trig, "valid_card", None)
        if (
            filter_controller_side(watched) == "opponents"
            or getattr(watched, "controller", None) == ENCHANTED_PLAYER_SCOPE
        ):
            continue
        if _watches_creatures(watched) and drains_opponents(
            unit, body, any_player_damage=True
        ):
            return True
    return False


def keyword_bodies(tree: ConceptTree) -> frozenset[str]:
    """The keywords (:func:`keyword_subject` spelling) the card puts on bodies of
    yours: a grant to anything not an opponent's — itself, always or on a
    condition ("has flying as long as you control an artifact" — Aeronaut
    Tinkerer), but never by its own activated ability ("{2}: This creature
    gains deathtouch until end of turn" — Poison Dart Frog: an effect grants it,
    CR 113.1a, and counting a body only by a keyword it carries without paying
    is the lane's own call), what it animates ("It's a 1/1 Spirit
    creature with flying" — Abuelo's Awakening), a target or a team — a keyword
    you choose for it ("choose flying, first strike, trample, or rampage 3.
    This creature gains that ability" — Gabriel Angelfire; an Alchemy perpetual
    grant — Second Little Pig), a creature token it makes with the keyword
    (Battle Screech's Birds; a token copy "except it has flying" — Haunting
    Imitation; the Thopter Stridehangar Automaton adds to your tokens) or a
    Vehicle token with it (CR 702.122a: crewed, it becomes an artifact
    creature — Lita, Mechanical Engineer's Zeppelin), and a keyword counter it
    puts on itself or a creature of yours, one chosen at random included (CR
    122.1b — Agent's Toolkit's flying counter, Crystalline Giant) or one a
    creature enters with (Ascent of the Worthy's returned creature). Also a copy
    "except it has haste" (Dack's Duplicate, a copied creature spell —
    Choreographed Sparks), the creature spell a mana ability's mana is spent on
    (Generator Servant's haste), a creature it suspects (menace, CR 701.60c),
    the keyword a printed or granted keyword ability confers
    (:data:`KEYWORD_ABILITY_KEYWORDS`: dash's haste), flash when its casting
    options let you cast the card as though it had it, always or on a condition
    (:func:`casts_as_though_flash` — Necromancy, Crashing Tide), and what a
    residue phase parked puts on a body (``ConceptNode.body_keywords``). The
    bodies a keyword deck counts."""
    return memo_on(tree, "_xw_keyword_bodies", _keyword_bodies)


def made_keyword_bodies(tree: ConceptTree) -> frozenset[str]:
    """The :func:`keyword_bodies` of the bodies the card is or makes — itself
    (a self-grant, its printed keyword abilities' conferred keyword, its
    animation), a creature token, a copy, a permanent it animates or cloaks —
    without its grants onto another permanent (an Aura's "Enchanted creature
    has defender", a target's counter). A body with defender of yours (CR
    702.3b) where a grant of defender is a drawback ("Enchanted creature has
    defender" — Guard Duty)."""
    return memo_on(
        tree, "_xw_made_keyword_bodies", partial(_keyword_bodies, made_only=True)
    )


def own_keyword_bodies(tree: ConceptTree) -> frozenset[str]:
    """The :func:`made_keyword_bodies` of the card's own body alone: a grant to
    itself, always or on a condition (Noble Banneret's "this creature and those
    creatures … have lifelink"; never by its own activated ability, as
    :func:`keyword_bodies` reads it), and its printed keyword
    abilities' conferred keyword — never a token, copy or other permanent it
    makes. Like the rest of the family it leaves the printed keywords themselves
    to the record's ``keywords``."""
    return memo_on(
        tree, "_xw_own_keyword_bodies", partial(_keyword_bodies, own_only=True)
    )


def _keyword_bodies(
    tree: ConceptTree, *, made_only: bool = False, own_only: bool = False
) -> frozenset[str]:
    out: set[str] = set()
    creature = "Creature" in tree.card_types
    printed = {normalised_keyword_name(k) for k in tree.card_keywords}
    if ("suspend" in printed and creature) or any(
        suspends_own_card(u) for u in tree.units
    ):
        out.add("haste")  # CR 702.62a: a creature spell cast this way gains haste
    out.update(
        KEYWORD_ABILITY_KEYWORDS[k] for k in printed & KEYWORD_ABILITY_KEYWORDS.keys()
    )
    if casts_as_though_flash(tree):
        out.add("flash")  # the card itself, cast as though it had flash
    if not (made_only or own_only):
        # a targeting shield the card hands another permanent of yours, where it
        # is a protective keyword: "Creatures you control can't be the targets of
        # blue spells or abilities from blue sources" (Spellbane Centaur, read as
        # a hexproof from blue by the lane's own decision: it stops your own blue
        # spells too, beyond CR 702.11d's opponents'), read as a typed grant is.
        # A creature's own shield gives no signal, as its printed one doesn't
        # (Dan's ruling, 2026-11-25).
        for _unit, sdef, shield in targeting_shields(tree):
            affected = getattr(sdef, "affected", None)
            if (
                shield.subject in CREATURE_SHIELD_SUBJECTS
                and shield.keyword
                and filter_controller_side(affected) != "opponents"
            ):
                out |= _keyword_with_conferred(shield.keyword)
    for unit in tree.units:
        for sdef, mod in iter_mod_sites(unit.node, deep=True):
            affected = getattr(sdef, "affected", None)
            if filter_controller_side(affected) == "opponents":
                continue
            if made_only and not _makes_body(unit, sdef):
                continue
            if own_only and tag_of(affected) != "SelfRef":
                continue
            if unit.kind == "Activated" and tag_of(affected) == "SelfRef":
                continue  # an activated self-grant (Poison Dart Frog's {2})
            if tag_of(mod) == "AddKeyword":
                kw = mod_keyword_name(mod) or ""
                out |= _keyword_with_conferred(kw)
                # a creature card suspending itself (Epochrasite) is cast with
                # haste (CR 702.62a)
                if (
                    creature
                    and normalised_keyword_name(kw) == "suspend"
                    and (tag_of(affected) == "SelfRef")
                ):
                    out.add("haste")
            elif tag_of(mod) == "AddChosenKeyword":
                # the choice is the unit's own, or one the card makes as it
                # enters ("As ~ enters, choose two abilities from among first
                # strike, vigilance, and lifelink" — Greymond, Avacyn's Stalwart)
                out.update(
                    _chosen_keyword_options(unit)
                    or {k for u in tree.units for k in _chosen_keyword_options(u)}
                )
        if own_only:
            continue  # the node and effect arms are bodies the card makes
        for n in unit.iter_typed():
            if not made_only or not _grants_or_unowned(unit, n):
                out |= _keyword_body_node(unit, n)
        for c in unit.effects:
            out.update(c.made_body_keywords if made_only else c.body_keywords)
    out.discard("")
    # Enchant restricts what an Aura can enchant (CR 702.5a): the Aura a card
    # makes or becomes (Scriv, the Obligator's Contract token; Animate Dead) is
    # no keyworded body.
    out.discard("enchant")
    return frozenset(out)


#: The :func:`_keyword_body_node` arms that grant a keyword to a body already
#: there — a spell the mana is spent on, a creature suspected, a keyword counter
#: on a target, a perpetual grant. Every other arm's body is one the card makes:
#: a token, a copy, an animation, a cloaked card, a creature entering with a
#: counter.
_GRANT_BODY_TAGS = frozenset(
    {
        "Mana",
        "Suspect",
        "PutCounter",
        "PutCounterAll",
        "ChooseCounterKind",
        "ApplyPerpetual",
    }
)


def _grants_or_unowned(unit: AbilityUnit, n: TypedMirrorNode) -> bool:
    """Whether a :func:`_keyword_body_node` arm puts its keyword on no body the
    card makes for you: a grant arm (:data:`_GRANT_BODY_TAGS`), or a token whose
    creator could be anyone ("its controller creates" — Basalt Golem's blocker's
    controller, CR 111.2)."""
    tag = tag_of(n)
    if tag in _GRANT_BODY_TAGS:
        return True
    return tag in ("Token", "CopyTokenOf") and token_creator_side(unit, n) == "any"


def _makes_body(unit: AbilityUnit, sdef: object) -> bool:
    """Whether a static def of ``unit`` is the card's own body (``SelfRef``) or
    one it makes: its modifications make its object a creature ("Enchanted land is
    a 2/6 white Wall creature with defender" — Guardian Zendikon), a target of
    yours when the object is the chain's target (never "target noncreature
    artifact they control becomes a 0/4 Wall artifact creature with defender" —
    Welcome to . . .)."""
    affected = getattr(sdef, "affected", None)
    if tag_of(affected) == "SelfRef":
        return True
    if not adds_creature_type(sdef):
        return False
    if tag_of(affected) == "ParentTarget":
        return filter_controller_side(root_target_filter(unit)) == "you"
    return True


def suspends_own_card(unit: AbilityUnit) -> bool:
    """Whether ``unit`` gives suspend to a card of yours it exiles, one that may be
    a creature card: from your hand (Jhoira of the Ghitu's cost), the top of your
    library (The Tenth Doctor, Sibylline Soothsayer), your graveyard (Doom's Time
    Platform) or the spell you cast (Taigam, Master Opportunist). CR 702.62a: you
    may cast it as its last time counter is removed, and a creature spell cast
    this way gains haste. The card the chain exiles is read by the first effect
    that picks it: a library exile by whose library it takes
    (:func:`exiled_library_side`), an exile by whether it may take another
    player's card (:func:`_exiles_other_players_card` — never Delay's countered
    spell or Suspend's target creature), a counter on the card a cost exiled by
    that cost's filter. A watched spell that can't be a creature (Gandalf of the
    Secret Fire's instants and sorceries) gains no haste."""
    if not any(
        tag_of(mod) == "AddKeyword"
        and normalised_keyword_name(mod_keyword_name(mod) or "") == "suspend"
        and tag_of(getattr(sdef, "affected", None))
        in ("ParentTarget", "TriggeringSource")
        for sdef, mod in iter_mod_sites(unit.node, deep=True)
    ):
        return False
    watched = getattr(unit.node, "valid_card", None)
    cores = set(filter_core_types(watched))
    if cores and "Creature" not in cores:
        return False
    for c in unit.effects:
        n = c.node
        tag = tag_of(n)
        if tag in LIBRARY_EXILE_TAGS:
            return exiled_library_side(unit.node, n, unit) == "you"
        if tag in ("ChangeZone", "ChangeZoneAll") and change_zone_dirs(n)[1] == "Exile":
            return not _exiles_other_players_card(unit, n)
        target = getattr(n, "target", None)
        if tag == "PutCounter" and tag_of(target) == "CostPaidObject":
            return any(
                tag_of(leaf) == "Exile"
                and filter_controller_side(getattr(leaf, "filter", None)) == "you"
                for leaf in iter_cost_leaves(getattr(unit.node, "cost", None))
            )
    return False


def _defender_attack_grants(unit: AbilityUnit) -> Iterator[object]:
    """The static definition of every "can attack as though it didn't have
    defender" in ``unit`` (CR 702.3b: "A creature with defender can't
    attack"): a ``CanAttackWithDefender`` static, or the static a grant adding
    that mode sits in (``AddStaticMode``). Read by :func:`lets_defenders_attack`
    (the others it lets attack) and :func:`lets_itself_attack` (the card
    itself), each by its ``affected`` filter."""
    for sdef in iter_static_defs(unit.node, granted=True):
        if static_mode_tag(sdef) == "CanAttackWithDefender":
            yield sdef
    for sdef, mod in iter_mod_sites(unit.node, deep=True):
        if (
            added_static_mode(mod) is not None
            and static_mode_tag(mod) == "CanAttackWithDefender"
        ):
            yield sdef


def lets_defenders_attack(unit: AbilityUnit) -> bool:
    """Whether ``unit`` lets creatures that aren't an opponent's attack as though
    they didn't have defender — a payoff for creatures with defender (CR 702.3b:
    "A creature with defender can't attack"): a ``CanAttackWithDefender`` static
    (High Alert's team, Rolling Stones' Walls, Warmonger's Chariot's equipped
    creature) or the mode a grant adds (``AddStaticMode`` — Assault Formation's
    target, Teyo, Aegis Adept's perpetual one). A creature letting only itself
    attack (Backstreet Bruiser, "as long as it's enchanted or equipped")
    rewards no population."""
    return any(
        tag_of(affected) != "SelfRef"
        and filter_controller_side(affected) != "opponents"
        for affected in (
            getattr(sdef, "affected", None) for sdef in _defender_attack_grants(unit)
        )
    )


#: :func:`lets_itself_attack`'s answers: its own text lets it attack with no
#: condition and no cost, or only under a condition, a cost or an event.
ATTACKS_ALWAYS = "always"
ATTACKS_CONDITIONALLY = "conditionally"


def lets_itself_attack(tree: ConceptTree) -> str:
    """Whether and how a card's own text lets it attack though it has
    defender: :data:`ATTACKS_ALWAYS` for a static of its own with no condition
    (a "can attack as though it didn't have defender" or a loss of its
    defender on itself), :data:`ATTACKS_CONDITIONALLY` where every such text is
    gated: a static's own condition (Backstreet Bruiser's "As long as there are
    two or more counters among creatures you control", Novice Knight's "As long
    as ~ is enchanted or equipped"), an activated ability's cost (Wall of
    Wonder; Torpid Moloch's "Sacrifice three lands: ~ loses defender until end
    of turn") or a trigger's event (Elder Land Wurm's "When this creature
    blocks, it loses defender"); ``""`` where none lets it attack. Read by
    structure: :func:`_defender_attack_grants` with ``affected`` ``SelfRef``,
    or a ``RemoveKeyword`` of ``Defender`` on itself."""
    found = ""
    for unit in tree.units:
        sites = [
            sdef
            for sdef in _defender_attack_grants(unit)
            if tag_of(getattr(sdef, "affected", None)) == "SelfRef"
        ] + [
            sdef
            for sdef, mod in iter_mod_sites(unit.node, deep=True)
            if tag_of(mod) == "RemoveKeyword"
            and normalised_keyword_name(str(getattr(mod, "keyword", ""))) == _DEFENDER
            and tag_of(getattr(sdef, "affected", None)) == "SelfRef"
        ]
        for sdef in sites:
            if unit.origin == "static" and not _present(
                getattr(sdef, "condition", MISSING)
            ):
                return ATTACKS_ALWAYS
            found = ATTACKS_CONDITIONALLY
    return found


#: The defender keyword, folded (:func:`normalised_keyword_name`).
_DEFENDER = "defender"


#: The keyword a keyword ability confers on the permanent it puts onto the
#: battlefield (folded, :func:`normalised_keyword_name`): dash "As long as this
#: permanent's dash cost was paid, it has haste" (CR 702.109a), blitz likewise
#: (702.152a), encore's tokens "gain haste" (702.141a), unearth's returned card
#: "gains haste" (702.84a), awaken's land "becomes a 0/0 Elemental creature with
#: haste" (702.113a), riot's "If you don't, it gains haste" (702.136a — a
#: granted riot, Domri, Chaos Bringer's), afterlife's "Spirit creature tokens
#: with flying" (702.135a — a granted afterlife, Afterlife Insurance's),
#: disguise's "2/2 face-down creature with ward {2}" (702.168a — Fugitive
#: Codebreaker). Suspend's haste is a creature spell's only (702.62a), read off a
#: creature card's own suspend.
KEYWORD_ABILITY_KEYWORDS: dict[str, str] = {
    "dash": "haste",
    "blitz": "haste",
    "encore": "haste",
    "unearth": "haste",
    "awaken": "haste",
    "riot": "haste",
    "afterlife": "flying",
    "disguise": "ward",
}


#: A keyword variant that is the keyword itself (folded): "A 'hexproof from
#: [quality]' ability is a hexproof ability" (CR 702.11d).
KEYWORD_VARIANTS: dict[str, str] = {"hexprooffrom": "hexproof"}


def _keyword_with_conferred(kw: str) -> set[str]:
    """A granted keyword (:func:`keyword_subject` spelling), the keyword it
    confers (:data:`KEYWORD_ABILITY_KEYWORDS`: a granted encore's haste —
    Araumi of the Dead Tide) and the keyword it is a variant of
    (:data:`KEYWORD_VARIANTS`: hexproof from blue is hexproof)."""
    folded = normalised_keyword_name(kw)
    return {
        keyword_subject(kw),
        KEYWORD_ABILITY_KEYWORDS.get(folded, ""),
        KEYWORD_VARIANTS.get(folded, ""),
    }


def _chosen_keyword_options(unit: AbilityUnit) -> set[str]:
    """The keywords a ``Choose`` of a keyword on ``unit`` offers (Gabriel
    Angelfire's "flying, first strike, trample, or rampage 3")."""
    out: set[str] = set()
    for n in unit.iter_typed():
        choice = choice_of(n)
        if choice is not None and choice.kind == "Keyword":
            out.update(keyword_subject(k) for k in choice.options if k.isalpha())
    return out


def counter_keyword(kind: object) -> str:
    """A counter kind's keyword (:data:`_KEYWORD_COUNTERS`), or ``""``."""
    if not isinstance(kind, str):
        return ""
    return _KEYWORD_COUNTERS.get(normalised_keyword_name(kind).replace("_", ""), "")


def _keyword_names(node: object, field: str) -> set[str]:
    """The keywords in ``node``'s keyword list ``field``, in
    :func:`keyword_subject` spelling: a plain one (``"Flying"``) or a
    parameterized one by its name (a token's ``{Ward: {2}}`` — Fugitive of the
    Judoon), each with what it confers (:func:`_keyword_with_conferred`)."""
    out: set[str] = set()
    for k in list_field(node, field):
        name = _keyword_entry_name(k)
        if name is not None:
            out |= _keyword_with_conferred(name)
    out.discard("")
    return out


def _copy_keywords(n: TypedMirrorNode) -> set[str]:
    """The keywords a copy effect's exceptions add (``additional_modifications``'
    ``AddKeyword``\\ s — "except it has haste")."""
    return {
        keyword_subject(mod_keyword_name(m) or "")
        for m in list_field(n, "additional_modifications")
        if tag_of(m) == "AddKeyword"
    }


def _keyword_body_node(unit: AbilityUnit, n: TypedMirrorNode) -> set[str]:
    """The keywords one node of ``unit`` puts on a body of yours
    (:func:`keyword_bodies`' node-level arms)."""
    tag = tag_of(n)
    if tag in ("Token", "CopyTokenOf"):
        if token_creator_side(unit, n) == "opponents":
            return set()
        if tag == "CopyTokenOf":
            return _keyword_names(n, "extra_keywords") | _copy_keywords(n)
        types = list_field(n, "types")
        if "Creature" in types or "Vehicle" in types:
            return _keyword_names(n, "keywords")
        return set()
    # A copy "except it has haste" (CR 707.9b): the copy is what the effect makes
    # yours — a clone entering (Dack's Duplicate), a copied spell (Choreographed
    # Sparks), a creature becoming a copy (Oko, the Ringleader).
    if tag in ("BecomeCopy", "CopySpell"):
        return _copy_keywords(n)
    # The creature spell a mana ability's mana is spent on "gains haste until end
    # of turn" (Generator Servant).
    if tag == "Mana":
        return {
            conferred
            for g in list_field(n, "grants")
            if isinstance(g, MirrorVariant) and g.key == "AddKeywordUntilEndOfTurn"
            for kw in (getattr(g.inner, "keyword", None),)
            if isinstance(kw, str)
            for conferred in _keyword_with_conferred(kw)
        }
    if filter_controller_side(getattr(n, "target", None)) == "opponents":
        return set()
    if tag == "Suspect":
        return {"menace"}  # CR 701.60c: a suspected permanent has menace
    # What an animation makes the permanent: earthbend's "becomes a 0/0 land
    # creature with haste" (CR 701.66a — Toph, the Blind Bandit).
    if tag == "Animate":
        return _keyword_names(n, "keywords")
    # A card you cloak "becomes a 2/2 face-down creature card with ward {2}" (CR
    # 701.58a — Vannifar, Evolved Enigma).
    if tag == "Cloak":
        return {"ward"} if getattr(n, "enters_under", None) == "You" else set()
    if tag in ("PutCounter", "PutCounterAll"):
        return {counter_keyword(counter_kind(n))}
    if tag == "ChooseCounterKind":
        domain = getattr(n, "domain", None)
        return {counter_keyword(k) for k in list_field(domain, "kinds")}
    if tag in ("ChangeZone", "ChangeZoneAll"):
        if getattr(n, "destination", None) != "Battlefield":
            return set()
        return {
            counter_keyword(entry[0])
            for entry in list_field(n, "enter_with_counters")
            if isinstance(entry, list) and entry
        }
    if tag == "ApplyPerpetual":
        return _keyword_names(getattr(n, "modification", None), "keywords")
    # A replacement adding a creature token to the ones you create (Stridehangar
    # Automaton's Thopter, CR 614.1a).
    if getattr(n, "token_owner_scope", None) != "You":
        return set()
    return {
        kw
        for chars in replacement_token_specs(n)
        if "Creature" in list_field(chars, "core_types")
        for kw in _keyword_names(chars, "keywords")
    }


def made_token_subtypes(tree: ConceptTree) -> tuple[tuple[str, str], ...]:
    """``(subtype, how)`` per creature type a token the card makes gets beside
    the ones its ``Token`` node types (``token_maker``'s subjects): a token
    copy you create "except it's a Spirit in addition to its other types"
    (``"copy"`` — Hofri Ghostforge), the Army of an "amass Goblins N" you
    perform (``"amass"``, CR 701.47a), and a creature type you choose from a
    printed list for the tokens it makes ("choose white Citizen, … red Goblin,
    or green Saproling. {3}, {T}: Create a 1/1 creature token of the chosen
    color and type" — ``"chosen"``, Sarpadian Empires, Vol. VII). Raw
    spelling; the caller resolves it against its creature-type vocabulary."""
    out: list[tuple[str, str]] = []
    for unit in tree.units:
        for n in unit.iter_typed():
            if tag_of(n) != "CopyTokenOf" or token_creator_side(unit, n) == "opponents":
                continue
            out.extend(
                (sub, "copy")
                for mod in list_field(n, "additional_modifications")
                if tag_of(mod) == "AddSubtype"
                and isinstance(sub := getattr(mod, "subtype", None), str)
            )
    for event in keyword_action_events(tree):
        if event.tag == "Amass" and event.yours:
            out.extend(
                (sub, "amass")
                for n in event.unit.iter_typed()
                if tag_of(n) == "Amass"
                and isinstance(sub := getattr(n, "subtype", None), str)
            )
    # A creature token of yours with no creature type beside a choice from a
    # printed list ("Red goblin"): the token takes the chosen option's type.
    # Phase-misparse workaround: phase v0.104.0 types no "of the chosen color and
    # type" on the token, so the choice and the token are joined card-wide.
    # Retire when test_chosen_token_type_canary fails RETIRE-READY.
    labeled = [
        word
        for n in tree.iter_typed()
        if (choice := choice_of(n)) is not None and choice.kind == "Labeled"
        for option in choice.options
        for word in option.split()
        if word.lower() in CREATURE_TYPES
    ]
    if labeled and any(
        tag_of(n) == "Token"
        and "Creature" in (types := list_field(n, "types"))
        and not any(t.lower() in CREATURE_TYPES for t in types if isinstance(t, str))
        and token_creator_side(unit, n) != "opponents"
        for unit in tree.units
        for n in unit.iter_typed()
    ):
        out.extend((word, "chosen") for word in labeled)
    return tuple(out)


def made_creature_types(tree: ConceptTree) -> frozenset[str]:
    """The creature types the card's own text makes: those of a creature
    token it creates, whoever creates it (a ``Token``'s types: "create three
    0/1 black Serf creature tokens" — Sengir Autocrat; "Then that player
    creates an X/X white Reflection creature token" — Pure Reflection), those
    :func:`made_token_subtypes` reads beside a ``Token``'s own (a token copy's
    added type, amass's Army, a type chosen from a printed list), and those it
    hands an object (:func:`subtype_refs`' ``granted``: "That creature is
    black and is a Nightmare in addition to its other creature types" —
    Chainer, Dementia Master). Phase's spelling, read once per tree."""
    return memo_on(tree, "_xw_made_creature_types", _made_creature_types)


def _made_creature_types(tree: ConceptTree) -> frozenset[str]:
    tokens = {
        word
        for n in tree.iter_typed()
        if tag_of(n) == "Token" and "Creature" in (types := list_field(n, "types"))
        for word in types
        if isinstance(word, str) and word.lower() in CREATURE_TYPES
    }
    beside = {
        kind
        for kind, _how in made_token_subtypes(tree)
        if kind.lower() in CREATURE_TYPES
    }
    granted = {
        kind for kind in subtype_refs(tree).granted if kind.lower() in CREATURE_TYPES
    }
    return frozenset(tokens | beside | granted)


def makes_equipment(tree: ConceptTree, sides: frozenset[str]) -> bool:
    """Whether the card makes an Equipment (CR 301.5): a token whose types
    include Equipment, created by a player on one of ``sides``
    (:func:`token_creator_side` — Iron Hills Blacksmith, U.S.Agent's Sturdy
    Shield), or a static that adds the Equipment subtype to your artifacts (Dan
    Lewis, Gemcutter Buccaneer, Arterial Alchemy) — that grant arm reads no
    side, ``sides`` gates the tokens only."""
    for unit in tree.units:
        for n in unit.iter_typed():
            tag = tag_of(n)
            if (
                tag == "Token"
                and "Equipment" in list_field(n, "types")
                and token_creator_side(unit, n) in sides
            ):
                return True
            if tag == "AddSubtype" and getattr(n, "subtype", None) == "Equipment":
                return True
    return False


#: The keyword counters (CR 122.1b: "flying, first strike, double strike,
#: deathtouch, decayed, exalted, haste, hexproof, indestructible, lifelink,
#: menace, reach, shadow, trample, and vigilance"), squashed spelling → the
#: :func:`keyword_subject` spelling.
_KEYWORD_COUNTERS: dict[str, str] = {
    kw.replace(" ", ""): kw
    for kw in (
        "flying",
        "first strike",
        "double strike",
        "deathtouch",
        "decayed",
        "exalted",
        "haste",
        "hexproof",
        "indestructible",
        "lifelink",
        "menace",
        "reach",
        "shadow",
        "trample",
        "vigilance",
    )
}
#: The keyword counter kinds by their squashed spelling (``firststrike``).
KEYWORD_COUNTER_KINDS: frozenset[str] = frozenset(_KEYWORD_COUNTERS)


# ── what a condition reads (the quick pass's IN / OUT kinds) ────────────────────

#: A condition read: a source met only in another zone ("as long as this card is
#: in your graveyard", CR 113.6b).
COND_OTHER_ZONE = "source_in_other_zone"
#: A condition on an opponent's state (their poison, life, graveyard, board, the
#: count of players).
COND_OPPONENT = "opponent_state"
#: A condition on a keyword of a card exiled with the source.
COND_EXILED_KEYWORD = "exiled_with_keyword"
#: A condition whose filter names a CREATURE subtype (CR 205.3m).
COND_CREATURE_TYPE = "creature_subtype"
#: A count (or a counter minimum) of yours compared with a printed number it
#: must reach: the read's number is that printed number.
COND_THRESHOLD = "threshold"
#: A cap on counters ("fewer than N counters on it"): the number is the cap.
COND_COUNTER_CAP = "counter_cap"
#: A count of counters on the source itself it must reach ("if it has four or more
#: quest counters on it"): a progress toward a count the card builds; the number is
#: the count.
COND_OWN_COUNTERS = "own_counter_count"
#: A comparison of an EARLIER EFFECT'S AMOUNT with a number above one ("if you draw
#: three or more cards this way"): a count of a counted effect.
COND_EARLIER_AMOUNT = "earlier_effect_amount"
#: A full party: one each of a Cleric, a Rogue, a Warrior and a Wizard (CR 700.8).
COND_FULL_PARTY = "full_party"
#: A condition whose filter names a LAND subtype that is no basic land type (a Gate,
#: a Desert): a count of the deck's other cards, a type match like the creature
#: subtype's (G313.3).
COND_LAND_SUBTYPE = "land_subtype"
#: The land subtypes (CR 205.3i) that are no basic land type.
LAND_SUBTYPES: frozenset[str] = LAND_SUBTYPE_WORDS - frozenset(
    {"forest", "island", "mountain", "plains", "swamp"}
)
#: A condition on the source's own place in combat (it is attacking, blocking or
#: blocked): true on a combat step only, never a share of a lasting stay (G313.6).
COND_COMBAT_STEP = "combat_step"
_COMBAT_STEP_TAGS: frozenset[str] = frozenset(
    {
        "SourceIsAttacking",
        "SourceIsBlocking",
        "SourceIsAttackingOrBlocking",
        "SourceIsBlocked",
    }
)
#: The creature types of a party (CR 700.8): a party's size reaches its full count
#: only with one of each.
PARTY_TYPES: tuple[str, ...] = ("cleric", "rogue", "warrior", "wizard")
#: The reads that are a bar a condition must reach (an Or of them takes its easiest
#: arm; none is read under a Not).
_BAR_KINDS: frozenset[str] = frozenset(
    {COND_THRESHOLD, COND_EARLIER_AMOUNT, COND_FULL_PARTY}
)
#: The quantities that count players, whoever's.
_PLAYER_COUNTS: frozenset[str] = frozenset(
    {"PlayerCount", "OpponentSpellsCastSinceLastTurn"}
)
#: The comparators that reach UP to a printed number, with the number on the right
#: (``count >= 7``) and on the left (``7 <= count``).
_REACHES_UP_LHS: frozenset[str] = frozenset({"GE", "GT", "EQ"})
_REACHES_UP_RHS: frozenset[str] = frozenset({"LE", "LT", "EQ"})


def _operand_qty(side: object) -> object | None:
    """The quantity a comparison's side reads (``Ref``'s), ``None`` for a fixed
    number or a side that is no quantity."""
    if tag_of(side) == "Ref":
        return getattr(side, "qty", None)
    return None


def _operand_fixed(side: object) -> int | None:
    if tag_of(side) == "Fixed":
        value = getattr(side, "value", None)
        return value if isinstance(value, int) else None
    return None


def _qty_on_opponents(qty: object) -> bool:
    """Whether a quantity counts or reads an opponent's (their life, graveyard,
    permanents) or the players themselves."""
    if qty is None:
        return False
    if tag_of(qty) in _PLAYER_COUNTS or quantity_scope(qty) == "opponents":
        return True
    if tag_of(qty) == "ControlledByEachPlayer" and (
        tag_of(getattr(qty, "relation", None)) == "Opponent"
    ):
        # the creatures each opponent controls, the least of them (Rankle)
        return True
    player = getattr(qty, "player", MISSING)
    return _present(player) and controller_side(tag_of(player)) == "opponents"


def _bound(value: object) -> int | None:
    return value if isinstance(value, int) and not isinstance(value, bool) else None


def _on_attached_object(filt: object) -> bool:
    """Whether a typed filter is the source's own attached object (an Aura's
    "enchanted land"): the bearer its controller picked, not an opponent's board."""
    return any(
        tag_of(prop) == "EnchantedBy" for prop in getattr(filt, "properties", ()) or ()
    )


def _leaf_reads(leaf: object, *, negated: bool) -> set[tuple[str, int]]:
    out: set[tuple[str, int]] = set()
    tag = tag_of(leaf)
    if tag == "SourceInZone" and not negated:
        if getattr(leaf, "zone", None) != "Battlefield":
            out.add((COND_OTHER_ZONE, 0))
    elif tag == "OpponentPoisonAtLeast":
        out.add((COND_OPPONENT, 0))
    elif tag == "IsPresent":
        filt = getattr(leaf, "filter", None)
        if filter_controller_side(filt) == "opponents" or (
            tag_of(filt) == "Typed"
            and filter_controller(filt) is None
            and not _on_attached_object(filt)
        ):
            # an opponent's, or ANY player's: the opponents' board in part
            out.add((COND_OPPONENT, 0))
    elif tag == "OnlyIfQuantity":
        # a static's gate on a quantity: read only where it is an opponent's
        for side in (getattr(leaf, "lhs", None), getattr(leaf, "rhs", None)):
            if _qty_on_opponents(_operand_qty(side)):
                out.add((COND_OPPONENT, 0))
    elif tag in _COMBAT_STEP_TAGS and not negated:
        out.add((COND_COMBAT_STEP, 0))
    elif tag in ("QuantityComparison", "QuantityCheck"):
        lhs, rhs = getattr(leaf, "lhs", None), getattr(leaf, "rhs", None)
        if _qty_on_opponents(_operand_qty(lhs)) or _qty_on_opponents(_operand_qty(rhs)):
            out.add((COND_OPPONENT, 0))
        elif not negated:
            comparator = getattr(leaf, "comparator", None)
            fixed_rhs, fixed_lhs = _operand_fixed(rhs), _operand_fixed(lhs)
            bar: int | None = None
            qty = _operand_qty(lhs)
            if fixed_rhs is not None and comparator in _REACHES_UP_LHS:
                bar = fixed_rhs + (1 if comparator == "GT" else 0)
            elif fixed_lhs is not None and comparator in _REACHES_UP_RHS:
                bar = fixed_lhs + (1 if comparator == "LT" else 0)
                qty = _operand_qty(rhs)
            if bar is not None:
                if tag_of(qty) == "PreviousEffectAmount" and bar > 1:
                    out.add((COND_EARLIER_AMOUNT, 0))
                elif tag_of(qty) == "PartySize" and bar >= len(PARTY_TYPES):
                    out.add((COND_FULL_PARTY, 0))
                else:
                    out.add((COND_THRESHOLD, bar))
                if (
                    tag_of(qty) == "CountersOn"
                    and tag_of(getattr(qty, "scope", None)) == "Source"
                ):
                    out.add((COND_OWN_COUNTERS, bar))
    elif tag == "HasCounters":
        minimum, maximum = (
            _bound(getattr(leaf, "minimum", None)),
            _bound(getattr(leaf, "maximum", None)),
        )
        if minimum and not negated:
            out.add((COND_THRESHOLD, minimum))
        if maximum is not None:
            out.add((COND_COUNTER_CAP, maximum))
    return out


def _or_reads(
    parts: list[set[tuple[str, int]]], out: set[tuple[str, int]]
) -> set[tuple[str, int]]:
    """An Or's reads: an easy arm makes an Or easy, so a bar counts only where every
    arm has one, and the easiest arm decides. An arm of a printed number is easier
    than an arm of a count or a party; among numbers the LOWEST arm (an arm's own
    number its highest, an And) is the bar."""
    if not all(any(n in _BAR_KINDS for n, _v in p) for p in parts):
        return {r for r in out if r[0] not in _BAR_KINDS}
    rest = {r for r in out if r[0] not in _BAR_KINDS}
    numbers = [
        max(v for n, v in p if n == COND_THRESHOLD)
        for p in parts
        if any(n == COND_THRESHOLD for n, _v in p)
        and not any(n in (COND_EARLIER_AMOUNT, COND_FULL_PARTY) for n, _v in p)
    ]
    if numbers:
        return rest | {(COND_THRESHOLD, min(numbers))}
    return rest | {r for r in out if r[0] in (COND_EARLIER_AMOUNT, COND_FULL_PARTY)}


def _condition_leaf_reads(cond: object, *, negated: bool) -> set[tuple[str, int]]:
    while isinstance(cond, MirrorVariant):
        cond = cond.inner
    tag = tag_of(cond)
    if tag == "Not":
        return _condition_leaf_reads(getattr(cond, "condition", None), negated=True)
    if tag in ("And", "Or"):
        parts = [
            _condition_leaf_reads(p, negated=negated)
            for p in list_field(cond, "conditions")
        ]
        out: set[tuple[str, int]] = set().union(*parts) if parts else set()
        if tag == "Or":
            out = _or_reads(parts, out)
        return out
    if tag == "ConditionInstead":
        return _condition_leaf_reads(getattr(cond, "inner", None), negated=negated)
    if cond is None or cond is MISSING:
        return set()
    return _leaf_reads(cond, negated=negated)


def condition_reads(cond: object) -> tuple[tuple[str, int], ...]:
    """What a condition of a card's text reads, as (kind, number) pairs read off
    the typed tree: the source in another zone (:data:`COND_OTHER_ZONE`), an
    opponent's state (:data:`COND_OPPONENT`: their poison, a quantity read on
    them or on the players, a presence filter an opponent controls), a keyword of
    a card exiled with the source (:data:`COND_EXILED_KEYWORD`), a creature
    subtype in any filter (:data:`COND_CREATURE_TYPE`), a count of yours that
    must reach a printed number (:data:`COND_THRESHOLD`, its number) and a cap on
    counters (:data:`COND_COUNTER_CAP`), a count of counters on the source it must reach
    (:data:`COND_OWN_COUNTERS`), an earlier effect's amount above one
    (:data:`COND_EARLIER_AMOUNT`) and a full party
    (:data:`COND_FULL_PARTY`). Sorted; empty for none."""
    out = _condition_leaf_reads(cond, negated=False)
    exiled = keyword = False
    for node in iter_typed_nodes(cond):
        tag = tag_of(node)
        if tag == "Typed" and LAND_SUBTYPES.intersection(
            w.lower() for w in filter_subtypes(node)
        ):
            out.add((COND_LAND_SUBTYPE, 0))
        if tag == "Typed" and CREATURE_TYPES.intersection(
            w.lower() for w in filter_subtypes(node)
        ):
            out.add((COND_CREATURE_TYPE, 0))
        elif tag == "ExiledBySource":
            exiled = True
        elif tag == "WithKeyword":
            keyword = True
    if exiled and keyword:
        out.add((COND_EXILED_KEYWORD, 0))
    return tuple(sorted(out))
