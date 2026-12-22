"""A sentence phase leaves unparsed, or parses without the words that govern it,
written in phase's own typed form on the raw face records.

The stage before ``misparsed_shapes`` (same place in the pipeline, same rule: a row
is keyed on phase's structure, a parked node or a line with a part missing, and
never on a card's name). The words are read once, here, by
``clause_grammar.parked_*``; every read after it sees a typed node. Each row names
the canary that fails once phase types the sentence itself.

* **An "instead" phase parks.** "Draw two cards. If the sacrificed creature was
  legendary, draw three cards instead" (Nasty End) is the first instruction, then an
  ``Unimplemented`` ``instead_condition``. An effect that uses "instead" is a
  replacement effect (CR 614.1a): one of the two happens. Written as phase writes
  every other (Burning Hands: ``ConditionInstead`` over the instruction that replaces
  it), for the guards and instructions ``clause_grammar.parked_instead`` reads; the
  arm an optional additional cost buys (Dragon's Fire's behold) as phase writes
  Voltage Surge's, ``AdditionalCostPaidInstead``. ``test_parked_instead_canary``.
* **"That creature", chosen before.** "Choose target creature you don't control. Each
  creature you control that's a Wolf or a Werewolf deals damage equal to its power to
  that creature" (Moonlight Hunt) names a trigger's object where there is none: the
  recipient is the target chosen, phase's ``ParentTarget`` (Missy).
  ``test_a_chosen_recipient_canary``.
* **A parked line that sizes one creature.** "During your turn, ~ is a Bear with base
  power and toughness 4/2" (Circle of the Moon Druid) is Snowmelt Stag's static;
  "Equipped creature gets ~/~" is "+2/+2" with the "+2" taken for the short name of
  +2 Mace, read off its printed line. ``test_parked_size_canary``.
* **The two arms of an Aura's static.** "As long as another player controls enchanted
  creature, it can't attack or block. Otherwise, this Aura has umbra armor" (Dog
  Umbra) and "Enchanted creature gets +2/+2 as long as it's a Human. Otherwise, it
  can't attack or block" (Bonds of Faith) keep the other arm and lose the lock. The
  lock is written as Pacifism's two statics. Dog Umbra's arms differ by who controls
  the enchanted creature, so the locks name an opponent's in ``affected``. Bonds of
  Faith's differ by what it is, which phase writes as a condition (Gift of Fangs):
  ``RecipientMatchesFilter`` on the kept arm, its ``Not`` on the locks.
  ``test_two_armed_aura_static_canary``.
* **A lock beside a granted ability that names its granter.** "Enchanted creature
  can't attack or block and has "{7}: ~'s controller sacrifices it ..."" (Hold for
  Ransom) is one parked line. The lock is written as Pacifism's, the grant stays
  parked under its own words. ``test_lock_beside_a_parked_grant_canary``.
* **"When it connives this way, ..."** (Psychic Pickpocket, Obscura Interceptor) is a
  reflexive triggered ability (CR 603.12), which phase types as a ``WhenYouDo``
  sentence (Dream Eater). ``test_parked_reflexive_return_canary``.
* **Two instructions joined by "and".** "gain 5 life and incubate 5" (Tangled
  Skyline), "lose 1 life and mills a card" (Krydle of Baldur's Gate), "gain 3 life and
  suspect up to one target creature an opponent controls" (Absolving Lammasu): two
  effect nodes in a chain. ``test_joined_instructions_canary``.
* **A mill before "then" dropped.** "mill two cards, then this creature gets +X/+X"
  (Stubborn Burrowfiend) keeps the pump alone: the ``Mill`` is written before it, the
  pump on the card itself. ``test_mill_before_a_pump_canary``.
* **A trigger's "if <guard>, <instruction>" parked whole.** "When you cast this spell,
  if {C} was spent to cast it, create two ..." (Drowner of Truth), "if an opponent
  cast a blue and/or black spell this turn, look at the top four cards ..."
  (Sandstalker Moloch): an intervening "if" (CR 603.4), so the guard is the trigger's
  ``condition`` (the paid mana in phase's own worded ``ManaSpentCondition``,
  Boromir's; the opponents' spells counted, Veil of Summer's), the instruction its
  body (Basking Broodscale's token, Boughside Wanderers' ``Dig``).
  ``test_a_guarded_instruction_canary``.
* **A chosen pair split from what it does.** "Choose target creature you control and
  target creature an opponent controls. Delirium: ... put two +1/+1 counters on the
  creature you control. The creature you control deals damage equal to its power to the
  creature an opponent controls" (Beastie Beatdown) is two abilities: one chain again,
  as Hog-Monkey Rampage's, each instruction on its slot of the pair.
  ``test_a_chosen_pair_canary``.
"""

from __future__ import annotations

import copy
import itertools
import json
import re
from collections.abc import Iterator

from mtg_utils._card_ir.clause_grammar import (
    ParkedInstead,
    counters_on_the_chosen,
    guarded_instruction,
    lock_beside_a_grant,
    mill_then,
    parked_instead,
    parked_pair,
    printed_boost,
    reflexive_return,
    two_armed_static,
    your_turn_size,
)

_INSTEAD_LABELS = frozenset(
    {"instead_condition", "target_has_unknown_keyword_condition"}
)
_PAIR_LABEL = "unparsed_verb_arguments"
_ENCHANTED = {"type": "EnchantedBy"}
_TO_THE_TRIGGERING = {"type": "Shared", "data": {"type": "TriggeringSource"}}


def _parked(body: object, labels: frozenset[str] | set[str]) -> str | None:
    """The words of ``body``'s effect where phase parks it under one of
    ``labels``, else ``None``."""
    effect = body.get("effect") if isinstance(body, dict) else None
    if isinstance(effect, dict) and effect.get("type") == "Unimplemented":
        words = effect.get("description")
        if effect.get("name") in labels and isinstance(words, str):
            return words
    return None


def _links(head: object) -> Iterator[dict]:
    """``head`` and each body of its ``sub_ability`` chain."""
    while isinstance(head, dict):
        yield head
        head = head.get("sub_ability")


def _heads(rec: dict) -> Iterator[tuple[dict, str, dict | None]]:
    """Each ability body that heads a chain, the words it is printed in and the
    trigger it belongs to: an ability, a trigger's ``execute``, a mode."""
    tops = [(b, b, None) for b in rec.get("abilities") or () if isinstance(b, dict)]
    tops += [
        (t["execute"], t, t)
        for t in rec.get("triggers") or ()
        if isinstance(t, dict) and isinstance(t.get("execute"), dict)
    ]
    for head, owner, trig in tops:
        yield head, str(owner.get("description") or ""), trig
        words = (head.get("modal") or {}).get("mode_descriptions") or ()
        for mode, said in zip(head.get("mode_abilities") or (), words, strict=False):
            if isinstance(mode, dict):
                yield mode, str(said), trig


def _body(effect: dict, **fields: object) -> dict:
    """A chained body in phase's own shape (Burning Hands' ``sub_ability``)."""
    return {
        "kind": "Spell",
        "effect": effect,
        "cost": None,
        "sub_ability": None,
        "duration": None,
        "description": None,
        "target_prompt": None,
        "condition": None,
        "optional_targeting": False,
        "optional": False,
        "forward_result": False,
        **fields,
    }


def _fixed(count: int) -> dict:
    return {"type": "Fixed", "value": count}


def _typed(types: list, properties: list, controller: str | None = None) -> dict:
    return {
        "type": "Typed",
        "type_filters": types,
        "controller": controller,
        "properties": properties,
    }


# ── The rows ─────────────────────────────────────────────────────────────────


def _guard(read: ParkedInstead) -> dict:
    """The condition phase types for the guard ``read`` names."""
    kind, value = read.guard
    if kind == "sacrificed":
        return {
            "type": "CostPaidObjectMatchesFilter",
            "filter": _typed([value], [{"type": "HasSupertype", "value": "Legendary"}]),
        }
    if kind == "target_colors":
        colors = [_typed([], [{"type": "HasColor", "color": c}]) for c in value.split()]
        match = colors[0] if len(colors) == 1 else {"type": "Or", "filters": colors}
    elif kind == "target_counter":
        held = {"type": "OfType", "data": value}
        counted = {"type": "Counters", "counters": held, "comparator": "GE"}
        match = _typed(["Creature"], [{**counted, "count": _fixed(1)}])
    else:
        return _mana_spent(kind, value)
    return {"type": "TargetMatchesFilter", "filter": match, "use_lki": False}


def _mana_spent(kind: str, value: str) -> dict:
    """How the mana an activation spent was made up: from a source of a subtype, or
    of exactly so many colors."""
    treasure = kind == "mana_from"
    metric = (
        {
            "type": "FromSource",
            "source_filter": _typed([{"Subtype": value}], []),
        }
        if treasure
        else {"type": "DistinctColors"}
    )
    qty = {"type": "ManaSpentToCast", "scope": "ResolvingActivation", "metric": metric}
    return {
        "type": "QuantityCheck",
        "lhs": {"type": "Ref", "qty": qty},
        "comparator": "GT" if treasure else "EQ",
        "rhs": _fixed(0 if treasure else int(value)),
    }


def _replacing(read: ParkedInstead, replaced: dict) -> dict:
    """The instruction ``read`` names, on the object ``replaced`` acts on."""
    if read.verb == "draw":
        return {
            "type": "Draw",
            "count": _fixed(read.count),
            "target": {"type": "Controller"},
        }
    if read.verb == "counters":
        own = (replaced.get("target") or {}).get("type") == "SelfRef"
        return {
            "type": "PutCounter",
            "counter_type": "P1P1",
            "count": _fixed(read.count),
            "target": {"type": "SelfRef" if own else "ParentTarget"},
        }
    power = {"type": "Power", "scope": {"type": "CostPaidObject"}}
    beheld = {"type": "Ref", "qty": power}
    return {
        "type": "DealDamage",
        "amount": beheld if read.verb == "beheld_power" else _fixed(read.count),
        "target": {"type": "ParentTarget"},
    }


def _type_insteads(head: dict) -> bool:
    done = False
    for body in _links(head):
        sub = body.get("sub_ability") or {}
        words = _parked(sub, _INSTEAD_LABELS)
        if words is None or sub.get("sub_ability") or sub.get("condition"):
            continue
        read = parked_instead(words)
        if read is None or not isinstance(body.get("effect"), dict):
            continue
        body["sub_ability"] = _body(
            _replacing(read, body["effect"]),
            kind=sub.get("kind") or "Spell",
            condition=(
                {"type": "AdditionalCostPaidInstead"}
                if read.guard[0] == "beheld"
                else {"type": "ConditionInstead", "inner": _guard(read)}
            ),
        )
        done = True
    return done


def _locks(like: dict, affected: dict, condition: dict | None = None) -> list[dict]:
    """Pacifism's two statics over ``affected``, in the shape of ``like``, under
    ``condition``."""
    return [
        {
            **copy.deepcopy(like),
            "mode": mode,
            "affected": copy.deepcopy(affected),
            "modifications": [],
            "condition": copy.deepcopy(condition),
            "description": None,
        }
        for mode in ("CantAttack", "CantBlock")
    ]


#: A static of phase's with every field at rest (Pacifism's).
_STATIC = {
    "affected_zone": None,
    "effect_zone": None,
    "active_zones": [],
    "characteristic_defining": False,
}


def _type_two_armed_static(rec: dict) -> bool:
    statics = rec.get("static_abilities") or []
    for i, static in enumerate(statics):
        condition = static.get("condition") or {}
        if condition.get("type") != "Unrecognized":
            continue
        read = two_armed_static(str(static.get("description") or ""))
        if read is None:
            continue
        otherwise = None
        if read.subtype:
            check = {
                "type": "RecipientMatchesFilter",
                "filter": _typed([{"Subtype": read.subtype}], []),
            }
            static["condition"] = check
            otherwise = {"type": "Not", "condition": check}
            locked = static.get("affected")
        else:
            static["condition"] = {"type": "Not", "condition": condition}
            locked = _typed(["Creature"], [_ENCHANTED], "Opponent")
        rec["static_abilities"] = [
            *statics[: i + 1],
            *_locks(static, locked, otherwise),
            *statics[i + 1 :],
        ]
        return True
    return False


def _type_lock_beside_a_grant(rec: dict) -> bool:
    done = False
    for body in rec.get("abilities") or ():
        words = _parked(body, {"granter_reference_unreached"})
        grant = lock_beside_a_grant(words) if words else None
        if grant is None:
            continue
        body["effect"]["description"] = grant
        rec["static_abilities"] = [
            *(rec.get("static_abilities") or ()),
            *_locks(_STATIC, _typed(["Creature"], [_ENCHANTED])),
        ]
        done = True
    return done


def _type_parked_size(rec: dict) -> bool:
    """A parked line that sizes one creature: the card's own base size on your turn,
    or what its bearer gets."""
    kept: list[dict] = []
    statics: list[dict] = []
    for body in rec.get("abilities") or ():
        words = _parked(body, {"unknown", "static_structure"}) or ""
        size = your_turn_size(words)
        boost = printed_boost(words, str(rec.get("oracle_text") or ""))
        if size is None and boost is None:
            kept.append(body)
            continue
        verb = "Set" if size else "Add"
        power, toughness = size or boost or (0, 0)
        statics.append(
            {
                **copy.deepcopy(_STATIC),
                "mode": "Continuous",
                "affected": {"type": "SelfRef"}
                if size
                else _typed(["Creature"], [{"type": "EquippedBy"}]),
                "modifications": [
                    {"type": f"{verb}Power", "value": power},
                    {"type": f"{verb}Toughness", "value": toughness},
                ],
                "condition": {"type": "DuringYourTurn"} if size else None,
                "description": body.get("description"),
            }
        )
    if statics:
        rec["abilities"] = kept
        rec["static_abilities"] = [*(rec.get("static_abilities") or ()), *statics]
    return bool(statics)


def _type_reflexive_return(head: dict) -> bool:
    done = False
    for body in _links(head):
        sub = body.get("sub_ability") or {}
        words = _parked(sub, {"unrecognized_clause_head"})
        kind = (body.get("effect") or {}).get("type")
        returned = reflexive_return(words) if words and kind == "Connive" else None
        if returned is None:
            continue
        target = (
            {"type": "StackSpell"}
            if returned == "spell"
            else _typed(["Permanent", {"Non": "Land"}], [])
        )
        sub["effect"] = {"type": "Bounce", "target": target, "destination": None}
        sub["condition"] = {"type": "WhenYouDo"}
        sub["multi_target"] = {"min": 0, "max": _fixed(1)}
        done = True
    return done


def _type_pairs(head: dict, trig: dict | None) -> bool:
    done = False
    for body in _links(head):
        words = _parked(body, {_PAIR_LABEL})
        pair = parked_pair(words) if words else None
        if pair is None:
            continue
        life, verb, count, theirs = pair
        damaged = (trig or {}).get("valid_target") == {"type": "Player"}
        if theirs and not damaged:
            continue
        second: dict = {"type": "Incubate", "count": _fixed(count)}
        fields: dict = {}
        if verb == "mill":
            who = {"type": "TriggeringPlayer"}
            second = {"type": "Mill", "count": _fixed(count), "target": who}
            second["destination"] = "Graveyard"
            first = {"type": "LoseLife", "amount": _fixed(life), "target": who}
        else:
            first = {"type": "GainLife", "amount": _fixed(life)}
        if verb == "suspect":
            target = _typed(["Creature"], [], "Opponent")
            second = {"type": "Suspect", "target": target, "scope": {"type": "Single"}}
            fields = {"multi_target": {"min": 0, "max": _fixed(1)}}
        after = body.get("sub_ability")
        body["effect"] = first
        body["sub_ability"] = _body(second, sub_ability=after, **fields)
        done = True
    return done


def _type_mill_before_a_pump(head: dict, said: str) -> bool:
    effect = head.get("effect") or {}
    if effect.get("type") != "Pump" or '"Mill"' in json.dumps(head):
        return False
    count = mill_then(said)
    if count is None:
        return False
    pump = _body(
        {**effect, "target": {"type": "SelfRef"}},
        duration=head.get("duration"),
        sub_ability=head.get("sub_ability"),
    )
    head["effect"] = {
        "type": "Mill",
        "count": _fixed(count),
        "target": {"type": "Controller"},
        "destination": "Graveyard",
    }
    head["duration"] = None
    head["sub_ability"] = pump
    return True


def _type_chosen_recipient(head: dict) -> bool:
    done = False
    for body in _links(head):
        effect = (body.get("sub_ability") or {}).get("effect") or {}
        if (
            (body.get("effect") or {}).get("type") == "TargetOnly"
            and effect.get("type") == "EachSourceDealsDamage"
            and effect.get("recipient") == _TO_THE_TRIGGERING
        ):
            effect["recipient"] = {"type": "Shared", "data": {"type": "ParentTarget"}}
            done = True
    return done


def _spent_or_cast(guard: str, colors: tuple[str, ...]) -> dict:
    """A trigger's own condition: how its spell was paid (phase keeps such a guard's
    words, Boromir's ``ManaSpentCondition``), or an opponent's spell of a colour this
    turn (Veil of Summer's count)."""
    if guard:
        return {"type": "ManaSpentCondition", "text": guard}
    kinds = [_typed(["Card"], [{"type": "HasColor", "color": c}]) for c in colors]
    cast = {"type": "SpellsCast", "scope": "Opponents"}
    qty = {**cast, "filter": {"type": "Or", "filters": kinds}}
    return {
        "type": "QuantityComparison",
        "lhs": {"type": "Ref", "qty": qty},
        "comparator": "GE",
        "rhs": _fixed(1),
    }


def _spawn(count: int) -> dict:
    """Eldrazi Spawn tokens as phase writes them (Basking Broodscale)."""
    mana = {"type": "Mana", "produced": {"type": "Colorless", "count": _fixed(1)}}
    cost = {"type": "Sacrifice", "target": {"type": "SelfRef"}, "count": 1}
    gives = _body(mana, kind="Activated", cost=cost, is_mana_ability=True)
    return {
        "type": "Token",
        "name": "Eldrazi Spawn",
        "power": _fixed(0),
        "toughness": _fixed(1),
        "types": ["Creature", "Eldrazi", "Spawn"],
        "colors": [],
        "keywords": [],
        "tapped": False,
        "count": _fixed(count),
        "owner": {"type": "Controller"},
        "enters_attacking": False,
        "static_abilities": [
            {
                **_STATIC,
                "mode": "Continuous",
                "affected": {"type": "SelfRef"},
                "modifications": [{"type": "GrantAbility", "definition": gives}],
                "condition": None,
                "description": None,
            }
        ],
    }


def _dig(count: int) -> dict:
    """The one permanent card kept of the top few (Boughside Wanderers)."""
    return {
        "type": "Dig",
        "player": {"type": "Controller"},
        "count": _fixed(count),
        "destination": "Hand",
        "keep_count": 1,
        "up_to": True,
        "filter": _typed(["Permanent"], []),
        "rest_destination": "Library",
        "rest_order": "random",
        "reveal": True,
        "enter_tapped": False,
        "enters_attacking": False,
    }


def _type_guarded_instruction(trig: dict | None) -> bool:
    """The guard goes to the trigger's ``condition``, the instruction to its body."""
    head = (trig or {}).get("execute") or {}
    words = _parked(head, {"unparsed_condition"})
    read = guarded_instruction(words) if words else None
    if trig is None or read is None or trig.get("condition") or head.get("sub_ability"):
        return False
    trig["condition"] = _spent_or_cast(read.guard, read.colors)
    head["effect"] = (_spawn if read.verb == "spawn" else _dig)(read.count)
    return True


def _type_chosen_pair(rec: dict) -> bool:
    """A spell's chosen pair phase splits off from what the pair does: one chain
    again (Hog-Monkey Rampage), the counters on the first of the two, its damage
    dealt by it to the second."""
    bodies = [b for b in rec.get("abilities") or () if isinstance(b, dict)]
    done = False
    for pair, does in itertools.pairwise(bodies):
        second = pair.get("sub_ability") or {}
        chosen = [(b.get("effect") or {}) for b in (pair, second)]
        sides = [(e.get("target") or {}).get("controller") for e in chosen]
        words = _parked(does, {"put_counter_tail"})
        count = counters_on_the_chosen(words) if words else None
        hit = (does.get("sub_ability") or {}).get("effect") or {}
        if (
            count is None
            or [e.get("type") for e in chosen] != ["TargetOnly"] * 2
            or sides != ["You", "Opponent"]
            or second.get("sub_ability")
            or hit.get("type") != "DealDamage"
            or hit.get("target") != {"type": "ParentTarget"}
        ):
            continue
        does["effect"] = {
            "type": "PutCounter",
            "counter_type": "P1P1",
            "count": _fixed(count),
            "target": {"type": "ParentTargetSlot", "index": 0},
        }
        hit["damage_source"] = "Target"
        hit["target"] = {"type": "ParentTargetSlot", "index": 1}
        does["sub_link"] = "SequentialSibling"
        second["sub_ability"] = does
        said = [str(b.get("description") or "") for b in (pair, does)]
        pair["description"] = "\n".join(said)
        rec["abilities"].remove(does)
        done = True
        break
    return done


#: What a record holds for a row to look at it: a parked label or a sentence's word.
_WORTH_READING_RX = re.compile(
    r"instead_condition|target_has_unknown_keyword_condition"
    r"|granter_reference_unreached|connives this way|unparsed_verb_arguments"
    r"|Equipped creature gets ~/~|During your turn, ~ is an? "
    r'|Otherwise, |"EachSourceDealsDamage"'
    r"|[Mm]ill \w+ cards?, then"
    r"|unparsed_condition|put_counter_tail"
)


def correct_parked_sentences(rec: dict) -> dict:
    """``rec`` with each parked sentence typed (a copy when any)."""
    if not _WORTH_READING_RX.search(json.dumps(rec, ensure_ascii=False)):
        return rec
    out = copy.deepcopy(rec)
    done = [
        _type_two_armed_static(out),
        _type_lock_beside_a_grant(out),
        _type_parked_size(out),
        _type_chosen_pair(out),
    ]
    for head, said, trig in list(_heads(out)):
        done += [
            _type_insteads(head),
            _type_chosen_recipient(head),
            _type_reflexive_return(head),
            _type_pairs(head, trig),
            _type_mill_before_a_pump(head, said),
            _type_guarded_instruction(
                trig if trig and trig["execute"] is head else None
            ),
        ]
    return out if any(done) else rec
