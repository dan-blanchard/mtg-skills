"""What the words around an instruction already named (phase: ``ParseContext`` in
``parser/oracle_ir/context.rs``).

"It", "that creature" and "that player" stand for something said before: by the
instruction before (CR 608.2c), by the trigger's event, or by the condition. The
context holds what each could stand for, and answers with phase's node for it, or with
nothing where two things could be meant or nobody named one. There is no default.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass, replace

from mtg_utils._card_ir.oracle.oracle_nom import PERMANENT_TYPES

SELF = {"type": "SelfRef"}
PARENT = {"type": "ParentTarget"}
TRIGGERING = {"type": "TriggeringSource"}
#: The object that handed out the ability the words are of (CR 201.5a).
GRANTING = {"type": "GrantingObject"}
#: Phase numbers the players a card's text chooses, from here on.
FIRST_GROUP = 2147483648
#: The tokens the instruction before made.
LAST_CREATED = {"type": "LastCreated"}
#: "Exile target creature, then return it": "it" is phase's set of what was moved.
EXILED = {"type": "TrackedSet", "id": 0}


@dataclass(frozen=True)
class Named:
    """An object something named: phase's node for it and the kinds it was called by
    ("creature", "card"), so that "that creature" is not read of a land."""

    node: dict
    kinds: frozenset[str] = frozenset()

    @property
    def itself(self) -> bool:
        return self.node == SELF

    @property
    def bearer(self) -> bool:
        """The creature this card is attached to: phase writes it as a filter."""
        return self.node.get("type") == "Typed"


#: Something was named and the words do not tell which: "it" is not read past it. It is
#: told apart by its value, in :func:`_the_one` alone, and never leaves the context: an
#: instruction gets a node of phase's or is not read.
UNTOLD = Named({}, frozenset())


def _the_one(named: Iterable[Named | None]) -> Named | None:
    """The one object all of ``named`` are; nothing where two differ, one is not told,
    or nobody named any."""
    held = [n for n in named if n is not None]
    if not held or UNTOLD in held or any(n != held[0] for n in held):
        return None
    return held[0]


@dataclass(frozen=True)
class ParseContext:
    """``last``: the object the instruction before acted on. ``event``: the object of
    the trigger's event, ``second``: another one its words name ("a creature dealt
    damage by enchanted creature"). ``player``: that event's player ("that player").
    ``guard``: the object the condition in front spoke of. ``zone``: where the event put
    its object ("When ~ dies"). ``actor``: who did the instruction before, where a third
    person did ("each opponent loses 1 life and discards a card"). ``chose``: a player
    was chosen before. ``group``: phase's number for the next player chosen.
    ``sacrificed``: the cost sacrificed something, and no instruction since did.
    ``paid_x``: "X" is what was paid for {X}; ``tells_x``: the words say what it is.
    ``at``: how many instructions stand in front of this one, which is phase's number
    for an object it chooses. ``moved``: from
    which zone to which the event moved its object. ``stands``: the zone the card itself
    is in, as an "if" in front asks ("if this card is exiled").
    ``paid``: what the cost did to the one object it took ("tapped"). ``moved_as``: what
    the instruction before did to the one object it moved ("returned"). ``several``: the
    objects it acted on, where they were more than one ("those"): the filter it called
    them by, or phase's word for what it chose. ``theirs``: whose permanents an
    instruction before spoke of, where that was one player it targets ("creatures target
    player controls"). ``color``: the one "that color" is, in an instruction done "for
    each color". ``revealed``: the instruction before showed cards of your library
    ("from among them").
    ``shown``: it showed one card alone, the top one, which "it" may be.
    ``this_way``: what the instruction before did, by the word an "if" behind asks it
    with ("exiled", or "removed" of counters). ``exploits``: the event is of a creature
    that exploits another (CR 702.110b). ``attacks``: of an attack.
    ``uncast``: the ability is a card's nobody has cast yet, so that any spell cast is
    "another".
    ``hit``: the one target the card itself dealt damage to in the instruction before.
    ``dealt``: the same, where instructions that hit nothing and choose nothing stand
    between, as an "if" behind asks of it ("is dealt damage this way").
    ``milled``: the instruction before milled cards (CR 701.17a), of which some may be
    taken "from among them".
    ``told``: what the instruction before had each of the players it chose do, and
    phase's number for them.
    ``they``: whose a permanent is that "they control", of each player who does it.
    ``destroyed``: an instruction before destroyed something, and none since moved a
    card, so that what went to a graveyard "this way" is what was destroyed.
    ``much``: how much "that much" and "that many" are, the damage dealt or the life
    the event is of, or the {E} paid of "any amount", as long as no instruction since
    had a number of its own. ``they_are``: the card itself is several, and is "they" and
    "them" ("When ~ die"). ``was``: the card type the event's object was of, as an "if"
    in front asks. ``back``: the instruction before put the card itself onto the
    battlefield. ``replaces``: the words stand behind an event they replace, so that
    "instead" is said of it, and of no instruction before.
    ``had``: the kind of the counters the event's object had, as an "if" in front asks.
    ``printed``: all the card's words, whose notes in brackets say what a token is that
    a card's name alone tells (``doc.notes_of_tokens``).
    ``moved_as`` outlasts an instruction that moves nothing, and is not told where two
    moved something."""

    last: Named | None = None
    event: Named | None = None
    second: Named | None = None
    player: dict | None = None
    guard: Named | None = None
    zone: str | None = None
    actor: object = None
    chose: bool = False
    group: int = FIRST_GROUP
    sacrificed: bool = False
    paid_x: bool = False
    tells_x: bool = False
    at: int = 0
    moved: tuple[str | None, str | None] | None = None
    stands: str | None = None
    paid: str | None = None
    moved_as: str | None = None
    several: Named | None = None
    theirs: str | None = None
    color: str | None = None
    revealed: bool = False
    shown: bool = False
    hit: Named | None = None
    this_way: str | None = None
    removed: str | None = None
    exploits: bool = False
    attacks: bool = False
    uncast: bool = False
    unplayed: dict | None = None
    destroyed: bool = False
    they: str | None = None
    dealt: Named | None = None
    milled: bool = False
    told: tuple[str, int] | None = None
    much: dict | None = None
    they_are: bool = False
    was: str | None = None
    back: bool = False
    replaces: bool = False
    had: str | None = None
    printed: str = ""

    def it(self) -> Named | None:
        """What "it" stands for: the object of the instruction before, else the event's;
        and the condition in front, where it speaks of an object, speaks of that one.
        "When this Aura enters, if enchanted creature is red, tap it": the card calls
        itself "this Aura", and "it" is the creature the condition is about."""
        before = self.last or self.event
        if self.guard is not None and self.guard.bearer and before == Named(SELF):
            return self.guard
        if self.guard is not None and self.guard == self.hit:
            return self.guard  # what deals the damage is called by its name
        return _the_one((before, self.guard, self.second))

    def that(self, kind: str) -> Named | None:
        """What "that <kind>" stands for: never the card itself, which a card calls by
        its name (CR 201.5) or "this creature". Of an event's two objects: the one that
        is of the kind, where the other is not."""
        second = self.second if self.second and kind in self.second.kinds else None
        spoken = (self.hit or self.last or self.event, self.guard, second)
        first = _the_one(n for n in spoken if n is not None and not n.itself)
        if first is None or kind not in first.kinds:
            return None
        return Named(PARENT, first.kinds) if first.node == EXILED else first

    def that_target(self) -> Named | None:
        """What "that target" stands for: the one the instruction before chose."""
        one = self.hit or self.last
        return one if one is not None and one.node == PARENT else None

    def other_than(self) -> dict | None:
        """What "other" is other than: the card itself where no other object was named,
        the target the instruction before chose, or nothing we can tell."""
        named = (self.last or self.event, self.guard, self.second)
        spoken = [n for n in named if n is not None]
        if all(n.itself for n in spoken):
            return SELF
        one = _the_one(spoken)
        return PARENT if one is not None and one.node == PARENT else None

    def that_players(self) -> str | dict | None:
        """Whose a permanent is that "that player controls", by phase's
        ``ControllerRef``: the player named before, else the one target whose permanents
        an instruction spoke of. Nothing where the words may mean another."""
        if self.player is not None:
            return whose(self.player)
        return None if self.chose or self.event == UNTOLD else self.theirs

    def with_a_player_chosen(self, who: dict | None = None) -> ParseContext:
        """ "That player" is the chosen one, ``who``, where nobody was
        named before; a second "target player" would need a number of its own."""
        another = self.chose or self.player is not None or self.event == UNTOLD
        return replace(self, player=None if another else who, chose=True)

    def of_the_player_it_chooses(self) -> ParseContext:
        """The words of one instruction behind the player it chooses itself."""
        who = {"type": "DeclaredPlayer", "group": self.group}
        return self.with_a_player_chosen(who)

    def after(
        self,
        acted_on: Named | None,
        actor: object = None,
        *,
        chose: bool = False,
        who: dict | None = None,
    ) -> ParseContext:
        """The context of the next instruction; one that names no object leaves it.
        ``chose``: it chose a player, ``who`` by phase's node."""
        told = replace(self, actor=actor, at=self.at + 1)
        told = told.with_a_player_chosen(who) if chose else told
        return told if acted_on is None else replace(told, last=acted_on, guard=None)

    def having_done(self, body: dict) -> ParseContext:
        """What the instruction ``body`` did, as "this way", "those" and "that player
        controls" speak of it."""
        went = self.moved_as
        if (body.get("effect") or {}).get("type") in MOVES:
            went = _moved_as(body) if went is None else None
        theirs = _whose_it_speaks_of(body) or self.theirs
        hit = self.hit if _hits_again(body) else _hit(body)
        done = replace(self, moved_as=went, several=_several_of(body), hit=hit)
        # damage to several, or to one nobody can tell, is what "this way" says then; a
        # target of another instruction is what phase's ``ParentTarget`` says from there
        still = None if _deals(body) or _chooses(body) else self.dealt
        done = replace(done, dealt=hit or still)
        done = replace(done, this_way=_this_way(body), removed=_removed(body))
        done = replace(done, back=_puts_itself_there(body))
        if self.much is not None and not _is_so_much(body, self.much):
            done = replace(done, much=None)
        if _pays_any_amount(body):
            done = replace(done, much=SO_MUCH)
        shown = _reveals(body) and body["effect"].get("count") == 1
        done = replace(done, destroyed=_destroyed(body, before=self.destroyed))
        milled = (body.get("effect") or {}).get("type") == "Mill"
        done = replace(done, theirs=theirs, milled=milled, told=_told_to(body))
        return replace(done, revealed=_reveals(body), shown=shown)

    def of_each(self, kinds: frozenset[str]) -> ParseContext:
        """The context of what is done for each of several: "it" is the one of them."""
        return replace(self, last=Named(PARENT, kinds), several=None)

    def guarded(self, spoke_of: Named | None) -> ParseContext:
        """The context behind a condition that spoke of an object, or of a player, who
        is "they" and "that player" behind it."""
        if spoke_of is not None and spoke_of.kinds == A_PLAYER:
            return replace(self, player=spoke_of.node)
        return self if spoke_of is None else replace(self, guard=spoke_of)


# ── What a trigger's event names ─────────────────────────────────────────────


@dataclass(frozen=True)
class Event:
    """What an event of one mode names. ``holds``: the field of phase's trigger with its
    one object (``None``: it names no object). ``itself``: only where that is the card.
    ``that_player``: phase's node for the player it falls on or whose step it is.
    ``so_much``: it is of so much damage or life. ``its_node``: phase's for the
    object, which for what is dealt damage is no source of the event."""

    holds: str | None = None
    itself: bool = False
    that_player: str | None = None
    so_much: bool = False
    its_node: str = "TriggeringSource"


_OF_ITS_OBJECT = Event("valid_card")
_OF_NO_OBJECT = Event()

#: WHAT EACH EVENT NAMES, by phase's mode for it: the closed table. An event that is not
#: here names nothing we can tell (``UNTOLD``), and one that is names it only where its
#: words are read whole (``oracle_trigger.event``) and no other field of the trigger
#: holds a second object ("Whenever ~ blocks a creature").
EVENTS: dict[str, Event] = {
    "Attacks": _OF_ITS_OBJECT,
    "AttacksOrBlocks": _OF_ITS_OBJECT,
    "Blocks": _OF_ITS_OBJECT,
    "ChangesZone": _OF_ITS_OBJECT,
    "CounterAdded": _OF_ITS_OBJECT,
    "DamageReceived": Event("valid_card", so_much=True, its_node="EventTarget"),
    "EntersOrAttacks": _OF_ITS_OBJECT,
    "Sacrificed": _OF_ITS_OBJECT,
    "SpellCast": _OF_ITS_OBJECT,
    "Taps": _OF_ITS_OBJECT,
    "TurnFaceUp": _OF_ITS_OBJECT,
    "Untaps": _OF_ITS_OBJECT,
    "DamageDone": Event(
        "valid_source", itself=True, that_player="TriggeringPlayer", so_much=True
    ),
    "Phase": Event(that_player="ScopedPlayer"),
    "Drawn": _OF_NO_OBJECT,
    "LifeGained": replace(_OF_NO_OBJECT, so_much=True),
    "LifeLost": replace(_OF_NO_OBJECT, so_much=True),
    "ManaExpend": _OF_NO_OBJECT,
    "PlayerPerformedAction": _OF_NO_OBJECT,
}
#: The fields of a trigger that hold who or what its event is about.
ABOUT = ("valid_card", "valid_source", "valid_target")
ANY_PLAYER = {"type": "Player"}
#: The creature the event's exploited, as phase calls it.
EXPLOITED = {"type": "EventTarget"}
_SPELL = frozenset({"spell"})
_PERMANENT = frozenset(t.lower() for t in PERMANENT_TYPES)


def kinds_of(node: object) -> frozenset[str]:
    """The kinds a filter calls its object by: its card types; a subtype alone is a
    permanent's and a creature's only where its line says so, so it adds none. Of one
    thing or another ("artifact or creature") only a kind both are."""
    if not isinstance(node, dict):
        return frozenset()
    if node.get("type") in ("Or", "And"):
        several = [kinds_of(n) for n in node.get("filters") or () if n != SELF]
        if node["type"] == "And" or not several:
            return frozenset().union(*several)
        return frozenset.intersection(*several)
    held = node.get("type_filters") or ()
    kinds = {kind.lower() for kind in held if isinstance(kind, str)}
    if kinds & _PERMANENT:
        kinds.add("permanent")
    props = node.get("properties") or ()
    zones = [p.get("zone") for p in props if p.get("type") == "InZone"]
    if any(zone != "Battlefield" for zone in zones):
        kinds.add("card")
    return frozenset(kinds)


#: Phase's word for how much damage or life an event was of.
SO_MUCH = {"type": "Ref", "qty": {"type": "EventContextAmount"}}


def _is_so_much(body: dict, much: dict) -> bool:
    """Whether the instruction ``body`` is done with ``much`` itself ("you draw that
    many cards and lose that much life"). Behind any other, "that much" may be what it
    did."""
    effect = body.get("effect") or {}
    counts = [effect[name] for name in ("count", "amount") if name in effect]
    return counts == [much] and not any(body.get(name) for name in _SEVERAL)


def _puts_itself_there(body: dict) -> bool:
    effect = body.get("effect") or {}
    to = (effect.get("type"), effect.get("destination"), effect.get("target"))
    return to == ("ChangeZone", "Battlefield", SELF)


def _pays_any_amount(body: dict) -> bool:
    """ "You may pay any amount of {E}." """
    cost = (body.get("effect") or {}).get("cost") or {}
    much = (cost.get("amount") or {}).get("qty") or {}
    return cost.get("type") == "PayEnergy" and much.get("type") == "Variable"


def of_trigger(trig: dict | None) -> ParseContext:
    """What the event of ``trig`` names, and how much it is of."""
    told = _named_by_the_event(trig)
    if trig is None or trig.get("batched") or not isinstance(trig.get("mode"), str):
        return told
    event = EVENTS.get(trig["mode"], Event())
    return replace(told, much=SO_MUCH) if event.so_much else told


def _named_by_the_event(trig: dict | None) -> ParseContext:
    """The objects and the player, by phase's own fields for them (``EVENTS``)."""
    if trig is None:
        return ParseContext()
    mode = trig.get("mode")
    named = EVENTS.get(mode) if isinstance(mode, str) else None
    beside = [trig.get(f) for f in ABOUT if named is None or f != named.holds]
    if named is None or trig.get("batched") or not all(map(_no_object, beside)):
        return ParseContext(event=UNTOLD, exploits=mode == "Exploited")
    player = _that_player(trig, named)
    if named.holds is None:
        return ParseContext(player=player)
    held = trig.get(named.holds)
    zone = "Graveyard" if trig.get("destination") == "Graveyard" else None
    went = (trig.get("origin"), trig.get("destination"))
    told = ParseContext(
        player=player,
        zone=zone,
        moved=went if mode == "ChangesZone" else None,
        attacks=mode == "Attacks",
    )
    if held == SELF:
        return replace(told, event=Named(SELF))
    if named.itself or not isinstance(held, dict):
        return ParseContext(event=UNTOLD, player=player)
    kinds = _SPELL if mode == "SpellCast" else kinds_of(held)
    if zone == "Graveyard":
        kinds |= {"card"}  # what died is a card there (CR 400.7)
    return replace(told, event=Named({"type": named.its_node}, kinds))


def _an_opponent(node: object) -> bool:
    """Whether ``node`` is phase's form for "an opponent": the same form with a kind or
    a property is an object an opponent controls."""
    held = node if isinstance(node, dict) else {}
    of_a_kind = held.get("type_filters") or held.get("properties")
    if held.get("type") == "Opponent":
        return True
    return held.get("controller") == "Opponent" and not of_a_kind


def _no_object(node: object) -> bool:
    """Whether a field beside the event's object names no second object."""
    of_nobody = node in (None, ANY_PLAYER, {"type": "Controller"})
    return of_nobody or _an_opponent(node)


def _that_player(trig: dict, named: Event) -> dict | None:
    """The one player the event names, where it names one: whom damage was dealt to, or
    whose step begins ("each player's upkeep", "each opponent's")."""
    who = trig.get("valid_target")
    if named.that_player is None or not (who == ANY_PLAYER or _an_opponent(who)):
        return None
    return {"type": named.that_player}


# ── What phase's own instructions named ──────────────────────────────────────

#: Instructions that name no object "it" could stand for.
_OF_PLAYERS = frozenset(
    {
        "Draw",
        "GainLife",
        "LoseLife",
        "Scry",
        "Surveil",
        "Shuffle",
        "DamageEachPlayer",
        "PayCost",
        "Mana",
    }
)
#: The costs that are paid without choosing an object (CR 118.12).
_OBJECTLESS_COSTS = frozenset({"Mana", "PayLife", "PayEnergy", "SayPhrase"})


def _picks_an_object(effect: dict) -> bool:
    """Whether a payment or mana added chooses an object "it" could then mean: a
    creature tapped or sacrificed for the cost, a target."""
    if effect.get("type") == "PayCost":
        return (effect.get("cost") or {}).get("type") not in _OBJECTLESS_COSTS
    return effect.get("type") == "Mana" and bool(effect.get("target"))


def chosen_player(body: dict) -> dict | None:
    """The player ``body`` chooses, by phase's number, as "that player" behind it names
    them. Nothing where it chooses none: phase numbers objects chosen as well."""
    target = (body.get("effect") or {}).get("target")
    group = body.get("declares_chosen_group")
    if group is None or not (target == ANY_PLAYER or _an_opponent(target)):
        return None
    return {"type": "DeclaredPlayer", "group": group}


def _told_to(body: dict) -> tuple[str, int] | None:
    """The instruction ``body`` gives each of the players it chooses, and phase's number
    for them."""
    kind = (body.get("effect") or {}).get("type")
    who = chosen_player(body) if kind in DEEDS and body.get("multi_target") else None
    return None if who is None else (str(kind), who["group"])


#: Phase's word for the one player an instruction targets, as whose a permanent is.
_THE_TARGET = "TargetPlayer"


def _whose_it_speaks_of(body: dict) -> str | None:
    """Whether the effect of ``body`` is on permanents of a player it targets, once and
    for one player: under "for each opponent" the word stands for each of them."""
    if body.get("multi_target") or any(map(body.get, _SEVERAL)):
        return None
    return _THE_TARGET if _is_said(body.get("effect"), _THE_TARGET) else None


def _is_said(node: object, whose_it_is: str) -> bool:
    """Whether a filter under ``node`` is for the permanents of ``whose_it_is``."""
    if isinstance(node, list):
        return any(_is_said(held, whose_it_is) for held in node)
    if not isinstance(node, dict):
        return False
    own = node.get("controller") == whose_it_is
    return own or _is_said([*node.values()], whose_it_is)


def whose(player: dict) -> str | dict:
    """``player`` as phase's ``ControllerRef`` says whose a permanent is."""
    said = {name: held for name, held in player.items() if name != "type"}
    return {player["type"]: said} if said else player["type"]


def _each_on_the_target(branches: Iterable[dict]) -> bool:
    """Whether each of the things chosen between is for the target chosen before."""
    held = [
        static.get("affected")
        for branch in branches
        for static in branch["effect"].get("static_abilities") or ({},)
    ]
    return bool(held) and all(node == PARENT for node in held)


#: The instructions that leave the one they act on what it was and where it was.
_ON_THE_SAME = frozenset(
    {"PreventDamage", "SetTapState", "PutCounter", "Pump", "GenericEffect"}
)


def picks_a_card(body: dict) -> bool:
    """Whether ``body`` shows a hand and has you choose one card of it."""
    effect = body.get("effect") or {}
    told = effect.get("count"), effect.get("cardinality"), effect.get("choice_count")
    return effect.get("type") == "RevealHand" and not any(told)


def acted_on(body: dict) -> Named | None:
    """The object a body phase typed acts on, as its ``target`` says it."""
    effect = body.get("effect") or {}
    kind, target = effect.get("type"), effect.get("target")
    if kind == "Unimplemented":
        return UNTOLD
    if picks_a_card(body):
        return Named(PARENT, frozenset({"card"}))
    if (kind, target, effect.get("destination")) == ("ChangeZone", PARENT, "Exile"):
        return None  # "Exile that card.": still that one
    if kind in _OF_PLAYERS and not _picks_an_object(effect):
        return None
    if kind == "ChooseOneOf" and _each_on_the_target(effect.get("branches") or ()):
        return None  # "target creature gains your choice of ...": still that one
    if target in (SELF, TRIGGERING):
        return Named(target)
    if target == PARENT and kind in _ON_THE_SAME:
        return None  # "prevent all damage that would be dealt to it": still that one
    many = (body.get("multi_target") or {}).get("max", 1)
    one = many in (1, {"type": "Fixed", "value": 1}) and not any(
        map(body.get, _SEVERAL)
    )
    chosen = isinstance(target, dict) and target.get("type") in ("Typed", "Or")
    single = effect.get("scope", {"type": "Single"}) == {"type": "Single"}
    if chosen and one and single and kind in ON_A_TARGET:
        exiled = (kind, effect.get("destination")) == ("ChangeZone", "Exile")
        # it is a card there (CR 400.7)
        return Named(PARENT, kinds_of(target) | ({"card"} if exiled else frozenset()))
    return UNTOLD


#: What "that permanent or player" calls, where any target was chosen.
PERMANENT_OR_PLAYER = "permanent or player"
#: What a condition says it is, that asked for a player.
A_PLAYER = frozenset({"player"})


#: What a target of an instruction's own is, by phase's type.
_CHOSEN = ("Any", "Typed", "Or", "Player")


def _hit(body: dict) -> Named | None:
    """The one target ``body`` has the card itself deal damage to. A card calls itself
    by its name, so that "that creature" behind it is the one that was hit. Nothing
    where another object deals it: two were named then."""
    effect = body.get("effect") or {}
    target = effect.get("target") or {}
    chosen = target.get("type") in _CHOSEN
    alone = not any(map(body.get, (*_SEVERAL, "multi_target", "distribute")))
    if effect.get("type") != "DealDamage" or effect.get("damage_source"):
        return None
    if not chosen or not alone:
        return None
    if target["type"] == "Any":
        return Named(PARENT, frozenset({PERMANENT_OR_PLAYER}))
    return Named(PARENT, kinds_of(target))


def _chooses(body: dict) -> bool:
    """Whether the instruction has a target of its own, or a player it chooses."""
    target = (body.get("effect") or {}).get("target") or {}
    declared = body.get("declares_chosen_group") is not None
    return declared or target.get("type") in _CHOSEN


def _deals(body: dict) -> bool:
    kind = (body.get("effect") or {}).get("type")
    return kind == "DealDamage" or kind in DAMAGE_TO_MANY


def _hits_again(body: dict) -> bool:
    """Whether the card deals damage to the one named before: "~ deals 5 damage to that
    permanent or player"."""
    effect = body.get("effect") or {}
    dealt = effect.get("type") == "DealDamage" and not effect.get("damage_source")
    return dealt and effect.get("target") == PARENT


#: Damage to more than one target.
DAMAGE_TO_MANY = ("DamageAll", "DamageEachPlayer")
#: What an instruction did to the card it moved, by the zone it went to.
_MOVED_AS = {"Hand": "returned", "Exile": "exiled"}
MOVES = frozenset({"ChangeZone", "ChangeZoneAll", "Bounce", "BounceAll"})


def _moved_as(body: dict) -> str | None:
    """ "Returned", "exiled": said of the one object ``body`` moved, if it did."""
    effect, one = body.get("effect") or {}, acted_on(body)
    if effect.get("type") != "ChangeZone" or one is None or one == UNTOLD:
        return None
    return _MOVED_AS.get(str(effect.get("destination")))


#: The effects whose ``target`` is a group: they act on each of it.
OF_A_GROUP = frozenset(
    {
        "BounceAll",
        "ChangeZoneAll",
        "DamageAll",
        "DestroyAll",
        "PumpAll",
        "PutCounterAll",
    }
)


#: Instructions that show the top of your library, or go through it.
_SHOWS = frozenset({"RevealTop", "RevealUntil"})


#: What puts cards into a graveyard and leaves phase the set of them.
_BURIES = MOVES | {"Mill"}


def _destroyed(body: dict, *, before: bool) -> bool:
    """Whether the cards that went to a graveyard "this way" were destroyed: ``body``
    did it, or moved none after the one that did."""
    kind = (body.get("effect") or {}).get("type")
    if kind in ("Destroy", "DestroyAll"):
        return True
    return before and kind not in _BURIES | {"Sacrifice", "Discard", "Unimplemented"}


def _this_way(body: dict) -> str | None:
    effect = body.get("effect") or {}
    if effect.get("type") == "RemoveCounter":
        return "removed"
    if effect.get("type") in _BURIES and effect.get("destination") == "Graveyard":
        return "put into a graveyard"
    exiled = effect.get("type") in MOVES and effect.get("destination") == "Exile"
    return "exiled" if exiled else None


def _removed(body: dict) -> str | None:
    """The kind of the counters ``body`` removed, where it says one."""
    effect = body.get("effect") or {}
    kind = effect.get("counter_type") if effect.get("type") == "RemoveCounter" else None
    return kind if isinstance(kind, str) else None


def _reveals(body: dict) -> bool:
    effect = body.get("effect") or {}
    kind, yours = effect.get("type"), effect.get("player") == {"type": "Controller"}
    return yours and (kind in _SHOWS or (kind == "Dig" and bool(effect.get("reveal"))))


def _several_of(body: dict) -> Named | None:
    """The objects ``body`` acted on where they were more than one."""
    effect = body.get("effect") or {}
    kind, many = effect.get("type"), body.get("multi_target")
    if kind == "Token" and effect.get("count") != {"type": "Fixed", "value": 1}:
        return Named(LAST_CREATED, frozenset({"token"}))
    several = kind in OF_A_GROUP or (many and kind in _ON_TARGETS)
    if not several or any(map(body.get, _SEVERAL)):
        return None
    target = effect.get("target") or {}
    return Named(target if kind in OF_A_GROUP else PARENT, kinds_of(target))


#: The cost's word for what it does to the one object it takes, by phase's type.
_PAID_AS = {"Sacrifice": "sacrificed", "TapCreatures": "tapped", "Discard": "discarded"}
#: What a player is told to do with an object of theirs, as a later sentence asks who
#: did not: phase's instruction, and how it says the object went (``ThisWayCause``).
DEEDS = {
    kind: went.capitalize() for kind, went in _PAID_AS.items() if kind != "TapCreatures"
}


def paid_as(cost: object) -> str | None:
    """What the cost did to the one object it took: nothing where it took more than one,
    or the card itself."""
    parts = cost.get("costs", [cost]) if isinstance(cost, dict) else []
    took = [part for part in parts if part.get("type") in _PAID_AS]
    if len(took) != 1:
        return None
    (part,) = took
    held = part.get("requirement") or part
    itself = part.get("target") == SELF or part.get("self_ref")
    alone = held.get("count") in (1, {"type": "Fixed", "value": 1})
    return _PAID_AS[part["type"]] if alone and not itself else None


#: The fields of a body that is done more than once, by several players, or beside
#: another: each time or part of it names an object of its own.
_SEVERAL = ("player_scope", "repeat_for", "instruction_join")
#: Instructions whose typed ``target`` is one object chosen as a target.
ON_A_TARGET = frozenset(
    {
        "SetTapState",
        "PutCounter",
        "Pump",
        "Destroy",
        "ChangeZone",
        "Bounce",
        "TargetOnly",
        "GainControl",
        "GenericEffect",
    }
)
#: Those that may choose several, an effect for a while among them.
_ON_TARGETS = ON_A_TARGET | {"GenericEffect"}
