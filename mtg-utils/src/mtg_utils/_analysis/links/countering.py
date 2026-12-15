"""The counter family: every way a card's own text counters a spell or ability.

CR 701.6a: "To counter a spell or ability means to cancel it, removing it from
the stack. It doesn't resolve and none of its effects occur. A countered spell
is put into its owner's graveyard." CR 113.9: "Activated and triggered
abilities on the stack aren't spells, and therefore can't be countered by
anything that counters only spells. Activated and triggered abilities on the
stack can be countered by effects that specifically counter abilities."
CR 118.12a: "[Do something] unless [a player does something else]" means the
same thing as "[A player may do something else]. If [that player doesn't],
[do something]."

The module and its link are named for the EVENT, countering (the keyword
action of CR 701.6), never ``counters``: in this code base "counter" also
names the markers of CR 122 (``PutCounter``, ``counter_uses``), and no read of
those is called "countering".

Not countering: a spell or ability that leaves the stack by an effect that
does not say "counter" (an exile of a spell — CR 112.1: it "otherwise leaves
the stack"), a target made illegal (CR 608.2b: the spell "doesn't resolve",
no counter), a copy, a change of targets (CR 115.7); "can't be countered" (CR
113.6g, 101.2) stops a counter and makes none: none of them is a link here.

* :func:`countering_links` — one :class:`CounteringLink` per way one tree's
  text counters something, with the facts a number would ask: what it can
  counter, what that must be, whose, whether it targets, an "unless" and who
  pays it, where the countered spell goes, how it is delivered and whether it
  repeats.
* :func:`card_countering_links` — the same over every face of a card.

Nothing here rules a card in or out (ADR-0070), and nothing reads these links
yet: the views over them are ``links.labels.counters_a_spell``,
``counters_hard`` and ``counters_an_ability``. :data:`EFFECT_READS`,
:data:`UNREAD_COUNTER_EFFECTS` and :data:`NO_COUNTER_EFFECTS` partition
phase's closed ``Effect`` enum (the roster gate in ``test_links_countering``);
no row names a card.
"""

from __future__ import annotations

import dataclasses
from dataclasses import dataclass, replace
from typing import TYPE_CHECKING, Any, cast

from mtg_utils._analysis.card_reads import card_read
from mtg_utils._analysis.links import legacy, terms
from mtg_utils._analysis.links.deaths import (
    USE_FACTS,
    _narrowing,
    ability_blockers,
    ability_key,
    card_blockers,
    delivery_blockers,
    unit_use_facts,
)
from mtg_utils._analysis.links.draws import spell_modes
from mtg_utils._analysis.links.life import (
    _TURNED_LAYOUTS,
    _Step,
    _steps,
    _unit_way,
    _Way,
    granted_roots,
)
from mtg_utils._analysis.links.outcomes import Branch
from mtg_utils._analysis.links.supplies import Uses, add_spends, fewer_uses
from mtg_utils._card_ir.crosswalk.reads import (
    ability_cost,
    cost_mana_asked,
    countered_spell_destination,
    effect_targets,
    filter_controller_side,
    filter_core_types,
    is_self_cast_trigger,
    memo_on,
    once_with_its_removal,
    stack_object_kinds,
    stack_object_side,
    tag_of,
    triggering_actor_side,
    unless_pay_of,
)
from mtg_utils._card_ir.mirror.runtime import MISSING, TypedMirrorNode
from mtg_utils._card_ir.trees import trees_for

if TYPE_CHECKING:
    from mtg_utils._card_ir.crosswalk.core import AbilityUnit, ConceptTree

#: The rule a link rests on (looked up with ``rules-lookup``).
RULE = "CR 701.6a"

#: phase effect tag -> its reach: one object, or every object its filter names
#: ("Counter all abilities", "Counter all spells with those names").
EFFECT_READS: dict[str, str] = {
    "Counter": "one",
    "CounterAll": "all",
}

_COPY = "a copy of an object, with whatever counter ability that object has"
_CAST = "a cast of a card that may counter"

#: phase effect tags that can counter by a way no read above follows, each with
#: why. Gaps, not verdicts: a row moves to :data:`EFFECT_READS` once a read for
#: it lands.
UNREAD_COUNTER_EFFECTS: dict[str, str] = {
    "Unimplemented": "an unparsed clause (counted in the census, not read)",
    "GenericEffect": (
        "a grant for a while (an ability handed out until end of turn): a "
        "granted ability of an instruction is not read"
    ),
    "CopyTokenOf": _COPY,
    "CopyTokenBlockingAttacker": _COPY,
    "Encore": _COPY,
    "Myriad": _COPY,
    "Populate": _COPY,
    "CreateTokenCopyFromPool": _COPY,
    "BecomeCopy": _COPY,
    "CopySpell": "a copy of a spell, a counterspell among them (CR 707.10)",
    "CastCopyOfCard": "a cast copy of a card that may counter",
    "EpicCopy": "a copy of a spell each upkeep (epic)",
    "EachPlayerCopyChosen": "each player's copy of a chosen spell",
    "GainControl": "control of a permanent with a counter ability",
    "GainControlAll": "control of permanents with a counter ability",
    "ExchangeControl": "an exchange of a permanent with a counter ability",
    "GiveControl": "control of a permanent with a counter ability given away",
    "GainActivatedAbilitiesOfTarget": "the abilities of another permanent",
    "Cascade": _CAST,
    "Ripple": _CAST,
    "Discover": _CAST,
    "FreeCastFromZones": _CAST,
    "MadnessCast": "the discarded card itself, cast (CR 702.35a)",
    "MiracleCast": "the drawn card itself, cast",
    "CastFromZone": _CAST,
    "Seek": "a card sought (digital-only)",
    "Conjure": "a conjured card (digital-only)",
    "DraftFromSpellbook": "a card drafted (digital-only)",
    "CreateCardCopyByName": "a card made by name (digital-only)",
    "Heist": "a card stolen to cast (digital-only)",
    "HeistExile": "a card stolen to cast (digital-only)",
    "ApplyPerpetual": "a perpetual grant of an ability (digital-only)",
    "CreateBoon": "a boon's one-time trigger",
    "RuntimeHandled": "an instruction phase's engine runs by name",
}

#: phase effect tags that counter nothing by themselves. A container's contents
#: (a modal choice, a delayed trigger's body, a vote's outcomes, a coin flip's
#: or die roll's results, an emblem's abilities, a made token's own abilities)
#: are instructions of their own and are read as such. An exile or a return of
#: a spell moves it off the stack without countering it (CR 112.1: it
#: "otherwise leaves the stack"); a change of targets is CR 115.7's; a "can't
#: be countered" or "can't cast" restriction stops a spell and counters none
#: (CR 101.2).
NO_COUNTER_EFFECTS: frozenset[str] = frozenset(
    {
        "AbandonScheme",
        "Adapt",
        "AddPendingETBCounters",
        "AddPendingEntersModifications",
        "AddRestriction",
        "AddTargetReplacement",
        "AdditionalPhase",
        "Amass",
        "Animate",
        "ApplyPostReplacementDamage",
        "ApplySticker",
        "ArrangePlanarDeckTop",
        "AssembleContraptionOnSprocket",
        "AssembleContraptions",
        "AssembleContraptionsFromRollDifference",
        "Attach",
        "BecomeBlocked",
        "BecomeMonarch",
        "BecomePrepared",
        "BecomeSaddled",
        "BecomeUnprepared",
        "Behold",
        "BlightEffect",
        "Bolster",
        "Bounce",
        "BounceAll",
        "ChangeSpeed",
        "ChangeTargets",
        "ChangeZone",
        "ChangeZoneAll",
        "ChaosEnsues",
        "Choose",
        "ChooseAndSacrificeRest",
        "ChooseAugmentAndCombineWithHost",
        "ChooseCard",
        "ChooseCounterAdjustment",
        "ChooseCounterKind",
        "ChooseDamageSource",
        "ChooseDrawnThisTurnPayOrTopdeck",
        "ChooseFromZone",
        "ChooseObjectsIntoTrackedSet",
        "ChooseOneOf",
        "ChoosePermanent",
        "Clash",
        "Cleanup",
        "Cloak",
        "CollectEvidence",
        "CombineHost",
        "CompletePlayerAction",
        "Connive",
        "ControlNextTurn",
        "CrankContraptions",
        "CreateDamageReplacement",
        "CreateDelayedTrigger",
        "CreateDrawReplacement",
        "CreateEmblem",
        "CreatePlaneswalkReplacement",
        "DamageAll",
        "DamageEachPlayer",
        "DealDamage",
        "Destroy",
        "DestroyAll",
        "Detain",
        "Dig",
        "Discard",
        "DiscardCard",
        "Double",
        "DoublePT",
        "DoublePTAll",
        "Draw",
        "EachDealsDamageEqualToPower",
        "EachSourceDealsDamage",
        "EmpowerJace",
        "EndCombatPhase",
        "EndTheTurn",
        "Endure",
        "ExchangeLifeTotals",
        "ExchangeLifeWithStat",
        "ExileFaceDownPile",
        "ExileFromTopUntil",
        "ExileHaunting",
        "ExileResolvingSpellInsteadOfGraveyard",
        "ExileTop",
        "ExileTopCardContest",
        "Exploit",
        "Explore",
        "ExploreAll",
        "ExtraTurn",
        "Fight",
        "FlipCoins",
        "FlipPermanent",
        "ForEachCategory",
        "Forage",
        "ForceAttack",
        "ForceBlock",
        "GainEnergy",
        "GainLife",
        "GiftDelivery",
        "GivePlayerCounter",
        "Goad",
        "GoadAll",
        "GrantCastingPermission",
        "GrantExtraLoyaltyActivations",
        "GrantNextSpellAbility",
        "Harness",
        "HideawayConceal",
        "HordePlayCard",
        "Incubate",
        "Intensify",
        "Investigate",
        "Learn",
        "LoseAllPlayerCounters",
        "LoseLife",
        "LoseTheGame",
        "Mana",
        "Manifest",
        "ManifestDread",
        "Meld",
        "Mill",
        "ModifyAnnouncedX",
        "Monstrosity",
        "MoveCounters",
        "MultiplyCounter",
        "NoOp",
        "NoteManaSpent",
        "NoteNumber",
        "OpenAttractions",
        "OpenBoosterPack",
        "OpponentGuess",
        "PairWith",
        "PayCost",
        "PhaseIn",
        "PhaseOut",
        "PhysicalContest",
        "Planeswalk",
        "PreventDamage",
        "ProcessRadCounters",
        "Proliferate",
        "ProliferateTarget",
        "Pump",
        "PumpAll",
        "PutAtLibraryPosition",
        "PutChosenCounter",
        "PutCounter",
        "PutCounterAll",
        "PutOnTopOrBottom",
        "PutSticker",
        "ReassembleContraption",
        "ReassembleContraptionOnSprocket",
        "RedistributeLifeTotals",
        "ReduceNextSpellCost",
        "Regenerate",
        "RegisterBending",
        "RememberCard",
        "RemoveAllDamage",
        "RemoveCounter",
        "RemoveFromCombat",
        "Renown",
        "ReproduceEventCounters",
        "ResumeDamageBatch",
        "ReturnAsAura",
        "Reveal",
        "RevealChosenNumbers",
        "RevealFromHand",
        "RevealHand",
        "RevealTop",
        "RevealUntil",
        "ReverseTurnOrder",
        "RingTemptsYou",
        "RollDie",
        "RollToVisitAttractions",
        "Sacrifice",
        "Scry",
        "SearchLibrary",
        "SearchOutsideGame",
        "SeparateIntoPiles",
        "SetClassLevel",
        "SetDayNight",
        "SetLifeTotal",
        "SetRoomDoorLock",
        "SetTapState",
        "Shuffle",
        "SkipNextStep",
        "SkipNextTurn",
        "SolveCase",
        "Specialize",
        "StartYourEngines",
        "Surveil",
        "Suspect",
        "SwapChosenLabels",
        "SwitchPT",
        "TakeTheInitiative",
        "TargetOnly",
        "TimeTravel",
        "Token",
        "Transform",
        "Tribute",
        "TurnFaceDown",
        "TurnFaceUp",
        "UnattachAll",
        "Unsuspect",
        "VentureInto",
        "VentureIntoDungeon",
        "Vote",
        "WinTheGame",
    }
)

#: The instruction tags that only choose the object a later one acts on.
_CHOOSERS: frozenset[str] = frozenset({"TargetOnly"})


@dataclass(frozen=True)
class CounteringLink:
    """One way a card's text counters a spell or ability. Facts, never a
    verdict."""

    card: str
    rule: str
    #: phase's effect tag: ``Counter`` or ``CounterAll``.
    verb: str
    #: :data:`EFFECT_READS`: ``one`` object, or ``all`` its filter names.
    reach: str
    #: What it can counter, by the shared read of a stack filter
    #: (``reads.stack_object_kinds``): ``spell``, ``activated``,
    #: ``triggered``, sorted; ``()`` where the tree names nothing on the stack
    #: (:attr:`named_by` ``unread``).
    what: tuple[str, ...]
    #: The card types the spell must have, any one of them ("target creature
    #: spell": ``Creature``; Swan Song's three), by ``reads.filter_core_types``;
    #: ``()`` for any.
    types: tuple[str, ...]
    #: What else the object must be, in the removal links' tokens
    #: (``DeathLink.narrowed``, the same shared read): ``Non:Creature``
    #: ("noncreature"), ``Cmc:LE:3``, ``HasColor:Red``, ``Targets``.
    narrowed: tuple[str, ...]
    #: Whose spell or ability: ``theirs`` (only another player's: "a spell an
    #: opponent controls", "Whenever an opponent casts a spell"), ``any`` (a
    #: target spell, anyone's, yours included), ``yours``, ``self`` (the card's
    #: own spell: "If a player does, counter this spell"), by the shared side
    #: read of a stack filter (``reads.stack_object_side``) or the trigger's.
    whose: str
    #: Whether the countered object is a target (CR 115.1; the shared
    #: ``reads.effect_targets``, of the instruction that chose it).
    targeted: bool
    #: How the object is named: ``target`` (its own target), ``earlier`` (an
    #: earlier instruction of the ability chose it: "Choose target spell. …
    #: counter that spell"), ``trigger`` (the spell or ability the trigger
    #: watched: "Whenever an opponent casts a spell, … counter that spell"),
    #: ``chosen`` (a stack filter the instruction does not target: chosen as
    #: it resolves), ``self`` (the card's own spell), ``all`` (every one its
    #: filter names),
    #: ``unread`` (the tree names nothing on the stack).
    named_by: str
    #: For an "unless [a player] pays" (CR 118.12a), who pays: the terms
    #: record's decider (``terms.Decider.who``: ``target_controller`` — "its
    #: controller"; ``another``; ``you``; ``any_player``), ``unread`` where
    #: the record names none; ``""`` for no "unless".
    unless_payer: str = ""
    #: The "unless" cost's tag (``Mana``, ``ManaDynamic``, ``Discard``,
    #: ``PayLife`` …) and the generic mana it asks (``None`` where it asks
    #: none or a counted amount).
    unless_cost: str = ""
    unless_mana: int | None = None
    #: Where a countered spell goes (``reads.countered_spell_destination``):
    #: ``graveyard`` by the rule (CR 701.6a), ``exile``, ``hand``,
    #: ``library_top``, ``library_bottom``; ``""`` where it counters no
    #: spell (an ability countered goes nowhere: it is no card).
    destination: str = ""
    #: phase's ``source_rider`` on the counter: what the same instruction does
    #: to the countered ability's source (``Destroy`` — "If a permanent's
    #: ability is countered this way, destroy that permanent"), ``""`` for none.
    source_rider: str = ""
    #: The other instructions of the same ability (phase tags, in order), each
    #: read by its own family's links (``Draw`` and ``Scry`` the card family's,
    #: ``GainLife`` the life family's, ``Token`` the token count's): never
    #: re-read here.
    with_effects: tuple[str, ...] = ()
    #: spell | activated | loyalty | triggered:<event> | delayed | static |
    #: replacement | granted:<kind> | emblem, as a life link's.
    delivery: str = ""
    repeatable: bool = False
    #: The record facts (``links.terms``' views at the counter instruction,
    #: read on the share of the countered object's controller: another
    #: player's unless it is only ever yours).
    conditional: bool = False
    own_condition: bool = False
    cast_elsewhere: bool = False
    optional: bool = False
    opponent_decides: bool = False
    branch: tuple[Branch, ...] = ()
    #: The mana one use asks, a {T} of its object, whether a use spends the
    #: card itself, whether it is used from the hand.
    mana_in: int = 0
    tap: bool = False
    spends_itself: bool = False
    from_hand: bool = False
    #: The mode of a modal spell or ability it sits in, ``None`` for none.
    mode: int | None = None
    #: ``deaths.ability_key`` and the ability unit (``<face>|<index>``).
    ability: str = ""
    unit: str = ""
    back_face: bool = False
    #: Whether casting the card delivers it (a spell's own instruction).
    cast: bool = False
    #: The conservative rule's words (``deaths.ability_blockers`` …).
    unpriced: tuple[str, ...] = ()
    #: The use facts of the link's own unit (``deaths.unit_use_facts``).
    step: str = ""
    turns: str = ""
    combat: str = ""
    watched: tuple[str, ...] = ()
    hosted: int | None = None
    landfall: bool = False
    rate_event: str = ""
    use_kind: str = ""
    sick: bool = False
    animation: tuple[int, str] | None = None
    own_death: bool = False
    own_moment: bool = False
    graveyard: bool = False
    loyalty: int | None = None
    loyalty_wait: int | None = 0
    x: int = 0
    attacked: bool = False
    sacrifices: int = 0
    spends: tuple[tuple[str, int], ...] = ()
    counter_uses: Uses | None = None
    untapped_by: str = ""
    needs_copy: bool = False
    random_modes: int = 0
    chapter: int = 0


# ── the record facts ───────────────────────────────────────────────────────────


def counted_share(whose: str) -> terms.Share:
    """The share a counter link's record is read on: the controller's own only
    where the countered object is only ever theirs; else another player's (an
    "unless its controller pays" is that player's decision, CR 118.12a)."""
    return "you" if whose in ("yours", "self") else "another"


def _record_facts(
    tree: ConceptTree, node: object, *, share: terms.Share
) -> dict[str, Any]:
    """An instruction's record facts (``links.terms``' views, as they are),
    read on ``share``, and who pays its "unless" (the raw record's decider).
    A link with no record raises, as every family's does."""
    found = terms.site(tree, node)
    if found is None:
        msg = f"{tree.name}: a counter link with no terms record"
        raise LookupError(msg)
    rec = terms.resolved(found.record, share)
    site = found if rec is found.record else dataclasses.replace(found, record=rec)
    payer = next((d.who for d in found.record.decides if d.how == "unless"), "")
    return {
        "conditional": terms.conditional(site),
        "own_condition": terms.own_condition(site),
        "cast_elsewhere": terms.cast_elsewhere(site),
        "optional": terms.optional(site),
        "opponent_decides": terms.decided(site),
        "sacrifices": terms.creatures_given(site),
        "spends": terms.supplies_given(site),
        "counter_uses": terms.counters_given(site),
        "branch": legacy.branches(site),
        "unless_payer": payer,
    }


# ── what is countered ──────────────────────────────────────────────────────────


@dataclass(frozen=True)
class _Object:
    """The spell or ability one counter names, as the tree gives it."""

    named_by: str
    filt: object = None
    targeted: bool = False
    #: The trigger whose watched object it is (``trigger``), else ``None``.
    trigger: object = None


#: Trigger modes whose watched object is a spell being cast.
_CAST_MODES: frozenset[str] = frozenset({"SpellCast"})


def _trigger_object(trigger: object) -> _Object:
    """The spell or ability a trigger watches, as its counter's object: a
    spell cast (``SpellCast``: its ``valid_card``), or the spell or ability
    that targets ("becomes the target of a spell or ability": its
    ``valid_source``, none naming either, CR 115.1)."""
    mode = getattr(trigger, "mode", None)
    watched = getattr(trigger, "valid_card", None)
    if mode in _CAST_MODES and tag_of(watched) == "SelfRef":
        # "When you cast this spell, counter it unless …": the card's own spell
        return _Object("self")
    if mode in _CAST_MODES:
        return _Object("trigger", watched, trigger=trigger)
    if mode == "BecomesTarget":
        return _Object(
            "trigger", getattr(trigger, "valid_source", None), trigger=trigger
        )
    return _Object("unread")


def _named_object(
    read: _Read, steps: list[_Step], at: int, node: TypedMirrorNode
) -> _Object:
    """The object a counter instruction names: its own target filter, an
    earlier instruction's (a ``ParentTarget``, or a target the parse leaves
    naming nothing on the stack after one that does), the card's own spell,
    or the trigger's watched object."""
    target = getattr(node, "target", None)
    tag = tag_of(target)
    if tag == "SelfRef":
        return _Object("self")
    if tag_of(node) == "CounterAll":
        return _Object("all", target)
    if stack_object_kinds(target):
        targeted = effect_targets(read.root, node, read.unit)
        return _Object("target" if targeted else "chosen", target, targeted=targeted)
    if tag in ("TriggeringSource", "EventTarget") and read.trigger is not None:
        return _trigger_object(read.trigger)
    if tag == "ParentTarget":
        for earlier in reversed(steps[:at]):
            filt = getattr(earlier.node, "target", None)
            if stack_object_kinds(filt):
                return _Object(
                    "earlier",
                    filt,
                    targeted=effect_targets(read.root, earlier.node, read.unit),
                )
        if read.trigger is not None:
            return _trigger_object(read.trigger)
    return _Object("unread")


#: The core-type words that name no type a spell is narrowed to.
_NO_TYPE: frozenset[str] = frozenset({"Card", "Permanent"})


def _whose(obj: _Object, read: _Read) -> str:
    """Whose the countered object is (``reads.stack_object_side`` of its
    filter; for a watched spell, also the player the trigger watches: the
    shared ``reads.triggering_actor_side`` for the unit's own trigger
    ("Whenever an opponent casts a spell"; "Whenever you cast a noncreature
    spell, counter that spell unless you sacrifice a creature"), the side a
    handed-out trigger's ``valid_target`` names)."""
    if obj.named_by == "self":
        return "self"
    side = stack_object_side(obj.filt)
    if side == "any" and obj.trigger is not None:
        if obj.trigger is read.unit.node:
            actor = triggering_actor_side(read.unit)
        else:
            actor = filter_controller_side(getattr(obj.trigger, "valid_target", None))
        side = actor if actor in ("you", "opponents") else "any"
    return {"you": "yours", "opponents": "theirs"}.get(side, "any")


def _what(obj: _Object) -> tuple[str, ...]:
    if obj.named_by == "self":
        return ("spell",)
    kinds = stack_object_kinds(obj.filt)
    if obj.named_by == "trigger":
        mode = getattr(obj.trigger, "mode", None)
        if mode in _CAST_MODES:
            kinds = frozenset({"spell"})
        elif not kinds:
            # "becomes the target of a spell or ability" with no source filter
            kinds = frozenset({"spell", "activated", "triggered"})
    return tuple(sorted(kinds))


# ── the walk ───────────────────────────────────────────────────────────────────


@dataclass
class _Read:
    """The context one root's instructions are read in."""

    tree: ConceptTree
    unit: AbilityUnit
    root: object
    way: _Way
    mode: int | None
    #: The trigger the root is the ``execute`` of, else ``None``.
    trigger: object = None


def _unless(root: object, node: object) -> tuple[str, int | None]:
    """The "unless" cost's tag and the generic mana it asks."""
    unless = unless_pay_of(root, node)
    if unless is None:
        return "", None
    cost = getattr(unless, "cost", None)
    tag = tag_of(cost) or ""
    return tag, cost_mana_asked(cost) if tag == "Mana" else None


def _link(read: _Read, steps: list[_Step], at: int) -> CounteringLink:
    step = steps[at]
    node = step.node
    obj = _named_object(read, steps, at, node)
    whose = _whose(obj, read)
    what = _what(obj)
    filt = obj.filt
    unless_cost, unless_mana = _unless(read.root, node)
    facts = _record_facts(read.tree, node, share=counted_share(whose))
    if unless_cost and not facts["unless_payer"]:
        facts["unless_payer"] = "unread"
    elif not unless_cost:
        facts["unless_payer"] = ""
    rider = getattr(node, "source_rider", None)
    repeatable = (
        read.way.repeatable
        and not step.delayed
        and not terms.ends_its_card_at(read.tree, node)
        and id(node) not in once_with_its_removal(read.unit)
    )
    return CounteringLink(
        card=read.tree.name,
        rule=RULE,
        verb=tag_of(node) or "",
        reach=EFFECT_READS[tag_of(node) or ""],
        what=what,
        types=tuple(
            dict.fromkeys(t for t in filter_core_types(filt) if t not in _NO_TYPE)
        ),
        narrowed=_narrowing(filt),
        whose=whose,
        targeted=obj.targeted,
        named_by=obj.named_by,
        unless_cost=unless_cost,
        unless_mana=unless_mana,
        destination=countered_spell_destination(
            node, [s.node for s in steps[at + 1 :] if s.body == step.body]
        )
        if "spell" in what
        else "",
        source_rider=tag_of(rider) or "" if rider not in (None, MISSING) else "",
        with_effects=tuple(
            tag_of(s.node) or ""
            for s in steps
            if s is not step and tag_of(s.node) not in _CHOOSERS
        ),
        delivery="delayed" if step.delayed else read.way.delivery,
        repeatable=repeatable,
        mode=step.mode if step.mode is not None else read.mode,
        **facts,
    )


def _root_links(read: _Read) -> list[CounteringLink]:
    steps = _steps(read.root)
    return [
        _link(read, steps, at)
        for at, step in enumerate(steps)
        if tag_of(step.node) in EFFECT_READS
    ]


def _unit_links(
    tree: ConceptTree, unit: AbilityUnit, mode: int | None
) -> list[CounteringLink]:
    """The links of one unit: its instructions, then the abilities it hands
    out (``life.granted_roots``, shared)."""
    way = _unit_way(tree, unit)
    trigger = unit.node if unit.origin == "trigger" else None
    read = _Read(tree, unit, unit.node, way, mode, trigger)
    paid = ability_cost(getattr(way.ability, "cost", None)) if way.ability else None
    mana_in = paid.mana if paid else (tree.cmc if way.delivery == "spell" else 0)
    own = [
        replace(
            link,
            mana_in=mana_in,
            tap=paid.tap if paid else False,
            spends_itself=paid.spends_itself if paid else False,
            from_hand=getattr(unit.node, "activation_zone", None) == "Hand",
        )
        for link in _root_links(read)
    ]
    for granted in granted_roots(tree, unit):
        cost = (
            ability_cost(getattr(granted.ability, "cost", None))
            if granted.ability
            else None
        )
        sub = _Read(tree, unit, granted.root, granted.way, mode, granted.trigger)
        own += [
            replace(
                link,
                whose=_granted_whose(link.whose, granted.holder),
                mana_in=cost.mana if cost is not None else 0,
                tap=cost.tap if cost is not None else False,
                spends_itself=cost.spends_itself if cost is not None else False,
            )
            for link in _root_links(sub)
        ]
    return own


def _granted_whose(whose: str, holder: str) -> str:
    """A handed-out ability's "you" is its holder's controller: a counter of
    "your" spell on an opponent's permanent is theirs."""
    if holder == "theirs" and whose == "yours":
        return "theirs"
    return whose


_USE_FIELDS: frozenset[str] = frozenset(USE_FACTS)


def _tree_links(tree: ConceptTree) -> tuple[CounteringLink, ...]:
    """Every unit's links, each own-unit link with its unit's use facts, its
    ability key and the conservative rule's words (as the life links)."""
    modes = spell_modes(tree)
    held = set(card_blockers(tree))
    out: list[CounteringLink] = []
    for index, unit in enumerate(tree.units):
        key = ability_key(tree, index, unit)
        own = _unit_way(tree, unit).delivery
        blockers = list(ability_blockers(tree, unit))
        facts = {
            k: v for k, v in unit_use_facts(tree, unit).items() if k in _USE_FIELDS
        }
        once = is_self_cast_trigger(unit)
        for link in _unit_links(tree, unit, modes.get(id(unit))):
            delivery = "activated" if link.delivery == "loyalty" else link.delivery
            words = list(delivery_blockers(delivery, repeatable=link.repeatable))
            if link.delivery == own:
                words = [*blockers, *words]
                used = facts
                if "sacrifices" in facts:
                    # an activation cost's creatures and supplies beside those
                    # given up as it resolves, as the card-draw links add them
                    used = {
                        **facts,
                        "sacrifices": cast("int", facts["sacrifices"])
                        + link.sacrifices,
                        "spends": add_spends(
                            cast("tuple[tuple[str, int], ...]", facts["spends"]),
                            link.spends,
                        ),
                        "counter_uses": fewer_uses(
                            cast("Uses | None", facts["counter_uses"]),
                            link.counter_uses,
                        ),
                    }
                link = replace(link, **used)  # type: ignore[arg-type]  # noqa: PLW2901
            if link.conditional:
                words.append(legacy.A_CONDITION)
            repeatable = link.repeatable and not link.spends_itself
            if (once and link.delivery == own) or (
                repeatable and held - {"it asks an upkeep cost", "it needs crew"}
            ):
                repeatable = False
            out.append(
                replace(
                    link,
                    repeatable=repeatable,
                    ability=key,
                    unit=f"{tree.name}|{index}",
                    cast=unit.origin == "ability" and unit.kind == "Spell",
                    from_hand=link.from_hand or "|hand:" in key,
                    unpriced=tuple(dict.fromkeys(words)),
                )
            )
    return tuple(out)


def countering_links(tree: ConceptTree) -> tuple[CounteringLink, ...]:
    """Every way one tree's text counters a spell or ability. Walked once a
    tree (``reads.memo_on``)."""
    return memo_on(tree, "_xw_countering_links", _tree_links)


@card_read("countering_links")
def card_countering_links(card: dict) -> tuple[CounteringLink, ...]:
    """:func:`countering_links` over every face's tree of ``card``; a link on
    a face the card reaches only by transforming says so (``back_face``)."""
    front = str(card.get("name") or "").split(" // ")[0]
    turned = card.get("layout") in _TURNED_LAYOUTS
    return tuple(
        replace(
            link,
            back_face=True,
            unpriced=tuple(dict.fromkeys((*link.unpriced, "it transforms first"))),
        )
        if turned and tree.name != front
        else link
        for tree in trees_for(dict(card))
        for link in countering_links(tree)
    )
