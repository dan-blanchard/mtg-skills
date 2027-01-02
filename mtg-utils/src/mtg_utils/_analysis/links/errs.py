"""WHICH WAY A COUNTED READING ERRS, for the readout: a trigger's event
(``how_often``) and a condition (``gates``, ``holds``) read at a count that is known to
be a little off for some kinds. The table's rows with an ``asks`` block
(``data/quick_pass.json``) name the keys of each and the direction (``high``, ``low``,
``either``); :func:`of_link` finds the rows a family's link meets, :func:`said` says
them. No number reads this: it changes no figure and no status.

A key ends in ``*`` for every key that begins so; the first row that names a key in the
table's order is its row. ``looked``: ``cast`` for a condition looked at as the card is
cast or enters, ``out`` for one looked at later. ``amounts``: the kinds an amount
counts, said where nobody counted what the card's own player has (``own_deck``). Of a
condition's negation (``not:``) the direction turns round; of "this or that" each arm
says its own.

The other words come otherwise: :data:`OWN_COLOUR`, :data:`HALF_OF_A_TYPE`,
:data:`A_SECOND_LAND`, :data:`AN_EMPTY_HAND`,
:data:`A_LIFE_OF_ITS_OWN`, :data:`A_CARD_SET_ASIDE`,
:data:`A_TAP_OF_ANOTHER`, :data:`WORN`,
:data:`TO_USE`, :data:`SCRIED_FOR`, :data:`ONE_OF_THE_LEFT` and those of
:func:`_of_what_it_does` are built here, and a draw of two to the X cards says both
directions of its own row (``how_many.TWO_TO_X_ROW``, ``says``).
"""

from __future__ import annotations

import functools
from typing import TYPE_CHECKING, Any, NamedTuple

from mtg_utils._analysis.links import (
    fed,
    gates,
    growing,
    having,
    holds,
    how_many,
    how_often,
    mana_impact,
    mana_use,
    own_casts,
    own_counts,
    own_deck,
    rare_conditions,
    token_counts,
)
from mtg_utils._analysis.links import quick_pass as qp
from mtg_utils._analysis.links.bodies import BodyLink, MadeBodyLink
from mtg_utils._analysis.links.boosts import card_boost_links
from mtg_utils._analysis.links.deaths import DeathLink, card_leave_links
from mtg_utils._analysis.links.effect_events import DEFENSE, THEIR_GIFT
from mtg_utils._analysis.links.fed import PREDEFINED
from mtg_utils._analysis.links.graveyard_moves import ANY_NUMBER
from mtg_utils._analysis.links.mana import ManaLink, card_mana_links
from mtg_utils._analysis.links.supplies import COST_WORDS
from mtg_utils._card_ir.crosswalk.core import tag_of
from mtg_utils._card_ir.crosswalk.reads import (
    ITS_END,
    ITS_HIT,
    at_instant_speed,
    effect_targets_optional,
    effect_wrapper_field,
    iter_typed_nodes,
    static_modes,
)
from mtg_utils._card_ir.mirror.runtime import MISSING

if TYPE_CHECKING:
    from collections.abc import Iterable, Mapping

    from mtg_utils._analysis.links.bodies import BodyLink
    from mtg_utils._analysis.links.creature_body import CreatureBody
    from mtg_utils._analysis.links.gates import Gate
    from mtg_utils._analysis.links.impact import Board

#: The word the table's rows of this module are filed under.
ERRS = "a counted reading, and which way it errs"
HIGH, LOW, EITHER = "high", "low", "either"
#: The readout's words for a row's direction that a table's cell shows.
WAYS = (HIGH.upper(), LOW.upper())
_TURNED = {HIGH: LOW, LOW: HIGH}
_KICKED = "AdditionalCostPaid"
#: phase's narrowing of a land that is no basic one (CR 205.4a).
_NONBASIC = "NotSupertype:Basic"
#: The key of an event narrowed by what no file counts, beside its row's own.
_NARROWED = "narrowed"
#: The key of an "or" one permanent may answer twice: a kind beside a card type.
_BOTH_ARMS = "both arms"
_CARD_TYPES = frozenset({"enters_artifact", "enters_creature", "enters_enchantment"})
_CAST, _OUT = "cast", "out"
#: An Equipment is worn on every turn it is out, and its price is paid as often as
#: counted: where that is under this share of the equips our own reading pays for, the
#: worn worth is said to be high.
_WORN_UNDER = 0.7


class Err(NamedTuple):
    """One row a link meets, and which way it errs there."""

    row: str
    way: str
    why: str


#: The word on an Equipment's equip where its count is far under our reading of it.
WORN = Err(
    "own.worn",
    HIGH,
    "worn on every turn it is out, though its equip is paid for far less often than the"
    " boost's own reading pays for it",
)


@functools.cache
def _rows() -> tuple[Mapping[str, Any], ...]:
    return tuple(row for row in qp.table()["rows"] if "asks" in row)


def _names(keys: Iterable[str], key: str) -> bool:
    return any(
        key.startswith(one[:-1]) if one.endswith("*") else key == one for one in keys
    )


def _err(row: Mapping[str, Any], *, turned: bool = False) -> Err:
    way = str(row["direction"])
    return Err(
        str(row["id"]), _TURNED.get(way, way) if turned else way, str(row["formula"])
    )


def of_event(row: str, board: Board, *, narrowed: bool = False) -> tuple[Err, ...]:
    """The rows of what a trigger waits for (``how_often.Event``'s ``row``), read on
    ``board``."""
    if not row:
        return ()
    parts = how_often.parts(row)
    placed = any(how_often.is_placed_on(one, board) for one in parts)
    ladder = (_err(qp.row(how_often.LADDER_ROW)),) if placed else ()
    keys = [row] if _met("events", [row]) else parts
    if any(map(having.enters, parts)) and _CARD_TYPES.intersection(parts):
        keys = [*keys, _BOTH_ARMS]
    return ladder + _met("events", [*keys, *([_NARROWED] if narrowed else [])])


def of_gate(gate: Gate) -> tuple[Err, ...]:
    """The rows of what a line waits for (``gates.Gate``)."""
    turned = gate.kind.startswith(holds.NOT)
    key = gate.kind.removeprefix(holds.NOT)
    keys = [k for k, _ in holds.arms_of(key)] if key.startswith(holds.ANY_OF) else [key]
    looked = _CAST if gate.when == gates.AS_CAST else _OUT
    return _met("conditions", keys, looked=looked, turned=turned)


def _met(
    block: str, keys: Iterable[str], *, looked: str = "", turned: bool = False
) -> tuple[Err, ...]:
    out: dict[str, Err] = {}
    for key in keys:
        for row in _rows():
            asks = row["asks"]
            if asks["looked"] in ("", looked) and _names(asks.get(block, ()), key):
                out[str(row["id"])] = _err(row, turned=turned)
                break
    return tuple(out.values())


#: "Any number of target cards from your graveyard" (The Bath Song, Quintorius Kand).
ALL_THAT_LIE_THERE = Err(
    "CR 107.1c",
    HIGH,
    "any number of cards is read as all that lie there, and a player may leave some",
)
#: "Discover again for the same value" (Curator of Sun's Creation).
NO_BOUND_TAKEN = Err(
    "CR 701.57a",
    HIGH,
    "another discover's number is taken as no bound at all, and those a deck plays say"
    " 3 to 5",
)
#: "Whenever an opponent loses life" (``how_often.LIFE_TAKEN``).
HITS_ALONE = Err(
    "CR 120.3a",
    LOW,
    "of an opponent's losses on your turn your creatures' hits alone are counted: what"
    " they pay then and what you drain is left out, and where the card is a creature"
    " its own hits come as often as an average one's, whatever keeps blockers off it",
)

#: An event asked of a colour the card itself is: the file counts the colour among
#: every deck's creatures, a deck that casts the card holds more of it.
OWN_COLOUR = Err(
    "CR 202.2",
    HIGH,
    "an event narrowed by the card's own colour, at the one condition value: a deck"
    " that casts the card plays that colour, so every deck's share of it is not this"
    " deck's",
)


#: "Activate only if" something no file counts: the one condition value was measured on
#: conditions a card's own deck is built to meet.
TO_USE = Err(
    "CR 602.1b",
    HIGH,
    "an ability that may be activated only if something is so that no file counts, at"
    " the one condition value",
)


#: A Vehicle's line it may use only as a creature, at the counted share of its turns
#: it is crewed (``data/vehicle_crew.json``).
THE_CREW = Err(
    "CR 702.122a",
    HIGH,
    "usable only while crewed, at the share of turns the logs show it crewed: the"
    " creature tapped to crew it is not charged",
)


#: A creature with a {T} ability of its own, whose body is its whole body's.
ITS_TAPS = Err(
    "CR 107.5",
    HIGH,
    "the turns it taps for its own ability are not taken off: attacking, blocking and"
    " {T} share one untapping a round",
)
#: A Vehicle with one, which is not crewed on the turns that tap took.
A_TAP_TAKEN_OFF = Err(
    "CR 107.5",
    LOW,
    "not crewed on any turn its own ability tapped it, though the attack was at times"
    " the better use",
)


#: ... on its death that turn: the share is of instants and the like, cast as a creature
#: was about to die (``data/returns.json``).
A_DEATH_NOT_ANSWERED = Err(
    "returns.granted",
    HIGH,
    "counted on spells cast in answer to a creature's death, and this one is handed out"
    " at a time of its own: its creature dies less often that turn",
)
#: A trigger handed for one turn to the creature you pick, on its combat damage.
A_HIT_YOU_PICK = Err(
    "turn_events.hits_player",
    LOW,
    "its creature hits as often as any of yours does on such a turn, though you pick"
    " it, at times once the blocks are known",
)


#: A removal made once, as large as the life you gained this turn.
A_GAIN_WAITED_FOR = Err(
    "turn_events.as_cast",
    LOW,
    "made on a turn you gained life as often as any card that asks for a gain is cast"
    " on one, though its player waits for it, and picks a creature that small",
)
#: A condition counted on the card's own log, read where no log is counted.
NOBODY_COUNTED_IT = Err(
    "own.there",
    EITHER,
    "what it asks for is there as often as the one condition value says, and so is the"
    ' lack of it where the line has an "otherwise": its card\'s own log is not counted'
    " here, and nobody counted it else",
)


#: A creature put onto the battlefield for the turn, then returned to your hand.
A_LOSS_BEFORE_ITS_RETURN = Err(
    "CR 603.7c",
    HIGH,
    "a creature that dies in the turn it is put there for stays in the graveyard, and"
    " every one is read as returned",
)


#: A mode that moves a battle's counters: its card's count is the whole choice's,
#: so it is read on the turns a battle stands, at the ladder's step
#: (``effect_events_impact``).
A_BATTLE_TO_STAND = Err(
    "CR 310.4",
    EITHER,
    "three counters on the turns a battle stands, the ladder's 'even': no file counts"
    " which half of the choice is taken",
)


#: "The greatest power and/or toughness among others": the larger of two counts, read
#: as the one a board carries (``boosts._count_key``).
ONE_OF_TWO = Err(
    "ADR-0070",
    LOW,
    "the larger of two counts read as the one a board carries: the other is at times"
    " the larger",
)


#: A land made a body as large as your lands: it can die as a creature does (CR 704.5g).
A_LAND_AT_RISK = Err(
    "CR 704.5g",
    HIGH,
    "a land made a creature can die, and that land is lost with it: not charged",
)


#: A body made with hexproof or indestructible (``bodies.MadeBodyLink.kept``): yours and
#: the price of one an opponent gets (The Sentry's Void) alike.
A_BODY_THAT_HOLDS = Err(
    "CR 702.11b",
    LOW,
    "the keyword that keeps the made body out longer is not in what it is worth",
)
#: A copy of a card another ability of the card exiled ("exile up to one other target
#: creature you control", Mardu Siegebreaker): every use is read as finding one.
AN_EXILE_THERE = Err(
    "CR 707.2",
    HIGH,
    "a copy of the card its other ability exiled, read as if one was exiled each time",
)


#: The second land of a turn, of a line whose own log nobody counted: Tannuk, Memorial
#: Ensign's own is .24 of its uses, where every set's turns bring .02 to .03.
A_SECOND_LAND = Err(
    "ADR-0070",
    LOW,
    "the second land of a turn, as often as every set's decks have one: a deck that"
    " plays the card brings lands beside its land drop",
)


#: A hand of one card or none, of a line whose holders' own hands nobody counted: Blood
#: Scrivener's are empty on .13 of the turns begun with it out, the average deck's .05.
AN_EMPTY_HAND = Err(
    "ADR-0070",
    LOW,
    "a hand played out as often as the average deck's: a deck that holds the card plays"
    " its own out sooner",
)


#: Your life above its start as often as the average deck's (``rare_conditions``),
#: for a card that gains life itself: Elenda, Saint of Dusk has lifelink, Cosmos Elixir
#: gains 2 life a turn until you are above it.
A_LIFE_OF_ITS_OWN = Err(
    "CR 702.15b",
    LOW,
    "your life above its start as often as the average deck's: the life the card gains"
    " itself keeps it there longer",
)


#: A hideaway's card, played once its card's other line may (``gates.PLAYED_LATER``):
#: Rabble Rousing's ten creatures, five of them its own tokens.
A_CARD_SET_ASIDE = Err(
    "CR 702.75a",
    LOW,
    "the card set aside is played as often as the average deck meets what that asks:"
    " what the card's own lines bring to it is not counted",
)


#: Mana whose price is another permanent's tap (Gene Pollinator), no use of which the
#: log lists.
A_TAP_OF_ANOTHER = Err(
    "ADR-0070",
    LOW,
    "mana that taps another permanent of yours too, read once a game: it can come every"
    " turn that one is to spare",
)


#: A line that puts a +1/+1 counter on its card and then reads the card's power
#: (Rust Harvester), with no log of the power it was used at.
THE_COUNTERS_BEFORE = Err(
    "CR 122.1a",
    LOW,
    "its power with the counter this use puts first: the counters its uses before"
    " left on it are not read",
)


def _reads_its_power_grown(link: object, card: dict) -> bool:
    """Whether ``link`` is a use whose power holds the counters its own line puts
    first and no more (:func:`~.impact.put_first`)."""
    from mtg_utils._analysis.links.impact import put_first

    logged = getattr(link, "own_use", None)
    if logged is not None and logged.size is not None:
        return False
    amount = getattr(link, "amount_at", None)
    reads = (
        getattr(link, "by_own_power", False)
        or getattr(link, "amount_key", "") == having.OWN_POWER
        or bool(amount and amount[0] == having.OWN_POWER)
    )
    return reads and put_first(card, link) > 0


#: A sweep a permanent brings, its own side read at the share counted on the sweeps
#: of its kind: they are spells, cast at their player's moment.
A_PERMANENTS_SWEEP = Err(
    "CR 603.6a",
    HIGH,
    "your own side at the share counted on sweeps of its kind, which are spells: a"
    " permanent's comes where its player has built for it",
)


def _sweeps_by_its_permanent(link: object, board: Board) -> bool:
    """Whether ``link`` is a permanent's sweep (its enters or its door) whose own side
    the share of its kind reads."""
    if not isinstance(link, DeathLink) or link.reach != "all":
        return False
    if link.delivery not in ("triggered:enters", "triggered:unlockdoor"):
        return False
    swept = own_counts.swept_yours(link, board)
    return swept is not None and swept.of_ours < 1


#: A body made by what the wearer does, where nothing counts how often (Avacyn's
#: Collar): its creature is taken to die, once.
A_WEARER_THAT_DIES = Err(
    "CR 700.4",
    HIGH,
    "the creature that wears it is taken to die, once",
)


#: Damage divided as its player chooses, by a counted amount (Ureni): dealt to the
#: smallest first.
SMALLEST_FIRST = Err(
    "CR 601.2d",
    HIGH,
    "dealt to the smallest first, the most it can kill",
)


#: A removal of a nonbasic land, and what follows each one removed (White Orchid
#: Phantom's search).
A_POOLED_LAND = Err(
    "CR 205.4a",
    LOW,
    "nonbasic lands read from the supply of every deck pooled: the opponent who plays"
    " one worth removing is picked",
)


#: A draw on the death of a creature its own spell pumps, that spell lowering the
#: toughness too (Desperate Measures).
ITS_OWN_KILL = Err(
    "CR 704.5f",
    LOW,
    "the creature dies this turn as often as any pumped one does: the toughness its"
    " spell takes kills it more often",
)


def _takes_a_nonbasic_land(link: object, card: dict) -> bool:
    """Whether ``link``, or the removal it is done for each of (``done_to``), takes
    nonbasic lands alone."""

    def alone(one: object) -> bool:
        narrowed = getattr(one, "narrowed", ())
        return getattr(one, "types", ()) == ("Land",) and _NONBASIC in narrowed

    if done := getattr(link, "done_to", ""):
        return any(
            alone(one) for one in card_leave_links(card) if one.instruction == done
        )
    return alone(link)


def _draws_on_its_own_shrunk(link: object, card: dict) -> bool:
    """Whether ``link`` is a draw that waits on the death of a creature the same
    ability pumps and lowers the toughness of."""
    if type(link).__name__ != "DrawLink" or gates.pumped_dies(link, card) is None:
        return False
    return any(
        (one.toughness or 0) < 0 and one.unit == gates.line_of(link)
        for one in card_boost_links(card)
    )


def _smallest_takes_first(link: object) -> bool:
    return getattr(link, "divided", False) and bool(
        getattr(link, "counted_amount", False)
        or getattr(link, "counts", "")
        or getattr(link, "by_own_power", False)
    )


def of_its_bar(card: dict) -> tuple[Err, ...]:
    """The rows of what holds a creature back from its own attack or block, each said of
    those turns."""
    return tuple(
        err._replace(why=f"the turns it is held back: {err.why}")
        for gate in gates.of_its_bar(card)
        for err in of_gate(gate)
    )


def _handed_at_its_own_time(link: object, card: dict) -> bool:
    """Whether ``link`` is of a trigger on a creature's death that turn which its card
    cannot hand out as that creature is about to die (a Saga's chapter, a sorcery)."""
    at = gates.unit_of(card, link)
    waits = getattr(link, "lent_waits", "") == ITS_END
    return waits and at is not None and not at_instant_speed(at[0], at[0].units[at[1]])


def of_its_taps(card: dict) -> tuple[Err, ...]:
    """What a body with a {T} ability of its own is not charged, or charged in full
    (``body_presence.charged_for_its_taps``): the card's, the one it turns into, or the
    one it becomes for good."""
    from mtg_utils._analysis.links import animated, back_face
    from mtg_utils._analysis.links import body_presence as bp
    from mtg_utils._analysis.links.creature_body import card_body

    body, taps = card_body(card), bp.own_taps(card)
    if taps and (body.creature or body.crew is not None):
        return (A_TAP_TAKEN_OFF if bp.charged_for_its_taps(body) else ITS_TAPS,)
    woken, turned = animated.becomes(card), back_face.back(card)
    stays = taps and woken is not None and woken.kind in animated.STAYS_ONE
    if turned is not None and turned.creature:
        stays = stays or bp.own_taps(card, back=True)
    return (ITS_TAPS,) if stays else ()


def _of_its_loss(err: Err) -> Err:
    """A row of what spares a card discarded ("discard a card unless you control another
    creature with power 2 or less"), said of the cards left: the other way."""
    return err._replace(way=_TURNED.get(err.way, err.way))


def _gains_life_itself(link: object, card: dict) -> bool:
    """Whether the card itself gains you life, as it hits (CR 702.15b) or by a line, and
    ``link`` is not what comes while you have not (Cosmos Elixir's life)."""
    from mtg_utils._analysis.links.life import card_life_links

    at = gates.unit_of(card, link)
    if at is None or any(arm.arm == "rest" for arm in getattr(link, "branch", ())):
        return False
    gained = (one.verb for one in card_life_links(card) if one.whose == "yours")
    return fed.gains_as_it_hits(at[0]) or "GainLife" in gained


def _waits_for_an_empty_hand(gate: Gate, board: Board) -> bool:
    """Whether ``gate`` asks for a hand of one card or none at the average deck's share
    (``gates.Gate.own``: its holders' own)."""
    own = board.own_counts and gate.own is not None
    return gate.kind == holds.HAND and gate.least <= 1 and not own


def _waits_for_a_second_land(link: object, card: dict, board: Board) -> bool:
    """Whether ``link`` asks for the turn's second land and no count of its own says how
    often that comes (``own_counts.second_share``)."""
    if getattr(link, "second_of", "") != having.A_LAND:
        return False
    counted = getattr(own_counts.where_read(card, link, board), "own_use", None)
    return counted is None or counted.second is None


#: A draw asked of the card revealed after your own scry, which puts such a card there
#: more often than the one condition value says.
SCRIED_FOR = Err(
    "CR 701.22a",
    LOW,
    "a draw asked of the card revealed after a scry, at the one condition value: the"
    " scry leaves the card asked for on top more often than that",
)


#: Tokens for each of several exiled cards that were left, a number no count of the
#: board gives: read as one.
ONE_OF_THE_LEFT = Err(
    "TK.5",
    LOW,
    "a token for each card left of several exiled off your library, read as one",
)


def _of_its_line(link: object, card: dict, board: Board) -> list[Err]:
    """:data:`SCRIED_FOR` and :data:`ONE_OF_THE_LEFT` where the line of ``link`` has
    the shape of one."""
    from mtg_utils._analysis.links.draws import DrawLink
    from mtg_utils._analysis.links.token_bodies import TokenBodyLink
    from mtg_utils._card_ir.crosswalk import tag_of
    from mtg_utils._card_ir.crosswalk.reads import iter_typed_nodes

    draw = isinstance(link, DrawLink) and link.verb == "Draw" and link.conditional
    tokens = isinstance(link, TokenBodyLink) and token_counts.number_unread(
        card, link, board
    )
    at = gates.unit_of(card, link) if draw or tokens else None
    if not at:
        return []
    nodes = list(iter_typed_nodes(at[0].units[at[1]].node))
    tags = {tag_of(n) for n in nodes}
    if draw:
        return [SCRIED_FOR] if {"Scry", "RevealedHasCardType"} <= tags else []
    several = any(
        tag_of(n) == "ExileTop" and getattr(getattr(n, "count", None), "value", 0) > 1
        for n in nodes
    )
    return [ONE_OF_THE_LEFT] if several and "FilteredTrackedSetSize" in tags else []


def _of_its_count(link: object, board: Board) -> list[Err]:
    """The rows of a number ``link`` takes at its most, of a removal as large as your
    gain, and of an opponent's loss."""
    from mtg_utils._analysis.links.impact import sized_by_its_gain

    most, bound = getattr(link, "most_at", None), getattr(link, "bound_at", None)
    found = [ALL_THAT_LIE_THERE] if most == ANY_NUMBER else []
    found += [NO_BOUND_TAKEN] if bound and bound[0] == how_many.ANOTHER_DISCOVER else []
    if isinstance(link, DeathLink) and sized_by_its_gain(link, board):
        found.append(A_GAIN_WAITED_FOR)
    event = getattr(getattr(link, "rate_event", None), "row", "")
    return [*found, HITS_ALONE] if event == how_often.LIFE_TAKEN else found


def _asks_its_colour(link: object, card: dict) -> bool:
    """Whether the trigger ``link`` reads is asked of a colour its card is."""
    from mtg_utils._analysis.links.boosts import event_read

    at = gates.unit_of(card, link)
    if not at or at[0].units[at[1]].origin != "trigger":
        return False
    return event_read(at[0], at[0].units[at[1]])[1]


#: An event that waits for a creature type of yours on a board that counts none
#: (``how_often.half_of``; the coordinator's G800).
HALF_OF_A_TYPE = Err("G800", EITHER, "half your creatures, stated")
#: What the average deck's own count of a kind says, where that count is not read.
_AVERAGE_DECKS = frozenset({"R2E.kind.j2", "R2E.kind_cast.j2"})
#: What is counted on the very decks that ask it, so stated only where it is carried.
_COUNTED_ON_LIMITED = frozenset({"R2E.speed.j2"})


#: phase's word for "if that's another creature" (the target is not the card itself).
_ANOTHER = "Not(TargetMatchesFilter)"
#: What backup hands on ("if that's another creature, it also gains ..."), counted as an
#: event at each time the card comes. With no other creature of its player's: .37 of
#: Enduring Bondwarden's casts, .39 of Streetwise Negotiator's, .15 of Chomping Kavu's.
NO_OTHER_THERE = Err(
    "CR 702.165a",
    HIGH,
    "handed on every time the card comes, though its player often has no other creature"
    " to put the counter on",
)
#: A counter put on an opponent's creature, among what an opponent gets of you.
A_COUNTER_GIVEN = Err(
    "CR 122.1a",
    EITHER,
    "in events, no points: each a +1/+1 counter for good on a creature of theirs, which"
    " on an average creature of yours is worth 1.3 to 2 points of win chance",
)


#: A Clue or a Treasure a line of the card makes and another may give up: of the Clues
#: of decks with a card that names them so, .60 (Murders at Karlov Manor) and .64
#: (Shadows over Innistrad) are cracked, of every deck's .70. A Treasure's mana is in no
#: log (CR 605.3b), so its like share cannot be counted.
GIVEN_BESIDE = Err(
    "CR 701.21a",
    HIGH,
    "its tokens used for themselves as often as in every deck, though another line of"
    " the card gives them up",
)
_USED_ALIKE = PREDEFINED - {token_counts.FOOD}
#: A Treasure beside a card, a counter or an answer that one use brings (Collector's
#: Vault): the use is paid once (CR 602.2b) and the Treasure comes with it.
GROSS = Err(
    "G805",
    HIGH,
    "gross: what the use asks in mana is charged nowhere, and it is as much as the"
    " token gives or more",
)


#: Three mana or more that a permanent adds once. Of Iridescent Tiger's five 3.74 were
#: spent beyond the lands on the turn it came (12,941 turns): 3.2 a copy, 1.6 read.
MANA_AT_ONCE = Err(
    "Q5.4",
    LOW,
    "more mana at once than the share was measured on, and the rest counts nothing: of"
    " five that come as a creature enters the logs spend about twice what is read",
)


#: "Each land and Ally you control has ..." on an Ally: of the mana spent beyond the
#: lands 1.4 a copy of Great Divide Guide (12,765 copies), .90 read.
HANDED_TO_ITS_KIND = Err(
    "CR 113.1a",
    LOW,
    "an ability handed to a kind of yours, read on the card alone: the others of the"
    " kind are tapped for mana too",
)
#: "Lands you control have '{T}: Add two mana ...'" for a kind of spell: three mana of
#: each of Resonating Lute's 14,002 copies had a use by the log, 1.6 read.
MORE_OF_EACH_LAND = Err(
    "CR 106.12",
    LOW,
    "more mana of each of your lands, spent as the average deck's turn can: a deck"
    " built for what it pays spends about twice as much",
)
#: "Whenever you tap an artifact token for mana, add one mana" on a card that makes one:
#: .61 a copy of Roxanne spent beyond the lands, both her mana together .90 read.
TAPPED_FOR_MORE = Err(
    "CR 106.12a",
    HIGH,
    "one mana more at the tap of a token the card makes, each of the two read at a lone"
    " mana's use: the logs of the one card counted spend two thirds of that",
)
#: "All attacking creatures", by a spell: 2.6 of them at the casts of Settle the
#: Wreckage and 3.0 at Aetherize's, where the average attack is 1.7.
WAITS_FOR_MORE = Err(
    "CR 117.1a",
    LOW,
    "the attackers of an average attack: its player waits with it for a larger one",
)
#: "A copy of the exiled card", where the line that exiles takes "up to one".
NOTHING_EXILED = Err(
    "CR 115.6",
    HIGH,
    "a copy of a card another line exiles, made each time: where that line found"
    " nothing to exile there is nothing to copy",
)


#: A card whose own Treasures nobody counted (it makes X of them at once).
POOLED_SPENT = Err(
    "G805",
    HIGH,
    "its Treasures ever spent are read at the counted cards' pooled share, and it makes"
    " several at once",
)
#: Tokens given haste and lifelink by the line that makes them, read as a creature that
#: prints haste (.56, late .47), where .78 to .94 of those a spell makes attack at once
#: (``data/hasty_tokens.json``: a spell's are read so, a trigger's nobody counted).
HASTY_TOKENS = Err(
    "CR 702.15b",
    LOW,
    "tokens that come with haste and lifelink attack at once more often than the"
    " creatures that print haste do",
)


#: What an instant or sorcery does only if it was kicked, its kicker of a colour the
#: card has not: read at the turns whose lands pay both, and of those the share on which
#: a spell in hand is cast. Of the 22 of Dominaria United .26 to .80 of the casts were
#: kicked, .53 at the mean, where .16 to .35 are read (In Thrall to the Pit .44, .16).
SELDOM_KICKED = Err(
    "CR 702.33a",
    LOW,
    "kicked as often as a turn's lands and colours pay for it, of the turns a spell is"
    " cast: players hold such a spell for its kicker and kick it more often than read",
)
_SPELLS = frozenset({"Instant", "Sorcery"})


def _only_if_kicked(link: object, card: dict, board: Board) -> bool:
    """Whether ``link`` is what a spell does only where a kicker of another colour was
    paid (:data:`SELDOM_KICKED`), and nothing it does unkicked; not where its kicked
    casts are counted."""
    from mtg_utils._analysis.links import ways

    if getattr(link, "delivery", "") not in ("spell", "delayed"):
        return False
    extra = ways.extra_cost(card) if ways.measured(board) else None
    if own_casts.kicks_counted(card, board):
        return False
    at = gates.unit_of(card, link)
    if extra is None or not extra.colours or at is None:
        return False
    if not _SPELLS & set(str(card.get("type_line") or "").partition(" // ")[0].split()):
        return False
    unit = at[0].units[at[1]]
    inside = [(one, list(iter_typed_nodes(one.node))) for one in unit.effects]
    kicked = {
        id(node)
        for one, nodes in inside
        if tag_of(effect_wrapper_field(unit.node, one.node, "condition")) == _KICKED
        for node in nodes
    }
    done = {
        id(one.node) in kicked
        for one, nodes in inside
        if any(gates.does(link, node) for node in nodes)
    }
    return done == {True}


#: "If it was kicked twice", its two kickers of two colours the card has not, in a set
#: whose basic land types are counted (``ways._all_of_them``), and in one where not.
TWO_COLOURS_MORE = Err(
    "CR 702.33d",
    LOW,
    "both kickers paid as often as two named colours stand among your lands where one"
    " does, each colour as likely as the next: a deck picks its colours for the card",
)
TWO_COLOURS_STATED = Err(
    "CR 702.33d",
    HIGH,
    "both kickers paid on a stated .3 of the casts that pay the rarer one: nobody"
    " counted the colours of its set's decks, and most limited decks have two",
)


def _if_kicked_twice(link: object, card: dict, board: Board) -> bool:
    """Whether ``link``'s line waits for both of two kickers, each of a colour outside
    the card's own (``ways._joint``)."""
    from mtg_utils._analysis.links import ways

    at = gates.unit_of(card, link) if ways.measured(board) else None
    asked = gates.conditions_of_the_line(at[0].units[at[1]]) if at else ()
    twice = any(
        tag_of(one) == _KICKED
        and getattr(one, "min_count", MISSING) not in (MISSING, None)
        for one in asked
    )
    return twice and any(len(one.extra.colours) > 1 for one in ways.card_casts(card))


#: "If X is 6 or more" (Zero Point Ballad): every card that prints it asks 4 or more,
#: beside the coloured mana of the same price.
A_LARGE_X = Err(
    "CR 107.3a",
    HIGH,
    "only if X is so much or more, at the one condition value: few casts have the mana"
    " for that X",
)
#: What a Case has once it is solved, where no row names what solves it and no log its
#: uses. Of the six Cases whose solved line has its own count, four use it .14 to .74 as
#: often as it is read without one (Case of the Uneaten Feast .14, Case of the Filched
#: Falcon .74), two as often or a little more (Case of the Crimson Pulse).
A_SOLVED_CASE = Err(
    "CR 702.169a",
    HIGH,
    "what the Case has once it is solved, at the one condition value: nobody counted"
    " how often it is",
)


def _left_to_the_value(link: object, card: dict) -> list[Err]:
    """:data:`A_LARGE_X` and :data:`A_SOLVED_CASE`, where the one condition value stands
    for just that."""
    asked = [holds.unwrapped(part) for part in gates.uncounted(link, card)]
    large = any(map(_asks_a_large_x, asked)) and not _alike_without_it(link, card)
    waits = any(tag_of(part) == holds.IS_SOLVED for part in asked)
    solved = waits and not _solving_is_read(link, card)
    return [*([A_LARGE_X] if large else []), *([A_SOLVED_CASE] if solved else [])]


def _solving_is_read(link: object, card: dict) -> bool:
    """Whether a count or a row says how often the Case of ``link`` is solved, or its
    own uses are counted: on limited, where every Case's log is."""
    from mtg_utils._analysis.links import boost_impact as bi
    from mtg_utils._analysis.links.impact import BOARDS

    if isinstance(link, bi.BoostLink) and bi.solved(link) is not None:
        return True
    return _held_by_its_count(link, card, BOARDS["limited"]) is not None


def _asks_a_large_x(cond: object) -> bool:
    """Whether ``cond`` is "if X is N or more", of the X paid."""
    qty = getattr(getattr(cond, "lhs", None), "qty", None)
    return tag_of(qty) == "CostXPaid" and getattr(cond, "comparator", None) == "GE"


def _alike_without_it(link: object, card: dict) -> bool:
    """Whether the line does as much of it in the other arm of an "instead" ("Draw X
    cards. If X is 10 or more, instead ... draw X cards": Finale of Revelation)."""
    at = gates.unit_of(card, link) if getattr(link, "branch", ()) else None
    done = [one.node for one in at[0].units[at[1]].effects] if at else []
    many = [
        repr(getattr(one, "count", getattr(one, "amount", None)))
        for one in done
        if tag_of(one) == getattr(link, "verb", "")
    ]
    return len(many) > 1 and len({*many}) == 1


#: "Each opponent sacrifices a permanent that shares a card type with it" (Fatal Grudge,
#: Martyr's Bond), read as one of any type: the least of theirs, a land as often as not.
SHARES_ITS_TYPE = Err(
    "CR 701.21a",
    LOW,
    "a permanent of any type: that it shares one with the nonland permanent given up is"
    " asked by no number, so a land is counted among what they may choose",
)


def _shares_the_type_given_up(link: object) -> bool:
    """Whether ``link`` is what an opponent has to sacrifice, alike what you gave up:
    of its card type, and that no land, on every card that prints it."""
    if getattr(link, "verb", "") != "Sacrifice" or getattr(link, "avoidable", False):
        return False
    return "SharesQuality" in getattr(link, "narrowed", ())


#: A made token that "can't block or be blocked by non-Spirit creatures" (CR 509.1b).
BLOCKS_ONE_KIND = Err(
    "R2T.S2.w3",
    LOW,
    "its token can block, and be blocked by, creatures of one kind alone: read as one "
    "that few can block and that never blocks",
)


def _by_its_log_alone(
    held: Iterable[Gate], link: object, card: dict, board: Board
) -> Iterable[bool]:
    """Of each gate ``link`` waits for, whether it is counted on the card's own log
    alone and ``board`` counts none: of a Room as the door that has the line asks it
    (``faces.reads``), for the other door may bring it."""
    from mtg_utils._analysis.links import faces

    asked = [*held]
    if gates.in_an_arm(link) and faces.is_room(card) and not board.own_counts:
        for door in faces.reads(card, board):
            at = gates.unit_of(door.card, link)
            asked += gates.unit_gates(door.card, *at, link)[0] if at else ()
    return (gates.own_uncounted(gate, board) for gate in asked)


#: A made token that "can't attack or block alone" (CR 508.1c, 509.1b).
NEVER_ALONE = Err(
    "CR 508.1c",
    HIGH,
    "its token can't attack or block alone: read as one that can, on the turns no other"
    " creature of yours does so too",
)


def _never_alone(link: object, card: dict) -> bool:
    """Whether the token ``link`` makes can neither attack nor block alone."""
    from mtg_utils._analysis.links.token_bodies import TokenBodyLink

    at = gates.unit_of(card, link) if isinstance(link, TokenBodyLink) else None
    return at is not None and "CombatAlone" in static_modes(at[0].units[at[1]].node)


def _of_what_it_does(link: object, card: dict, board: Board) -> tuple[Err, ...]:
    """The rows of what ``link`` does that its number reads flat: a token held to one
    kind of creature as it blocks and is blocked, one that does neither alone, a text
    backup hands
    on, a body sized by the card's own counters, a counter given to an opponent, a token
    another line may give up, or whose use asks as much mana as it gives, tokens that
    gain you life as they come, more mana at once than was measured, and those of
    :func:`_read_by_the_average`."""
    from mtg_utils._analysis.links.boost_impact import drinks_at_once
    from mtg_utils._analysis.links.boosts import BoostLink

    if (one := _read_by_the_average(link, card)) is not None:
        return (one,)
    if isinstance(link, BoostLink) and drinks_at_once(link, card, board):
        return (HASTY_TOKENS,) if link.delivery != "spell" else ()
    body = getattr(link, "body", None)
    if body is not None and body.cant_block and _by_one_kind(body):
        return (BLOCKS_ONE_KIND,)
    if _never_alone(link, card):
        return (NEVER_ALONE,)
    if isinstance(link, ManaLink) and mana_use.is_kept_for_later(link, card, board):
        own = own_counts.treasures_spent(card)[1]
        return (GROSS,) if own else (GROSS, POOLED_SPENT)
    if isinstance(link, ManaLink) and mana_use.is_past_its_share(link, board):
        return (MANA_AT_ONCE,)
    verb = getattr(link, "verb", "")
    if verb in _USED_ALIKE and getattr(link, "whose", "") == "yours":
        mine = getattr(link, "ability", "")
        given = token_counts.gives_up(card, verb, or_any=True, but=mine)
        gross = isinstance(link, ManaLink) and mana_use.counted_gross(link)
        return (*((GIVEN_BESIDE,) if given else ()), *((GROSS,) if gross else ()))
    if getattr(link, "condition", "") == _ANOTHER and verb.startswith("GenericEffect/"):
        return (NO_OTHER_THERE,)
    if verb == THEIR_GIFT and (at := gates.unit_of(card, link)):
        promised = map(tag_of, at[0].units[at[1]].iter_typed())
        return () if THEIR_GIFT in promised else (A_COUNTER_GIVEN,)
    return ()


def _read_by_the_average(link: object, card: dict) -> Err | None:
    """The row of a line read at what the average card, attack or turn has of it."""
    from mtg_utils._analysis.links.bodies import BodyLink
    from mtg_utils._analysis.links.impact import adds_to_a_tap

    if isinstance(link, ManaLink):
        if mana_use.handed_to_its_kind(link, card):
            return HANDED_TO_ITS_KIND
        if mana_impact.hands_your_lands_more(link, card):
            return MORE_OF_EACH_LAND
        own = any(one.kind == "token" for one in card_mana_links(card))
        return TAPPED_FOR_MORE if own and adds_to_a_tap(link) else None
    if isinstance(link, DeathLink):
        sweeps = (link.delivery, link.reach) == ("spell", "all")
        return WAITS_FOR_MORE if sweeps and "Attacking" in link.narrowed else None
    if isinstance(link, BodyLink):
        return NOTHING_EXILED if _copies_what_may_be_none(link, card) else None
    return None


def _copies_what_may_be_none(link: BodyLink, card: dict) -> bool:
    """Whether ``link``'s token copies the card another line of ``card`` exiled (CR
    607.2a), a line that may be used with nothing to exile."""
    from mtg_utils._analysis.links.deaths import _EXILED_WITH_IT, card_leave_links

    at = gates.unit_of(card, link)
    copies = at is not None and any(
        tag_of(leaf) == _EXILED_WITH_IT
        for node in at[0].units[at[1]].iter_typed()
        if tag_of(node) == "CopyTokenOf"
        for leaf in iter_typed_nodes(getattr(node, "target", None))
    )
    return copies and any(
        one.to == "exile" and one.avoidable for one in card_leave_links(card)
    )


def _by_one_kind(body: CreatureBody) -> bool:
    """Whether a body's own static lets creatures of one quality alone block it."""
    return any(got.unit >= 0 and got.kind == "quality" for got in body.evasions)


def _counted_by(link: object) -> how_often.Event | None:
    """The event a number reads ``link`` by; ``None`` for a boost of one turn on an
    attack, read by the uses of its delivery alone."""
    from mtg_utils._analysis.links.ability_boost_impact import EVENT_RULE, use_rule
    from mtg_utils._analysis.links.boosts import COUNTER, BoostLink

    if not isinstance(link, BoostLink):
        event = getattr(link, "rate_event", None)
        return event if isinstance(event, how_often.Event) else None
    counted = link.held == COUNTER or use_rule(link) == EVENT_RULE
    return how_often.event_on(link) if counted else None


def _asked_of_the_board(link: object) -> tuple[str, ...]:
    """The keys of what ``link``'s amount counts (``how_many``): a life amount's, a
    boost's or a draw's, and those of the untap steps a tap's riders count."""
    riders = tuple(rider.key for rider in getattr(link, "riders", ()))
    at = getattr(link, "amount_at", None)
    keys = (getattr(link, "amount_key", ""), at[0] if at else "", *riders)
    return tuple(key for key in keys if key)


def _of_its_event(link: object, card: dict, board: Board) -> list[Err]:
    """The rows of what sets ``link``'s line off."""
    event = getattr(link, "rate_event", None)
    if isinstance(event, how_often.Event):
        row, narrowed = event.row, event.narrowed
    else:  # a boost's own fields
        row = getattr(link, "event_row", "")
        narrowed = bool(getattr(link, "event_narrowed", False))
    own = bool(row) and narrowed and _asks_its_colour(link, card)
    found = [*of_event(row, board, narrowed=narrowed and not own)]
    by = _counted_by(link)
    if by is not None and how_often.reads_half(by, board):
        found = [HALF_OF_A_TYPE, *(e for e in found if e.row not in _AVERAGE_DECKS)]
    return [*found, OWN_COLOUR] if own else found


def _held_by_its_count(link: object, card: dict, board: Board) -> object | None:
    """``link`` with its line's own count on it where that takes the place of our
    reading, ``None`` where none does: neither its event nor what was asked before it
    went off is read at another count then (``own_counts.on``)."""
    read = own_counts.where_read(card, gates.on(link, card), board)
    counted = getattr(read, "own_use", None)
    return read if counted is not None and counted.holds else None


def _takes_one_of_two(link: object, card: dict) -> bool:
    """Whether a boost's size is the larger of two counts (phase's ``Max``)."""
    from mtg_utils._analysis.links import boost_impact as bi

    if not isinstance(link, bi.BoostLink):
        return False
    at = gates.unit_of(card, link)
    if at is None:
        return False
    return any(tag_of(node) == "Max" for node in at[0].units[at[1]].iter_typed())


def _copies_another_exile(link: object, card: dict) -> bool:
    """Whether a token link copies a card exiled by another ability of the card, which
    may have exiled none ("up to one")."""
    at = gates.unit_of(card, link) if isinstance(link, BodyLink) else None
    if at is None:
        return False
    tree, index = at
    copies = any(
        tag_of(node) == "CopyTokenOf"
        and tag_of(getattr(node, "target", None)) == "ExiledBySource"
        for node in tree.units[index].iter_typed()
    )
    return copies and any(
        tag_of(one.node) == "ChangeZone"
        and getattr(one.node, "destination", None) == "Exile"
        and effect_targets_optional(unit.node, one.node)
        for unit in tree.units
        for one in unit.effects
    )


def of_link(link: object, card: dict, board: Board) -> tuple[Err, ...]:
    """Every row a link of ``card`` meets on ``board``: its event's, and that of each
    part of its condition the reader answers, beside a part nobody counts too; of a line
    read at its own count, of what is asked as it resolves alone."""
    from mtg_utils._analysis.links.impact import LIMITED

    # (a discard its own casts were counted to make asks the average board nothing)
    made = own_counts.discard_made(card, link, board)
    let_off = getattr(link, "loss_if", False) and made is None
    counted = _held_by_its_count(link, card, board)
    found = [] if counted is not None else _of_its_event(link, card, board)
    found += [A_SECOND_LAND] if _waits_for_a_second_land(link, card, board) else []
    if getattr(link, "verb", "") == DEFENSE and getattr(link, "option", None):
        found.append(A_BATTLE_TO_STAND)
    found += [ONE_OF_TWO] if _takes_one_of_two(link, card) else []
    if isinstance(link, MadeBodyLink) and link.kept:
        found.append(A_BODY_THAT_HOLDS)
    found += [AN_EXILE_THERE] if _copies_another_exile(link, card) else []
    found += _of_its_line(link, card, board)
    found += _of_its_count(link, board)
    found += [THE_COUNTERS_BEFORE] if _reads_its_power_grown(link, card) else []
    hit = getattr(link, "lent_waits", "") == ITS_HIT
    # (counted on the card's own casts, it is the creature you did pick)
    hit = hit and own_counts.followed_up(card, link, board) is None
    found += [A_HIT_YOU_PICK] if hit else []
    found += [A_DEATH_NOT_ANSWERED] if _handed_at_its_own_time(link, card) else []
    found += [A_LOSS_BEFORE_ITS_RETURN] if getattr(link, "put_from", "") else []
    if getattr(link, "hosted", None) is not None:
        found += [A_WEARER_THAT_DIES] if getattr(link, "uncounted_event", ()) else []
    found += [SMALLEST_FIRST] if _smallest_takes_first(link) else []
    found += [A_POOLED_LAND] if _takes_a_nonbasic_land(link, card) else []
    found += [ITS_OWN_KILL] if _draws_on_its_own_shrunk(link, card) else []
    found += [A_PERMANENTS_SWEEP] if _sweeps_by_its_permanent(link, board) else []
    asked = getattr(counted, "waits_for", ())
    if counted is not None and (asked or not getattr(counted, "conditional", False)):
        held, whole = asked, True
    elif getattr(link, "conditional", False) or let_off or gates.in_an_arm(link):
        at = gates.unit_of(card, link)
        held, whole = gates.unit_gates(card, *at, link) if at else ((), False)
    else:
        held, whole = (), True
    modes = gates.of_its_modes(link, card)
    held = held if modes is None else (*held, modes)
    of_held = [err for gate in held for err in of_gate(gate)]
    if let_off:
        of_held = [_of_its_loss(err) for err in of_held]
    found += of_held
    if any(_by_its_log_alone(held, link, card, board)):
        found.append(NOBODY_COUNTED_IT)
    waits = getattr(gates.on(link, card), "waits_for", None) or ()
    set_aside = any(gate.kind == gates.PLAYED_LATER for gate in waits)
    found += [A_CARD_SET_ASIDE] if set_aside else []
    small = any(_waits_for_an_empty_hand(gate, board) for gate in held)
    found += [AN_EMPTY_HAND] if small else []
    above = any(gate.kind == rare_conditions.ABOVE_THE_START for gate in held)
    above = above and own_counts.met(card, link, board) is None
    found += [A_LIFE_OF_ITS_OWN] if above and _gains_life_itself(link, card) else []
    if isinstance(link, ManaLink) and COST_WORDS["TapCreatures"] in link.unpriced:
        found.append(A_TAP_OF_ANOTHER)
    if isinstance(link, ManaLink) and link.crewed_by:
        found.append(THE_CREW)
    elif not whole and gates.uncounted_to_use(link, card):
        found.append(TO_USE)
    found += _left_to_the_value(link, card) if not whole else []
    found += [SHARES_ITS_TYPE] if _shares_the_type_given_up(link) else []
    unread = getattr(link, "amount", None) is None and not getattr(link, "count", 0)
    if unread and growing.of_line(card, gates.line_of(link)):
        found += _met("conditions", [gates.GROWING], looked=_OUT)
    amount_at = getattr(link, "amount_at", None)
    if amount_at and amount_at[0] == how_many.TWO_TO_X:
        row = qp.row(how_many.TWO_TO_X_ROW)
        found += [Err(str(row["id"]), *one) for one in row["says"].items()]
    for key in _asked_of_the_board(link):
        if not own_deck.levels(key, card, board, 1):
            kind = key.removeprefix(having.YOURS)
            found += _met("amounts", [kind])
    found += _of_what_it_does(link, card, board)
    found += [SELDOM_KICKED] if _only_if_kicked(link, card, board) else []
    if _if_kicked_twice(link, card, board):
        counted = how_many.named_types(card, 1, 1) is not None
        found.append(TWO_COLOURS_MORE if counted else TWO_COLOURS_STATED)
    if board.name == LIMITED.name:
        found = [one for one in found if one.row not in _COUNTED_ON_LIMITED]
    if getattr(own_counts.where_read(card, link, board), "own_use", None) is not None:
        found += [WORN] if _worn_past_its_price(link, card, board) else []
    if own_counts.met(card, link, board) is not None:
        # its condition is counted on the card's own uses: no average deck is read
        found = [one for one in found if one.row not in _AVERAGE_DECKS]
    return tuple(dict.fromkeys(found))


def _worn_past_its_price(link: object, card: dict, board: Board) -> bool:
    """Whether ``link`` is an equip (CR 702.6a) paid for under :data:`_WORN_UNDER` of
    the times our own reading pays for it, by the card's own count."""
    from mtg_utils._analysis.links import boost_impact as bi

    if not isinstance(link, bi.BoostLink) or not link.delivery.startswith("activated"):
        return False
    share = bi.equips_share(card, link.unit, board)
    return share is not None and share < _WORN_UNDER


def said(errs: Iterable[Err]) -> tuple[str, ...]:
    """The readout's words, the direction first; ``STATED`` for one that may err
    either way."""
    return tuple(
        f"{'STATED' if one.way == EITHER else one.way.upper()} ({one.row}): {one.why}"
        for one in errs
    )


__all__ = [
    "AN_EMPTY_HAND",
    "AN_EXILE_THERE",
    "A_BATTLE_TO_STAND",
    "A_BODY_THAT_HOLDS",
    "A_CARD_SET_ASIDE",
    "A_LAND_AT_RISK",
    "A_LIFE_OF_ITS_OWN",
    "A_SECOND_LAND",
    "A_TAP_OF_ANOTHER",
    "BLOCKS_ONE_KIND",
    "ERRS",
    "HALF_OF_A_TYPE",
    "ONE_OF_TWO",
    "THE_CREW",
    "TO_USE",
    "WAYS",
    "Err",
    "of_event",
    "of_gate",
    "of_its_bar",
    "of_its_taps",
    "of_link",
    "said",
]
