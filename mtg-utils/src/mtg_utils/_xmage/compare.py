"""``xmage-kit compare``: the abilities both XMage and we read, side by side.

An ability is compared where every piece of it is mapped (``record.translate``). Both
records are put in ONE normal form first, and what differs is named by its path. A
difference says that one of four is wrong: our record, XMage, the mapping, or only the
way it is written down. The printed card and the rules say which.
"""

from __future__ import annotations

import json
from collections import Counter, defaultdict
from collections.abc import Iterable, Iterator, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Literal

from mtg_utils._xmage import ours, record
from mtg_utils._xmage.declared import Library
from mtg_utils._xmage.java import (
    Node,
)
from mtg_utils._xmage.pieces import BROKEN, Unmapped, broken, known
from mtg_utils._xmage.pieces.costs import as_a_number, turned
from mtg_utils._xmage.pieces.effects import (
    ADDED,
    ADDS_NOTHING,
    IF_YOU_DO,
    INSTEAD,
    THE_TARGET,
    YOU,
)
from mtg_utils._xmage.pieces.targets import (
    A_CREATURE,
    OPPONENT,
    PLAYER,
    THAT_PLAYER,
    THERE,
    UP_TO_ONE,
    YOU_AND_THAT_PLAYER,
    either_of,
)
from mtg_utils._xmage.pieces.values import EACH_IN_HAND, HAND, typed
from mtg_utils._xmage.source import (
    Ability,
    NothingReadError,
    card_files,
    home,
    pieces_of,
    read_file,
)

type Verdict = Literal["same", "same but for 'creature'", "differs", "unread"]
BUT_CREATURE: Verdict = "same but for 'creature'"

#: Fields of ours that are NOT compared wherever they stand, each with the reason. What
#: is left out at one place alone (:data:`RESTING`, :func:`_instructions`) is not here.
NOT_COMPARED = {
    "declares_chosen_group": "how phase joins a target to the next sentence; it can "
    "hide which target a later sentence means",
    "description": "the printed words",
    "instruction_join": "whether the card says 'then' or begins a sentence",
    "mode_descriptions": "the printed words of each mode",
    "printed_clause": "where in the card's words phase read it, for display",
    "target_prompt": "the words phase asks with",
    "uses_tracked_set": "how phase hands the things an instruction made to a later one",
}
#: The value a field of phase's has where the card says nothing of it. Any other is
#: compared: combat damage, a choice on resolution, which is no target (CR 115.1).
RESTING = {
    "damage_kind": "Any",
    "entry_onset": "WithEntry",
    "target_choice_timing": "Stack",
}
#: Fields of an activated ability that are its own, not its first instruction's.
OWN = frozenset(
    (
        "ability_tag",
        "activation_restrictions",
        "activation_zone",
        "cost",
        "is_mana_ability",
        "sorcery_speed",
    )
)
#: Lists whose order says nothing: a filter's parts, a token's line, and the parts of a
#: cost (a player pays them in any order, CR 601.2h).
UNORDERED = frozenset(
    ("colors", "costs", "filters", "keywords", "properties", "type_filters", "types")
)
#: Boosts a spell or an ability makes as it resolves.
BOOSTS = frozenset(("Pump", "PumpAll"))
#: A subtype -> the only card type that has it (CR 205.3d, 205.3g-i): "Forest" is
#: "Forest land". No creature type is here: a Kindred card has one too.
PERMANENTS = ("Artifact", "Battle", "Creature", "Enchantment", "Land", "Planeswalker")
ONLY_ON = (
    dict.fromkeys(("Equipment", "Spacecraft", "Vehicle"), "Artifact")
    | dict.fromkeys(("Plains", "Island", "Swamp", "Mountain", "Forest"), "Land")
    | dict.fromkeys(("Cave", "Desert", "Gate", "Lair", "Locus", "Mine"), "Land")
    | dict.fromkeys(("Planet", "Sphere", "Tower", "Town", "Urza's"), "Land")
    | dict.fromkeys(("Aura", "Shrine"), "Enchantment")
)
ITSELF = {"type": "SelfRef"}
#: "This ability triggers only once each turn."
ONCE_A_TURN = {"type": "OncePerTurn"}
#: The scope "it" in a JSON text, and the scope "this permanent".
ITS_POWER = ('"scope": {"type": "Anaphoric"}', '"scope": {"type": "Source"}')
#: Conditions that ask whether the instruction before was done ("if you do").
IF_DONE = frozenset(("EffectOutcome", "WhenYouDo"))


@dataclass
class Unit:
    """One ability of ours, in the form XMage's is given."""

    kind: str
    text: str
    head: dict
    links: list[dict]


@dataclass
class Row:
    """One ability compared. ``beside``: what was not mapped on the same face, whose
    record the nearest of ours may be."""

    key: str
    card: str
    kind: str
    comment: str
    verdict: Verdict
    differences: list[tuple[str, str, str]] = field(default_factory=list)
    beside: list[str] = field(default_factory=list)
    face: int = 1
    place: int = 0

    @property
    def name(self) -> tuple[str, int, int]:
        """The same ability in two trees."""
        return (self.key, self.face, self.place)


@dataclass
class Result:
    """``broken``: the cards a fault of our own kept from being compared."""

    rows: list[Row] = field(default_factory=list)
    broken: list[str] = field(default_factory=list)
    without_record: int = 0

    def count(self, verdict: Verdict) -> int:
        return sum(row.verdict == verdict for row in self.rows)


# -- one normal form -------------------------------------------------------------------


def normal(value: object) -> object:
    """A record without its resting values and the fields not compared, its unordered
    lists in one order, a hyphen in a subtype as a space, an ability inside it as its
    instructions in order."""
    if isinstance(value, list):
        return [normal(part) for part in value]
    if not isinstance(value, dict):
        return value
    if "effect" in value and "kind" in value:
        # a body inside an activated ability is called one too, and has no cost
        follows = value["kind"] == "Spell" or ours.empty(value.get("cost"))
        kind = {} if follows else {"kind": value["kind"]}
        return {"instructions": _instructions(links_of(value)), **kind}
    value = _said_alike(value)
    if _attached_to(value):
        # XMage's effect on what is enchanted or equipped says no kind of it (Relic
        # Ward's artifact, Trace of Abundance's land, Curator's Ward's permanent)
        value = {key: part for key, part in value.items() if key != "type_filters"}
    out = {}
    for key, part in sorted(value.items()):
        if ours.empty(part) or key in NOT_COMPARED or RESTING.get(key) == part:
            continue
        form = normal(part)
        if key == "name" and value.get("type") == "Named":
            form = str(form).casefold()  # phase keeps some as printed, some not
        if key in ("Subtype", "subtype") or (
            key == "types" and value.get("type") == "Token"
        ):
            form = json.loads(json.dumps(form).replace("-", " "))
        if key == "type_filters":
            only = [ONLY_ON.get(kind) for kind in _subtypes(form)]
            if _has(value, "Attacking"):
                only.append("Creature")  # nothing else attacks (CR 506.3)
            if value.get("properties"):
                only.append("Card")  # "a card named ...", Daru Cavalier
            if any(kind in PERMANENTS for kind in _listed(form)):
                only.append("Permanent")  # Bounty Agent
            form = [kind for kind in _listed(form) if kind not in only]
        if key == "properties":
            form = [asked for asked in _listed(form) if asked != THERE]
        if key == "modifications":
            form = _grows_first(_listed(form))
        if key in UNORDERED and isinstance(form, list):
            form = sorted(form, key=lambda x: json.dumps(x, sort_keys=True))
        if form == EACH_IN_HAND:  # Gerrard's Wisdom
            form = HAND
        # one of the steps above may have left nothing to say, and so may a dict of
        # resting values alone (the "selection" of an Attach, Cranial Plating)
        if not (isinstance(form, (list, dict)) and not form):
            out[key] = form
    return out


def _said_alike(value: dict) -> dict:
    """What phase writes in two ways, as one of them:

    * "one of these kinds" inside a filter, and one whole filter for each (Ancient
      Cellarspawn, The Mycotyrant);
    * "up to one target" and an optional target (The Aetherspark);
    * "it gains": the permanent itself, or the target before where the instruction
      aims at the permanent itself (Estwald Shieldbasher), or at the one the event is
      about (Ogre Battledriver); whom a change that holds
      "that creature" aims at (Chilling Grasp);
    * you lose life, said with its player and without (Ambition's Cost);
    * one card left to put somewhere has no order (A Little Chat);
    * how long the permission to play an exiled card lasts, said on it alone
      (Asgardian Inspiration);
    * only a creature blocks (CR 509.1a), so "by Walls" and "by Wall creatures" are
      one (Bog Rats);
    * a spell is a card, so "card" says nothing of the spells that cost less (Ancient
      Cellarspawn);
    * "instant or sorcery with mana value 5 or greater": the number asked once beside
      the two kinds, or of each (Spectacle Mage); "a creature spell with mana value 3
      or less" as two filters that both hold, or as one (Bygone Bishop);
    * that there is such a permanent, or that there are one or more (Fen Stalker), and
      "not three or more" or "two or fewer" (Chief Warg's Company);
    * "sacrifice a creature", for nobody sacrifices another player's (CR 701.21a), so
      that it is yours may be said or not (Garruk, the Veil-Cursed);
    * "choose up to one" of several modes, on the choice and on the instruction
      (Hullbreaker Horror);
    * all the modes for the entwine cost (CR 702.42a), on the choice and on the keyword,
      where it is compared (Goblin War Party).
    """
    value = _as_one(value)
    if value.get("type") in ("ControlsType", "IsPresent", "Not"):
        return _asked(value)
    if value.get("spell_filter"):
        said = _of_spells(value["spell_filter"])
        value = value | {"spell_filter": said}
    kinds = value.get("type_filters")
    either = [k for k in _listed(kinds) if isinstance(k, dict) and "AnyOf" in k]
    if value.get("type") == "Typed" and len(either) == 1:
        rest = [k for k in _listed(kinds) if k is not either[0]]
        return either_of(
            [value | {"type_filters": [*rest, one]} for one in either[0]["AnyOf"]]
        )
    modal = value.get("modal")
    if isinstance(modal, dict) and not modal.get("min_choices"):
        value = value | {"multi_target": None}
    if value.get("multi_target") == UP_TO_ONE:
        rest = {k: v for k, v in value.items() if k != "multi_target"}
        return rest | {"optional_targeting": True}
    if value.get("type") == "GenericEffect":
        held = value.get("static_abilities") or []
        aim = value.get("target")
        affected = [one.get("affected") for one in held]
        if aim in (ITSELF, {"type": "TriggeringSource"}):
            held = [
                one | {"affected": aim} if one.get("affected") == THE_TARGET else one
                for one in held
            ]
            return value | {"static_abilities": held, "target": None}
        if aim == THE_TARGET and all(who == THE_TARGET for who in affected):
            return value | {"target": None}
    if value.get("type") == "Sacrifice" and value.get("target"):
        return value | {"target": _not_yours(value["target"])}
    if value.get("entwine_cost"):
        value = value | {"entwine_cost": None, "max_choices": value["min_choices"]}
    if value.get("type") == "LoseLife" and value.get("target") == YOU:
        return value | {"target": None}
    if value.get("type") == "Dig":
        count = (value.get("count") or {}).get("value")
        if count is not None and count - (value.get("keep_count") or 0) == 1:
            return value | {"rest_order": None}
    effect = value.get("effect")
    if isinstance(effect, dict) and effect.get("type") == "GrantCastingPermission":
        return value | {"duration": None}
    if "CantBeBlockedBy" in value:
        who = json.loads(json.dumps(value["CantBeBlockedBy"].get("filter")))
        for one in [who, *_listed((who or {}).get("filters"))]:
            _kind_alone(one)
        return value | {"CantBeBlockedBy": {"filter": who}}
    return value


def _asked(condition: dict) -> dict:
    """ "There is one" as a number that is asked, and "not" of such a number as the
    number the other way round."""
    if condition["type"] != "Not":
        return as_a_number(condition) if condition.get("filter") else condition
    inner = condition.get("condition") or {}
    if inner.get("type") in ("ControlsType", "IsPresent", "Not"):
        inner = _asked(inner)
    return turned(inner) or condition | {"condition": inner}


def _not_yours(who: dict) -> dict:
    """A filter that does not say "you control"."""
    if who.get("filters"):
        return who | {"filters": [_not_yours(one) for one in who["filters"]]}
    return who | {"controller": None} if who.get("controller") == "You" else who


def _as_one(who: dict) -> dict:
    """Filters that all have to hold as the one they make; beside an "or" each of its
    kinds takes up the others."""
    if who.get("type") != "And" or "filters" not in who:
        return who
    either = [one for one in who["filters"] if one.get("type") == "Or"]
    plain = [one for one in who["filters"] if one.get("type") == "Typed"]
    whose = [one["controller"] for one in plain if one.get("controller")]
    if len(either) + len(plain) != len(who["filters"]) or len(either) > 1:
        return who
    if not plain or len(whose) > 1:
        return who
    kinds, more = (
        [part for one in plain for part in one.get(key) or []]
        for key in ("type_filters", "properties")
    )
    both = typed(kinds, whose[0] if whose else None, more)
    if not either:
        return both
    each = [_as_one(who | {"filters": [one, both]}) for one in either[0]["filters"]]
    return either[0] | {"filters": each}


def _of_spells(who: dict) -> dict:
    who = _as_one(who)
    if who.get("type") == "Or":
        return who | {"filters": [_of_spells(one) for one in who["filters"]]}
    kinds = who.get("type_filters")
    if kinds:
        return who | {"type_filters": [kind for kind in kinds if kind != "Card"]}
    return who


def _attached_to(value: dict) -> bool:
    return value.get("type") == "Typed" and any(
        _has(value, name) for name in ("EnchantedBy", "EquippedBy")
    )


def _grows_first(changes: list[dict]) -> list[dict]:
    """The changes one sentence makes. Sizes and keywords that are only added are so in
    any order ("gains trample and gets +X/+X", Jiang Yanggu), and +0 adds nothing
    (Kessig Wolf Run); what is taken away or set keeps its place."""
    said = [one for one in changes if one not in ADDS_NOTHING]
    if all(one.get("type") in ADDED for one in said):
        said.sort(key=lambda one: json.dumps(one, sort_keys=True))
    return said


def _has(value: dict, name: str) -> bool:
    """Whether a filter asks for the property ``name``."""
    return any(
        isinstance(asked, dict) and asked.get("type") == name
        for asked in _listed(value.get("properties"))
    )


def _listed(value: object) -> list:
    return value if isinstance(value, list) else []


def _subtypes(kinds: object) -> list[str]:
    """The subtypes among a filter's kinds."""
    named = [kind.get("Subtype") for kind in _listed(kinds) if isinstance(kind, dict)]
    return [subtype for subtype in named if isinstance(subtype, str)]


def _instructions(links: Sequence[dict]) -> list[dict]:
    """Instructions in the normal form. ``kind`` follows from the list they stand in.
    "If you do" behind a "you may" is not needed: XMage has one "may" over all that
    follows (Boneclad Necromancer), and what happens all the same says so.
    ``sub_link`` says whether one is carried out all the same where the one before it
    was not: that matters, and is kept, only behind one that may not be ("you may", a
    condition); where "if you do" says it, it is not needed."""
    out = []
    unsure = False
    hangs_on: object = None
    chosen: object = None
    for link in _either_way(_each_alone(links)):
        own = {k: part for k, part in link.items() if k not in ("kind", "sub_link")}
        form = normal(own)
        assert isinstance(form, dict)
        chosen = _that_player(form.get("effect"), chosen)
        if unsure and form.get("condition") == IF_YOU_DO:
            del form["condition"]  # said already by standing behind it
        elif unsure and hangs_on and form.get("condition") == hangs_on:
            del form["condition"]  # and this by standing behind it (Edge of Autumn)
        elif unsure and not _if_done(form.get("condition")):
            unsure = link.get("sub_link") != record.ALL_THE_SAME
            if not unsure:
                form["sub_link"] = record.ALL_THE_SAME
        unsure = unsure or "optional" in form or "condition" in form
        hangs_on = form.get("condition") or (hangs_on if unsure else None)
        out.append(form)
    return out


def _each_alone(links: Sequence[dict]) -> Iterator[dict]:
    """ "You and target opponent each draw a card" (Loran of the Third Path) is one
    instruction for both behind a choice of the player; here one for each, as XMage has
    it."""
    chosen: dict | None = None
    for link in links:
        effect = link.get("effect") or {}
        if chosen and link.get("player_scope") == YOU_AND_THAT_PLAYER:
            alone = {key: part for key, part in link.items() if key != "player_scope"}
            yield alone | {"effect": effect | {"target": YOU}}
            yield alone | {"effect": effect | {"target": chosen["effect"]["target"]}}
            chosen = None
            continue
        if chosen:
            yield chosen
        chosen = link if effect.get("type") == "TargetOnly" else None
        if not chosen:
            yield link
    if chosen:
        yield chosen


def _either_way(links: Iterable[dict]) -> list[dict]:
    """ "X. If ..., Y instead" (Frost Bite) as "if ..., Y. Otherwise, X", which XMage
    does not tell apart. The target stands with the one that is said first."""
    out: list[dict] = []
    for link in links:
        condition = link.get("condition") or {}
        if not out or condition.get("type") != INSTEAD:
            out.append(link)
            continue
        usual = out.pop()
        does, did = dict(link["effect"]), dict(usual["effect"])
        more = {}
        if does.get("target") == THE_TARGET and did.get("target"):
            does["target"], did["target"] = did["target"], THE_TARGET
            more = {"multi_target": usual.get("multi_target")}
            usual = {k: part for k, part in usual.items() if k != "multi_target"}
        other = usual | {"effect": did, "kind": "Spell"}
        changed = {"effect": does, "condition": condition["inner"]}
        out.append(link | changed | more | {"else_ability": other})
    return out


def _that_player(effect: object, chosen: object) -> object:
    """A player chosen before, named again: phase has two ways of it, "the target
    before" and that player by a number. ``chosen``: the target chosen last; the first
    way is made the second where that is a player."""
    target = effect.get("target") if isinstance(effect, dict) else None
    if target == THE_TARGET and chosen in (PLAYER, OPPONENT):
        assert isinstance(effect, dict)
        effect["target"] = THAT_PLAYER
    return chosen if target in (None, THE_TARGET, THAT_PLAYER) else target


def _if_done(condition: object) -> bool:
    """Whether a condition asks if the instruction before was done, or was not."""
    if not isinstance(condition, dict):
        return False
    inner = condition.get("condition") if condition.get("type") == "Not" else condition
    return isinstance(inner, dict) and inner.get("type") in IF_DONE


def links_of(body: dict | None) -> list[dict]:
    """An ability's instructions in order, each without the next."""
    out = []
    while body:
        link = {key: part for key, part in body.items() if key != "sub_ability"}
        out.append(link)
        body = body.get("sub_ability")
    return out


def settled(head: dict, links: Sequence[dict]) -> dict:
    """Head and instructions in the normal form, with what two ways of writing share:

    * a card that enters or dies aims at no one: whom phase names beside that event is
      whom the instruction targets ("when this enters, target player ...", Abyssal
      Horror; "when you cast this spell", Abundant Maw), and so beside an attack where
      the two are the same (Restless Reef);
    * "its power" in an ability about the permanent alone is that permanent's (phase has
      a word for "it" and one for "this", Boulderbranch Golem);
    * "you may" on a trigger and again on its first instruction is one "may" (phase
      writes both ways);
    * "whenever one or more other creatures die", once each turn, happens as the first
      of them dies, as "whenever a creature dies" does (Morbid Opportunist);
    * a static boost of "Dwarves" is one of Dwarf CREATURES, and of "each Vehicle as
      long as it's a creature" one of Vehicle creatures: +1/+1 does nothing to another
      permanent, and one that becomes a creature is one from then on.
    """
    links = list(links)
    aims = [normal((link.get("effect") or {}).get("target")) for link in links]
    named = head.get("mode") == "Attacks" and normal(head.get("valid_target")) in aims
    enters = head.get("mode") == "ChangesZone" and head.get("valid_target") == PLAYER
    cast = head.get("mode") == "SpellCast" and head.get("valid_card") == ITSELF
    if enters or named or cast:
        head = {key: part for key, part in head.items() if key != "valid_target"}
    if head.get("constraint") == ONCE_A_TURN:
        head = {key: part for key, part in head.items() if key != "batched"}
        if head.get("mode") == "ChangesZoneAll":
            head["mode"] = "ChangesZone"
    if head.get("optional") and links:
        links[0] = {**links[0], "optional": True}
        head = {key: part for key, part in head.items() if key != "optional"}
    form = {"head": normal(head), "links": _instructions(links)}
    own = all(aim in (None, YOU, ITSELF) for aim in aims)
    about_it = ITSELF in (head.get("valid_card"), head.get("valid_source"))
    if own and (about_it or "cost" in head):
        form["links"] = json.loads(json.dumps(form["links"]).replace(*ITS_POWER))
    whole = form["head"]
    assert isinstance(whole, dict)
    if _boosts(whole):
        _kind_alone(whole.get("affected"))
        if whole.get("condition") == A_CREATURE:
            del whole["condition"]
    return form


def _boosts(static: dict) -> bool:
    grows = static.get("modifications") or []
    return bool(grows) and all(
        part.get("type") in ("AddPower", "AddToughness") for part in grows
    )


def _kind_alone(who: object) -> None:
    """Take "creature" out of a filter that asks for a subtype too."""
    if isinstance(who, dict) and _subtypes(who.get("type_filters")):
        who["type_filters"] = [k for k in who["type_filters"] if k != "Creature"]


def but_creature(form: dict) -> dict:
    """A normal form without "creature" in a boost that a spell or an ability makes. The
    permanents it is for are settled as it resolves (CR 611.2c), so one that becomes a
    creature later tells the two readings apart: this is told, and counted apart."""
    out = json.loads(json.dumps(form))
    for link in out["links"]:
        if (link.get("effect") or {}).get("type") in BOOSTS:
            _kind_alone(link["effect"].get("target"))
    return out


def differences(a: object, b: object, at: str = "") -> Iterator[tuple[str, str, str]]:
    """Where two forms differ: the path, ours, XMage's."""
    if a == b:
        return
    if isinstance(a, dict) and isinstance(b, dict) and a.get("type") == b.get("type"):
        for key in sorted({*a, *b}):
            yield from differences(a.get(key), b.get(key), f"{at}.{key}".strip("."))
    elif isinstance(a, list) and isinstance(b, list) and len(a) == len(b):
        for i, (x, y) in enumerate(zip(a, b, strict=True)):
            yield from differences(x, y, f"{at}[{i}]")
    else:
        yield at, ours.form(a), ours.form(b)


# -- our side --------------------------------------------------------------------------


def units(face: dict) -> list[Unit]:
    """Our abilities of a face. A spell's paragraphs are one chain."""
    out = []
    spell = [b for b in face.get("abilities") or [] if b.get("kind") == "Spell"]
    modal = face.get("modal") or {}
    if spell and modal.get("mode_count") == len(spell):
        text = " ".join(body.get("description") or "" for body in spell)
        link = {"effect": {"type": "GenericEffect"}, "modal": modal}
        out.append(Unit("spell", text, {}, [link | {"mode_abilities": spell}]))
    elif spell:
        links = [link for body in spell for link in links_of(body)]
        text = " ".join(body.get("description") or "" for body in spell)
        out.append(Unit("spell", text, {"modal": face.get("modal")}, links))
    for trigger in face.get("triggers") or []:
        head = {key: part for key, part in trigger.items() if key != "execute"}
        text = ours.text_of(trigger, face)
        out.append(Unit("triggers", text, head, links_of(trigger.get("execute"))))
    for body in face.get("abilities") or []:
        if body.get("kind") == "Activated":
            head = {key: part for key, part in body.items() if key in OWN}
            rest = {key: part for key, part in body.items() if key not in OWN}
            text = ours.text_of(body, face)
            out.append(Unit("abilities", text, head, links_of(rest)))
    for event in face.get("replacements") or []:
        head = {key: part for key, part in event.items() if key != "execute"}
        text = ours.text_of(event, face)
        out.append(Unit("replacements", text, head, links_of(event.get("execute"))))
    for said in face.get("keywords") or []:
        if isinstance(said, dict):  # one with a number or a cost
            (name,) = said
            out.append(Unit("keywords", name, said, []))
    for static in face.get("static_abilities") or []:
        text = ours.text_of(static, face)
        for one in _each_rule(static):
            out.append(Unit("static_abilities", text, one, []))
    return out


def _each_rule(static: dict) -> list[dict]:
    """A rule for "this creature and land creatures you control" (Sylvan Advocate) is
    two of XMage's, one for each, and so is "can't attack or block"."""
    if static.get("mode") == "CantAttackOrBlock":
        return [static | {"mode": mode} for mode in ("CantAttack", "CantBlock")]
    whom = (static.get("affected") or {}).get("filters") or []
    if len(whom) == 2 and {"type": "SelfRef"} in whom:
        return [static | {"affected": one} for one in whom]
    return [static]


def judge(
    ability: Ability, theirs: Sequence[record.Record], face: dict
) -> tuple[Verdict, list]:
    """Each record of an ability of XMage's against ours of its kind, every one of ours
    taken once: first those that are the same, then those that are but for "creature",
    then for each of the others the nearest by the words. The ability is the same where
    every record of it is, and unread where a clause of its words is."""
    name = face["name"]
    said = ours.unnamed(" ".join(ability.text), name)
    near = units(face)
    near.sort(key=lambda unit: -ours.like(ours.unnamed(unit.text, name), said))
    left = [(unit.kind, settled(unit.head, unit.links)) for unit in near]
    others = [(one.kind, settled(one.head, one.links)) for one in theirs]
    verdict: Verdict = "same"
    for alike in (lambda form: form, but_creature):
        for one in list(others):
            kind, form = one
            twin = next(
                (x for x in left if x[0] == kind and alike(x[1]) == alike(form)), None
            )
            if twin is not None:
                left.remove(twin)
                others.remove(one)
                verdict = verdict if alike is not but_creature else BUT_CREATURE
    how: list[tuple[str, str, str]] = []
    if others and theirs[0].kind != "spell":
        likeness, paragraph = ours.paragraph_of(ability, face)
        if likeness >= ours.SAME_SENTENCE and ours.parked(paragraph, face):
            return "unread", []
    for kind, form in others:
        nearest = next((x for x in left if x[0] == kind), None)
        if nearest is None:
            how.append((kind, "none of this kind", "one"))
            continue
        left.remove(nearest)
        if ours.unread(nearest[1]):
            verdict = "unread"
        else:
            how += differences(nearest[1], form)
    return ("differs", how) if how else (verdict, [])


# -- the whole pool --------------------------------------------------------------------


def bare(ability: Ability) -> bool:
    """A keyword alone: no record of another ability is ever taken for it."""
    node = ability.node
    return isinstance(node, Node) and not (node.args or node.calls)


@dataclass
class Whole:
    """An ability every piece of which is mapped."""

    key: str
    place: int
    ability: Ability
    theirs: list[record.Record]
    beside: list[str]


@dataclass
class Mapped:
    """What XMage's files gave: every ability translated whole, the names of what the
    others lack, and each card on which a fault of our own ended the reading."""

    wholes: list[Whole] = field(default_factory=list)
    missing: Counter[str] = field(default_factory=Counter)
    broken: list[str] = field(default_factory=list)


def whole_abilities(root: Path, *, piece: str | None = None) -> Mapped:
    """Every ability of XMage's, or only those with ``piece``, which then counts as
    proved: this is how it is."""
    library = Library(root)
    out = Mapped()
    for key, path in card_files(root).items():
        try:
            abilities = read_file(path).abilities
        except Exception as exc:  # noqa: BLE001 — told, and the next file is read
            out.broken.append(f"{key}: {broken(exc)}")
            continue
        here: list[Whole] = []
        lacks: defaultdict[int, list[str]] = defaultdict(list)
        for place, ability in enumerate(abilities):
            if record.empty(ability):
                continue
            wanted = piece is None or piece in pieces_of(ability)
            theirs = _translated(ability, library, piece)
            if isinstance(theirs, str):
                out.missing[theirs] += wanted
                if theirs.startswith(BROKEN):
                    out.broken.append(f"{key}: {theirs}")
                if not bare(ability):
                    lacks[ability.face].append(theirs)
            elif wanted:
                here.append(Whole(key, place, ability, theirs, []))
        for whole in here:
            whole.beside = lacks[whole.ability.face]
        out.wholes += here
    return out


def _translated(
    ability: Ability, library: Library, piece: str | None
) -> list[record.Record] | str:
    """An ability as our records, or the name of what is missing."""
    try:
        if ability.node is not None:
            known(ability.node)  # most end here: nothing else is looked up
        return record.translate(library.resolved(ability), proven=True, trusted=piece)
    except Unmapped as exc:
        return str(exc)
    except Exception as exc:  # noqa: BLE001 — told under its name
        return broken(exc)


def compare(wholes: Sequence[Whole], records: ours.Records) -> Result:
    """Each whole ability beside our record of its face."""
    result = Result()
    for whole in wholes:
        try:
            face = records.face(whole.key, whole.ability.face)
            if face is None:
                result.without_record += 1
                continue
            verdict, how = judge(whole.ability, whole.theirs, face)
        except Exception as exc:  # noqa: BLE001 — told, and the next is compared
            result.broken.append(f"{whole.key}: {broken(exc)}")
            continue
        row = Row(
            whole.key,
            face["name"],
            whole.theirs[0].kind,
            " ".join(whole.ability.text) or face.get("oracle_text") or "",
            verdict,
            how,
            whole.beside,
            whole.ability.face,
            whole.place,
        )
        result.rows.append(row)
    return result


# -- what is printed -------------------------------------------------------------------


def news(base: Result, head: Result) -> tuple[list[Row], int]:
    """What ``head`` reads otherwise than XMage that ``base`` did not: an ability that
    was the same, or that was left unread; and how many only ``head`` reads the same."""
    before = {row.name: row.verdict for row in base.rows}
    new = [
        row
        for row in head.rows
        if (row.verdict == "differs" and before.get(row.name) != "differs")
        or (row.verdict in ("unread", BUT_CREATURE) and before.get(row.name) == "same")
    ]
    gained = sum(
        row.verdict == "same" and before.get(row.name) != "same" for row in head.rows
    )
    return new, gained


def told(rows: Sequence[Row], width: int = 300) -> Iterator[str]:
    """Each difference; those on a face with an ability that is not mapped come apart:
    the record compared may be that one's, and it may be a true find all the same."""
    alone = [row for row in rows if not row.beside]
    beside = [row for row in rows if row.beside]
    for title, group in (
        ("DIFFERENT", alone),
        ("DIFFERENT, or another ability's that is not mapped", beside),
    ):
        if group:
            yield f"{title}:"
        for row in group:
            also = f" (beside {', '.join(row.beside)})" if row.beside else ""
            yield f"  {row.card} [{row.kind}]{also} {row.comment}"
            if row.verdict != "differs":
                yield f"      now {row.verdict}"
            for where, mine, theirs in row.differences:
                yield f"      {where}"
                yield f"        ours   {mine[:width]}"
                yield f"        XMage  {theirs[:width]}"


def _often(mapped: Mapped) -> str:
    """The names most often missing, each with how many abilities lack it first."""
    return ", ".join(f"{name} {n}" for name, n in (+mapped.missing).most_common(20))


def counted(result: Result, mapped: Mapped) -> Iterator[str]:
    """How much was looked at, and what could not be."""
    yield (
        f"compared {len(result.rows)} abilities: {result.count('same')} the same, "
        f"{result.count('differs')} different, {result.count('unread')} we leave unread"
        f" ({result.without_record} more on cards we have no record of)"
    )
    yield f"left unread by us: {_cards(result, 'unread')}"
    near = result.count(BUT_CREATURE)
    yield (
        f"the same but for 'creature' in a boost made on resolution: {near}"
        f" ({_cards(result, BUT_CREATURE)})"
    )
    lack = (+mapped.missing).total()
    yield f"not compared: {lack} abilities with a piece not mapped: {_often(mapped)}"
    faults = [*mapped.broken, *result.broken]
    if faults:
        yield f"REFUSED for a fault of our own, to be mended: {'; '.join(faults)}"


def _cards(result: Result, verdict: Verdict) -> str:
    named = [row.card for row in result.rows if row.verdict == verdict]
    return "; ".join(dict.fromkeys(named)) or "none"


def provable(result: Result, repo: Path) -> str:
    """The cards read the same that a piece's row in the tests can name."""
    path = repo.joinpath("tests", "fixtures", "card_snapshot.json")
    text = path.read_text() if path.is_file() else ""
    same = sorted({row.card for row in result.rows if row.verdict == "same"})
    there = [card for card in same if f'\n  "{card}": {{\n' in text]
    return f"the same, and in the tests' card snapshot: {'; '.join(there) or 'none'}"


def report(
    root: Path, repo: Path, trees: Sequence[str | Path], *, piece: str | None = None
) -> tuple[int, list[str]]:
    """What the command prints, and how many differences: every one in one tree, or of
    two only what is new in the second. ``root``: the slice kit's work root."""
    mapped = whole_abilities(home(), piece=piece)
    wholes = mapped.wholes
    keys = {whole.key for whole in wholes}
    if not keys:
        which = f"no ability with {piece}" if piece else "no ability"
        lacks = f"; missing: {_often(mapped)}" if +mapped.missing else ""
        raise NothingReadError(f"{which} is mapped whole, NOTHING was compared{lacks}")
    results = [
        compare(wholes, ours.Records.of_tree(root, repo, src, keys)) for src in trees
    ]
    head = results[-1]
    if not head.rows:
        raise NothingReadError("no card of ours has one, NOTHING was compared")
    found = [row for row in head.rows if row.verdict == "differs"]
    lines = []
    if len(results) > 1:
        found, gained = news(results[0], head)
        lines = [f"{len(found)} new differences, {gained} newly the same as XMage's"]
    shown = [provable(head, repo)] if piece else []
    return len(found), [*lines, *told(found), *counted(head, mapped), *shown]
