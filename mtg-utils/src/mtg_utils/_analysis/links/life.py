"""The life family: every way a card's own text changes a player's life total.

CR 119.3: "If an effect causes a player to gain life or lose life, that
player's life total is adjusted accordingly." CR 120.3a: "Damage dealt to a
player by a source without infect causes that player to lose that much life."
CR 119.4: "If a player pays life, the payment is subtracted from their life
total; in other words, the player loses that much life." CR 119.5: an effect
that sets a life total makes the player gain or lose "the necessary amount of
life"; CR 701.12c: when life totals are exchanged "each player gains or loses
the amount of life necessary"; CR 701.10d: to double a life total the player
"gains or loses an amount of life such that their new life total is twice its
current value".

Not life: damage from a source with infect gives poison counters (CR 120.3b,
702.90b), damage to a planeswalker or a battle removes counters (CR 120.3c,
120.3h); a player loses the game at ten poison counters (CR 104.3d) and to 21
combat damage from one commander (CR 903.10a), later families. A creature's
attack is no link here: only text that says a life change or damage to a
player is.

* :func:`life_links` — one :class:`LifeLink` per way one tree's text makes a
  player gain or lose life, deals damage to a player, pays life, or sets,
  exchanges or doubles a life total, with the facts a number would ask: who,
  how much and what it counts, how it is delivered, whether it repeats, what
  its use asks, and whether a loss and a gain of one body belong together (a
  drain, :attr:`LifeLink.pair`).
* :func:`card_life_links` — the same over every face of a card.

Nothing here rules a card in or out (ADR-0070), and nothing reads these links
yet: the views over them are ``links.labels.drains`` and
``links.labels.gains_life``. :data:`EFFECT_READS`, :data:`UNREAD_LIFE_EFFECTS`
and :data:`NO_LIFE_EFFECTS` partition phase's closed ``Effect`` enum (the
roster gate in ``test_links_life``); no row names a card.
"""

from __future__ import annotations

import dataclasses
from collections.abc import Iterator, Sequence
from dataclasses import dataclass, replace
from typing import TYPE_CHECKING, Any, cast

from mtg_utils._analysis.card_reads import card_read
from mtg_utils._analysis.links import five_colours, having, how_often, legacy, terms
from mtg_utils._analysis.links.choices import (
    Option,
    as_often,
    of_its_half,
    option_of,
    spell_modes,
)
from mtg_utils._analysis.links.deaths import (
    USE_FACTS,
    ability_blockers,
    ability_key,
    card_blockers,
    delivery_blockers,
    line_key,
    ultimate_cost,
    unit_delivery,
    unit_use_facts,
    with_its_own_death,
)
from mtg_utils._analysis.links.draws import (
    WHOSE_OF_SIDE,
    count_amount,
    holder_whose,
    object_side,
    repeated_amount,
    token_names,
)
from mtg_utils._analysis.links.how_often import Event
from mtg_utils._analysis.links.outcomes import Branch, other_arm
from mtg_utils._analysis.links.supplies import Uses, add_spends, fewer_uses
from mtg_utils._card_ir.crosswalk.reads import (
    TARGETED_PLAYER_CONTROLLERS,
    YOU_AND_OPPONENT_SCOPE,
    _iter_typed_nodes,
    ability_cost,
    after_their_offer,
    aggregate_filter,
    an_opponent_may,
    attacking_player_side,
    chapter_number,
    controller_side,
    cost_mana_asked,
    damage_recipient,
    damage_target_names_a_player,
    delayed_trigger_conditions,
    drawing_players,
    effect_child_items,
    effect_owner_player_scope,
    effect_player_reach,
    effect_reaches_permanent,
    effect_reaches_player,
    effect_target_count,
    effect_wrapper_field,
    filter_controller,
    filter_core_types,
    filter_names_creatures,
    filter_predicates,
    filter_subtypes,
    fixed_count,
    gating_wrappers,
    given_instead,
    instruction_player,
    is_made_tokens_end,
    is_self_cast_trigger,
    iter_nested_granted_bodies,
    iter_static_defs,
    iter_typed_nodes,
    life_to_enter_untapped,
    list_field,
    memo_on,
    names_a_targeted_player,
    once_with_its_removal,
    or_arms,
    plain_creatures,
    player_scope_tag,
    replacement_event_tag,
    tag_of,
    token_creator_side,
    unit_repeats,
    waits_for_a_nth_counter,
)
from mtg_utils._card_ir.mirror import EFFECT_VARIANTS
from mtg_utils._card_ir.mirror.runtime import MISSING, MirrorVariant, TypedMirrorNode
from mtg_utils._card_ir.oracle.slots import OUR_EFFECTS
from mtg_utils._card_ir.trees import trees_for
from mtg_utils.card_classify import land_drop_faces, tapped_entries

if TYPE_CHECKING:
    from mtg_utils._analysis.links.gates import Gate
    from mtg_utils._analysis.links.own_counts import Use
    from mtg_utils._card_ir.crosswalk.core import AbilityUnit, ConceptTree

#: route -> the rule it rests on (each looked up with ``rules-lookup``).
ROUTES: dict[str, str] = {
    # 119.3 above.
    "gain": "CR 119.3",
    "lose": "CR 119.3",
    # 120.3a above; "any target" can name a player (CR 115.4).
    "damage": "CR 120.3a",
    # 119.4 above: a cost of life, or one paid as an ability resolves (118.12).
    "pay": "CR 119.4",
    "set": "CR 119.5",
    # 701.12c above; a redistribution (named in 119.7 and 119.8, defined by
    # no rule) is read as an exchange.
    "exchange": "CR 701.12c",
    "double": "CR 701.10d",
}


@dataclass(frozen=True)
class TokenRow:
    """What a predefined token's own ability does to life, from its rule
    (phase's ``Token`` node names the token and carries no ability for it)."""

    rule: str
    route: str
    #: The life its ability gains or makes a player lose.
    amount: int
    #: Who: the token's controller (``yours``) or each opponent (``theirs``).
    whose: str
    #: How its ability is delivered: ``activated`` or ``triggered:<event>``.
    delivery: str
    mana_in: int = 0
    tap: bool = False


#: The predefined tokens whose own ability changes life (CR 111.10), each
#: with its defining subrule, by the name phase gives the token.
LIFE_TOKENS: dict[str, TokenRow] = {
    # 111.10b: "a colorless Food artifact token with '{2}, {T}, Sacrifice this
    # token: You gain 3 life.'"
    "Food": TokenRow(
        rule="CR 111.10b",
        route="gain",
        amount=3,
        whose="yours",
        delivery="activated",
        mana_in=2,
        tap=True,
    ),
    # 111.10q: a Wicked Role token has "When this token is put into a
    # graveyard from the battlefield, each opponent loses 1 life."
    "Wicked Role": TokenRow(
        rule="CR 111.10q",
        route="lose",
        amount=1,
        whose="theirs",
        delivery="triggered:dies",
    ),
}

#: Keyword abilities whose own rule changes life and for which phase types no
#: node (it leaves them to its engine): keyword -> (defining subrule, route).
#: 702.15b: "Damage dealt by a source with lifelink causes that source's
#: controller, or its owner if it has no controller, to gain that much life".
#: Extort (702.101a) and afflict (702.130a) phase types as triggers of the
#: card's own, read as any trigger is. Infect, toxic and poisonous give poison
#: counters (CR 120.3b, 702.164c), no life; ward's "pay N life" is another
#: player's cost (702.21a), cumulative upkeep's life is read where phase types
#: its ``unless_pay``.
KEYWORD_ROUTES: dict[str, tuple[str, str]] = {
    "Lifelink": ("CR 702.15b", "gain"),
}

#: phase effect tag -> what it is read as: a route (:data:`ROUTES`), or
#: ``token`` (a predefined token's own ability, :data:`LIFE_TOKENS`).
EFFECT_READS: dict[str, str] = {
    "GainLife": "gain",
    "LoseLife": "lose",
    # read only where the damage can reach a player (``reads.effect_reaches_
    # player``, CR 120.1)
    "DealDamage": "damage",
    "DamageAll": "damage",
    "DamageEachPlayer": "damage",
    "EachSourceDealsDamage": "damage",
    # read only where its cost holds a payment of life (CR 118.12: a cost
    # paid as the ability resolves)
    "PayCost": "pay",
    "SetLifeTotal": "set",
    "ExchangeLifeTotals": "exchange",
    "ExchangeLifeWithStat": "exchange",
    "RedistributeLifeTotals": "exchange",
    # read only where its target is a life total (``target_kind: LifeTotal``)
    "Double": "double",
    "Token": "token",
    # "For each of those cards, pay 4 life or put the card on top of your
    # library" (Sylvan Library): its ``life_payment``, as the card family's
    # ``draws._takes`` reads it, a payment of life on resolution
    "ChooseDrawnThisTurnPayOrTopdeck": "pay",
}

_COPY = "a copy of an object, with whatever life-changing ability that object has"

#: phase effect tags that can change a life total by a way no read above
#: follows, each with why. Gaps, not verdicts: a row moves to
#: :data:`EFFECT_READS` once a read for it lands.
UNREAD_LIFE_EFFECTS: dict[str, str] = {
    "Unimplemented": "an unparsed clause (counted in the census, not read)",
    "EachDealsDamageEqualToPower": (
        "each creature deals damage equal to its power to a recipient: the "
        "shared reach read (reads.effect_reaches_player) does not read it"
    ),
    "CreateDamageReplacement": (
        "a change to the damage another source deals (doubled, redirected): "
        "no amount of its own"
    ),
    "ApplyPostReplacementDamage": "a replaced damage event dealt again",
    "ResumeDamageBatch": "a replaced damage batch dealt again",
    "GenericEffect": (
        "a grant for a while (lifelink until end of turn) or a rule for the "
        "turn: a granted keyword is not read"
    ),
    "CopyTokenOf": _COPY,
    "CopyTokenBlockingAttacker": _COPY,
    "Encore": _COPY,
    "Myriad": _COPY,
    "Populate": _COPY,
    "CreateTokenCopyFromPool": _COPY,
    "BecomeCopy": _COPY,
    "CopySpell": "a copy of a spell that changes life",
    "CastCopyOfCard": "a cast copy of a card that changes life",
    "EpicCopy": "a copy of a spell each upkeep (epic)",
    "EachPlayerCopyChosen": "each player's copy of a chosen spell",
    "GainControl": "control of a permanent that changes life",
    "GainControlAll": "control of permanents that change life",
    "ExchangeControl": "an exchange of a permanent that changes life",
    "GiveControl": "control of a permanent that changes life given away",
    "GainActivatedAbilitiesOfTarget": "the abilities of another permanent",
    "Cascade": "a cast from exile, free",
    "Ripple": "a cast of revealed cards with the same name, free",
    "Discover": "a cast from exile, free, of a card that may change life",
    "FreeCastFromZones": "a free cast of cards that may change life",
    "MadnessCast": "the discarded card itself, cast (CR 702.35a)",
    "MiracleCast": "the drawn card itself, cast",
    "CastFromZone": (
        "a cast permission whose cost can be life (an additional or "
        "alternative cost of the later cast), not read"
    ),
    # 702.174a: the gift goes to an opponent; a Food's own ability gains its
    # controller life (111.10b)
    "GiftDelivery": "a gift of a Food to an opponent: their gain, not read",
    "Seek": "a card sought (digital-only)",
    "Conjure": "a conjured card (digital-only)",
    "DraftFromSpellbook": "a card drafted (digital-only)",
    "CreateCardCopyByName": "a card made by name (digital-only)",
    "Heist": "a card stolen to cast (digital-only)",
    "HeistExile": "a card stolen to cast (digital-only)",
    "ApplyPerpetual": "a perpetual grant of an ability (digital-only)",
    "CreateBoon": "a boon's one-time trigger",
    "RuntimeHandled": "an instruction phase's engine runs by name",
    # CR 309.4c: a dungeon room's own text, not the card's: rooms gain and
    # drain life.
    "VentureInto": "a dungeon room that gains or drains life",
    "VentureIntoDungeon": "a dungeon room that gains or drains life",
    "TakeTheInitiative": "an Undercity room that drains life",
    # 701.54c: the Ring has "Whenever your Ring-bearer deals combat damage to
    # a player, each opponent loses 3 life" once it has tempted you four times.
    "RingTemptsYou": "the Ring emblem's drain once it has tempted you four times",
    # 729.1: the rad counters' inherent trigger makes "that player" lose 1
    # life for each nonland card milled.
    "GivePlayerCounter": (
        "a rad counter given (CR 729.1: its trigger loses its player life); "
        "poison is no life (CR 104.3d)"
    ),
    "ProcessRadCounters": "the rad counters' own trigger (CR 729.1)",
}

#: phase effect tags that change no life total by themselves. A container's
#: contents (a modal choice, a delayed trigger's body, a vote's outcomes, a
#: coin flip's or die roll's results, an emblem's abilities) are instructions
#: of their own and are read as such. A fight is between creatures (CR
#: 701.14a), a prevention prevents a change and makes none.
NO_LIFE_EFFECTS: frozenset[str] = frozenset(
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
        "ApplySticker",
        "ArrangeLibraryTop",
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
        "ChooseFromZone",
        "ChooseObjectsIntoTrackedSet",
        "ChooseOneOf",  # a container
        "ChoosePermanent",
        "Clash",
        "Cleanup",
        "Cloak",
        "CollectEvidence",
        "CombineHost",
        "CompletePlayerAction",
        "Connive",
        "ControlNextTurn",
        "Counter",
        "CounterAll",
        "CrankContraptions",
        "CreateDelayedTrigger",  # a container: its body is read
        "CreateDrawReplacement",
        "CreateEmblem",  # a container: its abilities are read
        "CreatePlaneswalkReplacement",
        "Destroy",
        "DestroyAll",
        "Detain",
        "Dig",
        "Discard",
        "DiscardCard",
        "DoublePT",
        "DoublePTAll",
        "Draw",
        "EmpowerJace",
        "EndCombatPhase",
        "EndTheTurn",
        "Endure",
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
        "FlipCoins",  # a container
        "FlipPermanent",
        "ForEachCategory",  # a container
        "Forage",
        "ForceAttack",
        "ForceBlock",
        "GainEnergy",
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
        "PhaseIn",
        "PhaseOut",
        "PhysicalContest",
        "Planeswalk",
        "PreventDamage",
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
        "ReturnAsAura",
        "Reveal",
        "RevealChosenNumbers",
        "RevealFromHand",
        "RevealHand",
        "RevealTop",
        "RevealUntil",
        "ReverseTurnOrder",
        "RollDie",  # a container
        "RollToVisitAttractions",
        "Sacrifice",
        "Scry",
        "SearchLibrary",
        "SearchOutsideGame",
        "SeparateIntoPiles",
        "SetClassLevel",
        "SetDayNight",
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
        "TargetOnly",
        "TimeTravel",
        "Transform",
        "Tribute",
        "TurnFaceDown",
        "TurnFaceUp",
        "UnattachAll",
        "Unsuspect",
        "Vote",  # a container
        "WinTheGame",
    }
)

_EFFECT_TAGS: frozenset[str] = OUR_EFFECTS.union(EFFECT_VARIANTS)

#: Fields of the shared effect walk (``reads.effect_child_items``) whose child
#: starts a body of its own (an alternative, not the next instruction).
_ALTERNATIVE_FIELDS: frozenset[str] = frozenset(
    {"else_ability", "win_effect", "lose_effect", "mode_abilities"}
)

#: The pay surfaces paid instead of the mana cost (CR 118.9).
_INSTEAD_OF_MANA: frozenset[str] = frozenset({"alternative", "keyword"})

#: The cost tags that pay life (CR 119.4).
_PAY_LIFE: frozenset[str] = frozenset({"PayLife"})

#: ``reads.effect_player_reach`` answers naming every player of a side.
_EVERY: frozenset[str] = frozenset({"each", "opponents", "per_opponent"})

#: A damage recipient naming the source's own controller.
_YOU_TAGS: frozenset[str] = frozenset({"Controller", "You"})

#: A damage recipient naming "any target" (CR 115.4).
_ANY_TARGET_TAGS: frozenset[str] = frozenset({"Any", "Target"})


@dataclass(frozen=True)
class LifeLink:
    """One way a card's text changes a player's life total. Facts, never a
    verdict."""

    card: str
    #: A :data:`ROUTES` key: gain | lose | damage | pay | set | exchange |
    #: double.
    route: str
    rule: str
    #: phase's effect tag, the keyword, the cost tag, or the token's name.
    verb: str
    #: Whose life: ``yours``; ``each`` (every player, you among them —
    #: Pestilence); ``theirs`` (only other players — "each opponent loses 1
    #: life", "target opponent"); ``chosen`` (a player the card's controller
    #: picks, who can be you — "target player", "any target");
    #: ``controller_of`` (the controller of an object the ability names);
    #: ``either`` (a player the parse names with no side). The shared read is
    #: ``reads.instruction_player`` (an instruction's player slot with its
    #: wrapper's ``player_scope``, a trigger's "that player").
    whose: str
    #: The life one use moves: gained, lost, dealt, paid, or the total set.
    #: ``None`` where it is counted, X, or unknown.
    amount: int | None
    #: ``fixed``, ``up_to``, ``x``, ``counted`` (:attr:`counts`), ``open``,
    #: ``unknown`` (``draws.count_amount``).
    amount_kind: str
    #: phase's quantity tag for a counted amount ("PreviousEffectAmount" —
    #: the life lost this way; "EventContextAmount" — that much; "Devotion"
    #: …), ``""`` otherwise.
    counts: str
    #: spell | activated | loyalty | triggered:<event> | delayed | static |
    #: replacement | granted:<kind> | granted:token | emblem | keyword, as a
    #: card-draw link's.
    delivery: str
    repeatable: bool
    #: How many permanents hold a handed-out ability, by the key of the count
    #: (``how_many.THEIR_DEAD``) where it is what the same ability has just put there
    #: ("They are Food artifacts with ..." — Supper for Spiders), or each of your
    #: attackers (``having.ATTACKING``), else ``""``.
    holders: str = ""
    #: Whose creatures' deaths the delayed trigger it stands in goes off on, each of
    #: them ("Whenever a creature dies this turn, you gain 1 life"), else ``()``.
    each_dead: tuple[str, ...] = ()
    #: Whether it reaches every player ``whose`` names ("each opponent",
    #: "each player": ``reads.effect_player_reach``), not one.
    per_player: bool = False
    #: Whether the one target may be a permanent instead of a player: "any
    #: target" (CR 115.4), "target player or planeswalker".
    any_target: bool = False
    #: For ``any_target``, whether the target can be a creature, the use the
    #: removal number reads instead ("any target"); ``False`` for "target
    #: player or planeswalker" (Goblin Bomb) and the player or planeswalker
    #: an attacker attacks.
    creature_target: bool = False
    #: Whether damage at a target its controller picks goes to another than those its
    #: ability named before it ("4 damage to any target and 3 damage to each of up to
    #: two other targets"): no player takes both.
    other_target: bool = False
    #: For a loss of a player the ability targets, whether the same target draws the
    #: ability's cards ("Target player draws two cards and loses 2 life"): one player
    #: takes both halves (CR 115.1), so the loss is on the side the cards are.
    with_a_draw: bool = False
    #: For an exchange, the other player's side (``chosen``, ``yours`` …).
    also: str = ""
    #: For a change to the controller or owner of an object the ability names
    #: (``whose: controller_of``), whose that object can be: ``opponents``,
    #: ``yours`` or ``any``, by the card family's read
    #: (``draws.object_side``, as ``DrawLink.target_side``); ``""`` otherwise.
    target_side: str = ""
    #: The drain this link is half of: a loss or damage to another player and
    #: a gain of yours that resolve together (one body of one ability, no
    #: exclusive outcome apart: ``outcomes.other_arm``) share this key;
    #: ``""`` for a link that is no half of one.
    pair: str = ""
    #: For an instruction the wrapper repeats a number of times no fixed
    #: count gives (an X, a count: :attr:`amount_kind`, :attr:`counts`), the
    #: life one repetition moves ("Repeat the following process X times.
    #: Each opponent loses 3 life …" — Torment of Hailfire: 3); ``None``
    #: otherwise.
    each: int | None = None
    #: For a counted amount, what it counts where a board carries it (the
    #: mana family's read, ``mana.board_counts``: ``creatures``, ``lands``,
    #: ``devotion``, ``theirs:<types>`` …), ``""`` otherwise; the number reads
    #: it at the board's count (``mana_impact.count_on``).
    board_count: str = ""
    #: What a printed number adds to the X it moves ("X plus 2 damage").
    x_plus: int = 0
    #: For any other counted amount, the key of what it counts
    #: (``how_many.amount_key``), ``""`` where nothing answers; the printed multiple;
    #: the artifacts the same ability made before it, for a count of your artifacts.
    amount_key: str = ""
    amount_times: int = 1
    amount_made: int = 0
    #: The least a counted amount can be by the words, 0 where it can be none
    #: (:mod:`least`): what the number reads where no file answers.
    amount_least: int = 0
    #: A trigger's rate where the rules give it (``mana._rated_by``'s
    #: reading): a player drawing a card (``reads.drawing_players``,
    #: ``draws:<players>``: CR 504.1, each player draws once on each of their
    #: turns); ``""`` otherwise.
    rated_by: str = ""
    #: Whether the use waits on combat damage: a trigger on damage the
    #: unit types as combat damage ("Whenever equipped creature deals combat
    #: damage to a player" — phase's ``damage_kind`` ``Combat``) or on the
    #: card's own combat damage (:attr:`combat` ``damage_player`` /
    #: ``damage_creature``). The number reads the second at that combat's rate
    #: (``life_impact.link_status``).
    combat_damage: bool = False
    #: For a predefined token's own ability (:data:`LIFE_TOKENS`), the tokens
    #: one use of the making instruction makes (its ``count``); ``None`` for
    #: a count no fixed number gives; 0 for any other link.
    made: int | None = 0
    #: A payment that is one arm of a choice its payer makes, the other arm
    #: moving no life ("pay 4 life or put the card on top of your library" —
    #: Sylvan Library, for each of up to two cards): the payer may decline
    #: each payment (:attr:`optional`).
    choice_arm: bool = False
    #: For ``pay``, where the life is paid: ``activation``, ``additional``
    #: (a spell's additional cost), ``alternative`` (CR 118.9), ``keyword``
    #: (flashback, warp …), ``upkeep`` (cumulative upkeep), ``resolution``
    #: (CR 118.12: "you may pay N life. If you do"), ``unless`` ("unless …
    #: pays N life"), ``static`` (a play permission's cost — Bolas's
    #: Citadel), ``replacement`` (a land's "you may pay 2 life. If you don't,
    #: it enters tapped": :data:`ENTRY_PAYMENT`). ``""`` for any other route.
    surface: str = ""
    #: The record facts (``links.terms``' views, read on the share of the
    #: player whose life changes): a stated condition gates it; every
    #: condition is its controller's to meet; a condition asks for a cast from
    #: another zone than the hand; its controller may decline it; another
    #: player decides it (pays or chooses to stop it); the creatures it gives
    #: up as it resolves (with an activation cost's).
    conditional: bool = False
    #: The greatest total power or toughness of all your creatures a condition on it
    #: asks for ("if creatures you control have total toughness 40 or greater"); 0
    #: for none.
    total_asked: int = 0
    own_condition: bool = False
    cast_elsewhere: bool = False
    optional: bool = False
    opponent_decides: bool = False
    #: What another player may give to be spared it (``reads.given_instead``).
    instead: str = ""
    #: The exclusive outcomes it sits in, outermost first (``outcomes.Branch``,
    #: the record's, ``legacy.branches``).
    branch: tuple[Branch, ...] = ()
    #: The mana one use asks, a {T} of its object, whether a use spends the
    #: card itself. For ``pay``: an activation's mana beside the life
    #: (``activation``); the spell's mana value, paid with an additional cost
    #: (``additional``, CR 601.2f); the delivering use's mana for a payment on
    #: resolution (``resolution``, ``unless``); 0 for a play permission's
    #: (``static``); 0 for an alternative or keyword cost, paid "rather than
    #: paying its mana cost" (CR 118.9: Snuff Out, Force of Will), the cost's
    #: own mana unread (Deep Analysis's flashback {1}{U} reads 0).
    mana_in: int = 0
    tap: bool = False
    spends_itself: bool = False
    #: Whether it is used from the hand (phase's ``activation_zone: Hand``).
    from_hand: bool = False
    #: For a replacement, the event it replaces (``GainLife`` — Tainted
    #: Remedy).
    replaces: str = ""
    #: The mode of a modal spell or ability it sits in, ``None`` for none.
    mode: int | None = None
    #: ``deaths.ability_key`` and the ability unit (``<face>|<index>``).
    ability: str = ""
    unit: str = ""
    back_face: bool = False
    #: Whether casting the card delivers it (a spell's own instruction).
    cast: bool = False
    #: The conservative rule's words (``deaths.ability_blockers``,
    #: ``delivery_blockers``, ``card_blockers``; "a condition").
    unpriced: tuple[str, ...] = ()
    #: The use facts of the link's own unit (``deaths.unit_use_facts``, as
    #: ``DrawLink``'s).
    step: str = ""
    turns: str = ""
    combat: str = ""
    watched: tuple[str, ...] = ()
    hosted: int | None = None
    landfall: bool = False
    rate_event: str | Event = ""
    #: What a trigger its line hands to another permanent waits for: a made token's own
    #: (``how_often.of_a_token``), or one of the creature the card is on
    #: (``how_often.of_its_bearer``). Its uses are counted over that one's turns
    #: (``impact.given_fires``); ``None`` for any other.
    given_event: Event | None = None
    #: For "whenever a player casts ..., ... to that player": whose casts this half
    #: counts and of which kind, ``yours:<kind>`` or ``theirs:<kind>`` of
    #: ``data/own_cast_rates.json`` (:func:`_by_caster`); ``""`` for any other link.
    casts: str = ""
    #: Whether of those casts only the ones on another player's turn count ("if it's
    #: not their turn").
    casts_off: bool = False
    #: "If you put a Town card into your hand this way": the kind of land, and how many
    #: cards of the library it was picked from (0: from the hand; ``having.moved_is``).
    this_way: tuple[str, int] | None = None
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
    #: The ability's target must be a creature attacking alone (CR 506.5), whoever gets
    #: the life: it can be used on such a turn alone (:func:`_asks_a_lone_attacker`).
    lone_attacker: bool = False
    #: What its whole line waits for, by own turn (``gates.on``: set by the number).
    waits_for: tuple[Gate, ...] = ()
    #: Its line's own count, on a board that reads them (``own_counts.on``).
    own_use: Use | None = None


# ── the record facts ───────────────────────────────────────────────────────────

#: Who a life link is counted for: the controller's share where the life can
#: be the controller's own (``draws.counted_share``'s reading).
_CAN_BE_YOURS: frozenset[str] = frozenset({"yours", "each", "chosen", "either"})


def counted_share(whose: str) -> terms.Share:
    """The share a life link's record is read on (``terms.resolved``)."""
    return "you" if whose in _CAN_BE_YOURS else "another"


def _record_facts(
    tree: ConceptTree,
    node: object,
    verb: str,
    *,
    share: terms.Share,
    keyword: str = "",
    root: object = None,
) -> dict[str, Any]:
    """An instruction's record facts (``links.terms``' views, the design's
    §4.3), read on ``share``, with what the trigger ``root`` writes beside its event
    (``legacy.beside_the_event``: the life family's one departure). A link with no
    record raises, as every family's does."""
    found = terms.keyword_site(tree, keyword) if keyword else terms.site(tree, node)
    if found is None:
        msg = f"{tree.name}: a life link ({verb}) with no terms record"
        raise LookupError(msg)
    rec = terms.resolved(found.record, share)
    site = found if rec is found.record else dataclasses.replace(found, record=rec)
    site = legacy.beside_the_event(site, root, node)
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


# ── the walk ───────────────────────────────────────────────────────────────────


@dataclass(frozen=True)
class _Step:
    """One instruction of an ability and the body it resolves in (a mode, a
    delayed trigger's body and an alternative are bodies of their own)."""

    node: TypedMirrorNode
    body: int
    mode: int | None
    delayed: bool
    #: The innermost conditional arm it stands in (0 for none): an instruction
    #: phase holds under a ``condition`` and everything after it in that chain.
    arm: int = 0
    #: The "otherwise" instructions standing beside that arm.
    otherwise: tuple[object, ...] = ()


def _steps(root: object, *, drawbacks: bool = False) -> list[_Step]:
    """Every instruction under ``root`` in the order it resolves, over the
    shared effect walk (``reads.effect_child_items``; ``drawbacks`` keeps a
    flip's own-drawback outcome, as the counter links read it)."""
    out: list[_Step] = []
    count = [0]

    def walk(
        node: object,
        body: int,
        mode: int | None,
        *,
        delayed: bool,
        depth: int,
        arm: int = 0,
        otherwise: tuple[object, ...] = (),
    ) -> None:
        if depth > 40:
            return
        if getattr(node, "condition", None) not in (None, MISSING):
            count[0] += 1
            arm = count[0]
            other = getattr(node, "else_ability", None)
            otherwise = (other,) if isinstance(other, TypedMirrorNode) else ()
        for field, index, child in effect_child_items(node, drawbacks=drawbacks):
            if not isinstance(child, TypedMirrorNode):
                continue
            b, m, d = body, mode, delayed
            if field in _ALTERNATIVE_FIELDS or index is not None:
                count[0] += 1
                b = count[0]
                if field == "mode_abilities":
                    m = index
            elif tag_of(node) == "CreateDelayedTrigger" and field == "effect":
                count[0] += 1
                b, d = count[0], True
            if field == "effect" and tag_of(child) in _EFFECT_TAGS:
                out.append(_Step(child, b, m, d, arm, otherwise))
            walk(
                child,
                b,
                m,
                delayed=d,
                depth=depth + 1,
                arm=0 if field == "else_ability" else arm,
                otherwise=() if field == "else_ability" else otherwise,
            )

    walk(root, 0, None, delayed=False, depth=0)
    return out


@dataclass(frozen=True)
class _Way:
    """How the instructions being read are delivered."""

    delivery: str
    repeatable: bool
    #: The ability whose cost is paid each use, else ``None``.
    ability: object = None


def _unit_way(tree: ConceptTree, unit: AbilityUnit) -> _Way:
    """A unit's delivery (a loyalty ability its own) and whether it repeats
    (``reads.unit_repeats``), as a card-draw link's."""
    if unit.origin == "replacement":
        return _Way("replacement", repeatable=True)
    delivery = unit_delivery(unit, tree)
    ability = unit.node if delivery == "activated" else None
    if ability is not None and ability_cost(getattr(ability, "cost", None)).loyalty:
        delivery = "loyalty"
    return _Way(delivery, unit_repeats(unit, tree, attacks_again=True), ability)


@dataclass
class _Read:
    """The context one root's instructions are read in."""

    tree: ConceptTree
    unit: AbilityUnit
    root: object
    way: _Way
    mode: int | None
    #: Whose a granted body's "you" is: the holder's controller.
    holder: str = "yours"
    #: The handed-out trigger the body is of, else ``None``.
    trigger: object = None


def _as_holder(whose: str, holder: str) -> str:
    """A granted ability's player: its "you" is the holder's controller."""
    return holder if whose == "yours" else whose


def _beside_you(read: _Read, node: object, slot: object, link: LifeLink) -> LifeLink:
    """``link``, your half of what you and one opponent each do ("You each lose life
    equal to the mana value of the card revealed by the other player" — Keen Duelist;
    ``reads.instruction_player``'s ``with_opponent``), as that opponent's half: the
    same life, theirs."""
    who = instruction_player(read.unit, read.root, node, slot, read.tree)
    one = replace(link, whose="theirs", per_player=False)
    return one if who.with_opponent else link


def _whose(read: _Read, node: object, slot: object) -> str:
    """The player ``node`` acts on, by the shared read of an instruction's
    player (``reads.instruction_player``)."""
    side = instruction_player(read.unit, read.root, node, slot, read.tree).side
    whose = _as_holder(WHOSE_OF_SIDE[side], read.holder)
    if whose not in ("each", "either"):
        return whose
    if tag_of(slot) == "ParentTarget" or _of_no_event(read, node, slot):
        named = _named_before(read, node)
        if named == "chosen" and tag_of(node) == "GainLife":
            # a gain of "target player" is no choice of its own: an edict is aimed at an
            # opponent, who gains by it (Devour Flesh); after any other it keeps no side
            named = "theirs" if _gives_up_before(read, node) else ""
        if named:
            return _as_holder(named, read.holder)
    return _opposing(read, slot) or whose


def _of_no_event(read: _Read, node: object, slot: object) -> bool:
    """Whether "that player" is typed as an event's in a spell or an activated ability,
    which has none: the player it targets ("Target player sacrifices an artifact ...
    deals 2 damage to that player": Structural Collapse)."""
    if tag_of(slot) != "TriggeringPlayer" or read.unit.origin != "ability":
        return False
    steps = _steps(read.root)
    return any(step.node is node and not step.delayed for step in steps)


def _before(read: _Read, node: object) -> list[object]:
    """The instructions of ``node``'s own mode before it, the nearest first."""
    steps = _steps(read.root)
    at = next((i for i, step in enumerate(steps) if step.node is node), 0)
    mode = steps[at].mode if steps else None
    return [step.node for step in reversed(steps[:at]) if step.mode == mode]


def _gives_up_before(read: _Read, node: object) -> bool:
    """Whether the player targeted before ``node`` is made to sacrifice (CR 701.21a)."""
    return any(
        tag_of(earlier) == "Sacrifice"
        and filter_controller(arm) in TARGETED_PLAYER_CONTROLLERS
        for earlier in _before(read, node)
        for arm in or_arms(getattr(earlier, "target", None))
    )


def _asks_for_a_permanent(read: _Read, node: object) -> bool:
    """Whether the instruction's own condition asks of its target what only a permanent
    is ("X plus 1 damage instead if that target is a creature or planeswalker": Light Up
    the Night): a player is dealt the damage it takes the place of."""
    condition = effect_wrapper_field(read.root, node, "condition")
    if tag_of(condition) == "ConditionInstead":
        condition = getattr(condition, "inner", None)
    if tag_of(condition) != "TargetMatchesFilter":
        return False
    return _permanents_alone(getattr(condition, "filter", None))


def _permanents_alone(node: object) -> bool:
    """Whether every kind the filter ``node`` allows is one a player has no part in."""
    arms = or_arms(node)
    return bool(arms) and all(filter_core_types(arm) for arm in arms)


def _never_replaced_at_a_player(read: _Read, link: LifeLink) -> LifeLink:
    """``link`` without the "instead" that is done to a permanent alone
    (:func:`_asks_for_a_permanent`): of the damage it takes the place of, a player is
    always dealt all."""
    if not any(_asks_for_a_permanent(read, step.node) for step in _steps(read.root)):
        return link
    kept = tuple(b for b in link.branch if (b.kind, b.arm) != ("instead", "rest"))
    return replace(link, branch=kept)


def _is_that_permanent(read: _Read, node: object) -> bool:
    """Whether damage to what an instruction before it named is damage to a permanent:
    the nearest one that deals damage or only targets names permanents alone ("2 damage
    to target creature or planeswalker. If ..., instead it deals 3 damage to that
    permanent": Torch the Tower)."""
    for earlier in _before(read, node):
        if tag_of(earlier) in ("DealDamage", "TargetOnly"):
            return _permanents_alone(getattr(earlier, "target", None))
    return False


def _named_before(read: _Read, node: object) -> str:
    """Whose life "that player" is where an instruction before it in the same ability
    targets a player ("Target opponent loses 1 life. That player loses 2 life instead
    if ..." — Vengeance Mission; "Target opponent sacrifices a creature of their
    choice, discards three cards, then loses 5 life" — Cruel Ultimatum): ``theirs`` for
    a target opponent, ``chosen`` for a target player, ``""`` where none does (CR
    608.2c: the instructions are followed in the order written)."""
    steps = _steps(read.root)
    at = next((s for s in steps if s.node is node), None)
    mode = at.mode if at else None
    if at and at.arm and _is_of_the_creature(at, steps):
        return ""
    named = ""
    for step in steps:
        if step.node is node:
            break
        if step.mode != mode:
            continue
        for arm in or_arms(getattr(step.node, "target", None)):
            whose = filter_controller(arm)
            if whose in TARGETED_PLAYER_CONTROLLERS or names_a_targeted_player(arm):
                other = whose in ("Opponent", "TargetOpponent")
                named = "theirs" if other else "chosen"
    return named


def _is_of_the_creature(at: _Step, steps: list[_Step]) -> bool:
    """Whether "that ..." in the conditional instruction ``at`` is a creature, not
    the player named before ("3 damage to that player and 3 damage to that creature
    instead" — Searing Blaze): an instruction of the same kind before it in the same
    arm already hits that player, or the arm's "otherwise" instruction is for a
    creature."""
    for step in steps:
        if step is at:
            break
        if (
            step.arm == at.arm
            and tag_of(step.node) == tag_of(at.node)
            and any(
                tag_of(a) == "TriggeringPlayer" or names_a_targeted_player(a)
                for a in or_arms(getattr(step.node, "target", None))
            )
        ):
            return True
    return any(
        "Creature" in filter_core_types(getattr(s.node, "target", None))
        for other in at.otherwise
        for s in _steps(other)
    )


#: The combat a creature of yours is in against another (CR 509.1a: the defending
#: player blocks with creatures of their own).
_BLOCK_MODES: frozenset[str] = frozenset(
    {"Blocks", "BecomesBlocked", "BlocksOrBecomesBlocked"}
)


def _opposing(read: _Read, slot: object) -> str:
    """``theirs`` where a trigger's "that player" can only be an opponent though no
    player slot of the trigger says so: the controller of the watched permanent of an
    opponent ("Whenever an opponent sacrifices an artifact": Vengeful Tracker; "Whenever
    a land an opponent controls enters": Polluted Bonds), the player your own creature
    deals combat damage (CR 506.2: Krydle), the controller of the creature that blocks
    or is blocked by it (Assembled Alphas), each player of a "for each opponent who
    doesn't" (Braids), the opponent who took the choice the trigger offers ("Any
    opponent may have you ..."); ``""`` for any other ("whenever a player casts" is both
    sides': :func:`_by_caster`). The creature an Equipment or an Aura is on, or that has
    the trigger from another permanent, is yours unless its holder is an opponent
    (Quietus Spike, Ninja's Blades)."""
    node, tag = read.trigger, tag_of(slot)
    if node is None:
        node = read.unit.node if read.unit.origin == "trigger" else None
    if node is None or read.holder == "theirs":
        return ""
    watched = getattr(node, "valid_card", None)
    mine = tag_of(watched) == "SelfRef"
    if tag == "TriggeringPlayer":
        side = controller_side(str(getattr(watched, "controller", None) or ""))
        source = tag_of(getattr(node, "valid_source", None))
        dealt = source in ("SelfRef", "AttachedTo") and (
            getattr(node, "damage_kind", None) == "CombatOnly"
        )
        return "theirs" if side == "opponents" or dealt else ""
    if tag == "ParentTargetController":
        fought = str(getattr(node, "mode", None)) in _BLOCK_MODES
        return "theirs" if mine and fought else ""
    if tag == "ScopedPlayer":
        scopes = {
            player_scope_tag(getattr(n, "player_scope", None))
            for n in iter_typed_nodes(getattr(node, "execute", None))
        } - {None}
        return "theirs" if scopes == {"Opponent"} or an_opponent_may(node) else ""
    return ""


def _dying_controller(read: _Read, slot: object) -> str | None:
    """The side of "they" where a trigger watches one side's permanents leave the
    battlefield and asks that player: the permanent's controller."""
    node = read.unit.node
    left = str(getattr(node, "origin", None) or "") == "Battlefield"
    if tag_of(slot) != "TriggeringPlayer" or not left:
        return None
    watched = getattr(node, "valid_card", None)
    side = controller_side(str(getattr(watched, "controller", None) or ""))
    return _as_holder(WHOSE_OF_SIDE[side], read.holder) if side else None


def _per_player(read: _Read, node: TypedMirrorNode) -> bool:
    return effect_player_reach(read.root, node) in _EVERY


def _recipient(read: _Read, node: TypedMirrorNode) -> object:
    """What damage is dealt to (``reads.damage_recipient``); "that permanent or player"
    of a second instruction is the any target the spell or ability has already taken
    (Arrow Storm's raid, Brimstone Volley's morbid)."""
    recipient = damage_recipient(node)
    if tag_of(recipient) not in ("ParentTarget", "ParentTargetSlot"):
        return recipient
    for effect in read.unit.effects:
        if effect.node is node:
            break
        if tag_of(earlier := getattr(effect.node, "target", None)) in _ANY_TARGET_TAGS:
            return earlier
    return recipient


#: What phase says of a target that is none of those its ability named before it.
_ANOTHER_TARGET = "OtherThanEarlierTargets"


def _damage_player(read: _Read, node: TypedMirrorNode) -> tuple[str, bool] | None:
    """``(whose, any_target)`` of damage that can reach a player (CR 120.1,
    ``reads.effect_reaches_player``), ``None`` for damage that cannot, or
    that a source with infect deals (CR 120.3b: poison, no life). Damage to
    the source's own controller ("deals 1 damage to you" — a Talisman, Lord of
    the Pit), which the shared reach read leaves out as incidental, is a loss
    of yours (CR 120.3a)."""
    source = tag_of(getattr(node, "damage_source", None))
    if "Infect" in read.tree.card_keywords and source in (None, "SelfRef"):
        return None
    if tag_of(node) == "DealDamage" and tag_of(getattr(node, "target", None)) in (
        _YOU_TAGS
    ):
        return _as_holder("yours", read.holder), False
    if _asks_for_a_permanent(read, node):
        return None
    if not effect_reaches_player(node, read.root):
        return None
    if tag_of(node) in ("DamageEachPlayer", "DamageAll") and getattr(
        node, "player_filter", MISSING
    ) not in (MISSING, None):
        return _whose(read, node, getattr(node, "player_filter", None)), False
    recipient = _recipient(read, node)
    permanent = effect_reaches_permanent(node, read.root)
    tag = tag_of(recipient)
    if tag == "AttackedPlayerOrPlaneswalker" and attacking_player_side(read.unit) == (
        "you"
    ):
        # "the player or planeswalker it's attacking", where the attacker is
        # yours (the shared read of the attacking player, on an attack or on
        # its becoming blocked, CR 509.1h: Rakdos Roustabout): a defending
        # player, an opponent (CR 506.2, 508.1b), or that player's
        # planeswalker
        return "theirs", True
    if tag in _ANY_TARGET_TAGS or tag == "Or" or (tag == "Typed" and permanent):
        # a target the controller picks among players and permanents
        return _as_holder("chosen", read.holder), permanent
    whose = _whose(read, node, recipient)
    if whose == "either" and tag == "ParentTarget" and _is_that_permanent(read, node):
        return None
    return whose, False


def _can_be_a_creature(recipient: object) -> bool:
    """Whether a damage target its controller picks can be a creature: "any
    target" (CR 115.4: "These targets may be creatures, players,
    planeswalkers, or battles"), an alternation with an arm that can, or a
    typed target that names creatures (``reads.filter_names_creatures``) or
    names no type and no player ("any other target"); never "target player
    or planeswalker" (Goblin Bomb) nor "the player or planeswalker it's
    attacking"."""
    tag = tag_of(recipient)
    if tag in _ANY_TARGET_TAGS:
        return True
    if tag == "Or":
        return any(_can_be_a_creature(arm) for arm in list_field(recipient, "filters"))
    if tag != "Typed":
        return False
    return filter_names_creatures(recipient) or (
        not filter_core_types(recipient)
        and not filter_subtypes(recipient)
        and not damage_target_names_a_player(recipient)
    )


def _pays_life(cost: object) -> TypedMirrorNode | None:
    """The life payment a cost holds (CR 119.4), else ``None``."""
    return next(
        (n for n in iter_typed_nodes(cost) if tag_of(n) in _PAY_LIFE),
        None,
    )


def _board_count(count: object, whose: str) -> str:
    """What a counted amount counts where a board carries it, the read the mana and
    removal links take (``mana._counts``), or the cards in the hand of the opponent
    whose life it is (Stormbreath Dragon: ``HandSize`` of the ``ScopedPlayer`` since
    phase v0.155.0)."""
    from mtg_utils._analysis.links.mana import _counts

    hand = getattr(count, "qty", None) if tag_of(count) == "Ref" else None
    of_theirs = tag_of(getattr(hand, "player", None)) == "ScopedPlayer"
    if whose == "theirs" and tag_of(hand) == "HandSize" and of_theirs:
        return "their_hand"
    return _counts(count)


def _counted_amount(read: _Read, step: _Step, count: object) -> dict[str, Any]:
    """What a counted amount counts (``how_many.amount_key``), its multiple, and the
    artifact tokens an instruction before it made, for a count of your artifacts
    ("create two Thopter artifact creature tokens ... X life, where X is the number of
    artifacts you control")."""
    from mtg_utils._analysis.links import having, how_many
    from mtg_utils._analysis.links.least import least_of

    before: list[object] = []
    for other in _steps(read.root):
        if other.node is step.node:
            break
        if other.mode == step.mode:
            before.append(other.node)
    key, times = how_many.amount_key(count, tuple(before), read.way.delivery)
    key = how_many.of_the_given(key, read.unit.node, tuple(before))
    if before and not key:
        aims = effect_target_count(read.unit.node, before[-1])
        key = how_many.aimed_there(count, tuple(before), aims)
        key = key or how_many.of_the_group(count, tuple(before))
    if before and not key:
        key, times = how_many.of_the_taken(count, tuple(before))
    if key == how_many.POWER and _its_own(read, count, before):
        key = having.OWN_POWER
    made = 0
    if key == f"{having.YOURS}Type:Artifact":
        tokens = [
            count_amount(getattr(node, "count", None))[0]
            for node in before
            if tag_of(node) == "Token" and "Artifact" in list_field(node, "types")
        ]
        made = sum(n or 0 for n in tokens)
    least = least_of(count, read.tree, read.unit, read.way.delivery, tuple(before))
    return {
        "amount_key": key,
        "amount_times": times or 1,
        "amount_made": made,
        "amount_least": least,
    }


def _its_own(read: _Read, count: object, before: list[object]) -> bool:
    """Whether "its power" is the card's own: nothing is named before it, and the
    ability is the card's own death or leaving, or its cost sacrifices the card."""
    scope = getattr(getattr(count, "qty", None), "scope", None)
    if before or tag_of(scope) != "Anaphoric":
        return False
    own = read.way.delivery in ("triggered:dies", "triggered:leaves") and (
        tag_of(getattr(read.root, "valid_card", None)) == "SelfRef"
    )
    return own or any(
        tag_of(node) == "Sacrifice"
        and tag_of(getattr(node, "target", None)) == "SelfRef"
        for c in read.unit.costs
        for node in _iter_typed_nodes(c.node)
    )


def _more_than_x(count: object) -> int:
    """:attr:`LifeLink.x_plus` of "X plus 2": the printed number beside an X its
    controller paid; 0 for any other amount."""
    inner = getattr(count, "inner", None) if tag_of(count) == "Offset" else None
    if tag_of(getattr(inner, "qty", None)) != "Variable":
        return 0
    more = getattr(count, "offset", 0)
    return more if isinstance(more, int) else 0


def _link(
    read: _Read,
    step: _Step,
    route: str,
    verb: str,
    whose: str,
    count: object,
    **more: object,
) -> LifeLink:
    """A link of one instruction, its record facts read at the instruction
    on the share of the player whose life changes."""
    # an instruction the wrapper repeats ("Repeat the following process X
    # times"), the card family's read; where the repeat's count is no fixed
    # number, the life one repetition moves is kept beside it (:attr:`each`)
    base = count_amount(count)
    amount, kind, counts = repeated_amount(read.root, step.node, *base)
    if kind == "counted" and (plus := _more_than_x(count)):
        kind, more["x_plus"] = "x", plus
    each = base[0] if base[1] == "fixed" and amount is None else None
    repeat = effect_wrapper_field(read.root, step.node, "repeat_for")
    counted = repeat if each is not None else count
    board_count = _board_count(counted, whose) if amount is None else ""
    if kind == "counted" and (not board_count or verb in LIFE_TOKENS):
        more.update(_counted_amount(read, step, counted))
    node = step.node
    unit = read.unit
    repeatable = (
        read.way.repeatable
        and not step.delayed
        and not terms.ends_its_card_at(read.tree, step.node)
        and id(step.node) not in once_with_its_removal(unit)
    )
    link = LifeLink(
        card=read.tree.name,
        route=route,
        rule=ROUTES[route],
        verb=verb,
        whose=whose,
        amount=amount,
        amount_kind=kind,
        counts=counts,
        delivery="delayed" if step.delayed else read.way.delivery,
        repeatable=repeatable,
        mode=step.mode if step.mode is not None else read.mode,
        each=each,
        board_count=board_count,
        total_asked=_total_asked(read.root, step.node),
        instead="" if whose == "yours" else given_instead(read.root, node),
        each_dead=_each_dead(read.root, node) if step.delayed else (),
        **_record_facts(
            read.tree, node, verb, share=counted_share(whose), root=read.root
        ),
        **more,
    )
    if whose != "yours" and after_their_offer(read.root, node):
        return replace(link, opponent_decides=True)
    return link


def _each_dead(root: object, node: object) -> tuple[str, ...]:
    """:attr:`LifeLink.each_dead` of an instruction inside a delayed trigger."""
    condition = delayed_trigger_conditions(root).get(id(node))
    trigger = getattr(condition, "trigger", None)
    if tag_of(condition) != "WheneverEvent" or trigger is None:
        return ()
    move = (getattr(trigger, "origin", None), getattr(trigger, "destination", None))
    watched = getattr(trigger, "valid_card", None)
    if move != ("Battlefield", "Graveyard") or not plain_creatures(watched):
        return ()
    sides = {None: ("theirs", "yours"), "You": ("yours",), "Opponent": ("theirs",)}
    return sides.get(filter_controller(watched), ())


def _total_asked(root: object, node: object) -> int:
    """The greatest bound a condition gating ``node`` sets on the total power or
    toughness of all your creatures (:attr:`LifeLink.total_asked`), 0 for none."""
    holders = (*gating_wrappers(root, node).wrappers, root)
    most = 0
    for holder in holders:
        cond = getattr(holder, "condition", None)
        qty = getattr(getattr(cond, "lhs", None), "qty", None)
        mine = aggregate_filter(qty)
        if (
            mine is not None
            and getattr(qty, "function", "") == "Sum"
            and getattr(qty, "property", "") in ("Power", "Toughness")
            and filter_controller(mine) == "You"
            and getattr(cond, "comparator", "") == "GE"
        ):
            most = max(most, fixed_count(getattr(cond, "rhs", None)) or 0)
    return most


def _beside(read: _Read, step: _Step) -> Iterator[TypedMirrorNode]:
    """The other instructions of ``step``'s own body and mode."""
    for other in _steps(read.root):
        beside = (other.body, other.mode) == (step.body, step.mode)
        if beside and other.node is not step.node:
            yield other.node


def _draws_too(read: _Read, step: _Step) -> bool:
    """Whether the target that loses life is the one the ability has draw
    (:attr:`LifeLink.with_a_draw`): the loss names a player already declared, and a
    draw beside it targets a player."""
    return tag_of(getattr(step.node, "target", None)) == "DeclaredPlayer" and any(
        tag_of(node) == "Draw"
        and tag_of(getattr(node, "target", None)) in ("Player", "DeclaredPlayer")
        for node in _beside(read, step)
    )


def _of_picked_players(read: _Read, step: _Step) -> bool:
    """Whether "each" of a loss is each of the players the ability targets ("any
    number of target players each mill a card and lose 1 life"), whom its controller
    picks: an instruction beside it names several target players."""
    return tag_of(getattr(step.node, "target", None)) == "ScopedPlayer" and any(
        tag_of(getattr(node, "target", None)) == "Player"
        and effect_wrapper_field(read.root, node, "multi_target") not in (None, MISSING)
        for node in _beside(read, step)
    )


def _excess_link(read: _Read, step: _Step) -> LifeLink:
    """Damage past what the creature takes, dealt to its controller instead ("Excess
    damage is dealt to that creature's controller instead", CR 120.4a): of a fixed
    amount, less the toughness of what it kills (``how_many.EXCESS``); of a counted
    one ONE, a floor. One only a source with a keyword deals ("if the creature you
    control has trample": Ram Through) waits on that condition."""
    from mtg_utils._analysis.links import having, how_many
    from mtg_utils._analysis.links.gates import Gate

    amount, sized, _counts = count_amount(getattr(step.node, "amount", None))
    link = _link(read, step, "damage", "DealDamage", "chosen", None)
    key = f"{how_many.EXCESS}{amount}" if sized == "fixed" else how_many.SOME
    keyword = getattr(getattr(step.node, "excess", None), "source_keyword", MISSING)
    # "if the creature you control has trample": counted by turn, whichever you pick
    kind = f"{having.CREATURE}{having.AND}WithKeyword:{keyword}"
    asked = () if keyword in (MISSING, None) else (Gate(kind),)
    return replace(
        link, amount_kind="counted", amount_key=key, counts="Excess", waits_for=asked
    )


def _step_links(read: _Read, step: _Step) -> Iterator[LifeLink]:
    """The links of one instruction."""
    node = step.node
    tag = tag_of(node) or ""
    route = EFFECT_READS.get(tag)
    if route == "gain":
        slot = getattr(node, "player", None)
        yours = _link(
            read, step, "gain", tag, _whose(read, node, slot),
            getattr(node, "amount", None), per_player=_per_player(read, node),
        )  # fmt: skip
        yield from dict.fromkeys((yours, _beside_you(read, node, slot, yours)))
    elif route == "lose":
        slot = getattr(node, "target", None)
        whose = _whose(read, node, slot)
        if whose == "each" and _of_picked_players(read, step):
            whose = "chosen"
        yours = _link(
            read, step, "lose", tag, whose, getattr(node, "amount", None),
            per_player=_per_player(read, node),
            with_a_draw=whose == "chosen" and _draws_too(read, step),
        )  # fmt: skip
        yield from dict.fromkeys((yours, _beside_you(read, node, slot, yours)))
    elif route == "damage":
        found = _damage_player(read, node)
        if found is not None:
            whose, any_target = found
            link = _link(
                read, step, "damage", tag, whose, getattr(node, "amount", None),
                any_target=any_target,
                creature_target=any_target
                and _can_be_a_creature(_recipient(read, node)),
                other_target=any_target
                and _ANOTHER_TARGET in filter_predicates(_recipient(read, node)),
                per_player=not any_target and _per_player(read, node),
            )  # fmt: skip
            yield _never_replaced_at_a_player(read, link)
        elif tag_of(getattr(node, "excess", None)) == "TargetController":
            yield _excess_link(read, step)
    elif route == "pay" and tag == "ChooseDrawnThisTurnPayOrTopdeck":
        # "For each of those cards, pay 4 life or put the card on top of your
        # library": for each card counted (``count``), a choice between a
        # payment and a put-back, so up to ``count`` payments, each its
        # payer's to make or decline (:attr:`LifeLink.choice_arm`)
        whose = _whose(read, node, getattr(node, "player", None))
        link = _link(
            read, step, "pay", "PayLife", whose, getattr(node, "life_payment", None),
            surface="resolution",
        )  # fmt: skip
        times, times_kind, _ = count_amount(getattr(node, "count", None))
        if times_kind == "fixed" and times is not None and link.amount is not None:
            link = replace(link, amount=link.amount * times, amount_kind="up_to")
        yield replace(link, optional=True, choice_arm=True)
    elif route == "pay":
        paid = _pays_life(getattr(node, "cost", None))
        if paid is not None:
            payer = getattr(node, "payer", None)
            whose = _dying_controller(read, payer) or _whose(read, node, payer)
            yield _link(
                read, step, "pay", "PayLife", whose, getattr(paid, "amount", None),
                surface="resolution",
            )  # fmt: skip
    elif route == "set":
        whose = _whose(read, node, getattr(node, "target", None))
        yield _link(read, step, "set", tag, whose, getattr(node, "amount", None))
    elif route == "exchange":
        first = getattr(node, "player_a", getattr(node, "player", None))
        whose = _whose(read, node, first)
        second = getattr(node, "player_b", MISSING)
        also = _whose(read, node, second) if second is not MISSING else ""
        yield _link(read, step, "exchange", tag, whose, None, also=also)
    elif route == "double":
        if tag_of(getattr(node, "target_kind", None)) == "LifeTotal":
            whose = _whose(read, node, getattr(node, "target", None))
            yield _link(read, step, "double", tag, whose, None)
    elif route == "token":
        yield from _token_links(read, step)


def link_dies(row: TokenRow) -> bool:
    """Whether a token's own ability waits for the token to go (a Wicked Role)."""
    return row.delivery == "triggered:dies"


def _token_links(read: _Read, step: _Step) -> Iterator[LifeLink]:
    """A predefined token whose own ability changes life (:data:`LIFE_TOKENS`,
    by its rule), one link a token row: who makes it is the shared read of
    the instruction's player (its ``owner``)."""
    from mtg_utils._analysis.links import how_many

    node = step.node
    name = next((n for n in token_names(node) if n in LIFE_TOKENS), "")
    if not name:
        return
    row = LIFE_TOKENS[name]
    maker = _whose(read, node, getattr(node, "owner", None))
    whose = maker if row.whose == "yours" else "theirs"
    link = _link(read, step, row.route, name, whose, row.amount)
    # a Role made by a chapter leaves that much later
    chapter = chapter_number(read.unit.node) if link_dies(row) else 0
    count = getattr(node, "count", None)
    made, made_kind, _ = count_amount(count)
    counts = link.amount_key
    if made_kind != "fixed" and not counts:
        # "create half X Food tokens, rounded up"; any other count stays one, a floor
        # (The Battle of Bywater counts the creatures its own sweep has left)
        key, times = how_many.amount_key(count, (), read.way.delivery)
        counts = key if times == 1 and key.startswith(how_many.X) else ""
    out = replace(
        link,
        made=made if made_kind == "fixed" else None,
        amount_key=counts,
        rule=f"{row.rule} + 111.2",
        delivery=f"granted:token:{row.delivery}",
        repeatable=False,
        per_player=row.whose == "theirs",
        mana_in=row.mana_in,
        tap=row.tap,
        spends_itself=True,
        # a Role leaves with the creature it is on (CR 704.5m): once, as that
        # creature leaves
        own_death=link_dies(row),
        chapter=chapter,
        option=option_of(read.tree, read.unit, node=node),
    )
    yield out
    if whose == "yours" and _with_an_opponent(read, node):
        yield replace(out, whose="theirs")


def _with_an_opponent(read: _Read, node: object) -> bool:
    """Whether an instruction read as yours is an opponent's too ("You and target
    opponent each create a Food token")."""
    return effect_owner_player_scope(read.root, node) == YOU_AND_OPPONENT_SCOPE


def _pairs(links: list[tuple[_Step, LifeLink]], key: str) -> list[LifeLink]:
    """``links`` with each drain's halves given one :attr:`LifeLink.pair`: a
    loss or damage to another player and a gain of yours in one body that no
    exclusive outcome sets apart."""
    out = [link for _step, link in links]
    for body in {step.body for step, _link in links}:
        here = [(i, link) for i, (s, link) in enumerate(links) if s.body == body]
        losses = [
            (i, link)
            for i, link in here
            if link.route in ("lose", "damage") and link.whose != "yours"
        ]
        gains = [
            (i, link)
            for i, link in here
            if link.route == "gain" and link.whose == "yours"
        ]
        for i, loss in losses:
            for j, gain in gains:
                if other_arm(loss.branch, gain.branch):
                    continue
                tag = f"{key}|{body}"
                out[i] = replace(out[i], pair=tag)
                out[j] = replace(out[j], pair=tag)
    return out


#: The word of a loss read beside its ability's mana (:func:`_rides_on_mana`).
RIDES_ON_MANA = "a mana ability's rider"


def _rides_on_mana(link: LifeLink, unit: AbilityUnit) -> bool:
    """Whether ``link`` is the opponents' loss beside the mana of one ability ("Add {R}.
    When you do, this creature deals 1 damage to each opponent"): it asks no use for the
    mana, so it is taken on every turn the ability can be paid for, never at the use
    rate of an ability of that cost (row R2L.rider.s3)."""
    return (
        link.whose == "theirs"
        and unit.origin == "ability"
        and unit.kind == "Activated"
        and not cost_mana_asked(getattr(unit.node, "cost", None))
        and any(tag_of(effect.node) == "Mana" for effect in unit.effects)
    )


def _this_way(link: LifeLink, unit: AbilityUnit) -> tuple[str, int] | None:
    """The kind of land ``link`` asks the card its line just moved to be, and how many
    cards of the library that one was picked from (:attr:`LifeLink.this_way`), where
    that kind is counted and is all it asks."""
    asked = [
        effect_wrapper_field(unit.node, effect.node, "condition")
        for effect in unit.effects
        if tag_of(effect.node) == link.verb
    ]
    if not link.conditional or [tag_of(c) for c in asked] != ["ZoneChangedThisWay"]:
        return None
    kinds = getattr(getattr(asked[0], "filter", None), "type_filters", None) or ()
    named = [str(k.inner) for k in kinds if getattr(k, "key", None) == "Subtype"]
    if len(named) != 1 or not having.land_kind(named[0]):
        return None
    milled = (
        fixed_count(getattr(n, "count", None)) or 0
        for n in unit.iter_typed()
        if tag_of(n) == "Mill"
    )
    return named[0], next(milled, 0)


def _unless_links(read: _Read) -> Iterator[LifeLink]:
    """The life an "unless [a player] pays N life" asks (phase's ``unless_pay``
    on an ability or an instruction: cumulative upkeep's payment, CR 702.24a:
    "you may pay [cost] for each age counter on it. If you don't, sacrifice
    it", which phase types as ``unless_pay``), a
    payment its payer may decline; who pays is the shared read of the payer
    slot. An ability the card gives another permanent asks that permanent's controller
    (CR 109.5: its "you"): "Enchanted creature has "... exile this creature unless you
    pay 2 life"". One of the two happens, and the removal number counts the exile in
    full, so the payment is no link beside it: where the creature may be yours ("All
    creatures have ...": Vile Consumption) too. Damage the payer has the card deal
    them in its place is a link: the removal number holds their choice."""
    given = {
        id(inner)
        for mod in iter_typed_nodes(read.root)
        if tag_of(mod) in ("GrantTrigger", "GrantAbility")
        for inner in iter_typed_nodes(mod)
    }
    for node in iter_typed_nodes(read.root):
        unless = getattr(node, "unless_pay", MISSING)
        if unless is MISSING or unless is None:
            continue
        paid = _pays_life(getattr(unless, "cost", None))
        whose = _whose(read, node, getattr(unless, "payer", None))
        hurt = getattr(getattr(unless, "cost", None), "effect", None)
        if tag_of(hurt) == "DealDamage" and isinstance(hurt, TypedMirrorNode):
            # "unless its controller has [this] deal damage to them" (Combustion Man)
            step = _Step(hurt, 0, None, delayed=False)
            much = getattr(hurt, "amount", None)
            yield _link(
                read, step, "damage", "DealDamage", whose, much, surface="unless"
            )
        if paid is None:
            continue
        if whose == "yours" and id(node) in given:
            continue
        step = _Step(paid, 0, None, delayed=False)
        cost = unless.cost
        # "for each age counter on it" (a ``PerCounter`` cost): counted
        count = cost if tag_of(cost) == "PerCounter" else getattr(paid, "amount", None)
        yield _link(read, step, "pay", "PayLife", whose, count, surface="unless")


def _root_links(read: _Read, key: str) -> list[LifeLink]:
    steps = _steps(read.root)
    found = [
        (step, _object_sided(read, steps, at, link))
        for at, step in enumerate(steps)
        for link in _step_links(read, step)
    ]
    return [*_pairs(found, key), *_unless_links(read)]


def _object_sided(read: _Read, steps: list[_Step], at: int, link: LifeLink) -> LifeLink:
    """``link``, where its player is the controller of an object the ability
    names, with whose that object can be (:attr:`LifeLink.target_side`)."""
    if link.whose != "controller_of":
        return link
    earlier = [prior.node for prior in steps[:at]]
    controller = any(
        tag_of(getattr(steps[at].node, name, None)) == "ParentTargetController"
        for name in ("target", "player")
    )
    side = object_side(read.root, earlier, controller=controller)
    return replace(link, target_side=side)


#: Where a cost concept merged onto a spell's unit comes from
#: (``ConceptNode.cost_surface``) -> :attr:`LifeLink.surface`.
_SURFACES: dict[str, str] = {
    "": "additional",
    "alternative": "alternative",
    "keyword": "keyword",
}


def _cost_links(tree: ConceptTree, unit: AbilityUnit, way: _Way) -> Iterator[LifeLink]:
    """The life a unit's own costs pay (CR 119.4): an activation cost's, a
    spell's additional, alternative or keyword cost's (``unit.costs``)."""
    leaves: list[tuple[object, str]] = []
    options: dict[int, Option | None] = {}
    if way.ability is not None:
        paid = _pays_life(getattr(way.ability, "cost", None))
        if paid is not None:
            leaves.append((paid, "activation"))
    for concept in unit.costs:
        paid = _pays_life(concept.node)
        surface = _SURFACES.get(concept.cost_surface)
        # an upkeep or echo payment is its trigger's "unless", read there
        # (:func:`_unless_links`)
        if paid is not None and surface and all(paid is not p for p, _s in leaves):
            leaves.append((paid, surface))
            options[id(paid)] = option_of(tree, unit, node=concept.node)
    for leaf, surface in leaves:
        amount, kind, counts = count_amount(getattr(leaf, "amount", None))
        yield LifeLink(
            card=tree.name,
            route="pay",
            rule=ROUTES["pay"],
            verb="PayLife",
            whose="yours",
            amount=amount,
            amount_kind=kind,
            counts=counts,
            delivery=way.delivery,
            repeatable=way.repeatable,
            surface=surface,
            option=options.get(id(leaf)),
            **_record_facts(tree, leaf, "PayLife", share="you"),
        )


def _paid_key(qty: object) -> str:
    """The key of a static's life payment: "its mana value" is the spell's."""
    from mtg_utils._analysis.links import how_many

    own = tag_of(getattr(qty, "qty", None)) == "SelfManaValue"
    return how_many.VALUE + how_many.SPELL if own else ""


def _static_links(tree: ConceptTree, unit: AbilityUnit) -> Iterator[LifeLink]:
    """A static's play permission paid in life ("If you cast a spell this way,
    pay life equal to its mana value rather than pay its mana cost" — Bolas's
    Citadel: the mode's ``alt_cost``), and a keyword of :data:`KEYWORD_ROUTES`
    a static grants the permanents it names ("Equipped creature has deathtouch
    and lifelink" — Basilisk Collar), whose the holder's controller is."""
    for sdef in iter_static_defs(unit.node):
        for mod in list_field(sdef, "modifications"):
            keyword = getattr(mod, "keyword", None)
            if tag_of(mod) != "AddKeyword" or not isinstance(keyword, str):
                continue
            if keyword not in KEYWORD_ROUTES:
                continue
            rule, route = KEYWORD_ROUTES[keyword]
            yield LifeLink(
                card=tree.name,
                route=route,
                rule=rule,
                verb=keyword,
                whose=holder_whose(tree, getattr(sdef, "affected", None)),
                amount=None,
                amount_kind="counted",
                counts="DamageDealt",
                delivery="granted:keyword",
                repeatable=True,
                **_record_facts(tree, sdef, keyword, share="you"),
            )
        variant = getattr(sdef, "mode", None)
        inner = variant.inner if isinstance(variant, MirrorVariant) else None
        paid = _pays_life(getattr(inner, "alt_cost", None))
        if paid is None:
            continue
        amount, kind, counts = count_amount(getattr(paid, "amount", None))
        yield LifeLink(
            card=tree.name,
            route="pay",
            rule=ROUTES["pay"],
            verb="PayLife",
            whose="yours",
            amount=amount,
            amount_kind=kind,
            counts=counts,
            amount_key=_paid_key(getattr(paid, "amount", None)),
            delivery="static",
            repeatable=True,
            surface="static",
            **_record_facts(tree, sdef, "PayLife", share="you"),
        )


@dataclass(frozen=True)
class Granted:
    """One ability ``unit`` hands out (:func:`granted_roots`): the root its
    instructions are read from, how it is delivered, whose its "you" is, the
    ability whose cost is paid each use, and its ordinal among them."""

    root: TypedMirrorNode
    way: _Way
    holder: str
    ability: object
    ordinal: int
    #: The handed-out trigger itself (its event and filters), else ``None``.
    trigger: object = None
    #: It goes off as the token just made that has it leaves
    #: (``reads.is_made_tokens_end``).
    own_death: bool = False
    #: The instruction that makes the token that has it, else ``None``.
    token: object = None
    #: Whether what has it is the one object the card is attached to.
    borne: bool = False
    #: Whether each creature of yours has it for the turn, and it goes off as that
    #: creature attacks ("creatures you control gain 'Whenever this creature attacks,
    #: you gain 1 life'").
    each_attacker: bool = False


def granted_roots(tree: ConceptTree, unit: AbilityUnit) -> Iterator[Granted]:
    """The abilities ``unit`` hands out: a static's grant to the permanents it
    names, an emblem's, and a made token's own ability, as the card-draw links
    read them (``draws._granted_links``); shared by the life and counter
    families."""
    seen: set[int] = set()
    holders: list[tuple[object, str, str, object]] = []
    for node in unit.iter_typed():
        if tag_of(node) == "Token":
            side = token_creator_side(unit, node)
            whose = {"you": "yours", "opponents": "theirs"}.get(side or "", "either")
            holders += [
                (s, whose, "token", node) for s in list_field(node, "static_abilities")
            ]
        elif tag_of(node) == "CreateEmblem":
            holders.append((node, "yours", "emblem", node))
    holders += [
        (sdef, holder_whose(tree, affected, unit), "granted", affected)
        for sdef in iter_static_defs(unit.node)
        for affected in (getattr(sdef, "affected", None),)
    ]
    for container, holder, kind, given_to in holders:
        for body_kind, body in iter_nested_granted_bodies(container):
            if id(body) in seen:
                continue
            seen.add(id(body))
            ability = None
            if body_kind == "trigger":
                root = getattr(body, "execute", None)
                delivery = "emblem" if kind == "emblem" else f"granted:{kind}"
                if kind == "granted":
                    delivery = "granted:triggered"
            else:
                root = body
                activated = getattr(body, "kind", None) in (None, MISSING, "Activated")
                ability = body if activated else None
                own = "activated" if activated else "other"
                delivery = f"granted:{'token' if kind == 'token' else own}"
            if not isinstance(root, TypedMirrorNode):
                continue
            way = _Way(delivery, repeatable=True, ability=ability)
            if kind == "token" and legacy.is_its_own_arrival(body):
                # "When this token enters, ...": as often as the token is made
                way = _unit_way(tree, unit)
            yield Granted(
                root,
                way,
                holder,
                ability,
                len(seen),
                body if body_kind == "trigger" else None,
                is_made_tokens_end(body, given_to),
                given_to if kind == "token" else None,
                kind == "granted"
                and unit.origin == "static"
                and how_often.on_its_bearer(given_to),
                unit.origin != "static"
                and filter_controller(given_to) == "You"
                and plain_creatures(given_to)
                and getattr(body, "mode", None) == "Attacks"
                and tag_of(getattr(body, "valid_card", None)) == "SelfRef",
            )


def _hobbles(tree: ConceptTree) -> bool:
    """Whether the card's own Aura takes its bearer out of the fight or takes its
    abilities (``locks``): it goes on an opponent's creature, whose controller then
    holds what the Aura hands out (CR 602.2: Compulsory Rest, Sugar Coat)."""
    from mtg_utils._analysis.links.locks import lock_links

    return any(
        tag_of(getattr(sdef, "affected", None)) == "AttachedTo"
        or "EnchantedBy" in filter_predicates(getattr(sdef, "affected", None))
        for unit in tree.units
        for sdef in iter_static_defs(unit.node)
    ) and bool(lock_links(tree))


def _a_holder(unit: AbilityUnit, holder: str) -> tuple[Gate, ...]:
    """The gate of an ability a static hands to a kind of permanent of yours ("Other
    Caves you control have '{T}, Pay 1 life: Add one mana of any color'", Forgotten
    Monument): you have one to use it; ``()`` where the kind is not read."""
    from mtg_utils._analysis.links import holds  # they read this family
    from mtg_utils._analysis.links.gates import Gate

    if unit.origin != "static" or holder != "yours":
        return ()
    held = holds.kind_held(getattr(unit.node, "affected", None))
    if held is None:
        return ()
    parts = held[0].split(" & ")
    # a Cave is a land by its type (CR 205.3i): the count of its kind holds no more
    kind = " & ".join(p for p in parts if p != "Type:Land") or held[0]
    return (Gate(kind, 1, itself=not held[1]),)


def _granted_links(
    tree: ConceptTree, unit: AbilityUnit, mode: int | None, key: str
) -> Iterator[LifeLink]:
    """The links of abilities ``unit`` hands out (:func:`granted_roots`)."""
    from mtg_utils._analysis.links import how_many  # it reads this family

    for granted in granted_roots(tree, unit):
        ability = granted.ability
        holder = granted.holder
        if holder == "chosen" and _hobbles(tree):
            holder = "theirs"
        read = _Read(
            tree, unit, granted.root, granted.way, mode, holder, granted.trigger
        )
        cost = ability_cost(getattr(ability, "cost", None)) if ability else None
        paid = _pays_life(getattr(ability, "cost", None)) if ability else None
        made = legacy.chosen_at_random(tree, granted.token)
        theirs = granted.token is None and how_many.their_dead_come_back(unit)
        if paid is not None:
            # a handed-out ability's own cost of life ("All Slivers have
            # 'Pay 2 life: …'"), paid by the holder's controller
            step = _Step(paid, 0, None, delayed=False)
            pays = _link(
                read, step, "pay", "PayLife", _as_holder("yours", holder),
                getattr(paid, "amount", None), surface="activation",
            )  # fmt: skip
            yield replace(pays, waits_for=_a_holder(unit, holder))
        for link in _root_links(read, f"{key}|granted:{granted.ordinal}"):
            yield replace(
                link,
                mana_in=cost.mana if cost is not None else 0,
                tap=cost.tap if cost is not None else False,
                spends_itself=cost.spends_itself if cost is not None else False,
                own_death=granted.own_death or link.own_death,
                given_event=how_often.of_another(
                    tree,
                    granted.token,
                    granted.trigger,
                    borne=granted.borne,
                    ends=granted.own_death,
                    theirs=holder == "theirs",
                ),
                holders=how_many.THEIR_DEAD
                if theirs
                else having.ATTACKING * granted.each_attacker,
                branch=made + link.branch,
            )


def _drunk_outside_combat(
    tree: ConceptTree, links: Sequence[LifeLink]
) -> list[LifeLink]:
    """The life a creature with a printed lifelink gains from the damage its own lines
    deal each opponent (CR 702.15b: any damage by its source, not combat's alone)."""
    if "Lifelink" not in tree.card_keywords:
        return []
    rule, route = KEYWORD_ROUTES["Lifelink"]
    return [
        replace(link, route=route, rule=rule, verb="GainLife", whose="yours")
        for link in links
        if link.verb == "DamageEachPlayer"
        and link.whose == "theirs"
        and not link.delivery.startswith("granted")
    ]


def _keyword_links(tree: ConceptTree) -> Iterator[LifeLink]:
    """The links a keyword's own rule makes (:data:`KEYWORD_ROUTES`): lifelink,
    a gain of the damage the card deals, whenever it deals it."""
    for keyword in tree.card_keywords:
        row = KEYWORD_ROUTES.get(keyword)
        if row is None:
            continue
        rule, route = row
        yield LifeLink(
            card=tree.name,
            route=route,
            rule=rule,
            verb=keyword,
            whose="yours",
            amount=None,
            amount_kind="counted",
            counts="DamageDealt",
            delivery="keyword",
            repeatable=True,
            ability=f"{tree.name}|kw:{keyword}",
            **_record_facts(tree, None, keyword, share="you", keyword=keyword),
        )


def _asks_a_lone_attacker(unit: AbilityUnit) -> bool:
    """Whether an activated ability targets a creature that is attacking alone (it is
    activated only with a legal target: CR 602.2b, 601.2c)."""
    return unit.origin == "ability" and any(
        "AttackingAlone" in filter_predicates(getattr(c.node, "target", None))
        for c in unit.effects
    )


def _unit_links(
    tree: ConceptTree, unit: AbilityUnit, mode: int | None, key: str
) -> list[LifeLink]:
    """The links of one unit: its instructions, its costs, its statics' play
    permissions, then the abilities it hands out."""
    way = _unit_way(tree, unit)
    read = _Read(tree, unit, unit.node, way, mode)
    paid = ability_cost(getattr(way.ability, "cost", None)) if way.ability else None
    replaces = replacement_event_tag(unit.node) if unit.origin == "replacement" else ""
    mana_in = paid.mana if paid else (tree.cmc if way.delivery == "spell" else 0)
    own = [
        *_root_links(read, key),
        *_cost_links(tree, unit, way),
        *(_static_links(tree, unit) if unit.origin == "static" else ()),
    ]
    return [
        # a predefined token's own ability asks its own cost (its row's)
        link
        if link.verb in LIFE_TOKENS
        else replace(
            link,
            # an alternative cost is paid "rather than paying its mana cost"
            # (CR 118.9; flashback 702.34a, warp 702.185a: alternative costs
            # too), so a life payment of one asks none of the spell's mana
            mana_in=0 if link.surface in _INSTEAD_OF_MANA else mana_in,
            tap=paid.tap if paid else False,
            spends_itself=paid.spends_itself if paid else False,
            from_hand=getattr(unit.node, "activation_zone", None) == "Hand",
            replaces=replaces,
            lone_attacker=way.delivery == "activated" and _asks_a_lone_attacker(unit),
        )
        for link in own
    ] + list(_granted_links(tree, unit, mode, key))


_USE_FIELDS: frozenset[str] = frozenset(USE_FACTS)

#: phase's ``damage_kind`` of a trigger on combat damage (CR 510.2).
_COMBAT_DAMAGE_KIND = "Combat"

#: The card's own combat events that are combat damage it deals
#: (``deaths.COMBAT_EVENTS``; ``Board.combat_rate``).
_COMBAT_DAMAGE: frozenset[str] = frozenset({"damage_player", "damage_creature"})


def _by_caster(
    tree: ConceptTree, unit: AbilityUnit, link: LifeLink
) -> tuple[LifeLink, ...]:
    """``link`` of a "whenever a player casts ..., ... to that player" as its two
    halves, your casts and the opponents' (:attr:`LifeLink.casts`; the coordinator's
    G709.3), each a link of its own side; ``link`` alone for any other. "If it's not
    their turn" (Scytheclaw Raptor) has your half too, a spell yours to hold
    (``life_impact.yours_to_hold``): each half at its counted share of the hits. A kind
    no file counts reads every cast, held to the one condition value; a cast from
    another zone stays as it is, unread (Ash Zealot, opened)."""
    from mtg_utils._analysis.links.cost_impact import kind_of
    from mtg_utils._analysis.links.waits import unit_cast_waits

    if link.delivery == "triggered:enters" and _their_land_enters(unit):
        return (replace(link, casts=f"theirs:{LAND_PLAYED}"),)
    if link.whose not in ("each", "either"):
        return (link,)
    waits = unit_cast_waits(tree, 0, unit)
    if not waits:
        return (link,)
    wait = waits[0]
    if wait.whose != "any" or wait.origin not in ("", "Equals:Hand") or wait.owner:
        return (link,)
    kinds = tuple(t for t in wait.types if t != "Card")
    kind = kind_of(kinds, wait.narrowed)
    known = bool(kind) and not kind.startswith("colour:")
    asked = getattr(unit.node, "condition", None)
    off = tag_of(asked) == "Not" and _on_their_turn(getattr(asked, "condition", None))
    half = replace(
        link,
        casts_off=off,
        conditional=not known or (link.conditional and not off),
    )
    kind = kind if known else (kind_of(kinds, ()) or "all")
    theirs = replace(half, whose="theirs", casts=f"theirs:{kind}")
    return (replace(half, whose="yours", casts=f"yours:{kind}"), theirs)


#: The kind of :attr:`LifeLink.casts` that is a land played.
LAND_PLAYED = "land played"


def _their_land_enters(unit: AbilityUnit) -> bool:
    """Whether the trigger waits for any land of an opponent's (Polluted Bonds)."""
    watched = getattr(unit.node, "valid_card", None)
    return (
        filter_controller(watched) == "Opponent"
        and tuple(filter_core_types(watched)) == ("Land",)
        and not filter_predicates(watched)
    )


def _on_their_turn(condition: object) -> bool:
    """Whether a condition is "it's their turn" of the player the trigger names."""
    return (
        tag_of(condition) == "DuringPlayersTurn"
        and tag_of(getattr(condition, "player", None)) == "TriggeringPlayer"
    )


def _tree_links(tree: ConceptTree) -> tuple[LifeLink, ...]:
    """Every unit's links and the keywords'; each own-unit link with its
    unit's use facts, its ability key and the conservative rule's words."""
    modes = spell_modes(tree)
    held = set(card_blockers(tree))
    out: list[LifeLink] = []
    for index, unit in enumerate(tree.units):
        if waits_for_a_nth_counter(unit):
            continue
        key = line_key(tree, index, unit)
        own = _unit_way(tree, unit).delivery
        rated = drawing_players(unit, controller_is_you=True)
        blockers = [
            word
            for word in ability_blockers(tree, unit)
            # an event the rules give a rate for (:attr:`LifeLink.rated_by`),
            # as the mana links read it
            if not (rated and word.startswith("the event "))
        ]
        combat_damage = (
            unit.origin == "trigger"
            and getattr(unit.node, "damage_kind", None) == _COMBAT_DAMAGE_KIND
        )
        facts = {
            k: v
            for k, v in with_its_own_death(
                unit_use_facts(tree, unit), tree, unit
            ).items()
            if k in _USE_FIELDS
        }
        once = is_self_cast_trigger(unit)
        made = (
            half
            for link in _unit_links(
                tree, unit, modes.get(id(unit)), f"{tree.name}|{index}"
            )
            for half in _by_caster(tree, unit, link)
        )
        for link in made:
            delivery = "activated" if link.delivery == "loyalty" else link.delivery
            words = list(delivery_blockers(delivery, repeatable=link.repeatable))
            # a token the card's own attack makes while its ability has made it
            # a creature: one each time that trigger goes off
            attacked = link.delivery.startswith("granted:token") and (
                "animation" in facts
            )
            if attacked:
                link = replace(  # noqa: PLW2901
                    link,
                    animation=facts["animation"],
                    sick=bool(facts.get("sick")),
                    combat="attacks",
                    spends_itself=False,
                )
                words = []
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
                link = replace(  # noqa: PLW2901
                    link,
                    rated_by=f"draws:{rated}" if rated else "",
                    combat_damage=combat_damage or link.combat in _COMBAT_DAMAGE,
                )
            elif late := ultimate_cost(tree, unit):
                link = replace(link, **late)  # noqa: PLW2901
            if link.casts:
                # its event is counted, and what it asks is asked of each cast
                counted = ("the event ", "a cond", "a watched object ")
                words = [w for w in words if not w.startswith(counted)]
            elif link.conditional:
                words.append(legacy.A_CONDITION)
            if link.replaces == "Draw" and link.whose == "yours":
                # what comes with a draw your draw step brings each turn, as the
                # card-draw links read it (CR 504.1)
                words = [w for w in words if not w.startswith("the delivery ")]
                link = replace(link, rated_by="draws:you")  # noqa: PLW2901
            repeatable = link.repeatable and not link.spends_itself
            if (once and link.delivery == own) or (
                repeatable and held - {"it asks an upkeep cost", "it needs crew"}
            ):
                repeatable = False
            if attacked:
                repeatable = True
            five = five_colours.handed(link, tree, unit)
            moved = _this_way(link, unit)
            out.append(
                replace(
                    five,
                    repeatable=repeatable and five is link,
                    ability=key,
                    unit=f"{tree.name}|{index}",
                    option=link.option or option_of(tree, unit, mode=link.mode),
                    cast=unit.origin == "ability" and unit.kind == "Spell",
                    from_hand=link.from_hand or "|hand:" in key,
                    this_way=moved,
                    use_kind="" if _rides_on_mana(link, unit) else five.use_kind,
                    conditional=link.conditional and moved is None,
                    unpriced=tuple(
                        w
                        for w in dict.fromkeys(words)
                        if moved is None or w != "a condition"
                    ),
                )
            )
    out.extend(_drunk_outside_combat(tree, out))
    out.extend(_keyword_links(tree))
    return tuple(out)


def life_links(tree: ConceptTree) -> tuple[LifeLink, ...]:
    """Every way one tree's text changes a player's life total. Walked once a
    tree (``reads.memo_on``)."""
    return memo_on(tree, "_xw_life_links", _tree_links)


#: The layouts whose second face the card reaches only by transforming or
#: flipping it (``draws``' reading: CR 712.2, 710.2).
_TURNED_LAYOUTS: frozenset[str] = frozenset({"transform", "flip", "meld"})


@card_read("life_links")
def card_life_links(card: dict) -> tuple[LifeLink, ...]:
    """:func:`life_links` over every face's tree of ``card``; a link on a face
    the card reaches only by transforming says so (``back_face``). Then the
    life a land-drop face may pay to enter untapped
    (:func:`_entry_payment_links`)."""
    front = str(card.get("name") or "").split(" // ")[0]
    turned = card.get("layout") in _TURNED_LAYOUTS
    made = tuple(
        replace(
            link,
            back_face=True,
            unpriced=tuple(dict.fromkeys((*link.unpriced, "it transforms first"))),
        )
        if turned and tree.name != front
        else link
        for tree in trees_for(dict(card))
        for link in as_often(of_its_half(tree, life_links(tree)), "amount")
    )
    return made + tuple(
        link
        for tree in land_drop_faces(card)
        for link in of_its_half(tree, _entry_payment_links(tree))
    )


#: :attr:`LifeLink.surface` of the life a land-drop face may pay to enter
#: untapped (:func:`_entry_payment_links`).
ENTRY_PAYMENT = "replacement"


def _entry_payment_links(tree: ConceptTree) -> Iterator[LifeLink]:
    """The life a face played as a land drop may pay to enter untapped ("As
    this land enters, you may pay 2 life. If you don't, it enters tapped" —
    Hallowed Fountain; 3 — The Black Gate, Agadeem, the Undercrypt; CR 119.4,
    614.1d): one ``pay`` link per such replacement of the face's own
    (``card_classify.tapped_entries`` read by ``reads.life_to_enter_untapped``,
    the amount read from the tree), surface :data:`ENTRY_PAYMENT`, keyed to the
    replacement's unit. The owner's decision 2 of 2026-12-16: the player pays
    when the mana has a use, so the land loses no mana (its tapped-entry mana
    link reads 0 with ``mana.SHOCK_WORD``) and the life number counts the
    life (``life_impact.entry_payment``)."""
    for entry in tapped_entries(tree):
        life = life_to_enter_untapped(entry.unit)
        if life is None:
            continue
        yield LifeLink(
            card=tree.name,
            route="pay",
            rule=ROUTES["pay"],
            verb="PayLife",
            whose="yours",
            amount=life,
            amount_kind="fixed",
            counts="",
            delivery="replacement",
            repeatable=False,
            surface=ENTRY_PAYMENT,
            replaces="Moved",
            ability=ability_key(tree, entry.index, entry.unit),
            unit=f"{tree.name}|{entry.index}",
        )
