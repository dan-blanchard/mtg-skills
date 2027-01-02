"""The card family: every way a card's own text puts cards at a player's disposal.

CR 121.1: "A player draws a card by putting the top card of their library into
their hand." CR 121.5: "If an effect moves cards from a player's library to that
player's hand without using the word 'draw,' the player has not drawn those
cards." CR 601.3: "A player can begin to cast a spell only if a rule or effect
allows that player to cast it"; CR 116.2a: a player plays a land "from the zone
it was in (usually that player's hand)". CR 701.22a / 701.25a: to scry or
surveil N is to "look at the top N cards of your library" and put them back,
on the bottom or into the graveyard.

* :func:`draw_links` — one :class:`DrawLink` per way one tree's text draws
  cards, puts cards into a hand from a library, a graveyard, exile or outside
  the game, lets a player play cards from outside their hand, makes a token
  whose own ability draws or explores (a Clue, a Blood, a Map), or lets a player
  choose among the top cards of a library with no card gained (scry, surveil,
  look and reorder, a tutor to the top). Each with the facts a number or a row
  would ask: how many, against what it takes from the hand, whose, how
  delivered, what it costs, how long a play lasts.
* :func:`card_draw_links` — the same over every face of a card.

Nothing here rules a card in or out (ADR-0070), and nothing reads these links
yet: the views over them are ``links.labels.gains_cards``,
``links.labels.gains_cards_by_own_target`` and ``links.labels.selects_cards``.
:data:`EFFECT_READS`,
:data:`UNREAD_DRAW_EFFECTS` and :data:`NO_DRAW_EFFECTS` partition phase's closed
``Effect`` enum (the roster gate in ``test_links_draws``); no row names a card.
phase's static modes and replacement events have no closed roster in the
mirror (a static's ``mode`` is a plain string or a one-key variant; a
replacement's ``event`` a plain string), so :data:`STATIC_ROUTES` is rows with
no gate, and every replacement's body is read whatever its event.

The owner's rulings of 2026-12-01 (ADR-0070's card-family amendment) are for the
number that will read these links; each fact below is one a ruling asks for.
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Iterable, Iterator, Sequence
from contextvars import ContextVar
from dataclasses import dataclass, replace
from typing import TYPE_CHECKING, Any, NamedTuple, cast

from mtg_utils._analysis.card_reads import card_read
from mtg_utils._analysis.links import how_often, legacy, terms
from mtg_utils._analysis.links.choices import (
    Option,
    additional_cost,
    aimed_at_yours,
    as_often,
    offered,
    option_of,
    price_arms,
    spell_modes,
)
from mtg_utils._analysis.links.deaths import (
    USE_FACTS,
    ability_blockers,
    card_blockers,
    delivery_blockers,
    has_haste,
    host_side,
    line_key,
    ultimate_cost,
    unit_delivery,
    unit_use_facts,
    with_its_own_death,
)
from mtg_utils._analysis.links.five_colours import COLOURS
from mtg_utils._analysis.links.how_often import Event
from mtg_utils._analysis.links.outcomes import (
    CONDITIONED,
    Branch,
    decides,
    other_arm,
)
from mtg_utils._analysis.links.supplies import Uses, add_spends, fewer_uses
from mtg_utils._card_ir.crosswalk.core import walk_effect_chain
from mtg_utils._card_ir.crosswalk.reads import (
    BASIC_LAND_TYPE_COLORS,
    DONE_CONDITIONS,
    OPPONENT_CHOOSERS,
    SEARCH_COUNT_CAP,
    WAITS_NTH,
    ability_cost,
    asks_own_name,
    bought_with_a_card,
    cast_trigger_breadth,
    chooser_tag,
    chooses_of_the_shown,
    controller_paid_cost_leaves,
    counted_cast_zones,
    delayed_trigger_conditions,
    drawing_players,
    effect_child_items,
    effect_delayed_on_attack,
    effect_doer,
    effect_in_choice,
    effect_owner_condition,
    effect_owner_optional,
    effect_owner_otherwise,
    effect_owner_player_scope,
    effect_player_reach,
    effect_scope_failed,
    effect_takes_any_number,
    effect_wrapper_field,
    escaped_by_a_paid_cost,
    exclusive_arms,
    exiles_until_host_leaves,
    filter_controller,
    filter_controller_side,
    filter_core_types,
    filter_inzone_zones,
    filter_keywords,
    filter_mana_value_ceiling,
    filter_mana_value_floor,
    filter_mana_values,
    filter_non_types,
    filter_predicates,
    filter_subtypes,
    fixed_count,
    given_as_offered,
    given_instead,
    gives_up_its_granter,
    instruction_player,
    is_its_own_end,
    is_made_tokens_end,
    is_self_cast_trigger,
    is_self_enters_trigger,
    iter_cost_leaves,
    iter_nested_granted_bodies,
    iter_static_defs,
    iter_typed_nodes,
    its_own_event,
    lent_for_a_turn,
    linked_exile_uses,
    list_field,
    memo_on,
    milled_set,
    once_with_its_removal,
    permission_play_limit,
    power_threshold_preds,
    replacement_event_tag,
    restricting_conditions,
    revealed_card_types,
    static_mode_tag,
    tag_of,
    token_creator_side,
    trigger_def_event,
    triggers_only_once,
    unit_repeats,
    waits_for_a_nth_counter,
    watches_own_action,
    works_only_from_graveyard,
    zone_change_origins,
)
from mtg_utils._card_ir.mirror import EFFECT_VARIANTS
from mtg_utils._card_ir.mirror.runtime import MISSING, MirrorVariant, TypedMirrorNode
from mtg_utils._card_ir.oracle.slots import OUR_EFFECTS
from mtg_utils._card_ir.paid_costs import ANY_NUMBER, cost_count
from mtg_utils._card_ir.recovery import escaped_discard, parked_discard
from mtg_utils._card_ir.trees import trees_for

if TYPE_CHECKING:
    from mtg_utils._analysis.links.gates import Gate
    from mtg_utils._analysis.links.own_counts import Use
    from mtg_utils._card_ir.crosswalk.core import AbilityUnit, ConceptTree

#: Where the land a land returns to its player's hand comes from (:func:`_land_back`).
BATTLEFIELD = "Battlefield"
#: route -> the rule it rests on (each looked up with ``rules-lookup``).
ROUTES: dict[str, str] = {
    # 121.1 above.
    "draw": "CR 121.1",
    # 121.5 above: a search (701.23a), a dig, a return from a graveyard or
    # exile, a card from outside the game (108.3b), a land an explore reveals
    # (701.44a) puts a card in a hand and draws nothing.
    "to_hand": "CR 121.5",
    # 601.3 above (a cast from anywhere needs an effect that allows it) and
    # 116.2a (a land played from the zone it is in). Glossary "Play": "To play
    # a card is to play that card as a land or cast that card as a spell".
    "play": "CR 601.3 + 116.2a",
    # 111.2: "The player who creates a token is its owner." The token's own
    # ability is its rule's (:data:`CARD_TOKENS`).
    "token": "CR 111.2",
    # 701.20e: "Some effects instruct a player to look at one or more cards";
    # scry 701.22a, surveil 701.25a, clash 701.30a, a put on top 401.4.
    "select": "CR 701.20e",
    # 701.9a: "To discard a card, move it from its owner's hand to that
    # player's graveyard." A card a player's hand LOSES by the card's text that
    # no gain of that player's in the same body carries (a loot's, a rummage's,
    # a wheel's discards are that gain's ``discards`` / ``hand``): a discard
    # (701.9b: the affected player chooses, or at random, or another player
    # chooses), or a card exiled from a revealed hand (701.20a, 701.20b).
    "discard": "CR 701.9a",
}


@dataclass(frozen=True)
class TokenRow:
    """What a predefined token's own ability does, from its rule (phase's
    ``Token`` node names the token and carries no ability for it)."""

    rule: str
    #: Cards its ability draws (0 for a Map, which explores).
    draws: int
    #: Whether its ability makes a creature explore (CR 701.44a).
    explores: bool
    #: The mana its ability asks.
    mana_in: int
    tap: bool
    #: Cards its ability discards as a cost.
    discards: int
    #: Whether it is activated only as a sorcery.
    sorcery: bool = False


#: The predefined tokens whose own ability puts a card at its controller's
#: disposal (CR 111.10), each with its defining subrule.
CARD_TOKENS: dict[str, TokenRow] = {
    # 111.10f: "a colorless Clue artifact token with '{2}, Sacrifice this
    # token: Draw a card.'"
    "Clue": TokenRow(
        rule="CR 111.10f", draws=1, explores=False, mana_in=2, tap=False, discards=0
    ),
    # 111.10g: "'{1}, {T}, Discard a card, Sacrifice this token: Draw a card.'"
    "Blood": TokenRow(
        rule="CR 111.10g", draws=1, explores=False, mana_in=1, tap=True, discards=1
    ),
    # 111.10s: "'{1}, {T}, Sacrifice this token: Target creature you control
    # explores. Activate only as a sorcery.'"
    "Map": TokenRow(
        rule="CR 111.10s",
        draws=0,
        explores=True,
        mana_in=1,
        tap=True,
        discards=0,
        sorcery=True,
    ),
}

#: The Role tokens whose own trigger lets their controller choose among the top cards as
#: the creature they are on attacks, each with its defining subrule and the cards seen.
#: 111.10n: "Enchanted creature gets +1/+1 and has 'Whenever this creature attacks, scry
#: 1.'"
ROLE_SELECTS: dict[str, tuple[str, int]] = {"Sorcerer Role": ("CR 111.10n", 1)}

#: Keyword abilities whose own rule puts a card at its controller's disposal,
#: which phase leaves to its engine (no effect node carries them): keyword ->
#: (defining subrule, route). 702.85a: cascade exiles "until you exile a
#: nonland card whose mana value is less than this spell's mana value. You may
#: cast that card without paying its mana cost".
KEYWORD_ROUTES: dict[str, tuple[str, str]] = {
    "Cascade": ("CR 702.85a", "play"),
}

#: phase effect tag -> what it is read as: a route (:data:`ROUTES`), or
#: ``takes`` — a card leaving its player's hand in the same ability, read as a
#: fact of the links beside it (a discard, a put-back), never a link itself.
EFFECT_READS: dict[str, str] = {
    "Draw": "draw",
    # 701.50a: the permanent's controller "draws a card, then discards a card".
    "Connive": "draw",
    # 702.174e: "'Gift a card' means the effect is 'The chosen player draws a
    # card.'"; 702.174a: the chosen player is an opponent. Read for the
    # ``Card`` kind only.
    "GiftDelivery": "draw",
    "ChangeZone": "to_hand",
    "ChangeZoneAll": "to_hand",
    "Dig": "to_hand",
    "RevealUntil": "to_hand",
    "SearchLibrary": "to_hand",
    "SearchOutsideGame": "to_hand",
    "SeparateIntoPiles": "to_hand",
    "Explore": "to_hand",
    "ExploreAll": "to_hand",
    # 701.57a: cast it free, "If you don't cast it, put that card into your
    # hand": the card is gained either way.
    "Discover": "to_hand",
    # 701.48a: a discard and a draw, or a Lesson from outside the game.
    "Learn": "to_hand",
    # Read with the search or dig it follows: who chooses, how many are kept.
    "ChooseFromZone": "to_hand",
    # Read only where its cards are in a graveyard (``reads.graveyard_recursion``'s
    # legacy shape: Deliver Unto Evil); a permanent returned is the leave
    # family's.
    "Bounce": "to_hand",
    # 726.2: "At the beginning of the monarch's end step, that player draws a
    # card."
    "BecomeMonarch": "draw",
    "ExileTop": "play",
    "ExileFromTopUntil": "play",
    "GrantCastingPermission": "play",
    "CastFromZone": "play",
    "CastCopyOfCard": "play",
    "FreeCastFromZones": "play",
    # 702.75a: one of the top N exiled face down, played later.
    "HideawayConceal": "play",
    # 701.16a: "'Investigate' means 'Create a Clue token.'"
    "Investigate": "token",
    "Token": "token",
    "Scry": "select",
    "Surveil": "select",
    "PutAtLibraryPosition": "select",
    "Clash": "select",
    "Discard": "takes",
    "DiscardCard": "takes",
    "ChooseDrawnThisTurnPayOrTopdeck": "takes",
    # Digital-only instructions, read where the card goes into a hand
    # (:data:`DIGITAL_TO_HAND`).
    "Seek": "to_hand",
    "Conjure": "to_hand",
    "DraftFromSpellbook": "to_hand",
}

#: The digital-only instructions read as cards put into a hand: tag -> (the
#: rule it rests on, :attr:`DrawLink.from_zone`). The owner's decision 70 of
#: 2026-12-18: a card put into YOUR OWN hand by a seek, a conjure or a draft
#: from a spellbook is one card gained, stated, as a draw is (none is a draw by
#: the rules, CR 121.1). The rules file's digital supplement defines them (the
#: Comprehensive Rules have no such rules): DD3.1 seek "chooses, at random, a
#: card matching the specified criteria from the seeking player's library and
#: puts it into that player's hand" (a move without the word "draw", CR
#: 121.5); DD2.1 conjure "creates one or more actual cards that were not in the
#: player's deck or sideboard"; DD5.1 a spellbook's cards "exist outside the
#: game" and "are accessed by the conjure or draft keyword actions"; DD6.1 draft
#: "presents the player with three cards chosen at random from an associated
#: spellbook; the player selects one". A heist (an opponent's library) stays
#: out, the decision's own exclusion.
DIGITAL_TO_HAND: dict[str, tuple[str, str]] = {
    "Seek": ("CR 121.5 + DD3.1", "Library"),
    "Conjure": ("DD2.1", "Created"),
    "DraftFromSpellbook": ("DD5.1 + DD6.1", "Outside"),
}

_COPY = "a copy of an object, with whatever card-drawing ability that object has"

#: phase effect tags that can put cards at a player's disposal by a way no
#: read above follows, each with why. Gaps, not verdicts: a row moves to
#: :data:`EFFECT_READS` once a read for it lands.
UNREAD_DRAW_EFFECTS: dict[str, str] = {
    "Unimplemented": (
        "an unparsed clause; the recovery stage's 'draw' reading is a text "
        "read and is not followed"
    ),
    # 614.11 / 121.6: "Some effects replace card draws." The Words cycle's
    # "The next time you would draw a card this turn, … instead": a draw given
    # up for another effect, a card lost, not gained.
    "CreateDrawReplacement": (
        "a draw of yours replaced by another effect (a draw given up)"
    ),
    # CR 707.2: a copy "acquires the copiable values of the original object's
    # characteristics", its text among them; which object is copied is not in
    # the node.
    "CopyTokenOf": _COPY,
    "CopyTokenBlockingAttacker": _COPY,
    "Encore": _COPY,
    "Myriad": _COPY,
    "Populate": _COPY,
    "CreateTokenCopyFromPool": _COPY,
    "BecomeCopy": _COPY,
    "CopySpell": "a copy of a spell that draws",
    "EpicCopy": "a copy of a spell each upkeep (epic)",
    "EachPlayerCopyChosen": "each player's copy of a chosen spell",
    "GainControl": "control of a permanent that draws",
    "GainControlAll": "control of permanents that draw",
    "ExchangeControl": "an exchange of a permanent that draws",
    "GiveControl": "control of a permanent that draws given to another player",
    "GainActivatedAbilitiesOfTarget": "the card-drawing abilities of another permanent",
    # Cascade's and ripple's own effects (phase emits neither at the pin: the
    # cascade keyword is read off the card, :data:`KEYWORD_ROUTES`).
    "Cascade": "a cast from exile, free (the keyword is read: KEYWORD_ROUTES)",
    "Ripple": "a cast of revealed cards with the same name, free",
    # Digital-only instructions, defined outside the Comprehensive Rules (a
    # seek, a conjure and a draft are read: :data:`DIGITAL_TO_HAND`).
    "CreateCardCopyByName": "a card made by name in a zone (digital-only)",
    "Heist": "a card stolen from an opponent's library to cast (digital-only)",
    "HeistExile": "a card stolen from an opponent's library to cast (digital-only)",
    "ApplyPerpetual": "a perpetual grant of a card-drawing ability (digital-only)",
    "CreateBoon": "a boon's one-time trigger",
    "OpenBoosterPack": "cards from a booster pack (digital-only)",
    "RuntimeHandled": "an instruction phase's engine runs by name",
    # "Look at the top five cards of target player's library. Put any number of
    # them on the bottom (...) and the rest on top" (Ransack, Inzerva's -2: phase
    # v0.148.0 types it; a Dig that kept nothing before).
    "ArrangeLibraryTop": "a player's top cards arranged, with no scry",
    # A dungeon room's own text (CR 309.4: the dungeon card's rooms), not the
    # card's: rooms scry and draw.
    "VentureInto": "a dungeon room that draws or scries",
    "VentureIntoDungeon": "a dungeon room that draws or scries",
    "TakeTheInitiative": "an Undercity room that draws or scries",
    # 701.54c: the Ring has "Whenever your Ring-bearer attacks, draw a card,
    # then discard a card" once it has tempted you twice.
    "RingTemptsYou": "the Ring emblem's loot once it has tempted you twice",
}

#: Shapes of read effects the parse does not let the read tell apart, each with
#: the cards it was found on (the review of 2026-12-01). Gaps, not verdicts.
UNREAD_SHAPES: dict[str, str] = {
    "a chooser typed as the controller": (
        '"Defending player chooses" (The Celestial Toymaker) carries chooser '
        "Controller: read as typed"
    ),
}

#: phase effect tags that put no card at a player's disposal by themselves. A
#: container's contents (a modal choice, a delayed trigger's body, a vote's
#: outcomes, a coin flip's or die roll's results, an emblem's abilities) are
#: instructions of their own and are read as such. A permanent returned to a
#: hand (``Bounce``) is the leave family's; a card played from a graveyard
#: (flashback, escape) is the card's own reuse or the recursion row's, not this
#: family (the brief's ruling, 2026-12-01: a play from a graveyard is no
#: impulse); a mill or a reveal moves no card into a hand.
NO_DRAW_EFFECTS: frozenset[str] = frozenset(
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
        "BecomePrepared",
        "BecomeSaddled",
        "BecomeUnprepared",
        "Behold",
        "BlightEffect",
        "Bolster",
        "BounceAll",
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
        "ChooseObjectsIntoTrackedSet",
        "ChooseOneOf",  # a container
        "ChoosePermanent",
        "Cleanup",
        "Cloak",
        "CollectEvidence",
        "CombineHost",
        "CompletePlayerAction",
        "ControlNextTurn",
        "Counter",
        "CounterAll",
        "CrankContraptions",
        "CreateDamageReplacement",
        "CreateDelayedTrigger",  # a container: its body is read
        "CreateEmblem",  # a container: its abilities are read
        "CreatePlaneswalkReplacement",
        "DamageAll",
        "DamageEachPlayer",
        "DealDamage",
        "Destroy",
        "DestroyAll",
        # damage, a leave route by the rules (CR 704.5g): Nin, the Pain
        # Artist's "deals X damage to target creature. That creature's
        # controller draws X cards"
        "Detain",
        "Double",
        "DoublePT",
        "DoublePTAll",
        "EachDealsDamageEqualToPower",
        "EachSourceDealsDamage",
        "EmpowerJace",
        "EndCombatPhase",
        "EndTheTurn",
        "Endure",
        "ExchangeLifeTotals",
        "ExchangeLifeWithStat",
        "ExileFaceDownPile",
        "ExileHaunting",
        "ExileResolvingSpellInsteadOfGraveyard",
        "ExileTopCardContest",
        "Exploit",
        "ExtraTurn",
        "Fight",
        "FlipCoins",  # a container
        "FlipPermanent",
        "ForEachCategory",  # a container
        "Forage",
        "ForceAttack",
        "ForceBlock",
        "GainEnergy",
        "GainLife",
        "GenericEffect",
        "GivePlayerCounter",
        "Goad",
        "GoadAll",
        "GrantExtraLoyaltyActivations",
        "GrantNextSpellAbility",
        "Harness",
        "HordePlayCard",
        "Incubate",
        "Intensify",
        "LookAtFaceDown",
        "LoseAllPlayerCounters",
        "LoseLife",
        "LoseTheGame",
        "MadnessCast",  # the discarded card itself, cast (CR 702.35a)
        "Mana",
        "Manifest",
        "ManifestDread",
        "Meld",
        "Mill",
        "MiracleCast",  # the drawn card itself, cast
        "ModifyAnnouncedX",
        "Monstrosity",
        "MoveCounters",
        "MultiplyCounter",
        "NoOp",
        "NoteManaSpent",
        "NoteNumber",
        "OpenAttractions",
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
        "PutChosenCounter",
        "PutCounter",
        "PutCounterAll",
        "PutOnTopOrBottom",  # a permanent tucked: the leave family's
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
        "RevealTop",  # 701.20b: revealing doesn't move the card
        "ReverseTurnOrder",
        "RollDie",  # a container
        "RollToVisitAttractions",
        "Sacrifice",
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

#: Static modes read as a route: a play from the top of a library (CR 401.5
#: lets an effect say a player may look at it; the play is CR 601.3 / 116.2a),
#: a play of cards a linked ability exiled (CR 607.2a). Every other mode is no
#: part of the family; looking at the top card alone (``MayLookAtTopOfLibrary``,
#: ``RevealTopOfLibrary``) chooses nothing, and a cast from a graveyard
#: (``GraveyardCastPermission``) is not this family.
STATIC_ROUTES: dict[str, str] = {
    "TopOfLibraryCastPermission": "play",
    "ExileCastPermission": "play",
}

#: Every replacement's body is read, whatever event it replaces: its
#: instructions are links delivered ``replacement``, each saying what it
#: replaces (:attr:`DrawLink.replaces`): a draw (CR 614.11: "Some effects
#: replace card draws"; dredge's return, CR 702.52a, and Abundance's reveal
#: read as the moves they are), a life gain (Lich), a scry (Eligeth,
#: Crossroads Augur), prevented damage (Swans of Bryn Argoll).

_EFFECT_TAGS: frozenset[str] = OUR_EFFECTS.union(EFFECT_VARIANTS)

#: Fields of the shared effect walk (``reads.effect_child_items``) whose child
#: is an alternative, not the next instruction: each starts a body of its own.
_ALTERNATIVE_FIELDS: frozenset[str] = frozenset(
    {
        "else_ability",
        "win_effect",
        "lose_effect",
        "chosen_pile_effect",
        "unchosen_pile_effect",
    }
)

#: Wrapper actors naming every player.
_EACH_TAGS: frozenset[str] = frozenset({"All", "AllPlayers", "EachPlayer", "Each"})

#: Targets of a play permission that name the cards an earlier instruction of
#: the same ability set aside.
_SET_ASIDE: frozenset[str] = frozenset(
    {"ParentTarget", "TrackedSet", "ExiledBySource", "Any", "LastCreated"}
)

#: phase's durations of a play permission -> :attr:`DrawLink.window`.
_WINDOWS: dict[str, str] = {
    "UntilEndOfTurn": "turn",
    "UntilEndOfNextTurnOf": "next_turn",
    "UntilNextTurnOf": "until_next_turn",
    "UntilNextStepOf": "step",
    "Permanent": "none",
    "ForAsLongAs": "none",
    "WhileControllingHost": "host",
    "WhileHostOnBattlefield": "host",
}


@dataclass(frozen=True)
class DrawLink:
    """One way a card's text puts cards at a player's disposal, or lets a
    player choose among cards. Facts, never a verdict."""

    card: str
    #: A :data:`ROUTES` key: draw | to_hand | play | token | select | discard
    #: (a ``discard`` link's ``whose`` is the player whose hand loses the cards).
    route: str
    rule: str
    #: phase's effect tag, the keyword, the static mode, or the token's name.
    verb: str
    #: Who gains: ``yours``; ``each`` (every player, you among them — Howling
    #: Mine, Windfall); ``theirs`` (only other players — "Each other player
    #: draws a card", Deadpool, Trading Card; a gift); ``chosen`` (a player
    #: the card's controller picks, who can be you — Sign in Blood);
    #: ``controller_of`` (the controller or owner of an object the ability
    #: names — Arcane Denial's countered spell's, Get Lost's Maps);
    #: ``either`` (a player the ability names whose side the parse doesn't
    #: say). phase writes "each other player draws a card" as a draw by
    #: ``Controller`` under its ability's ``player_scope: Opponent``: both are
    #: read (``reads.effect_owner_player_scope``).
    whose: str
    #: How many cards one use puts at its player's disposal: drawn, put into a
    #: hand (a dig's kept cards), made playable, tokens made; for ``select``,
    #: the cards it looks at. ``None`` where it is counted, X, or open.
    amount: int | None
    #: ``fixed``, ``up_to`` (a fixed most), ``x`` (the spell's or ability's X),
    #: ``counted`` (counted off something: :attr:`counts`), ``open`` ("any
    #: number"), ``unknown`` (the parse names none).
    amount_kind: str
    #: phase's quantity tag for a counted amount ("ObjectCount", "HandSize",
    #: "PreviousEffectAmount" …), ``""`` otherwise.
    counts: str
    #: spell | activated | loyalty | triggered:<event> | delayed | static |
    #: replacement | granted:<kind> | granted:token | keyword | on_resolution,
    #: as a death or mana link's.
    delivery: str
    repeatable: bool
    #: The event that opens it has one of your opponents as its victim ("deals
    #: combat damage to one of your opponents", "a player attacks one of your
    #: opponents"): a player is never their own opponent's attacker (CR 506.2), so
    #: the opponent attacked does not do it.
    of_opponents: bool = False
    #: Another player who gains by the same instruction beside ``whose``:
    #: ``opponent`` ("You and target opponent each draw a card" — Loran of the
    #: Third Path). Kept as a fact (the owner's ruling 2: opponents' gains are
    #: not subtracted).
    also: str = ""
    #: For a dig or a reveal-until, the cards looked at (``amount`` is what is
    #: kept); for a pile split, the cards revealed; for a play of fewer cards than
    #: the same ability exiled ("exile the top three cards of your library. Choose
    #: one of them. You may play that card" — Case of the Burning Masks), the cards
    #: exiled.
    looked: int | None = None
    #: Whether the player may keep fewer than ``amount`` ("up to", "you may").
    up_to: bool = False
    #: Cards seen or swapped beyond what is kept (the owner's ruling 3): scry
    #: or surveil N filters N, a loot of N filters N (its discards), Brainstorm
    #: filters 2 (its put-back), a dig of 4 keeping 1 filters 3, look-and-
    #: reorder N filters N, a tutor to the top of its searcher's library 1 (the
    #: owner's ruling R14 of 2026-12-02: :attr:`to_top`). ``None`` where the
    #: facts give no count (a wheel, a counted amount, a search put elsewhere
    #: in a library).
    filters: int | None = None
    #: Cards of the gaining player's hand the same ability discards, the first
    #: gaining link of that player in the ability carrying them: a loot's, a
    #: rummage's, a connive's, a discard paid as a cost (Thrill of
    #: Possibility). ``None`` where counted.
    discards: int | None = 0
    #: ``before`` (rummage, CR 701.9a), ``after`` (loot, connive), ``cost``
    #: (an additional or activation cost), or ``""``.
    discard_when: str = ""
    #: Whether a discard is at random (CR 701.9b).
    discard_random: bool = False
    #: Whether a counted discard after it (``discards`` ``None``) is as many cards as
    #: it draws: "connives X" (CR 701.50a), "draw cards equal to its power. If you do,
    #: discard that many cards".
    discards_as_many: bool = False
    #: Whether a condition of its own gates what the same ability takes from the hand
    #: ("Then discard a card unless you control another creature with power 2 or
    #: less", "Then if you don't control a legendary creature, put a card from your
    #: hand on the bottom of your library"), which the gain is not under; or it is
    #: an offer for something else ("Then you may discard a nonland card. When you do").
    loss_if: bool = False
    #: Whether such a loss is made "unless you pay" ("Then discard a card at random
    #: unless you pay {E}{E}", CR 118.12a).
    unless_paid: bool = False
    #: For such a loss "unless five or more mana was spent to cast that spell": that
    #: mana, 0 for any other condition.
    spent_under: int = 0
    #: For such a loss "unless you control five or more differently named lands": what
    #: it counts, as the boards count it, and how many let it off (:func:`_threshold`).
    loss_unless: tuple[str, int] | None = None
    #: For a discard of several "unless you discard a [kind] card": the cards one of
    #: which is enough, in :attr:`takes`' words; ``()`` for any other.
    unless: tuple[tuple[str, ...], ...] = ()
    #: Cards of the gaining player's hand the same ability puts onto their
    #: library (Brainstorm's two, Sylvan Library's two unless life is paid).
    returned: int | None = 0
    #: Whether the same ability gives up its player's whole hand: ``graveyard``
    #: (discarded — Wheel of Fortune) or ``library`` (shuffled in — Midnight
    #: Clock); ``""`` otherwise. A wheel.
    hand: str = ""
    #: How long that hand may still be played from exile ("Until the end of your next
    #: turn, you may play cards exiled this way"), a window as :attr:`window`'s.
    hand_played: str = ""
    #: Whether the amount is counted off what the same ability discarded or
    #: moved ("draws cards equal to the greatest number of cards a player
    #: discarded this way" — Windfall), against a fixed number (Wheel of
    #: Fortune's seven).
    per_discarded: bool = False
    #: Whether it is one of five returns, a card of each color ("For each color, return
    #: up to one target card of that color" - All Suns' Dawn): a deck has cards of its
    #: own colors alone.
    each_color: bool = False
    #: The life Sylvan Library asks to keep each drawn card instead of
    #: returning it (``ChooseDrawnThisTurnPayOrTopdeck``).
    keep_for_life: int | None = None
    #: Where the cards come from: Library, Graveyard, Exile, Outside (outside
    #: the game, CR 108.3b; a spellbook's cards, DD5.1), Created (a conjured
    #: card, made by the instruction: DD2.1), :data:`BATTLEFIELD` only for the
    #: land a land returns; ``""`` where the read can't say.
    from_zone: str = "Library"
    #: Whose library or graveyard the cards come from where it is another
    #: player's: ``theirs`` (Ragavan, Nimble Pilferer; Gonti, Lord of Luxury),
    #: ``each`` (Etali, Primal Storm), ``chosen`` (a target player's), ``""``
    #: for the gaining player's own.
    source: str = ""
    #: For a ``play`` link: how long the cards can be played — ``turn`` (this
    #: turn), ``next_turn`` (until the end of your next turn), ``until_next_turn``,
    #: ``step`` (until a later step), ``host`` (while you control the card),
    #: ``later`` (on a later turn: plot, foretell), ``none`` (no end),
    #: ``resolving`` (only while the ability resolves — Etali, cascade), ``untyped``
    #: (a later moment the tree does not say: :func:`_window_left_out`).
    window: str = ""
    #: Whether a delayed trigger waits for the creature the same ability names to deal
    #: combat damage to a player this turn ("Whenever that creature deals combat damage
    #: to a player this turn, you draw a card").
    its_hit: bool = False
    #: What the trigger it comes by waits for, where an effect hands that trigger to a
    #: creature for one turn (``reads.its_own_event``: "Until end of turn, target
    #: creature gains 'Whenever this creature deals combat damage to a player, draw two
    #: cards'" — Trash the Town); ``""`` for any other
    #: (``mana_impact.comes_that_turn``).
    lent_waits: str = ""
    #: The zone or zones a card came from that the same ability put onto the battlefield
    #: and returns to your hand here (``EnterLink.from_zone``: "graveyard", "library",
    #: "hand+graveyard"): as many cards as the arrivals number puts from another zone
    #: than your hand; ``""`` for any other.
    put_from: str = ""
    #: The creature types ("Subtype:Kraken|Merfolk") whose attacks a delayed trigger of
    #: the use waits for that turn, each attack another gain ("until end of turn,
    #: whenever a Kraken, Leviathan, ... attacks, draw a card"); ``""`` for any other.
    attack_of: str = ""
    #: Whether a play is without paying its mana cost.
    free: bool = False
    #: The greatest mana value a spell cast from a graveyard may have ("mana value 4
    #: or less"), ``None`` where the text sets no bound.
    at_most: int | None = None
    #: Whether it sets one no printed number says (X, the creature's power).
    open_bound: bool = False
    #: Whose graveyard such a cast may take its card from, by the typed filter:
    #: ``yours``, ``theirs``, or ``every`` ("from a graveyard"); ``""`` elsewhere. On a
    #: standing permission to cast a KIND of card that another ability of the card
    #: exiles out of a graveyard (Intrepid Paleontologist): the graveyard that was.
    grave: str = ""
    #: Which cards of a graveyard the card is one of, as ``data/graveyard_counts.json``
    #: counts it (``creature``, ``spells``, ``land``, ``permanent``, ``noncreature``,
    #: ``all``; two joined by ``+``): for a return to your hand and for a cast or play
    #: from a graveyard; ``""`` elsewhere and for a kind it does not count.
    grave_kind: str = ""
    #: ``play`` (a land or a spell) or ``cast`` (a spell only, no land).
    play_mode: str = ""
    #: Whether a play's cards are taken off a library's top as they lie (no card of
    #: them looked at or chosen, no filter, no condition): a land among them is played,
    #: never cast (CR 305.9).
    unsorted_top: bool = False
    #: Whether that top is looked at by a trigger on your own scry or surveil, after
    #: you have said what lies there.
    arranged: bool = False
    #: Whether a play is limited to cards a filter names (Mystic Forge's
    #: artifact and colorless spells; Courser of Kruphix's lands).
    narrowed: bool = False
    #: For a gain gated by the mana spent on the spell its trigger watches ("If five or
    #: more mana was spent to cast that spell"): that least mana, 0 for none.
    spent_least: int = 0
    #: For a gain whose one condition is that you have three or more of a kind ("if
    #: there are three or more Lesson cards in your graveyard"): what it counts, as the
    #: boards count it (``""`` where no file answers), and how many it asks.
    threshold: tuple[str, int] | None = None
    #: For a selection of a counted number of cards, or a look at as many that any may
    #: be kept of ("surveil X, where X is the number of artifacts you control", "Look at
    #: the top X cards"): what is counted, as the boards count it, and how
    #: many a time; ``None`` for a fixed number, and where no file answers.
    looks_at: tuple[str, int] | None = None
    #: For an amount that is a count (:attr:`amount` ``None``): what it counts
    #: (``how_many.amount_key``) and how many times it; ``None`` where no file answers.
    amount_at: tuple[str, int] | None = None
    #: The least such an amount can be by the words, 0 where it can be none
    #: (:mod:`least`): what the number reads where no file answers.
    amount_least: int = 0
    #: For a gain whose one condition is what the card on top of your library is ("look
    #: at the top card. If it's a creature card, put it into your hand"): what it asks,
    #: in the words of :attr:`takes` (:func:`_top_asked`), as for the look beside it,
    #: which counts that card where it is left; and, with no such look, whether that
    #: card may go to your graveyard or the bottom of the library.
    top_is: tuple[tuple[str, ...], ...] = ()
    buries: bool = False
    #: For a card taken from those an earlier instruction of the same line looked at:
    #: whether that look has a link of its own (route ``select``, its ``looked`` set),
    #: which counts the cards left.
    left_beside: bool = False
    #: For a gain in place of a discard an opponent could not make ("each opponent
    #: discards a card. For each opponent who can't, you draw a card"): it asks that
    #: their hand is empty.
    their_hand_empty: bool = False
    #: For a loss in place of a creature an opponent could not sacrifice ("each opponent
    #: who can't discards a card"): it asks that they have none.
    their_board_empty: bool = False
    #: Whether a discard is what its payer does IN PLACE of the line's effect ("loses 3
    #: life unless they discard a card"): read at what the condition value leaves.
    in_place: bool = False
    #: Whether it comes only where you discarded any one card first ("you may discard a
    #: card. If you do, draw a card": ``reads.bought_with_a_card``).
    card_first: bool = False
    #: The whole offer such a discard is one way out of (``reads.given_instead``).
    instead: str = ""
    #: Whether a stated condition gates it (an "if", an "Activate only if").
    #: Not an explore's land (CR 701.44a: the explore's own rule, read at the
    #: deck's land share) nor a coin flip's outcome the rules fix a chance for
    #: (its :attr:`branch`).
    conditional: bool = False
    #: Whether every condition is its controller's to meet.
    own_condition: bool = False
    #: Whether a condition gating it asks for a cast from another zone than
    #: the hand (its terms record's, ``terms.cast_elsewhere``: "if this spell
    #: was cast from a graveyard"), which the cast the number counts never is.
    cast_elsewhere: bool = False
    #: Whether the controller may decline it ("you may draw").
    optional: bool = False
    #: Whether another player can stop it: by paying ("unless that player pays
    #: {1}" — Rhystic Study) or by choosing ("target opponent may have you draw
    #: a card" — Palantír of Orthanc).
    opponent_decides: bool = False
    #: The mana one use asks: an activated ability's cost, a spell's own mana
    #: value (casting it is the use), a trigger on cycling the card its
    #: cycling's, 0 for a permanent's trigger or static.
    mana_in: int = 0
    #: Whether it costs a {T} of the object that has it.
    tap: bool = False
    #: Whether a use sacrifices, exiles, discards or returns the card itself
    #: (Mind Stone; cycling, CR 702.29a: "[Cost], Discard this card: Draw a
    #: card"), so the card is spent: abilities that each spend it are
    #: alternatives (the owner's ruling 8), against casting it where the use is
    #: from the hand (:attr:`from_hand`).
    spends_itself: bool = False
    #: Whether it is used from the hand (cycling, channel: phase's
    #: ``activation_zone: Hand``), an alternative to casting the card.
    from_hand: bool = False
    #: What its cost asks past mana, one word a leaf: ``tap``, ``life``,
    #: ``sacrifice:self``, ``sacrifice:other``, ``discard``, ``discard:self``,
    #: ``exile:self``, ``exile:other``, ``loyalty``, ``return:self``,
    #: ``tap:other``, ``counters``, ``energy``, else the leaf's tag. A
    #: spell's additional costs are among them (Village Rites' sacrifice).
    costs: tuple[str, ...] = ()
    #: The life its cost pays (Greed's 2), else ``None``.
    life_paid: int | None = None
    #: Whether the same ability makes its gaining player lose life (Phyrexian
    #: Arena, Night's Whisper).
    life_lost: bool = False
    #: For a replacement, the event it replaces (``Draw``), and whose:
    #: ``yours`` or ``theirs`` (Notion Thief replaces an opponent's draws).
    replaces: str = ""
    replaces_whose: str = ""
    #: For a replacement of an event of yours, whether this instruction is that event
    #: done again ("draw two cards instead", "you draw a card, then that creature
    #: connives"): one of it was coming anyway (CR 614.6), and the number counts what
    #: is past it. Marked on the ability's first such link.
    repeats_event: bool = False
    #: For a trigger on a player drawing, whose draws it waits for
    #: (``draws:opponents`` …; ``reads.drawing_players``, CR 504.1).
    rated_by: str = ""
    #: The mode of a modal spell or ability it sits in (its index), ``None``
    #: for no mode.
    mode: int | None = None
    #: ``deaths.ability_key``: which ability of which face it comes from;
    #: links that share a key are one choice, and a ``hand:`` key is an
    #: alternative to casting the card.
    ability: str = ""
    #: Whether the link is on a face the card reaches only by transforming.
    back_face: bool = False
    #: The conservative rule's words (``deaths.ability_blockers``,
    #: ``delivery_blockers``, ``card_blockers``): what of its ability the
    #: number does not price. Empty for a link every cost of which is read.
    unpriced: tuple[str, ...] = ()
    #: For a pile or a search a player splits: who chooses which cards are
    #: kept — ``you`` or ``opponent`` (Gifts Ungiven, Curator of Destinies, as
    #: phase's ``ChooseFromZone.chooser`` says it); ``""`` where no one splits.
    chooser: str = ""
    #: Whether a delayed trigger of the same ability discards the gaining
    #: player's hand ("At the beginning of the next end step, each player
    #: discards their hand" — Memory Jar) or the cards the instruction put
    #: there ("Discard that card at the beginning of the next end step" —
    #: Arius, Flyby Trawler): the cards are kept until then.
    discarded_later: bool = False
    #: Whether the player who gains controls or owns a permanent or spell the
    #: same ability removes or counters (Get Lost's Maps, Arcane Denial's
    #: draws, Zuko's Exile's Clue): a consolation, the removal's, not a gain
    #: of the card's controller.
    compensates: bool = False
    #: For a gain by the controller or owner of an object the ability refers to
    #: (``whose: controller_of``), whose that object can be: ``any`` (any
    #: player's — Get Lost's "target creature, enchantment, or planeswalker";
    #: Swans of Bryn Argoll's damage source), ``opponents`` (only an
    #: opponent's — King Solomon's Frogs, Deadly Cover-Up), ``yours``; ``""``
    #: for any other link. A card you aim at an object of your own gains you
    #: the cards (the owner's remark of 2026-12-01: Get Lost on your own
    #: creature for the Maps; removal on your own commander under Witness
    #: Protection).
    target_side: str = ""
    #: A title whose own rule draws: ``monarch`` (CR 726.2: "At the beginning
    #: of the monarch's end step, that player draws a card"). The link is the
    #: becoming; the draw comes each end step while the player keeps the title
    #: (a fact, no rate).
    title: str = ""
    #: The ability unit it comes from (the face's name and the unit's index):
    #: links of one unit are one use, which ``ability`` may merge with other
    #: units (every {T} ability of a card shares one key).
    unit: str = ""
    #: What the number's use count reads of its ability, carried only by a
    #: link its own unit delivers (``deaths.unit_use_facts``, the reads the
    #: removal number takes): a step trigger's ``step`` and whose ``turns``,
    #: the card's own ``combat`` event, what a watched object has to be
    #: (``watched``), an Equipment's equip mana (``hosted``), ``landfall``, a
    #: creature of yours dying or leaving (``rate_event``), the measured
    #: use-rate kind of an activated ability (``use_kind``), whether a use
    #: waits out summoning sickness (``sick``, CR 302.6), a trigger on the
    #: card's own leaving (``own_death``) or own moment (``own_moment``: it
    #: enters, it is cast), an ability that works only from the graveyard
    #: (``graveyard``); and an activated ability's loyalty cost and wait,
    #: its X shards, boast's attack (``attacked``), the creatures it sacrifices,
    #: the supplies it spends, the counters it is paid from, what untaps a card
    #: that doesn't untap, a second copy it discards (``needs_copy``).
    step: str = ""
    turns: str = ""
    combat: str = ""
    watched: tuple[str, ...] = ()
    hosted: int | None = None
    landfall: bool = False
    rate_event: str | Event = ""
    #: What a trigger its line hands to another permanent waits for
    #: (``life.LifeLink.given_event``).
    given_event: Event | None = None
    #: What an ability handed out gives goes to who controls the card that hands it out,
    #: whoever has it ("Hold for Ransom's controller ... draws a card"). Who has it uses
    #: it and pays for it (CR 602.1a, 602.2), so none of its price stands on the link.
    to_granter: bool = False
    #: The kind of permanent of yours (a row of ``having.turn_counts``) whose second
    #: entering in a turn it waits for: "Whenever ... another Ally you control enters,
    #: ... If this is the second time this ability has resolved this turn, draw a card."
    second_of: str = ""
    use_kind: str = ""
    sick: bool = False
    #: A trigger on the card's own combat on a card only its own ability makes
    #: a creature: that ability's mana and use-rate kind
    #: (``deaths.animated_by``), the turns the trigger can go off on.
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
    #: For a trigger on its controller's own cast ("Whenever you cast …"), how
    #: wide the spells are it watches (``reads.cast_trigger_breadth``):
    #: ``broad`` (any spell, noncreature, instant or sorcery) or ``narrow``
    #: (any other filter, a named zone, the second spell each turn); ``""``
    #: for any other link.
    spells: str = ""
    #: Whether its cycling is the card's (CR 702.29a: "[Cost], Discard this
    #: card: Draw a card"; typecycling and landcycling, 702.29e, search
    #: instead): a use from the hand of a card with a cycling keyword.
    cycling: bool = False
    #: Whether casting the card delivers it: the spell's own instructions (and
    #: a delayed trigger they set up), cascade's (CR 702.85a).
    cast: bool = False
    #: The exclusive outcomes it sits in, outermost first (:class:`Branch`):
    #: a die's row, a coin flip's win or loss, a vote's choice, a mode chosen
    #: at random, an "instead" and the instruction it replaces, an "if" and
    #: its "otherwise". ``()`` for a link every use delivers.
    branch: tuple[Branch, ...] = ()
    #: How many modes its ability chooses one of at random
    #: (``deaths.event_facts``' ``random_modes``, a use fact no number
    #: reads: the removal number reads a mode chosen at random off a leave
    #: link's ``branch``), 0 otherwise.
    random_modes: int = 0
    #: A Saga chapter's number (CR 715.2b; ``deaths.event_facts``, as
    #: ``DeathLink.chapter``), 0 for any other link.
    chapter: int = 0
    #: For a card taken into a hand from the cards the same instruction just milled
    #: ("mill three cards. You may put a land card from among them into your hand",
    #: ``reads.milled_set``): how many were milled, ``None`` where the text gives no
    #: number, 0 for every other link. Which of them it may take is :attr:`takes`.
    milled: int | None = 0
    #: For a card kept from the cards looked at or just milled, searched for in a
    #: library or returned from your graveyard: which of them it may
    #: be, one tuple an arm of the text's choice, an arm's words asked together
    #: (:func:`take_arms`); ``()`` where any card may be kept.
    takes: tuple[tuple[str, ...], ...] = ()
    #: Whether a search asks for this card's OWN name ("a card named Tempest Hawk" on
    #: itself): another copy of the card.
    own_name: bool = False
    #: For a return from your graveyard: how many cards the same ability mills into it
    #: first ("mill three cards, then return a land card"), 0 for none.
    mills_first: int = 0
    #: For a return of ONE card that was put into your graveyard this turn: the turns
    #: its use can follow (:data:`A_ROUND`, :data:`OWN_TURNS`), ``""`` for any other.
    this_turn: str = ""
    #: Whether a search puts the cards it finds on top of its searcher's
    #: library (a ``PutAtLibraryPosition`` at ``Top`` of the found cards:
    #: Vampiric Tutor), not third from the top (Long-Term Plans) nor a put of
    #: the card itself.
    to_top: bool = False
    #: For a ``discard`` link where another player chooses the card from a
    #: revealed hand (:attr:`chooser` ``you``): what the card taken must be, one
    #: word a term of the filter (``nonland``, ``noncreature``, ``creature``,
    #: ``permanent``, ``mv<=N``; ``unread`` for a term the read does not place: a
    #: subtype, a colour, an ``Or``); ``()`` where any card can be taken.
    takes_filter: tuple[str, ...] = ()
    #: For a ``discard`` link: whether its player slot names ONE player (a target
    #: player or opponent, a trigger's or the defending player), not each
    #: opponent ("Each opponent discards a card": a wrapper's player scope,
    #: ``reads.effect_owner_player_scope``).
    one_player: bool = False
    #: For a ``discard`` link: why the card is not given up on every use, a
    #: word of the tree's own form (``""`` where it is): ``scope_failed`` (an
    #: arm for the players who could not do the instruction before it, "each
    #: player who can't discards a card": ``reads.effect_scope_failed``),
    #: ``choice`` (one arm of a choice: ``reads.effect_in_choice``), ``attack``
    #: (only if an opponent attacks: ``reads.effect_delayed_on_attack``).
    avoided: str = ""
    #: For a ``discard`` link: whether its player may decline the discard ("you
    #: may discard a card. If you do …": the owner wrapper's ``optional``,
    #: ``reads.effect_owner_optional``); :attr:`optional` is the terms record's
    #: and reads a discard as none.
    declinable: bool = False
    #: For a ``discard`` link that exiles a card from a hand: whether a later
    #: instruction of the same body lets the card's OWNER play it from exile
    #: ("For as long as that card remains exiled, its owner may play it": a
    #: ``GrantCastingPermission`` to the ``ObjectOwner``): taxed, not lost.
    owner_plays: bool = False
    #: For a ``discard`` link that exiles a card from a hand: the exile lasts until this
    #: card leaves the battlefield (CR 610.3; ``reads.exiles_until_host_leaves``: both
    #: wordings, Deep-Cavern Bat and Tidehollow Sculler), and the card is back then.
    until_leaves: bool = False
    #: For a ``discard`` link that exiles a card of your own hand: the exile is all its
    #: ability does, what it is for being another ability of the card (CR 607.2a:
    #: Chrome Mox's mana).
    whole_line: bool = False
    #: What a ``to_hand`` link puts back is the card of your hand the card itself
    #: exiled (Ugin's Labyrinth's "return the exiled card to its owner's hand").
    own_exile: bool = False
    #: What its whole line waits for, by own turn (``gates.on``: set by the number).
    waits_for: tuple[Gate, ...] = ()
    #: Goes off once for each card you discard, whatever it is, on a card that has you
    #: discard none itself (:func:`_on_your_discard`): that event is counted.
    your_discard: bool = False
    #: For a card discarded as ONE way to pay a price (CR 601.2b, 602.2b, 608.2d: the
    #: payer says which): what the others give up (``choices.price_arms``: mana, life,
    #: the core types of the permanent sacrificed; :func:`_other_arm`).
    or_pays: tuple[str, ...] = ()
    #: For what comes only where the permanent the line aims at is yours
    #: (``choices.aimed_at_yours``): the kind of yours it asks to be there, as
    #: ``having.YOURS`` / ``OTHERS`` name it; ``""`` for any permanent.
    aims_at: str = ""
    #: Its line's own count, on a board that reads them (``own_counts.on``).
    own_use: Use | None = None

    @property
    def mana(self) -> int | None:
        """The mana an activated use asks, the name the shared summing rule
        reads (``impact.sum_key``: a card's uses that cost mana share it)."""
        return self.mana_in if self.delivery == "activated" else None


# ── reading one instruction's facts ────────────────────────────────────────────


def count_amount(count: object) -> tuple[int | None, str, str]:
    """``(amount, amount_kind, counts)`` of a count field."""
    tag = tag_of(count)
    if tag == "Fixed":
        value = getattr(count, "value", None)
        if not isinstance(value, int):
            return None, "unknown", ""
        if value >= SEARCH_COUNT_CAP:
            return None, "open", ""
        return value, "fixed", ""
    if tag == "UpTo":
        most, kind, counts = count_amount(getattr(count, "max", None))
        return most, "up_to" if kind == "fixed" else kind, counts
    if tag == "Ref":
        qty = getattr(count, "qty", None)
        if tag_of(qty) == "Variable":
            return None, "x", "Variable"
        return None, "counted", tag_of(qty) or ""
    if isinstance(count, int):
        if count >= SEARCH_COUNT_CAP:
            return None, "open", ""
        return count, "fixed", ""
    if tag is None:
        return None, "unknown", ""
    return None, "counted", tag


#: ``reads.InstructionPlayer.side`` -> :attr:`DrawLink.whose`.
WHOSE_OF_SIDE: dict[str, str] = {
    "you": "yours",
    "each": "each",
    "opponents": "theirs",
    "chosen": "chosen",
    "object_controller": "controller_of",
    "any": "either",
}


def _whose(
    tree: ConceptTree, unit: AbilityUnit, root: object, node: object, slot: object
) -> str:
    """Whose the player who gains by ``node`` is: the shared read of an
    instruction's player (``reads.instruction_player``: its slot with the
    ``player_scope`` of the wrapper that owns it, a trigger's "that player"
    by ``reads.triggering_actor_side``, at a step of one player's turn by
    ``reads.step_player``). Who decides is the record's (:func:`_base`)."""
    return WHOSE_OF_SIDE[instruction_player(unit, root, node, slot, tree).side]


def _beside(read: _Read, node: object) -> str:
    """:attr:`DrawLink.also` of an instruction one opponent follows beside you ("You
    each put the card you revealed into your hand" — Keen Duelist)."""
    who = instruction_player(read.unit, read.root, node, None, read.tree)
    return "opponent" if who.with_opponent else ""


def _permanent_side(slot: object) -> str:
    """Whose a named permanent (a conniving creature) is: the card itself and
    a filter you control are yours; an opponent's theirs; a target with no
    side a player the card's controller picks (``chosen``)."""
    tag = tag_of(slot)
    if tag in (None, "SelfRef", "TriggeringSource", "LastCreated"):
        return "yours"
    controller = filter_controller(slot)
    if controller == "You":
        return "yours"
    if controller == "Opponent":
        return "theirs"
    # a target creature of either side: its controller is a player the card's
    # controller picks by targeting it ("target attacking creature connives"
    # — Raffine, Scheming Seer)
    return "chosen"


def _zone_of(filt: object) -> str:
    """The zone a moved card's filter names (``reads.filter_inzone_zones``),
    ``""`` none."""
    zones = filter_inzone_zones(filt)
    return zones[0] if zones else ""


def _hand_owner(slot: object) -> str:
    """Whose hand a card moved to its owner's hand goes to: a filter you
    control or own is yours; an opponent's theirs; a filter naming neither can
    be any player's (``chosen``: the card's controller picks it)."""
    controller = filter_controller(slot)
    if controller == "You" or tag_of(slot) == "SelfRef":
        return "yours"
    if controller == "Opponent":
        return "theirs"
    for f in [slot, *list_field(slot, "filters")]:
        for prop in list_field(f, "properties"):
            if tag_of(prop) == "Owned":
                owner = getattr(prop, "controller", None)
                if owner == "You":
                    return "yours"
                if owner == "Opponent":
                    return "theirs"
    return "chosen"


def _window(duration: object) -> str:
    """:attr:`DrawLink.window` of a duration (a string or a one-key variant)."""
    key = duration.key if isinstance(duration, MirrorVariant) else duration
    if not isinstance(key, str) or not key:
        return "resolving"
    return _WINDOWS.get(key, "none")


def _window_left_out(window: str, mode: str, *, free: bool) -> bool:
    """Whether the tree says no moment for a card "you may PLAY", its cost paid ("During
    any turn you put a lore counter on this Saga, you may play that card", "during your
    next turn"): no such play is made as the ability resolves, for a land is played only
    in a main phase with the stack empty (CR 305.1), so the words named a later one."""
    return window == "resolving" and mode == "play" and not free


# ── the ability bodies ─────────────────────────────────────────────────────────


#: The arm of an "otherwise" its condition does not give.
_REST = ("otherwise", "rest")


@dataclass(frozen=True)
class _Step:
    """One instruction of an ability, with the body it resolves in: the
    instructions that resolve together (a modal choice's mode, a delayed
    trigger's body and an "otherwise" branch are bodies of their own)."""

    node: TypedMirrorNode
    body: int
    mode: int | None
    delayed: bool
    #: The exclusive outcomes it sits in (:class:`Branch`).
    branch: tuple[Branch, ...] = ()
    #: For an "otherwise" body: the body whose instructions its condition follows (the
    #: look before "If it's a land card, ..."), which resolved with it.
    outer: int | None = None


def _steps(
    tree: ConceptTree, root: object, chosen_zones: frozenset[str] = frozenset()
) -> list[_Step]:
    """Every instruction under ``root`` in the order it resolves, over the
    shared effect walk (``reads.effect_child_items``), each with the
    exclusive outcomes its terms record puts it in (:func:`legacy.draw_outcomes`,
    a group named by the record's key: ``outcomes.Branch``). A one-shot draw
    replacement's body (the Words cycle) is not walked: it is no instruction
    of this ability's own. An "instead"'s ``else_ability`` is the replaced
    instruction's continuation (``reads.exclusive_arms``), so it resolves in
    that instruction's body."""
    out: list[_Step] = []
    bodies = [0]

    def new_body() -> int:
        bodies[0] += 1
        return bodies[0]

    def branch(node: object, asks: tuple[str, ...]) -> tuple[Branch, ...]:
        found = terms.site(tree, node)
        if found is None:
            return ()
        arms = legacy.draw_outcomes(found, root, node)
        return tuple(
            arm._replace(asks=asks) if (arm.kind, arm.arm) == _REST else arm
            for arm in arms
        )

    def walk(
        node: object,
        body: int,
        mode: int | None,
        *,
        delayed: bool,
        depth: int,
        outer: int | None = None,
        asks: tuple[str, ...] = (),
    ) -> None:
        if depth > 40:
            return
        for field, index, child in effect_child_items(node):
            if not isinstance(child, TypedMirrorNode):
                continue
            b, m, d = body, mode, delayed
            o, asked = outer, asks
            continuation = field == "else_ability" and any(
                a.kind == "instead"
                for a in exclusive_arms(
                    root, node, field, index, chosen_zones=chosen_zones
                )
            )
            if field == "mode_abilities":
                b, m, o, asked = new_body(), index, None, ()
            elif (index is not None or field in _ALTERNATIVE_FIELDS) and not (
                continuation
            ):
                b, o, asked = new_body(), None, ()
                if field == "else_ability":
                    o = body
                    asked = revealed_card_types(getattr(node, "condition", None))
            elif tag_of(node) == "CreateDelayedTrigger" and field == "effect":
                b, d, o, asked = new_body(), True, None, ()
            tag = tag_of(child)
            if field == "effect" and tag in _EFFECT_TAGS:
                out.append(_Step(child, b, m, d, branch(child, asked), o))
                if tag == "CreateDrawReplacement":
                    continue
            walk(child, b, m, delayed=d, depth=depth + 1, outer=o, asks=asked)

    walk(root, 0, None, delayed=False, depth=0)
    return out


def _together(step: _Step, other: _Step) -> bool:
    """Whether two instructions resolve together: the same body, and no
    exclusive outcome apart (``outcomes.other_arm``)."""
    return step.body == other.body and not other_arm(step.branch, other.branch)


def _resolved_before(earlier: _Step, later: _Step) -> bool:
    """:func:`_together`, and an "otherwise" body with the instructions its condition
    follows ("look at the top card ... Otherwise, put it into your hand")."""
    return _together(earlier, later) or (
        later.outer == earlier.body and not other_arm(earlier.branch, later.branch)
    )


@dataclass(frozen=True)
class _Way:
    """How the instructions being read are delivered."""

    delivery: str
    repeatable: bool
    #: The ability whose cost is paid each use, else ``None``.
    ability: object = None


def _unit_way(tree: ConceptTree, unit: AbilityUnit) -> _Way:
    """A unit's delivery (a death link's; a loyalty ability its own) and
    whether it repeats (``reads.unit_repeats``)."""
    delivery = unit_delivery(unit, tree)
    ability = unit.node if delivery == "activated" else None
    if ability is not None and ability_cost(getattr(ability, "cost", None)).loyalty:
        delivery = "loyalty"
    return _Way(
        delivery,
        repeatable=unit_repeats(unit, tree, attacks_again=True),
        ability=ability,
    )


@dataclass
class _Hand:
    """What one body takes from one player's hand."""

    discards: int | None = 0
    discard_when: str = ""
    discard_random: bool = False
    as_many: bool = False
    returned: int | None = 0
    hand: str = ""
    hand_played: str = ""
    keep_for_life: int | None = None
    loss_if: bool = False
    unless_paid: bool = False
    spent_under: int = 0
    loss_unless: tuple[str, int] | None = None
    unless: tuple[tuple[str, ...], ...] = ()
    #: The discards that sit in an arm of an exclusive outcome the gaining
    #: instruction does not (a discard under an "unless" whose escape is a
    #: condition: :func:`_escaped_arm`), each ``(that arm, how many, when)``:
    #: the gain is read once in each arm (:func:`_in_each_arm`).
    escaped: tuple[tuple[Branch, int, str], ...] = ()


#: What each body, outcome and player's first gaining link carries
#: (:func:`_gain_facts`).
_Hands = dict[tuple[int, tuple[Branch, ...], str], _Hand]


def _add(total: int | None, more: int | None) -> int | None:
    return None if total is None or more is None else total + more


def _all_of(asked: object) -> list[object]:
    """Each condition of an "and", or the one there is."""
    return list_field(asked, "conditions") if tag_of(asked) == "And" else [asked]


def _on_the_game(asked: object) -> bool:
    if tag_of(asked) == "Not":
        # "unless a permanent entered ... or you turned a permanent face up"
        return _on_the_game(cast("Any", asked).condition)
    if tag_of(asked) == "Or":
        return all(map(_on_the_game, list_field(asked, "conditions")))
    held = getattr(getattr(asked, "lhs", None), "qty", None)
    counts = tag_of(asked) == "QuantityCheck"
    return counts and tag_of(held) != "PreviousEffectAmount"


def _gated_loss(root: object, node: object, gain: _Step) -> bool:
    """Whether a condition on the game, which the gaining instruction is not under,
    gates a loss from the hand (:attr:`DrawLink.loss_if`); not one about what the same
    ability just did ("if you do", "if you draw one or more cards this way") alone:
    "if you do, discard a card unless you turned a permanent face up this turn" is."""
    asked = effect_owner_condition(root, node)
    other = effect_owner_otherwise(root, node)
    game = [one for one in _all_of(asked) if tag_of(one) != "EffectOutcome"]
    return (
        bool(game)
        and all(map(_on_the_game, game))
        and other is None
        and effect_owner_condition(root, gain.node) is None
    )


def _may_be_paid_off(root: object, node: object) -> bool:
    """Whether a loss is made "unless you pay" (:attr:`DrawLink.unless_paid`); not
    "unless you discard a land card", which has its own cards (:attr:`DrawLink.unless`).
    """
    price = effect_wrapper_field(root, node, "unless_pay")
    asked = {tag_of(leaf) for leaf in iter_cost_leaves(getattr(price, "cost", None))}
    return bool(asked) and "Discard" not in asked


def loss_condition(unit: AbilityUnit) -> object | None:
    """The one condition on the game a discard of ``unit`` is made under."""
    for node in unit.iter_typed():
        if tag_of(node) in ("Discard", "DiscardCard"):
            asked = _all_of(effect_owner_condition(unit.node, node))
            game = [one for one in asked if _on_the_game(one)]
            return game[0] if len(game) == 1 else None
    return None


def _pays_for_more(root: object, node: object) -> bool:
    """Whether a discard after the gain is an offer of its own ("Draw two cards. Then
    you may discard a nonland card. When you do, ~ deals 4 damage to target creature"):
    made as often as what waits on it is counted, at the one condition value, and not
    with every gain (:attr:`DrawLink.loss_if`)."""
    if not effect_owner_optional(root, node):
        return False
    after = effect_wrapper_field(root, node, "sub_ability")
    asked = _all_of(getattr(after, "condition", None))
    return any(tag_of(one) in DONE_CONDITIONS for one in asked)


def _takes(
    tree: ConceptTree,
    unit: AbilityUnit,
    root: object,
    steps: list[_Step],
    gainer: tuple[str, int],
) -> _Hand:
    """What the body of the gaining instruction at ``gainer`` (its whose and
    position) takes from that player's hand: discards before or after it, a
    put-back onto the library, the whole hand."""
    whose, at = gainer
    out = _Hand()
    for i, step in enumerate(steps):
        if i == at or not _together(step, steps[at]):
            continue
        node = step.node
        tag = tag_of(node)
        if tag in ("Discard", "DiscardCard"):
            if _whose(tree, unit, root, node, getattr(node, "target", None)) != whose:
                continue
            asked = effect_owner_condition(root, node)
            if _discards_hand(node):
                out.hand = "graveyard"
            elif escaped_by_a_paid_cost(node, asked):
                arm = _escaped_arm(step.branch, steps[at].branch)
                n, _kind, _counts = count_amount(getattr(node, "count", None))
                # one the record holds no arm for, or no number, is not read
                if arm is not None and n is not None:
                    out.escaped = (*out.escaped, (arm, n, _when(i, at)))
                continue
            else:
                n, _kind, counts = count_amount(getattr(node, "count", None))
                out.discards = _add(out.discards, n)
                out.as_many = i == at + 1 and counts == "PreviousEffectAmount"
                out.loss_if = (
                    out.loss_if
                    or _gated_loss(root, node, steps[at])
                    or (i > at and _pays_for_more(root, node))
                )
                out.unless_paid = out.unless_paid or _may_be_paid_off(root, node)
                out.spent_under = out.spent_under or _mana_spent(
                    effect_owner_condition(root, node), "LT"
                )
                out.loss_unless = out.loss_unless or _threshold(
                    effect_owner_condition(root, node), "LT"
                )
                if getattr(node, "unless_filter", None) not in (None, MISSING):
                    out.unless = take_arms(getattr(node, "unless_filter", None))
            out.discard_when = out.discard_when or _when(i, at)
            out.discard_random = (
                out.discard_random or getattr(node, "random", False) is True
            )
        elif (n := parked_discard(unit, node)) is not None:
            if _whose(tree, unit, root, node, None) != whose:
                continue
            out.discards = _add(out.discards, n)
            out.discard_when = out.discard_when or _when(i, at)
        elif (escaped := escaped_discard(unit, node)) is not None:
            n, how = escaped
            # an escape met on every use takes no card (Wonderscape Sage's own
            # pick of the land its cost returns)
            if how == "met" or _whose(tree, unit, root, node, None) != whose:
                continue
            # an escape the controller pays when they can ("unless you waterbend
            # {2}"): the discard is made on the rest
            out.unless_paid = True
            out.discards = _add(out.discards, n)
            out.discard_when = out.discard_when or _when(i, at)
        elif (
            tag == "PutAtLibraryPosition"
            and _zone_of(getattr(node, "target", None)) == "Hand"
        ):
            n, _kind, _counts = count_amount(getattr(node, "count", None))
            out.returned = _add(out.returned, n)
            out.loss_if = out.loss_if or _gated_loss(root, node, steps[at])
        elif tag in ("ChangeZoneAll", "ChangeZone") and (
            getattr(node, "origin", None) == "Hand"
            and getattr(node, "destination", None) in ("Library", "Exile")
        ):
            if tag == "ChangeZoneAll":
                # the whole hand: shuffled in (Timetwister, Midnight Clock) or
                # exiled (Memory Jar)
                out.hand = str(getattr(node, "destination", "")).lower()
            elif getattr(node, "destination", None) == "Library":
                out.returned = _add(out.returned, 1)
        elif tag == "GrantCastingPermission" and out.hand == "exile":
            permission = getattr(node, "permission", None)
            if tag_of(permission) == "PlayFromExile":
                out.hand_played = _window(getattr(permission, "duration", None))
        elif tag == "ChooseDrawnThisTurnPayOrTopdeck":
            n, _kind, _counts = count_amount(getattr(node, "count", None))
            out.returned = _add(out.returned, n)
            life, _kind, _counts = count_amount(getattr(node, "life_payment", None))
            out.keep_for_life = life
    return out


def _when(taken: int, gained: int) -> str:
    """Whether the step at ``taken`` is done before the one at ``gained``, or after."""
    return "before" if taken < gained else "after"


def _escaped_arm(take: tuple[Branch, ...], gain: tuple[Branch, ...]) -> Branch | None:
    """The innermost arm a take sits in (``take``, its step's outcomes) of an
    "otherwise" whose condition does not give it (``rest``), of a group the
    gaining instruction (``gain``) sits in no arm of: a discard under an
    "unless" whose escape is a condition (``reads.exclusive_arms``; CR
    118.12a: "[Do something] unless [a player does something else]" means
    "[A player may do something else]. If [that player doesn't], [do
    something]"); ``None`` where there is none."""
    groups = {one.group for one in gain}
    for one in reversed(take):
        if one.kind in CONDITIONED and one.arm == "rest" and one.group not in groups:
            return one
    return None


def _in_each_arm(
    link: DrawLink, escaped: tuple[tuple[Branch, int, str], ...]
) -> list[DrawLink]:
    """``link`` read once in each arm of every outcome only its discards sit
    in (:attr:`_Hand.escaped`): in the arm the condition gives, as it is; in
    the rest, with those discards. Card draw's number weighs the arms
    (``outcomes.combine``: the arm the condition gives at the one condition
    value, the rest at the rest of it, the owner's ruling R13; the
    coordinator's G110: "a discard "unless ..." in card draw is a discard the
    escape's condition removes at the one condition value"). Each carries
    the word "a condition" (G110: "The link carries the word "a
    condition"", so a repeating one is under the count-once ceiling)."""
    out = [link]
    for arm, count, when in escaped:
        word = (legacy.A_CONDITION,)
        out = [
            twin
            for one in out
            for twin in (
                replace(
                    one,
                    branch=(*one.branch, arm._replace(arm="taken")),
                    unpriced=(*one.unpriced, *word),
                ),
                replace(
                    one,
                    branch=(*one.branch, arm),
                    discards=_add(one.discards, count),
                    discard_when=one.discard_when or when,
                    unpriced=(*one.unpriced, *word),
                ),
            )
        ]
    return out


#: Where a cost merged onto a spell's unit comes from when it is no cost of
#: casting the card from the hand (``ConceptNode.cost_surface``): an
#: alternative cost, a keyword's way to cast it (Deep Analysis's flashback "Pay
#: 3 life"), an upkeep or echo payment.
_OTHER_CAST_SURFACES: frozenset[str] = frozenset(
    {"alternative", "keyword", "upkeep", "echo"}
)

CostFacts = tuple[tuple[str, ...], int | None, int, bool]


def _cost_facts(unit: AbilityUnit) -> CostFacts:
    """``(cost words, life paid, cards discarded, a discard at random)`` of
    every cost the unit's controller pays each use
    (``reads.controller_paid_cost_leaves``: an activation cost, a spell's
    additional cost), not an alternative or keyword way to cast the card."""
    other = {
        id(n)
        for c in unit.costs
        if c.cost_surface in _OTHER_CAST_SURFACES
        for n in iter_typed_nodes(c.node)
    }
    paid = controller_paid_cost_leaves(unit)
    return _leaf_costs(p.leaf for p in paid if id(p.leaf) not in other)


def _other_arm(tree: ConceptTree, unit: AbilityUnit) -> tuple[str, ...]:
    """:attr:`DrawLink.or_pays` of a unit's one price ("discard a card or pay 3 life",
    "Equip—Pay {3} or discard a card"): what its ways without a discard give up; ``()``
    for a price with no such choice, or a way that asks anything else. Mana counts for
    an ability alone: a spell is read at its printed mana, and what "or pay {5}" adds is
    on none of those turns (``ways.mana_arm``)."""
    from mtg_utils._analysis.links.having import CARD, FOR_MANA

    arms = price_arms(tree, unit)
    others = {kind for arm in arms if CARD not in arm for kind in arm}
    if not any(CARD in arm for arm in arms):
        return ()
    if tag_of(getattr(unit.node, "cost", None)) != "OneOf":
        others -= {*FOR_MANA}
    return tuple(sorted(others))


def _chosen_price(
    links: list[tuple[int, DrawLink]], or_pays: tuple[str, ...]
) -> DrawLink | None:
    """The discard that is one way to pay for the gain after it ("You may discard a card
    or sacrifice a land. If you do, draw two cards"; :func:`_other_arm`): the gain's
    price, as a ``PayCost`` of the same words is, and no loss beside it."""
    if not or_pays:
        return None
    gains = [at for at, link in links if link.route in _GAIN_ROUTES]
    for at, link in links:
        if (link.route, link.avoided, link.whose) == ("discard", "choice", "yours"):
            return link if any(gain > at for gain in gains) else None
    return None


def _leaf_costs(leaves: Iterable[object]) -> CostFacts:
    """:func:`_cost_facts` of a list of cost leaves (an ability a card hands
    out reads its own: ``reads.iter_cost_leaves``)."""
    words: list[str] = []
    life: int | None = None
    discards = 0
    random = False
    for leaf in leaves:
        tag = tag_of(leaf) or ""
        if tag == "Cost":
            # a mana cost's own symbols (the ``cost`` field of a ``Mana`` leaf
            # another player pays — Rhystic Study's "unless that player pays
            # {1}"), which the shared read takes for a cost of yours
            continue
        target = getattr(leaf, "target", None)
        own = tag_of(target) == "SelfRef" or getattr(leaf, "self_ref", False) is True
        if tag == "Mana":
            word = "mana"
        elif tag == "Tap":
            word = "tap"
        elif tag == "PayLife":
            word = "life"
            amount, kind, _ = count_amount(getattr(leaf, "amount", None))
            if kind == "fixed":
                life = (life or 0) + (amount or 0)
        elif tag in ("Sacrifice", "Exile", "ReturnToHand"):
            verb = {
                "Sacrifice": "sacrifice",
                "Exile": "exile",
                "ReturnToHand": "return",
            }[tag]
            word = f"{verb}:{'self' if own else 'other'}"
            if tag == "Sacrifice" and not own and _names_a_token(target):
                word = "sacrifice:token"
        elif tag == "Discard":
            word = "discard:self" if own else "discard"
            if not own:
                n, _kind, _ = count_amount(getattr(leaf, "count", None))
                discards += n or 1
                random = random or getattr(leaf, "random", False) is True
        elif tag in ("Loyalty", "RemoveLoyalty", "AddLoyalty"):
            word = "loyalty"
        elif tag == "TapCreatures":
            word = "tap:other"
        elif tag == "RemoveCounter":
            word = "counters"
        elif tag == "PayEnergy":
            word = "energy"
        else:
            word = tag
        words.append(word)
    return tuple(dict.fromkeys(words)), life, discards, random


#: The predefined tokens a sacrifice cost names by subtype ("Sacrifice a
#: Treasure": CR 111.10a; a Clue, 111.10f; a Food, 111.10b; a Blood, 111.10g).
_TOKEN_SUBTYPES: frozenset[str] = frozenset(
    {"Treasure", "Clue", "Food", "Blood", "Map", "Gold", "Powerstone"}
)


def _names_a_token(filt: object) -> bool:
    """Whether a sacrifice cost's filter names a token: phase's ``Token``
    property, or a predefined token's subtype and nothing else."""
    arms = [filt, *list_field(filt, "filters")]
    if any(tag_of(p) == "Token" for f in arms for p in list_field(f, "properties")):
        return True
    words = [w for f in arms for w in list_field(f, "type_filters")]
    subtypes = [
        str(w.inner)
        for w in words
        if isinstance(w, MirrorVariant) and w.key == "Subtype"
    ]
    return bool(subtypes) and all(t in _TOKEN_SUBTYPES for t in subtypes)


# ── the links of one body ──────────────────────────────────────────────────────


@dataclass
class _Read:
    """The context one unit's instructions are read in."""

    tree: ConceptTree
    unit: AbilityUnit
    root: object
    way: _Way
    steps: list[_Step]
    mode: int | None
    #: Whether its instructions are a body the unit hands out (a granted
    #: ability, a token's, an emblem's), not the unit's own.
    granted: bool = False
    #: Whose a granted body's "you" is (:func:`_as_holder`): the holder's
    #: controller; the card's controller for the unit's own instructions.
    holder: str = "yours"


#: Who gains by a card link for it to count as the card's controller's (the
#: owner's ruling 2 of 2026-12-01, "yours only"): you, every player (you among
#: them — Howling Mine), or a player the card's controller freely picks (Sign in
#: Blood's target player). The controller of an object the ability names
#: (Get Lost's Maps for the destroyed creature's controller, Arcane Denial's
#: countered spell's), another player alone (Deadpool, Trading Card; a gift),
#: and a player whose side the parse doesn't name are kept as facts, out of the
#: label (``labels.gains_cards``).
YOURS: frozenset[str] = frozenset({"yours", "each", "chosen"})


def counted_share(whose: str) -> terms.Share:
    """The player a card link is counted for, by who gains (``whose``; the
    table step's B1, ADR-0070's amendment "the table step, B1-3: the share,
    turned on"): the controller's share where the gain is the controller's
    own (:data:`YOURS`), another player's otherwise (read by no number)."""
    return "you" if whose in YOURS else "another"


def _record_facts(
    tree: ConceptTree,
    unit: AbilityUnit | None,
    root: object,
    node: object,
    verb: str,
    *,
    own_unit: bool,
    static: bool = False,
    keyword: str = "",
    share: terms.Share,
    linked: bool = False,
) -> dict[str, Any]:
    """An instruction's condition, option, decider and resolving-cost facts
    (a keyword's own link: its keyword's): the terms record's (``links.terms``'
    views, the design's §4.3), with the legacy departures of ``links.legacy``
    (:func:`legacy.draw_facts`), read on ``share``, the player the link is
    counted for (:func:`counted_share`). ``linked``: the instruction is in an
    ability linked to the one that delivers the link (a hideaway's play), so
    its trigger's event gates it (:func:`terms.gated_by_its_trigger`). A link
    with no record at its key raises: it
    is a root the record's builder does not walk (the design check's change 8:
    every link has a record, no legacy path), and any default would be a fact
    read from nothing. No card of the whole pool hits it (0 of 35,454 cards,
    8,075 card-draw links, ``impact/terms-2-fix1/loose.py``), and nothing
    outside ``_analysis/links/`` builds card-draw links yet, so a new phase
    shape that hit it would stop a tool or a test, never a tune."""
    found = terms.keyword_site(tree, keyword) if keyword else terms.site(tree, node)
    if found is None:
        msg = f"{tree.name}: a card-draw link ({verb}) with no terms record"
        raise LookupError(msg)
    if linked:
        found = terms.gated_by_its_trigger(found)
    read = legacy.DrawRead(found, unit, root, node, verb, own_unit, static, share)
    seen = _READS.get()
    if seen is not None:
        seen.append(read)
    facts = legacy.draw_facts(read, share=share)
    if terms.paid_to_escape(found):
        # one choice of theirs: what it leaves (:attr:`DrawLink.in_place`)
        facts.update(conditional=False, in_place=True)
    return facts


#: The records the links of the unit :func:`_tree_links` is walking were read
#: at (:func:`_record_facts` adds each, with the share it is read on), so the
#: count-once word rows can read a finished link's (:func:`_number_words`);
#: ``None`` outside that walk.
_READS: ContextVar[list[legacy.DrawRead] | None] = ContextVar(
    "draw_link_reads", default=None
)


def _of_opponents(unit: AbilityUnit | None) -> bool:
    """Whether the unit's trigger watches an attack on, or combat damage to, one of
    your opponents (:attr:`DrawLink.of_opponents`)."""
    node = getattr(unit, "node", None)
    mode = str(getattr(node, "mode", "") or "")
    combat = str(getattr(node, "damage_kind", "")) == "CombatOnly"
    if not (mode == "Attacks" or (mode == "DamageDone" and combat)):
        return False
    victim = getattr(node, "valid_target", None)
    return getattr(victim, "controller", None) == "Opponent"


def _base(
    read: _Read,
    step: _Step,
    route: str,
    verb: str,
    rule: str,
    whose: str,
    *,
    record_at: tuple[AbilityUnit, object] | None = None,
) -> dict[str, Any]:
    """The facts every link of one instruction shares, its record facts read on
    the share of the player who gains (``whose``, as a granted body's holder
    makes it: :func:`_as_holder`), at the instruction itself, or at
    ``record_at`` (a unit and an instruction of it: a hideaway's play, the
    ability that uses what the hideaway exiled, :func:`_play_link`)."""
    way = read.way
    unit, root, node = (
        (read.unit, read.root, step.node)
        if record_at is None
        else (record_at[0], record_at[0].node, record_at[1])
    )
    aimed = option_of(read.tree, unit, node=node) if unit is not None else None
    chosen: dict[str, Any] = {}
    if unit is not None and aimed_at_yours(aimed):
        kind = _aimed_kind(read.tree, unit)
        chosen = {"conditional": False, "option": aimed, "aims_at": kind}
    elif other := offered(read.tree, node):
        chosen = {"option": other}
    return {
        "card": read.tree.name,
        "route": route,
        "rule": rule,
        "verb": verb,
        "delivery": "delayed" if step.delayed else way.delivery,
        "its_hit": step.delayed and _waits_for_its_hit(root, node),
        "attack_of": _waits_for_an_attack(root, node) if step.delayed else "",
        "of_opponents": _of_opponents(unit),
        # once where it happens only as its controller gives up the card
        # itself for it as the ability resolves (``terms.ends_its_card``),
        # as a use whose cost sacrifices the card, and where it happens only
        # as the ability removes its own card (``reads.once_with_its_
        # removal``, the removal links' read: "If you don't, sacrifice this
        # creature and draw a card." — Lim-Dûl's Paladin)
        "repeatable": way.repeatable
        and not step.delayed
        and not terms.ends_its_card_at(read.tree, step.node)
        and not (
            read.unit is not None and id(step.node) in once_with_its_removal(read.unit)
        ),
        **_record_facts(
            read.tree,
            unit,
            root,
            node,
            verb,
            own_unit=not read.granted,
            share=counted_share(_gainer(whose, read.holder)),
            linked=record_at is not None,
        ),
        "mode": step.mode if step.mode is not None else read.mode,
        "branch": step.branch,
        "threshold": _the_one_threshold(read, node),
        **_off_the_top(read, node, route),
        **chosen,
    }


#: The quantities that count things of a kind you have: permanents, or cards in a
#: graveyard (or the types among them).
_OF_A_KIND = frozenset(
    {
        "ObjectCount",
        "ObjectCountDistinct",
        "GraveyardSize",
        "ZoneCardCount",
        "DistinctCardTypes",
        "BasicLandTypeCount",
    }
)
#: The basic land types there are (CR 305.6): "five" of them is all of them.
_BASIC_TYPES = len(BASIC_LAND_TYPE_COLORS)
#: From how many a condition "asks several" (G3 of the plan's words).
_SEVERAL = 3


def _aimed_kind(tree: ConceptTree, unit: AbilityUnit) -> str:
    """:attr:`DrawLink.aims_at` of a line that aims at a permanent whoever's it is and
    gives something more where it is yours: the one core type of its target ("another"
    beside it), "" for a wider or narrower one."""
    from mtg_utils._analysis.links import having

    for concept in unit.effects:
        aimed = option_of(tree, unit, node=concept.node)
        if aimed is None or aimed.option or aimed_at_yours(aimed):
            continue
        target = getattr(concept.node, "target", None)
        kinds = filter_core_types(target)
        if len(kinds) != 1 or "Permanent" in kinds:
            return ""
        whose = having.YOURS
        if "Another" in filter_predicates(target):
            whose = having.OTHERS
        kind = next(iter(kinds))
        return whose + (kind if kind == having.CREATURE else f"Type:{kind}")
    return ""


def _threshold(asked: object, comparator: str = "GE") -> tuple[str, int] | None:
    """What a condition asks several of a kind of, and how many: the key the boards
    count it by (``boosts._count_key``; ``""`` where nothing answers), and the number;
    ``None`` for any other condition. ``LT`` is a loss's "unless"."""
    from mtg_utils._analysis.links.boosts import _count_key

    said = getattr(asked, "lhs", None)
    least = getattr(getattr(asked, "rhs", None), "value", None)
    tag = tag_of(getattr(said, "qty", None))
    how = str(getattr(asked, "comparator", ""))
    if tag == "BasicLandTypeCount" and least == _BASIC_TYPES and how == "EQ":
        how = "GE"  # there are no more than all of them
    if (
        tag not in _OF_A_KIND
        or how != comparator
        or not isinstance(least, int)
        or least < _SEVERAL
    ):
        return None
    if tag == "BasicLandTypeCount":
        from mtg_utils._analysis.links.how_many import BASIC_TYPES

        return (BASIC_TYPES, least)
    key, times = _count_key(said)
    return (key if times == 1 else "", least)


#: What puts a wanted card on top of your library before a line looks at it.
_SELECTS = frozenset({"Scry", "Surveil"})
#: The object an earlier instruction of the line named.
_PARENT = "ParentTarget"


def _top_asked(read: _Read, node: object) -> tuple[tuple[str, ...], ...]:
    """:attr:`DrawLink.top_is`: what the one condition of an instruction asks of
    the card on top of your library, its own or that of the reveal before it. ``()``
    for a condition that asks something of the card no share is held of, beside a
    second one, and after a scry, which looks for such a card first."""
    if read.unit is None or getattr(read.unit.node, "condition", None) not in (
        None,
        MISSING,
    ):
        return ()
    nodes = [step.node for step in read.steps]
    at = next((i for i, one in enumerate(nodes) if one is node), 0)
    shown = nodes[at - 1] if at and tag_of(nodes[at - 1]) == "RevealTop" else None
    asked = [
        one
        for one in (
            effect_owner_condition(read.root, node),
            None if shown is None else effect_owner_condition(read.root, shown),
        )
        if one not in (None, MISSING)
    ]
    if len(asked) != 1 or any(tag_of(n) in _SELECTS for n in nodes[:at]):
        return ()
    on_top = shown is not None and tag_of(getattr(node, "target", None)) == _PARENT
    if tag_of(asked[0]) == "TargetMatchesFilter" and on_top:
        # "If it's a Mount card", "If it's a permanent card"
        arms = take_arms(getattr(asked[0], "filter", None))
        return () if any(UNREAD in arm for arm in arms) else arms
    if getattr(asked[0], "subtype_filter", None) not in (None, MISSING):
        return ()
    types = revealed_card_types(asked[0])
    more = getattr(asked[0], "additional_filter", None)
    if not types or more in (None, MISSING):
        return ((TAKES_TYPES + "|".join(types),),) if types else ()
    # "a creature card with mana value 3 or less"
    most = getattr(getattr(more, "value", None), "value", None)
    below = tag_of(more) == "Cmc" and getattr(more, "comparator", None) == "LE"
    if not below or not isinstance(most, int):
        return ()
    return ((TAKES_TYPES + "|".join(types), f"{NO_MORE_THAN}{most}"),)


def _off_the_top(read: _Read, node: object, route: str) -> dict[str, object]:
    """:attr:`DrawLink.top_is` and :attr:`DrawLink.buries` of a card put into a hand, or
    played from where it was exiled off the top."""
    asked = _top_asked(read, node) if route in ("to_hand", "draw", "play") else ()
    return {"top_is": asked, "buries": _buried_if_not(read)} if asked else {}


def _buried_if_not(read: _Read) -> bool:
    """:attr:`DrawLink.buries`: "If you don't put the card into your hand, you may put
    it into your graveyard", "on the bottom of your library"."""
    return any(
        (
            getattr(step.node, "destination", None) == "Graveyard"
            if tag_of(step.node) == "ChangeZone"
            else tag_of(step.node) == "PutAtLibraryPosition"
            and tag_of(getattr(step.node, "position", None)) == "Bottom"
        )
        and tag_of(getattr(step.node, "target", None)) == _PARENT
        for step in read.steps
    )


def _taken_from_the_look(nodes: Sequence[object]) -> object:
    """The filter of the one card exiled "from among" the cards an earlier instruction
    looked at ("You may exile a nonland card from among them": the look's own kept
    card, its destination exile, or phase's ``TrackedSetFiltered`` of a move after
    it), among ``nodes``; ``None`` for none."""
    looked = False
    for node in nodes:
        if (
            tag_of(node) == "Dig"
            and getattr(node, "destination", None) == "Exile"
            and getattr(node, "keep_count", None) == 1
        ):
            return getattr(node, "filter", None)
        looked = looked or tag_of(node) == "Dig"
        target = getattr(node, "target", None)
        if (
            looked
            and tag_of(node) == "ChangeZone"
            and getattr(node, "destination", None) == "Exile"
            and tag_of(target) == "TrackedSetFiltered"
        ):
            return getattr(target, "filter", None)
    return None


def _from_the_look(read: _Read, at: int, link: DrawLink) -> DrawLink:
    """``link``, a play of the one card taken from the cards looked at, or the rest of
    them put into your hand (Make Your Own Luck; Keldon Flamesage): the play one card
    of the kind, where one is there (``takes``), the rest all of them but that one."""
    kind = _taken_from_the_look([step.node for step in read.steps[:at]])
    if kind is None or not take_arms(kind):
        return link  # any card of them: read as it was
    look = next(step.node for step in read.steps if tag_of(step.node) == "Dig")
    count = getattr(look, "count", None)
    looked = count_amount(count)[0]
    if link.route == "play":
        from mtg_utils._analysis.links.how_many import amount_key

        key, times = amount_key(count, (), link.delivery) if looked is None else ("", 0)
        return replace(
            link,
            amount=1,
            amount_kind="fixed",
            looked=looked,
            looks_at=(key, times or 1) if key else None,
            takes=take_arms(kind),
        )
    if link.verb == "ChangeZoneAll" and link.counts == "All" and looked:
        return replace(link, amount=looked - 1, amount_kind="fixed", counts="")
    return link


def _looks_at(unit: AbilityUnit, link: DrawLink) -> tuple[str, int] | None:
    """:attr:`DrawLink.looks_at`: what a counted scry, surveil or look counts
    (``how_many.amount_key``), where a file answers it."""
    kept = link.route == "to_hand" and link.verb == "Dig" and not link.takes
    if kept and (
        link.looked is not None or (link.amount is None and link.amount_kind != "x")
    ):
        return None  # a fixed look (:func:`_filters`), a pile somebody else makes
    chosen = link.route == "select" and link.amount_kind == "counted"
    if not kept and (not chosen or link.verb == SEARCH):
        return None
    if not kept and _taken_from_the_look([c.node for c in unit.effects]):
        return None  # the card taken is read, and the rest gone in a random order
    from mtg_utils._analysis.links import how_many

    nodes = [c.node for c in unit.effects]
    look = next((n for n in nodes if tag_of(n) == link.verb), None)
    if look is None:
        return None
    before = tuple(nodes[: nodes.index(look)])
    count = getattr(look, "count", None)
    parts = list_field(count, "exprs") if tag_of(count) == "Sum" else (count,)
    # "the number of Caves you control plus the number of Cave cards in your graveyard":
    # the part a file counts (LOW by the other)
    keys = (how_many.amount_key(part, before, link.delivery) for part in parts)
    key, times = next((found for found in keys if found[0]), ("", 0))
    if key == how_many.SOME or key.startswith(how_many.EXCESS):
        return None
    return (key, times or 1) if key else None


def _made_good(key: str) -> bool:
    """Whether a count is "that many plus one": the cards given up or replaced are made
    good, and the one past them is the gain."""
    from mtg_utils._analysis.links import how_many

    return key.startswith(how_many.PLUS) and key.endswith(how_many.SOME)


def _its_own_deaths(key: str, nodes: Sequence[object]) -> bool:
    """Whether a count of the creatures that died this turn is fed by the same ability
    (another mode's "each player sacrifices a creature"): no average turn answers."""
    from mtg_utils._analysis.links import how_many

    kills = ("Sacrifice", "Destroy", "DestroyAll")
    return key in (how_many.DIED, how_many.DIED_ANY) and any(
        tag_of(node) in kills for node in nodes
    )


def _amount_at(tree: ConceptTree, unit: AbilityUnit, link: DrawLink) -> DrawLink:
    """``link`` with :attr:`DrawLink.amount_at`: the count of its own instruction, of
    the one whose cards it plays, or of what repeats it ("investigate for each
    opponent who ..."), wherever phase says the quantity the link counts."""
    if link.amount is not None or link.amount_kind != "counted" or link.looks_at:
        return link
    from mtg_utils._analysis.links import having, how_many
    from mtg_utils._analysis.links.least import least_moved, least_of, of_an_event

    nodes = [c.node for c in unit.effects]
    mine = [n for n in nodes if tag_of(n) == link.verb]
    for node in (*mine, *(n for n in nodes if n not in mine)):
        repeats = effect_wrapper_field(unit.node, node, "repeat_for")
        for count in (getattr(node, "count", None), repeats):
            if count is None or count_amount(count)[1:] != ("counted", link.counts):
                continue
            before = tuple(nodes[: nodes.index(node)])
            key, times = how_many.amount_key(count, before, link.delivery)
            least = least_of(count, tree, unit, link.delivery, before)
            # ("for each opponent who does": their choice is a condition, and no amount)
            least = least or int(link.opponent_decides and link.counts == "PlayerCount")
            link = replace(link, amount_least=least)
            if before and effect_takes_any_number(unit.node, before[-1]):
                key = how_many.tapped_this_way(count, before) or key
            # (each mode of a spell is a unit of its own: Season of Loss)
            beside = [u for u in tree.units if link.delivery == "spell"]
            fed = [*nodes, *(c.node for other in beside for c in other.effects)]
            if _made_good(key) or _its_own_deaths(key, fed):
                return link
            own = getattr(unit.node, "valid_card", None)
            if key == how_many.POWER and not before and tag_of(own) == "SelfRef":
                key = having.OWN_POWER  # "whenever this attacks, ... its power"
            key = how_many.of_its_own_hit(key, unit.node, before)
            return replace(link, amount_at=(key, times or 1)) if key else link
    if link.counts in ("EventContextAmount", "Toughness"):
        # a handed-out trigger's own event ("deals combat damage to a player, draw that
        # many cards": Hunter's Prowess), whose instruction stands in no unit
        least = link.counts == "Toughness" or of_an_event(link.delivery)
        return replace(link, amount_least=int(least))
    if link.verb == "ChangeZoneAll" and link.counts == "All" and mine:
        before = tuple(nodes[: nodes.index(mine[0])])
        if link.from_zone == "Exile" and _beside_the_one_put(mine[0]):
            pile = (how_many.REST_OF_ITS_PILE, 1)
            # its owner's hand: yours, where the card exiles what you own alone
            whose = "yours" if _exiles_your_own(tree) else link.whose
            return replace(link, amount_at=pile, whose=whose)
        return replace(link, amount_least=least_moved(mine[0], tree, unit, before))
    if link.counts == "PlayerCount" and link.route == "play":
        # a card of each player's library ("the top card of each player's library")
        return replace(link, amount_at=(how_many.PLAYERS, 1))
    return link


def _beside_the_one_put(node: object) -> bool:
    """Whether what ``node`` moves is each OTHER card exiled with the card itself."""
    arms = list_field(getattr(node, "target", None), "filters")
    return any(tag_of(arm) == "ExiledBySource" for arm in arms) and any(
        "Another" in filter_predicates(arm) for arm in arms
    )


def _exiles_your_own(tree: ConceptTree) -> bool:
    """Whether every permanent the card exiles is one you own."""
    exiled = [
        list_field(getattr(c.node, "target", None), "properties")
        for unit in tree.units
        for c in unit.effects
        if str(getattr(c.node, "destination", "")) == "Exile"
    ]
    return bool(exiled) and all(
        any(
            tag_of(one) == "Owned" and getattr(one, "controller", "") == "You"
            for one in asked
        )
        for asked in exiled
    )


def _the_one_threshold(read: _Read, node: object) -> tuple[str, int] | None:
    """:attr:`DrawLink.threshold` of an instruction: of the conditions that gate it (its
    own, its trigger's, its activation's), the one there is."""
    asks = (
        effect_owner_condition(read.root, node),
        getattr(read.unit.node, "condition", None),
        *restricting_conditions(read.unit.node),
    )
    gates = {id(one): one for one in asks if one not in (None, MISSING)}
    if len(gates) != 1:
        return None
    (asked,) = gates.values()
    got = _threshold(asked)
    said = getattr(getattr(asked, "lhs", None), "qty", None)
    kinds = set(filter_subtypes(getattr(said, "filter", None)) if got else ())
    if got and any(
        tag_of(n) == "AddSubtype" and getattr(n, "subtype", None) in kinds
        for n in iter_typed_nodes(read.root)
    ):
        # "It becomes a Bear ... Then if you control three or more Bears": the card
        # makes the kind it asks for, so no average deck's count answers; the card is
        # one of them where it is of that kind
        return ("", got[1] - bool(kinds & set(read.tree.card_subtypes)))
    return got


def _discards_hand(node: object) -> bool:
    """Whether a ``Discard`` discards a whole hand (its count is the hand's
    size)."""
    count = getattr(node, "count", None)
    qty = getattr(count, "qty", None) if tag_of(count) == "Ref" else None
    return tag_of(qty) == "HandSize"


def _discards_the_cards_put(node: object) -> bool:
    """Whether a ``DiscardCard`` discards the cards the instruction before it
    put into the hand ("Discard that card at the beginning of the next end
    step": its typed target is the parent's, ``ParentTarget``): the cards
    are kept only until then."""
    return (
        tag_of(node) == "DiscardCard"
        and tag_of(getattr(node, "target", None)) == "ParentTarget"
    )


def _gain_facts(read: _Read, at: int, whose: str, hands: _Hands) -> dict[str, Any]:
    """The hand facts of the gaining instruction at ``at``: carried by the
    first gaining link of its player in its body and outcome only, so an
    ability's discards are counted once."""
    key = (read.steps[at].body, read.steps[at].branch, whose)
    if key in hands:
        return {}
    took = _takes(read.tree, read.unit, read.root, read.steps, (whose, at))
    hands[key] = took
    later = any(
        step.delayed
        and step.body != read.steps[at].body
        and (
            (
                tag_of(step.node) == "Discard"
                and _discards_hand(step.node)
                and _whose(read.tree, read.unit, read.root, step.node, None) == whose
            )
            or _discards_the_cards_put(step.node)
        )
        for step in read.steps[at + 1 :]
    )
    return {
        "discarded_later": later,
        "discards": took.discards,
        "discards_as_many": took.as_many,
        "discard_when": took.discard_when,
        "discard_random": took.discard_random,
        "returned": took.returned,
        "loss_if": took.loss_if,
        "unless_paid": took.unless_paid,
        "spent_under": took.spent_under,
        "loss_unless": took.loss_unless,
        "unless": took.unless,
        "hand": took.hand,
        "hand_played": took.hand_played,
        "keep_for_life": took.keep_for_life,
    }


def _filters(link: DrawLink) -> int | None:
    """:attr:`DrawLink.filters` from the link's own facts (the owner's ruling
    3)."""
    if link.route == "play" and link.takes:
        return 0  # the rest are read as they go to the hand, or gone unchosen
    if link.route == "select":
        if link.looked is not None:
            return 0  # the cards left of those looked at: by what the look may take
        if link.verb != "SearchLibrary":
            return link.amount
        # a tutor to the top of its searcher's library: one card filtered
        # (the owner's ruling R14 of 2026-12-02)
        return 1 if link.to_top else None
    if link.hand:
        return None
    if link.looked is not None and link.verb.startswith("ChangeZone"):
        # the look's own link counts the cards seen (:func:`_of_a_dig`)
        return 0
    if link.looked is not None or link.verb in _LOOKS:
        # a look: what was seen beyond what is kept, where both are known (a
        # dig of X, a pile split another player decides, name none)
        if link.looked is None or link.amount is None:
            return None
        return max(link.looked - link.amount, 0)
    if link.discards is None or link.returned is None:
        return None
    return link.discards + link.returned


#: The instructions that look at cards and keep some: their filtered cards are
#: the ones seen and not kept.
_LOOKS: frozenset[str] = frozenset({"Dig", "SeparateIntoPiles", "RevealTop"})


def _split_to_hand(search: object) -> tuple[int | None, str, str] | None:
    """The cards a search's ``split`` puts into a hand ("put one onto the
    battlefield tapped and the other into your hand" — Cultivate), as
    ``(amount, amount_kind, counts)``; ``None`` where no pile goes to a hand."""
    split = getattr(search, "split", MISSING)
    if not isinstance(split, TypedMirrorNode):
        return None
    primary = getattr(split, "primary_count", None)
    if getattr(split, "primary_destination", None) == "Hand":
        return (
            (primary, "fixed", "")
            if isinstance(primary, int)
            else (None, "unknown", "")
        )
    if getattr(split, "rest_destination", None) != "Hand":
        return None
    total, kind, counts = count_amount(getattr(search, "count", None))
    if total is not None and isinstance(primary, int):
        return max(total - primary, 0), "fixed", ""
    return None, kind if kind != "fixed" else "unknown", counts


#: The instructions that put what a search found.
_PUTS: frozenset[str] = frozenset(
    {"ChangeZone", "PutAtLibraryPosition", "ChangeZoneAll"}
)


def _search_puts(steps: list[_Step], at: int) -> list[TypedMirrorNode]:
    """The instructions that put what a search at ``at`` found: every
    ``ChangeZone`` or ``PutAtLibraryPosition`` of its body up to the next
    search, the first deciding where the cards go ("search your library
    and/or graveyard … and put it into your hand" carries one put a zone). The card
    itself on the bottom of a library is none (Unlucky Cabbage Merchant)."""
    out: list[TypedMirrorNode] = []
    for step in steps[at + 1 :]:
        if not _resolved_before(steps[at], step):
            continue
        tag = tag_of(step.node)
        if tag == "SearchLibrary":
            break
        itself = tag_of(getattr(step.node, "target", None)) == "SelfRef"
        if tag in _PUTS and not (itself and tag == "PutAtLibraryPosition"):
            out.append(step.node)
    return out


def _from_library_before(steps: list[_Step], at: int) -> TypedMirrorNode | None:
    """The instruction earlier in the body that took cards off the top of a
    library (an exile of the top, a dig, a reveal), else ``None``."""
    for step in reversed(steps[:at]):
        if not _resolved_before(step, steps[at]):
            continue
        tag = tag_of(step.node)
        if tag in ("ExileTop", "ExileFromTopUntil", "Dig", "RevealUntil", "RevealTop"):
            return step.node
        if (
            tag in ("ChangeZone", "ChangeZoneAll")
            and getattr(step.node, "origin", None) == "Library"
            # "exile one of them" (Expressive Iteration: phase v0.148.0 writes the
            # zone on the move of a card chosen off an earlier look): the look's
            and tag_of(getattr(step.node, "target", None)) != "ParentTarget"
        ):
            return step.node
    return None


def _all_found(steps: list[_Step], at: int) -> tuple[int | None, str, str] | None:
    """How many "those cards" are where the search before this instruction found them
    ("search your library for up to two basic land cards and reveal them, then roll a
    d20 ... Put those cards into your hand" — Druid of the Emerald Grove): as many as
    it looks for; ``None`` where no search did."""
    here = steps[at]
    if tag_of(getattr(here.node, "target", None)) != "TrackedSet":
        return None
    for step in reversed(steps[:at]):
        apart = step.mode != here.mode or other_arm(step.branch, here.branch)
        if tag_of(step.node) == SEARCH and not apart:
            return count_amount(getattr(step.node, "count", None))
    return None


def _chosen_before(steps: list[_Step], at: int) -> object:
    """The graveyard filter of the card an "otherwise" arm's condition asks about, a
    target chosen before it (phase's ``TargetOnly``), ``None`` with none."""
    here = steps[at]
    for step in reversed(steps[:at]):
        if step.body == here.outer and tag_of(step.node) == "TargetOnly":
            target = getattr(step.node, "target", None)
            return target if _zone_of(target) == "Graveyard" else None
    return None


def _source(read: _Read, node: object) -> str:
    """Whose library an instruction takes cards from, where it is not the
    gaining player's own (:attr:`DrawLink.source`)."""
    slot = getattr(node, "player", None)
    whose = _whose(read.tree, read.unit, read.root, node, slot)
    return "" if whose == "yours" else whose


def _body_links(read: _Read) -> Iterator[tuple[int, DrawLink]]:
    """Every link of one unit's instructions, each with the position of the
    instruction it comes from."""
    hands: _Hands = {}
    seen: set[tuple[int, tuple[Branch, ...], str]] = set()
    used: set[int] = set()
    for at, step in enumerate(read.steps):
        if id(step.node) in used:
            continue
        second = second_of(read.unit, step.node) if read.unit is not None else ""
        for link in _step_links(read, at, hands, used):
            if second and not read.granted:
                # the event and the condition are counted as one
                link = replace(link, second_of=second, conditional=False)  # noqa: PLW2901
            # the hand facts a link carries are those first read for it
            # (:func:`_gain_facts`), so its discards in an arm of their own
            fresh = [hand for key, hand in hands.items() if key not in seen]
            seen.update(hands)
            escaped = tuple(one for hand in fresh for one in hand.escaped)
            for one in _in_each_arm(link, escaped):
                yield at, _compensated(read, at, _repeated(read, step.node, one))
    for at, link in _discard_links(read, hands):
        yield at, _repeated(read, read.steps[at].node, link)


# ── a card a hand loses (the quick pass's draws batch) ─────────────────────────


def _revealed_before(steps: list[_Step], at: int) -> _Step | None:
    """The ``RevealHand`` of the same body the instruction at ``at`` takes its
    card from ("That player discards that card": a ``ParentTarget``), the nearest
    earlier one, else ``None``."""
    for step in reversed(steps[:at]):
        if _together(step, steps[at]) and tag_of(step.node) == "RevealHand":
            return step
    return None


def _named_player_before(steps: list[_Step], at: int) -> _Step | None:
    """The instruction of the same body that targets the player who then exiles a
    card from their own hand ("target opponent exiles a card from their hand":
    phase's ``TargetOnly``, the exile's ``actor`` that target), else ``None``."""
    node = steps[at].node
    whose = {tag_of(p) for p in list_field(getattr(node, "target", None), "properties")}
    if effect_doer(node) != "ParentTarget" or not {"Owned", "InZone"} <= whose:
        return None
    for step in reversed(steps[:at]):
        if _together(step, steps[at]) and tag_of(step.node) == "TargetOnly":
            return step
    return None


def exiles_your_own(node: object) -> bool:
    """Whether an instruction exiles a card of your own hand, one of a kind you pick
    ("you may exile a nonartifact, nonland card from your hand"; "an artifact or
    creature card"): phase's ``ChangeZone`` from the hand to exile, its target a card
    you control, of one kind or of any of several."""
    target = getattr(node, "target", None)
    arms = list_field(target, "filters") if tag_of(target) == "Or" else [target]
    return (
        tag_of(node) == "ChangeZone"
        and getattr(node, "origin", None) == "Hand"
        and getattr(node, "destination", None) == "Exile"
        and all(tag_of(arm) == "Typed" for arm in arms)
        and all(getattr(arm, "controller", None) == "You" for arm in arms)
        and effect_doer(node) in (None, "", "Controller")
    )


def plotted_from_hand(unit: AbilityUnit, node: object) -> object | None:
    """The exile of a card of your own hand that ``node`` makes plotted ("you may exile
    a nonland card with mana value 3 or less from your hand. If you do, it becomes
    plotted"): its owner casts it on a later turn without paying its mana cost (CR
    702.170d), one card cast free; ``None`` for any other instruction."""
    permission = getattr(node, "permission", None)
    if tag_of(node) != "GrantCastingPermission" or tag_of(permission) != "Plotted":
        return None
    before = [c.node for c in unit.effects]
    at = next((i for i, one in enumerate(before) if one is node), 0)
    return next((n for n in reversed(before[:at]) if exiles_your_own(n)), None)


def _gathered(steps: list[_Step], at: int) -> list[_Step]:
    """The choices of one card each that the instruction at ``at`` gathers in exile
    (phase's ``ChooseFromZone`` with a ``gather_role``, then a move of the set: "exiles
    the top card of their library, a card at random from their graveyard, and a card at
    random from their hand"), ``[]`` for any other instruction."""
    node = steps[at].node
    if (
        tag_of(node) != "ChangeZoneAll"
        or getattr(node, "destination", None) != "Exile"
        or tag_of(getattr(node, "target", None)) != "TrackedSet"
    ):
        return []
    return [
        step
        for step in steps[:at]
        if _together(step, steps[at])
        and tag_of(step.node) == "ChooseFromZone"
        and getattr(step.node, "gather_role", None) not in (None, MISSING)
    ]


def _gathered_from_a_hand(steps: list[_Step], at: int) -> _Step | None:
    """The instruction that targets the player from whose hand the choice at ``at``
    gathers a card at random (:func:`_gathered`), else ``None``."""
    node = steps[at].node
    taken = any(
        steps[at] in _gathered(steps, later) for later in range(at + 1, len(steps))
    )
    if (
        not taken
        or getattr(node, "zone", None) != "Hand"
        or getattr(node, "zone_owner", None) != "TargetedPlayer"
        or getattr(node, "random", False) is not True
    ):
        return None
    before = [s for s in steps[:at] if tag_of(s.node) == "TargetOnly"]
    return before[-1] if before else None


def _hand_take(read: _Read, at: int) -> tuple[object, object, str, object] | None:
    """``(the node whose player slot names the player, that slot, who chooses,
    the filter of the card chosen)`` of an instruction that takes cards from a
    player's hand: a ``Discard`` (its player chooses, or at random: CR 701.9b), a
    ``DiscardCard`` or an exile from the hand of a card chosen from a revealed
    hand (the reveal's player; you choose: 701.9b's "another player"; the filter
    the reveal's, or the exile's own typed target: "You may exile a nonland card
    from it" — Deep-Cavern Bat); else ``None``. A ``DiscardCard`` of the cards an
    instruction put into the hand (Arius's "Discard that card at the beginning
    of the next end step") is the gain's (``discarded_later``)."""
    node = read.steps[at].node
    tag = tag_of(node)
    if tag == "Discard":
        return node, getattr(node, "target", None), "", None
    if tag == "ChooseFromZone":
        named = _gathered_from_a_hand(read.steps, at)
        if named is None:
            return None
        return named.node, getattr(named.node, "target", None), "", None
    target = tag_of(getattr(node, "target", None))
    # an exile of the revealed card: phase leaves its origin unset (the card a
    # ``ParentTarget`` names is in the revealed hand)
    taken = tag == "DiscardCard" or (
        tag == "ChangeZone"
        and getattr(node, "origin", None) in (None, MISSING, "Hand")
        and getattr(node, "destination", None) == "Exile"
    )
    kinds = target == "Or" and exiles_your_own(node)
    if not taken or not (kinds or target in ("ParentTarget", "Typed")):
        return None
    if target == "Typed" and tag != "ChangeZone":
        return None
    if tag == "ChangeZone" and getattr(node, "origin", None) == "Hand":
        # its owner picks it (no hand is revealed): a card of their choice, lost
        named = _named_player_before(read.steps, at)
        if named is not None:
            return named.node, getattr(named.node, "target", None), "", None
        if exiles_your_own(node):
            return (
                node,
                getattr(node, "target", None),
                "",
                getattr(node, "target", None),
            )
    reveal = _revealed_before(read.steps, at)
    if reveal is None:
        return None
    filt = (
        getattr(node, "target", None)
        if target == "Typed"
        else getattr(reveal.node, "card_filter", None)
    )
    return reveal.node, getattr(reveal.node, "target", None), "you", filt


#: A revealed-hand filter's type words the hit share reads (``Board`` and the
#: opposing cast mix: ``draw_impact.hit_share``).
_TAKES_TYPES: dict[str, str] = {"Creature": "creature", "Permanent": "permanent"}
_TAKES_NON: dict[str, str] = {"Land": "nonland", "Creature": "noncreature"}
#: An arm's word for a card that is no artifact, and for one of no colour.
NONARTIFACT = "nonartifact"
COLOURLESS = "colourless"
_ARM_NON: dict[str, str] = {**_TAKES_NON, "Artifact": NONARTIFACT}


#: The word of a revealed hand's filter that is an ``Or`` of core types.
TAKES_TYPES = "types:"


def _one_core_type(arm: object) -> str:
    """The one core type an ``Or`` arm of a hand's filter names and nothing else (no
    colour, mana value or subtype), else ``""``."""
    core = filter_core_types(arm) if tag_of(arm) == "Typed" else ()
    bare = len(list_field(arm, "type_filters")) == len(core)
    if len(core) != 1 or not bare or list_field(arm, "properties"):
        return ""
    return core[0]


#: An arm's word that names subtypes, one the choice of several ("a Dwarf or Equipment
#: card": ``kinds:Dwarf|Equipment``), and one that bounds the power (``power:LE:2``).
TAKES_KINDS = "kinds:"
TAKES_POWER = "power:"
#: An arm's word for the subtype or the supertype "legendary" a card must not have
#: ("enchantment card that isn't a God": ``not:God``).
TAKES_NOT = "not:"
NOT_LEGENDARY = f"{TAKES_NOT}Legendary"
#: Beside ``unread``: the one keyword an arm asks of a creature card.
TAKES_KEYWORD = "keyword:"
UNREAD = "unread"
#: Beside ``unread``: the arm asks a card with no abilities, a term of its own step.
NO_ABILITIES = "no abilities"
#: A bound on the mana value ("mv<=2", "mv>=6", "mv=4|5"), the supertype.
NO_MORE_THAN = "mv<="
MANA_VALUES = (NO_MORE_THAN, "mv>=", "mv=")
LEGENDARY = "legendary"
#: A card with two faces, whichever is up (CR 712.1).
DOUBLE_FACED = "double-faced"
#: Predicates that say where a card is or whose, never what it is.
_NO_KIND = frozenset({"InZone", "Another", "Owned"})
#: The verb of a search of a library (CR 701.23a).
SEARCH = "SearchLibrary"

#: The instructions a kept card is moved to a hand by: the look itself, or the
#: instruction after it (:func:`_of_a_dig`).
LOOK_VERBS = ("Dig", "ChangeZone", "ChangeZoneAll")
#: :attr:`DrawLink.counts` of a look at as many cards as you have lands.
LANDS_LOOKED = "lands"


def _type_word(entry: object) -> str:
    """One entry of a filter's ``type_filters`` as an arm's word, ``""`` for "card"."""
    if isinstance(entry, str):
        return "" if entry == "Card" else _TAKES_TYPES.get(entry, TAKES_TYPES + entry)
    inner = getattr(entry, "inner", None)
    choice = inner if isinstance(inner, list) else [entry]
    core = [one for one in choice if isinstance(one, str)]
    kinds = [
        str(getattr(one, "inner", ""))
        for one in choice
        if getattr(one, "key", "") == "Subtype"
    ]
    if len(core) == len(choice):
        return TAKES_TYPES + "|".join(core)
    if len(kinds) == len(choice):
        return TAKES_KINDS + "|".join(sorted(kinds))
    return UNREAD


def _no_colour(prop: object) -> bool:
    """Phase's "colorless": no colours at all (``ColorCount`` at 0)."""
    return (
        tag_of(prop) == "ColorCount"
        and getattr(prop, "comparator", None) == "EQ"
        and not getattr(prop, "count", 0)
    )


def _barred_words(entries: list[object]) -> list[str]:
    """The words of an arm's negated type terms: a core type's own (:data:`_ARM_NON`), a
    subtype's by its name (:data:`TAKES_NOT`), ``unread`` for any other."""
    out = []
    for one in entries:
        inner = getattr(one, "inner", None)
        name = getattr(inner, "inner", None)
        if getattr(inner, "key", "") == "Subtype" and isinstance(name, str):
            out.append(f"{TAKES_NOT}{name}")
        else:
            out.append(_ARM_NON.get(str(inner), UNREAD))
    return out


def _arm_words(filt: object) -> tuple[str, ...]:
    """What one arm of a card filter asks of a card, every word together ("an artifact
    creature card": both): :func:`takes_filter`'s words, subtypes, a bound on the power
    and what it must not be beside them; ``unread`` for any other term."""
    if tag_of(filt) != "Typed":
        return (UNREAD,)
    entries = list_field(filt, "type_filters")
    names = [one for one in entries if getattr(one, "key", "") != "Non"]
    non = [one for one in entries if getattr(one, "key", "") == "Non"]
    out = [_type_word(one) for one in names]
    out += _barred_words(non)
    ceiling = filter_mana_value_ceiling(filt)
    powers = [
        f"{TAKES_POWER}{comparator}:{value}"
        for stat, comparator, value in power_threshold_preds(filt)
        if stat == "Power"
    ]
    out += powers
    floor, exact = filter_mana_value_floor(filt), filter_mana_values(filt)
    props = [p for p in list_field(filt, "properties") if tag_of(p) not in _NO_KIND]
    supertypes = {tag_of(p) for p in props if getattr(p, "value", None) == "Legendary"}
    bounds = [
        *([f"mv<={ceiling}"] if ceiling is not None else []),
        *([f"mv>={floor}"] if floor is not None else []),
        *(["mv=" + "|".join(map(str, exact))] if exact else []),
        *([LEGENDARY] if "HasSupertype" in supertypes else []),
        *([NOT_LEGENDARY] if "NotSupertype" in supertypes else []),
        *([DOUBLE_FACED] if any(tag_of(p) == "DoubleFaced" for p in props) else []),
    ]
    out += bounds
    unread = len(props) - len(powers) - len(bounds)
    if unread:
        out.append(UNREAD)
    if unread == 1:
        # "with flying" stays unread for a take; a discard's "unless" asks which
        out += [f"{TAKES_KEYWORD}{str(k).lower()}" for k in filter_keywords(filt)]
        out += [NO_ABILITIES for p in props if tag_of(p) == "HasNoAbilities"]
    return tuple(dict.fromkeys(filter(None, out)))


def _either(filt: object) -> list[object]:
    """The filters a card may meet any one of: an ``Or``'s, one inside another opened
    ("lands and … Mutant, Ninja, or Turtle spells")."""
    if tag_of(filt) != "Or":
        return [filt]
    return [arm for one in list_field(filt, "filters") for arm in _either(one)]


def take_arms(filt: object) -> tuple[tuple[str, ...], ...]:
    """:attr:`DrawLink.takes`: the arms of the filter a card is kept by, from the cards
    looked at or just milled ("an instant, sorcery, or Dragon card"), a card of any arm
    being one it may take. Bare core types are one arm and bare subtypes another, so
    that a card of two of them is counted once; ``()`` where any card may be kept."""
    if filt in (None, MISSING) or tag_of(filt) == "Any":
        return ()
    arms = [_arm_words(one) for one in _either(filt)]
    if not all(arms):
        return ()
    types: list[str] = []
    kinds: list[str] = []
    apart: list[tuple[str, ...]] = []
    for arm in arms:
        word = arm[0] if len(arm) == 1 else ""
        if word == "creature":
            types.append("Creature")
        elif word.startswith(TAKES_TYPES):
            types += word.removeprefix(TAKES_TYPES).split("|")
        elif word.startswith(TAKES_KINDS):
            kinds += word.removeprefix(TAKES_KINDS).split("|")
        else:
            apart.append(arm)
    if types:
        one = types == ["Creature"]
        apart.append(("creature" if one else TAKES_TYPES + "|".join(types),))
    if kinds:
        apart.append((TAKES_KINDS + "|".join(sorted(set(kinds))),))
    return tuple(apart)


def _hand_arms(filt: object) -> tuple[tuple[str, ...], ...]:
    """:func:`take_arms` of a card of your own hand, with "colorless" beside the terms a
    take from a library leaves unread."""
    arms = take_arms(filt)
    if len(arms) == 1 and any(map(_no_colour, list_field(filt, "properties"))):
        return ((*arms[0], COLOURLESS),)
    return arms


def _any_card(filt: object) -> int:
    """How many of a filter's type words are phase's reading of the bare "a card" ("You
    choose a card from it with mana value 3 or greater") as a subtype named A."""
    return list(filter_subtypes(filt)).count("A")


def takes_filter(filt: object) -> tuple[str, ...]:
    """:attr:`DrawLink.takes_filter` of a revealed hand's ``card_filter``: its
    type words (:data:`_TAKES_TYPES`, ``Card`` any), its negated ones
    (:data:`_TAKES_NON`, ``reads.filter_non_types``) and a mana-value ceiling
    (``reads.filter_mana_value_ceiling``); any other term (a subtype, a colour, a
    floor) is ``unread``. "Any card" (``Any``) has no word; an ``Or`` of bare core
    types is one word, ``types:Artifact|Instant|Sorcery``."""
    if filt in (None, MISSING) or tag_of(filt) == "Any":
        return ()
    if tag_of(filt) == "Or":
        arms = [_one_core_type(arm) for arm in list_field(filt, "filters")]
        return (TAKES_TYPES + "|".join(arms),) if all(arms) else ("unread",)
    if tag_of(filt) != "Typed":
        return ("unread",)
    out: list[str] = []
    for word in filter_core_types(filt):
        if word != "Card":
            out.append(_TAKES_TYPES.get(word, "unread"))
    non = filter_non_types(filt)
    out += [_TAKES_NON.get(word, "unread") for word in non]
    entries = len(list_field(filt, "type_filters"))
    if entries != len(filter_core_types(filt)) + len(non) + _any_card(filt):
        out.append("unread")  # a subtype or another wrapper
    ceiling = filter_mana_value_ceiling(filt)
    floor = filter_mana_value_floor(filt)
    props = list_field(filt, "properties")
    if ceiling is not None:
        out.append(f"mv<={ceiling}")
    if floor is not None:
        out.append(f"mv>={floor}")
    if len(props) != (ceiling is not None) + (floor is not None):
        out.append("unread")
    return tuple(dict.fromkeys(out))


def _avoided(read: _Read, node: object) -> str:
    """:attr:`DrawLink.avoided` of the discard ``node``: the first of the
    tree's three forms it sits in, else ``""``."""
    if effect_scope_failed(read.root, node) is not None:
        return "scope_failed"
    if effect_in_choice(read.root, node):
        return "choice"
    if effect_delayed_on_attack(read.root, node):
        return "attack"
    return ""


def _owner_may_play_after(steps: list[_Step], at: int) -> bool:
    """Whether a later instruction of the same body lets the exiled card's
    owner play it from exile (:attr:`DrawLink.owner_plays`): a
    ``GrantCastingPermission`` whose grantee is the object's owner."""
    return any(
        step.body == steps[at].body
        and tag_of(step.node) == "GrantCastingPermission"
        and tag_of(getattr(step.node, "grantee", None)) == "ObjectOwner"
        for step in steps[at + 1 :]
    )


def _discard_links(read: _Read, hands: _Hands) -> Iterator[tuple[int, DrawLink]]:
    """The cards a player's hand loses by the unit's instructions that no gain of
    that player's in the same body carries (``_takes``: a loot's, a rummage's, a
    wheel's are that gain's), each a ``discard`` link (CR 701.9a): its player
    (``whose``, :func:`_whose`), how many (a whole hand: counted), at random, who
    chooses (``chooser``: ``you`` from a revealed hand), the filter
    (:func:`takes_filter`), and whether the slot names one player
    (:attr:`DrawLink.one_player`)."""
    steps = read.steps
    for at, step in enumerate(steps):
        found = _hand_take(read, at)
        if found is None:
            continue
        holder, slot, chooser, filt = found
        own = not chooser and exiles_your_own(step.node)
        whose = (
            "yours" if own else _whose(read.tree, read.unit, read.root, holder, slot)
        )
        avoided = _avoided(read, step.node)
        if avoided == "scope_failed" and (
            effect_scope_failed(read.root, step.node) == "Opponent"
        ):
            # "Each opponent who can't discards a card": the opponents' arm
            whose = "theirs"
        # (a gain carries what is discarded for it, never a card exiled from the hand)
        if not own and any(
            body == step.body and who == whose and not other_arm(step.branch, branch)
            for body, branch, who in hands
        ):
            continue
        if own and (read.unit.kind == "BeginGame" or _owner_may_play_after(steps, at)):
            # from the opening hand of a player who does not start (the enters links'
            # word); or plotted: no card lost, one cast later (``effect_events``)
            continue
        node = step.node
        if tag_of(node) == "Discard" and _discards_hand(node):
            amount, kind, counts = None, "counted", "HandSize"
        elif tag_of(node) in ("ChangeZone", "ChooseFromZone"):
            # the one card chosen from the revealed hand
            amount, kind, counts = 1, "fixed", ""
        else:
            amount, kind, counts = count_amount(getattr(node, "count", None))
        tag = tag_of(node) or ""
        # the share the record is read on: the card's controller's, who uses it
        facts = _base(read, step, "discard", tag, ROUTES["discard"], "yours")
        if tag == "Discard" and tag_of(getattr(node, "target", None)) == "ParentTarget":
            # "any target", then "that player discards": only where a player was hit
            facts["conditional"] = facts["conditional"] or any(
                tag_of(prior.node) == "DealDamage"
                and tag_of(getattr(prior.node, "target", None)) == "Any"
                for prior in steps[:at]
            )
        yield (
            at,
            DrawLink(
                whose=whose,
                amount=amount,
                amount_kind=kind,
                counts=counts,
                up_to=kind == "up_to" or tag_of(getattr(node, "count", None)) == "UpTo",
                discard_random=getattr(node, "random", False) is True,
                chooser=chooser,
                takes_filter=takes_filter(filt) if chooser else (),
                takes=_hand_arms(filt) if own else (),
                whole_line=own and len(steps) == 1,
                one_player=effect_owner_player_scope(read.root, holder) is None
                and whose not in ("yours", "each"),
                avoided=avoided,
                instead=given_as_offered(read.root, node),
                declinable=effect_owner_optional(read.root, node),
                owner_plays=tag == "ChangeZone" and _owner_may_play_after(steps, at),
                until_leaves=tag == "ChangeZone"
                and exiles_until_host_leaves(read.tree, read.unit, node),
                **facts,
            ),
        )


def repeated_amount(
    root: object, node: object, amount: int | None, amount_kind: str, counts: str
) -> tuple[int | None, str, str]:
    """``(amount, amount_kind, counts)`` of an instruction the wrapper repeats
    ("That player investigates for each nontoken creature exiled this way" —
    Declaration in Stone; "investigate X times"; "Repeat the following
    process X times" — Torment of Hailfire): a fixed number of times
    multiplies a fixed amount, any other count makes it counted, its own
    count's (an X: ``x``). Unchanged where nothing repeats it. Shared by the
    card and life links."""
    repeat = effect_wrapper_field(root, node, "repeat_for")
    if repeat is None:
        return amount, amount_kind, counts
    times, kind, repeat_counts = count_amount(repeat)
    if kind == "fixed" and times is not None and amount is not None:
        return amount * times, amount_kind, counts
    return (
        None,
        "x" if kind == "x" else "counted",
        repeat_counts or tag_of(repeat) or "",
    )


def _repeated(read: _Read, node: object, link: DrawLink) -> DrawLink:
    """A link whose instruction the wrapper repeats (:func:`repeated_amount`)."""
    amount, kind, counts = repeated_amount(
        read.root, node, link.amount, link.amount_kind, link.counts
    )
    if (amount, kind, counts) == (link.amount, link.amount_kind, link.counts):
        return link
    return replace(link, amount=amount, amount_kind=kind, counts=counts)


#: The instructions that remove, damage or counter the object an ability
#: names.
_REMOVALS: frozenset[str] = frozenset(
    {
        "Destroy",
        "DestroyAll",
        # damage, a leave route by the rules (CR 704.5g): Nin, the Pain
        # Artist's "deals X damage to target creature. That creature's
        # controller draws X cards"
        "DealDamage",
        "Counter",
        "Sacrifice",
        "ChangeZoneAll",
        "Bounce",
        "ChangeZone",
        "PutAtLibraryPosition",
        "PutOnTopOrBottom",
    }
)


def _compensated(read: _Read, at: int, link: DrawLink) -> DrawLink:
    """``link``, where the player who gains is the controller or owner of an
    object the ability refers to (``controller_of``), with whose that object
    can be (:attr:`DrawLink.target_side`, :func:`_object_side`) and whether
    the same ability removed or countered it before (:attr:`DrawLink.compensates`
    — Get Lost: "Destroy target creature … Its controller creates two Map
    tokens")."""
    if link.whose != "controller_of":
        return link
    removed = any(
        tag_of(step.node) in _REMOVALS
        and (
            tag_of(step.node) not in ("ChangeZone", "ChangeZoneAll")
            or getattr(step.node, "destination", None) != "Hand"
        )
        for step in read.steps[:at]
    )
    return replace(link, compensates=removed, target_side=_object_side(read, at))


def _object_side(read: _Read, at: int) -> str:
    """:func:`object_side` of the instruction at ``at``."""
    return object_side(read.root, [step.node for step in read.steps[:at]])


#: The zones whose cards have no controller (CR 109.4).
_UNCONTROLLED: frozenset[str] = frozenset({"Graveyard", "Hand", "Library", "Exile"})


def object_side(
    root: object, earlier: Sequence[TypedMirrorNode], *, controller: bool = False
) -> str:
    """Whose the object an instruction's "its controller" or "its owner" refers
    to can be: the nearest earlier instruction of the ability that names an
    object by a filter (its ``target``), its owner or controller side read by
    the shared filter reads (``reads.filter_controller_side``, an ``Owned``
    property): ``opponents`` ("exile a card from an opponent's graveyard" —
    Deadly Cover-Up; "target opponent's hand" — Apple of Eden), ``yours``, or
    ``any`` (Get Lost's "target creature, enchantment, or planeswalker";
    Lodestone Bauble's "target basic land cards from a player's graveyard").
    Where no earlier instruction names one (Swans of Bryn Argoll's "The
    source's controller": a damage source, anyone's, yours included) it is
    ``any``. The nearest object, not every leave link of the ability: Deadly
    Cover-Up destroys all creatures before the exile whose owner draws.
    ``earlier`` is the ability's instructions before this one, in order.
    Shared by the card links (``DrawLink.target_side``) and the life links
    (``LifeLink.target_side``). ``controller``: the reference asks for a
    controller, which only an object on the battlefield or the stack has
    (CR 109.4), so a card moved out of another zone is passed over (Heated
    Argument's "that creature's controller", after "exile a card from your
    graveyard")."""
    order = list(reversed(earlier))
    if controller:
        # a card moved out of a zone where none is controlled is read last
        order.sort(key=lambda node: getattr(node, "origin", None) in _UNCONTROLLED)
    for node in order:
        target = getattr(node, "target", None)
        if tag_of(target) not in ("Typed", "Or", "And"):
            continue
        for f in [target, *list_field(target, "filters")]:
            for prop in list_field(f, "properties"):
                if tag_of(prop) == "Owned":
                    owner = getattr(prop, "controller", None)
                    if owner == "You":
                        return "yours"
                    if owner == "Opponent":
                        return "opponents"
        side = filter_controller_side(target)
        if side not in ("you", "opponents") and effect_player_reach(root, node) in (
            "per_opponent",
            "opponents",
        ):
            # "for each opponent, exile up to one target permanent that player
            # controls" (King Solomon's Frogs): the reach names the side
            side = "opponents"
        return {"you": "yours", "opponents": "opponents"}.get(side or "", "any")
    return "any"


def _step_links(
    read: _Read, at: int, hands: _Hands, used: set[int]
) -> Iterator[DrawLink]:
    """The links of the instruction at ``at``."""
    steps = read.steps
    step = steps[at]
    node = step.node
    tag = tag_of(node) or ""
    if tag == "Draw":
        who = instruction_player(
            read.unit, read.root, node, getattr(node, "target", None), read.tree
        )
        whose, also = WHOSE_OF_SIDE[who.side], "opponent" if who.with_opponent else ""
        amount, kind, counts = count_amount(getattr(node, "count", None))
        facts = _base(read, step, "draw", tag, ROUTES["draw"], whose)
        facts.update(_gain_facts(read, at, whose, hands))
        yield DrawLink(
            whose=whose,
            to_granter=who.of_granter,
            amount=amount,
            amount_kind=kind,
            counts=counts,
            up_to=kind == "up_to",
            also=also,
            per_discarded=counts in _COUNTS_WHAT_LEFT
            and bool(facts.get("hand") or facts.get("discards"))
            and facts.get("discard_when") != "after",
            **facts,
        )
    elif tag == "Connive":
        whose = _permanent_side(getattr(node, "target", None))
        amount, kind, counts = count_amount(getattr(node, "count", None))
        facts = _base(read, step, "draw", tag, "CR 701.50a", whose)
        gained = _gain_facts(read, at, whose, hands)
        facts.update(gained)
        # 701.50a: "draws a card, then discards a card", that many times
        facts["discards"] = _add(amount, gained.get("discards", 0))
        facts["discard_when"] = "after"
        facts["discards_as_many"] = amount is None and not gained.get("discards", 0)
        yield DrawLink(
            whose=whose, amount=amount, amount_kind=kind, counts=counts, **facts
        )
    elif tag == "GiftDelivery" and tag_of(getattr(node, "kind", None)) == "Card":
        facts = _base(read, step, "draw", tag, "CR 702.174e", "theirs")
        yield DrawLink(
            whose="theirs", amount=1, amount_kind="fixed", counts="", **facts
        )
    elif tag == "SearchLibrary":
        yield from _search_links(read, at, hands, used)
    elif tag == "BecomeMonarch":
        # 726.2: "At the beginning of the monarch's end step, that player
        # draws a card"
        whose = _whose(
            read.tree, read.unit, read.root, node, getattr(node, "target", None)
        )
        facts = _base(read, step, "draw", tag, "CR 726.2", whose)
        yield DrawLink(
            whose=whose,
            amount=1,
            amount_kind="fixed",
            counts="",
            title="monarch",
            **facts,
        )
    elif tag == "Bounce":
        link = (
            _itself_back(read, at, hands)
            or _graveyard_bounce(read, at, hands)
            or _land_back(read, at, hands)
            or _put_then_back(read, at, hands)
        )
        if link is not None:
            yield link
    elif tag in ("ChangeZone", "ChangeZoneAll"):
        link = _move_link(read, at, hands)
        link = link and _from_the_look(read, at, link)
        if link is not None:
            yield _of_a_dig(read, at, link)
    elif tag == "Dig":
        link = _dig_link(read, at, hands, used)
        if link is not None:
            yield link
    elif (
        tag == "RevealUntil"
        and getattr(node, "kept_destination", None) == "Hand"
        and not _played_later(read.steps, at)
    ):
        whose = _whose(
            read.tree, read.unit, read.root, node, getattr(node, "player", None)
        )
        facts = _base(read, step, "to_hand", tag, ROUTES["to_hand"], whose)
        facts.update(_gain_facts(read, at, whose, hands))
        # "until you reveal three nonland cards" (Fathom Trawl): its count;
        # a later put of the same cards into the hand is this link's
        amount, kind, counts = count_amount(getattr(node, "count", None))
        used.update(
            id(st.node)
            for st in steps[at + 1 :]
            if _together(st, step)
            and tag_of(st.node) in ("ChangeZone", "ChangeZoneAll")
            and getattr(st.node, "destination", None) == "Hand"
            and tag_of(getattr(st.node, "target", None)) in _ASIDE_TARGETS
        )
        yield DrawLink(
            whose=whose, amount=amount, amount_kind=kind, counts=counts, **facts
        )
    elif tag == "RevealTop":
        link = _revealed_choice(read, at, hands, used)
        if link is not None:
            yield link
    elif tag == "SearchOutsideGame" and getattr(node, "destination", None) == "Hand":
        amount, kind, counts = count_amount(getattr(node, "count", None))
        facts = _base(read, step, "to_hand", tag, "CR 121.5 + 108.3b", "yours")
        if (lasts := effect_wrapper_field(read.root, node, "duration")) is not None:
            # "You may play a card you own from outside the game this turn"
            facts |= {
                "route": "play",
                "rule": f"{ROUTES['play']} + 108.3b",
                "window": _window(lasts),
            }
        facts["from_zone"] = "Outside"
        yield DrawLink(
            whose="yours",
            amount=amount,
            amount_kind=kind,
            counts=counts,
            up_to=kind == "up_to",
            **facts,
        )
    elif tag == "SeparateIntoPiles":
        chosen = getattr(node, "chosen_pile_effect", None)
        for inner in iter_typed_nodes(chosen):
            used.add(id(inner))
        for inner in iter_typed_nodes(getattr(node, "unchosen_pile_effect", None)):
            used.add(id(inner))
        if not any(
            tag_of(n) == "ChangeZone" and getattr(n, "destination", None) == "Hand"
            for n in iter_typed_nodes(chosen)
        ):
            return
        facts = _base(read, step, "to_hand", tag, ROUTES["to_hand"], "yours")
        yield DrawLink(
            whose="yours",
            amount=None,
            amount_kind="unknown",  # another player's split decides it
            counts="",
            looked=cards_piled(node),
            chooser=_chooser(node),
            **facts,
        )
    elif tag in ("Explore", "ExploreAll"):
        # 701.44a: a land card revealed goes into the hand, a nonland card
        # may go into the graveyard: one card looked at, kept on a land. The
        # land is the explore's own rule, read by the number at the deck's
        # land share, not a condition (``conditional`` keeps only a real one)
        facts = _base(read, step, "to_hand", tag, "CR 121.5 + 701.44a", "yours")
        amount: int | None = 1
        kind = "fixed"
        if tag == "ExploreAll":
            amount, kind = None, "counted"
        yield DrawLink(
            whose="yours",
            amount=amount,
            amount_kind=kind,
            counts="",
            looked=amount,
            **facts,
        )
    elif tag == "Discover":
        facts = _base(read, step, "to_hand", tag, "CR 121.5 + 701.57a", "yours")
        yield DrawLink(
            whose="yours",
            amount=1,
            amount_kind="fixed",
            counts="",
            free=True,
            play_mode="cast",
            window="resolving",
            **facts,
        )
    elif tag in DIGITAL_TO_HAND:
        link = _digital_link(read, at, hands)
        if link is not None:
            yield link
    elif tag == "Learn":
        facts = _base(read, step, "to_hand", tag, "CR 121.5 + 701.48a", "yours")
        facts["from_zone"] = "Outside"
        yield DrawLink(whose="yours", amount=1, amount_kind="fixed", counts="", **facts)
    elif tag in (
        "GrantCastingPermission",
        "CastFromZone",
        "CastCopyOfCard",
        "HideawayConceal",
        "FreeCastFromZones",
    ):
        link = _play_link(read, at)
        link = link and _from_the_look(read, at, link)
        if link is not None:
            yield link
    elif tag in ("Investigate", "Token"):
        link = _token_link(read, at)
        if link is not None:
            yield link
    elif tag in ("Scry", "Surveil"):
        whose = _whose(
            read.tree, read.unit, read.root, node, getattr(node, "target", None)
        )
        amount, kind, counts = count_amount(getattr(node, "count", None))
        rule = "CR 701.22a" if tag == "Scry" else "CR 701.25a"
        facts = _base(read, step, "select", tag, rule, whose)
        yield DrawLink(
            whose=whose, amount=amount, amount_kind=kind, counts=counts, **facts
        )
    elif tag == "Clash":
        facts = _base(read, step, "select", tag, "CR 701.30a", "yours")
        yield DrawLink(whose="yours", amount=1, amount_kind="fixed", counts="", **facts)
    elif tag == "PutAtLibraryPosition":
        link = _library_put(read, at)
        if link is not None:
            yield link


#: The quantities of a draw counted off what the same ability took from the
#: hand ("then draws that many cards" — Fable of the Mirror-Breaker's chapter
#: II, Teferi's Puzzle Box; Windfall's greatest number discarded).
_COUNTS_WHAT_LEFT: frozenset[str] = frozenset(
    {"PreviousEffectAmount", "FilteredTrackedSetSize", "EventContextAmount"}
)


def _chooser(node: object, before: Sequence[object] = ()) -> str:
    """Who chooses, as phase's ``chooser`` says it (``reads.chooser_tag``):
    ``you`` or ``opponent``. A pile the opponent an ability elects picks ("An
    opponent chooses one of those piles" — Curator of Destinies) is phase's
    ``pile_chooser``; a player named before it ("Target opponent chooses one" —
    Intuition: ``DeclaredPlayer``) is the one the choice of a target among
    ``before`` names."""
    if getattr(node, "pile_chooser", None) == "ElectedOpponent":
        return "opponent"
    named = getattr(node, "chooser", None)
    if isinstance(named, MirrorVariant) and named.key == "DeclaredPlayer":
        asked = [n for n in before if tag_of(n) == "TargetOnly"][-1:]
        whose = {getattr(getattr(n, "target", None), "controller", None) for n in asked}
        return "opponent" if whose == {"Opponent"} else ""
    tag = chooser_tag(node)
    if tag in OPPONENT_CHOOSERS:
        return "opponent"
    return "you" if tag else ""


def _played_later(steps: list[_Step], at: int) -> bool:
    """Whether a play permission later in the body reads the cards the
    instruction at ``at`` set aside ("reveal cards … until you reveal a nonland
    card … You may cast that card without paying its mana cost" — Treasure
    Keeper): the play link carries them, no second link does."""
    return any(
        _together(s, steps[at])
        and tag_of(s.node) in ("CastFromZone", "GrantCastingPermission")
        for s in steps[at + 1 :]
    )


class _Split(NamedTuple):
    """What a choice that splits cards set aside keeps (:func:`_split`)."""

    #: Whether any of the cards reaches a hand at all.
    to_hand: bool
    amount: int | None
    amount_kind: str
    up_to: bool
    chooser: str
    #: The choice and every put after it, read with the split.
    nodes: tuple[int, ...]


def _split(
    steps: list[_Step], at: int, set_aside: int | None, *, pile: bool
) -> _Split | None:
    """The one rule for a choice that splits the cards an instruction at ``at``
    set aside — a search (Gifts Ungiven, Intuition), a reveal (Steam Augury,
    Murmurs from Beyond, Atraxa), a dig (Curator of Destinies, Epiphany at the
    Drownyard, The Celestial Toymaker) — read off phase's ``ChooseFromZone``
    and the puts after it, up to the next search. ``None`` where no choice
    follows.

    * **Who chooses** is the choice's ``chooser`` as phase types it (``you`` or
      ``opponent``). Phase types the controller where Intuition's text says
      "Target opponent chooses" and The Celestial Toymaker's "Defending player
      chooses": read as typed, listed in the backlog.
    * **Who separates** is not in the parse; it is no fact here.
    * **What is kept** is what the puts after the choice send to a hand, each
      put's own destination: the first moves the chosen cards, a second the
      rest. The chosen to a hand: the choice's count. The rest to a hand: the
      cards set aside less the count (Gifts Ungiven: 2 of 4). No put to a hand:
      nothing is gained (Elemental Teachings' lands go onto the battlefield;
      Emergent Ultimatum's are cast, its play link carrying them).
    * **A put for the chosen cards only**: a pick by you is the cards you pick
      (Atraxa: up to 8 of 10); a pick by another player, or any pick among
      piles a dig set aside keeping none (``pile``), keeps a number the parse
      does not fix — no amount. Phase types "separate them into two piles. An
      opponent chooses one of those piles. Put that pile into your hand" (Steam
      Augury) and "An opponent chooses one of them. Put that card into your
      graveyard and the rest into your hand" (Murmurs from Beyond) the same
      way, so neither reads a count."""
    choice: TypedMirrorNode | None = None
    puts: list[TypedMirrorNode] = []
    for s in steps[at + 1 :]:
        if not _together(s, steps[at]):
            continue
        tag = tag_of(s.node)
        if tag == "SearchLibrary":
            break
        if choice is None and tag == "ChooseFromZone":
            choice = s.node
        elif choice is not None and tag in _PUTS:
            puts.append(s.node)
    if choice is None:
        return None
    nodes = (id(choice), *(id(p) for p in puts))
    chooser = _chooser(choice, [s.node for s in steps])
    dests = [getattr(p, "destination", None) for p in puts]
    if "Hand" not in dests:
        return _Split(
            to_hand=False,
            amount=None,
            amount_kind="unknown",
            up_to=False,
            chooser=chooser,
            nodes=nodes,
        )
    n = getattr(choice, "count", None)
    count = n if isinstance(n, int) else None
    up_to = getattr(choice, "up_to", False) is True
    first, rest = dests[0], (dests[1] if len(dests) > 1 else None)
    if first == "Hand" and rest is None:
        if pile or chooser != "you" or count is None:
            return _Split(
                to_hand=True,
                amount=None,
                amount_kind="unknown",
                up_to=False,
                chooser=chooser,
                nodes=nodes,
            )
        return _Split(
            to_hand=True,
            amount=count,
            amount_kind="up_to" if up_to else "fixed",
            up_to=up_to,
            chooser=chooser,
            nodes=nodes,
        )
    if first == "Hand" and rest != "Hand":
        if count is None:
            return _Split(
                to_hand=True,
                amount=None,
                amount_kind="unknown",
                up_to=False,
                chooser=chooser,
                nodes=nodes,
            )
        return _Split(
            to_hand=True,
            amount=count,
            amount_kind="up_to" if up_to else "fixed",
            up_to=up_to,
            chooser=chooser,
            nodes=nodes,
        )
    if first != "Hand":
        if count is None or set_aside is None:
            return _Split(
                to_hand=True,
                amount=None,
                amount_kind="unknown",
                up_to=False,
                chooser=chooser,
                nodes=nodes,
            )
        return _Split(
            to_hand=True,
            amount=max(set_aside - count, 0),
            amount_kind="fixed",
            up_to=False,
            chooser=chooser,
            nodes=nodes,
        )
    return _Split(
        to_hand=True,
        amount=set_aside,
        amount_kind="fixed" if set_aside else "unknown",
        up_to=False,
        chooser=chooser,
        nodes=nodes,
    )


def _revealed_choice(
    read: _Read, at: int, hands: _Hands, used: set[int]
) -> DrawLink | None:
    """A reveal of the top cards followed by a choice (:func:`_split`): "reveal
    the top ten cards of your library. For each card type, you may put a card
    of that type from among the revealed cards into your hand" (Atraxa, Grand
    Unifier). A reveal alone moves no card (CR 701.20b)."""
    step = read.steps[at]
    looked, _kind, _counts = count_amount(getattr(step.node, "count", None))
    split = _split(read.steps, at, looked, pile=False)
    if split is None:
        return None
    used.update(split.nodes)
    if not split.to_hand:
        return None
    whose = _whose(
        read.tree, read.unit, read.root, step.node, getattr(step.node, "player", None)
    )
    facts = _base(read, step, "to_hand", "RevealTop", ROUTES["to_hand"], whose)
    facts.update(_gain_facts(read, at, whose, hands))
    of_each = chooses_of_the_shown(read.steps[at + 1].node)
    if of_each:
        facts["unpriced"] = (ONE_OF_EACH,)
    return DrawLink(
        whose=whose,
        amount=split.amount,
        amount_kind=split.amount_kind,
        counts="",
        looked=looked,
        up_to=split.up_to or of_each,
        chooser=split.chooser,
        **facts,
    )


def _search_links(
    read: _Read, at: int, hands: _Hands, used: set[int]
) -> Iterator[DrawLink]:
    """A search of a library and what puts its cards (every put up to the next
    search is read with it). To a hand: ``to_hand``; on top of a library:
    ``select``. A choice that splits the found cards (``ChooseFromZone``)
    keeps its count when the chosen cards go to a hand (Intuition: one of
    three), the rest when they go elsewhere (Gifts Ungiven: two of four to
    the graveyard), the searched cards being ``looked``, the chooser said.
    Where the put to a hand sits in one arm of exclusive outcomes and a put
    on top of the library in another, that arm is a tutor to the top
    (:func:`_top_in_other_arm`: Loyal Inventor's "Otherwise, put that card on
    top of your library", one filtered card, the owner's ruling R14)."""
    step = read.steps[at]
    node = step.node
    amount, kind, counts = count_amount(getattr(node, "count", None))
    searcher = _searcher(read, at)
    takes = take_arms(getattr(node, "filter", None))
    own_name = asks_own_name(getattr(node, "filter", None), read.tree.name)
    split = _split_to_hand(node)
    puts = _search_puts(read.steps, at)
    used.update(id(p) for p in puts)
    choice = _split(read.steps, at, amount, pile=False)
    looked: int | None = None
    chooser = ""
    if choice is not None:
        used.update(choice.nodes)
        if not choice.to_hand:
            return
        looked, chooser = amount, choice.chooser
        amount, kind = choice.amount, choice.amount_kind
        dest = "Hand"
    elif split is not None:
        # "put one onto the battlefield tapped and the other into your
        # hand" (Cultivate): the pile the split sends to a hand
        amount, kind, counts = split
        dest = "Hand"
    else:
        dests = [getattr(p, "destination", None) for p in puts]
        if "Hand" in dests:
            dest = "Hand"
        elif any(tag_of(p) == "PutAtLibraryPosition" for p in puts) or (
            "Library" in dests
        ):
            dest = "Library"
        else:
            return
        step = _deciding_put_branch(read.steps, at, puts, dest)
    if dest == "Library":
        top = any(_is_top_put(put) for put in puts)
        link = _top_link(read, step, searcher, amount, kind, counts, to_top=top)
        yield replace(link, takes=takes)
        return
    facts = _base(
        read, step, "to_hand", "SearchLibrary", "CR 121.5 + 701.23a", searcher
    )
    facts.update(_gain_facts(read, at, searcher, hands))
    yield DrawLink(
        whose=searcher,
        amount=amount,
        amount_kind=kind,
        counts=counts,
        up_to=kind == "up_to" or (choice is not None and choice.up_to),
        looked=looked,
        chooser=chooser,
        takes=takes,
        own_name=own_name,
        **facts,
    )
    other = _top_in_other_arm(read.steps, at, step)
    if other is not None:
        used.add(id(other.node))
        # the search's own facts, in the arm of the put on top
        top_step = replace(step, branch=other.branch)
        link = _top_link(read, top_step, searcher, amount, kind, counts, to_top=True)
        yield replace(link, takes=takes)


def _is_top_put(put: object) -> bool:
    """Whether an instruction puts the found card on top of a library (not the
    card itself: Green Sun's Zenith's shuffle of itself is no tutor)."""
    return (
        tag_of(put) == "PutAtLibraryPosition"
        and tag_of(getattr(put, "position", None)) == "Top"
        and tag_of(getattr(put, "target", None)) != "SelfRef"
    )


def _top_link(
    read: _Read,
    step: _Step,
    searcher: str,
    amount: int | None,
    kind: str,
    counts: str,
    *,
    to_top: bool,
) -> DrawLink:
    """A search whose found cards go into a library: ``select``, a tutor to the
    top (:attr:`DrawLink.to_top`) where a put puts them on top."""
    facts = _base(read, step, "select", "SearchLibrary", "CR 701.23a + 401.4", searcher)
    return DrawLink(
        whose=searcher,
        amount=amount,
        amount_kind=kind,
        counts=counts,
        to_top=to_top,
        **facts,
    )


def _top_in_other_arm(steps: list[_Step], at: int, hand: _Step) -> _Step | None:
    """The put on top of a library, after the search at ``at``, in another arm
    of the exclusive outcomes the search's put to a hand sits in (``hand``'s
    branch): "Put that card into your hand if you control an Assassin.
    Otherwise, put that card on top of your library" (Loyal Inventor); else
    ``None``."""
    if not hand.branch:
        return None
    # stricter than ``_compatible``: the same outcome group at the same depth
    # under the same outer arms, not any exclusive pair
    head = hand.branch[-1]
    for step in steps[at + 1 :]:
        if tag_of(step.node) == "SearchLibrary":
            return None
        if not _is_top_put(step.node) or len(step.branch) != len(hand.branch):
            continue
        last = step.branch[-1]
        if (
            step.branch[:-1] == hand.branch[:-1]
            and last.group == head.group
            and last.kind == head.kind
            and last.arm != head.arm
        ):
            return step
    return None


def _deciding_put_branch(
    steps: list[_Step], at: int, puts: list[TypedMirrorNode], dest: str
) -> _Step:
    """The search at ``at``, in the exclusive outcomes of the put that decides
    where its cards go (the first put to ``dest``) where those decide the
    search's (``outcomes.decides``, which the mana links' searches read too):
    "Search your library for a card, exile it … Any opponent may have you put
    that card into your hand. If no player does, you draw three cards"
    (Distant Memories) puts the found card into a hand only in the arm the
    "if no player does" does not give."""
    step = steps[at]
    deciding = next(
        (
            put
            for put in puts
            if (
                getattr(put, "destination", None) == "Hand"
                if dest == "Hand"
                else tag_of(put) == "PutAtLibraryPosition"
                or getattr(put, "destination", None) == "Library"
            )
        ),
        None,
    )
    put_step = next((s for s in steps[at + 1 :] if s.node is deciding), None)
    if put_step is None or not decides(step.branch, put_step.branch):
        return step
    return replace(step, branch=put_step.branch)


def _searcher(read: _Read, at: int) -> str:
    """Whose library a search is of, as :func:`_whose` reads its
    ``target_player``, or the players the clause is done by ("Choose two target
    players. Each of them searches their library" — Scheming Symmetry)."""
    node = read.steps[at].node
    return _whose(
        read.tree, read.unit, read.root, node, getattr(node, "target_player", None)
    )


#: The kinds of card ``data/graveyard_counts.json`` counts, by the types a return names.
#: An instant alone or a sorcery alone reads the two together (HIGH).
_FOUND: dict[frozenset[str], str] = {
    frozenset({"Creature"}): "creature",
    frozenset({"Instant", "Sorcery"}): "spells",
    frozenset({"Instant"}): "spells",
    frozenset({"Sorcery"}): "spells",
    frozenset({"Land"}): "land",
    frozenset({"Permanent"}): "permanent",
    frozenset({"Card"}): "all",
    frozenset({"Creature", "Land"}): "creature+land",
}


def _grave_kind(target: object) -> str:
    """The card kind of a graveyard ``target`` names (:attr:`DrawLink.grave_kind`)."""
    arms = list_field(target, "filters") if tag_of(target) == "Or" else [target]
    core = frozenset(
        word
        for arm in arms
        for word in list_field(arm, "type_filters")
        if isinstance(word, str)
    )
    non = {w for arm in arms for w in filter_non_types(arm)}
    # "noncreature, nonland card": a lone "nonland" keeps the wider kind
    if core == {"Card"} and {"Creature", "Land"} <= non:
        return "noncreature"
    if len(arms) > 1 and core not in _FOUND and any(map(_any_creature, arms)):
        # "a creature or planeswalker card": there whenever a creature card is
        return "creature"
    return _FOUND.get(core, "")


def _any_creature(arm: object) -> bool:
    """Whether an arm takes every creature card, or all but those of a subtype."""
    kinds = list_field(arm, "type_filters")
    asked = {tag_of(p) for p in list_field(arm, "properties")}
    return (
        [one for one in kinds if getattr(one, "key", "") != "Non"] == ["Creature"]
        and "Creature" not in filter_non_types(arm)
        and asked <= _NO_KIND
    )


def _picked_in_your_graveyard(steps: list[_Step], at: int) -> object | None:
    """The filter of the one card of your graveyard the instruction right before the one
    at ``at`` chose (phase's ``ChooseFromZone``, whoever chooses: Tasigur's "a nonland
    card of an opponent's choice"), which that one moves; ``None`` where none did."""
    node = steps[at - 1].node if at and _together(steps[at - 1], steps[at]) else None
    if (
        tag_of(node) != "ChooseFromZone"
        or getattr(node, "zone", None) != "Graveyard"
        or getattr(node, "zone_owner", None) != "Controller"
        or getattr(node, "count", None) != 1
    ):
        return None
    filt = getattr(node, "filter", None)
    return filt if tag_of(filt) == "Typed" else None


def _returned(read: _Read, at: int, target: object) -> dict[str, Any]:
    """Which cards of your graveyard a return to your hand is one of: the counted kind
    (:attr:`DrawLink.grave_kind`), every arm of the filter (:attr:`DrawLink.takes`), and
    what the same ability mills before it (:attr:`DrawLink.mills_first`)."""
    named = tag_of(target) in ("Typed", "Or")
    takes = take_arms(target) if named else ()
    kind = _grave_kind(target)
    if (
        kind == "all"
        and takes
        and all(any(w.startswith(TAKES_KINDS) for w in arm) for arm in takes)
    ):
        # "target outlaw card": a card of subtypes is not any card, so it waits
        kind = ""
    return {
        "grave_kind": kind,
        "takes": takes,
        "mills_first": _mills_first(read, at) if named else 0,
    }


def _mills_first(read: _Read, at: int) -> int:
    """How many cards of a printed number the ability mills before step ``at`` from a
    library that may be yours, a target player's you may choose among them ("mill three
    cards, then return a land card from your graveyard to your hand": Pothole Mole; the
    instructions are followed in order, CR 608.2c), 0 for none."""
    return sum(
        count_amount(getattr(step.node, "count", None))[0] or 0
        for step in read.steps[:at]
        if tag_of(step.node) == "Mill"
        and step.body == read.steps[at].body
        and count_amount(getattr(step.node, "count", None))[1] == "fixed"
        and _whose(
            read.tree,
            read.unit,
            read.root,
            step.node,
            getattr(step.node, "target", None),
        )
        in YOURS
    )


def _itself_back(read: _Read, at: int, hands: _Hands) -> DrawLink | None:
    """The card itself returned to its player's hand by an ability that works from the
    graveyard ("10-19 | Return this card to your hand. Activate only if this card is in
    your graveyard": Loathsome Troll), as a move from there says it (CR 400.7)."""
    step = read.steps[at]
    itself = tag_of(getattr(step.node, "target", None)) == "SelfRef"
    if not itself or read.granted or not works_only_from_graveyard(read.unit):
        return None
    facts = _base(read, step, "to_hand", "Bounce", ROUTES["to_hand"], "yours")
    facts.update(_gain_facts(read, at, "yours", hands))
    facts["from_zone"] = "Graveyard"
    return DrawLink(whose="yours", amount=1, amount_kind="fixed", counts="", **facts)


def _aimed_before(read: _Read, at: int) -> _Step | None:
    """The ``TargetOnly`` before ``at``: what "that card" there was chosen as ("choose
    target instant or sorcery card in your graveyard, then roll a d20 ... You may put
    that card on top of your library")."""
    return next(
        (s for s in reversed(read.steps[:at]) if tag_of(s.node) == "TargetOnly"), None
    )


def _graveyard_bounce(read: _Read, at: int, hands: _Hands) -> DrawLink | None:
    """A ``Bounce`` of cards in a graveyard (``reads.graveyard_recursion``'s
    legacy shape: its subject carries ``InZone: Graveyard``, or is the cards
    a ``TargetOnly`` before it chose there — Deliver Unto Evil's "Choose up to
    four target cards in your graveyard … return those cards to your hand").
    A permanent returned to a hand is the leave family's."""
    step = read.steps[at]
    target = getattr(step.node, "target", None)
    chose = target
    multi = None
    if tag_of(target) == "ParentTarget":
        earlier = _aimed_before(read, at)
        if earlier is None:
            return None
        chose = getattr(earlier.node, "target", None)
        multi = effect_wrapper_field(read.root, earlier.node, "multi_target")
    if "Graveyard" not in filter_inzone_zones(chose):
        return None
    most = getattr(multi, "max", None) if multi is not None else None
    amount, kind, counts = count_amount(most) if most is not None else (1, "fixed", "")
    if multi is not None and kind == "fixed" and getattr(multi, "min", 0) == 0:
        kind = "up_to"
    whose = _hand_owner(chose)
    facts = _base(read, step, "to_hand", "Bounce", ROUTES["to_hand"], whose)
    facts.update(_gain_facts(read, at, whose, hands))
    facts["from_zone"] = "Graveyard"
    if whose == "yours":
        facts.update(_returned(read, at, chose))
    if "ZoneChangedThisTurn" in filter_predicates(chose):
        facts.update(_put_this_turn(read, facts, whose, amount))
    return DrawLink(
        whose=whose,
        amount=amount,
        amount_kind=kind,
        counts=counts,
        up_to=kind == "up_to",
        **facts,
    )


def _put_then_back(read: _Read, at: int, hands: _Hands) -> DrawLink | None:
    """The card the same ability put onto the battlefield from your graveyard or your
    library, returned to your hand at the turn's end (Swift Warkite): a card more there.
    One put from your hand alone is the card you had."""
    from mtg_utils._analysis.links.enters import enter_links

    step = read.steps[at]
    target = tag_of(getattr(step.node, "target", None))
    if read.granted or target not in ("ParentTarget", "TrackedSet"):
        return None
    put = next(
        (
            put
            for put in enter_links(read.tree)
            if read.tree.units[int(put.unit.rpartition("|")[2])] is read.unit
            and (put.lasts, put.zone_whose) == ("Bounce", "yours")
            and put.from_zone != "hand"
        ),
        None,
    )
    if put is None:
        return None
    facts = _base(read, step, "to_hand", "Bounce", ROUTES["to_hand"], "yours")
    facts.update(_gain_facts(read, at, "yours", hands))
    facts["from_zone"] = "Library" if put.from_zone == "library" else "Graveyard"
    one = put.count == "one"
    return DrawLink(
        whose="yours",
        amount=1 if one else None,
        amount_kind="fixed" if one else "counted",
        counts="",
        put_from=put.from_zone,
        **facts,
    )


def _land_back(read: _Read, at: int, hands: _Hands) -> DrawLink | None:
    """The land a LAND returns to its player's hand as it enters (Arid Archway, the
    bounce lands: ``mana.LandCost.returned``): a card of its own there, for the land
    makes the mana of both (the coordinator's G709.1). Any other permanent returned
    to a hand is the leave family's."""
    from mtg_utils._analysis.links.mana import tree_land_costs

    if (
        read.granted
        or not read.tree.is_type("Land")
        or not is_self_enters_trigger(read.unit)
    ):
        return None
    back = sum(cost.lands for cost in tree_land_costs(read.tree) if cost.returned)
    if not back:
        return None
    facts = _base(read, read.steps[at], "to_hand", "Bounce", ROUTES["to_hand"], "yours")
    facts.update(_gain_facts(read, at, "yours", hands))
    facts["from_zone"] = BATTLEFIELD
    return DrawLink(
        whose="yours", amount=int(back), amount_kind="fixed", counts="", **facts
    )


def _cost_exiled_yours(tree: ConceptTree) -> int:
    """How many permanents of yours the card's additional cost exiles ("As an additional
    cost to cast this spell, exile a creature you control": Fear of Abduction)."""
    paid = additional_cost(tree)
    data = paid.get("data") or {}
    if paid.get("type") != "Required" or data.get("type") != "Exile":
        return 0
    yours = (data.get("filter") or {}).get("controller") == "You"
    if not yours or data.get("zone"):
        return 0
    many = cost_count(data)
    return 0 if many == ANY_NUMBER else many  # (X may be 0)


def _set_aside_owner(read: _Read, at: int) -> str:
    """Whose hand cards an earlier instruction set aside go to (CR 400.3: a
    card goes to its owner's hand): the player whose library, hand or
    graveyard the earlier instruction took them from in the same ability
    (Necropotence's exile of the top of your library; Memory Jar's each
    hand), else in another ability of the card that exiles them (Bag of
    Holding's discarded cards); yours where no instruction names another
    player."""
    sources = [s.node for s in read.steps[:at] if tag_of(s.node) in _SETS_ASIDE]
    if not sources:
        sources = [
            s.node
            for unit in read.tree.units
            if unit is not read.unit
            for s in _steps(read.tree, unit.node)
            if tag_of(s.node) in _SETS_ASIDE
            and getattr(s.node, "destination", "Exile") in ("Exile", None)
        ]
    owners = set()
    for src in sources:
        slot = getattr(src, "player", None)
        whose = _whose(read.tree, read.unit, read.root, src, slot)
        if tag_of(src) in ("ChangeZone", "ChangeZoneAll") and whose == "yours":
            filt = getattr(src, "target", None)
            owner = _hand_owner(filt)
            whose = "yours" if owner == "chosen" else owner
        owners.add(whose)
    if len(owners) == 1:
        return owners.pop()
    return "yours" if not owners else "either"


#: The instructions that set cards aside for a later move to a hand.
_SETS_ASIDE: frozenset[str] = frozenset(
    {
        "ExileTop",
        "ExileFromTopUntil",
        "Dig",
        "RevealUntil",
        "ChangeZone",
        "ChangeZoneAll",
    }
)

#: The targets that name cards an earlier instruction set aside.
_ASIDE_TARGETS: frozenset[str] = frozenset(
    {
        "ParentTarget",
        "TrackedSet",
        "TrackedSetFiltered",
        "ExiledBySource",
        "Any",
        "TriggeringSource",
    }
)

#: What a put after a digital instruction names when it moves the cards that
#: instruction put into the hand: the cards set aside (:data:`_ASIDE_TARGETS`)
#: or the card it made ("draft a card from ~'s spellbook, then exile it":
#: ``LastCreated``).
_DIGITAL_PUT_TARGETS: frozenset[str] = _ASIDE_TARGETS | {"LastCreated"}


def _conjured(node: object) -> tuple[int | None, str, str]:
    """``(amount, amount_kind, counts)`` of a conjure: its ``cards`` entries
    added (DD2.1: "creates one or more actual cards"; "conjure two cards named
    Forest" is one entry of two), a fixed total where every entry is fixed,
    else the first unfixed entry's reading."""
    reads = [count_amount(getattr(e, "count", None)) for e in list_field(node, "cards")]
    if len(reads) == 1:
        return reads[0]
    total = 0
    for amount, kind, counts in reads:
        if amount is None:
            return amount, kind, counts
        total += amount
    return total, "fixed", ""


#: The word of a seek that follows a discard of a whole hand in its own body
#: ("Target player discards all the cards in their hand, then seeks that many
#: nonland cards" — Chaos Balor): phase types the seek's count as a fixed one
#: and the discarded player is the instruction's own choice, so the cards
#: gained are no gain of yours the parse can size; the link is kept out of the
#: gaining label (:func:`labels.gains_cards`) with this word.
SEEKS_AS_MANY = "a seek of as many cards as the same instruction discards"
#: "Return ... card in your graveyard that was put there from the battlefield this
#: turn": the graveyard's count is not its supply, so it has no number.
PUT_THIS_TURN = (
    "unsized: a card put there this turn: the graveyard's count is not its supply"
)


#: "For each color pair, choose a card that's exactly those colors from among them": of
#: how many kinds there is a card among those shown is the deck's, and no file has it.
ONE_OF_EACH = "unsized: a card of each kind among those shown, as many as the deck has"


#: The turns a return of a card put there this turn can follow: every player's (an
#: instant, a flash card, an ability used at any time), your own alone.
A_ROUND = "round"
OWN_TURNS = "own"


def _put_this_turn(
    read: _Read, facts: dict[str, Any], whose: str, amount: int | None
) -> dict[str, Any]:
    """A return of one card of yours put there this turn waits for a permanent of yours
    to go (:attr:`DrawLink.this_turn`); any other number of them has no number."""
    if whose != "yours" or amount != 1 or not facts.get("grave_kind"):
        return {"unpriced": (PUT_THIS_TURN,)}
    at_any_time = (
        facts["delivery"] == "activated"
        or read.tree.is_type("Instant")
        or "Flash" in read.tree.card_keywords
    )
    return {"this_turn": A_ROUND if at_any_time else OWN_TURNS}


def _seeks_what_was_discarded(read: _Read, at: int) -> bool:
    """Whether a ``Seek`` follows, in its own body and outcome, a ``Discard``
    of a whole hand (:func:`_discards_hand`)."""
    here = read.steps[at]
    return tag_of(here.node) == "Seek" and any(
        step.body == here.body
        and step.branch == here.branch
        and tag_of(step.node) == "Discard"
        and _discards_hand(step.node)
        for step in read.steps[:at]
    )


def _digital_link(read: _Read, at: int, hands: _Hands) -> DrawLink | None:
    """A digital-only instruction that puts cards into a hand
    (:data:`DIGITAL_TO_HAND`): its cards gained, read as a draw's (the owner's
    decision 70), the hand facts of its ability beside them (a discard before
    or after it in the same ability: "discard a card, then seek a nonland
    card", a rummage; "seek two nonland cards, then discard a card", a loot;
    :func:`_gain_facts`). A seek's count is its own; a conjure's the cards of
    its entries (:func:`_conjured`); a draft's one (phase's draft carries no
    count: "draft a card from ~'s spellbook"). ``None`` where it puts the cards
    elsewhere than a hand (a conjure into a library, a graveyard or onto the
    battlefield; a draft onto the battlefield), or where a later put of its
    body moves the cards an instruction set aside elsewhere than a hand ("seek
    a land card and put it onto the battlefield tapped", an arrival; "draft a
    card ..., then exile it. Until end of turn, you may play that card"), the
    puts read as a search's are (:func:`_search_puts`). Which of several
    instructions' cards such a put moves is not in the parse: each
    instruction it follows is read as moved ("Seek a Mountain card, a Forest
    card, and a non-Mountain, non-Forest land card. Put one of them onto the
    battlefield and put one of them into your graveyard": none gained, one
    by the text; the conservative reading).
    Who gains is the instruction's player (:func:`_whose`: "the exiled card's
    owner seeks", Cackling Observer, is another player's)."""
    step = read.steps[at]
    node = step.node
    tag = tag_of(node) or ""
    if getattr(node, "destination", None) != "Hand":
        return None
    for put in _search_puts(read.steps, at):
        if (
            tag_of(getattr(put, "target", None)) in _DIGITAL_PUT_TARGETS
            and getattr(put, "destination", None) != "Hand"
        ):
            return None
    rule, zone = DIGITAL_TO_HAND[tag]
    if tag == "Conjure":
        amount, kind, counts = _conjured(node)
    elif tag == "Seek":
        amount, kind, counts = count_amount(getattr(node, "count", None))
    else:
        amount, kind, counts = 1, "fixed", ""
    whose = _whose(read.tree, read.unit, read.root, node, None)
    if _seeks_what_was_discarded(read, at):
        whose = "either"
    facts = _base(read, step, "to_hand", tag, rule, whose)
    facts.update(_gain_facts(read, at, whose, hands))
    facts["from_zone"] = zone
    if whose == "either" and tag == "Seek":
        facts["unpriced"] = (SEEKS_AS_MANY,)
    if read.unit is not None and triggers_only_once(read.unit):
        # "This ability triggers only once": one trigger a game, not a rate
        facts["repeatable"] = False
    return DrawLink(
        whose=whose,
        amount=amount,
        amount_kind=kind,
        counts=counts,
        up_to=kind == "up_to",
        **facts,
    )


def _move_link(read: _Read, at: int, hands: _Hands) -> DrawLink | None:
    """A ``ChangeZone`` / ``ChangeZoneAll`` that puts cards into a hand from a
    library, a graveyard or exile (CR 121.5), or onto the top of a library
    from one (a put a later draw finds: ``select``). A permanent returned to a
    hand (a bounce) is the leave family's."""
    step = read.steps[at]
    node = step.node
    tag = tag_of(node) or ""
    origin = getattr(node, "origin", None)
    dest = getattr(node, "destination", None)
    target = getattr(node, "target", None)
    zone = origin if isinstance(origin, str) else _zone_of(target)
    picked = _picked_in_your_graveyard(read.steps, at)
    if picked is not None:
        # "return a nonland card of an opponent's choice from your graveyard"
        target, zone = picked, "Graveyard"
    # a card from among the cards just milled is in the graveyard (CR 701.17c); "all Elf
    # cards from among them" says so itself, and one of a kind nobody reads stays a card
    asked = take_arms(getattr(target, "filter", None))
    every = tag == "ChangeZoneAll" and zone == "Graveyard" and asked != ((UNREAD,),)
    mill = milled_set(read.root, node) if every or not zone else None
    if mill is not None:
        zone = "Graveyard"
    if dest != "Hand" or zone in ("Hand", "Battlefield", "Stack", "Command"):
        return None
    if not zone:
        if tag_of(target) == "SelfRef":
            return None
        earlier = _from_library_before(read.steps, at)
        chosen = _chosen_before(read.steps, at)
        if tag_of(target) == "ParentTarget" and chosen is not None:
            # "choose target creature card in your graveyard. ... Otherwise, put it
            # into your hand" (Bortuk Bonerattle)
            target, zone = chosen, "Graveyard"
        elif tag_of(target) in ("Typed", "Or", "And") or earlier is None:
            return None
        else:
            aside = tag_of(earlier) in ("ExileTop", "ExileFromTopUntil")
            zone = "Exile" if aside else "Library"
    if tag == "ChangeZoneAll":
        amount, kind, counts = _all_found(read.steps, at) or (None, "counted", "All")
    else:
        multi = effect_wrapper_field(read.root, node, "multi_target")
        most = getattr(multi, "max", None) if multi is not None else None
        amount, kind, counts = (
            count_amount(most) if most is not None else (1, "fixed", "")
        )
        if mill is not None and multi is not None and most in (None, MISSING):
            # "any number of creature cards from among the milled cards"
            amount, kind = None, "open"
        elif multi is not None and kind == "fixed":
            kind = "up_to" if getattr(multi, "min", 0) == 0 else kind
    if effect_owner_player_scope(read.root, node) is not None:
        # "each player … returns to their hand each card they exiled" (Memory
        # Jar): the wrapper names the players
        whose = _whose(read.tree, read.unit, read.root, node, None)
    elif zone == "Library":
        whose = "yours"
    elif mill is not None:
        whose = _whose(
            read.tree, read.unit, read.root, mill, getattr(mill, "target", None)
        )
    elif tag_of(target) in _ASIDE_TARGETS:
        whose = _set_aside_owner(read, at)
        if whose == "theirs" and _cost_exiled_yours(read.tree):
            # "put each card exiled with it into its owner's hand", what its own cost
            # exiled among them: yours comes back to you; theirs is the end of the
            # removal, which the leave family reads
            whose, amount = "yours", _cost_exiled_yours(read.tree)
            kind, counts = "fixed", ""
    else:
        whose = _hand_owner(target)
    facts = _base(read, step, "to_hand", tag, ROUTES["to_hand"], whose)
    facts["own_exile"] = tag_of(target) == "ExiledBySource" and any(
        exiles_your_own(c.node)
        for unit in read.tree.units
        if unit is not read.unit
        for c in unit.effects
    )
    facts.update(_gain_facts(read, at, whose, hands))
    facts["from_zone"] = zone
    if zone == "Graveyard" and whose == "yours":
        facts.update(_returned(read, at, target))
    if "ZoneChangedThisTurn" in filter_predicates(target):
        facts.update(_put_this_turn(read, facts, whose, amount))
    if mill is not None:
        facts["milled"] = count_amount(getattr(mill, "count", None))[0]
        facts["takes"] = asked
    facts["each_color"] = bool(_colors_of(target)) and len(
        {c for s in read.steps for c in _colors_of(getattr(s.node, "target", None))}
    ) == len(COLOURS)
    return DrawLink(
        whose=whose,
        amount=amount,
        amount_kind=kind,
        counts=counts,
        up_to=kind == "up_to",
        also=_beside(read, node),
        **facts,
    )


def _colors_of(target: object) -> set[str]:
    """The colors a target has to have ("target card of that color")."""
    props = list_field(target, "properties")
    return {str(getattr(p, "color", "")) for p in props if tag_of(p) == "HasColor"}


def _your_lands(count: object) -> bool:
    """Whether a count is "the number of lands you control"."""
    qty = getattr(count, "qty", None)
    filt = getattr(qty, "filter", None)
    return (
        tag_of(qty) == "ObjectCount"
        and getattr(filt, "controller", None) == "You"
        and list_field(filt, "type_filters") == ["Land"]
    )


def _puts_lands(node: object) -> bool:
    """Whether a put of the cards a look set aside takes the land cards among them."""
    target = getattr(node, "target", None)
    return tag_of(target) == "TrackedSetFiltered" and any(
        "Land" in word.removeprefix(TAKES_TYPES).split("|")
        for arm in take_arms(getattr(target, "filter", None))
        for word in arm
    )


def _of_a_dig(read: _Read, at: int, link: DrawLink) -> DrawLink:
    """A put into a hand of the cards an earlier look of the same body set aside
    ("you may reveal a creature card ... If you don't put it onto the battlefield, put
    it into your hand": Break Out; "put all creature cards revealed this way into your
    hand": Zimone's Experiment): the look's cards and its kind, so that the card is
    found as often as the kind is there (the ruling G596 (2)); "Reveal the top five
    cards … Put all creature cards revealed this way into your hand" (Garruk, Caller of
    Beasts) every card of the kind among them; else ``link``. Where the land cards among
    them go elsewhere ("up to two creature and/or land cards … Put all land cards
    revealed this way onto the battlefield"), one of the cards kept is a land, read by
    the mana number, and the rest are these."""
    step = read.steps[at]
    target = getattr(step.node, "target", None)
    named = tag_of(target)
    if link.route != "to_hand" or named not in (
        "ParentTarget",
        "TrackedSet",
        "TrackedSetFiltered",
    ):
        return link
    before = [s.node for s in reversed(read.steps[:at]) if _together(s, step)]
    shown = next((n for n in before if tag_of(n) in ("Dig", "RevealTop")), None)
    if tag_of(shown) == "RevealTop" and link.counts == "All":
        arms = take_arms(getattr(target, "filter", None))
        n = count_amount(getattr(shown, "count", None))[0]
        read_ = arms and n and not any(UNREAD in arm for arm in arms)
        return replace(link, looked=n, takes=arms) if read_ else link
    dig = next(
        (
            node
            for node in before
            if tag_of(node) == "Dig" and getattr(node, "destination", None) is None
        ),
        None,
    )
    if dig is None:
        return link
    keep = getattr(dig, "keep_count", None)
    looked = count_amount(getattr(dig, "count", None))[0]
    arms = take_arms(
        getattr(target if named == "TrackedSetFiltered" else dig, "filter", None)
    )
    # a look that keeps none hands the choice to the next instruction: nothing read
    if not arms or looked is None or not isinstance(keep, int) or keep < 1:
        return link
    others = [s.node for s in read.steps if s is not step and _together(s, step)]
    if keep > 1 and not _puts_lands(step.node) and any(map(_puts_lands, others)):
        keep -= 1
    return replace(link, amount=keep, amount_kind="fixed", looked=looked, takes=arms)


def _dig_link(read: _Read, at: int, hands: _Hands, used: set[int]) -> DrawLink | None:
    """A ``Dig``: look at the top N and put some into a hand (``to_hand``:
    ``looked`` N, ``amount`` kept), or put them back in an order (``select``:
    Ponder, Sensei's Divining Top), or exile one to play (read by the play
    permission that follows). A look with nothing chosen (Mishra's Bauble) is
    no link unless a put on the bottom follows (Jace, the Mind Sculptor)."""
    step = read.steps[at]
    node = step.node
    looked, kind, counts = count_amount(getattr(node, "count", None))
    keep = getattr(node, "keep_count", None)
    dest = getattr(node, "destination", None)
    rest = getattr(node, "rest_destination", None)
    whose = _whose(read.tree, read.unit, read.root, node, getattr(node, "player", None))
    if dest == "Hand":
        kept: int | None = keep if isinstance(keep, int) else None
        kept_kind = "fixed"
        facts = _base(read, step, "to_hand", "Dig", ROUTES["to_hand"], whose)
        if kept is not None and kept >= SEARCH_COUNT_CAP:
            # every card of a fixed look that names no kind ("Put each of those cards
            # into your hand instead"), in an arm whose condition the link carries (one
            # phase could not read would be read as always met); else any number
            every = (
                looked is not None
                and getattr(node, "up_to", False) is not True
                and bool(facts["conditional"] or facts["branch"])
                and not take_arms(getattr(node, "filter", None))
            )
            kept, kept_kind = (looked, "fixed") if every else (None, "open")
        elif kept is None:
            # "Put X cards from among them into your hand"
            said = getattr(node, "keep_count_expr", None)
            kept, kept_kind, _of = count_amount(said) if said else (None, "unknown", "")
        facts.update(_gain_facts(read, at, whose, hands))
        return DrawLink(
            whose=whose,
            amount=kept,
            amount_kind=kept_kind,
            counts=LANDS_LOOKED if _your_lands(getattr(node, "count", None)) else "",
            looked=looked,
            takes=take_arms(getattr(node, "filter", None)),
            up_to=getattr(node, "up_to", False) is True,
            **facts,
        )
    if dest == "Exile" and rest == "Hand" and looked is not None:
        # "Put the rest into your hand" (Make Your Own Luck): all but the one the
        # look exiles, which the play permission after it reads
        facts = _base(read, step, "to_hand", "Dig", ROUTES["to_hand"], whose)
        facts.update(_gain_facts(read, at, whose, hands))
        return DrawLink(
            whose=whose,
            amount=looked - (keep if isinstance(keep, int) else 0),
            amount_kind="fixed",
            counts="",
            **facts,
        )
    others = (("permanent",),)
    if dest == "Battlefield" and rest == "Hand" and looked:
        # "Put any number of permanent cards from among them onto the battlefield and
        # the rest into your hand" (Genesis Ultimatum): the others, which are none
        if take_arms(getattr(node, "filter", None)) != others:
            return None
        facts = _base(read, step, "to_hand", "Dig", ROUTES["to_hand"], whose)
        facts.update(_gain_facts(read, at, whose, hands))
        return DrawLink(
            whose=whose,
            amount=None,
            amount_kind="open",
            counts="",
            looked=looked,
            takes=((f"{TAKES_TYPES}Instant|Sorcery",),),
            **facts,
        )
    if dest in ("Battlefield", "Exile"):
        return None
    choice = _split(read.steps, at, looked, pile=True) if not keep else None
    if choice is not None:
        # piles a dig set aside keeping none ("separate them into a face-down
        # pile and a face-up pile. An opponent chooses one of those piles. Put
        # that pile into your hand" — Curator of Destinies): :func:`_split`
        used.update(choice.nodes)
        if not choice.to_hand:
            return None
        facts = _base(read, step, "to_hand", "Dig", ROUTES["to_hand"], whose)
        facts.update(_gain_facts(read, at, whose, hands))
        return DrawLink(
            whose=whose,
            amount=choice.amount,
            amount_kind=choice.amount_kind,
            counts="",
            looked=looked,
            chooser=choice.chooser,
            **facts,
        )
    chooses = dest in ("Library", "Graveyard") or rest in ("Library", "Graveyard")
    if not chooses:
        later = [
            s
            for s in read.steps[at + 1 :]
            if _together(s, step) and tag_of(s.node) == "PutAtLibraryPosition"
        ]
        if not later:
            return None
        used.update(id(s.node) for s in later)
    facts = _base(read, step, "select", "Dig", "CR 701.20e + 401.4", whose)
    taken_next = any(
        tag_of(getattr(s.node, "object_source", None)) == "TrackedSet"
        for s in read.steps[at + 1 : at + 2]
    )
    left = dest is None or taken_next
    if looked and left and isinstance(keep, int) and 0 < keep < looked:
        # the cards it keeps are the next instructions' ("You may reveal up to two
        # creature and/or land cards from among them": Zimone's Experiment; "cloak two
        # of them"): those LEFT, of the kinds it may take, are what it looks past
        return DrawLink(
            whose=whose,
            amount=keep,
            amount_kind="fixed",
            counts="",
            looked=looked,
            takes=take_arms(getattr(node, "filter", None)),
            **facts,
        )
    return DrawLink(
        whose=whose,
        amount=looked,
        amount_kind=kind,
        counts=counts,
        **facts,
    )


def _library_put(read: _Read, at: int) -> DrawLink | None:
    """A ``PutAtLibraryPosition`` that puts a card from a graveyard or exile on
    top of its owner's library: a card a later draw finds (``select``). A put
    from a hand is a fact of the links beside it (Brainstorm); a permanent put
    on top is the leave family's; one after a search is read with the search.
    A card from among the cards an earlier mill of the chain put into a
    graveyard (``reads.milled_set``; its zone by ``reads.zone_change_origins``
    given the root, CR 701.17a) is one of the milled player's own cards:
    whose by the mill's player (``reads.instruction_player``). "mill four
    cards, then you may put a creature or land card from among the milled
    cards on top of your library" (Lluwen, Imperfect Naturalist)."""
    step = read.steps[at]
    node = step.node
    target = getattr(node, "target", None)
    if tag_of(target) == _PARENT:
        target = getattr(getattr(_aimed_before(read, at), "node", None), "target", None)
    zone = _zone_of(target)
    whose = _hand_owner(target)
    mill = None if zone else milled_set(read.root, node)
    if mill is not None:
        zone = next(iter(zone_change_origins(node, read.root)), "")
        whose = _whose(
            read.tree, read.unit, read.root, mill, getattr(mill, "target", None)
        )
    if zone not in ("Graveyard", "Exile"):
        return None
    if tag_of(getattr(node, "position", None)) != "Top":
        return None
    amount, kind, counts = count_amount(getattr(node, "count", None))
    facts = _base(read, step, "select", "PutAtLibraryPosition", "CR 401.4", whose)
    facts["from_zone"] = zone
    return DrawLink(
        whose=whose,
        amount=amount,
        amount_kind=kind,
        counts=counts,
        **facts,
    )


def _exiled_this_way(target: object, earlier: object) -> bool:
    """Whether a play permission's target is every card the same instruction
    exiled, unfiltered ("exile the top card of your library. Until end of turn,
    you may play that card" — Urza, Lord High Artificer: phase's
    ``TrackedSetFiltered`` caused by the exile, its filter ``Any``): an impulse.
    A filter that only says again what the exile stopped at ("exile cards (...)
    until they exile a nonland card (...) you may cast that card" — Black Widow,
    Super Spy) names that card. Another ("you may cast an instant or sorcery spell
    from among them") is not read."""
    filt = getattr(target, "filter", None)
    until = getattr(getattr(earlier, "until", None), "filter", None)
    return (
        tag_of(target) == "TrackedSetFiltered"
        and getattr(target, "caused_by", None) == "Exiled"
        and (
            tag_of(filt) == "Any"
            or (until is not None and _kinds_said(filt) == _kinds_said(until))
        )
    )


def _kinds_said(filt: object) -> tuple[object, ...]:
    """What a filter asks of a card, "a card" itself left out ("a nonland card" and
    "nonland" are one kind)."""
    return (
        tuple(k for k in list_field(filt, "type_filters") if k != "Card"),
        tuple(list_field(filt, "properties")),
    )


def _exiles_from_the_top(steps: list[_Step], at: int, earlier: object) -> bool:
    """Whether ``earlier`` took its cards off the top of a library into exile: an
    exile of the top, one until a card comes, a look whose kept card is exiled
    ("Look at the top five cards of your library. You may exile a creature card
    from among them" — Feral Encounter), or a look with the exile of a card of it
    after it (Expressive Iteration)."""
    tag = tag_of(earlier)
    return tag in ("ExileTop", "ExileFromTopUntil") or (
        tag == "Dig"
        and (
            getattr(earlier, "destination", None) == "Exile"
            or any(
                _resolved_before(step, steps[at])
                and tag_of(step.node) == "ChangeZone"
                and getattr(step.node, "destination", None) == "Exile"
                and tag_of(getattr(step.node, "target", None)) == "ParentTarget"
                for step in steps[:at]
            )
        )
    )


def _permission_after(steps: list[_Step], at: int) -> bool:
    """Whether a later instruction of the same body, in either outcome, is a
    permission to play cards ("Then you may cast the exiled card without paying
    its mana cost if ... If you don't cast it this way, you may cast it this
    turn." — Rashmi and Ragavan): the one exiled card is read once, by the
    permission the base already reads."""
    return any(
        step.body == steps[at].body
        and tag_of(step.node) in ("GrantCastingPermission", "CastFromZone")
        for step in steps[at + 1 :]
    )


def _plays_at_most(steps: list[_Step], at: int) -> int | None:
    """How many of the cards set aside the play permission at ``at`` lets its
    player play, where the tree says: the permission's own limit
    (``reads.permission_play_limit``: "you may cast an instant or sorcery spell
    from among those exiled cards" — Chandra, Hope's Beacon), else the count of
    the choice among them right before it, whose cards the permission names
    ("Choose one of them. You may play that card this turn." — Case of the
    Burning Masks: a ``ChooseFromZone``). ``None`` where every card, or any
    number of them, can be played ("you may play those cards"); where one is
    chosen from each opponent's cards (Ensign Pavel Chekov: as many as the
    opponents); and where the cards not played go to your hand ("Put the rest
    into your hand" — Abstract Performance: every card is gained)."""
    here = steps[at]
    if any(
        _together(s, here)
        and tag_of(s.node) in _PUTS
        and getattr(s.node, "destination", None) == "Hand"
        and tag_of(getattr(s.node, "target", None)) in _ASIDE_TARGETS
        for s in steps[at + 1 :]
    ):
        return None
    limit = permission_play_limit(here.node)
    if limit is not None:
        return limit
    choice = steps[at - 1].node
    if (
        tag_of(choice) != "ChooseFromZone"
        or getattr(choice, "zone_owner", None) != "Controller"
    ):
        return None
    count = getattr(choice, "count", None)
    return count if isinstance(count, int) else None


def _left_of_a_search(steps: list[_Step], at: int) -> int:
    """How many cards a search exiled are left to play at ``at`` after a player picks
    some of them to go elsewhere ("search your library for up to three ... and exile
    them. An opponent chooses one of those cards. Shuffle that card into your library.
    You may cast the other cards": two); 0 for any other line."""
    before = [step.node for step in steps[:at] if _together(step, steps[at])]
    tags = [tag_of(node) for node in before]
    if tags.count(SEARCH) != 1 or tags.count("ChooseFromZone") != 1:
        return 0
    found = before[tags.index(SEARCH)]
    choice = tags.index("ChooseFromZone")
    gone = [n for n, tag in zip(before, tags, strict=True) if tag in _PUTS]
    gone = [n for n in gone if before.index(n) > choice]
    away = len(gone) == 1 and getattr(gone[0], "destination", None) == "Library"
    looked, _kind, _counts = count_amount(getattr(found, "count", None))
    chosen = getattr(before[choice], "count", None)
    if not away or looked is None or not isinstance(chosen, int):
        return 0
    return max(0, looked - chosen)


_SPELLS = frozenset({"Instant", "Sorcery"})


def _spell_from_a_graveyard(node: object) -> bool:
    """Whether a ``CastFromZone`` casts one instant or sorcery card it chose in a
    graveyard (Quistis Trepe): a card its controller uses once more, as a return to the
    hand is, so long as it is cast in the time the text gives. A creature or a permanent
    card, and a cast from a hand, are not this kind."""
    target = getattr(node, "target", None)
    if tag_of(node) != "CastFromZone" or tag_of(target) != "Typed":
        return False
    kinds: set[str] = set()
    for word in list_field(target, "type_filters"):
        inner = getattr(word, "inner", word)
        kinds.update(map(str, inner if isinstance(inner, (list, tuple)) else [inner]))
    return _zone_of(target) == "Graveyard" and bool(kinds) and kinds <= _SPELLS


def _graveyard_of(filt: object) -> str:
    """Whose graveyard a card filter names (:func:`_hand_owner`'s reading): one that
    names no player takes a card from any graveyard."""
    owner = _hand_owner(filt)
    return "every" if owner == "chosen" else owner


def _bound(filt: object) -> int | None:
    """The fixed "mana value N or less" of a filter, ``None`` for none."""
    for prop in list_field(filt, "properties"):
        if tag_of(prop) == "Cmc" and getattr(prop, "comparator", None) == "LE":
            return fixed_count(getattr(prop, "value", None), up_to=False)
    return None


#: What a card set aside from a graveyard is, by the types its filter asks for, as
#: ``data/graveyard_counts.json`` counts a graveyard.
def _just_set_aside(read: _Read, at: int) -> tuple[str, int, str, str] | None:
    """Where a permission's card came from when the instruction right before it took it
    from nowhere a library's exile does: one card exiled from your graveyard
    ("exile target noncreature, nonland card from your graveyard. Until the end of your
    next turn, you may cast that card": Practiced Scrollsmith) or the cards just milled
    ("mill a card. You may play that card this turn": Tablet of Discovery; CR 701.17c),
    as its zone, how many, whose graveyard and which of its cards (:func:`_grave_kind`);
    or one card that is there to take (:func:`_one_there`), as exile's. ``None`` for any
    other card: one of an opponent's graveyard, a hand's all."""
    node = read.steps[at].node
    before = read.steps[at - 1] if at else None
    if (
        before is not None
        and tag_of(node) == "CastFromZone"
        and tag_of(getattr(node, "target", None)) == "ExiledBySource"
        and _together(before, read.steps[at])
        and _gathered(read.steps, at - 1)
    ):
        # "you may cast a spell from among cards exiled this way"
        most = permission_play_limit(node)
        return ("Exile", most, "", "") if most else None
    if _countered_then_exiled(read.steps, at):
        return ("Exile", 1, "", "")
    if (
        before is None
        or before.body != read.steps[at].body
        or tag_of(node) not in ("GrantCastingPermission", "CastCopyOfCard")
        or tag_of(getattr(node, "target", None)) not in _SET_ASIDE
    ):
        return None
    target = getattr(before.node, "target", None)
    if tag_of(before.node) == "Mill" and tag_of(target) == "Controller":
        count = count_amount(getattr(before.node, "count", None))[0]
        return ("Library", count, "", "spells") if count else None
    if (
        tag_of(before.node) == "ChangeZone"
        and getattr(before.node, "destination", None) == "Exile"
        and _zone_of(target) == "Graveyard"
        and (whose := _graveyard_of(target)) in ("yours", "theirs")
    ):
        return ("Graveyard", 1, whose, _grave_kind(target) or "spells")
    if (
        tag_of(before.node) == "ChangeZone"
        and getattr(before.node, "destination", None) == "Exile"
        and _one_there(read, at - 1)
        and tag_of(getattr(node, "grantee", None)) != "ObjectOwner"
    ):
        return ("Exile", 1, "", "")
    return None


def _countered_then_exiled(steps: list[_Step], at: int) -> bool:
    """Whether the instruction at ``at`` casts the spell the two before it have
    countered and exiled ("If that spell is countered this way, exile it ... You may
    cast that card": Kheru Spellsnatcher)."""
    before = [step.node for step in steps[:at] if step.body == steps[at].body]
    return (
        tag_of(steps[at].node) == "CastFromZone"
        and [tag_of(node) for node in before[-2:]] == ["Counter", "ChangeZone"]
        and getattr(before[-1], "destination", None) == "Exile"
    )


def _one_there(read: _Read, at: int) -> bool:
    """Whether what the exile at ``at`` takes is one card that is there to take and was
    not on your battlefield: a permanent it targets ("Exile target nonland permanent.
    You may cast that card": Abstruse Appropriation), the card its trigger watched come
    to your graveyard ("Whenever you discard a card, you may exile that card":
    Moonstone) or the one chosen from a hand just shown. A creature of yours that
    leaves and may be cast again (Norin) is no card gained."""
    node = read.steps[at].node
    target = getattr(node, "target", None)
    if tag_of(target) == "TriggeringSource":
        return getattr(node, "origin", None) == "Graveyard"
    if tag_of(target) == "ParentTarget":
        return any(tag_of(step.node) == "RevealHand" for step in read.steps[:at])
    kinds = list_field(target, "type_filters")
    yours = filter_controller(target) == "You"
    return (
        tag_of(target) == "Typed" and bool(kinds) and not yours and not _zone_of(target)
    )


def _mana_spent(gate: object, comparator: str = "GE") -> int:
    """The mana spent on the spell a trigger watches that a condition compares with
    (at least it, ``GE``: :attr:`DrawLink.spent_least`; under it, ``LT``:
    :attr:`DrawLink.spent_under`), 0 for any other condition."""
    asked = getattr(getattr(gate, "lhs", None), "qty", None)
    least = getattr(getattr(gate, "rhs", None), "value", None)
    watched = tag_of(getattr(asked, "scope", None)) or getattr(asked, "scope", None)
    if tag_of(asked) != "ManaSpentToCast" or str(watched) != "TriggeringSpell":
        return 0
    asks = str(getattr(gate, "comparator", "")) == comparator
    return int(least) if asks and least else 0


def _plays_what_it_exiled(tree: ConceptTree, unit: AbilityUnit) -> bool:
    """Whether another ability of the card lets you play "a card exiled with" it by a
    narrowed target (a bare one: ``reads.linked_exile_uses``; CR 607.2a)."""
    return any(
        tag_of(c.node) in ("CastFromZone", "GrantCastingPermission")
        and any(
            tag_of(n) == "ExiledBySource"
            for n in iter_typed_nodes(getattr(c.node, "target", None))
        )
        for other in tree.units
        if other is not unit
        for c in other.effects
    )


def _until_a_total(earlier: object) -> int | None:
    """The total mana value an instruction exiles cards off the top for ("until you
    exile cards with total mana value 4 or greater"); ``None`` for any other end."""
    until = getattr(earlier, "until", None)
    asks = (
        tag_of(until),
        getattr(until, "property", None),
        getattr(until, "comparator", None),
    )
    if asks != ("CumulativeThreshold", "ManaValue", "GE"):
        return None
    return count_amount(getattr(until, "threshold", None))[0]


def _play_link(read: _Read, at: int) -> DrawLink | None:
    """A permission to play cards an earlier instruction of the same body took
    off the top of a library (impulse: ``ExileTop`` then ``PlayFromExile`` or
    ``CastFromZone``; Gonti's dig and conceal; Etali's cast while it
    resolves), or cards a filter places in exile or a library. Its amount is
    the cards that can be played, not the cards exiled: where only some can
    (:func:`_plays_at_most`), those, the cards exiled being ``looked``, as a
    dig's keep. A play of cards from a hand is no link, nor one from a graveyard but
    :func:`_spell_from_a_graveyard`'s and :func:`_just_set_aside`'s (the rest the
    card's own reuse, or not this family)."""
    step = read.steps[at]
    node = step.node
    tag = tag_of(node) or ""
    target = getattr(node, "target", None)
    earlier = _from_library_before(read.steps, at)
    aside = _just_set_aside(read, at) if earlier is None else None
    zone = _zone_of(target)
    from mtg_utils._analysis.links import how_many

    if tag == "FreeCastFromZones":
        zones = [str(z) for z in list_field(node, "zones")]
        if not ({"Library", "Exile"} & set(zones)):
            return None
        zone = "Library" if "Library" in zones else "Exile"
        earlier = None
    elif earlier is not None and (
        tag_of(target) in _SET_ASIDE
        or _taken_from_the_look([one.node for one in read.steps[:at]]) is not None
        or zone == "Exile"
        or (
            _exiles_from_the_top(read.steps, at, earlier)
            and _exiled_this_way(target, earlier)
            and not _permission_after(read.steps, at)
        )
    ):
        zone = "Exile"
    elif aside is not None:
        zone = aside[0]
    elif zone not in ("Exile", "Library") and not _spell_from_a_graveyard(node):
        return None
    amount: int | None = None
    looked: int | None = None
    kind, counts = "unknown", ""
    counted_at: tuple[str, int] | None = None
    source = ""
    seen_top = False
    if earlier is not None:
        if tag_of(earlier) == "Dig":
            looked, _kind, _counts = count_amount(getattr(earlier, "count", None))
            keep = getattr(earlier, "keep_count", None)
            amount, kind = (
                (keep, "fixed")
                if isinstance(keep, int) and keep < SEARCH_COUNT_CAP
                else (None, "unknown")
            )
            if amount == 0 and looked:
                # "look at the top card of your library. You may cast that card": a look
                # that keeps none leaves the choice, of one card, to this permission
                amount = 1
                seen_top = looked == 1
            source = _source(read, earlier)
        elif tag_of(earlier) in ("ExileFromTopUntil", "RevealUntil"):
            amount, kind = 1, "fixed"
            source = _source(read, earlier)
            if (total := _until_a_total(earlier)) and tag == "CastFromZone":
                # any number from among the cards it takes to come to that total
                amount, kind, counts = None, "counted", "ManaValue"
                counted_at = (f"{how_many.UNTIL_VALUE}{total}", 1)
        else:
            amount, kind, counts = count_amount(getattr(earlier, "count", None))
            if amount is None and (left := _left_of_a_search(read.steps, at)):
                amount, kind, counts = left, "up_to", ""
            source = _source(read, earlier)
        # "exile the top card of each player's library" (Etali)
        if effect_owner_player_scope(read.root, earlier) in _EACH_TAGS:
            # that many cards of each player's library: counted by the players
            source = "each"
            amount, kind, counts = None, "counted", "PlayerCount"
        most = _plays_at_most(read.steps, at)
        if most is not None and (amount is None or amount > most):
            looked = amount if looked is None else looked
            amount, kind, counts = most, "fixed", ""
    window, free, mode = "resolving", False, "play"
    narrowed = False
    record_at: tuple[AbilityUnit, object] | None = None
    if tag == "GrantCastingPermission":
        permission = getattr(node, "permission", None)
        ptag = tag_of(permission)
        if ptag == "PlayFromExile":
            window = _window(getattr(permission, "duration", None))
            said = getattr(permission, "mode", MISSING)
            mode = said.lower() if isinstance(said, str) and said else "play"
            narrowed = getattr(permission, "card_filter", MISSING) not in (
                MISSING,
                None,
            )
        elif ptag == "Plotted":
            # Glossary "Plot": cast "without paying their mana cost on future
            # turns" (702.170)
            window, free, mode = "later", True, "cast"
        elif ptag == "Foretold":
            window, mode = "later", "cast"
        else:
            window, mode = "none", "cast"
    elif tag == "CastFromZone":
        duration = getattr(node, "duration", MISSING)
        window = _window(duration if duration is not MISSING else None)
        free = getattr(node, "without_paying_mana_cost", False) is True
        mode = str(getattr(node, "mode", "Cast") or "Cast").lower()
        if _window_left_out(window, mode, free=free):
            window = "untyped"
        narrowed = tag_of(target) in ("Typed", "Or", "And") and bool(
            list_field(target, "type_filters") or list_field(target, "filters")
        )
    elif tag == "CastCopyOfCard":
        # "exile target nonland card ... from your graveyard. Copy it, then you may cast
        # the copy without paying its mana cost" (Shiko): that card used once more; a
        # copy of any other card is no link
        if aside is None:
            return None
        window, free, mode = "resolving", True, "cast"
    elif tag == "HideawayConceal":
        # 702.75a: exiled face down, played later by the card's other ability;
        # a permission later in the same ability is the link (Gonti, Lord of
        # Luxury's "You may cast that card for as long as it remains exiled")
        window, mode = "none", "play"
        if earlier is None or any(
            _together(s, step)
            and tag_of(s.node) in ("GrantCastingPermission", "CastFromZone")
            for s in read.steps[at + 1 :]
        ):
            return None
        # the play is the card's linked ability (CR 607.2a): the link reads
        # that ability's record, its condition and option ("{G}, {T}: You may
        # play the exiled card without paying its mana cost if creatures you
        # control have total power 10 or greater." — Mosswort Bridge)
        linked = linked_exile_uses(read.tree, read.unit)
        record_at = linked[0] if linked else None
        if not linked and _plays_what_it_exiled(read.tree, read.unit):
            # "you may play a card exiled with Lobelia" is a play of its own
            return None
    elif tag == "FreeCastFromZones":
        window, free, mode = "resolving", True, "cast"
        n = getattr(node, "count", None)
        amount, kind = (n, "fixed") if isinstance(n, int) else (None, "unknown")
    if aside is not None:
        amount, kind = aside[1], "fixed"
    elif zone == "Graveyard":
        amount, kind = 1, "fixed"
    elif earlier is None and tag != "FreeCastFromZones":
        kind = "counted"
    facts = _base(read, step, "play", tag, ROUTES["play"], "yours", record_at=record_at)
    facts["from_zone"] = zone
    gate = effect_owner_condition(read.root, earlier) if earlier is not None else None
    if tag_of(gate) == "QuantityCheck" or (
        # "Look at the top X cards of your library, where X is the excess damage
        # dealt this way" (Nahiri's Warcrafting): only where there was any
        tag_of(earlier) == "Dig"
        and getattr(earlier, "destination", None) == "Exile"
        and tag_of(getattr(getattr(earlier, "count", None), "qty", None))
        == "PreviousEffectAmount"
    ):
        # "if you control an outlaw, exile the top card of your library. … you may
        # play that card": the condition stands on the exile, the play is under it
        facts["conditional"] = True
    if _countered_then_exiled(read.steps, at):
        facts["conditional"] = True  # "if that spell is countered this way"
    unsorted = seen_top or (
        tag_of(earlier) in ("ExileTop", "RevealTop")
        and looked is None
        and not narrowed
        and not facts.get("conditional")
    )
    return DrawLink(
        unsorted_top=unsorted,
        # "Whenever you scry or surveil, look at the top card" (CR 701.22a, 701.25a):
        # the card on top is one its player has just arranged
        arranged=unsorted
        and read.unit is not None
        and any(watches_own_action(read.unit, one) for one in ("Scry", "Surveil")),
        whose="yours",
        amount=amount,
        amount_kind=kind,
        counts=counts,
        looked=looked,
        spent_least=_mana_spent(gate),
        amount_at=counted_at,
        window=window,
        free=free,
        at_most=_bound(target) if zone == "Graveyard" and aside is None else None,
        open_bound=zone == "Graveyard"
        and _bound(target) is None
        and "Cmc" in {tag_of(p) for p in list_field(target, "properties")},
        grave=aside[2]
        if aside is not None
        else _graveyard_of(target)
        if zone == "Graveyard"
        else "",
        grave_kind=aside[3]
        if aside is not None
        else "spells"
        if zone == "Graveyard"
        else "",
        play_mode=mode,
        source=source,
        narrowed=narrowed,
        **facts,
    )


def token_names(node: object) -> list[str]:
    """The names a ``Token`` node gives its token: its name and its types."""
    return [str(getattr(node, "name", "") or ""), *map(str, list_field(node, "types"))]


def _token_link(read: _Read, at: int) -> DrawLink | None:
    """A Clue, Blood or Map token (:data:`CARD_TOKENS`, by its rule), made by
    ``Investigate`` (701.16a) or a ``Token`` node naming it. Who makes it is
    the shared read of the instruction's player (``reads.instruction_player``):
    a ``Token``'s ``owner``, and for both the wrapper's ``player_scope`` ("Its
    controller investigates" — Fateful Absence; "each opponent may
    investigate" — Wernog, Rider's Chaplain)."""
    step = read.steps[at]
    node = step.node
    if tag_of(node) == "Investigate":
        name = "Clue"
        amount, kind, counts = 1, "fixed", ""
        slot: object = None
    else:
        name = next((n for n in token_names(node) if n in CARD_TOKENS), "")
        if not name:
            return _role_link(read, step)
        amount, kind, counts = count_amount(getattr(node, "count", None))
        slot = getattr(node, "owner", None)
    whose = _whose(read.tree, read.unit, read.root, node, slot)
    row = CARD_TOKENS[name]
    facts = _base(read, step, "token", name, f"{row.rule} + 111.2", whose)
    facts["from_zone"] = ""
    return DrawLink(
        whose=whose, amount=amount, amount_kind=kind, counts=counts, **facts
    )


def _role_link(read: _Read, step: _Step) -> DrawLink | None:
    """The trigger a Role token brings the creature it is made on
    (:data:`ROLE_SELECTS`), each time that creature attacks while the Role is on it;
    what its maker asks and how often it comes is read with the Role's raise
    (the boost number's ``role_fires``)."""
    node = step.node
    name = next((n for n in token_names(node) if n in ROLE_SELECTS), "")
    if not name:
        return None
    rule, sees = ROLE_SELECTS[name]
    whose = _whose(read.tree, read.unit, read.root, node, getattr(node, "owner", None))
    facts = _base(read, step, "select", name, rule, whose)
    facts |= {
        "delivery": "granted:token",
        "repeatable": True,
        "conditional": False,
        "unpriced": (),
        "given_event": how_often.OWN_ATTACK,
    }
    return DrawLink(whose=whose, amount=sees, amount_kind="fixed", counts="", **facts)


# ── a unit, its grants, a card's statics and keywords ──────────────────────────


def _cost_link_facts(
    tree: ConceptTree,
    unit: AbilityUnit,
    way: _Way,
    paid_costs: tuple[tuple[str, ...], int | None, int, bool],
) -> dict[str, Any]:
    """The facts of the unit's own cost and delivery that every link of its own
    instructions carries."""
    costs, life, _discards, _random = paid_costs
    paid = (
        ability_cost(getattr(way.ability, "cost", None))
        if way.ability is not None
        else None
    )
    if paid is not None:
        mana_in = paid.mana
    else:
        mana_in = tree.cmc if way.delivery == "spell" else 0
    return {
        "costs": costs,
        "life_paid": life,
        "mana_in": mana_in,
        "tap": paid.tap if paid is not None else False,
        "spends_itself": paid.spends_itself if paid is not None else False,
        "from_hand": getattr(unit.node, "activation_zone", None) == "Hand",
    }


def _life_lost(read: _Read, body: int) -> bool:
    """Whether a body makes its controller lose life (Phyrexian Arena)."""
    return any(
        s.body == body
        and tag_of(s.node) == "LoseLife"
        and tag_of(getattr(s.node, "target", None)) in (None, "Controller")
        and effect_owner_player_scope(read.root, s.node) is None
        for s in read.steps
    )


def _unit_links(
    tree: ConceptTree, unit: AbilityUnit, mode: int | None
) -> Iterator[DrawLink]:
    """The links of one unit: its own instructions, then the abilities it
    hands out (a granted trigger, an emblem's, a made token's own). A discard
    paid as a cost is carried by the first gaining link of yours
    (``discard_when: cost``), as a discard in the ability is."""
    way = _unit_way(tree, unit)
    if unit.origin == "replacement":
        way = _Way("replacement", repeatable=True)
    read = _Read(
        tree,
        unit,
        unit.node,
        way,
        _steps(tree, unit.node, counted_cast_zones(tree)),
        mode,
    )
    paid_costs = _cost_facts(unit)
    facts = _cost_link_facts(tree, unit, way, paid_costs)
    _costs, _life, cost_discards, cost_random = paid_costs
    rated = drawing_players(unit)
    facts["rated_by"] = f"draws:{rated}" if rated else ""
    if unit.origin == "replacement":
        replaced = getattr(unit.node, "valid_player", None)
        facts["replaces"] = replacement_event_tag(unit.node)
        facts["replaces_whose"] = "theirs" if replaced == "Opponent" else "yours"
    lost = {s.body for s in read.steps if _life_lost(read, s.body)}
    or_pays = _other_arm(tree, unit)
    links = list(_body_links(read))
    chosen = _chosen_price(links, or_pays)
    cost_discards += chosen.amount or 0 if chosen is not None else 0
    repeated = False
    for at, link in links:
        if link is chosen:
            continue
        out = replace(link, **facts, life_lost=read.steps[at].body in lost)
        out, cost_discards = _cost_discard(out, cost_discards, random=cost_random)
        if out.discards and out.discard_when == "cost" and out.whose == "yours":
            out = replace(out, or_pays=or_pays)
        if out.conditional and price_arms(tree, unit) and _waits_on_the_price(read, at):
            out = replace(out, conditional=False)
        if not repeated and _repeats_event(out):
            repeated = True
            out = replace(out, repeats_event=True)
        if _where_none_was_discarded(read, at):
            out = replace(out, their_hand_empty=True)
        if out.whose == "yours" and bought_with_a_card(read.root, read.steps[at].node):
            out = replace(out, card_first=True)
        # ("each player who can't": your own creature is there to give, the card itself
        # among them, so only the opponents' arm is read)
        if out.whose == "theirs" and _where_none_was_discarded(
            read, at, "Sacrifice", "Creature"
        ):
            out = replace(out, their_board_empty=True, avoided="")
        yield out
    if (
        # a permanent spell's price stands on a unit with no instruction of its own
        way.delivery in (("spell", "activated") if read.steps else ("on_resolution",))
        and cost_discards
        and all(
            count_amount(getattr(paid.leaf, "count", None))[1] == "fixed"
            for paid in controller_paid_cost_leaves(unit)
            if tag_of(paid.leaf) == "Discard"
        )
        # another card of its own name (grandeur) is hardly ever there to give
        and not any(
            "Named" in filter_predicates(getattr(paid.leaf, "filter", None))
            for paid in controller_paid_cost_leaves(unit)
            if tag_of(paid.leaf) == "Discard"
        )
        and additional_cost(tree).get("type") != "Optional"
    ):
        yield _price_in_cards(read, cost_discards, facts, random=cost_random)
    if read.steps and (given := _given_instead(unit)):
        yield from _instead_in_cards(read, given, facts)
    yield from _granted_links(tree, unit, mode)


def _waits_on_the_price(read: _Read, at: int) -> bool:
    """Whether the one condition on the instruction at ``at`` is its "if you do" on the
    price of two arms paid before it ("You may sacrifice an artifact or discard a card.
    If you do, draw two cards"): the payment is the condition (CR 118.12), and what it
    gives up is read by its arms, so the gain takes no second share for it."""
    found = terms.site(read.tree, read.steps[at].node)
    if found is None or terms.open_conditions(found):
        return False
    after = found.record.after
    if after is None or after.relation != "did" or after.decider != "you":
        return False
    prices = (
        terms.site(read.tree, step.node)
        for step in read.steps[:at]
        if tag_of(step.node) in ("ChooseOneOf", "PayCost")
    )
    return any(price is not None and price.key == after.on for price in prices)


def _where_none_was_discarded(
    read: _Read, at: int, before: str = "Discard", kind: str = ""
) -> bool:
    """Whether the instruction at ``at`` is done for each opponent who could not make
    the discard just before it (:attr:`DrawLink.their_hand_empty`), or the sacrifice of
    a permanent of core type ``kind`` (:attr:`DrawLink.their_board_empty`)."""
    asked = effect_owner_condition(read.root, read.steps[at].node)
    if tag_of(asked) == "And":  # beside "each opponent": whom it is done for
        arms = list_field(asked, "conditions")
        asked = next((arm for arm in arms if tag_of(arm) == "Not"), None)
    inner = getattr(asked, "condition", None)
    signal = getattr(inner, "signal", None)
    return (
        at > 0
        and tag_of(asked) == "Not"
        and tag_of(inner) == "EffectOutcome"
        and (tag_of(signal) or str(signal)) == "CurrentScopeSucceeded"
        and tag_of(read.steps[at - 1].node) == before
        and (
            not kind
            or any(
                kind in list_field(n, "type_filters")
                for n in iter_typed_nodes(read.steps[at - 1].node)
            )
        )
    )


def _price_in_cards(
    read: _Read, amount: int, facts: dict[str, Any], *, random: bool
) -> DrawLink:
    """The cards of your hand a spell's additional cost (CR 601.2b, 701.9a) or an
    ability's cost (CR 602.1a) discards where no gain of it carries them ("As an
    additional cost to cast this spell, discard a card", on a removal spell; "Discard a
    card: This creature gains flying"): your cards given up at every cast or use."""
    # no instruction of its own: its record facts are the spell's first instruction's,
    # and a permanent spell's, which has none, its price's own
    costs = [c.node for c in read.unit.costs]
    paid = [node for node in costs if tag_of(node) == "Discard"]
    step = read.steps[0] if read.steps else _Step(costs[0], 0, None, delayed=False)
    node = step.node
    base = _base(
        read,
        step,
        "discard",
        "Discard",
        ROUTES["discard"],
        "yours",
        record_at=(read.unit, node),
    )
    base |= {"conditional": False, "optional": False, "branch": (), "mode": None}
    base["option"] = option_of(read.tree, read.unit, node=paid[0]) if paid else None
    return DrawLink(
        whose="yours",
        amount=amount,
        amount_kind="fixed",
        counts="",
        discard_when="cost",
        discard_random=random,
        one_player=True,
        or_pays=_other_arm(read.tree, read.unit),
        **{**base, **facts},
    )


def _given_instead(unit: AbilityUnit) -> int:
    """The cards of a hand an "unless" of the line's payer gives, alone or as one of
    its ways ("unless that player sacrifices a nonland permanent or discards a card":
    CR 118.12a); 0 for none, or a number the card counts."""
    for holder in iter_typed_nodes(unit.node):
        price = getattr(getattr(holder, "unless_pay", None), "cost", None)
        ways = list_field(price, "costs") if tag_of(price) == "OneOf" else [price]
        for way in ways:
            if tag_of(way) == "Discard":
                return fixed_count(getattr(way, "count", None)) or 0
    return 0


def _instead_in_cards(
    read: _Read, amount: int, facts: dict[str, Any]
) -> Iterator[DrawLink]:
    """The card another player discards in place of what the line does to them
    (:attr:`DrawLink.in_place`), read at the first instruction they may decline."""
    for step in read.steps:
        base = _base(read, step, "discard", "Discard", ROUTES["discard"], "theirs")
        if base["opponent_decides"]:
            break
    else:
        return
    node = step.node
    one = effect_owner_player_scope(read.root, node) is None
    yield DrawLink(
        whose="theirs",
        amount=amount,
        amount_kind="fixed",
        counts="",
        one_player=one,
        in_place=True,
        instead=given_instead(read.root, node),
        **{**base, **facts},
    )


def _repeats_event(link: DrawLink) -> bool:
    """Whether a replacement's link is the very event of yours it replaces, of a
    stated number (:attr:`DrawLink.repeats_event`); any player's (Zur's Weirding's
    "otherwise, that player draws a card") keeps its option's reading."""
    return (
        link.delivery == "replacement"
        and link.replaces_whose == "yours"
        and link.whose != "each"
        and link.verb == link.replaces
        and bool(link.amount)
    )


def _cost_discard(
    link: DrawLink, discards: int, *, random: bool
) -> tuple[DrawLink, int]:
    """``link`` carrying the cards its ability's cost discards, where it is the
    ability's first gaining link of yours or of a player you pick, read as yours
    ("discard a card. Target player draws two cards": ``discard_when: cost``), and
    what is left to carry (0 once carried)."""
    if (
        not discards
        or link.whose not in ("yours", "chosen")
        or link.route not in _GAIN_ROUTES
    ):
        return link, discards
    return (
        replace(
            link,
            discards=_add(link.discards, discards),
            discard_when=link.discard_when or "cost",
            discard_random=link.discard_random or random,
        ),
        0,
    )


#: The routes by which a card is gained.
_GAIN_ROUTES: frozenset[str] = frozenset({"draw", "to_hand", "play"})


def holder_whose(
    tree: ConceptTree, holder: object, unit: AbilityUnit | None = None
) -> str:
    """Whose the object a granted ability sits on is (its "you"): "they" of what the
    same ability put onto the battlefield under your control are yours ("Put onto the
    battlefield under your control all creature cards in your opponents' graveyards
    that were put there ... this turn. They are Food artifacts with ..." — Supper for
    Spiders)."""
    tag = tag_of(holder)
    if tag in (None, "SelfRef"):
        return "yours"
    if (
        tag == "ParentTarget"
        and unit is not None
        and any(getattr(c.node, "enters_under", None) == "You" for c in unit.effects)
    ):
        return "yours"
    host = host_side(tree, holder)
    if host is not None:
        return host
    if tag == "AttachedTo" or "EnchantedBy" in filter_predicates(holder):
        # the permanent an Aura with no side in its enchant restriction
        # enchants: its controller picks it (``links.mana``'s reading)
        return "chosen"
    controller = filter_controller(holder)
    if controller == "You":
        return "yours"
    if controller == "Opponent":
        return "theirs"
    return "each"


def _held_by(tree: ConceptTree, unit: AbilityUnit, affected: object) -> str:
    """:func:`holder_whose`, for a grant to a creature the ability targets: its "you" is
    that creature's controller, you where the target is a creature you control, else a
    player the target's choice picks (``chosen``)."""
    if tag_of(affected) != "ParentTarget":
        return holder_whose(tree, affected)
    sides = {
        filter_controller(target)
        for node in iter_typed_nodes(unit.node)
        if tag_of(target := getattr(node, "target", None)) == "Typed"
    }
    if sides == {"Opponent"}:
        return "theirs"
    return "yours" if sides == {"You"} else "chosen"


def _gainer(whose: str, holder: str) -> str:
    """Who gains by a granted ability's link: its "you" is the holder's
    controller (``holder``), anyone else as the link says."""
    return holder if whose == "yours" else whose


def _as_holder(link: DrawLink, holder: str) -> DrawLink:
    """A link of a granted ability, its "you" the holder's controller, but where who
    gains is who controls the card that hands it out."""
    whose = link.whose if link.to_granter else _gainer(link.whose, holder)
    return link if whose == link.whose else replace(link, whose=whose)


#: "If this is the SECOND time this ability has resolved this turn".
_SECOND_TIME = 2


def _waits_for_its_hit(root: object, node: object) -> bool:
    """:attr:`DrawLink.its_hit` of an instruction inside a delayed trigger."""
    trigger = getattr(delayed_trigger_conditions(root).get(id(node)), "trigger", None)
    return (
        getattr(trigger, "mode", None) == "DamageDone"
        and tag_of(getattr(trigger, "valid_source", None)) == "ParentTarget"
        and tag_of(getattr(trigger, "valid_target", None)) == "Player"
    )


def _waits_for_an_attack(root: object, node: object) -> str:
    """:attr:`DrawLink.attack_of` of an instruction inside a delayed trigger."""
    trigger = getattr(delayed_trigger_conditions(root).get(id(node)), "trigger", None)
    if getattr(trigger, "mode", None) != "Attacks":
        return ""
    watched = getattr(trigger, "valid_card", None)
    arms = list_field(watched, "filters") if tag_of(watched) == "Or" else (watched,)
    kinds = [filter_subtypes(arm) for arm in arms]
    others = any(
        filter_controller(arm) not in (None, "You")
        or filter_core_types(arm)
        or list_field(arm, "properties")
        for arm in arms
    )
    if others or not all(len(kind) == 1 for kind in kinds):
        return ""
    return "Subtype:" + "|".join(name for kind in kinds for name in kind)


def second_of(unit: AbilityUnit, node: object) -> str:
    """:attr:`DrawLink.second_of` of an instruction of a trigger on permanents of yours
    entering, ``""`` for any other or a kind no file counts."""
    asked = any(
        getattr(step, "effect", None) is node
        and tag_of(cond) == "AbilityUseCountThisTurn"
        and getattr(cond, "n", None) == _SECOND_TIME
        for step in unit.iter_typed()
        # ("... draw a card instead" holds its condition one level down)
        for held in (getattr(step, "condition", None),)
        for cond in (held, getattr(held, "inner", None))
    )
    return watched_kind(unit) if asked else ""


def watched_kind(unit: AbilityUnit) -> str:
    """The one kind of permanent of yours whose entering sets ``unit`` off, where a
    file counts how many of it enter in a turn (``having.second_counted``): a type, a
    subtype, or any token ("a token you control enters": phase's property); else
    ``""``."""
    if unit.trigger_event != "enters":
        return ""
    from mtg_utils._analysis.links import having

    watched = getattr(unit.node, "valid_card", None)
    arms = (watched, *list_field(watched, "filters"))
    mine = [
        one for one in arms if (tag_of(one), filter_controller(one)) == ("Typed", "You")
    ]
    kinds = {
        f"Subtype:{word.inner}" if isinstance(word, MirrorVariant) else str(word)
        for arm in mine
        for word in list_field(arm, "type_filters")
    }
    kinds |= {having.TOKEN for arm in mine if having.TOKEN in filter_predicates(arm)}
    kind = kinds.pop() if len(kinds) == 1 else ""
    return kind if having.second_counted(kind) else ""


def _granted_links(
    tree: ConceptTree, unit: AbilityUnit, mode: int | None
) -> Iterator[DrawLink]:
    """The links of abilities ``unit`` hands out: a static's grant to the
    permanents it names ("Creatures you control have 'Whenever this creature
    deals combat damage to a player, draw a card'"), an emblem's, and a token's
    own ability (a token that draws when it dies)."""
    seen: set[int] = set()
    holders: list[tuple[object, str, str, object]] = []
    for node in iter_typed_nodes(unit.node):
        if tag_of(node) == "Token" and not any(
            n in CARD_TOKENS for n in token_names(node)
        ):
            side = token_creator_side(unit, node)
            whose = {"you": "yours", "opponents": "theirs"}.get(side or "", "either")
            for sdef in list_field(node, "static_abilities"):
                holders.append((sdef, whose, "token", node))
        elif tag_of(node) == "CreateEmblem":
            holders.append((node, "yours", "emblem", node))
    holders.extend(
        (sdef, _held_by(tree, unit, affected), "granted", affected)
        for sdef in iter_static_defs(unit.node)
        for affected in (getattr(sdef, "affected", None),)
    )
    lent = lent_for_a_turn(unit.node)
    for container, holder, kind, given_to in holders:
        for body_kind, body in iter_nested_granted_bodies(container):
            if id(body) in seen:
                continue
            seen.add(id(body))
            if body_kind == "trigger":
                root = getattr(body, "execute", None)
                delivery = (
                    "emblem"
                    if kind == "emblem"
                    else f"granted:{'token' if kind == 'token' else 'triggered'}"
                )
                if own_end := kind == "granted" and is_its_own_end(body, given_to):
                    delivery = f"triggered:{trigger_def_event(body)}"
                body_way = _Way(delivery, repeatable=not own_end)
            else:
                root = body
                activated = getattr(body, "kind", None) in (None, MISSING, "Activated")
                own = "activated" if activated else "other"
                delivery = f"granted:{'token' if kind == 'token' else own}"
                body_way = _Way(
                    delivery,
                    repeatable=not gives_up_its_granter(body),
                    ability=body if activated else None,
                )
            if not isinstance(root, TypedMirrorNode):
                continue
            read = _Read(
                tree,
                unit,
                root,
                body_way,
                _steps(tree, root, counted_cast_zones(tree)),
                mode,
                granted=True,
                holder=holder,
            )
            paid = (
                ability_cost(getattr(body_way.ability, "cost", None))
                if body_way.ability is not None
                else None
            )
            leaves = (
                iter_cost_leaves(getattr(body_way.ability, "cost", None))
                if body_way.ability is not None
                else ()
            )
            costs, life, discards, random = _leaf_costs(leaves)
            ends = is_made_tokens_end(body, given_to) or is_its_own_end(body, given_to)
            event = how_often.of_another(
                tree,
                given_to if kind == "token" else None,
                body if body_kind == "trigger" else None,
                borne=kind == "granted"
                and unit.origin == "static"
                and how_often.on_its_bearer(given_to),
                ends=ends,
                theirs=holder == "theirs",
            )
            waits = its_own_event(body) if id(container) in lent else ""
            for _at, link in _body_links(read):
                if link.to_granter:
                    yield replace(
                        link, own_death=ends, given_event=event, lent_waits=waits
                    )
                    continue
                link = replace(  # noqa: PLW2901
                    link,
                    mana_in=paid.mana if paid is not None else 0,
                    tap=paid.tap if paid is not None else False,
                    spends_itself=paid.spends_itself if paid is not None else False,
                    costs=costs,
                    life_paid=life,
                    own_death=ends or link.own_death,
                    given_event=event,
                    lent_waits=waits,
                )
                link, discards = _cost_discard(link, discards, random=random)  # noqa: PLW2901
                if waits:
                    link = _amount_handed(link, body, root, container)  # noqa: PLW2901
                yield _as_holder(link, holder)


def _amount_handed(
    link: DrawLink, trigger: TypedMirrorNode, root: TypedMirrorNode, container: object
) -> DrawLink:
    """``link`` of a trigger handed to a creature for one turn, with
    :attr:`DrawLink.amount_at`, what its own instruction counts ("whenever this creature
    deals combat damage to a player, draw cards equal to its toughness"): that
    creature's, never the card's, with what the same static adds to it ("gets +3/+3 and
    gains ..."). One it has for as long as the card stands keeps its reading."""
    from mtg_utils._analysis.links import having, how_many
    from mtg_utils._analysis.links.boosts import _pt_of_mods

    if link.amount is not None or link.amount_kind != "counted":
        return link
    nodes = [c.node for c in walk_effect_chain(root)]
    for at, node in enumerate(nodes):
        count = getattr(node, "count", None)
        if count is None or count_amount(count)[1:] != ("counted", link.counts):
            continue
        before = tuple(nodes[:at])
        event = f"triggered:{trigger_def_event(trigger)}"
        key, times = how_many.amount_key(count, before, event)
        key = how_many.of_its_own_hit(key, trigger, before)
        power, toughness, _how, _signs = _pt_of_mods(
            list_field(container, "modifications")
        )
        whose = {
            having.OWN_POWER: (how_many.POWER, power),
            how_many.POWER: (how_many.POWER, power),
            having.OWN_TOUGHNESS: (how_many.TOUGHNESS, toughness),
            how_many.TOUGHNESS: (how_many.TOUGHNESS, toughness),
        }
        if key not in whose:
            return link
        key, more = whose[key]
        if more:
            key = f"{how_many.PLUS}{more}:{key}"
        return replace(link, amount_at=(key, times))
    return link


def _exiles_from_graves(tree: ConceptTree, unit: AbilityUnit) -> bool:
    """Whether another ability of the card exiles cards out of a graveyard ("{2}: Exile
    target card from a graveyard"), and none exiles them from elsewhere: those a
    permission of ``unit`` is for (CR 607.2a)."""
    from_ = [
        getattr(c.node, "origin", None)
        if tag_of(c.node) in ("ChangeZone", "ChangeZoneAll")
        else ""
        for other in tree.units
        if other is not unit
        for c in other.effects
        if getattr(c.node, "destination", None) == "Exile"
        or tag_of(c.node) in _SETS_ASIDE
    ]
    return bool(from_) and all(origin == "Graveyard" for origin in from_)


def _you_own(filt: object) -> bool:
    """Whether a filter asks for a card "you own": one that lay in your graveyard."""
    return any(
        tag_of(p) == "Owned" and getattr(p, "controller", "") == "You"
        for p in list_field(filt, "properties")
    )


def _static_links(tree: ConceptTree, unit: AbilityUnit) -> Iterator[DrawLink]:
    """A static ability's play permission (:data:`STATIC_ROUTES`): "You may
    play lands and cast spells from the top of your library" (Bolas's Citadel,
    Courser of Kruphix), "You may play cards exiled with ~"."""
    for sdef in iter_static_defs(unit.node):
        mode = static_mode_tag(sdef)
        if mode not in STATIC_ROUTES:
            continue
        variant = getattr(sdef, "mode", None)
        inner = variant.inner if isinstance(variant, MirrorVariant) else None
        play = str(getattr(inner, "play_mode", "") or "Play").lower()
        alt = getattr(inner, "alt_cost", None)
        affected = getattr(sdef, "affected", None)
        narrowed = tag_of(affected) in ("Typed", "Or", "And") and bool(
            [
                w
                for f in [affected, *list_field(affected, "filters")]
                for w in list_field(f, "type_filters")
            ]
        )
        buried = (
            mode == "ExileCastPermission"
            and getattr(inner, "extra_cost", None) in (None, MISSING)
            and _you_own(affected)
            and _exiles_from_graves(tree, unit)
        )
        takes = (
            take_arms(affected)
            if narrowed and (buried or mode == "TopOfLibraryCastPermission")
            else ()
        )
        link = DrawLink(
            card=tree.name,
            route="play",
            rule="CR 601.3 + 116.2a + 401.5"
            if mode == "TopOfLibraryCastPermission"
            else "CR 601.3 + 607.2a",
            verb=mode or "",
            whose="yours",
            amount=None,
            amount_kind="counted",
            counts="",
            delivery="static",
            repeatable=True,
            from_zone="Library" if mode == "TopOfLibraryCastPermission" else "Exile",
            window="none",
            free=False,
            play_mode=play,
            narrowed=narrowed,
            takes=takes,
            grave="yours" if buried and takes else "",
            costs=("life",) if tag_of(alt) == "PayLife" else (),
            **_record_facts(
                tree,
                unit,
                unit.node,
                sdef,
                mode or "",
                own_unit=False,
                static=True,
                share="you",
            ),
        )
        yield _on_its_attack(link, tree, sdef)


def _on_its_attack(link: DrawLink, tree: ConceptTree, sdef: object) -> DrawLink:
    """``link``, or where its static holds only in a turn the card itself attacked ("As
    long as The Lunar Whale attacked this turn, ..."), the one of each such turn: the
    condition is that attack and is asked as boast's is (:attr:`DrawLink.attacked`),
    never at the one condition value beside it."""
    condition = getattr(sdef, "condition", None)
    asked = [
        (tag_of(one), getattr(one, "attacked", None) in (None, MISSING))
        for one in list_field(getattr(condition, "filter", None), "properties")
    ]
    if tag_of(condition) != "SourceMatchesFilter" or asked != [
        ("AttackedThisTurn", True)
    ]:
        return link
    return replace(
        link,
        attacked=True,
        sick=not has_haste(tree),
        conditional=False,
    )


def _keyword_links(tree: ConceptTree) -> Iterator[DrawLink]:
    """The links a keyword's own rule makes (:data:`KEYWORD_ROUTES`): cascade,
    a free cast from exile while its trigger resolves (CR 702.85a)."""
    for keyword in tree.card_keywords:
        row = KEYWORD_ROUTES.get(keyword)
        if row is None:
            continue
        rule, route = row
        yield DrawLink(
            card=tree.name,
            route=route,
            rule=rule,
            verb=keyword,
            whose="yours",
            amount=1,
            amount_kind="fixed",
            counts="",
            delivery="triggered:cast_spell",
            repeatable=False,
            from_zone="Exile",
            window="resolving",
            free=True,
            play_mode="cast",
            mana_in=tree.cmc,
            **_record_facts(
                tree,
                None,
                None,
                None,
                keyword,
                own_unit=False,
                keyword=keyword,
                share="you",
            ),
        )


def _arm_shape(unit: AbilityUnit) -> tuple[str, ...] | None:
    """What two arms of one trigger share (:func:`_arm_keys`): the body, the
    condition, the turn constraint, the option and the actor; ``None`` for a
    unit that is no trigger."""
    if unit.origin != "trigger":
        return None
    return tuple(
        repr(getattr(unit.node, field, None))
        for field in ("execute", "condition", "constraint", "optional", "valid_target")
    )


#: The card's own leaving, by the event a trigger names it.
_GOES: frozenset[str] = frozenset({"leaves", "dies", "sacrificed"})


def _comes_and_goes(first: AbilityUnit, second: AbilityUnit) -> bool:
    """Whether two arms of one trigger are the card's own entering and its own leaving
    ("When this artifact enters or leaves the battlefield, draw a card"; "When this
    artifact enters and when you sacrifice it", Carrot Cake): one permanent does both,
    so neither is an alternative to the other."""
    own = all(
        tag_of(getattr(unit.node, "valid_card", None)) == "SelfRef"
        for unit in (first, second)
    )
    return own and first.trigger_event == "enters" and second.trigger_event in _GOES


def both_ends(tree: ConceptTree) -> frozenset[int]:
    """The units that are the two arms of :func:`_comes_and_goes`, by their index."""
    units = tree.units
    pairs = [
        i
        for i in range(1, len(units))
        if (shape := _arm_shape(units[i])) is not None
        and shape == _arm_shape(units[i - 1])
        and _comes_and_goes(units[i - 1], units[i])
    ]
    return frozenset(i - back for i in pairs for back in (0, 1))


def _arm_keys(tree: ConceptTree, keys: list[str]) -> list[str]:
    """For each unit, ``""``, or, for an arm of a trigger phase types as one
    unit an event with keys of their own ("Whenever you play a land or cast a
    spell, draw a card" — The Endstone), the first arm's key, which every arm
    shares (``deaths.ability_key``, ``keys``, merges the arms it knows). Arms
    are a run of units next to each other that differ only in their event
    (:func:`_arm_shape`): two printed triggers alike in all of it would read
    as one, a limit (Mangara, the Diplomat's two differ in their condition
    and constraint)."""
    units = tree.units
    shapes = [_arm_shape(unit) for unit in units]
    out = [""] * len(units)
    for i in range(1, len(units)):
        if (
            shapes[i] is not None
            and shapes[i] == shapes[i - 1]
            and units[i].trigger_event != units[i - 1].trigger_event
            and not _comes_and_goes(units[i - 1], units[i])
            and keys[i] != keys[i - 1]
        ):
            first = out[i - 1] or keys[i - 1]
            out[i - 1] = out[i] = first
    return out


#: What the card-draw number prices a repeatable trigger of its own by (plan
#: E35's R6, ``links.draw_impact``): a step, the card's own attack or combat,
#: a land of yours entering, a creature of yours leaving, a player drawing, a
#: cast of your own (the :attr:`DrawLink.spells` groups).
def _rated_trigger(link: DrawLink) -> bool:
    return bool(
        link.delivery in ("triggered:phase", "triggered:attacks")
        or link.combat
        or link.landfall
        or link.rate_event
        or link.rated_by
        or link.spells
    )


#: The word of a standing permission to play cards that another line exiles.
PLAYS_WHAT_ANOTHER_EXILES = "a play of cards another ability exiles"


def _number_words(link: DrawLink, reads: tuple[legacy.DrawRead, ...]) -> list[str]:
    """What of a repeatable link the card-draw number does not price, past the
    death family's tests (as ``mana._link_words`` for the mana number): plan
    E35's R6 (a trigger the card family's measurements left thin, an optional
    trigger), another player's choice, a play of cards another ability exiles.
    ``reads`` are the records the link's facts were read at
    (:func:`legacy.draw_words`)."""
    if not link.repeatable:
        return []
    words = []
    if link.delivery.startswith("triggered"):
        if not _rated_trigger(link):
            words.append("no measured rate for its event (plan E35 R6)")
        else:
            words += legacy.draw_words(link, reads)
    if link.opponent_decides and not link.in_place:
        words.append("an opponent's choice")
    top = link.delivery == "static" and (link.from_zone == "Library" or link.grave)
    if link.amount is None and link.delivery == "static" and not top:
        # (an amount that is a count is read at every use: :attr:`DrawLink.amount_at`)
        words.append(PLAYS_WHAT_ANOTHER_EXILES)
    if link.counts == "All" and link.from_zone == "Exile":
        words.append("the cards set aside are taken once")
    return words


#: The fields :func:`_tree_links` may set from ``deaths.unit_use_facts``.
_USE_FIELDS: frozenset[str] = frozenset(USE_FACTS)


def cards_piled(node: object) -> int | None:
    """How many cards of the top of a library a ``SeparateIntoPiles`` splits, ``None``
    where it splits others: the count alone (Fact or Fiction), or beside who looks at
    them (Curator of Destinies: "Look at the top five cards of your library")."""
    pile = getattr(node, "pile_source", None)
    data = getattr(pile, "data", None)
    looked = (
        data.inner
        if isinstance(data, MirrorVariant) and data.key == "count"
        else getattr(data, "count", None)
    )
    if tag_of(pile) != "RevealedFromLibraryTop" or not isinstance(looked, int):
        return None
    return looked


def shown_in_piles(unit: AbilityUnit) -> object | None:
    """The look at the top of your library whose cards are split into two piles, the one
    chosen going to your hand and the other into your graveyard, in phase's older form
    (Steam Augury): a reveal, a choice, and a move "from the graveyard" to your hand
    of what was chosen, which is all it writes of the other pile. "Look at the top two
    cards. Put one into your hand and the other into your graveyard" (Codecracker Hound)
    is written the same way. ``None`` for any other line."""
    nodes = [c.node for c in unit.effects]
    look = next((n for n in nodes if tag_of(n) in ("Dig", "RevealTop")), None)
    if look is None:
        return None
    taken = any(
        tag_of(n) == "ChangeZone"
        and getattr(n, "origin", None) == "Graveyard"
        and getattr(n, "destination", None) == "Hand"
        and tag_of(getattr(n, "target", None)) == "ParentTarget"
        for n in nodes[nodes.index(look) + 1 :]
    )
    return look if taken else None


def cards_shown(look: object) -> int | None:
    """How many cards a look at the top of a library shows, ``None`` for an X."""
    count = getattr(look, "count", None)
    return count if isinstance(count, int) else count_amount(count)[0]


def unchosen_to(node: object) -> str:
    """The zone the pile not taken of a ``SeparateIntoPiles`` goes to."""
    rest = getattr(getattr(node, "unchosen_pile_effect", None), "effect", None)
    return str(getattr(rest, "destination", None) or "")


def _own_count(unit: AbilityUnit, link: DrawLink) -> DrawLink:
    """``link`` with the count its own instruction settles: the smaller half of the
    cards split into two piles, whoever splits and picks (CR 700.3d: a pile can hold
    none, so stated LOW), none of the rest counted as a choice of yours; the cards
    drawn past those you choose to discard ("that many cards plus one": none need be,
    and what is discarded is made good); of a hand discarded for as many cards but one,
    the one it does not give back, a card given up (Dark Deal)."""
    nodes = [c.node for c in unit.effects]
    if link.verb == "SeparateIntoPiles":  # phase's own form (Fact or Fiction)
        piled, seen = link.amount is None, link.looked
    else:
        look = shown_in_piles(unit)
        piled, seen = look is not None, cards_shown(look)
    if piled and seen and link.route == "to_hand":
        from mtg_utils._analysis.links.how_many import pile_kept

        half = pile_kept(seen)
        looked = None if link.looked is None else half
        return replace(link, amount=half, amount_kind="fixed", looked=looked)
    if link.verb == "Draw" and link.counts == "Offset" and link.discard_when:
        for node in nodes:
            count = getattr(node, "count", None)
            inner = getattr(getattr(count, "inner", None), "qty", None)
            if tag_of(node) == "Draw" and tag_of(inner) == "EventContextAmount":
                past = int(getattr(count, "offset", 0))
                everyone = tag_of(getattr(unit.node, "player_scope", None)) == "All"
                if (
                    past < 0
                    and link.hand == "graveyard"
                    and (everyone or link.whose != "each")
                ):
                    return replace(
                        link,
                        route="discard",
                        rule=ROUTES["discard"],
                        verb="Discard",
                        amount=-past,
                        amount_kind="fixed",
                        discard_when="",
                        hand="",
                    )
                if past <= 0:  # fewer than you gave up
                    return link
                return replace(
                    link, amount=past, amount_kind="fixed", discard_when="", discards=0
                )
    return link


def _on_your_discard(tree: ConceptTree, unit: AbilityUnit) -> bool:
    """Whether a trigger goes off for each card you discard, of any kind ("Whenever you
    discard a card": Moonstone), and nothing on the card discards one: a card with its
    own (Inti) goes off more often than the counted event says."""
    return (
        unit.origin == "trigger"
        and getattr(unit.node, "mode", None) == "Discarded"
        and tag_of(getattr(unit.node, "valid_target", None)) == "Controller"
        and list_field(getattr(unit.node, "valid_card", None), "type_filters")
        == ["Card"]
        and not any(
            tag_of(inner) in ("Discard", "DiscardCard")
            for other in tree.units
            for inner in iter_typed_nodes(other.node)
        )
    )


def _on_both_arms(unit: AbilityUnit, links: Sequence[DrawLink]) -> list[DrawLink]:
    """``links`` with one effect that stands on BOTH arms of an "if you do" or an
    "otherwise" read once, for certain: whichever of the two happens brings it ("if you
    do, add three mana and put it into your hand. If you don't reveal it, put it into
    your hand"), so it waits only for what the whole line does."""
    out: list[DrawLink] = []
    for link in links:
        last = link.branch[-1] if link.branch else None
        twin = None
        if last is not None and last.kind in CONDITIONED:
            arm = "rest" if last.arm == "taken" else "taken"
            other = replace(link, branch=(*link.branch[:-1], last._replace(arm=arm)))
            twin = next((at for at, one in enumerate(out) if one == other), None)
        if twin is None:
            out.append(link)
        else:
            gated = getattr(unit.node, "condition", None) is not None
            out[twin] = replace(link, branch=link.branch[:-1], conditional=gated)
    return out


def _tree_links(tree: ConceptTree) -> tuple[DrawLink, ...]:
    """Every unit's links, the statics', the keywords'; then each link's
    filters, its ability key and the conservative rule's words. A trigger on
    the card's own cast ("When you cast this spell", ``reads.is_self_cast_
    trigger``) goes off once a cast, as its enters trigger does; a trigger on
    cycling the card ("When you cycle ~") rides on its cycling: one unit
    with it (:func:`_with_cycling`)."""
    modes = spell_modes(tree)
    held = set(card_blockers(tree))
    cycles = any(kw.lower().endswith("cycling") for kw in tree.card_keywords)
    keys = [line_key(tree, i, unit) for i, unit in enumerate(tree.units)]
    arms = _arm_keys(tree, keys)
    both = both_ends(tree)
    out: list[DrawLink] = []
    for index, unit in enumerate(tree.units):
        # a payoff at an Nth counter keeps its links, marked: no number counts them
        waits = waits_for_a_nth_counter(unit)
        own = _unit_way(tree, unit).delivery
        spells = cast_trigger_breadth(unit.node) if unit.origin == "trigger" else ""
        # a trigger on your own cast: the card-draw number has a measured rate
        # for it, not the death family's "no rate"
        rated = frozenset({"cast_spell"}) if spells else frozenset()
        blockers = ability_blockers(tree, unit, rated=rated)
        if arms[index]:
            # one arm of a trigger on two events: no rate for either
            blockers = (*blockers, f"the event {unit.trigger_event} is one arm")
        key = arms[index] or keys[index]
        facts = {
            k: v
            for k, v in with_its_own_death(
                unit_use_facts(tree, unit), tree, unit
            ).items()
            if k in _USE_FIELDS
        }
        facts["your_discard"] = _on_your_discard(tree, unit)
        spell = unit.origin == "ability" and unit.kind == "Spell"
        once = is_self_cast_trigger(unit)
        seen: list[legacy.DrawRead] = []
        token = _READS.set(seen)
        try:
            found = [
                *(_static_links(tree, unit) if unit.origin == "static" else ()),
                *_unit_links(tree, unit, modes.get(id(unit))),
            ]
        finally:
            _READS.reset(token)
        for link in _on_both_arms(unit, found):
            # a loyalty ability is priced as the activated ability it is (CR
            # 606.2; the mana family's reading, ``mana._link_words``)
            delivery = "activated" if link.delivery == "loyalty" else link.delivery
            words = list(delivery_blockers(delivery, repeatable=link.repeatable))
            if link.delivery == own:
                words = [*blockers, *words]
                used = facts
                if "sacrifices" in facts:
                    # an activation cost's creatures and supplies beside those
                    # the record says it gives up as it resolves (``terms.
                    # creatures_given``, ``terms.supplies_given``: Garruk, the
                    # Veil-Cursed's "[-1]: Sacrifice a creature. If you do,
                    # search …"), as ``mana`` adds them
                    paid = cast("int", facts["sacrifices"]) + link.sacrifices
                    spent = add_spends(
                        cast("tuple[tuple[str, int], ...]", facts["spends"]),
                        link.spends,
                    )
                    uses = fewer_uses(
                        cast("Uses | None", facts["counter_uses"]),
                        link.counter_uses,
                    )
                    used = {
                        **facts,
                        "sacrifices": paid,
                        "spends": spent,
                        "counter_uses": uses,
                    }
                link = replace(link, **used, spells=spells)  # type: ignore[arg-type]  # noqa: PLW2901
            elif late := ultimate_cost(tree, unit):
                link = replace(link, **late)  # noqa: PLW2901
            # one read at its counted chance (the mana a spell cost, several of a kind)
            # is not counted once for it as well
            counted = (
                link.spent_least
                or link.top_is
                or (link.threshold and link.threshold[0])
            )
            if link.second_of:
                words = []
            replaced = (link.replaces, link.replaces_whose)
            if replaced == ("Draw", "yours") and not link.branch:
                # "If you would draw a card, instead ...": your draw step brings that
                # draw on each of your turns (CR 504.1; LOW: any draw beside it); an
                # "otherwise" that gives the draw itself back is left as it was
                words = [w for w in words if not w.startswith("the delivery ")]
                link = replace(link, rated_by="draws:you")  # noqa: PLW2901
            if link.top_is and link.branch and link.branch[-1].kind == "if_not":
                # the card is put into the hand, or, "if you don't", somewhere else
                link = replace(link, branch=link.branch[:-1])  # noqa: PLW2901
            gated = link.conditional and not counted
            if gated or legacy.A_CONDITION in link.unpriced:
                # a gain read in each arm of its discards' "unless" carries
                # the word already (:func:`_in_each_arm`)
                words.append(legacy.A_CONDITION)
            if SEEKS_AS_MANY in link.unpriced:
                words.append(SEEKS_AS_MANY)
            words += [w for w in (PUT_THIS_TURN, ONE_OF_EACH) if w in link.unpriced]
            # the records its facts were read at: its unit's, at its verb
            words += _number_words(link, tuple(d for d in seen if d.verb == link.verb))
            if waits:
                words.append(WAITS_NTH)
            if index in both:
                # it enters once and leaves once, each timed by its own moment
                words = [w for w in words if not w.startswith("the event ")]
            if link.delivery == "static" and link.attacked:
                words = [w for w in words if w != legacy.A_CONDITION]
            link = _own_count(unit, link)  # noqa: PLW2901
            link = _amount_at(tree, unit, link)  # noqa: PLW2901
            if looks := _looks_at(unit, link):
                link = replace(link, looks_at=looks)  # noqa: PLW2901
            repeatable = link.repeatable and not link.spends_itself
            if once and link.delivery == own:
                repeatable = False
            if repeatable and held - {"it asks an upkeep cost", "it needs crew"}:
                repeatable = False
            out.append(
                replace(
                    link,
                    repeatable=repeatable,
                    ability=key,
                    unit=f"{tree.name}|{index}",
                    option=link.option or option_of(tree, unit, mode=link.mode),
                    cast=spell,
                    from_hand=link.from_hand or "|hand:" in key,
                    cycling=cycles and link.from_hand and link.spends_itself,
                    unpriced=tuple(dict.fromkeys(words)),
                )
            )
    for link in _keyword_links(tree):
        # cascade goes off as the card is cast (CR 702.85a)
        out.append(replace(link, ability=f"{tree.name}|kw:{link.verb}", cast=True))
    out = _back_to_its_owner(_with_cycling(out))
    own = {link.unit for link in out if link.route == "select" and link.looked}
    out = [
        replace(link, left_beside=True)
        if link.unit in own and link.route == "to_hand" and link.looked
        else link
        for link in out
    ]
    # "Look at the top card … If it's a creature card, you may … put it into your hand.
    # If you don't, you may put it on the bottom": one card, taken or left, and the
    # look's own link counts it left
    asked = {link.unit: link.top_is for link in out if link.top_is}
    left = {
        link.unit
        for link in out
        if link.unit in asked and link.route == "select" and link.verb == "Dig"
    }
    out = [
        link
        if link.unit not in left
        else replace(link, buries=False)
        if link.top_is
        else replace(link, top_is=asked[link.unit])
        if link.route == "select" and link.verb == "Dig"
        else link
        for link in out
    ]
    # one card exiled from the cards looked at and played, the rest gone in a random
    # order: the look itself chooses nothing
    taken = {
        link.unit
        for link in out
        if link.route == "play" and (link.takes or link.looked)
    }
    out = [
        replace(link, amount=0)
        if link.route == "select" and link.unit in taken
        else link
        for link in out
    ]
    return _left_of_one_look([replace(link, filters=_filters(link)) for link in out])


#: The instructions that take a card an earlier one of the same line looked at.
_TAKES_FROM_A_LOOK = frozenset(
    {"ChangeZone", "ChangeZoneAll", "GrantCastingPermission"}
)


def _left_of_one_look(links: list[DrawLink]) -> tuple[DrawLink, ...]:
    """``links``, the cards a look leaves counted once: of the five Memories Returning
    reveals two more are taken by the line's later instructions, so its own link filters
    two and not four; and one that takes a card of the same look filters none beside it
    (Expressive Iteration's exiled card)."""
    looks = {
        link.unit: link
        for link in reversed(links)
        if link.verb == "Dig" and link.route == "to_hand" and link.filters
        if not link.branch
    }

    def after(link: DrawLink) -> DrawLink | None:
        """The look a later instruction takes its card from."""
        look = looks.get(link.unit)
        later = link.verb in _TAKES_FROM_A_LOOK and link.route in ("to_hand", "play")
        apart = link.branch or link.from_zone == "Graveyard" or link.takes
        return look if later and not apart else None

    taken = Counter(link.unit for link in links if after(link) is not None)
    return tuple(
        replace(link, filters=max((link.filters or 0) - taken[link.unit], 0))
        if link is looks.get(link.unit) and taken[link.unit]
        else replace(link, filters=0)
        if after(link) is not None and link.filters
        else link
        for link in links
    )


def _back_to_its_owner(links: list[DrawLink]) -> list[DrawLink]:
    """``links``, a return to a hand of the cards the card itself exiled read as an
    opponent's where all it exiled came from an opponent's hand ("exile a nonland card
    from it"; "return the exiled card to its owner's hand": Tidehollow Sculler): a card
    goes to its owner's hand and no other (CR 400.3)."""
    taken = {
        link.whose
        for link in links
        if link.route == "discard" and link.verb == "ChangeZone"
    }
    if taken != {"theirs"}:
        return links
    return [
        replace(link, whose="theirs")
        if link.route == "to_hand"
        and link.from_zone == "Exile"
        and link.verb == "ChangeZoneAll"
        and link.whose == "yours"
        else link
        for link in links
    ]


def _with_cycling(links: list[DrawLink]) -> list[DrawLink]:
    """``links``, each trigger on cycling the card itself ("When you cycle
    Krosan Tusker, you may search …") given its cycling's unit, ability key
    and mana: one cycle pays for and gives both (Krosan Tusker's rulings:
    "The cycling ability and the triggered ability are separate", both from
    one cycle), so the number adds them. Unchanged where the card has no
    cycling link."""
    cycling = next((link for link in links if link.cycling), None)
    if cycling is None:
        return links
    return [
        replace(
            link,
            unit=cycling.unit,
            ability=cycling.ability,
            mana_in=cycling.mana_in,
        )
        if link.delivery == "triggered:cycled" and link.own_moment
        else link
        for link in links
    ]


def draw_links(tree: ConceptTree) -> tuple[DrawLink, ...]:
    """Every way one tree's text puts cards at a player's disposal or lets one
    choose among cards. Walked once a tree (``reads.memo_on``)."""
    return memo_on(tree, "_xw_draw_links", _tree_links)


#: The layouts whose second face the card reaches only by transforming or
#: flipping it: a nonmodal double-faced card "transform[s]" to its other face
#: (CR 712.2), and a flip card "has only the normal characteristics of the
#: card" until it flips (CR 710.2).
_TURNED_LAYOUTS: frozenset[str] = frozenset({"transform", "flip", "meld"})


@card_read("draw_links")
def card_draw_links(card: dict) -> tuple[DrawLink, ...]:
    """:func:`draw_links` over every face's tree of ``card``; a link on a face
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
        for link in as_often(draw_links(tree), "amount")
    )
