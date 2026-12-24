"""The three diagnostic metrics + the Tier-2 flags.

Efficiency (Shape-aware curve/tempo — NOT per-card power, ADR-0009), Template deviation
(over the shared ``slot_budgets`` bands), and Focus (Engine-card concentration over the
deck's signal-derived avenues). Win-cons and protection are Shape-scaled advisory flags
(ADR-0024). Every readout is transparent (matching deck-forge's gate style); none is an
opaque score. ``_tuner.issues.top_issues`` ranks the findings by severity — the single
ordering the swap engine acts on (deck-forge GLOSSARY.md, "Tune").
"""

from __future__ import annotations

import functools
import math
from collections.abc import Callable, Iterable, Mapping, Sequence
from typing import TYPE_CHECKING, Literal

from mtg_utils._analysis import signal_keys
from mtg_utils._analysis.budgets import LIMITED_BIG_POWER
from mtg_utils._analysis.card_reads import repeating_creature_tokens
from mtg_utils._analysis.lanes import TOKEN_SUBTYPE_PAYOFF_KEYS
from mtg_utils._analysis.lanes.card_advantage import self_return_routes
from mtg_utils._analysis.lanes.counters_voltron import VOLTRON_GEAR_PUMP
from mtg_utils._analysis.roles import protects
from mtg_utils._analysis.signal_specs import SPECS, avenue_spec_for, spec_scope_for
from mtg_utils._card_ir.crosswalk import (
    PROTECTIVE_KEYWORDS,
    ends_the_game,
    is_evasive_body,
    iter_mod_sites,
    normalised_keyword,
    normalised_keyword_name,
    own_keyword_bodies,
    pt_mod_signs,
    reach_amount,
    self_drawbacks,
    static_mode_tag,
    tag_of,
    team_boost_or_grant_sites,
    unbound_x_reach,
)
from mtg_utils._card_ir.crosswalk.reads import (
    _present,
    dynamic_pt_mod_sites,
    filter_controller,
    filter_core_types,
    is_self_enters_trigger,
    unit_repeats,
)
from mtg_utils._card_ir.trees import object_facts, trees_for
from mtg_utils._tuner.calibration import COMMANDER, Calibration
from mtg_utils._tuner.classify import CardClass, is_premium, is_upgrade_target
from mtg_utils.card_classify import (
    EVASION_KEYWORDS,
    card_pt_int,
    classifying_keywords,
    is_creature,
)
from mtg_utils.formats import Game
from mtg_utils.theme_presets import get_preset, signal_keys_for

if TYPE_CHECKING:
    from mtg_utils._analysis.signals import Signal
    from mtg_utils._card_ir.crosswalk import AbilityUnit, ConceptTree

# Signal keys that mirror a hard-counted Spine role (ramp / draw / interaction). Not
# themes, so focus excludes their avenues: a "Ramp / big mana" avenue full of mana rocks
# and lands is scaffolding, not a lane the deck is built around. The interaction family
# has SIBLING removal lanes (exile removal, until-leaves exile, counterspells) that are
# equally scaffolding — excluding only "removal" let them masquerade as themes (e.g.
# "Exile removal under-supported theme" for a deck just running Swords / Path).
_SPINE_AVENUE_KEYS = frozenset(
    {
        "ramp",
        "card_draw_engine",
        "removal",
        "exile_removal",
        "exile_until_leaves",
        "counter_control",
        # Board wipes are the counted ``board_wipe`` Spine row; five of them read
        # as an emerging "Board wipes" theme to commit to or cut (2026-10-18).
        "mass_removal",
        # The row's one-sided and static shrinks (Massacre Wurm, Elesh Norn).
        "population_shrink",
    }
)

# Shape → (lo, hi) nonland average-MV band; ~4.0 is the soft ceiling (waived when the
# deck cheats costs). Centred ~3.0 per the verified research.
_AVG_BANDS = {
    "aggro": (1.8, 2.8),
    "midrange": (2.5, 3.5),
    "control": (2.8, 3.8),
    "combo": (2.0, 3.2),
}
_AVG_CEILING = 4.0

# The Game every band below is calibrated at: the 40-life Commander pod (CR 103.4c),
# where 21 commander damage wins (CR 903.10a). ``win_conditions`` scales from it to the
# Game the deck actually plays (``Format.game``).
CALIBRATION_GAME = Game(
    medium="paper", life=40, multiplayer=True, commander_damage=True
)
_CALIBRATION_LIFE = CALIBRATION_GAME.life

# The dedicated-closer bands (ADR-0024; floor ~3, archetype-scaled) live on the
# family's ``Calibration`` at CALIBRATION_GAME. Both bounds scale with starting life
# (``_life_scaled``): at 25 life one-on-one, ordinary threats close games and fewer
# dedicated closers are wanted.
# An evasive body reads as a closer from this power at _CALIBRATION_LIFE (~7 swings);
# the threshold scales with life so a 4-power flyer counts at 25 (~6 swings) but not
# at 40.
_EVASIVE_CLOSER_POWER = 6
_EVASIVE_CLOSER_POWER_FLOOR = 3
# A fixed-amount burn / drain is a closer when one resolution takes at least this share
# of starting life: 5 at _CALIBRATION_LIFE, 4 at 30, 3 at 25 or 20.
_BURN_CLOSER_FRACTION = 0.12

# Reach — burn / drain that ends a game — is ONE scope table x ONE amount read
# (``crosswalk.reads.reach_amount`` over the card's trees). Group scope ("each
# opponent") counts at any table; single-target scope counts only one-on-one, where
# "any target" is the finisher "each opponent" is at a pod. A SCALING amount (X, a
# devotion, a count, a loss repeated X times) is always a closer. A FIXED amount is a
# closer when one resolution takes ``_BURN_CLOSER_FRACTION`` of starting life in
# group scope, or the WHOLE starting life in single-target scope (Aetherflux
# Reservoir's 50 is a one-on-one closer; a bolt is removal, never a closer, even at
# 25 life). A symmetric "each player" sweep (Earthquake) is neither scope.


def _matches(card: dict, preset: str) -> bool:
    try:
        return get_preset(preset).matches(card)
    except KeyError:
        return False


def _life_scaled(value: int, life: int, *, floor: int) -> int:
    """``value`` (calibrated at ``_CALIBRATION_LIFE``) scaled to ``life``, rounded the
    same way ``Calibration.scaled`` rounds deck-size scaling (Python's round), never
    below ``floor``."""
    return max(floor, round(value * life / _CALIBRATION_LIFE))


def _reach_closes(trees: Sequence[ConceptTree], *, game: Game) -> bool:
    """Burn / drain that closes ``game`` (see the reach table above): each effect's
    scope paired with the fixed amount that closes from that scope."""
    group_limit = math.ceil(game.life * _BURN_CLOSER_FRACTION)
    for tree in trees:
        unbound = unbound_x_reach(tree)  # an X phase parked (its amount scales)
        if unbound == "group" or (unbound == "single" and not game.multiplayer):
            return True
        for unit in tree.units:
            for node in unit.iter_typed():
                reach = reach_amount(unit.node, node)
                if reach is None:
                    continue
                scope, amount = reach
                if scope == "single" and game.multiplayer:
                    continue
                limit = group_limit if scope == "group" else game.life
                if amount is None or amount >= limit:
                    return True
    return False


def _one_shot_team_pump(trees: Sequence[ConceptTree]) -> bool:
    """A one-shot team pump that swings for the win — Overrun, Craterhoof Behemoth,
    Triumph of the Hordes: the ``team_boost_or_grant`` lane's keyword grant to your
    team, from
    a spell, trigger or activation, that also gives the team +N power. A static
    anthem (Akroma's Memorial, Always Watching, Glorious Anthem) is board presence,
    and a one-shot grant with no pump (Azorius Charm's lifelink, Crash Through's
    trample) is a trick, not a closer."""
    return any(
        unit.origin != "static" and pt_mod_signs(sdef)[0] > 0
        for tree in trees
        for unit, sdef in team_boost_or_grant_sites(tree)
    )


def _voltron_pieces(classes: Sequence[CardClass]) -> list[str]:
    """The equipment / aura cards a voltron plan is made of — walked once per tune, in
    ``win_conditions``, which keeps the list for the density test, the protected set,
    and the ``voltron`` flag ``protection`` reuses."""
    return sorted(
        c.name
        for c in classes
        if _matches(c.record, "equip") or _matches(c.record, "auras")
    )


def _is_voltron(pieces: Sequence[str], deck_size: int, cal: Calibration) -> bool:
    """Equip/aura density that reads as a voltron plan (shared by the protection
    advisory and the closer count); never outside a family with the read."""
    if cal.voltron_pieces is None:
        return False
    return len(pieces) >= cal.scaled(cal.voltron_pieces, deck_size)


def _slots(cards: Sequence[CardClass]) -> int:
    """How many deck SLOTS a set of classes fills — copies, not names (a 60-card
    deck of 4-ofs holds ~15 distinct nonland names; every floor counts slots)."""
    return sum(c.quantity for c in cards)


# ── Efficiency ────────────────────────────────────────────────────────────────


def efficiency(
    classes: Sequence[CardClass],
    *,
    shape: str,
    avg_cmc: float,
    deck_size: int,
    cal: Calibration = COMMANDER,
) -> dict:
    nonland = [c for c in classes if c.bucket not in ("land", "commander")]
    ramp_classes = [c for c in classes if "ramp" in c.roles]
    low_classes = [c for c in nonland if c.cmc <= 2.0]
    top_classes = [c for c in nonland if c.cmc >= 6.0]
    ramp_cards = [c.name for c in ramp_classes]
    low_cards = [c.name for c in low_classes]
    top_cards = [c.name for c in top_classes]
    ramp, low, top = _slots(ramp_classes), _slots(low_classes), _slots(top_classes)
    cheats = _slots([c for c in classes if _matches(c.record, "reanimate")]) >= 2

    lo, hi = _AVG_BANDS.get(shape, _AVG_BANDS["midrange"])
    if (avg_cmc > _AVG_CEILING and not cheats) or avg_cmc > hi + 0.3:
        avg_status = "top_heavy"
    else:
        avg_status = "ok"

    ramp_want: int | None
    if cal.ramp_want is None:
        # Ramp is not an axis for this family (a Burn deck at zero ramp is fine).
        ramp_want, ramp_status = None, "n/a"
    else:
        low_w, mid_w, high_w = cal.ramp_want
        ramp_want = high_w if avg_cmc >= 3.3 else (low_w if avg_cmc <= 2.6 else mid_w)
        ramp_want = cal.scaled(ramp_want, deck_size)
        ramp_status = "low" if ramp < ramp_want - 2 else "ok"

    front_want = cal.scaled(
        cal.front_want.get(shape, cal.front_want[cal.default_shape]), deck_size
    )
    front_status = "thin" if low < round(front_want * 0.7) else "ok"

    top_lo = cal.scaled(cal.top_end[0], deck_size)
    top_hi = cal.scaled(cal.top_end[1], deck_size)
    if top < top_lo:
        top_status = "thin"
    elif top > top_hi:
        top_status = "clogged"
    else:
        top_status = "ok"

    if avg_status == "top_heavy":
        verdict = "top-heavy"
    elif top_status == "clogged":
        verdict = "top-end clogged"
    elif top_status == "thin":
        verdict = "thin top-end"
    elif front_status == "thin":
        verdict = "thin early game"
    else:
        verdict = "ok"

    return {
        "verdict": verdict,
        "avg_mv": {"value": round(avg_cmc, 2), "band": [lo, hi], "status": avg_status},
        "ramp": {
            "have": ramp,
            "want": ramp_want,
            "status": ramp_status,
            "cards": ramp_cards,
        },
        "front_load": {
            "have": low,
            "want": front_want,
            "status": front_status,
            "cards": low_cards,
        },
        "top_end": {
            "have": top,
            "want": [top_lo, top_hi],
            "status": top_status,
            "cards": top_cards,
        },
        "cost_cheat_waiver": cheats,
    }


# ── Focus ─────────────────────────────────────────────────────────────────────


# Doer lanes cared about beyond (or instead of) their ``<x>_matters`` /
# ``wants_<x>`` sibling (ADR-0034's naming): key -> the extra payoff keys,
# checked against the manifest. Every token doer — the creature-token maker
# and each predefined-token maker (Treasure, Clue, Food, Blood: CR 111.10) —
# is cared about by a subject-less tokens payoff and a token doubler (Adrix
# and Nev, Esix beside Deep Clue Sea's twenty Clue makers, 2026-10-18). A
# polymorph (``wants_fodder``: Jace's -3, Mass Polymorph) cares about
# creature-token makers too — the tokens are what it transforms.
_TOKEN_PAYOFF_KEYS = ("tokens_matter", "token_doubling")
# "Activated-ability engine" is served as the cost reducers, untappers and
# haste-for-abilities that power an activated ability (its spec); a card that
# merely HAS one (``activated_ability``) is the payoff target, not a builder —
# eleven such cards made it Abzan Armor's main over its forty-two-deep
# toughness lane, and two made the Jace precon's phantom emerging theme
# (2026-10-18). The untap engines are the cards that care.
_CARES_ALIASES: dict[str, tuple[str, ...]] = {
    "token_maker": (*_TOKEN_PAYOFF_KEYS, "wants_fodder"),
    **{f"{kind}_makers": _TOKEN_PAYOFF_KEYS for kind in TOKEN_SUBTYPE_PAYOFF_KEYS},
    "activated_ability": ("untap_engine",),
    # an extra step is cared about by the triggers it repeats
    **{maker: (payoff,) for maker, payoff in signal_keys.STEP_TRIGGER_KEYS.items()},
    # The sacrifice theme's two halves share one avenue (one spec), and each is
    # cared about by both, as the one mixed key was until 2026-11-28: the outlets
    # (Viscera Seer) and the payoffs (Mayhem Devil).
    **dict.fromkeys(
        (signal_keys.SACRIFICE_OUTLETS, signal_keys.SACRIFICE_PAYOFFS),
        (signal_keys.SACRIFICE_OUTLETS, signal_keys.SACRIFICE_PAYOFFS),
    ),
}


def _cares_keys(key: str) -> tuple[str, ...]:
    """The keys whose emitters CARE about an avenue opened by ``key``.

    A ``<x>_makers`` (doer) lane is fed by its makers, but the cards that care are
    the payoff side: ``<x>_matters`` and ``wants_<x>`` (a card whose own identity
    wants the mechanic done to it), plus its ``_CARES_ALIASES``, whichever the
    lanes serve. A doer lane with no served payoff (mill, edict, clone, theft, …)
    is cared about by its doers — the deck doing the thing is the theme. Every
    other key cares about itself."""
    candidates = _CARES_ALIASES.get(key, ())
    if key.endswith("_makers"):
        base = key[: -len("_makers")]
        candidates = (f"{base}_matters", f"wants_{base}", *candidates)
    if not candidates:
        return (key,)
    from mtg_utils._analysis.lanes import SERVED_SIGNAL_KEYS

    payoffs = tuple(k for k in candidates if k in SERVED_SIGNAL_KEYS)
    return payoffs or (key,)


#: Payoff keys a feeder count says nothing about: the umbrella payoffs every
#: deck of the type feeds (an enchantment, a creature), the step triggers (an
#: upkeep trigger works without an extra upkeep; the step makers CARE about
#: them, not the reverse), and the suit-up payoffs the voltron package reads
#: by its own gear. A payoff whose feeders :func:`payoff_feeders` cannot name
#: is never dead.
NO_FEEDER_READ: frozenset[str] = frozenset(
    {
        "graveyard_matters",
        "graveyard_makers",
        "permanent_etb",
        "enchantments_matter",
        "artifacts_matter",
        "creatures_matter",
        "attack_matters",
        "lands_matter",
        "historic_matters",
        "legends_matter",
        "spellcast_matters",
        "combat_damage_matters",
        "voltron_matters",
        # A life payment is read as wanting life gain (Black Market
        # Connections); an untapper as caring about activated abilities
        # (Teferi, Hero of Dominaria): neither is what the card is for.
        "wants_lifegain",
        "untap_engine",
        *signal_keys.STEP_TRIGGER_KEYS.values(),
    }
)
#: The sacrifice theme's halves care about each other (``_CARES_ALIASES``), and
#: neither is a payoff the other has to feed: a sacrifice payoff is fed by a
#: Treasure or a Clue sacrificing itself (Mayhem Devil) as much as by an
#: outlet. Left out of :func:`payoff_feeders` only; a sacrifice is still
#: something a card does (``card_gates``' doers).
_HALVES_OF_ONE_THEME: frozenset[str] = frozenset(
    {signal_keys.SACRIFICE_OUTLETS, signal_keys.SACRIFICE_PAYOFFS}
)
#: Keys that say what a card IS, not what it does on its own — its types, a
#: body's keywords, a static pump — so they never make a payoff "alive" by
#: themselves (``swaps.dead_payoff``'s doer test).
NEUTRAL_KEYS: frozenset[str] = frozenset(
    {
        # The boost umbrella (ADR-0065): its delivering key decides.
        signal_keys.BOOSTS_OTHERS,
        "permanent_etb",
        "activated_ability",
        "keyword_bodies",
        "type_matters",
        "subtype_ref",
        "anthem_static",
        "count_anthem",
        "scaling_pump",
        "team_boost_or_grant",
        "evasion_self",
        "self_etb_payload",
        "variable_pt",
        "has_changeling",
        "creatures_matter",
        "artifacts_matter",
        "enchantments_matter",
        "lands_matter",
        "historic_matters",
        "legends_matter",
    }
)
#: Idents of a doer key that say what the card IS all the same: its own static
#: size ("~ gets +2/+2 as long as you control a Dinosaur", ADR-0065's
#: ``self_boost|you|static``), the body as ``variable_pt`` and ``anthem_static``
#: are. The key's other subjects stay doers: an activated self-pump is a mana
#: sink that works in any deck, and a triggered one or its own counters grow
#: it off an event the trigger names, which can be one any deck makes (an
#: attack, its own entering).
NEUTRAL_IDENTS: frozenset[str] = frozenset(
    {f"{signal_keys.SELF_BOOST}|you|{signal_keys.SELF_BOOST_STATIC}"}
)
#: The feeders the cares map does not name: a counter doubler is fed by the
#: counter makers (CR 122.1: a counter the deck places), a token doubler by
#: the token makers (a token the deck creates, CR 111.1), a hand-size payoff
#: by the draw engines beside the hand-size makers.
_EXTRA_FEEDERS: dict[str, frozenset[str]] = {
    "counter_doubling": frozenset(
        {"plus_one_makers", "any_counter_makers", "proliferate_makers"}
    ),
    "counter_replace_bonus": frozenset(
        {"plus_one_makers", "any_counter_makers", "proliferate_makers"}
    ),
    "token_doubling": frozenset(
        {signal_keys.TOKEN_MAKER, "mass_token_makers", "token_copy_makers"}
    ),
    "tokens_matter": frozenset(
        {signal_keys.TOKEN_MAKER, "mass_token_makers", "token_copy_makers"}
    ),
    "big_hand_matters": frozenset({"big_hand_makers", "card_draw_engine"}),
}


@functools.cache
def payoff_feeders() -> Mapping[str, frozenset[str]]:
    """Payoff key → the served doer keys that feed it: the inverse of
    :func:`_cares_keys` over every served key (``plus_one_matters`` ←
    ``plus_one_makers``, ``wants_fodder`` ← the token makers), plus
    :data:`_EXTRA_FEEDERS`; :data:`NO_FEEDER_READ` left out. The tuner's
    dead-payoff read (``swaps.dead_payoff``) counts a deck's feeders by it."""
    from mtg_utils._analysis.lanes import SERVED_SIGNAL_KEYS

    inverse: dict[str, set[str]] = {}
    for key in SERVED_SIGNAL_KEYS:
        for carer in _cares_keys(key):
            if carer != key:
                inverse.setdefault(carer, set()).add(key)
    for key, feeders in _EXTRA_FEEDERS.items():
        inverse.setdefault(key, set()).update(feeders)
    return {
        key: frozenset(f for f in feeders if f in SERVED_SIGNAL_KEYS)
        for key, feeders in inverse.items()
        if key not in NO_FEEDER_READ
        and key not in _HALVES_OF_ONE_THEME
        and feeders & SERVED_SIGNAL_KEYS
    }


def _scopes_apart(ckey: str, emitter_scope: str, avenue_scope: str) -> bool:
    """True when the cared-about key ``ckey`` gives both scopes avenues of their
    own (``SPECS`` holds an entry for each): a ``graveyard_matters|you`` payoff
    is "Your graveyard", and never cares about "Opponents' graveyards". A scope
    the key does not split (a doer's ``any`` / ``each``) stays scope-blind."""
    return (
        emitter_scope != avenue_scope
        and (ckey, emitter_scope) in SPECS
        and (ckey, avenue_scope) in SPECS
    )


# The keys of the avenue that suits up one creature with Equipment and Auras
# (the payoff side and the attach / tutor side; both serve the same package).
_SUIT_UP_KEYS = frozenset({"voltron_matters", "voltron_makers"})
#: The idents a commander's held lane counts as its doers beside its own: a
#: commander that attaches gear (``voltron_makers``: Ellivere's Roles, an
#: equip-for-free or gear-fetch) suits creatures up with the Auras and Equipment
#: that pump the creature they are attached to (``voltron_makers|you|pump``,
#: CR 301.5a / 303.4) — the lane's own material, not upgrade slots off every
#: lane. Under Virtue and Valor the slots traded Daybreak Coronet, Angelic
#: Destiny, Ancestral Mask and Snake Umbra (none a guide cut) for Equipment.
_LANE_DOER_IDENTS: Mapping[tuple[str, str, str], tuple[tuple[str, str, str], ...]] = {
    ("voltron_makers", "you", ""): (("voltron_makers", "you", VOLTRON_GEAR_PUMP),),
}

# The carer-set overlap at which two avenues are one theme read twice. A Jaccard
# share, not containment: a two-carer sub whose carers also care about a 20-carer
# main is a narrower direction of its own, not the main read again.
#: A commander-held lane this many times as specific (rarer in the pool) as a
#: kept held lane is a distinct mechanic and never folds into it (ADR-0061).
_FOLD_SPECIFICITY = 5.0
_SAME_CARERS_SHARE = 0.9
# ...and the share of the SMALLER avenue's members the two must also have in
# common. One carer set can reward two pools no card feeds both of: subject-less
# tokens anthems care about Soldier makers and Spirit makers alike, and the two
# tribes are still two avenues. Polymorph fodder and Token generators share ten
# of the smaller's eleven members; a majority is the floor (a single shared
# card — a maker of both kinds — is not one pool).
_SAME_CARERS_MEMBER_SHARE = 0.5


def _same_carers(a: set[str], b: set[str]) -> bool:
    """Two avenues one set of cards cares about: at least two carers each and a
    Jaccard overlap of ``_SAME_CARERS_SHARE``. Below ten carers that is the same
    set exactly (the four polymorph cards caring about both "Polymorph fodder" and
    "Token generators"); a 40-carer theme tolerates a stray. One shared carer
    (Sun Titan alone) is never a fold."""
    if len(a) < 2 or len(b) < 2:
        return False
    return len(a & b) / len(a | b) >= _SAME_CARERS_SHARE


def _grant_leaves_slot(card: CardClass) -> bool:
    """Whether a card's grant leaves it an upgrade slot: it grants nothing, or
    its grant grades below premium (ADR-0040 §4, amended 2026-10-26). A Granter
    is judged by its grant first — a weak one is low-value whatever its
    play-rate, a premium one never a slot — and among the solid ones play-rate
    breaks the tie, as it orders every slot. Of the 25 precons' solid Granters
    ranked past ``UPGRADE_RANK`` the guides cut 0.30 (14 of 47 in a lane, 6 of 17
    off it), against 0.12 of the premium ones and 0.24 of the decks' cards;
    shielding them all left Sliver Swarm's tune at fifteen swaps (2026-10-26:
    as slots, 19 swaps, six guide cuts and four guide adds more)."""
    return card.grant_grade != "premium"


def focus(
    classes: Sequence[CardClass],
    *,
    deck_size: int,
    deck_signals: Sequence = (),
    commander_idents: frozenset[tuple[str, str, str]] = frozenset(),
    emitters: Mapping[tuple[str, str, str], frozenset[str]] | None = None,
    medium: str = "paper",
    tribal_payoff_subjects: frozenset[str] | None = None,
    cal: Calibration = COMMANDER,
    playrate_condemns: bool | None = None,
    base_rates: Mapping[str, float] | None = None,
) -> dict:
    # ``base_rates``: each ident's share of the pool (``signals_index
    # .ident_base_rates``), the specificity read picking the commander's primary
    # lane (ADR-0061); ``None`` (no bulk, the older tests) keeps the carer-count
    # order.
    # Each deck signal's avenue, resolved once (``avenue_spec_for``: a per-subject
    # spec for a subject key's signal, and no avenue for a subject the key's own
    # serve leaves out; four passes below read it).
    resolved = [(sig, spec) for sig in deck_signals if (spec := avenue_spec_for(sig))]

    def labels_where(pred: Callable[[Signal], bool]) -> set[str]:
        return {spec.label for sig, spec in resolved if pred(sig)}

    # Avenues that are really Spine roles (ramp/draw/removal) are not themes — exclude
    # them so the deck's mana base + scaffolding can't masquerade as its main lane.
    excluded = labels_where(lambda sig: sig.key in _SPINE_AVENUE_KEYS)

    def themes(card: CardClass) -> list[str]:
        return [lbl for lbl in card.served if lbl not in excluded]

    nonland = [c for c in classes if c.bucket not in ("land", "commander")]
    engine = [c for c in classes if c.bucket == "engine"]

    # Depth counts NONLAND supporters only (a land is mana base, never theme support) of
    # genuine theme avenues — engine cards + dual-purpose Spine cards that feed a theme.
    # Names are listed once; depth counts slots (copies). The one exception is an
    # avenue whose serve says its lands feed it (``Serve.lands_feed`` — the
    # land-type lane: the Deserts a Desert payoff counts); a land feeds that
    # avenue and no other.
    land_lanes = {spec.label for _sig, spec in resolved if spec.serve.lands_feed}
    members: dict[str, list[str]] = {}
    depth: dict[str, int] = {}
    for c in classes:
        for label in themes(c):
            if c.bucket == "land" and label not in land_lanes:
                continue
            members.setdefault(label, []).append(c.name)
            depth[label] = depth.get(label, 0) + c.quantity

    # Two-tier viability (research: 1 main + 1 *sub*-theme; a sub is shallower than the
    # main, so it gets a lower floor — not the same bar as the main).
    main_floor = max(1, cal.scaled(cal.focus_main, deck_size))
    sub_floor = max(1, cal.scaled(cal.focus_sub, deck_size))
    emerging_floor = max(1, cal.scaled(cal.focus_emerging, deck_size))
    carer_floor = max(1, cal.scaled(cal.focus_carers, deck_size))
    # The cards that CARE about each avenue (its "carers"): those emitting its key,
    # read off the payoff side of the lane (a ``<x>_makers`` avenue is fed by the
    # makers, but the cards that care about it are the ``<x>_matters`` emitters —
    # nine cards in the Jace precon gain life, and only Niv-Mizzet cares).
    # ``None`` (a caller with no ``read_deck_signals`` pass: the older focus
    # tests) skips the gate: every deep avenue is built.
    # An avenue the COMMANDER itself holds (``commander_idents``: the idents the
    # commander emits, read record-level by ``read_deck_signals`` so a transform
    # commander's faces and a folded object count) is the deck's own axis. It is
    # never fed and never collapsed into a generic avenue whose members happen to
    # be the same cards: a serve that credits the lane's PAYOFFS as on-theme
    # (cheat_into_play credits every power-5+ body) can make the lane's avenue
    # ≥80 % the bombs it cheats in, and "Big creatures / power matters" (the same
    # bombs, plus a few more) then swallowed it — the Jace, Multiverse Architect
    # polymorph precon read SPREAD-THIN over Historic / Cantrips / Combat with its
    # engine unnamed (2026-10-17). Held avenues DO collapse into one another: a
    # commander's one ability emits sibling lanes (Jace's -3 is cheat_into_play,
    # dig_until and topdeck_selection at once), and the narrower reads are the
    # same cards as the broad one.
    # (A held SPINE ident — Jace's +1 draw — is scaffolding like any other:
    # it opens no lane, and its emitters (Brainstorm) are not the lane's cards.)
    held_idents = {
        (sig.key, sig.scope, sig.subject): spec.label
        for sig, spec in resolved
        if (sig.key, sig.scope, sig.subject) in commander_idents
        and spec.label not in excluded
    }
    commander_held = set(held_idents.values())
    member_sets = {lbl: frozenset(names) for lbl, names in members.items()}
    land_names = {c.name for c in classes if c.bucket == "land"}

    # Under a creature commander the suit-up avenue never folds into another
    # theme: its page holds Equipment, an artifact type that attaches only to a
    # creature (CR 205.3g, 301.5), which an overlapping theme's page — the
    # Enchantments its Auras share — never reaches. Virtue and Valor's Voltron
    # (31 deep, 27 of them Auras) folded into Enchantments, so no theme page
    # held an Equipment; kept, and given its own theme adds as a second main
    # (``issues.Sourcing.theme_avenues``), its tune adds the guides' Swiftfoot
    # Boots, Lightning Greaves and Skullclamp (25 precons, 2026-10-24). It
    # still folds into its own sibling (the attach / tutor read of the package).
    suit_up = (
        labels_where(lambda sig: sig.key in _SUIT_UP_KEYS)
        if any(is_creature(c.record) for c in classes if c.bucket == "commander")
        else set()
    )

    # A lane the commander holds that is deep enough to be a main theme never
    # folds into a tribe the commander also holds: the tribe's page is a type
    # search, its members the tribe's own cards, so the lane's cards beyond the
    # tribe — the ones its own page holds — are reached by no page. Blood Rites'
    # Aristocrats (28 deep, all but two of them Vampires, once Clavileño's
    # granted dies trigger reads as a death payoff) folded into Vampire tribal,
    # and no search held the guide's sacrifice package (Altar of Dementia, Pyre
    # of Heroes, Victimize).
    # Nor does a tribe the commander pays off fold into a lane that isn't a
    # tribe, for the same reason the other way round: the lane's page never
    # holds the tribe's members beyond it — its changelings (every creature
    # type, CR 702.73a) and the type-changers that make your creatures the
    # tribe (Conspiracy). Disa the Restless's Lhurgoyfs (11
    # deep) folded into "Your graveyard", and no search held the guides'
    # Changeling Outcast, Conspiracy, Tarmogoyf or Terravore (Graveyard
    # Overdrive). The commander pays it off when it is no member itself (a
    # body's own creature types read as ``type_matters`` membership, Zurgo
    # Stormrender's Orc) and another deck card pays it off too
    # (``tribal_payoff_subjects``). Saheeli, Radiant Creator's Artificers stay
    # folded into her artifacts: she is one, and kept apart they read as lane
    # cards the guides cut (Living Energy, 2026-10-30: two guide cuts fewer).
    def is_tribe(sig: Signal) -> bool:
        return sig.key == signal_keys.TYPE_MATTERS and bool(sig.subject)

    tribes = labels_where(is_tribe)
    commander_facts = [
        object_facts(c.record) for c in classes if c.bucket == "commander"
    ]
    paid_tribes = labels_where(
        lambda sig: (
            is_tribe(sig)
            and (
                tribal_payoff_subjects is None or sig.subject in tribal_payoff_subjects
            )
            and not any(f.has_subtype(sig.subject) for f in commander_facts)
        )
    )

    # A held lane's specificity: the pool share of the rarest held ident it
    # holds (ADR-0061; ``None`` rates without a bulk keep the carer-count order).
    rates = base_rates

    def specificity(lbl: str) -> float:
        """The lane's pool share: that of the BROADEST held ident it holds — a
        lane's page is its broad key's, so a rare subject riding on an umbrella
        label (Killian's ``enchantments_matter|you|etb`` on "Enchantments")
        doesn't make the umbrella distinctive."""
        held = [
            (rates or {}).get("|".join(ident), 1.0)
            for ident, label in held_idents.items()
            if label == lbl
        ]
        return max(held) if held else 1.0

    def held_emitters(lbl: str) -> int:
        """How many deck cards emit one of the held idents ``lbl`` holds — the
        lane's builders before the carers are known."""
        names: set[str] = set()
        for ident, label in held_idents.items():
            if label == lbl and emitters is not None:
                names.update(emitters.get(ident, ()))
        return len(names - land_names)

    def distinctive_enough(lbl: str) -> bool:
        """A held lane that may stand apart on specificity: emerging-deep with
        at least the carer floor of builders. Saheeli's two-emitter Artificer
        lane is not one (the audit folded it into her artifacts on purpose)."""
        return depth.get(lbl, 0) >= emerging_floor and held_emitters(lbl) >= max(
            2, carer_floor
        )

    def folds(lbl: str, kept: Sequence[str], same: Callable[[str, str], bool]) -> bool:
        """``lbl`` is a kept avenue read again (``same``): against any kept
        avenue for an ordinary one, only the commander's other lanes for a lane
        the commander holds (never a tribe, for one as deep as a main —
        ``tribes`` — and only another tribe for a tribe a deck card pays off,
        ``paid_tribes``; never a lane five times as specific as the kept one —
        Mirko's surveil beside his graveyard, a distinct mechanic, not a
        re-read), and only another suit-up read for the suit-up avenue under a
        creature commander (``suit_up``)."""
        if lbl in commander_held:
            kept = [k for k in kept if k in commander_held]
            if rates is not None and distinctive_enough(lbl):
                kept = [
                    k
                    for k in kept
                    if specificity(lbl) >= _FOLD_SPECIFICITY * specificity(k)
                ]
            if lbl in paid_tribes:
                kept = [k for k in kept if k in tribes]
            elif lbl not in tribes and depth.get(lbl, 0) >= main_floor:
                kept = [k for k in kept if k not in tribes]
        if lbl in suit_up:
            kept = [k for k in kept if k in suit_up]
        return any(same(lbl, k) for k in kept)

    def same_members(lbl: str, k: str) -> bool:
        """≥80 % of ``lbl``'s members are ``k``'s."""
        s = member_sets.get(lbl, frozenset())
        return bool(s) and len(s & member_sets[k]) / len(s) >= 0.8

    # The commander's own lanes, collapsed among themselves (deepest first: one
    # ability's sibling reads share the same cards, and the broad read is the
    # lane). The PRIMARY lane among them is chosen below, once the carers are
    # known. The commander's lanes are a set, so the label breaks a depth tie:
    # set order made Death Toll's "Your graveyard" / "Graveyard engine" (one
    # lane, equally deep) swap from run to run. Every later ordering walks
    # this list or the deck's ranked signals, both deterministic.
    held_kept: list[str] = []
    for lbl in sorted(
        commander_held, key=lambda lbl: (depth.get(lbl, 0), lbl), reverse=True
    ):
        if not folds(lbl, held_kept, same_members):
            held_kept.append(lbl)
    commander_members: set[str] = set()
    for lbl in held_kept:
        commander_members.update(member_sets.get(lbl, ()))
    # The cards that DO what the commander's lanes do (emit an ident of a lane
    # that survived the collapse) — the polymorphs beside Jace, not the bombs
    # the serve credits as their payoffs, and not the scry cards a collapsed
    # sibling read (topdeck_selection) would have swept in. A folded lane's
    # doers stay out even where they are the kept lane's members: the folded
    # lane is a narrower read of the kept one, and its doers are that read's
    # cards, not the commander's (backlog: "A folded held lane keeps its doers").
    lane_doers: set[str] = set()
    for ident, lbl in held_idents.items():
        if lbl in held_kept and emitters is not None:
            for doer in (ident, *_LANE_DOER_IDENTS.get(ident, ())):
                lane_doers.update(emitters.get(doer, ()))
    lane_doers -= land_names

    # The cards that CARE about each avenue (its "carers"): those emitting its
    # key, read off the payoff side of the lane (a ``<x>_makers`` avenue is fed
    # by the makers, but the cards that care about it are the ``<x>_matters``
    # emitters — nine cards in the Jace precon gain life, and only Niv-Mizzet
    # cares). The read ignores scope where the payoff key does not split by it
    # (a doer lane emits ``any`` / ``each`` where its payoff sibling emits
    # ``you``); a key whose specs give ``you`` and ``opponents`` avenues of
    # their own (graveyard_matters, lifeloss_matters, creature_etb) credits an
    # emitter to its own scope's avenue alone — under Teval every self-mill
    # payoff read as a carer of "Opponents' graveyards" too, 43 of them
    # (``_scopes_apart``). Carers never count lands (a creature land's attack
    # trigger is mana base that happens to attack, not a card built toward
    # Combat). A payoff with no subject cares about every subject of its doer
    # key (a tokens anthem cares about Mite makers and Soldier makers alike).
    # ``None`` (a caller with no ``read_deck_signals`` pass: the older focus
    # tests) skips the gate: every deep avenue is built.
    cares: dict[str, set[str]] = {}
    if emitters is not None:
        by_key_subject: dict[tuple[str, str], dict[str, set[str]]] = {}
        for (ekey, escope, esubject), names in emitters.items():
            by_key_subject.setdefault((ekey, esubject), {}).setdefault(
                escope, set()
            ).update(names)
        for sig, spec in resolved:
            bucket = cares.setdefault(spec.label, set())
            avenue_scope = spec_scope_for(sig.key, sig.scope) or sig.scope
            for ckey in _cares_keys(sig.key):
                subjects = (
                    (sig.subject, "")
                    if sig.subject
                    and (sig.key, sig.subject) not in signal_keys.DOER_SUBJECTS
                    else ("",)
                )
                for subject in subjects:
                    for escope, names in by_key_subject.get(
                        (ckey, subject), {}
                    ).items():
                        if not _scopes_apart(ckey, escope, avenue_scope):
                            bucket.update(names)
            bucket.difference_update(land_names)

    def own_carers(lbl: str) -> set[str]:
        """The cards that care about ``lbl`` on their own account. A carer the
        commander's lane serves as a PAYOFF (a member of a held avenue that does
        not itself emit the held ident) is the commander's lane seen through a
        sibling key — the power-5+ bombs Jace cheats in carry attack triggers
        and spell triggers, which read as nine cards building toward Combat and
        a Spellslinger main — so it is discounted here. A card that DOES what
        the lane does (a polymorph wanting fodder) and a card the lane does not
        account for (Dreadhorde Invasion, Windcrag Siege) still count. The held
        avenues themselves keep every carer."""
        carers = cares.get(lbl, set())
        if lbl in commander_held:
            return carers
        return {
            n for n in carers if not (n in commander_members and n not in lane_doers)
        }

    carers = {lbl: own_carers(lbl) for lbl in cares}
    main_carer_floor = max(carer_floor, cal.scaled(cal.focus_main_carers, deck_size))

    def care_count(lbl: str) -> int:
        return len(carers.get(lbl, ()))

    def carers_of(labels: Iterable[str]) -> set[str]:
        """Every card caring about any of ``labels``."""
        return set().union(*(carers.get(lbl, set()) for lbl in labels))

    def one_theme(lbl: str, k: str) -> bool:
        """``lbl`` is ``k`` read again: ≥80 % its members, or the same cards
        caring about both (``_same_carers``) over largely the same members
        (``_SAME_CARERS_MEMBER_SHARE``). The polymorphs care about "Polymorph
        fodder" and "Token generators" alike (``_CARES_ALIASES``), and under
        Jace the two read as two subs with one carer set (Multiverse Reforged,
        2026-10-18)."""
        if same_members(lbl, k):
            return True
        mine, theirs = member_sets.get(lbl, frozenset()), member_sets[k]
        smaller = min(len(mine), len(theirs))
        return (
            smaller > 0
            and len(mine & theirs) / smaller >= _SAME_CARERS_MEMBER_SHARE
            and _same_carers(carers.get(lbl, set()), carers.get(k, set()))
        )

    # The commander's PRIMARY lane: of its own lanes, the one the most cards
    # care about, then the deepest. Depth alone picked "Combat" (17 deep, 12
    # caring) over "Goad & politics" (16 deep, 16 caring) under Nelly Borca,
    # whose attack trigger is how she goads (Blame Game precon, 2026-10-18).
    # Only a held lane deep enough to be shown can be the primary: Bello's
    # "Combat damage to opponents" (4 deep, 4 caring) outranked his Animation
    # lane (28 deep, 1 caring) and, below the sub floor, was never reported — so
    # the deck had no main at all (Animated Army precon, 2026-10-18).
    showable = [lbl for lbl in held_kept if depth.get(lbl, 0) >= sub_floor]
    primary = (
        max(showable or held_kept, key=lambda lbl: (care_count(lbl), depth.get(lbl, 0)))
        if held_kept
        else None
    )
    # Specificity first (ADR-0061): of the commander's lanes at least emerging-deep
    # with two or more carers, the one its rarest ident makes the most distinctive
    # — Killian's Auras and goad (0.4-0.7% of the pool) over his attack trigger
    # (6%), Mirko's surveil over his graveyard. Carer count broke the tie the
    # other way in 7 of 35 audited precons (the review's §5 table), and the
    # umbrella lane stays a main beside it (``is_main``).
    distinctive = [lbl for lbl in held_kept if distinctive_enough(lbl)]
    forced_primary: str | None = None
    if rates is not None and distinctive:
        # Rarity per card the deck holds: a 31-card Aura lane at 0.7% outranks a
        # 9-card goad lane at 0.4%; a 6-card surveil lane at 0.1% outranks a
        # 23-card graveyard lane at 10%.
        primary = forced_primary = min(
            distinctive,
            key=lambda lbl: (specificity(lbl) / depth.get(lbl, 1), lbl),
        )

    def built(lbl: str, floor: int, *, in_proportion: bool = False) -> bool:
        """Deep in feeders AND enough cards care (or the commander does). On the
        stock Jace precon "Historic" was 32 deep — every legendary creature and
        every rock serves it — with one card caring (Jhoira), and read as the
        main theme while the polymorph engine read as a sub (2026-10-17).
        ``in_proportion`` also holds the carers to ``focus_main_carer_share``
        of the depth."""
        if emitters is None or lbl in commander_held:
            return True
        care = care_count(lbl)
        return care >= floor and (
            not in_proportion or care >= cal.focus_main_carer_share * depth[lbl]
        )

    def rank_key(lbl: str) -> tuple[bool, bool, int, int]:
        """The commander's own lanes first (the issue remedies source adds from
        the first viable avenue), the primary at their head, then the deepest —
        then by how many cards care, then by depth."""
        if lbl in commander_held:
            return (True, lbl == primary, depth[lbl], care_count(lbl))
        return (False, False, care_count(lbl), depth[lbl])

    # Built avenues rank by ``rank_key``; a fed avenue (deep, but nobody built
    # toward it) is reported apart and shapes nothing.
    candidates: list[str] = []
    fed: list[str] = []
    for lbl, d in depth.items():
        # A specificity-chosen primary is viable whatever its depth (a main by
        # definition, below).
        if d >= sub_floor or lbl == forced_primary:
            (candidates if built(lbl, carer_floor) else fed).append(lbl)
    candidates.sort(key=rank_key, reverse=True)
    # Every avenue somebody built toward, collapsed near-duplicates included (a
    # card on the Magecraft side of a Spellslinger / Magecraft pair is still
    # on a built theme): what the fed-only re-bucket below measures against.
    built_labels = set(candidates)
    # Collapse near-duplicate avenues that are really one theme: drop an avenue
    # ≥80% covered by one already kept, or cared about by the same cards — a
    # higher-ranked one, which since the commander-held / carers ordering above
    # need not be the deeper one (e.g. Spellslinger / Magecraft).
    viable: list[str] = []
    for lbl in candidates:
        if not folds(lbl, viable, one_theme):
            viable.append(lbl)

    # The commander's primary lane is a main theme by definition, whatever its
    # depth. Any other main needs depth AND builders: a broad serve (every
    # artifact, every instant) is deep in any deck, so without the carer bar
    # "Artifacts" read as a main theme on sixteen rocks (2026-10-18). Builders
    # are also measured against the feeders (``focus_main_carer_share``).
    # A main the commander does not hold is a direction of its own only when its
    # builders are its own: when at least half of them also care about the
    # primary lane it is the primary seen through another key, a sub beside it.
    # Quick Draw's spells-in-the-graveyard payoffs (22 deep, 12 caring, seven of
    # them Spellslinger carers) read as a second main and the precon as
    # SPREAD-THIN once surveil and flashback reached the graveyard serve
    # (2026-10-18). Half is this read's own line, not a rule.
    primary_carers = carers.get(primary, set()) if primary else set()

    def leans_on_primary(lbl: str) -> bool:
        own = carers.get(lbl, set())
        return bool(own) and len(own & primary_carers) * 2 >= len(own)

    def is_main(lbl: str) -> bool:
        if lbl == primary:
            return True
        care = care_count(lbl)
        builders = emitters is None or (
            care >= main_carer_floor and care >= cal.focus_main_carer_share * depth[lbl]
        )
        return (
            depth[lbl] >= main_floor
            and builders
            and (lbl in commander_held or not leans_on_primary(lbl))
        )

    mains: list[str] = []
    subs: list[str] = []
    for lbl in viable:
        (mains if is_main(lbl) else subs).append(lbl)

    # Emerging themes: a real-but-under-supported direction (emerging floor ≤ depth <
    # sub floor) the deck started but didn't commit to — flagged "commit more or cut"
    # rather than dropped as noise. Deduped against the viable themes (a subset of a
    # real theme is not its own emerging theme).
    #
    # ADR-0040 companion (task #101): an emerging TRIBAL avenue additionally needs a
    # non-commander payoff card naming the tribe, or changelings (every creature
    # type — signal_specs._subject_spec folds them into every subject's Serve) SERVE
    # every tribal avenue that's open at all, manufacturing an emerging flag for
    # tribes nobody built toward (the "Bird tribal" phantom on a changeling-heavy
    # deck). Built from ``resolved`` (label -> subject, via ``avenue_spec_for`` — the
    # same per-subject dynamic label the avenue itself carries); viable avenues are
    # untouched (already past a much higher floor) and non-tribal labels never
    # appear in this map, so the gate is a no-op for them.
    tribal_subject_of_label: dict[str, str] = {}
    if tribal_payoff_subjects is not None:
        for sig, spec in resolved:
            if sig.key == signal_keys.TYPE_MATTERS and sig.subject:
                tribal_subject_of_label[spec.label] = sig.subject

    # An emerging direction needs builders the way a main does, at its own
    # scale: at least two carers (half the sub's carer floor, never one card)
    # AND carers a ``focus_main_carer_share`` of its depth. One card caring
    # about nine feeders is a payoff, not a direction — Sun Titan beside nine
    # permanents read as a "Permanent recast engine" (Blame Game), Niv-Mizzet
    # and Proteus Staff beside nine activated abilities as an engine (Multiverse
    # Reforged, 2026-10-18). Below it the avenue is fed at emerging depth.
    emerging_carer_floor = max(2, math.ceil(carer_floor / 2))
    emerging: list[str] = []
    for lbl in sorted(depth, key=rank_key, reverse=True):
        if not emerging_floor <= depth[lbl] < sub_floor:
            continue
        if not built(lbl, emerging_carer_floor, in_proportion=True):
            fed.append(lbl)
            continue
        built_labels.add(lbl)
        if folds(lbl, viable + emerging, one_theme):
            continue
        subj = tribal_subject_of_label.get(lbl)
        if (
            subj is not None
            and tribal_payoff_subjects is not None
            and subj not in tribal_payoff_subjects
        ):
            continue
        emerging.append(lbl)

    # An Engine card whose every avenue is fed (or stranded below the emerging
    # floor) feeds nothing the deck built toward: it is dead weight here — a
    # legendary 3-drop in a polymorph deck "serves" Historic — and classification
    # ran before focus knew which avenues are built, so the re-bucket happens
    # here (``tune`` re-buckets the classes by ``fed_only_cards``). Lands and the
    # commander are never engine; a Spine card keeps its role.
    # Only once something IS built: a deck with no viable avenue yet (a build in
    # progress) has nothing to measure "not built toward" against, and its
    # theme cards must not all read as filler for the role fills to cut.
    # A card that CARES about a built avenue is building toward it, whatever
    # it serves: Adrix and Nev and Esix serve only "Token doubling" (fed), and
    # double the Clues the deck's main lane makes (Deep Clue Sea, 2026-10-18).
    # Nor is a card on the commander's own lanes (``lane_cards``: a doer, or a
    # carer of a held lane), however shallow the lane: it does or wants what
    # the commander does (Venerated Rotpriest's poison beside Fynn's).
    lane_carers = carers_of(held_kept)
    lane_cards = lane_doers | lane_carers
    built_carers = carers_of(built_labels)
    fed_only_classes = (
        [
            c
            for c in engine
            if not built_labels.intersection(themes(c))
            and c.name not in built_carers
            and c.name not in lane_cards
        ]
        # Never in a family whose cards are played for what they do alone
        # (``Calibration.fed_only_is_filler``: a sealed or draft deck).
        if viable and cal.fed_only_is_filler
        else []
    )
    fed_only_names = {c.name for c in fed_only_classes}
    engine_built = [c for c in engine if c.name not in fed_only_names]
    engine_pool = _slots(engine_built)

    top2 = set(viable[:2])
    in_top2 = _slots([c for c in engine_built if top2.intersection(themes(c))])
    top2_share = round(in_top2 / engine_pool, 2) if engine_pool else 0.0

    filler_classes = [c for c in nonland if c.bucket == "filler"] + fed_only_classes
    filler_cards = [c.name for c in filler_classes]
    filler = _slots(filler_classes)
    filler_rate = round(filler / max(1, _slots(nonland)), 2)

    # Low-value Engine cards (``CardClass.low_value``) — the vanilla beater that
    # "counts" as creature support in a go-wide deck — surfaced as upgrade targets.
    # Play-rate condemns only where it means something (a paper-EDH population),
    # and never a card that does what the commander's lane does: play-rate is a
    # population's verdict on a card in general, not on a polymorph piece under
    # a polymorph commander (the precon's new Identity Echo has no rank at all).
    # A payoff the lane merely serves (a weak flip) stays an upgrade target.
    # tune passes Calibration.playrate_condemns; without it, the family's.
    condemns = (
        cal.playrate_meaningful if playrate_condemns is None else playrate_condemns
    )
    low_value_classes = [
        c
        for c in nonland
        if c.name not in fed_only_names
        and c.name not in lane_cards
        and c.low_value(medium=medium, playrate=condemns)
    ]
    low_value_cards = [c.name for c in low_value_classes]
    # Cards the upgrade read leaves alone: cut by an earlier tier (fed-only,
    # low-value), or on a lane (a doer of the commander's, a carer of a main
    # theme). Only a main shields a carer: a card caring only about a sub, an
    # emerging theme or one folded into another is an upgrade slot like any
    # off-lane card. Past ``UPGRADE_RANK`` the guides cut 13 of 24 sub carers
    # and 22 of 52 of the others, against 0.24 of the decks' cards; built
    # carers kept them all (25 precons, 2026-10-25: 27 guide cuts more, adds
    # flat). A built carer is still never dead weight (``fed_only_names``).
    elsewhere = fed_only_names | set(low_value_cards) | lane_doers | carers_of(mains)

    def off_lane_slot(c: CardClass) -> bool:
        """A Spine or Engine card off every lane that the upgrade tiers may trade:
        no earlier tier's cut, no meta-read deck's (its share is its read), no
        Granter whose grant grades premium (:func:`_grant_leaves_slot`)."""
        return (
            c.bucket in ("spine", "engine")
            and c.meta_share is None
            and _grant_leaves_slot(c)
            and c.name not in elsewhere
        )

    # The upgrade slots: a card off every lane the deck holds — no doer of the
    # commander's lanes, no carer of a main theme — that few decks play
    # (``classify.UPGRADE_RANK``). The guides' commonest move (2026-10-19):
    # the precon's off-lane removal, draw, ramp and good-stuff traded for the
    # staple that does the same job. Filler and low-value cards are cut by
    # their own tiers first; a meta-read deck has its own share read; a
    # Granter is judged by its grant first (:func:`_grant_leaves_slot`).
    upgrade_cards = (
        sorted(
            c.name
            for c in nonland
            if off_lane_slot(c) and is_upgrade_target(c.edhrec_rank, medium=medium)
        )
        if condemns
        else []
    )
    # The last upgrade slots: a card off every lane that many decks play
    # (inside ``UPGRADE_RANK``, never premium) and no main's carer, those serving
    # none of the deck's main avenues first — popular for its job, not for this
    # deck (Harmonize and Decimate under Animated Army's Animation). Taken only
    # once the other upgrade slots and the deep lane's are spent, each for a card
    # more decks play doing its job. Measured on the 25 precons (2026-10-24): 35
    # more swaps, 10 of them guide cuts, one guide add more; taken before the
    # deep lane's slots instead, they spent the budget its theme upgrades had
    # (five guide adds fewer). A sub shields none of them, as it shields no
    # carer above (2026-10-25: five guide cuts and one guide add more). Nor does a main
    # shield its feeders, only its carers: a popular card a main serves but
    # that does not itself care is the last slot of all (the guides cut 19 of
    # 71 there, about the decks' rate; 2026-10-26: six guide cuts more, adds
    # flat — Quick Draw's Deep Analysis and Finale of Revelation, Virtue and
    # Valor's Fertile Ground and Utopia Sprawl).
    main_set = set(mains)
    popular_upgrade_cards = (
        [
            c.name
            for c in sorted(
                nonland,
                key=lambda c: (
                    bool(main_set.intersection(themes(c))),
                    c.least_played_key,
                ),
            )
            if off_lane_slot(c)
            and c.edhrec_rank is not None
            and not is_upgrade_target(c.edhrec_rank, medium=medium)
            and not is_premium(c.edhrec_rank)
        ]
        if condemns
        else []
    )

    # The deep lane's upgrade slots: once the commander's lanes hold
    # ``lane_upgrade_floor`` engine doers, their least-played half. Measured
    # against the upgrade guides' cuts inside the 25 precons' lanes (906 lane
    # cards, 222 guide cuts, 2026-10-18): a member that does NOT itself care
    # about the lane (an artifact that is just an artifact under an Artifacts
    # main; in a tribal lane every member is a carer, so there the order is
    # play-rate alone) before one that does, then least played, puts a guide
    # cut in the top five 48% of the time; the same half ordered
    # costlier-first managed 30%, and no function read (one-shot vs
    # repeatable, body for its cost, in-deck synergy depth, how many lanes a
    # card touches) moved the rate off the 25% base at all. A premium card is
    # never one. The lane's carers are the union over every held lane. A doer
    # that also fills a template role is in the pool too (its upgrade keeps the
    # role): at fourteen swaps that reached nine more guide cuts (139 vs 130 of
    # 404) at the same precision, where taking two-thirds of the engine doers
    # instead of half reached none (2026-10-19). A Granter is in it unless its
    # grant grades premium (:func:`_grant_leaves_slot`).
    # Where the commander's own lanes hold too few doers for a half, a main
    # the commander doesn't hold is the deep lane instead: Temur Roar's 42
    # Dragons under Eshki, whose own lanes are pingers (11 cards, under the
    # floor) — its weak Dragons were carers of a main, never a slot, and the
    # deck proposed 24 swaps while its guides cut eleven Dragons for better
    # ones (2026-11-02). Only then: with every deck's mains in the pool the
    # main's members displaced the off-lane upgrades that found adds
    # (held-out 576 / 259 → 542 / 250, measured the same day).
    def pool_of(names: set[str]) -> list[CardClass]:
        return [
            c
            for c in nonland
            if c.bucket in ("engine", "spine")
            and c.name not in fed_only_names
            and c.name in names
            and _grant_leaves_slot(c)
            and not (cal.playrate_meaningful and is_premium(c.edhrec_rank))
        ]

    lane_floor = cal.scaled(cal.lane_upgrade_floor, deck_size)
    lane_pool = pool_of(lane_doers)
    pool_carers = lane_carers
    if len(lane_pool) < lane_floor and mains:
        main_members = (
            set().union(*(member_sets.get(lbl, frozenset()) for lbl in mains))
            - land_names
            - set(upgrade_cards)  # an off-lane fringe card is that tier's already
        )
        main_pool = pool_of(main_members)
        if len(main_pool) >= lane_floor:
            lane_pool = main_pool
            pool_carers = carers_of(mains)
    # The half is the least PLAYED one, so it needs a play measure: EDHREC's
    # where it means something (``Calibration.playrate_meaningful``, the
    # Commander family), else the deck's meta archetype's shares (ADR-0059). A
    # powered-cube draft deck's The Wandering Emperor and Ragavan went as "a
    # lane feeder few decks play" on EDHREC's Commander rank (2026-11-02).
    measured = any(c.play_measured(playrate=cal.playrate_meaningful) for c in lane_pool)
    lane_upgrade_cards: list[str] = []
    if measured and len(lane_pool) >= lane_floor:
        lane_pool.sort(key=lambda c: (c.name in pool_carers, c.least_played_key))
        lane_upgrade_cards = [c.name for c in lane_pool[: len(lane_pool) // 2]]

    engine_labels = {lbl for c in engine_built for lbl in themes(c)}
    stranded = sorted(lbl for lbl in engine_labels if 1 <= depth.get(lbl, 0) <= 2)

    spine_led_floor = max(1, cal.scaled(cal.spine_led, deck_size))
    # Main directions competing for the engine slots: the commander's own lanes
    # count as ONE direction however many it holds (Saheeli, Radiant Creator
    # holds Artifacts and Energy; that is her design, not a deck pulled two
    # ways), every other main is a direction of its own.
    competing = len(set(mains) - commander_held) + bool(
        commander_held.intersection(mains)
    )
    if engine_pool < spine_led_floor:
        verdict = "SPINE-LED"
    elif competing >= 2 or (not mains and len(subs) >= 3):
        # Two directions competing, or a crowd of sub-themes with no main among
        # them. One main with light subs is focused, however many: a sub is by
        # definition a few cards caring, and nine of 25 precons read SPREAD-THIN
        # on "a main plus three subs" with a 27-43-carer main (2026-10-18).
        verdict = "SPREAD-THIN"
    elif viable:
        verdict = "FOCUSED"  # 1 main (+ subs), or 1-2 subs
    else:
        # A substantial engine pool that coheres into no theme at all is scattered.
        verdict = "SPREAD-THIN"

    def avenue_row(lbl: str) -> dict:
        return {
            "label": lbl,
            "depth": depth[lbl],
            "carers": care_count(lbl),
            "carer_cards": sorted(carers.get(lbl, ())),
            "cards": members[lbl],
        }

    return {
        "verdict": verdict,
        "engine_pool": engine_pool,
        "viable_avenues": [
            {**avenue_row(lbl), "tier": "main" if is_main(lbl) else "sub"}
            for lbl in viable
        ],
        "mains": mains,
        "subs": subs,
        "emerging": [avenue_row(lbl) for lbl in emerging],
        # Deep in feeders, short of cards that care: reported so the reader sees
        # "32 cards are historic", shaping no verdict, cut or fit read. Deepest
        # first.
        "fed": [
            avenue_row(lbl)
            for lbl in sorted(fed, key=lambda lbl: depth[lbl], reverse=True)
        ],
        # The viable avenues the commander itself holds (its own lanes), in rank
        # order: the issue remedies deepen these before any emerging direction.
        "commander_avenues": [lbl for lbl in viable if lbl in commander_held],
        # The tribes among them: a sub that shares the theme adds as a main does
        # (``issues.Sourcing.theme_avenues``).
        "commander_tribes": [
            lbl for lbl in viable if lbl in commander_held and lbl in tribes
        ],
        # Engine cards that feed only fed / stranded avenues — dead weight here;
        # ``tune`` re-buckets them as filler so the cut ranking sees them.
        "fed_only_cards": sorted(fed_only_names),
        # The nonland cards doing what the commander's lanes do — what the cut
        # ranking protects as the commander's own pieces.
        "commander_lane_cards": sorted(lane_doers),
        # The cards that CARE about the commander's lanes (the union of carers
        # over every held lane that survived the collapse) — what the lane cut
        # tier spares, cutting the lane's plain feeders first (``swaps``).
        "commander_lane_carers": sorted(lane_carers),
        # The nonland cards the commander's lanes SERVE (members of a held
        # avenue: every artifact under Gimbal, every Clue under Morska) — what
        # a template band is measured against before it trims (``tune``).
        "commander_lane_members": sorted(commander_members - land_names),
        "carer_floor": carer_floor,
        "main_carer_floor": main_carer_floor,
        "emerging_carer_floor": emerging_carer_floor,
        "main_floor": main_floor,
        "sub_floor": sub_floor,
        "top2_concentration": top2_share,
        "filler": filler,
        "filler_rate": filler_rate,
        "filler_cards": filler_cards,
        "low_value": _slots(low_value_classes),
        "low_value_cards": low_value_cards,
        "upgrade_cards": upgrade_cards,
        # The deep lane's least-played half, in cut order (feeders first).
        "lane_upgrade_cards": lane_upgrade_cards,
        # Popular cards serving no main avenue, least played first: the
        # upgrade slots taken last.
        "popular_upgrade_cards": popular_upgrade_cards,
        "stranded_avenues": stranded,
        "_depth": depth,
    }


# ── Template deviation (over the shared slot_budgets) ───────────────────────────


def template_deviation(budgets: dict) -> dict:
    """The hard-counted rows drive the verdict and the issues; an ``advisory`` row
    (a fact about the deck — a creature count) is reported beside them, never as a
    deviation to fix (CONTEXT: Template deviation)."""
    # A ``lane_row`` (the commander's lane counted as a template row — ``tune``)
    # stays in ``over``: the deck IS off-template there, as a Grant-covered
    # short row is; the issue it raises is advisory and sources nothing.
    counted = {r: b for r, b in budgets.items() if not b.get("advisory")}
    short = {r: b for r, b in counted.items() if b["deviation"] < 0}
    over = {r: b for r, b in counted.items() if b["deviation"] > 0}
    advisory = {
        r: b for r, b in budgets.items() if b.get("advisory") and b["deviation"] != 0
    }
    return {
        "verdict": "on-template" if not short and not over else "off-template",
        "short": short,
        "over": over,
        "advisory": advisory,
        "budgets": budgets,
    }


# ── Tier-2 advisory flags ──────────────────────────────────────────────────────


# Poison is a clock of its own: ten poison counters lose the game whatever the
# life total (CR 704.5c, 122.1f). Its givers are the ``poison_makers`` lane:
# infect turns a source's damage to a player into poison counters (702.90b),
# toxic adds them beside combat damage (702.164c), poisonous is a combat-damage
# trigger (702.70a), and a direct "gets N poison counters" (Fynn, Venerated
# Rotpriest). Proliferate adds a counter of each kind a player already has
# (701.34a), so it closes only in a deck that poisons.
_POISON_KEY = "poison_makers"
_PROLIFERATE_KEY = "proliferate_makers"


def gives_poison(card: dict) -> bool:
    """Whether ``card`` gives a player poison counters (the ``poison_makers``
    lane, read off its trees and keywords)."""
    return _POISON_KEY in signal_keys_for(card)


def is_wincon_card(
    card: dict, *, game: Game = CALIBRATION_GAME, poisons: bool = False
) -> bool:
    """Heuristic finisher read over the card's trees (every face), relative to
    ``game``: its starting life sets the evasive-body and fixed-reach thresholds,
    and one opponent admits single-target reach (the same finisher "each opponent"
    is at a pod). A closer is a card that wins or makes another player lose
    (``reads.ends_the_game`` — not Pact of Negation's self-loss), an extra combat
    (the ``extra_combats`` key), a one-shot team pump, reach that closes, a big
    evasive body (an evasion keyword, landwalk among them — CR 702.14c — or a
    blocking restriction on itself, CR 509.1b), or, in a deck that ``poisons``,
    a poison giver (ten counters lose, CR 704.5c) or a proliferator (701.34a).
    A poison giver closes only beside the deck's other poison: one 1-power
    infect flier gives a counter a hit, and Viral Drake was Counter
    Intelligence's closer add for Deepglow Skate, which doubles the counters
    Inspirit's deck is built on (2026-11-02). Outside a poison deck it is
    judged as any card is — Triumph of the Hordes still closes as a team pump."""
    if poisons and _poison_piece(card):
        return True
    trees = trees_for(card)
    if _held_back(trees):
        return False
    if _finishes(card, trees, game=game):
        return True
    power_floor = _life_scaled(
        _EVASIVE_CLOSER_POWER, game.life, floor=_EVASIVE_CLOSER_POWER_FLOOR
    )
    printed = frozenset(normalised_keyword_name(k) for k in classifying_keywords(card))
    return _closing_body(
        card,
        trees,
        power=_printed_power(card),
        keywords=printed,
        power_floor=power_floor,
        trample_floor=power_floor,
    )


def _poison_piece(card: dict) -> bool:
    """A poison giver or a proliferator: a closer in a deck that poisons."""
    return gives_poison(card) or _PROLIFERATE_KEY in signal_keys_for(card)


def _held_back(trees: Sequence[ConceptTree], *, standing: bool = False) -> bool:
    """A body held back by its own text closes nothing: Inverter of Truth exiles
    your library as it enters (Eldrazi Incursion, 2026-11-02), Sea Serpent can't
    attack without an Island. A harm clause is not a restriction: Phage the
    Untouchable's self-loss rides a card that still wins (``ends_the_game``).
    With ``standing`` only a restriction that holds while it is on the
    battlefield counts (``SelfDrawbacks.standing``): a one-time cost of its own
    enters trigger is paid once (Carnage Interpreter's "discard your hand")."""
    return any(
        (d.standing if standing else d.restriction) for d in map(self_drawbacks, trees)
    )


def _finishes(
    card: dict, trees: Sequence[ConceptTree], *, game: Game, alt_wins: bool = True
) -> bool:
    """The closer reads that are no body: a card that wins or makes another player
    lose (unless not ``alt_wins``), an extra combat, a one-shot team pump, or
    reach that closes ``game``."""
    return (
        (alt_wins and any(ends_the_game(tree) for tree in trees))
        or _matches(card, "extra-combats")
        or _one_shot_team_pump(trees)
        or _reach_closes(trees, game=game)
    )


#: The evasion keywords (``card_classify.EVASION_KEYWORDS``) in phase's folded
#: spelling, trample aside: it counts only from a body's trample floor.
_EVASION_BUT_TRAMPLE = frozenset(
    normalised_keyword_name(k) for k in EVASION_KEYWORDS
) - {"trample"}


def _printed_power(card: dict) -> int:
    """The printed power of the body the card is cast as: the record's, or for a
    multi-face record that carries none, its front face's — the face
    ``is_creature`` reads the type line of (``classifying_type_line``)."""
    if card.get("power") is None and card.get("card_faces"):
        return card_pt_int(card["card_faces"][0])
    return card_pt_int(card)


def _closing_body(
    card: dict,
    trees: Sequence[ConceptTree],
    *,
    power: int,
    keywords: frozenset[str],
    power_floor: int,
    trample_floor: int,
) -> bool:
    """A creature of at least ``power_floor`` that's hard to block: an evasion
    keyword among ``keywords`` (folded), a blocking restriction on itself
    (``crosswalk.is_evasive_body``, CR 509.1b), or trample from ``trample_floor``
    (CR 702.19b: only the excess over the blockers' lethal damage gets through).
    The finisher read and the limited read differ only in their floors and in
    which keywords they give it."""
    if not is_creature(card) or power < power_floor:
        return False
    return bool(
        keywords & _EVASION_BUT_TRAMPLE
        or any(is_evasive_body(tree) for tree in trees)
        or ("trample" in keywords and power >= trample_floor)
    )


# ── Limited closers (ADR-0055's 2026-11-25 amendment, Dan's ruling) ────────────
#
# In a sealed or draft game a closer is a threat that is hard to block or hard to
# answer: a creature the opponent can't stop profitably, by evasion or by
# resilience, or a noncreature source of creatures or damage that keeps going.
# Read off the card's keywords and parse, never play rate.

#: The power from which an evasive or resilient body ends a 20-life game (Dan's
#: ruling): about seven swings, the same number the finisher read's evasive-body
#: floor reaches at 20 life. A 1/1 or 2/2 flier is evasive and takes ten or more.
LIMITED_CLOSER_POWER = 3
#: Trample is evasion only on a big body: set-scan's big body, power 4 or more.
LIMITED_TRAMPLE_POWER = LIMITED_BIG_POWER
#: A repeatable source of damage to an opponent closes from this much per
#: resolution (Dan's ruling): a one-point pinger is a removal engine; two a turn
#: beside the attacks is a clock (Chandra, Torch of Defiance's +1).
LIMITED_REPEAT_REACH = 2
#: The keywords that keep a creature from closing: defender (CR 702.3b: it can't
#: attack) and decayed (CR 702.147a: it can't block, and it is sacrificed at end
#: of combat the turn it attacks — one swing).
_NO_CLOSE_KEYWORDS = frozenset({"defender", "decayed"})
#: A creature's own static that keeps it from attacking at all.
_NO_ATTACK_MODES = frozenset({"CantAttack", "CantAttackOrBlock"})
#: The self-return routes that bring a creature back as a body without casting it
#: again (``lanes.card_advantage.self_return_routes``): persist, undying,
#: Bloodghast, embalm. A return to hand or a cast from the graveyard (Furious
#: Forebear, Gravecrawler) costs its mana again, so the removal spell still buys a
#: turn: not resilience here.
_BODY_RETURNS = frozenset(
    {
        "graveyard_to_battlefield",
        "graveyard_to_battlefield_transformed",
        "graveyard_to_token",
        "exile_to_battlefield",
    }
)
#: Trigger events that are a payment: an evasion or protection a creature gains on
#: a turn you spend four mana (Bark-Knuckle Boxer's expend 4) is bought, not had.
_PAID_TRIGGER_EVENTS = frozenset({"manaexpend"})

LimitedCloserReason = Literal[
    "poison", "finisher", "creature_engine", "repeat_reach", "evasive", "resilient"
]


def _self_grants(unit: object) -> set[str]:
    """The keywords (folded) one ability gives the card itself."""
    return {
        kw
        for sdef, mod in iter_mod_sites(getattr(unit, "node", None), deep=True)
        if tag_of(getattr(sdef, "affected", None)) == "SelfRef"
        and (kw := normalised_keyword(mod))
    }


def _paid_for(unit: object) -> bool:
    """A trigger whose grant is bought: on a payment event, or with a cost of its
    own ("you may pay {1}. If you do, ~ gains flying")."""
    if getattr(unit, "origin", None) != "trigger":
        return False
    execute = getattr(getattr(unit, "node", None), "execute", None)
    return (
        getattr(unit, "trigger_event", None) in _PAID_TRIGGER_EVENTS
        or tag_of(getattr(execute, "cost", None)) is not None
    )


def _own_keywords(card: dict, trees: Sequence[ConceptTree]) -> frozenset[str]:
    """The keywords the card's body has, folded (``normalised_keyword_name``): its
    printed ones (``classifying_keywords``) and the ones it gives itself, always
    or on a condition (``crosswalk.own_keyword_bodies``: True-Name Nemesis's
    protection from the chosen player; Waterspout Warden's flying on a turn
    another creature entered) — but not one it only gains on a turn it pays for
    (:func:`_paid_for`; the coordinator's call, 2026-11-25)."""
    out = {normalised_keyword_name(k) for k in classifying_keywords(card)}
    paid: set[str] = set()
    free: set[str] = set()
    for tree in trees:
        out |= {normalised_keyword_name(k) for k in own_keyword_bodies(tree)}
        for unit in tree.units:
            (paid if _paid_for(unit) else free).update(_self_grants(unit))
    printed = {normalised_keyword_name(k) for k in classifying_keywords(card)}
    return frozenset(out - (paid - free - printed))


def _cannot_close(keywords: frozenset[str], trees: Sequence[ConceptTree]) -> bool:
    """A body that can't attack (defender, "can't attack") or swings once
    (decayed)."""
    return bool(keywords & _NO_CLOSE_KEYWORDS) or any(
        static_mode_tag(sdef) in _NO_ATTACK_MODES
        and tag_of(getattr(sdef, "affected", None)) == "SelfRef"
        for tree in trees
        for unit in tree.units
        for sdef in unit.static_defs()
    )


def _enters_growth(trees: Sequence[ConceptTree]) -> int:
    """The +1/+1 counters the card puts on itself as it enters, by its own text
    and a fixed number: "enters with two +1/+1 counters" (Spike Feeder; riot's
    counter, CR 702.136a), an enters trigger's counters or endure (Sandskitter
    Outrider's endure 2, CR 701.63a: its controller may take the counters). A
    power that counts other cards (Adeline) or grows only later (level up,
    attack triggers) is not read."""
    grown = 0
    for tree in trees:
        for unit in tree.units:
            self_enters = unit.origin == "trigger" and is_self_enters_trigger(unit)
            enters_with = unit.origin == "replacement" and (
                getattr(unit.node, "event", None) == "Moved"
            )
            if not (self_enters or enters_with):
                continue
            for node in unit.iter_typed():
                tag = tag_of(node)
                if tag == "PutCounter" and (
                    getattr(node, "counter_type", None) == "P1P1"
                    and tag_of(getattr(node, "target", None)) == "SelfRef"
                ):
                    grown += _fixed_value(getattr(node, "count", None))
                elif tag == "Endure" and self_enters:
                    grown += _fixed_value(getattr(node, "amount", None))
    return grown


#: The creatures you control a power that counts them is credited with ("~'s
#: power is equal to the number of creatures you control": Adeline, Resplendent
#: Cathar): three, the card itself and two more, the board a 40-card deck of
#: fifteen-odd creatures holds by turn four or five. The lane's own call, on the
#: low side of a normal limited game: nothing that helps is counted.
LIMITED_BOARD_CREATURES = 3


def _grown_base(card: dict, trees: Sequence[ConceptTree]) -> tuple[int, frozenset[str]]:
    """The power the card's body reaches by its own text in a normal limited
    game, and the keywords it gains on the way, read off its front face:

    - a characteristic-defining power of its own (CR 604.3;
      ``reads.dynamic_pt_mod_sites``) that counts the creatures or permanents
      you control on the battlefield with no other property
      (:func:`_counts_your_board`), at :data:`LIMITED_BOARD_CREATURES`; any
      other count is not read;
    - a leveler's first level (CR 711.2a: "as long as this creature has at
      least N1 level counters on it … it has base power and toughness [P/T] and
      has [abilities]"), its power and keywords; a later level's are not
      credited (:func:`_later_level_keywords`).

    Otherwise its printed power and no keywords."""
    base = _printed_power(card)
    keywords: frozenset[str] = frozenset()
    if not trees:
        return base, keywords
    # The card's own statics only: a token's ability (Voice of Resurgence's
    # Elemental) is not the card's power.
    sites = [
        (sdef, mod)
        for unit in trees[0].units
        if unit.origin == "static"
        for sdef, mod in dynamic_pt_mod_sites(unit.node, setting_only=True)
        if sdef is unit.node
    ]
    for sdef, mod in sites:
        if "Toughness" in (tag_of(mod) or ""):
            continue
        if tag_of(getattr(sdef, "affected", None)) != "SelfRef":
            continue
        if _counts_your_board(getattr(getattr(mod, "value", None), "qty", None)):
            base = max(base, LIMITED_BOARD_CREATURES)
    levels = _level_bands(trees)
    if levels:
        first = levels[0]
        for mod in getattr(first, "modifications", ()) or ():
            if tag_of(mod) == "SetPower" and isinstance(
                getattr(mod, "value", None), int
            ):
                base = max(base, mod.value)
            elif tag_of(mod) == "AddKeyword":
                keywords |= {normalised_keyword(mod)}
    return base, frozenset(k for k in keywords if k)


def _counts_your_board(qty: object) -> bool:
    """Whether a quantity is the number of creatures (or permanents) you
    control on the battlefield, with no other property: an ``ObjectCount``
    whose filter is controller You, of the one core type, no subtype and no
    property (Boneyard Mycodrax's graveyard count, Super-Adaptoid's legendary
    creatures, Vile Aggregate's colorless ones and an opponent's creatures are
    not)."""
    if tag_of(qty) != "ObjectCount":
        return False
    filt = getattr(qty, "filter", None)
    return (
        tag_of(filt) == "Typed"
        and filter_controller(filt) == "You"
        and filter_core_types(filt) in (("Creature",), ("Permanent",))
        and not (getattr(filt, "properties", None) or [])
        and list(getattr(filt, "type_filters", None) or [])
        in (["Creature"], ["Permanent"])
    )


def _level_bands(trees: Sequence[ConceptTree]) -> list[object]:
    """A leveler's level statics (CR 711.2a), lowest level first."""
    if not trees:
        return []
    bands = [
        unit.node
        for unit in trees[0].units
        if unit.origin == "static"
        and tag_of(getattr(unit.node, "condition", None)) == "HasCounters"
        and getattr(
            getattr(getattr(unit.node, "condition", None), "counters", None),
            "data",
            None,
        )
        == "level"
        and tag_of(getattr(unit.node, "affected", None)) == "SelfRef"
    ]
    return sorted(
        bands,
        key=lambda n: getattr(getattr(n, "condition", None), "minimum", 0) or 0,
    )


def _later_level_keywords(trees: Sequence[ConceptTree]) -> frozenset[str]:
    """The keywords a leveler gains only past its first level (Kargan
    Dragonlord's trample, Transcendent Master's indestructible): never
    credited."""
    out = {
        normalised_keyword(mod)
        for band in _level_bands(trees)[1:]
        for mod in getattr(band, "modifications", ()) or ()
        if tag_of(mod) == "AddKeyword"
    }
    return frozenset(k for k in out if k)


def _attack_growth(trees: Sequence[ConceptTree]) -> int:
    """What one attack of the card's own grows it by: a trigger on its attack
    that needs no help (:func:`_helped_growth`) and puts +1/+1 counters on
    it or pumps it by a fixed number, the
    combat-trigger boost the boost lanes read (``combat_trigger_boost``) when
    its recipient is the card itself (``crosswalk.boost_recipient``). Rage
    (Gau, Feral Youth: "Whenever Gau attacks, put a +1/+1 counter on it") is
    one counter; a later attack's is not credited."""
    from mtg_utils._card_ir.crosswalk.boosts import boost_recipient

    grown = 0
    for tree in trees[:1]:
        for unit in tree.units:
            if unit.origin != "trigger" or unit.trigger_event != "attacks":
                continue
            if tag_of(getattr(unit.node, "valid_card", None)) != "SelfRef":
                continue
            if _helped_growth(unit):
                continue
            for c in unit.effects:
                if boost_recipient(unit, c) != "self":
                    continue
                node = c.node
                if tag_of(node) == "PutCounter" and (
                    getattr(node, "counter_type", None) == "P1P1"
                ):
                    grown += _fixed_value(getattr(node, "count", None))
                elif tag_of(node) == "Pump":
                    grown += _fixed_value(getattr(node, "power", None))
    return grown


#: Effects that make an attack's growth something paid for or later: a cost
#: paid on resolution (Aetherstream Leopard's energy), a sacrifice
#: (Brawl-Bash Ogre's other creature), a delayed trigger (Phelia's end-step
#: counter).
_PAID_OR_LATER = frozenset({"PayCost", "Sacrifice", "CreateDelayedTrigger"})


def _helped_growth(unit: AbilityUnit) -> bool:
    """Whether an attack trigger's growth needs help, so it is not credited: a
    condition (training's stronger partner, dethrone's life totals), an
    optional trigger or effect ("you may"), a cost or sacrifice paid for it, a
    delayed trigger, or a restriction on what it attacks (Thrashing
    Frontliner's battle)."""
    node = getattr(unit, "node", None)
    execute = getattr(node, "execute", None)
    if getattr(node, "condition", None) is not None:
        return True
    if getattr(node, "optional", False) or getattr(execute, "optional", False):
        return True
    if _present(getattr(node, "attack_target_filter", None)):
        return True
    return any(tag_of(n) in _PAID_OR_LATER for n in unit.iter_typed())


def _fixed_value(amount: object) -> int:
    """A ``Fixed`` amount's value, else 0."""
    if tag_of(amount) != "Fixed":
        return 0
    value = getattr(amount, "value", 0)
    return value if isinstance(value, int) else 0


def _costs_no_loyalty(unit: object) -> bool:
    """Not a minus loyalty ability (CR 606.4: its cost is the loyalty it adds or
    removes): a plus or zero ability can be used every turn; a minus one or an
    ultimate spends what keeps the planeswalker in play (the coordinator's call,
    2026-11-25). Any other ability passes."""
    cost = getattr(getattr(unit, "node", None), "cost", None)
    if tag_of(cost) != "Loyalty":
        return True
    amount = getattr(cost, "amount", 0)
    return isinstance(amount, int) and amount >= 0


def _engine_reason(
    trees: Sequence[ConceptTree], *, game: Game
) -> LimitedCloserReason | None:
    """A noncreature card's repeatable source: an ability that goes off again
    while the card stays (``crosswalk.unit_repeats``), a planeswalker's only if it
    costs no loyalty, that makes a creature token with power 1 or more
    (``card_reads.repeating_creature_tokens``: Bitterblossom; not Nissa, Voice of
    Zendikar's 0/1 Plants) or burns or drains an opponent for at least
    ``LIMITED_REPEAT_REACH`` or a scaling amount (``crosswalk.reach_amount``)."""
    for tree in trees:
        for unit, tokens in repeating_creature_tokens(tree):
            if _costs_no_loyalty(unit) and (
                not tokens or any(_token_power(t) >= 1 for t in tokens)
            ):
                return "creature_engine"
    for tree in trees:
        for unit in tree.units:
            if not unit_repeats(unit, tree) or not _costs_no_loyalty(unit):
                continue
            for node in unit.iter_typed():
                reach = reach_amount(unit.node, node)
                if reach is None:
                    continue
                scope, amount = reach
                if scope == "single" and game.multiplayer:
                    continue
                if amount is None or amount >= LIMITED_REPEAT_REACH:
                    return "repeat_reach"
    return None


def _token_power(token: object) -> int:
    """A token effect's power: its fixed value, or 1 for one that varies (Karn's
    Construct counts artifacts, an X token): unknown, so not ruled out."""
    power = getattr(token, "power", None)
    return _fixed_value(power) if tag_of(power) == "Fixed" else 1


def limited_closer_reason(
    card: dict, *, game: Game, poisons: bool = False
) -> LimitedCloserReason | None:
    """Why ``card`` is a limited closer, or ``None`` (see the block above).

    - ``poison`` / ``finisher``: what closes in a 40-card deck in every family —
      an extra combat, a one-shot team pump, reach that closes, poison in a poison
      deck. Not an alternative win or loss (``reads.ends_the_game``): Thassa's
      Oracle, Laboratory Maniac and Felidar Sovereign win on a library or a life
      total a limited deck doesn't reach; such a card is judged by its body.
    - ``creature_engine`` / ``repeat_reach``: a noncreature card's repeatable
      source (:func:`_engine_reason`). A creature that makes tokens or pings
      (Young Pyromancer, a mobilize attacker) is judged by its body: creature
      removal answers it (Dan's ruling).
    - ``evasive``: a creature of at least ``LIMITED_CLOSER_POWER`` power — printed,
      or what it grows to by itself (:func:`_grown_base`: a power that counts
      your creatures, a leveler's first level), plus the counters it enters with
      (:func:`_enters_growth`) and one attack's growth (:func:`_attack_growth`)
      — that's hard to block (:func:`_closing_body`; trample from
      ``LIMITED_TRAMPLE_POWER``).
    - ``resilient``: such a creature that's hard to answer: protection (CR
      702.16b, f: from a colour, a player or everything — True-Name Nemesis),
      hexproof, shroud, ward or indestructible (``crosswalk.PROTECTIVE_KEYWORDS``),
      or a body that comes back to the battlefield (:data:`_BODY_RETURNS`).

    None for a body held back by a standing restriction of its own, or one that
    can't attack or swings once (:func:`_cannot_close`)."""
    if poisons and _poison_piece(card):
        return "poison"
    trees = trees_for(card)
    if _held_back(trees, standing=True):
        return None
    if _finishes(card, trees, game=game, alt_wins=False):
        return "finisher"
    if not is_creature(card):
        return _engine_reason(trees, game=game)
    base, level_keywords = _grown_base(card, trees)
    power = base + _enters_growth(trees) + _attack_growth(trees)
    if power < LIMITED_CLOSER_POWER:
        return None
    # A leveler gets only its first level's keywords: a later level's leave
    # (Scryfall's keyword list names them too, so they are not "printed").
    keywords = (
        _own_keywords(card, trees) - _later_level_keywords(trees)
    ) | level_keywords
    if _cannot_close(keywords, trees):
        return None
    if _closing_body(
        card,
        trees,
        power=power,
        keywords=keywords,
        power_floor=LIMITED_CLOSER_POWER,
        trample_floor=LIMITED_TRAMPLE_POWER,
    ):
        return "evasive"
    if keywords & PROTECTIVE_KEYWORDS or any(
        _BODY_RETURNS.intersection(self_return_routes(tree)) for tree in trees
    ):
        return "resilient"
    return None


def is_limited_closer(card: dict, *, game: Game, poisons: bool = False) -> bool:
    """Whether ``card`` is a closer in a sealed or draft game
    (:func:`limited_closer_reason`)."""
    return limited_closer_reason(card, game=game, poisons=poisons) is not None


def closer_read(cal: Calibration) -> Callable[..., bool]:
    """The family's closer test, ``(card, *, game, poisons) -> bool``: the limited
    threat read for a sealed or draft deck (``Calibration.closers``), the
    finisher read everywhere else. The closer count and the closer search both
    take it, so what the row counts is what it is offered."""
    return is_limited_closer if cal.closers == "threat" else is_wincon_card


def win_conditions(
    classes: Sequence[CardClass],
    *,
    shape: str,
    combo_count: int,
    deck_size: int = 100,
    game: Game = CALIBRATION_GAME,
    cal: Calibration = COMMANDER,
) -> dict:
    """Dedicated closers vs the Shape's band (ADR-0024 advisory), read against the
    ``Game`` the deck plays (``Format.game``). A voltron plan (equip/aura density) is
    one closer only where 21 commander damage wins (CR 903.10a, Commander's extra
    loss rule; Brawl games do not use it, CR 903.12h); elsewhere it must deal the
    whole starting life and is surfaced as ``voltron_needs_real_damage``."""
    # ADR-0040 §5 (task #100): a Granter granting a closer-grade ability
    # (team double strike) is ONE closer — the record heuristic alone missed
    # keyword grants, reading the benchmark deck "2 closers" while it held
    # team double strike twice.
    poisons = any(gives_poison(c.record) for c in classes)
    is_closer = closer_read(cal)
    closers = {
        c.name: c
        for c in classes
        if is_closer(c.record, game=game, poisons=poisons) or c.grant_closer
    }
    cards = sorted(closers)
    pieces = _voltron_pieces(classes)
    voltron = _is_voltron(pieces, deck_size, cal)
    voltron_closer = voltron and game.commander_damage
    count = _slots(list(closers.values())) + combo_count + (1 if voltron_closer else 0)
    lo, hi = cal.wincon_target.get(shape, cal.wincon_target[cal.default_shape])
    if cal.closers == "finisher":
        lo = _life_scaled(lo, game.life, floor=2)
        # The band keeps at least one card of width, so a low-life control/combo
        # band never collapses to "wants 2-2".
        hi = max(lo + 1, _life_scaled(hi, game.life, floor=2))
    # A "threat" band is stated at its family's own game (``Calibration.closers``).
    return {
        "count": count,
        "from_combos": combo_count,
        "cards": cards,  # the heuristic finisher cards (combos add to count, not names)
        "target": [lo, hi],
        "status": "low" if count < lo else "ok",
        "life": game.life,
        "multiplayer": game.multiplayer,
        # The deck gives poison counters, so its proliferators close too: the
        # one read, which the closer search reads too (``Sourcing``).
        "poisons": poisons,
        # The one voltron read (equip/aura density); ``protection`` takes it from here
        # rather than walking the pieces again.
        "voltron": voltron,
        # The commander-damage plan counted as one closer (CR 903.10a applies), and
        # the pieces it is made of — what the cut-protection floor keeps.
        "voltron_commander_damage": voltron_closer,
        "voltron_cards": pieces if voltron_closer else [],
        # A voltron plan with no 21-damage rule: it has to deal the whole life total.
        "voltron_needs_real_damage": voltron and not game.commander_damage,
    }


def protection(
    classes: Sequence[CardClass],
    *,
    shape: str,
    deck_size: int,
    voltron: bool,
    cal: Calibration = COMMANDER,
) -> dict:
    """Protection wants vs the Shape (ADR-0024 advisory). ``voltron`` is the read
    ``win_conditions`` already made (``wins["voltron"]``) — the one voltron walk."""
    protecting = [c for c in classes if protects(c.record)]
    cards = [c.name for c in protecting]
    wants = shape in ("combo", "control") or voltron
    target = cal.scaled(cal.protection_target, deck_size) if wants else 0
    return {
        "count": _slots(protecting),
        "cards": cards,
        "target": target,
        "wants_protection": wants,
        "status": "low" if wants and _slots(protecting) < target else "ok",
    }


# ── Commander fit ──────────────────────────────────────────────────────────────


def commander_fit(classes: Sequence[CardClass], focus_result: dict) -> dict:
    commanders = [c for c in classes if c.bucket == "commander"]
    viable = {a["label"] for a in focus_result["viable_avenues"]}
    served = {lbl for c in commanders for lbl in c.served}
    served_viable = sorted(served & viable)
    fit = round(len(served_viable) / len(viable), 2) if viable else 1.0
    # Only meaningful once the deck has ≥2 viable avenues; a single-avenue deck can't be
    # "built for a different commander" on this signal. A commander whose OWN lane
    # is a viable avenue (``commander_avenues``) is never a misfit, however many
    # side themes the deck carries beside it: the Jace precon read "serves 1/4
    # viable avenues — may be built for a different commander" with its polymorph
    # lane first on the list (2026-10-18).
    held = focus_result.get("commander_avenues") or []
    misfit = len(viable) >= 2 and fit < 0.5 and not held
    return {
        "fit": fit,
        "serves_viable": served_viable,
        "viable_count": len(viable),
        "misfit": misfit,
    }
