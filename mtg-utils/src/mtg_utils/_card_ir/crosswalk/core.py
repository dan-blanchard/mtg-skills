"""Layer-2 concept overlay over the lossless typed substrate (ADR-0035, Stage 2).

The crosswalk is a **tree-preserving** decoration over the codegen'd typed mirror
(``_card_ir/mirror``): it reads the typed substrate by ``isinstance`` / typed
attribute access — never re-greps oracle text, never bypasses to a stringly-keyed
dict — and hangs a :class:`ConceptNode` off every effect's preserved tree
position. Each concept-node is either a **recognized concept** (``draw`` /
``discard`` / ``make_token`` / ``win_game`` / …) or an ``other`` concept **carrying
the verbatim typed node** (the lossless hatch — categorically different from a
verbatim-*text* ``raw`` that forces re-regex; the structured node is preserved).

It is **additive / shadow-only** (ADR-0035 Stage 2): nothing in production reads
this. The live regex+IR detection path (``_analysis.signals``) is untouched; the
crosswalk runs alongside it for the shadow ``Signal``-diff.

The overlay preserves the **three join granularities** the lanes depend on, so a
flat-overlay regression fails loud:

* **(a) per-ability sibling co-occurrence** — :meth:`AbilityUnit.effect_concepts`
  scopes effects to ONE ability unit. ``discard_makers`` fires only when a ``draw``
  *and* a ``discard`` effect coexist in the SAME unit (Faithless Looting), never
  across two abilities (Psychic Frog / Nezahal — a combat-damage draw *trigger* and
  a separate ``Discard a card:`` *cost* live in different units, and a cost is not
  an effect).
* **(b) per-ability effect/raw aggregation** — :meth:`AbilityUnit.iter_concepts`
  exposes a unit's effects *and* static modifications together, so the animate-land
  split-subject (a Land subject + a becomes-creature modification spread across one
  static ability) reconstructs as one decision.
* **(c) whole-card / cross-face merged-key joins** — :meth:`ConceptTree.has_effect`
  / :meth:`ConceptTree.iter_concepts` scan every unit, the surface the four
  ``signals.py`` reconciliations read.

Stays self-contained within ``_card_ir`` (Layer-2 framework only — no
``_deck_forge`` import); the ``Signal``-lane derivation that *uses* this overlay
lives at Layer 3 in ``_analysis.lanes``.
"""

from __future__ import annotations

import re
from collections.abc import Iterator
from dataclasses import dataclass, field, replace
from functools import cached_property
from typing import Literal, NamedTuple

from mtg_utils._card_ir.clause_grammar import UnlessDiscard
from mtg_utils._card_ir.creature_types import CREATURE_TYPES
from mtg_utils._card_ir.crosswalk.cost_text import (
    ALT_COST_KEYWORDS,
    FACE_DOWN_KEYWORDS,
    AltCost,
    face_down_rows,
    keyword_alt_costs,
    mana_value_of_cost,
)
from mtg_utils._card_ir.crosswalk.reads import (
    _PAYLIFE_COST_TAGS,
    _PT_MOD_FIELDS,
    CURVE_COST_KEYWORDS,
    FLIP_COIN_TAGS,
    GrantedTrigger,
    _effect_scope,
    _effect_subject,
    _filter_type_words,
    _iter_typed_nodes,
    _node_raw,
    _present,
    _scope_from_player_node,
    _type_filter_words,
    cost_mana_value,
    effect_children,
    filter_core_types,
    iter_cost_leaves,
    iter_granted_triggers,
    iter_nested_granted_bodies,
    iter_static_defs,
    iter_typed_nodes,
    keyword_cost,
    keyword_curve_cost,
    mana_value_paying_life,
    residue_is,
    static_mode_tag,
    tag_of,
    trigger_caster_scope,
    trigger_def_event,
)
from mtg_utils._card_ir.mirror.runtime import (
    MISSING,
    MirrorVariant,
    TypedMirrorNode,
)
from mtg_utils._card_ir.parked_marks import ParkedMana, ParkedTokens

# ── Effect tag → concept map (the stable Layer-2 vocabulary) ──────────────────
# Phase ``Effect`` discriminator tag (the node's ``_tag``) → recognized concept
# name. An effect whose tag is absent here decorates as ``other`` CARRYING the
# verbatim typed node — the lossless tail. Grown per ported batch; everything
# else stays ``other`` (never silently dropped).
EFFECT_CONCEPTS: dict[str, str] = {
    "Draw": "draw",
    "Discard": "discard",
    # ADR-0038 W4 giants (opponent_discard) — "discard THAT card" after a
    # reveal-and-choose (Thoughtseize, Duress, Inquisition of Kozilek): phase
    # tags the FOLLOW-UP discard of an already-identified card ``DiscardCard``
    # (count=1, target=ParentTarget) distinctly from a self-count ``Discard``
    # ("discards N cards"). Corpus-verified 92/92 commander-legal instances
    # carry ``target=ParentTarget`` — never Controller/self — so folding it
    # into the SAME "discard" concept is safe for every sibling lane that
    # reads ``effect_concepts("discard")``: ``discard_makers``/
    # ``discard_outlet`` both gate on scope you/each (ParentTarget resolves
    # "any"/"opponents", never you/each — CR 701.9), so neither over-fires.
    "DiscardCard": "discard",
    "Token": "make_token",
    "EachPlayerCopyChosen": "copy_token",  # Benthic Anomaly's copy of a chosen one
    "CopySpell": "copy_spell",
    "WinTheGame": "win_game",
    "LoseTheGame": "lose_game",
    "Pump": "pump",
    "PumpAll": "pump",
    # Batch 2 (ADR-0035 Stage 2):
    "GainLife": "gain_life",  # lifegain_makers / matters
    "LoseLife": "lose_life",  # lifegain_matters self-loss sustain
    "DealDamage": "deal_damage",  # direct_damage (single-target / "any target")
    "DamageEachPlayer": "deal_damage",  # direct_damage (each/opp player)
    # v0.66.0 pin bump: the per-source batch form ("each X you control deals
    # damage equal to its power to target creature/player") — see
    # ``reads.damage_recipient`` for its Shared-wrapped recipient.
    "EachSourceDealsDamage": "deal_damage",
    "DamageAll": "deal_damage",  # direct_damage (mass; players when player_filter)
    "Sacrifice": "sacrifice",  # sacrifice_outlets (effect + cost) / edict
    "PutCounter": "place_counter",  # plus_one_makers (counter_type discriminates)
    "PutCounterAll": "place_counter",
    "AddPendingETBCounters": "place_counter",
    "ExtraTurn": "extra_turn",  # extra_turns (CR 500.7)
    "ChangeZone": "change_zone",  # reanimator (GY→bf) / blink (exile+return)
    "ChangeZoneAll": "change_zone",
    "Mana": "ramp",  # mana production (lane splits land base vs accel/fixing)
    # Batch 3 (ADR-0035 Stage 2):
    "Mill": "mill",  # mill_makers / graveyard self-fill (CR 701.17a)
    "Proliferate": "proliferate",  # proliferate_makers / any_counter_makers
    "MoveCounters": "move_counters",  # any_counter_makers / plus_one_matters (p1p1)
    "RemoveCounter": "remove_counter",  # any_counter_makers (kindless)
    "GainControl": "gain_control",  # theft (CR 720) — donate/reset excluded
    "GainControlAll": "gain_control",
    "GiveControl": "give_control",  # donate (the exclusion direction)
    "Attach": "attach",  # voltron_makers (attach-other gear)
    "SearchLibrary": "tutor",  # type/subtype tutor (artifacts/voltron)
    # ADR-0036 tutor Tier-1 fold: Teacher's Pet's bespoke Augment-combine
    # search is phase's own library search, just under a card-specific tag
    # rather than the generic SearchLibrary (no target_player variant exists
    # for it — always a self search, CR 701.23).
    "ChooseAugmentAndCombineWithHost": "tutor",
    "Investigate": "investigate",  # clue_makers (CR 701.16a) → also artifacts
    "GainEnergy": "gain_energy",  # energy_makers (CR 107.14)
    # Batch 4 (ADR-0035 Stage 2):
    "Fight": "fight",  # fight_makers (CR 701.14a)
    "Goad": "goad",  # goad_makers (CR 701.15a)
    "GoadAll": "goad",
    "Regenerate": "regenerate",  # regenerate_makers (CR 701.19a)
    "Connive": "connive",  # connive_makers (CR 701.50a)
    "Explore": "explore",  # explore_makers (CR 701.44a)
    "ExploreAll": "explore",
    "Suspect": "suspect",  # suspect_makers (CR 701.60a)
    "BecomeCopy": "become_copy",  # clone_makers / copy_permanent (CR 707)
    "CopyTokenOf": "copy_token",  # token_copy_makers (CR 707 / 701.36)
    "CopyTokenBlockingAttacker": "copy_token",  # Mirror Match
    "Populate": "populate",  # token_copy_makers (CR 701.36a)
    "NoMaximumHandSize": "no_max_handsize",  # big_hand_makers (CR 402.2)
    # NB: phase's ``Mill`` effect is NOT mapped — mill_makers reverted to the
    # Scryfall ``Mill`` keyword field-lookup (ADR-0027), because phase mislabels
    # three non-mill effects (Bone Dancer / Scroll Rack / Soldevi Digger) as Mill.
    # Batch 5 (ADR-0035 Stage 2) — the named-mechanic long tail. Each is a
    # first-class phase effect node the OLD lossy IR dropped (the live path
    # reached most via a Scryfall-keyword survivor or a kept-word-mirror); the
    # crosswalk reads them STRUCTURALLY off the typed substrate.
    "BecomeMonarch": "become_monarch",  # monarch_makers (CR 726)
    "Discover": "discover",  # discover_makers (CR 701.57)
    "VentureIntoDungeon": "venture",  # venture_makers (CR 701.49 / 309)
    "TakeTheInitiative": "venture",  # venture_makers (the Initiative designation)
    "SetDayNight": "set_daynight",  # daynight_makers (CR 732)
    "PhaseOut": "phasing",  # phasing_makers (CR 702.26)
    "PhaseIn": "phasing",
    "Vote": "vote",  # voting_makers (CR 701.38; raw-guarded vs friend-or-foe)
    "RingTemptsYou": "ring_tempt",  # ring_tempters (CR 701.54)
    "Amass": "amass",  # amass_makers (CR 701.47)
    "Incubate": "incubate",  # incubate_makers (CR 701.53)
    "Manifest": "facedown",  # facedown_makers (CR 701.40 / 708)
    "Cloak": "facedown",  # facedown_makers (CR 701.58 / 708)
    "TurnFaceUp": "turn_face_up",  # facedown_matters payoff (out of this batch)
    "RollDie": "roll_die",  # dice_makers (CR 706)
    # Attractions "roll to visit" (CR 701.52a: "roll a six-sided die …") is a
    # DISTINCT phase tag from RollDie (no shared die-count/sides fields) but
    # the SAME CR 706 die-roll action — Command Performance.
    "RollToVisitAttractions": "roll_die",  # dice_makers (CR 701.52a / 706)
    # ``GrantCastingPermission`` carries a ``permission`` sub-node (PlayFromExile /
    # Plotted) — the cast_from_exile build-around the live path kept as a
    # byte-identical word-mirror. Read structurally via :func:`permission_tag`.
    "GrantCastingPermission": "grant_cast_permission",  # cast_from_exile
    # Batch 6 (ADR-0035 Stage 2) — the counter-KIND / count-operand / property
    # cluster. A player-counter giver (rad / experience) and a coin flip the OLD
    # lossy IR reached via a kind-split effect category; the crosswalk reads them
    # off the first-class typed node.
    "GivePlayerCounter": "give_player_counter",  # rad / experience makers (CR 122.1)
    **dict.fromkeys(FLIP_COIN_TAGS, "flip_coin"),  # coin_flip (CR 705.1)
    # Batch 7 (ADR-0035 Stage 2) — the phase / control / terminal-effect cluster.
    # An additional combat phase, a card conjure (Alchemy), and an end-the-turn
    # the OLD lossy IR reached via a kind-split effect category / word-mirror; the
    # crosswalk reads them off the first-class typed node.
    "AdditionalPhase": "extra_phase",  # extra_combats (phase gates begin/combat)
    "Conjure": "conjure",  # conjure_makers (DD2/DD5 — a real card, not a token)
    "EndTheTurn": "end_the_turn",  # end_the_turn (CR 725 — Time Stop, Sundial)
    # NB: ``TakeTheInitiative`` stays mapped to ``venture`` (above) so
    # ``venture_makers`` keeps co-firing; ``initiative_makers`` reads the
    # ``TakeTheInitiative`` _tag distinctly off the same effect node.
    # Batch 8 (ADR-0035 Stage 2) — the removal / card-flow / library-top
    # cluster. ``Destroy``/``Bounce`` and their ``*All`` mass forms are
    # first-class phase tags (the ``*All`` tag IS the CR 115.10 mass
    # discriminator — the lanes read it via :func:`tag_of`); ``Dig`` is the
    # look-at-top-N selector (destination-gated: to:battlefield = a put-into-
    # play, to:hand = card selection); ``ExileTop`` + ``CastFromZone`` are the
    # impulse-draw pair (exile the top, then cast from exile).
    "Destroy": "destroy",  # single-target destroy (CR 701.8)
    "DestroyAll": "destroy",  # board wipe (mass_removal, CR 115.10)
    "Bounce": "bounce",  # return-to-hand (single target)
    "BounceAll": "bounce",  # mass_bounce (CR 115.10)
    "Dig": "dig",  # look at top N (extra_land_drop's dig-into-play arm)
    "ExileTop": "exile_top",  # impulse_top_play's exile-the-top half
    "CastFromZone": "cast_from_zone",  # the play-it half (Etali)
    # Batch 9 (ADR-0035 Stage 2) — the library-top / hand-reveal cluster.
    # ``Scry`` / ``Surveil`` are first-class doer nodes (CR 701.22 / 701.25 —
    # the library owner is always the implicit controller); the two library
    # PUT forms carry a ``position`` sub-node (``Top`` / ``Bottom`` /
    # ``NthFromTop``) the topdeck_stack lane discriminates on; the hand /
    # top-of-library reveals carry the revealed PLAYER (CR 402.3 / 401.1).
    "Scry": "scry",  # topdeck_selection (CR 701.22)
    "Surveil": "surveil",  # topdeck_selection (CR 701.25)
    "PutAtLibraryPosition": "put_library_position",  # topdeck_stack (CR 401.4)
    "PutOnTopOrBottom": "put_library_position",  # the top-or-bottom choice form
    "RevealHand": "reveal_hand",  # hand_disruption (CR 402.3)
    "RevealTop": "reveal_top",  # topdeck_selection's reveal arm (CR 401.1)
    # Batch 10 (ADR-0035 Stage 2) — the trigger-event / effect-tag / P/T /
    # static-mode cluster. ``Counter`` is the stack counterspell (CR 701.6a —
    # structurally DISJOINT from ``PutCounter``/``RemoveCounter``, the other
    # meaning of "counter"); ``PreventDamage`` the CR 615 prevention shield;
    # ``DoublePT``/``SwitchPT`` the P/T arithmetic forms (CR 613.4c/613.4d);
    # ``ManifestDread`` the batch-9-adjudicated first-class manifest-dread doer
    # (CR 701.55 — joins Manifest/Cloak under the facedown concept).
    "Counter": "counter_spell",  # counter_control (CR 701.6a)
    "CounterAll": "counter_spell",  # the mass form ("counter all …")
    "PreventDamage": "prevent_damage",  # damage_prevention (CR 615.1)
    "DoublePT": "double_pt",  # power_double (CR 613.4c)
    "DoublePTAll": "double_pt",
    "SwitchPT": "switch_pt",  # base_pt_set's switch arm (CR 613.4d)
    "ManifestDread": "facedown",  # facedown_makers + _matters (CR 701.55)
    # Batch 11 (ADR-0035 Stage 2) — the tap / detain / library-dig / one-shot
    # doubler cluster. ``SetTapState`` carries a ``state`` sub-node (Tap /
    # Untap — CR 701.26a) the tap lanes discriminate on via
    # :func:`settap_state`; ``Detain`` is the CR 701.35 tempo-denial (all
    # opponent-targeted corpus-wide); ``RevealUntil`` the reveal-until-a-
    # condition dig (CR 701.20a) whose digger rides ``player``;
    # ``Double`` the one-shot quantity doubler whose ``target_kind``
    # (Counters / LifeTotal / ManaPool) routes the lane (Vorel — the live
    # byte-mirror's "phase mangles Vorel" complaint was STALE);
    # ``MultiplyCounter`` the triggered counter-multiplier (Kalonian Hydra).
    # NB: ``DamageAll`` / ``DamageEachPlayer`` stay mapped to ``deal_damage``
    # (batch 2) — the spec's ``mass_damage`` remap would break the ported
    # ``direct_damage`` parity; the mass lanes read the TAG via ``tag_of``.
    "SetTapState": "tap_untap",  # tap_down / tapper_engine (CR 701.26a)
    "Detain": "detain",  # tap_down's detain arm (CR 701.35)
    "RevealUntil": "reveal_until",  # dig_until (CR 701.20a)
    # ``ExileFromTopUntil`` is phase's EXILE-side sibling of ``RevealUntil`` —
    # the SAME dig-until-a-condition shape (CR 701.13 + 701.20a idiom), just
    # to Exile instead of staying revealed-in-place (Demonlord Belzenlok:
    # "exile cards from the top of your library until you exile a nonland
    # card"). The OLD-IR ``project.py`` category map already folds both tags
    # to one ``dig_until`` category (``"revealuntil"``/``"exilefromtopuntil"``
    # -> ``dig_until``); this mirrors that verbatim so the crosswalk's
    # digger-field read (:func:`reveal_until_player`, generic on ``.player``)
    # and the dig_until lane's structural arm cover BOTH tags with no lane
    # change (~25-card corpus recovery, ADR-0037/0038 W3).
    "ExileFromTopUntil": "reveal_until",
    # ``SkipNextStep`` (a phase v0.20 addition — ADR-0037/0038 W3; the tap_down
    # docstring's "no SkipStep node in v0.9.0" note is now STALE) is the
    # "skips their next untap step" tempo-skip (Brine Elemental, Shisato) —
    # a DISTINCT effect from ``SetTapState``, read via its own ``step``/
    # ``target`` fields by the tap_down lane's dedicated arm below.
    "SkipNextStep": "skip_next_step",
    "Double": "double_quantity",  # counter_doubling arm b (CR 122.1)
    "MultiplyCounter": "multiply_counter",  # counter_doubling arm c
    # Batch 12 (ADR-0035 Stage 2) — the life-total / control-exchange
    # cluster. ``SetLifeTotal`` / ``ExchangeLifeTotals`` /
    # ``ExchangeLifeWithStat`` are the CR 119.5 + 701.12c set-life family
    # (case law Magister Sphinx: becoming 10 IS gaining/losing the
    # difference); ``Double{LifeTotal}`` reuses :func:`double_target_kind`.
    # ``ExchangeControl`` is the CR 701.12b two-sided control swap (Gilded
    # Drake, Political Trickery) — the land_exchange lane reads its two
    # target filters; the creature swaps stay in gain_control's country
    # (live-extractor-verified, the b12 mandatory parity check).
    "SetLifeTotal": "set_life",  # life_total_set (CR 119.5)
    "ExchangeLifeTotals": "set_life",  # Axis of Mortality
    "ExchangeLifeWithStat": "set_life",  # Serra Avatar-family stat swap
    "ExchangeControl": "exchange_control",  # land_exchange (CR 701.12b)
    # Stage-2 closeout sweep (ADR-0035) — ``Seek`` is the DD3 Alchemy doer
    # ("the game randomly chooses a matching card from your library"); the
    # live path reads it via project.py's ``"seek"`` category row, and the
    # sweep's seek_matters lane reads the same node here. Arena-only is a
    # LEGALITY property, not a skip (deck-forge serves historic_brawl).
    "Seek": "seek",  # seek_matters (DD3)
}

# Predefined ARTIFACT token subtypes (CR 111.10 / 205.3g): a maker / sac-payoff over
# one feeds artifacts_matter even when phase carries only the subtype with an empty
# card_types (Emissary Green, Giant Opportunity). Consumed by
# ``crosswalk_signals.py`` and ``dropped_clauses.py``.
ARTIFACT_TOKEN_SUBTYPES: frozenset[str] = frozenset(
    {
        "treasure",
        "clue",
        "food",
        "powerstone",
        "gold",
        "map",
        "junk",
        "incubator",
        "blood",
        "lander",
        "mutagen",
        "vibranium",  # CR 111.10w
    }
)

OTHER = "other"

#: Where a cost concept merged onto the spell's unit comes from
#: (:attr:`ConceptNode.cost_surface`).
CostSurface = Literal["", "alternative", "keyword", "upkeep", "echo"]


@dataclass(frozen=True)
class ConceptNode:
    """A per-node decoration hanging off a preserved typed-tree position.

    ``node`` is the **verbatim** typed substrate instance (an ``other`` concept
    carries it losslessly — its ``to_dict`` still round-trips). ``role`` records
    the structural slot the node occupies within its ability unit (``effect`` for
    a resolved effect / sub-effect, ``cost`` for an activation cost, ``static``
    for a continuous-ability modification) — the per-ability granularity gate that
    keeps a *discard cost* from reading as a *discard effect*.
    """

    concept: str  # recognized concept name, or ``OTHER``
    node: TypedMirrorNode  # the verbatim typed node (lossless)
    role: str  # "effect" | "cost" | "static"
    scope: str  # "you" | "opponents" | "each" | "any"
    subject: tuple[str, ...]  # type/subtype strings the node names ("" → empty)
    raw: str  # a grounding clause (node description / "") — not identity-bearing
    # ── ADR-0035 Stage-3b (b) overlay-correction fields ───────────────────────
    # Additive overlay decorations written ONLY by the named
    # ``overlay_corrections`` stage (never by ``build_concept_tree``), so a
    # default-constructed node carries none. They correct a field the pure
    # substrate under-derives — a graveyard zone phase dropped, a blink
    # return marker — WITHOUT touching the L1 mirror ``node`` (the
    # substrate-purity invariant). ``zones`` is UNIONed onto the structurally
    # derived zones by the compat reader; ``returns_to`` names the blink
    # return destination ("battlefield"), read by no live consumer yet
    # (behavior-neutral, mirroring the OLD ``_recover_blink_returns_to``).
    #
    # ``category`` is a COMPAT-ONLY old-IR category override (a dig re-read as
    # ``cheat_play``, a swallowed exile as ``exile``). It is DELIBERATELY separate
    # from ``concept``: the signal lanes read ``concept`` (a category-flip that
    # rewrote it would silence the ``dig_until`` / ``lifegain`` signal the LIVE
    # path — which reads oracle text, not the recovered category — still emits, a
    # measured shadow-diff regression), while ``compat`` reads ``category``. So the
    # flip corrects the compat consumer WITHOUT moving the Signal seam.
    zones: tuple[str, ...] = ()
    returns_to: str = ""
    category: str = ""
    # ADR-0038 recovery provenance — the clause-grammar token that recovered
    # this node's decoration (written ONLY by the recovery stage; "" means
    # decorated straight from the typed substrate). Per-rule corpus fire
    # counts over this field are the bridge-remaining metric.
    recovered_by: str = ""
    # The recovered clause's reading (``recovery.read_clause``: type words and
    # ``CLAUSE_MARKS``) for a row whose ``scope`` / ``subject`` keep the node's
    # own meaning (``TokenRule.into_clause`` — a token's ``subject`` is the
    # token's types). Written only by the recovery stage.
    clause: tuple[str, ...] = ()
    # The keywords a residue's clause puts on a body of yours that phase parsed
    # nowhere (``recovery.residue_body_keywords``: "it gains flying until end of
    # turn", "create X 1/1 black Faerie Rogue creature tokens with flying", "put a
    # flying counter on it"), in ``reads.keyword_subject`` spelling — and, on an
    # ability's first effect, the keywords its description grants that phase
    # typed only part of (``recovery._partly_read_grant``). Written only by the
    # recovery stage.
    body_keywords: tuple[str, ...] = ()
    # The ``body_keywords`` of a residue's bodies the clause makes — a token's, an
    # animation's ("it becomes your choice of … a 1/6 Wall artifact creature with
    # defender" — Primal Clay) — never a grant onto a body already there
    # (``recovery.residue_body_keywords(made_only=True)``).
    made_body_keywords: tuple[str, ...] = ()
    # A ``pump`` decorating a perpetual power/toughness change (``crosswalk.
    # perpetual``): its ``node`` is a ``Pump`` / ``PumpAll`` view of the
    # change, with no duration: the change lasts, so ``effect_boost`` reads it as
    # timed or better, except one on the card itself (the card growing).
    perpetual: bool = False
    # A perpetual view on the card itself that an earlier effect of the same
    # ability put onto the battlefield ("Return ~ from your graveyard to the
    # battlefield tapped. It perpetually gets +1/+1" — Vladimir and Godfrey):
    # recursion that grows the card, no mana sink of a creature already there.
    returned_self: bool = False
    # A parked perpetual power/toughness raise on cards of yours outside the
    # battlefield (written only by the recovery stage, ``recovery.
    # mark_perpetual_cards``): what it lands on, one entry per subject — a zone
    # (``Hand`` / ``Graveyard`` / ``Library``), ``Everywhere`` for every card
    # you own, or ``Earlier`` for a card an earlier instruction named ("it",
    # "that card", "the duplicate"), which ``crosswalk.perpetual.
    # card_boost_zones`` locates by the chain's structure.
    perpetual_cards: tuple[str, ...] = ()
    # The zone a parked instruction moves its cards into ("conjure X duplicates
    # of it into exile", "shuffle those duplicates into your library"), written
    # only by the recovery stage: a zone move of the chain's object that phase
    # left untyped.
    moves_to: str = ""
    # A parked rider the owner's no-value list holds, written only by the
    # recovery stage (``recovery.mark_perpetual_cards``) and read by the
    # coverage rows (``unit_text.parked_clauses``): ``parked_marks.
    # PRISMATIC_RIDER`` for "it perpetually gains prismatic" on a card an
    # earlier instruction of the same chain conjured or drafted (the owner's
    # decision 71). The node keeps its concept, so no other read moves.
    no_value: str = ""
    # Whether the effect acts on every object its filter names, a mass effect
    # phase types as one object ("Regenerate each creature you control" — Wrap
    # in Vigor; "All permanents you control phase out" — Teferi's Protection),
    # written only by the recovery stage (``recovery.mark_populations``) and
    # read by ``reads.acts_on_a_group``.
    population: bool = False
    # Whether the effect's token filter names only the tokens created with
    # the card itself ("destroy all tokens created with this enchantment" —
    # Tombstone Stairwell; CR 607.2c: linked to the card's own ability that
    # made them, whoever controls them), which phase types as every token,
    # written only by the recovery stage (``recovery.mark_created_with``) and
    # read by ``reads.names_tokens_it_made``.
    created_with_it: bool = False
    # What the ability's text says of a sacrifice phase types on an "it"
    # (``Sacrifice{target: ParentTarget}``, written for "sacrifice it", "its
    # controller sacrifices it" and a misbound "sacrifice this creature"
    # alike): ``"controller"`` or ``"card"``, written only by the recovery
    # stage (``recovery.mark_sacrificed_its``) and read by the links.
    sacrificed_it: str = ""
    # What the ability's own text states that no node of its typed ability
    # carries (written only by the recovery stage, ``recovery.mark_unread``,
    # read by ``clause_grammar.unread_limits``): ``"a condition"`` ("If that
    # card has the chosen name, ~ deals 2 damage" — Cursed Scroll, typed with
    # no condition) or ``"a narrowing"`` ("target permanent of the chosen
    # color" — Pentarch Paladin, typed as any permanent). The links count such
    # an ability once.
    unread: tuple[str, ...] = ()
    # What the links read of a clause phase left unparsed, read ONCE from the
    # node's own ``raw`` by the recovery stage (``recovery.recover_concepts``,
    # on every node it recovers), so no link reads the clause's text (ADR-0070,
    # "link code reads the tree, never a clause's text"): whether the clause
    # opens on a trigger event of its own ("Whenever you reveal a nonland card
    # this way, …", ``clause_grammar.opens_on_an_event``); the fixed damage it
    # states ("~ deals 1 damage to any target", ``clause_grammar.
    # stated_damage``); on a ``discard`` node, the cards it takes where the
    # clause states a count alone (``clause_grammar.parked_discard_count``)
    # and its "unless" (``reads.parked_unless_discard``); and on a row whose
    # node keeps the overlay's own decoration (``TokenRule.bare_reading``: a
    # fight), the clause's reading with no row's own reads
    # (``recovery.read_clause``).
    opens_on_event: bool = False
    stated_damage: int | None = None
    discard_count: int | None = None
    unless_discard: UnlessDiscard | None = None
    bare_reading: tuple[str, ...] = ()
    # Where a cost concept merged onto the spell's unit comes from when it is
    # no cost every cast pays: ``"alternative"`` (a ``casting_options``
    # alternative cost, CR 118.9: paid "rather than" the mana cost, by choice),
    # ``"keyword"`` (a keyword's own cost: flashback, morph, blitz, entwine),
    # ``"upkeep"`` (cumulative upkeep's payment to keep the permanent, due at
    # each of your upkeeps, CR 702.24a) or ``"echo"`` (echo's, due once, CR
    # 702.30a). ``""`` for an activation cost and a spell's additional cost.
    # A read that prices what casting the card always costs skips the marked
    # ones (``job_quality.removal._spell_sacrifices``).
    cost_surface: CostSurface = ""
    # What a parked add of mana adds and who adds it, where phase has no typed
    # form for it ("Add one mana of any type that land could produce" — Benthic
    # Explorers), and how many mana tokens a parked creation makes ("create a
    # number of Treasure tokens equal to the other result" — Reckless
    # Endeavor): the shared clause grammar's readings
    # (``clause_grammar.parked_mana`` / ``parked_token_count``), written only by
    # the recovery stage (``recovery.mark_parked_adds``) and read by the mana
    # links (``links.mana``).
    parked_mana: ParkedMana | None = None
    parked_tokens: ParkedTokens | None = None

    @property
    def reading(self) -> tuple[str, ...]:
        """A recovered clause's reading — its type words and ``CLAUSE_MARKS`` —
        whichever field its recovery row wrote it to (``clause`` for an
        ``into_clause`` row, ``subject`` otherwise). The one read a lane makes of
        a recovered node's marks."""
        return self.clause or self.subject


@dataclass(frozen=True)
class FieldCorrection:
    """One phase field an overlay-correction arm re-reads (ADR-0035 Stage-3b (b)).

    For a node with NO :class:`ConceptNode` to decorate — a static def, a trigger
    def, a target filter. Phase parsed the node but stamped one field wrong —
    "that creature doesn't untap" as ``affected: SelfRef``, "that player
    controls" as ``controller: You``. A wrong field on an effect that does have a
    ``ConceptNode`` is that node's decoration instead (``scope`` / ``subject``
    marks), never a correction here. ``node`` is the phase node, kept by identity
    and never written; ``value`` is the corrected reading: another phase node of
    the same tree (the filter the field should have named), or a tag string
    (:data:`ANAPHORIC`, ``"SelfRef"``, a counter kind). ``arm`` names the
    :mod:`~mtg_utils._card_ir.overlay_corrections` arm that wrote it. Read through
    the shared reads that take the unit (``filter_controller(filt, unit)``,
    ``static_affected(sdef, unit)``) or :meth:`AbilityUnit.corrected`."""

    node: TypedMirrorNode
    field: str
    value: object
    arm: str


@dataclass(frozen=True)
class AbilityUnit:
    """One ability of the card — the per-ability join scope (granularities a/b).

    A unit is one entry of phase's ``abilities`` (activated/spell/static-on-an-
    ability), ``triggers`` (a triggered ability — ``trigger_event`` derived from
    its ``mode`` + zone/recipient), ``static_abilities`` (a continuous ability —
    its ``modifications`` become ``static``-role concepts), ``replacements``, or
    a KEYWORD's own effect payload (``root.keywords`` — CR 702's own-effect
    idiom, e.g. Cumulative Upkeep's "Add {R}"; see
    :func:`_keyword_effect_units`, distinct from a keyword's alternative-cost
    PayLife leaf which merges onto an ``"ability"``-origin unit instead).
    ``node`` is the verbatim typed ability node (the preserved tree position).
    """

    origin: str  # "ability" | "trigger" | "static" | "replacement" | "keyword"
    index: int
    node: TypedMirrorNode
    kind: str | None  # phase ability ``kind`` (Activated/Spell/Static/…) or None
    trigger_event: str | None  # derived event for a trigger unit, else None
    effects: tuple[ConceptNode, ...]  # role=effect (the effect+sub_ability chain)
    costs: tuple[ConceptNode, ...]  # role=cost (activation costs)
    statics: tuple[ConceptNode, ...]  # role=static (continuous modifications)
    # Written only by the overlay-correction stage (see :class:`FieldCorrection`).
    corrections: tuple[FieldCorrection, ...] = ()

    def correction(self, node: object, name: str) -> FieldCorrection | None:
        """The :class:`FieldCorrection` an arm wrote for ``node``'s ``name``."""
        for fc in self.corrections:
            if fc.node is node and fc.field == name:
                return fc
        return None

    def corrected(self, node: object, name: str) -> object:
        """``node``'s ``name`` field as the overlay corrections read it: the
        corrected value when an arm re-read it, else phase's own. Only a def's or
        a filter's field is ever corrected here (:class:`FieldCorrection`); an
        effect's wrong field is its ``ConceptNode`` decoration."""
        fc = self.correction(node, name)
        return fc.value if fc is not None else getattr(node, name, None)

    def corrected_tag(self, node: object, name: str) -> str | None:
        """The tag of :meth:`corrected` — a corrected tag string as is."""
        value = self.corrected(node, name)
        return value if isinstance(value, str) else tag_of(value)

    def iter_concepts(self) -> Iterator[ConceptNode]:
        """Every concept-node in this unit (effects, costs, statics)."""
        yield from self.effects
        yield from self.costs
        yield from self.statics

    def effect_concepts(self, concept: str) -> tuple[ConceptNode, ...]:
        """The role=effect concept-nodes in THIS unit matching ``concept``.

        The per-ability sibling-co-occurrence gate (granularity a): reads only
        resolved effects, so an activation *cost* of the same kind never counts.
        """
        return tuple(c for c in self.effects if c.concept == concept)

    def has_effect(self, concept: str) -> bool:
        """Whether THIS unit has a role=effect concept-node named ``concept``."""
        return any(c.concept == concept for c in self.effects)

    def iter_typed(self) -> Iterator[TypedMirrorNode]:
        """Every typed mirror node under THIS unit — the per-unit deep walk, for
        a gate that must read a node against its own unit (its root, origin)."""
        yield from iter_typed_nodes(self.node)

    def static_defs(self) -> Iterator[TypedMirrorNode]:
        """Every static-ability def under THIS unit (the unit node itself when it
        is one, plus the defs nested in a granted/emblem static list)."""
        yield from iter_static_defs(self.node)


class ModeLimits(NamedTuple):
    """What a modal spell's or ability's text says of how many modes one use takes
    beside the count for its own cost (:func:`modal_choices`)."""

    #: How many a stated condition lets it take instead ("if you control a Wizard as
    #: you cast this spell, you may choose two instead", CR 700.2d), 0 with none.
    more: int = 0
    #: That condition's node.
    when: object = None
    #: What one use may spend on modes where one may be taken more than once (CR
    #: 700.2d): the {P} of a pawprint spell (CR 700.2i), the count of "choose three.
    #: You may choose the same mode more than once"; 0 where none may.
    budget: int = 0
    #: What each mode takes of it, in printed order.
    prices: tuple[int, ...] = ()
    #: Whether each mode is taken once in a game, one after another ("choose one that
    #: hasn't been chosen").
    once: bool = False


#: The limits of a spell or ability that is no modal one, or says none.
NO_LIMITS = ModeLimits()


@dataclass(frozen=True)
class ConceptTree:
    """The whole-card overlay: the card's ability units, tree position preserved.

    ``units`` is the per-ability join surface (granularities a/b). The whole-card
    joins (granularity c) read across all units via :meth:`iter_concepts` /
    :meth:`has_effect`.
    """

    name: str
    oracle_id: str
    units: tuple[AbilityUnit, ...] = field(default_factory=tuple)
    card_types: tuple[str, ...] = ()  # the card's own core types (Creature / Land …)
    card_subtypes: tuple[str, ...] = ()  # the card's own subtypes (Saga / Elf …)
    # b14 (§0 deepening-start-minimal): the card's own supertypes (Legendary /
    # Snow — CR 205.4) and its phase-derived mana value (``mana_cost.generic +
    # len(shards)``, 0 when the cost is null — CR 202.3). Added ONLY for the
    # wants_cloning membership gates; phase cmc can differ from bulk cmc on odd
    # frames (logged shadow-diff data, not chased).
    card_supertypes: tuple[str, ...] = ()
    cmc: int = 0
    #: The colours of this face (CR 202.2, 202.2e), phase's words ("Black"): its
    #: colour override, else those of its mana cost's symbols.
    card_colours: tuple[str, ...] = ()
    # b16 (§16 one_punch, deepening-start-minimal): the card's own FIXED printed
    # power (None for CDA/dynamic ``*`` powers) and whether the face carries a
    # REAL printed mana cost (phase tags transform backs / meld results
    # ``NoCost`` — their mana value lives on the FRONT face, so a NoCost face
    # must never enter a power-for-cost numeric gate; CR 202.3b treats the back
    # face's mana value as the front's).
    power: int | None = None
    # The card's own fixed printed toughness, as ``power`` (``None`` for a
    # ``*`` or no toughness): whether its own sweep of N damage or -N/-N kills
    # it (``links.deaths``: Infected Vermin, a 1/1, and its "1 damage to each
    # creature").
    toughness: int | None = None
    has_printed_cost: bool = False
    # The phase record's face oracle text (``S_Root.oracle_text``), verbatim.
    # Carried for the b12 SANCTIONED byte-identical mirror ports (the live
    # kept-regex lanes: entered_attacker, color_change, the
    # stax residues, …) — those lanes strip reminder parens and re-run the
    # EXACT live constants; every structural lane stays a typed read.
    oracle: str = ""
    # A Case's "To solve" (phase's own typed ``solve_condition``): no unit holds it.
    solve_condition: object = None
    # ADR-0039 W8 (deepening-start-minimal, the b16 precedent): the CR 100.2a
    # deck copy-limit relaxation ("A deck can have any number of cards named
    # X" / "up to N cards named X" — Relentless Rats, Hare Apparent, Seven
    # Dwarves). Read off ``root.deck_copy_limit`` (``Unlimited`` or ``UpTo``
    # with a bound >= 2 — ``UpTo:1``, Vazal's Megalegendary, RESTRICTS to one
    # copy and is excluded), the SAME phase field the old-IR
    # ``card_ir._allows_many_copies`` reads off the raw record. copy_limit is
    # the only consumer today; a card-level bool (not a per-unit concept) since
    # the field is a whole-card deck-construction property, not tied to any
    # one ability.
    many_copies: bool = False
    # The bound of an ``UpTo`` copy limit ("A deck can have up to seven cards
    # named Seven Dwarves" — ``UpTo{data: 7}``), None otherwise. With
    # ``many_copies`` it splits the relaxation three ways: unlimited
    # (``many_copies`` and no cap — Relentless Rats), capped (Seven Dwarves 7,
    # Nazgûl 9), or none. ``UpTo:1`` (Vazal's Megalegendary) carries cap 1 with
    # ``many_copies`` False. ``card_classify.named_card_cap`` /
    # ``has_any_number_exemption`` read it for ``legality_audit.card_copy_limit``.
    deck_copy_cap: int | None = None
    # The card's printed partner abilities (CR 702.124a), one per ``Partner``
    # keyword on ``root.keywords``: ``(variant, data)`` — ``("Generic", "")``,
    # ``("With", "Rory Williams")``, ``("FriendsForever", "")``,
    # ``("CharacterSelect", "")``, ``("ChooseABackground", "")``,
    # ``("DoctorsCompanion", "")``, and ``("Group", "Survivors")`` for a
    # partner—[text] group phase collapses to Generic (corrected at build, see
    # ``PARTNER_GROUPS_PHASE_COLLAPSES``). A card may print two (Amy Pond: Doctor's
    # companion AND partner with Rory Williams — CR 702.124g). Root-level like
    # ``card_enchant_filter``: no ability unit carries it.
    card_partner_kinds: tuple[tuple[str, str], ...] = ()
    # Phase's ``root.is_commander``: whether the card can be your commander in the
    # Commander variant -- a legendary creature, Vehicle or Spacecraft (CR 903.3),
    # or a card whose own text says it can (Teferi, Temporal Archmage; Grist, the
    # Hunger Tide, per its ruling). ``card_classify.is_commander`` reads it for the
    # text half.
    can_be_commander: bool = False
    # ADR-0039 grammar sprint (task #82, deepening-start-minimal): a modal
    # SPELL's card-root ``modal.mode_descriptions`` (CR 700.2 "choose one"),
    # positionally paired with ``root.abilities`` — the REAL per-mode English
    # phase carries at the ROOT, never on the mode ability's own (frozen,
    # unwritable) ``description`` field (Fatal Lore, Season of the Burrow).
    # A TRIGGER's modal branches carry the same pairing one level down
    # (``execute.modal``/``execute.mode_abilities``, reachable directly off
    # the owning unit's own node — see :func:`modal_mode_description`), so
    # only the card-root shape needs a ``ConceptTree`` field. Empty for every
    # non-modal card (the overwhelming majority) — cheap, additive, mirrors
    # the b16 field-addition precedent (``power``/``has_printed_cost``).
    card_modal_mode_descriptions: tuple[str, ...] = ()
    # How many times one cast of a modal spell can choose each mode, paired
    # with ``root.abilities`` by index as the descriptions are: where the
    # card-root ``modal`` allows a repeat (CR 700.2d: the spell "is treated as
    # if that mode appeared that many times in sequence"), its ``max_choices``
    # ("Choose three. You may choose the same mode more than once." — Fiery
    # Confluence: 3 each), or for a pawprint spell the {P} budget over the
    # mode's own pawprints ("Choose up to five {P} worth of modes" — Season of
    # Gathering's two-pawprint wipe: 2); empty where no mode repeats.
    card_mode_times: tuple[int, ...] = ()
    # The mana value of each mode's own additional cost on a spree or tiered
    # spell (CR 702.172a / 702.183a: "as an additional cost to cast this spell,
    # pay the costs associated with those modes"), from the card-root
    # ``modal.mode_costs``, paired with ``root.abilities`` by index as the
    # descriptions are (Final Showdown's "Destroy all creatures" costs {3}{W}{W}
    # beyond its {W}). Empty when the modes carry no cost of their own.
    card_modal_mode_costs: tuple[int, ...] = ()
    # The printed ``Enchant`` keyword's whole filter (CR 303.4a), controller
    # included: "Enchant artifact you control" (Hardlight Containment) names
    # your own artifact. Read off ``root.keywords``'s ``Enchant`` variant (a
    # root-level array, never surfaced on any :class:`AbilityUnit`); None for a
    # card with no Enchant keyword. :attr:`card_enchant_core_types` is its type
    # words.
    # Held as the raw filter node, unlike the plain-valued ``card_*`` fields:
    # its readers run the same filter reads they run over a unit's nodes
    # (``filter_controller``, the every-arm type walk), and a projection would
    # be a second filter shape to keep in step. Trees are built per process
    # from phase's records and never persisted, so the node holds no stale
    # shape.
    card_enchant_filter: object | None = None
    # A printed Enchant line that narrows the creature ("with power 3 or less",
    # "red or green") on a face whose record gives no ``Enchant`` keyword: no node
    # holds the restriction, so this mark says one is there
    # (:func:`_enchant_unread`; ``test_enchant_unread_canary``).
    card_enchant_unread: bool = False
    # The condition of each card-root ``modal.constraints`` entry that raises
    # how many modes you may choose (``ConditionalMaxChoices``, CR 700.2): Soul
    # Transfer's "If you control an artifact and an enchantment as you cast
    # this spell, you may choose both instead". Root-level like the mode
    # descriptions; no ability unit carries it. Raw condition nodes, for the
    # reason ``card_enchant_filter`` is: the condition-population walk reads
    # them as it reads a unit's conditions.
    card_modal_conditions: tuple[object, ...] = ()
    # How many modes one cast of a modal spell takes for its own cost alone
    # (:func:`modal_choices`), None for a spell that is no modal one (or whose
    # mode is chosen at random).
    card_modal_choices: int | None = None
    # What else its text says of how many it takes (:func:`mode_limits`).
    card_mode_limits: ModeLimits = NO_LIMITS
    # The condition of each card-root ``casting_restrictions`` entry that lets
    # you cast the card only while it holds (``RequiresCondition``, CR 601.3: a
    # player can begin to cast a spell only if no rule or effect prohibits it):
    # Feast of Blood's "Cast this spell only if you control two or more
    # Vampires". Raw condition nodes, read like ``card_modal_conditions``.
    card_cast_conditions: tuple[object, ...] = ()
    # The condition of each card-root ``casting_options`` entry that offers an
    # alternative cost only while it holds (``kind='AlternativeCost'``, CR
    # 118.9): Invigorate's "If you control a Forest, rather than pay this
    # spell's mana cost, you may have an opponent gain 3 life". Raw condition
    # nodes, read like ``card_cast_conditions``.
    card_alt_cost_conditions: tuple[object, ...] = ()
    # One entry per card-root ``casting_options`` entry that lets you cast the
    # card as though it had flash (``kind='AsThoughHadFlash'``, CR 702.8a: flash
    # lets you cast it "any time you could cast an instant"): its condition node,
    # or ``None`` when it has none. Necromancy's "You may cast this spell as
    # though it had flash" (``None``), Crashing Tide's "This spell has flash as
    # long as you control a Merfolk", Molten Exhale's behold for flash (a cost,
    # no condition). No ability unit carries it.
    card_flash_options: tuple[object | None, ...] = ()
    # The mana values of the card's own unconditional alternative casting costs
    # (``reads.CURVE_COST_KEYWORDS`` — warp, evoke, dash, blitz, prototype,
    # impending), read off ``root.keywords`` like ``card_enchant_filter``: the
    # cost a deck can plan its curve on when it's below the printed mana value.
    card_curve_costs: tuple[int, ...] = ()
    # Every other way the card's printed keywords let you pay for it
    # (``cost_text.keyword_alt_costs``: suspend, evoke, flashback, buyback, morph,
    # ninjutsu …), in keyword order, with the printed cost and what the rules
    # make of the payment (alternative / additional / special action / ability);
    # plus the keywords phase drops, recovered by ``_dropped_keyword_costs``.
    card_alt_costs: tuple[AltCost, ...] = ()
    # The card's printed keyword abilities as phase names them (``Flashback``,
    # ``Rebound``, ``JumpStart``, ``Embalm`` …), in ``root.keywords`` order — the
    # keywords phase leaves to its rules engine rather than expanding into ability
    # units (flashback's cast permission, rebound's exile), which a read can only
    # see by name, plus the ones ``_dropped_keyword_costs`` recovers from a residue
    # (Escape Velocity's escape, in its lowercase kind). Fold with
    # ``reads.normalised_keyword_name`` to compare.
    card_keywords: tuple[str, ...] = ()
    # The type words of each printed keyword whose parameter is an object filter
    # or a bare creature type, as ``(keyword, core types + subtypes)`` in
    # ``root.keywords`` order: "Affinity for planeswalkers" → ``("Affinity",
    # ("Planeswalker",))`` (CR 702.41a: "This spell costs {1} less to cast for
    # each [text] you control"); "Goblin offering" → ``("Offering",
    # ("Goblin",))``. ``card_keywords`` keeps only the name.
    card_keyword_types: tuple[tuple[str, tuple[str, ...]], ...] = ()
    # A keyword whose number is counted ("firebending X, where X is ..."): phase's
    # own typed quantity.
    card_keyword_quantities: tuple[tuple[str, object], ...] = ()
    # Each printed keyword whose parameter is a fixed number, as ``(keyword,
    # N)`` in ``root.keywords`` order: "Firebending 2" → ``("Firebending",
    # 2)`` (CR 702.189a: "add N {R}"); "Crew 3" → ``("Crew", 3)`` (CR 702.122a:
    # "total power N or greater"); "Saddle 1" → ``("Saddle", 1)`` (CR 702.171a).
    # ``card_keywords`` keeps only the name.
    card_keyword_amounts: tuple[tuple[str, int], ...] = ()
    # Each printed ward's cost, as phase writes the keyword's parameter, in
    # ``root.keywords`` order ("Ward {2}": a ``Mana`` node over its cost; "Ward—
    # Pay 3 life": ``PayLife``; CR 702.21a). ``card_keywords`` keeps only the name.
    card_ward_costs: tuple[object, ...] = ()
    # Each printed protection-from or hexproof-from keyword's quality, as
    # ``(keyword, parameter)`` in ``root.keywords`` order: "Protection from
    # black" → ``("Protection", {Color: Black})`` (CR 702.16a), "hexproof from
    # artifacts" → ``("HexproofFrom", ...)`` (702.11d). ``card_keywords`` keeps
    # only the name.
    card_protections: tuple[tuple[str, object], ...] = ()
    # A planeswalker's printed starting loyalty (CR 306.5b), ``None`` for
    # every other card and for a variable one: a loyalty ability costing more
    # than it is an ultimate (``reads.is_ultimate``).
    card_loyalty: int | None = None

    @property
    def card_enchant_core_types(self) -> tuple[str, ...]:
        """The core TYPE words of the card's printed ``Enchant`` keyword filter
        (CR 303.4a — "Enchant creature", "Enchant creature card in a
        graveyard": Animate Dead / Dance of the Dead), so a reanimation
        trigger's ``ChangeZone(target=AttachedTo())`` — CR 303.4f: the Aura
        carries no target filter of its own once attached, the type constraint
        lives SOLELY on this printed keyword — can cross-reference the type
        this ``AttachedTo`` binder implicitly restricts to
        (:func:`_creature_recursion`'s own cross-ref). Empty for every non-Aura
        card and for an Enchant filter this narrow read doesn't resolve."""
        if self.card_enchant_filter is None:
            return ()
        return filter_core_types(self.card_enchant_filter)

    def is_type(self, core: str) -> bool:
        """Whether the card itself has core type ``core`` (Creature / Land / …).

        The whole-card type gate the reanimator (is-creature) and ramp (is-land)
        lanes read off the typed ``card_type`` — never a re-grepped type line.
        """
        return core in self.card_types

    def iter_concepts(self) -> Iterator[ConceptNode]:
        """Every concept-node across every unit (the whole-card scan)."""
        for unit in self.units:
            yield from unit.iter_concepts()

    def effect_concepts(self, concept: str) -> tuple[ConceptNode, ...]:
        """Every role=effect concept-node named ``concept``, whole-card."""
        out: list[ConceptNode] = []
        for unit in self.units:
            out.extend(unit.effect_concepts(concept))
        return tuple(out)

    def has_effect(self, concept: str) -> bool:
        """Whether ANY unit has a role=effect concept named ``concept``."""
        return any(u.has_effect(concept) for u in self.units)

    # ── The gap-predicate vocabulary (ADR-0047) ────────────────────────────────
    # Every "does the substrate already carry X?" question a recovery row, a
    # synthesis arm, a ledgered bridge or a lane asks is one of these reads. A gate
    # composes them; it never re-walks the tree in its own idiom.

    def iter_units(self, *origins: str) -> Iterator[AbilityUnit]:
        """The card's ability units, optionally only those whose ``origin`` is
        one of ``origins`` — the unit-context read. A gate that must judge a node
        against its own unit (a trigger's mode and condition, a static's mode
        fields, an effect's owning wrapper) takes the unit from here and reads it
        through the unit's own presence reads (:meth:`AbilityUnit.iter_typed`,
        :meth:`AbilityUnit.static_defs`, ``effects``), never a raw walk."""
        for unit in self.units:
            if not origins or unit.origin in origins:
                yield unit

    def iter_units_and_granted_triggers(self) -> Iterator[AbilityUnit]:
        """The card's ability units, each followed by a unit of its own for every
        trigger it grants (``reads.iter_granted_triggers`` — CR 113.1a:
        "Abilities can also be granted to objects by rules or effects"), built by
        :func:`trigger_def_unit`: "Equipped creature has 'At the beginning of
        your upkeep, draw a card'" (Avarice Amulet) reads like a printed upkeep
        trigger. An emblem's trigger is no grant: an ultimate's emblem fills no
        slot the card plays in (the tutor read's footing)."""
        for unit, _granted in self.iter_units_with_grants():
            yield unit

    def iter_units_with_grants(
        self,
    ) -> Iterator[tuple[AbilityUnit, GrantedTrigger | None]]:
        """:meth:`iter_units_and_granted_triggers`, each unit paired with the
        :class:`GrantedTrigger` it was built from (``None`` for the card's own
        unit), so a read can ask who holds a granted trigger: its controller is
        the grantee's (CR 603.3a)."""
        for unit in self.units:
            yield unit, None
            for granted in iter_granted_triggers(unit):
                yield trigger_def_unit(granted.trigger), granted

    def iter_typed(self) -> Iterator[TypedMirrorNode]:
        """Every typed mirror node under every unit — the whole-card deep walk."""
        for unit in self.units:
            yield from unit.iter_typed()

    def has_typed(self, *tags: str) -> bool:
        """Whether ANY typed node anywhere in the card carries one of ``tags``."""
        return any(tag_of(n) in tags for n in self.iter_typed())

    def has_concept(
        self,
        concept: str,
        *,
        role: str | None = None,
        scope: str | None = None,
        subject: str | None = None,
    ) -> bool:
        """Whether ANY concept-node is named ``concept`` (optionally in ``role``,
        with ``scope``, naming ``subject``) — the overlay-level presence read."""
        for c in self.iter_concepts():
            if c.concept != concept:
                continue
            if role is not None and c.role != role:
                continue
            if scope is not None and c.scope != scope:
                continue
            if subject is not None and subject not in c.subject:
                continue
            return True
        return False

    def has_static_mode(self, *tags: str) -> bool:
        """Whether ANY static-origin unit's mode discriminator is one of ``tags``."""
        return any(
            u.origin == "static" and static_mode_tag(u.node) in tags for u in self.units
        )

    def has_trigger(self, *events: str) -> bool:
        """Whether ANY trigger unit fires on one of the derived ``events``."""
        return any(u.trigger_event in events for u in self.units)

    @cached_property
    def unimplemented(self) -> tuple[TypedMirrorNode, ...]:
        """Every ``Unimplemented`` residue node on the card, walked once and kept:
        the ledger's ~150 gap reads and the parked-residue lane reads all filter
        this instead of re-walking the tree."""
        return tuple(n for n in self.iter_typed() if tag_of(n) == "Unimplemented")

    def residues(self, name: str | None = None) -> Iterator[str]:
        """The descriptions of phase's ``Unimplemented`` residue nodes — every
        typed node phase parked rather than parsed — optionally only those whose
        phase ``name`` is ``name`` (``"static_structure"``, ``"effect_structure"``,
        ``"Unsupported unless clause"``, …). The read every gap-gated text bridge
        keys on: a residue present means the clause survives only as text."""
        for n in self.unimplemented:
            if name is not None and not residue_is(n, name):
                continue
            yield getattr(n, "description", "") or ""

    def has_residue(self, name: str | None = None) -> bool:
        """Whether phase left ANY ``Unimplemented`` residue (of ``name``)."""
        return next(self.residues(name), None) is not None

    def effect_residues(self, name: str | None = None) -> Iterator[str]:
        """The descriptions of the ``Unimplemented`` residues sitting in an
        ability's EFFECT position (a unit's ``effects`` chain), optionally only
        those whose phase ``name`` is ``name``. The narrower sibling of
        :meth:`residues` for a clause phase parks as a resolved effect: a
        cost, trigger-condition or static residue elsewhere on the card never
        counts."""
        for unit in self.units:
            for c in unit.effects:
                if tag_of(c.node) != "Unimplemented":
                    continue
                if name is not None and not residue_is(c.node, name):
                    continue
                yield getattr(c.node, "description", "") or ""

    def hollow_statics(self) -> Iterator[str]:
        """The descriptions of phase's HOLLOW static defs — a static ability def
        phase built (``affected: SelfRef``) but left with an EMPTY
        ``modifications`` list, so the clause survives only in the def's own
        ``description`` (Siege Behemoth, Illusionist's Gambit; Camel since
        v0.94.0). The static-side sibling of :meth:`residues`: no
        ``Unimplemented`` node marks this gap, so a gap-gated text bridge keys
        on the hollow def instead. (An emblem's unparsed static is
        :meth:`hollow_emblem_statics`.)"""
        for unit in self.units:
            for sdef in unit.static_defs():
                if tag_of(getattr(sdef, "affected", None)) != "SelfRef":
                    continue
                if getattr(sdef, "modifications", None):
                    continue
                yield getattr(sdef, "description", "") or ""

    def other_static_modes(self) -> Iterator[str]:
        """The descriptions of the static defs phase leaves as an ``Other``
        mode: a line it names but doesn't model, the clause only in the def's
        ``description`` (phase v0.131.0's fail-closed form of "can't be the
        target of [some] spells" — Tomik, Distinguished Advokist's lands shield,
        Fiendslayer Paladin; ``reads.targeting_shields`` reads those). A sibling
        of :meth:`hollow_statics`."""
        for unit in self.units:
            for sdef in unit.static_defs():
                if static_mode_tag(sdef) == "Other":
                    yield getattr(sdef, "description", "") or ""

    def hollow_emblem_statics(self) -> Iterator[str]:
        """The descriptions of an emblem's UNPARSED statics: phase's placeholder
        ``EmblemStatic`` mode with no ``affected`` and no modifications, the
        clause only in its ``description`` (Ajani Steadfast's "If a source would
        deal damage to you or a planeswalker you control, prevent all but 1 of
        that damage"; CR 114.4: abilities of emblems function in the command
        zone). Kept apart from :meth:`hollow_statics`, whose bridges were
        censused without these."""
        for unit in self.units:
            for sdef in unit.static_defs():
                if getattr(sdef, "mode", None) != "EmblemStatic":
                    continue
                if getattr(sdef, "modifications", None):
                    continue
                yield getattr(sdef, "description", "") or ""

    def unknown_trigger_modes(self) -> Iterator[str]:
        """The phrases of phase's ``Unknown`` trigger modes — a trigger whose
        event phase couldn't classify, the event surviving only as the mode's
        own text (Hero of Bretagard's "Whenever one or more cards are put into
        exile from your hand or …"). The trigger-side sibling of
        :meth:`residues`."""
        for unit in self.units:
            mode = (
                getattr(unit.node, "mode", None) if unit.origin == "trigger" else None
            )
            if (
                isinstance(mode, MirrorVariant)
                and mode.key == "Unknown"
                and isinstance(mode.inner, str)
            ):
                yield mode.inner

    @property
    def is_text_only(self) -> bool:
        """Whether the card carries NO phase-parsed unit at all — a text-only face
        tree (ADR-0038 W2c) or a tree whose only units are synthesized — so every
        typed read is empty and only the oracle text is left to read."""
        return all(u.origin == "synth" for u in self.units)


def iter_nested_token_effects(node: object) -> Iterator[ConceptNode]:
    """Every ``Token`` effect (CR 701.7 Create) reachable ANYWHERE under
    ``node`` — a token-maker buried inside a granted static/triggered
    ability (Presence of Gond's Aura grant, Squirrel Nest / Spawning
    Grounds / Leafdrake Roost's land-animator grants, "Commander creatures
    you own have '...'" — Veteran Soldier / Feywild Visitor), a
    ``CreateEmblem`` (Kiora, the Crashing Wave's -5 Kraken emblem), a Saga
    chapter (Urza's Saga's chapter II), or a dice-roll/coin-flip modal
    branch (Swarming Goblins, Bottle of Suleiman) — none of which the flat
    per-unit ``AbilityUnit`` walk ever surfaces as its own unit-level
    effect. Decorated the same way a top-level effect is
    (:func:`_decorate_effect`), so ``token_maker``'s existing scope/subject
    reads apply unchanged (CR 111.2: no explicit recipient field on the
    granted definition defaults to the activator, "you"). The
    :func:`has_nested_fight` / :func:`iter_nested_trigger_defs` sibling —
    corpus-verified no false hit off a token-COPY clause (``CopyTokenOf`` /
    ``Populate`` / ``BecomeCopy`` never nest a ``Token`` tag of their own,
    so the ``token_copy_makers`` boundary holds, CR 707).
    """
    for n in _iter_typed_nodes(node):
        if tag_of(n) != "Token":
            continue
        decorated = _decorate_effect(n, role="effect")
        if decorated is not None:
            yield decorated


def iter_nested_granted_effect_concepts(node: object) -> Iterator[ConceptNode]:
    """Every role=effect :class:`ConceptNode` reachable inside ANY granted-
    ability/trigger body under ``node`` (see :func:`iter_nested_granted_bodies`)
    — walks each yielded body through the SAME effect/sub_ability/execute/
    mode_abilities chain a top-level unit's own effects walk uses
    (:func:`walk_effect_chain`), so a granted ABILITY's
    ``definition.effect`` (Arc Spitter's Equip-granted damage ability,
    Lavamancer's Skill / Pathway Arrows / Shuriken's Aura/Equipment-granted
    damage abilities) and a granted TRIGGER's ``execute.effect`` (Tyrant's
    Familiar's Lieutenant-granted attack trigger, Showstopper's until-end-
    of-turn dies-trigger grant) both decorate identically — a multi-step
    granted ability's ``sub_ability`` chain (Deadeye Navigator's soulbond
    exile-then-return: ``definition.effect`` is the Exile leg,
    ``definition.sub_ability.effect`` is the Battlefield-return leg)
    decorates too. task #86's ``direct_damage``/``removal``/
    ``blink_flicker`` structural fallback — the flat per-unit
    ``effect_concepts`` walk never surfaces any of these as a top-level
    concept of their own (CR 113.3 / 605 / 611).
    """
    for _kind, body in iter_nested_granted_bodies(node):
        recovered = body.__dict__.get(GRANTED_RECOVERY_ATTR)
        yield from recovered if recovered is not None else walk_effect_chain(body)


#: Where the recovery stage (an overlay stage built on this module) leaves a
#: granted body's effect concepts with its residues re-decorated (Shackles of
#: Treachery's granted "destroy target Equipment attached to it"), for
#: :func:`iter_nested_granted_effect_concepts` to serve. An attribute beside the
#: node's fields, never a field of the mirror; data the build leaves, not a read's
#: memo, so it is outside ``reads.MEMO_ATTR_PREFIX`` and a stored tree keeps it.
GRANTED_RECOVERY_ATTR = "_ir_granted_recovered"

#: Where the recovery stage leaves its reading of a cost phase could not parse
#: (an ``Unimplemented`` node): ``(what, tag)``, what it gives up and the tag of
#: the cost leaf phase types for it elsewhere ("Remove a +1/+1 counter or a
#: charge counter from a permanent you control" — Ion Storm: ``("other_counters",
#: "RemoveCounter")``), read by :func:`unparsed_cost_reading`. An attribute
#: beside the node's fields, as :data:`GRANTED_RECOVERY_ATTR` is.
UNPARSED_COST_ATTR = "_ir_unparsed_cost"


#: Set by ``recovery.mark_unparsed_costs`` on a cost phase could not parse that exiles
#: other copies of the card itself from your graveyard ("Exile this card and two other
#: cards named Say Its Name from your graveyard"): how many.
NAMESAKES_ATTR = "_ir_namesakes"


def namesakes_given(leaf: object) -> int:
    """How many other copies of the card itself the cost ``leaf`` exiles from your
    graveyard (:data:`NAMESAKES_ATTR`), 0 for any other cost."""
    return int(getattr(leaf, "__dict__", {}).get(NAMESAKES_ATTR, 0))


def unparsed_cost_reading(leaf: object) -> tuple[str, str] | None:
    """The recovery stage's reading of ``leaf``, a cost phase could not parse
    (:data:`UNPARSED_COST_ATTR`), or ``None``."""
    found = getattr(leaf, "__dict__", {}).get(UNPARSED_COST_ATTR)
    return found if isinstance(found, tuple) else None


# ── Batch-9 typed accessors (death / library-top / grant cluster) ────────────

# Effect targets that name the granted-trigger's OWN source object: the bare
# ``SelfRef`` (an undying/persist expansion — Young Wolf) and the granted-quote
# ``TriggeringSource`` (Feign Death's "return IT to the battlefield").
# ``ParentTarget`` is deliberately NOT here: it binds to the nearest ancestor
# that produced an object, which is the dying self only when no card-producer
# effect precedes it (Accursed Witch, Loyal Cathar) — after a producer it
# names the produced card (Matter Reshaper's revealed top card).
# :func:`is_dies_return_trigger` handles it explicitly with producer tracking.
_SELF_RETURN_TARGETS: frozenset[str] = frozenset({"SelfRef", "TriggeringSource"})
#: The self-return targets plus ``ParentTarget``, for a read that takes any
#: back-reference in a trigger as the object it fired on — without the producer
#: tracking above, so after a card producer it may name the produced card (in a
#: dies trigger, a card that is no permanent either).
SELF_REFERENCE_TARGETS: frozenset[str] = _SELF_RETURN_TARGETS | {"ParentTarget"}

# Effects that introduce a NEW card object into a dies trigger's chain — a
# back-reference after one of these names the produced card, not the dying
# self (CR 702.93a/702.79a's "return it" is the dying object itself).
_CARD_PRODUCER_TAGS: frozenset[str] = frozenset(
    {"RevealTop", "Dig", "TurnFaceUp", "Search", "Seek"}
)

# ADR-0038 W3 batch 2: the dies-return trigger's OWN watcher — a bare
# ``SelfRef`` (Young Wolf) or an Aura's ``AttachedTo`` ("enchanted creature
# dies" — Changing Loyalty, Fungal Fortitude, Journey to Eternity: the Aura
# grants the ENCHANTED creature dies-recursion, so the Aura itself is the
# dies_recursion card).
_DIES_RETURN_WATCHER_TAGS: frozenset[str] = frozenset({"SelfRef", "AttachedTo"})


def is_dies_return_trigger(trig: object) -> bool:
    """Whether a trigger node is the dies-self-return shape (CR 702.93a undying
    / 702.79a persist): "When this permanent dies, … return it to the
    battlefield".

    Reads the trigger's OWN typed shape — a dies event (``ChangesZone``
    Battlefield→Graveyard) watching ``SelfRef`` or an Aura's ``AttachedTo``
    (:data:`_DIES_RETURN_WATCHER_TAGS`), whose ``execute`` chain carries a
    ``ChangeZone`` back to the Battlefield targeting the same object
    (:data:`_SELF_RETURN_TARGETS` — directly, or one level down inside a
    ``CreateDelayedTrigger`` wrapper, which :func:`walk_effect_chain`
    already descends into). Works on a card's own trigger unit (Young Wolf
    — undying parses to exactly this) AND on the granted trigger inside a
    ``GrantTrigger`` modification (Feign Death), so the dies_recursion lane
    walks both tree positions with one predicate. A dies→HAND return is NOT
    this shape (the destination gate).

    A ``valid_target`` naming a ``Player`` on the dies trigger ITSELF marks
    a player CHOICE somewhere in the ability (Accursed Witch's "return it
    … attached to TARGET OPPONENT" still returns it under YOUR control —
    only the attach point is chosen; Endless Whispers's "choose target
    opponent. That player puts this card … onto the battlefield UNDER
    THEIR CONTROL" hands the returned object itself to that opponent). The
    discriminator is the matched ChangeZone's own ``enters_under``: when a
    player was chosen, the return is only accepted if it explicitly says
    ``"You"`` — an ambiguous/opponent-owned return (Endless Whispers'
    ``enters_under`` is unset; legacy never fires dies_recursion there
    either) is excluded. Cards with NO player choice keep the plain
    self-return match (``enters_under`` unset defaults to CR 401.3's owner,
    always safe there since no OTHER player was ever named).
    """
    if not isinstance(trig, TypedMirrorNode):
        return False
    if trigger_def_event(trig) != "dies":
        return False
    if tag_of(getattr(trig, "valid_card", None)) not in _DIES_RETURN_WATCHER_TAGS:
        return False
    player_chosen = tag_of(getattr(trig, "valid_target", None)) == "Player"
    execute = getattr(trig, "execute", MISSING)
    if not isinstance(execute, TypedMirrorNode):
        return False
    # Phase's back-reference tags are POSITION-relative, so two shapes name a
    # NON-self object with a tag that elsewhere means the dying self
    # (verification catch on the W3-batch-2 unit-3 widening, corpus-diagnosed;
    # the lane's contract is CR 702.93a/702.79a's "return IT to the
    # battlefield" — the SAME object that died, per 603.6c's
    # leaves-the-battlefield reference — never a DIFFERENT card):
    #   * ``ParentTarget`` binds to the nearest ancestor that produced an
    #     object. With NO card-producer effect earlier in the chain, that
    #     ancestor is the trigger itself → the dying self (Accursed Witch's
    #     "return it … attached to target opponent"; Loyal Cathar's
    #     delayed-trigger "return it at the beginning of the next end
    #     step"). AFTER a producer (``RevealTop`` — Matter Reshaper's "put
    #     THAT CARD onto the battlefield"), it names the produced card —
    #     dies-VALUE, cheat_into_play's business, not recursion.
    #   * ``TriggeringSource`` next to a ``TurnFaceUp`` sibling is phase's
    #     loose back-ref to the face-down IMPRINTED card being turned up
    #     (Clone Shell, Summoner's Egg — the returned object never died).
    #     A ``Dig``/exile producer marks the same imprint indirection.
    #   * a delayed trigger that WATCHES an object ("When it dies or is
    #     exiled, return it" — earthbend's animated land, Earth Village
    #     Ruffians) binds its ``TriggeringSource`` to that watched object.
    delayed_ids: set[int] = set()
    watching_ids: set[int] = set()
    for cn in walk_effect_chain(execute):
        if tag_of(cn.node) == "CreateDelayedTrigger":
            inner = {id(x.node) for x in walk_effect_chain(cn.node)}
            delayed_ids.update(inner)
            watched = getattr(getattr(cn.node, "condition", None), "filter", None)
            if watched is not None and tag_of(watched) != "SelfRef":
                watching_ids.update(inner)
    producer_seen = False
    # The else branch is walked after the main branch's subtree, so any
    # producer there still gates it (Bogardan Phoenix's return) — conservative.
    for cn in walk_effect_chain(execute):
        node = cn.node
        tag = tag_of(node)
        if tag in _CARD_PRODUCER_TAGS:
            producer_seen = True
            continue
        if tag != "ChangeZone":
            continue
        if getattr(node, "destination", None) != "Battlefield":
            # a dies→exile leg is NOT a producer: the phoenix class exiles
            # the dying SELF before returning it (Lamplight Phoenix) — the
            # later self-return must keep matching.
            continue
        target = tag_of(getattr(node, "target", None))
        in_delayed = id(node) in delayed_ids
        if target == "ParentTarget":
            if producer_seen and not in_delayed:
                continue  # binds to the produced card — not the dying self
        elif target not in _SELF_RETURN_TARGETS:
            continue
        if producer_seen and target == "TriggeringSource" and not in_delayed:
            continue  # imprint return — the face-down card, not the self
        if target == "TriggeringSource" and id(node) in watching_ids:
            continue  # the delayed trigger's watched object, not the self
        if player_chosen and getattr(node, "enters_under", None) != "You":
            continue  # hot-potato — the return goes to the CHOSEN player
        return True
    return False


# ── overlay construction ──────────────────────────────────────────────────────


def _decorate_effect(node: object, role: str) -> ConceptNode | None:
    """Decorate one effect/cost typed node as a :class:`ConceptNode`.

    Returns ``None`` for an absent/scalar slot. An unrecognized tag decorates as
    ``OTHER`` carrying the verbatim node.
    """
    if not isinstance(node, TypedMirrorNode):
        return None
    t = tag_of(node)
    concept = EFFECT_CONCEPTS.get(t or "", OTHER)
    if t == "CopySpell" and tag_of(getattr(node, "target", None)) == "StackAbility":
        # phase's CopySpell copies spells and abilities alike; a copy of an
        # ability is an ability, never a spell (CR 707.10), so a copy of a stack
        # ability (Strionic Resonator, Lithoform Engine) is its own concept and
        # no spell-copy consumer (the value-engine synthesis, the ledger's
        # copy-spell gap) counts it. "Copy that ability" in a trigger on an
        # activation (Rings of Brighthearth) names no StackAbility; the lanes
        # read it with ``reads.unit_copied_ability_kind``.
        concept = "copy_ability"
    return ConceptNode(
        concept=concept,
        node=node,
        role=role,
        scope=_effect_scope(node),
        subject=_effect_subject(node),
        raw=_node_raw(node),
    )


def decorate_effect(node: object) -> ConceptNode | None:
    """``node`` decorated as a role=effect :class:`ConceptNode`, the way the tree
    build decorates each effect it walks (``None`` for an absent slot)."""
    return _decorate_effect(node, "effect")


def walk_effect_chain(
    ability_like: TypedMirrorNode, *, trigger: object = None
) -> Iterator[ConceptNode]:
    """Yield role=effect concepts reachable from one ability unit, depth-first.

    Decorates every tagged effect node reached through an effect-bearing field
    (``effect`` / ``sub_ability`` / ``execute`` / ``else_ability`` and the branch
    lists :data:`_EFFECT_LIST_FIELDS` — modes, ``ChooseOneOf`` branches, vote
    outcomes, die-roll rows) so a deeply nested terminal effect (a replacement's
    ``execute.effect`` win, a modal arm's loss, an "otherwise" branch, a d20 row)
    is still one of the unit's effects — the whole-unit aggregation the
    co-occurrence and whole-card lanes read. A branch is one POSSIBLE outcome, so
    a lane that must tell who picks it reads the owner wrapper
    (:func:`effect_owner_player_scope`, ``reads.effect_player_reach``).
    Depth-first: a node's else branch is walked after its main-branch subtree.
    Cycle-safe (id-set + depth cap).

    ``trigger``: the trigger def whose ``execute`` this is. When it watches spells
    you cast, the walk knows its triggering spell is yours
    (``reads.is_own_drawback`` — Krark, the Thumbless).
    """
    yield from _walk_effects(
        ability_like, 0, set(), cast_by_you=watches_your_casts(trigger)
    )


def watches_your_casts(trigger: object) -> bool:
    """Whether a trigger def watches spells you cast (the triggering spell of
    :func:`walk_effect_chain`'s ``trigger`` is yours)."""
    return (
        isinstance(trigger, TypedMirrorNode)
        and getattr(trigger, "mode", None) == "SpellCast"
        and trigger_caster_scope(trigger) == "you"
    )


def _walk_effects(
    node: object, depth: int, seen: set[int], *, cast_by_you: bool = False
) -> Iterator[ConceptNode]:
    if depth > 40 or not isinstance(node, TypedMirrorNode):
        return
    if id(node) in seen:
        return
    seen.add(id(node))
    # A tagged node reached via an effect position IS an effect — decorate it.
    if tag_of(node) is not None:
        cn = _decorate_effect(node, "effect")
        if cn is not None:
            yield cn
    for child in effect_children(node, cast_by_you=cast_by_you):
        yield from _walk_effects(child, depth + 1, seen, cast_by_you=cast_by_you)


def _cost_concepts(ability: TypedMirrorNode) -> tuple[ConceptNode, ...]:
    """Role=cost concepts for an ability's activation cost (a single typed node)."""
    cost = getattr(ability, "cost", MISSING)
    cn = _decorate_effect(cost, "cost")
    return (cn,) if cn is not None else ()


# The quality costs a casting option's optional cost carries
# (:func:`_spell_additional_cost_concepts`): beholding a quality (CR 701.4a:
# "Behold a [quality]" means "Reveal a [quality] card from your hand or choose a
# [quality] permanent you control") or revealing a card of one, whose filter
# names what the spell asks you to have.
_QUALITY_COST_TAGS = frozenset({"Behold", "Reveal"})


#: The printed keywords whose parameter is a quality the protection links read
#: (``ConceptTree.card_protections``): protection from (CR 702.16a) and
#: hexproof from (702.11d).
_QUALITY_KEYWORDS: frozenset[str] = frozenset({"Protection", "HexproofFrom"})


#: The card types a keyword's bare parameter can name, besides a creature type.
_PERMANENT_TYPE_WORDS: frozenset[str] = frozenset(
    {"Artifact", "Creature", "Enchantment", "Land", "Planeswalker", "Battle"}
)


def _splice_quality(inner: object) -> tuple[str, ...]:
    """The type words of a splice's "onto [quality]" (CR 702.47a), which phase
    writes in the keyword's ``subtype`` field: ``("Arcane",)`` (Glacial Ray),
    ``("Instant", "Sorcery")`` for "instant or sorcery" (Splicer's Skill). Phase
    folds a splice cost that isn't mana into the field ("Arcane—return a blue
    creature you control to its owner's hand" — Veil of Secrecy;
    ``test_splice_cost_in_quality_canary``), so the quality is the text before
    the dash."""
    quality = getattr(inner, "subtype", None)
    if not isinstance(quality, str):
        return ()
    head = quality.split("\u2014", 1)[0]
    return tuple(w.strip().capitalize() for w in head.split(" or ") if w.strip())


def _additional_cost_leaves(ac: TypedMirrorNode) -> Iterator[TypedMirrorNode]:
    """The cost leaves a spell's ``additional_cost`` wrapper holds: its ``data``
    (one cost, a ``Choice``'s list, an ``Optional``'s untagged ``{"cost": …}``
    or a ``Kicker``'s ``{"costs": […]}``), each walked by
    :func:`reads.iter_cost_leaves` (``Composite`` / ``OneOf``)."""
    data = getattr(ac, "data", MISSING)
    if isinstance(data, MirrorVariant):  # the untagged holder
        data = data.inner
    elif isinstance(data, TypedMirrorNode) and tag_of(data) is None:
        # the same holder saying one thing more: ``repeatable`` (Reiterating Bolt),
        # ``printed_additional_cost_ordinal`` (Territorial Strike, since v0.148.0)
        held = [getattr(data, f, MISSING) for f in ("cost", "costs")]
        data = next((h for h in held if h is not MISSING), MISSING)
    for item in data if isinstance(data, list) else (data,):
        cost = item.inner if isinstance(item, MirrorVariant) else item
        for leaf in iter_cost_leaves(cost):
            if tag_of(leaf) is not None:
                yield leaf


def _spell_additional_cost_concepts(root: TypedMirrorNode) -> tuple[ConceptNode, ...]:
    """Role=cost concepts from the card's ``additional_cost`` (CR 601.2b) — a
    spell-level "as an additional cost to cast this spell, sacrifice/discard/pay
    ..." clause the ability-unit walk never reaches (it lives on the root, not
    inside any ``S_abilities.cost``). ``additional_cost`` wraps its payload as
    Required/Optional/Choice/Kicker; :func:`iter_typed_nodes` deep-walks past
    that wrapper (and a Choice's alternative-cost list) to decorate every
    concrete cost leaf reached (Sacrifice — Costly Plunder, Trash for Treasure,
    Kuldotha Rebirth; a Choice arm — Bone Shards' "sacrifice a creature or
    discard a card").

    A cost primitive with no ``EFFECT_CONCEPTS`` entry decorates
    ``concept=OTHER``, and the deep walk also reaches each cost's filters and
    amounts, which decorate the same way; so an OTHER node is kept only when it
    is one of the wrapper's cost leaves (:func:`_additional_cost_leaves`):
    paying life (Toxic Deluge's "pay X life", Bitter Triumph's "discard a card
    or pay 3 life" arm; CR 119.4, ``lifeloss_makers``' cost arm through
    :func:`cost_has_paylife`), blighting (Soul Immolation; CR 701.68a,
    ``crosswalk.reads.blight_placements``), tapping untapped permanents you
    control (Disruption Protocol), beholding or revealing a quality, collecting
    evidence (Behind the Mask), waterbending, exiling cards from your graveyard
    (Skeletal Scrying, forage — Feed the Cycle) and returning a permanent you
    control to hand (Fear of Isolation, Deprive), for the readers of
    ``crosswalk.reads.controller_paid_cost_leaves``. Every consumer of
    ``unit.costs`` that filters by an explicit ``concept ==`` name passes an
    OTHER leaf by. A residue phase parks as the cost (Close Encounter's
    ``Unimplemented``) stays out: the residue reads take it. A behold that buys
    a casting permission rides ``casting_options`` instead ("You may cast this
    spell as though it had flash if you behold a Dragon as an additional cost to
    cast it" — Molten Exhale), and joins it.
    """
    out: list[ConceptNode] = []
    ac = getattr(root, "additional_cost", MISSING)
    if isinstance(ac, TypedMirrorNode):
        # Every cost the wrapper holds is kept, a cost primitive with no effect
        # concept included (collect evidence, waterbend, exiling cards from your
        # graveyard, returning a permanent you control to hand): only the nodes
        # inside a cost (its filters and amounts) stay out, and a residue phase
        # parks as the cost (Close Encounter's ``Unimplemented``), which the
        # residue reads take.
        leaves = {
            id(n) for n in _additional_cost_leaves(ac) if tag_of(n) != "Unimplemented"
        }
        for n in iter_typed_nodes(ac):
            if n is ac:
                continue
            cn = _decorate_effect(n, "cost")
            if cn is None:
                continue
            if cn.concept != OTHER or id(n) in leaves:
                out.append(cn)
    for n in _casting_option_cost_leaves(root, alternative=False):
        if tag_of(n) in _QUALITY_COST_TAGS and (cn := _decorate_effect(n, "cost")):
            out.append(cn)
    return tuple(out)


def _alt_cost_options(root: object) -> Iterator[TypedMirrorNode]:
    """The card-root ``casting_options`` entries that offer an alternative cost
    (``kind='AlternativeCost'``, CR 118.9)."""
    opts = getattr(root, "casting_options", None)
    for opt in opts if isinstance(opts, list) else ():
        if (
            isinstance(opt, TypedMirrorNode)
            and getattr(opt, "kind", None) == "AlternativeCost"
        ):
            yield opt


def _casting_option_cost_leaves(
    root: TypedMirrorNode, *, alternative: bool
) -> Iterator[TypedMirrorNode]:
    """Every node of the costs the card's root ``casting_options`` entries
    carry: the ALTERNATIVE costs (``kind='AlternativeCost'``, CR 118.9) with
    ``alternative``, else the others (an optional cost that buys a casting
    permission — Molten Exhale's behold for flash)."""
    opts = getattr(root, "casting_options", MISSING)
    if not _present(opts) or not isinstance(opts, list):
        return
    for opt in opts:
        if not isinstance(opt, TypedMirrorNode):
            continue
        if (getattr(opt, "kind", None) == "AlternativeCost") is not alternative:
            continue
        cost = getattr(opt, "cost", MISSING)
        if isinstance(cost, TypedMirrorNode):
            yield from iter_typed_nodes(cost)


# The alternative-cost leaves :func:`_spell_alt_cost_concepts` reads.
# A sacrifice among them (CR 118.9: a cost its controller "may pay rather than
# paying the spell's mana cost" — the Flares' "sacrifice a nontoken green
# creature", Demon of Death's Gate, Fireblast's two Mountains) is a sacrifice
# the card's own text lets you make, read like one paid as an additional cost.
_ALT_COST_PRIMITIVE_TAGS = _PAYLIFE_COST_TAGS | frozenset({"TapCreatures", "Sacrifice"})


def _spell_alt_cost_concepts(root: TypedMirrorNode) -> tuple[ConceptNode, ...]:
    """Role=cost concepts from the card's ALTERNATIVE casting cost(s) (CR
    118.9), marked ``cost_surface="alternative"``: a ``PayLife`` — Force of
    Will's "You may pay 1 life and exile a blue card from your hand rather
    than pay this spell's mana cost.", Snuff Out's "you may pay 4 life rather
    than pay this spell's mana cost." —, a ``TapCreatures`` and a
    ``Sacrifice`` (:data:`_ALT_COST_PRIMITIVE_TAGS`). phase models an
    alternative cost as a root-level ``casting_options`` entry
    (``kind='AlternativeCost'``) — a DISTINCT field from ``additional_cost``
    (CR 601.2b is paid ON TOP of the mana cost; an alternative cost REPLACES
    it) that NO existing crosswalk
    reader touches at all, so a PayLife leaf inside it has zero path back
    into ``unit.costs``. Narrow by construction: only the leaves
    :data:`_ALT_COST_PRIMITIVE_TAGS` names are read — a ``PayLife`` (the
    primitive ``lifeloss_makers``'s CR 119.4 cost arm needs), a
    ``TapCreatures`` (Zahid, Djinn of the Lamp's "tap an untapped artifact you
    control", the artifacts payoff's tap-cost arm) and a ``Sacrifice`` (the
    Flares' "sacrifice a nontoken green creature", the links' sacrifice
    outlets); a general alt-cost concept
    surface (Composite's OTHER siblings — Force of Will's Exile leaf) is left
    for a future consumer to widen, same discipline as
    :func:`_spell_additional_cost_concepts`'s own carve-out.
    """
    return tuple(
        replace(cn, cost_surface="alternative")
        for n in _casting_option_cost_leaves(root, alternative=True)
        if tag_of(n) in _ALT_COST_PRIMITIVE_TAGS
        and (cn := _decorate_effect(n, "cost")) is not None
    )


# The keyword-cost leaves :func:`_keyword_cost_concepts` decorates: a life
# payment and (phase v0.104.0 types Sabin, Master Monk's "Blitz—{2}{R}{R}, Discard a
# card" as a ``Composite[Mana, Discard]``) a discard.
# A sacrifice (Cabal Therapy's "Flashback—Sacrifice a creature", Gift of Doom's
# "Morph—Sacrifice another creature", Lava Dart's Mountain) is read under every
# keyword but ward: the links rule on membership by the rules alone (ADR-0070),
# so a sacrifice paid to keep a permanent (Phyrexian Soulgorger's "Cumulative
# upkeep—Sacrifice a creature") is one the card lets you make.
_KEYWORD_COST_TAGS: frozenset[str] = _PAYLIFE_COST_TAGS | {"Discard", "Sacrifice"}
# Keywords whose cost is an upkeep trigger's payment to keep the permanent (CR
# 702.30a echo, 702.24a cumulative upkeep: "sacrifice it unless you pay"), not a
# way to cast the card. Their discard (Deepcavern Imp's "Echo—Discard a card",
# Vexing Sphinx's "Cumulative upkeep—Discard a card") is no discard outlet (Dan,
# 2026-10-09): a forced payment to keep the permanent, not a discard you make on
# demand. Their life payments and sacrifices are read; their discards are not.
_UPKEEP_PAYMENT_KEYWORDS: frozenset[str] = frozenset({"Echo", "CumulativeUpkeep"})
_UPKEEP_PAYMENT_TAGS: frozenset[str] = _KEYWORD_COST_TAGS - {"Discard"}


def _keyword_cost_concepts(root: TypedMirrorNode) -> tuple[ConceptNode, ...]:
    """Role=cost ``PayLife``, ``Discard`` and ``Sacrifice`` concepts
    (:data:`_KEYWORD_COST_TAGS`; an upkeep payment's without its discard,
    :data:`_UPKEEP_PAYMENT_TAGS`) inside a KEYWORD's own cost payload (CR 702 —
    Flashback/Warp/Blitz/Morph "Pay N life" variants, Sabin, Master Monk's
    "Blitz—{2}{R}{R}, Discard a card", Cabal Therapy's "Flashback—Sacrifice a
    creature", Phyrexian Soulgorger's "Cumulative upkeep—Sacrifice a
    creature"), each marked with where it comes from (``cost_surface``) —
    Deep Analysis's "Flashback—{1}{U}, Pay 3 life.", Timeline Culler's
    "Warp—{B}, Pay 2 life.", Tenacious Underdog's "Blitz—{2}{B}{B}, Pay 2
    life.", Zombie Cutthroat's "Morph—Pay 5 life." Each keyword rides
    ``root.keywords`` as a ``MirrorVariant`` whose payload nests the cost
    (often a ``Composite`` mixing mana + PayLife, mirroring Flashback's own
    shape) — a THIRD root-level cost surface, distinct from both
    ``additional_cost`` and ``casting_options``, that no per-ability walk
    reaches (a keyword grants an alternative way to CAST the card, CR
    702.1, never an ability of its own). ``iter_typed_nodes`` accepts a
    ``MirrorVariant`` directly (it already unwraps ``.inner``), so a plain
    string keyword entry (Flying, Trample) simply yields nothing.

    Excludes the ``Ward`` keyword outright (CR 702.21a: "Whenever this
    permanent becomes the target of a spell or ability an OPPONENT
    controls, counter it unless THAT PLAYER pays [cost]") even though
    phase tags its own life-cost payload ``T_Ward__PayLife`` with the
    SAME "PayLife" discriminator string as every controller-paid variant:
    a Ward tax is paid by whoever TARGETS the permanent, never by this
    card's own controller, so admitting it here would misattribute an
    opponent's tax as this card's own life loss (Nine-Fingers Keene's
    "Ward-Pay 9 life").
    """
    kws = getattr(root, "keywords", MISSING)
    if not _present(kws) or not isinstance(kws, list):
        return ()
    out: list[ConceptNode] = []
    for kw in kws:
        if isinstance(kw, MirrorVariant) and kw.key == "Ward":
            continue
        upkeep = isinstance(kw, MirrorVariant) and kw.key in _UPKEEP_PAYMENT_KEYWORDS
        tags = _UPKEEP_PAYMENT_TAGS if upkeep else _KEYWORD_COST_TAGS
        for n in iter_typed_nodes(kw):
            if tag_of(n) in tags:
                cn = _decorate_effect(n, "cost")
                if cn is not None:
                    surface: CostSurface = "keyword"
                    if upkeep:
                        surface = "echo" if kw.key == "Echo" else "upkeep"
                    out.append(replace(cn, cost_surface=surface))
    return tuple(out)


def _keyword_effect_units(root: TypedMirrorNode) -> list[AbilityUnit]:
    """``AbilityUnit``\\s for a keyword's own EFFECT payload (CR 702).

    Cumulative Upkeep's "Add {R}" (Braid of Fire) rides ``root.keywords`` as
    an ``EffectCost``-tagged variant whose ``effect`` field is the payoff
    body — a tree position ``build_concept_tree``'s ``abilities`` /
    ``triggers`` / ``static_abilities`` / ``replacements`` walks never reach,
    so a card whose ONLY structured content lives here previously carried
    ZERO ability units (no arm could ever fire on it). Distinct from
    :func:`_keyword_cost_concepts` (role=cost, merges onto an
    ``"ability"``-origin Spell unit): this is the keyword's own role=effect
    body, decorated the same way any other origin's effect chain is
    (:func:`walk_effect_chain`), so e.g. a ``Mana`` effect tag reads as the
    ordinary ``ramp`` concept.

    v0.23.0 corpus census: 9 commander-legal cards carry an ``EffectCost``
    keyword variant, all under ``CumulativeUpkeep`` — Aboroth (PutCounter),
    Braid of Fire (Mana), Herald of Leshrac (GainControl), Infernal
    Darkness (PayCost), Jötun Grunt (PutAtLibraryPosition), Karplusan
    Minotaur (FlipCoins), Psychic Vortex (Draw), Sheltering Ancient
    (PutCounter), Varchild's War-Riders (Token) — this origin decorates all
    9 the same structural way; only Braid of Fire's ``Mana`` tag maps to a
    ported concept (``ramp``) today, the rest surface as ``other`` until a
    future batch ports their own effect tags.
    """
    kws = getattr(root, "keywords", MISSING)
    if not _present(kws) or not isinstance(kws, list):
        return []
    out: list[AbilityUnit] = []
    i = 0
    for kw in kws:
        if not isinstance(kw, MirrorVariant):
            continue
        inner = kw.inner
        if not isinstance(inner, TypedMirrorNode) or tag_of(inner) != "EffectCost":
            continue
        effect = getattr(inner, "effect", MISSING)
        if not isinstance(effect, TypedMirrorNode):
            continue
        out.append(
            AbilityUnit(
                origin="keyword",
                index=i,
                node=inner,
                kind=tag_of(effect),
                trigger_event=None,
                effects=tuple(walk_effect_chain(effect)),
                costs=(),
                statics=(),
            )
        )
        i += 1
    return out


# Modification tag → a coarse static-concept the land/anthem lanes read.
_MOD_CONCEPTS: dict[str, str] = {
    # The fixed raises and their counted forms ("+1/+1 for each …", "+X/+0").
    **dict.fromkeys(_PT_MOD_FIELDS, "pump"),
    "SetPower": "set_pt",
    "SetToughness": "set_pt",
    "AddType": "add_type",
    "AddKeyword": "grant_keyword",
}


def _static_concepts(static_ab: TypedMirrorNode) -> tuple[ConceptNode, ...]:
    """Role=static concepts for a continuous ability's ``modifications``.

    Each modification carries the ability's ``affected`` filter as its subject so a
    per-ability aggregation (granularity b) can read the subject + the
    modification kind together (animate-land: a Land subject + an ``AddType
    Creature``).
    """
    affected = getattr(static_ab, "affected", MISSING)
    subject = _filter_type_words(affected) if _present(affected) else ()
    scope = "any"
    if _present(affected):
        sc = _scope_from_player_node(affected)
        if sc is not None:
            scope = sc
    out: list[ConceptNode] = []
    mods = getattr(static_ab, "modifications", MISSING)
    if _present(mods) and isinstance(mods, list):
        for mod in mods:
            if not isinstance(mod, TypedMirrorNode):
                continue
            concept = _MOD_CONCEPTS.get(tag_of(mod) or "", OTHER)
            out.append(
                ConceptNode(
                    concept=concept,
                    node=mod,
                    role="static",
                    scope=scope,
                    subject=subject,
                    raw=_node_raw(static_ab),
                )
            )
    return tuple(out)


def _nested_static_concepts(
    ability_like: TypedMirrorNode,
) -> tuple[ConceptNode, ...]:
    """Static-role concepts from a ``GenericEffect`` nested inside an ability.

    Phase wraps a one-shot / activated animate ("target land you control becomes a
    4/4 creature") as a ``GenericEffect`` effect carrying its ``target`` (the
    animated permanent's filter) plus nested ``static_abilities`` whose
    modifications confer the creature-ness. Harvesting them as ``static`` concepts
    — subject + scope taken from the ``GenericEffect``'s ``target`` — lets the
    per-ability aggregation (granularity b) reconstruct the animate-land split
    through a nested effect, the dominant animator shape.
    """
    out: list[ConceptNode] = []
    seen: set[int] = set()
    stack: list[object] = [ability_like]
    while stack:
        node = stack.pop()
        if not isinstance(node, TypedMirrorNode) or id(node) in seen:
            continue
        seen.add(id(node))
        stack.extend(effect_children(node))
        if tag_of(node) != "GenericEffect":
            continue
        target = getattr(node, "target", MISSING)
        subject = _filter_type_words(target) if _present(target) else ()
        scope = "any"
        if _present(target):
            sc = _scope_from_player_node(target)
            if sc is not None:
                scope = sc
        nested = getattr(node, "static_abilities", MISSING)
        if not (_present(nested) and isinstance(nested, list)):
            continue
        for st in nested:
            mods = getattr(st, "modifications", MISSING)
            if not (_present(mods) and isinstance(mods, list)):
                continue
            for mod in mods:
                if not isinstance(mod, TypedMirrorNode):
                    continue
                out.append(
                    ConceptNode(
                        concept=_MOD_CONCEPTS.get(tag_of(mod) or "", OTHER),
                        node=mod,
                        role="static",
                        scope=scope,
                        subject=subject,
                        raw=_node_raw(node),
                    )
                )
    return tuple(out)


#: The partner—[text] groups phase v0.94.0 collapses to ``Partner{Generic}``
#: (both Ellies, Joel, Abby: "Partner—Survivors"; Kratos, Stoic Father and Atreus:
#: "Partner—Father & son"). CR 702.124f: different partner abilities can't be
#: combined, so read as plain they would wrongly pair with every partner card. The
#: group is read off the card's own ``Partner—`` line, only where phase says
#: Generic, and served as ``("Group", name)`` to every reader. Guarded by
#: ``test_survivors_partner_is_still_generic_canary``.
PARTNER_GROUPS_PHASE_COLLAPSES = ("Survivors", "Father & son")


def _corrected_partner_kind(
    variant: str, data: object, oracle: object
) -> tuple[str, str]:
    if variant == "Generic" and isinstance(oracle, str):
        for line in oracle.splitlines():
            for group in PARTNER_GROUPS_PHASE_COLLAPSES:
                if line.startswith(f"Partner\u2014{group}"):
                    return "Group", group
    return variant, data if isinstance(data, str) else ""


#: Phase v0.94.0 fails a keyword whose cost has a non-mana part: it leaves the
#: keyword off the card and parks its line as an ``Unimplemented`` residue —
#: Zombie Cutthroat's "Morph—Pay 5 life.", Dragon's Eye Savants' "Morph—Reveal a
#: blue card in your hand.", Timeline Culler's "Warp—{B}, Pay 2 life.",
#: Shadowgrange Archfiend's madness,
#: Escape Velocity's escape (parked as "~—…", the card's name read for the
#: keyword). Each oracle "<Keyword>—" line whose cost phase parked as a residue is
#: recovered, for ``card_alt_costs`` and (warp, blitz) ``card_curve_costs`` alike.
#: Plot and retrace are left out (a card can mention plot without a plot cost;
#: retrace prints none). The ``keyword_dropped_paylife`` ledger bridge reads the
#: rows this recovers. Guarded by ``test_dropped_keyword_costs_canary``. (v0.104.0
#: carries every blitz cost, Tenacious Underdog's ``Composite`` included.)
_RECOVERABLE_KEYWORDS: dict[str, str] = {
    kind: key
    for key, (kind, _) in ALT_COST_KEYWORDS.items()
    if key not in ("Plot", "Retrace")
}


def _printed_part(part: str) -> tuple[str, int | None]:
    """One comma-separated part of a printed cost, for ``mana_value_paying_life``:
    mana symbols, a life payment ("Pay 2 life"), or anything else."""
    if part.startswith("{"):
        return "mana", mana_value_of_cost(part)
    if part.startswith("Pay ") and part.endswith(" life"):
        return "life", None
    return "other", None


#: Phase v0.94.0 also misreads two keyword shapes, corrected here. "Suspend X—{X}…"
#: (Detritivore, Aeon Chronicler, Benalish Commander, Fungal Behemoth, Roiling
#: Horror) parses as count 0 with an empty {0} cost, so it is read off the card's
#: line instead (CR 702.62a's "Suspend N—[cost]", N here X). Warbringer's "Dash costs
#: you pay cost {2} less" (its ruling: the ability reduces dash costs) parses as a
#: second ``Dash`` with an empty cost, dropped beside the real one; Memory Crystal's
#: "Buyback costs cost {2} less" (its rulings: it changes buyback costs) as a lone
#: ``Buyback`` with an empty cost — a buyback always has one (CR 702.27a). Guarded by
#: ``test_misread_keyword_canary``.
def _misread_keyword(kw: object, keys: list[str]) -> bool:
    if not isinstance(kw, MirrorVariant):
        return False
    if kw.key == "Suspend" and getattr(kw.inner, "count", None) == 0:
        return True
    cost = keyword_cost(kw)
    empty = tag_of(cost) == "Cost" and not getattr(cost, "shards", None)
    if not empty or getattr(cost, "generic", 0):
        return False
    return keys.count(kw.key) > 1 or kw.key == "Buyback"


def _dropped_keyword_costs(
    root: TypedMirrorNode, present: set[str]
) -> tuple[list[AltCost], list[int]]:
    """The alternative-cost rows and curve costs of the keywords phase parked as
    residues (see :data:`_RECOVERABLE_KEYWORDS`)."""
    rows: list[AltCost] = []
    curve: list[int] = []
    oracle = getattr(root, "oracle_text", None)
    parked = [
        str(getattr(n, "description", "") or "").partition("\u2014")[2].rstrip(".")
        for n in _iter_typed_nodes(root)
        if tag_of(n) == "Unimplemented"
    ]
    parked = [p.strip() for p in parked if p.strip()]
    if not isinstance(oracle, str) or not parked:
        return rows, curve
    for line in oracle.splitlines():
        head, dash, rest = line.partition("\u2014")
        if not dash:
            continue
        head = head.strip().lower()
        count = ""
        key = _RECOVERABLE_KEYWORDS.get(head)
        if key is None:  # "Suspend X—", "Impending 4—": the keyword, then N
            word, _, count = head.partition(" ")
            key = _RECOVERABLE_KEYWORDS.get(word)
            if key not in ("Suspend", "Impending"):
                continue
        if key in present or not any(rest.strip().startswith(p) for p in parked):
            continue
        cost = rest.split(" (")[0].split(". ")[0].strip().rstrip(".")
        kind, cost_kind = ALT_COST_KEYWORDS[key]
        if key in FACE_DOWN_KEYWORDS:
            rows.extend(face_down_rows(kind, cost))
            continue
        shown = f"{count.upper()}\u2014{cost}" if count else cost
        rows.append(AltCost(kind, shown, cost_kind))
        if key in CURVE_COST_KEYWORDS:
            parts = (_printed_part(p.strip()) for p in cost.split(","))
            mv = mana_value_paying_life(parts)
            if mv is not None:
                curve.append(mv)
    return rows, curve


def modal_choices(modal: object) -> int | None:
    """How many of its modes one use of a modal spell or ability takes (``modal``:
    phase's, a card root's or an ability's; CR 700.2a), for its own cost alone:
    ``max_choices``, which phase writes as the count that needs nothing more where a
    kicker or a condition raises it (its ``ConditionalMaxChoices`` holds the raised
    one: "If this spell was kicked, choose any number instead"); the fewest it may
    take where each mode, or a mode more, asks a cost of its own (spree CR 702.172a,
    entwine CR 702.42a) or the count is read off the board; one where a mode may
    repeat (CR 700.2d): it counts as one of them; the removal links read it as often as
    a cast may choose it (``ConceptTree.card_mode_times``), every other family once, a
    lower end. 0 where another player chooses (CR 700.2e);
    ``None`` for no modal, and for a mode chosen at random, which is chance."""
    if not isinstance(modal, TypedMirrorNode):
        return None
    if tag_of(getattr(modal, "selection", None)) == "Random":
        return None
    if tag_of(getattr(modal, "chooser", None)) not in (None, "Controller"):
        return 0
    if getattr(modal, "allow_repeat_modes", None) is True:
        return 1
    fewest, most = (
        count if isinstance(count := getattr(modal, name, None), int) else 1
        for name in ("min_choices", "max_choices")
    )
    if any(
        getattr(modal, name, None) not in (MISSING, None, [])
        for name in ("mode_costs", "entwine_cost", "dynamic_max_choices")
    ):
        most = max(1, fewest)
    printed = getattr(modal, "mode_count", None)
    return min(most, printed) if isinstance(printed, int) else most


def mode_limits(modal: object) -> ModeLimits:
    """The :class:`ModeLimits` of phase's ``modal``, a card root's or an ability's."""
    if not isinstance(modal, TypedMirrorNode):
        return NO_LIMITS
    said = getattr(modal, "constraints", None)
    limits = said if isinstance(said, list) else []
    more, when = 0, None
    for limit in limits:
        most = getattr(limit, "max_choices", None)
        if tag_of(limit) == "ConditionalMaxChoices" and isinstance(most, int):
            when = getattr(limit, "condition", None)
            # A ``Static`` wrapper holds the checked condition one level down.
            if tag_of(when) == "Static":
                when = getattr(when, "condition", None)
            more = most
    once = any(tag_of(limit) == "NoRepeatThisGame" for limit in limits)
    count, most = (getattr(modal, k, None) for k in ("mode_count", "max_choices"))
    if (
        getattr(modal, "allow_repeat_modes", None) is not True
        or not isinstance(count, int)
        or not isinstance(most, int)
    ):
        return ModeLimits(more, when, once=once)
    paws = getattr(modal, "mode_pawprints", None)
    paid = isinstance(paws, list) and all(isinstance(p, int) and p > 0 for p in paws)
    prices = tuple(paws) if paid else (1,) * count
    return ModeLimits(more, when, max(1, most), prices, once)


def trigger_def_unit(trig: TypedMirrorNode, index: int = -1) -> AbilityUnit:
    """The :class:`AbilityUnit` of one trigger definition: a card's own
    ``triggers`` entry, or a trigger it grants or puts on an emblem
    (``reads.iter_nested_trigger_defs`` — CR 113.1a: "Abilities can also be
    granted to objects by rules or effects"), so a lane reads a granted
    trigger through the same unit-context reads (its owning wrapper, its turn
    constraint) as a printed one. ``index`` is -1 for a granted trigger: it is
    no entry of the card's own list."""
    execute = getattr(trig, "execute", MISSING)
    typed = isinstance(execute, TypedMirrorNode)
    return AbilityUnit(
        origin="trigger",
        index=index,
        node=trig,
        kind=getattr(execute, "kind", None) if typed else None,
        trigger_event=trigger_def_event(trig),
        effects=tuple(walk_effect_chain(execute, trigger=trig)) if typed else (),
        costs=(),
        statics=_nested_static_concepts(execute) if typed else (),
    )


#: An "Enchant ..." line that asks no more of a creature than being one, or whose
#: controller alone is narrowed (CR 303.4a).
_WHOLE_CREATURE_ENCHANT = re.compile(
    r"(artifact or )?creature( or (planeswalker|Vehicle))?"
    r"( (you (don't )?control|an opponent controls))?"
)


def _enchant_unread(oracle: object) -> bool:
    """Whether a printed line "Enchant ..." names a creature and asks more of it
    (:data:`_WHOLE_CREATURE_ENCHANT`); read only where phase gives no filter."""
    return any(
        line.startswith("Enchant ")
        and "creature" in line
        and not _WHOLE_CREATURE_ENCHANT.fullmatch(line.removeprefix("Enchant "))
        for line in str(oracle or "").split("\n")
    )


def _typed_or_none(value: object) -> TypedMirrorNode | None:
    """A typed node, ``None`` where phase leaves the field out."""
    return value if isinstance(value, TypedMirrorNode) else None


#: phase's names of the five colours, as a mana symbol or a colour override says them.
_COLOURS = ("White", "Blue", "Black", "Red", "Green")


def build_concept_tree(
    root: TypedMirrorNode, *, name: str = "", oracle_id: str = ""
) -> ConceptTree:
    """Build the tree-preserving concept overlay for one typed card root.

    ``root`` is an ``S_Root`` from ``strict_load_card(record, schema)``. Every
    ability of the card becomes an :class:`AbilityUnit` whose effects/costs/statics
    are decorated concept-nodes; unrecognized effects carry their verbatim node as
    ``other``.
    """
    oid = oracle_id or getattr(root, "scryfall_oracle_id", "") or ""
    nm = name or getattr(root, "name", "") or ""
    ct = getattr(root, "card_type", None)
    cores = getattr(ct, "core_types", None) if ct is not None else None
    card_types = tuple(c for c in cores if isinstance(c, str)) if cores else ()
    subs = getattr(ct, "subtypes", None) if ct is not None else None
    card_subtypes = tuple(s for s in subs if isinstance(s, str)) if subs else ()
    supers = getattr(ct, "supertypes", None) if ct is not None else None
    card_supertypes = tuple(s for s in supers if isinstance(s, str)) if supers else ()
    # Phase mana value (CR 202.3): generic + one per shard ("X" counts 1 in the
    # shard list — an accepted phase-vs-bulk cmc divergence, logged not chased).
    mc = getattr(root, "mana_cost", None)
    if isinstance(mc, TypedMirrorNode):
        generic = getattr(mc, "generic", 0)
        shards = getattr(mc, "shards", None) or []
        cmc = (generic if isinstance(generic, int) else 0) + len(shards)
    else:
        cmc = 0
    shards = getattr(mc, "shards", None) if isinstance(mc, TypedMirrorNode) else None
    override = getattr(root, "color_override", None)
    # an empty override is phase's own "no colour" (devoid, CR 702.114a)
    held = (shards if override is None else override) or []
    colours = tuple(c for c in _COLOURS if any(c in str(one) for one in held))
    # b16: a REAL printed cost is phase's ``Cost`` node; transform backs / meld
    # results carry ``NoCost`` (mana value belongs to the front, CR 202.3b).
    has_printed_cost = isinstance(mc, TypedMirrorNode) and tag_of(mc) == "Cost"
    pw = getattr(root, "power", None)
    power: int | None = None
    loy = getattr(root, "loyalty", None)
    card_loyalty: int | None = None
    if isinstance(loy, TypedMirrorNode) and tag_of(loy) == "Fixed":
        v = getattr(loy, "value", None)
        card_loyalty = v if isinstance(v, int) else None
    elif isinstance(loy, int):
        card_loyalty = loy
    elif isinstance(loy, str) and loy.strip().isdigit():
        card_loyalty = int(loy.strip())
    if isinstance(pw, TypedMirrorNode) and tag_of(pw) == "Fixed":
        v = getattr(pw, "value", None)
        power = v if isinstance(v, int) else None
    tg = getattr(root, "toughness", None)
    toughness: int | None = None
    if isinstance(tg, TypedMirrorNode) and tag_of(tg) == "Fixed":
        v = getattr(tg, "value", None)
        toughness = v if isinstance(v, int) else None
    # ADR-0039 W8: CR 100.2a copy-limit relaxation, read off the typed
    # ``deck_copy_limit`` union (mirrors old-IR ``card_ir._allows_many_copies``).
    dcl = getattr(root, "deck_copy_limit", None)
    many_copies = False
    deck_copy_cap: int | None = None
    if isinstance(dcl, TypedMirrorNode):
        dcl_tag = tag_of(dcl)
        if dcl_tag == "Unlimited":
            many_copies = True
        elif dcl_tag == "UpTo":
            dcl_data = getattr(dcl, "data", None)
            if isinstance(dcl_data, int):
                deck_copy_cap = dcl_data
                many_copies = dcl_data >= 2
    # The card's own printed ``Enchant`` keyword filter (see
    # ``ConceptTree.card_enchant_filter``) — a root-level array, never
    # surfaced by any per-ability unit walk.
    card_enchant_filter: object | None = None
    kws_root = getattr(root, "keywords", None)
    if isinstance(kws_root, list):
        for kw in kws_root:
            if isinstance(kw, MirrorVariant) and kw.key == "Enchant":
                card_enchant_filter = kw.inner
                break
    card_partner_kinds: list[tuple[str, str]] = []
    for kw in kws_root if isinstance(kws_root, list) else ():
        if not isinstance(kw, MirrorVariant) or kw.key != "Partner":
            continue
        variant = tag_of(kw.inner)
        if variant:
            card_partner_kinds.append(
                _corrected_partner_kind(
                    variant,
                    getattr(kw.inner, "data", ""),
                    getattr(root, "oracle_text", None),
                )
            )
    # Phase's own Commander-eligibility verdict (``root.is_commander``; see the
    # ``ConceptTree.can_be_commander`` field).
    can_be_commander = getattr(root, "is_commander", None) is True
    card_curve_costs: list[int] = []
    card_alt_costs: list[AltCost] = []
    present_keywords: set[str] = set()
    card_keywords: list[str] = []
    card_keyword_types: list[tuple[str, tuple[str, ...]]] = []
    card_keyword_amounts: list[tuple[str, int]] = []
    card_ward_costs: list[object] = []
    card_keyword_quantities: list[tuple[str, object]] = []
    card_protections: list[tuple[str, object]] = []
    kw_list = kws_root if isinstance(kws_root, list) else []
    kw_keys = [kw.key for kw in kw_list if isinstance(kw, MirrorVariant)]
    for kw in kw_list:
        if _misread_keyword(kw, kw_keys):
            continue
        if (cost := keyword_curve_cost(kw)) is not None:
            card_curve_costs.append(cost)
        card_alt_costs.extend(keyword_alt_costs(kw))
        name = kw.key if isinstance(kw, MirrorVariant) else str(kw)
        present_keywords.add(name)
        if isinstance(kw, MirrorVariant) and kw.key == "Ward":
            card_ward_costs.append(kw.inner)
        if isinstance(kw, MirrorVariant) and kw.key in _QUALITY_KEYWORDS:
            card_protections.append((name, kw.inner))
        card_keywords.append(name)
        if isinstance(kw, MirrorVariant) and tag_of(kw.inner) == "Ref":
            card_keyword_quantities.append((name, kw.inner))
        if (
            isinstance(kw, MirrorVariant)
            and tag_of(kw.inner) == "Fixed"
            and isinstance(amount := getattr(kw.inner, "value", None), int)
        ):
            card_keyword_amounts.append((name, amount))
        if (
            isinstance(kw, MirrorVariant)
            and kw.key == "Crew"
            and isinstance(needed := getattr(kw.inner, "power", None), int)
        ):
            # phase's own struct for crew (``S_Crew``): N is its ``power``
            card_keyword_amounts.append((name, needed))
        if (
            isinstance(kw, MirrorVariant)
            and kw.key == "Saddle"
            and isinstance(kw.inner, int)
        ):
            card_keyword_amounts.append((name, kw.inner))
        # The parameter is the keyword's own struct (``S_Affinity``), not a
        # ``Typed`` filter node, so its ``type_filters`` list is read directly;
        # a keyword whose parameter is a bare creature type carries it as a
        # string ("Goblin offering" — Patron of the Akki, CR 702.48a).
        if isinstance(kw, MirrorVariant) and (
            words := _type_filter_words(getattr(kw.inner, "type_filters", None))
        ):
            card_keyword_types.append((name, tuple(words)))
        elif (
            isinstance(kw, MirrorVariant)
            and isinstance(kw.inner, str)
            and (
                kw.inner.lower() in CREATURE_TYPES or kw.inner in _PERMANENT_TYPE_WORDS
            )
        ):
            # a bare creature type, or a bare card type ("artifact offering" —
            # Blast-Furnace Hellkite)
            card_keyword_types.append((name, (kw.inner,)))
        elif isinstance(kw, MirrorVariant) and (
            words := _type_filter_words([getattr(kw.inner, "quality", None)])
        ):
            # "Devour [quality] N" (CR 702.82c): "devour Food 3" — Feasting
            # Hobbit — carries its quality as one type-filter entry
            card_keyword_types.append((name, tuple(words)))
        elif name == "Splice" and (words := _splice_quality(kw.inner)):
            # "Splice onto [quality]" (CR 702.47a): Arcane, a spell type (CR
            # 205.3k), or "instant or sorcery"
            card_keyword_types.append((name, words))
    dropped_rows, dropped_curve = _dropped_keyword_costs(root, present_keywords)
    card_alt_costs.extend(dropped_rows)
    # A keyword phase parked as a residue (Escape Velocity's escape) still names it.
    card_keywords.extend(
        row.kind for row in dropped_rows if row.kind not in card_keywords
    )
    card_curve_costs.extend(dropped_curve)
    # ADR-0039 grammar sprint (task #82): a modal SPELL's card-root
    # ``modal.mode_descriptions`` (CR 700.2), positionally paired with
    # ``root.abilities`` (Fatal Lore, Season of the Burrow) — see the
    # ``ConceptTree.card_modal_mode_descriptions`` field docstring.
    card_modal = getattr(root, "modal", None)
    card_modal_mode_descriptions: tuple[str, ...] = ()
    if isinstance(card_modal, TypedMirrorNode):
        cm_descs = getattr(card_modal, "mode_descriptions", None)
        if isinstance(cm_descs, list):
            card_modal_mode_descriptions = tuple(
                d for d in cm_descs if isinstance(d, str)
            )
    limits = mode_limits(card_modal)
    card_mode_times = tuple(max(1, limits.budget // p) for p in limits.prices)
    card_modal_mode_costs: tuple[int, ...] = ()
    if isinstance(card_modal, TypedMirrorNode):
        cm_costs = getattr(card_modal, "mode_costs", None)
        if isinstance(cm_costs, list):
            card_modal_mode_costs = tuple(cost_mana_value(c) or 0 for c in cm_costs)
    card_modal_conditions: list[object] = []
    constraints = getattr(card_modal, "constraints", None)
    if isinstance(constraints, list):
        for con in constraints:
            if tag_of(con) != "ConditionalMaxChoices":
                continue
            cond = getattr(con, "condition", None)
            # A ``Static`` wrapper holds the checked condition one level down.
            if tag_of(cond) == "Static":
                cond = getattr(cond, "condition", None)
            if cond is not None:
                card_modal_conditions.append(cond)
    # A ``RequiresCondition`` casting restriction keys its condition as ``data``.
    restrictions = getattr(root, "casting_restrictions", None)
    card_cast_conditions = [
        cond
        for r in (restrictions if isinstance(restrictions, list) else ())
        if tag_of(r) == "RequiresCondition"
        and isinstance(data := getattr(r, "data", None), MirrorVariant)
        and isinstance(cond := data.inner, TypedMirrorNode)
    ]
    # A bare ``{kind: AsThoughHadFlash}`` (no condition, no cost — Necromancy)
    # strict-loads as a ``MirrorVariant`` keyed ``kind``.
    casting_options = getattr(root, "casting_options", None)
    card_alt_cost_conditions = tuple(
        cond
        for o in _alt_cost_options(root)
        if isinstance(cond := getattr(o, "condition", None), TypedMirrorNode)
    )
    card_flash_options = tuple(
        cond
        if isinstance(o, TypedMirrorNode)
        and _present(cond := getattr(o, "condition", MISSING))
        else None
        for o in (casting_options if isinstance(casting_options, list) else ())
        if (
            isinstance(o, TypedMirrorNode)
            and getattr(o, "kind", None) == "AsThoughHadFlash"
        )
        or (
            isinstance(o, MirrorVariant)
            and o.key == "kind"
            and o.inner == "AsThoughHadFlash"
        )
    )
    units: list[AbilityUnit] = []

    # A spell-level ``additional_cost`` (CR 601.2b) rides the ROOT, not any
    # ability's own ``cost`` — merge its cost concepts onto every Spell-kind
    # ability unit so the existing per-unit ``costs`` walk sees it (Costly
    # Plunder, Trash for Treasure, Kuldotha Rebirth).
    spell_ac_costs = _spell_additional_cost_concepts(root)
    spell_ac_attached = False
    # An alternative casting cost's PayLife leaf (CR 118.9 — see
    # :func:`_spell_alt_cost_concepts`) merges onto every Spell-kind
    # unit the SAME way, alongside (never instead of) the additional-cost
    # merge — a card can carry both (none in the corpus today, but nothing
    # about the two idioms is mutually exclusive: CR 601.2b/118.9 are
    # independent cost layers).
    alt_costs = _spell_alt_cost_concepts(root)
    alt_attached = False
    # A keyword's own alternative-cost PayLife leaf (CR 702 — Flashback's
    # "Pay N life" variant, see :func:`_keyword_cost_concepts`)
    # merges the SAME way — a FOURTH independent root-level cost surface
    # (``keywords``, distinct from ``additional_cost``/``casting_options``).
    kw_costs = _keyword_cost_concepts(root)
    kw_attached = False
    abilities = getattr(root, "abilities", ()) or ()
    for i, ab in enumerate(abilities):
        if not isinstance(ab, TypedMirrorNode):
            continue
        kind = getattr(ab, "kind", None)
        costs = _cost_concepts(ab)
        if kind == "Spell" and spell_ac_costs:
            costs = costs + spell_ac_costs
            spell_ac_attached = True
        if kind == "Spell" and alt_costs:
            costs = costs + alt_costs
            alt_attached = True
        if kind == "Spell" and kw_costs:
            costs = costs + kw_costs
            kw_attached = True
        units.append(
            AbilityUnit(
                origin="ability",
                index=i,
                node=ab,
                kind=kind,
                trigger_event=None,
                effects=tuple(walk_effect_chain(ab)),
                costs=costs,
                statics=_nested_static_concepts(ab),
            )
        )
    if spell_ac_costs and not spell_ac_attached:
        # Dargo class: the root ``additional_cost`` exists but NO Spell-kind
        # ability entry does (a permanent whose only parsed ability is a
        # static/triggered rider — Dargo, the Shipwrecker's cost-reduction
        # static). Without a carrier the computed cost concepts were silently
        # dropped. Synthesize the Spell-kind carrier unit the merge above
        # needs; ``node`` is the verbatim ``additional_cost`` wrapper (the
        # preserved tree position), so the unit carries the SAME visibility
        # the merge path gives an existing Spell unit: the concepts ride
        # ``costs``, and ``node.cost`` stays absent on both paths (CR 601.2b —
        # an additional cost is part of casting the spell, not an activation
        # cost).
        ac_node = getattr(root, "additional_cost", MISSING)
        if isinstance(ac_node, TypedMirrorNode):
            units.append(
                AbilityUnit(
                    origin="ability",
                    index=len(abilities),
                    node=ac_node,
                    kind="Spell",
                    trigger_event=None,
                    effects=(),
                    costs=spell_ac_costs,
                    statics=(),
                )
            )
    if alt_costs and not alt_attached:
        # Same carrier shape for an alternative-cost-only card with no
        # Spell-kind ability entry (none in the corpus today — every current
        # alt-cost PayLife card also carries an ordinary Spell ability the
        # merge above already reaches — but the fallback keeps this reader
        # symmetric with the additional-cost carrier rather than silently
        # dropping a future such card).
        alt_node = next(_alt_cost_options(root), None)
        if alt_node is not None:
            units.append(
                AbilityUnit(
                    origin="ability",
                    index=len(abilities),
                    node=alt_node,
                    kind="Spell",
                    trigger_event=None,
                    effects=(),
                    costs=alt_costs,
                    statics=(),
                )
            )
    if kw_costs and not kw_attached:
        # Same carrier shape for a keyword-cost-only card with no Spell-kind
        # ability entry (Deep Analysis's own "draw two cards" ability
        # already absorbs its Flashback cost via the merge above — the
        # fallback exists for a hypothetical vanilla-permanent Flashback
        # card, keeping this reader symmetric with the other two carriers).
        # ``node`` is the PayLife leaf itself (``kw_costs[0].node`` — a real
        # ``TypedMirrorNode``, unlike the ``MirrorVariant`` keyword wrapper
        # the other carriers' ``additional_cost``/``casting_options`` roots
        # never need to unwrap).
        units.append(
            AbilityUnit(
                origin="ability",
                index=len(abilities),
                node=kw_costs[0].node,
                kind="Spell",
                trigger_event=None,
                effects=(),
                costs=kw_costs,
                statics=(),
            )
        )

    triggers = getattr(root, "triggers", ()) or ()
    for i, trig in enumerate(triggers):
        if isinstance(trig, TypedMirrorNode):
            units.append(trigger_def_unit(trig, i))

    statics = getattr(root, "static_abilities", ()) or ()
    for i, st in enumerate(statics):
        if not isinstance(st, TypedMirrorNode):
            continue
        units.append(
            AbilityUnit(
                origin="static",
                index=i,
                node=st,
                kind="static",
                trigger_event=None,
                effects=(),
                costs=(),
                statics=_static_concepts(st),
            )
        )

    replacements = getattr(root, "replacements", ()) or ()
    for i, rp in enumerate(replacements):
        if not isinstance(rp, TypedMirrorNode):
            continue
        units.append(
            AbilityUnit(
                origin="replacement",
                index=i,
                node=rp,
                kind="replacement",
                trigger_event=None,
                effects=tuple(walk_effect_chain(rp)),
                costs=(),
                statics=_nested_static_concepts(rp),
            )
        )

    units.extend(_keyword_effect_units(root))

    oracle = getattr(root, "oracle_text", None)
    tree = ConceptTree(
        name=nm,
        oracle_id=oid,
        units=tuple(units),
        card_types=card_types,
        card_subtypes=card_subtypes,
        card_supertypes=card_supertypes,
        solve_condition=_typed_or_none(getattr(root, "solve_condition", None)),
        cmc=cmc,
        card_colours=colours,
        power=power,
        toughness=toughness,
        has_printed_cost=has_printed_cost,
        oracle=oracle if isinstance(oracle, str) else "",
        many_copies=many_copies,
        deck_copy_cap=deck_copy_cap,
        card_partner_kinds=tuple(card_partner_kinds),
        can_be_commander=can_be_commander,
        card_modal_mode_descriptions=card_modal_mode_descriptions,
        card_mode_times=card_mode_times,
        card_modal_mode_costs=card_modal_mode_costs,
        card_enchant_filter=card_enchant_filter,
        card_enchant_unread=card_enchant_filter is None
        and _enchant_unread(getattr(root, "oracle_text", None)),
        card_modal_conditions=tuple(card_modal_conditions),
        card_modal_choices=modal_choices(card_modal),
        card_mode_limits=limits,
        card_cast_conditions=tuple(card_cast_conditions),
        card_alt_cost_conditions=card_alt_cost_conditions,
        card_flash_options=card_flash_options,
        card_curve_costs=tuple(card_curve_costs),
        card_alt_costs=tuple(card_alt_costs),
        card_keywords=tuple(card_keywords),
        card_keyword_types=tuple(card_keyword_types),
        card_keyword_quantities=tuple(card_keyword_quantities),
        card_keyword_amounts=tuple(card_keyword_amounts),
        card_ward_costs=tuple(card_ward_costs),
        card_protections=tuple(card_protections),
        card_loyalty=card_loyalty,
    )
    # ADR-0038 — substrate-wide Unimplemented recovery runs INSIDE the tree
    # build so every consumer (signal lanes, compat projection, convergence +
    # diff harnesses) sees recovered decorations; downstream
    # ``apply_overlay_corrections`` stays curated-wins (it runs later and
    # overwrites on conflict). No-op while the allowlist is empty.
    from mtg_utils._card_ir.crosswalk.perpetual import apply_perpetual_pumps
    from mtg_utils._card_ir.recovery import apply_unimplemented_recovery

    # A perpetual P/T change of a creature on the battlefield is a pump; read
    # after the recovery, whose decoration of a residue tells what an "it"
    # after it names (a card the residue returned to the battlefield).
    return apply_perpetual_pumps(apply_unimplemented_recovery(tree))
