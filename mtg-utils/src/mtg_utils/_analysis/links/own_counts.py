"""What a card's own copies were logged with in limited: how often it was cast, how
often each of its abilities was used, how long it stayed (ADR-0070's amendment "a card's
own counts"). The counts live in ``data/own_counts.json``; without the file nothing is
counted. Only a board whose ``own_counts`` is on reads them (``impact.BOARDS``'
limited); every other board, ``impact.LIMITED`` among them, never does.

The file, with one made-up card (own turn 1 first in every list)::

    {"meta": {"least_copies": 500, "own_curve_copies": 3000},
     "cards": {"<oracle id>": {
        "name": "Front Name // Back Name",
        "copies": 1200, "sets": {"AAA": 1200},
        "casts": [0, 0.3, 0.2],                 one average copy's casts by own turn
        "cast_from": "the hand, or exile later", where the casts are not the hand's
        "casts_down": [0, 0, 0.1],              those of them made face down, where the
                                                card is no creature (the log tells)
        "casts_again": [0, 0, 0.1],             the casts after a copy's first one, from
                                                the graveyard or exile, by own turn, of
                                                a card whose keyword gives one
        "casts_warped": [0, 0.1],               those of ``casts`` made for the warp
                                                cost (the copy is gone as the turn ends)
        "casts_half": [0, 0.2, 0],              those of ``casts`` made as its Adventure
        "casts_prepared": [0, 0.2, 0.3],        the casts of the copy its prepare spell
                                                is, by own turn, whatever prepared it
        "discards": 0.22,                       of its casts, the share that made the
                                                discard its own line lets you off
        "yours_lost":                           of a sweep of both sides' creatures,
            {"creatures": 0.5, "casts": 900},   those of yours one cast took
        "sizes": {"0|0123456789abcdef":         how large one use of a line is that
            {"cards": 2.5, "tokens": 1.2}},     counts it (:func:`size_of_a_use`)
        "casts_lost": 0.6,                      the logs lose the turn it is cast on (of
                                                so many of its first sights): ``casts``
                                                are not its casts and nothing reads them
        "stay": [[], [1, 0.8], [1]],            by arrival turn: the share still out at
                                                that turn's end and at each later one's
        "came": [0, 700, 400],                  the copies each row of it stands on
        "still": 0.4,                           of those, the share still out as the
                                                game ends
        "lines": {"0|0123456789abcdef": {       face number | the paragraph's key
            "uses": [0, 0.3, 0.4],              one average copy's uses by own turn
            "copies": 1200, "mark": "own",
            "set_off": "own",                   who sets the line off, kept only beside
                                                a mark the count itself gives
            "listed": 0.7,                      the share of these the log has as uses
            "accepted": 0.6,                    of a "you may", the share taken
            "accepted_from": "carried",         ... where it is not the line's own
                                                (:data:`SHARE_FROM`)
            "done": [0, 0.1, 0.1],              ... or how often it was, by own turn,
                                                where the log shows what it does
            "as_it_came": 0.55,                 of a power-up, the share of its uses on
                                                the turn its card was cast
            "average": 0.8,                         of a line that asks what else its
                                                player has: what the average deck has
                                                of it over what its holders' decks have
            "ceiling_times": 1.1}}}}}           what a ceiling is multiplied by

A line is a printed paragraph (``unit_text.unit_key``). Its count holds every use of it:
of "when ~ enters or dies" the casts are the arrivals and the rest the other event. A
card or a line of fewer than ``least_copies`` copies is not answered: its kind is read.

The log leaves triggers out, most of all those that go on the stack together. Where it
does, the events themselves are counted (a creature's attacks, CR 508.3a), or the uses
it has are raised by the share it lists of the kind's plain lines (``listed``).

**The mark** says who sets a line off (:func:`mark`, read from the typed unit):
:data:`OWN` the card itself (its cast, arrival, attack, hit, death or step, mana, a
tap), so its count takes the place of our reading; :data:`CEILING` a line that asks what
else its player has. Its players build their deck for that, so it is read at the count
times what the average deck has of the asked thing over what theirs have (``average``,
both counted by one program on the same own turns: :attr:`Use.average`), and at the
count itself where they have no more of it than anyone (the file's mark is
:data:`OWN` then, ``set_off`` keeps this one). Where theirs have LESS (often because the
card eats it) the count is the least the line is read at and the product the most, and
our own figure stands between the two (G806, :attr:`Use.bounds`). Where nobody could
count the thing (a graveyard the log does not show filled) the count is a cap: our
reading comes down to it and never up, and says so where it stands far below
(:func:`read_low`). What another line of the card brings that turn it does not ask of
its player (:func:`left_to_ask`); an attack of yours no other card sets off either
(every deck attacks: :func:`is_your_attack`, G807), nor an event nobody has read;
:data:`PRINTED_ONLY` other cards of its deck, which its fit reads: the count is shown
beside the average deck's reading, which comes down to it too (its holders built their
decks round it: no average deck does more) and never up. The count itself sets two:
:data:`SILENT`, a line that was never logged, and :data:`AT_LEAST`, a line the log lists
short and nobody can say by how much. Of a line the card sets off itself, a reading
below the count comes up to it and one above it stands; a line other cards set off, or
one that asks what else its player has, keeps our reading, neither down (a lower bound
is no ceiling) nor up (its holders built their decks round it). A line whose offer was
seen taken (``done``) is read by that, whoever sets it off (:func:`_mark_of`), and an
offer handed to the card's bearer whose taken ones are all counted holds by those
(:attr:`Use.takes_counted`). :data:`REST` is no mark of the file: a line without a count
that takes the same thing of the copy as counted ones is read at most at what those
leave (``shares``).

**The two calls of a number**: :func:`on` where it reads its link past the gates
(``gates.on``, ``fed.on``), and :func:`level` where its uses by turn leave it. The
families that make them are :data:`READ_BY`; a link of any other keeps its kind's
reading.

**One copy, one count.** The count is the whole copy's, however many times a number
reads the card: on each way to cast it, cast a second time, a token copy's own lines.
The first of those readings takes the count and a later one nothing
(``Board.read_before``, :func:`once`)."""

from __future__ import annotations

import functools
import json
import math
from collections.abc import Callable, Iterator, Mapping, Sequence
from dataclasses import replace
from importlib.resources import files
from typing import TYPE_CHECKING, Any, NamedTuple, cast

from mtg_utils._analysis.card_reads import whole
from mtg_utils._analysis.links import gates, having, how_often, rare_conditions, wants
from mtg_utils._analysis.links.choices import loyalty_of
from mtg_utils._analysis.links.deaths import energy_given
from mtg_utils._analysis.links.life import LIFE_TOKENS
from mtg_utils._card_ir.crosswalk.core import (
    MISSING,
    AbilityUnit,
    ConceptTree,
    tag_of,
    trigger_def_unit,
    walk_effect_chain,
)
from mtg_utils._card_ir.crosswalk.reads import (
    SELF_LEAVE_EVENTS,
    ability_cost,
    after_its_own_end,
    attack_trigger_side,
    change_zone_dirs,
    chapter_number,
    delayed_trigger_conditions,
    effect_filter,
    effect_targets,
    effect_targets_optional,
    effect_wrapper_field,
    filter_controller_side,
    filter_core_types,
    filter_named_zones,
    filter_predicates,
    filter_subtypes,
    fixed_count,
    is_self_enters_trigger,
    iter_nested_granted_bodies,
    iter_static_defs,
    iter_typed_nodes,
    list_field,
    memo_on,
    quantity_threshold,
    removes_its_card,
    trigger_constraint_tag,
    trigger_def_event,
    trigger_watched,
    watches_itself,
)
from mtg_utils._card_ir.mirror.runtime import TypedMirrorNode
from mtg_utils._card_ir.paid_costs import HIDDEN, split_id
from mtg_utils._card_ir.trees import trees_for
from mtg_utils._card_ir.unit_text import unit_key

if TYPE_CHECKING:
    from mtg_utils._analysis.links.choices import Option
    from mtg_utils._analysis.links.deaths import DeathLink
    from mtg_utils._analysis.links.impact import Board

OWN, CEILING, PRINTED_ONLY, SILENT = "own", "ceiling", "printed only", "silent"
#: The ``target`` tags that name no object: the card itself, or a player, who is
#: always there (CR 115.1). And the deliveries whose use is paid for (CR 602.1a, 606.4).
_NO_OBJECT = frozenset({"Controller", "Player", "ScopedPlayer", "SelfRef"})
_PAID_FOR = ("activated", "loyalty")
AT_LEAST = "at least"
#: The mark of a line nobody counted, whose uses are at most what the counted lines of
#: its card leave of the one copy (``shares.rest``). The file holds none.
REST = "the rest"
#: A line by which a creature gives itself up whose uses the log gives under no id of
#: its own: read at no use, unsized (:data:`UNFOUND`).
KIND = "its kind"
UNFOUND = "UNSIZED: a creature given up for its own ability, its uses under no id found"
#: The marks a program sets, the strictest last: a paragraph of two units has one.
MARKS = (OWN, CEILING, PRINTED_ONLY)

#: What a sheet says beside a share of offers taken that is not the line's own count
#: (the file's ``accepted_from``): the log does not show what the taken one does.
SHARE_FROM = {
    "carried": "carried: of lines offered again and again for the same kind of thing",
    "at least": "LOW: the least it can be",
}
#: What a sheet says beside a count that is more than the log's own list of uses.
LISTED_SHORT = "the log lists such triggers short"

#: By own turn, the first first.
Curve = tuple[float, ...]
#: A number's uses, ``(own turn, uses)``.
Profile = tuple[tuple[int, float], ...]


#: ``Own.cast_from`` of a card the file says nothing more of.
FROM_HAND = "the hand"


class Own(NamedTuple):
    """How often one average copy of a card was cast, by own turn."""

    casts: Curve
    copies: int
    sets: Mapping[str, int]
    #: Which casts these are: the first from the hand, unless the file says otherwise (a
    #: plotted or suspended card's from exile too, CR 702.170d and 702.62a; of a Siege
    #: the copies that left the hand, since the log hardly lists its cast).
    cast_from: str = FROM_HAND
    #: Those of :attr:`casts` made face down, of a card that is no creature (the log
    #: lists it among the creatures cast that turn; a creature's it cannot tell).
    down: Curve = ()
    #: The casts of the same copies that come after that first one, from the graveyard
    #: or exile (flashback, warp, paradigm's every turn: these may pass 1).
    again: Curve = ()
    #: Those of :attr:`casts` made for the warp cost: the copy is exiled as that turn
    #: ends (CR 702.185a). Empty where the logs cannot tell them.
    warped: Curve = ()
    #: The casts of the copy its prepare spell is (CR 723.3c), whatever prepared it.
    prepared: Curve = ()
    #: Those of :attr:`casts` made as the card's Adventure (CR 716.3); empty where the
    #: logs do not tell the halves apart.
    half: Curve = ()
    #: Of the copies first cast as the Adventure, the share whose permanent was cast
    #: after it (CR 716.3d); ``None`` where the card's own is not counted.
    half_followed: float | None = None

    @property
    def by_turn(self) -> bool:
        """Whether so many copies were seen that the turns are the card's own, not only
        how often it is cast."""
        return self.copies >= table()["meta"]["own_curve_copies"]


class Use(NamedTuple):
    """How often one average copy of a card used one of its lines, by own turn."""

    uses: Curve
    copies: int
    mark: str
    #: Of a "you may", the share that was taken; ``None`` where nobody counted it.
    accepted: float | None = None
    #: What the ceiling is multiplied by where the card's holders have less of the
    #: asked kind than the average deck (:attr:`average` over 1 among them).
    ceiling_times: float = 1
    #: Of the uses counted, the share the log lists as uses; ``None`` where the events
    #: alone are known.
    listed: float | None = 1
    #: Who sets the line off, one of :data:`MARKS`: the file keeps it beside a mark of
    #: the count itself (:data:`SILENT`, :data:`AT_LEAST`), which says nothing of it.
    set_off: str = OWN
    #: Whether the condition the number still takes off its uses is the line's own,
    #: without which the line is never used (``gates.asks_before_its_use``): our
    #: reading is laid beside the count with it taken off.
    asked: bool = False
    #: Whether what a use takes was there as the line was used (:func:`had_its_object`).
    there: bool = False
    #: The ability unit whose share of its paragraph's count this is
    #: (``<face>|<index>``).
    unit: str = ""
    #: Where :attr:`accepted` is from if not the line itself (:data:`SHARE_FROM`).
    accepted_from: str = ""
    #: Of an offer the log lists short where it is taken: whether the ones taken are all
    #: counted, by their "when you do". The uses are then a lower bound and ``accepted``
    #: the most it can be, and the two together hold.
    takes_counted: bool = False
    #: Of a line that discards the hand for cards, the cards given up at each use (of an
    #: offer at each one taken), a hand of none as 0; ``None`` where nobody counted
    #: them. An offer's :attr:`accepted` is then by the cards DRAWN (the file's
    #: ``drawn``): the discard of its own ``accepted`` misses the empty hands, and is
    #: the least it can be.
    #: Of a use that kills, the creatures of theirs counted to die at each one (its
    #: player waits until it does); ``None`` where nobody counted them.
    kills: float | None = None
    hand_given: float | None = None
    #: Of an offer whose number of cards counts something ("draw cards equal to the
    #: number of spells you've cast this turn"), the cards drawn at each one taken.
    cards: float | None = None
    #: Of "discard any number of cards, then draw that many cards plus one", the cards
    #: discarded a use.
    exchanged: float | None = None
    #: Whether the uses are in the count of the card's printed line, and none here
    #: (:func:`_its_own_line_handed`).
    in_the_printed: bool = False
    #: Of a line that asks whether "this is the second time this ability has resolved
    #: this turn", the share of its uses that are; ``None`` where nobody counted it.
    second: float | None = None
    #: Of a line that sets up a trigger for the turn ("whenever that creature deals
    #: combat damage to a player this turn"), how often that one goes off, a use;
    #: ``None`` where nobody counted it.
    followed: float | None = None
    #: Of a line whose amount is the power of the creature that has it and that other
    #: creatures use too (backup), the mean size of a use, whoever's; ``None`` where
    #: nobody counted it.
    size: float | None = None
    #: Of a line that asks what else its player has, what the average deck has of it
    #: over what its holders' decks have: under 1 :attr:`uses` hold it already, over 1
    #: they are the holders' own (:attr:`bounds`). ``None`` where the count is read as
    #: it stands.
    average: float | None = None
    #: Of an ability that costs less on the turn its card entered (power-up, CR
    #: 702.193a), the share of its uses on that turn; ``None`` where nobody counted it.
    as_it_came: float | None = None
    #: Of a line another player answers with a card, a permanent or their life ("each
    #: opponent may discard a card or sacrifice a permanent"), the share of its uses on
    #: which the life was what they lost; ``None`` where nobody counted it.
    taken_as_life: float | None = None
    #: Of the same line's uses, the share on which a permanent was given up (the others
    #: lost the life or a card); ``None`` where nobody counted it.
    given_as_permanent: float | None = None
    #: The share of its uses on which what is read of the line comes (:func:`met`):
    #: :attr:`uses` hold it, and a number's own uses are brought down by it too.
    met: float = 1

    @property
    def word(self) -> str:
        """The mark as a sheet prints it, with what the log left out."""
        if self.mark == AT_LEAST:
            return f"{AT_LEAST}: {LISTED_SHORT}"
        if self.listed is None:
            return f"{self.mark}, by its events: {LISTED_SHORT}"
        if self.listed < 1:
            return f"{self.mark}, {self.listed:.2f} of it listed: {LISTED_SHORT}"
        return self.mark

    @property
    def taken(self) -> float:
        return 1 if self.accepted is None else self.accepted

    @property
    def holds(self) -> bool:
        """Whether the count takes the place of our own reading."""
        return self.mark == OWN or self.takes_counted

    @property
    def lifts(self) -> bool:
        """Whether the count is the least the line is read at, so that our reading may
        be raised to it (:func:`level`)."""
        return self.bounds or (self.mark, self.set_off) == (AT_LEAST, OWN)

    @property
    def bounds(self) -> bool:
        """Whether our own reading stands, held between the holders' count and what the
        average deck would make of it (:attr:`ceiling_times` it): they did so much with
        less than anyone has, and nobody saw the rest done (G806)."""
        return self.mark == CEILING and self.average is not None and self.average > 1


# ── The file ─────────────────────────────────────────────────────────────────


@functools.cache
def table() -> Mapping[str, Any]:
    path = files("mtg_utils").joinpath("data/own_counts.json")
    if not path.is_file():
        return {"meta": {"least_copies": 0}, "cards": {}}
    return json.loads(path.read_text(encoding="utf-8"))


def _entry(card: dict) -> Mapping[str, Any] | None:
    own = split_id(card.get("oracle_id") or "")[0]
    return table()["cards"].get(_whole(own))


def _whole(oid: str) -> str:
    """``oid`` without the face a card of several is read by (``faces``: the card's id,
    a bar, the face): its lines are counted on the whole card."""
    return oid.partition("|")[0]


def _enough(entry: Mapping[str, Any]) -> bool:
    return entry["copies"] >= least_copies()


def _casts(entry: Mapping[str, Any] | None) -> Curve:
    """The entry's own casts, none where they are not counted, or where the logs lose
    the turns it was cast on (``casts_lost``: what they hold are not its casts)."""
    if entry is None or "casts_lost" in entry:
        return ()
    return tuple(entry.get("casts", ()))


def treasures_spent(card: dict) -> tuple[float, bool]:
    """The share of the Treasures the card's own ability makes that was ever spent in
    the logged games, and whether it is the card's own count; else the counted cards'
    pooled share."""
    entry = _entry(card)
    if entry is not None and "treasures_spent" in entry:
        return entry["treasures_spent"], True
    return table()["meta"].get("treasures_spent_pooled", 1.0), False


def cast_on_no_creature(card: dict) -> float | None:
    """The share of the card's logged casts at which the opponent had no creature, where
    it was counted."""
    entry = _entry(card)
    return None if entry is None else entry.get("no_creature")


def station_taps(card: dict) -> Curve:
    """By own turn, the creatures a copy of the card's player tapped to charge it
    (station), whether or not the charges reached what a line asks; empty where nobody
    counted them."""
    entry = _entry(card)
    return () if entry is None else tuple(entry.get("station_taps", ()))


def of(card: dict) -> Own | None:
    """The card's own casts, ``None`` where they are not counted. A card read by one of
    its faces is handed the whole card's, a cast as either half: which of them are the
    face's (a Room's share is of both doors) is for the reader of the casts to say."""
    entry = _entry(card)
    casts = _casts(entry)
    if entry is None or not _enough(entry) or not casts:
        return None
    zone = entry.get("cast_from", FROM_HAND)
    beside = (
        tuple(entry.get(f"casts_{which}", ()))
        for which in ("down", "again", "warped", "prepared", "half")
    )
    return Own(
        casts,
        entry["copies"],
        entry["sets"],
        zone,
        *beside,
        half_followed=entry.get("half_followed"),
    )


def stay(card: dict) -> tuple[Curve, ...] | None:
    """By the own turn it arrived on, the share of the card's copies still out at the
    end of that turn and of each later one; ``None`` where it is not counted."""
    entry = _entry(card)
    if entry is None or not _enough(entry) or "stay" not in entry:
        return None
    return tuple(map(tuple, entry["stay"]))


def came_on(card: dict) -> tuple[int, ...]:
    """By own turn, the copies each row of :func:`stay` stands on."""
    return tuple((_entry(card) or {}).get("came", ()))


def still_out(card: dict) -> float | None:
    """Of the card's copies that came onto the battlefield, the share still there as the
    game ends; ``None`` where it is not counted."""
    entry = _entry(card)
    return None if entry is None or not _enough(entry) else entry.get("still")


def discard_made(card: dict, link: object, board: Board) -> float | None:
    """Of the casts of a card that has you discard unless you have what lets you off
    (a loss under a condition of its own on ``link``), or of the uses of a trigger that
    does, the share on which the discard was made, on a board that reads own counts: its
    player waits with the card for what it asks, so the average board's chance is too
    high. Where it asks what ELSE you have (``let_off``), its holders have more of it
    than the average deck: the share let off is scaled down to that deck's (G772).
    ``None``: nobody counted it."""
    let_off = getattr(link, "loss_if", False) or getattr(link, "loss_unless", None)
    if not board.own_counts or not let_off or not getattr(link, "discards", 0):
        return None
    entry, at = _entry(card) or {}, gates.unit_of(card, link)
    line = {} if at is None else entry.get("lines", {}).get(_named(card, *at), {})
    counted = line if "discards" in line else entry
    if "discards" not in counted:
        return None
    return 1 - (1 - counted["discards"]) * min(1, counted.get("let_off", 1))


class SweptYours(NamedTuple):
    """What a sweep of both sides' creatures its player times took of yours."""

    #: Your creatures lost to one cast of its card, counted; ``None``: its kind's. 0 of
    #: a spell's further sweep, which the count of the cast holds already.
    a_cast: float | None = None
    #: The casts that stands on; under :func:`least_copies` it is thin.
    casts: int = 0
    #: What is left of our own reading by its kind's counted cards; 1: not counted.
    of_ours: float = 1

    @property
    def word(self) -> str:
        """What a sheet says of it."""
        if self.a_cast == 0:
            return ""
        if self.a_cast is not None:
            thin = "" if _enough({"copies": self.casts}) else ": thin"
            lost = f"counted: {self.a_cast:.2f} creatures of yours a cast"
            return f"{lost}, {self.casts:,} casts{thin}"
        if self.of_ours < 1:
            return f"{self.of_ours:.2f} of our reading: counted on others of its kind"
        return "HIGH: of yours not counted (what comes with a cast took half as many)"


@functools.cache
def _yours_lost() -> Mapping[str, Mapping[str, Any]]:
    """The cards whose sweep was counted on your side, by the name of each face."""
    return {
        face: entry["yours_lost"]
        for entry in table()["cards"].values()
        if "yours_lost" in entry
        for face in entry["name"].split(" // ")
    }


#: The deliveries a sweep comes with its card's cast by (a door is unlocked as its half
#: is cast, CR 709.5d, 709.5h); a Saga's first chapter too.
_WITH_ITS_CAST = frozenset(
    {"spell", "triggered:enters", "triggered:cast_spell", "triggered:unlockdoor"}
)


def swept_yours(link: DeathLink, board: Board) -> SweptYours | None:
    """What ``link``, a sweep of creatures its player times
    (``impact._timed_sweep``), takes of your own, on a board that reads own counts: the
    player casts it with fewer creatures out than usual, and those too big for it. By
    the card's own casts (whatever mode or X they took: they hold a mode's share and a
    condition), else by the share of our reading that was left on the counted cards of
    its kind (:func:`_sweep_kind`). So is one that comes with its card's cast and is
    not timed (a card of two faces, an X nobody reads), but one told by a combat, whose
    word says it is high, and what only shares its one target's name.
    What a counted spell does to every creature beside it ("Creatures that are green
    and/or white get an additional -2/-2") is in the same count. ``None`` for any other
    link, and for one aimed at one player, never at yourself."""
    from mtg_utils._analysis.links.impact import (
        _ATTACKED,
        _COMBAT_STATES,
        _sweeps_creatures,
        _timed_sweep,
    )

    if not board.own_counts or link.one_player or not _sweeps_creatures(link):
        return None
    own = _yours_lost().get(link.card)
    with_the_cast = link.delivery in _WITH_ITS_CAST or link.chapter == 1
    if not _timed_sweep(link, board):
        if own is not None:
            further = link.reach == "all" and link.delivery == "spell"
            return SweptYours(0) if further else None
        if not with_the_cast or link.reach != "all" or link.whose == "yours":
            return None
        if "SameNameAsParentTarget" in link.narrowed:
            # what one target brings with it, not a sweep of the board
            return None
        states = ("Blocking", "BlockStatus", "CombatRelation")
        told_by_combat = {*_ATTACKED, *_COMBAT_STATES, *states}
        if told_by_combat & set(link.narrowed):
            return SweptYours()
    elif not with_the_cast:
        return SweptYours()
    elif own is not None:
        return SweptYours(own["creatures"], own["casts"])
    kinds = table()["meta"].get("sweep_yours", {})
    return SweptYours(of_ours=kinds.get(_sweep_kind(link, board), 1))


def _is_one_of_its_modes(taken: Option | None) -> bool:
    """Whether an option is one of an ability's own modes ("When Orcus enters, choose
    one", its choice named by its unit), which ``modal``, a spell's word, does not say;
    a card's halves and its castings are no modes."""
    by_unit = taken is not None and taken.choice.rpartition("|")[2].isdigit()
    return by_unit and taken.chosen < taken.printed


def _sweep_kind(link: DeathLink, board: Board) -> str:
    """The kind a sweep's own side was counted by (the file's ``sweep_yours``): one of a
    spell's modes; one sized by an X or a count; one that names some creatures alone;
    one that takes every creature; else its route and size (``damage:2``)."""
    sized = link.route in ("damage", "shrink")
    if link.modal or _is_one_of_its_modes(link.option):
        return "mode"
    at_x = any(token.endswith(":X") for token in link.narrowed)
    if link.counts or link.counted_amount or link.chosen_amount or at_x:
        return "counted"
    if sized and link.amount is None:
        return "counted"
    if board.names(link.narrowed) < 1:
        return "narrowed"
    if not sized or board.killable(link.amount) == 1:
        return "full"
    return f"{link.route}:{link.amount}"


def least_copies() -> int:
    """The copies under which a count says too little."""
    return table()["meta"]["least_copies"]


def small_hand(card: dict, most: int) -> float | None:
    """Of its player's own turns that began with the card out, the share whose card was
    drawn to a hand of ``most`` cards or fewer; ``None`` where nobody counted it."""
    held = (_entry(card) or {}).get("hand")
    if held is None or held["most"] != most or not _enough({"copies": held["turns"]}):
        return None
    return float(held["share"])


def hand_given(card: dict, link: object, board: Board) -> float | None:
    """The cards given up with a hand at each use of ``link``'s line on a board that
    reads own counts: the line's own, or the casts' of a spell; ``None`` where nobody
    counted them."""
    counted: Use | None = getattr(where_read(card, link, board), "own_use", None)
    if counted is not None:
        return counted.hand_given
    if not board.own_counts or getattr(link, "delivery", "") != "spell":
        return None
    return (_entry(card) or {}).get("hand_given")


#: What the size of one use is a number of: cards that come to your hand; life (or
#: damage) of yours and of each opponent; the damage a line deals to what it aims at.
CARDS, YOUR_LIFE, THEIR_LIFE, DAMAGE = "cards", "yours", "theirs", "damage"
#: Beside the sizes: the share of a line's uses on which its own condition held ("if the
#: sacrificed permanent was a Vehicle"), of a draw so asked the cards a use drew.
MET = "met"
#: The tokens of its own kind one use of a line made.
TOKENS = "tokens"
#: Of a return spell, the cards one cast brought from your graveyard to your hand.
RETURNED = "returned"


def size_of_a_use(card: dict, link: object, board: Board, what: str) -> float | None:
    """How large ONE USE of ``link``'s line was, of ``what`` (:data:`CARDS` ...), where
    the card counts it and the log shows it ("draw a card for each other permanent you
    control with mana value 3 or greater"), on a board that reads own counts: the mean
    over the line's logged uses, or over the casts of a spell or a permanent's own
    arrival; ``None`` where nobody counted it."""
    at = gates.unit_of(card, link) if board.own_counts else None
    if at is None:
        return None
    if what == CARDS and (part := _its_part(card, link)) is not None:
        return part
    sizes = (_entry(card) or {}).get("sizes", {}).get(_named(card, *at), {})
    if not sizes or not _enough({"copies": (_entry(card) or {})["copies"]}):
        return None
    return sizes.get(what)


def _brings_back(link: object) -> bool:
    """Whether ``link`` is a spell's return of cards from your graveyard to hand."""
    seen = cast("Any", link)
    return type(link).__name__ == "DrawLink" and (
        (seen.route, seen.from_zone, seen.delivery) == ("to_hand", "Graveyard", "spell")
    )


def _modes_of(link: Any) -> str:  # noqa: ANN401 - any family's link
    """The choice of modes ``link`` is one of, by its name; ``""`` for no mode."""
    return "" if link.option is None else link.option.choice


def _its_part(card: dict, link: object) -> float | None:
    """What ``link`` has of the cards one cast of its spell brought back
    (:data:`RETURNED`), ``None`` where nobody counted them: the returns made at every
    cast share them alike ("up to one target creature card, up to one target Vehicle
    card"); one under a condition reads none (a kicked cast is read as a card of its
    own, both returns made at each); so do the modes of a "choose one or both",
    whichever a cast is read to take. (LOW by a twentieth: the share of uses that are
    delivered, which the count holds, is taken of every draw.)"""
    from mtg_utils._analysis.links.draws import card_draw_links

    entry, seen = _entry(card) or {}, cast("Any", link)
    if RETURNED not in entry or not _brings_back(link) or not _enough(entry):
        return None
    if seen.conditional:
        return None
    # (read for one mode, the card shows that mode's return alone)
    modes = _modes_of(seen)
    always = [
        one
        for one in card_draw_links(whole(card) if modes else card)
        if _brings_back(one)
        and (one.unit == seen.unit or _modes_of(one) == modes != "")
        and not one.conditional
    ]
    return entry[RETURNED] / len(always) if always else None


def return_is_counted(card: dict, link: object, board: Board) -> bool:
    """Whether ``link`` is a spell's return whose cards a cast are counted
    (:data:`RETURNED`): what was delivered is in the count."""
    return _brings_back(link) and is_sized(card, link, board)


def met(card: dict, link: object, board: Board) -> float | None:
    """The counted share of ``link``'s line's uses on which its condition held
    (:data:`MET`), on a board that reads own counts; ``None`` where nobody counted it.
    Of what comes where it did not hold (the arm an "instead" or an "otherwise" leaves:
    one Blood, where no Angel was given up) the rest of them. A number that reads it
    asks the condition no second time. Of a line that stands while your life is above
    its starting total, the share of the card's own turns out on which it was."""
    if (above := _life_was_above(card, link, board)) is not None:
        return above
    share = size_of_a_use(card, link, board, MET)
    return 1 - share if share is not None and _is_the_rest(link) else share


def _life_was_above(card: dict, link: object, board: Board) -> float | None:
    """Of the own turns the card was out, the share on which its player's life was as
    far above the starting total as ``link``'s line asks (``life_above``)."""
    counted = (_entry(card) or {}).get("life_above") if board.own_counts else None
    at = gates.unit_of(card, link) if counted else None
    if counted is None or at is None:
        return None
    asked = {
        rare_conditions.life_above(getattr(node, "condition", None))
        for node in at[0].units[at[1]].iter_typed()
    } - {None}
    return counted.get(str(asked.pop())) if len(asked) == 1 else None


def _is_the_rest(link: object) -> bool:
    """Whether ``link`` is what a typed condition gives where it does not hold."""
    return any(
        (arm.kind in ("instead", "otherwise") and arm.arm == "rest")
        for arm in getattr(link, "branch", ())
    )


def _met_where_asked(card: dict, link: object, board: Board) -> float | None:
    """:func:`met` of a link that waits for the answer: another effect of its line
    (the counter beside Boneyard Desecrator's Treasure) comes at every use."""
    asked = getattr(link, "conditional", False) or getattr(link, "waits_for", ())
    return met(card, link, board) if asked or _is_the_rest(link) else None


def is_sized(card: dict, link: object, board: Board) -> bool:
    """Whether the amount ``link`` counts is read as the mean of its line's own uses
    (:func:`size_of_a_use`), those that brought nothing among them: neither a condition
    nor whether there was a card to take is asked of it again."""
    family = type(link).__name__
    if family.endswith("BodyLink") or getattr(link, "kind", "") == "token":
        whats: tuple[str, ...] = (TOKENS,)
    elif getattr(link, "amount_kind", "") != "counted" and not _brings_back(link):
        return False
    else:
        whats = (CARDS,) if family == "DrawLink" else (YOUR_LIFE, THEIR_LIFE)
    return any(size_of_a_use(card, link, board, what) is not None for what in whats)


def _held_by_its_size[L](card: dict, link: L, board: Board) -> L:
    """``link`` without the condition its counted size holds ("if it's a creature card,
    you lose life equal to its mana value"), and, where the share of uses on which it
    held is counted (:func:`met`), without the gates that answer it too."""
    if met(card, link, board) is not None:
        return gates.answered_by_a_count(link)
    if _brings_back(link) and is_sized(card, link, board):
        # (as many as came back, whatever number the card prints)
        as_counted = {"amount": None, "amount_kind": "counted", "conditional": False}
        return replace(cast("Any", link), **as_counted)
    if not getattr(link, "conditional", False) or not is_sized(card, link, board):
        return link
    held = cast("Any", link)
    if not hasattr(held, "unpriced"):
        return replace(held, conditional=False)
    left = tuple(one for one in held.unpriced if one != _A_CONDITION)
    return replace(held, conditional=False, unpriced=left)


def use(card: dict, unit: str) -> Use | None:
    """The count of the ability unit ``unit`` (``<face>|<index>``) of the card, ``None``
    where its paragraph has none."""
    face, _, index = unit.rpartition("|")
    tree = next((t for t in _trees(card) if t.name == face), None)
    if tree is None or not index.isdigit() or int(index) >= len(tree.units):
        return None
    return _use_at(card, tree, int(index))


def is_counted(card: dict, unit: str, board: Board) -> bool:
    """Whether ``board`` reads the logs' own count of how often ``unit`` was used."""
    counted = use(card, unit) if board.own_counts else None
    return counted is not None and counted.mark != SILENT


def _use_at(card: dict, tree: ConceptTree, index: int) -> Use | None:
    """:func:`use` of a unit by its place; where the log shows what a taken offer does
    (``done``: a creature exiled as it is blocked and cast again that turn), the uses
    that were taken in place of all."""
    entry, key = _entry(card), _keys(tree)[index]
    if entry is None or not key:
        return None
    named = _line(entry["name"], tree.name, key)
    line = entry["lines"].get(named)
    if line is None or not _enough(line) or not is_logged(tree.units[index]):
        return None
    # (the casts are the front's arrivals: a back comes when it is turned)
    arrives = card if named.startswith("0|") else None
    drawn, average = line.get("drawn"), line.get("average", 1)
    uses = _of_the_unit(tuple(line.get("done", line["uses"])), arrives, tree, index)
    return Use(
        tuple(n * average for n in uses) if average < 1 else uses,
        line["copies"],
        _mark_of(line),
        line.get("accepted") if drawn is None else drawn,
        line.get("ceiling_times", max(average, 1)),
        line.get("listed", 1),
        line.get("set_off", line["mark"]),
        average=line.get("average"),
        kills=line.get("kills"),
        unit=f"{tree.name}|{index}",
        accepted_from=line.get("accepted_from", "") if drawn is None else "",
        hand_given=line.get("hand_given"),
        cards=line.get("cards"),
        exchanged=line.get("exchanged"),
        second=line.get("second"),
        followed=line.get("followed"),
        size=line.get("size"),
        as_it_came=line.get("as_it_came"),
        taken_as_life=line.get("taken_as_life"),
        given_as_permanent=line.get("given_as_permanent"),
    )


def _handed_use(card: dict, link: object) -> Use | None:
    """The count of the trigger ``link`` reads that its line hands to the creature the
    card is on (``how_often.of_its_bearer``), or of the ability to activate it hands on:
    the file keeps it beside the line's own uses, under the paragraph that hands it
    out."""
    at, entry = gates.unit_of(card, link), _entry(card)
    paid = getattr(link, "delivery", "") == "granted:activated"
    if at is None or entry is None or not (paid or _is_of_its_bearer(link)):
        return None
    line = entry.get("handed", {}).get(_named(card, *at))
    if line is None or not _enough(line):
        return None
    return Use(
        tuple(line["uses"]),
        line["copies"],
        line["mark"],
        line.get("accepted"),
        line.get("ceiling_times", 1),
        line.get("listed", 1),
        line.get("set_off", line["mark"]),
        takes_counted=_takes_are_counted(line),
    )


def _takes_are_counted(line: Mapping[str, Any]) -> bool:
    """Whether a count of what a line hands on holds by the offers taken
    (``Use.takes_counted``): ``accepted`` there is always by the "when you do", which
    comes of a taken offer alone (CR 603.12)."""
    return line.get("set_off") == OWN and "accepted" in line


def _is_of_its_bearer(link: object) -> bool:
    """Whether ``link`` reads a trigger handed to a permanent its line does not make."""
    return getattr(link, "delivery", "") in ("granted:triggered", "granted:trigger")


def _mark_of(line: Mapping[str, Any]) -> str:
    """The mark a line is read by: what was seen done is a count of the line's own, and
    so is one brought down to what the average deck has of the thing it asks for."""
    return OWN if "done" in line or line.get("average", 1) < 1 else line["mark"]


def arrivals(card: dict) -> float | None:
    """The times an average copy of ``card`` came onto the battlefield, ``None`` where
    the file holds no arrivals of it."""
    entry = _entry(card)
    if not entry or "came" not in entry or not _enough(entry):
        return None
    return sum(entry["came"]) / entry["copies"]


def turns_again(card: dict) -> float:
    """The turns out a copy of ``card`` that came more often than it was cast, over
    those its first casts alone would give at the same stays: by the own turn, the
    copies that arrived times the turns out from there (:func:`stay`), over the casts
    times the same. A permanent that goes back to hand, or comes back from the
    graveyard, comes again. 1 where it did not come more often than it was cast, or
    either is not counted."""
    entry, rows = _entry(card), stay(card)
    casts, came = _casts(entry), arrivals(card)
    if entry is None or not rows or not casts or came is None:
        return 1.0
    if came <= math.fsum(casts):
        return 1.0
    out = [math.fsum(row) for row in rows]
    cast = math.fsum(n * t for n, t in zip(casts, out, strict=False))
    every = math.fsum(n * t for n, t in zip(came_on(card), out, strict=False))
    return max(1.0, every / entry["copies"] / cast) if cast else 1.0


def _came_with_its_text(card: dict) -> Curve:
    """The card's casts that set off its "when ~ enters": all of them, or the face-up
    ones of a card its player also casts face down (CR 708.8)."""
    from mtg_utils._analysis.links.face_down import by_casting
    from mtg_utils._analysis.links.impact import BOARDS, LIMITED

    if (both := by_casting(card, BOARDS[LIMITED.name])) is not None:
        # these count the own turns from 1 (index 0 unused), the file from its first
        return both[0][1:]
    return _casts(_entry(card))


def _trees(card: dict) -> tuple[ConceptTree, ...]:
    """The whole card's trees with the lines another reading of it hides put back: what
    stands beside a unit tells which paragraph a keyword's is."""
    whole = _whole(str(card.get("oracle_id") or "").partition(HIDDEN)[0])
    return trees_for({**card, "oracle_id": whole})


def _keys(tree: ConceptTree) -> tuple[str, ...]:
    return memo_on(
        tree,
        "_xw_paragraph_keys",
        lambda tree: tuple(unit_key(unit, tree) for unit in tree.units),
    )


def _line(name: str, face: str, key: str) -> str:
    """A line's name in the file: the face's place in the card's name, and the key."""
    faces = name.split(" // ")
    return f"{faces.index(face) if face in faces else 0}|{key}"


def is_logged(unit: AbilityUnit) -> bool:
    """Whether the log writes a use of the unit down: an ability that goes off or is
    paid for. A static and a replacement are never used. A mana ability uses no stack
    (CR 605.3b, 605.4a) and is hardly ever listed, so the few uses the log has of one
    say nothing: an activated ability that does nothing but add mana (CR 605.1a; a
    loyalty ability is none), and what adds mana as something is tapped for mana (CR
    605.1b)."""
    of_mana = unit.trigger_event == "tapsformana" or (
        unit.kind == "Activated" and loyalty_of(unit) is None
    )
    if of_mana and unit.effects:
        return any(tag_of(effect.node) != "Mana" for effect in unit.effects)
    return unit.origin == "trigger" or unit.kind == "Activated"


def _is_its_arrival(unit: AbilityUnit) -> bool:
    """Whether the unit goes off as the card is cast or enters: a Saga's first chapter
    too (CR 715.3a)."""
    if unit.trigger_event in ("enters", "cast_spell"):
        return watches_itself(unit.node)
    return chapter_number(unit.node) == 1


def _of_the_unit(
    uses: Curve, card: dict | None, tree: ConceptTree, index: int
) -> Curve:
    """The part of a paragraph's ``uses`` that is the unit's: the arrival's no more than
    the casts of ``card`` (none given: the paragraph is of a face no cast brings), what
    is left in equal parts among the other units, which do the same."""
    keys, units = _keys(tree), tree.units
    mine = [
        n for n, key in enumerate(keys) if key == keys[index] and is_logged(units[n])
    ]
    if len(mine) == 1:
        return uses
    arrival = next((n for n in mine if _is_its_arrival(units[n])), None)
    casts = _came_with_its_text(card) if card and arrival is not None else ()
    if not casts:
        return tuple(count / len(mine) for count in uses)
    arrived, after = _by_the_casts(uses, casts)
    if index == arrival:
        return arrived
    return tuple(count / (len(mine) - 1) for count in after)


def _by_the_casts(uses: Curve, casts: Curve) -> tuple[Curve, Curve]:
    """(the ``uses`` of a line that are its card's arrivals, no more than the ``casts``
    of the same turn; what they leave)."""
    cast_on = dict(enumerate(casts))
    arrived = tuple(min(count, cast_on.get(t, 0)) for t, count in enumerate(uses))
    return arrived, tuple(n - came for n, came in zip(uses, arrived, strict=True))


#: What a delayed trigger waits for where it always comes: a step (CR 603.7a).
_A_STEP = frozenset({"AtNextPhase", "AtNextPhaseForPlayer"})


def _waited_for(unit: AbilityUnit, link: object) -> bool:
    """Whether ``link`` does what the unit's delayed trigger does, and that one waits
    for an event of its own ("when you next cast a creature spell this turn")."""
    waits = delayed_trigger_conditions(unit.node)
    return any(
        tag_of(waits[id(one)]) not in _A_STEP and gates.does(link, one)
        for one in iter_typed_nodes(unit.node)
        if id(one) in waits
    )


def _of_its_event(
    counted: Use, card: dict, tree: ConceptTree, index: int, link: object
) -> Use:
    """``counted`` for what ``link`` reads of a line whose arrival sets up a delayed
    trigger on an event of its own ("When ~ enters, ... Whenever that creature deals
    combat damage this turn, you may exile it": CR 603.7a), logged under the same line:
    the arrival's part is no more than the casts, the delayed trigger's what they leave.
    One that waits for a step ("at the beginning of the next end step") comes each time
    and keeps the line's count, and so does one of a line that is no arrival by a cast:
    nobody counted its two events apart."""
    unit = tree.units[index]
    if not (_is_its_arrival(unit) and _named(card, tree, index).startswith("0|")):
        return counted
    waits = {
        at: condition
        for at, condition in delayed_trigger_conditions(unit.node).items()
        if tag_of(condition) not in _A_STEP
    }
    casts = _came_with_its_text(card) if waits else ()
    if not casts:
        return counted
    arrived, after = _by_the_casts(counted.uses, casts)
    later = getattr(link, "delivery", "") == "delayed" and any(
        gates.does(link, one) for one in iter_typed_nodes(unit.node) if id(one) in waits
    )
    return counted._replace(uses=after if later else arrived)


class Line(NamedTuple):
    """One line of a card as the file names it, the ability units it holds, its mark."""

    line: str
    units: tuple[str, ...]
    mark: str


def lines(card: dict) -> tuple[Line, ...]:
    """The card's lines the log can count, for the program that writes the file."""
    held: dict[str, dict[str, str]] = {}
    for tree in _trees(card):
        for index, (unit, key) in enumerate(zip(tree.units, _keys(tree), strict=True)):
            if key and is_logged(unit):
                line = _line(card["name"], tree.name, key)
                marks = held.setdefault(line, {})
                marks[f"{tree.name}|{index}"] = _mark_at(card, tree, index)
    return tuple(
        Line(line, tuple(of_it), max(of_it.values(), key=MARKS.index))
        for line, of_it in held.items()
    )


def handed_lines(card: dict) -> tuple[Line, ...]:
    """The card's lines that hand a trigger, or an ability to activate, to the creature
    it is on, for the program that writes the file: each with the mark of it."""
    held: dict[str, dict[str, str]] = {}
    for tree in _trees(card):
        for index, (unit, key) in enumerate(zip(tree.units, _keys(tree), strict=True)):
            given = _to_its_bearer(unit) if key else None
            if given is not None:
                alone = replace(tree, units=(given,))
                asks = _asks_what_else(alone, given, [], 0)
                own = CEILING if asks else OWN
                waits = given.origin == "trigger"
                others = waits and _others_set_it_off(given, [])
                mark = PRINTED_ONLY if others else own
                line = _line(card["name"], tree.name, key)
                held.setdefault(line, {})[f"{tree.name}|{index}"] = mark
    return tuple(
        Line(line, tuple(of_it), max(of_it.values(), key=MARKS.index))
        for line, of_it in held.items()
    )


def _to_its_bearer(unit: AbilityUnit) -> AbilityUnit | None:
    """The one trigger a static hands to the creature its card is on, as a unit, or,
    where it hands none, the one ability to activate ("Enchanted creature has '{1},
    Sacrifice a permanent: ...'"); ``None`` for none, or for several, which one count
    cannot tell apart."""
    if unit.origin != "static":
        return None
    given = [
        (kind, body)
        for sdef in iter_static_defs(unit.node)
        if how_often.on_its_bearer(getattr(sdef, "affected", None))
        for kind, body in iter_nested_granted_bodies(sdef)
        if isinstance(body, TypedMirrorNode)
    ]
    triggers = [trigger_def_unit(body, 0) for kind, body in given if kind == "trigger"]
    paid = [
        b
        for kind, b in given
        if kind == "ability" and getattr(b, "kind", "") == "Activated"
    ]
    if len(triggers or paid) != 1:
        return None
    if triggers:
        return triggers[0]
    does = tuple(walk_effect_chain(paid[0]))
    return AbilityUnit("ability", 0, paid[0], "Activated", None, does, (), ())


def orphans() -> tuple[tuple[str, str], ...]:
    """(card, line) of each entry no unit of the pinned release answers: phase cuts its
    card another way now, and its kind is read in its place."""

    def lost() -> Iterator[tuple[str, str]]:
        for oid, entry in table()["cards"].items():
            card = {"oracle_id": oid, "name": entry["name"]}
            answered = {one.line for one in lines(card)}
            yield from ((entry["name"], n) for n in entry["lines"] if n not in answered)
            if given := entry.get("handed"):
                answered = {one.line for one in handed_lines(card)}
                left = (_handed(n) for n in given if n not in answered)
                yield from ((entry["name"], n) for n in left)

    return tuple(lost())


# ── Who sets a line off ──────────────────────────────────────────────────────

#: What a trigger that watches its own card waits for and other cards bring about.
_DONE_TO_IT = frozenset({"becomes_target", "discarded", "counter_added"})
#: What its player does for the card's own line with mana, a land drop or a step.
_ITS_OWN_DOING = frozenset(
    {"phase", "unlockdoor", "becomesplotted", "landplayed", "paycumulativeupkeep"}
)
#: The condition of a creature's death that says the card itself had damaged it.
_BY_ITS_DAMAGE = "DealtDamageBySourceThisTurn"
#: What an opponent's own deck brings about, whatever deck the card is in.
_AN_OPPONENTS_DOING = frozenset({"cast", "drawn", "enters", "attacks", "landplayed"})
#: What a card does itself and only with another creature of its player's.
_WITH_ANOTHER = frozenset({"exploited", "enlisted"})
#: What every deck has to choose: no kind a deck is built round.
_EVERY_DECKS = frozenset({wants.ANY_THING, wants.CARD, "Permanent", "Land"})
#: What a condition counts of its player's other cards that ``wants`` names no thing
#: for: a spell cast besides, a creature attacking beside it, a solved Case.
_OF_THE_OTHERS = frozenset(
    {"SpellsCast", "SacrificedThisTurn", "PartySize", "ManaSpentToCast"}
    | {"TokensCreatedThisTurn", "CardsCycled"}
    | {"MinCoAttackers", "SolveConditionMet", "HasCityBlessing"}
)
#: A price of its player's other cards that names no kind by a filter: cards of the
#: graveyard by their total mana value (CR 701.59a), an unblocked attacker taken back
#: (CR 702.49a), creatures tapped by number, a part phase left unread ("exile this card
#: and two other cards named ~").
_PAID_WITH_OTHERS = frozenset(
    {"CollectEvidence", "ExileWithAggregate", "NinjutsuFamily", "TapCreatures"}
    | {"Unimplemented"}
)
#: The costs of a spell that are its player's other cards, as the condition "if it was
#: paid" names them: a creature given up (CR 702.153a), an artifact, an enchantment or a
#: token (CR 702.166a), two creatures tapped (CR 702.78a), another spell cast this turn
#: (CR 702.117a), an unblocked attacker taken back (CR 702.190a).
_CAST_WITH_OTHERS = frozenset({"Bargain", "Casualty", "Conspire", "Surge", "Sneak"})


def mark(card: dict, unit: str) -> str:
    """Who sets the ability unit ``unit`` (``<face>|<index>``) off, one of
    :data:`MARKS`."""
    face, _, index = unit.rpartition("|")
    tree = next(t for t in _trees(card) if t.name == face)
    return _mark_at(card, tree, int(index))


def _mark_at(card: dict, tree: ConceptTree, index: int) -> str:
    unit, named = tree.units[index], f"{tree.name}|{index}"
    about = [w for w in wants.card_want_links(card) if w.unit == named]
    if unit.origin == "trigger" and _others_set_it_off(unit, about):
        return PRINTED_ONLY
    asks = _asks_what_else(tree, unit, about, _energy_brought(card))
    return CEILING if asks else OWN


def _others_set_it_off(unit: AbilityUnit, about: list[wants.WantLink]) -> bool:
    event, node = unit.trigger_event, unit.node
    damaged_by_it = tag_of(getattr(node, "condition", None)) == _BY_ITS_DAMAGE
    if damaged_by_it or event in _ITS_OWN_DOING | _WITH_ANOTHER:
        return False
    if is_your_attack(node) or _is_unread(node):
        return False
    if _watches_its_own(trigger_watched(node)):
        chapter = event == "counter_added" and chapter_number(node)
        return event in _DONE_TO_IT and not (chapter or _an_opponents_alone(node))
    watched = [w for w in about if w.form == wants.WATCH and w.about == wants.OTHERS]
    theirs = all(
        w.whose == "theirs" and w.event in _AN_OPPONENTS_DOING for w in watched
    )
    lands = all(w.thing == "Land" and w.event == "enters" for w in watched)
    return not (watched and (theirs or lands))


def is_your_attack(trigger: object) -> bool:
    """Whether a trigger waits for its player's attack, whichever creature makes it
    (CR 508.3a, 508.3d), or for a creature of theirs to be tapped on their own turn,
    which is that attack nearly every time (CR 508.1f). Every deck attacks, so nothing
    but what the line asks beside it (:func:`_asks_of_the_attack`) is a deck's own
    (G807)."""
    if attack_trigger_side(trigger) == "you":
        return not _another_may_attack(trigger)
    if not isinstance(trigger, TypedMirrorNode):
        return False
    event, named = trigger_def_event(trigger), ("valid_card", "valid_source")
    if event == "attacks" and all(
        getattr(trigger, one, None) in (None, MISSING) for one in named
    ):
        # a keyword's own attack, which phase writes without the card (mobilize, CR
        # 702.181a), or an opponent attacked ("one or more of your opponents are")
        return tag_of(getattr(trigger, "valid_target", None)) in (None, "Opponent")
    return (
        event == "taps"
        and trigger_constraint_tag(trigger) == "OnlyDuringYourTurn"
        and filter_controller_side(getattr(trigger, "valid_card", None)) == "you"
    )


def _another_may_attack(trigger: object) -> bool:
    """Whether a trigger phase writes as ``YouAttack`` waits for somebody else's attack
    too: any player's ("whenever two or more creatures attack": it names a player as
    attacked) or an opponent's ("whenever an opponent attacks you")."""
    if getattr(trigger, "mode", None) != "YouAttack":
        return False
    named = getattr(trigger, "valid_target", None)
    return tag_of(named) == "Player" or filter_controller_side(named) == "opponents"


def _is_unread(trigger: object) -> bool:
    """Whether nobody has read yet what a trigger waits for (phase's ``Unknown`` mode
    keeps its words: Sharae of Numbing Depths, set off by her own tap; Rigo, Streetwise
    Mentor, by your attack). Nothing says then that other cards set it off, and the
    average deck's rate of it is a step nobody counted, so its own count stands. The
    day the event is read, :func:`_others_set_it_off` answers by it."""
    return getattr(getattr(trigger, "mode", None), "key", None) == "Unknown"


def _asks_of_the_attack(trigger: object, asked: tuple[object, ...]) -> bool:
    """Whether a line your attack sets off asks more of it than that a creature attacks:
    a kind of attacker ("one or more Elves", "a nontoken creature"). That one attacks
    alone (CR 506.5) asks nothing of the deck."""
    watched = trigger_watched(trigger)
    if tag_of(watched) not in (None, "SelfRef") and (
        list_field(watched, "type_filters") != ["Creature"]
        or filter_predicates(watched)
    ):
        return True
    return any(
        tag_of(one) == "AttackersDeclaredCount"
        and getattr(getattr(one, "subject", None), "filter", None)
        not in (None, MISSING)
        for condition in asked
        for one in iter_typed_nodes(condition)
    )


#: How phase says a creature wears an Equipment or an Aura: the tag, what it wears.
_WORN = {"EquippedBy": "Equipment", "EnchantedBy": "Aura"}


def attacker_must_wear(tree: ConceptTree, unit: AbilityUnit) -> tuple[str, ...]:
    """What an attacker the line names must wear ("target attacking equipped
    creature"): ``Equipment``, ``Aura``, both or neither, less what another line of the
    card makes (a token of that subtype, which its own text attaches)."""
    worn: set[str] = set()
    for part in iter_typed_nodes(unit.node):
        if tag_of(part) != "Typed":
            continue
        held = list_field(part, "properties")
        if "Attacking" not in map(tag_of, held):
            continue
        for one in held:
            if tag_of(one) == "HasAttachment":
                worn.add(str(getattr(one, "kind", "")))
            elif wears := _WORN.get(tag_of(one) or ""):
                worn.add(wears)
    made = {
        kind
        for one in tree.units
        if one is not unit
        for effect in one.effects
        if tag_of(effect.node) == "Token"
        for kind in list_field(effect.node, "types")
    }
    return tuple(sorted(worn - made))


def _watches_its_own(watched: object) -> bool:
    """The card itself, narrowed or not ("while saddled"), or the one it is on; "~ or
    another creature" is other cards' too."""
    tag = tag_of(watched)
    if tag == "And":
        return any(map(_watches_its_own, getattr(watched, "filters", ()) or ()))
    return tag in ("SelfRef", "AttachedTo")


def _an_opponents_alone(node: object) -> bool:
    """Whether what the trigger watches comes from an opponent's spell or ability
    ("becomes the target of a spell or ability an opponent controls")."""
    source = getattr(node, "valid_source", None)
    sides = {filter_controller_side(one) for one in iter_typed_nodes(source)}
    return "opponents" in sides and "you" not in sides


def _asks_what_else(
    tree: ConceptTree, unit: AbilityUnit, about: list[wants.WantLink], energy: int
) -> bool:
    """Whether the line can be used only with something else its player has: a condition
    on it, a price of other permanents, a target of a kind. ``energy``: what the card
    itself brings (:func:`_energy_brought`)."""
    if unit.trigger_event in _WITH_ANOTHER:
        return True
    others = [w for w in about if w.about == wants.OTHERS and w.whose != "theirs"]
    asked = left_to_ask(tree, unit)
    if unit.origin == "trigger" and is_your_attack(unit.node):
        # (its own attack asks for no kind: it is the card)
        itself = _watches_its_own(trigger_watched(unit.node))
        if not itself and _asks_of_the_attack(unit.node, asked):
            return True
        if attacker_must_wear(tree, unit):
            return True
    # (a kind asked for beside "if this creature is tapped" is asked as it resolves)
    of_others = any(tag_of(one) != "SourceIsTapped" for one in asked)
    if any(_counts_the_others(one, energy) for one in asked) or (
        of_others and any(w.form == wants.IF and w.thing != "Land" for w in others)
    ):
        return True
    if _is_on_a_kind(unit, asked) or _waits_for_a_price_of_others(tree, unit, asked):
        return True
    aimed = [w for w in others if (w.form, w.event) == (wants.NEEDS, "target")]
    if aimed and not (
        any(map(_is_every_decks, aimed)) or _can_be_aimed_at_itself(tree, unit, aimed)
    ):
        return True
    # a price inside an effect, a trigger's too, is offered as it resolves: the use is
    # logged, paid or not
    price = getattr(unit.node, "cost", None) if unit.kind == "Activated" else None
    return _is_paid_with_others(price, energy)


def left_to_ask(tree: ConceptTree, unit: AbilityUnit) -> tuple[object, ...]:
    """The conditions on the line ``unit`` (``gates.conditions_of_the_line``) that no
    other line of its card meets (:func:`_its_lines_bring`): "if you gained and lost
    life this turn" asks for the gain alone where the card pays the life."""
    asked = gates.conditions_of_the_line(unit)
    lines = [one for one in tree.units if one is not unit]
    parts = [
        part
        for one in asked
        for part in (list_field(one, "conditions") if tag_of(one) == "And" else (one,))
    ]
    left = tuple(one for one in parts if not _its_lines_bring(lines, one))
    return left if len(left) < len(parts) else asked


def _its_lines_bring(lines: list[AbilityUnit], condition: object) -> bool:
    """Whether what a condition asks of the turn is what another of the card's own
    ``lines`` does: a card discarded ("each opponent discards a card"), a counter put
    on the card itself, life its player pays (CR 119.4: that much is lost)."""
    qty = getattr(getattr(condition, "lhs", None), "qty", None)
    tag, itself = tag_of(qty), tag_of(getattr(qty, "target", None)) == "SelfRef"
    done = [effect.node for one in lines for effect in one.effects]
    if tag == "CardsDiscardedThisTurn":
        return any(tag_of(node) == "Discard" for node in done)
    if tag == "CounterAddedThisTurn" and itself:
        return any(
            tag_of(node) == "PutCounter"
            and tag_of(getattr(node, "target", None)) == "SelfRef"
            for node in done
        )
    whose = tag_of(getattr(qty, "player", None))
    return (tag, whose) == ("LifeLost", "Controller") and any(
        tag_of(part) == "PayLife"
        for one in lines
        for part in iter_typed_nodes(getattr(one.node, "cost", None))
    )


def least_it_places(card: dict, unit: str) -> Profile:
    """By own turn, the least often the line of ``unit`` (``<face>|<index>``) puts its
    counter on the card itself: the counted uses of another line of the card that a
    turn with one sets off ("if you put a counter on this creature this turn" — Fractal
    Tender's end steps are turns its increment had placed one); empty for none."""
    face, _, index = unit.rpartition("|")
    tree = next((t for t in _trees(card) if t.name == face), None)
    if tree is None:
        return ()
    places = [tree.units[int(index)]]
    least: Profile = ()
    for at, one in enumerate(tree.units):
        if at == int(index) or not any(
            tag_of(getattr(getattr(part, "lhs", None), "qty", None))
            == "CounterAddedThisTurn"
            and _its_lines_bring(places, part)
            for asked in gates.conditions_of_the_line(one)
            for part in iter_typed_nodes(asked)
        ):
            continue
        counted = use(card, f"{face}|{at}")
        if counted is None or counted.mark == SILENT:
            continue
        rows = tuple(
            (turn, n * counted.taken)
            for turn, n in enumerate(counted.uses, start=1)
            if n
        )
        if _used(rows, None) > _used(least, None):
            least = rows
    return least


def _is_paid_with_others(price: object, energy: int) -> bool:
    """Whether a price asks for its player's other cards: one of a kind ("sacrifice a
    creature", "exile a creature card from your graveyard"), but for a land, which every
    deck has; what :data:`_PAID_WITH_OTHERS` names; more energy than ``energy``. "Exile
    a card from your graveyard" and "discard a card" name no kind."""
    return any(
        tag_of(part) in _PAID_WITH_OTHERS
        or (tag_of(part) == "Typed" and list_field(part, "type_filters") != ["Land"])
        or (
            tag_of(part) == "PayEnergy"
            and not 0 < (fixed_count(getattr(part, "amount", None)) or 0) <= energy
        )
        for part in iter_typed_nodes(price)
    )


def _energy_brought(card: dict) -> int:
    """The fixed amounts of energy the card's own lines give its player, each once
    (CR 107.14): what pays a price in energy without another card."""
    return sum(energy_given(unit) for tree in _trees(card) for unit in tree.units)


def _waits_for_a_price_of_others(
    tree: ConceptTree, unit: AbilityUnit, asked: tuple[object, ...]
) -> bool:
    """Whether all the line does waits for a price beside the cast that was its player's
    other cards ("if evidence was collected"), typed on the line or on its effect."""
    whole = getattr(getattr(unit.node, "execute", None), "condition", None)
    if "AdditionalCostPaid" not in map(tag_of, (*asked, whole)):
        return False
    beside = (c.node for one in tree.units if one.kind == "Spell" for c in one.costs)
    return any(_is_paid_with_others(price, 0) for price in beside)


def _is_on_a_kind(unit: AbilityUnit, asked: tuple[object, ...]) -> bool:
    """Whether the line asks of what kind the creature is that the card is on
    ("Whenever equipped creature dies, if it was a Human")."""
    return tag_of(trigger_watched(unit.node)) == "AttachedTo" and (
        "ZoneChangeObjectMatchesFilter" in map(tag_of, asked)
    )


def _is_every_decks(aim: wants.WantLink) -> bool:
    """Whether what a line is aimed at stands in every deck: "creature or Vehicle" does,
    "artifact creature" (the creature marked with a second type) does not."""
    second = any(mark.startswith("Type:") for mark in aim.marks)
    return aim.thing in _EVERY_DECKS or (aim.thing == "Creature" and not second)


#: What a trigger waits for that takes its own card off the battlefield.
_ITS_LEAVING = frozenset({"dies", "leaves", "leaves_battlefield", "sacrificed"})


def _can_be_aimed_at_itself(
    tree: ConceptTree, unit: AbilityUnit, aimed: list[wants.WantLink]
) -> bool:
    """Whether the card is one of the kind its line is aimed at ("target Mouse you
    control" of a Mouse), so that a target is there whatever else its player has: not
    where that target is "another", asks more than a type, or comes as the card is
    gone, nor in a spell's own instructions."""
    its_own_spell = unit.origin == "ability" and unit.kind == "Spell"
    if its_own_spell or unit.trigger_event in _ITS_LEAVING:
        return False
    if ability_cost(getattr(unit.node, "cost", None)).spends_itself:
        return False
    # ("target Dinosaur you control deals damage to another target creature": the other
    # one is the creature hit, so each target answers for itself)
    open_to_it = {
        kind
        for effect in unit.effects
        for node in iter_typed_nodes(getattr(effect.node, "target", None))
        if tag_of(node) == "Typed" and "Another" not in filter_predicates(node)
        for kind in (*filter_subtypes(node), *filter_core_types(node))
    }
    mine = open_to_it & {*tree.card_types, *tree.card_subtypes}
    return any(w.thing in mine and set(w.marks) <= {"Attacking"} for w in aimed)


#: Whose spells a condition counts where it asks for none of yours.
_NOT_YOURS_ALONE = frozenset({"All", "Opponents"})


def _counts_the_others(condition: object, energy: int) -> bool:
    """Whether a condition counts what :data:`_OF_THE_OTHERS` names of its player's,
    asks for a price paid in them, for a partner by its name, for damage by a kind of
    source, for two attackers or more, or for more energy spent than ``energy``. Of all
    players' spells, of an opponent's ("if an opponent cast a blue spell this turn") or
    of none ("attacks alone"), it asks nothing of its player's deck; "if you attacked
    this turn" asks for a creature, any at all."""
    if tag_of(condition) == "Not":
        return False
    return (
        any(map(_is_of_the_others, iter_typed_nodes(condition)))
        or _asks_for_more(condition, "AttackedThisTurn", 1)
        or _asks_for_more(condition, "EnergyPaidOrLostThisTurn", energy)
        or quantity_threshold(condition, _is_damage_by_a_kind)
    )


def _is_of_the_others(one: object) -> bool:
    """Whether one node of a condition names its player's other cards."""
    tag = tag_of(one)
    if tag == "ControlCount":  # "and a creature named ~"
        return any(tag_of(part) == "Named" for part in iter_typed_nodes(one))
    if tag == "AttackersDeclaredCount":  # an opponent's attack names whom it is at
        return tag_of(getattr(one, "subject", None)) == "CurrentCombat"
    return (
        (tag in _OF_THE_OTHERS and getattr(one, "scope", "") not in _NOT_YOURS_ALONE)
        or getattr(one, "origin", "") in _CAST_WITH_OTHERS
        or getattr(one, "variant", "") in _CAST_WITH_OTHERS
    )


def _asks_for_more(condition: object, tag: str, had: int) -> bool:
    """Whether a condition asks the quantity ``tag`` to go past ``had``."""
    return quantity_threshold(
        condition, lambda side: tag_of(getattr(side, "qty", None)) == tag, had + 1
    )


def _is_damage_by_a_kind(side: object) -> bool:
    """Whether it is damage by a kind of source ("if red sources you controlled dealt 4
    or more noncombat damage this turn"), not by any source or by the card itself."""
    dealt = getattr(side, "qty", None)
    return tag_of(dealt) == "DamageDealtThisTurn" and (
        tag_of(getattr(dealt, "source", None)) == "Typed"
    )


# ── The two calls ────────────────────────────────────────────────────────────

#: The families whose numbers read a card's own counts, by their link's class: the
#: reading several families share (``life_impact.reading``) asks for no other's.
READ_BY = frozenset(
    {
        "BodyLink",
        "BoostLink",
        "CostLink",
        "CounteringLink",
        "DeathLink",
        "DrawLink",
        "EffectEventLink",
        "EnterLink",
        "GraveyardLink",
        "LifeLink",
        "MadeBodyLink",
        "ManaLink",
        "MillLink",
        "TakeLink",
        "TapLink",
        "TokenBodyLink",
    }
)


def where_read[L](card: dict, link: L, board: Board) -> L:
    """:func:`on` for a link of a family that reads the counts (:data:`READ_BY`), and
    for one of a trigger its line hands to the card's bearer, whose count every family
    that reads such a trigger takes (``impact.given_fires``)."""
    handed = _is_of_its_bearer(link) and getattr(link, "given_event", None) is not None
    return on(card, link, board) if handed or type(link).__name__ in READ_BY else link


def holds_its_offer(card: dict, link: object, board: Board) -> bool:
    """Whether the uses a number reads of ``link`` are those whose "you may" was taken,
    so what pays for them is paid as often (``paid.bought``)."""
    counted: Use | None = getattr(where_read(card, link, board), "own_use", None)
    return counted is not None and counted.holds and counted.accepted is not None


def counted_apart[V](
    card: dict, scored: Sequence[tuple[V, Any]], board: Board
) -> list[tuple[V, Any]]:
    """``scored``, the values of a card's links for their sum, each link with its line's
    own count on it (:func:`where_read`), by which the sum knows two counted lines."""
    return [(value, where_read(card, link, board)) for value, link in scored]


def held_lines(card: dict) -> frozenset[str]:
    """The lines of ``card``, as it is read (a way to cast it has not every line of the
    card), whose count takes the place of our reading."""
    if (entry := _entry(card)) is None:
        return frozenset()
    mine = {
        _line(entry["name"], tree.name, key)
        for tree in trees_for(dict(card))
        for unit, key in zip(tree.units, _keys(tree), strict=True)
        if key and is_logged(unit)
    }
    held = {n for n, one in entry["lines"].items() if _mark_of(one) == OWN}
    given = {
        _handed(n)
        for n, one in entry.get("handed", {}).items()
        if one["mark"] == OWN or _takes_are_counted(one)
    }
    return frozenset(mine & held | given)


def _handed(line: str) -> str:
    """The name of the count of what ``line`` hands on, beside that of its own uses."""
    return f"{line}|handed"


def held_where(
    card: dict, tree: ConceptTree, castings: Sequence[int | None]
) -> frozenset[str]:
    """Of :func:`held_lines`, those of the units of ``tree`` that no one casting has
    alone (``choices.unit_castings``: ``None``)."""
    both = {_named(card, tree, n) for n, one in enumerate(castings) if one is None}
    return held_lines(card) & (both | {_handed(line) for line in both})


def second_share(link: object, turn: int) -> float:
    """Of the uses on own turn ``turn`` of a line that asks whether it resolves for the
    second time that turn, the share that does: the line's own (:attr:`Use.second`: a
    deck that plays for the event has it come again), else what comes to the average
    deck beyond the first of a turn (``having.second_share``)."""
    counted: Use | None = getattr(link, "own_use", None)
    if counted is not None and counted.second is not None:
        return counted.second
    return having.second_share(cast("Any", link).second_of, turn)


def followed_up(card: dict, link: object, board: Board) -> float | None:
    """How often the trigger ``link``'s line sets up for the turn goes off, a use of the
    line (:attr:`Use.followed`): the holders' own share whoever sets the line off, since
    it is asked of the uses there are. Of a spell, whose own line the log gives no id,
    the share of its casts that the trigger it hands to a creature for that turn
    followed, listed only where it had its target (CR 603.3d): the file keeps it beside
    the casts. ``None`` where nobody counted it."""
    counted: Use | None = getattr(on(card, link, board), "own_use", None)
    if counted is not None:
        return counted.followed
    entry = _entry(card) if board.own_counts else None
    if entry is None or not getattr(link, "lent_waits", "") or not _enough(entry):
        return None
    return entry.get("followed")


def said(
    card: dict, link: object, board: Board, side: str = "", *, found: float = 1
) -> str:
    """The count a figure of ``link`` was read by, for a readout: its uses a copy, the
    copies and their sets, with its mark where it is no use of the line's own, and on
    the ``side`` yours what a sweep took there (:func:`swept_yours`); ``""`` where
    ``board`` or the link's family reads none. ``found``: of those uses, the share the
    number reads besides, where the line finds what it may aim at (a permanent made a
    creature, in place of none)."""
    swept = None
    if side == "yours" and type(link).__name__ == "DeathLink":
        swept = swept_yours(cast("DeathLink", link), board)
    of_yours = "" if swept is None else swept.word
    uses = _said_uses(card, link, board, found)
    return "; ".join(filter(None, (uses, of_yours)))


def _said_uses(card: dict, link: object, board: Board, found: float) -> str:
    """:func:`said` of the line's uses."""
    counted: Use | None = getattr(where_read(card, link, board), "own_use", None)
    entry = _entry(card)
    if counted is None or entry is None:
        return ""
    if counted.mark == REST:
        return f"at most {math.fsum(counted.uses):.2f} a copy: what its counts leave"
    if counted.mark == KIND:
        return UNFOUND
    times = math.fsum(counted.uses)
    taken = "" if counted.accepted is None else f", {counted.accepted:.2f} of it taken"
    if counted.average is not None or found < 1:
        average = counted.average or 1
        share = f"{average * found:.2f} of it"
        if counted.bounds:
            how = f"the least it is read at, {share} the most"
        else:
            times /= average
            how = f"read at {share}"
        asks = "the average deck's share of what the line asks for"
        taken = f", {how}: {asks}{taken}"
    if counted.accepted_from:
        taken += f" ({SHARE_FROM[counted.accepted_from]})"
    if counted.second is not None and getattr(link, "second_of", ""):
        taken += f", {counted.second:.2f} of it the second of its turn"
    if counted.followed is not None:
        for asks, what in (("its_hit", "hit"), ("waits", "spell")):
            if getattr(link, asks, False):
                taken += f", the {what} it waits for on {counted.followed:.2f} of it"
    if counted.taken_as_life is not None:
        taken += f", their life on {counted.taken_as_life:.2f} of it"
    if counted.given_as_permanent is not None:
        taken += f", a permanent on {counted.given_as_permanent:.2f}"
    if counted.size is not None:
        taken += f", {counted.size:.2f} each by the power of the creature that used it"
    if counted.met < 1:
        times /= counted.met or 1
        taken += f", what is read on {counted.met:.2f} of them"
    mark = "" if counted.word == OWN or counted.bounds else f" ({counted.word})"
    return (
        f"counted: {times:.2f} a copy{taken}, "
        f"{counted.copies:,} copies, "
        f"{' + '.join(entry['sets'])}{mark}"
    )


def unread(card: dict, link: object, board: Board) -> str:
    """The word that the count of ``link``'s line is read by nobody, ``""`` where it is
    or there is none: the key the link names its ability by stands for several of the
    card (``gates.unit_of``: all that a land pays its tap for), though the instruction
    it was read from is one's (``terms.place_of``)."""
    if not board.own_counts or type(link).__name__ not in READ_BY:
        return ""
    held = getattr(where_read(card, link, board), "own_use", None)
    if held is not None and held.mark == KIND:
        return UNFOUND
    place = str(getattr(link, "instruction", "")).split("|")
    if len(place) < 3 or gates.unit_of(card, link) is not None:
        return ""
    counted = use(card, f"{cast('Any', link).ability.partition('|')[0]}|{place[1]}")
    if counted is None or counted.mark == SILENT:
        return ""
    times = math.fsum(counted.uses)
    return f"LOW: counted {times:.2f} a copy, its count unread: several abilities' key"


def read_low(card: dict, link: object, board: Board, uses: float) -> str:
    """The word of a line that other cards set off, or that asks for a thing nobody
    counted, where the average deck's ``uses`` of it a game are fewer than its holders'
    own by a quarter or more (Bloodbriar: .51 permanents given up a copy, .14 read;
    Captain Howler, Sea Scourge: 1.15 cards discarded, .07); ``""`` else."""
    if not board.own_counts:
        return ""
    if (at := gates.unit_of(card, link)) is None or _is_of_its_bearer(link):
        return ""
    counted = use(card, f"{at[0].name}|{at[1]}")
    others = (PRINTED_ONLY, CEILING)
    if counted is None or counted.holds or counted.mark == SILENT:
        return ""
    if counted.set_off not in others:
        return ""
    share = _met_where_asked(card, link, board)
    times = math.fsum(counted.uses) * counted.taken * (1 if share is None else share)
    bar = table()["meta"].get("said_low", {}).get("at_most", 1)
    if not times or uses > times * bar:
        return ""
    return (
        f"LOW: counted {times:.2f} a copy in the decks that hold it, read at "
        f"{uses:.2f}, the average deck's"
    )


def is_capped(card: dict, link: object) -> bool:
    """Whether the count of ``link``'s line only bounds our reading, since nobody could
    count what it asks its player to have."""
    if (at := gates.unit_of(card, link)) is None or _is_of_its_bearer(link):
        return False
    counted = use(card, f"{at[0].name}|{at[1]}")
    return counted is not None and counted.mark == CEILING


def said_paid(card: dict, uses: Curve) -> str:
    """The count of a line that is paid for, ``uses`` by own turn, for a readout; ``""``
    where there is none."""
    entry = _entry(card)
    if entry is None or not any(uses):
        return ""
    return f"counted: {math.fsum(uses):.2f} a copy, {' + '.join(entry['sets'])}"


def once(first: dict, board: Board) -> Board:
    """``board``, on which ``first`` is read a second time (another way to cast it, its
    second cast, a token copy's lines): the counts of its lines are the whole copy's,
    and the first reading has taken them."""
    if not board.own_counts:
        return board
    return replace(board, read_before=board.read_before | held_lines(first))


def _of_its_mode(
    counted: Use | None, card: dict, line: str, link: object
) -> Use | None:
    """``counted``, or, of a line whose modes are taken one after another over its uses
    ("choose one that hasn't been chosen"), the uses that took ``link``'s mode, where
    the file says how many did (``modes``, by the printed order)."""
    option = getattr(link, "option", None)
    modes = _modes(card, line)
    if counted is None or not modes or option is None or not option.once:
        return counted
    return counted._replace(uses=tuple(n * modes[option.option] for n in counted.uses))


def _modes(card: dict, line: str) -> list[float] | None:
    """The share of the uses of ``line`` that took each of its modes, in printed order,
    ``None`` where nobody counted them."""
    return (_entry(card) or {}).get("lines", {}).get(line, {}).get("modes")


def modes_are_counted(link: object, card: dict, board: Board) -> bool:
    """Whether the uses of each mode of ``link``'s line are counted apart, so that the
    figure of each stands as it is beside the others'."""
    option = getattr(link, "option", None)
    if not board.own_counts or option is None or not option.once:
        return False
    at = gates.unit_of(card, link)
    return at is not None and bool(_modes(card, _named(card, *at)))


def on[L](card: dict, link: L, board: Board) -> L:
    """``link``, after ``gates.on`` and ``fed.on``, with its line's own count on it
    (``own_use``) where ``board`` reads own counts and the line has one. Of a line the
    card itself sets off, what the count holds is lifted: the condition of the line
    (CR 603.4, 602.5), the gates that answer it and the row its event is counted in.
    What is asked only as it resolves stays (CR 608.2c), and so do a use's size and
    price. A line whose count an earlier reading of the copy took is used no more
    (:func:`once`)."""
    if (
        not board.own_counts
        # (what is still asked of it was read before its condition was lifted)
        or getattr(link, "own_use", None) is not None
        or (at := gates.unit_of(card, link)) is None
    ):
        return link
    # asked before the size lifts it: what the line's uses are taken at the share of
    share_met = _met_where_asked(card, link, board)
    link = _held_by_its_size(card, link, board)
    tree, index = at
    line = _named(card, tree, index)
    if (
        _another_objects(link) and not _comes_with_the_token(tree.units[index], link)
    ) or _given_to_itself(tree.units[index], link):
        counted, line = _handed_use(card, link), _handed(line)
        if counted is None and (own := _its_own_line_handed(card, tree, index)):
            return replace(cast("Any", link), own_use=own)
    else:
        counted = _of_its_mode(use(card, f"{tree.name}|{index}"), card, line, link)
        if counted is None and _is_plain(link):
            counted = _comings(card, tree, index, board)
    if counted is None or counted.mark == SILENT:
        from mtg_utils._analysis.links.shares import beside_the_counted

        return beside_the_counted(card, link, tree, index, board)
    if chapter_number(tree.units[index].node) and _waited_for(tree.units[index], link):
        # the chapter and what it sets up stand under one line of the log, and nobody
        # counted the copies that reach a later chapter: read by its kind
        return link
    counted = _of_its_event(counted, card, tree, index, link)
    if counted.mark == PRINTED_ONLY and _is_below_its_feeders(
        counted, card, tree, index
    ):
        counted = counted._replace(mark=AT_LEAST)
    if counted.mark == OWN and _is_below_its_own_end(counted, card, tree, index):
        counted = counted._replace(mark=AT_LEAST)
    if counted.accepted is not None and _where_refused(link):
        counted = counted._replace(accepted=1 - counted.accepted)
    if (
        counted.holds
        and counted.accepted is None
        and (_is_a_loss_offered(link) or _follows_a_loss_offered(link, counted))
    ):
        counted = counted._replace(mark=CEILING)
    if (share := _of_one_player(link, board)) < 1:
        counted = counted._replace(uses=tuple(n * share for n in counted.uses))
    if share_met is not None:
        # "then if your life total is ...": so many of the line's uses do it
        uses = tuple(n * share_met for n in counted.uses)
        counted = counted._replace(uses=uses, met=share_met)
    if counted.holds and _comes_once(tree.units[index], link):
        counted = _at_most_once(counted, card)
    held = replace(cast("Any", link), own_use=counted)
    if not counted.holds:
        if counted.accepted is not None and _is_the_offers_own(link):
            left = tuple(one for one in held.unpriced if one != _A_CONDITION)
            held = replace(held, conditional=False, condition="", unpriced=left)
        asked = gates.asks_before_its_use(held, card)
        return replace(held, own_use=counted._replace(asked=asked))
    if board.read_before and line in board.read_before:
        held = replace(held, own_use=counted._replace(uses=()))
    return gates.held_by_its_count(held, card)


def _is_below_its_feeders(
    counted: Use, card: dict, tree: ConceptTree, index: int
) -> bool:
    """Whether a line that others set off was logged less often than the log's own
    count of what the card's OTHER lines bring of its event ("Whenever you sacrifice
    another creature" beside an ability that asks for one): the log lists it short, and
    its count is no cap (:data:`AT_LEAST`)."""
    from mtg_utils._analysis.links import fed

    brought = fed.logged_feeds(card, tree, tree.units[index])
    return brought > math.fsum(counted.uses) * counted.taken


def _is_below_its_own_end(
    counted: Use, card: dict, tree: ConceptTree, index: int
) -> bool:
    """Whether the trigger on its own leaving of a card that gives itself up as a price
    of its own was logged less often than the log's own count of its stay shows it gone
    ("{X}, {T}, Sacrifice this artifact: ..." beside "When this artifact is put into a
    graveyard from the battlefield, draw a card"): the log lists it short."""
    entry, still = _entry(card), still_out(card)
    if (
        tree.units[index].trigger_event not in SELF_LEAVE_EVENTS
        or entry is None
        or still is None
        or not any(_gives_itself_up(unit) for unit in tree.units)
    ):
        return False
    return math.fsum(counted.uses) < math.fsum(_casts(entry)) * (1 - still)


def _gives_itself_up(unit: AbilityUnit) -> bool:
    """Whether the activation cost of ``unit`` sacrifices the card itself."""
    return ability_cost(getattr(unit.node, "cost", None)).spends_itself


#: The count-once word of a line that waits for something (``legacy.A_CONDITION``).
_A_CONDITION = "a condition"


def _is_the_offers_own(link: object) -> bool:
    """Whether what ``link`` waits for is the offer of its own line, taken ("you may
    discard a card. When you do, put a +1/+1 counter on target attacking creature", CR
    603.12): with the takes counted it is no condition any more, and comes as often as
    what is paid for it (Inti, Seneschal of the Sun)."""
    asked = getattr(link, "condition", "")
    triggered = str(getattr(link, "delivery", "")).startswith("triggered:")
    offers = asked in gates.PAID_THEN and hasattr(link, "unpriced")
    return triggered and offers and bool(getattr(link, "conditional", False))


def _its_own_line_handed(card: dict, tree: ConceptTree, index: int) -> Use | None:
    """The count of the card's own printed line where all that the unit hands to another
    creature is that very line (backup, CR 702.165a: "it gains the following abilities
    until end of turn"): the log names both by one ability, so the count holds the uses
    the other creature makes of it. ``None`` for any other line handed on, where the
    count is of the card's own events (its attacks), and where a use is worth its
    creature's size ("damage equal to its power") and the count has not the size of the
    uses it holds (:attr:`Use.size`)."""
    held: Use | None = None
    for _kind, body in iter_nested_granted_bodies(tree.units[index].node):
        for at, unit in enumerate(tree.units):
            if at != index and _what_it_says(body) == _what_it_says(unit.node):
                held = use(card, f"{tree.name}|{at}")
                break
        else:
            return None
        if held is None or not held.holds or held.listed != 1:
            return None
        if held.size is None and _asks_its_bearers_size(body):
            return None
    return held._replace(uses=(), in_the_printed=True) if held else None


def _asks_its_bearers_size(ability: object) -> bool:
    """Whether what an ability does counts the power or toughness of the permanent that
    has it (phase's ``Power`` of the ``Source``)."""
    return any(
        tag_of(node) in ("Power", "Toughness")
        and tag_of(getattr(node, "scope", None)) == "Source"
        for node in iter_typed_nodes(ability)
    )


def _what_it_says(node: object) -> list[object]:
    """What an ability waits for, costs and does, for a printed line and one handed on
    (phase types the two by different nodes)."""
    fields = ("mode", "execute", "effect", "cost", "sub_ability")
    held = [getattr(node, name, None) for name in fields]
    return [None if one is MISSING else one for one in held]


def _is_plain(link: object) -> bool:
    """Whether a line's uses hang on nothing but its event."""
    one = cast("Any", link)
    return not (
        getattr(one, "conditional", False)
        or getattr(one, "waits_for", ())
        or getattr(one, "optional", False)
    )


def _comings(card: dict, tree: ConceptTree, index: int, board: Board) -> Use | None:
    """How often a card that puts itself back from the graveyard sets off its own "when
    this creature enters", where the file holds no count of that line: its casts, and
    its returns as the arrivals number reads them, each a new object (CR 400.7).
    ``None`` for any other line and any other card."""
    from mtg_utils._analysis.links import arriving_bodies

    casts = _came_with_its_text(card)
    if not casts or not is_self_enters_trigger(tree.units[index]):
        return None
    came = list(casts)
    for turn, count in arriving_bodies.came_back(card, board):
        came += [0.0] * (turn - len(came))
        came[turn - 1] += count
    if sum(came) == sum(casts):
        return None
    entry = cast("Mapping[str, Any]", _entry(card))
    return Use(tuple(came), entry["copies"], OWN, unit=f"{tree.name}|{index}")


def _of_one_player(link: object, board: Board) -> float:
    """The share of a line's uses that is one player's: a trigger at a step of every
    turn that does its thing to the player whose turn it is ("at the beginning of each
    player's end step, that player draws a card") is counted on every turn, and each
    player has one of a round."""
    one = cast("Any", link)
    whose_turn = (getattr(one, "turns", ""), getattr(one, "whose", ""))
    if whose_turn != ("each", "each") or getattr(one, "per_player", False):
        return 1.0
    return 1 / (1 + board.opponents)


#: phase's word on a modal whose modes are each chosen once.
_EACH_MODE_ONCE = "NoRepeatThisGame"


def _comes_once(unit: AbilityUnit, link: object) -> bool:
    """Whether what ``link`` reads comes once from a copy whose line is used again: a
    mode of "choose one that hasn't been chosen" (what stands beside the modes comes
    with every one), what a trigger gives for the card itself ("you may sacrifice
    it. If you do, ..."), what comes behind the card's own end in the line's chain,
    the one card Hideaway exiles (CR 702.75a), and what an ability that turns its
    card over makes as it does (CR 701.27a: each earlier use only laid a counter)."""
    if getattr(link, "verb", "") == "HideawayConceal":
        return True
    root = cast("Any", unit.node)
    if unit.kind == "Activated" and not getattr(link, "repeatable", True):
        from mtg_utils._analysis.links.mana import transforms_itself

        if transforms_itself(root):
            return True
    after = after_its_own_end(root)
    if after and any(gates.does(link, part) for part in after):
        return True
    modal = getattr(getattr(root, "execute", None) or root, "modal", None)
    if any(tag_of(c) == _EACH_MODE_ONCE for c in list_field(modal, "constraints")):
        return getattr(link, "option", None) is not None
    return (
        unit.origin == "trigger"
        and not getattr(link, "repeatable", True)
        and removes_its_card(unit) is False
    )


def _at_most_once(counted: Use, card: dict) -> Use:
    """``counted`` with no more uses taken than the copy was cast, on its own turns."""
    casts = math.fsum(_casts(_entry(card)))
    uses = math.fsum(counted.uses) * counted.taken
    if not casts or uses <= casts:
        return counted
    return counted._replace(uses=tuple(n * casts / uses for n in counted.uses))


def _where_refused(link: object) -> bool:
    """Whether what ``link`` reads comes where the offer of its line is not taken ("you
    may sacrifice an artifact. If you don't, tap this creature")."""
    return str(getattr(link, "condition", "")).startswith("Not(EffectOutcome")


def _is_a_loss_offered(link: object) -> bool:
    """Whether what ``link`` reads is a permanent of its player's own that a trigger
    lets them give up or keep ("you may sacrifice it", "sacrifice ~ unless you pay
    {E}"): the count is of the offers, so it says no more than how often one can be
    taken. What comes back is no loss."""
    one = cast("Any", link)
    return (
        getattr(one, "avoidable", False)
        and one.role == "effect"
        and one.whose in ("self", "yours")
        and not (one.back or one.returns)
    )


def _follows_a_loss_offered(link: object, counted: Use) -> bool:
    """Whether what ``link`` reads comes only of a creature given up as its trigger
    resolves ("you may sacrifice a creature. If you do, you may put a creature card …
    onto the battlefield"), on a line that was a ceiling for what else it asks: the
    count is of the offers, and the price and what it buys stand at one number of uses
    (G793)."""
    triggered = str(getattr(link, "delivery", "")).startswith("triggered:")
    given_up = triggered and getattr(link, "sacrifices", 0) > 0
    return counted.set_off == CEILING and given_up


def _another_objects(link: object) -> bool:
    """Whether what ``link`` reads is an ability its line hands to another object ("a
    1/1 Devil with 'when this token dies, it deals 1 damage to any target'"; a Wicked
    Role): the count is of the handing out, the ability's own uses are another event,
    counted for the creature the card is on alone (:func:`_handed_use`). A Food is no
    such: its number holds the share that is eaten."""
    given = str(getattr(link, "delivery", ""))
    eaten = given == "granted:token:activated"
    return given.startswith("granted:") and not (
        eaten and getattr(link, "verb", "") in LIFE_TOKENS
    )


def _comes_with_the_token(unit: AbilityUnit, link: object) -> bool:
    """Whether ``link`` reads the trigger on its own arrival that the one token the line
    of ``unit`` makes has ("When this token enters, it deals 3 damage to any target"):
    it goes off as often as the line makes one (CR 603.6a)."""
    bodies = [body for _kind, body in iter_nested_granted_bodies(unit.node)]
    return (
        _is_of_its_bearer(link)
        or str(getattr(link, "delivery", "")).startswith("granted:token")
    ) and (
        len(bodies) == 1
        and any(tag_of(c.node) == "Token" for c in unit.effects)
        and trigger_def_event(bodies[0]) == "enters"
        and tag_of(getattr(bodies[0], "valid_card", None)) == "SelfRef"
    )


def _given_to_itself(unit: AbilityUnit, link: object) -> bool:
    """Whether ``link`` reads the trigger on its own death that the line of ``unit``
    gives the card ("this creature gains 'when this creature leaves the battlefield,
    ...'"): the count is of the giving, a spell cast; the card's death comes later. Not
    where the line is a death trigger itself (Reef Worm's, whose token has another)."""
    if not getattr(link, "own_death", False) or unit.trigger_event in SELF_LEAVE_EVENTS:
        return False
    return any(
        trigger_def_event(body) in SELF_LEAVE_EVENTS
        for _kind, body in iter_nested_granted_bodies(unit.node)
    )


def _named(card: dict, tree: ConceptTree, index: int) -> str:
    """The name in the file of the line that holds a unit of ``card``."""
    entry = _entry(card)
    name = "" if entry is None else entry["name"]
    return _line(name, tree.name, _keys(tree)[index])


def was_read_before(card: dict, link: object, board: Board) -> bool:
    """Whether the count of ``link``'s line was read on another way to cast ``card``
    (``Board.read_before``): it holds what this way brings, whose own reading is 0."""
    if not board.read_before or _another_objects(link):
        return False
    at = gates.unit_of(card, link)
    return at is not None and _named(card, *at) in board.read_before


#: The zero answer of a line handed to another creature that is the card's own printed
#: one: the log names both by one ability (:func:`_its_own_line_handed`).
IN_THE_PRINTED_LINE = "the count of its printed line holds the other creature's uses"


def in_the_printed_line(card: dict, link: object, board: Board) -> bool:
    """Whether ``link``'s line was handed on, its uses in the printed line's count."""
    counted: Use | None = getattr(on(card, link, board), "own_use", None)
    return counted is not None and counted.in_the_printed


#: What a number notes as the input of uses that are the line's own count.
COUNTED_USES = "own_counts"


def told(
    link: object, note: Callable[[str], None] | None
) -> Callable[[str], None] | None:
    """``note`` for a number's own reading of ``link``'s uses: nothing where the line's
    count takes their place, which is noted instead (:data:`COUNTED_USES`)."""
    counted: Use | None = getattr(link, "own_use", None)
    if note is None or counted is None or not counted.holds:
        return note
    note(COUNTED_USES)
    return None


def aimed(card: dict, link: object, zone: str = "") -> bool:
    """Whether the count of ``link``'s line holds that a target was there: an ability
    that must choose one and cannot leaves the stack unlogged, or cannot be begun (CR
    603.3d; 602.2b with 601.2c); one of "up to one target" is logged without any, so
    there the chance stays the number's. The line names a target object: a player is
    always there, and a choice made as it resolves is logged without one. The target of
    a "when you do" is chosen after the use was logged (CR 603.12: "amass Orcs 2. When
    you do, ... target creature"), so it was there only where the offers taken are
    counted. ``zone``: the target asked for is in that zone."""
    counted: Use | None = getattr(link, "own_use", None)
    if counted is None or counted.mark in (REST, KIND):
        return False
    at = gates.unit_of(card, link)
    if at is None:
        return False
    unit = at[0].units[at[1]]
    if any(effect_targets_optional(unit.node, one.node) for one in unit.effects):
        return False
    return _names_a_target(unit, zone, later=counted.accepted is not None)


#: The target tags of an object the trigger's own event names, and of "any target".
_THE_EVENTS = frozenset({"EventTarget", "TriggeringSource"})
_ANY_TARGET = "Any"
#: The routes of damage to a planeswalker or a battle, one of the things its ability can
#: be aimed at.
_NOT_THE_ONE = frozenset({"loyalty", "defense"})


def had_its_object(card: dict, link: object) -> bool:
    """Whether a use of a removal ``link`` with its line's count on it had what it
    takes: the permanent it is paid with (CR 602.2b), the object its trigger's event
    names ("deals damage to a Goblin: destroy that creature"), the target it must
    choose (:func:`aimed`). Not where the use may have been for something else: one
    option of a choice, and "any target", which a player answers too (CR 115.4)."""
    one = cast("Any", link)
    if one.role == "cost":
        return True
    at = gates.unit_of(card, link)
    if at is None or one.option is not None or one.route in _NOT_THE_ONE:
        return False
    unit = at[0].units[at[1]]
    aims = {
        tag_of(getattr(it.node, "target", None))
        for it in unit.effects
        if gates.does(link, it.node)
    }
    if aims and aims <= _THE_EVENTS:
        return True
    return one.targeted and _ANY_TARGET not in aims and aimed(card, link)


def _names_a_target(unit: AbilityUnit, zone: str, *, later: bool = True) -> bool:
    """Whether an effect of ``unit`` targets an object (CR 115.1), in ``zone``;
    ``later``: the target of a "when you do" too, and what the clause does next to "that
    creature"."""
    passed = False
    for one in unit.effects:
        node = one.node
        if not effect_targets(unit.node, node, unit):
            continue
        when = effect_wrapper_field(unit.node, node, "condition")
        again = passed and tag_of(getattr(node, "target", None)) == "ParentTarget"
        if not later and (tag_of(when) == "WhenYouDo" or again):
            passed = True
            continue
        if tag_of(getattr(node, "target", None)) in _NO_OBJECT:
            continue
        if not zone or zone in _zones(node):
            return True
    return False


def _zones(node: TypedMirrorNode) -> tuple[str | None, ...]:
    """The zones an effect says its object is taken from."""
    return (change_zone_dirs(node)[0], *filter_named_zones(effect_filter(node)))


def return_was_there(card: dict, link: object) -> bool:
    """Whether the count of ``link``'s line, one that takes a card out of a graveyard,
    holds that the card was there: the line names it as a target (:func:`aimed`); or
    a price is paid for a return that names none, which nobody pays for an empty
    graveyard (G770 (4), G791 (3)). Never where the ability mills first: its use is
    logged before the card has to be there; nor for one of an ability's modes, which is
    logged for another mode where this one has no target (CR 700.2b)."""
    counted: Use | None = getattr(link, "own_use", None)
    seen = cast("Any", link)
    if counted is None or not counted.holds or seen.mills_first:
        return False
    if _is_one_of_its_modes(seen.option):
        return False
    if aimed(card, link, "Graveyard"):
        return True
    at = gates.unit_of(card, link)
    if at is None or seen.branch or seen.delivery not in _PAID_FOR:
        return False
    return not _names_a_target(at[0].units[at[1]], "Graveyard")


def search_found(link: object) -> bool:
    """Whether the count of ``link``'s line, one that searches a library (CR 701.23a),
    holds that it found its card: a price is paid on each use, which nobody pays to find
    nothing (as :func:`return_was_there`). A search that comes free is made anyway."""
    counted: Use | None = getattr(link, "own_use", None)
    if counted is None or not counted.holds:
        return False
    return cast("Any", link).delivery in _PAID_FOR


def by_turn[L](card: dict, link: L, board: Board) -> tuple[L, Callable[[int], float]]:
    """``gates.by_turn`` of a link with its line's own count on it (:func:`on`): the
    chance a turn of what the count does not hold, 1 where it holds all."""
    return gates.by_turn(on(card, link, board), card, board)


def left_of(
    link: object, holds_on: Callable[[int], float]
) -> Callable[[int], float] | None:
    """:func:`level`'s ``met`` for a number that takes ``holds_on`` (:func:`by_turn`)
    off its uses afterwards: that chance where it is of the line's own condition."""
    counted: Use | None = getattr(link, "own_use", None)
    return holds_on if counted is not None and counted.asked else None


def at_its_rate[L](once: object, again: L) -> L:
    """``again``, ``once`` read repeating at its own rate (``impact.repeat_reading``):
    a condition that was a word on ``once`` is a chance taken off ``again``'s uses, so
    a ceiling holds after it (``Use.asked``)."""
    counted: Use | None = getattr(again, "own_use", None)
    if (
        counted is None
        or counted.holds
        or getattr(once, "conditional", False)
        or not getattr(again, "conditional", False)
    ):
        return again
    return replace(cast("Any", again), own_use=counted._replace(asked=True))


def level(
    link: object, profile: Profile, met: Callable[[int], float] | None = None
) -> Profile:
    """``profile``, a number's uses of ``link`` by own turn, at the line's own count
    (:func:`on`): the count in its place for a line the card sets off, each use in the
    share its offer was taken; for a line that asks what else there is, or that other
    cards set off, no more than the count, and no less where its holders have less of
    what it asks for than anyone (:attr:`Use.bounds`); for one the log lists short
    (:data:`AT_LEAST`) no less where the card sets it off itself, and as it was where it
    does not.
    ``met``: the share of a turn's uses the number still takes off after this for what
    the count holds (the line's own condition: ``Use.asked``)."""
    counted: Use | None = getattr(link, "own_use", None)
    if counted is None:
        return profile
    own = tuple(
        (turn, count * counted.taken)
        for turn, count in enumerate(counted.uses, start=1)
        if count
    )
    if counted.holds:
        return own
    if counted.met < 1:
        profile = tuple((turn, n * counted.met) for turn, n in profile)
    stands = profile
    ours, held = _used(stands, met), _used(own, None)
    most = held * counted.ceiling_times
    if counted.mark != AT_LEAST and ours > most:
        return tuple((turn, n * most / ours) for turn, n in profile)
    if not counted.lifts or ours >= held:
        return profile
    if counted.bounds or not ours:  # the count itself, or nothing of ours to raise
        stands, ours = own, _used(own, met)
    return tuple((turn, n * held / ours) for turn, n in stands) if ours else profile


def no_fewer(profile: Profile, least: Profile) -> Profile:
    """``profile``, a line's uses by own turn, raised to ``least`` in all where it
    holds fewer (its own shape kept; ``least`` itself where it holds none)."""
    ours, held = _used(profile, None), _used(least, None)
    if ours >= held:
        return profile
    return tuple((turn, n * held / ours) for turn, n in profile) if ours else least


def at_most(link: object, profile: Profile) -> Profile:
    """``profile``, some of a line's uses alone (those on the turn its card came),
    brought down to the line's own count of them all."""
    counted: Use | None = getattr(link, "own_use", None)
    if counted is None or not counted.holds:
        return profile
    ours, most = _used(profile, None), math.fsum(counted.uses) * counted.taken
    if ours <= most:
        return profile
    return tuple((turn, n * most / ours) for turn, n in profile)


def before_its_gates[L](link: L) -> L:
    """``link`` as a number reads its own uses before :func:`level` lays the line's
    count on them: without its gates where that count may stand in their place though it
    only bounds them (``Use.bounds``), since it is of every use, whatever was met.
    :func:`at_its_gates` asks them of what is read."""
    counted: Use | None = getattr(link, "own_use", None)
    if counted is None or counted.holds or not counted.bounds:
        return link
    asked = {n: () for n in ("waits_for", "beside_cast") if getattr(link, n, ())}
    return replace(cast("Any", link), **asked) if asked else link


def at_its_gates(link: object, profile: Profile, card: dict, board: Board) -> Profile:
    """THE ONE PLACE a count is asked what it does not hold: :func:`level`'s ``profile``
    for a number that has the link's gates in its own uses (``gates.gated``), or reads
    no uses of its own beside a count that holds. A count in their place holds neither
    what is asked as the ability resolves (CR 608.2c) nor how large a line that counts
    its own uses has grown, so both are read on the count's turns, once."""
    from mtg_utils._analysis.links.impact import printed_value, stays_as

    counted: Use | None = getattr(link, "own_use", None)
    if counted is None or not (counted.holds or counted.bounds):
        return profile
    value, stays = printed_value(card), stays_as(card)
    return gates.cut(link, profile, value, board, stays, once=False)


def _used(profile: Profile, met: Callable[[int], float] | None) -> float:
    """All uses of ``profile``, each in the share ``met`` leaves of its turn's."""
    return math.fsum(n * (1 if met is None else met(turn)) for turn, n in profile)
