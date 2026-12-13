"""Crosswalk signal lanes — card advantage: impulse, draw engines, cantrips,
topdeck selection/stack, exile matters, and facedown matters (split from
crosswalk_signals.py)."""

from __future__ import annotations

import re
from collections.abc import Sequence
from typing import Literal, get_args

from mtg_utils._analysis._sweep_detectors import TOPDECK_STACK_SWEEP_REGEX
from mtg_utils._analysis.card_reads import card_read
from mtg_utils._analysis.lanes._shared import (
    _GRANT_ABILITY_MOD_TAGS,
    _PT_COUNTER_KINDS,
    _REMINDER_RX,
    _condition_leaves,
    _discard_watch_is_opponent,
    _target_owner_beneficiary_scope,
    recovered_card_recursion,
)
from mtg_utils._analysis.signal_base import (
    Signal,
    _clauses,
)
from mtg_utils._analysis.tree_synthesis import (
    _EACH_DRAW_RECIPIENTS,
    SynthesizedNode,
    _is_self_return_effect,
    _is_shuffle_back_effect,
)
from mtg_utils._card_ir.crosswalk import (
    OPPONENT_ACTOR_TAGS,
    OTHER,
    SELF_REFERENCE_TARGETS,
    TARGETED_PLAYER_TAGS,
    YOU_AND_OPPONENT_SCOPE,
    YOUR_ACTORS,
    AbilityUnit,
    ConceptNode,
    ConceptTree,
    ability_zones,
    additional_phase_kind,
    amount_factor,
    amount_is_scaling,
    boost_recipient,
    change_zone_dirs,
    controller_paid_cost_leaves,
    count_operand_filter,
    counter_kind_any,
    counts_opponents_draws,
    earthbend_effects,
    effect_actor_scope,
    effect_filter,
    effect_owner_player_scope,
    effects_by_actor,
    event_source_side,
    exile_pile_counter_kind,
    exiled_library_side,
    explicit_recipient_scope,
    feeds_own_static,
    filter_controller,
    filter_core_types,
    filter_inzone_zones,
    filter_named_zones,
    filter_subtypes,
    filter_takes_in_card,
    graveyard_recursion,
    has_fixed_count,
    hurts_triggering_player,
    is_dies_return_trigger,
    iter_condition_sites,
    iter_cost_leaves,
    iter_mod_sites,
    iter_nested_granted_bodies,
    iter_typed_nodes,
    keyword_resource_events,
    lets_you_play_exiled,
    milled_set,
    mod_keyword_name,
    modal_mode_description,
    normalised_keyword_name,
    optional_clause_actor,
    own_turn_step_triggers,
    permission_tag,
    pt_mod_signs,
    pump_raises,
    raises_with_counters,
    recipient_tag,
    recursion_card_types,
    requires_condition_inner,
    residue_is,
    reveal_until_player,
    static_mode_tag,
    tag_of,
    targets_the_card,
    token_creator_side,
    trigger_phase,
    trigger_scope,
    trigger_subject,
    trigger_subject_scope,
    unit_is_self_tutor,
    unit_zones,
    walk_effect_chain,
    watches_enchanted_opponent,
    watches_itself,
    zone_change_origins,
)
from mtg_utils._card_ir.crosswalk.reads import (
    EXTRA_STEP_TRIGGER_PHASES,
    mill_reaches_you,
)
from mtg_utils._card_ir.mirror.runtime import (
    TypedMirrorNode,
)
from mtg_utils._card_ir.recovery import (
    CARD,
    MANY,
    OTHER_CHOOSER,
    OTHER_PLAYER,
    SELF,
    exiles_your_library,
)
from mtg_utils._card_ir.text_idioms import (
    _TOPDECK_OTHER_ZONE,
    _TOPDECK_YOUR_LIBRARY,
    _topdeck_stack_self,
)
from mtg_utils.card_classify import classifying_keywords


def _impulse_scope(unit: AbilityUnit, tops: list[ConceptNode]) -> str:
    """Whose impulse: "each" when every exile-the-top is done by each player off
    their own library (Omen Machine: an ``All`` wrapper and the ``ExileTop``'s
    ``actor: LibraryPlayer`` — "that player exiles … the player casts it");
    the owner of an earlier target (Audacious Swap: "the owner of target
    nonenchantment permanent … exiles the top card of their library … they may
    cast it", :func:`_target_owner_beneficiary_scope`, "any" without a target);
    else "you"."""
    if all(
        getattr(c.node, "actor", None) == "LibraryPlayer"
        and effect_owner_player_scope(unit.node, c.node) == "All"
        for c in tops
    ):
        return "each"
    if all(
        tag_of(getattr(c.node, "player", None)) == "ParentTargetOwner" for c in tops
    ):
        return _target_owner_beneficiary_scope(unit) or "any"
    return "you"


def _impulse_top_play(tree: ConceptTree) -> list[Signal]:
    """impulse_top_play — a one-shot "exile the top, you may play/cast it"
    engine (CR 601.3b / 116): Light Up the Stage, Act on Impulse, Etali. The
    typed anchor is granularity (a): ONE non-static unit carrying BOTH an
    ``ExileTop`` effect AND its play-permission sibling — a
    ``GrantCastingPermission`` of ``PlayFromExile`` (the impulse grant) or a
    ``CastFromZone`` (Etali's cast-from-among). The exiled library must be
    reachable as YOURS: an ``ExileTop`` whose ``player`` names another player
    only (``ParentTarget`` — Gonti, Night Minister steals from the damaged
    opponent's library) is a theft engine, not your impulse (checklist #5).
    The ONGOING top-play statics (Bolas's Citadel) are a static-mode unit,
    structurally disjoint → play_from_top (checklist #3: the static /
    non-static split is the discriminator). Scope "you".

    task #95 adds the ``synth_impulse_top_play`` bucket-B marker check
    (see :func:`~mtg_utils._analysis.tree_synthesis.
    _arm_known_token_impulse_top_play`'s own docstring) — the Junk
    predefined-token cycle's "Exile the top card of your library. You may
    play that card this turn" ability rides a zero-unit text-only tree
    with no exile_top/cast_from_zone pair to walk structurally.

    Three shapes outside one unit, all scope "you":

    * a GRANTED impulse — the pair inside a granted trigger or ability body
      (:func:`iter_nested_granted_bodies`): Capricious Sliver's Slivers have
      "Whenever this creature deals combat damage to a player, exile the top
      card of your library. You may play that card this turn.";
    * the exile and the permission in two units: Uba Mask's draw replacement
      exiles the card and its ``ExileCastPermission`` static lets each player
      play the cards they exiled with it; Share the Spoils' triggers exile the
      top of each player's library and a parked ability lets each player play
      from among them (:func:`_plays_exiled_cards`);
    * hideaway (CR 702.75a): the enters trigger exiles one of the top cards
      face down (phase's ``HideawayConceal``) and another ability plays "the
      exiled card" (a ``CastFromZone`` of ``ExiledBySource`` — Shelldock Isle,
      Fight Rigging). Watcher for Tomorrow, which only returns the card to
      your hand, stays out.
    """
    hides_cards = False  # an own-library exile the permission is in another unit
    exile_permission = False  # a permission to play cards exiled with the card
    for unit in tree.units:
        if unit.origin == "static":
            exile_permission |= static_mode_tag(unit.node) == "ExileCastPermission"
        else:
            tops = _own_top_exiles(unit.node, unit.effects, unit)
            if tops:
                for c in unit.effects:
                    if lets_you_play_exiled(c):
                        scope = _impulse_scope(unit, tops)
                        return [
                            Signal(
                                "impulse_top_play", scope, "", c.raw, tree.name, "high"
                            )
                        ]
            hides_cards |= bool(tops) or _hides_own_card(unit)
            exile_permission |= any(_plays_exiled_cards(c) for c in unit.effects)
        for _kind, body in iter_nested_granted_bodies(unit.node):
            effects = list(walk_effect_chain(body))
            if _own_top_exiles(body, effects) and any(
                lets_you_play_exiled(c) for c in effects
            ):
                return [Signal("impulse_top_play", "you", "", "", tree.name, "high")]
    if hides_cards and exile_permission:
        return [Signal("impulse_top_play", "you", "", "", tree.name, "high")]
    for c in tree.iter_concepts():
        if c.concept == "synth_impulse_top_play":
            return [Signal("impulse_top_play", "you", "", "", tree.name, "high")]
    return []


def _own_top_exiles(
    root: object, effects: Sequence[ConceptNode], unit: AbilityUnit | None = None
) -> list[ConceptNode]:
    """The ``ExileTop`` effects among ``effects`` (owned by ``root``, of
    ``unit`` when not a granted body), or ``[]`` when none of them exiles from
    YOUR library (:func:`exiled_library_side` — yours, or every player's
    including yours): another player's library only is theft, not your impulse
    (Gonti, Night Minister's "that player's library"; Brainstealer Dragon's
    opponent wrapper; Maralen, Fae Ascendant's "target opponent's library")."""
    tops = [c for c in effects if c.concept == "exile_top"]
    if all(
        exiled_library_side(root, c.node, unit) not in ("you", "each")
        or c.scope == "opponents"
        for c in tops
    ):
        tops = []
    # a parked exile of the top of your library the recovery read (Magus of the
    # Mind's "exile the top X cards", where X is …)
    return [*tops, *(c for c in effects if exiles_your_library(c))]


def _hides_own_card(unit: AbilityUnit) -> bool:
    """Hideaway (CR 702.75a): a ``Dig`` of your library (its ``player`` is the
    ``Controller``) into exile, with phase's ``HideawayConceal`` turning the card
    face down. Gonti, Lord of Luxury (target opponent's library) and Thief of
    Sanity ("that player's library" — the ``TriggeringPlayer``) hide a card the
    same way from another library — theft, not your impulse."""
    return any(tag_of(n) == "HideawayConceal" for n in unit.iter_typed()) and any(
        getattr(c.node, "destination", None) == "Exile"
        and tag_of(getattr(c.node, "player", None)) == "Controller"
        for c in unit.effect_concepts("dig")
    )


#: The ``CastFromZone`` targets that name the cards the card itself exiled:
#: hideaway's "the exiled card" (CR 702.75a) and "cards exiled with ~".
_EXILED_BY_SOURCE_TARGETS: frozenset[str] = frozenset({"ExiledBySource"})


def _plays_exiled_cards(c: ConceptNode) -> bool:
    """A permission to play cards the card exiled, read apart from the exile:
    a ``CastFromZone`` of the cards exiled with it (Shelldock Isle's "{U}, {T}:
    You may play the exiled card"), a ``PlayFromExile`` grant, or a recovered
    cast permission phase parked whole (Share the Spoils' "that player may play
    a land or cast a spell from among cards exiled with ~") that names no
    graveyard or hand."""
    if c.concept == "grant_cast_permission":
        return permission_tag(c.node) == "PlayFromExile"
    if c.concept != "cast_from_zone":
        return False
    if c.recovered_by == "cast_from_zone":
        return not ({"Graveyard", "Hand"} & set(c.zones))
    tgt = getattr(c.node, "target", None)
    # "a card exiled with ~" can arrive as ``And[InZone Exile, ExiledBySource]``
    # (Raphael, Most Attitude).
    parts = getattr(tgt, "filters", None) if tag_of(tgt) == "And" else [tgt]
    return any(tag_of(p) in _EXILED_BY_SOURCE_TARGETS for p in parts or ())


def _play_from_top(tree: ConceptTree) -> list[Signal]:
    """play_from_top — the ONGOING permission to play/cast from the top of
    your library (CR 116 / 601.3b): Bolas's Citadel, Future Sight. Reads
    phase's dedicated ``TopOfLibraryCastPermission`` static MODE
    (:func:`static_mode_tag`) — a pure typed read where the live path needed
    a recovered ``from:library`` zone marker. A granted-impulse static
    (Capricious Sliver — a ``Continuous`` mode granting an exile-the-top
    trigger) carries a different mode and never fires; the one-shot impulse
    is the sibling lane. Scope "you".
    """
    for unit in tree.units:
        if unit.origin == "static" and (
            static_mode_tag(unit.node) == "TopOfLibraryCastPermission"
        ):
            return [Signal("play_from_top", "you", "", "", tree.name, "high")]
    return []


def _counter_manipulation(tree: ConceptTree) -> list[Signal]:
    """counter_manipulation — a +1/+1 / -1/-1 counter MOVE or REMOVE (CR
    122.1 / 122.6): Bioshift's p1p1 move; Walking Ballista's "Remove a +1/+1
    counter from this creature:" cost; Carnifex Demon's m1m1 remove-cost. The
    kind gate (:data:`_PT_COUNTER_KINDS`) is the whole discriminator vs
    charge/oil/loyalty/fade spends (split-lane #4 — Tangle Wire's fade
    remove, Power Conduit's kindless ``Any`` remove stay out). Three typed
    surfaces: a ``MoveCounters`` / ``RemoveCounter`` EFFECT, and a
    ``RemoveCounter`` activation COST (read through ``Composite`` nesting —
    the remove-as-cost the OLD lossy IR needed a supplement re-parse for).
    Scope "you".
    """
    for unit in tree.units:
        for c in unit.effects:
            if tag_of(c.node) in ("MoveCounters", "RemoveCounter") and (
                counter_kind_any(c.node) in _PT_COUNTER_KINDS
            ):
                return [
                    Signal("counter_manipulation", "you", "", c.raw, tree.name, "high")
                ]
        for leaf in iter_cost_leaves(getattr(unit.node, "cost", None)):
            if tag_of(leaf) == "RemoveCounter" and (
                counter_kind_any(leaf) in _PT_COUNTER_KINDS
            ):
                return [
                    Signal("counter_manipulation", "you", "", "", tree.name, "high")
                ]
    return []


# ``_EACH_DRAW_RECIPIENTS`` (the group_hug_draw direction — ``ScopedPlayer``
# deliberately ABSENT, Howling Mine's each-player Phase trigger routes to
# card_draw_engine / target_player_draws instead) moved to tree_synthesis.py
# so :func:`has_structural_group_hug_draw` and this lane share ONE source
# (imported above).
# Draw recipients naming a DIRECTED single player (CR 121.1) — the
# target_player_draws forced-draw direction (Bloodgift Demon's ``Player``).
# ADR-0038 W3 batch 6 (draw-etb-tokens cluster) widened three tags, all
# corpus-verified DIRECTED-at-one-player shapes (never a group/"each
# player" distribution, which stays routed to group_hug_draw per the
# ScopedPlayer exclusion below): ``Typed`` — a player FILTER recipient
# whose controller names ``Opponent`` (Lord of Tresserhorn, Communal
# Brewing, Sphinx of Enlightenment's "target opponent draws" — phase
# models "target/each opponent" as a Typed player filter, not a bare
# ``Target``/``Player`` tag); ``ParentTargetController`` — the controller
# of a PREVIOUSLY TARGETED object draws (Call to Heel's "Its controller
# draws a card" off a bounced creature, Gwafa Hazid's stolen-creature
# controller, Acolyte Hybrid's destroyed-artifact controller — CR
# 121.1/608.2h, the object-chain analog of a direct player target);
# ``TriggeringPlayer`` — the SPECIFIC player who performed the watched
# action draws (Curse of Chaos's attacking player), a single determined
# player exactly like a direct target, not a distributed group. Corpus-
# verified: ``OriginalController`` is DELIBERATELY absent — every corpus
# instance is the "you AND target opponent EACH draw" idiom's OWN-caster
# half (Secret Rendezvous's SECOND Draw node — "you" back-referenced as
# the spell's original controller, not a directed target at all; the
# SIBLING ``Typed(Opponent)`` Draw is what actually fires). ADR-0038 W5
# tails: ``Any`` admitted unconditionally too — the "you and X each draw"
# multi-recipient idiom's COLLAPSED single-node form (Karazikar, the Eye
# Tyrant's "you and the attacking player each draw", Zurzoth's "you and
# those players", Nelly Borca's "you and the controller of those
# creatures", Cait's "you and defending player", Splinter's "you and
# another target player") — phase folds the whole multi-player set into
# ONE ``Draw`` node tagged ``Any`` rather than the paired OriginalController
# / ScopedPlayer shape below. Corpus-verified exhaustively (the ONLY tag
# used for a ``Draw`` node's recipient, whole commander-legal corpus): 6
# hits, all this same directed multi-recipient idiom, 0 exceptions — no
# phrase gate needed (several of the 6 don't even contain the phrase
# gate's word list — "the attacking player"/"those players"/"defending
# player" — so gating would UNDER-fire the very class it exists to admit).
# CR 121.1. ``ParentTargetOwner`` (the OWNER, not controller, of a
# previously targeted object — CR 108.3) joined this UNCONDITIONAL set in
# task #93: a full commander-legal corpus census of every
# ``ParentTargetOwner``-tagged Draw node (32,521 cards scanned) turns up
# EXACTLY 4 hits, whole population, 0 exceptions — Oft-Nabbed Goat ("its
# owner draws that many cards"), Apple of Eden // Isu Relic ("its owner
# draws a card"), Oblation and Deadly Cover-Up ("The owner of target
# nonland permanent shuffles it into their library, then draws two
# cards." / "That player shuffles, then draws a card for each card
# exiled..."). All 4 are the SAME genuine same-unit "target X's owner
# gets the draw" idiom (no bled-from-elsewhere false positive anywhere in
# the tag's population), so unlike the phrase-gated tags below there is
# no bleed risk to guard against — moving it here also fixes the
# previously-deferred comma-gap miss on Oblation/Deadly Cover-Up (task
# #91 finding): their draw sits in a "..., then draws ..." clause with a
# comma between the owner reference and the verb that
# :data:`_TARGET_PLAYER_DRAW_PHRASE_RE`'s ``[^.,;]*?`` can't cross, so the
# phrase gate previously always missed them regardless of wording.
# Phase v0.104.0 types "you and defending player each draw a card" (Cait, Cage
# Brawler; The River Warlock) as a ``Draw`` per player, the second recipient
# ``DefendingPlayer`` — a player other than you by definition, so unconditional.
# (The tap and reveal lanes keep their own recipient sets; they differ by verb.)
_TARGETED_DRAW_TAGS: frozenset[str] = TARGETED_PLAYER_TAGS | {
    "Any",
    "ParentTargetOwner",
    "DefendingPlayer",
}
# ADR-0038 W3 batch 6 — the THREE widened tags above (``Typed``,
# ``ParentTargetController``, ``TriggeringPlayer``) are NOT unconditional
# like the original ones: a phase templating quirk bleeds a PRECEDING
# clause's "target X. Its controller may Y." recipient onto a FOLLOWING,
# textually-unattributed "Draw a card." sentence that per CR 608.2h
# actually defaults to the caster (Price of Freedom, Cleansing Wildfire,
# Geomancer's Gambit all structurally tag their trailing "Draw a card."
# ``ParentTargetController`` even though the SENTENCE never says
# "controller"). These three need the draw's OWN clause to explicitly
# name a player reference, gated by :data:`_TARGET_PLAYER_DRAW_PHRASE_RE`
# below (Call to Heel's "Its controller draws a card." — SAME clause —
# still fires correctly; the bled cards' bare "Draw a card." clause has no
# such wording and correctly stays out).
# ADR-0038 W5 tails: one more widened tag, SAME phrase-gate treatment —
# ``TriggeringSourceController`` (the controller of the trigger's SOURCE
# permanent — Norn's Decree's "the attacking player draws a card", the
# object-chain analog of ``TriggeringPlayer``'s direct-player read).
_TARGETED_DRAW_WIDENED_TAGS: frozenset[str] = frozenset(
    {
        "Typed",
        "ParentTargetController",
        "TriggeringPlayer",
        "TriggeringSourceController",
    }
)
# ADR-0038 W5 tails: two more alternatives. A ``\w+'s (?:controller|owner)``
# alternative admits the OBJECT-possessive phrasing the original
# ``(?:its|their|that|the) controller`` word list missed — "That creature's
# controller draws X cards" (Nin, the Pain Artist; Nessian Boar's "that
# creature's controller draws a card"), "That spell's controller may draw a
# card" (Vex) — the SAME same-clause-attribution semantic (CR 121.1/608.2h),
# just with the possessed noun spelled out instead of elided to a bare
# pronoun. A bare ``(?:an|each) opponent`` alternative (no "target" prefix
# required) admits Baleful Mastery's "an opponent draws a card" (a
# ``ChosenPlayer``-controller ``Typed`` node — a genuine player filter, unlike
# Herigast, Erupting Nullkite's card-property ``Typed`` node reusing the same
# tag for an unrelated hand-size reference, which the phrase gate correctly
# keeps excluded since its clause names no opponent at all). A
# ``that (?:\w+ )?player``/``the (?:\w+ )?player`` alternative admits a
# PARTICIPLE-modified back-reference — Breena, the Demagogue's "that
# attacking player draws a card", Norn's Decree's "the attacking player
# draws a card" (``TriggeringSourceController``) — the bare "that
# player"/"the player" word list missed the adjective in between. A
# standalone ``choose ... player ... draws`` alternative admits a
# SEQUENTIAL-choice recipient (Gluntch, the Bestower's "Choose a second
# player to draw a card." — a ``ChosenPlayer``-controller ``Typed`` node,
# the SAME structural shape as Baleful Mastery's "an opponent draws" but
# phrased as an explicit choice instead of an opponent filter); corpus-
# verified as the ONLY ``Typed``-tag draw whose clause contains this
# "choose ... player ... draws" shape.
_TARGET_PLAYER_DRAW_PHRASE_RE = re.compile(
    r"\b(?:target (?:player|opponent)s?|(?:an|each) opponents?"
    r"|(?:its|their|that|the) (?:controller|owner)s?"
    r"|\w+'s (?:controller|owner)s?|(?:that|the) (?:\w+ )?player|they)\b"
    r"[^.,;]*?\bdraws?\b"
    r"|\bdraws?\b[^.,;]*?\b(?:target (?:player|opponent)s?|(?:an|each) opponents?"
    r"|(?:its|their|that|the) (?:controller|owner)s?|\w+'s (?:controller|owner)s?"
    r"|(?:that|the) (?:\w+ )?player|they)\b"
    r"|\bchoose\b[^.,;]*?\bplayer\b[^.,;]*?\bdraws?\b",
    re.IGNORECASE,
)
# Combat-frame trigger events (CR 508 / 509.3a) — the combat_trigger_boost
# anchor, phase's combined triggers among them: "attacks or blocks" (Freelance
# Muscle, Velukan Dragon), "blocks or becomes blocked" (Chub Toad, Brushwagg),
# "enters or attacks" (Deathgorge Scavenger's attack half), "attacks and isn't
# blocked" (Murk Dwellers), and exert ("You may exert this creature as it
# attacks", an optional cost to attack — CR 701.43d: Hooded Brawler).
# ``deals_damage`` is DELIBERATELY absent so Renown / the separate
# self_counter_grow shapes don't over-fire (mirrors the live exclusion); a crew
# trigger is no combat event (Veteran Motorist crews outside combat too).
_COMBAT_TRIGGER_BOOST_EVENTS: frozenset[str] = frozenset(
    {
        "attacks",
        "blocks",
        "attacksorblocks",
        "becomes_blocked",
        "blocksorbecomesblocked",
        "entersorattacks",
        "attackerunblocked",
        "exerted",
    }
)
# Land-to-graveyard payoff trigger events (CR 701.21a / 603.6c).
_LAND_SAC_EVENTS: frozenset[str] = frozenset({"dies", "leaves", "sacrificed"})


def _discard_matters(tree: ConceptTree) -> list[Signal]:
    """discard_matters — the SELF/any-scope discard PAYOFF (CR 702.29a:
    cycling IS "[Cost], Discard this card: Draw a card", so a cycle is a
    discard — phase's ``CycledOrDiscarded`` joins ``Discarded`` /
    ``DiscardedAll`` under the derived ``discarded`` event): "whenever you
    cycle or discard a card, …" (Archfiend of Ifnir). DISJOINT from the
    opponent-watching punisher (Megrim → the ``opponent_discard`` trigger
    arm) by the same watcher read. A loot OUTLET (Careful Study) has no
    discarded trigger — it stays discard_makers. Scope "you".

    A discard "a spell or ability an opponent controls causes" (Guerrilla
    Tactics, Psychic Purge, Quagnoth — :func:`crosswalk.event_source_side`) is
    a punisher for the opponent's discard effect, which no outlet of yours
    triggers (its ruling: discarding as a cost won't, only an opponent's
    effect).
    """
    for unit in tree.units:
        if unit.trigger_event != "discarded":
            continue
        if event_source_side(unit.node) == "opponents":
            continue
        if not _discard_watch_is_opponent(unit):
            return [Signal("discard_matters", "you", "", "", tree.name, "high")]
    return []


def _opponent_draw_matters(tree: ConceptTree) -> list[Signal]:
    """opponent_draw_matters — the wheel-punisher payoff (CR 121.1):
    "whenever an opponent draws a card, …" (Nekusar, Underworld Dreams). The
    complementary scope gate to the ported ``draw_matters`` (you/any-scope
    drawn watcher — Niv-Mizzet) — the two stay set-disjoint. Scope
    "opponents". A watcher of every player's draw whose effect hurts the
    drawer ("Whenever a player draws a card, that player loses 2 life unless
    they pay {2}" — Phyrexian Tyranny; Spiteful Visions' 1 damage:
    :func:`hurts_triggering_player`) is the same payoff: the card's controller
    builds to make the opponents draw, not to draw into it (the lane's
    reading — the controller pays too when they draw). So is an Aura's
    watch of the opponent it enchants (:func:`watches_enchanted_opponent` —
    Curse of Fool's Wisdom, Psychic Possession). So is a count of the cards
    an opponent drew this turn (:func:`~mtg_utils._card_ir.crosswalk.
    counts_opponents_draws` — Heliod, the Warped Eclipse's discount).
    """
    if counts_opponents_draws(tree):
        return [Signal("opponent_draw_matters", "opponents", "", "", tree.name, "high")]
    for unit in tree.units:
        if unit.trigger_event != "drawn":
            continue
        scope = trigger_scope(unit.node)
        if (
            scope == "opponents"
            or (
                scope != "you"
                and hurts_triggering_player(getattr(unit.node, "execute", None))
            )
            or watches_enchanted_opponent(tree.card_enchant_filter, unit.node)
        ):
            return [
                Signal("opponent_draw_matters", "opponents", "", "", tree.name, "high")
            ]
    return []


def _self_death_payoff(tree: ConceptTree) -> list[Signal]:
    """self_death_payoff — own-death VALUE (CR 700.4 dies / 603.6c): "when
    this creature dies, <payoff>" (Solemn Simulacrum's draw, Kokusho's
    drain). Four gates mirror the live split: the ``SelfRef`` watcher
    excludes the aristocrats lane (``death_matters`` — a subject-bearing
    watcher, Blood Artist); the recognized-effect gate drops unparsed
    bodies; the SELF-RETURN exclusion keeps the undying/persist return
    (Kitchen Finks — ``ChangeZone`` back to the battlefield) in
    ``dies_recursion``, not here; and the SHUFFLE-BACK exclusion drops the
    "shuffle … into its owner's library" protection rider (Kozilek — a
    dies-to-Library move is self-preservation, not value). Scope "you".

    Soulshift the card gives itself is one too (CR 702.46a: "When this
    permanent is put into a graveyard from the battlefield, you may return
    target Spirit card … to your hand"): phase expands a fixed soulshift into
    the trigger, but leaves Kodama of the Center Tree's "~ has soulshift X"
    only the keyword grant.
    """
    for unit in tree.units:
        if unit.origin == "static" and any(
            mod_keyword_name(mod) == "Soulshift" and _grants_itself(sdef, tree)
            for sdef, mod in iter_mod_sites(unit.node)
        ):
            return [Signal("self_death_payoff", "you", "", "", tree.name, "high")]
        if unit.origin != "trigger" or unit.trigger_event != "dies":
            continue
        if not watches_itself(unit.node):
            continue
        for c in unit.effects:
            if (
                c.concept == OTHER
                or _is_self_return_effect(c)
                or _recovered_returns_self(unit, c)  # dies_recursion's, below
                or _is_shuffle_back_effect(c)
            ):
                continue
            return [Signal("self_death_payoff", "you", "", c.raw, tree.name, "high")]
    return []


def _returns_on_death(unit: AbilityUnit) -> bool:
    """A dies trigger that returns the object that died to the battlefield (CR
    702.93a undying, 702.79a persist — phase expands both into this trigger), read
    by :func:`~mtg_utils._card_ir.crosswalk.core.is_dies_return_trigger`: the card's
    own (Young Wolf) or an Aura's enchanted creature (Fungal Fortitude)."""
    return unit.origin == "trigger" and is_dies_return_trigger(unit.node)


_DIES_RECURSION_GRANT_KEYWORDS: frozenset[str] = frozenset({"Persist", "Undying"})


# Retired 2026-10-25: ``DIES_RECURSION_REGEX``, the mined sweep pattern ("when ~ dies,
# return it to the battlefield", the would-die exile-with-counters return, and undying /
# persist) this lane's Card IR read replaced (ADR-0027).
def _dies_recursion(tree: ConceptTree) -> list[Signal]:
    """dies_recursion — SELF-recursion on death (CR 702.93a undying /
    702.79a persist: "when this permanent is put into a graveyard from the
    battlefield, … return it to the battlefield"). Fully structural, three
    arms sharing :func:`iter_mod_sites`' tree-preserving mod-site walk:

    * the card's OWN dies-return trigger — phase expands undying (Young
      Wolf) and persist (Kitchen Finks) to exactly this shape, so the
      keyword bearers read structurally (memory: mirror=backup — prefer the
      structural shape over a keyword field-lookup);
    * the GRANT form — a ``GrantTrigger`` modification whose granted trigger
      is that same dies-return shape (Feign Death);
    * (ADR-0038 W3 batch 2 unit 3) an ``AddKeyword`` modification granting
      ``Persist``/``Undying`` to ANY target, at ANY nesting depth
      (:func:`iter_typed_nodes`'s generic deep walk — not
      :func:`iter_mod_sites`'s curated one-hop walk, since a doubly-nested
      grant needs to reach INSIDE a granted trigger's own execute chain:
      Haunted One's "Commander creatures … have '… gain undying …'" nests
      the ``AddKeyword`` inside a ``GrantStaticAbility``'s granted
      ``GrantTrigger``'s pump sub-ability): self (Rattleblaze Scarecrow's
      conditional static, Endling's activated self-grant), another
      creature (Cauldron Haze, Antler Skulkin, Rhys the Evermore's ETB
      grant), or a typed filter (Mikaeus the Unhallowed's "other
      creatures … have undying", Haunted One) — the keyword ITSELF is CR
      702.93a/702.79a's dies-return ability, so granting it (to anyone) is
      dies-recursion tech regardless of the grant's own trigger/static/
      activated-ability shape. Mirrors the sibling ``has_undying_persist``
      membership lane's ``_B13_MOD_GRANT_LANES`` walk — proven safe over
      the corpus for these two keyword names.

    The destination gate (Battlefield) keeps a dies→hand return out; a
    GY→battlefield reanimate of OTHERS (Reanimate) has no SelfRef dies
    watcher and stays creature_recursion/reanimator. Scope "you".
    """
    for unit in tree.units:
        if _returns_on_death(unit):
            return [Signal("dies_recursion", "you", "", "", tree.name, "high")]
        # Phase v0.104.0 fails closed on an intervening-if dies-return ("if they
        # were a creature, return them to the battlefield" — Tom, Bert, and
        # William) and parks it as a residue the ``reanimate`` token recovers.
        if (
            unit.trigger_event == "dies"
            and watches_itself(unit.node)
            and any(
                c.recovered_by == "reanimate" and _recovered_returns_self(unit, c)
                for c in unit.effects
            )
        ):
            return [Signal("dies_recursion", "you", "", "", tree.name, "high")]
        for _sdef, mod in iter_mod_sites(unit.node):
            if tag_of(mod) == "GrantTrigger" and is_dies_return_trigger(
                getattr(mod, "trigger", None)
            ):
                return [Signal("dies_recursion", "you", "", "", tree.name, "high")]
        for n in iter_typed_nodes(unit.node):
            if (
                tag_of(n) == "AddKeyword"
                and mod_keyword_name(n) in _DIES_RECURSION_GRANT_KEYWORDS
            ):
                return [Signal("dies_recursion", "you", "", "", tree.name, "high")]
        if _sets_up_dies_return(unit):
            return [Signal("dies_recursion", "you", "", "", tree.name, "high")]
    if _has_exile_then_return_replacement(tree):
        return [Signal("dies_recursion", "you", "", "", tree.name, "high")]
    return []


#: Who "return it" names in an earthbend's delayed return (CR 701.66a: "When
#: that land dies or is put into exile, return it"): the watched land, as phase
#: binds it (``TriggeringSource`` — Earth Village Ruffians; ``ParentTarget`` —
#: Fatal Fissure).
_DELAYED_RETURN_TARGETS: frozenset[str] = frozenset(
    {"TriggeringSource", "ParentTarget"}
)
#: Phase v0.94.0 binds the return in an earthbend that follows a token maker to the
#: token (``LastCreated`` — Bumi's Feast Lecture's Food), not the land. Counted
#: while phase does; ``test_earthbend_last_created_binding_canary`` retires it.
EARTHBEND_LAST_CREATED_MISBIND = "LastCreated"


def _sets_up_dies_return(unit: AbilityUnit) -> bool:
    """The grant arm's delayed form: a "when it dies or is exiled, return it to the
    battlefield" the card sets up on another permanent — earthbend's land (CR
    701.66a: Earth Village Ruffians, Fatal Fissure, Bumi's Feast Lecture), the same
    dies-recursion tech a granted undying is. ``is_dies_return_trigger`` (the
    object that died) rightly leaves it out."""
    earthbends = any(
        tag_of(n) == "RegisterBending" and getattr(n, "kind", None) == "Earth"
        for n in unit.iter_typed()
    )
    targets = _DELAYED_RETURN_TARGETS | (
        {EARTHBEND_LAST_CREATED_MISBIND} if earthbends else set()
    )
    for n in unit.iter_typed():
        if tag_of(n) != "CreateDelayedTrigger":
            continue
        if tag_of(getattr(n, "condition", None)) != "WhenDiesOrExiled":
            continue
        if any(
            tag_of(x) == "ChangeZone"
            and getattr(x, "destination", None) == "Battlefield"
            and tag_of(getattr(x, "target", None)) in targets
            for x in iter_typed_nodes(getattr(n, "effect", None))
        ):
            return True
    return False


# ── self_recurring: the card brings ITSELF back for another use ────────────────

#: How the card comes back — where it is when it returns and where it goes next:
#: to the battlefield, to your hand, onto the stack (cast), or a token copy of it
#: onto the battlefield (embalm, eternalize, encore). A return from the graveyard
#: as another object is its own route: transformed (the Ojer gods' "return it to
#: the battlefield tapped and transformed"; disturb casts it transformed, CR
#: 702.146a), whose back face decides what it is, or as an Aura (Harold and Bob's
#: "It's an Aura enchantment"), never a creature. Read by
#: :func:`self_return_routes`; the serves ask :func:`comes_back_from_graveyard`.
SelfReturnRoute = Literal[
    "graveyard_to_battlefield",
    "graveyard_to_battlefield_transformed",
    "graveyard_to_battlefield_as_aura",
    "graveyard_to_hand",
    "graveyard_to_stack",
    "graveyard_to_stack_transformed",
    "graveyard_to_token",
    "exile_to_battlefield",
    "exile_to_hand",
    "exile_to_stack",
    "battlefield_to_hand",
    "stack_to_hand",
]
SELF_RETURN_ROUTES: tuple[SelfReturnRoute, ...] = get_args(SelfReturnRoute)
#: The "Self-recurring fodder" routes: every way a creature comes back out of the
#: graveyard as a body to sacrifice again — onto the battlefield, to hand, cast, or
#: as a token copy (Bloodghast, Pyre Zombie, Gravecrawler, Sacred Cat).
FODDER_SELF_RETURNS: frozenset[SelfReturnRoute] = frozenset(
    {
        "graveyard_to_battlefield",
        "graveyard_to_hand",
        "graveyard_to_stack",
        "graveyard_to_token",
    }
)
#: The reanimator routes: the card itself onto the battlefield from the graveyard,
#: or cast from it — never a token copy or a return to hand.
REANIMATED_SELF_RETURNS: frozenset[SelfReturnRoute] = frozenset(
    {"graveyard_to_battlefield", "graveyard_to_stack"}
)
#: A transformed return, by the route it is when the face it returns as is a
#: creature.
TRANSFORMED_SELF_RETURNS: dict[SelfReturnRoute, SelfReturnRoute] = {
    "graveyard_to_battlefield_transformed": "graveyard_to_battlefield",
    "graveyard_to_stack_transformed": "graveyard_to_stack",
}

#: The zones an ability can bring its card back from for another use.
_RECURSION_ORIGINS: frozenset[str] = frozenset({"Graveyard", "Exile"})
#: Back-references that name the card itself while its own ability names nothing
#: else first ("When ~ dies, return it to its owner's hand").
_SELF_REFERENCES: frozenset[str] = SELF_REFERENCE_TARGETS
_SELF_REF: frozenset[str] = frozenset({"SelfRef"})

#: Every recursion keyword's route: cast from the graveyard — flashback 702.34a,
#: retrace 702.81a, jump-start 702.133a, escape 702.138a, harmonize 702.180a,
#: mayhem 702.187a, aftermath 702.127a, disturb 702.146a (transformed); cast again
#: from exile — rebound 702.88a; back to hand — buyback 702.27a (from the stack),
#: dash 702.109a ("return the permanent this spell becomes to its owner's hand at
#: the beginning of the next end step", the lane's self-bounce), recover 702.59a
#: (from the graveyard); onto the battlefield — unearth 702.84a; a token copy from
#: the graveyard — embalm 702.128a, eternalize 702.129a, encore 702.141a. Phase's
#: spellings, folded by ``normalised_keyword_name``.
KEYWORD_SELF_RETURNS: dict[str, SelfReturnRoute] = {
    "aftermath": "graveyard_to_stack",
    "buyback": "stack_to_hand",
    "dash": "battlefield_to_hand",
    "disturb": "graveyard_to_stack_transformed",
    "embalm": "graveyard_to_token",
    "encore": "graveyard_to_token",
    "escape": "graveyard_to_stack",
    "eternalize": "graveyard_to_token",
    "flashback": "graveyard_to_stack",
    "harmonize": "graveyard_to_stack",
    "jumpstart": "graveyard_to_stack",
    "mayhem": "graveyard_to_stack",
    "rebound": "exile_to_stack",
    "recover": "graveyard_to_hand",
    "retrace": "graveyard_to_stack",
    "unearth": "graveyard_to_battlefield",
}
#: The keywords phase leaves to its rules engine, so no ability unit shows the
#: return and the lane reads the keyword. Phase expands persist, undying, dredge,
#: recover and unearth into units the walk reads (when it parses them — see
#: ``theme_presets.SELF_RECURRING_KEYWORD_GAPS``), and drops aftermath's graveyard
#: half. Suspend alone is one delayed cast (702.62a).
RECURSION_KEYWORDS: frozenset[str] = frozenset(KEYWORD_SELF_RETURNS) - {
    "aftermath",
    "recover",
    "unearth",
}


def _own_nodes(unit: AbilityUnit) -> list[TypedMirrorNode]:
    """The unit's typed nodes, costs and every branch included (a coin flip's
    losing branch, an "otherwise" clause), minus the bodies it grants to other
    objects — a granted "return this creature to its owner's hand" (Aethermage's
    Touch) is about the grantee, not this card."""
    granted = {
        id(n)
        for _kind, body in iter_nested_granted_bodies(unit.node)
        for n in iter_typed_nodes(body)
    }
    return [n for n in unit.iter_typed() if id(n) not in granted]


def _has_time_counters(node: TypedMirrorNode) -> bool:
    counters = getattr(node, "enter_with_counters", None)
    return isinstance(counters, list) and any(
        isinstance(c, list) and c and c[0] == "time" for c in counters
    )


def _exiles_self(node: TypedMirrorNode) -> bool:
    """The first half of a blink: the card exiling itself, as an effect (Aetherling)
    or a cost (craft, CR 702.167a), to return at once — protection, not another
    use. Exiling itself with time counters is suspend's recursion instead."""
    tag = tag_of(node)
    if tag == "Exile":  # a cost leaf
        return tag_of(getattr(node, "filter", None)) == "SelfRef"
    return (
        tag == "ChangeZone"
        and getattr(node, "destination", None) == "Exile"
        and tag_of(getattr(node, "target", None)) == "SelfRef"
        and not _has_time_counters(node)
    )


def _names_card(
    target: object, self_targets: frozenset[str], *, conjunctions: bool = True
) -> bool:
    """Whether a return's ``target`` names the card: one of ``self_targets``, or —
    with ``conjunctions`` — a conjunction holding one ("return it from your
    graveyard" — Tomakul Phoenix's ``And(ParentTarget, a card in your
    graveyard)``)."""
    if conjunctions and tag_of(target) == "And":
        return any(
            tag_of(f) in self_targets for f in getattr(target, "filters", None) or ()
        )
    return tag_of(target) in self_targets


#: A return to hand, by where the card was (:func:`_bounce_origin`).
_TO_HAND: dict[str, SelfReturnRoute] = {
    "Graveyard": "graveyard_to_hand",
    "Exile": "exile_to_hand",
    "Battlefield": "battlefield_to_hand",
    "Stack": "stack_to_hand",
}
#: A return to the battlefield, by where the card was.
_TO_BATTLEFIELD: dict[str, SelfReturnRoute] = {
    "Graveyard": "graveyard_to_battlefield",
    "Exile": "exile_to_battlefield",
}


def _bounce_origin(unit: AbilityUnit, zones: frozenset[str], *, spell: bool) -> str:
    """Where the card is when a return to hand with no origin of its own takes it:
    the zone the ability works from (Pyre Zombie's graveyard trigger), the
    graveyard for a dies trigger (Endless Cockroaches), the stack for an instant's
    or sorcery's own effect (``spell`` — Pulse of the Fields returns itself while
    it resolves, so from the stack), else the battlefield (Arcanis's ability;
    Firestorm Phoenix's "would die" replacement)."""
    if "Graveyard" in zones or unit.trigger_event == "dies":
        return "Graveyard"
    if "Exile" in zones:
        return "Exile"
    if spell and unit.origin == "ability" and unit.kind == "Spell":
        return "Stack"
    return "Battlefield"


def _self_return_route(
    unit: AbilityUnit,
    node: TypedMirrorNode,
    *,
    self_targets: frozenset[str],
    blinks: bool,
    zones: frozenset[str] | None = None,
    conjunctions: bool = True,
    spell: bool = False,
) -> SelfReturnRoute | None:
    """The route by which one node of ``unit`` puts the card itself where it can be
    used again (see :func:`recurs_itself`), or ``None``; ``self_targets`` are the
    target tags that name the card here, ``conjunctions`` whether a conjunction
    holding one does (:func:`_names_card`), ``spell`` whether the card is an
    instant or sorcery (:func:`_bounce_origin`). ``zones`` are the zones the
    ability holding ``node`` works from — the unit's own (:func:`unit_zones`)
    unless the node sits in a granted body (:func:`ability_zones` of that body)."""
    tag = tag_of(node)
    if tag == "ReturnToHand":  # a cost: "Return ~ to its owner's hand: …"
        if tag_of(getattr(node, "filter", None)) in self_targets:
            return "battlefield_to_hand"
        return None
    if tag not in ("Bounce", "ChangeZone"):
        return None
    if not _names_card(
        getattr(node, "target", None), self_targets, conjunctions=conjunctions
    ):
        return None
    if zones is None:
        zones = unit_zones(unit)
    origin, dest = change_zone_dirs(node)
    if tag == "Bounce" or dest == "Hand":  # to its owner's hand
        if origin == "Library":
            return None
        if origin not in _TO_HAND:
            origin = _bounce_origin(unit, zones, spell=spell)
        return _TO_HAND[origin]
    if dest == "Battlefield":
        if origin == "Exile" and blinks:
            return None
        if origin not in _TO_BATTLEFIELD:
            origin = next((z for z in ("Graveyard", "Exile") if z in zones), None)
        return None if origin is None else _TO_BATTLEFIELD[origin]
    if dest == "Exile" and (_has_time_counters(node) or _times_itself(unit)):
        # "Exile ~ with three time counters on it" (Arc Blade, Epochrasite): with
        # suspend and a time counter in exile it is suspended (CR 702.62b), and it
        # is cast again when the last counter comes off (CR 702.62a) — Arc Blade's
        # ruling: "it will suspend itself again when it resolves". Sinister
        # Concierge puts the counters on as a separate step.
        return "exile_to_stack"
    return None


def _times_itself(unit: AbilityUnit) -> bool:
    """Whether the unit puts time counters on the card itself as an effect (the
    synthesized suspend action's are its cost's companion, never beside a
    ``ChangeZone`` to exile)."""
    return any(
        tag_of(c.node) == "PutCounter"
        and getattr(c.node, "counter_type", None) == "time"
        and tag_of(getattr(c.node, "target", None)) == "SelfRef"
        for c in unit.effects
    )


def _holder_return_route(
    unit: AbilityUnit, body: TypedMirrorNode, holder: frozenset[str]
) -> SelfReturnRoute | None:
    """The route by which a granted ability or trigger ``body`` returns the card
    for another use (:func:`_self_return_route`), the card named by one of the
    target tags in ``holder``; it works from the zones the body names."""
    zones = ability_zones(body)
    return next(
        (
            route
            for n in iter_typed_nodes(body)
            if (
                route := _self_return_route(
                    unit, n, self_targets=holder, blinks=False, zones=zones
                )
            )
        ),
        None,
    )


def _grants_itself(sdef: object, tree: ConceptTree) -> bool:
    """Whether a static's ``affected`` group takes in the card itself
    (:func:`filter_takes_in_card`)."""
    return filter_takes_in_card(getattr(sdef, "affected", None), tree)


_GRANTING_OBJECT: frozenset[str] = frozenset({"GrantingObject"})


def _granted_self_return(
    unit: AbilityUnit, tree: ConceptTree, nodes: list[TypedMirrorNode]
) -> SelfReturnRoute | None:
    """The route of a granted ability that returns the card itself, or ``None``:

    * one it grants another object, naming itself — Trusty Boomerang's equipped
      creature "{1}, {T}: Tap target creature. Return Trusty Boomerang to its
      owner's hand" (phase's ``GrantingObject``);
    * one it grants itself, where "this" is the card: a static whose group takes
      it in (:func:`_grants_itself` — Hibernation Sliver's "All Slivers have 'Pay
      2 life: Return this permanent to its owner's hand'"), or the exception of a
      copy effect it becomes (Mercurial Pretender's "except it has '{2}{U}{U}:
      Return this creature to its owner's hand'" — its ruling: the ability
      "Mercurial Pretender gives itself", CR 707.9a). A ``BecomeCopy`` with a
      ``recipient`` turns another object into the copy."""
    for _kind, body in iter_nested_granted_bodies(unit.node):
        if route := _holder_return_route(unit, body, _GRANTING_OBJECT):
            return route
    if unit.origin == "static":
        for sdef, mod in iter_mod_sites(unit.node):
            if sdef is not unit.node:
                continue
            route = next(
                (
                    r
                    for _kind, body in iter_nested_granted_bodies(mod)
                    if (r := _holder_return_route(unit, body, _SELF_REF))
                ),
                None,
            )
            if route and _grants_itself(sdef, tree):
                return route
    for node in nodes:
        if tag_of(node) != "BecomeCopy" or tag_of(
            getattr(node, "recipient", None)
        ) not in (None, "SelfRef"):
            continue
        mods = getattr(node, "additional_modifications", None)
        if not isinstance(mods, list):
            continue
        for mod in mods:
            for _kind, body in iter_nested_granted_bodies(mod):
                if route := _holder_return_route(unit, body, _SELF_REF):
                    return route
    return None


def _perpetual_graveyard_return(
    unit: AbilityUnit, tree: ConceptTree, nodes: list[TypedMirrorNode]
) -> SelfReturnRoute | None:
    """A perpetual grant to the card itself of a trigger that works from its
    graveyard and returns it — Forgeborn Phoenix: "Whenever ~ or equipped creature
    dies, it perpetually gains 'Whenever an equipped creature you control deals
    combat damage to a player or planeswalker, return this card from your
    graveyard to battlefield tapped.'" The grant goes to the dying card
    (``TriggeringSource``), the card itself when it is what died — or to a target
    the card can be (:func:`filter_takes_in_card`): Kami of Mourning's enters
    trigger gives "target creature you control" the return, and it can target itself."""
    for node in nodes:
        if tag_of(node) not in ("ApplyPerpetual", "GenericEffect"):
            continue
        target = getattr(node, "target", None)
        if not (
            tag_of(target) == "SelfRef"
            or (
                tag_of(target) == "TriggeringSource"
                and watches_itself(unit.node, among_others=True)
            )
            or (tag_of(target) == "Typed" and filter_takes_in_card(target, tree))
        ):
            continue
        for kind, body in iter_nested_granted_bodies(node):
            if kind == "trigger" and "Graveyard" in ability_zones(body):
                route = _holder_return_route(unit, body, _SELF_REF)
                if route == "graveyard_to_hand" and _perpetual_bounce_misparse(body):
                    return "graveyard_to_battlefield"
                if route:
                    return route
    return None


def _perpetual_bounce_misparse(body: TypedMirrorNode) -> bool:
    """Phase v0.104.0 reads Forgeborn Phoenix's perpetually granted "return this
    card from your graveyard to battlefield tapped" (no "the") as a ``Bounce`` —
    a return to hand. A perpetual graveyard grant whose return is a ``Bounce`` of
    the card is that misparse; ``test_perpetual_bounce_misparse_canary`` retires
    it once phase reads the battlefield."""
    return any(
        tag_of(n) == "Bounce" and tag_of(getattr(n, "target", None)) == "SelfRef"
        for n in iter_typed_nodes(body)
    )


def _back_ref_names_self(unit: AbilityUnit) -> bool:
    """Whether "it" in this unit starts out as the card: its own activated
    ability, a trigger or replacement watching the card itself, or a step trigger
    of the card (Pyre Zombie's "return it to your hand")."""
    if unit.origin == "ability":
        return unit.kind == "Activated"
    if unit.origin not in ("trigger", "replacement"):
        return False
    if tag_of(getattr(unit.node, "valid_card", None)) is not None:
        return watches_itself(unit.node)
    watched = tag_of(getattr(unit.node, "valid_source", None))
    return watched == "SelfRef" or (watched is None and unit.trigger_event == "phase")


def _keeps_back_ref(node: TypedMirrorNode) -> bool:
    """Whether "it" still names the card after this effect: a payment, or an
    effect on the card itself."""
    return (
        tag_of(node) == "PayCost" or tag_of(getattr(node, "target", None)) == "SelfRef"
    )


#: Phase v0.104.0 fails closed on a self-return it can't fully parse (an
#: intervening "if this card is in your graveyard", a perpetual rider, a "you may
#: cast this card from your graveyard" static) and parks the clause as an
#: ``Unimplemented`` residue; the recovery stage names its verb with these tokens
#: and marks the card itself as the clause's object (``SELF``).
_RECOVERED_SELF_MOVE_TOKENS: frozenset[str] = frozenset(
    {"reanimate", "graveyard_return", "bounce", "cast_from_zone"}
)


def _recovered_returns_self(unit: AbilityUnit, c: ConceptNode) -> bool:
    """A recovered residue (phase v0.104.0 fail-closed; tokens
    :data:`_RECOVERED_SELF_MOVE_TOKENS`) that brings the card itself back:
    "return this card from your graveyard to your hand" (Command the Stage),
    "put this card onto the battlefield" (Nether Shadow), "return ~ to its owner's
    hand" (Imaginary Pet), "you may cast this card from your graveyard" (Squee,
    the Immortal), "return them to the battlefield" off its own dies trigger (Tom,
    Bert, and William). A cast or a return to the battlefield also needs the card
    to come from its graveyard (the clause or the unit says so), never a blink."""
    if c.recovered_by not in _RECOVERED_SELF_MOVE_TOKENS or SELF not in c.subject:
        return False
    from_graveyard = "Graveyard" in c.zones
    if c.recovered_by == "cast_from_zone":
        return from_graveyard
    if c.recovered_by == "reanimate":
        return (
            from_graveyard
            or bool(unit_zones(unit) & _RECURSION_ORIGINS)
            or unit.trigger_event == "dies"
        )
    return True


def _recovered_route(unit: AbilityUnit, c: ConceptNode) -> SelfReturnRoute | None:
    """The route of a recovered self-return residue (:func:`_recovered_returns_self`):
    a cast from the graveyard, a return to the battlefield (from exile only when
    the clause names exile and not the graveyard), a graveyard return to your
    hand or the battlefield as the clause says, or a return to hand — from the
    graveyard when the clause names it."""
    if not _recovered_returns_self(unit, c):
        return None
    if c.recovered_by == "cast_from_zone":
        return "graveyard_to_stack"
    if c.recovered_by == "reanimate":
        if "Graveyard" not in c.zones and "Exile" in (set(c.zones) | unit_zones(unit)):
            return "exile_to_battlefield"
        return "graveyard_to_battlefield"
    if c.recovered_by == "graveyard_return":
        if "Battlefield" in c.zones and "Hand" not in c.zones:
            return "graveyard_to_battlefield"
        return "graveyard_to_hand"
    if "Graveyard" in c.zones:  # Krovikan Horror: "if ~ is in your graveyard"
        return "graveyard_to_hand"
    return "battlefield_to_hand"


#: Effects that find or move cards — after one, "it" (a ``TrackedSet``) can name
#: the card they found (Clockwork Percussionist's "exile the top card of your
#: library. You may play it"), not the card whose ability it is.
_CARD_FINDERS: frozenset[str] = frozenset(
    {
        "ChangeZone",
        "ChangeZoneAll",
        "Dig",
        "ExileTop",
        "Mill",
        "RevealUntil",
        "SearchLibrary",
        "Seek",
    }
)
#: Phase v0.104.0 binds "you may cast it from your graveyard" in an ability that
#: works from the graveyard to an empty ``TrackedSet`` with a ``PlayFromExile``
#: permission (Skyclave Shade, Hildibrand Manderville, Mosswood Dreadknight,
#: Ichor Aberration). ``test_unbound_graveyard_cast_misparse_canary`` retires it.
UNBOUND_CAST_TARGET = "TrackedSet"


def _unbound_graveyard_cast(unit: AbilityUnit) -> bool:
    """A cast permission an ability working from your graveyard gives "it" before
    any effect could find another card (:data:`_CARD_FINDERS`), so "it" is the card
    in the graveyard: Skyclave Shade's landfall, Hildibrand Manderville's and
    Mosswood Dreadknight's dies triggers ("you may cast it from your graveyard as
    an Adventure"). The ability works from the graveyard (CR 113.6b) — it says so,
    or it is a dies trigger watching the card itself."""
    if not (
        "Graveyard" in unit_zones(unit)
        or (unit.trigger_event == "dies" and watches_itself(unit.node))
    ):
        return False
    for c in walk_effect_chain(unit.node):
        tag = tag_of(c.node)
        if tag == "GrantCastingPermission":
            return tag_of(getattr(c.node, "target", None)) in (
                "SelfRef",
                UNBOUND_CAST_TARGET,
            )
        if tag in _CARD_FINDERS:
            return False
    return False


def _changed_return(nodes: list[TypedMirrorNode]) -> SelfReturnRoute | None:
    """The route a unit's return from the graveyard to the battlefield takes when
    it changes what the card is: transformed (a ``ChangeZone`` that enters
    transformed — Ojer Axonil, Loyal Cathar) or as an Aura (phase's
    ``ReturnAsAura`` — Harold and Bob); ``None`` when it doesn't."""
    for n in nodes:
        tag = tag_of(n)
        if tag == "ReturnAsAura":
            return "graveyard_to_battlefield_as_aura"
        if (
            tag == "ChangeZone"
            and getattr(n, "destination", None) == "Battlefield"
            and getattr(n, "enter_transformed", None) is True
        ):
            return "graveyard_to_battlefield_transformed"
    return None


def self_return_routes(tree: ConceptTree) -> frozenset[SelfReturnRoute]:
    """Every route by which the card brings itself back (:func:`recurs_itself`)."""
    routes: set[SelfReturnRoute] = {
        KEYWORD_SELF_RETURNS[name]
        for k in tree.card_keywords
        if (name := normalised_keyword_name(k)) in RECURSION_KEYWORDS
    }
    spell = tree.is_type("Instant") or tree.is_type("Sorcery")
    for unit in tree.units:
        nodes = _own_nodes(unit)
        unit_routes = _unit_return_routes(unit, tree, nodes, spell=spell)
        changed = _changed_return(nodes)
        if changed and "graveyard_to_battlefield" in unit_routes:
            unit_routes.discard("graveyard_to_battlefield")
            unit_routes.add(changed)
        routes |= unit_routes
    return frozenset(routes)


def _unit_return_routes(
    unit: AbilityUnit,
    tree: ConceptTree,
    nodes: list[TypedMirrorNode],
    *,
    spell: bool,
) -> set[SelfReturnRoute]:
    """The routes one unit (its own ``nodes``) brings the card back by
    (:func:`self_return_routes`)."""
    routes: set[SelfReturnRoute] = set()
    blinks = any(_exiles_self(n) for n in nodes)
    for n in nodes:
        if route := _self_return_route(
            unit, n, self_targets=_SELF_REF, blinks=blinks, spell=spell
        ):
            routes.add(route)
    # Phase v0.104.0's fail-closed self-return residue, recovered by verb.
    for c in unit.effects:
        if route := _recovered_route(unit, c):
            routes.add(route)
    if _back_ref_names_self(unit):
        # In effect order, "it" names the card only until an effect could
        # name or find something else: past a payment or an effect on the
        # card itself, never past a reveal, a search or a seek (Sphinx of
        # Uthuun's "put one pile into your hand"). After the card's own
        # enters trigger the card is on the battlefield, so "the creature card
        # in your graveyard" there is another card (Desecrator Hag).
        entering = unit.trigger_event == "enters" and watches_itself(unit.node)
        for c in walk_effect_chain(unit.node):
            if route := _self_return_route(
                unit,
                c.node,
                self_targets=_SELF_REFERENCES,
                blinks=blinks,
                conjunctions=not entering,
                spell=spell,
            ):
                routes.add(route)
            if not _keeps_back_ref(c.node):
                break
    for route in (
        _granted_self_return(unit, tree, nodes),
        _perpetual_graveyard_return(unit, tree, nodes),
    ):
        if route:
            routes.add(route)
    if _returns_on_death(unit) and watches_itself(unit.node):
        routes.add("graveyard_to_battlefield")
    if _unbound_graveyard_cast(unit):
        routes.add("graveyard_to_stack")
    for sdef in unit.static_defs():
        if (
            static_mode_tag(sdef) == "GraveyardCastPermission"
            and tag_of(getattr(sdef, "affected", None)) == "SelfRef"
        ):
            routes.add("graveyard_to_stack")
    return routes


def recurs_itself(tree: ConceptTree) -> bool:
    """Whether the card brings ITSELF back for another use — the per-game value a
    cut weighs:

    * a return of the card from its graveyard or exile to the battlefield or your
      hand, by an ability that works there (Bloodghast, Vengevine, Prized
      Amalgam, Squee, Reassembling Skeleton, Ichorid, Pyre Zombie; dredge,
      recover and unearth, which phase expands into such abilities);
    * a dies trigger or replacement that returns it (undying and persist —
      :func:`_returns_on_death`, watching the card itself; Endless Cockroaches;
      Firestorm Phoenix);
    * a static letting you cast it from your graveyard (Gravecrawler), or a
      cast permission an ability that works from your graveyard gives it
      (Skyclave Shade — :func:`_unbound_graveyard_cast`);
    * a trigger it perpetually gains that returns it from your graveyard
      (Forgeborn Phoenix — :func:`_perpetual_graveyard_return`);
    * re-exiling itself with time counters (Arc Blade, Epochrasite);
    * returning itself from the battlefield to your hand, as an effect or a cost
      (Arcanis the Omnipotent, Batterskull, Greenbelt Rampager, Grinning Ignus,
      Recurring Nightmare; Trusty Boomerang, Hibernation Sliver and Mercurial
      Pretender through an ability granted — :func:`_granted_self_return`):
      re-buying it to cast again is per-game value. The
      lane's decision, not a rule; bouncing something else (Man-o'-War),
      returning another card (Eternal Witness) or blinking itself (Aetherling)
      is not;
    * a :data:`RECURSION_KEYWORDS` keyword.

    :func:`self_return_routes` names the route of each."""
    return bool(self_return_routes(tree))


def _self_recurring(tree: ConceptTree) -> list[Signal]:
    """self_recurring — the card brings itself back for another use
    (:func:`recurs_itself`); the ``self-recurring`` preset and cut-check's
    self-recurring flag read it. One signal per card, so a deck's support counts
    cards, not routes; the serves read the routes themselves
    (:func:`comes_back_from_graveyard`). Scope "you"."""
    if recurs_itself(tree):
        return [Signal("self_recurring", "you", "", "", tree.name, "high")]
    return []


@card_read("self_return_routes")
def card_self_return_routes(card: dict) -> frozenset[SelfReturnRoute]:
    """CARD's :func:`self_return_routes` across every face."""
    from mtg_utils._card_ir.trees import trees_for

    return frozenset().union(
        *(self_return_routes(t) for t in trees_for(card, bulk=card))
    )


def comes_back_from_graveyard(card: dict, routes: frozenset[str]) -> bool:
    """Whether CARD is a creature that brings itself back out of the graveyard by
    one of ``routes`` — :data:`FODDER_SELF_RETURNS` (the "Self-recurring fodder"
    serve and the ``self-recurring-fodder`` preset its Find search reads) or
    :data:`REANIMATED_SELF_RETURNS` (the reanimator serve).

    A transformed return counts as its plain route only when the face it returns
    as is a creature (Loyal Cathar; never an Ojer god's land, Accursed Witch's
    Curse or a disturb Aura); a return as an Aura never does. A recursion keyword
    phase drops on the card (``theme_presets.SELF_RECURRING_KEYWORD_GAPS`` —
    Garza's Assassin's recover, Salvation Colossus's unearth) counts by its
    :data:`KEYWORD_SELF_RETURNS` route, as it does for the ``self-recurring``
    preset."""
    if "creature" not in (card.get("type_line") or "").lower():
        return False
    from mtg_utils.theme_presets import SELF_RECURRING_KEYWORD_GAPS

    if any(
        KEYWORD_SELF_RETURNS[normalised_keyword_name(k)] in routes
        for k in classifying_keywords(card)
        if k in SELF_RECURRING_KEYWORD_GAPS
    ):
        return True
    have = card_self_return_routes(card)
    if have & routes:
        return True
    return any(
        TRANSFORMED_SELF_RETURNS[r] in routes
        for r in have
        if r in TRANSFORMED_SELF_RETURNS
    ) and _returns_as_creature_face(card)


def _returns_as_creature_face(card: dict) -> bool:
    """Whether a face other than the front — the face a transformed return brings
    the card back as — is a creature (phase's typed card type per face)."""
    from mtg_utils._card_ir.trees import trees_for

    faces = card.get("card_faces") or ()
    if not faces:
        return False
    front = faces[0].get("name")
    return any(
        t.name != front and t.is_type("Creature") for t in trees_for(card, bulk=card)
    )


def _has_exile_then_return_replacement(tree: ConceptTree) -> bool:
    """Darigaaz Reincarnated's phoenix-analog (CR 614.1/700.4): "If ~ would
    die, instead exile it with three egg counters on it" (a REPLACEMENT
    redirect, not a dies TRIGGER — so :func:`is_dies_return_trigger` never
    reaches it) + a SEPARATE later counter-driven upkeep trigger that
    eventually returns it to the battlefield once the counters are gone.
    Corpus-narrow (grepped 2026-07: exactly 2 commander-legal cards carry
    "egg counter" — Xira, the Golden Sting does not pair a self-exile
    replacement with a self-return, so this predicate is a clean singleton
    match, not a broad idiom)."""
    has_exile_redirect = False
    has_delayed_return = False
    for unit in tree.units:
        if unit.origin == "replacement" and watches_itself(unit.node):
            for c in unit.effects:
                if tag_of(c.node) == "ChangeZone" and (
                    getattr(c.node, "destination", None) == "Exile"
                    and getattr(c.node, "enter_with_counters", None)
                ):
                    has_exile_redirect = True
        for c in unit.effects:
            # ParentTarget accepted HERE (unlike the dies-trigger predicate's
            # producer-tracked read): Darigaaz's counter-driven upkeep return
            # ("return it to the battlefield") binds ParentTarget to its own
            # trigger's source, and this arm is already gated on the
            # co-occurring self-exile replacement — corpus-singleton, so the
            # wider target set cannot over-fire.
            if tag_of(c.node) == "ChangeZone" and (
                getattr(c.node, "destination", None) == "Battlefield"
                and tag_of(getattr(c.node, "target", None))
                in ("SelfRef", "TriggeringSource", "ParentTarget")
            ):
                has_delayed_return = True
            # phase v0.104.0 parks the upkeep return as an intervening-if
            # residue; the recovered "return it to the battlefield" names the
            # card itself
            if c.recovered_by == "reanimate" and SELF in c.subject:
                has_delayed_return = True
    return has_exile_redirect and has_delayed_return


def _exiled_set_reanimation(unit: AbilityUnit) -> bool:
    """A mass reanimation routed through exile (CR 400.7: each move makes a new
    object, so phase tracks the exiled cards as a set): Living Death's "Each
    player exiles all creature cards from their graveyard, … then puts all
    cards they exiled this way onto the battlefield" is a ``ChangeZoneAll``
    Graveyard→Exile over a Creature filter, then a ``ChangeZoneAll`` onto the
    Battlefield whose target is that tracked set. A blink exiles from the
    battlefield, so the graveyard origin keeps it out."""
    exiles_creature_cards = False
    for c in unit.effects:
        t = tag_of(c.node)
        if t not in ("ChangeZone", "ChangeZoneAll"):
            continue
        origin, dest = change_zone_dirs(c.node)
        if origin == "Graveyard" and dest == "Exile":
            sub = effect_filter(c.node)
            if (
                "Creature" in filter_core_types(sub)
                and filter_controller(sub) != "Opponent"
            ):
                exiles_creature_cards = True
        elif (
            exiles_creature_cards
            and dest == "Battlefield"
            and tag_of(getattr(c.node, "target", None))
            in ("TrackedSet", "TrackedSetFiltered")
        ):
            return True
    return False


def _creature_recursion(tree: ConceptTree) -> list[Signal]:
    """creature_recursion — loop-a-creature (CR 700.4 / 401.4 / 404). Two
    typed arms mirroring the live structural pair:

    * **reanimation** — a ``ChangeZone`` / ``ChangeZoneAll`` Graveyard→
      Battlefield over a Creature-cored filter (Alesha's attack trigger;
      Reanimate — scope stays "you" even over an opponent's graveyard: you
      control the returned creature);
    * **recall** — a ``ChangeZone`` / ``ChangeZoneAll`` Graveyard→Hand or
      Graveyard→Library (Soul Salvage, Aether Helix's recall half — phase
      v0.23.0 migrated the GY-recall family from a zone-predicated
      ``Bounce`` to a full ``ChangeZone`` carrying its origin directly:
      698 GY→Hand + 22 GY→Library carriers at the task #84 census), OR the
      LEGACY shape — a ``Bounce`` (→hand) / ``PutAtLibraryPosition``
      (→library) whose subject carries the ``InZone: Graveyard`` predicate
      (retained: the 5-card Advocate cycle still parses that way at
      v0.23.0); the graveyard origin/predicate is required either way (a
      battlefield bounce is tempo, not recursion).

    Gate #6: subject controller ≠ Opponent (an opponents'-graveyard-ONLY
    pull is graveyard hate, not your loop). A type-less "target card"
    (Regrowth) has no Creature core — no fire. Scope "you".

    The subject is the DESTINATION (``crosswalk.graveyard_recursion``), one
    signal per destination the card reaches: "battlefield" for a reanimation
    (Zombify, Unburial Rites, Patriarch's Bidding), "hand" for a recall (Raise
    Dead, Gravedigger), "library" for a tuck back (Aether Helix's recall
    half). A reanimator payoff wants the first only — a creature card put onto
    the battlefield from a graveyard is what fires it, a return to hand is
    not — so the reanimator serve reads ``creature_recursion|you|battlefield``.
    A recovered residue keeps its token's destination (``reanimate`` →
    battlefield, ``graveyard_return`` → hand), and a mass reanimation that
    exiles the creature cards first and then puts the exiled set onto the
    battlefield (Living Death) is a reanimation too
    (:func:`_exiled_set_reanimation`).

    KNOWN upstream residue (task #84 census, 1 of 228 recall carriers):
    Aether Burst — "Return up to X target creatures to their owners'
    hands, where X is ... cards named Aether Burst in all graveyards" is a
    BATTLEFIELD bounce whose graveyards-COUNT clause phase mis-stamps as
    ``origin: Graveyard`` on the ChangeZone, so this lane over-fires it.
    Left as-is deliberately: the structure is upstream-wrong (a phase-rs
    report candidate — Dan posts), and a text veto here would re-grep the
    oracle against the substrate contract for one card.

    task #86/#87 Aura cross-reference: a reanimation-Aura's OWN reattach
    trigger (Animate Dead — "Return enchanted creature card to the
    battlefield under your control and attach ~ to it") carries NO type
    filter of its own once the ``ChangeZone``'s target is ``AttachedTo()``
    — CR 303.4f: the enchanted permanent, whatever it is. The Creature
    constraint lives entirely on the card's OWN printed ``Enchant``
    keyword ("enchant creature card in a graveyard"), a SEPARATE root-level
    fact this filter read never crossed until now. When ``filter_core_
    types`` comes back empty AND the target is specifically ``AttachedTo``
    (never for an ordinary explicit-target reanimation — Reanimate's own
    filter already carries "Creature" directly), fall back to the card's
    own :attr:`ConceptTree.card_enchant_core_types`. Necromancy's
    equivalent clause stays Unimplemented upstream (its whole "become an
    Aura... put target creature card... onto the battlefield" body is one
    ``GrantAbility.definition`` with an ``Unimplemented("enchant")``
    payload — no ``ChangeZone`` node survives at all), so it correctly
    gains nothing here; corpus-swept 2026-07 for every OTHER ``AttachedTo``
    reanimation carrier (Dance of the Dead is the only sibling).
    """
    dests: dict[str, str] = {}  # destination → the first clause's raw
    for unit in tree.units:
        if _exiled_set_reanimation(unit):
            dests.setdefault("battlefield", "")
        for c in unit.effects:
            # Phase v0.104.0 fails closed on a reanimation / recall it can't fully
            # parse (an intervening-if — Dawn Evangel, Grave Scrabbler; Necromancy's
            # become-an-Aura body) and parks it as a residue the ``reanimate`` /
            # ``graveyard_return`` token recovers; no typed filter survives, so
            # the seam's reading of the clause stands in for it.
            if recovered_card_recursion(c, ("Creature",)):
                dest = "battlefield" if c.recovered_by == "reanimate" else "hand"
                dests.setdefault(dest, c.raw)
                continue
            hit = graveyard_recursion(c.node)
            if hit is None:
                continue
            dest, sub = hit
            if "Creature" in recursion_card_types(tree, c.node, sub, unit):
                dests.setdefault(dest, c.raw)
    return [
        Signal("creature_recursion", "you", d, raw, tree.name, "high")
        for d, raw in sorted(dests.items())
    ]


def draw_engine_scope(unit: AbilityUnit, c: ConceptNode) -> str:
    """The card_draw_engine scope: "each" when the draw reaches every player
    (an each-player Phase trigger's ``ScopedPlayer`` — Howling Mine; an
    explicit each-player recipient; a ``player_scope: All`` wrapper — Temple
    Bell); task #91 — "any"/"opponents" when the recipient is the OWNER of
    an earlier-targeted permanent (:func:`_target_owner_beneficiary_scope` —
    Oblation's "The owner of target nonland permanent...then draws two
    cards": the target is unconstrained, so the drawer could be YOU or an
    opponent, 'any'; Deadly Cover-Up's search-and-exile chain constrains the
    root target to ``Owned: Opponent``, so the drawer is ALWAYS an opponent,
    'opponents' — CR 108.3); "opponents" when the opponents are the ones
    drawing (:func:`effect_actor_scope` — Master of the Feast's "each opponent
    draws a card" hangs ``player_scope: Opponent`` on a ``Controller`` draw;
    Forced Fruition's "that player draws seven cards" after an opponent casts).
    Not in a draw replacement, where a ``Controller`` draw is yours (Notion
    Thief's "that player skips that draw and you draw a card"), nor for an
    ``OriginalController`` draw an opponent merely chooses (Palantír of
    Orthanc's "target opponent may have you draw a card"); else "you"."""
    if effect_owner_player_scope(unit.node, c.node) == YOU_AND_OPPONENT_SCOPE:
        return "you"  # you and one opponent draw: yours, never every player's
    if recipient_tag(c.node) == "ScopedPlayer":
        return "each"
    if recipient_tag(c.node) in _EACH_DRAW_RECIPIENTS:
        return "each"
    if _draw_owner_scope(unit, c) == "All":
        return "each"
    if recipient_tag(c.node) == "ParentTargetOwner":
        override = _target_owner_beneficiary_scope(unit)
        if override is not None:
            return override
    if (
        unit.origin != "replacement"
        and recipient_tag(c.node) != "OriginalController"
        and effect_actor_scope(unit, c.node) == "opponents"
    ):
        return "opponents"
    # "Target opponent may draw four cards" (Kuroki, Thief of Talents): the
    # drawer is a typed opponent recipient.
    if explicit_recipient_scope(c.node) == "opponents":
        return "opponents"
    return "you"


def _draw_owner_scope(unit: AbilityUnit, c: ConceptNode) -> str | None:
    """The actor of the wrapper that owns the draw
    (:func:`effect_owner_player_scope`) or, for the second half of an optional
    "each player may discard their hand and draw …" (Ruin Grinder, Snort, Will
    of the Jeskai), the optional clause's actor (:func:`optional_clause_actor`)."""
    owner = effect_owner_player_scope(unit.node, c.node)
    if owner is None:
        owner = optional_clause_actor(unit.node, c.node)
    return owner


def _redraws_replaced_card(unit: AbilityUnit, c: ConceptNode) -> bool:
    """Whether a draw replacement's one-card ``Draw`` only gives back the draw it
    replaced (CR 614.6: the replaced draw never happens): the same player draws
    one card — Enduring Renewal's "reveal the top card instead … Otherwise, draw
    a card" (you would draw, you draw), Zur's Weirding's "that player draws a
    card". Notion Thief's "that player skips that draw and you draw a card"
    moves the draw to you, so it stays an engine."""
    if any(tag_of(n) == "Unimplemented" for n in iter_typed_nodes(unit.node)):
        # Phase parked part of the clause (Plagiarize's "if target player would
        # draw a card" is a residue), so who would have drawn is unknown.
        return False
    would_draw = getattr(unit.node, "valid_player", None)
    if not isinstance(would_draw, str):
        would_draw = None  # unset: "if you would draw"
    drawer = recipient_tag(c.node)
    yours = drawer in (None, "Controller", "You")
    if would_draw in (None, "You"):
        return yours
    return would_draw == "AnyPlayer" and not yours


#: The events a trigger watching the card itself sees once per object: entering
#: (CR 603.6a), leaving or dying (603.6c), changing zones, being sacrificed,
#: discarded, cast, countered, drawn, turned face up or transformed. A draw on
#: one of these is a one-shot rider; on any other event the trigger fires each
#: time the event recurs (CR 603.2).
_ONE_SHOT_SELF_EVENTS = frozenset(
    {
        "enters",
        "dies",
        "leaves",
        "changes_zone",
        "sacrificed",
        "discarded",
        "cast_spell",
        "countered",
        "drawn",
        "turnfaceup",
        "transformed",
    }
)


def _repeats(unit: AbilityUnit) -> bool:
    """Whether a trigger unit can fire again and again: it watches another
    object or player (Rhystic Study, Kindred Discovery, Mentor of the Meek), or
    watches the card itself on an event that recurs (Werewolf Pack Leader's
    attacks, Fathom Mage's counters) — never its own one-time zone change
    (:data:`_ONE_SHOT_SELF_EVENTS`: Wall of Omens' entering, Ichor Wellspring's
    dying), nor one whose effect exiles or sacrifices the card itself, so its
    ability leaves with it after one firing (Council's Deliberation's "you may
    exile this card from your graveyard. If you do, draw a card"; CR 400.7:
    the card that moves is a new object)."""
    if unit.origin != "trigger":
        return False
    if watches_itself(unit.node) and unit.trigger_event in _ONE_SHOT_SELF_EVENTS:
        return False
    return not any(_removes_the_card(c) for c in unit.effects)


def _removes_the_card(c: ConceptNode) -> bool:
    """Whether an effect exiles or sacrifices the card itself."""
    if not targets_the_card(c):
        return False
    if c.concept == "sacrifice":
        return True
    return c.concept == "change_zone" and change_zone_dirs(c.node)[1] == "Exile"


def _you_draw(unit: AbilityUnit, c: ConceptNode) -> bool:
    """Whether the draw is plainly the controller's: no other drawer named (a
    triggering player — Glademuse; the controller of a creature that dealt
    damage — Edric), no opponent wrapper (Bounty Board's "each of its
    controller's opponents draws")."""
    return recipient_tag(c.node) in (None, "Controller", "ScopedPlayer") and (
        # you draw, alone or beside an opponent ("you and that player each draw
        # two cards" — Black Widow, Intel Expert)
        effect_owner_player_scope(unit.node, c.node) in YOUR_ACTORS
    )


def _card_draw_engine(tree: ConceptTree) -> list[Signal]:
    """card_draw_engine — recurring / BULK card advantage, NOT a cantrip (CR
    121.1 / 121.2). The live path is a byte-identical kept mirror whose "no
    clean structural shape" justification is STALE for the lossless
    substrate: the tree preserves the Phase-mode trigger unit CONTAINING the
    Draw (granularity a — the anchor and the Draw share a unit). Three
    typed arms:

    * a ``Draw`` whose typed ``count`` is ≥2 or dynamic ("draw three cards"
      — Divination; "draw cards equal to …"), excluding a one-shot ETB unit
      (Elvish Visionary's enters-draw never fires, mirroring the live
      mirror's ETB skip) — a bare cantrip (Opt, count 1) never fires;
    * ANY ``Draw`` inside a ``Phase``-mode trigger unit ("at the beginning
      of …, draw" — Phyrexian Arena; Howling Mine's each-player draw step →
      scope "each" via the ``ScopedPlayer`` recipient);
    * a Draw-REPLACEMENT unit ("if you would draw a card, … draw two cards
      instead" — Alhammarret's Archive; the replacement's ``event`` field is
      the typed anchor);
    * ANY ``Draw`` in a trigger that repeats (:func:`_repeats` — Rhystic
      Study, Esper Sentinel, Kindred Discovery, Bident of Thassa) when you
      are the one drawing (:func:`_you_draw`): a single draw each time the
      event recurs is the Commander draw engine;
    * a trigger that repeats and makes you a Clue each time (:func:`_clue_engine`
      — Tireless Tracker), subject :data:`CLUE_ENGINE`;
    * a connive of two or more, or of X (CR 701.50d: "the permanent's
      controller draws N cards, discards N cards" — Raffine, Scheming Seer's
      "connives X, where X is the number of attacking creatures"), read like a
      bulk draw.

    A trigger the card grants is read like a printed one
    (``ConceptTree.iter_units_and_granted_triggers`` — Avarice Amulet's
    equipped creature's "At the beginning of your upkeep, draw a card").

    Expected shadow posture: recall gains over the mirror are the desired
    structural improvement — adjudicated via the harness, not drift.
    """
    out: list[Signal] = []
    seen: set[str] = set()
    for unit in tree.iter_units_and_granted_triggers():
        is_phase = unit.trigger_event == "phase"
        is_draw_repl = (
            unit.origin == "replacement" and getattr(unit.node, "event", None) == "Draw"
        )
        if (
            "you" not in seen
            and unit.trigger_event != "enters"
            and any(_bulk_connive(c) for c in unit.effect_concepts("connive"))
        ):
            seen.add("you")
            out.append(Signal("card_draw_engine", "you", "", "", tree.name, "high"))
        for c in unit.effect_concepts("draw"):
            bulk = (
                amount_factor(c.node, "count") >= 2
                or amount_is_scaling(c.node, "count")
                # Phase v0.104.0 fails closed on an intervening-if draw ("if it
                # was historic, draw two cards" — Curator's Ward), recovered by
                # the ``draw`` token with no typed count: the seam marks a count
                # of two or more, or one that scales, ``MANY``.
                or (c.recovered_by == "draw" and MANY in c.subject)
            )
            if not (
                is_phase
                or is_draw_repl
                or (bulk and unit.trigger_event != "enters")
                or (_repeats(unit) and _you_draw(unit, c))
            ):
                continue
            if is_draw_repl and not bulk and _redraws_replaced_card(unit, c):
                continue
            scope = draw_engine_scope(unit, c)
            if scope not in seen:
                seen.add(scope)
                out.append(
                    Signal("card_draw_engine", scope, "", c.raw, tree.name, "high")
                )
    raw = _clue_engine(tree)
    if raw is not None:
        out.append(
            Signal("card_draw_engine", "you", CLUE_ENGINE, raw, tree.name, "high")
        )
    return out


def _bulk_connive(c: ConceptNode) -> bool:
    """Whether a connive draws two or more cards, or a number that scales (CR
    701.50d) on your side: a ``Connive`` of a creature an opponent controls
    draws for them."""
    if filter_controller(getattr(c.node, "target", None)) in OPPONENT_ACTOR_TAGS:
        return False
    return amount_factor(c.node, "count") >= 2 or amount_is_scaling(c.node, "count")


#: The subject of ``card_draw_engine`` on a Clue engine (:func:`_clue_engine`).
CLUE_ENGINE = "clue"


def _clue_engine(tree: ConceptTree) -> str | None:
    """The raw text of a repeating trigger that makes you Clues, or ``None``:
    "Whenever a land you control enters, investigate" (Tireless Tracker),
    "Whenever another creature you control dies, investigate" (Eloise,
    Nephalia Sleuth). Investigate is "create a Clue token" (CR 701.16a), and a
    Clue is an artifact token with "{2}, Sacrifice this token: Draw a card"
    (CR 111.10f), so each firing is a card drawn later — the draw engine the
    trigger arm above reads, one mana payment removed. A one-shot Clue (an
    enters trigger watching only the card — Thraben Inspector; a spell) is no
    engine (:func:`_repeats`), nor is a Clue another player creates
    (:func:`crosswalk.token_creator_side`). Subject :data:`CLUE_ENGINE`: the
    ``card-draw`` preset counts it, the draw-engine avenue's page does not."""
    for unit in tree.units:
        if not _repeats(unit):
            continue
        for c in unit.effects:
            if (c.concept == "investigate" and c.scope == "you") or (
                c.concept == "make_token"
                and "Clue" in c.subject
                and token_creator_side(unit, c.node) == "you"
            ):
                return c.raw
    return None


def etb_bulk_draw(tree: ConceptTree) -> bool:
    """True when TREE draws 2+ cards (fixed or scaling) off its OWN
    enters-the-battlefield trigger (CR 121.1 / 603.6e) — Mulldrifter,
    Elvish Visionary's bigger siblings. This is the ETB-bulk counterpart
    the task #83 'card-draw' preset view needs to reach Mulldrifter:
    :func:`_card_draw_engine`'s own bulk-Draw arm deliberately EXCLUDES an
    ``enters`` unit (a one-shot ETB draw is a value creature, not a
    repeatable engine — see that function's own docstring), so
    ``card_draw_engine`` alone never fires for it. Reuses the SAME
    ``amount_factor`` / ``amount_is_scaling`` reads that lane's bulk gate
    runs, just requiring the trigger shape that lane requires ABSENT.
    """
    for unit in tree.units:
        if unit.trigger_event != "enters":
            continue
        for c in unit.effect_concepts("draw"):
            if amount_factor(c.node, "count") >= 2 or amount_is_scaling(
                c.node, "count"
            ):
                return True
    return False


# Retired 2026-10-25: ``GROUP_HUG_DRAW_REGEX``, the mined sweep pattern ("each player
# draws" / "each player who drew") this lane's Card IR read replaced (ADR-0027).
def _group_hug_draw(tree: ConceptTree) -> list[Signal]:
    """group_hug_draw — a draw GIVEN to everyone (CR 121.1): "each player
    draws a card" (Temple Bell — the ``player_scope: All`` wrapper on the
    ability that owns the Draw; an explicit each-player recipient; the draw
    half of an optional "each player may discard their hand and draw" —
    Snort, :func:`_draw_owner_scope`). A controller-only draw (Divination)
    never fires. Scope "each".

    Stage-A recovery (ADR-0037/0038): Grothama, All-Devouring's
    leaves-the-battlefield damage-scaled draw drops its "each player" subject
    when phase leaves the clause Unimplemented — the subject survives ONLY in
    the whole-card oracle, so ``tree_synthesis._arm_group_hug_draw`` fills the
    gap from there, gated on the SAME typed read this lane runs
    (``has_structural_group_hug_draw``). It emits the REAL "draw" concept
    with ``scope="each"`` directly (no ``synth_*`` marker), so the second
    loop below reads it through the ordinary typed
    ``effect_concepts("draw")`` walk — keyed off the :class:`SynthesizedNode`
    identity so a live ``ScopedPlayer`` ("that player draws" — Howling Mine)
    never widens into group-hug territory via this branch either.
    """
    for unit in tree.units:
        for c in unit.effect_concepts("draw"):
            if recipient_tag(c.node) in _EACH_DRAW_RECIPIENTS or (
                _draw_owner_scope(unit, c) == "All"
            ):
                return [Signal("group_hug_draw", "each", "", c.raw, tree.name, "high")]
    for unit in tree.units:
        for c in unit.effect_concepts("draw"):
            if c.scope == "each" and isinstance(c.node, SynthesizedNode):
                return [Signal("group_hug_draw", "each", "", c.raw, tree.name, "high")]
    return []


_SELF_DRAW_RECIPIENT_TAGS: frozenset[str] = frozenset(
    {"OriginalController", "Controller"}
)


def _unit_has_originalcontroller_draw(unit: AbilityUnit) -> bool:
    """True when ``unit`` owns a ``Draw`` effect recipient-tagged
    ``OriginalController`` OR ``Controller`` — the "you" half of a paired
    "you and [target opponent/that player] each draw" idiom sharing ONE
    unit with a ``ScopedPlayer``/widened-tag sibling Draw (see
    :func:`_target_player_draws`). ``OriginalController`` is the SPELL's
    own controller (survives a copy); ``Controller`` is the ordinary
    current-ability-controller tag most self-cantrips carry (Legend of
    Yangchen's "target opponent draws three cards. If you do, draw three
    cards." pairs ``Typed``/``Controller`` rather than
    ``OriginalController``/``Typed``). ADR-0038 W6 endgame corpus-verified
    the ``Controller`` addition separately from the original
    ``OriginalController`` citation on the ``ScopedPlayer`` branch's own
    docstring: 7 total commander-legal ``Controller``-paired Draw hits
    (Arcane Denial, Dream Fracture — a ``ParentTargetController`` Draw and
    a SEPARATE textually-grounded "Draw a card." sentence, both already
    admitted independently via their own real clause text; Ms.
    Bumbleflower, Sphinx of Enlightenment — a ``Typed`` Draw with its own
    real clause text, already admitted independently; Pendant of
    Prosperity — an unconditionally-admitted ``Any`` Draw; Willie Lumpkin,
    Postman — a ``TriggeringPlayer`` Draw with its own real clause text,
    already admitted independently; The Legend of Yangchen — the ONE
    genuinely NEW admission, a Saga chapter's synthetic-description gap
    identical to the ``OriginalController`` cases), 0 exceptions — every
    hit is a genuine directed-draw pairing, most already reachable via
    their own text and this addition changes nothing for them; only
    Legend of Yangchen newly closes."""
    return any(
        recipient_tag(c.node) in _SELF_DRAW_RECIPIENT_TAGS
        for c in unit.effect_concepts("draw")
    )


def _pce_has_paired_draw(pce: object) -> bool:
    """True when a ``Vote`` ``per_choice_effect`` branch (CR 701.38) owns
    BOTH a self-tagged Draw (:data:`_SELF_DRAW_RECIPIENT_TAGS`) and a
    ``ScopedPlayer``/widened/basic-tagged Draw among its own typed nodes —
    the SAME "you and X each draw" idiom nested one level deeper behind a
    vote outcome (Master of Ceremonies's "secrets" branch), scoped strictly
    to ``pce``'s own subtree so a SIBLING branch's unrelated Draw (the
    "money"/"friends" Token branches, or another vote's own self-payoff)
    never bleeds in. ADR-0038 W6 endgame corpus-verified: 8 total
    commander-legal ``Vote``-branch Draw hits, 7 are a bare
    ``Controller``-tagged self-payoff for winning a "Will of the council"
    vote (correctly unpaired — no sibling directed Draw in the same
    branch), only Master of Ceremonies pairs, 0 false positives."""
    tags = [recipient_tag(n) for n in iter_typed_nodes(pce) if tag_of(n) == "Draw"]
    if not any(t in _SELF_DRAW_RECIPIENT_TAGS for t in tags):
        return False
    others = {"ScopedPlayer"} | _TARGETED_DRAW_TAGS | _TARGETED_DRAW_WIDENED_TAGS
    return any(t in others for t in tags)


# ADR-0038 W5 tails: a RECOVERED "draw" residue (recovery.py's ALLOWLIST token
# row) keeps the Unimplemented wrapper as ``.node`` — no typed recipient — so
# the seam reads the drawer off the clause: its ``OTHER_PLAYER`` mark is another
# player drawing, alone or beside you ("that player may draw a card" — Soldevi
# Sentry; "you and the attacking player each draw a card" — Karazikar, the
# v0.46.0 fail-closed ``unbound_subject`` pairing), never across an "if" /
# "unless" boundary (Faramir's "you draw a card if they didn't attack you").
# CR 121.1.
#
# A residue whose diagnostic wrapper names phase's OWN replacement parser
# ("Replacement pattern matched but line failed replacement parser: ..." —
# Alms Collector's "instead you and that player each draw a card" draw-cap) is
# a rules REWRITE phase failed to structure, not a forced gift: the seam
# recovers no draw from it (``recovery._REPLACEMENT_SENSE``; the draw row
# isn't ``in_replacements``).


def _widened_tag_phrase_match(
    unit: AbilityUnit, node: TypedMirrorNode, tree: ConceptTree
) -> bool:
    """Whether a widened-tag Draw's OWN clause names a player recipient
    (:data:`_TARGET_PLAYER_DRAW_PHRASE_RE`) — read off the unit's own
    ``description`` first, falling back to the REAL per-mode English
    (:func:`~mtg_utils._card_ir.crosswalk.modal_mode_description`) when the
    unit-level field carries nothing usable: ``None`` for a modal SPELL's
    per-mode ability entry, or a synthetic trigger-condition label ("When ~
    enters"/"Whenever ~ attacks") for a modal TRIGGER. ADR-0039 grammar
    sprint (task #82) — retires the ``tpd_widened_tag_synthetic_desc``
    bridge: Fatal Lore's/Season of the Burrow's per-mode text lives ONLY on
    the card-root ``modal.mode_descriptions`` (their own mode ability's
    ``description`` is ``None``); Ertai Resurrected's/Balor's lives on
    ``execute.modal.mode_descriptions`` (their unit's own ``description``
    is a synthetic "When ~ enters"/"Whenever ~ attacks" label). Vault 11:
    Voter's Dilemma stays excluded (a Saga's chapters are independent
    triggers, never a "choose one" modal branch — neither shape applies,
    so :func:`modal_mode_description` returns ``""`` and this predicate
    falls through unchanged).
    """
    desc = getattr(unit.node, "description", None) or ""
    if any(_TARGET_PLAYER_DRAW_PHRASE_RE.search(cl.lower()) for cl in _clauses(desc)):
        return True
    modal_desc = modal_mode_description(unit, node, tree)
    return bool(modal_desc) and any(
        _TARGET_PLAYER_DRAW_PHRASE_RE.search(cl.lower()) for cl in _clauses(modal_desc)
    )


def _target_player_draws(tree: ConceptTree) -> list[Signal]:
    """target_player_draws — a DIRECTED / forced draw (CR 121.1): "target
    player draws a card" (Bloodgift Demon — the typed ``Player`` recipient).
    With the typed recipient present the live path's self-loot phantom
    exclusion is unnecessary in v0.9.0 (Careful Study's draw carries
    ``Controller``); the negative fixture pins it regardless. A REPLACEMENT
    unit's rewritten draw ("if a player would draw …, that player … instead"
    — Chains of Mephistopheles' draw-tax) is a rules rewrite, not a forced
    gift — replacement units are skipped (mirrors the live non-directed
    exclusion). The ``ScopedPlayer`` each-player draw ("at the beginning of
    each player's draw step, that player may draw" — Academy Loremaster) is
    a GROUP draw distributed by an each-player trigger, not a directed gift
    — batch-9 adjudicated OUT (group-draw territory; the live routing of it
    here is the documented divergence). Scope "any".

    ADR-0038 W3 batch 6 (draw-etb-tokens cluster): three more recipient
    tags admitted (:data:`_TARGETED_DRAW_WIDENED_TAGS`) — ``Typed`` (a
    player FILTER recipient naming ``Opponent`` — "target/each opponent
    draws", Lord of Tresserhorn), ``ParentTargetController`` (the
    controller of a previously targeted OBJECT — "its controller draws a
    card", Call to Heel), ``TriggeringPlayer`` (the specific player who
    performed the watched action — Curse of Chaos's attacking player).
    Unlike the original three, these are gated behind
    :data:`_TARGET_PLAYER_DRAW_PHRASE_RE` (the draw's OWN clause, off the
    owning unit's description) — a phase templating quirk bleeds a
    PRECEDING "target X. Its controller may Y." clause's recipient onto a
    FOLLOWING, textually-unattributed "Draw a card." sentence that per CR
    608.2h actually defaults to the caster (Price of Freedom, Cleansing
    Wildfire, Geomancer's Gambit); the phrase gate keeps the genuine
    same-clause "Its controller draws"/"target player draws"/"they draw"
    hits and excludes the bled ones. CR 121.1.

    ADR-0038 W5 tails, two more admissions:

    * a ``ScopedPlayer`` recipient IS admitted when the SAME unit also owns
      an ``OriginalController``-tagged Draw (:func:`_unit_has_originalcontroller_
      draw`) — the "you and target opponent/that player each draw" idiom
      (Intellectual Offering, Tenuous Truce, Diviner Spirit, Xyris, the
      Writhing Storm, Black Widow, Intel Expert, Sergeant John Benton): phase
      splits this into TWO sibling Draw nodes sharing one unit, one
      ``OriginalController`` (the you-side, never counted — CR
      121.1/608.2h's directed-AT-ANOTHER-player sense excludes it) and one
      ``ScopedPlayer`` (the SAME-unit paired player — a genuine directed
      gift). An UNPAIRED ``ScopedPlayer`` (no ``OriginalController`` sibling
      — Howling Mine's lone each-player-draw-step node) stays group_hug_draw
      territory; corpus-verified across the full commander-legal
      ``ScopedPlayer``-draw population: 17 unpaired (all "each player"/"each
      opponent" phase triggers) vs. 6 paired (all this idiom), 0 exceptions
      either way;
    * a RECOVERED "draw" residue the seam marks ``OTHER_PLAYER`` (Forget,
      Soldevi Sentry); the seam refuses the replacement-diagnostic residue
      (``recovery._REPLACEMENT_SENSE``), and the read is guarded against the
      symmetric each-player
      residue (``effect_owner_player_scope(...) == "All"`` — Grothama,
      All-Devouring's damage-scaled leaves-trigger, group_hug_draw's own
      synthesis-arm territory per its docstring).

    ADR-0038 W6 endgame, two more admissions (corpus re-measure at fresh
    HEAD: 178 both / 75 live_only, down from there):

    * the self-paired admission (:func:`_unit_has_originalcontroller_draw`)
      widens on TWO axes at once: (1) from ``ScopedPlayer``-only to EVERY
      :data:`_TARGETED_DRAW_WIDENED_TAGS` member too — a ``Typed``
      (opponent-filter) sibling paired with a self-tagged Draw in the SAME
      unit is the identical "you and target opponent each draw" idiom,
      just phase-tagged with the opponent-FILTER shape instead of the
      bare-player shape; (2) the self half now also accepts the ordinary
      ``Controller`` tag, not just ``OriginalController``
      (:data:`_SELF_DRAW_RECIPIENT_TAGS` — Legend of Yangchen's "You may
      have target opponent draw three cards. If you do, draw three cards."
      pairs ``Typed``/``Controller``, not ``OriginalController``/``Typed``).
      Fall of the First Civilization's Saga chapter I, Love Song of Night
      and Day's Saga chapter I, Your Temple Is Under Attack's "Strike a
      Deal" mode, and Legend of Yangchen's Saga chapter II all carry NO
      reachable clause text anywhere in the typed tree for the widened-tag
      phrase gate to read (a Saga chapter's ``unit.node.description`` is a
      synthetic structural label — "Chapter 1" — never the chapter's real
      English; :func:`~mtg_utils._card_ir.crosswalk.effect_owner_raw`
      confirms empty too), so the phrase gate can never fire for them —
      but the PAIRING itself is independent of any text. Corpus
      re-verified for BOTH widenings together: 23 total commander-legal
      self-paired Draw hits (6 ``ScopedPlayer``/``OriginalController`` —
      the original citation — + 10 widened-tag/``OriginalController`` + 7
      */``Controller``), ALL twenty-three are the same "you and X each
      draw" (or, for Legend of Yangchen, "have X draw, then you draw")
      idiom, 0 exceptions — safe to bypass the phrase gate whenever the
      pairing itself is present, same discipline as the original
      ``ScopedPlayer`` admission. The other six ``Controller``-paired hits
      (Arcane Denial, Dream Fracture, Ms. Bumbleflower, Sphinx of
      Enlightenment, Pendant of Prosperity, Willie Lumpkin) were already
      admitted independently via their own real clause text or an
      unconditional tag, so this widening changes nothing for them — only
      Legend of Yangchen newly closes;
    * a ``Vote`` ``per_choice_effect`` branch (CR 701.38) carrying BOTH a
      self-tagged Draw and a ``ScopedPlayer``/widened/basic-tagged Draw
      side by side (:func:`_pce_has_paired_draw`) — the SAME paired idiom
      nested one level deeper behind a vote outcome (Master of Ceremonies:
      "For each player who chose secrets, you and that player each draw a
      card." — a ``per_choice_effect[i]`` branch phase never surfaces
      through ``effect_concepts`` at all, the identical unreached-branch
      shape draw_for_each's own ``Vote`` descent closes for a different
      lane). Corpus-verified: 8 total commander-legal ``Vote``-branch Draw
      hits; 7 are a bare ``Controller``-tagged self-draw payoff for
      winning a "Will of the council" vote (Plea for Power, Coercive
      Portal, Galadriel Elven-Queen, Sail into the West, Khorvath's Fury,
      Seize the Spotlight, Truth or Consequences — correctly NOT paired,
      so this admission never touches them); only Master of Ceremonies
      pairs ``OriginalController`` with ``ScopedPlayer``, 0 false
      positives. CR 121.1 / 701.38.

    ADR-0039 W7 BRIDGES wave (2026-07-12) — PROMOTED. The final 6
    live_only closed. One real structural gain, a buried-grant ``Draw``
    descent (mirrors ``opponent_discard``'s own ``iter_typed_nodes``
    precedent for Mindlash Sliver/Dementia Sliver): Thief of Existence's
    granted "target opponent draws a card" trigger lives inside a
    ``GrantAbility`` nested in the CASTING trigger's own effect chain (CR
    603.6c), invisible to ``effect_concepts("draw")``'s direct-chain-only
    read; the buried node's tag branching reuses the EXISTING
    ``_TARGETED_DRAW_TAGS``/``_TARGETED_DRAW_WIDENED_TAGS`` + phrase-gate
    logic verbatim (Thief of Existence's own unit-level description
    already carries the full quoted grant text, so the phrase gate passes
    unmodified) — corpus-verified narrow (31,622 commander-legal): exactly
    1 new hit, with Zur's Weirding's superficially similar buried Draw
    correctly excluded by the pre-existing ``unit.origin == "replacement"``
    skip. Two ADR-0039 ledgered bridges opened for the residual 5 pins;
    BOTH graduated off the ledger in the grammar sprint (task #82,
    2026-07-12):

    * ``tpd_widened_tag_synthetic_desc`` (Fatal Lore, Season of the
      Burrow, Ertai Resurrected, Balor: each already carries a typed
      ``Draw`` node with a correctly-widened recipient tag, but the
      owning unit's ``description`` is ``None`` or a synthetic trigger-
      condition label — "When ~ enters"/"Whenever ~ attacks" — never the
      modal bullet's own English) is now served structurally:
      :func:`_widened_tag_phrase_match` falls back to
      :func:`~mtg_utils._card_ir.crosswalk.modal_mode_description` — the
      REAL per-mode text phase carries positionally on the card-ROOT
      ``modal.mode_descriptions`` (a modal SPELL, paired with
      ``root.abilities`` by ``unit.index``) or the TRIGGER's own
      ``execute.modal.mode_descriptions`` (paired with
      ``execute.mode_abilities`` by an object-identity walk) — whenever
      the unit-level field can't confirm the direction. Vault 11:
      Voter's Dilemma stays correctly excluded (a Saga's chapters carry
      NEITHER modal shape, so the fallback returns "" and the predicate
      falls through unchanged).
    * ``tpd_wedding_ellipsis_repeat`` (The Wedding of River Song's "Then
      target opponent does the same" names its own clause-grammar token,
      ``Unimplemented(name='target_opponent_does_the_same')``) is now
      served via a new ``clause_grammar`` verb (``ellipsis_repeat`` — the
      EXISTING "target opponent " subject-prefix peel lands dispatch on
      the bare "does the same" tail) + a ``recovery.ALLOWLIST`` mapping
      to the real "draw" concept, read here through the ordinary
      ``effect_concepts("draw")`` walk via a dedicated
      ``recovered_by == "ellipsis_repeat"`` arm gated on the SAME-unit
      self-tagged Draw sibling (:func:`_unit_has_originalcontroller_draw`
      — the "you and X each draw" pairing precedent, since the recovered
      node's raw carries no verb of its own to re-check). Full-corpus
      scan (32,521 commander-legal, 2026-07-12): "does the same" is a
      residue exactly once in the WHOLE corpus (this card) — no blast
      radius beyond the single pin.

    CR 121.1 / 603.6c / 608.2h verified this session.
    """
    for unit in tree.units:
        if unit.origin == "replacement":
            continue
        for c in unit.effect_concepts("draw"):
            if c.recovered_by == "ellipsis_repeat":
                # ADR-0039 grammar sprint (task #82) — retires the
                # ``tpd_wedding_ellipsis_repeat`` bridge. "<player> does
                # the same" (The Wedding of River Song) carries no verb of
                # its own in the raw (the subject peel eats it), so
                # direction comes from the SAME-unit self-tagged Draw
                # SIBLING — the identical "you and X each draw" pairing
                # :func:`_unit_has_originalcontroller_draw` already reads
                # for the widened-tag idiom above.
                if _unit_has_originalcontroller_draw(unit):
                    return [
                        Signal(
                            "target_player_draws", "any", "", c.raw, tree.name, "high"
                        )
                    ]
                continue
            if c.recovered_by == "draw":
                if effect_owner_player_scope(unit.node, c.node) == "All":
                    continue  # each-player group draw, group_hug territory
                if OTHER_PLAYER in c.reading:
                    return [
                        Signal(
                            "target_player_draws", "any", "", c.raw, tree.name, "high"
                        )
                    ]
                continue
            rt = recipient_tag(c.node)
            if rt == "ScopedPlayer":
                # "you and X each draw": a self-tagged sibling Draw, or one Draw
                # whose owner names you and that player.
                paired = (
                    effect_owner_player_scope(unit.node, c.node)
                    == YOU_AND_OPPONENT_SCOPE
                )
                if paired or _unit_has_originalcontroller_draw(unit):
                    return [
                        Signal(
                            "target_player_draws", "any", "", c.raw, tree.name, "high"
                        )
                    ]
                continue  # each-player group draw — never a directed gift
            if rt in _TARGETED_DRAW_TAGS:
                return [
                    Signal("target_player_draws", "any", "", c.raw, tree.name, "high")
                ]
            if rt in _TARGETED_DRAW_WIDENED_TAGS:
                # ADR-0038 W6 endgame: the paired idiom bypasses the phrase
                # gate entirely (Fall of the First Civilization, Love Song
                # of Night and Day, Your Temple Is Under Attack — a Saga
                # chapter/modal-mode unit whose OWN description is a
                # synthetic structural label, never the real English the
                # phrase gate needs; the pairing itself is text-independent
                # and already corpus-verified safe).
                if _unit_has_originalcontroller_draw(unit):
                    return [
                        Signal(
                            "target_player_draws", "any", "", c.raw, tree.name, "high"
                        )
                    ]
                if _widened_tag_phrase_match(unit, c.node, tree):
                    return [
                        Signal(
                            "target_player_draws", "any", "", c.raw, tree.name, "high"
                        )
                    ]
        # ADR-0038 W6 endgame: a ``Vote`` ``per_choice_effect`` branch (CR
        # 701.38) is a separate typed subtree ``effect_concepts`` never
        # walks into (the SAME unreached-branch shape draw_for_each's own
        # Vote descent closes) — Master of Ceremonies's "For each player
        # who chose secrets, you and that player each draw a card."
        # Scoped to the branch's OWN subtree (:func:`_pce_has_paired_draw`)
        # so a sibling branch's unrelated Draw/Token effect never bleeds
        # in.
        for n in iter_typed_nodes(unit.node):
            if tag_of(n) != "Vote":
                continue
            for pce in getattr(n, "per_choice_effect", None) or ():
                if _pce_has_paired_draw(pce):
                    return [
                        Signal("target_player_draws", "any", "", "", tree.name, "high")
                    ]
        # ADR-0039 W7 BRIDGES wave: a Draw node BURIED inside a granted
        # ability's own definition (Thief of Existence: "If you do,
        # Thief of Existence gains 'When this creature leaves the
        # battlefield, target opponent draws a card.'" — a GrantAbility
        # nested inside the CASTING trigger's own effect chain, CR
        # 603.6c) is not on the unit's DIRECT effect chain, so
        # ``effect_concepts("draw")`` never reaches it — the SAME buried-
        # grant shape ``opponent_discard``'s own ``iter_typed_nodes`` deep
        # walk already closes for Mindlash Sliver/Dementia Sliver. The
        # buried node's OWN tag branching is IDENTICAL to the surface
        # loop above (no new logic): a ``_TARGETED_DRAW_TAGS`` recipient
        # admits unconditionally, a ``_TARGETED_DRAW_WIDENED_TAGS``
        # recipient still needs the unit's own clause text to name a
        # player (Thief of Existence's unit-level description carries the
        # full quoted grant, "target opponent draws a card" included, so
        # the EXISTING phrase gate passes with no widening of its own).
        # Corpus-verified narrow (2026-07-12, 31,622 commander-legal, the
        # SAME replacement-unit skip above already applies): exactly 1 new
        # hit, Thief of Existence itself (Zur's Weirding's superficially
        # similar buried ``ParentTargetController`` Draw lives in a
        # REPLACEMENT unit and is already excluded by this loop's own
        # ``unit.origin == "replacement"`` skip).
        surface_ids = {id(c.node) for c in unit.effect_concepts("draw")}
        for n in iter_typed_nodes(unit.node):
            if tag_of(n) != "Draw" or id(n) in surface_ids:
                continue
            rt = recipient_tag(n)
            if rt in _TARGETED_DRAW_TAGS:
                return [Signal("target_player_draws", "any", "", "", tree.name, "high")]
            if rt in _TARGETED_DRAW_WIDENED_TAGS and _widened_tag_phrase_match(
                unit, n, tree
            ):
                return [Signal("target_player_draws", "any", "", "", tree.name, "high")]
    # ADR-0039 W7 BRIDGES wave opened two ledgered bridges here
    # (``tpd_widened_tag_synthetic_desc`` — Fatal Lore, Season of the
    # Burrow, Ertai Resurrected, Balor; ``tpd_wedding_ellipsis_repeat`` —
    # The Wedding of River Song); BOTH GRADUATED this sprint (task #82,
    # 2026-07-12), no bridge lookup left in this lane. The synthetic-desc
    # class is served by :func:`_widened_tag_phrase_match`'s fallback to
    # :func:`~mtg_utils._card_ir.crosswalk.modal_mode_description`'s real
    # per-mode English (the widened-tag branches above); the ellipsis-
    # repeat class is served by the ``recovered_by == "ellipsis_repeat"``
    # arm in the surface loop above (``clause_grammar``'s new
    # ``ellipsis_repeat`` verb + ``recovery.ALLOWLIST``).
    return []


def _cantrip(tree: ConceptTree) -> list[Signal]:
    """cantrip — a low-opportunity-cost spell that draws exactly ONE card as a
    RIDER on another primary effect (CR 121.1): Preordain ("Scry 2, then draw
    a card"), Opt, Consider, Chandra's Defeat's kicker-draw. Distinct from
    ``card_draw_engine`` (2+ / recurring draw) — a bare single-draw spell with
    NO sibling effect (Divination-shaped) is not a cantrip, it IS the spell's
    whole point, so it is deliberately excluded here too.

    Gated to Instant/Sorcery — the traditional MTG-community "cantrip" usage.
    A permanent's repeatable ETB/attack-trigger single draw (Mulldrifter,
    Bloodsoaked Champion) is a VALUE creature, a different archetype, not
    this lane (and IS the ``blink_flicker`` membership-floor "worth
    blinking" shape, ``membership_floor``'s low ``blink_flicker|you|`` — the
    same "own-ETB-value" tell, a different key). Four structural requirements on
    the owning ability unit:

    * a ``Draw`` whose ``count`` is an EXPLICIT, present ``Fixed`` node
      whose value is 1 (:func:`has_fixed_count` — task #87: NOT the bare
      ``amount_factor(...) == 1 and not amount_is_scaling(...)`` pair this
      arm used before, which folds an ABSENT count field into the SAME
      "1, non-scaling" numbers a genuine ``Fixed(1)`` produces. A
      ``recovery.py``-recovered ``Unimplemented`` "draw" residue carries
      NO count field at all — Arcane Endeavor's "Draw cards equal to
      [a d8 roll]" satisfied the old bare-pair gate by omission, a
      genuine over-fire: CR 121.1's "draw" isn't bounded to one card just
      because phase's grammar couldn't structure the die-roll amount.
      "draw a card for each ..." (real card_draw_engine's scaling arm) is
      excluded the SAME way — its scaling qty, when phase DOES structure
      it, is a non-``Fixed`` tag ``has_fixed_count`` also rejects);
    * at least one OTHER effect concept in the SAME unit (the rider — a bare
      Divination has none);
    * the draw's own recipient is not ``Opponent`` (Bargain's "target
      opponent draws a card. You gain 7 life." is a gift, not your cantrip);
    * the unit is neither a ``Phase`` trigger (Phyrexian Arena) nor a Draw
      REPLACEMENT (Alhammarret's Archive) — card_draw_engine's territory,
      never a one-shot rider.

    Corpus-scanned (433 commander-legal hits off a 3279-card "draws a card"
    superset — Preordain / Opt / Serum Visions / Portent / Consider / Blink
    of an Eye / Arcane Denial all recovered, Lightning Bolt / Sign in Blood
    correctly excluded): a BOUNDED read, not the deleted ``cantrip``
    preset's raw ``draws? (?:a|an additional) card`` substring (3174 hits,
    which counts every payoff mention, reflexive trigger, and creature ETB).

    Task #87 corpus re-diff after the ``has_fixed_count`` tightening: TWO
    commander-legal losses, both adjudicated genuine over-fire removals,
    not regressions — Arcane Endeavor ("Roll two d8 and choose one
    result. Draw cards equal to that result...", the row's own flagship
    example) and Mob Verdict ("For each vote you received, draw a card" —
    CR 701.38d: a vote effect gives each player exactly one vote, but
    MULTIPLE players can vote for the SAME target, so "votes received" is
    a genuine 0..N-1 board-count in an N-player game, not a bounded 1;
    ``recovery.py``'s own "draw" ALLOWLIST comment already group-names
    Mob Verdict alongside Arcane Endeavor as the identical "amount-
    computed or per-thing draws" residue class). Both carry the SAME
    Unimplemented-recovered "draw" concept node with no count field at
    all — genuinely indistinguishable from each other structurally, and
    correctly excluded together.
    Scope "you"."""
    if not (tree.is_type("Instant") or tree.is_type("Sorcery")):
        return []
    for unit in tree.units:
        if unit.trigger_event == "phase" or unit.origin == "replacement":
            continue
        others = [
            c
            for c in unit.iter_concepts()
            if c.role == "effect" and c.concept != "draw"
        ]
        if not others:
            continue
        for c in unit.effect_concepts("draw"):
            if not has_fixed_count(c.node, "count"):
                continue
            if amount_factor(c.node, "count") != 1:
                continue
            if filter_controller(effect_filter(c.node)) == "Opponent":
                continue
            return [Signal("cantrip", "you", "", c.raw, tree.name, "high")]
    return []


def _costs_its_source(cost: object) -> bool:
    """Whether an activation cost sacrifices or exiles the permanent itself (a
    ``Sacrifice`` cost leaf of ``SelfRef`` — Mind Stone's "{1}, {T}, Sacrifice
    this artifact"; an ``Exile`` cost leaf of ``SelfRef`` — Lantern of the Lost's
    "{1}, {T}, Exile this artifact"). Paying it moves the source off the
    battlefield (CR 701.21a sacrifice; CR 406.2 exile: "put it into the exile
    zone from whatever zone it's currently in"), so the ability can be
    activated once: a one-shot draw, not an engine."""
    for leaf in iter_cost_leaves(cost):
        tag = tag_of(leaf)
        if tag == "Sacrifice" and tag_of(getattr(leaf, "target", None)) == "SelfRef":
            return True
        if _exiles_self(leaf):
            return True
    return False


def _is_tap_draw(ability: object, effects: Sequence[ConceptNode]) -> bool:
    """An activated ability whose cost includes ``{T}`` and does not use up its
    source (:func:`_costs_its_source`), with a ``Draw`` among ``effects``."""
    cost = getattr(ability, "cost", None)
    return (
        any(c.concept == "draw" for c in effects)
        and any(tag_of(leaf) == "Tap" for leaf in iter_cost_leaves(cost))
        and not _costs_its_source(cost)
    )


def _activated_draw(tree: ConceptTree) -> list[Signal]:
    """activated_draw — a tap-to-draw engine (CR 121.1 / 601.2b): an
    ``Activated`` unit with ``Tap`` among its cost leaves and a ``Draw``
    effect (Sensei's Divining Top's ``{T}: Draw``). A cycling activation
    (Archfiend of Ifnir — ``Composite[Mana, Discard]``, no Tap) and a
    tap-for-mana ability (no Draw) stay out, and so does an activation that
    sacrifices or exiles its own source (:func:`_costs_its_source` — the
    Cluestones, Lockets and Chromatic Sphere draw once). A granted
    ``{T}: Draw`` (Hard Cover's and Ocular Halo's enchanted creature has it — a
    ``GrantAbility`` definition, :func:`iter_nested_granted_bodies`) is the
    same engine on the creature it enchants. Scope "you".
    """
    for unit in tree.units:
        if (
            unit.origin == "ability"
            and unit.kind == "Activated"
            and _is_tap_draw(unit.node, unit.effects)
        ):
            return [Signal("activated_draw", "you", "", "", tree.name, "high")]
        for kind, body in iter_nested_granted_bodies(unit.node):
            if (
                kind == "ability"
                and getattr(body, "kind", None) == "Activated"
                and _is_tap_draw(body, list(walk_effect_chain(body)))
            ):
                return [Signal("activated_draw", "you", "", "", tree.name, "high")]
    return []


_TOPDECK_SELECTION_TARGET_TAGS: frozenset[str] = frozenset(
    {"Dig", "RevealTop", "ExileTop"}
)

# ADR-0038 W4 giant batch — the residual bucket-B text idiom, TWO independent
# per-UNIT conditions (never a single adjacency-bound regex — legacy's own
# C8 owner-tag mechanism works the SAME way: it tags an "exile"/"reveal"
# category effect with ``top:you`` whenever the WHOLE ability's raw contains
# a top-of-library phrase ANYWHERE, not necessarily next to the triggering
# verb — Doomsday's "exile the rest" gets ``top:you`` from a LATER, separate
# sentence "Put the chosen cards on top of your library"):
#
# (1) a SELECTION-shaped verb (exile / reveal / look at / manifest — CR
#     701.13a/701.20a/401.5/701.40) appears anywhere in the unit's own text;
# (2) a top-of-library phrase (:data:`_TOPDECK_SELECTION_TOP_RX`) appears
#     anywhere in the SAME unit's text, self-referential ("your"/"THIS
#     card's" library, never "their"/"target opponent's").
#
# Both required, gating out a bare "put ... on top of your library" alone
# with NO selection verb anywhere in the ability (Aminatou, the
# Fateshifter's "+1: Draw a card, then put a card from your hand on top of
# your library" — a pure topdeck_STACK tuck, CR 401.4, never a look/reveal/
# exile). "put" itself is deliberately NOT a selection verb — Winter,
# Cynical Opportunist's plain "mill three cards" trigger has neither "top"
# nor "library" in its OWN unit text at all (its Delirium ability's "exile
# ... graveyard ... put a permanent card from among them onto the
# battlefield" carries the verb but no top-of-library phrase), so it stays
# correctly excluded under this same two-condition gate — closing the
# deleted SWEEP mirror's context-blind false-positive class without any
# extra bookkeeping.
_TOPDECK_SELECTION_VERB_RX = re.compile(
    r"\b(?:exile|exiles|reveal|reveals|look at|looks at|manifest|manifests)\b",
    re.IGNORECASE,
)
_TOPDECK_SELECTION_TOP_RX = re.compile(
    r"\btop\b[^.]{0,20}\bof your library\b|\bfrom the top of your library\b",
    re.IGNORECASE,
)


# ``_TOPDECK_OTHER_ZONE`` (reused verbatim from supplement.py) has no "each
# player's library" alternative — a corpus-only gap this session found (its
# consumers all pre-date the symmetric-reveal cross-open cluster): Etali,
# Primal Storm / Pako, Arcane Retriever / Share the Spoils all read "exile
# the top card of EACH PLAYER's library", a symmetric multi-library effect,
# not the controller's own curation. LOCAL supplement (not a mutation of the
# shared constant — other reusers of ``_TOPDECK_OTHER_ZONE`` stay untouched).
_TOPDECK_EACH_PLAYER_ZONE = re.compile(
    r"\beach player'?s? (?:library|hand)\b", re.IGNORECASE
)


def _topdeck_owner_ok(text: str) -> bool:
    """True unless the unit's own text names a DIFFERENT player's library
    (``_TOPDECK_OTHER_ZONE``, plus the local ``_TOPDECK_EACH_PLAYER_ZONE``
    supplement) without also naming the controller's own
    (``_TOPDECK_YOUR_LIBRARY`` takes precedence — mirrors
    ``supplement._top_library_owner``'s ordering, CR 401.1). Reused verbatim
    single-source: phase's ``Dig``/``RevealTop``/``ExileTop`` ``player``
    field names who PERFORMS the look, never whose library it is (Gonti's
    ``Dig(player=Controller)`` digs a TARGETED OPPONENT's library — the
    node alone can't tell; the raw still can)."""
    if _TOPDECK_YOUR_LIBRARY.search(text):
        return True
    return not (
        _TOPDECK_OTHER_ZONE.search(text) or _TOPDECK_EACH_PLAYER_ZONE.search(text)
    )


def _topdeck_selection(tree: ConceptTree) -> list[Signal]:
    """topdeck_selection — OWN-library top curation (CR 701.22a scry /
    701.25a surveil / 701.20a reveal / 701.13a exile / 701.17 mill / 701.40
    manifest / 401.1 library-zone ownership / 401.5 "look at the top card
    of your library" statics). Deep-walked (:func:`iter_typed_nodes`
    recurses into a GRANTED ability's own ``.definition`` sub-tree for free
    — Oracle's Insight's enchant-granted Scry, Tocasia's granted Surveil,
    Candlestick's granted attack-trigger Surveil):

    * ``Scry`` / ``Surveil`` — always self (CR 701.22a/701.25a name no
      other-player variant, zero owner ambiguity).
    * ``Dig`` whose ``player`` is Controller and whose destination is NOT
      the battlefield (Sensei's Divining Top — a dig-to-battlefield is the
      cheat/ramp put, a different lane), ``RevealTop`` whose ``player`` is
      Controller (vetoing a SAME-unit ``SearchLibrary`` sibling — phase
      mislabels a tutor's found-card reveal as ``RevealTop(Controller)``,
      CR 701.23a search vs 701.20a reveal), and ``ExileTop`` whose
      ``player`` is Controller (Abbot of Keral Keep's impulse-draw exile,
      CR 701.13a). All three additionally gate on :func:`_topdeck_owner_ok`
      — the node's ``player`` field names who PERFORMS the dig/reveal/
      exile, never whose LIBRARY it targets (CR 401.1), so a raw-text
      owner check is load-bearing (Gonti, Lord of Luxury digs a TARGET
      OPPONENT's library with ``player=Controller``; Selvala's "each
      player reveals the top card of THEIR library" is symmetric, not a
      your-library curation build; Etali, Primal Storm / Pako, Arcane
      Retriever's "top card of EACH PLAYER's library" is the same
      symmetric shape under different wording, closed by the local
      :data:`_TOPDECK_EACH_PLAYER_ZONE` supplement).
    * ``RevealUntil`` / ``ExileFromTopUntil`` (CR 701.20a reveal / 701.13a
      exile, the "until" dig idiom) whose digger
      (:func:`reveal_until_player`) resolves "you" (Hermit Druid's
      own-library dig; Demonlord Belzenlok's exile-side sibling).
    * a static ability whose ``mode`` is ``MayLookAtTopOfLibrary`` ("You may
      look at the top card of your library any time" — Vizier of the
      Menagerie, One with the Multiverse, Korlessa, The Fourth Doctor,
      Bolas's Citadel, Elsha of the Infinite), controller-gated (CR 401.5,
      "some effects ... say that a player may look at the top card of
      their library").
    * **mill-then-cheat-to-battlefield** (CR 701.17 mill + 401.1 library
      zone) — a ``Mill`` effect co-occurring (same unit) with a
      ``ChangeZone`` to Battlefield whose target is a
      ``TrackedSet``/``TrackedSetFiltered`` back-reference re-consuming the
      milled group (Eivor, Wolf-Kissed; Rampant Frogantua; Mole Module;
      Bind to Life — "mill N, put a card from among them onto the
      battlefield"). The Battlefield-destination gate is load-bearing, not
      cosmetic — mirrors the deleted SWEEP regex's own literal "...onto the
      battlefield" tail: the ~50-card "mill N, put a card from among them
      INTO YOUR HAND" cantrip family (Ravenous Gigamole, Ainok Wayfarer,
      Cache Grab, …) is corpus-verified to NOT fire in legacy at all (a
      genuine mill-to-hand card-advantage engine is not topdeck curation
      per legacy's own boundary) — gating on Battlefield keeps that whole
      family correctly excluded. A bare mill with no re-consumption
      (Stitcher's Supplier) does NOT fire either way — the back-reference
      is the anchor, mirroring the ``topdeck_stack`` precedent's own
      TrackedSet disambiguation one level up.
    * bucket-B text idiom (last resort, arms above found nothing) — TWO
      independent conditions over the UNIT's joined text (every reachable
      node's own ``description`` plus every modal's ``mode_descriptions``,
      so a straddling Ao-the-Dawn-Sky-style modal branch or a
      Doomsday-style multi-sentence ability still joins): a SELECTION verb
      (:data:`_TOPDECK_SELECTION_VERB_RX` — exile/reveal/look at/manifest,
      CR 701.13a/701.20a/401.5/701.40) present ANYWHERE, and a
      top-of-library phrase (:data:`_TOPDECK_SELECTION_TOP_RX`) present
      ANYWHERE, in the SAME unit — mirroring legacy's own C8 owner-tag
      mechanism, which tags an exile/reveal-category effect with
      ``top:you`` off the WHOLE ability's raw text, not just the clause
      touching that specific effect (Doomsday's "exile the rest" effect
      gets ``top:you`` from a LATER, separate sentence "Put the chosen
      cards on top of your library"). Closes the residual tail phase's
      static/effect parser drops into an ``Unimplemented`` (Ao, the Dawn
      Sky's modal branch, read off the PARENT ``S_modal.mode_descriptions``
      when the per-mode-ability ``description`` is bare ``None`` —
      Silverback Elder; Aladdin's Lamp's replace-a-draw dig; Scion of
      Halaster's granted replacement-effect clause), a whole "manifest the
      top card of your library" family phase's static parser never
      structures at all (CR 701.40 — Primordial Mist, Omarthis, Ugin's
      Mastery, Temur War Shaman, Whisperwood Elemental, Mastery of the
      Unseen, Soul Summons, Qarsi High Priest, Sultai Emissary, Fierce
      Invocation, Arashin War Beast, Formless Nurturing, Wildcall, Ethereal
      Ambush, Soul-Strike Technique, Guardian of the Forgotten, Cryptic
      Pursuit), an "exile the top card(s) of your library: <effect>"
      activated-cost family phase folds into a bare ``Unimplemented`` cost
      (Royal Herbalist, Seasoned Tactician, Storm Elemental, Thought Lash,
      Phyrexian Devourer, Whirling Catapult, Arc-Slogger), AND the raw-bleed
      class (Doomsday, Mirror of Fate, Once and Future, Stillness in
      Motion, Paramecia Coloniex, Flitting Guerrilla — a graveyard-sourced
      "put ... on top of your library" clause co-occurring with an "exile"
      clause in the SAME multi-effect ability; CR 401.4 makes this
      topdeck_STACK's own territory when read narrowly, but legacy's real
      corpus behavior treats the whole ability as one curation unit, and a
      Doomsday pile is exactly the kind of top-of-library build-around
      this key exists to catch). The two-condition (never single-regex)
      design is what keeps Aminatou, the Fateshifter's "+1: Draw a card,
      then put a card from your hand on top of your library" OUT — no
      selection verb anywhere in that ability at all, a pure tuck, CR
      401.4.

    ADR-0038 W4 giant batch: corpus re-measure live_only 440 -> 4, all four
    ADJUDICATED SHEDS (genuine legacy ``old_ir_for`` false positives, never
    chased): Arjun, the Shifting Flame / Mindmoil's "put the cards in your
    hand on the BOTTOM of your library ... then draw" wheel effect
    mis-classifies as the retired ``project.py`` pipeline's
    ``topdeck_select`` category — bottom-of-library, not top ("bottom"
    never matches :data:`_TOPDECK_SELECTION_TOP_RX`'s literal "top"), a
    genuine scope/category bug (the same class ``lifegain_makers`` found
    and excluded); Winter, Cynical Opportunist's plain "mill three cards"
    trigger has neither "top" nor "library" anywhere in its OWN unit text
    (its separate Delirium ability's "exile ... graveyard ... put a
    permanent card from among them onto the battlefield" carries the verb
    but no top-of-library phrase at all — "graveyard", never "library") —
    it fires in legacy only because the deleted ``TOPDECK_SELECTION_REGEX``
    SWEEP mirror's context-blind fourth alternative (``put [^.]*from among
    them onto the battlefield``) matches that wholly UNRELATED clause,
    where "them" is graveyard-exiled cards, never milled library cards;
    Ecological Appreciation's tutor-and-reveal effect ("Search your library
    and graveyard for ... reveal them ...") gets a stray
    ``from:top``/``top:you`` zone tag from the SAME retired pipeline's
    ``reveal``-category default, even though nothing in its text says "top"
    at all — a genuine legacy zone-derivation bug, not a real
    top-of-library curation instance.
    Scope "you".
    """
    for unit in tree.units:
        has_search = any(tag_of(c.node) == "SearchLibrary" for c in unit.effects)
        nodes = list(iter_typed_nodes(unit.node))
        tags_here = {tag_of(n) for n in nodes}
        unit_text = _REMINDER_RX.sub(" ", getattr(unit.node, "description", None) or "")
        # Phase v0.104.0 fails closed on an intervening-if scry ("if it didn't
        # die, scry 1 …" — Taeko, the Patient Avalanche) and parks it as a
        # residue the ``scry`` token recovers; a scry is its scrier's own
        # library, so another player's alone ("and they scry 2" — Ingenious
        # Mastery) curates nothing of yours; "you and each opponent who voted
        # … may scry 2" (Model of Unity) is yours too.
        if any(
            c.recovered_by == "scry" and OTHER_PLAYER not in c.reading
            for c in unit.effects
        ):
            return [Signal("topdeck_selection", "you", "", "", tree.name, "high")]
        for n in nodes:
            t = tag_of(n)
            if t in ("Scry", "Surveil"):
                return [Signal("topdeck_selection", "you", "", "", tree.name, "high")]
            if t in _TOPDECK_SELECTION_TARGET_TAGS:
                player = tag_of(getattr(n, "player", None))
                if player != "Controller":
                    continue
                if t == "Dig" and getattr(n, "destination", None) == "Battlefield":
                    continue
                if t == "RevealTop" and has_search:
                    continue
                if not _topdeck_owner_ok(unit_text):
                    continue
                return [Signal("topdeck_selection", "you", "", "", tree.name, "high")]
        for c in unit.effect_concepts("reveal_until"):
            if reveal_until_player(c.node) == "you":
                return [
                    Signal("topdeck_selection", "you", "", c.raw, tree.name, "high")
                ]
        if unit.origin == "static" and (
            getattr(unit.node, "mode", None) == "MayLookAtTopOfLibrary"
        ):
            aff = getattr(unit.node, "affected", None)
            if getattr(aff, "controller", None) in ("You", None):
                return [Signal("topdeck_selection", "you", "", "", tree.name, "high")]
        if "Mill" in tags_here and any(
            tag_of(n) == "ChangeZone"
            and getattr(n, "destination", None) == "Battlefield"
            and tag_of(getattr(n, "target", None))
            in ("TrackedSet", "TrackedSetFiltered")
            for n in nodes
        ):
            return [Signal("topdeck_selection", "you", "", "", tree.name, "high")]
        # Bucket-B: the joined text of every node's own ``description`` PLUS
        # every modal's ``mode_descriptions`` (a per-mode text sometimes
        # lives on the PARENT ``S_modal`` rather than each
        # ``mode_abilities[i].description`` — Silverback Elder's "Look at
        # the top five cards of your library..." mode carries a bare
        # ``None`` per-mode description; the modal's own list is the only
        # place the text survives). Joined, not scanned per-node, so the
        # two conditions can straddle sibling clauses within one ability
        # (Doomsday's "exile the rest" + a LATER "Put the chosen cards on
        # top of your library" sentence — the exact cross-clause reach
        # legacy's own whole-ability-raw C8 tag has).
        parts = [unit_text]
        for n in nodes:
            d = getattr(n, "description", None)
            if d:
                parts.append(_REMINDER_RX.sub(" ", d))
            for mdesc in getattr(n, "mode_descriptions", None) or ():
                parts.append(_REMINDER_RX.sub(" ", mdesc))
        corpus = " ".join(parts)
        if _TOPDECK_SELECTION_VERB_RX.search(
            corpus
        ) and _TOPDECK_SELECTION_TOP_RX.search(corpus):
            return [Signal("topdeck_selection", "you", "", "", tree.name, "high")]
    # task #np_roles — the ``synth_topdeck_selection`` bucket-B marker
    # (see :func:`~mtg_utils._analysis.tree_synthesis.
    # _arm_known_token_topdeck_scry`): a known-token zero-unit text-only
    # tree whose fixed text performs a Scry (the Sorcerer Role's granted
    # attack-scry, CR 111.10n; the Shard's sac-for-scry-and-draw) has no
    # ``Scry`` typed node to walk — CR 701.22a scry is always own-library
    # curation, so the marker is owner-unambiguous.
    for c in tree.iter_concepts():
        if c.concept == "synth_topdeck_selection":
            return [Signal("topdeck_selection", "you", "", "", tree.name, "high")]
    return []


#: The keyword actions that are top-of-library selection by name (CR 701.22a
#: scry, 701.25a surveil) — each a ``topdeck_selection`` subject.
_SELECTION_ACTIONS: dict[str, str] = {"Scry": "scry", "Surveil": "surveil"}


def _selection_actions(tree: ConceptTree) -> set[str]:
    """The named selection actions the card performs (:data:`_SELECTION_ACTIONS`),
    granted ones included (Oracle's Insight's enchant-granted scry): a ``Scry`` /
    ``Surveil`` node, a scry phase parks as a residue (Taeko, the Patient
    Avalanche), or the known-token scry marker (the Sorcerer Role)."""
    found: set[str] = set()
    for unit in tree.units:
        for n in iter_typed_nodes(unit.node):
            if (action := _SELECTION_ACTIONS.get(tag_of(n) or "")) is not None:
                found.add(action)
        if any(
            c.recovered_by == "scry" and OTHER_PLAYER not in c.reading
            for c in unit.effects
        ):
            found.add("scry")
    if any(c.concept == "synth_topdeck_selection" for c in tree.iter_concepts()):
        found.add("scry")
    return found


def _topdeck_selection_actions(tree: ConceptTree) -> list[Signal]:
    """One ``topdeck_selection`` subject per named selection action a
    :func:`_topdeck_selection` card performs — ``scry`` / ``surveil``
    (:func:`_selection_actions`) — beside the bare ident, so a scry / surveil
    payoff's serve (``scry_surveil_matters``) reads the cards that scry or
    surveil apart from look-at-the-top selection (Ponder, Sensei's Divining
    Top's dig)."""
    actions = _selection_actions(tree)
    if not actions or not _topdeck_selection(tree):
        return []
    return [
        Signal("topdeck_selection", "you", action, "", tree.name, "high")
        for action in sorted(actions)
    ]


_TOPDECK_STACK_SWEEP_RE = re.compile(TOPDECK_STACK_SWEEP_REGEX, re.IGNORECASE)


def _topdeck_stack(tree: ConceptTree) -> list[Signal]:
    """topdeck_stack — stack the top of YOUR library (CR 401.4): a
    ``PutAtLibraryPosition`` whose ``position`` is ``Top`` (Brainstorm's
    hand-to-top; Sensei's Divining Top's SelfRef top) or the
    ``PutOnTopOrBottom`` choice form, over YOUR object (filter controller
    You / ``SelfRef``). The position gate keeps the ``NthFromTop``
    precise-insertion removal (Chronostutter) and the ``Bottom`` cleanup
    (Aethermage's Touch) out.

    ADR-0038 W3 batch 4 (draw-etb-tokens cluster), two widening arms,
    corpus-verified card-by-card against ``old_ir_for`` (never assumed):

    * **Nested-grant descent** (mechanism b — the ``_GRANT_ABILITY_MOD_TAGS``
      ``.definition`` precedent the grant scan of
      :func:`mana_and_wipes._pump_scaling_lanes` already establishes): a
      ``GrantAbility``/``GrantTrigger``/``GrantStaticAbility``
      modification's OWN ``.definition`` sub-tree is scanned for a nested
      ``PutAtLibraryPosition``/``PutOnTopOrBottom`` (Scion of Halaster's
      Background grants Commander creatures a "look at the top two, one to
      graveyard, other back on top" replacement — the put node lives under
      ``GrantAbility.definition.sub_ability``). Deliberately NOT a blanket
      ``iter_typed_nodes(unit.node)`` descent: that ALSO reaches a modal
      ``RollDie`` result's own put-on-top branch (Loathsome Troll's
      graveyard-recursion die-roll outcome), which legacy's project.py never
      walks for this concept — corpus-verified as a genuine crosswalk-only
      over-fire when tried, reverted.
    * **Back-reference widening + self-anchor confirmation**: a
      ``ParentTarget``/``TrackedSet``/``ExiledBySource``/controller-less
      ``Or`` target is accepted when the OWNING ability's own clause text
      (falling back to the whole-card oracle on a single-ability card) names
      the self anchor via :func:`_topdeck_stack_self` — the legacy
      ``supplement._recover_topdeck_stack_self`` idiom, reused verbatim. This
      is the SAME disambiguation legacy itself needs: phase's Dig /
      PutAtLibraryPosition carry NO library-OWNER field at all, so a self
      top-stack (Scroll Rack's ``ExiledBySource``; Doomsday's tutor-fed
      ``TrackedSet``; Mirror of Fate's exile-fed ``TrackedSet``; Nael, Avizoa
      Aeronaut / Thassa's Oracle / Slimefoot's Survey's dug ``ParentTarget``;
      Mortuary's dies-trigger ``ParentTarget``; Triumph of Saint Katherine's
      ``ExileTop``-fed ``ParentTarget``) and an opponent-library tuck (Cruel
      Fate, Sealed Fate — "put ... on top of THAT PLAYER's library",
      structurally byte-identical Dig/TrackedSet nodes) are indistinguishable
      without it. A REPLACEMENT-origin unit is excluded from this arm —
      legacy's project.py never walks ``card.replacements`` for this concept
      at all (Library of Leng's discard-to-top replacement carries no
      topdeck_stack Effect in ``old_ir_for``, verified), so admitting it here
      would be a beyond-legacy claim this batch does not adjudicate. CR
      401.4 vests the effect in whoever the ability names as the library's
      owner, never the digger.

    An idiom with NO topdeck_stack node at all — a "put a card from your
    hand on top of your library" ACTIVATION COST (Leashling, Penance, Hidden
    Retreat) or a modal reveal-then-place ``Dig`` phase doesn't fully
    structure (Munda, Ambush Leader's Rally; Diabolic Vision) — needs the
    legacy kept-mirror itself: ``_sweep_detectors.TOPDECK_STACK_SWEEP_REGEX``
    run FLAT over the reminder-stripped whole-card oracle (card-level, not
    unit/node-gated — the SAME scope legacy's own mirror runs at), reused
    single-source. Deliberately the NARROW sweep, not the broad self-anchor:
    the self-anchor scan would ALSO over-admit a "look at N, may put one
    back on top" selection idiom with no put node at all (Telling Time,
    Silhana Wayfinder, Sage of Days, Gurmag Nightwatch, Devourer of Destiny,
    Fertile Thicket, Planar Atlas, Gutless Plunderer — all corpus-verified
    to carry NO topdeck_stack Effect in ``old_ir_for``; that idiom is
    topdeck_selection's territory, not topdeck_stack's). Scope "you".

    a tutor to the top — "search your library for a card,
    then shuffle and put that card on top" (Vampiric Tutor, Worldly Tutor) —
    names its card ``Any``; it stacks when the unit searches your own library
    (:func:`~mtg_utils._card_ir.crosswalk.unit_is_self_tutor`). Each
    structural stack also emits the
    stacked card's origin as a subject (:func:`_stacked_card_origin` —
    ``graveyard`` / ``hand`` / ``library`` / ``exile`` / ``battlefield``)
    beside the bare ident, so a serve can read real stacking apart from the
    play-from-the-top cross-open (Future Sight, Bolas's Citadel), which
    ``signals.py`` emits with no subject: a cheat-from-top commander (Hans
    Eriksson) wants a bomb stacked from the graveyard, hand or library.
    """
    origins: set[str] = set()
    for unit in tree.units:
        if unit.origin == "replacement":
            continue
        put_nodes = [c.node for c in unit.effect_concepts("put_library_position")]
        for n in iter_typed_nodes(unit.node):
            if tag_of(n) not in _GRANT_ABILITY_MOD_TAGS:
                continue
            d = getattr(n, "definition", None)
            if d is None:
                continue
            put_nodes += [
                m
                for m in iter_typed_nodes(d)
                if tag_of(m) in ("PutAtLibraryPosition", "PutOnTopOrBottom")
            ]

        def self_anchor(unit: AbilityUnit = unit) -> bool:
            text = getattr(unit.node, "description", None) or tree.oracle or ""
            return _topdeck_stack_self(text)

        for node in put_nodes:
            if tag_of(node) == "PutAtLibraryPosition" and (
                tag_of(getattr(node, "position", None)) != "Top"
            ):
                continue
            tgt = getattr(node, "target", None)
            ttag = tag_of(tgt)
            if (
                ttag == "SelfRef"
                or filter_controller(tgt) == "You"
                or (
                    ttag
                    in (
                        "ParentTarget",
                        "TrackedSet",
                        "ExiledBySource",
                        "Or",
                    )
                    and self_anchor()
                )
                or (ttag == "Any" and unit_is_self_tutor(unit) is True)
            ):
                origins.add(_stacked_card_origin(unit, tgt))
                continue
            # Cards a mill of your library put into your graveyard (CR
            # 701.17a), put back on top: your library, stacked from your
            # graveyard ("mill four cards, then you may put a creature or land
            # card from among the milled cards on top of your library" —
            # Lluwen, Imperfect Naturalist).
            mill = milled_set(unit.node, node)
            if mill is not None and mill_reaches_you(unit, mill):
                origins.update(
                    zone.lower() for zone in zone_change_origins(node, unit.node)
                )
        # A "put a card from your hand on top of your library" COST (Leashling,
        # Penance, Hidden Retreat) is an ``EffectCost`` leaf around the put.
        for leaf, _how in controller_paid_cost_leaves(unit):
            put = getattr(leaf, "effect", None)
            put_tgt = getattr(put, "target", None)
            if (
                tag_of(put) == "PutAtLibraryPosition"
                and tag_of(getattr(put, "position", None)) == "Top"
                and filter_controller(put_tgt) == "You"
            ):
                origins.add(_stacked_card_origin(unit, put_tgt))
    if origins:
        return [
            Signal("topdeck_stack", "you", subject, "", tree.name, "high")
            for subject in ("", *sorted(origins - {""}))
        ]

    # Legacy kept-mirror, reused verbatim (CARD-level, not unit/node-gated —
    # mirrors the deleted ``_signals_ir``'s own ``TOPDECK_STACK_SWEEP_REGEX`` producer
    # exactly, run flat over the reminder-stripped whole-card oracle):
    # recovers the two idioms phase drops structurally with no residue at
    # all — a "put a card from your hand on top of your library" ACTIVATION
    # COST (Leashling, Penance, Hidden Retreat: no Dig/put node whatsoever)
    # and a modal reveal-then-place ``Dig`` with no separate put node
    # (Munda, Ambush Leader's Rally).
    stripped = re.sub(r"\([^)]*\)", " ", tree.oracle or "")
    if _TOPDECK_STACK_SWEEP_RE.search(stripped):
        out = [Signal("topdeck_stack", "you", "", "", tree.name, "high")]
        # The modal reveal-then-place dig puts the rest of what it looked at back
        # on top (Diabolic Vision, Munda): those cards come from the library.
        if any(
            tag_of(c.node) == "Dig"
            and getattr(c.node, "rest_destination", None) == "Library"
            for unit in tree.units
            for c in unit.effects
        ):
            out.append(Signal("topdeck_stack", "you", "library", "", tree.name, "high"))
        return out
    return []


#: Effects that look through your library: a card they leave for a later "put
#: it on top" comes from the library.
_LIBRARY_LOOK_TAGS: frozenset[str] = frozenset(
    {"SearchLibrary", "Dig", "RevealTop", "RevealUntil"}
)


def _stacked_card_origin(unit: AbilityUnit, tgt: object) -> str:
    """Where the card a top-of-library put takes comes from — the
    ``topdeck_stack`` subject: ``graveyard`` (Reclaim, Academy Ruins, Mystic
    Sanctuary), ``hand`` (Brainstorm, Leashling's cost), ``library`` (a tutor to
    the top — Vampiric Tutor — or a dig that puts its pick back on top — Cream of
    the Crop), ``exile`` (Scroll Rack, Triumph of Saint Katherine) or
    ``battlefield`` (Sensei's Divining Top putting itself back, Civic
    Guildmage's tuck). The card's own zone for a self-put (:func:`_bounce_origin`
    — Loathsome Troll from the graveyard), the filter's ``InZone`` for a typed
    one, a controlled permanent when the filter names no zone; a back-reference
    takes the zone of what the unit looked at or moved first. ``""`` when
    nothing says (Mirror of Fate's chosen cards)."""
    ttag = tag_of(tgt)
    if ttag == "SelfRef":
        return _bounce_origin(unit, unit_zones(unit), spell=False).lower()
    zones = set(filter_inzone_zones(tgt))
    if len(zones) == 1:
        return next(iter(zones)).lower()
    if ttag == "Typed" and not zones:
        return "battlefield"
    if ttag == "ExiledBySource":
        return "exile"
    tags = {tag_of(n) for n in iter_typed_nodes(unit.node)}
    if "Mill" in tags:
        return "graveyard"
    if "ExileTop" in tags:
        return "exile"
    if ttag == "Any" or tags & _LIBRARY_LOOK_TAGS:
        return "library"
    if unit.trigger_event == "dies":
        return "graveyard"
    return ""


def _buffs_with_counters(c: ConceptNode) -> bool:
    """A counter placement that can be the combat buff: a typed one that raises
    power or toughness (``crosswalk.counter_raises`` — a +1/+1 counter, CR
    122.1a; a -1/-1, stun or charge counter is no buff: Dusk Urchins), or —
    phase v0.104.0 failing closed on a counter clause it can't fully parse
    (Cait, Cage Brawler's "if you discarded …" tail, Finneas's "that's a token
    or a Rabbit") and parking it as a residue the ``place_counter`` token
    recovers — one whose clause names a +1/+1 counter (an experience or rad
    counter is no buff)."""
    if not c.recovered_by:
        return raises_with_counters(c)
    # Erithizon's "on target creature of defending player's choice": the
    # opponent aims it (its ruling), so it is no buff you can direct.
    return OTHER_CHOOSER not in c.subject and "+1/+1 counter" in c.subject


# Retired 2026-10-25: ``COMBAT_TRIGGER_BOOST_SWEEP_REGEX``, the mined sweep pattern ("at
# the beginning of combat on your turn … that creature gets +" and attack-trigger pumps)
# this lane's Card IR read replaced (ADR-0027).
def _combat_trigger_boost(tree: ConceptTree) -> list[Signal]:
    """combat_trigger_boost — combat-keyed pump (CR 508 / 509.3a): a trigger in
    the combat frame (attacks / blocks / attacks-or-blocks / becomes-blocked /
    begin-combat) with a ``pump`` / ``place_counter`` effect in the SAME unit
    that raises something (:func:`pump_raises`; a -1/-1 counter and a shrink
    are no buff: the flanking cards, Fear of Falling) (granularity a) —
    Anafenza's attack counter, Accorder Paladin's Battle-cry ``PumpAll``
    (the keyword expansion the deleted regex missed — checklist #3: the
    keyword tags payoffs, so the structural read wins). The batch-9
    adjudicated fix also reads the fully-typed ``AddPower``/``AddToughness``
    mod sites a ``GenericEffect`` confers ("target artifact creature you
    control gets +2/+2 and gains indestructible" — Aethershield Artificer:
    the pump is a nested static modification, not a ``Pump`` effect; the
    overlay surfaces it as a static-role ``pump`` concept in the SAME unit),
    and a counted one the same way ("it gets +1/+1 for each card type among
    cards in your graveyard" — Ursine Monstrosity's ``AddDynamicPower``).
    ``deals_damage`` is DELIBERATELY excluded so Renown / self_counter_grow
    shapes (Skirk Commando) never over-fire. A creature that boosts itself in
    combat counts (bushido, Chub Toad: it carries ``self_boost`` beside this);
    a buff only an opponent's creature gets doesn't (Flailing Drake's "that
    creature", the one in combat with it — ``crosswalk.boost_recipient``).
    Earthbend's counters are none (``crosswalk.earthbend_effects``: Avatar
    Kyoshi, Earthbender). Scope "you".
    """
    for unit in tree.units:
        ev = unit.trigger_event
        combat = ev in _COMBAT_TRIGGER_BOOST_EVENTS or (
            ev == "phase" and trigger_phase(unit.node) == "BeginCombat"
        )
        if not combat:
            continue
        # A buff raises power or toughness, as an effect or as a static grant;
        # earthbend's counters on the land it animates are no combat boost
        # (Dan's ruling, 2026-11-27: earthbend is its own thing).
        earthbend = earthbend_effects(unit)
        effect_buff = any(
            id(c.node) not in earthbend
            and (
                (c.concept == "pump" and pump_raises(c.node))
                or (c.concept == "place_counter" and _buffs_with_counters(c))
                or feeds_own_static(unit, tree, c)
            )
            and (c.recovered_by or boost_recipient(unit, c) != "opponents")
            for c in unit.effects
        )
        static_buff = any(c.concept == "pump" for c in unit.statics) and any(
            max(pt_mod_signs(d)) > 0 for d in unit.static_defs()
        )
        if effect_buff or static_buff:
            return [Signal("combat_trigger_boost", "you", "", "", tree.name, "high")]
    return []


def _land_sacrifice_matters(tree: ConceptTree) -> list[Signal]:
    """land_sacrifice_matters — the lands-to-graveyard PAYOFF (CR 701.21a /
    603.6c): a dies / leaves / sacrificed trigger whose watched OBJECT is a
    Land you control (The Gitrog Monster's ``ChangesZoneAll`` → Graveyard
    land watcher — the mass mode joins via the §0.2 derivation). Gate #6:
    subject controller you (an opponent-land watcher is not your payoff); a
    land-ETB watcher is the landfall lane. The you-sacrifice-a-land OUTLET
    (Gitrog's upkeep unit) is the already-ported ``land_sacrifice_makers`` —
    keys disjoint. Scope "you".
    """
    for unit in tree.units:
        if unit.trigger_event not in _LAND_SAC_EVENTS and not (
            # "put into your graveyard from anywhere" (Gitrog, Titania): a
            # graveyard arrival, not a death (CR 603.6c), fed by the same sacrifice.
            unit.trigger_event == "changes_zone"
            and getattr(unit.node, "destination", None) == "Graveyard"
        ):
            continue
        if "Land" not in trigger_subject(unit.node):
            continue
        if trigger_subject_scope(unit.node) != "you":
            continue
        return [Signal("land_sacrifice_matters", "you", "", "", tree.name, "high")]
    return []


# ADR-0038 W5 tails — the gap-marker text-fallback anchor for the
# "you/an opponent own(s) a card in exile" self-condition (Howling Galefang
# / Warden of the Beyond / Dreadlight Monstrosity — see the arm below).
_EXILE_OWNS_COND_TEXT_RX = re.compile(r"owns? a card in exile")


def _exile_matters_time_counter_reuse(filt: object) -> bool:
    """Whether a ``Typed`` filter's OWN ``Counters`` property names the
    "time" counter kind — the Suspend-mechanic-reuse tell (CR 702.62a) the
    exile_matters lane excludes corpus-wide (Timecrafting / Shivan
    Sand-Mage / Fury Charm / Timebender / Clockspinning / Rose Tyler / Amy
    Pond all structure a suspended card as "InZone: Exile" + "Counters:
    time" the SAME way a genuine exiled-with-counter pile does)."""
    if tag_of(filt) != "Typed":
        return False
    for prop in getattr(filt, "properties", None) or []:
        if tag_of(prop) != "Counters":
            continue
        kind_node = getattr(prop, "counters", None)
        if getattr(kind_node, "data", None) == "time":
            return True
    return False


def _has_suspend_keyword_property(node: object) -> bool:
    """Whether NODE's own subtree carries a ``HasKeywordKind(value='Suspend')``
    property — the STRUCTURAL Suspend tell (CR 702.62a), distinct from the
    "time" counter KIND proxy :func:`_exile_matters_time_counter_reuse` reads.
    ADR-0039 W7 (2026-07-12): Shivan Sand-Mage / Fury Charm / Timebender /
    Timecrafting's ``RemoveCounter`` targets are an ``Or[Typed(Battlefield),
    Typed(Exile + HasKeywordKind='Suspend' + Counters='time')]`` — the Suspend
    keyword property is what actually marks the reused mechanic, not the
    counter's name. Alaundo the Seer's own "remove a time counter from each
    other card you own in exile" RemoveCounter target is a bare
    ``Typed(Another, Owned, InZone=Exile)`` with NO ``HasKeywordKind`` branch
    at all (a home-brewed counter mechanic that merely reuses the "time"
    counter's flavor name, not CR 702.62a Suspend) — corpus-verified this
    session: of every commander-legal ``RemoveCounter{counter_type=time}``
    node whose target reaches the exile zone, Alaundo is the ONLY one
    without this property (2026-07 census, 5 hits total)."""
    for n in iter_typed_nodes(node):
        if tag_of(n) == "HasKeywordKind" and getattr(n, "value", None) == "Suspend":
            return True
    return False


def _exile_ability_chain_effects(unit_node: object) -> list[object]:
    """Every step's OWN ``effect`` in a ``S_abilities``/``S_triggers``
    ability's ``sub_ability`` linked list, in EXECUTION order (trigger units
    wrap their first step under ``execute``)."""
    out: list[object] = []
    cur = getattr(unit_node, "execute", None) or unit_node
    while cur is not None:
        eff = getattr(cur, "effect", None)
        if eff is not None:
            out.append(eff)
        cur = getattr(cur, "sub_ability", None)
    return out


def _exile_then_tracked_set_size(unit_node: object) -> bool:
    """True once a LATER chain step (after an earlier step exiled cards —
    ``ChangeZone{destination: Exile}``) carries a bare ``TrackedSetSize`` qty
    — Rysorian Badger's "exile up to two target creature cards ... you gain
    1 life for each card exiled this way" (``GainLife`` amount=
    ``TrackedSetSize()`` as the VERY NEXT chain step, no ``caused_by`` filter
    the way :func:`FilteredTrackedSetSize` cards carry it). ORDER-SENSITIVE:
    Revival Experiment's superficially similar shape ("return ... you lose 3
    life for each card returned this way. Exile ~.") reverses the order — the
    ``TrackedSetSize`` counts an EARLIER return-from-graveyard step, and the
    self-exile ``ChangeZone(SelfRef)`` is a LATER, unrelated one-shot
    housekeeping step (consuming the spell itself, not building an exile
    pile) — so walking in execution order and gating the TrackedSetSize scan
    on "exile already seen" correctly excludes it. 2026-07 corpus census:
    of every commander-legal unit carrying a bare ``TrackedSetSize`` node,
    exactly 2 also carry an exile ``ChangeZone`` anywhere in the same unit
    (Rysorian Badger, Revival Experiment) — this order check is what
    separates them. CR 406.1/601.2c ("this way" scaling)."""
    seen_exile = False
    for eff in _exile_ability_chain_effects(unit_node):
        if seen_exile and any(
            tag_of(n) == "TrackedSetSize" for n in iter_typed_nodes(eff)
        ):
            return True
        if tag_of(eff) == "ChangeZone" and getattr(eff, "destination", None) == "Exile":
            seen_exile = True
    return False


def _exile_matters(tree: ConceptTree) -> list[Signal]:
    """exile_matters — exile-as-resource payoff (CR 406.1): a trigger
    watching cards LAND in exile (``ChangesZone`` destination Exile) whose
    watched object is NOT the card itself (Ketramose's "whenever one or more
    cards leave the battlefield and/or graveyards … [to] exile"). The
    ``SelfRef`` gate keeps the suspend/foretell/blink SELF-state watcher
    (God-Eternal Bontu's "when this is exiled" shuffle-in) out — the live
    #24b boundary (CR 702.62a analog); the ``AttachedTo`` gate keeps the
    enchanted-object recursion Aura (Kaya's Ghostform — insurance on ONE
    object, not exile-as-resource) out. A dig-and-cast engine with no
    exile-watcher trigger (Aetherworks Marvel) never fires. Scope "you".
    """
    for unit in tree.units:
        if unit.origin != "trigger":
            continue
        if change_zone_dirs(unit.node)[1] != "Exile":
            continue
        if tag_of(getattr(unit.node, "valid_card", None)) in ("SelfRef", "AttachedTo"):
            continue
        return [Signal("exile_matters", "you", "", "", tree.name, "high")]
    # recall-completion b2 (ADR-0034): the STRUCTURAL in:exile count-operand / P/T
    # scaler — an effect whose VALUE counts cards STANDING in exile as a resource: a
    # count-operand filter carrying ``InZone Exile`` (Kaya, Orzhov Usurper) or a
    # ``ZoneCardCount`` over the exile zone in the amount/count/value subtree (Beacon
    # Bolt, Ral, Izzet Viceroy — a P/T / X scaler). Distinct from ``to:exile`` removal
    # / ``from:exile`` cast / opponent GY-hate (those read the effect's ChangeZone /
    # target, never a count operand — so no re-conflation of the sibling exile lanes).
    # The old IR reads ``"in:exile" in e.zones``; this reads the count STRUCTURALLY
    # (ADR-0035 prefer-structural). CR 406.1.
    for unit in tree.units:
        for c in unit.effects:
            if c.role == "cost":
                continue
            cof = count_operand_filter(c.node)
            if cof is not None and "Exile" in filter_named_zones(cof):
                return [Signal("exile_matters", "you", "", c.raw, tree.name, "high")]
            for fld in ("amount", "count", "value"):
                sub = getattr(c.node, fld, None)
                if sub is not None and any(
                    tag_of(n) == "ZoneCardCount" and getattr(n, "zone", None) == "Exile"
                    for n in iter_typed_nodes(sub)
                ):
                    return [
                        Signal("exile_matters", "you", "", c.raw, tree.name, "high")
                    ]
    # recall-completion b2 (ADR-0034): the CONDITION count-in-exile arm — an ability
    # gated on the NUMBER of cards standing in exile (Ketramose, the New Dawn — "can't
    # attack or block unless there are seven or more cards in exile"): a
    # ``ZoneCardCount`` over the exile zone inside a condition site. Distinct from a
    # suspend / foretell source-in-exile SELF gate (that references the SOURCE's own
    # exile state, never carries a ZoneCardCount). CR 406.1. Ketramose also carries an
    # exile-landing trigger (the arm above), so this is currently subsumed on the
    # corpus; kept for structural completeness matching the IR condition arm (a future
    # count-in-exile card with no trigger stays covered).
    for unit in tree.units:
        for site in iter_condition_sites(unit.node):
            if any(
                tag_of(n) == "ZoneCardCount" and getattr(n, "zone", None) == "Exile"
                for n in iter_typed_nodes(site)
            ):
                return [Signal("exile_matters", "you", "", "", tree.name, "high")]
    # ADR-0038 W3 batch 5 — the STATIC P/T-scaler arm: a characteristic-defining
    # ``SetDynamicPower``/``SetDynamicToughness`` (or any static modification)
    # carries its exile-zone count operand inside ``modifications``, not on an
    # ``amount``/``count``/``value`` field the effect-role loop above reads —
    # static units never populate ``unit.effects`` at all. Two count-operand
    # shapes both count the exile zone: ``ZoneCardCount{zone: Exile}``
    # (Crackling Drake's "total number of instant and sorcery cards you own
    # in exile and in your graveyard") and ``ObjectCount`` over a filter
    # carrying ``InZone{zone: Exile}`` (Cosmogoyf's "number of cards you own
    # in exile" — a plain card-count, not type-restricted). A direct deep
    # scan of the static node's own subtree reaches both. CR 406.1 / 613.4c.
    #
    # ADR-0038 W3 batch 6 widens a THIRD shape: ``ObjectCount`` over a filter
    # carrying ``ExiledBySource`` instead of ``InZone{Exile}`` — Lumbering
    # Battlement's "gets +2/+2 for each card exiled WITH IT" counts its OWN
    # maker-populated pile the same way Gorex's ChooseFromZone arm does, but
    # as a static P/T-scaler rather than a triggered choice.
    for unit in tree.units:
        if unit.origin != "static":
            continue
        if any(
            (tag_of(n) == "ZoneCardCount" and getattr(n, "zone", None) == "Exile")
            or (
                tag_of(n) == "ObjectCount"
                and (
                    "Exile" in filter_named_zones(getattr(n, "filter", None))
                    or any(
                        tag_of(x) == "ExiledBySource"
                        for x in iter_typed_nodes(getattr(n, "filter", None))
                    )
                )
            )
            for n in iter_typed_nodes(unit.node)
        ):
            return [Signal("exile_matters", "you", "", "", tree.name, "high")]
    # ADR-0038 W3 batch 5 — the "exiled with ~" persistent-pile arm: a
    # ``ChooseFromZone{zone: Exile, filter: ExiledBySource}`` (Gorex's
    # "choose a card at random exiled with Gorex") reads directly from the
    # standing exile pile a MAKER put there earlier as a resource. The
    # ``filter`` gate is load-bearing: phase ALSO emits a bare
    # ``ChooseFromZone{zone: Exile, filter: MISSING}`` as an internal staging
    # detail for "look at the top N, separate into piles, choose one" effects
    # (Steam Augury, Gifts Ungiven, Intuition) — the piles sit in exile as an
    # implementation artifact, never named "exile" in the oracle text at all,
    # so a bare zone match massively over-fires (71-card corpus check). CR
    # 406.1.
    for unit in tree.units:
        for c in unit.effects:
            if (
                getattr(c.node, "zone", None) == "Exile"
                and tag_of(c.node) == "ChooseFromZone"
                and tag_of(getattr(c.node, "filter", None)) == "ExiledBySource"
            ):
                return [Signal("exile_matters", "you", "", c.raw, tree.name, "high")]
    # ADR-0038 W3 batch 6 — the "exiled with a [named] counter" persistent-
    # pile arm: a per-card-unique counter kind (Altaïr Ibn-La'Ahad's
    # "memory" counter, Karn Scion of Urza's "silver" counter, Lara Croft's
    # "discovery" counter) tracks a maker-populated exile pile the SAME way
    # Gorex's ``ExiledBySource`` does, but structured as a plain ``Typed``
    # filter carrying BOTH an ``InZone{zone: Exile}`` property AND a
    # ``Counters`` property (of ANY kind) — reached anywhere in the unit's
    # subtree (``CopyTokenOf.source_filter``, a ``ChangeZoneAll.target``
    # filter, etc.), not just a ``ChooseFromZone``. Gated OFF the "time"
    # counter kind specifically: phase structures Suspend's "target
    # permanent or suspended card [with a time counter]" the SAME way
    # (a suspended card IS structurally in exile with a time counter, CR
    # 702.62a) even though the card's OWN oracle text never says "exile" at
    # all (Shivan Sand-Mage, Fury Charm, Timebender, Timecrafting,
    # Clockspinning, Rose Tyler, Amy Pond — every commander-legal "time
    # counter on a suspended card" hit in the 2026-07 corpus census) — that
    # population is the suspend-mechanic's own generic counter manipulation,
    # not an exile-as-resource build-around; excluding it is zero-guess
    # (every non-"time" counter kind in the census names a card-specific
    # exile-pile mechanic). CR 406.1.
    for n in tree.iter_typed():
        if tag_of(n) != "Typed":
            continue
        props = getattr(n, "properties", None) or []
        has_exile = any(
            tag_of(p) == "InZone" and getattr(p, "zone", None) == "Exile" for p in props
        )
        if not has_exile:
            continue
        for p in props:
            if tag_of(p) != "Counters":
                continue
            kind_node = getattr(p, "counters", None)
            kind = getattr(kind_node, "data", None)
            if kind == "time":
                continue  # the Suspend-mechanic reuse — never guess
            return [Signal("exile_matters", "you", "", "", tree.name, "high")]
    # The same pile behind a play-from-exile static (phase v0.133.0 types
    # Tinybones, Bauble Burglar's "play cards you don't own with stash counters
    # on them from exile", which it parked before): the zone is the mode's own.
    for unit in tree.units:
        if unit.origin == "static" and exile_pile_counter_kind(unit.node) not in (
            None,
            "time",
        ):
            return [Signal("exile_matters", "you", "", "", tree.name, "high")]
    # ADR-0038 W3 batch 6 — the RemoveCounter-from-an-exiled-card arm: Mari,
    # the Killing Quill's granted ability ("remove a hit counter from a card
    # that player owns in exile") is a ``RemoveCounter`` whose OWN ``target``
    # filter carries ``InZone{zone: Exile}`` — the counter kind lives on the
    # effect's ``counter_type`` field here, not a filter ``Counters``
    # property, so the persistent-pile arm above (which reads filter
    # properties) misses it; a direct field read closes the gap.
    # ADR-0039 W7 (2026-07-12): the exclusion gate is now the STRUCTURAL
    # Suspend tell (:func:`_has_suspend_keyword_property` — an
    # ``Or``-branch carrying ``HasKeywordKind='Suspend'``), not the
    # ``counter_type == 'time'`` NAME proxy the W3 arm used — the name
    # proxy over-excluded Alaundo the Seer, whose own "remove a time
    # counter from each other card you own in exile" is a home-brewed
    # counter mechanic with NO Suspend keyword property anywhere in its
    # target, not CR 702.62a reuse (see the helper's own docstring for the
    # corpus census that verified this correctly still excludes Shivan
    # Sand-Mage / Fury Charm / Timebender / Timecrafting). CR 406.1.
    for n in tree.iter_typed():
        if tag_of(n) != "RemoveCounter":
            continue
        target = getattr(n, "target", None)
        if _has_suspend_keyword_property(target):
            continue  # the Suspend-mechanic reuse — never guess
        if "Exile" in filter_inzone_zones(target):
            return [Signal("exile_matters", "you", "", "", tree.name, "high")]
    # The same removal parked (phase v0.131.0's ``unparsed_verb_arguments``,
    # token ``remove_counter``): the clause names the exile zone itself ("from
    # each other card you own in exile" — Alaundo the Seer); a suspended card's
    # removal names no zone ("from each suspended card you own").
    for c in tree.iter_concepts():
        if c.recovered_by == "remove_counter" and "Exile" in c.zones:
            return [Signal("exile_matters", "you", "", c.raw, tree.name, "high")]
    # ADR-0039 W7 (2026-07-12) — the order-sensitive "for each card exiled
    # this way" TrackedSetSize arm (:func:`_exile_then_tracked_set_size`):
    # Rysorian Badger's own life-gain scales off a bare ``TrackedSetSize``
    # (no ``caused_by`` filter — distinct from the ``FilteredTrackedSetSize``
    # arm above) chained directly after its own exile step. CR 406.1/601.2c.
    for unit in tree.units:
        if _exile_then_tracked_set_size(unit.node):
            return [Signal("exile_matters", "you", "", "", tree.name, "high")]
    # ADR-0038 W5 tails — the "for each card exiled this way" count arm: a
    # ``FilteredTrackedSetSize`` qty whose ``caused_by`` field is
    # ``'Exiled'`` counts the cards an EARLIER effect in the SAME
    # resolution chain just exiled — the scaling payoff
    # supplement.py's deleted regex intentionally kept as a real
    # exile_matters member (Crypt Incursion's "gain 3 life for each card
    # exiled this way", the March cycle's "costs {2} less to cast for each
    # card exiled this way", Titania's Command / Kaya, Geist Hunter's -6 /
    # Haunting Echoes / Honor the Fallen / Necromancer's Covenant / Grime
    # Gorger / Hour of Eternity / Quintorius Kand / Suffer the Past /
    # Mizzix's Mastery / Heartless Conscription / Reap Intellect).
    # ``caused_by`` also carries Destroyed/Sacrificed/Discarded/Milled for
    # OTHER zone-change payoffs (2026-07 corpus census: 57 Exiled / 30
    # Destroyed / 19 Sacrificed / 13 Discarded / 5 Milled) — gated narrowly
    # to ``'Exiled'``. CR 406.1.
    for n in tree.iter_typed():
        if (
            tag_of(n) == "FilteredTrackedSetSize"
            and getattr(n, "caused_by", None) == "Exiled"
        ):
            return [Signal("exile_matters", "you", "", "", tree.name, "high")]
    # ADR-0038 W5 tails — the "draw a card for each card exiled from your
    # hand this way" arm: the "hate a card name" cycle (The Stone Brain /
    # Unmoored Ego / Lost Legacy / Necromentia / Deadly Cover-Up / The End
    # / Test of Talents) pays its victim off with a bare
    # ``ExiledFromHandThisResolution`` qty — a dedicated node with no
    # fields at all. 2026-07 corpus census: exactly these 7 commander-legal
    # cards, zero false positives. CR 406.1.
    for n in tree.iter_typed():
        if tag_of(n) == "ExiledFromHandThisResolution":
            return [Signal("exile_matters", "you", "", "", tree.name, "high")]
    # ADR-0038 W5 tails — the companion-adjacent "face-up exile" search arm:
    # Karn, the Great Creator's -2 / Coax from the Blind Eternities read a
    # ``SearchOutsideGame`` whose ``source_pool`` is
    # ``SideboardAndFaceUpExile`` — the ONLY ``source_pool`` variant the
    # substrate carries (2026-07 census), so tagging it is zero-guess. CR
    # 406.1.
    for n in tree.iter_typed():
        if (
            tag_of(n) == "SearchOutsideGame"
            and tag_of(getattr(n, "source_pool", None)) == "SideboardAndFaceUpExile"
        ):
            return [Signal("exile_matters", "you", "", "", tree.name, "high")]
    # ADR-0038 W5 tails — the "spells you cast from exile gain keyword X"
    # arm: a STATIC ability whose OWN ``affected`` scope is a Typed filter
    # carrying InZone{Exile} (Wild-Magic Sorcerer's cascade grant, Party
    # Thrasher / Hoarding Broodlord's convoke grant, Rassilon, the War
    # President's conspire grant) restricts a keyword grant to spells CAST
    # FROM the exile zone — a build-around that wants an ongoing exile pile
    # to cast from, not a one-shot cast enabler. 2026-07 census: exactly
    # these 4 commander-legal cards carry this shape. CR 406.1 / 613.4c.
    for unit in tree.units:
        if unit.origin != "static":
            continue
        aff = getattr(unit.node, "affected", None)
        if aff is not None and "Exile" in filter_inzone_zones(aff):
            return [Signal("exile_matters", "you", "", "", tree.name, "high")]
    # ADR-0038 W5 tails — gap-marker text fallback, narrowly scoped (the
    # SAME precedent ``plus_one_matters`` established for Pipsqueak /
    # Skarrgan Hellkite, CR 602.5): three cards' "you/an opponent own(s) a
    # card in exile" self-condition never reaches phase's typed grammar at
    # all. Howling Galefang / Warden of the Beyond decorate as
    # ``Unrecognized(text=…)`` (a raw parse residue); Dreadlight
    # Monstrosity's activation restriction decorates as an EMPTY
    # ``RequiresCondition`` (``data.inner is None``) with no text of its
    # own, so the fallback reads the SAME unit's own ``description`` field
    # instead. A 2026-07 corpus census of "owns? a card in exile" across
    # every commander-legal card found exactly these 3, zero false
    # positives. CR 406.1.
    for unit in tree.units:
        for site in iter_condition_sites(unit.node):
            for cond in _condition_leaves(site):
                ctag = tag_of(cond)
                if ctag == "Unrecognized":
                    text = str(getattr(cond, "text", "") or "")
                    if _EXILE_OWNS_COND_TEXT_RX.search(text):
                        return [
                            Signal("exile_matters", "you", "", "", tree.name, "high")
                        ]
                elif ctag == "RequiresCondition":
                    inner = requires_condition_inner(cond)
                    if inner is None:
                        desc = str(getattr(unit.node, "description", "") or "")
                        if _EXILE_OWNS_COND_TEXT_RX.search(desc):
                            return [
                                Signal(
                                    "exile_matters", "you", "", "", tree.name, "high"
                                )
                            ]
        # phase v0.35.2 residue drift for the SAME census: Dreadlight
        # Monstrosity's activation restriction no longer emits the empty
        # RequiresCondition — the clause parks as an
        # ``Unimplemented(name='activate')`` sub-effect carrying the
        # restriction sentence in its own description. Same three-card
        # census, same narrowly-scoped text anchor.
        for cn in unit.iter_concepts():
            node = cn.node
            if residue_is(node, "activate") and _EXILE_OWNS_COND_TEXT_RX.search(
                str(getattr(node, "description", "") or "")
            ):
                return [Signal("exile_matters", "you", "", "", tree.name, "high")]
    # ADR-0038 W5 tails — a Token/PutCounter-style effect's OWN scaling
    # count nests a ZoneCardCount/ObjectCount UNDER a wrapper field
    # (``enter_with_counters`` — Serpentine Curve / Slime Against
    # Humanity's "put X +1/+1 counters on it, where X is … cards you own in
    # exile") the amount/count/value-scoped scan above never reaches, and
    # an ``ObjectCount`` can also be WRAPPED inside a scaling operator
    # (Niko Defies Destiny's "gain 2 life for each foretold card you own in
    # exile" nests it under ``Multiply``) instead of sitting bare on
    # ``amount``. A full per-effect subtree scan (mirroring the STATIC
    # arm's own deep scan above) reaches both shapes regardless of nesting
    # depth or field name. The SAME "time" counter Suspend-mechanic-reuse
    # gate applies (Rose Tyler's "put a time counter on it for each
    # suspended card you own" sums an ``ObjectCount`` whose filter carries
    # BOTH ``InZone{Exile}`` and ``Counters: time`` — the identical
    # Suspend-reuse shape the other arms exclude; without the SAME gate
    # here this deep scan would silently re-admit her). CR 406.1.
    for unit in tree.units:
        for c in unit.effects:
            if c.role == "cost":
                continue
            for n in iter_typed_nodes(c.node):
                if tag_of(n) == "ZoneCardCount" and getattr(n, "zone", None) == "Exile":
                    return [
                        Signal("exile_matters", "you", "", c.raw, tree.name, "high")
                    ]
                if tag_of(n) == "ObjectCount":
                    filt = getattr(n, "filter", None)
                    if filt is None or _exile_matters_time_counter_reuse(filt):
                        continue
                    if "Exile" in filter_inzone_zones(filt) or any(
                        tag_of(x) == "ExiledBySource" for x in iter_typed_nodes(filt)
                    ):
                        return [
                            Signal("exile_matters", "you", "", c.raw, tree.name, "high")
                        ]
    # ADR-0038 W5 tails — the GENERAL exile-standing-target arm: ANY effect
    # (any origin) whose OWN ``target``/``filter`` field is a FRESH
    # ``Typed`` selection filter carrying ``InZone{zone: Exile}``
    # references a card STANDING in exile as a resource, regardless of
    # what the effect then DOES with it — send it to a graveyard (the
    # Eldrazi Processor cycle: Ruin Processor / Murk Strider / Ulamog's
    # Reclaimer / Mind Raker / Wasteland Strangler; Oblivion Sower puts it
    # onto the battlefield instead), cast it (Tasha, the Witch Queen's -3 /
    # Goliath Daydreamer / Draugr Necromancer / Boiling Rock Rioter /
    # Knowledge Pool / The Dragon-Kami Reborn — a ``CastFromZone`` whose
    # target is the SAME Typed+InZone shape), return it to hand (Rootcoil
    # Creeper's flashback-only recall; Sentinel of Lost Lore's first mode),
    # bury it (Sentinel's second mode, ``PutAtLibraryPosition``), or
    # aggregate a property across the whole pile (Ashiok, Wicked
    # Manipulator's -7 / Ulamog, the Defiler's ETB replacement — an
    # ``Aggregate`` qty whose OWN ``filter`` carries the same InZone
    # shape). The ``ParentTarget``/``TrackedSet``/``SelfRef`` blink tell
    # (Flickerwisp / Ephemerate / Banisher Priest all track ONE
    # already-known object through their OWN return step via those tags,
    # never re-select via a fresh Typed filter) stays excluded because
    # those tags are never ``"Typed"`` — 2026-07 census of every
    # commander-legal Typed target/filter carrying InZone{Exile}: 38 hits,
    # every one a genuine standing-exile-pile reference. The SAME "time"
    # counter Suspend-mechanic-reuse gate the arms above use is re-applied
    # here so this broader, later-checked arm can never re-admit Alaundo
    # the Seer / Rose Tyler / Amy Pond. CR 406.1.
    for n in tree.iter_typed():
        if tag_of(n) == "RemoveCounter" and getattr(n, "counter_type", None) == (
            "time"
        ):
            continue
        for fname in ("target", "filter"):
            filt = getattr(n, fname, None)
            if tag_of(filt) != "Typed":
                continue
            if _exile_matters_time_counter_reuse(filt):
                continue
            if "Exile" in filter_inzone_zones(filt):
                return [Signal("exile_matters", "you", "", "", tree.name, "high")]
    # Phase v0.104.0 fails closed on the same standing-pile cast it can't fully
    # parse ("you may cast spells from among cards in exile your opponents own
    # with ice counters on them" — Draugr Necromancer) and parks it as a residue
    # the ``cast_from_zone`` token recovers; the seam reads the pile (cards in
    # exile) off the clause.
    for c in tree.iter_concepts():
        if (
            c.recovered_by == "cast_from_zone"
            and CARD in c.subject
            and "Exile" in c.zones
            and SELF not in c.subject  # the card's own cast from exile (Squee)
        ):
            return [Signal("exile_matters", "you", "", c.raw, tree.name, "high")]
    return []


def _energy_matters(tree: ConceptTree) -> list[Signal]:
    """energy_matters — a card that SPENDS energy or rewards getting it (CR 107.14:
    "To pay {E}, a player removes one energy counter from themselves"), read off
    :func:`~mtg_utils._card_ir.crosswalk.keyword_resource_events`: a ``PayEnergy``
    leaf of a cost you pay (Whirler Virtuoso's ``Pay {E}{E}{E}:``; Aetherworks
    Marvel's ``Composite[Tap, PayEnergy 6]``; Overclocked Electromancer's "you may
    pay {E}{E}{E}"; Rush of Inspiration's "unless you pay {E}{E}"), a cast paid in
    {E} (Amped Raptor), or a "whenever you get one or more {E}" trigger (Territorial
    Gorger). The non-ramp gate mirrors the live pay-life painland exclusion: a unit
    whose only effect is mana (Aether Hub's "{T}, Pay {E}: Add one mana of any
    color") is the mana base + energy_makers, not a sink engine. Scope "you".
    """
    for e in keyword_resource_events(tree):
        if e.resource != "energy" or e.side != "matters":
            continue
        if (
            e.unit is not None
            and e.unit.effects
            and all(c.concept == "ramp" for c in e.unit.effects)
        ):
            continue
        return [Signal("energy_matters", "you", "", "", tree.name, "high")]
    return []


def _counter_move(tree: ConceptTree) -> list[Signal]:
    """counter_move — a counter RELOCATION engine (CR 122.1): a
    ``MoveCounters`` effect (Nesting Grounds). The kind-gated
    ``counter_manipulation`` and the kind-agnostic ``any_counter_makers``
    co-fire where already ported (additive); this adds only the dedicated
    key. A ``PutCounter`` placer (Renata) never fires. Scope "you".
    """
    hits = tree.effect_concepts("move_counters")
    if hits:
        return [Signal("counter_move", "you", "", hits[0].raw, tree.name, "high")]
    return []


def _explore_matters(tree: ConceptTree) -> list[Signal]:
    """explore_matters — the explore PAYOFF (CR 701.44): a first-class
    ``Explored`` trigger mode ("whenever a creature you control explores" —
    Wildgrowth Walker; the live path reaches this via a raw discriminator on
    an event='other' marker, so the mode read is a structural fidelity
    gain). An explore DOER (Merfolk Branchwalker — ``Explore`` effect →
    explore_makers) never co-fires. Scope "you".
    """
    for unit in tree.units:
        if unit.trigger_event == "explored":
            return [Signal("explore_matters", "you", "", "", tree.name, "high")]
    return []


def _dice_matters(tree: ConceptTree) -> list[Signal]:
    """dice_matters — the roll PAYOFF (CR 706.1): a ``RolledDie`` /
    ``RolledDieOnce`` trigger mode ("whenever you roll one or more dice" —
    Brazen Dwarf). A roller DOER (Adorable Kitten — ``RollDie`` effect →
    dice_makers) never co-fires. Scope "you".
    """
    for unit in tree.units:
        if unit.trigger_event == "rolled_die":
            return [Signal("dice_matters", "you", "", "", tree.name, "high")]
    return []


def _extra_upkeep_end(tree: ConceptTree) -> list[Signal]:
    """extra_upkeep / extra_end_step / extra_draw_step — extra non-combat
    steps (CR 500.9; an added beginning phase, CR 500.8 / 501.1): an
    ``AdditionalPhase`` whose ``phase`` is Upkeep
    (Paradox Haze, Obeka), Draw, or End (Y'shtola Rhul). Paradox Haze's
    recipient is ``TriggeringPlayer`` under an Enchant-Player trigger — the
    lane fires scope "you" regardless, mirroring the live scope (an extra
    upkeep you distribute is the build-around). A combat phase is the
    disjoint ``extra_combats`` lane. Tiny lanes are deliberate (niche ≠
    skip).

    ADR-0039 W8 (KEPT-key promotion, extra_draw_step): an additional
    BEGINNING phase (phase v0.20 emits its first step, "untap") CONTAINS
    all three beginning-phase steps — untap, upkeep, AND draw, in that
    order (CR 501.1) — so it re-triggers upkeep AND draw-step payoffs
    (Sphinx of the Second Sun / Shadow of the Second Sun / Cyclonus, the
    Saboteur, all "additional beginning phase" — the legacy regex's
    "beginning phase" substring correctly recognized this too, CR 501.1).
    Decompose "untap" -> BOTH extra_upkeep and extra_draw_step. A bare
    "draw"/"drawstep" kind (an additional DRAW STEP alone, no full
    beginning phase) also maps straight to extra_draw_step — 0 commander-
    legal holders today, kept for shape-completeness with the sibling
    "upkeep"/"end" rows. Re-measured (ADR-0039 W8): both == 3 == the
    deleted regex producer's live set (Cyclonus/Sphinx/Shadow of the
    Second Sun), 0 lost, 0 over-fire.

    the PAYOFF side — a trigger that fires at the
    beginning of your upkeep / draw step / end step
    (:func:`own_turn_step_triggers`: Phyrexian Arena, Sylvan Library, Chimil)
    runs again in every added step of that name, so it emits that step's
    payoff key (:data:`_STEP_TRIGGER_KEYS`: ``upkeep_triggers``,
    ``draw_step_triggers``, ``end_step_triggers``), scope "you". The
    ``extra_*`` keys stay the extra-step MAKERS.
    """
    out: list[Signal] = []
    seen: set[str] = set()
    for c in tree.effect_concepts("extra_phase"):
        kind = additional_phase_kind(c.node)
        keys: tuple[str, ...] = {
            "upkeep": ("extra_upkeep",),
            "untap": ("extra_upkeep", "extra_draw_step"),
            "draw": ("extra_draw_step",),
            "drawstep": ("extra_draw_step",),
            "end": ("extra_end_step",),
        }.get(kind, ())
        for key in keys:
            if key not in seen:
                seen.add(key)
                out.append(Signal(key, "you", "", c.raw, tree.name, "high"))
    steps = {step for unit in tree.units for step in own_turn_step_triggers(unit)}
    out += [
        Signal(_STEP_TRIGGER_KEYS[step], "you", "", "", tree.name, "high")
        for step in sorted(steps)
    ]
    return out


#: The payoff key of a "beginning of [step]" trigger (:func:`own_turn_step_triggers`),
#: per step an extra-step card repeats.
_STEP_TRIGGER_KEYS: dict[str, str] = dict(
    zip(
        EXTRA_STEP_TRIGGER_PHASES,
        ("upkeep_triggers", "draw_step_triggers", "end_step_triggers"),
        strict=True,
    )
)


def _facedown_has_marker(node: object) -> bool:
    """Whether ANY typed node under ``node`` carries the ``FaceDown``
    predicate tag (a target/affected filter's ``properties``) or a
    ``Subtype: Face-down`` type-filter word — the structural read of
    legacy's ``_is_facedown_subject`` (Nosy Goblin's ``Destroy`` target,
    Etrata's granted-ability ``affected``, Kadena's ETB ``valid_card``). A
    ``Not{FaceDown}`` property names a face-UP object ("face-up nontoken
    creatures you control" — Whisperwood Elemental; "target face-up exiled
    card" — Pull from Eternity) and is no marker.
    """
    nodes = list(iter_typed_nodes(node))
    face_up = {id(getattr(n, "prop", None)) for n in nodes if tag_of(n) == "Not"}
    for n in nodes:
        if tag_of(n) == "FaceDown" and id(n) not in face_up:
            return True
        if "Face-down" in filter_subtypes(n):
            return True
    return False


# ADR-0038 W3 batch 6: the maker-vs-payoff boundary regexes. A morph/
# manifest/cloak/disguise MAKER's own reminder text and ETB-parity rider
# ("Turn it face up any time for its mana cost" / "As ~ enters or is
# turned face up, ...") ALWAYS names "face down"/"face up" too — batch 5
# proved the legacy population's naive text-idiom port conflates the two,
# exploding cw_only 3→126. ``_FACEDOWN_MAKER_IDIOM_RX`` excludes every
# maker-only idiom this corpus surfaced (reminder-completion, the
# "exile ... face-down pile" gambit mechanic and its "turn ... face up"
# follow-through, the self-referential turn-up rider, the ETB-parity
# "enters or is turned face up" template, and a bare "is turned face up"
# fragment phase sometimes double-decomposes into its own tiny ability
# unit alongside the full sentence). CR 702.37a/c (morph), 702.152/153
# (disguise), 701.62 (manifest dread).
_FACEDOWN_MAKER_IDIOM_RX = re.compile(
    r"face up any time for its"
    r"|\bpile\b"
    r"|exiled with (?:this|~|itself)"
    r"|as (?:this .{0,20}|~) ?(?:is|becomes) turned face up"
    r"|(?:as|when) (?:this .{0,30}|~) enters,? or is turned face up"
    r"|^(?:or |and )?is turned face up\.?$",
    re.IGNORECASE,
)
# A genuine cares-about reference: "face-down creature(s)"/"face-down
# permanent(s)" (either word order) or a "turn(ed) ... face up" clause —
# legacy's own ``_FACEDOWN_WORD`` + ``_FACEDOWN_NOUN`` shape, narrowed to
# require the noun so a hidden-info "exile ... face down" idiom (Scroll
# Rack, Bottled Cloister, hideaway lands — a CR 701 mechanic, NOT CR 708)
# never qualifies (CR 701 vs 708 boundary, corpus-verified).
_FACEDOWN_REF_HOOK_RX = re.compile(
    r"face[- ]down .{0,3}(?:creature|permanent)s?"
    r"|(?:creature|permanent)s? .{0,3}(?:is |are |that.s )?face[- ]down"
    r"|turn(?:ed)? .{0,20}face up",
    re.IGNORECASE,
)


def _facedown_node_descriptions(node: object) -> list[str]:
    return [
        d
        for n in iter_typed_nodes(node)
        if isinstance((d := getattr(n, "description", None)), str) and d
    ]


def _facedown_matters(tree: ConceptTree) -> list[Signal]:
    """facedown_matters — the face-down PAYOFF (CR 708.1). Structural hooks,
    widest to narrowest:

    * a ``TurnFaceUp`` EFFECT (the turner references existing face-down
      permanents — Break Open) or TRIGGER mode ("when this is turned face
      up" — CR 708.3), or the first-class ``ManifestDread`` node (CR
      701.62 — Abhorrent Oculus both MAKES the face-down 2/2 and selects
      for the theme, so maker + matters fire together);
    * a ``manifestdread`` TRIGGER EVENT — "whenever you manifest dread"
      (Paranormal Analyst) is reactive to the ACTION, not the making of it;
    * a ``FaceDown``-typed target/affected/trigger-subject filter anywhere
      in the unit (:func:`_facedown_has_marker` — Nosy Goblin's ``Destroy``
      target, Etrata's face-down-creatures grant, Kadena's face-down-ETB
      draw, Veiled Ascension, Tunnel Tipster, Cryptic Pursuit, Dream
      Chisel, Obscuring Aether, Ixidron, Primordial Mist);
    * an ``EnchantedIsFaceDown`` typed CONDITION (Unable to Scream's "as
      long as enchanted creature is face down, it can't be turned face
      up" lock) or a static ``mode == "CantBeTurnedFaceUp"`` (Karlov
      Watchdog);
    * an ``Unimplemented`` residue whose own ``name`` is phase's ``look``
      or ``turn`` discriminator AND whose description names "face" —
      narrower than a bare text scan (Smoke Teller/Aven Soulgazer's
      "look at target face-down creature", Showstopping Surprise/
      Backslide/Cyber Conversion/Illithid Harvester's "turn ... face
      down/up"), or an Unimplemented ``static_structure`` residue naming
      a morph-cost tax (Exiled Doomsayer);
    * LAST RESORT: any node's own description matching
      :data:`_FACEDOWN_REF_HOOK_RX` (a genuine "face-down creature(s)"/
      "face-down permanent(s)" reference or a "turn(ed) ... face up"
      clause — Qarsi Deceiver, Revealing Wind, Lens of Clarity, Spy
      Network, Illusionary Mask's bespoke "it's turned face up"), gated
      UNIT-WIDE (not per-node) by :data:`_FACEDOWN_MAKER_IDIOM_RX` — if
      any description in the SAME unit is a maker-only idiom, the whole
      unit is maker territory, so a sibling node's truncated echo of the
      same clause can't slip past the exclusion in isolation.

    Deliberately NOT a bare "face down"/keyword match (a plain morph/
    manifest/cloak/disguise MAKER's own reminder text and ETB-parity
    rider always names the mechanic too — batch 5's naive port exploded
    cw_only 3→126 on exactly this conflation; see
    :data:`_FACEDOWN_MAKER_IDIOM_RX`). Scope "you"/"any" per hook.
    """
    for unit in tree.units:
        if unit.trigger_event in ("turnfaceup", "manifestdread"):
            return [Signal("facedown_matters", "you", "", "", tree.name, "high")]
        if _facedown_has_marker(unit.node):
            return [Signal("facedown_matters", "you", "", "", tree.name, "high")]
        descs = _facedown_node_descriptions(unit.node)
        unit_is_maker_idiom = any(_FACEDOWN_MAKER_IDIOM_RX.search(d) for d in descs)
        for n in iter_typed_nodes(unit.node):
            t = tag_of(n)
            if t == "EnchantedIsFaceDown":
                return [Signal("facedown_matters", "you", "", "", tree.name, "high")]
            if t == "Unimplemented":
                desc = getattr(n, "description", "") or ""
                if (
                    (residue_is(n, "look") or residue_is(n, "turn"))
                    and "face" in desc.lower()
                    and not unit_is_maker_idiom
                ):
                    return [
                        Signal("facedown_matters", "you", "", desc, tree.name, "high")
                    ]
                if residue_is(n, "static_structure") and re.search(
                    r"morph costs? cost", desc, re.IGNORECASE
                ):
                    return [
                        Signal("facedown_matters", "you", "", desc, tree.name, "high")
                    ]
        if getattr(unit.node, "mode", None) == "CantBeTurnedFaceUp":
            return [Signal("facedown_matters", "you", "", "", tree.name, "high")]
    hits = tree.effect_concepts("turn_face_up")
    if hits:
        return [Signal("facedown_matters", "you", "", hits[0].raw, tree.name, "high")]
    # Your own manifest dread: "the exiled card's owner manifests dread"
    # (Unidentified Hovership) turns another player's card face down.
    for c in effects_by_actor(tree, concept="facedown")[0]:
        if tag_of(c.node) == "ManifestDread":
            return [Signal("facedown_matters", "you", "", c.raw, tree.name, "high")]
    for unit in tree.units:
        descs = _facedown_node_descriptions(unit.node)
        if any(_FACEDOWN_MAKER_IDIOM_RX.search(d) for d in descs):
            continue
        for desc in descs:
            if _FACEDOWN_REF_HOOK_RX.search(desc):
                return [Signal("facedown_matters", "you", "", desc, tree.name, "high")]
    return []


LANES = (
    _impulse_top_play,
    _play_from_top,
    _counter_manipulation,
    _discard_matters,
    _opponent_draw_matters,
    _self_death_payoff,
    _dies_recursion,
    _self_recurring,
    _creature_recursion,
    _card_draw_engine,
    _group_hug_draw,
    _target_player_draws,
    _activated_draw,
    _cantrip,
    _topdeck_selection,
    _topdeck_selection_actions,
    _topdeck_stack,
    _combat_trigger_boost,
    _land_sacrifice_matters,
    _exile_matters,
    _energy_matters,
    _counter_move,
    _explore_matters,
    _dice_matters,
    _extra_upkeep_end,
    _facedown_matters,
)
