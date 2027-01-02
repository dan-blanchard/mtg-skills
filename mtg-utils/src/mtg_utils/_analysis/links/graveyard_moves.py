"""The graveyard-moves family: every way a card's own text moves cards out of a
graveyard to exile or a library, or keeps them from ever reaching one.

CR 404.1: "A player's graveyard is their discard pile." CR 406.1: "The exile zone is
essentially a holding area for objects." CR 400.3: "If an object would go to any
library, graveyard, or hand other than its owner's, it goes to its owner's
corresponding zone." CR 400.7: a card that changes zones is a new object. CR 614.1a:
"Effects that use the word 'instead' are replacement effects." CR 614.6: "If an event
is replaced, it never happens."

Two events, one link type with an :attr:`GraveyardLink.event` fact:

* ``leaves`` — an instruction moves cards out of a graveyard to exile or a library
  (Bojuka Bog, Scavenging Ooze, Gaea's Blessing);
* ``never_reaches`` — a replacement sends a card to exile INSTEAD of a graveyard (Rest
  in Peace's static half, Leyline of the Void): by 614.6 the move to the graveyard
  never happens, so no card leaves a graveyard; the card is kept from one. It is the
  same family's because it answers the same graveyard, and a fact of its own because
  it is a different event (it counts the cards that would have arrived, not the cards
  there).

Kept apart from the neighbours by the destination, all three sharing the origin
(``from_zone`` / ``zone_whose`` of the enter links, the zone of this family): a move
from a graveyard to the battlefield is the enters family's (``links.enters``), to a hand
the card family's ``to_hand`` (``links.draws``), to exile or a library this family's.
A card exiled from your graveyard as a COST (delve, escape, "Exile a card from your
graveyard:") is the terms record's payment (``supplies.cost_spend``, ``graveyard``), no
instruction and no link: this family reads instructions and replacements only.

* :func:`graveyard_links` — one :class:`GraveyardLink` per instruction or replacement
  of one tree, with the facts a number would ask.
* :func:`card_graveyard_links` — the same over every face of a card.

Nothing here rules a card in or out (ADR-0070). The views over the links are
``links.labels.hates_graveyards``, ``exiles_own_graveyard`` and ``refills_library``;
the number is ``links.graveyard_impact``. :data:`EFFECT_READS`,
:data:`UNREAD_GRAVEYARD_EFFECTS` and :data:`NO_GRAVEYARD_EFFECTS` partition phase's
closed ``Effect`` enum (the roster gate in ``test_links_graveyard_moves``).
"""

from __future__ import annotations

import dataclasses
from dataclasses import dataclass, replace
from typing import TYPE_CHECKING, Any, cast

from mtg_utils._analysis.card_reads import card_read
from mtg_utils._analysis.links import legacy, terms
from mtg_utils._analysis.links.choices import Option, option_of, spell_modes
from mtg_utils._analysis.links.deaths import (
    USE_FACTS,
    _narrowing,
    ability_blockers,
    card_blockers,
    delivery_blockers,
    handed_attack_facts,
    line_key,
    unit_use_facts,
)
from mtg_utils._analysis.links.how_often import Event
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
    OPPONENT_ACTOR_TAGS,
    ability_cost,
    effect_owner_player_scope,
    effect_targets,
    effect_wrapper_field,
    filter_controller,
    filter_core_types,
    filter_inzone_zones,
    filter_owners,
    iter_typed_nodes,
    memo_on,
    once_with_its_removal,
    tag_of,
    triggering_actor_side,
    triggers_once_an_object,
    waits_for_a_nth_counter,
    zone_change_origins,
)
from mtg_utils._card_ir.mirror.runtime import MISSING, MirrorVariant, TypedMirrorNode
from mtg_utils._card_ir.trees import trees_for

if TYPE_CHECKING:
    from mtg_utils._analysis.links.impact import Board
    from mtg_utils._analysis.links.own_counts import Use
    from mtg_utils._card_ir.crosswalk.core import AbilityUnit, ConceptTree

#: The rules a link rests on (looked up with ``rules-lookup``).
RULE = "CR 404.1"
REPLACEMENT_RULE = "CR 614.6"

#: phase effect tag -> the field naming where it puts the cards, read only where
#: that is exile or a library and the cards come from a graveyard.
EFFECT_READS: dict[str, str] = {
    "ChangeZone": "destination",
    "ChangeZoneAll": "destination",
    "PutAtLibraryPosition": "",
}

_DIGITAL = "a card made or taken in a digital-only way"

#: phase effect tags that can move a card out of a graveyard by a way no read above
#: follows, each with why. Gaps, not verdicts.
UNREAD_GRAVEYARD_EFFECTS: dict[str, str] = {
    "Unimplemented": "an unparsed clause (counted in the census, not read)",
    "GenericEffect": "a grant for a while of an ability that moves cards: not walked",
    "CollectEvidence": (
        "collect evidence (CR 701.59a: exile cards from your graveyard with total "
        "mana value N or more), almost always a cost: the record's payment"
    ),
    "Forage": (
        "forage (CR 701.61a: exile three cards from your graveyard or sacrifice a "
        "Food), almost always a cost: the record's payment"
    ),
    "ExileHaunting": "the card's own exile from its graveyard haunting a creature",
    "Conjure": _DIGITAL,
    "Heist": _DIGITAL,
    "HeistExile": _DIGITAL,
    "DraftFromSpellbook": _DIGITAL,
    "CreateCardCopyByName": _DIGITAL,
    "ApplyPerpetual": _DIGITAL,
    "Seek": _DIGITAL,
    "CopySpell": "a copy of a spell that moves cards",
    "CastCopyOfCard": "a cast copy of a card that moves cards",
    "GainControl": "control of a permanent that moves cards",
    "GainControlAll": "control of permanents that move cards",
    "ExchangeControl": "an exchange of a permanent that moves cards",
    "GiveControl": "control of a permanent that moves cards given away",
    "GainActivatedAbilitiesOfTarget": "the abilities of another permanent",
    "CreateBoon": "a boon's one-time trigger",
    "RuntimeHandled": "an instruction phase's engine runs by name",
}

#: phase effect tags that move no card out of a graveyard by themselves (a finder,
#: a container, a token, a cast, a move between other zones).
NO_GRAVEYARD_EFFECTS: frozenset[str] = frozenset(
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
        "ArrangeLibraryTop",
        "ArrangePlanarDeckTop",
        "AssembleContraptionOnSprocket",
        "AssembleContraptions",
        "AssembleContraptionsFromRollDifference",
        "Attach",
        "BecomeBlocked",
        "BecomeCopy",
        "BecomeMonarch",
        "BecomePrepared",
        "BecomeSaddled",
        "BecomeUnprepared",
        "Behold",
        "BlightEffect",
        "Bolster",
        "Bounce",
        "BounceAll",
        "Cascade",
        "CastFromZone",
        "ChangeSpeed",
        "ChangeTargets",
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
        "CombineHost",
        "CompletePlayerAction",
        "Connive",
        "ControlNextTurn",
        "CopyTokenBlockingAttacker",
        "CopyTokenOf",
        "Counter",
        "CounterAll",
        "CrankContraptions",
        "CreateDamageReplacement",
        "CreateDelayedTrigger",
        "CreateDrawReplacement",
        "CreateEmblem",
        "CreatePlaneswalkReplacement",
        "CreateTokenCopyFromPool",
        "DamageAll",
        "DamageEachPlayer",
        "DealDamage",
        "Destroy",
        "DestroyAll",
        "Detain",
        "Dig",
        "Discard",
        "DiscardCard",
        "Discover",
        "Double",
        "DoublePT",
        "DoublePTAll",
        "Draw",
        "EachDealsDamageEqualToPower",
        "EachPlayerCopyChosen",
        "EachSourceDealsDamage",
        "EmpowerJace",
        "Encore",
        "EndCombatPhase",
        "EndTheTurn",
        "Endure",
        "EpicCopy",
        "ExchangeLifeTotals",
        "ExchangeLifeWithStat",
        "ExileFaceDownPile",
        "ExileFromTopUntil",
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
        "ForceAttack",
        "ForceBlock",
        "FreeCastFromZones",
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
        "LookAtFaceDown",
        "LoseAllPlayerCounters",
        "LoseLife",
        "LoseTheGame",
        "MadnessCast",
        "Mana",
        "Manifest",
        "ManifestDread",
        "Meld",
        "Mill",
        "MiracleCast",
        "ModifyAnnouncedX",
        "Monstrosity",
        "MoveCounters",
        "MultiplyCounter",
        "Myriad",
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
        "Populate",
        "PreventDamage",
        "ProcessRadCounters",
        "Proliferate",
        "ProliferateTarget",
        "Pump",
        "PumpAll",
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
        "ReselectAttackTarget",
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
        "Ripple",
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
        "SetSchemeInMotion",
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

#: Where the cards go, lower-cased; a library by its position.
_TO: dict[str, str] = {"Exile": "exile", "Library": "library"}


@dataclass(frozen=True)
class GraveyardLink:
    """One way a card's text moves cards out of a graveyard to exile or a library,
    or keeps them from reaching one. Facts, never a verdict."""

    card: str
    rule: str
    #: phase's effect tag, or ``Replacement`` for a replacement's.
    verb: str
    #: ``leaves`` (cards move out of a graveyard) or ``never_reaches`` (a
    #: replacement exiles them instead of a graveyard: CR 614.1a, 614.6).
    event: str
    #: Whose graveyard: ``yours``, ``theirs`` (an opponent's; each opponent's where
    #: :attr:`per_player`), ``target_player`` (a player its controller picks: "target
    #: player's graveyard"), ``any`` (a card from any graveyard: "target card from a
    #: graveyard"), ``each`` (each player's own), ``all`` (every graveyard: "exile all
    #: graveyards"), ``self`` (the card's own fate).
    zone_whose: str
    #: How many: ``one``, ``up_to`` (:attr:`amount` the most), ``all`` (a whole
    #: graveyard, or every card a replacement catches).
    reach: str
    amount: int | None
    #: The card types moved, any one (``()`` any card), and what else they must be
    #: (``deaths._narrowing``'s tokens).
    what: tuple[str, ...]
    narrowed: tuple[str, ...]
    #: Where they go: ``exile``, ``library`` (a shuffle into it), ``library_top``,
    #: ``library_bottom``.
    to: str
    #: What the most is where no number is printed, :attr:`amount` then ``None``: a key
    #: of ``how_many.bound_key`` ("up to that many target cards"), or
    #: :data:`ANY_NUMBER`; ``""`` where nothing answers.
    most_at: str = ""
    #: Whether its player picks the cards at random (phase's ``random``).
    random: bool = False
    targeted: bool = False
    #: The other instructions of the same ability (phase tags, in order): what it
    #: does with the moved cards or beside them (a counter, a play, a draw, a
    #: token), each its own family's link: NAMED, never re-read here.
    then: tuple[str, ...] = ()
    #: Whether it reaches every player of its side ("each opponent", "each
    #: player"), the life number's ``per_player``.
    per_player: bool = False
    #: Whether the exile is another player's own optional action whose doing or
    #: not decides another of the ability's effects ("that player may exile a
    #: card from their graveyard. If the player doesn't, creatures they control
    #: can't attack you" — Web of Inertia): their price, CR 118.12a, no hate.
    their_own_cost: bool = False
    #: Whether it can put your own graveyard's cards back into your library: to
    #: a library from a graveyard that can be yours (yours, a target player's,
    #: each player's, every one: "Target player shuffles up to three target
    #: cards from their graveyard into their library" — Gaea's Blessing).
    may_refill_yours: bool = False
    delivery: str = ""
    repeatable: bool = False
    # the life number's amount facts, by which the shared use machinery reads a
    # link (``life_impact.uses``): one use's cards are fixed or a whole graveyard
    route: str = "move"
    amount_kind: str = "fixed"
    board_count: str = ""
    rated_by: str = ""
    surface: str = ""
    whose: str = ""
    # the record facts (``links.terms``' views at the instruction, on the
    # controller's share)
    conditional: bool = False
    own_condition: bool = False
    cast_elsewhere: bool = False
    optional: bool = False
    opponent_decides: bool = False
    branch: tuple[Branch, ...] = ()
    mana_in: int = 0
    tap: bool = False
    spends_itself: bool = False
    from_hand: bool = False
    mode: int | None = None
    ability: str = ""
    unit: str = ""
    back_face: bool = False
    cast: bool = False
    unpriced: tuple[str, ...] = ()
    step: str = ""
    turns: str = ""
    combat: str = ""
    watched: tuple[str, ...] = ()
    hosted: int | None = None
    landfall: bool = False
    rate_event: str | Event = ""
    use_kind: str = ""
    sick: bool = False
    animation: tuple[int, str] | None = None
    own_death: bool = False
    own_moment: bool = False
    graveyard: bool = False
    loyalty: int | None = None
    loyalty_wait: int | None = 0
    #: The option of a choice it is (``choices.Option``: a mode, CR 700.2a; one of a
    #: walker's loyalty abilities, CR 606.3), ``None`` for a part that happens
    #: whatever is chosen: a mark, which no number reads.
    option: Option | None = None
    x: int = 0
    attacked: bool = False
    sacrifices: int = 0
    spends: tuple[tuple[str, int], ...] = ()
    counter_uses: Uses | None = None
    untapped_by: str = ""
    needs_copy: bool = False
    random_modes: int = 0
    chapter: int = 0
    #: Its line's own count, on a board that reads them (``own_counts.on``).
    own_use: Use | None = None


def _record_facts(tree: ConceptTree, node: object) -> dict[str, Any]:
    """An instruction's record facts on the controller's share. A link with no
    record raises, as every family's does."""
    found = terms.site(tree, node)
    if found is None:
        msg = f"{tree.name}: a graveyard link with no terms record"
        raise LookupError(msg)
    rec = terms.resolved(found.record, "you")
    site = found if rec is found.record else dataclasses.replace(found, record=rec)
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
    }


# ── the facts ──────────────────────────────────────────────────────────────────


@dataclass
class _Read:
    tree: ConceptTree
    unit: AbilityUnit
    root: object
    way: _Way
    mode: int | None


#: The player tags naming a player its controller picks (a target player) or the
#: player an earlier clause named.
_PICKED: frozenset[str] = frozenset({"Player", "ParentTarget", "DeclaredPlayer"})


def _actor(node: object) -> str:
    """The player the instruction's ``actor`` names ("Target player exiles a card
    from their graveyard"), as a tag."""
    actor = getattr(node, "actor", None)
    while isinstance(actor, MirrorVariant):
        actor = actor.inner
        if isinstance(actor, MirrorVariant):
            continue
        actor = getattr(actor, "player", actor)
    return tag_of(actor) or ""


#: The tags naming the owner of the object the ability names.
_OWN_OBJECT_OWNER: frozenset[str] = frozenset({"ParentTargetOwner"})
#: The owner tags naming ONE player the ability aims at: a declared or target
#: player ("Search target player's graveyard, hand, and library"; "Exile all
#: creature cards from target player's graveyard"), the controller or owner of
#: an object it targets ("its controller's graveyard"). Never every graveyard,
#: though the filter may name several zones (``InAnyZone``).
_ONE_AIMED_OWNER: frozenset[str] = frozenset(
    {"DeclaredPlayer", "TargetPlayer", "ParentTargetController", "ParentTargetOwner"}
)
#: The tags naming the object a trigger watched.
_WATCHED: frozenset[str] = frozenset({"TriggeringSource", "EventTarget"})


def _owner_keys(filt: object) -> set[str]:
    """The owner or controller each part of a graveyard filter names, as keys."""
    out: set[str] = set()
    for owner in filter_owners(filt):
        if isinstance(owner, MirrorVariant):
            out.add(owner.key)
        elif isinstance(owner, str):
            out.add(owner)
    controller = filter_controller(filt)
    if controller:
        out.add(controller)
    return out


def _chosen_from_yours(unit: AbilityUnit, node: object) -> bool:
    """Whether the last card chosen from a zone before ``node`` was chosen from your
    own graveyard."""
    yours = False
    for clause in unit.effects:
        if clause.node is node:
            return yours
        if tag_of(clause.node) == "ChooseFromZone":
            yours = (
                getattr(clause.node, "zone", None) == "Graveyard"
                and getattr(clause.node, "zone_owner", None) == "Controller"
            )
    return False


def _zone_whose(read: _Read, node: object, filt: object) -> tuple[str, bool]:
    """Whose graveyard, and whether it reaches every player of that side."""
    tag = tag_of(filt)
    scope = effect_owner_player_scope(read.root, node)
    if tag == "ParentTarget" and _chosen_from_yours(read.unit, node):
        # the card an earlier clause had you choose from your own graveyard
        # (Conspiracy Theorist): yours, no player's the ability aims at
        return "yours", False
    if tag in _PICKED or _actor(node) in _PICKED:
        return "target_player", False
    if tag in ("Controller", "SelfRef"):
        # ``SelfRef``: "exile this card from your graveyard", its owner's
        # graveyard (CR 400.3), yours
        return "yours", False
    if (
        tag in _OWN_OBJECT_OWNER
        and read.unit.origin == "trigger"
        and tag_of(getattr(read.unit.node, "valid_card", None)) == "SelfRef"
    ):
        # "its owner shuffles their graveyard into their library" on the card's
        # own trigger (CR 400.3: its owner's graveyard): the card's owner, you
        return "yours", False
    if tag in _WATCHED and read.unit.origin == "trigger":
        # the card a trigger watched ("Whenever you discard a card, exile that
        # card from your graveyard"): the trigger's player, by the shared read
        side = triggering_actor_side(read.unit)
        if side in ("you", "opponents"):
            return ("yours" if side == "you" else "theirs"), False
    owners = _owner_keys(filt)
    if "ScopedPlayer" in owners or scope:
        if scope == "All":
            return "each", True
        if scope in OPPONENT_ACTOR_TAGS:
            return "theirs", True
        if (
            scope is None
            and read.unit.origin == "trigger"
            and triggering_actor_side(read.unit) == "opponents"
        ):
            # "that player may exile a card from their graveyard" on each
            # opponent's turn: the acting player's own graveyard, the trigger's
            # player by the shared read (an enchanted player's step is no
            # side the read names: Curse of Oblivion stays any graveyard)
            return "theirs", False
    if owners & _ONE_AIMED_OWNER:
        return "target_player", False
    if "Opponent" in owners and tag_of(node) == "ChangeZoneAll":
        # "Exile each opponent's graveyard": a whole graveyard of every
        # opponent (the life number's ``per_player``)
        return "theirs", True
    if owners & {"Opponent", "TargetOpponent"}:
        return "theirs", False
    if owners & {"You"}:
        return "yours", False
    return ("all" if tag_of(node) == "ChangeZoneAll" else "any"), False


def _to(node: object) -> str:
    """Where the cards go."""
    tag = tag_of(node)
    if tag == "PutAtLibraryPosition":
        position = tag_of(getattr(node, "position", None))
        return "library_bottom" if position == "Bottom" else "library_top"
    dest = getattr(node, "destination", None)
    to = _TO.get(dest if isinstance(dest, str) else "", "")
    if to == "library":
        position = tag_of(getattr(node, "library_position", None))
        if position == "Bottom":
            return "library_bottom"
        if position == "Top":
            return "library_top"
    return to


def _of_a_player(node: object) -> bool:
    """Whether what an instruction moves is a targeted PLAYER's graveyard, never a card
    of it ("Exile any number of target players' graveyards", Thraben Charm: phase's
    ``ChangeZone`` out of the graveyard on a ``Player``): every card in it."""
    return tag_of(getattr(node, "target", None)) == "Player"


def _each_player_aimed(read: _Read, node: object) -> bool:
    """Whether such an instruction may take ANY NUMBER of players: each opponent's."""
    multi = effect_wrapper_field(read.root, node, "multi_target")
    most = getattr(getattr(multi, "max", None), "value", None)
    return _of_a_player(node) and multi is not None and not isinstance(most, int)


#: "Any number of target cards": every one there (HIGH: a player may choose fewer).
ANY_NUMBER = "any number"


def _most_at(read: _Read, node: object) -> str:
    """What :attr:`GraveyardLink.most_at` says of an "up to" with no printed number."""
    from mtg_utils._analysis.links.how_many import bound_key

    multi = effect_wrapper_field(read.root, node, "multi_target")
    most = getattr(multi, "max", None)
    if most is None or most is MISSING:
        return ANY_NUMBER
    return bound_key(most, (), read.unit)


def _reach(read: _Read, node: object) -> tuple[str, int | None]:
    if tag_of(node) == "ChangeZoneAll" or _of_a_player(node):
        return "all", None
    multi = effect_wrapper_field(read.root, node, "multi_target")
    if multi is not None:
        most = getattr(getattr(multi, "max", None), "value", None)
        return "up_to", most if isinstance(most, int) else None
    count = getattr(node, "count", None)
    fixed = getattr(count, "value", count)
    if isinstance(fixed, int) and fixed > 1:
        return "up_to", fixed
    return "one", 1


def _from_a_graveyard(read: _Read, node: object) -> bool:
    if tag_of(node) == "PutAtLibraryPosition":
        return "Graveyard" in filter_inzone_zones(getattr(node, "target", None))
    return "Graveyard" in zone_change_origins(cast("TypedMirrorNode", node), read.root)


def _link(read: _Read, steps: list[_Step], at: int) -> GraveyardLink | None:
    step = steps[at]
    node = step.node
    tag = tag_of(node) or ""
    to = _to(node)
    if not to or not _from_a_graveyard(read, node):
        return None
    filt = getattr(node, "target", None)
    whose, per_player = _zone_whose(read, node, filt)
    reach, amount = _reach(read, node)
    types = tuple(dict.fromkeys(t for t in filter_core_types(filt) if t != "Card"))
    repeatable = (
        read.way.repeatable
        and not step.delayed
        and not terms.ends_its_card_at(read.tree, node)
        and id(node) not in once_with_its_removal(read.unit)
    )
    return GraveyardLink(
        card=read.tree.name,
        rule=RULE,
        verb=tag,
        event="leaves",
        zone_whose=whose,
        whose=whose,
        reach=reach,
        amount=amount,
        most_at=_most_at(read, node) if (reach, amount) == ("up_to", None) else "",
        amount_kind="all" if reach == "all" else "fixed",
        what=types,
        narrowed=_narrowing(filt),
        to=to,
        random=getattr(node, "random", None) is True,
        targeted=effect_targets(read.root, node, read.unit),
        then=tuple(tag_of(s.node) or "" for s in steps if s is not step),
        per_player=per_player or _each_player_aimed(read, node),
        their_own_cost=_their_own_cost(read, steps, at),
        may_refill_yours=to.startswith("library") and whose in _CAN_BE_YOURS,
        delivery="delayed" if step.delayed else read.way.delivery,
        repeatable=repeatable,
        mode=step.mode if step.mode is not None else read.mode,
        **_record_facts(read.tree, node),
    )


#: The graveyards that can be the controller's own.
_CAN_BE_YOURS: frozenset[str] = frozenset({"yours", "target_player", "each", "all"})

#: The player tags naming the controller as an instruction's actor.
_CONTROLLER_ACTORS: frozenset[str] = frozenset({"", "Controller", "You"})


def _their_own_cost(read: _Read, steps: list[_Step], at: int) -> bool:
    """Whether the move is another player's own optional action whose doing or
    not a later instruction of the ability waits on (an ``EffectOutcome`` of
    the optional effect in its condition): "that player may exile a card from
    their graveyard. If the player doesn't, …" (CR 118.12a)."""
    node = steps[at].node
    if _actor(node) in _CONTROLLER_ACTORS:
        return False
    if effect_wrapper_field(read.root, node, "optional") is not True:
        return False
    for later in steps[at + 1 :]:
        condition = effect_wrapper_field(read.root, later.node, "condition")
        if any(tag_of(n) == "EffectOutcome" for n in iter_typed_nodes(condition)):
            return True
    return False


def _root_links(read: _Read) -> list[GraveyardLink]:
    steps = _steps(read.root)
    out = []
    for at, step in enumerate(steps):
        if tag_of(step.node) in EFFECT_READS:
            link = _link(read, steps, at)
            if link is not None:
                out.append(link)
    return out


#: A replacement's conditions that check the replaced object itself ("If a
#: creature dealt damage by this creature this turn would die"): a narrowing of
#: the kind it catches, which no board flow measures.
_REPLACED_OBJECT_CHECKS: frozenset[str] = frozenset({"DealtDamageThisTurnBySource"})


def _replacement_link(tree: ConceptTree, unit: AbilityUnit) -> GraveyardLink | None:
    """A replacement that exiles a card instead of putting it into a graveyard
    ("If a card or token would be put into a graveyard from anywhere, exile it
    instead" — Rest in Peace; "into an opponent's graveyard" — Leyline of the
    Void): event ``never_reaches`` (CR 614.6). The card's own fate (its
    ``valid_card`` the card itself) is no such link."""
    node = unit.node
    if getattr(node, "event", None) != "Moved" or (
        getattr(node, "destination_zone", None) != "Graveyard"
    ):
        return None
    effect = getattr(getattr(node, "execute", None), "effect", None)
    if getattr(effect, "destination", None) != "Exile":
        return None
    watched = getattr(node, "valid_card", None)
    if tag_of(watched) == "SelfRef":
        return None
    owners = _owner_keys(watched) if watched not in (None, MISSING) else set()
    if owners & {"Opponent"}:
        whose = "theirs"
    elif owners & {"You"}:
        whose = "yours"
    else:
        whose = "all"
    checks = tuple(
        tag
        for tag in (tag_of(getattr(node, "condition", None)),)
        if tag in _REPLACED_OBJECT_CHECKS
    )
    return GraveyardLink(
        card=tree.name,
        rule=REPLACEMENT_RULE,
        verb="Replacement",
        event="never_reaches",
        zone_whose=whose,
        whose=whose,
        reach="all",
        amount=None,
        amount_kind="all",
        what=tuple(dict.fromkeys(t for t in filter_core_types(watched) if t != "Card")),
        narrowed=_narrowing(watched) + checks,
        to="exile",
        per_player=whose in ("theirs", "all"),
        delivery="replacement",
        repeatable=True,
        **_record_facts(tree, effect),
    )


def _unit_links(
    tree: ConceptTree, unit: AbilityUnit, mode: int | None
) -> list[GraveyardLink]:
    """The links of one unit: its instructions, its replacement, then the
    abilities it hands out (``life.granted_roots``, shared)."""
    way = _unit_way(tree, unit)
    read = _Read(tree, unit, unit.node, way, mode)
    paid = ability_cost(getattr(way.ability, "cost", None)) if way.ability else None
    mana_in = paid.mana if paid else (tree.cmc if way.delivery == "spell" else 0)
    own = [] if unit.origin == "replacement" else _root_links(read)
    if unit.origin == "replacement":
        found = _replacement_link(tree, unit)
        own += [found] if found is not None else []
    own = [
        replace(
            link,
            mana_in=mana_in,
            tap=paid.tap if paid else False,
            spends_itself=paid.spends_itself if paid else False,
            from_hand=getattr(unit.node, "activation_zone", None) == "Hand",
        )
        for link in own
    ]
    for granted in granted_roots(tree, unit):
        cost = (
            ability_cost(getattr(granted.ability, "cost", None))
            if granted.ability
            else None
        )
        sub = _Read(tree, unit, granted.root, granted.way, mode)
        own += [
            replace(
                link,
                mana_in=cost.mana if cost is not None else 0,
                tap=cost.tap if cost is not None else False,
                spends_itself=cost.spends_itself if cost is not None else False,
                **handed_attack_facts(tree, unit, granted.trigger),
            )
            for link in _root_links(sub)
        ]
    return own


_USE_FIELDS: frozenset[str] = frozenset(USE_FACTS)


def _tree_links(tree: ConceptTree) -> tuple[GraveyardLink, ...]:
    """Every unit's links, each own-unit link with its unit's use facts, its
    ability key and the conservative rule's words (as the enter links)."""
    modes = spell_modes(tree)
    held = set(card_blockers(tree))
    out: list[GraveyardLink] = []
    for index, unit in enumerate(tree.units):
        if waits_for_a_nth_counter(unit):
            continue
        key = line_key(tree, index, unit)
        own = _unit_way(tree, unit).delivery
        blockers = list(ability_blockers(tree, unit))
        facts = {
            k: v for k, v in unit_use_facts(tree, unit).items() if k in _USE_FIELDS
        }
        once = triggers_once_an_object(unit, own_moves=True)
        for link in _unit_links(tree, unit, modes.get(id(unit))):
            delivery = "activated" if link.delivery == "loyalty" else link.delivery
            words = list(delivery_blockers(delivery, repeatable=link.repeatable))
            if link.delivery == own:
                words = [*blockers, *words]
                used = facts
                if "sacrifices" in facts:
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
                    option=option_of(tree, unit, mode=link.mode),
                    cast=unit.origin == "ability" and unit.kind == "Spell",
                    from_hand=link.from_hand or "|hand:" in key,
                    unpriced=tuple(dict.fromkeys(words)),
                )
            )
    return tuple(out)


def graveyard_links(tree: ConceptTree) -> tuple[GraveyardLink, ...]:
    """Every way one tree's text moves cards out of a graveyard or keeps them from
    one. Walked once a tree (``reads.memo_on``)."""
    return memo_on(tree, "_xw_graveyard_links", _tree_links)


@card_read("graveyard_links")
def card_graveyard_links(card: dict) -> tuple[GraveyardLink, ...]:
    """:func:`graveyard_links` over every face's tree of ``card``; a link on a face
    the card reaches only by transforming says so (``back_face``)."""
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
        for link in graveyard_links(tree)
    )


def taken_from_grave(
    link: object, card: dict, board: Board, turn: int, kind: str = ""
) -> float | None:
    """How many cards of ``kind`` (a core type, "Non:Creature", ``""`` any card) the
    ability ``link`` is of takes out of one graveyard at a use on own turn ``turn``: no
    more than it may take (the damage dealt, a printed number, any number) and than lie
    there on the counted board (``graveyard_impact.of_one_use``), for every line that
    counts what was taken. ``None`` where the ability takes none."""
    from mtg_utils._analysis.links.graveyard_impact import of_one_use

    unit = getattr(link, "unit", "")
    moves = [one for one in card_graveyard_links(card) if one.unit == unit and unit]
    return of_one_use(moves[0], card, board, turn, kind) if moves else None
