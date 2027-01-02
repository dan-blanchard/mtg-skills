"""The enters family: every way a card's own text puts a card onto the battlefield
without casting it.

CR 601.2: "To cast a spell is to take it from where it is (usually the hand), put it
on the stack, and pay its costs": a card moved straight to the battlefield never goes
on the stack, so it is put, not cast (712.11: "A double-faced card put onto the
battlefield from a zone other than the stack enters the battlefield with its front face
up by default"). CR 110.2a: "If an effect instructs a player to put an object onto the
battlefield, that object enters the battlefield under that player's control unless the
effect states otherwise." CR 603.6a: "Enters-the-battlefield abilities trigger when a
permanent enters the battlefield." CR 400.7: the card that arrives is a new object.

Named for the event, a permanent ENTERS (603.6a) without being cast (601.2): a
reanimation, a cheat from the hand or the library, a leyline, a card returning itself,
a card returned from its own exile. Not this family: a token (the token count's, CR
111.1), a land that can only be a land (the mana family's land put, CR 305.4:
``mana._land_put``), a permanent exiled and returned by the same ability or until the
card leaves (the leave family's blink, ``DeathLink.back``), a card cast from a zone (a
cast, 601.2), a face-down put (manifest, cloak: unread), phasing (702.26d: no zone
change).

* :func:`enter_links` — one :class:`EnterLink` per instruction of one tree that puts a
  card onto the battlefield from a zone other than the stack, with the facts a number
  would ask: from where and whose, under whose control, the card itself or another,
  what it must be, how many, tapped or attacking, a stay that ends with the turn, how
  it is delivered and whether it repeats.
* :func:`card_enter_links` — the same over every face of a card.

Nothing here rules a card in or out (ADR-0070), and nothing reads these links yet:
the views over them are ``links.labels.reanimates``, ``returns_itself`` and
``cheats_in``. :data:`EFFECT_READS`, :data:`UNREAD_ENTER_EFFECTS` and
:data:`NO_ENTER_EFFECTS` partition phase's closed ``Effect`` enum (the roster gate in
``test_links_enters``); no row names a card.
"""

from __future__ import annotations

import dataclasses
from dataclasses import dataclass, field, replace
from typing import TYPE_CHECKING, Any, NamedTuple, cast

from mtg_utils._analysis.card_reads import card_read
from mtg_utils._analysis.links import asked_puts, legacy, terms
from mtg_utils._analysis.links.boosts import rule_tokens
from mtg_utils._analysis.links.choices import (
    Option,
    offered,
    option_of,
    spell_modes,
)
from mtg_utils._analysis.links.deaths import (
    ATTACHED_EVENT,
    USE_FACTS,
    _chapters_away,
    _made_by,
    _narrowing,
    _narrowing_token,
    ability_blockers,
    card_blockers,
    delivery_blockers,
    line_key,
    ultimate_cost,
    unit_use_facts,
)
from mtg_utils._analysis.links.holds import asked
from mtg_utils._analysis.links.how_often import Event
from mtg_utils._analysis.links.life import (
    _TURNED_LAYOUTS,
    _Step,
    _steps,
    _unit_way,
    _Way,
    granted_roots,
)
from mtg_utils._analysis.links.outcomes import Branch, other_arm
from mtg_utils._analysis.links.supplies import Uses, add_spends, fewer_uses
from mtg_utils._card_ir.crosswalk.reads import (
    OBJECT_CONTROLLER_TAGS,
    OPPONENT_ACTOR_TAGS,
    SEARCH_COUNT_CAP,
    SELF_LEAVE_EVENTS,
    _fixed_count,
    ability_cost,
    asks_own_name,
    bars_the_fight,
    chapter_number,
    combat_damage_hits_opponent,
    counts_every_player,
    done_either_way,
    effect_doer_player,
    effect_owner_condition,
    effect_owner_player_scope,
    effect_target_constraints,
    effect_targets,
    effect_wrapper_field,
    enters_tapped_itself,
    enters_under_you,
    filter_can_name_creature,
    filter_controller,
    filter_core_types,
    filter_named_zones,
    filter_non_types,
    filter_owners,
    filter_predicates,
    filter_subtypes,
    fixed_count,
    graveyard_recursion,
    instruction_player,
    iter_cost_leaves,
    iter_static_defs,
    list_field,
    memo_on,
    moved_a_land,
    namesakes_given,
    of_the_destroyed,
    once_with_its_removal,
    or_arms,
    puts_under_your_control,
    recursion_card_types,
    revealed_card_types,
    static_modes,
    tag_of,
    triggering_actor_side,
    triggers_once_an_object,
    waits_for_a_nth_counter,
    watches_its_bearer_leave,
    zone_change_origins,
)
from mtg_utils._card_ir.mirror.runtime import MISSING, MirrorVariant, TypedMirrorNode
from mtg_utils._card_ir.trees import trees_for

if TYPE_CHECKING:
    from mtg_utils._analysis.links.gates import Gate
    from mtg_utils._analysis.links.own_counts import Use
    from mtg_utils._card_ir.crosswalk.core import AbilityUnit, ConceptTree

#: The rule a link rests on (looked up with ``rules-lookup``).
RULE = "CR 110.2a"

#: phase effect tag -> the field holding where it puts the card, read only where
#: that is the battlefield: a move (``destination``), a dig's kept cards
#: (``destination``), a reveal-until's kept card (``kept_destination``), a seek
#: (digital-only: ``destination``).
EFFECT_READS: dict[str, str] = {
    "ChangeZone": "destination",
    "ChangeZoneAll": "destination",
    "Dig": "destination",
    "RevealUntil": "kept_destination",
    "Seek": "destination",
}

_DIGITAL = "a card made or taken in a digital-only way"
_COPY = "a copy or control change of a permanent that puts cards"

#: phase effect tags that can put a card onto the battlefield by a way no read
#: above follows, each with why. Gaps, not verdicts.
UNREAD_ENTER_EFFECTS: dict[str, str] = {
    "Unimplemented": "an unparsed clause (counted in the census, not read)",
    "GenericEffect": "a grant for a while of an ability that puts cards: not walked",
    "Manifest": "a card put onto the battlefield face down (CR 701.40a): unread",
    "ManifestDread": "a card put onto the battlefield face down (CR 701.62a): unread",
    "Cloak": "a card put onto the battlefield face down (CR 701.58a): unread",
    "Meld": "two cards exiled and put back melded (CR 701.42a): unread",
    "ReturnAsAura": "a card returned to the battlefield as an Aura: unread",
    "Conjure": _DIGITAL,
    "Heist": _DIGITAL,
    "HeistExile": _DIGITAL,
    "DraftFromSpellbook": _DIGITAL,
    "CreateCardCopyByName": _DIGITAL,
    "ApplyPerpetual": _DIGITAL,
    "HordePlayCard": "a Horde's card played (a variant's own rule)",
    "AssembleContraptions": "a Contraption assembled (Un-set rules)",
    "AssembleContraptionsFromRollDifference": "a Contraption assembled (Un-set rules)",
    "AssembleContraptionOnSprocket": "a Contraption assembled (Un-set rules)",
    "ReassembleContraption": "a Contraption reassembled (Un-set rules)",
    "ReassembleContraptionOnSprocket": "a Contraption reassembled (Un-set rules)",
    "OpenAttractions": "an Attraction opened (Un-set rules)",
    "ChooseAugmentAndCombineWithHost": "an augment combined (Un-set rules)",
    "CombineHost": "a host combined (Un-set rules)",
    "CopySpell": _COPY,
    "CastCopyOfCard": _COPY,
    "GainControl": _COPY,
    "GainControlAll": _COPY,
    "ExchangeControl": _COPY,
    "GiveControl": _COPY,
    "GainActivatedAbilitiesOfTarget": _COPY,
    "CreateBoon": "a boon's one-time trigger",
    "RuntimeHandled": "an instruction phase's engine runs by name",
}

#: phase effect tags that put no card onto the battlefield by themselves. A finder
#: (a search, a reveal, a mill, a choice) is read as the put that follows it; a
#: container's contents are instructions of their own; a token is no card (the token
#: count's); a cast is no put (CR 601.2); phasing changes no zone (CR 702.26d).
NO_ENTER_EFFECTS: frozenset[str] = frozenset(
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
        "CollectEvidence",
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
        "PutAtLibraryPosition",
        "PutChosenCounter",
        "PutCounter",
        "PutCounterAll",
        "PutOnTopOrBottom",
        "PutSticker",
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
        "Reveal",
        "RevealChosenNumbers",
        "RevealFromHand",
        "RevealHand",
        "RevealTop",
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

#: The instructions that find the card a later put moves, with the zone they find
#: it in where they do not say: a search (its ``source_zones``), a dig, a reveal or
#: an exile off the top, a seek (the library), a mill (the graveyard, CR 701.17a), a
#: choice from a zone or a target (the zones its filter or ``zone`` names), an
#: earlier move (its destination).
_FINDERS: dict[str, str] = {
    "SearchLibrary": "Library",
    "Seek": "Library",
    "Dig": "Library",
    "RevealTop": "Library",
    "RevealUntil": "Library",
    "ExileTop": "Library",
    "Mill": "Graveyard",
    "ChooseFromZone": "",
    "TargetOnly": "",
    "ChangeZone": "",
    "ChangeZoneAll": "",
}

#: The back-references a put names its card by: what an earlier instruction found.
_BACK_REFS: frozenset[str] = frozenset(
    {"ParentTarget", "TrackedSet", "TrackedSetFiltered", "Any"}
)

#: The zones a put is read from, lower-cased into :attr:`EnterLink.from_zone`; the
#: stack and the battlefield are no such zone (a spell resolves, CR 608.3; a move on
#: the battlefield is no arrival).
_FROM_ZONES: dict[str, str] = {
    "Graveyard": "graveyard",
    "Hand": "hand",
    "Library": "library",
    "Exile": "exile",
    "Command": "command",
}


@dataclass(frozen=True)
class EnterLink:
    """One way a card's text puts a card onto the battlefield without casting it.
    Facts, never a verdict."""

    card: str
    rule: str
    #: phase's effect tag (``ChangeZone``, ``ChangeZoneAll``, ``Dig``,
    #: ``RevealUntil``, ``Seek``).
    verb: str
    #: Where the card comes from: ``graveyard``, ``hand``, ``library``, ``exile``,
    #: ``command``, ``+``-joined where the text offers more than one ("your library
    #: and/or graveyard"), ``unread`` where the tree says none.
    from_zone: str
    #: Whose that zone is: ``yours``, ``theirs`` (an opponent's), ``any`` (a
    #: graveyard of any player: "from a graveyard"), ``each`` (each player's own:
    #: Living Death), ``owner_unread`` (:data:`OWNER_UNREAD`), by the shared
    #: filter reads (``reads.graveyard_recursion``'s ``whose`` for a graveyard).
    zone_whose: str
    #: Whose control it enters under: ``you``, ``each`` (each player puts their own:
    #: CR 110.2a), ``other`` (another player: "under its owner's control" of a card
    #: that can be an opponent's, an opponent's put), by
    #: ``reads.puts_under_your_control``.
    under: str
    #: Whether the card is the card itself (CR 400.7: the card as a new object): a
    #: return from its own graveyard (Bloodghast), a leyline, its own discard put
    #: instead.
    itself: bool
    #: The card types it must have, any one (``reads.recursion_card_types``; the
    #: card's own for :attr:`itself`), whether it can be a creature
    #: (``deaths._made_by``'s reading where it reads the put, else
    #: ``reads.filter_can_name_creature``), and what else it must be in the removal
    #: links' tokens (``deaths._narrowing``: ``Cmc:LE:X``, ``Subtype:Equipment``),
    #: with a rule over the targets together (``TotalManaValue:LE:4``).
    types: tuple[str, ...]
    creature: bool
    narrowed: tuple[str, ...]
    #: How many: ``one``, ``up_to`` (up to one or N), ``any_number``, ``all``
    #: (every card the filter names), ``one_each`` (:data:`ONE_EACH`: one from each
    #: player's), ``kept`` (a dig's or reveal's kept cards).
    count: str
    #: How the card is named: ``target``, ``found`` (an earlier instruction found or
    #: chose it: a search, a dig, a "choose target … card"), ``trigger`` (the card a
    #: trigger watched: "When enchanted permanent dies, return that card"),
    #: ``linked`` (the card's own exile took it, CR 607.2a: Gisa, Glorious
    #: Resurrector), ``self``, ``chosen`` (chosen as it resolves), ``all``.
    named_by: str
    #: Whether the countered card is a target (CR 115.1: ``reads.effect_targets``).
    targeted: bool = False
    #: Whether each opponent puts one of their own ("each other player may put a
    #: creature card from their hand onto the battlefield" — Hunted Wumpus), not the
    #: one player an answer names.
    each_opponent: bool = False
    tapped: bool = False
    attacking: bool = False
    #: Whether it enters transformed (CR 712.11; phase's ``enter_transformed``).
    transformed: bool = False
    #: Its own rider makes a card that is no creature one as it arrives, with a
    #: size ("It's a 1/1 Spirit creature"); :attr:`creature` stays the card's
    #: own, which says whose supply it is counted from.
    animated: bool = False
    #: The counters it enters with (phase's kinds), ``()`` for none.
    counters: tuple[str, ...] = ()
    #: How many of each it enters with, 0 where the tree fixes no number.
    counter_amounts: tuple[int, ...] = field(default=(), compare=False)
    #: The ability's cost holds a discard or a sacrifice (Haunted Dead).
    gives_up: bool = False
    #: A count of your own sacrifices above one gates the put, and nobody counts
    #: how often it is met: the cost gives up that many permanents of one subtype
    #: (Magda's five Treasures), or the trigger asks that many were sacrificed this turn
    #: (Briarbridge Patrol's three Clues).
    nobody_counts: bool = False
    #: The mana a payment in the same trigger asks (Forsaken Miner 1).
    pays: int = 0
    #: What a return of the card itself leaves in play where it is not the creature
    #: that left: ``"other face"`` (it enters transformed and has no craft),
    #: ``"noncreature"`` (an ``Animate`` beside it removes the creature type: the
    #: Enduring five); else ``""``.
    returns_as: str = ""
    #: The keywords the same ability gives it (``Haste``, ``Decayed``).
    grants: tuple[str, ...] = ()
    #: What ends its stay with the TURN where the same ability says so: a delayed
    #: sacrifice or exile of it at the beginning of a next step (``Sacrifice``,
    #: ``ChangeZone``: CR 702.84a unearth's "Exile it at the beginning of the
    #: next end step", Sneak Attack), ``""`` otherwise (the sacrifice itself is
    #: a leave link).
    lasts: str = ""
    #: False where the same ability keeps what it puts from both attacking and blocking,
    #: or from untapping (Extraction Specialist's "That creature can't attack or block
    #: for as long as you control ~"), as ``takes.TakeLink.fights`` reads it: such a
    #: creature arrives, and its body is no attacker or blocker of yours.
    fights: bool = True
    #: Whether what bars it from the fight ends when the card that put it there leaves
    #: ("for as long as you control ~", Extraction Specialist).
    fights_after: bool = False
    #: The mana value a bound names by the card's OWN power ("mana value less than or
    #: equal to this creature's power" — Fiendish Panda, Alesha): the power printed on
    #: it (CR 208.1). ``None`` for every other bound (``narrowed`` says ``counted``).
    own_bound: int | None = None
    #: What a bound on the put card counts ("mana value X or less, where X is the life
    #: you gained this turn"), and what the one condition on the put asks, by phase's
    #: tag of each (``asked_puts.facts``); ``""`` where there is none.
    bound_on: str = ""
    asks_for: str = ""
    #: Whether its trigger watches the card itself beside another kind ("Whenever this
    #: creature or another creature you control with flying dies": Jackdaw Savior),
    #: whose narrowing (``watched``) the card's own death does not stand under.
    itself_too: bool = False
    #: Whether the card comes back with the counters it had less one, that its return
    #: asks for (Nine-Lives Familiar's revival counters): it comes back from its next
    #: death too.
    comes_again: bool = False
    #: Whether the card it finds is asked by this card's OWN name ("a card named
    #: Magitek Infantry" on itself; CR 201.2a): another copy of the card.
    own_name: bool = False
    #: How many cards it finds by a printed name that is not the card's own ("a card
    #: named Magnifying Glass and/or a card named Thinking Cap": 2).
    names: int = 0
    #: How many other copies of the card itself its cost exiles from your graveyard
    #: (``reads.namesakes_given``).
    namesakes: int = 0
    #: Whether the same ability exiled the card itself from the battlefield before
    #: ("exile it, then return it to the battlefield transformed"): no card arrives.
    own_blink: bool = False
    #: The +N/+N of a Role that an ability handed to a creature creates attached to
    #: what it puts ("... then create a Wicked Role token attached to it": CR 111.10q).
    role: int = 0
    #: The own turns that raise comes after the body (a Young Hero's counter: its first
    #: attack; CR 111.10r).
    role_later: int = 0
    #: The Class level its trigger waits for ("When this Class becomes level 3"; CR
    #: 717.2), 0 for none.
    class_level: int = 0
    #: For a look at the top cards of a library, how many it looks at; 0 for none.
    looks: int = 0
    #: Whether it looks at X cards, the X paid ("Reveal the top X cards").
    looks_x: bool = False
    #: ... and how many of them it may take ("put a Hero, Equipment, or Vehicle card
    #: from among them onto the battlefield": one); 0 for any number.
    keeps: int = 0
    #: What else it may take beside its card types, as narrowing tokens ("target
    #: creature or Vehicle card": ``Subtype:Vehicle``).
    beside: tuple[str, ...] = ()
    #: Whether its attack trigger asks that the Mount is saddled ("attacks while
    #: saddled", CR 702.171b): the counted share of a Mount's attacks that are.
    saddled: bool = False
    #: What ends its stay when the card that put it leaves the battlefield ("When
    #: this Aura leaves the battlefield, that creature's controller sacrifices
    #: it" — Animate Dead: ``Sacrifice``), ``""`` otherwise.
    leaves_with_it: str = ""
    #: Whether the same ability exiles it if it would leave the battlefield
    #: (unearth: "If it would leave the battlefield, exile it instead", a
    #: replacement, CR 614.1a).
    exiled_if_it_leaves: bool = False
    #: For ``count`` ``up_to``, the most it puts ("up to two"); ``None`` otherwise.
    amount: int | None = None
    #: The other instructions of the same ability (phase tags, in order), each read
    #: by its own family: named, never re-read here.
    with_effects: tuple[str, ...] = ()
    #: spell | activated | loyalty | triggered:<event> | delayed | static |
    #: replacement | begin_game | granted:<kind> | emblem.
    delivery: str = ""
    repeatable: bool = False
    #: The life number's amount facts, by which the shared use machinery reads a
    #: link (``life_impact.uses``, ``held_back``; the graveyard moves' links carry
    #: the same): one use puts its count, a fixed amount no board count sets.
    route: str = "put"
    amount_kind: str = "fixed"
    board_count: str = ""
    rated_by: str = ""
    surface: str = ""
    whose: str = ""
    per_player: bool = False
    #: The record facts (``links.terms``' views at the instruction, on the
    #: controller's share).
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
    #: A cast of itself from your graveyard: the cards, life and permanents its
    #: extra cost gives up (the cost the card's own permission states).
    gives_cards: int = 0
    gives_life: int = 0
    gives_permanents: int = 0
    #: What that permission's condition asks (``BoostLink.asks``), ``None`` for one no
    #: file can name.
    asks: tuple[str, int, bool] | None = None
    #: The body it brings is sacrificed at the end of the turn (blitz, CR 702.152a).
    one_turn: bool = False
    #: The mana its card's own arrival asks beside the cast (``gates.beside``: set by
    #: the number).
    beside_cast: tuple[Gate, ...] = ()
    #: Its line's own count, on a board that reads them (``own_counts.on``).
    own_use: Use | None = None


# ── the record facts ───────────────────────────────────────────────────────────


def _record_facts(tree: ConceptTree, root: object, node: object) -> dict[str, Any]:
    """An instruction's record facts (``links.terms``' views, as they are), on the
    controller's share. A link with no record raises, as every family's does. An
    instruction both arms of its condition give (``reads.done_either_way``) waits on no
    such condition and sits in no such branch."""
    found = terms.site(tree, node)
    if found is None:
        msg = f"{tree.name}: an enter link with no terms record"
        raise LookupError(msg)
    rec = terms.resolved(found.record, "you")
    site = found if rec is found.record else dataclasses.replace(found, record=rec)
    branch = legacy.branches(site)
    waits, own = terms.conditional(site), terms.own_condition(site)
    if done_either_way(root, node) and len(terms.open_conditions(site)) == 1:
        waits, own, branch = terms.after_is_condition(site), False, branch[:-1]
    return {
        "conditional": waits,
        "own_condition": own,
        "branch": branch,
        "cast_elsewhere": terms.cast_elsewhere(site),
        "optional": terms.optional(site),
        "opponent_decides": terms.decided(site),
        "sacrifices": terms.creatures_given(site),
        "spends": terms.supplies_given(site),
        "counter_uses": terms.counters_given(site),
    }


# ── the walk ───────────────────────────────────────────────────────────────────


@dataclass
class _Read:
    tree: ConceptTree
    unit: AbilityUnit
    root: object
    way: _Way
    mode: int | None
    #: The trigger the root is the ``execute`` of, else ``None``.
    trigger: object = None
    #: Whether the root is an ability the card hands out: its "this" is the
    #: holder, not the card (CR 113.1a).
    granted: bool = False


@dataclass(frozen=True)
class _Found:
    """The card a put moves, as the tree names it."""

    named_by: str
    zones: tuple[str, ...]
    filt: object = None
    targeted: bool = False
    #: The finder's count field, for a put of what it found.
    finder: object = None
    #: Whether the put returns what the same ability took off the battlefield (a
    #: blink: the leave family's ``back``) or what a leave trigger returns.
    blink: bool = False
    #: Whether the put moves what an earlier instruction of the ability already
    #: put onto the battlefield (one put, written twice).
    again: bool = False


def _lands_only(types: tuple[str, ...]) -> bool:
    """Whether the card put can only be a land: the mana family's land put
    (``mana._land_put`` reads a move whose filter's core types are exactly
    ``Land``), never this family's."""
    return set(types) - {"Card"} == {"Land"}


def _finder_zones(node: object) -> tuple[str, ...]:
    """The zones a finder finds its card in (:data:`_FINDERS`)."""
    tag = tag_of(node) or ""
    if tag == "SearchLibrary":
        zones = [z for z in list_field(node, "source_zones") if isinstance(z, str)]
        return tuple(zones) or ("Library",)
    if tag in ("ChangeZone", "ChangeZoneAll"):
        dest = getattr(node, "destination", None)
        return (dest,) if isinstance(dest, str) else ()
    if tag == "ChooseFromZone":
        zone = getattr(node, "zone", None)
        return (zone,) if isinstance(zone, str) else ()
    if _FINDERS.get(tag):
        return (_FINDERS[tag],)
    return filter_named_zones(_finder_filter(node))


def _in_its_place(tree: ConceptTree, move: object, put: object) -> bool:
    """Whether ``put`` happens in the place of ``move`` ("Return target creature card
    from your graveyard to your hand. If ..., return it to the battlefield instead"):
    the replaced move never happens (CR 614.6), so the card is still where it was."""
    sites = [terms.site(tree, node) for node in (move, put)]
    first, second = (legacy.branches(s) if s else () for s in sites)
    return any(one.kind == "instead" for one in second) and other_arm(first, second)


def _of_the_set_aside(node: object) -> bool:
    """Whether a step only sorts the cards an earlier instruction set aside: another
    player's choice among them, or the put of the chosen ones ("An opponent chooses
    two of those cards. Put the chosen cards into your graveyard and the rest onto
    the battlefield tapped" — Elemental Teachings: its search's land cards)."""
    tag = tag_of(node)
    if tag == "ChooseFromZone":
        return getattr(node, "zone", None) == "Exile" and _finder_filter(node) is None
    return tag == "ChangeZone" and tag_of(getattr(node, "target", None)) == "Any"


def _finder_filter(node: object) -> object:
    for name in ("filter", "target"):
        filt = getattr(node, name, None)
        if filt not in (None, MISSING):
            return filt
    return None


def _off_the_battlefield(node: object) -> bool:
    """Whether an earlier move took a permanent off the battlefield (a blink's
    first half: its origin is the battlefield or names none, and its filter names
    no other zone)."""
    if tag_of(node) not in ("ChangeZone", "ChangeZoneAll"):
        return False
    origin = getattr(node, "origin", None)
    if origin not in (None, "Battlefield"):
        return False
    return (
        not filter_named_zones(_finder_filter(node))
        and tag_of(_finder_filter(node)) not in _BACK_REFS
    )


def _found(read: _Read, steps: list[_Step], at: int, node: TypedMirrorNode) -> _Found:
    """The card a put moves and the zones it comes from."""
    tag = tag_of(node)
    field = "filter" if tag in ("Dig", "RevealUntil", "Seek") else "target"
    filt = getattr(node, field, None)
    ftag = tag_of(filt)
    if tag in ("Dig", "RevealUntil", "Seek"):
        return _Found("found", _finder_zones(node), filt, finder=node)
    if ftag == "SelfRef":
        if read.granted:
            # "this creature" of a handed-out ability is its holder: what the
            # granting static names
            return _Found(
                "holder", _self_zones(read, steps, at, node), _holder_filter(read)
            )
        if any(_exiles_itself(s.node) for s in steps[:at]):
            # "Exile this creature. Return it to the battlefield …" (a
            # self-blink: the leave family's ``back``)
            return _Found("self", (), blink=True)
        return _Found("self", _self_zones(read, steps, at, node), filt)
    if ftag == "ExiledBySource":
        return _Found("linked", ("Exile",), filt)
    if tag_of(filt) == "And" and any(
        tag_of(f) == "ExiledBySource" for f in list_field(filt, "filters")
    ):
        return _Found("linked", ("Exile",), filt)
    origins = zone_change_origins(node, read.root)
    if (dead := of_the_destroyed(filt)) is not None:
        # "return a creature card put into a graveyard this way" (Necromantic
        # Selection): chosen as it resolves, no instruction before it found it
        return _Found("all" if tag == "ChangeZoneAll" else "chosen", origins, dead)
    if ftag not in _BACK_REFS and ftag not in ("TriggeringSource", "EventTarget"):
        targeted = effect_targets(read.root, node, read.unit)
        if tag == "ChangeZoneAll":
            return _Found("all", origins, filt)
        return _Found("target" if targeted else "chosen", origins, filt, targeted)
    if ftag in ("TriggeringSource", "EventTarget") and read.trigger is not None:
        dest = getattr(read.trigger, "destination", None)
        zones = origins or ((dest,) if isinstance(dest, str) else ())
        return _Found("trigger", zones, getattr(read.trigger, "valid_card", None))
    if step_delayed(steps, at):
        zones = _delayed_zones(steps, at)
        if zones:
            # "When target creature dies this turn, return that card to the
            # battlefield" (a delayed trigger on its leaving)
            return _Found("trigger", zones, None)
    for earlier in reversed(steps[:at]):
        etag = tag_of(earlier.node) or ""
        if etag not in _FINDERS:
            continue
        if ftag == "Any" and _of_the_set_aside(earlier.node):
            continue  # "the rest": of the cards an instruction before it found
        if _off_the_battlefield(earlier.node):
            return _Found("found", (), blink=True)
        if (
            etag in ("Dig", "RevealUntil", "Seek")
            and getattr(earlier.node, EFFECT_READS[etag], None) == "Battlefield"
            and ftag in ("TrackedSet", "TrackedSetFiltered")
        ):
            # "put any number of permanent cards … onto the battlefield. Then put
            # all cards revealed this way that weren't put onto the battlefield
            # …": the dig's own put, typed again (Genesis Wave)
            return _Found("found", (), again=True)
        efilt = _finder_filter(earlier.node)
        targeted = etag == "TargetOnly" and effect_targets(
            read.root, earlier.node, read.unit
        )
        zones = origins or (
            zone_change_origins(earlier.node, read.root)
            if _in_its_place(read.tree, earlier.node, node)
            else _finder_zones(earlier.node)
        )
        return _Found("found", zones, efilt, targeted, finder=earlier.node)
    if (
        read.unit.origin == "replacement"
        and tag_of(getattr(read.unit.node, "valid_card", None)) == "SelfRef"
    ):
        # "If … causes you to discard this card, put it onto the battlefield
        # instead" (Obstinate Baloth): the card itself, from the hand it is
        # discarded from (CR 701.9a)
        event = getattr(read.unit.node, "event", None)
        zones = ("Hand",) if event == "Discard" else origins
        return _Found("self", zones, None)
    went = getattr(read.trigger, "destination", None)
    if ftag == "ParentTarget" and went in _FROM_ZONES:
        # "Whenever one or more land cards are put into your graveyard from your
        # library, put them onto the battlefield" (Hedge Shredder), "When this creature
        # dies, ... return it" at the next end step: what the trigger watched
        watched = getattr(read.trigger, "valid_card", None)
        if tag_of(watched) == "SelfRef":
            return _Found("self", origins or (went,), watched)
        if _lands_only(filter_core_types(watched)):
            return _Found("trigger", origins or (went,), watched)
    return _Found("unread", origins, filt)


def step_delayed(steps: list[_Step], at: int) -> bool:
    return steps[at].delayed


#: A delayed trigger's condition on an object's leaving -> the zone it went to.
_DELAYED_ZONES: dict[str, str] = {"WhenDies": "Graveyard"}


def _delayed_zones(steps: list[_Step], at: int) -> tuple[str, ...]:
    """The zone a delayed trigger's watched object went to ("When target
    creature dies this turn": a graveyard, CR 700.4), from the nearest
    ``CreateDelayedTrigger`` before the put."""
    for earlier in reversed(steps[:at]):
        if tag_of(earlier.node) == "CreateDelayedTrigger":
            zone = _DELAYED_ZONES.get(
                tag_of(getattr(earlier.node, "condition", None)) or ""
            )
            return (zone,) if zone else ()
    return ()


def _exiles_itself(node: object) -> bool:
    """Whether an instruction exiles the card itself from the battlefield."""
    return (
        tag_of(node) in ("ChangeZone", "ChangeZoneAll")
        and getattr(node, "destination", None) == "Exile"
        and getattr(node, "origin", None) in (None, "Battlefield")
        and tag_of(getattr(node, "target", None)) == "SelfRef"
    )


def _self_zones(
    read: _Read, steps: list[_Step], at: int, node: TypedMirrorNode
) -> tuple[str, ...]:
    """Where the card itself comes from: the move's own origin, else the zone
    its ability works from (a trigger in the graveyard: ``trigger_zones``; an
    activation there: ``activation_zone``), else the zone a trigger on its own
    leaving put it in ("When this creature dies, return it to the
    battlefield")."""
    origins = zone_change_origins(node, read.root)
    if origins:
        return origins
    unit = read.unit.node
    zones = [z for z in list_field(unit, "trigger_zones") if z != "Battlefield"]
    activation = getattr(unit, "activation_zone", None)
    if isinstance(activation, str) and activation != "Battlefield":
        zones.append(activation)
    # "Activate only if this card is in your graveyard" (Loathsome Troll)
    zones += [
        zone
        for rule in list_field(unit, "activation_restrictions")
        if tag_of(inner := getattr(getattr(rule, "data", None), "inner", None))
        == "SourceInZone"
        and isinstance(zone := getattr(inner, "zone", None), str)
        and zone != "Battlefield"
    ]
    if zones:
        return tuple(zones)
    if (
        read.trigger is not None
        and tag_of(getattr(read.trigger, "valid_card", None)) == "SelfRef"
    ):
        dest = getattr(read.trigger, "destination", None)
        if isinstance(dest, str):
            return (dest,)
    return _delayed_zones(steps, at)


def _holder_filter(read: _Read) -> object:
    """What a handed-out trigger's holder is: the ``affected`` of the static
    that grants it, or, where that is an "it" (``ParentTarget``), the target of
    the ``GenericEffect`` the static sits in ("target creature … gains 'When
    this creature dies, return it …'" — Fake Your Own Death)."""
    for node in read.unit.iter_typed():
        for sdef in list_field(node, "static_abilities"):
            for mod in list_field(sdef, "modifications"):
                if getattr(mod, "trigger", None) is not read.trigger:
                    continue
                affected = getattr(sdef, "affected", None)
                if tag_of(affected) == "ParentTarget":
                    return getattr(node, "target", None)
                return affected
    for sdef in iter_static_defs(read.unit.node):
        for mod in list_field(sdef, "modifications"):
            if getattr(mod, "trigger", None) is read.trigger:
                return getattr(sdef, "affected", None)
    return None


def _exiles_from_the_battlefield(tree: ConceptTree) -> bool:
    """Whether the card exiles a permanent from the battlefield anywhere (an
    exile with no origin or the battlefield's, its filter naming no other zone;
    or a replacement exiling what would leave the battlefield): the first half
    of an until-leaves return, the leave family's. A card whose linked exile
    takes cards only from a graveyard or library ("exile target creature card
    from your graveyard … When this creature dies, put all cards exiled with it
    onto the battlefield" — Underworld Sentinel) is no such return."""
    for unit in tree.units:
        for node in unit.iter_typed():
            if tag_of(node) not in ("ChangeZone", "ChangeZoneAll"):
                continue
            if getattr(node, "destination", None) != "Exile":
                continue
            if unit.origin == "replacement" or _off_the_battlefield(node):
                return True
    return False


def _from_zone(zones: tuple[str, ...]) -> str:
    named = [_FROM_ZONES[z] for z in zones if z in _FROM_ZONES]
    return "+".join(dict.fromkeys(named)) or "unread"


#: A finder's player tags naming an opponent.
_OPPONENT_PLAYERS: frozenset[str] = frozenset({"Opponent", "TargetOpponent"})
#: A finder's player tags naming the controller.
_YOU_PLAYERS: frozenset[object] = frozenset({None, "Controller", "You"})


#: ``zone_whose`` where the graveyard's owner is not read (the coordinator's
#: G205: the fix that reads it moved the commanders' need lists, so it is a
#: scored slice of its own; until then the side is no fact).
OWNER_UNREAD = "owner_unread"


def _owner_unread(read: _Read, filt: object) -> bool:
    """Whether a graveyard filter read as any graveyard names an owner the read
    does not resolve: a player reference ("defending player's graveyard" —
    Chorale of the Void: ``DefendingPlayer``), an ``And`` some of whose arms
    name an owner (Spirit-Sister's Call's chosen card "in your graveyard"
    beside its ``ParentTarget``), or none at all on a combat damage trigger of
    yours, whose "that player's graveyard" phase v0.133.0 drops (Ink-Eyes,
    Servant of Oni; ``reads.combat_damage_hits_opponent``; Teneb, the
    Harvester's "from a graveyard" is caught too: the structure cannot tell
    them apart)."""
    owners = filter_owners(filt)
    named = [o for o in owners if o is not None]
    if named:
        return bool(set(named) - {"You", "Opponent"}) or len(named) < len(owners)
    return read.trigger is not None and combat_damage_hits_opponent(read.trigger)


def _putter(read: _Read, node: TypedMirrorNode) -> str:
    """Who puts the card where the instruction names another player as the one doing
    it (``reads.effect_doer_player``, resolved by ``reads.instruction_player``):
    ``each`` player, or ``other`` ("Exile target ... an opponent controls. That player
    may put a permanent card from their hand onto the battlefield" — Divine Gambit; the
    controller of a spell or permanent of theirs you answered); ``""`` where you do, or
    where it enters under your control whoever puts it."""
    player = effect_doer_player(node)
    if player is None or enters_under_you(node):
        return ""
    side = instruction_player(read.unit, read.root, node, player, read.tree).side
    if tag_of(player) in OBJECT_CONTROLLER_TAGS and side == "each":
        return "other"  # one player, whoever controls the object the trigger watches
    return {"you": "", "each": "each"}.get(side, "other")


def _zone_whose(read: _Read, node: TypedMirrorNode, found: _Found) -> str:
    """Whose zone the card comes from."""
    if found.named_by in ("self", "linked", "holder"):
        return "yours"
    if putter := _putter(read, node):
        return "each" if putter == "each" else "theirs"
    scope = effect_owner_player_scope(read.root, node)
    if scope == "All":
        return "each"
    if scope in OPPONENT_ACTOR_TAGS and (
        set(found.zones) <= {"Hand", "Library"}
        or "ScopedPlayer" in filter_owners(found.filt)
    ):
        # "each opponent may put a creature card from their hand onto the
        # battlefield", "Each opponent may return a creature card from their
        # graveyard": the putting player's own zone
        return "theirs"
    finder = tag_of(found.finder) or ""
    if finder == "ChooseFromZone":
        # "You may choose a creature card in your graveyard": the choice's own
        # ``zone_owner``
        owner = getattr(found.finder, "zone_owner", None)
        if owner in ("Controller", "You"):
            return "yours"
        if owner in _OPPONENT_PLAYERS:
            return "theirs"
    if _FINDERS.get(finder):
        # a search, dig, reveal, seek or mill is of its player's own zones (a
        # search's ``target_player``, the others' ``player``): the controller's
        # by default
        player = tag_of(
            getattr(found.finder, "target_player", None)
            or getattr(found.finder, "player", None)
        )
        if player in _YOU_PLAYERS:
            return "yours"
        if (
            player == "Typed"
            and filter_controller(getattr(found.finder, "target_player", None))
            == "Opponent"
        ):
            return "theirs"  # "Search target opponent's library" (Bribery)
        return "theirs" if player in _OPPONENT_PLAYERS else "any"
    hit = graveyard_recursion(node, whoever=True)
    if hit is not None and hit.whose:
        if hit.whose == "any" and _owner_unread(read, hit.filter):
            # a chosen card "in your graveyard" is yours; "that player's" and
            # "defending player's" graveyard an opponent's (CR 506.2, 510.1b), as is
            # one phase leaves unnamed on your combat damage: LOW for "a graveyard"
            owned = set(filter_owners(hit.filter)) - {None}
            if owned <= {"DefendingPlayer", "TriggeringPlayer", "ScopedPlayer"}:
                return "theirs"
            return "yours" if owned == {"You"} else OWNER_UNREAD
        return hit.whose
    if found.named_by == "trigger" and read.trigger is read.unit.node:
        # the card a trigger watched, by the shared read of the trigger's player
        # ("Whenever an opponent sacrifices a nonland permanent …, you may put
        # that card from a graveyard onto the battlefield")
        side = triggering_actor_side(read.unit)
        if side in ("you", "opponents"):
            return "yours" if side == "you" else "theirs"
    controller = filter_controller(found.filt)
    if controller == "Opponent":
        return "theirs"
    if controller in ("You", "ScopedPlayer"):
        return "yours" if controller == "You" else "each"
    # a hand, a library or the command zone is searched or played from by its
    # owner, the controller here; a graveyard or exile named by no player is any
    if set(found.zones) <= {"Hand", "Library", "Command"} and found.zones:
        return "yours"
    return "any"


def _under(read: _Read, node: TypedMirrorNode, found: _Found) -> str:
    """Whose control it enters under (CR 110.2a: that of the player told to put
    it)."""
    if putter := _putter(read, node):
        return putter
    scope = effect_owner_player_scope(read.root, node)
    if scope == "All" and getattr(node, "enters_under", None) != "You":
        return "each"
    if (
        tag_of(found.finder) == "SearchLibrary"
        and getattr(node, "enters_under", None) != "You"
        and tag_of(getattr(found.finder, "target_player", None)) not in (_YOU_PLAYERS)
    ):
        # "That player may search their library for … and put it onto the
        # battlefield": the searching player puts it (CR 110.2a)
        return "other"
    if puts_under_your_control(node, actor=scope):
        if getattr(node, "enters_under", None) == "Owner" and found.named_by not in (
            "self",
            "linked",
        ):
            return "other"
        return "you"
    return "other"


#: :attr:`EnterLink.count` of "for each player, choose up to one target creature card
#: in that player's graveyard": one card from each player's zone (CR 601.2c: the
#: targets are chosen as the text says; two players, two cards at most).
ONE_EACH = "one_each"


def _from_each_player(finder: object) -> bool:
    """Whether ``finder`` chooses one card out of each player's zone ("For each
    player, choose a creature card in that player's graveyard" — Ghouls' Night Out)."""
    owner = getattr(finder, "zone_owner", None)
    return (
        tag_of(finder) == "ChooseFromZone"
        and isinstance(owner, MirrorVariant)
        and (owner.key, owner.inner) == ("Each", "AllPlayers")
        and getattr(finder, "count", None) == 1
    )


def _count(read: _Read, node: TypedMirrorNode, found: _Found) -> tuple[str, int | None]:
    """How many it puts, and the most for "up to N": the put's own
    ``multi_target`` or that of the target choice that found its cards ("Choose
    up to two target permanent cards … Return them": its ``max``), also where a
    ``ChangeZoneAll`` puts "those cards"; never an earlier move's (a put "instead
    of putting it into your hand" moves one of the cards that move took)."""
    tag = tag_of(node)
    if tag in ("Dig", "RevealUntil"):
        return "kept", None
    multi = effect_wrapper_field(read.root, node, "multi_target")
    if multi is None and tag_of(found.finder) == "TargetOnly":
        multi = effect_wrapper_field(read.root, found.finder, "multi_target")
    if tag == "ChangeZoneAll" and multi is None:
        return ONE_EACH if _from_each_player(found.finder) else "all", None
    if multi is not None:
        bound = getattr(multi, "max", None)
        most = getattr(bound, "value", None)
        if isinstance(most, int):
            return "up_to", most
        return ONE_EACH if counts_every_player(bound) else "any_number", None
    if getattr(node, "up_to", None) is True:
        return "up_to", None
    picked = found.finder if tag_of(found.finder) == "ChooseFromZone" else None
    if int(getattr(picked, "count", 0) or 0) >= SEARCH_COUNT_CAP:
        # "Return any number of permanent cards (...) from your graveyard" (Eerie
        # Ultimatum: phase v0.148.0 writes the choice before the move)
        return "any_number", None
    sought = found.finder if tag_of(found.finder) == "SearchLibrary" else None
    most = fixed_count(getattr(sought, "count", None))
    split = getattr(sought, "split", None)
    if sought is not None and most != 1 and split in (None, MISSING):
        # "search your library for up to two creature cards, put those cards onto the
        # battlefield" (Defense of the Heart): the search says how many
        any_number = most is None or most >= SEARCH_COUNT_CAP
        return ("any_number", None) if any_number else ("up_to", most)
    return "one", None


class _Later(NamedTuple):
    grants: tuple[str, ...]
    lasts: str
    leaves_with_it: str
    exiled_if_it_leaves: bool
    animated: bool = False
    noncreature: bool = False
    face_up: bool = False


#: The names a later instruction calls the card a put moved by: what the put
#: took, or the card itself where it put itself.
_IT: frozenset[str] = frozenset({"ParentTarget", "TrackedSet"})


def _names_it(filt: object, *, itself: bool) -> bool:
    tag = tag_of(filt)
    return tag in _IT or (itself and tag == "SelfRef")


def _later_on_it(steps: list[_Step], at: int, *, itself: bool) -> _Later:
    """What the same ability does to the card it put after putting it: the
    keywords it gives it (a ``GenericEffect`` on it: haste, decayed), a delayed
    sacrifice or exile at the beginning of a next step (:attr:`EnterLink.lasts`),
    one when the putting card leaves the battlefield
    (:attr:`EnterLink.leaves_with_it`), a replacement exiling it if it would
    leave (:attr:`EnterLink.exiled_if_it_leaves`)."""
    grants: list[str] = []
    lasts = leaves = ""
    exiled = animated = noncreature = False
    condition = ""
    for step in steps[at + 1 :]:
        node = step.node
        tag = tag_of(node) or ""
        if tag == "CreateDelayedTrigger":
            condition = tag_of(getattr(node, "condition", None)) or ""
        elif tag == "GenericEffect":
            for sdef in list_field(node, "static_abilities"):
                affected = getattr(sdef, "affected", None)
                named = _names_it(affected, itself=itself)
                # "It's a land named Moon", "It's a Treasure artifact ... and it
                # loses all other card types": the types are set, with no creature
                noncreature = noncreature or (
                    (named or tag_of(affected) == "TriggeringSource")
                    and any(
                        tag_of(m) == "SetCardTypes"
                        and "Creature" not in list_field(m, "core_types")
                        for m in list_field(sdef, "modifications")
                    )
                )
                if not named:
                    continue
                mods = list_field(sdef, "modifications")
                # a type given with a size: "if it's a Vehicle, it becomes an
                # artifact creature" keeps no condition in the tree, and no size
                animated = animated or (
                    getattr(sdef, "condition", None) is None
                    and any(getattr(m, "core_type", None) == "Creature" for m in mods)
                    and any(tag_of(m) == "SetPower" for m in mods)
                )
                for mod in mods:
                    # a granted "at the beginning of your end step, sacrifice it"
                    if _sacrificed_at_a_step(mod):
                        lasts = lasts or "Sacrifice"
                    keyword = getattr(mod, "keyword", None)
                    if tag_of(mod) == "AddKeyword" and isinstance(keyword, str):
                        grants.append(keyword)
        elif tag == "ReturnAsAura":  # "It's an Aura enchantment": CR 205.1a
            noncreature = True
        elif tag == "Animate":
            noncreature = noncreature or "Creature" in list_field(node, "remove_types")
        elif tag == "AddTargetReplacement" and _names_it(
            getattr(node, "target", None), itself=itself
        ):
            moved = getattr(getattr(node, "replacement", None), "execute", None)
            exiled = exiled or (
                getattr(getattr(moved, "effect", None), "destination", None) == "Exile"
            )
        elif (
            step.delayed
            and tag in ("Sacrifice", "ChangeZone", "Bounce")
            and _names_it(getattr(node, "target", None), itself=itself)
        ):
            if condition.startswith(_NEXT_STEP):
                lasts = lasts or tag
            elif condition.startswith(_LEAVES_PLAY):
                leaves = leaves or tag
    return _Later(
        tuple(dict.fromkeys(grants)),
        lasts,
        leaves,
        exiled,
        animated,
        noncreature,
        any(tag_of(s.node) == "TurnFaceUp" for s in steps[at + 1 :]),
    )


def _sacrificed_at_a_step(mod: object) -> bool:
    """A granted trigger that sacrifices its own permanent at a step."""
    trigger = getattr(mod, "trigger", None)
    effect = getattr(getattr(trigger, "execute", None), "effect", None)
    return (
        tag_of(mod) == "GrantTrigger"
        and getattr(trigger, "mode", None) == "Phase"
        and tag_of(effect) == "Sacrifice"
        and tag_of(getattr(effect, "target", None)) == "SelfRef"
    )


def _pays(steps: list[_Step]) -> int:
    """The mana the payments among the instructions ask."""
    paid = (s.node for s in steps if tag_of(s.node) == "PayCost")
    return sum(ability_cost(getattr(n, "cost", None)).mana for n in paid)


def _gives_up(unit: AbilityUnit) -> bool:
    cost = getattr(unit.node, "cost", None)
    return any(tag_of(n) in ("Discard", "Sacrifice") for n in iter_cost_leaves(cost))


def _nobody_counts(unit: AbilityUnit) -> bool:
    cost = getattr(unit.node, "cost", None)
    if any(
        tag_of(n) == "Sacrifice"
        and getattr(n, "count", 1) > 1
        and filter_subtypes(getattr(n, "target", None))
        for n in iter_cost_leaves(cost)
    ):
        return True
    condition = getattr(unit.node, "condition", None)
    if tag_of(condition) != "QuantityComparison":
        return False
    qty = getattr(getattr(condition, "lhs", None), "qty", None)
    return (
        tag_of(qty) == "SacrificedThisTurn"
        and getattr(getattr(condition, "rhs", None), "value", 1) > 1
    )


def _returns_as(tree: ConceptTree, node: object, later: _Later) -> str:
    if later.noncreature:
        return "noncreature"
    hidden = getattr(node, "face_down_profile", None)
    if hidden is not None and hidden is not MISSING:
        if getattr(hidden, "body", None) == "Noncreature":
            return "noncreature"
        return "" if later.face_up else "face down"
    turned = getattr(node, "enter_transformed", None) is True
    return "other face" if turned and "Craft" not in tree.card_keywords else ""


#: A delayed trigger's condition at the beginning of a next step ("at the
#: beginning of the next end step"), and on the card's leaving the battlefield.
_NEXT_STEP = "AtNextPhase"
_LEAVES_PLAY = "WhenLeavesPlay"


#: The type of "a permanent card": any a permanent has (CR 110.4a).
PERMANENT = "Permanent"


def _types(read: _Read, node: TypedMirrorNode, found: _Found) -> tuple[str, ...]:
    if found.named_by == "self":
        return tuple(read.tree.card_types)
    if found.named_by == "holder":
        types = filter_core_types(found.filt)
        return tuple(dict.fromkeys(t for t in types if t not in ("Card", "Permanent")))
    types = recursion_card_types(read.tree, node, found.filt, read.unit)
    named = tuple(dict.fromkeys(t for t in types if t not in ("Card", "Permanent")))
    if found.named_by == "found":
        # "reveal the top card of your library. If it's a land card, put it ...", and
        # of "a creature or land card" found, the land alone (Archdruid's Charm)
        asked = revealed_card_types(effect_owner_condition(read.root, node))
        if asked and (not named or set(asked) <= set(named)):
            return asked
    own = getattr(node, "target", None)
    if found.named_by == "found" or not named:
        # "put all land cards revealed this way ..." (Zimone's Experiment), "one land
        # card discarded this way" (Mind Roots)
        kept = filter_core_types(getattr(own, "filter", None))
        if kept and tag_of(own) == "TrackedSetFiltered":
            return tuple(kept)
    if named:
        return named
    # "a permanent card", with no type of its own that rules a creature out
    whole = "Permanent" in list_field(found.filt, "type_filters")
    out = {"Creature", "Land"} <= set(filter_non_types(found.filt))
    return (PERMANENT,) if whole and not out else ()


#: The body phase gives a card put face down that is no creature there.
_NO_BODY = "Noncreature"


def _is_creature(read: _Read, node: TypedMirrorNode, found: _Found) -> bool:
    """Whether the card put can be a creature: the leave family's read of a put
    (``deaths._made_by``) where it reads this one, else the shared
    ``reads.filter_can_name_creature``."""
    if getattr(getattr(node, "face_down_profile", None), "body", None) == _NO_BODY:
        # "return it to the battlefield face down … It's a Forest land. (It has no other
        # types or abilities.)" (Yedora, Grave Gardener)
        return False
    if found.named_by == "self":
        return read.tree.is_type("Creature")
    if found.named_by == "holder":
        return filter_can_name_creature(found.filt, self_is_creature=False) is True
    dead = of_the_destroyed(getattr(node, "target", None))
    made = _made_by(read.tree, node, unit=read.unit) if dead is None else None
    if made is not None and not made.tokens:
        return made.creature
    return filter_can_name_creature(found.filt, self_is_creature=False) is not False


def _narrowed(read: _Read, node: TypedMirrorNode, found: _Found) -> tuple[str, ...]:
    """What else the put asks of the card it moves: its filter's narrowing and
    a rule over its targets together (``reads.effect_target_constraints``:
    "total mana value 4 or less" — Lively Dirge, ``TotalManaValue:LE:4``)."""
    together = (_narrowing_token(c) for c in effect_target_constraints(read.root, node))
    asked = set(_narrowing(found.filt))
    arms = [set(_narrowing(arm)) - asked for arm in or_arms(found.filt)]
    if asked == {"InAnyZone"} and len(arms) > 1 and all(len(arm) == 1 for arm in arms):
        # "an Aura or Equipment card from your hand or graveyard" (Danitha): each arm
        # names the zones, and one kind of its own
        asked.add(f"Either:{'|'.join(sorted(arm.pop() for arm in arms))}")
    return tuple(sorted({*asked, *together}))


def _own_bound(read: _Read, found: _Found) -> int | None:
    """:attr:`EnterLink.own_bound`: the printed power of the card where a mana value
    bound on what it puts reads its own power (phase's ``Cmc LE Power{Source}``)."""
    for arm in or_arms(found.filt):
        for prop in list_field(arm, "properties"):
            counted = getattr(getattr(prop, "value", None), "qty", None)
            if (
                (tag_of(prop), getattr(prop, "comparator", "")) == ("Cmc", "LE")
                and tag_of(counted) == "Power"
                and tag_of(getattr(counted, "scope", None)) == "Source"
            ):
                return read.tree.power
            if (
                (tag_of(prop), getattr(prop, "comparator", ""))
                == ("PtComparison", "LE")
                and getattr(prop, "stat", None) == tag_of(counted) == "Power"
                and tag_of(getattr(read.trigger, "valid_card", None)) == "SelfRef"
            ):
                # "When this creature dies, return another ... with equal or lesser
                # power" (Body Launderer): the card its own trigger watches
                return read.tree.power
    return None


def _conditions(read: _Read, steps: list[_Step], at: int) -> tuple[object, ...]:
    """The conditions a put stands under: its trigger's, and the instruction's own."""
    own = effect_wrapper_field(read.root, steps[at].node, "condition")
    return tuple(
        c for c in (getattr(read.trigger, "condition", None), own) if tag_of(c)
    )


_SADDLED = "IsSaddled"


def _own_name(read: _Read, found: _Found) -> bool:
    """:attr:`EnterLink.own_name`: every arm of the filter names this card."""
    return asks_own_name(found.filt, read.tree.name)


def _role(later: list[_Step]) -> tuple[int, int]:
    """:attr:`EnterLink.role` and :attr:`EnterLink.role_later`: of a Role a later
    instruction creates attached to it."""
    for step in later:
        row = rule_tokens().get(str(getattr(step.node, "name", "") or ""))
        if (
            row is not None
            and tag_of(step.node) == "Token"
            and tag_of(getattr(step.node, "attach_to", None)) in _BACK_REFS
            and row.get("power") == row.get("toughness")
        ):
            return int(row.get("power") or 0), int(row.get("turns_later") or 0)
    return 0, 0


def _names(read: _Read, found: _Found) -> int:
    """:attr:`EnterLink.names`: the arms of the filter that name another card."""
    if _own_name(read, found):
        return 0
    return sum(
        any(tag_of(prop) == "Named" for prop in list_field(arm, "properties"))
        for arm in or_arms(found.filt)
    )


def _own_blink(read: _Read, node: TypedMirrorNode) -> bool:
    """:attr:`EnterLink.own_blink`: the put names "it", and what its ability exiled is
    the card itself, by name or as the subject of its own trigger ("Whenever Jecht deals
    combat damage to a player, you may exile it, then return it")."""
    if (
        read.trigger is None  # a spell that exiles itself is no blink
        or tag_of(getattr(node, "target", None)) not in _BACK_REFS
    ):
        return False
    subjects = {
        tag_of(getattr(read.trigger, field, None))
        for field in ("valid_card", "valid_source")
    }
    own = {"SelfRef", *(("ParentTarget",) if "SelfRef" in subjects else ())}
    exiled = [
        tag_of(getattr(one, "target", None))
        for one in read.unit.iter_typed()
        if tag_of(one) == "ChangeZone" and getattr(one, "destination", None) == "Exile"
    ]
    return bool(exiled) and set(exiled) <= own


def _ends_a_chapters_exile(read: _Read, node: TypedMirrorNode) -> bool:
    """Whether a Saga's chapter puts back what an earlier chapter exiled from the
    battlefield ("Return the exiled card to the battlefield": The Princess Takes
    Flight): the leave family reads that creature away until this chapter."""
    mine = chapter_number(read.unit.node)
    return (
        bool(mine)
        and tag_of(getattr(node, "target", None)) in _BACK_REFS
        and any(
            (away := _chapters_away(read.tree, unit))
            and chapter_number(unit.node) + away == mine
            for unit in read.tree.units
        )
    )


def _beside(found: _Found) -> tuple[str, ...]:
    """:attr:`EnterLink.beside`: the arms of the filter that name one subtype alone
    ("creature or Vehicle card"), beside an arm that names card types."""
    arms = or_arms(found.filt)
    alone = [arm for arm in arms if not filter_core_types(arm)]
    kinds = [tuple(filter_subtypes(arm)) for arm in alone]
    if len(alone) == len(arms) or any(len(kind) != 1 for kind in kinds):
        return ()
    return tuple(f"Subtype:{kind[0]}" for kind in kinds)


def _keeps(node: object) -> int:
    """How many cards of a look it may take, 0 for any number (phase writes the greatest
    number it holds); one where the text bounds their mana values together ("any number
    of nonland permanent cards with total mana value 4 or less": Ao, the Dawn Sky), LOW
    where two small ones fit."""
    if tag_of(getattr(node, "constraint", None)) == "TotalManaValue":
        return 1
    most, looks = getattr(node, "keep_count", None), getattr(node, "count", None)
    if not isinstance(most, int) or most > (_fixed_count(looks) or SEARCH_COUNT_CAP):
        return 0
    return most


def _is_x(count: object) -> bool:
    """Whether a count is the X the card's cost asks."""
    qty = getattr(count, "qty", None)
    return tag_of(qty) == "Variable" and getattr(qty, "name", None) == "X"


def _link(read: _Read, steps: list[_Step], at: int) -> EnterLink | None:
    step = steps[at]
    node = step.node
    tag = tag_of(node) or ""
    if getattr(node, EFFECT_READS[tag], None) != "Battlefield":
        return None
    found = _found(read, steps, at, node)
    if (
        found.blink
        or found.again
        or any(z in ("Battlefield", "Stack") for z in found.zones)
    ):
        return None
    if (
        read.trigger is not None
        and read.unit.trigger_event in SELF_LEAVE_EVENTS
        and found.named_by == "linked"
        and _exiles_from_the_battlefield(read.tree)
    ):
        # "When this leaves the battlefield, return the exiled card" (an exile
        # of a permanent until the card leaves): the leave family's ``back``
        return None
    if found.named_by == "unread" and _ends_a_chapters_exile(read, node):
        return None
    types = _types(read, node, found)
    raw = (
        tuple(read.tree.card_types)
        if found.named_by == "self"
        else (filter_core_types(found.filt) or types)
    )
    if _lands_only(raw) or (not raw and moved_a_land(read.root, node)):
        # "land and/or legendary permanent cards" (a ``Permanent`` arm) is no
        # land-only put: the core types as the mana family reads them
        return None
    later = _later_on_it(steps, at, itself=found.named_by == "self")
    put_here = read.granted or found.named_by != "self"
    role, role_later = _role(steps[at + 1 :]) if put_here else (0, 0)
    count, amount = _count(read, node, found)
    held = [
        c
        for c in list_field(node, "enter_with_counters")
        if isinstance(c, (list, tuple)) and c
    ]
    counters = tuple(str(c[0]) for c in held)
    counter_amounts = tuple(_fixed_count(c[1]) or 0 for c in held if len(c) > 1)
    repeatable = (
        read.way.repeatable
        and not step.delayed
        and not terms.ends_its_card_at(read.tree, node)
        and id(node) not in once_with_its_removal(read.unit)
    )
    return EnterLink(
        card=read.tree.name,
        rule=RULE,
        verb=tag,
        from_zone=_from_zone(found.zones),
        zone_whose=_zone_whose(read, node, found),
        under=_under(read, node, found),
        each_opponent=effect_owner_player_scope(read.root, node) in OPPONENT_ACTOR_TAGS,
        itself=found.named_by == "self",
        types=types,
        # "put a creature card from among them onto the battlefield": the leave family
        # knows no object there, the types it names do; so do those one is chosen by out
        # of each player's graveyard (Breach the Multiverse: "a creature or
        # planeswalker card")
        creature=_is_creature(read, node, found)
        or (
            found.named_by == "found"
            and "Creature" in types
            and (
                _zone_whose(read, node, found) == "yours"
                or set(found.zones) == {"Library"}
                or _from_each_player(found.finder)
            )
        ),
        narrowed=() if found.named_by == "self" else _narrowed(read, node, found),
        own_bound=_own_bound(read, found),
        **asked_puts.facts(found.filt, _conditions(read, steps, at)),
        own_name=_own_name(read, found),
        comes_again=found.named_by == "self"
        and any(tag_of(c[1]) == "ClampMin" for c in held if len(c) > 1),
        # a Role an ability of the card's own makes is the boosts family's, unless the
        # creature it goes on is the card put here ("Return target creature card ...
        # Create a Young Hero Role token attached to it")
        role=role,
        role_later=role_later,
        names=_names(read, found),
        namesakes=sum(
            namesakes_given(leaf, read.tree.name)
            for leaf in iter_cost_leaves(getattr(read.unit.node, "cost", None))
        ),
        own_blink=found.named_by in ("unread", "found") and _own_blink(read, node),
        class_level=int(
            getattr(getattr(read.trigger, "constraint", None), "level", None) or 0
        ),
        looks=(_fixed_count(getattr(node, "count", None)) or 0) if tag == "Dig" else 0,
        looks_x=tag == "Dig" and _is_x(getattr(node, "count", None)),
        keeps=_keeps(node) if tag == "Dig" else 0,
        beside=_beside(found) if types else (),
        saddled=_SADDLED
        in filter_predicates(getattr(read.trigger, "valid_card", None)),
        count=count,
        amount=amount,
        named_by=found.named_by,
        targeted=found.targeted,
        tapped=getattr(node, "enter_tapped", None) is True,
        attacking=getattr(node, "enters_attacking", None) is True,
        transformed=getattr(node, "enter_transformed", None) is True,
        animated=later.animated and not _is_creature(read, node, found),
        counters=counters,
        counter_amounts=counter_amounts,
        gives_up=_gives_up(read.unit),
        nobody_counts=_nobody_counts(read.unit),
        pays=_pays(steps),
        returns_as=_returns_as(read.tree, node, later)
        if found.named_by in ("self", "trigger")
        else "",
        grants=later.grants,
        lasts=later.lasts,
        leaves_with_it=later.leaves_with_it,
        exiled_if_it_leaves=later.exiled_if_it_leaves,
        with_effects=tuple(tag_of(s.node) or "" for s in steps if s is not step),
        delivery="delayed" if step.delayed else read.way.delivery,
        repeatable=repeatable,
        mode=step.mode if step.mode is not None else read.mode,
        option=offered(read.tree, node),
        **_record_facts(read.tree, read.root, node),
    )


def _priced_in_energy(steps: list[_Step], at: int, link: EnterLink) -> EnterLink:
    """``link``, bounded by the energy its own ability gives where it asks as much
    energy as the card's mana value ("You get {E}{E}. Then you may pay an amount of {E}
    equal to that card's mana value. If you do, return it": Jolted Awake): a card of
    mana value 2 or less, the "if you do" met by it (LOW: other energy unread)."""
    before = [step.node for step in steps[:at]]
    costs = [getattr(n, "cost", None) for n in before if tag_of(n) == "PayCost"]
    asked = [
        tag_of(getattr(getattr(cost, "amount", None), "qty", None))
        for cost in costs
        if tag_of(cost) == "PayEnergy"
    ]
    if asked != ["ObjectManaValue"]:
        return link
    given = [getattr(n, "amount", None) for n in before if tag_of(n) == "GainEnergy"]
    if not given or any(tag_of(one) != "Fixed" for one in given):
        return link
    most = sum(int(getattr(one, "value", 0)) for one in given)
    return replace(link, narrowed=(*link.narrowed, f"Cmc:LE:{most}"), conditional=False)


def _root_links(read: _Read) -> list[EnterLink]:
    steps = _steps(read.root)
    out = []
    for at, step in enumerate(steps):
        if tag_of(step.node) in EFFECT_READS:
            link = _link(read, steps, at)
            if link is not None:
                out.append(_priced_in_energy(steps, at, link))
    return out


#: The static that lets a card be cast from your graveyard (the parser's mode).
_CAST_PERMISSION = "GraveyardCastPermission"

#: The extra costs a cast from your graveyard can ask that the reading takes as
#: its price; any other cost (cards exiled, counters removed) is counted by nobody.
_GIVEN_COSTS = frozenset({"Discard", "PayLife", "Sacrifice"})


def _cast_itself(tree: ConceptTree, unit: AbilityUnit) -> EnterLink | None:
    """The card's own static "you may cast this card from your graveyard" (CR
    601.2) on a creature, as a return of itself: mana, then what its extra cost
    gives up. ``None`` for any other unit."""
    if unit.origin != "static" or not tree.is_type("Creature"):
        return None
    mode = getattr(unit.node, "mode", None)
    if not (isinstance(mode, MirrorVariant) and mode.key == _CAST_PERMISSION):
        return None
    perm = mode.inner
    if (
        tag_of(getattr(unit.node, "affected", None)) != "SelfRef"
        or str(getattr(perm, "play_mode", "")) != "Cast"
        # "cast this card from exile" is the same parsed permission
        or "Graveyard" not in list_field(unit.node, "active_zones")
    ):
        return None
    keyword = getattr(perm, "required_cast_keyword", MISSING)
    keyword = None if keyword is MISSING else keyword
    if keyword not in (None, "Blitz") or (keyword and not tree.card_curve_costs):
        return None
    extra = getattr(perm, "extra_cost", MISSING)
    given: dict[str, int] = {}
    if extra not in (None, MISSING):
        for leaf in iter_cost_leaves(getattr(extra, "cost", None)):
            kind = tag_of(leaf)
            if kind not in _GIVEN_COSTS:
                return None
            count = getattr(leaf, "count", getattr(leaf, "amount", None))
            count = getattr(count, "value", count)
            given[kind] = given.get(kind, 0) + (count if isinstance(count, int) else 1)
    if keyword:
        # what the keyword's own cost asks beside its mana ("Blitz—{2}{B}{B}, Pay 2
        # life"), written on the spell
        paid = [
            fixed_count(getattr(leaf, "amount", None)) or 0
            for one in tree.units
            for cost in one.costs
            if cost.cost_surface == "keyword"
            for leaf in iter_cost_leaves(cost.node)
            if tag_of(leaf) == "PayLife"
        ]
        given["PayLife"] = given.get("PayLife", 0) + sum(paid)
    # "if you do, it enters with a +1/+1 counter on it": one of the kind it names
    counter = getattr(perm, "enters_with_counter", None)
    counters = (counter,) if isinstance(counter, str) else ()
    return EnterLink(
        card=tree.name,
        rule="CR 601.2",
        verb=_CAST_PERMISSION,
        counters=counters,
        counter_amounts=(1,) * len(counters),
        from_zone="graveyard",
        zone_whose="yours",
        under="you",
        itself=True,
        types=("Creature",),
        creature=True,
        narrowed=(),
        count="one",
        named_by="self",
        delivery="activated",
        route="cast",
        amount_kind="fixed",
        mana_in=min(tree.card_curve_costs) if keyword else tree.cmc,
        tapped=enters_tapped_itself(tree),
        conditional=getattr(unit.node, "condition", None) is not None,
        graveyard=True,
        gives_cards=given.get("Discard", 0),
        gives_life=given.get("PayLife", 0),
        gives_permanents=given.get("Sacrifice", 0),
        asks=asked(getattr(unit.node, "condition", None)),
        one_turn=keyword == "Blitz",
    )


def _unit_links(
    tree: ConceptTree, unit: AbilityUnit, mode: int | None
) -> list[EnterLink]:
    """The links of one unit: its instructions, then the abilities it hands out
    (``life.granted_roots``, shared)."""
    if (cast_back := _cast_itself(tree, unit)) is not None:
        return [cast_back]
    way = _unit_way(tree, unit)
    if unit.kind == "BeginGame":
        # "you may begin the game with it on the battlefield" (CR 103.6a)
        way = _Way("begin_game", repeatable=False)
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
        sub = _Read(
            tree, unit, granted.root, granted.way, mode, granted.trigger, granted=True
        )
        own += [
            replace(
                link,
                mana_in=cost.mana if cost is not None else 0,
                tap=cost.tap if cost is not None else False,
                spends_itself=cost.spends_itself if cost is not None else False,
            )
            for link in _root_links(sub)
        ]
    return own


_USE_FIELDS: frozenset[str] = frozenset(USE_FACTS)


def _tree_links(tree: ConceptTree) -> tuple[EnterLink, ...]:
    """Every unit's links, each own-unit link with its unit's use facts, its
    ability key and the conservative rule's words (as the counter links)."""
    modes = spell_modes(tree)
    held = set(card_blockers(tree))
    out: list[EnterLink] = []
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
            elif late := ultimate_cost(tree, unit):
                link = replace(link, **late)  # noqa: PLW2901
            if link.named_by == "trigger" and watches_its_bearer_leave(unit, tree):
                # "when enchanted creature dies, return it": how often such an Aura
                # brings its creature back has a count of its own (``returns.json``'
                # attached), a share of the casts, never the leave rate beside it
                words.append(ATTACHED_EVENT)
                link = replace(link, rate_event="")  # noqa: PLW2901
            if link.conditional:
                words.append(legacy.A_CONDITION)
            if link.creature and bars_the_fight(static_modes(unit.node)):
                after = any(
                    str(getattr(n, "duration", "")) == "WhileControllingHost"
                    for n in unit.iter_typed()
                )
                link = replace(link, fights=False, fights_after=after)  # noqa: PLW2901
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
                    option=link.option or option_of(tree, unit, mode=link.mode),
                    cast=unit.origin == "ability" and unit.kind == "Spell",
                    from_hand=link.from_hand or "|hand:" in key,
                    unpriced=tuple(dict.fromkeys(words)),
                    itself_too=bool(link.watched)
                    and unit.trigger_event == "dies"
                    and _watches_itself(unit),
                )
            )
    return tuple(out)


def _watches_itself(unit: AbilityUnit) -> bool:
    watched = or_arms(getattr(unit.node, "valid_card", None))
    return len(watched) > 1 and any(tag_of(arm) == "SelfRef" for arm in watched)


def enter_links(tree: ConceptTree) -> tuple[EnterLink, ...]:
    """Every way one tree's text puts a card onto the battlefield without casting
    it. Walked once a tree (``reads.memo_on``)."""
    return memo_on(tree, "_xw_enter_links", _tree_links)


def _as_often(link: EnterLink) -> EnterLink:
    """``link`` of a mode one use may take more than once (``choices.Option.times``):
    up to that many cards, each time another one."""
    times = link.option.times if link.option is not None else 1
    if times == 1 or link.count != "one":
        return link
    return replace(link, count="up_to", amount=times)


def beside_the_one(link: EnterLink) -> bool:
    """Whether the link is every other card with the name of the one the line returns
    ("target creature card and all other cards with the same name as that card")."""
    return link.creature and link.narrowed == ("SameNameAsParentTarget",)


@card_read("enter_links")
def card_enter_links(card: dict) -> tuple[EnterLink, ...]:
    """:func:`enter_links` over every face's tree of ``card``; a link on a face
    the card reaches only by transforming says so (``back_face``)."""
    front = str(card.get("name") or "").split(" // ")[0]
    turned = card.get("layout") in _TURNED_LAYOUTS
    trees = trees_for(dict(card))
    # one face of a card read by itself (``faces``: the card's id, a bar, the face)
    # still arrives as its other face does
    oid, bar, _face = str(card.get("oracle_id") or "").partition("|")
    every = trees_for({**card, "oracle_id": oid}) if bar else trees
    named = str(card.get("name") or "") if bar else front
    behind = (t for t in every if t.name != named)
    back = next(behind, None) if turned or bar else None
    out: list[EnterLink] = []
    for tree in trees:
        away = turned and tree.name != front
        for link in map(_as_often, enter_links(tree)):
            if away:
                unpriced = (*link.unpriced, "it transforms first")
                out.append(
                    replace(
                        link, back_face=True, unpriced=tuple(dict.fromkeys(unpriced))
                    )
                )
            elif back is not None and link.transformed and link.itself:
                # the card arrives back face up (CR 712.11a): it is what that
                # face is; a land alone is no card this family puts
                types = tuple(back.card_types)
                if not _lands_only(types):
                    creature = back.is_type("Creature")
                    out.append(replace(link, types=types, creature=creature))
            else:
                out.append(link)
    return tuple(out)
