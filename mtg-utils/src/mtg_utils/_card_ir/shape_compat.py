"""Shapes phase renamed, written back on the raw face records before strict load.

Unlike the misread corrections beside it (``branches``, ``dropped_keywords``), a row
here is no misparse: phase's new shape is right, and only expresses the same fact
in a form the reads don't key. Where one rename reaches more reads than a shared
walk can cover, the record also carries the old form every read already knows.

* **The owner of a card put into a graveyard.** A card put into a graveyard goes
  to its owner's (CR 400.3), so phase types a trigger's "put into your graveyard"
  ("Whenever a nontoken creature is put into your graveyard from the battlefield"
  — Bridge from Below; "Whenever one or more land cards are put into your
  graveyard from anywhere" — Titania, Voice of Gaea) as an ``Owned{controller}``
  property on a watched-card filter with no controller. The death, land-to-
  graveyard and type payoffs read the watched card's side off its
  ``controller`` (about 140 reads), so the owner is copied there, beside the
  ``Owned`` property it keeps; the same for "Whenever a permanent is returned
  to your hand" (Azorius Aethermage, phase v0.131.0). Only for a zone change
  into a graveyard or a hand: "a spell you don't own" (Don Andres, the
  Renegade) and a replacement's "a card an opponent owns" (Leyline of the Void)
  are read by their owner.
  ``test_graveyard_owner_controller_canary`` fails once phase writes the
  controller itself again.
* **A targeted object and what is attached to it.** "Destroy target creature
  with flying and all Equipment attached to that creature" (Eaten by Spiders),
  "Exile target attacking creature and all Equipment attached to it" (Soul
  Nova), "Return target creature … and each Aura attached to it to their owners'
  hands" (Portal of Sanctuary, Word of Undoing): phase v0.118.0 writes a
  ``TargetOnly`` of the object, then ONE mass verb (``DestroyAll`` /
  ``ChangeZoneAll`` / ``BounceAll``) over ``Or[ParentTarget, <the Equipment or
  Aura attached to it>]``. The removal, exile, bounce and enters reads key the
  targeted verb, so the object's arm is written back as that verb on the
  ``TargetOnly`` (``Destroy`` / ``ChangeZone`` / ``Bounce`` of the target), and
  the mass verb keeps the attached arm. ``test_targeted_and_attached_canary``
  fails once phase writes the targeted verb itself again.
* **A counted amount floored at zero.** "+X/+X, where X is the number of
  creatures you control" (Craterhoof Behemoth), "+1/+1 for each card in your
  graveyard" (Bonehoard): phase v0.131.0 wraps the counted quantity in
  ``ClampMin{minimum: 0, inner}`` (a count is never negative, so the floor
  changes no read). The pump, anthem, damage and draw reads take the count off
  the amount itself (about 530 sites in the corpus), so the wrapper is removed.
  A floor over an expression (an ``Offset``'s "X minus 2", a ``Difference``)
  stays: phase wrote the ``Offset`` one before, and the slot takes no bare
  expression; so does a perpetual +X/+X's (Rothga, Bonded Engulfer), since v0.155.0.
  ``test_zero_floor_canary`` fails once phase stops wrapping the count.
* **Hexproof spelled out.** "Enchanted creature can't be the target of spells
  or abilities your opponents control" (Canopy Cover, Shielding Plax) and the
  same words granted for a turn (Vines of Vastwood, Veilstone Amulet) are what
  hexproof means (CR 702.11b). Phase v0.131.0 types them as a
  ``CantBeTargeted{who: Opponents}`` static mode, alone or under an
  ``AddStaticMode`` modification, where it wrote ``AddKeyword{Hexproof}``. The
  protection, keyword-grant and team-buff reads key the keyword, so it is
  written back. ``who: AllPlayers`` (Ground Seal's graveyard cards) is no
  hexproof and stays. ``test_spelled_out_hexproof_canary`` fails once phase
  writes the keyword again.
* **A target its owner shuffles into their library.** "The owner of target
  permanent shuffles it into their library, then …" (Chaos Warp, Oblation,
  Audacious Swap), "shuffle target card from a graveyard into its owner's
  library" (Turn the Earth): phase v0.131.0 writes a ``TargetOnly`` of the
  object, a ``ChangeZoneAll`` of ``ParentTarget`` into the library, then the
  shuffle and what follows on ``ScopedPlayer`` under an owner
  ``TrackedSetPossessor`` scope. The removal, draw, reveal and cheat reads key
  the targeted ``ChangeZone`` (``owner_library``) and a ``ParentTargetOwner``
  player, so both are written back. ``test_owner_shuffles_target_canary``
  fails once phase writes the targeted move itself again.
* **A graveyard arrival "from anywhere other than the battlefield".** "Whenever
  a Lhurgoyf permanent card is put into your graveyard from anywhere other than
  the battlefield" (Disa the Restless): phase v0.131.0 types the trigger as a
  ``ChangesZone`` into the graveyard whose one ``zone_change_clauses`` entry
  holds the watched card and the ``NotEquals`` origin, with no ``valid_card`` of
  its own. Every graveyard-arrival read takes the watched card off the trigger,
  so the clause's is copied there (its origin stays unset, the form of "from
  anywhere": the card has an owner and no controller, CR 108.4, and "dies" is
  from the battlefield alone, CR 700.4).
  ``test_single_clause_arrival_canary`` fails once phase writes the watched
  card on the trigger.
* **The card itself, owned by you.** "When this creature is put into your
  graveyard from the battlefield" (Zodiac Dragon, Brood of Cockroaches,
  Enigma Sphinx): phase v0.131.0 types the watched card as ``And[SelfRef, a
  card you own]`` — the owner of "your graveyard" (CR 400.3) — where it wrote
  ``SelfRef``. The self-trigger reads (a card's own death, its own return) key
  the bare ``SelfRef``, which is written back.
  ``test_self_owned_by_you_canary`` fails once phase writes it again.

* **One instruction's tokens.** "Create a 1/1 green Snake creature token, a 2/2
  green Wolf creature token, and a 3/3 green Elephant creature token" (Bestial
  Menace), Wurmcoil Engine's two Wurms: phase v0.148.0 writes the first token's
  ``Token`` and the others in its ``additional_members`` (one event makes them
  all), where it wrote a ``sub_ability`` chain with one ``Token`` a step. The
  token, body, artifact and Treasure reads walk the chain, so each member is
  written back as its own step, ahead of what follows the instruction.
  ``test_one_instructions_tokens_canary`` fails once phase writes the chain again.
* **The death of a creature the ability named.** "When that creature dies this
  turn, you draw a card" (A Good Day to Die, Searing Blood): phase v0.148.0
  writes a ``CreateDelayedTrigger`` on a ``WheneverEvent`` whose trigger watches
  ``ParentTargetSlot{0}`` go from the battlefield to a graveyard — what "dies"
  means (CR 700.4) — where it wrote ``WhenDies{ParentTarget}``, as it still does
  for others of the same words (Adarkar Valkyrie). Written back as ``WhenDies``.
  ``test_named_death_canary`` fails once phase writes it again.
* **A card you don't own.** "Permanents you don't own" (Agent of Treachery),
  "cards you don't own" (Gonti, Night Minister): phase v0.148.0 writes
  ``Not{Owned{You}}`` where it wrote ``Owned{Opponent}``. The theft and steal
  reads key the owner, so it is written back: a card in a game is yours or
  another player's, and the reads ask only which. One arm of an ``AnyOf`` ("from
  anywhere other than your hand" — Savvy Trader) stays: phase never wrote an
  owner there.
  ``test_not_owned_by_you_canary`` fails once phase writes the owner again.
* **"That much" of a prevented damage, of a life gain.** "Prevent that damage
  and put that many +1/+1 counters on him" (Anti-Venom, Horrifying Healer):
  phase v0.148.0 names the quantity ``PreventionDamageAmount`` where it wrote the
  event's own amount (``EventContextAmount``); "X is the amount of life you
  gained" of the gain that triggered (Hurska Sweet-Tooth) is a
  ``LifeGained{TriggeringEvent}`` where it wrote the whole turn's. Both are the
  event's amount, which about twenty reads key, so both are written so.
  ``test_event_amount_canary`` fails once phase writes it itself.
* **X untapped permanents tapped as a cost.** "Tap X untapped artifacts you
  control" (Secluded Starforge): phase v0.148.0 writes ``TapCreatures``'
  requirement as ``announced_x`` where it wrote a ``count`` of 4294967295, the
  number it still writes for X in every other cost. Written back.
  ``test_tapped_x_canary`` fails once phase writes the count again.
* **What a mana may be spent on.** "Only to cast noncreature spells" (Chandra,
  Chill of Compliance), "only to cast kicked spells" (Elfhame Druid): phase
  v0.148.0 moved the two words from ``SpellType`` to ``SpellProperty``, and "a
  multicolored spell" (Pillar of the Paruns) to ``SpellWithColorCount{GE 2}``.
  The three are written back as the ``SpellType`` they were. The properties phase
  parked before (your commander, spells you don't own, "with no abilities") stay
  in the new form. ``test_spell_property_canary`` fails once phase writes the
  spell type again.
* **Modes and players phase gave a field.** "You may look at the top card of
  your library any time" (``MayLookAtTopOfLibrary{library: You}``), "whenever a
  creature you control explores" (``Explored`` with no kind of card named) and
  the defending player of an attack (``DefendingPlayer{reading: AsDeclared}`` in
  a filter's ``controller``, an attack destination's ``player``): each was the
  bare name, and is written back where the new field says only what the name
  did. Another player's library (Xanathar, Guild Kingpin) and an explore that
  revealed a land (Nicanzil, Current Conductor) keep the new form.
  ``test_bare_names_canary`` fails once phase writes the bare name again.
* **Who pays, who chose, what rule is off.** "Sacrifice it unless you tap an
  untapped permanent you control" (Command Bridge): phase v0.155.0 names the payer
  ``OriginalController``, you whoever controls the instruction by then, where it wrote
  ``Controller``. "The chosen number" of your own choice (Expel the Interlopers) is a
  ``PlayerChosenNumber{player: Controller}`` where it wrote ``ChosenNumber``, and "you
  don't lose the game for having 0 or less life" (Phyrexian Unlife) a
  ``RuleModExemption{ZeroLife}`` where it wrote ``CantLoseTheGame``. "Its controller
  sacrifices it" (Killing Wave) is the ``ParentTarget`` and a permanent its controller
  controls, which CR 701.21a says of every sacrifice, where it wrote the first alone.
  "Choose any target" (Comet Storm) is what CR 115.4 lists, spelled out, where it wrote
  ``Any``, as it still does of damage dealt to any target.
  The cost, board, life and removal reads key the old names, so each is written back.
  ``test_renamed_node_canary`` fails once phase writes them again.
* **A turn or a first time that is a part of the event.** "Whenever you gain life
  during your turn" (Vampire Scrivener): phase v0.155.0 writes the turn as an
  ``EventTime`` over ``DuringPlayersTurn``, asked as the event happens and not again as
  the ability resolves (CR 603.4 is about an "if"), where it wrote the trigger's
  ``constraint``; "for the first time each turn" of a card that changes zones
  (Crawling Sensation) is a ``zone_change_occurrence`` where it wrote ``OncePerTurn``.
  The trigger reads take the limit off the constraint, and a turn beside another limit
  off a plain condition, so both are written there.
  "A creature dealt damage by this creature this turn dies" (Sengir Vampire) is an
  ``EventTime`` too, where the damage stood as the condition itself.
  ``test_turn_of_the_event_canary``, ``test_first_time_each_turn_canary`` and
  ``test_dealt_damage_of_the_event_canary`` fail once phase writes them so again.
* **A cast offered for its own price.** "You may cast that card" (Chandra, Torch of
  Defiance): phase v0.155.0 writes a ``CastFromZone`` with the driver
  ``DuringResolution`` and no ``optional``, where it marked the clause optional. The
  reads tell an offer by that mark, and a card cast for its mana cost as an ability
  resolves is never forced on its caster here, so it is written back. A cast without
  paying keeps the mark phase gives it. ``test_paid_offer_canary`` fails once phase
  marks it again.

A tag phase no longer writes at all cannot be written back: the strict load
refuses it (``mirror.loader``). Those the reads learn (``docs/phase-pin-bump.md``,
v0.148.0).

Pure functions over plain dicts; nothing here reads the mirror or a tree.
"""

from __future__ import annotations

import copy
from collections.abc import Iterator

_TRIGGER_KEYS = ("triggers", "trigger")


def _owner_only_arms(filt: object) -> Iterator[tuple[dict, str]]:
    """Each ``Typed`` arm of a watched-card filter (``Or`` / ``And`` arms too) that
    names its card's owner and no controller, with that owner."""
    if not isinstance(filt, dict):
        return
    if filt.get("type") in ("Or", "And"):
        for sub in filt.get("filters") or ():
            yield from _owner_only_arms(sub)
        return
    if filt.get("type") != "Typed" or filt.get("controller") is not None:
        return
    for prop in filt.get("properties") or ():
        if isinstance(prop, dict) and prop.get("type") == "Owned":
            owner = prop.get("controller")
            if isinstance(owner, str):
                yield filt, owner
            return


#: The zones a card goes to its owner's (CR 400.3) that a trigger watches by
#: "your": "put into your graveyard", "returned to your hand".
_OWNERS_ZONES = frozenset({"Graveyard", "Hand"})


def _graveyard_watched(trig: dict) -> Iterator[object]:
    """The watched-card filters of a trigger on a card put into a graveyard or a
    hand: the trigger's own ``valid_card`` for its own destination, and each
    folded zone change's into a graveyard (``zone_change_clauses``, the
    per-clause destination ``reads.trigger_zone_changes`` reads — Dreadhound)."""
    if trig.get("destination") in _OWNERS_ZONES:
        yield trig.get("valid_card")
    for clause in trig.get("zone_change_clauses") or ():
        if isinstance(clause, dict) and clause.get("destination") == "Graveyard":
            yield clause.get("valid_card")


def _single_clause_arrival(trig: dict) -> dict | None:
    """The watched card of a graveyard-arrival trigger that names it only on its
    one zone-change clause, a clause "from anywhere other than" a zone; else
    ``None``."""
    clauses = trig.get("zone_change_clauses") or ()
    if trig.get("valid_card") is not None or len(clauses) != 1:
        return None
    (clause,) = clauses
    if not isinstance(clause, dict):
        return None
    origin = clause.get("origin")
    watched = clause.get("valid_card")
    if (
        trig.get("destination") == "Graveyard"
        and clause.get("destination") == "Graveyard"
        and isinstance(origin, dict)
        and origin.get("type") == "NotEquals"
        and isinstance(watched, dict)
    ):
        return watched
    return None


def _triggers(rec: dict) -> Iterator[dict]:
    """Every trigger in ``rec``: a ``triggers`` entry, a ``trigger`` a static grants
    or a condition watches."""
    from mtg_utils._card_ir.trees import _iter_raw_dicts

    for holder in _iter_raw_dicts(rec, lambda d: any(k in d for k in _TRIGGER_KEYS)):
        for key in _TRIGGER_KEYS:
            value = holder.get(key)
            for trig in value if isinstance(value, list) else (value,):
                if isinstance(trig, dict):
                    yield trig


def _targeted_form(mass: dict, target: object) -> dict:
    """The targeted verb a mass verb over a target and its attachments restores
    for the target: ``Destroy`` / ``ChangeZone`` / ``Bounce``, keeping the mass
    verb's own fields."""
    kind = mass.get("type")
    if kind == "DestroyAll":
        return {
            "type": "Destroy",
            "target": target,
            "cant_regenerate": mass.get("cant_regenerate", False),
        }
    if kind == "ChangeZoneAll":
        return {
            "type": "ChangeZone",
            "origin": mass.get("origin"),
            "destination": mass.get("destination"),
            "target": target,
            "owner_library": False,
            "enter_transformed": False,
            "enter_tapped": False,
            "enters_attacking": False,
        }
    return {"type": "Bounce", "target": target, "destination": None}


#: The mass verbs phase writes over a target and its attachments.
_TARGETED_AND_ATTACHED_VERBS = frozenset({"DestroyAll", "ChangeZoneAll", "BounceAll"})


def _attached_to_parent(arm: object) -> bool:
    """Whether a filter arm is "the [Equipment / Aura] attached to it": an
    ``AttachedTo`` property whose host is the ``ParentTarget``."""
    if not isinstance(arm, dict):
        return False
    for prop in arm.get("properties") or ():
        if isinstance(prop, dict) and prop.get("type") == "AttachedTo":
            host = prop.get("to")
            if isinstance(host, dict):
                filt = host.get("filter")
                if isinstance(filt, dict) and filt.get("type") == "ParentTarget":
                    return True
    return False


def _heads_with_target_only(d: dict) -> bool:
    effect = d.get("effect")
    return isinstance(effect, dict) and effect.get("type") == "TargetOnly"


def _targeted_and_attached(ability: dict) -> tuple[dict, list] | None:
    """``(mass effect, attached arms)`` when the ``TargetOnly`` heading
    ``ability`` is followed by a mass verb over ``Or[ParentTarget, the
    attachments of it]``."""
    sub = ability.get("sub_ability")
    mass = sub.get("effect") if isinstance(sub, dict) else None
    if not isinstance(mass, dict):
        return None
    if mass.get("type") not in _TARGETED_AND_ATTACHED_VERBS:
        return None
    target = mass.get("target")
    if not (isinstance(target, dict) and target.get("type") == "Or"):
        return None
    arms = target.get("filters") or []
    parents = [a for a in arms if a == {"type": "ParentTarget"}]
    rest = [a for a in arms if a != {"type": "ParentTarget"}]
    if len(parents) == 1 and rest and all(_attached_to_parent(a) for a in rest):
        return mass, rest
    return None


def _copied(memo: dict[int, object], node: dict) -> dict:
    """``node``'s copy in a ``copy.deepcopy`` memo."""
    new = memo[id(node)]
    assert isinstance(new, dict)
    return new


def _write_targeted_verb(
    memo: dict[int, object], ability: dict, mass: dict, rest: list
) -> None:
    """On the copy: the targeted verb on the ``TargetOnly``, the attached arms
    left on the mass verb."""
    new_ability = _copied(memo, ability)
    new_mass = _copied(memo, mass)
    target = new_ability["effect"]["target"]
    new_ability["effect"] = _targeted_form(new_mass, target)
    attached = [memo.get(id(a), a) for a in rest]
    if len(attached) == 1:
        new_mass["target"] = attached[0]
    else:
        new_mass["target"] = {"type": "Or", "filters": attached}


def _is_zero_floor(node: object) -> bool:
    """Whether ``node`` is a count floored at zero: ``ClampMin{minimum: 0}`` over
    a ``Ref``, the quantity phase wrote bare before v0.131.0. A floored
    expression (an ``Offset``'s "X minus 2", a ``Difference`` — Doran, Besieged
    by Time) keeps its floor: the slot takes no bare expression."""
    if not (isinstance(node, dict) and node.get("type") == "ClampMin"):
        return False
    inner = node.get("inner")
    return (
        node.get("minimum") == 0
        and isinstance(inner, dict)
        and inner.get("type") == "Ref"
    )


#: The static mode phase types "can't be the target of spells or abilities your
#: opponents control" as, and the modification it wrote before.
_OPPONENTS_CANT_TARGET = {"CantBeTargeted": {"who": "Opponents"}}
_ADD_HEXPROOF = {"type": "AddKeyword", "keyword": "Hexproof"}


#: "A card you own", with nothing else said of it.
_OWNED_BY_YOU = {
    "type": "Typed",
    "controller": None,
    "type_filters": [],
    "properties": [{"type": "Owned", "controller": "You"}],
}
_SELF = {"type": "SelfRef"}


def _is_self_owned_by_you(node: dict) -> bool:
    """Whether ``node`` is ``And[SelfRef, a card you own]``."""
    arms = node.get("filters")
    return (
        node.get("type") == "And"
        and isinstance(arms, list)
        and len(arms) == 2
        and _SELF in arms
        and _OWNED_BY_YOU in arms
    )


#: A renamed node that is the same in every record, with the form it had.
_FIXED_FORMS: tuple[tuple[dict, object], ...] = (
    ({"MayLookAtTopOfLibrary": {"library": "You"}}, "MayLookAtTopOfLibrary"),
    ({"Explored": {"revealed": None}}, "Explored"),
    ({"DefendingPlayer": {"reading": "AsDeclared"}}, "DefendingPlayer"),
    # "that creature deals damage" (Thorin, Mountain-king): the dealer an earlier
    # step named, which phase writes ``Target`` on every other card
    ({"Referent": {"object": None}}, "Target"),
    ({"SpellProperty": "Noncreature"}, {"SpellType": "Noncreature"}),
    ({"SpellProperty": "Kicked"}, {"SpellType": "Kicked"}),
    (
        {"SpellWithColorCount": {"comparator": "GE", "count": 2}},
        {"SpellType": "Multicolored"},
    ),
    (
        {"type": "PreventionDamageAmount", "basis": "Offered"},
        {"type": "EventContextAmount"},
    ),
    (
        {"type": "LifeGained", "basis": "TriggeringEvent"},
        {"type": "EventContextAmount"},
    ),
    # "You don't lose the game for having 0 or less life" (Phyrexian Unlife)
    ({"RuleModExemption": {"action": "ZeroLife"}}, "CantLoseTheGame"),
    # "its controller sacrifices it" (Killing Wave)
    (
        {
            "type": "And",
            "filters": [
                {"type": "ParentTarget"},
                {
                    "type": "Typed",
                    "type_filters": ["Permanent"],
                    "controller": "ParentTargetController",
                    "properties": [],
                },
            ],
        },
        {"type": "ParentTarget"},
    ),
    # "Choose any target" (Comet Storm)
    (
        {
            "type": "Or",
            "filters": [
                {"type": "Player"},
                {
                    "type": "Typed",
                    "type_filters": [{"AnyOf": ["Creature", "Planeswalker", "Battle"]}],
                    "controller": None,
                    "properties": [],
                },
            ],
        },
        {"type": "Any"},
    ),
    # "Choose a number", your own choice (Expel the Interlopers)
    (
        {"type": "PlayerChosenNumber", "player": {"type": "Controller"}},
        {"type": "ChosenNumber"},
    ),
    # 2**32 - 1: phase's count for X in every other cost.
    ({"requirement": "announced_x"}, {"requirement": "count", "count": 4294967295}),
)

#: "You don't own", a property of a filter, and the owner it was written as.
_NOT_OWNED_BY_YOU = {"type": "Not", "prop": {"type": "Owned", "controller": "You"}}
_OWNED_BY_OPPONENT = {"type": "Owned", "controller": "Opponent"}

#: "That creature", the ability's first target, going from the battlefield to a
#: graveyard: what a delayed trigger's death watches.
_NAMED_DEATH = {
    "mode": "ChangesZone",
    "valid_card": {"type": "ParentTargetSlot", "index": 0},
    "origin": "Battlefield",
    "destination": "Graveyard",
}
#: The fields of that trigger that say nothing more of it.
_SAYS_NOTHING = (None, [], False, "Any")


def _is_named_death(node: dict) -> bool:
    """Whether ``node`` is a delayed trigger's condition "when that creature
    dies" (:data:`_NAMED_DEATH`), with nothing else asked of it."""
    trigger = node.get("trigger")
    if node.get("type") != "WheneverEvent" or not isinstance(trigger, dict):
        return False
    said = {
        key: value
        for key, value in trigger.items()
        if key != "description" and value not in _SAYS_NOTHING
    }
    return said == _NAMED_DEATH


def _token_chain(node: dict) -> dict | None:
    """An ability whose effect makes several kinds of token
    (``Token.additional_members``), one step a kind: each member the effect of a
    ``sub_ability`` of its own, what followed the instruction after the last."""
    made = node.get("effect")
    if not (isinstance(made, dict) and made.get("type") == "Token"):
        return None
    members = made.get("additional_members")
    if not members:
        return None
    rest = node.get("sub_ability")
    for member in reversed(members):
        # When a Role's creature is chosen is said on a member alone (The
        # Companion of the Wilds); a step's ``Token`` has no such field.
        made_so = {k: v for k, v in member.items() if k != "host_choice_timing"}
        # One instruction has one maker (CR 111.2: "The player who creates a token
        # is its owner"). Phase names them on the first token alone where they
        # aren't you (Overencumbered's "enchanted opponent creates …").
        if made.get("owner") and made_so.get("owner") == {"type": "Controller"}:
            made_so["owner"] = made["owner"]
        rest = {
            "kind": node.get("kind"),
            "effect": made_so,
            "cost": None,
            "sub_ability": rest,
            "duration": None,
            "description": None,
            "target_prompt": None,
            "condition": None,
            "optional_targeting": False,
            "optional": False,
            "forward_result": False,
        }
    first = {key: v for key, v in made.items() if key != "additional_members"}
    return {**node, "effect": first, "sub_ability": rest}


#: Who pays for "unless you pay", and who it was written as.
_YOU_PAY, _YOU = {"type": "OriginalController"}, {"type": "Controller"}

#: The limit a trigger has for the player in whose turn its event is.
_TURN_LIMITS = {
    "Controller": "OnlyDuringYourTurn",
    "Opponent": "OnlyDuringOpponentsTurn",
}


#: What a dying creature was dealt this turn, a part of the event too.
_BY_DAMAGE = frozenset({"DealtDamageBySourceThisTurn", "DealtDamageThisTurnBySource"})


def _turn_of_the_event(cond: object) -> dict | None:
    """ "... during your turn", a part of the event, as the condition it holds."""
    if not isinstance(cond, dict) or cond.get("type") != "EventTime":
        return None
    asked = cond["condition"]
    return asked if asked["type"] == "DuringPlayersTurn" else None


def _limited_event(trig: dict) -> dict | None:
    """The trigger ``trig`` with what limits its event in the fields it had: a turn as
    its ``constraint``, the first time each turn as ``OncePerTurn``, and the turn beside
    another constraint as its condition (Interface Ace), but for a step's: "your second
    main phase" is the event itself (Acrobatic Cheerleader). ``None`` with no such
    limit."""
    asked = trig.get("condition") or {}
    parts = asked["conditions"] if asked.get("type") == "And" else [asked]
    turns = [turn for part in parts if (turn := _turn_of_the_event(part))]
    first = trig.get("zone_change_occurrence") == "FirstEachTurn"
    if not turns and not first:
        return None
    rest = [part for part in parts if part and _turn_of_the_event(part) is None]
    limit = (trig.get("constraint") or {}).get("type")
    if first:
        whose = [who for who, said in _TURN_LIMITS.items() if said == limit]
        turns += [{"type": "DuringPlayersTurn", "player": {"type": w}} for w in whose]
        limit = "OncePerTurn"
    for turn in turns:
        said = _TURN_LIMITS.get(turn["player"]["type"])
        limit = limit or said
        if (said is None or limit != said) and trig.get("mode") != "Phase":
            rest.append(turn)
    out = {k: v for k, v in trig.items() if k != "zone_change_occurrence"}
    both = {"type": "And", "conditions": rest}
    out["condition"] = both if len(rest) > 1 else next(iter(rest), None)
    if limit != (trig.get("constraint") or {}).get("type"):
        out["constraint"] = {"type": limit}
    return out


def _is_a_paid_offer(node: dict) -> bool:
    """Whether ``node`` is a clause that offers a cast as it resolves for the card's
    own mana cost, with no word that it is an offer."""
    effect = node.get("effect")
    return (
        isinstance(effect, dict)
        and effect.get("type") == "CastFromZone"
        and effect.get("driver") == "DuringResolution"
        and effect.get("without_paying_mana_cost") is False
        and not effect.get("alt_ability_cost")
        and node.get("optional") is False
    )


def _node_form(node: dict) -> object:
    """The old form of one renamed node, or ``None`` when it is none of them: a
    zero floor's count, the card itself owned by you, a node with one fixed old
    form (:data:`_FIXED_FORMS`), a named creature's death, one instruction's
    several tokens, a trigger whose event is limited (:func:`_limited_event`) or is
    the death of what was dealt damage, who
    pays for an "unless", a spelled-out hexproof's keyword (the modification, or the
    static whose own mode it is)."""
    if _is_zero_floor(node):
        return node["inner"]
    if _is_self_owned_by_you(node):
        return dict(_SELF)
    if len(node) <= 2:  # every fixed form's size
        for new, old in _FIXED_FORMS:
            if node == new:
                return copy.deepcopy(old)
    if _is_named_death(node):
        return {
            "type": "WhenDies",
            "filter": {"type": "ParentTarget"},
            "lifetime": "ThisTurn",
        }
    chain = _token_chain(node)
    if chain is not None:
        return chain
    if _is_a_paid_offer(node):
        return {**node, "optional": True}
    if node.get("type") == "EventTime" and node["condition"]["type"] in _BY_DAMAGE:
        return node["condition"]
    if node.get("payer") == _YOU_PAY:
        return {**node, "payer": dict(_YOU)}
    if "execute" in node and (limited := _limited_event(node)) is not None:
        return limited
    asks = node.get("properties")
    if isinstance(asks, list) and _NOT_OWNED_BY_YOU in asks:
        return {
            **node,
            "properties": [
                dict(_OWNED_BY_OPPONENT) if p == _NOT_OWNED_BY_YOU else p for p in asks
            ],
        }
    if node.get("mode") != _OPPONENTS_CANT_TARGET:
        return None
    if node.get("type") == "AddStaticMode":
        return dict(_ADD_HEXPROOF)
    mods = node.get("modifications")
    if isinstance(mods, list):
        return {
            **node,
            "mode": "Continuous",
            "modifications": [*mods, dict(_ADD_HEXPROOF)],
        }
    return None


def _with_node_forms(node: object) -> object:
    """``node`` with each renamed node (:func:`_node_form`) in its old form; the
    same object when it holds none."""
    if isinstance(node, dict):
        form = _node_form(node)
        if form is not None:
            return _with_node_forms(form)
        out = None
        perpetual = node.get("kind") == "ModifyPowerToughness"
        for key, value in node.items():
            if perpetual and _is_zero_floor(value):
                continue  # phase has the slot with no bare count (Rothga)
            new = _with_node_forms(value)
            if new is not value:
                if out is None:
                    out = dict(node)
                out[key] = new
        return node if out is None else out
    if isinstance(node, list):
        items = None
        for i, value in enumerate(node):
            form = _with_node_forms(value)
            if form is not value:
                if items is None:
                    items = list(node)
                items[i] = form
        return node if items is None else items
    return node


def _owner_shuffle(ability: dict) -> tuple[dict, dict] | None:
    """``(the move's wrapper, the shuffle's wrapper)`` when the ``TargetOnly``
    heading ``ability`` is followed by a ``ChangeZoneAll`` of ``ParentTarget``
    into the library, then a step scoped to that card's owner."""
    move = ability.get("sub_ability")
    if not isinstance(move, dict):
        return None
    mass = move.get("effect")
    if not (
        isinstance(mass, dict)
        and mass.get("type") == "ChangeZoneAll"
        and mass.get("destination") == "Library"
        and mass.get("target") == {"type": "ParentTarget"}
    ):
        return None
    after = move.get("sub_ability")
    if not isinstance(after, dict):
        return None
    scope = after.get("player_scope")
    if (
        isinstance(scope, dict)
        and scope.get("type") == "TrackedSetPossessor"
        and scope.get("possession") == "Owner"
    ):
        return move, after
    return None


def _write_owner_shuffle(
    memo: dict[int, object], ability: dict, move: dict, after: dict
) -> None:
    """On the copy: the targeted move written back, its owner named
    ``ParentTargetOwner``."""
    from mtg_utils._card_ir.trees import _iter_raw_dicts

    new_ability = _copied(memo, ability)
    new_after = _copied(memo, after)
    mass = _copied(memo, move)["effect"]
    new_ability["effect"] = {
        **_targeted_form(mass, new_ability["effect"]["target"]),
        "owner_library": True,
    }
    new_ability.pop("declares_chosen_group", None)
    new_ability["sub_ability"] = new_after
    del new_after["player_scope"]
    for node in list(_iter_raw_dicts(new_after, lambda _d: True)):
        if node == {"type": "ScopedPlayer"}:
            node["type"] = "ParentTargetOwner"
        elif node.get("condition") == {"type": "HasObjectTarget"}:
            node["condition"] = None


def restore_renamed_shapes(rec: dict) -> dict:
    """``rec`` with each renamed shape written in its old form — in place of the
    new one, or beside it where the reads take both (the owner copied onto
    ``controller``); a copy when any, never the input."""
    from mtg_utils._card_ir.trees import _iter_raw_dicts

    forms = _with_node_forms(rec)
    assert isinstance(forms, dict)
    heads = list(_iter_raw_dicts(forms, _heads_with_target_only))
    attached = [(a, *found) for a in heads if (found := _targeted_and_attached(a))]
    shuffles = [(a, *found) for a in heads if (found := _owner_shuffle(a))]
    triggers = list(_triggers(forms))
    arrivals = [
        (trig, watched)
        for trig in triggers
        if (watched := _single_clause_arrival(trig)) is not None
    ]
    owned = [
        (arm, owner)
        for trig in triggers
        for filt in _graveyard_watched(trig)
        for arm, owner in _owner_only_arms(filt)
    ]
    if not (attached or shuffles or arrivals or owned):
        return forms
    memo: dict[int, object] = {}
    out = copy.deepcopy(forms, memo)
    for ability, mass, rest in attached:
        _write_targeted_verb(memo, ability, mass, rest)
    for ability, move, after in shuffles:
        _write_owner_shuffle(memo, ability, move, after)
    for arm, owner in owned:
        _copied(memo, arm)["controller"] = owner
    # After the owner is copied: the trigger's watched card is the clause's.
    for trig, watched in arrivals:
        _copied(memo, trig)["valid_card"] = copy.deepcopy(_copied(memo, watched))
    return out
