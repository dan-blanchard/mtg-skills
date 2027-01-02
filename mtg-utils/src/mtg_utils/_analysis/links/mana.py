"""The mana family: every way a card's own text makes mana or a land available.

CR 106.3: mana "is produced by the effects of mana abilities", and also by
spells and by abilities that aren't mana abilities; "A spell or ability that
produces mana instructs a player to add that mana." CR 106.4: that mana goes
into the player's mana pool, which "empties at the end of each step and phase".
CR 305.2: "A player can normally play one land during their turn; however,
continuous effects may increase this number." CR 305.4: putting a land onto
the battlefield "isn't the same as 'playing a land'".

* :func:`mana_links` — one :class:`ManaLink` per way one tree's text puts mana
  into a player's pool, makes a token that does (a Treasure), puts a land onto
  the battlefield, or lets a player play an extra land, each with the facts
  that make it strong or weak: how much, against how much mana it asks, whose,
  how delivered, whether it repeats, how long the mana lasts, what it can be
  spent on.
* :func:`card_mana_links` — the same over every face of a card.

A link's condition, option, decider and resolving-cost facts are read off the
terms record (``links.terms``) at the key of the instruction it is built from,
with every place the mana family's reading departs from it kept by name in
``links.legacy.MANA`` (:func:`_record_facts`). Its other facts (who receives,
how much, what the mana pays for, how long it lasts, what its use asks and the
lands it takes) the record does not hold: they are read here.

Nothing here rules a card in or out (ADR-0070): the label over these links is
``links.labels.makes_mana``. :data:`EFFECT_KINDS`, :data:`UNREAD_MANA_EFFECTS`,
:data:`WORTH_MANA_EFFECTS` and :data:`NO_MANA_EFFECTS` partition phase's closed
``Effect`` enum (the roster gate in ``test_links_mana``); no row names a card.
"""

from __future__ import annotations

from collections.abc import Iterator, Sequence
from dataclasses import dataclass, field, replace
from typing import TYPE_CHECKING, Any, NamedTuple, cast

from mtg_utils._analysis._subtypes import LAND_SUBTYPES
from mtg_utils._analysis.card_reads import card_read
from mtg_utils._analysis.links import (
    boosts,
    having,
    how_often,
    land_uses,
    legacy,
    terms,
)
from mtg_utils._analysis.links.boosts import (
    UNTAPS_WITH_OTHERS,
    _condition,
    _condition_reads,
)
from mtg_utils._analysis.links.choices import (
    Option,
    as_often,
    of_its_half,
    option_of,
    spell_modes,
)
from mtg_utils._analysis.links.deaths import (
    ability_blockers,
    ability_key,
    arms_read,
    attacks_as_printed,
    card_blockers,
    counter_uses,
    creatures_sacrificed,
    delivery_blockers,
    discards_its_namesake,
    event_facts,
    host_side,
    keyword_trigger_sick,
    leave_links,
    plain_creatures,
    played_as_a_land,
    several,
    unit_delivery,
    untapped_by,
)
from mtg_utils._analysis.links.deaths import ability_cost as ability_payment
from mtg_utils._analysis.links.how_often import Event
from mtg_utils._analysis.links.outcomes import Branch, GroupKey, decides, other_arm
from mtg_utils._analysis.links.supplies import (
    Uses,
    add_spends,
    cost_spends,
    fewer_uses,
)
from mtg_utils._card_ir.creature_types import CREATURE_TYPES
from mtg_utils._card_ir.crosswalk.core import iter_nested_granted_effect_concepts
from mtg_utils._card_ir.crosswalk.reads import (
    OPPONENT_WRAPPER_ACTORS,
    SEARCH_COUNT_CAP,
    SELF_LEAVE_EVENTS,
    SPEND_ABILITY,
    SPEND_SPELL,
    YOUR_ACTORS,
    AbilityCost,
    ProducedAmount,
    ability_cost,
    activation_restriction_conditions,
    chapter_number,
    control_of_its_target,
    cost_mana_asked,
    counted_read,
    counter_threshold,
    drawing_players,
    effect_decided_by_another,
    effect_owner_condition,
    effect_owner_player_scope,
    effect_wrapper_field,
    enters_tapped_itself,
    filter_controller,
    filter_controller_side,
    filter_core_types,
    filter_predicates,
    fixed_count,
    instruction_player,
    is_made_tokens_end,
    is_self_enters_trigger,
    is_self_leaves_trigger,
    iter_cost_leaves,
    iter_nested_granted_bodies,
    iter_search_landings,
    iter_static_defs,
    iter_typed_nodes,
    its_own_event,
    land_search_colors,
    lent_for_a_turn,
    life_to_enter_untapped,
    list_field,
    mana_recipient_side,
    mana_replacement_multiplier,
    mana_restriction_kinds,
    mana_spend_alternatives,
    memo_on,
    mod_keyword_name,
    moved_a_land,
    object_controller_side,
    own_counter_delay,
    player_scope_tag,
    produced_amount,
    produced_colors,
    puts_searched_card,
    reflexive_holds,
    replacement_event_tag,
    replacement_token_owner_scope,
    replacement_token_specs,
    revealed_card_types,
    root_target_filter,
    search_count,
    search_count_is_counted,
    settap_state,
    static_mode_tag,
    tag_of,
    target_some_games_hold,
    token_creator_side,
    trigger_def_event,
    trigger_fires_in_combat,
    unit_land_search,
    unit_own_mana,
    unit_repeats,
    unless_pay_of,
)
from mtg_utils._card_ir.mirror.runtime import MISSING, MirrorVariant, TypedMirrorNode
from mtg_utils._card_ir.parked_marks import ParkedMana
from mtg_utils._card_ir.recovery import is_theirs
from mtg_utils._card_ir.trees import trees_for
from mtg_utils.card_classify import (
    ALWAYS,
    CHOICE,
    UNTAPPED,
    as_played_row,
    land_drop_faces,
    tapped_entries,
    untapped_key,
)

if TYPE_CHECKING:
    from mtg_utils._analysis.links.gates import Gate
    from mtg_utils._analysis.links.own_counts import Use
    from mtg_utils._card_ir.crosswalk.core import AbilityUnit, ConceptNode, ConceptTree

#: kind -> the rules it rests on.
KINDS: dict[str, str] = {
    # 106.3 / 106.4 above.
    "mana": "CR 106.3 + 106.4",
    # 111.2: "The player who creates a token is its owner. The token enters the
    # battlefield under that player's control." The token's own ability is the
    # mana (a predefined token's rule names it, :data:`MANA_TOKENS`).
    "token": "CR 111.2",
    # 305.4 above; a search is 701.23a ("find a card that matches the given
    # description").
    "land": "CR 305.4",
    # 305.2 above; 505.6b: a player may play one land "unless an effect states
    # the player may play additional lands".
    "land_play": "CR 305.2 + 505.6b",
    # 614.1d: "Continuous effects that read '[This permanent] enters . . .' ...
    # are replacement effects"; 603.6d: "[This permanent] enters tapped" is a
    # static ability "whose effect occurs as part of the event that puts the
    # permanent onto the battlefield"; 502.3: the active player untaps their
    # permanents in their untap step; 107.5: "A permanent that's already
    # tapped can't be tapped again to pay the cost". A land drop (305.2 above)
    # that enters tapped gives no mana the turn it is played: a NEGATIVE link
    # of the land (:data:`TAPPED_ENTRY`).
    "tapped_entry": "CR 614.1d + 603.6d + 502.3 + 107.5",
}

#: The kind of a land's own tapped entry (:func:`_tapped_entry_links`): one
#: mana less than its land drop on the turn it is played, where that mana had
#: a use (``mana_impact.tapped_entry_price``). Not in the mana family's label
#: (``labels.makes_mana``): it makes no mana; the mana number reads it.
TAPPED_ENTRY = "tapped_entry"
#: The delivery of a :data:`TAPPED_ENTRY` link the land's own text states ("this land
#: enters tapped"); one of another delivery is a land fetched tapped
#: (:func:`_fetched_entry_links`) or a payment (:func:`_kept_entry_links`).
OWN_ENTRY = "replacement"
#: The verb of the payment that keeps a land as it enters.
KEPT = "unless you pay"
#: The verb of a land whose every mana is of a colour among permanents of yours (Meteor
#: Crater): with none of a colour out it makes none (CR 106.5), a land tapped that turn.
BARE = "no permanent of a colour"
#: The card types of a filter that a land of yours can be tapped for.
_LAND_TYPES: frozenset[str] = frozenset({"Land", "Permanent"})
#: The word of a tapped-entry link the player may skip by paying life (a shock
#: land's "you may pay 2 life. If you don't, it enters tapped"; CR 119.4: a
#: player pays life only with the life to pay): it loses no mana. The owner's
#: decision 2 of 2026-12-16: the player pays when the mana has a use and the
#: life number counts that life (``life.card_life_links``' entry payment). On
#: limited, where the logs count how often it is paid, the land loses its mana on the
#: other plays (his decision 279: ``mana_impact._left_tapped``).
SHOCK_WORD = (
    "the owner's decision 2: pays its life when the mana has a use (the life "
    "number counts it), no mana lost"
)
#: The word of a tapped-entry link the player may skip by a cost that is no
#: life (Theorist's Sanctum's "you may behold a Jace"): no mana lost, the cost
#: unread.
CHOICE_WORD = "a cost that is no life skips its tapped entry: no mana lost, unread"
#: The word of a tapped-entry link whose kind has no measured as-played row
#: (``card_classify.as_played_row``: a battle land, a bond land, Starting
#: Town, the starting player, a condition read nowhere): a figure is used only
#: for the kind of card it was measured on (the owner's decision 13 of
#: 2026-12-16), so it reads 0 under the as-played read; the forced price
#: (``mana_impact.tapped_entries_price``'s ``use``) still sizes it, the
#: ceiling.
AS_PLAYED_WORD = (
    "as played: no measured row for its kind (the owner's decision 13): unsized"
)
#: The word of a tapped-entry link of a land whose own text sacrifices lands as it
#: enters (``mana.card_land_costs``' ``enters``: Lotus Field's two): its net with
#: them is slice A4's, unpriced here. A land that RETURNS one to the hand (Arid
#: Archway) is priced as any land that enters tapped (G709.1).
BOUNCE_WORD = "a land taken as it enters: its net is slice A4's"
#: The word of the tapped-entry link of a land that taps for mana of its own until it
#: is given up for a land that enters tapped, for more mana than a count holds
#: (Urza's Cave's {3}): the quick pass's row LP.1 reads it. A crack that asks nothing
#: or {1} (Bountiful Landscape, Shire Terrace) is counted: ``ManaLink.till_cracked``.
WAITS_WORD = "a land that taps for mana till it is cracked for a tapped land"
#: The land a use finds tapped, which the same use untaps under a condition (Fabled
#: Passage: "Then if you control four or more lands, untap that land"; Elven Passage):
#: the price of a land found tapped times the chance the condition fails, ``ManaLink.
#: untaps_with`` lands of yours the count where it is one (rows R6.1 and R6.2).
UNTAPS_WORD = "a land found tapped that the same use may untap"
#: The word of the payment that keeps a land by tapping another permanent (Command
#: Bridge's "sacrifice it unless you tap an untapped permanent you control"): read
#: as a land of yours tapped, by the quick pass's row LP.2.
TAPS_WORD = "a permanent tapped to keep the land as it enters"
#: The words under which neither price, forced or as played, prices a link.
NO_PRICE_WORDS: frozenset[str] = frozenset({SHOCK_WORD, CHOICE_WORD, BOUNCE_WORD})


@dataclass(frozen=True)
class TokenAbility:
    """What a predefined token's own ability does, from its rule (phase's
    ``Token`` node names the token and carries no ability for it)."""

    rule: str
    #: ``mana`` (it adds mana) or ``land`` (it puts a land onto the battlefield).
    makes: str
    amount: int
    mana_in: int
    tap: bool
    spends_itself: bool
    #: How many colours its mana can be (``any`` is 5); 0 for colorless.
    colors: int
    #: Phase's spend-restriction tag for the same words where a card prints
    #: them ("This mana can't be spent to cast a nonartifact spell" is
    #: ``SpellTypeOrAbilityActivation`` on The Mightstone and Weakstone).
    restricted: str = ""
    #: What its restricted mana may be spent on, as ``ManaLink.spend_on``.
    spend_on: tuple[str, ...] = ()


#: The predefined tokens whose own ability makes mana or a land (CR 111.10).
MANA_TOKENS: dict[str, TokenAbility] = {
    # 111.10a: "a colorless Treasure artifact token with '{T}, Sacrifice this
    # token: Add one mana of any color.'"
    "Treasure": TokenAbility(
        rule="CR 111.10a",
        makes="mana",
        amount=1,
        mana_in=0,
        tap=True,
        spends_itself=True,
        colors=5,
    ),
    # 111.10c: "a colorless Gold artifact token with 'Sacrifice this token: Add
    # one mana of any color.'"
    "Gold": TokenAbility(
        rule="CR 111.10c",
        makes="mana",
        amount=1,
        mana_in=0,
        tap=False,
        spends_itself=True,
        colors=5,
    ),
    # 111.10h: "'{T}: Add {C}. This mana can't be spent to cast a nonartifact
    # spell.'"
    "Powerstone": TokenAbility(
        rule="CR 111.10h",
        makes="mana",
        amount=1,
        mana_in=0,
        tap=True,
        spends_itself=False,
        colors=0,
        restricted="SpellTypeOrAbilityActivation",
        # an artifact spell or any ability (CR 111.10h / 111.10w)
        spend_on=(f"{SPEND_SPELL}Artifact", SPEND_ABILITY),
    ),
    # 111.10w: "with indestructible and '{T}: Add {C}. This mana can't be spent
    # to cast a nonartifact spell.'"
    "Vibranium": TokenAbility(
        rule="CR 111.10w",
        makes="mana",
        amount=1,
        mana_in=0,
        tap=True,
        spends_itself=False,
        colors=0,
        restricted="SpellTypeOrAbilityActivation",
        # an artifact spell or any ability (CR 111.10h / 111.10w)
        spend_on=(f"{SPEND_SPELL}Artifact", SPEND_ABILITY),
    ),
    # 111.10u: "'{2}, {T}, Sacrifice this token: Search your library for a basic
    # land card, put it onto the battlefield tapped, then shuffle.'"
    "Lander": TokenAbility(
        rule="CR 111.10u",
        makes="land",
        amount=1,
        mana_in=2,
        tap=True,
        spends_itself=True,
        colors=5,
    ),
}

#: phase effect tag -> the kind of link it can make, each read below.
EFFECT_KINDS: dict[str, str] = {
    "Mana": "mana",
    # 701.10f: "To double the amount of a type of mana in a player's mana pool,
    # that player adds an amount of mana of that type equal to the amount they
    # already have." Read when its target is the mana pool (Doubling Cube).
    "Double": "mana",
    # A mana ability handed to the land the Aura returns on ("It's an Aura
    # enchantment with enchant Forest you control and 'Enchanted Forest has
    # "{T}: Add {G}{G}"'" — Old-Growth Troll).
    "ReturnAsAura": "mana",
    "Token": "token",
    # 702.174h: "'Gift a Treasure' means the effect is 'The chosen player creates
    # a Treasure token.'" The chosen player is an opponent (702.174a).
    "GiftDelivery": "token",
    "ChangeZone": "land",
    "ChangeZoneAll": "land",
    # "reveal cards from the top of your library until you reveal a land
    # card. Put that card onto the battlefield" (Clifftop Lookout).
    "RevealUntil": "land",
    "Dig": "land",
    "SearchLibrary": "land",
    # A one-turn extra land play ("You may play an additional land this turn" —
    # Explore), and the mana abilities it hands out for a while.
    "GenericEffect": "land_play",
    # 114.4: "Abilities of emblems function in the command zone": an emblem's
    # mana trigger (Wrenn and One's).
    "CreateEmblem": "mana",
}

_COPY = "a copy of an object, with whatever mana ability that object has"

#: phase effect tags that can make mana or a land available by a way no read
#: above follows, each with how. Gaps, not verdicts: a row moves to
#: :data:`EFFECT_KINDS` once a read for it lands.
UNREAD_MANA_EFFECTS: dict[str, str] = {
    "Unimplemented": (
        "an unparsed clause: an add of mana or a mana token's creation the "
        "recovery stage marks (ConceptNode.parked_mana / parked_tokens) is read; "
        "any other, a land put or search among them, is not"
    ),
    # Token copies and copies keep the copied object's mana abilities (CR
    # 707.2: a copy "acquires the copiable values of the original object's
    # characteristics", its text among them), and which object is copied is
    # not in the node.
    "CopyTokenOf": _COPY,
    "CopyTokenBlockingAttacker": _COPY,
    "Encore": _COPY,  # CR 702.141a: token copies of the card
    "Myriad": _COPY,
    "Populate": _COPY,  # CR 701.36a: a copy of a creature token you control
    "CreateTokenCopyFromPool": _COPY,
    "BecomeCopy": _COPY,
    # 707.10: a copy of a spell "copies both the characteristics of the spell
    # and all decisions made for it": a copied ritual adds its mana again.
    "CopySpell": "a copy of a spell that adds mana (a ritual)",
    "CastCopyOfCard": "a cast copy of a card that adds mana",
    "EpicCopy": "a copy of a spell each upkeep (epic)",
    "EachPlayerCopyChosen": "each player's copy of a chosen spell",
    # Digital-only instructions, defined outside the Comprehensive Rules.
    "CreateCardCopyByName": "a card made by name, which can be a land or a rock",
    "Conjure": "a conjured card onto the battlefield, which can be a land",
    "Seek": "a sought land card put onto the battlefield",
    # Control of a permanent that makes mana gives its abilities to the new
    # controller (CR 602.2: only a permanent's controller activates them).
    "GainControl": "control of a land or a mana permanent",
    "GainControlAll": "control of lands or mana permanents",
    "ExchangeControl": "an exchange of a land or a mana permanent",
    "GiveControl": "control of a mana permanent given to another player",
    "GainActivatedAbilitiesOfTarget": "the mana abilities of another permanent",
    "CreateBoon": "a boon's one-time trigger",
    "ApplyPerpetual": "a perpetual grant of a mana ability (digital-only)",
    "RuntimeHandled": "an instruction phase's engine runs by name",
    # A dungeon room's or the initiative's Undercity room's own text (CR 309.4:
    # the dungeon card's rooms), not the card's.
    "VentureInto": "a dungeon room that makes a Treasure",
    "VentureIntoDungeon": "a dungeon room that makes a Treasure",
    "TakeTheInitiative": "an Undercity room",
}

#: phase effect tags worth mana that are not this family's label: cost
#: reductions, free casts and untaps get labels of their own later.
WORTH_MANA_EFFECTS: frozenset[str] = frozenset(
    {
        "ReduceNextSpellCost",  # the next spell costs less (CR 601.2f)
        "SetTapState",  # an untap: a land or a rock taps for mana again
        "CastFromZone",  # a cast without paying its mana cost
        "FreeCastFromZones",
        "Cascade",  # CR 702.85a
        "Discover",
        "Ripple",
    }
)

#: phase effect tags that make no mana and put no land onto the battlefield by
#: themselves. A container's contents (a vote's outcomes, a delayed trigger's
#: body, a coin flip's or die roll's results, a modal choice) are units'
#: effects of their own and are read as such (Journey to the Lost City's d20
#: row "put a land card from among those cards onto the battlefield"); a
#: transformed or melded card's other face is read off its own tree.
NO_MANA_EFFECTS: frozenset[str] = frozenset(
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
        "ChooseOneOf",  # a container
        "ChoosePermanent",
        "Clash",
        "Cleanup",
        "Cloak",  # a face-down 2/2 creature
        "CollectEvidence",
        "CombineHost",
        "CompletePlayerAction",
        "Connive",
        "ControlNextTurn",
        "Counter",
        "CounterAll",
        "CrankContraptions",
        "CreateDamageReplacement",
        "CreateDelayedTrigger",  # a container: its body is read
        "CreateDrawReplacement",
        "CreatePlaneswalkReplacement",
        "DamageAll",
        "DamageEachPlayer",
        "DealDamage",
        "Destroy",
        "DestroyAll",
        "Detain",
        "Discard",
        "DiscardCard",
        "DoublePT",
        "DoublePTAll",
        "DraftFromSpellbook",  # to your hand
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
        # 701.44a: a revealed land card goes into its controller's hand.
        "Explore",
        "ExploreAll",
        "ExtraTurn",  # another turn's land play is the one a turn (CR 305.2)
        "Fight",
        "FlipCoins",  # a container
        "FlipPermanent",
        "ForEachCategory",  # a container
        "Forage",
        "ForceAttack",
        "ForceBlock",
        # CR 107.14: {E} "represents one energy counter", which is no mana.
        "GainEnergy",
        "GainLife",
        "GivePlayerCounter",
        "Goad",
        "GoadAll",
        # Playing lands from another zone is no extra land play (CR 305.2).
        "GrantCastingPermission",
        "GrantExtraLoyaltyActivations",
        "GrantNextSpellAbility",
        "Harness",
        "Heist",
        "HeistExile",
        "HideawayConceal",
        "HordePlayCard",
        "Incubate",
        "Intensify",
        "Investigate",
        "Learn",  # a Lesson to your hand
        "LookAtFaceDown",
        "LoseAllPlayerCounters",
        "LoseLife",
        "LoseTheGame",
        "MadnessCast",  # an alternative cost, paid in mana
        "Manifest",  # a face-down 2/2 creature
        "ManifestDread",
        "Meld",
        "Mill",
        "MiracleCast",
        "ModifyAnnouncedX",
        "Monstrosity",
        "MoveCounters",
        "MultiplyCounter",
        "NoOp",
        "NoteManaSpent",  # a record of mana spent, read as a wait
        "NoteNumber",
        "OpenAttractions",
        "OpenBoosterPack",
        "OpponentGuess",
        "PairWith",
        "PayCost",  # mana paid, never added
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
        "Regenerate",
        # A record of an air or earth bend; firebending is the keyword
        # (:data:`KEYWORD_MANA`).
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
        "RollDie",  # a container
        "RollToVisitAttractions",
        "Sacrifice",
        "Scry",
        "SearchOutsideGame",  # to your hand
        "SeparateIntoPiles",  # a container
        "SetClassLevel",  # a level's abilities are units of their own
        "SetDayNight",
        "SetLifeTotal",
        "SetRoomDoorLock",
        "SetSchemeInMotion",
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

#: The verbs the mana family reads (:data:`EFFECT_KINDS`,
#: :data:`WORTH_MANA_EFFECTS`) or leaves unread (:data:`UNREAD_MANA_EFFECTS`):
#: every verb but those that make no mana and put no land onto the
#: battlefield (:data:`NO_MANA_EFFECTS`).
MANA_READ_VERBS: frozenset[str] = (
    frozenset(EFFECT_KINDS) | frozenset(UNREAD_MANA_EFFECTS) | WORTH_MANA_EFFECTS
) - NO_MANA_EFFECTS


def mana_arms_read(card: dict) -> dict[GroupKey, dict[str, bool]]:
    """For each "instead" and "if you don't" of ``card`` (its group), each arm
    the record gives and whether it holds an instruction the mana family
    reads (``deaths.arms_read`` over :data:`MANA_READ_VERBS`), the mana
    number's own read of ``impact.unread_arms``: Composer of Spring's
    "instead you may put a creature or land card from your hand onto the
    battlefield tapped" holds a move the family reads and no mana link."""
    return arms_read(card, MANA_READ_VERBS)


#: Keyword abilities whose own rule makes mana, which phase leaves to its
#: engine (no ``Mana`` node carries them). keyword -> (defining subrule,
#: delivery, lasts, colours).
KEYWORD_MANA: dict[str, tuple[str, str, str, int]] = {
    # 702.189a: "'Firebending N' means 'Whenever this creature attacks, add N
    # {R}. Until end of combat, you don't lose this mana as steps and phases
    # end.'" The N is phase's keyword parameter (``ConceptTree.
    # card_keyword_amounts``).
    "Firebending": ("CR 702.189a", "triggered:attacks", "combat", 1),
}

#: The static modes of an extra land play (CR 305.2): Exploration's
#: ``MayPlayAdditionalLand`` and Azusa, Lost but Seeking's counted
#: ``AdditionalLandDrop``.
LAND_PLAY_MODES: frozenset[str] = frozenset(
    {"MayPlayAdditionalLand", "AdditionalLandDrop"}
)

#: A side as :func:`reads.token_creator_side` / :func:`reads.mana_recipient_side`
#: spell it -> ``whose``. A player the card picks, or the controller of an
#: object it names, can be you or another: ``either``.
_WHOSE: dict[str | None, str] = {
    "you": "yours",
    "opponents": "theirs",
    "each": "each",
    "chosen": "either",
    "any": "either",
    None: "either",
}


def _named_target_whose(unit: AbilityUnit) -> str:
    """Whose the object the chain's first target names is
    (``reads.root_target_filter``): its filter's side, else a player who can
    be anyone."""
    named = root_target_filter(unit)
    side = filter_controller_side(named) if named is not None else None
    return _WHOSE[side] if side in ("you", "opponents") else "either"


def _enters_under_you(node: object) -> bool:
    """Whether a put says the permanent enters "under your control" (phase's
    ``enters_under: You``): CR 110.2, a permanent's controller is "the player
    under whose control it entered the battlefield"."""
    return getattr(node, "enters_under", None) == "You"


def _player_whose(
    tree: ConceptTree, unit: AbilityUnit, root: object, node: object, slot: object
) -> tuple[str, bool]:
    """``(whose, chosen)`` of the player an instruction acts for: the shared
    read of an instruction's player (``reads.instruction_player``: its slot
    with the ``player_scope`` of the wrapper that owns it, a trigger's "that
    player", "The first player" at every player's step — Oath of Lieges: each
    player, on their own upkeep). ``chosen`` where the card's controller picks
    that player (a target player). The controller of an object the ability
    names is that object's side where the chain's first target names one
    ("That land's controller" of "target nonbasic land an opponent controls"
    — Demolition Field: an opponent), else a player who can be anyone."""
    who = instruction_player(unit, root, node, slot, tree)
    if who.side == "object_controller":
        return _named_target_whose(unit), False
    return _WHOSE[who.side], who.side == "chosen"


#: The count phase writes for a number an instruction leaves open (u32's
#: largest value).
_UNBOUNDED_COUNT = 2**32 - 1

#: The wrapper actor phase hangs on "each player <does X>".
_EACH_PLAYER_ACTORS: frozenset[str] = frozenset({"All", "EachPlayer"})
#: The wrapper actors naming every player or the opponents, under which a
#: token's creator or a mana pool's player is the shared read's
#: (``reads.instruction_player``).
_NAMED_ACTORS: frozenset[str] = frozenset(
    {*_EACH_PLAYER_ACTORS, *OPPONENT_WRAPPER_ACTORS}
)
#: The wrapper actors that are other players who make the token themselves:
#: "Each opponent attacking that player does the same" (Curse of Opulence: the
#: attacking opponents each create a Gold token, CR 111.2: the player who
#: creates a token is its owner), a wrapper actor the shared read
#: (``reads.instruction_player``) does not name.
_OPPONENT_MAKERS: frozenset[str] = frozenset({"OpponentAttackingEnchantedPlayer"})


@dataclass(frozen=True)
class ManaLink:
    """One way a card's text makes mana or a land available. Facts, never a
    verdict."""

    card: str
    kind: str  # a KINDS key: mana | token | land | land_play
    rule: str
    #: Who gets the mana, the token or the land: ``yours``, ``each`` (every
    #: player, you among them — Mana Flare), ``theirs`` (only another player —
    #: a gift), or ``either`` (a player the card picks, or the controller of an
    #: object it names, who can be you — Prismari Command's target player, the
    #: land an Aura enchants).
    whose: str
    #: How much one use gives: mana added, a token's mana times the tokens made,
    #: lands put onto the battlefield, extra land plays. ``None`` where it is
    #: counted off the board or X, or not in the parse (firebending's N).
    amount: int | None
    #: Whether the amount scales with a count of something (Gaea's Cradle).
    counted: bool
    #: The mana one use asks, the same for every kind: an activated ability's
    #: cost (an X counts one; Prophetic Prism's {1}), or a spell's own mana
    #: value (casting it is the use: Dark Ritual's 1, Big Score's 4); 0 for a
    #: permanent's trigger, static or replacement. A token adds each token's
    #: own activation (a Lander's {2}). ``None`` where a count of tokens that
    #: each ask mana is not known.
    mana_in: int | None
    #: ``amount - mana_in`` where both are known, for the kinds that make mana
    #: (``mana``, a mana ``token``): a filter that adds no more than it asks
    #: has 0 (Prophetic Prism), Big Score's two Treasures for four mana -2.
    #: ``None`` for a land, a land play and a Lander.
    net: int | None
    #: spell | activated | loyalty | triggered:<event> | delayed | static |
    #: replacement | granted:<kind> | granted:token | emblem | keyword, as a
    #: death link's.
    delivery: str
    repeatable: bool
    #: Whether it costs a {T} of the object that has it, so a creature waits out
    #: summoning sickness (CR 302.6; CR 106.12: "tap for mana").
    tap: bool
    #: Whether a use sacrifices, exiles, discards or returns that object itself
    #: (Lotus Petal, Simian Spirit Guide, a Treasure; ``reads.ability_cost``).
    #: "Discard a card" (Skirge Familiar) is another card.
    spends_itself: bool
    #: Phase's spend-restriction tags (CR 106.6), joined by ``+``; ``""`` for
    #: mana that can be spent on anything.
    restricted: str
    #: How long the mana stays (outside the terms record, by design, as who
    #: receives it, how much it is and what it pays for): ``step`` (CR
    #: 106.4), ``combat`` (firebending,
    #: CR 702.189a), ``turn`` ("Until end of turn, you don't lose this mana"),
    #: ``opponent_turn`` (made only on an opponent's turn — "Activate only
    #: during an opponent's turn": no main-phase mana of yours, which the ramp
    #: row can leave out as it leaves out ``combat``). ``""`` for a land or a
    #: land play.
    lasts: str
    #: How many colours the mana can be (any colour is 5, colorless 0); for a
    #: land put, how many colours the lands it can find make (a basic land of
    #: any type: 5); ``None`` where it repeats what another source made (Mana
    #: Flare) or the lands it finds name no colour.
    colors: int | None
    #: phase's effect tag, the keyword, or the token's name.
    verb: str
    #: Whether a stated condition gates it: an "if" on the effect or its
    #: ability, or an "Activate only if" (CR 602.1b: text that "may restrict
    #: when a player can activate the ability"). Like ``own_condition``,
    #: ``cast_elsewhere``, ``optional``, ``opponent_pays`` and the resolving
    #: part of ``sacrifices``, read off the terms record at the key of the
    #: instruction the link is built from (``links.terms``' views), with the
    #: mana family's departures from it (``links.legacy.MANA``).
    conditional: bool = False
    #: Whether every condition gating it is its controller's own to meet
    #: (``terms.own_condition``; ``deaths.DeathLink.own_condition``): a fact,
    #: read for no value (every condition reads the one ``Board.conditional``).
    own_condition: bool = False
    #: The signature of the condition gating a ``conditional`` link
    #: (``terms.condition_leaf``, by ``boosts._condition``: the wrapper's, the
    #: trigger's, the reflexive clause's); ``""`` with none. With
    #: ``condition_reads``, what ``quick_pass.admits`` keeps OUT by: read by no
    #: number, label or lane.
    condition: str = ""
    #: What that condition reads (``reads.condition_reads``, by
    #: ``boosts._condition_reads``): an opponent's state, a count at a bar, a
    #: subtype ...; ``()`` with none.
    condition_reads: tuple[tuple[str, int], ...] = ()
    #: What that condition asks you to have, or an opponent to have lost, where one of
    #: the counted files may answer it (``holds.asked``); ``None`` otherwise.
    asks: tuple[str, int, bool] | None = None
    #: Whether a condition gating it asks for a cast from another zone than
    #: the hand (``terms.cast_elsewhere``: a flashback cast), which the cast
    #: the number counts never is: the number reads none of it.
    cast_elsewhere: bool = False
    #: The Saga chapter it comes on (``DeathLink.chapter``), 0 for any other link: read
    #: on a Saga counted on its own card alone (``mana_impact.uses``).
    chapter: int = 0
    #: For a ``land`` (and a Lander): the zone the land comes from (``Library``,
    #: ``Hand``, ``Graveyard``, ``Exile``; ``""`` unknown).
    from_zone: str = ""
    #: For a land put from your graveyard: the cards the same ability mills or surveils
    #: before it, each of which may be that land (``mana_impact.grave_land``).
    dug: int = 0
    #: Whether what it puts onto the battlefield enters tapped: the land, or
    #: the token made (a tapped Powerstone).
    tapped: bool = False
    #: Whether the amount is the card's own power and the same ability puts a counter on
    #: the card first: what its earlier uses put there is on it too
    #: (``mana_impact._amount``).
    own_counter: bool = False
    #: For a ``land``: whether it is put only if the card just looked at off a library
    #: is one ("reveal the top card of your library. If it's a land card, put it onto
    #: the battlefield": Coiling Oracle): the number reads a deck's share of lands in
    #: place of a condition's value.
    if_it_is_one: bool = False
    #: Of a land taken from among cards another player has just discarded ("put up to
    #: one land card discarded this way onto the battlefield"): how many the same
    #: ability has them discard, 0 for any other land.
    discarded: int = 0
    #: For a ``land``: whether it can find only a basic land (or a land of a
    #: basic land type).
    basic: bool = False
    #: Whether the face that has the link is a land: its own mana (Gaea's
    #: Cradle; the land back face of Search for Azcanta).
    land_source: bool = False
    #: Whether the object whose ability it is is a creature: the card itself,
    #: or the token made. CR 302.6: a creature's ability with {T} in its cost
    #: "can't be activated unless the creature has been under its controller's
    #: control continuously since their most recent turn began".
    creature: bool = False
    #: Whether a use waits out summoning sickness: the one read
    #: (``deaths.summoning_sick``) on the ability the link is read from,
    #: whatever its delivery (a token a creature's {T} makes, a {T} ability a
    #: static grants a group the card is in), or ``deaths.keyword_trigger_sick``
    #: for a keyword's own trigger (firebending). ``impact.sick_wait`` turns
    #: it into the wait, as for the removal and card-draw numbers.
    sick: bool = False
    #: ``deaths.DeathLink.skip_wait``.
    skip_wait: str = ""
    #: For a counted amount, what it counts where a board carries it:
    #: ``creatures`` for the creatures you control with nothing narrower named
    #: ("Add {G} for each creature you control" — Gaea's Cradle), ``floor:N`` for the
    #: card's own power printed N (:func:`_own_power`), else ``""`` (a creature type,
    #: another player's permanents, counters).
    counts: str = ""
    #: The conservative rule's whitelist, as a death link's
    #: (``DeathLink.unpriced``, Dan's decision, 2026-11-29): which test the
    #: link fails, in plain words — its ability's cost, restrictions, trigger,
    #: condition or stated limit (``deaths.ability_blockers``), its delivery
    #: (``deaths.delivery_blockers``), a
    #: condition. Empty: every cost and limit is one the number reads; a link
    #: with anything here counts once. The card's own limits (it doesn't
    #: untap, it transforms: ``deaths.card_blockers``) already make the link
    #: not ``repeatable``.
    unpriced: tuple[str, ...] = ()
    #: A tapped entry whose land gives mana of its own till it is cracked, at the
    #: counted turns such a land goes (``land_uses.cracks``, by ``mana_in``).
    till_cracked: bool = False
    #: What its line waits for, by the counted chance (``gates.on``: the number's).
    waits_for: tuple[Gate, ...] = ()
    #: What the ability's cost asks past its mana, as a death link's
    #: (``deaths.ability_cost``): its loyalty cost (CR 606.4), the turns of
    #: plussing a minus waits, the X shards in its mana cost, and whether it
    #: can be activated only in a turn its card attacked.
    loyalty: int | None = None
    loyalty_wait: int | None = 0
    #: The option of a choice it is (``choices.Option``: a mode, CR 700.2a; one of a
    #: walker's loyalty abilities, CR 606.3), ``None`` for a part that happens
    #: whatever is chosen: a mark, which no number reads.
    option: Option | None = None
    x: int = 0
    #: Whether what one use gives is that X itself, one mana for each ("{X}, {T}: Add X
    #: mana"): no more than it asks.
    gives_x: bool = False
    attacked: bool = False
    #: The creatures of yours its activation cost sacrifices each use
    #: (Ashnod's Altar: 1; ``deaths.creatures_sacrificed``, a use fact) and
    #: those it gives up as it resolves, priced as a cost on any unit (the
    #: record's, ``terms.creatures_given``: Thomil, the Destroyer's "You may
    #: sacrifice a creature. If you do, add {B}{B}{B}"),
    #: and the other supplies its activation cost spends
    #: (``supplies.cost_spends``) and it gives up as it resolves (the record's,
    #: ``terms.supplies_given``; a land is ``lands_lost``'s): the number counts
    #: no more uses than the game holds them.
    sacrifices: int = 0
    spends: tuple[tuple[str, int], ...] = ()
    #: For a trigger: the event of the card's own combat it waits for
    #: (``deaths.COMBAT_EVENTS``), an Equipment's equip mana where it waits for
    #: its creature's event, and what a watched dying permanent has to be, as
    #: narrowing tokens (``deaths.event_facts``).
    combat: str = ""
    hosted: int | None = None
    watched: tuple[str, ...] = ()
    #: What a trigger its line hands to the creature the card is on waits for
    #: (``life.LifeLink.given_event``).
    given_event: Event | None = None
    #: How many times an activation whose cost removes counters from the card
    #: itself can be paid out of the counters it enters with (Noble's Purse's
    #: three coin counters: 3), as a death link's (``deaths.counter_uses``);
    #: and the event of the card's own trigger that untaps a card that doesn't
    #: untap in your untap step (``deaths.untapped_by``).
    counter_uses: Uses | None = None
    untapped_by: str = ""
    #: Whether the card itself enters the battlefield tapped (CR 614.1d: "This
    #: artifact enters tapped" — Worn Powerstone; ``reads.enters_tapped_itself``),
    #: so its own activated abilities wait a turn.
    enters_tapped: bool = False
    #: A land found tapped that the same use untaps with this many lands of yours, the
    #: land found among them (0: it asks something else, or nothing).
    untaps_with: int = 0
    #: Whether the link is on a face the card reaches only by transforming: a
    #: nonmodal double-faced card is cast with its front face up (CR 712.8)
    #: and enters with it up when put onto the battlefield otherwise (CR
    #: 712.11), and it transforms to its back (CR 712.2): Itlimoc, Cradle of
    #: the Sun, the back of Growing Rites of Itlimoc.
    back_face: bool = False
    #: Whether it is a trigger on the card itself leaving the battlefield
    #: (``reads.is_self_leaves_trigger``: "When this creature dies, create ten
    #: Treasure tokens" — Ancient Adamantoise), which goes off only once the
    #: card leaves.
    own_death: bool = False
    #: Whether it goes off as the card itself is cast ("When you cast this spell"):
    #: on every cast, so it is added to the card's other abilities
    #: (``impact.sum_key``; ``DeathLink.own_moment``).
    own_moment: bool = False
    #: Whether its ability works only from the graveyard
    #: (``deaths.event_facts``' ``graveyard``): counted once, on a permanent
    #: once the card leaves, as an ``own_death`` link.
    graveyard: bool = False
    #: Whether the card's controller chooses the object or player the mana
    #: lands on: a target player ("target player creates a Treasure token" —
    #: Prismari Command), the land an Aura enchants (Wild Growth's "its
    #: controller adds an additional {G}"). ``whose`` stays ``either``, since
    #: the choice can be another player; the mana number counts it as yours
    #: (Dan's decision, 2026-11-30: "where the card's controller chooses the
    #: object a benefit lands on, it is their own").
    chosen: bool = False
    #: What the trigger it comes by waits for, where an effect hands that trigger to a
    #: creature for one turn (``reads.its_own_event``): its end ("Until end of turn,
    #: target creature gains 'When this creature dies, … you create a Treasure token'" —
    #: Fake Your Own Death) or its combat damage to a player (Furnace Reins); ``""`` for
    #: any other (``mana_impact.comes_that_turn``).
    lent_waits: str = ""
    #: What a trigger's rate is read from where the rules give it, for the
    #: number (``links.mana_impact``): ``draws:opponents`` / ``draws:each`` /
    #: ``draws:you`` for a trigger on a player drawing a card (CR 504.1: the
    #: active player draws a card each draw step — Smothering Tithe watches
    #: each opponent's), ``enchanted`` for the land an Aura enchants being
    #: tapped for mana or holding the mana ability it grants (Wild Growth,
    #: Overgrowth: used each of your turns). ``""``: no such reading.
    rated_by: str = ""
    #: Whether the use waits on another player declining to pay ("that player
    #: may pay {2}. If the player doesn't, you create a Treasure token" —
    #: Smothering Tithe): an opponent's choice, which the number prices at the
    #: one condition value (``Board.conditional``) rather than counting once.
    #: The record's ``terms.decided`` (another player decides it), with
    #: ``legacy.MANA``'s departure L7h.
    opponent_pays: bool = False
    #: It happens only where that player pays an earlier instruction's "unless":
    #: what their choice leaves (``terms.paid_to_escape``).
    in_place: bool = False
    #: Whether its search is made a second time where a condition of its own holds after
    #: the first (:func:`_repeats_once`: Claim Jumper).
    again: bool = False
    #: The exclusive outcomes it sits in, outermost first
    #: (:class:`~links.outcomes.Branch`, the record's at its key, as a death
    #: link's: a die's row, a coin flip's win or loss, a mode chosen at
    #: random, an "instead" and what it replaces …). ``()`` for a link every
    #: use delivers. The mana number weighs the kinds of
    #: ``mana_impact.WEIGHED`` (``mana_impact.link_mana``,
    #: ``impact.outcomes_weighed``).
    branch: tuple[Branch, ...] = ()
    #: Which printed instruction of its ability it was read from (``terms.place_of``):
    #: two links of one ability with two instructions both happen in the one use (CR
    #: 608.2c), two of one instruction are two readings of it ("any target"). No fact
    #: two links are compared by.
    instruction: str = field(default="", compare=False)
    #: The instruction that names the object it acts on (``terms.acts_on``): its own, or
    #: an earlier one's ("that creature"), so two instructions on one creature are known
    #: from two on two.
    acts_on: str = field(default="", compare=False)
    #: Whether the ability that makes a token, or the spell that adds mana, does
    #: something else too (Reckless Lackey's "Draw a card and create a Treasure
    #: token", Narset's Rebuke's damage: :func:`_buys_more`): what the use asks buys
    #: both. ``False`` for every other kind.
    beside: bool = False
    #: Whether that other thing answers a permanent (Spiked Pit Trap's 5 damage to a
    #: creature), or is one more a number of its own counts (a card, a counter): what
    #: the use asks is its price, as a removal spell's is, and the token comes with it.
    beside_answer: bool = False
    #: The lands of yours the same use takes: its own ability's costs and its
    #: instructions (Harrow's additional cost, Dreamscape Artist's "Sacrifice a
    #: land", Springbloom Druid's "you may sacrifice a land. If you do, …": a
    #: choice taken with the search it buys). "Any number" is one. A loss on
    #: the card's entering, leaving or each turn is the card's
    #: (:func:`card_land_costs`), not a use's. Outside the terms record by
    #: design, and the OWNER of a land given up: the record holds the same
    #: land as a payment (``terms.Payment`` of ``what`` "land": Springbloom
    #: Druid's sacrifice as the trigger resolves, Harrow's additional cost,
    #: Knight of the Reliquary's activation cost), which no fact the record
    #: derives for a mana link reads as a cost (``legacy.MANA_DERIVED``; the
    #: "if you do" on it is a condition, ``terms.after_is_condition``). The
    #: mana number subtracts this and nothing else for the land; a table
    #: step that prices a land given up by its supply reads this or the
    #: record's payment, never both. An activation cost's land is also in
    #: ``spends``: the cap on uses by the lands a board holds, no second loss.
    lands_lost: float = 0.0
    #: Of ``lands_lost``, the lands the use asks to be untapped ("Sacrifice
    #: two untapped lands"): they give no mana the turn they go.
    lands_untapped: float = 0.0
    #: Whether phase writes the amount as an open count ("any number" —
    #: Fastbond; "search for any number of basic land cards" — Nissa,
    #: Worldwaker): an amount at or past ``reads.SEARCH_COUNT_CAP``, a bound
    #: no card prints. Such a link names no amount.
    open_count: bool = False
    #: Whether it is a {T} mana ability handed to a land (an Aura's "Enchanted
    #: land has '{T}: Add …'" — Abundant Growth; "Target land gains …" —
    #: Spara's Adjudicators): the land already taps for one mana of its own.
    on_land: bool = False
    #: The turns after the cast before the use can first come where the card's
    #: own step trigger counts counters up to a number it waits for ("put a
    #: night counter on this artifact. Then if it has eight or more …" —
    #: Replicating Ring: 8).
    delay: int = 0
    #: Whether the same ability sacrifices what it put onto the battlefield at
    #: the next end step (Will Riker, First in the Field): the lands are there
    #: for that turn only.
    temporary: bool = False
    #: For a step trigger, the step (phase's ``phase``: ``Upkeep``, ``Draw``,
    #: ``PreCombatMain``, ``BeginCombat``, ``End``), as a death link says it
    #: (``deaths.event_facts``): one that has passed by the time the card is
    #: cast waits for the next turn (``impact.use_turns``), on each player's
    #: step too, since the mana counted is the mana made on your own turn.
    step: str = ""
    #: Whether the trigger waits for a land of yours entering and nothing
    #: more (``deaths.watches_your_land_entering``: Lotus Cobra): it goes off
    #: at the measured land-drop rate (``impact.Board.land_drop``).
    landfall: bool = False
    #: ``deaths.DeathLink.ability``: which ability of the card it comes from.
    ability: str = ""
    #: ``deaths.DeathLink.rate_event``: a trigger on a creature of yours
    #: dying or leaving, at the measured rate.
    rate_event: str | Event = ""
    #: The unit it reads, where its ability key names several (a spell's paragraphs):
    #: what gates it is asked there (``gates.unit_of``).
    unit: str = ""
    #: Whether its cost discards another card with the card's own name
    #: (grandeur — Korlash, Heir to Blackblade), which a singleton deck cannot
    #: hold (CR 903.5b).
    needs_copy: bool = False
    #: Whether its controller may decline a use of the card's own trigger as
    #: it resolves: the record's "you may" of theirs, or an option of theirs
    #: priced as a cost (``terms.may_decline``), as ``legacy.MANA`` reads it
    #: (L10, L45): an optional
    #: trigger (CR 603.5: "Some triggered abilities' effects are optional
    #: (they contain 'may' …) … The choice is made when the ability
    #: resolves"), or an optional instruction of theirs at or before its mana
    #: instruction ("you may sacrifice another creature. If you do, add …" —
    #: Fire Lord Ozai). An activated
    #: ability is its controller's choice already (CR 117.1b: "A player may
    #: activate an activated ability any time they have priority"), read off
    #: its delivery.
    optional: bool = False
    #: For a ``token`` the card's own ability makes: whether the card's own
    #: text removes it when the card leaves the battlefield
    #: (:func:`_leaves_with_maker`: "When this creature leaves the
    #: battlefield, sacrifice a Powerstone" — Horned Stoneseeker), so it lasts
    #: no longer than the card.
    leaves_with_maker: bool = False
    #: The permanent tapped is a land the card's own line made a creature (earthbend):
    #: it taps only while that creature stands (``mana_impact.standing_land``).
    taps_made_land: bool = False
    #: "Activate only if this permanent is a creature", on a Vehicle: its crew number
    #: (CR 702.122a), as it is one on the turns it is crewed; 0 for any other.
    crewed_by: int = 0
    #: What its restricted mana may be spent on (``reads.mana_spend_alternatives``,
    #: CR 106.6), one entry an alternative: ``"spell:<type>"`` a spell type,
    #: ``"spell:"`` any spell, ``"ability"`` activating an ability, any other
    #: restriction its own key; a predefined token's from its rule (a Powerstone's
    #: artifact spell or ability, CR 111.10h). Empty for mana that can be spent on
    #: anything.
    spend_on: tuple[str, ...] = ()
    #: The same mana once more on each other player's turn, where the source untaps in
    #: that player's untap step (:func:`_untapped_by_others`).
    their_turn: bool = False
    #: A token's mana whose maker waits on the second of an event in a turn
    #: (``boosts.later_event_row``): the row of its counted rate, else ``""``.
    later_event: str = ""
    #: Its line's own count, on a board that reads them (``own_counts.on``).
    own_use: Use | None = None


def _restricted(node: TypedMirrorNode) -> str:
    """A ``Mana`` effect's spend restrictions (CR 106.6), joined by ``+``
    (``reads.mana_restriction_kinds``)."""
    return "+".join(mana_restriction_kinds(node))


def _lasts(tree: ConceptTree, node: object, trigger: object = None) -> str:
    """How long a ``Mana`` effect's mana stays: ``turn`` for an ``EndOfTurn``
    expiry ("Until end of turn, you don't lose this mana as steps and phases
    end" — Klauth, Unrivaled Ancient); ``combat`` for mana the trigger that
    delivers it adds in the combat phase (``reads.trigger_fires_in_combat``),
    which empties there (CR 106.4, CR 506.1: Radha, Heir to Keld's attack
    trigger; phase leaves "Until end of combat, you don't lose this mana" untyped:
    Avatar Roku, Firebender), unless a static of the card's own keeps unspent mana
    (``StepEndUnspentMana``: Fangorn, Tree Shepherd); else ``step`` (CR 106.4)."""
    if getattr(node, "expiry", None) == "EndOfTurn":
        return "turn"
    if trigger_fires_in_combat(trigger) and not tree.has_static_mode(
        "StepEndUnspentMana"
    ):
        return "combat"
    return "step"


def _colors(node: object) -> int | None:
    """How many colours a ``Mana`` effect's mana can be (any is 5, colorless
    0); ``None`` for mana that repeats what was tapped for (Mana Flare)."""
    if not isinstance(node, TypedMirrorNode) or (
        tag_of(getattr(node, "produced", None)) == "TriggerEventManaType"
    ):
        return None
    got = produced_colors(node)
    return 5 if got == "any" else len(got - {"C"})


def _on_opponents_turns(ability: object) -> bool:
    """Whether an ability may be activated only during an opponent's turn
    (an activation restriction ``RequiresCondition`` of ``IsOpponentsTurn``)."""
    return any(
        tag_of(cond) == "IsOpponentsTurn"
        for cond in activation_restriction_conditions(ability)
    )


class _Built(NamedTuple):
    """A link as one walk builds it, with where its derived facts are read
    (:class:`legacy.ManaRead`): the instruction it is built from (``None``
    for a keyword's own), the root the mana family's reading before slice 3
    read its conditions from, the activated ability whose restrictions that
    reading read on a ``Mana`` instruction, whether a grant with a
    condition of its own hands it out, and for a search, the put that
    decides where its land goes where that put's outcomes are the search's
    (:func:`_deciding_put`)."""

    link: ManaLink
    node: object
    root: object
    ability: object = None
    granting: bool = False
    decided_by: object = None


def _net(amount: int | None, mana_in: int | None) -> int | None:
    return None if amount is None or mana_in is None else amount - mana_in


@dataclass(frozen=True)
class _Way:
    """How the instructions being read are delivered."""

    delivery: str
    repeatable: bool
    #: The ability whose cost is paid each use (an activated ability's node, a
    #: granted activated ability's definition), else ``None``.
    ability: object = None
    #: The trigger whose event a "that player" names, when it is not the unit's.
    watch: object = None
    #: Whether the ability is a trigger on its holder's own leaving (a made
    #: token's "When Smaug dies, create … Treasure tokens").
    own_death: bool = False

    @property
    def cost(self) -> AbilityCost:
        """What the ability's cost asks each use (``reads.ability_cost``)."""
        return ability_cost(getattr(self.ability, "cost", None))


def _asked(tree: ConceptTree, way: _Way) -> int:
    """The mana one use asks before what it makes (:attr:`ManaLink.mana_in`):
    an activated ability's cost, or a spell's own mana value — casting it is
    the use, and it is gone after (CR 608.2n). A permanent's trigger or static
    asks nothing each time (casting the permanent is the deck's curve, not a
    use)."""
    if way.ability is not None:
        return way.cost.mana
    return tree.cmc if way.delivery == "spell" else 0


def transforms_itself(root: object) -> bool:
    """Whether an ability turns the card over (CR 701.27a: "turn it over so
    that its other face is up"): after it, that face's abilities are gone, so
    what it makes comes once (Treasure Map's three Treasures)."""
    return any(
        tag_of(node) == "Transform"
        and tag_of(getattr(node, "target", None)) == "SelfRef"
        for node in iter_typed_nodes(root)
    )


def _unit_way(tree: ConceptTree, unit: AbilityUnit) -> _Way:
    """A unit's delivery (a death link's, with a loyalty ability its own) and
    whether it repeats (``reads.unit_repeats``; an ability that transforms the
    card does not)."""
    delivery = unit_delivery(unit, tree)
    ability = unit.node if delivery == "activated" else None
    way = _Way(delivery, repeatable=False, ability=ability)
    if ability is not None and way.cost.loyalty:
        delivery = "loyalty"
    return _Way(
        delivery,
        repeatable=unit_repeats(unit, tree, attacks_again=True)
        and not transforms_itself(unit.node),
        ability=ability,
    )


def _mana_link(
    tree: ConceptTree,
    node: TypedMirrorNode,
    way: _Way,
    *,
    whose: str,
    trigger: object = None,
) -> ManaLink:
    """The link of one ``Mana`` effect, delivered ``way`` (by ``trigger``, the
    trigger definition that delivers it, how long its mana lasts: :func:`_lasts`);
    of a parked add the recovery stage marked (:func:`_parked_add`), the amount its
    clause states (counted where it states none), with no restriction, no colours
    and no length read (its "Spend this mana only …" rider is a clause of its own,
    and when it is added is its clause's: "at the beginning of your next main
    phase", Conduit of Storms)."""
    parked = _parked_add(tree, node)
    got = (
        produced_amount(node)
        if parked is None
        else ProducedAmount(amount=parked.amount, counted=parked.amount is None)
    )
    paid = way.cost
    mana_in = _asked(tree, way)
    return ManaLink(
        card=tree.name,
        kind="mana",
        rule=KINDS["mana"],
        whose=whose,
        amount=got.amount,
        counted=got.counted,
        mana_in=mana_in,
        net=_net(got.amount, mana_in),
        delivery=way.delivery,
        # A use that exiles or returns the card (Simian Spirit Guide, from your
        # hand) does not come again, as one that sacrifices it does not
        # (``reads.unit_repeats``).
        repeatable=way.repeatable and not paid.spends_itself,
        tap=paid.tap,
        spends_itself=paid.spends_itself,
        restricted="" if parked else _restricted(node),
        spend_on=() if parked else mana_spend_alternatives(node),
        lasts="step" if parked else _lasts(tree, node, trigger),
        colors=None if parked else _colors(node),
        verb="Unimplemented" if parked else "Mana",
        land_source=played_as_a_land(tree),
        creature=tree.is_type("Creature"),
        counts=""
        if parked
        else _produced_counts(getattr(node, "produced", None))
        or _own_power(tree, node),
        own_counter=not parked and _puts_first(tree, node),
    )


#: The colours among the permanents you have out: early on fewer than the deck's.
COLOURS_OUT = "colours:out"


def _puts_first(tree: ConceptTree, node: object) -> bool:
    """Whether the mana of ``node`` is the card's own power and its ability puts a
    +1/+1 counter on the card before it."""
    from mtg_utils._analysis.links import having, how_many
    from mtg_utils._analysis.links.nth_event import puts_its_own

    said = getattr(getattr(node, "produced", None), "count", None)
    if how_many.amount_key(said, (), "activated") != (having.OWN_POWER, 1):
        return False
    unit = next(
        (u for u in tree.units if any(one.node is node for one in u.effects)), None
    )
    first = unit is not None and unit.effects[0].node is not node
    return unit is not None and first and puts_its_own(unit, "P1P1")


def _own_power(tree: ConceptTree, node: object) -> str:
    """The floor a mana ability's amount has where it is the card's own power ("Add X
    mana of any one color, where X is Mona Lisa's power"): the printed one, on every use
    (what it gains later is unread: low), and the +1/+1 counter the same ability puts on
    it before (Molten-Core Maestro); ``""`` for any other amount, a power printed 0 or
    with a star."""
    from mtg_utils._analysis.links import having, how_many

    said = getattr(getattr(node, "produced", None), "count", None)
    if not isinstance(tree.power, int) or tree.power < 1:
        return ""
    if how_many.amount_key(said, (), "activated") != (having.OWN_POWER, 1):
        return ""
    return f"floor:{tree.power + _puts_first(tree, node)}"


def _produced_counts(produced: object) -> str:
    """:func:`_counts` of a ``Mana`` effect's produced amount, and the colours
    among your permanents ("For each color among permanents you control, add
    one mana of that color" — Bloom Tender: :data:`COLOURS_OUT`)."""
    if tag_of(produced) == "DistinctColorsAmongPermanents":
        return COLOURS_OUT
    return _counts(getattr(produced, "count", None))


#: The card types a count of opponents' permanents reads off the board
#: (``impact.Board.their_permanents``).
_BOARD_TYPES: frozenset[str] = frozenset(
    {"Artifact", "Enchantment", "Land", "Creature"}
)


def _for_each(root: object, node: object, link: ManaLink) -> ManaLink:
    """``link`` of an add its ability repeats for each of some objects ("For each
    artifact or creature card in target opponent's graveyard, add {C}" — Spoils of
    Evil): a counted amount. An add for each of what an earlier instruction did (a
    creature sacrificed this way, a card revealed) keeps the one it makes each time."""
    times = effect_wrapper_field(root, node, "repeat_for")
    if tag_of(getattr(times, "qty", None)) != "ObjectCount":
        return link
    return replace(link, amount=None, counted=True, net=None, counts=_counts(times))


def _counts(count: object, *, bare: bool = False, others: bool = False) -> str:
    """What a counted amount counts where a board carries it
    (:attr:`ManaLink.counts`): ``creatures`` for the creatures you control
    with nothing narrower named (``deaths.plain_creatures``; with ``others``,
    ``creatures:others`` where the filter leaves the card itself out, "for each
    other creature you control": the boost number's read, which counts one
    fewer; the mana, life and removal reads keep ``creatures``); ``theirs:`` and
    the card types joined by ``+`` for the permanents of those types your
    opponents control ("the number of artifacts and enchantments your
    opponents control" — Dockside Extortionist: ``theirs:Artifact+Enchantment``);
    ``tribe`` for the creatures of one creature type you control, or on the
    battlefield ("for each Elf you control" — Elvish Archdruid; "for each Elf
    on the battlefield" — Priest of Titania). Dan's decisions, 2026-11-30:
    "Measure what can be; half your creatures for a tribe". ``bare``: ``count``
    is the quantity itself, not a ``Ref`` to one (a cost static's
    ``dynamic_count``: a card's own cut "for each", ``cost_changes``)."""
    if bare:
        qty: object = count
    else:
        qty = getattr(count, "qty", None) if tag_of(count) == "Ref" else None
    other = _board_count(qty, others=others)
    if other:
        return other
    if tag_of(qty) != "ObjectCount":
        return ""
    filt = getattr(qty, "filter", None)
    if filter_controller(filt) == "You" and plain_creatures(filt):
        if others and "Another" in filter_predicates(filt):
            return "creatures:others"
        return "creatures"
    lands = _your_lands(filt)
    if lands:
        return lands
    arms = list_field(filt, "filters") if tag_of(filt) == "Or" else [filt]
    types: set[str] = set()
    for arm in arms:
        words = list_field(arm, "type_filters")
        if (
            tag_of(arm) != "Typed"
            or getattr(arm, "controller", None) != "Opponent"
            or list_field(arm, "properties")
            or not words
            or not all(isinstance(w, str) and w in _BOARD_TYPES for w in words)
        ):
            types = set()
            break
        types.update(w for w in words if isinstance(w, str))
    if types:
        return "theirs:" + "+".join(sorted(types))
    words = list_field(filt, "type_filters")
    subtypes = [w for w in words if isinstance(w, MirrorVariant) and w.key == "Subtype"]
    if (
        tag_of(filt) == "Typed"
        and getattr(filt, "controller", None) in (None, "You")
        and not list_field(filt, "properties")
        and len(subtypes) == 1
        and str(subtypes[0].inner).lower() in CREATURE_TYPES
        and all(w in subtypes or w == "Creature" for w in words)
    ):
        return "tribe"
    return ""


def _board_count(qty: object, *, others: bool = False) -> str:
    """A count the board carries by turn other than an object count (Dan's
    decision, 2026-11-30: "counts the board did not carry"): the cards in an
    opponent's hand (``their_hand``: "Add {R} for each card in target
    opponent's hand" — Jeska's Will), the greatest power among your
    creatures or among all creatures (``power:yours`` / ``power:all``:
    Selvala, Heart of the Wilds), your devotion to a colour (``devotion``:
    Nykthos, Shrine to Nyx; a stated proxy, ``impact.Board.devotion``); the
    basic land types among your lands (domain: ``how_many.BASIC_TYPES``, counted); the
    colours of mana spent to cast the card (converge) as ``colours``, the colours
    among your permanents (stated: the deck's colours, else the card's)."""
    tag = tag_of(qty)
    if tag == "TargetZoneCardCount" and getattr(qty, "zone", None) == "Hand":
        return "their_hand"
    if tag == "Devotion":
        return "devotion"
    if tag == "BasicLandTypeCount":
        # domain: the basic land types among your lands (Planar Despair)
        from mtg_utils._analysis.links.how_many import key_of

        return key_of(qty)
    if (
        tag == "ManaSpentToCast"
        and tag_of(getattr(qty, "metric", None)) == "DistinctColors"
    ):
        # converge: the colours of mana spent to cast it (Radiant Flames),
        # read as the colours among your permanents (stated)
        return "colours"
    if (
        tag == "PropertyAggregate"
        and getattr(qty, "function", None) == "Max"
        and getattr(qty, "property", None) == "Power"
    ):
        filt = getattr(getattr(qty, "source", None), "filter", None)
        told = [tag_of(one) for one in list_field(filt, "properties")]
        beside = others and told == ["Another"]
        if tag_of(filt) == "Typed" and (beside or not told):
            words = list_field(filt, "type_filters")
            if all(w == "Creature" for w in words):
                whose = filter_controller(filt)
                if beside:
                    return "power:others" if whose == "You" else ""
                return {"You": "power:yours", None: "power:all"}.get(whose, "")
    return ""


#: The basic land types (CR 205.3i), the lands a count of one of them reads
#: off the board by the colour's share of the deck.
_BASIC_TYPES: frozenset[str] = frozenset(
    {"plains", "island", "swamp", "mountain", "forest"}
)


def _your_lands(filt: object) -> str:
    """A count of your lands (``lands``) or of your lands of one basic land
    type ("for each Swamp you control" — Cabal Coffers: ``basic:Swamp``)."""
    if tag_of(filt) != "Typed" or filter_controller(filt) != "You":
        return ""
    if list_field(filt, "properties"):
        return ""
    words = list_field(filt, "type_filters")
    if words == ["Land"]:
        return "lands"
    basics = [
        w
        for w in words
        if isinstance(w, MirrorVariant)
        and w.key == "Subtype"
        and str(w.inner).lower() in _BASIC_TYPES
    ]
    if len(basics) == 1 and all(w in basics or w == "Land" for w in words):
        return f"basic:{str(basics[0].inner).capitalize()}"
    return ""


#: The side of each player a parked add's subject names
#: (``parked_marks.ManaAdder``), in ``reads.token_creator_side``'s words;
#: "its controller" is read apart (:func:`_recipient`).
_PARKED_ADDERS: dict[str, str] = {
    "you": "you",
    "chosen": "chosen",
    "each": "each",
    "opponents": "opponents",
}


def _recipient(
    tree: ConceptTree, unit: AbilityUnit, node: object, watch: object = None
) -> tuple[str, bool]:
    """``(whose, chosen)`` of the pool a ``Mana`` effect adds to. Under a
    wrapper naming every player or the opponents (:data:`_NAMED_ACTORS`:
    "Each player adds {R}{R}{R}" — Rafi, Retro Racer), the shared read of the
    instruction's player (:func:`_player_whose`); else
    ``reads.mana_recipient_side``, an Aura's "its controller" the enchanted
    object's (Wild Growth). ``chosen`` (:attr:`ManaLink.chosen`) where the
    card's controller picks it: a target player, or the controller of the
    land an Aura with no side in its enchant restriction enchants. A parked
    add the recovery stage marked is its clause's subject's
    (``ConceptNode.parked_mana``'s ``who``: "each player adds" every
    player's, "an opponent adds" theirs),
    "its controller" read as a typed ``ParentTargetController`` is
    (``reads.object_controller_side``)."""
    parked = _parked_add(tree, node)
    aura = "Aura" in tree.card_subtypes
    enchant = tree.card_enchant_filter if aura else None
    if parked is not None:
        if parked.who == "its controller":
            side = object_controller_side(unit, enchant=enchant)
            return _WHOSE[side], side == "chosen" or (aura and side == "any")
        side = _PARKED_ADDERS[parked.who]
        return _WHOSE[side], side == "chosen"
    if effect_owner_player_scope(unit.node, node) in _NAMED_ACTORS:
        slot = getattr(getattr(node, "target", None), "recipient", None)
        return _player_whose(tree, unit, unit.node, node, slot)
    side = mana_recipient_side(unit, node, watch=watch, enchant=enchant)
    return _WHOSE[side], side == "chosen" or (aura and side == "any")


def _enchanted(tree: ConceptTree, holder: object) -> bool:
    """Whether ``holder`` is the permanent the card, an Aura, enchants
    (``AttachedTo`` / an ``EnchantedBy`` filter)."""
    return "Aura" in tree.card_subtypes and (
        tag_of(holder) == "AttachedTo" or "EnchantedBy" in filter_predicates(holder)
    )


def _under(nodes: list[TypedMirrorNode]) -> dict[int, TypedMirrorNode]:
    """id -> the node of ``nodes`` it sits under, for every typed node below
    one of them."""
    out: dict[int, TypedMirrorNode] = {}
    for top in nodes:
        for node in iter_typed_nodes(top):
            if node is not top:
                out.setdefault(id(node), top)
    return out


def _produces(tree: ConceptTree, node: object) -> bool:
    """A ``Mana`` effect that adds mana (the tag also spells mana costs), or a
    parked add the recovery stage marked (:func:`_parked_add`)."""
    produced = getattr(node, "produced", MISSING)
    if tag_of(node) == "Mana":
        return produced is not MISSING and produced is not None
    return _parked_add(tree, node) is not None


def _parked_add(tree: ConceptTree, node: object) -> ParkedMana | None:
    """What a parked add of mana phase has no typed form for adds and who adds
    it: the recovery stage's mark on the node's concept
    (``ConceptNode.parked_mana``, ``recovery.mark_parked_adds``: "Add one mana
    of any type that land could produce" — Benthic Explorers; CR 106.3), in
    the unit's own chain or a granted body's; ``None`` for any other node."""
    if tag_of(node) != "Unimplemented":
        return None
    return memo_on(tree, "_xw_mana_parked_adds", _parked_adds).get(id(node))


def _parked_adds(tree: ConceptTree) -> dict[int, ParkedMana]:
    return {
        id(c.node): c.parked_mana
        for unit in tree.units
        for c in (*unit.effects, *iter_nested_granted_effect_concepts(unit.node))
        if c.parked_mana is not None
    }


def _granted(
    node: object, way: _Way, *, lasting: bool
) -> Iterator[tuple[TypedMirrorNode, _Way, TypedMirrorNode | None]]:
    """Each ability handed out under ``node`` (``reads.iter_nested_granted_bodies``):
    ``(body, way, trigger)`` — a granted ability's definition, or a granted
    trigger's (or an emblem's) body with the trigger it rides. An activated
    one goes off each time it is activated while the grant lasts; a triggered
    one each time its event happens, unless it is its holder's own leaving
    (``reads.SELF_LEAVE_EVENTS``); either only as often as a one-shot grant is
    made when that grant ends this turn. A whole static handed out is not a
    body of its own: the abilities it grants are walked."""
    for kind, body in iter_nested_granted_bodies(node):
        if kind == "trigger":
            execute = getattr(body, "execute", None)
            if not isinstance(execute, TypedMirrorNode):
                continue
            own_leaving = tag_of(getattr(body, "valid_card", None)) == "SelfRef" and (
                trigger_def_event(body) in SELF_LEAVE_EVENTS
            )
            again = way.repeatable if not lasting else not own_leaving
            yield (
                execute,
                _Way("granted:triggered", repeatable=again, own_death=own_leaving),
                body,
            )
            continue
        if getattr(body, "mode", MISSING) not in (MISSING, None):
            continue  # a static def (``GrantStaticAbility``): its grants follow
        kind_name = getattr(body, "kind", None)
        activated = kind_name in (None, MISSING, "Activated")
        again = way.repeatable if not lasting else True
        yield (
            body,
            _Way(
                f"granted:{'activated' if activated else str(kind_name).lower()}",
                repeatable=again,
                ability=body if activated else None,
            ),
            None,
        )


def _holder_whose(
    tree: ConceptTree, unit: AbilityUnit, holder: object, *, lasting: bool = True
) -> str:
    """Whose the object a granted ability sits on is: the card itself is
    yours; an Equipment's creature is yours and an Aura's is its enchant
    filter's side (``deaths.host_side``); a filter names its side; an "it"
    the chain's first target's (a target with no side can be anyone's),
    except where the same chain gains you control of that target for as long
    as the grant lasts (``reads.control_of_its_target``; ``lasting`` is a
    grant past this turn): then it is yours, and so is what its granted
    trigger makes (CR 603.3a: a triggered ability is controlled by the
    player who controlled its source when it triggered; CR 111.2: who
    creates a token owns it) — Furnace Reins, Grilka, Widowed Warrior."""
    tag = tag_of(holder)
    if tag == "SelfRef" or holder is None:
        return "yours"
    host = host_side(tree, holder)
    if host is not None:
        return host
    if _enchanted(tree, holder):
        # the permanent an Aura with no side in its enchant restriction
        # enchants: its controller can be anyone (``ManaLink.chosen`` says the
        # card's controller picks it)
        return "either"
    if tag in ("Typed", "Or", "And"):
        # a filter naming no controller is every player's ("All lands have
        # '{T}: Add one mana of any color'" — Toxicrene)
        side = filter_controller_side(holder)
        return "each" if side is None else _WHOSE.get(side, "either")
    control = control_of_its_target(unit) if tag == "ParentTarget" else None
    if control == "" or (control == "UntilEndOfTurn" and not lasting):
        return "yours"
    return _named_target_whose(unit)


def _token_links(
    tree: ConceptTree,
    unit: AbilityUnit,
    token: TypedMirrorNode,
    way: _Way,
    *,
    root: object,
    outer: str | None = None,
) -> Iterator[_Built]:
    """The link of a token a unit makes, when it makes mana or a land (a
    predefined mana token, :data:`MANA_TOKENS`, or a token whose own
    definition has a mana ability — Kozilek's Predator's Eldrazi Spawn), and
    the links of tokens its own abilities make (Fable of the Mirror-Breaker's
    Goblin Shaman makes a Treasure as it attacks). ``outer`` is whose the
    token making this one is. Its ``mana_in`` is what making it asks
    (:func:`_asked`: Big Score's four) plus each token's own activation."""
    name = str(getattr(token, "name", "") or "")
    types = list_field(token, "types")
    known = MANA_TOKENS.get(name) or next(
        (MANA_TOKENS[t] for t in types if t in MANA_TOKENS), None
    )
    own_mana: tuple[TypedMirrorNode, _Way] | None = None
    nested: list[tuple[TypedMirrorNode, _Way]] = []
    for sdef in list_field(token, "static_abilities"):
        for body, body_way, _trigger in _granted(sdef, way, lasting=True):
            inner = [n for n in iter_typed_nodes(body) if tag_of(n) == "Token"]
            below = _under(inner)  # what the tokens it makes have, not its own
            for node in iter_typed_nodes(body):
                if id(node) in below:
                    continue
                if own_mana is None and _produces(tree, node):
                    own_mana = (node, body_way)
                elif tag_of(node) == "Token":
                    nested.append(
                        (
                            node,
                            _Way(
                                "granted:token",
                                repeatable=body_way.repeatable,
                                own_death=body_way.own_death,
                            ),
                        )
                    )
    actor = effect_owner_player_scope(root, token)
    if actor in _OPPONENT_MAKERS:
        whose, chosen = "theirs", False
    elif actor in _NAMED_ACTORS:
        # the player the wrapper names, by the shared read of the
        # instruction's player: "each player creates a Treasure" (Marching
        # Duodrone), "each opponent may create a Treasure token" (Tempting
        # Contract: theirs); "target opponent may have you create" is phase's
        # ``OriginalController`` under the opponent (``misparsed_shapes``):
        # yours, the opponent deciding
        whose, chosen = _player_whose(
            tree, unit, root, token, getattr(token, "owner", None)
        )
    else:
        side = token_creator_side(unit, token)
        whose, chosen = _WHOSE[side], side == "chosen"
    if outer is not None and whose == "yours":
        whose = outer
    count = getattr(token, "count", None)
    made = getattr(count, "value", None) if tag_of(count) == "Fixed" else None
    if known is not None or own_mana is not None:
        if known is not None:
            per, per_in, tap, spends = (
                known.amount,
                known.mana_in,
                known.tap,
                known.spends_itself,
            )
            colors: int | None = known.colors
            restricted, rule = known.restricted, f"{known.rule} + 111.2"
            spend_on = known.spend_on
            counted = made is None
        else:
            # the token's own mana ability (``known`` is None, so it has one)
            node, body_way = cast("tuple[TypedMirrorNode, _Way]", own_mana)
            got = produced_amount(node)
            paid = body_way.cost
            per, per_in, tap, spends = (
                got.amount,
                paid.mana,
                paid.tap,
                paid.spends_itself,
            )
            colors, restricted = _colors(node), _restricted(node)
            spend_on = mana_spend_alternatives(node)
            rule = "CR 111.2 + 106.3"
            counted = made is None or got.counted
        link = _token_link(
            tree,
            way,
            per=per,
            per_in=per_in,
            made=made,
            tap=tap,
            spends=spends,
            colors=colors,
            restricted=restricted,
            spend_on=spend_on,
            rule=rule,
            counted=counted,
            lander=known is not None and known.makes == "land",
            whose=whose,
            chosen=chosen,
            verb=name or "Token",
            types=types,
            tapped=getattr(token, "tapped", False) is True,
            counts="" if made is not None else _counts(count),
        )
        if way.delivery.startswith("triggered"):
            row = boosts.later_event_row(tree, unit)
            link = replace(link, later_event="" if row == boosts.NO_ROW else row)
        yield _Built(link, token, root)
    for inner_token, inner_way in nested:
        yield from _token_links(
            tree, unit, inner_token, inner_way, root=root, outer=whose
        )


def _token_link(
    tree: ConceptTree,
    way: _Way,
    *,
    per: int | None,
    per_in: int | None,
    made: object,
    tap: bool,
    spends: bool,
    colors: int | None,
    restricted: str,
    rule: str,
    spend_on: tuple[str, ...] = (),
    counted: bool,
    lander: bool,
    whose: str,
    chosen: bool,
    verb: str,
    types: list[str],
    tapped: bool,
    counts: str,
) -> ManaLink:
    """The link of ``made`` tokens (an ``int``, else a count) that each make
    ``per`` mana and ask ``per_in`` mana of their own, delivered ``way``."""
    many = isinstance(made, int)
    amount = per * made if per is not None and many else None
    # a token that asks nothing asks nothing however many are made
    tokens_in = (
        per_in * made if per_in is not None and many else (0 if per_in == 0 else None)
    )
    mana_in = None if tokens_in is None else _asked(tree, way) + tokens_in
    return ManaLink(
        card=tree.name,
        kind="token",
        rule=rule,
        whose=whose,
        amount=amount,
        counted=counted,
        mana_in=mana_in,
        net=None if lander else _net(amount, mana_in),
        delivery=way.delivery,
        repeatable=way.repeatable and not way.cost.spends_itself,
        tap=tap,
        spends_itself=spends,
        restricted=restricted,
        spend_on=spend_on,
        lasts="" if lander else "step",
        colors=colors,
        verb=verb,
        from_zone="Library" if lander else "",
        tapped=tapped,
        basic=lander,
        land_source=played_as_a_land(tree),
        creature="Creature" in types,
        counts=counts,
        chosen=chosen,
        own_death=way.own_death,
        leaves_with_maker=not way.delivery.startswith("granted:")
        and _leaves_with_maker(tree, types),
    )


def _parked_token_link(
    tree: ConceptTree, cnode: ConceptNode, way: _Way
) -> ManaLink | None:
    """The link of a mana token (:data:`MANA_TOKENS`) a clause phase parks
    makes: the recovery stage's ``make_token`` reading names the token's type
    ("create a tapped Powerstone token" — Visions of Phyrexia; "create a
    Treasure token for each creature that crewed it this turn" — Luxurious
    Locomotive), and how many the recovery stage's mark says
    (``ConceptNode.parked_tokens``, ``recovery.mark_parked_adds``). Another
    player's where the recovered clause is another player's to perform
    (``recovery.is_theirs``: "each opponent who voted for a choice you voted
    for creates a Treasure token" — Erestor of the Council; CR 111.2)."""
    read = cnode.parked_tokens
    name = next((t for t in cnode.reading if t in MANA_TOKENS), None)
    if read is None or name is None:
        return None
    known = MANA_TOKENS[name]
    return _token_link(
        tree,
        way,
        per=known.amount,
        per_in=known.mana_in,
        made=read.count,
        tap=known.tap,
        spends=known.spends_itself,
        colors=known.colors,
        restricted=known.restricted,
        spend_on=known.spend_on,
        rule=f"{known.rule} + 111.2",
        counted=read.count is None,
        lander=known.makes == "land",
        whose="theirs" if is_theirs(cnode) else "yours",
        chosen=False,
        verb=name,
        types=[name],
        tapped=read.tapped,
        counts="",
    )


def _leaves_with_maker(tree: ConceptTree, types: list[str]) -> bool:
    """Whether the card's own text removes a token of ``types`` (its card
    types and subtypes, as phase lists them) when the card leaves the
    battlefield (:attr:`ManaLink.leaves_with_maker`): a leave link
    (``deaths.leave_links``, the shared walk) of a trigger on the card's own
    leaving, of a permanent of yours, as an effect that does not bring it
    back, whose types and narrowing the token meets ("When this creature
    leaves the battlefield, sacrifice a Powerstone" — Horned Stoneseeker:
    ``Artifact``, ``Subtype:Powerstone``). A link of no known type (an "it"
    the tree can't type) or with any other narrowing is not read as the
    token; a subtype is matched as one exact word of the token's (unlike
    ``deaths._card_meets``, which reads a card's tree and ``A|B``
    alternatives)."""
    held = set(types)

    def meets(narrowing: str) -> bool:
        kind, _, value = narrowing.partition(":")
        return narrowing == "Token" or (kind == "Subtype" and value in held)

    return any(
        link.own_death
        and link.whose == "yours"
        and link.role == "effect"
        and not link.back
        and link.types
        and set(link.types) <= held
        and all(meets(n) for n in link.narrowed)
        for link in leave_links(tree)
    )


def _gift_link(tree: ConceptTree, node: object, way: _Way) -> ManaLink | None:
    """A gift of a Treasure (CR 702.174h: "The chosen player creates a Treasure
    token"), which goes to an opponent (702.174a: "you may choose an
    opponent") only if the gift is promised."""
    if tag_of(getattr(node, "kind", None)) != "Treasure":
        return None
    treasure = MANA_TOKENS["Treasure"]
    mana_in = _asked(tree, way)
    return ManaLink(
        card=tree.name,
        kind="token",
        rule=f"CR 702.174h + {treasure.rule.removeprefix('CR ')}",
        whose="theirs",
        amount=treasure.amount,
        counted=False,
        mana_in=mana_in,
        net=treasure.amount - mana_in,
        delivery=way.delivery,
        repeatable=way.repeatable,
        tap=True,
        spends_itself=True,
        restricted="",
        lasts="step",
        colors=treasure.colors,
        verb="GiftDelivery",
    )


def _land_put_whose(
    tree: ConceptTree,
    unit: AbilityUnit,
    root: object,
    node: TypedMirrorNode,
    filt: object,
) -> str:
    """Whose battlefield a put land enters: ``enters_under`` you, the player
    the wrapper names (:func:`_player_whose`: "Each player may put a land card
    from their hand onto the battlefield" — Kynaios and Tiro of Meletis), or
    the moved card's controller filter. The ability's controller by
    default."""
    if _enters_under_you(node):
        return "yours"
    if effect_owner_player_scope(root, node) not in YOUR_ACTORS:
        return _player_whose(tree, unit, root, node, None)[0]
    side = filter_controller_side(filt)
    if side == "opponents":
        return "theirs"
    owners = [
        getattr(prop, "controller", None)
        for prop in list_field(filt, "properties")
        if tag_of(prop) == "Owned"
    ]
    if "ScopedPlayer" in owners:
        return "each"
    return "yours"


def _gives_the_x(ability: object) -> bool:
    """Whether the ability makes as many as the X its cost names, neither more nor a
    multiple of it."""
    counted = [
        getattr(made, "qty", None)
        for node in iter_typed_nodes(getattr(ability, "effect", None))
        if tag_of(made := getattr(node, "count", None)) == "Ref"
    ]
    return bool(counted) and all(
        tag_of(qty) == "Variable" and getattr(qty, "name", None) == "X"
        for qty in counted
    )


def _land_link(
    tree: ConceptTree,
    way: _Way,
    *,
    rule: str,
    whose: str,
    amount: int | None,
    counted: bool,
    verb: str,
    from_zone: str,
    tapped: bool,
    basic: bool,
    colors: int | None = None,
    chosen: bool = False,
) -> ManaLink:
    """A ``land`` link: lands put onto a battlefield (CR 305.4). A count phase
    leaves open ("put any number of land cards from among them" — Choco,
    Seeker of Paradise: u32's largest value) names no amount."""
    if amount is not None and amount >= _UNBOUNDED_COUNT:
        amount, counted = None, True
    paid = way.cost
    return ManaLink(
        card=tree.name,
        kind="land",
        rule=rule,
        whose=whose,
        amount=amount,
        counted=counted,
        mana_in=_asked(tree, way),
        net=None,
        delivery=way.delivery,
        repeatable=way.repeatable and not paid.spends_itself,
        tap=paid.tap,
        spends_itself=paid.spends_itself,
        restricted="",
        lasts="",
        colors=colors,
        chosen=chosen,
        verb=verb,
        from_zone=from_zone,
        tapped=tapped,
        basic=basic,
        land_source=played_as_a_land(tree),
        creature=tree.is_type("Creature"),
    )


def _land_put(
    tree: ConceptTree,
    unit: AbilityUnit,
    node: TypedMirrorNode,
    way: _Way,
    *,
    root: object,
    searched: bool,
) -> ManaLink | None:
    """The link of a land card put onto the battlefield from a zone (CR 305.4):
    from your hand (Burgeoning), your graveyard (Splendid Reclamation), the
    top of your library without a search (Shigeki, Jukai Visionary), exile,
    or from among cards an earlier instruction set aside (a die roll's result
    on Journey to the Lost City: ``TrackedSetFiltered`` with a land filter).
    A search's own landing is the search's link (``searched``)."""
    tag = tag_of(node)
    if getattr(node, "destination", None) != "Battlefield":
        return None
    filt = getattr(node, "filter" if tag == "Dig" else "target", None)
    if tag_of(filt) == "TrackedSetFiltered":
        filt = getattr(filt, "filter", None)
    if tag == "ChangeZone" and tag_of(filt) == "ParentTarget" and not searched:
        return _milled_lands(tree, unit, node) or _looked_at_land(
            tree, unit, node, way, root=root
        )
    if tag == "ChangeZone" and tag_of(filt) == "LastZoneChanged" and not searched:
        return _discarded_land(tree, node, way, root=root)
    beside = _land_beside(root, node, filt)
    filt = beside or filt
    if set(filter_core_types(filt)) != {"Land"}:
        return None
    origin = "Library" if tag == "Dig" else getattr(node, "origin", None)
    if origin == "Battlefield" or (origin == "Library" and searched):
        return None
    if tag == "ChangeZone":
        amount: int | None = 1
    elif tag == "Dig":
        keep = getattr(node, "keep_count", None)
        amount = keep if isinstance(keep, int) else None
        if tag_of(getattr(node, "constraint", None)) == _ONE_OF_EACH:
            amount = 1
    else:
        amount = None  # every land card the zone holds
    every = tag == "ChangeZoneAll" and origin == "Graveyard"
    extra = set(filter_predicates(filt)) - {"InZone"}
    link = _land_link(
        tree,
        way,
        rule=KINDS["land"],
        whose=_land_put_whose(tree, unit, root, node, filt),
        amount=amount,
        counted=amount is None,
        verb=tag or "",
        from_zone=origin if isinstance(origin, str) else "",
        tapped=getattr(node, "enter_tapped", False) is True,
        basic="HasSupertype" in filter_predicates(filt),
    )
    if every and link.whose == "yours" and not extra:
        link = replace(link, counts=YOUR_BURIED_LANDS)
    if theirs := land_of_their_discards(unit, node):
        link = replace(link, discarded=theirs)
    return replace(link, dug=_dug(unit, node)) if origin == "Graveyard" else link


def land_of_their_discards(unit: AbilityUnit, node: object) -> int:
    """:attr:`ManaLink.discarded`: the cards another player discards by ``unit``, where
    ``node`` puts a land card of them onto the battlefield; 0 for anything else, a count
    nobody printed and cards of your own hand among it."""
    target = getattr(node, "target", None)
    if (
        getattr(target, "caused_by", None) != "Discarded"
        or getattr(node, "destination", None) != "Battlefield"
        or filter_core_types(getattr(target, "filter", None)) != ("Land",)
    ):
        return 0
    given = [one.node for one in unit.effects if tag_of(one.node) == "Discard"]
    if any(tag_of(getattr(one, "target", None)) == "Controller" for one in given):
        return 0
    return sum(fixed_count(getattr(one, "count", None)) or 0 for one in given)


#: A look that keeps one card for each of its filters ("a creature card and/or a land
#: card from among them").
_ONE_OF_EACH = "MatchEachFilter"


def _land_beside(root: object, node: object, filt: object) -> object | None:
    """The land arm of what a put names beside cards of other types, where it can take
    both: one of each (Ojer Kaslem, Deepest Growth), or any number of them (Xenagos, the
    Reveler). A put of one card takes the better of the two, and no land beside it."""
    if tag_of(filt) != "Or":
        return None
    if tag_of(node) == "Dig":
        keep = getattr(node, "keep_count", None)
        both = isinstance(keep, int) and keep > 1
    else:
        bound = effect_wrapper_field(root, node, "multi_target")
        both = bound is not None and getattr(bound, "max", None) in (None, MISSING)
    lands = (
        arm
        for arm in list_field(filt, "filters")
        if set(filter_core_types(arm)) == {"Land"}
    )
    return next(lands, None) if both else None


#: "All land cards from your graveyard": a key of ``how_many``.
YOUR_BURIED_LANDS = "graveyard:yours:land"


def _dug(unit: AbilityUnit, node: object) -> int:
    """The cards the instructions before ``node`` in its ability put into your graveyard
    or may (mill, CR 701.17a; surveil, CR 701.25a)."""
    dug = 0
    for effect in unit.effects:
        if effect.node is node:
            break
        if tag_of(effect.node) in ("Mill", "Surveil"):
            count = getattr(getattr(effect.node, "count", None), "value", None)
            dug += count if isinstance(count, int) else 1
    return dug


#: The instructions that look at cards of a library and move none.
_LOOKS: frozenset[str] = frozenset({"Dig", "RevealTop"})


def _looked_at_land(
    tree: ConceptTree,
    unit: AbilityUnit,
    node: TypedMirrorNode,
    way: _Way,
    *,
    root: object,
) -> ManaLink | None:
    """The link of the card just looked at off a library, put onto the battlefield if
    it is a land card (Coiling Oracle, Mobile Homestead: CR 305.4)."""
    if revealed_card_types(effect_owner_condition(root, node)) != ("Land",):
        return None
    look = next((c.node for c in unit.effects if tag_of(c.node) in _LOOKS), None)
    if look is None:
        return None
    whose, chosen = _player_whose(
        tree, unit, unit.node, look, getattr(look, "player", None)
    )
    link = _land_link(
        tree,
        way,
        rule=KINDS["land"],
        whose="yours" if _enters_under_you(node) else whose,
        chosen=chosen,
        amount=1,
        counted=False,
        verb="ChangeZone",
        from_zone="Library",
        tapped=getattr(node, "enter_tapped", False) is True,
        basic=False,
    )
    return replace(link, if_it_is_one=True)


def _discarded_land(
    tree: ConceptTree, node: TypedMirrorNode, way: _Way, *, root: object
) -> ManaLink | None:
    """The link of "draw a card, then discard a card. If you discard a land card this
    way, put it from your graveyard onto the battlefield tapped" (Silvan Reveler): the
    kind stands on the condition, and its player picks the card."""
    if not moved_a_land(root, node):
        return None
    return _land_link(
        tree,
        way,
        rule=KINDS["land"],
        whose="yours",
        amount=1,
        counted=False,
        verb="ChangeZone",
        from_zone="Graveyard",
        tapped=getattr(node, "enter_tapped", False) is True,
        basic=False,
    )


def _milled_lands(
    tree: ConceptTree, unit: AbilityUnit, node: TypedMirrorNode
) -> ManaLink | None:
    """The link of "whenever one or more land cards are put into your graveyard from
    your library, put them onto the battlefield" (Hedge Shredder): read at the card's
    own mill (its delivery, a land a card as often as a library's top is one). LOW:
    another card's mills are unread."""
    trigger = unit.node
    if (
        getattr(trigger, "origin", None) != "Library"
        or getattr(trigger, "destination", None) != "Graveyard"
        or set(filter_core_types(getattr(trigger, "valid_card", None))) - {"Card"}
        != {"Land"}
    ):
        return None
    for one in tree.units:
        for effect in one.effects:
            count = getattr(getattr(effect.node, "count", None), "value", None)
            if tag_of(effect.node) != "Mill" or not isinstance(count, int):
                continue
            link = _land_link(
                tree,
                _unit_way(tree, one),
                rule=KINDS["land"],
                whose="yours",
                amount=count,
                counted=False,
                verb="ChangeZone",
                from_zone="Library",
                tapped=getattr(node, "enter_tapped", False) is True,
                basic=False,
            )
            return replace(link, if_it_is_one=True)
    return None


def _revealed_land(
    tree: ConceptTree, unit: AbilityUnit, node: TypedMirrorNode, way: _Way
) -> ManaLink | None:
    """The link of "reveal cards from the top of your library until you reveal
    a land card. Put that card onto the battlefield" (Clifftop Lookout): phase's
    ``RevealUntil`` kept onto the battlefield with a land filter (CR 305.4),
    the revealer's (:func:`_player_whose` of its ``player``) unless it enters
    under your control."""
    filt = getattr(node, "filter", None)
    if getattr(node, "kept_destination", None) != "Battlefield" or set(
        filter_core_types(filt)
    ) != {"Land"}:
        return None
    count = getattr(node, "count", None)
    amount = getattr(count, "value", None) if tag_of(count) == "Fixed" else None
    if _enters_under_you(node):
        # "target opponent reveals cards … Put that card onto the battlefield
        # tapped under your control" (Sméagol, Helpful Guide)
        whose, chosen = "yours", False
    else:
        whose, chosen = _player_whose(
            tree, unit, unit.node, node, getattr(node, "player", None)
        )
    return _land_link(
        tree,
        way,
        rule=KINDS["land"],
        whose=whose,
        chosen=chosen,
        amount=amount if isinstance(amount, int) else None,
        counted=not isinstance(amount, int),
        verb="RevealUntil",
        from_zone="Library",
        tapped=getattr(node, "enter_tapped", False) is True,
        basic="HasSupertype" in filter_predicates(filt),
    )


def _land_colors(colors: object) -> int:
    """How many colours a found land can make (``reads.land_search_colors``):
    any land or any basic is 5, else the basic types' colours."""
    if isinstance(colors, str):
        return 5
    return len(colors) if isinstance(colors, frozenset) else 0


def _searcher_whose(
    tree: ConceptTree, unit: AbilityUnit, node: object
) -> tuple[str, bool]:
    """``(whose, chosen)`` of the player a ``SearchLibrary`` is made by, who
    puts the land found onto their own battlefield (CR 110.2: a permanent's
    controller is "the player under whose control it entered the
    battlefield"): :func:`_player_whose` of its ``target_player``."""
    return _player_whose(
        tree, unit, unit.node, node, getattr(node, "target_player", None)
    )


def _search_link(tree: ConceptTree, unit: AbilityUnit, way: _Way) -> _Built | None:
    """The link of a unit's search of a library that puts a land onto the
    battlefield (CR 701.23a + 305.4; ``reads.unit_land_search``): Cultivate's
    one land tapped, Nature's Lore's untapped Forest, Harrow's two, Scapeshift's
    "that many" (counted). Whose by its searcher (:func:`_searcher_whose`:
    "The first player may search their library" at each player's upkeep —
    Oath of Lieges — is each player's on their own upkeep; "Each player
    searches" — Field of Ruin — every player's). A landcycling search ends in
    your hand and makes no link."""
    search = unit_land_search(unit)
    if search is None or not search.to_battlefield or search.cycling:
        return None
    node = next(
        (c.node for c in unit.effects if tag_of(c.node) == "SearchLibrary"), None
    )
    amount = None if search.counted else search.count
    chosen_away = sum(
        count
        for c in unit.effects
        if tag_of(c.node) == "ChooseFromZone"
        and getattr(c.node, "chooser", None) == "Opponent"
        and isinstance(count := getattr(c.node, "count", None), int)
    )
    if amount is not None and chosen_away:
        # "An opponent chooses two of those cards. Put the chosen cards into
        # your graveyard and the rest onto the battlefield" (Elemental
        # Teachings): what the opponent chooses away does not arrive
        amount = max(0, amount - chosen_away)
    whose, chosen = _searcher_whose(tree, unit, node)
    link = _land_link(
        tree,
        way,
        rule="CR 701.23a + 305.4",
        whose=whose,
        chosen=chosen,
        amount=amount,
        counted=search.counted,
        verb="SearchLibrary",
        from_zone="Library",
        tapped=search.enters_tapped,
        basic=search.colors != "any",
        colors=_land_colors(search.colors),
    )
    return _Built(link, node, unit.node)


def _others_search_link(
    tree: ConceptTree, unit: AbilityUnit, way: _Way
) -> _Built | None:
    """The link of a search a player other than you alone makes, which
    ``reads.unit_land_search`` (your own library) leaves out: "each player may
    search their library for up to two basic land cards, put them onto the
    battlefield" (Veteran Explorer) is ``each``; a search the wrapper hands to
    opponents only is ``theirs``. CR 701.23a + 305.4."""
    landings = [d for d, _tapped in iter_search_landings(unit)]
    if "Battlefield" not in landings:
        return None
    for node, colors in _land_searches(unit):
        searcher = _searcher_whose(tree, unit, node)
        # "target player searches their library" (Fertilid's Favor): a player you
        # choose, and you choose yourself
        picked = searcher == ("either", True)
        if effect_owner_player_scope(unit.node, node) in YOUR_ACTORS and not picked:
            continue
        return _node_search_link(tree, unit, way, node, colors, searcher)
    return None


def _land_searches(
    unit: AbilityUnit,
) -> Iterator[tuple[TypedMirrorNode, object]]:
    """Each ``SearchLibrary`` of the unit's instructions for a land, with what
    it can find (``reads.land_search_colors``)."""
    for cnode in unit.effects:
        node = cnode.node
        if tag_of(node) != "SearchLibrary" or not isinstance(node, TypedMirrorNode):
            continue
        colors = land_search_colors(getattr(node, "filter", None))
        if colors is not None:
            yield node, colors


def _node_search_link(
    tree: ConceptTree,
    unit: AbilityUnit,
    way: _Way,
    node: TypedMirrorNode,
    colors: object,
    searcher: tuple[str, bool],
) -> _Built:
    """The link of one search ``node`` of the unit, read off the node itself:
    its count, what it finds, whose by its searcher (``searcher``,
    :func:`_searcher_whose`), and the unit's landings."""
    whose, chosen = searcher
    counted = search_count_is_counted(node)
    link = _land_link(
        tree,
        way,
        rule="CR 701.23a + 305.4",
        whose=whose,
        chosen=chosen,
        amount=None if counted else search_count(node),
        counted=counted,
        verb="SearchLibrary",
        from_zone="Library",
        tapped=any(d == "Battlefield" and t for d, t in iter_search_landings(unit)),
        basic=colors != "any",
        colors=_land_colors(colors),
    )
    return _Built(link, node, unit.node)


def _search_links(tree: ConceptTree, unit: AbilityUnit, way: _Way) -> list[_Built]:
    """The links of a unit's searches that put a land onto the battlefield:
    its search (:func:`_search_link`, else :func:`_others_search_link`); a
    search of the unit by another player than that one's, a link of its own
    ("That land's controller may search their library for a basic land card,
    put it onto the battlefield, then shuffle. You may search your library
    for a basic land card, put it onto the battlefield" — Demolition Field:
    an opponent's land and yours), and one player's search in another arm
    of exclusive outcomes than that player's searches before it, a link of
    its own with its own count ("If this spell was kicked, instead search
    your library for two basic land cards" — Grow from the Ashes: the
    kicked search never resolves with the one it replaces, CR 614.1a,
    614.6); a found land the searcher puts under your control
    (:func:`_given_land`); each search with the put that decides where its
    land goes, where that put's outcomes are the search's
    (:func:`_deciding_put`)."""
    first = _search_link(tree, unit, way) or _others_search_link(tree, unit, way)
    if first is None:
        return []
    out = [first]
    for node, colors in _land_searches(unit):
        if node is first.node:
            continue
        searcher = _searcher_whose(tree, unit, node)
        here = _branch_at(tree, node)
        if all(
            other_arm(_branch_at(tree, built.node), here)
            for built in out
            if built.link.whose == searcher[0]
        ):
            out.append(_node_search_link(tree, unit, way, node, colors, searcher))
    return [
        built._replace(decided_by=_deciding_put(tree, unit, built.node))
        for built in _given_land(unit, out)
    ]


def _branch_at(tree: ConceptTree, node: object) -> tuple[Branch, ...]:
    """The exclusive outcomes the record puts ``node`` in (``legacy.branches``),
    none for a node of no record."""
    found = terms.site(tree, node)
    return legacy.branches(found) if found is not None else ()


def _deciding_put(tree: ConceptTree, unit: AbilityUnit, search: object) -> object:
    """The put that decides where a search's land goes, where its outcomes are
    the search's (``outcomes.decides``, card draw's reading of the same
    shape, ``draws._deciding_put_branch``): the first put of the searched
    card (``reads.puts_searched_card``) onto the battlefield after the
    search, up to the next search of the unit ("then shuffle and put that
    card on top. If you control a Dragon, put that card onto the battlefield
    tapped instead" — Embermouth Sentinel: its land arrives only by the
    "instead"); ``None`` where there is none, where its outcomes are the
    search's own, or where a move onto the battlefield in another arm of its
    outcomes brings the found cards too (held: either/or outcomes' S4)."""
    if tag_of(search) != "SearchLibrary":
        return None
    found: object = None
    arrivals: list[object] = []
    after = False
    for cnode in unit.effects:
        node = cnode.node
        if node is search:
            after = True
        elif after and tag_of(node) == "SearchLibrary":
            break
        elif after and getattr(node, "destination", None) == "Battlefield":
            arrivals.append(node)
            if found is None and puts_searched_card(node):
                found = node
    if found is None:
        return None
    arm = _branch_at(tree, found)
    if not decides(_branch_at(tree, search), arm):
        return None
    if any(other_arm(arm, _branch_at(tree, node)) for node in arrivals):
        # the found lands arrive by moves onto the battlefield in more than
        # one arm ("10—19 | Put one of those cards onto the battlefield
        # tapped (...) 20+ | Put those cards onto the battlefield tapped" —
        # Druid of the Emerald Grove): the one link a search makes stands for
        # the first alone, so it takes no arm of them, and the number keeps
        # its reading of the search until each such move is a link of its own
        return None
    return found


def _given_land(unit: AbilityUnit, searches: list[_Built]) -> list[_Built]:
    """``searches`` with a found land another player puts onto the battlefield
    under your control taken out of their search as a link of yours: "each
    opponent may search their library for up to three basic land cards. They
    each put one of those cards onto the battlefield tapped under your
    control and the rest onto the battlefield tapped under their control"
    (Rootweaver Druid: one land yours, the rest theirs). phase writes the
    put of one of the found cards as a move from the library with
    ``enters_under: You`` (:func:`_enters_under_you`). One land a put, as
    :func:`_land_put` reads a ``ChangeZone``."""
    if any(built.link.whose == "yours" for built in searches):
        return searches
    put = next(
        (
            c.node
            for c in unit.effects
            if tag_of(c.node) == "ChangeZone"
            and getattr(c.node, "origin", None) == "Library"
            and getattr(c.node, "destination", None) == "Battlefield"
            and _enters_under_you(c.node)
        ),
        None,
    )
    if put is None:
        return searches
    base = searches[0]
    rest = base.link.amount
    given = replace(
        base.link,
        whose="yours",
        chosen=False,
        amount=1,
        counted=False,
        tapped=getattr(put, "enter_tapped", False) is True,
    )
    kept = base._replace(
        link=replace(base.link, amount=None if rest is None else max(0, rest - 1))
    )
    return [kept, *searches[1:], _Built(given, put, unit.node)]


def _land_play_count(sdef: object) -> int:
    """How many extra lands a land-play static lets a player play: Azusa's
    ``AdditionalLandDrop{count: 2}``, else one."""
    mode = getattr(sdef, "mode", None)
    inner = mode.inner if isinstance(mode, MirrorVariant) else None
    count = inner.inner if isinstance(inner, MirrorVariant) else None
    return count if isinstance(count, int) else 1


def _land_play_modes(sdef: object) -> bool:
    """Whether a static def lets a player play an additional land: its own
    mode, or an ``AddStaticMode`` it hands out for a while (Explore)."""
    if static_mode_tag(sdef) in LAND_PLAY_MODES:
        return True
    return any(
        tag_of(mod) == "AddStaticMode" and static_mode_tag(mod) in LAND_PLAY_MODES
        for mod in list_field(sdef, "modifications")
    )


def _land_play_link(tree: ConceptTree, sdef: object, way: _Way) -> ManaLink:
    """The link of an extra land play (CR 305.2 + 505.6b): a lasting static
    (Exploration, Azusa, Lost but Seeking) or one that lasts this turn
    (Explore). Whose by the static's ``affected`` player filter."""
    affected = getattr(sdef, "affected", None)
    side = filter_controller_side(affected) if tag_of(affected) == "Typed" else None
    if side == "you":
        whose = "yours"
    elif side == "opponents":
        whose = "theirs"
    elif tag_of(affected) == "Typed" or (
        tag_of(affected) == "Player" and way.delivery == "static"
    ):
        whose = "each"  # "Each player may play an additional land" (Rites of
        # Flourishing)
    elif tag_of(affected) == "Player":
        whose = "either"  # a player the card picks, this turn
    else:
        whose = "yours"
    return ManaLink(
        card=tree.name,
        kind="land_play",
        rule=KINDS["land_play"],
        whose=whose,
        amount=_land_play_count(sdef),
        counted=False,
        mana_in=_asked(tree, way),
        net=None,
        delivery=way.delivery,
        repeatable=way.repeatable,
        tap=False,
        spends_itself=False,
        restricted="",
        lasts="",
        colors=None,
        verb=static_mode_tag(sdef) or "AddStaticMode",
        land_source=played_as_a_land(tree),
    )


def _special_mana_link(
    tree: ConceptTree, *, verb: str, rule: str, whose: str, way: _Way
) -> ManaLink:
    """A link that multiplies mana rather than naming an amount: a
    ``ProduceMana`` replacement ("it produces three times as much of that mana
    instead" — Nyxbloom Ancient) or a doubled mana pool (Doubling Cube)."""
    paid = way.cost
    return ManaLink(
        card=tree.name,
        kind="mana",
        rule=rule,
        whose=whose,
        amount=None,
        counted=True,
        mana_in=_asked(tree, way),
        net=None,
        delivery=way.delivery,
        repeatable=way.repeatable,
        tap=paid.tap,
        spends_itself=paid.spends_itself,
        restricted="",
        lasts="step",
        colors=None,
        verb=verb,
        land_source=played_as_a_land(tree),
    )


def _unit_links(
    tree: ConceptTree, unit: AbilityUnit, claimed: set[int]
) -> Iterator[_Built]:
    """Every mana link of one ability unit. ``claimed`` holds the nodes
    already read, the tree's other units' among them: phase can carry one
    instruction in two units (cumulative upkeep's "Add {R}" is the keyword's
    and its upkeep trigger's — Braid of Fire), and it is one link."""
    root = unit.node
    way = _unit_way(tree, unit)
    every = list(iter_typed_nodes(root))
    tokens = [n for n in every if tag_of(n) == "Token"]
    in_token = _under(tokens)
    delayed = {
        key: getattr(top, "condition", None)
        for key, top in _under(
            [n for n in every if tag_of(n) == "CreateDelayedTrigger"]
        ).items()
    }
    claimed.update(in_token)
    # The last token the unit's instructions make: what a later "it has …"
    # (``LastCreated``) hands an ability to.
    made = next(
        (
            c.node
            for c in reversed(unit.effects)
            if tag_of(c.node) == "Token" and id(c.node) not in in_token
        ),
        None,
    )
    # A one-shot grant's length is on the ``GenericEffect`` that holds it, and
    # so is the object it hands an ability to where its static names no filter
    # of its own ("Target land gains …": the effect's target).
    handed = {
        id(sdef): node
        for node in every
        if tag_of(node) == "GenericEffect"
        for sdef in list_field(node, "static_abilities")
    }
    lent = lent_for_a_turn(root)

    # Mana abilities handed out to other objects: a static's (Cryptolith Rite,
    # Chromatic Lantern's lands), one handed out for a while (a
    # ``GenericEffect``), an Aura's returned grant (``ReturnAsAura``).
    for sdef in iter_static_defs(root):
        if id(sdef) in in_token:
            continue
        affected = getattr(sdef, "affected", None)
        effect = handed.get(id(sdef))
        lasting = getattr(effect, "duration", None) != "UntilEndOfTurn"
        aimed = effect is not None and tag_of(affected) not in ("Typed", "Or", "And")
        if aimed:
            affected = getattr(effect, "target", None) or affected
        yield from _granted_keyword_links(
            tree,
            unit,
            sdef,
            affected,
            way,
            lasting=lasting,
            condition=getattr(sdef, "condition", None) is not None,
        )
        if tag_of(affected) == "SelfRef" and sdef is root:
            continue  # the card's own ability: ``unit_own_mana`` below
        yield from _grant_links(
            tree,
            unit,
            sdef,
            affected,
            way,
            lasting=lasting,
            claimed=claimed,
            condition=getattr(sdef, "condition", None) is not None,
            made=made,
            aimed=aimed,
            lent=id(sdef) in lent,
        )
        if _land_play_modes(sdef):
            yield _Built(_land_play_link(tree, sdef, way), sdef, root)
    for node in every:
        if tag_of(node) == "ReturnAsAura" and id(node) not in in_token:
            yield from _grant_links(
                tree,
                unit,
                node,
                getattr(node, "enchant_filter", None),
                way,
                lasting=True,
                claimed=claimed,
                condition=False,
            )

    # The card's own mana: its effect chain, and an ability it grants itself.
    for node, ability in unit_own_mana(unit):
        if id(node) in claimed or not _produces(tree, node):
            continue
        claimed.add(id(node))
        if ability is not root:
            own = _Way("activated", repeatable=True, ability=ability)
        elif id(node) in delayed:
            # "until end of turn, whenever ..." goes off each time (Molten Tide);
            # one at a step, or at the next event, once
            condition = delayed[id(node)]
            own = _Way(
                "delayed",
                repeatable=tag_of(condition) == "WheneverEvent",
                watch=getattr(condition, "trigger", None),
            )
        else:
            own = way
        whose, chosen = _recipient(tree, unit, node, own.watch)
        # the unit's own trigger delivers it (not a delayed one it creates)
        trigger = root if own is way and unit.origin == "trigger" else None
        yield _Built(
            replace(
                _for_each(
                    root,
                    node,
                    _mana_link(tree, node, own, whose=whose, trigger=trigger),
                ),
                chosen=chosen,
                beside=own is way
                and way.delivery == "spell"
                and _buys_more(tree, unit),
            ),
            node,
            ability,
            own.ability,
        )

    # Tokens it makes, and the tokens their abilities make.
    beside = any(tag_of(c.node) != "Token" for c in unit.effects)
    # beside a card or a counter, a land given up is the token's own price
    land = unit_lands_lost(unit, itself=tree.is_type("Land"))
    bought = _ANSWERS if land else _BOUGHT_FOR
    answers = any(tag_of(c.node) in bought for c in unit.effects)
    for token in tokens:
        if id(token) not in in_token and id(token) not in claimed:
            for built in _token_links(tree, unit, token, way, root=root):
                # not a token its token's own ability makes (another use)
                # a spell's own cost is its cast's, never a token's (G469)
                own = built.link.delivery == way.delivery != "spell"
                made = replace(
                    built.link, beside=own and beside, beside_answer=own and answers
                )
                yield built._replace(link=made)
    # A mana token a clause phase parks makes.
    for cnode in unit.effects:
        if id(cnode.node) in claimed:
            continue
        parked = _parked_token_link(tree, cnode, way)
        if parked is not None:
            claimed.add(id(cnode.node))
            yield _Built(parked, cnode.node, root)

    searches = _search_links(tree, unit, way)
    yield from searches
    search = searches[0] if searches else None
    for cnode in unit.effects:
        node = cnode.node
        tag = tag_of(node)
        if not isinstance(node, TypedMirrorNode) or id(node) in in_token:
            continue
        link: ManaLink | None = None
        if tag in ("ChangeZone", "ChangeZoneAll", "Dig"):
            link = _land_put(
                tree, unit, node, way, root=root, searched=search is not None
            )
        elif tag == "RevealUntil":
            link = _revealed_land(tree, unit, node, way)
        elif tag == "GiftDelivery":
            link = _gift_link(tree, node, way)
        elif (
            tag == "Double" and tag_of(getattr(node, "target_kind", None)) == "ManaPool"
        ):
            mine = tag_of(getattr(node, "target", None)) in (None, "Controller")
            link = _special_mana_link(
                tree,
                verb="Double",
                rule="CR 701.10f + 106.4",
                whose="yours" if mine else "either",
                way=way,
            )
        if link is not None:
            yield _Built(link, node, root)

    if (
        unit.origin == "replacement"
        and getattr(root, "event", None) == "ProduceMana"
        and mana_replacement_multiplier(root) >= 2  # type: ignore[arg-type]
    ):
        side = filter_controller_side(getattr(root, "valid_card", None))
        yield _Built(
            _special_mana_link(
                tree,
                verb="ProduceMana",
                rule="CR 106.3 + 614.1a",
                whose={"you": "yours", "opponents": "theirs"}.get(side or "", "each"),
                way=_Way("replacement", repeatable=True),
            ),
            root,
            root,
        )
    if unit.origin == "replacement":
        yield from _replacement_token_links(tree, unit)

    # Anything left: a mana ability or trigger in an emblem the unit makes (CR
    # 114.4: "Abilities of emblems function in the command zone" — Wrenn and
    # One's -4), handed out by an effect no read above names (Machine God's
    # Effigy's copy "has '{T}: Add {U}'"), or the unit's own instruction in a
    # place the reads above do not name (cumulative upkeep's "Add {R}" — Braid
    # of Fire, CR 702.24a).
    emblems = _under([n for n in every if tag_of(n) == "CreateEmblem"])
    holders: dict[int, _Way] = {}
    for body, body_way, _trigger in _granted(root, way, lasting=True):
        for node in iter_typed_nodes(body):
            if _produces(tree, node):
                holders.setdefault(id(node), body_way)
    for node in every:
        if not _produces(tree, node) or id(node) in claimed:
            continue
        claimed.add(id(node))
        if id(node) in emblems:
            left = _Way("emblem", repeatable=True)
        else:
            left = holders.get(id(node), way)
        whose, chosen = _recipient(tree, unit, node)
        yield _Built(
            replace(_mana_link(tree, node, left, whose=whose), chosen=chosen),
            node,
            root,
            left.ability,
        )


def _granted_keyword_links(
    tree: ConceptTree,
    unit: AbilityUnit,
    granting: TypedMirrorNode,
    holder: object,
    way: _Way,
    *,
    lasting: bool,
    condition: bool,
) -> Iterator[_Built]:
    """The mana a keyword's own rule makes (:data:`KEYWORD_MANA`) on an object
    a static hands that keyword (CR 113.10: an effect that adds an ability
    states that the object "gains" or "has" it): "Each creature you control
    gains firebending 5 until end of turn" (Sozin's Comet), "Target creature
    you control gains firebending 4 until end of turn" (Fire Nation Palace),
    "This creature has firebending 2 as long as there's a Lesson card in your
    graveyard" (Fire Nation Cadets). Firebending's trigger is its holder's
    (CR 702.189a: "Whenever this creature attacks, add N {R}"), its mana its
    holder's controller's (:func:`_holder_whose`); it goes off as a granted
    trigger does (:func:`_granted`: each time while a lasting grant stands,
    as often as a one-shot grant ending this turn is made), and on the card
    itself as the card's own attack trigger, waiting as a printed keyword's
    does (``deaths.keyword_trigger_sick``). Like every granted link it asks
    only what the granted ability asks (nothing), not the granting spell's or
    activation's own cost (Fire Nation Palace's {1}{R} is not netted); on a
    land, only the land's own mana goes, with the land drop
    (``mana_impact._land_drop``)."""
    for mod in list_field(granting, "modifications"):
        if tag_of(mod) != "AddKeyword":
            continue
        keyword = mod_keyword_name(mod)
        row = KEYWORD_MANA.get(keyword or "")
        if keyword is None or row is None:
            continue
        rule, delivery, lasts, colors = row
        word = getattr(mod, "keyword", None)
        inner = word.inner if isinstance(word, MirrorVariant) else None
        value = getattr(inner, "value", None) if tag_of(inner) == "Fixed" else None
        amount = value if isinstance(value, int) else None
        own = tag_of(holder) == "SelfRef"
        whose = "yours" if own else _holder_whose(tree, unit, holder, lasting=lasting)
        yield _Built(
            ManaLink(
                card=tree.name,
                kind="mana",
                rule=f"{rule} + 113.10",
                whose=whose,
                amount=amount,
                counted=amount is None,
                mana_in=0,
                net=amount,
                delivery=delivery if own else "granted:triggered",
                repeatable=True if own or lasting else way.repeatable,
                tap=False,
                spends_itself=False,
                restricted="",
                lasts=lasts,
                colors=colors,
                verb=keyword,
                land_source=played_as_a_land(tree),
                creature=own and tree.is_type("Creature"),
                sick=own and keyword_trigger_sick(tree, delivery),
            ),
            granting,
            unit.node,
            granting=condition,
        )


#: Whose the tokens a token-creation replacement adds are, by the
#: replacement's ``token_owner_scope`` (``reads.replacement_token_owner_scope``;
#: CR 111.2: the player who creates a token owns it): the controller's,
#: another player's, or, with no scope named, every player's.
_REPLACEMENT_TOKEN_WHOSE: dict[str, str] = {
    "You": "yours",
    "Opponent": "theirs",
    "": "each",
}


def _replacement_token_links(tree: ConceptTree, unit: AbilityUnit) -> Iterator[_Built]:
    """The links of the mana tokens a token-creation replacement creates
    beside or in place of the tokens it replaces (``reads.
    replacement_token_specs``; CR 614.1a: "Effects that use the word
    'instead' are replacement effects"): "If you would create a Food token,
    instead create a Food token and a Treasure token" (Bilbo, Fellow
    Conspirator), "instead create those tokens plus an additional Treasure
    token" (Xorn), "instead create one of each" (Academy Manufactor's Clue,
    Food and Treasure). One use is one replaced creation, which happens as
    often as the card's controller would create the token it watches: a
    replacement's own rate, as the mana doublers' (``delivery``
    ``replacement``). A replacement that only multiplies or copies the
    tokens (Doubling Season) carries no spec and makes no link here."""
    root = unit.node
    if replacement_event_tag(root) != "CreateToken":
        return
    whose = _REPLACEMENT_TOKEN_WHOSE.get(replacement_token_owner_scope(root), "each")
    for chars in replacement_token_specs(root):
        named = [
            getattr(chars, "display_name", None),
            *(getattr(chars, "subtypes", None) or ()),
        ]
        name = next((n for n in named if isinstance(n, str) and n in MANA_TOKENS), None)
        if name is None:
            continue
        known = MANA_TOKENS[name]
        lander = known.makes == "land"
        yield _Built(
            ManaLink(
                card=tree.name,
                kind="token",
                rule=f"{known.rule} + 111.2 + 614.1a",
                whose=whose,
                amount=known.amount,
                counted=False,
                mana_in=known.mana_in,
                net=None if lander else _net(known.amount, known.mana_in),
                delivery="replacement",
                repeatable=True,
                tap=known.tap,
                spends_itself=known.spends_itself,
                restricted=known.restricted,
                spend_on=known.spend_on,
                lasts="" if lander else "step",
                colors=known.colors,
                verb=name,
                from_zone="Library" if lander else "",
                basic=lander,
                land_source=played_as_a_land(tree),
            ),
            root,
            root,
        )


#: What stands beside a spell's mana and is no outcome of its own: the mana, and a
#: rider phase parks ("You can cast only one more spell this turn").
_NO_OUTCOME = frozenset({"Mana", "Unimplemented"})
#: The instructions that answer a permanent (:attr:`ManaLink.beside_answer`).
_ANSWERS = frozenset({"DealDamage", "DamageAll", "Destroy", "DestroyAll", "Fight"})
#: Those, and the others a use is made for whatever token comes beside them: a card
#: drawn or found, a counter. A coin flip alone is none (The Gold Saucer).
_BOUGHT_FOR = _ANSWERS | {"Draw", "SearchLibrary", "PutCounter"}


def _paragraph(tree: ConceptTree, unit: AbilityUnit, index: int) -> str:
    """:attr:`ManaLink.unit` of one of a spell's several paragraphs, which share the
    one ability key; ``""`` for any other unit, which its key names."""
    spells = [u for u in tree.units if u.kind == "Spell"]
    return f"{tree.name}|{index}" if unit in spells and len(spells) > 1 else ""


def _buys_more(tree: ConceptTree, unit: AbilityUnit) -> bool:
    """Whether a spell that adds mana does something else: an effect that is no mana,
    no parked rider and no move of the card itself (Rousing Refrain's exile), in the
    mana's own paragraph or in another of a spell with no modes (Dark Petition's
    search: the one cast pays for all of it)."""
    whole = (
        [unit] if spell_modes(tree) else [u for u in tree.units if u.kind == "Spell"]
    )
    return any(
        tag_of(c.node) not in _NO_OUTCOME
        and tag_of(getattr(c.node, "target", None)) != "SelfRef"
        for one in whole
        for c in one.effects
    )


def _grant_links(
    tree: ConceptTree,
    unit: AbilityUnit,
    granting: object,
    holder: object,
    way: _Way,
    *,
    lasting: bool,
    claimed: set[int],
    condition: bool,
    made: TypedMirrorNode | None = None,
    aimed: bool = False,
    lent: bool = False,
) -> Iterator[_Built]:
    """The mana links of the abilities ``granting`` (a static def, an Aura's
    returned grants) hands to ``holder``: "Creatures you control have '{T}: Add
    one mana of any color'" (Cryptolith Rite), and a token an ability handed
    out makes ("Enchanted creature has '… create a Treasure token'" — Sticky
    Fingers: the enchanted creature's controller creates it). Each says whose
    the holder is and what its own cost asks. A holder that is the token the
    unit just made (``LastCreated``: Grave Birthing's Eldrazi Scion "has
    'Sacrifice this token: Add {C}'") makes the link that token's (``made``). A holder
    the effect targets (``aimed``: "target land gains …" — Rakish Revelers) is the one
    you choose, not every such permanent's (CR 115.1). ``lent``: the grant is to one
    object, for one turn (``reads.lent_for_a_turn``)."""
    holder_whose = _holder_whose(tree, unit, holder, lasting=lasting)
    aimed = aimed and holder_whose == "each"
    if aimed:
        holder_whose = "either"
    last = tag_of(holder) == "LastCreated" and made is not None
    if last:
        holder_whose = _WHOSE[token_creator_side(unit, made)]
    borne = lasting and unit.origin == "static" and how_often.on_its_bearer(holder)
    for body, body_way, trigger in _granted(granting, way, lasting=lasting):
        event = how_often.of_another(
            tree,
            None,
            trigger,
            borne=borne,
            ends=body_way.own_death,
            theirs=holder_whose == "theirs",
        )
        waits = its_own_event(trigger) if lent else ""
        inner = [n for n in iter_typed_nodes(body) if tag_of(n) == "Token"]
        below = _under(inner)
        for token in inner:
            if id(token) in below or id(token) in claimed:
                continue
            claimed.update({id(token), *(id(n) for n in iter_typed_nodes(token))})
            for built in _token_links(
                tree,
                unit,
                token,
                _Way(
                    body_way.delivery,
                    repeatable=body_way.repeatable,
                    own_death=is_made_tokens_end(trigger, holder),
                ),
                root=body,
                outer=holder_whose,
            ):
                if built.link.whose == "either" and (aimed or _enchanted(tree, holder)):
                    # the creature you enchant or target makes it
                    built = built._replace(  # noqa: PLW2901
                        link=replace(built.link, chosen=True)
                    )
                yield built._replace(
                    link=replace(built.link, given_event=event, lent_waits=waits)
                )
        for node in iter_typed_nodes(body):
            if not _produces(tree, node) or id(node) in claimed:
                continue
            claimed.add(id(node))
            recipient, recipient_chosen = _recipient(tree, unit, node, watch=trigger)
            link = _mana_link(
                tree,
                node,
                body_way,
                whose=holder_whose if recipient == "yours" else recipient,
                trigger=trigger,
            )
            enchanted = _enchanted(tree, holder)
            land = set(
                filter_core_types(tree.card_enchant_filter if enchanted else holder)
            ) == {"Land"}
            link = replace(
                link,
                on_land=land and link.tap,
                chosen=((enchanted or aimed) and holder_whose == "either")
                if recipient == "yours"
                else recipient_chosen,
                rated_by="enchanted" if enchanted else "",
                given_event=event,
                lent_waits=waits,
            )
            if last:
                link = _as_token(tree, link, made, way)
            yield _Built(link, node, body, body_way.ability, granting=condition)


def _as_token(
    tree: ConceptTree, link: ManaLink, token: TypedMirrorNode, way: _Way
) -> ManaLink:
    """A mana ability handed to the token just made, as that token's link:
    one use of each token the effect makes (CR 111.2), delivered as the token
    is (``way``), asking what making it asks (:func:`_asked`)."""
    count = getattr(token, "count", None)
    made = getattr(count, "value", None) if tag_of(count) == "Fixed" else None
    many = isinstance(made, int)
    amount = link.amount * made if many and link.amount is not None else None
    per_in = link.mana_in or 0
    tokens_in = per_in * made if many else (0 if per_in == 0 else None)
    mana_in = None if tokens_in is None else _asked(tree, way) + tokens_in
    return replace(
        link,
        kind="token",
        rule="CR 111.2 + 106.3",
        verb=str(getattr(token, "name", "") or "Token"),
        amount=amount,
        counted=link.counted or not many,
        mana_in=mana_in,
        net=_net(amount, mana_in),
        delivery=way.delivery,
        repeatable=way.repeatable,
        tapped=getattr(token, "tapped", False) is True,
        creature="Creature" in list_field(token, "types"),
    )


def _keyword_links(tree: ConceptTree) -> Iterator[ManaLink]:
    """The mana a keyword's own rule makes (:data:`KEYWORD_MANA`): a creature
    with firebending adds red mana as it attacks, which lasts until end of
    combat (CR 702.189a), and so does a Vehicle with it, which attacks once
    crewed (``deaths.attacks_as_printed``: Tundra Tank)."""
    amounts = dict(tree.card_keyword_amounts)
    for keyword in tree.card_keywords:
        row = KEYWORD_MANA.get(keyword)
        if row is None or not attacks_as_printed(tree):
            continue
        rule, delivery, lasts, colors = row
        # "Firebending N": the N phase keeps on the keyword (an X is none)
        amount = amounts.get(keyword)
        yield ManaLink(
            card=tree.name,
            kind="mana",
            rule=rule,
            whose="yours",
            amount=amount,
            counted=amount is None,
            mana_in=0,
            net=amount,
            delivery=delivery,
            repeatable=True,
            tap=False,
            spends_itself=False,
            restricted="",
            lasts=lasts,
            colors=colors,
            verb=keyword,
            creature=tree.is_type("Creature"),
            # "Whenever this creature attacks"
            sick=keyword_trigger_sick(tree, delivery),
        )


def _unit_facts(tree: ConceptTree, unit: AbilityUnit, gate: str) -> dict[str, object]:
    """The facts of one ability unit its own links carry for the number, read
    by the death family's whitelist (Dan's conservative rule, 2026-11-29: the
    same tests, not a second version): what of it the number does not price
    (``deaths.ability_blockers``), what its cost asks past its mana
    (``deaths.ability_cost``, ``creatures_sacrificed``, ``cost_spends``) and
    what its trigger waits for (``deaths.event_facts``)."""
    rated = _rated_by(tree, unit)
    facts: dict[str, object] = {
        "unpriced": tuple(
            word
            for word in ability_blockers(tree, unit, any_land_type=True)
            # an event the rules give a rate for (``rated_by``)
            if not (rated and word.startswith("the event "))
        ),
        "own_death": is_self_leaves_trigger(unit),
        "rated_by": rated,
    }
    if gate.startswith("delay:"):
        # the condition read as the turns until the card's counters reach it
        # (Replicating Ring), not again as a chance: the instructions chained
        # after it in its sentence carry it (``reads.effect_conditional``'s
        # ``as_written``)
        facts.update(delay=int(gate.partition(":")[2]), repeatable=False)
    others = _other_costs(tree, unit)
    facts["lands_lost"] = unit_lands_lost(unit, others, itself=tree.is_type("Land"))
    facts["lands_untapped"] = unit_lands_lost(unit, others, untapped=True)
    if tree.is_type("Land") and any(
        (
            tag_of(n) == "Bounce"
            or (tag_of(n) == "ChangeZone" and getattr(n, "destination", None) == "Hand")
        )
        and tag_of(getattr(n, "target", None)) == "SelfRef"
        for n in iter_typed_nodes(unit.node)
    ):
        # a land whose use returns it to your hand ("Return Thawing Glaciers to
        # its owner's hand at the beginning of the next cleanup step"): it is
        # replayed as a land drop, so the land it fetched stands in for it
        facts["lands_lost"] = float(facts["lands_lost"]) + 1.0  # type: ignore[arg-type]
    words: list[str] = []
    if any(
        tag_of(c.node) == "GiveControl"
        and tag_of(getattr(c.node, "target", None)) == "SelfRef"
        for c in unit.effects
    ):
        words.append("control passes on")
    if words:
        facts["unpriced"] = (*facts["unpriced"], *words)  # type: ignore[misc]
    if any(
        tag_of(n) == "CreateDelayedTrigger"
        and any(tag_of(m) == "Sacrifice" for m in iter_typed_nodes(n))
        for n in iter_typed_nodes(unit.node)
    ):
        facts["temporary"] = True
    if _on_opponents_turns(unit.node):
        # "Activate only during an opponent's turn" (Lavinia, Foil to
        # Conspiracy): no chance, a timing; mana made then is no main-phase
        # mana of yours (``lasts``), and the rule has no rate for it: once
        facts.update(lasts="opponent_turn")
        facts["unpriced"] = (*facts["unpriced"], "mana on an opponent's turn")  # type: ignore[misc]
    if unit.origin == "ability" and unit.kind == "Activated":
        cost = getattr(unit.node, "cost", None)
        paid = ability_payment(tree, unit)
        facts.update(
            loyalty=paid.loyalty,
            loyalty_wait=paid.loyalty_wait,
            x=paid.x,
            gives_x=bool(paid.x) and _gives_the_x(unit.node),
            attacked=paid.attacked,
            sacrifices=creatures_sacrificed(cost),
            spends=add_spends(
                cost_spends(tree, cost, any_land_type=True), several(tree, unit)
            ),
            counter_uses=counter_uses(tree, unit),
            untapped_by=untapped_by(tree, unit),
            enters_tapped=enters_tapped_itself(tree),
            needs_copy=discards_its_namesake(tree, cost),
        )
    event = event_facts(tree, unit)
    facts["own_moment"] = (
        bool(event.get("own_moment")) and unit.trigger_event == "cast_spell"
    )
    for key in (
        "combat",
        "hosted",
        "watched",
        "step",
        "landfall",
        "rate_event",
        "graveyard",
        "sick",
        "skip_wait",
    ):
        if key in event:
            facts[key] = event[key]
    return facts


#: The instructions of the mana family a stated condition can sit on (the
#: recovery stage's mark, ``ConceptNode.unread``).
_MANA_INSTRUCTIONS: frozenset[str] = frozenset(
    {"Mana", "Token", "SearchLibrary", "ChangeZone", "ChangeZoneAll", "Dig"}
)


def _chain(unit: AbilityUnit) -> list[TypedMirrorNode]:
    """The wrappers of a unit's instructions in order: the ability (or a
    trigger's ``execute``) and each ``sub_ability`` below it."""
    head = (
        getattr(unit.node, "execute", None) if unit.origin == "trigger" else unit.node
    )
    out: list[TypedMirrorNode] = []
    while isinstance(head, TypedMirrorNode) and len(out) < 32:
        out.append(head)
        head = getattr(head, "sub_ability", None)
    return out


def _chain_to_mana(unit: AbilityUnit) -> tuple[TypedMirrorNode, ...]:
    """The wrappers of a unit's clause chain (:func:`_chain`) up to and
    including the first whose instruction is one of the mana family's
    (:data:`_MANA_INSTRUCTIONS`): what the mana family's chain walk reads."""
    out: list[TypedMirrorNode] = []
    for wrapper in _chain(unit):
        out.append(wrapper)
        if tag_of(getattr(wrapper, "effect", None)) in _MANA_INSTRUCTIONS:
            break
    return tuple(out)


def _condition_kind(wrapper: object, previous: object) -> str:
    """What a wrapper's condition is: ``""`` none; ``holds`` a reflexive "when
    you do" after an instruction that is no choice, which holds whenever the
    ability resolves (``reads.reflexive_holds``, as the removal link reads
    it); ``opponent`` "if the player doesn't" after a payment another player
    makes (Smothering Tithe); ``counters:<kind>:<n>`` the card's own counters
    reaching a number ("Then if it has eight or more night counters on it" —
    Replicating Ring); ``other`` any other, an "if you do" or "when you do"
    after the controller's own "you may" included ("you may sacrifice a land.
    If you do, …" — Springbloom Druid: the owner's ruling of 2026-12-02, the
    thing has to be there to give up)."""
    cond = getattr(wrapper, "condition", None)
    if not isinstance(cond, TypedMirrorNode):
        return ""
    tag = tag_of(cond)
    effect = getattr(previous, "effect", None)
    payer = tag_of(getattr(effect, "payer", None))
    if reflexive_holds(cond, previous):
        return "holds"
    if tag == "EffectOutcome" and getattr(previous, "optional", False) is True:
        return "opponent" if payer not in (None, "Controller") else "other"
    if tag == "Not" and tag_of(getattr(cond, "condition", None)) == "EffectOutcome":
        return "opponent" if payer not in (None, "Controller") else "other"
    threshold = counter_threshold(cond)
    if threshold is not None:
        return f"counters:{threshold[0]}:{threshold[1]}"
    return "other"


def _waits_on(later: object, wrapper: object) -> bool:
    """Whether the clause ``later`` is an "if you do" or "when you do" of the
    controller's on the instruction of ``wrapper`` ("you may sacrifice a
    land. If you do, …"; a reflexive "when you do" after any instruction):
    what it buys is paid for with that instruction."""
    tag = tag_of(getattr(later, "condition", None))
    if tag == "EffectOutcome" and getattr(wrapper, "optional", False) is not True:
        return False
    return (
        tag in ("EffectOutcome", "WhenYouDo")
        and _condition_kind(later, wrapper) != "opponent"
    )


def _chain_gate(
    chain: tuple[TypedMirrorNode, ...],
    unit: AbilityUnit,
    paid: frozenset[int] = frozenset(),
) -> str:
    """How the unit's mana instructions are gated by a condition on a wrapper
    at or above them (a condition gates the instructions nested under it, as
    phase chains them): ``""`` none; ``holds`` only reflexive "when you do"s
    that hold whenever the ability resolves; ``delay:<n>`` the card's own
    step trigger putting counters on it until the number its condition waits
    for (``ManaLink.delay``); ``other`` any other condition, or a target only
    some games hold ("target player who controls more lands than they do" —
    Oath of Lieges). A clause in ``paid`` (``reads.paid_on_resolution``: an
    "if you do" / "when you do" on a creature of yours given up as a
    repeating trigger resolves) is a cost, no condition."""
    kinds: set[str] = set()
    thresholds: dict[str, object] = {}
    previous: object = None
    for wrapper in chain:
        kind = "" if id(wrapper) in paid else _condition_kind(wrapper, previous)
        if kind:
            kinds.add(kind)
        if kind.startswith("counters:"):
            thresholds.setdefault(kind, getattr(wrapper, "condition", None))
        effect = getattr(wrapper, "effect", None)
        if target_some_games_hold(effect):
            # the record holds it as a condition too (placed ``target``); the
            # walk's verdict keeps it so a threshold beside it is no delay and
            # MANA L7's chain reads stay as they were
            kinds.add("other")
        if (
            tag_of(effect) in _MANA_INSTRUCTIONS
            and getattr(wrapper, "optional", False) is True
            and player_scope_tag(getattr(wrapper, "player_scope", None))
            in OPPONENT_WRAPPER_ACTORS
        ):
            # "target opponent may have you create two Lander tokens"
            # (Terrapact Intimidator): another player's choice
            kinds.add("opponent")
        previous = wrapper
    counted = [k for k in kinds if k.startswith("counters:")]
    if "opponent" in kinds and not kinds - {"holds", "opponent"}:
        return "opponent"
    if kinds - {"holds", *counted}:
        return "other"
    if counted:
        # the turns the card's own step trigger takes to reach it, the shared
        # read the terms record marks the condition by (``reads
        # .own_counter_delay``): the link carries it as its delay, no condition
        delay = own_counter_delay(unit, thresholds[counted[0]])
        return "other" if delay is None else f"delay:{delay}"
    return "holds" if "holds" in kinds else ""


def _lands_taken(
    node: object,
    *,
    itself: bool = False,
    untapped: bool = False,
    returned: bool = False,
) -> float:
    """The lands of yours one cost leaf or instruction takes off the
    battlefield for good: sacrificed ("Sacrifice a land"; "sacrifice two
    untapped lands" — Lotus Vale; Gaea's Balance's five) or returned to hand
    ("return a land you control to its owner's hand"). Any number is one;
    0 for anything else. With ``itself`` (the card is a land) a land that
    spends itself is one ("{T}, Sacrifice this land: Add {C}{C}" — Crystal
    Vein; "When this land enters, sacrifice it" — Obscura Storefront). With
    ``untapped``, only lands the instruction asks to be untapped ("sacrifice
    two untapped lands" — Lotus Vale), which give no mana the turn they go. With
    ``returned``, only lands that go to a hand (a bounce land's)."""
    tag = tag_of(node)
    if returned and tag == "Sacrifice":
        return 0.0
    target = getattr(node, "target", None)
    if target is None:
        target = getattr(node, "filter", None)
    if untapped and not any(
        tag_of(prop) == "Untapped" for prop in list_field(target, "properties")
    ):
        return 0.0
    gone = tag in ("Sacrifice", "Bounce", "ReturnToHand") or (
        tag == "ChangeZone" and getattr(node, "destination", None) == "Hand"
    )
    if itself and gone and tag_of(target) == "SelfRef":
        return 1.0
    if tag_of(target) == "Or" and all(
        _names_lands(arm) for arm in list_field(target, "filters")
    ):
        # "Sacrifice a Forest or Plains" (Knight of the Reliquary): a land
        target = next(iter(list_field(target, "filters")))
    elif tag_of(target) == "Or":
        # "sacrifice a land or Lander" (Larval Scoutlander): a land, taken as
        # the one given (stated)
        target = next(
            (
                arm
                for arm in list_field(target, "filters")
                if "Land" in list_field(arm, "type_filters")
            ),
            target,
        )
    if tag not in ("Sacrifice", "Bounce", "ReturnToHand") and not (
        tag == "ChangeZone" and getattr(node, "destination", None) == "Hand"
    ):
        return 0.0
    if not _names_lands(target):
        return 0.0
    if getattr(target, "controller", None) not in (None, "You"):
        return 0.0
    return float(fixed_count(getattr(node, "count", None)) or 1)


def _names_lands(target: object) -> bool:
    """Whether a typed filter names lands only: ``Land`` or a land type (CR
    205.3i: "Lands have their own unique set of subtypes; these subtypes are
    called land types"; ``_subtypes.LAND_SUBTYPES``): "sacrifice a Mountain",
    "return a Gate you control"."""
    words = list_field(target, "type_filters")
    return (
        tag_of(target) == "Typed"
        and bool(words)
        and all(
            w == "Land"
            or (
                isinstance(w, MirrorVariant)
                and w.key == "Subtype"
                and isinstance(w.inner, str)
                and w.inner.lower() in LAND_SUBTYPES
            )
            for w in words
        )
    )


def unit_lands_lost(
    unit: AbilityUnit,
    others: frozenset[str] = frozenset(),
    *,
    itself: bool = False,
    untapped: bool = False,
    returned: bool = False,
) -> float:
    """The lands of yours one use of a unit takes: its cost leaves (a spell's
    additional cost among them) and its instructions, an optional one only
    where a later instruction waits on it ("you may sacrifice a land. If you
    do, …"): a choice taken with what it buys. With ``itself`` (the card is
    a land) the card spending itself counts as one (:func:`_lands_taken`). An
    instruction a payment stands in for ("sacrifice it unless you return an
    untapped Island" — Coral Atoll) is not taken: the payment is
    (:func:`_land_costs`). With ``untapped``, only the lands asked to be
    untapped, with ``returned``, only those that go to a hand (:func:`_lands_taken`)."""
    total = sum(
        _lands_taken(leaf, itself=itself, untapped=untapped, returned=returned)
        for c in unit.costs
        for leaf in iter_cost_leaves(c.node)
        # a keyword's cost phase also hangs on the spell (cycling's
        # "Sacrifice a land" — Edge of Autumn) is another way to use the card
        if _leaf_key(leaf) not in others
    )
    chain = _chain(unit)
    unless = isinstance(getattr(unit.node, "unless_pay", None), TypedMirrorNode)
    for i, wrapper in enumerate(chain):
        if unless or isinstance(getattr(wrapper, "unless_pay", None), TypedMirrorNode):
            continue
        lost = _lands_taken(
            getattr(wrapper, "effect", None),
            itself=itself,
            untapped=untapped,
            returned=returned,
        )
        if not lost:
            continue
        paired = i + 1 < len(chain) and _waits_on(chain[i + 1], wrapper)
        if getattr(wrapper, "optional", False) is not True or paired:
            total += lost
    return total


def _leaf_key(leaf: object) -> str:
    """A cost leaf's tag and fields, whatever wrapper class phase gave it (the
    spell's copy of a keyword cost is typed under another class name)."""
    return f"{tag_of(leaf)}{repr(leaf).partition('(')[2]}"


def _other_costs(tree: ConceptTree, unit: AbilityUnit) -> frozenset[str]:
    """For a spell, the cost leaves of the tree's activated abilities
    (:func:`_leaf_key`): a keyword's (cycling) phase hangs on the spell unit
    too. An activated ability's own costs are its own, whatever another
    ability shares ("{T}, Sacrifice this land" twice — Escape Tunnel): none."""
    if unit.origin == "ability" and unit.kind == "Activated":
        return frozenset()
    return frozenset(
        _leaf_key(leaf)
        for other in tree.units
        if other is not unit and other.origin == "ability" and other.kind == "Activated"
        for c in other.costs
        for leaf in iter_cost_leaves(c.node)
    )


@dataclass(frozen=True)
class LandCost:
    """Lands of yours the card's own text takes apart from any one use: as it
    enters (an entering cost: "sacrifice two untapped lands instead" — Lotus
    Vale; "sacrifice it unless you return an untapped Island" — Coral Atoll;
    "When this land enters, sacrifice two lands" — Lotus Field), as it leaves
    ("When Molten Man leaves the battlefield, sacrifice a land"), or at a step
    of each of your turns ("sacrifice The Gitrog Monster unless you sacrifice
    a land"). ``when`` is ``enters``, ``leaves`` or ``turn``."""

    when: str
    lands: float
    #: Whether the lands must be untapped ("sacrifice two untapped lands
    #: instead" — Lotus Vale): they give no mana the turn they go.
    untapped: bool = False
    #: Whether the card's own instruction returns every one of them to a hand ("return
    #: a land you control to its owner's hand": a bounce land), so none is lost.
    returned: bool = False


def tree_land_costs(tree: ConceptTree) -> tuple[LandCost, ...]:
    """The tree's :class:`LandCost` rows: each trigger or replacement of the
    card's own that makes no mana of its own (a unit that does carries its loss
    as ``ManaLink.lands_lost``), on the card's entering, its leaving, or a step
    of your turns, mandatory or paid to keep the card (an ``unless`` cost, an
    entering ``MayCost``). An optional trigger (Sutina's "you may return a
    land") and an ability you choose to activate are no cost of the card."""
    return memo_on(tree, "_xw_land_costs", _land_costs)


def _land_costs(tree: ConceptTree) -> tuple[LandCost, ...]:
    out: list[LandCost] = []
    for unit in tree.units:
        if any(_produces(tree, n) for n in iter_typed_nodes(unit.node)):
            continue
        if unit.origin == "replacement" and replacement_event_tag(unit.node) == "Moved":
            mode = getattr(unit.node, "mode", None)
            cost = getattr(mode, "cost", None)
            lands = _lands_taken(cost)
            if tag_of(getattr(unit.node, "valid_card", None)) == "SelfRef" and lands:
                untapped = bool(_lands_taken(cost, untapped=True))
                out.append(LandCost("enters", lands, untapped))
            continue
        if unit.origin != "trigger" or getattr(unit.node, "optional", False) is True:
            continue
        lands = unit_lands_lost(unit, itself=tree.is_type("Land")) + _lands_taken(
            getattr(getattr(unit.node, "unless_pay", None), "cost", None)
        )
        if not lands:
            continue
        if is_self_enters_trigger(unit):
            back = unit_lands_lost(unit, returned=True) == lands
            out.append(LandCost("enters", lands, returned=back))
        elif is_self_leaves_trigger(unit):
            out.append(LandCost("leaves", lands))
        elif unit.trigger_event == "phase" and tag_of(
            getattr(unit.node, "constraint", None)
        ) in ("OnlyDuringYourTurn", None):
            out.append(LandCost("turn", lands))
    return tuple(out)


@card_read("mana_land_costs")
def card_land_costs(card: dict) -> tuple[LandCost, ...]:
    """:func:`tree_land_costs` over the faces of ``card`` that are cast or
    played (not a face reached only by transforming)."""
    front = str(card.get("name") or "").split(" // ")[0]
    turned = card.get("layout") in _TURNED_LAYOUTS
    return tuple(
        cost
        for tree in trees_for(dict(card))
        if not (turned and tree.name != front)
        for cost in tree_land_costs(tree)
    )


def _answers_enchanted(tree: ConceptTree) -> bool:
    """Whether the card, an Aura, answers the permanent it enchants: a static
    on the enchanted object that takes its abilities or its types away
    ("loses all other card types and abilities" — Imprisoned in the Moon;
    Lithoform Blight; Minimus Containment) or keeps it from attacking or
    blocking (Utopia Vow). A benefit such an Aura hands the permanent is the
    controller's own choice only for their own permanents, and such an Aura is
    put on an opponent's: so its mana is not counted as the controller's own
    (the lane's own reading of Dan's decision, 2026-11-30)."""
    if "Aura" not in tree.card_subtypes:
        return False
    for unit in tree.iter_units("static"):
        for sdef in iter_static_defs(unit.node):
            if not _enchanted(tree, getattr(sdef, "affected", None)):
                continue
            if static_mode_tag(sdef) in _ANSWER_MODES:
                return True
            if any(
                tag_of(mod) in _ANSWER_MODIFICATIONS
                for mod in list_field(sdef, "modifications")
            ):
                return True
    return False


#: The static modes and modifications on an enchanted permanent that answer it
#: (:func:`_answers_enchanted`).
_ANSWER_MODES: frozenset[str] = frozenset(
    {"CantAttack", "CantBlock", "CantAttackOrBlock"}
)
_ANSWER_MODIFICATIONS: frozenset[str] = frozenset(
    {"RemoveAllAbilities", "SetCardTypes", "RemoveAllSubtypes"}
)


def _rated_by(tree: ConceptTree, unit: AbilityUnit) -> str:
    """A trigger's rate where the rules give it (:attr:`ManaLink.rated_by`): a
    player drawing a card (``reads.drawing_players``; CR 504.1: "the active
    player draws a card" each draw step — Dan's decision, 2026-11-30: "Each
    opponent draws once a turn"), or the land the card, an Aura, enchants
    being tapped for mana (each of your turns — Dan's decision, 2026-11-30:
    "Yours, every turn it stays")."""
    if unit.origin != "trigger":
        return ""
    players = drawing_players(unit)
    if players:
        return f"draws:{players}"
    watched = getattr(unit.node, "valid_card", None)
    if unit.trigger_event == "tapsformana" and _enchanted(tree, watched):
        return "enchanted"
    return ""


def _link_words(link: ManaLink) -> tuple[str, ...]:
    """What of one link's own delivery and reading keeps it from counting
    every turn: the death family's delivery test (``deaths.delivery_blockers``;
    a loyalty ability, CR 606.2, is priced as the activated ability it is), an
    condition."""
    delivery = "activated" if link.delivery == "loyalty" else link.delivery
    words = [
        word
        for word in delivery_blockers(delivery, repeatable=link.repeatable)
        # the land an Aura enchants is one the number prices (``rated_by``)
        if not (link.rated_by == "enchanted" and word.startswith("an ability on"))
    ]
    if link.repeatable and link.kind == "land" and link.from_zone == "Graveyard":
        # a land card in your graveyard to return, which no board counts
        # (Undergrowth Recon)
        words.append("a land card in your graveyard")
    if link.conditional and not link.opponent_pays:
        words.append("a condition")
    return tuple(words)


def _tree_links(tree: ConceptTree) -> tuple[ManaLink, ...]:
    """Every unit's links, then the keywords'. A keyword's payload unit that
    repeats an instruction another unit already carries (cumulative upkeep's
    "Add {R}", typed once in the keyword and once in its upkeep trigger —
    Braid of Fire, CR 702.24a) is not read twice."""
    claimed: set[int] = set()
    units = sorted(tree.units, key=lambda unit: unit.origin == "keyword")
    read: set[str] = set()
    links: list[ManaLink] = []
    place = {id(unit): index for index, unit in enumerate(tree.units)}
    answers = _answers_enchanted(tree)
    for unit in units:
        produced = [n for n in iter_typed_nodes(unit.node) if _produces(tree, n)]
        if unit.origin == "keyword":
            claimed.update(id(n) for n in produced if repr(n) in read)
        read.update(repr(n) for n in produced)
        own = _unit_way(tree, unit).delivery
        chain = _chain_to_mana(unit)
        gate = _chain_gate(chain, unit, counted_read(tree)["paid_clauses"])
        facts = _unit_facts(tree, unit, gate)
        # the wait is the ability's own, whatever of its facts the link takes
        sick = bool(facts.pop("sick", False))
        skip = str(facts.pop("skip_wait", ""))
        # the creatures an activation cost sacrifices (a use fact), beside
        # those the record says it gives up as it resolves
        paid = cast("int", facts.pop("sacrifices", 0))
        for built in _unit_links(tree, unit, claimed):
            link = built.link
            if answers and link.chosen:
                link = replace(link, chosen=False)
            mine = link.delivery == own
            derived = _record_facts(
                tree,
                unit,
                built,
                own=mine,
                gate=gate,
                share=counted_share(link),
            )
            if mine:
                derived["sacrifices"] += paid
                # the supplies its activation cost spends beside those the
                # record says it gives up as it resolves
                derived["spends"] = add_spends(
                    cast("tuple[tuple[str, int], ...]", facts.get("spends", ())),
                    derived["spends"],
                )
                derived["counter_uses"] = fewer_uses(
                    cast("Uses | None", facts.get("counter_uses")),
                    derived["counter_uses"],
                )
                link = replace(link, **facts)  # type: ignore[arg-type]
            if link.repeatable and terms.ends_its_card_at(tree, built.node):
                # it happens only as its controller gives up the card itself
                # for it as the ability resolves: once, as a use whose cost
                # sacrifices the card (``terms.ends_its_card``)
                link = replace(link, repeatable=False)
            links.append(
                replace(
                    link,
                    **derived,
                    ability=ability_key(tree, place[id(unit)], unit),
                    unit=_paragraph(tree, unit, place[id(unit)]),
                    chapter=chapter_number(unit.node),
                    option=option_of(
                        tree,
                        unit,
                        node=built.node,
                        given_up=link.kind == "token"
                        and link.creature
                        and link.spends_itself,
                    ),
                    # a keyword a static hands the card itself waits as its
                    # own attack trigger does (:func:`_granted_keyword_links`)
                    sick=sick or link.sick,
                    skip_wait=skip,
                )
            )
    out: list[ManaLink] = []
    keyworded = tuple(
        replace(
            link,
            **_keyword_facts(tree, link),
            ability=f"{tree.name}|kw:{link.verb}",
        )
        for link in _keyword_links(tree)
    )
    for link in (*links, *keyworded):
        if link.amount is not None and link.amount >= SEARCH_COUNT_CAP:
            # phase's "any number" (Fastbond's 255, a search's open count):
            # no card prints a count this large, so it names no amount
            link = replace(  # noqa: PLW2901
                link, amount=None, counted=True, net=None, open_count=True
            )
        out.append(
            replace(
                link,
                unpriced=tuple(dict.fromkeys((*link.unpriced, *_link_words(link)))),
                ability=_alternative_key(link),
            )
        )
    return tuple(out)


def _alternative_key(link: ManaLink) -> str:
    """The ability key of ``link`` (``deaths.ability_key``), filed as the
    card's alternative (``alt:``, ``impact.sum_key``) where it is a
    replacement effect whose delivery the board has no rate for
    (``deaths.delivery_blockers``; CR 614.1: it watches "for a particular
    event that would happen"), as a trigger on an unrated event is, where it
    makes a mana token: a replacement that adds a mana token to tokens the
    card's other abilities make works with them, never in their place, so it
    is never the card's main effect (the coordinator's G174: Jolene, the
    Plunder Queen's extra Treasure beside her attack trigger's; the card
    reads the better of the two). A card whose only link it is keeps its
    value."""
    if (
        link.kind != "token"
        or link.delivery != "replacement"
        or not delivery_blockers(link.delivery, repeatable=link.repeatable)
    ):
        return link.ability
    face, _, ability = link.ability.partition("|")
    return link.ability if ability.startswith("alt:") else f"{face}|alt:{ability}"


#: Who gets the mana for it to count toward the card's controller's own:
#: you, or every player, you among them (Mana Flare). A player the card picks
#: and another player's do not count (the brief's reading of ``whose``).
YOURS: frozenset[str] = frozenset({"yours", "each"})


def counts_as_yours(link: ManaLink) -> bool:
    """Whether what ``link`` makes counts toward the card's controller's own
    mana: yours, every player's (you among them), or a player or object the
    card's controller chooses (``ManaLink.chosen``: a target player, the land
    an Aura enchants — Dan's decision, 2026-11-30: "where the card's
    controller chooses the object a benefit lands on, it is their own")."""
    return link.whose in YOURS or (link.whose == "either" and link.chosen)


def counted_share(link: ManaLink) -> terms.Share:
    """The player a mana link is counted for (the table step's B1, ADR-0070's
    amendment "the table step, B1-3: the share, turned on"): the controller's
    share where the mana counts as theirs (:func:`counts_as_yours`), another
    player's otherwise (read by no number)."""
    return "you" if counts_as_yours(link) else "another"


#: A condition on what the card just looked at is, as its leaf writes it.
_REVEALED = "RevealedHasCardType"
#: What the terms record calls it.
_SHOWN = "random_or_revealed"


def _record_facts(
    tree: ConceptTree,
    unit: AbilityUnit,
    built: _Built,
    *,
    own: bool,
    gate: str,
    share: terms.Share,
) -> dict[str, Any]:
    """A link's condition, option, decider, resolving-cost and outcome facts
    (``conditional``, ``own_condition``, ``cast_elsewhere``, ``optional``,
    ``opponent_pays``, ``sacrifices`` given up as it resolves, ``branch``):
    the terms record's at the key of the instruction it is built from
    (``links.terms``' views, the design's §4.3), with the mana family's
    departures from it
    (:func:`legacy.mana_facts`, the rows of ``legacy.MANA``), read on
    ``share``, the player the link is counted for (:func:`counted_share`). A
    link with no record at its key raises: it is a root the record's builder
    does not walk (the design check's change 8: every link has a record, no
    legacy path), and any default would be a fact read from nothing. No card
    of the whole pool hits it (``impact/terms-3/loose.py``), and nothing outside
    ``_analysis/links/`` builds mana links yet (``labels.ramp_links`` and the
    mana number have no reader outside it), so a new phase shape that hit it
    would stop a tool or a test, never a tune. A search whose land arrives
    by a put whose outcomes decide the search's (``_Built.decided_by``)
    takes that put's (:func:`_decided_facts`)."""
    found = terms.site(tree, built.node) if built.node is not None else None
    facts = legacy.mana_facts(
        legacy.ManaRead(
            site=_required(tree, found, built.link),
            unit=unit,
            root=built.root,
            node=built.node,
            link=built.link,
            own=own,
            ability=built.ability,
            granting=built.granting,
            # the turns until its own counters reach the threshold are its
            # delay, no condition (``terms.carried``)
            carries=frozenset({"delay"} if own and gate.startswith("delay:") else ()),
        ),
        share=share,
    )
    facts["instruction"] = terms.place_of(tree, built.node)
    facts["acts_on"] = terms.acts_on(tree, built.node)
    if facts["conditional"] and built.node is not None:
        # what the condition is, for the quick pass's OUT kinds (no value reads it)
        facts.update(
            condition=_condition(unit, built.node),
            condition_reads=_condition_reads(unit, built.node),
            asks=boosts._unit_asks(unit, built.node),  # noqa: SLF001
        )
    if built.link.if_it_is_one and facts.get("condition", "").startswith(_REVEALED):
        # what the card shown is, the number reads; what else gates the line stays (a
        # trigger's own "if there are four or more card types", Wickerfolk Thresher)
        rest = tuple(
            cond
            for cond in terms.open_conditions(_required(tree, found, built.link))
            if cond.asks != _SHOWN
        )
        facts.update(
            conditional=bool(rest),
            own_condition=bool(rest) and all(c.whose == "yours" for c in rest),
            condition=rest[0].leaf if rest else "",
            condition_reads=(),
            asks=None,
        )
    if facts["conditional"] and _only_as_a_creature(unit):
        facts["crewed_by"] = int(dict(tree.card_keyword_amounts).get("Crew") or 0)
    if terms.paid_to_escape(found):
        # one choice of theirs: what it leaves (:attr:`ManaLink.in_place`)
        facts.update(conditional=False, condition="", condition_reads=(), in_place=True)
    facts["again"] = built.link.verb == "SearchLibrary" and _repeats_once(unit)
    if built.decided_by is None:
        return facts
    at_put = _record_facts(
        tree,
        unit,
        built._replace(node=built.decided_by, decided_by=None),
        own=own,
        gate=gate,
        share=share,
    )
    return {**facts, **_decided_facts(tree, built.decided_by, at_put)}


def _only_as_a_creature(unit: AbilityUnit) -> bool:
    """Whether a line's one activation condition is that its own permanent is a creature
    (Flywheel Racer)."""
    asked = [
        getattr(getattr(one, "data", None), "inner", None)
        for one in list_field(unit.node, "activation_restrictions")
    ]
    if len(asked) != 1 or tag_of(asked[0]) != "SourceMatchesFilter":
        return False
    of_it = getattr(asked[0], "filter", None)
    plain = not list_field(of_it, "properties") and filter_controller(of_it) is None
    return plain and list(list_field(of_it, "type_filters")) == ["Creature"]


def _repeats_once(unit: AbilityUnit) -> bool:
    """:attr:`ManaLink.again`: whether the line's process is done once more where a
    condition holds then ("Then if an opponent controls more lands than you, repeat this
    process once")."""
    said = (getattr(one, "repeat_until", None) for one in unit.iter_typed())
    return any(
        tag_of(one) == "WhileCondition"
        and isinstance(getattr(one.data, "max_iterations", None), int)
        for one in said
        if isinstance(one, TypedMirrorNode)
    )


#: The facts a search takes from the put that decides where its land goes
#: (:func:`_decided_facts`): the arm it sits in and that arm's condition, with
#: what the condition is.
_DECIDED: tuple[str, ...] = (
    "branch",
    "conditional",
    "own_condition",
    "condition",
    "condition_reads",
)


def _decided_facts(
    tree: ConceptTree, put: object, at_put: dict[str, Any]
) -> dict[str, Any]:
    """What a search takes from the put that decides where its land goes
    (``at_put``, the put's derived facts): its exclusive outcomes, and the
    condition that gives that put's arm, which gates the land's arrival
    ("If you control a Dragon, put that card onto the battlefield tapped
    instead" — Embermouth Sentinel). A condition that asks what was
    revealed (the record's ``random_or_revealed``: "Put it onto the
    battlefield tapped if it's a land card" — Archdruid's Charm, whose
    searcher picks the card, CR 701.23a) is not taken: the card a search's
    own player finds is their free choice, read as the outcome best for the
    thing counted (the glossary's free choice), so the number keeps its
    reading of the search alone, which the slice that weighs "otherwise"
    must keep."""
    found = terms.site(tree, put)
    revealed = found is not None and any(
        cond.asks == _SHOWN for cond in found.record.conditions
    )
    keep = ("branch",) if revealed else _DECIDED
    return {fact: at_put[fact] for fact in keep}


def _required(
    tree: ConceptTree, found: terms.Site | None, link: ManaLink
) -> terms.Site:
    """The record a link is read at, or the raise of :func:`_record_facts`."""
    if found is None:
        msg = f"{tree.name}: a mana link ({link.verb}) with no terms record"
        raise LookupError(msg)
    return found


def _keyword_facts(tree: ConceptTree, link: ManaLink) -> dict[str, Any]:
    """A keyword's own link's facts (firebending's), at its keyword's record
    (``terms.KEYWORD_TERMS``); raises where there is none, as
    :func:`_record_facts`."""
    found = _required(tree, terms.keyword_site(tree, link.verb), link)
    return legacy.mana_facts(
        legacy.ManaRead(
            site=found, unit=None, root=None, node=None, link=link, own=False
        ),
        share=counted_share(link),
    )


def mana_links(tree: ConceptTree) -> tuple[ManaLink, ...]:
    """Every way one tree's text makes mana or a land available. Walked once a
    tree (``reads.memo_on``): the card read and the labels share it."""
    return memo_on(tree, "_xw_mana_links", _held_links)


def _untapped_by_others(
    tree: ConceptTree, links: tuple[ManaLink, ...]
) -> tuple[ManaLink, ...]:
    """The card's own {T} mana made again on each other player's turn: "Untap this
    artifact during each other player's untap step" (CR 502.3), on that static's unit.
    """
    found = next(
        (
            (index, unit)
            for index, unit in enumerate(tree.units)
            if unit.origin == "static"
            and static_mode_tag(unit.node) == UNTAPS_WITH_OTHERS
            and tag_of(getattr(unit.node, "affected", None)) == "SelfRef"
        ),
        None,
    )
    if found is None:
        return ()
    key = ability_key(tree, *found)
    return tuple(
        replace(link, ability=key, their_turn=True)
        for link in links
        if link.tap and link.repeatable and link.delivery == "activated"
    )


def _held_links(tree: ConceptTree) -> tuple[ManaLink, ...]:
    """:func:`_tree_links`, none repeating where the card itself keeps every
    ability of it from coming every turn (``deaths.card_blockers``: "This
    artifact doesn't untap during your untap step" — Mana Vault, Basalt
    Monolith; crew, levels, a transform). The conservative rule's card test
    (Dan's decision, 2026-11-29)."""
    links = _tree_links(tree)
    links = (*links, *_untapped_by_others(tree, links))
    # an upkeep cost is no limit on mana it pays itself ("Cumulative
    # upkeep—Add {R}" — Braid of Fire)
    held = set(card_blockers(tree)) - {"it asks an upkeep cost"}
    if not held:
        return links

    def holds(link: ManaLink) -> bool:
        # crew makes the card a creature to attack; a mana ability works
        # without it (Cultivator's Caravan), an attack trigger does not
        # (Lumbering Worldwagon)
        attacks = "attacks" in link.delivery or bool(link.combat)
        return bool(held - {"it needs crew"}) or attacks

    return tuple(
        replace(link, repeatable=False) if link.repeatable and holds(link) else link
        for link in links
    )


#: The layouts whose second face the card reaches only by transforming or
#: flipping it (CR 712.2, 712.8). A modal double-faced card is no such card:
#: it can be played as a land with a land face up (CR 712.9), and either face
#: cast (the lane's reading of CR 712.3).
_TURNED_LAYOUTS: frozenset[str] = frozenset({"transform", "flip", "meld"})


@card_read("mana_links")
def card_mana_links(card: dict) -> tuple[ManaLink, ...]:
    """:func:`mana_links` over every face's tree of ``card``; a link on a face
    the card reaches only by transforming says so (``back_face``). Then the
    tapped entry of each face played as a land drop
    (:func:`_tapped_entry_links`)."""
    front = str(card.get("name") or "").split(" // ")[0]
    turned = card.get("layout") in _TURNED_LAYOUTS
    trees = trees_for(dict(card))
    made = tuple(
        replace(
            link,
            back_face=True,
            unpriced=tuple(dict.fromkeys((*link.unpriced, "it transforms first"))),
        )
        if turned and tree.name != front
        else link
        for tree in trees
        for link in as_often(of_its_half(tree, mana_links(tree)), "amount")
    )
    played = [t for t in land_drop_faces(card) if played_as_a_land(t)]
    if not played:
        return made
    taken = any(c.when == "enters" and not c.returned for c in card_land_costs(card))
    word = BOUNCE_WORD if taken else ""
    return made + tuple(
        link
        for tree in played
        for link in of_its_half(
            tree,
            (
                *_tapped_entry_links(tree, word),
                *_fetched_entry_links(tree, made),
                *_kept_entry_links(tree),
                *_bare_entry_links(tree),
            ),
        )
    )


def _tapped_entry_links(tree: ConceptTree, word: str = "") -> tuple[ManaLink, ...]:
    """The tapped entry of a face played as a land drop (CR 305.2): one
    :data:`TAPPED_ENTRY` link per replacement of the face's own that bears on
    whether it enters tapped (``card_classify.tapped_entries``, the walk
    ``card_classify.enters_untapped`` reads; a ``MayCost`` only where declining
    it taps the land: ``card_classify.untapped_key``), keyed to that
    replacement's unit (``deaths.ability_key``): one mana less than its land
    drop (``amount`` and ``net`` -1) on the turn it is played, priced by
    ``mana_impact.tapped_entry_price``. A shock land's link carries
    :data:`SHOCK_WORD` (another paid skip :data:`CHOICE_WORD`), a land whose own
    text sacrifices lands as it enters ``word``
    (:data:`BOUNCE_WORD`): each read at 0; a land whose tapped entry's kind
    has no measured as-played row carries :data:`AS_PLAYED_WORD`: 0 under the
    as-played read, the forced price still sizing it. A face reached only by
    transforming is never a land drop, nor a token's tree
    (``card_classify.land_drop_faces``)."""
    out = []
    for entry in tapped_entries(tree):
        key = untapped_key(entry)
        if key == UNTAPPED:
            continue
        if key == CHOICE:
            life = life_to_enter_untapped(entry.unit)
            words: tuple[str, ...] = (SHOCK_WORD if life else CHOICE_WORD,)
        elif word:
            words = (word,)
        elif key != ALWAYS and as_played_row(key) is None:
            words = (AS_PLAYED_WORD,)
        else:
            words = ()
        out.append(
            _entry_link(
                tree,
                ability_key(tree, entry.index, entry.unit),
                verb=entry.kind,
                enters_tapped=key == ALWAYS,
                unpriced=words,
            )
        )
    return tuple(out)


def _entry_link(
    tree: ConceptTree,
    ability: str,
    *,
    verb: str,
    delivery: str = OWN_ENTRY,
    mana_in: int = 0,
    enters_tapped: bool = False,
    unpriced: tuple[str, ...] = (),
    untaps_with: int = 0,
    till_cracked: bool = False,
) -> ManaLink:
    """One :data:`TAPPED_ENTRY` link: a mana less than the land drop on the turn the
    land is played, by the unit ``ability`` names."""
    return ManaLink(
        card=tree.name,
        kind=TAPPED_ENTRY,
        rule=KINDS[TAPPED_ENTRY],
        whose="yours",
        amount=-1,
        counted=False,
        mana_in=mana_in,
        net=-1,
        delivery=delivery,
        repeatable=False,
        tap=False,
        spends_itself=False,
        restricted="",
        lasts="",
        colors=None,
        verb=verb,
        land_source=True,
        enters_tapped=enters_tapped,
        unpriced=unpriced,
        ability=ability,
        untaps_with=untaps_with,
        till_cracked=till_cracked,
    )


def _fetched_entry_links(
    tree: ConceptTree, made: Sequence[ManaLink]
) -> tuple[ManaLink, ...]:
    """The tapped entry of the land a land drop is given up for: one
    :data:`TAPPED_ENTRY` link for an ability of the face that puts a land onto the
    battlefield TAPPED for the land itself, no land more ("{T}, Sacrifice this land:
    Search your library for a basic land card, put it onto the battlefield tapped"
    — Evolving Wilds; the same as it enters, Maestros Theater). The land taps to pay
    (CR 107.5) and the land found untaps in its controller's next untap step (CR
    502.3): the land drop gives no mana the turn it is made, as one that enters
    tapped. A face with a mana ability of its own gives that mana until it is
    cracked, ``mana_in`` what the crack asks beside: ``till_cracked`` where that crack
    is counted, else :data:`WAITS_WORD`. A land the
    same use untaps under a condition (Fabled Passage: four or more lands; Elven
    Passage: an Elf beheld) says so (:data:`UNTAPS_WORD`)."""
    mine = [link for link in made if link.card == tree.name]
    untapped = {
        ability_key(tree, index, unit): _untapping_lands(unit, concept.node)
        for index, unit in enumerate(tree.units)
        for concept in unit.effects
        if settap_state(concept.node) == "Untap"
    }
    swaps = [
        link
        for link in mine
        if link.kind == "land"
        and link.tapped
        # sacrificed, not returned to hand to be played again (Thawing Glaciers)
        and (link.spends_itself or link.delivery == "triggered:enters")
        and link.amount is not None
        and link.lands_lost >= link.amount
        # untapped whatever holds: neither price is its
        and untapped.get(link.ability, 0) is not None
    ]
    if not swaps:
        return ()
    # a land is given up once: the ability that asks the least
    swap = min(swaps, key=lambda link: link.mana_in or 0)
    taps = any(link.kind == "mana" and link.land_source for link in mine)
    counted = taps and land_uses.cracks_counted(swap.mana_in or 0)
    return (
        _entry_link(
            tree,
            swap.ability,
            verb=swap.verb,
            delivery=swap.delivery,
            mana_in=swap.mana_in or 0,
            unpriced=(
                *((WAITS_WORD,) if taps and not counted else ()),
                *((UNTAPS_WORD,) if swap.ability in untapped else ()),
            ),
            untaps_with=untapped.get(swap.ability) or 0,
            till_cracked=counted,
        ),
    )


def _untapping_lands(unit: AbilityUnit, node: object) -> int | None:
    """How many lands of yours the untap ``node`` of ``unit`` asks for (the land found
    among them), 0 where it asks something else, ``None`` where it asks nothing."""
    asked = boosts._unit_asks(unit, node)  # noqa: SLF001
    if asked is not None and asked[0] == having.LANDS:
        return asked[1]
    return 0 if any(boosts._conditions(unit, node)) else None  # noqa: SLF001


def _bare_entry_links(tree: ConceptTree) -> tuple[ManaLink, ...]:
    """The :data:`BARE` link of a land that makes mana only of a colour among permanents
    of yours, any of them; none where another of its abilities makes mana of its own
    (Plaza of Heroes' {C}) or it asks a kind of permanent."""
    made = [
        (ability_key(tree, index, unit), getattr(node, "produced", None))
        for index, unit in enumerate(tree.units)
        for node in iter_typed_nodes(unit.node)
        if tag_of(node) == "Mana"
    ]
    asked = [
        getattr(produced, "filter", None)
        for _ability, produced in made
        if tag_of(produced) == "AnyOneColorAmongPermanents"
    ]
    if not made or len(asked) < len(made):
        return ()
    if any(
        filter_controller(one) != "You"
        or list_field(one, "properties")
        or list(list_field(one, "type_filters")) != ["Permanent"]
        for one in asked
    ):
        return ()
    return (_entry_link(tree, made[0][0], verb=BARE, delivery="activated"),)


def _kept_entry_links(tree: ConceptTree) -> tuple[ManaLink, ...]:
    """The payment that keeps a land as it enters: one :data:`TAPPED_ENTRY` link per
    trigger of the face's own arrival that sacrifices it "unless you" pay mana
    (Gateway Plaza) or tap a permanent that may be a land of yours (Command Bridge;
    :data:`TAPS_WORD`). "[Do something] unless [a player does something else]" is
    "[A player may do something else]. If [that player doesn't], [do something]"
    (CR 118.12a): a player who plays the land pays, so the price is the ``mana_in``
    paid, or the one land tapped, and never the land. Any other payment keeps its
    own reading (a land returned or given up: :func:`card_land_costs`)."""
    out = []
    for index, unit in enumerate(tree.units):
        if unit.trigger_event != "enters":
            continue
        for concept in unit.effects:
            node = concept.node
            unless = unless_pay_of(unit.node, node)
            if (
                unless is None
                or tag_of(node) != "Sacrifice"
                or tag_of(getattr(node, "target", None)) != "SelfRef"
                or effect_decided_by_another(unit.node, node)
            ):
                continue
            cost = getattr(unless, "cost", None)
            asked = cost_mana_asked(cost) if tag_of(cost) == "Mana" else 0
            taps = tag_of(cost) == "TapCreatures" and _LAND_TYPES & set(
                filter_core_types(getattr(cost, "filter", None))
            )
            if asked or taps:
                out.append(
                    _entry_link(
                        tree,
                        ability_key(tree, index, unit),
                        verb=KEPT,
                        delivery="triggered:enters",
                        mana_in=asked or 1,
                        unpriced=(TAPS_WORD,) if taps else (),
                    )
                )
    return tuple(out)
