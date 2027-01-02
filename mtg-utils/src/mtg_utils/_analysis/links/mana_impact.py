"""The mana number: the extra mana a card is expected to give its controller.

Over a game, that is. A mana link (``links.mana``) says how a card's text makes
mana or a land available. This turns a link's facts into a count, the sister
of the removal number (``links.impact``) and built on its machinery: a
:class:`~links.impact.Board` for what a game looks like (how long it lasts,
``Board.reaches``; how long a permanent stays, ``survives_creature`` /
``survives_other`` through :func:`~links.impact.turn_weights`; how often a
creature attacks; the supplies a cost spends), :func:`~links.impact.cast_by`
for a one-shot.

"Extra" is beyond the land drops: one land played a turn (CR 305.2) is every
deck's, so a land's own mana counts only what it adds past one a turn, and an
extra land play (CR 305.2, 505.6b) counts the lands it lets onto the battlefield.
Every card is taken as drawn and cast on the first turn it can be. By kind:

* a ritual or another use that adds mana: its ``net`` mana (what it adds less
  what a use asks: a ritual's own cost, an activation's mana), each use;
* a repeatable source (a rock, a dork): that each of your turns it is out and
  can be used — a creature's {T} ability waits a turn (CR 302.6), and so does an
  ability that asks mana the cast turn already spent;
* a land put onto the battlefield: one mana for each of your turns from then
  on, a turn later if it enters tapped, over the measured stay of a land
  (``Board.survives_land``), less any land the same use gives up;
* an extra land play, or a land put from your hand: a land put onto the
  battlefield, on the share of your turns a spare land is in hand
  (``Board.spare_land``, measured for limited), each for
  :data:`EXTRA_LAND_TURNS` turns: it is the next land drop played early;
* a mana token: its mana once a token where it spends itself (a Treasure, CR
  111.10a), else its mana each of your turns from the next (a Powerstone, CR
  111.10h; it is made tapped); a token maker that repeats makes them each time;
* a counted amount: the creatures you control where it counts them
  (``Board.your_creatures``); any other count is :data:`UNCOUNTED` and counts
  once.

Only what the card's controller gets counts (``whose`` ``yours``, or ``each``,
you among them); mana restricted to some spells (``restricted``) or lasting
only until end of combat (firebending, ``lasts``) counts here, and the link
carries the facts so the ramp row can apply Dan's conditions (net mana,
main-phase mana, lands in the land row) itself.

The conservative rule (Dan's decision, 2026-11-29) as the removal number reads
it: a link counts every turn only where its ``unpriced`` is empty (the death
family's whitelist: ``deaths.ability_blockers``, ``delivery_blockers``) and the
board reads what its trigger watches; anything else counts once, in the share of
games that reach its turn. Nothing here is wired into ``roles.is_ramp``, the
template rows or the tuner.
"""

from __future__ import annotations

import functools
import math
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, replace
from typing import TYPE_CHECKING, Any, NamedTuple

from mtg_utils._analysis.costs import X_COST_VALUE
from mtg_utils._analysis.links import (
    at_once,
    fed,
    gates,
    having,
    how_often,
    land_uses,
    own_casts,
    own_counts,
    shares,
    turn_events,
)
from mtg_utils._analysis.links import card_kinds as ck
from mtg_utils._analysis.links import quick_pass as qp
from mtg_utils._analysis.links.choices import own_choice
from mtg_utils._analysis.links.deaths import EXERTED, ability_key
from mtg_utils._analysis.links.how_many import BASIC_TYPES, board_counts, levels_of
from mtg_utils._analysis.links.impact import (
    LIMITED,
    Arrival,
    Board,
    Stays,
    arms_held,
    arrival_class,
    arrival_profiles,
    as_it_ends,
    at_chapter,
    cast_by,
    from_turn,
    is_split,
    land_lead_input,
    leave_turns,
    on_its_leaving,
    outcomes_chance,
    outcomes_weighed,
    paced,
    printed_value,
    refill_of,
    repeat_reading,
    returns_input,
    sick_wait,
    stays_as,
    sum_by_ability,
    transformed_once,
    turn_weights,
    upgrade_worths,
    use_turns,
    vehicle_crew_input,
    wait_routes,
)
from mtg_utils._analysis.links.impact import WEIGHED as REMOVAL_WEIGHED
from mtg_utils._analysis.links.labels import makes_mana
from mtg_utils._analysis.links.mana import (
    BARE,
    COLOURS_OUT,
    KEPT,
    NO_PRICE_WORDS,
    OWN_ENTRY,
    SHOCK_WORD,
    TAPPED_ENTRY,
    UNTAPS_WORD,
    WAITS_WORD,
    YOUR_BURIED_LANDS,
    ManaLink,
    card_land_costs,
    card_mana_links,
    counts_as_yours,
    mana_arms_read,
)
from mtg_utils._card_ir.crosswalk import tag_of
from mtg_utils._card_ir.crosswalk.core import _iter_typed_nodes
from mtg_utils._card_ir.crosswalk.reads import (
    ITS_END,
    filter_controller,
    filter_core_types,
    filter_predicates,
    filter_subtypes,
    life_to_enter_untapped,
    list_field,
)
from mtg_utils._card_ir.trees import trees_for
from mtg_utils.card_classify import (
    ALWAYS,
    as_played_row,
    shown_types,
    tapped_entries,
    tapped_land_price,
    untapped_key,
    untapped_on,
    untapped_status,
)

if TYPE_CHECKING:
    from mtg_utils._analysis.links.draws import DrawLink
    from mtg_utils._analysis.links.life import LifeLink

#: The mana of ``m`` extra on your own turn ``t`` that had a use (``mana_use``'s
#: reading of the measured share, ADR-0070's amendment "mana that had a use: rocks,
#: mana creatures and lands put onto the battlefield"): a hook the readings below
#: take in place of counting every mana made. ``None`` everywhere is
#: :func:`mana_made`'s own path, unchanged.
UseShare = Callable[[int, float], float]

#: The mana tokens that spend themselves (a Treasure, Gold) made on each of your
#: own turns, ``(turn, mana)`` per game, read as a stock held from turn to turn:
#: the mana of them that had a use (``mana_use``'s reading of the design's 2.4,
#: ADR-0070's amendment "mana that had a use: tokens and rituals"). ``None``
#: everywhere is :func:`mana_made`'s own path, unchanged.
HeldShare = Callable[[Sequence[tuple[int, float]]], float]

#: Stated, not measured: the amount taken for a count the board does not
#: carry (another player's permanents — Dockside Extortionist; a creature type
#: — Elvish Archdruid; counters; a multiplier — Nyxbloom Ancient). Such a link
#: is made at every use all the same: how much is no word on how often.
UNCOUNTED = 1.0

#: What a land's own mana replaces: the one mana a turn its land drop gives
#: (CR 305.2: "A player can normally play one land during their turn").
LAND_DROP = 1.0

#: Stated (Dan's decision, 2026-11-30: "gain lasts 2 turns"): an extra land
#: play, or a land put from your hand, plays a land early that would have been
#: played as a later land drop, so its gain is one mana for this many of your
#: turns, the time until the land would have been played anyway.
EXTRA_LAND_TURNS = 2

#: Stated (Dan's decision, 2026-11-30: "Half the arriving creatures"): the
#: share of the creatures that arrive a sacrifice for mana is fed (spare
#: bodies, not every creature you make).
SACRIFICE_SHARE = 0.5

#: Stated (Dan's decision, 2026-11-30: "half your creatures for a tribe"): a
#: count of the creatures of one creature type you control (or on the
#: battlefield) is this share of your creatures, since a deck that runs the
#: card is built on the type. Where a file counts the type (limited) the count
#: stands instead (:func:`_of_a_type`).
TRIBE_SHARE = 0.5


#: The kinds of exclusive outcome (``outcomes.Branch.kind``) the mana number
#: weighs by the shared weighing, as the removal number does
#: (``impact.WEIGHED``): each arm at its chance (:func:`link_mana`), the arms
#: of one group added (``impact.outcomes_weighed``), never the best of them.
#: A die's results table (either/or outcomes' S4), an "otherwise" (S5), a
#: vote (S6), a coin flip (S7: one half), an "instead" and an "if you don't"
#: (S8, where every arm holds its link: ``impact.unread_arms``; a payment
#: another player may make read at its own value, ``opponent_pays``). Not
#: a mode chosen at random: the one such mana link (Typhoid Mary, Fractured)
#: has a "you choose one instead" phase drops, which the weighing would read
#: as never met.
WEIGHED: frozenset[str] = REMOVAL_WEIGHED - {"random"}


def counted_links(
    card: dict, *, accepts: Callable[[ManaLink], bool] | None = None
) -> list[ManaLink]:
    """The card's links the number counts: in the mana family's label
    (``labels.makes_mana``), or a land's own tapped entry (``mana.TAPPED_ENTRY``,
    :func:`tapped_entry_price`), and its controller's own (``mana.YOURS``); with
    ``accepts``, only links it admits (a row's conditions: ``net``,
    ``lasts``, ``land_source``)."""
    counted = [
        link
        for link in card_mana_links(card)
        if (makes_mana(link) or link.kind == TAPPED_ENTRY) and counts_as_yours(link)
    ]
    return [
        link
        for link in arms_held(counted, mana_arms_read(card))
        if accepts is None or accepts(link)
    ]


#: The deliveries of an activated ability: its controller chooses whether to
#: activate it (CR 117.1b: "A player may activate an activated ability any
#: time they have priority").
ACTIVATIONS: frozenset[str] = frozenset({"activated", "loyalty", "granted:activated"})


def chooses(link: ManaLink) -> bool:
    """Whether a use of ``link`` is its controller's choice: an activated
    ability (:data:`ACTIVATIONS`), a trigger they may decline
    (``ManaLink.optional``) or a mode of a spell, taken over another only where it
    gains (Jeska's Will: "Add {R} for each card in target opponent's hand"). A
    player does not make a use that loses mana, so such a use is worth no less on
    any turn than declining it leaves
    (:func:`_declined`: nothing, or a land's other use of its tap; the
    owner's ruling G12 of 2026-12-02: a free choice reads the outcome best
    for the thing counted); a use they do not choose (a mandatory trigger, a
    spell's own cost) keeps its sign."""
    mode = link.delivery == "spell" and own_choice(link.option) is not None
    return mode or link.delivery in ACTIVATIONS or link.optional


def _stays(card: dict, link: ManaLink | None = None) -> Stays:
    """How long the card stays once it is out, on its kind's own measured
    curve (Dan's decision, 2026-11-30: "Each kind's own measured curve"): a
    land on the land curve (``Board.survives_land``); a mana rock (a link that
    adds mana, on a noncreature permanent that is no land, Aura or
    planeswalker) on the rock curve and a mana creature on the mana-creature
    curve (``survives_rock`` / ``survives_mana_creature``); anything else as
    ``impact.stays_as`` reads it (an Aura that adds mana to a land — Wild
    Growth — and a Treasure maker on the general noncreature curve)."""
    if link is not None and link.kind == "mana":
        return stay_of_a_source(card)
    front = str(card.get("type_line") or "").partition("//")[0].partition("—")[0]
    return "land" if "Land" in front else stays_as(card)


def stay_of_a_source(card: dict) -> Stays:
    """:func:`_stays` of a card one of whose own lines adds mana."""
    front = str(card.get("type_line") or "").partition("//")[0].partition("—")[0]
    if "Land" in front:
        return "land"
    if "Creature" in front:
        return "mana_creature"
    aura = "Aura" in str(card.get("type_line") or "").partition("//")[0]
    if (
        not aura
        and "Planeswalker" not in front
        and ("Artifact" in front or "Enchantment" in front)
    ):
        return "rock"
    return stays_as(card)


def activation_mana(link: ManaLink) -> float:
    """The mana an activated use asks (an X at ``costs.X_COST_VALUE``); 0 for
    a spell, a trigger or a static."""
    if link.delivery not in ("activated", "loyalty"):
        return 0.0
    return float(link.mana_in or 0) + link.x * (X_COST_VALUE - 1)


def _asked(link: ManaLink, card: dict, board: Board) -> float:
    """The mana a use of ``link`` asks past the card's own cost: an activation's, or
    what the copy of a prepared spell is cast for (``faces.copy_mana``)."""
    from mtg_utils._analysis.links import faces

    copy = faces.copy_mana(card, link.card, board) if link.delivery == "spell" else 0.0
    return activation_mana(link) + copy


def _may_decline(link: ManaLink, card: dict, board: Board) -> bool:
    """:func:`chooses`, or the copy of a prepared spell ("you may cast a copy"), but
    a ritual's, whose net holds its own cost."""
    return chooses(link) or (link.kind != "mana" and _asked(link, card, board) > 0)


def _wait(link: ManaLink, board: Board) -> tuple[int, float | None]:
    """How a link's first use is held back after the cast, as
    ``(wait, arrival_share)`` for ``impact.use_turns``: summoning sickness
    by the one read (``ManaLink.sick``, ``impact.sick_wait``: a creature's
    {T} ability, a trigger on its own attack or combat — Ragavan, Nimble
    Pilferer's Treasure; not another creature's attack — Avatar Roku,
    Firebender's "Whenever a player attacks"); and, whatever the card is, an
    activated ability of a card that enters tapped (CR 614.1d: Worn
    Powerstone) waits for its next untap step, and one that asks mana for a
    turn whose mana the cast did not spend (stated). A land's own {T}
    ability that asks mana is held a turn past its mana by the land's own
    tap as well (:func:`_taps_its_land`), the same turn: Cabal Coffers'
    "{2}, {T}" is first paid on turn three either way."""
    if (link.delivery == "activated" and link.enters_tapped) or _asks_mana(link):
        return 1, None
    return sick_wait(link, board)


def _asks_mana(link: ManaLink) -> bool:
    """Whether a mana ability asks mana (:func:`activation_mana`): held a turn for a
    turn whose mana the cast did not spend, whatever its card's entry."""
    return link.kind == "mana" and activation_mana(link) > 0


def waits_for_its_entry(link: ManaLink) -> bool:
    """Whether the card's own tapped entry is WHAT holds this link's first use a turn
    (:func:`_wait`): an activated ability of a card that enters tapped (CR 614.1d),
    and nothing else that would hold it the same turn anyway: not a mana ability that
    asks mana (Terrarion's "{2}, {T}, Sacrifice": it waits whatever its entry) and not
    a use summoning sickness already holds (CR 302.6, ``ManaLink.sick``). Only then
    does the number's figure move with the entry, so only then is the entry read
    where the number reads it (``families.card_row``)."""
    return (
        link.delivery == "activated"
        and link.enters_tapped
        and not _asks_mana(link)
        and not link.sick
    )


def _taps_its_land(link: ManaLink) -> bool:
    """Whether a use asks mana and taps the land whose ability it is, so the
    land's own mana cannot pay for it (CR 107.5: "A permanent that's already
    tapped can't be tapped again to pay the cost"; ``impact.use_turns``'
    ``own_tap``): an activation that asks mana (:func:`activation_mana`) of
    a land (``land_source``) with {T} in its cost — ``tap`` on a link of the
    land's mana or lands, and on a token link, whose ``tap`` is the token's
    own, the key the land's {T} abilities share (:func:`_of_the_tap`). The
    Great Mound's "{3}, {T}: Create a tapped Vibranium token" is paid from
    three other lands. A nonland source's mana is not among the turn's on
    curve, which counts lands alone (``impact.Arrival.first``), so its own
    tap takes nothing from what pays."""
    if not link.land_source or activation_mana(link) <= 0:
        return False
    return _of_the_tap(link) if link.kind == "token" else link.tap


def rules_rate(link: ManaLink | DrawLink | LifeLink, board: Board) -> float | None:
    """A trigger's uses on each of your turns where the rules give its rate
    (``ManaLink.rated_by``, ``DrawLink.rated_by``): a player drawing a card
    goes off once on each of their turns, which is the board's opponents a
    round for "an opponent" (CR 504.1: the active player draws in each draw
    step; Dan's decision, 2026-11-30); the land an Aura enchants is tapped
    for mana once each of your turns (stated; Dan's decision, 2026-11-30).
    ``None``: the delivery's own rate (``impact.use_turns``)."""
    return {
        "draws:opponents": float(board.opponents),
        "draws:each": float(board.opponents + 1),
        "draws:you": 1.0,
        "enchanted": 1.0,
    }.get(link.rated_by)


def comes_that_turn(waits: str, turn: int, followed: float | None = None) -> float:
    """How often a trigger handed to a creature for own turn ``turn`` alone goes off:
    the share its card's own log shows (``followed``: ``own_counts.followed_up``) where
    somebody counted it. Else by what it ``waits`` for (``reads.its_own_event``): on the
    counted share of such grants whose creature died that turn (``data/returns.json``),
    or, for its combat damage to a player, on the share of those turns on which a
    creature of yours deals any (``turn_events``): you pick the creature (ruling G821).
    LOW for a spell cast once the blocks are known and for a large trampler."""
    if followed is not None:
        return followed
    if waits == ITS_END:
        return float(returns_input()["kinds"]["granted"]["share"])
    return turn_events.at_least(how_often.HITS, 1, turn)


def _second_of_a_turn(
    link: ManaLink, mana_value: float, board: Board, stays: Stays
) -> Callable[[int], float] | None:
    """How often a round a maker that waits on the second of an event in a turn goes
    off, by own turn (``token_counts.since_it_came``); ``None`` for any other link."""
    if not (getattr(link, "later_event", "") and link.repeatable):
        return None
    from mtg_utils._analysis.links.token_counts import since_it_came

    return since_it_came(link.later_event, mana_value, board, stays)


@gates.gated(lambda link, board: () if _repeats(link, board) else ("once",))
def uses(
    link: ManaLink, mana_value: float, board: Board, stays: Stays = ""
) -> tuple[tuple[int, float], ...]:
    """How many times ``link`` is expected to be used on each of your turns,
    as ``(turn, uses)``, by the removal number's own machinery
    (``impact.use_turns``, ``impact.paced``): a link that does not repeat, or
    that the conservative rule holds back (``unpriced``; a watched narrowing
    the board has no share for), once, in the share of games that reach its
    turn; a repeatable one each of your turns the card is out and able
    (:func:`_wait`), at its trigger's rate, no more often than the counters,
    creatures and supplies its cost spends allow. An ability that adds mana
    pays for itself, so it gets no share of your mana (``spare=False``). A
    trigger on the card's own death goes off once, in the share of games the
    card leaves play on each turn (``impact.leave_turns``). A link on a face
    the card reaches only by transforming counts once, on the turn after the
    front face's mana value at the earliest (stated: Dan's decision,
    2026-11-30, confirming the conservative rule's reading that what the
    number cannot price counts once). A step trigger whose step has passed
    by the time the card is cast in a main phase — your upkeep, draw step or
    first main phase — first goes off the turn after (``impact.use_turns``,
    the removal number's own path); a
    one-shot {T} ability of a creature waits out summoning sickness as a
    repeatable one does (CR 302.6)."""
    if link.back_face:
        return transformed_once(mana_value, board, link.loyalty_wait, link.loyalty)
    if board.given_fires and link.given_event is not None:
        return at_once.on_turns(link, board, board.given_fires)
    if on_its_leaving(link, stays):
        # a made token's own death waits on the token (a creature token: the
        # creature curve), counted from the turn the card is cast (stated);
        # an ability of a permanent that works only from the graveyard,
        # once, when it is there
        token = link.delivery.startswith("granted:")
        return leave_turns(
            mana_value, board, "creature" if token else stays, token=token
        )
    repeatable = _repeats(link, board)
    start = mana_value if link.hosted is None else max(mana_value, link.hosted)
    # the mana a use asks, as ``activation_mana`` reads it: an activated or
    # loyalty ability, not a granted one (narrower than ``ACTIVATIONS``)
    activated = link.delivery in ("activated", "loyalty")
    rate = board.combat_rate(link.combat) if link.combat else rules_rate(link, board)
    if link.delay:
        start = max(start, math.ceil(start) + link.delay)
    later = _second_of_a_turn(link, mana_value, board, stays)
    if later is not None:
        repeatable, rate = True, 1.0
    wait, arrival_share = _wait(link, board)
    # a sacrifice for mana, or for a land put onto the battlefield (Wight of
    # the Reliquary), is fed half the creatures that arrive, not the
    # creatures standing (Dan's decisions, 2026-11-30: "Only the creatures
    # that arrive, not the standing board"; "Half the arriving creatures":
    # you feed it spare bodies; ``Board.arrivals``): an activation, which has
    # no rate of its own, is used at that rate; a trigger keeps its own rate,
    # no more than that supply a turn
    fed = (
        board.arrivals * SACRIFICE_SHARE / link.sacrifices
        if repeatable and link.sacrifices and link.kind in ("mana", "land")
        else None
    )
    # an activation (``ACTIVATIONS``, a granted one too) has no rate of its
    # own; any other delivery keeps its rate under the cap
    fed_rate = link.delivery in ACTIVATIONS
    profile = use_turns(
        link.delivery,
        start,
        board,
        repeatable=repeatable,
        # an X in ``mana_in`` counts one; ``use_turns`` prices each X itself
        mana=max(0, (link.mana_in or 0) - link.x) if activated else None,
        loyalty=link.loyalty if link.delivery == "loyalty" else None,
        loyalty_wait=link.loyalty_wait,
        x=link.x if activated else 0,
        attacked=link.attacked,
        rate=rate,
        stays=stays,
        wait=wait,
        arrival_share=arrival_share,
        spare=False,
        # an upkeep count's delay already starts the turn after the cast
        # (Replicating Ring): the step's wait is in it
        step="" if link.delay else link.step,
        landfall=link.landfall,
        event=link.rate_event,
        cap=math.inf if fed is None or fed_rate else fed,
        own_tap=_taps_its_land(link),
        refill=refill_of(link),
        exerted=link.untapped_by == EXERTED,
    )
    if later is not None:
        profile = tuple((turn, count * later(turn)) for turn, count in profile)
    if fed is not None:
        if fed_rate:
            profile = tuple((turn, count * fed) for turn, count in profile)
        link = replace(link, sacrifices=0)
    total = sum(count for _turn, count in profile)
    if total <= 0:
        return ()
    bounded = paced(
        total,
        link,
        mana_value,
        board,
        repeatable=repeatable,
        start=start,
        stays=stays,
        profile=profile,
    )
    # more of them late, where the creature a use gives up is there
    profile = gates.where_given(link, profile, board, stays)
    kept = sum(count for _turn, count in profile)
    used = tuple((turn, count * bounded / kept) for turn, count in profile if kept)
    # a Saga's mana comes on its chapter's turn (CR 715.3c)
    return at_chapter(used, link.chapter, board)


def as_it_turns_over(
    link: ManaLink, card: dict, board: Board
) -> tuple[tuple[int, float], ...] | None:
    """How often mana is made by the very ability that turns its card over once what it
    asks is met ("if there are three or more landmark counters on it, ... transform this
    artifact, and create three Treasure tokens"): as often as the other face is counted
    to come up (``Face.comes``), by own turn. ``None`` for any other link."""
    from mtg_utils._analysis.links import back_face

    comes = board.face.comes if board.face is not None else ()
    at = gates.unit_of(card, link) if comes and link.conditional else None
    if at is None or not back_face.turns_over(at[0].units[at[1]]):
        return None
    out: dict[int, float] = {}
    casts = board.arrival.turns(
        printed_value(card), board.reaches, arrival_class(stays_as(card))
    )
    for cast, share in casts:
        for turn, new in enumerate(comes[cast], cast):
            out[turn] = out.get(turn, 0.0) + share * new * board.reaches[turn]
    return tuple(sorted(out.items()))


def used(
    link: ManaLink, card: dict, board: Board, when: float, stays: Stays
) -> tuple[tuple[int, float], ...]:
    """:func:`uses` of a reading of ``card``'s line, at the line's own count where
    ``board`` reads one (``own_counts.level``). A tap for mana alone is hardly ever
    logged: it keeps our share of the turns the permanent's OTHER counted abilities
    leave it (:func:`_left_by_the_others`)."""
    if (over := as_it_turns_over(link, card, board)) is not None:
        return over
    ours = own_counts.before_its_gates(link)
    profile = uses(ours, when, as_it_ends(card, link, board), stays)
    if link.own_use is None:
        return _left_by_the_others(link, card, board, when, stays, profile)
    left = board.conditional if link.conditional else 1.0
    met = own_counts.left_of(link, lambda _turn: left)
    level = own_counts.level(link, profile, met)
    return own_counts.at_its_gates(link, level, card, board)


def _left_by_the_others(
    link: ManaLink,
    card: dict,
    board: Board,
    when: float,
    stays: Stays,
    profile: tuple[tuple[int, float], ...],
) -> tuple[tuple[int, float], ...]:
    """``profile``, the uses of an ability that makes mana and has no count, less what
    the counts of the same permanent's other abilities take of it: the turns they tap it
    (CR 107.5), and for mana that costs the permanent itself, the copies they ended and
    those still out as the game ends (``shares.left_to_end``)."""
    if not board.own_counts or link.kind != "mana" or link.delivery != "activated":
        return profile
    face = link.ability.partition("|")[0]
    if link.spends_itself:
        left = shares.left_to_end(card)
        whole = sum(count for _turn, count in profile)
        if left is None or whole <= left:
            return profile
        return tuple((turn, count * left / whole) for turn, count in profile)
    if not link.tap:
        return profile
    taps = shares.taps_beside_mana(card, face)
    if not taps:
        return profile
    # (a creature's other tap waits for its second turn as its mana does, CR 302.6)
    there = dict(turn_weights(when, board, stays, 1 if link.sick else 0))
    return tuple(
        (turn, count * max(0.0, 1 - taps.get(turn, 0.0) / there[turn]))
        if there.get(turn)
        else (turn, count)
        for turn, count in profile
    )


def _repeats(link: ManaLink, board: Board) -> bool:
    """Whether :func:`uses` counts ``link`` each turn rather than once:
    repeatable, every cost and limit read (``unpriced`` empty), and what it
    watches read by the board."""
    return link.repeatable and not link.unpriced and board.reads(link.watched)


def _lasting(
    turn: int,
    board: Board,
    wait: int,
    stays: Stays,
    turns: int | None = None,
    mana_value: float | None = None,
    per_turn: Callable[[int], float] | None = None,
) -> float:
    """Your turns, from ``turn`` (``wait`` turns later: a land or token that
    enters tapped), that something put onto the battlefield on ``turn`` is
    there to be tapped, in the games that reach ``turn``: it is in play from
    that turn, so each later turn by the share of those games that reach it
    and the share of such permanents still in play that many turns on
    (``impact.from_turn``, no arrival model: a land by ``Board.survives_land``;
    a token by the stay the board reads for one, ``Board.stay_by_cast_turn``
    for a noncreature token where it has a cell, else ``survives_other``, and
    ``survives_mana_creature`` for a mana creature token; not the per-copy
    stay, which is a seen card's); with ``turns``, no more than that many of
    them; with ``mana_value``, the stay of a card of that mana value cast on
    ``turn`` (a token that goes when its maker does: the maker's own stay);
    with ``per_turn``, each later turn's weight times what it reads on that
    turn (the mana that had a use, :data:`UseShare`)."""
    if turn >= len(board.reaches) or board.reaches[turn] <= 0:
        return 0.0
    weights = from_turn(turn, board, stays, wait, mana_value)
    if turns is not None:
        weights = weights[:turns]
    if per_turn is not None:
        return (
            # a turn it is never there on reads nothing (and notes no input)
            sum(weight * per_turn(at) for at, weight in weights if weight)
            / board.reaches[turn]
        )
    return sum(weight for _, weight in weights) / board.reaches[turn]


def _early_land(turn: int, board: Board, plays: int | None = 1) -> float:
    """``plays`` lands played early on ``turn`` (an extra land play, a land put
    from your hand): for the n-th, the share of that turn an n-th spare land
    is in hand (``Board.spare_land_on``, measured: a second play needs a
    second spare land), times one mana for :data:`EXTRA_LAND_TURNS` of your
    turns (stated; Dan's decision, 2026-11-30). An open number of plays
    (``None``: Fastbond's "any number") is one spare land a turn, the second
    review's ruling of the same day."""
    count = 1 if plays is None else min(plays, 3)
    share = sum(board.spare_land_on(turn, nth) for nth in range(1, count + 1))
    return share * _lasting(turn, board, 0, "land", EXTRA_LAND_TURNS)


class ManaDeck(NamedTuple):
    """What the mana number may know of the deck a card is in (Dan's decision,
    2026-11-30): the share of the deck's lands with each basic land type
    (``{"Swamp": 0.6}``; CR 205.3i) and the deck's colours. With none, the
    stated readings of :func:`colour_share` and :data:`BASIC_LAND_SHARE`."""

    basic_shares: Mapping[str, float]
    colours: int


#: Stated, for the owner (Dan's decision, 2026-11-30): with no deck in hand,
#: the share of a deck's lands that carry a basic land type (CR 205.3i):
#: basics and typed duals, about this share of a deck's lands; the card itself
#: (Cabal Coffers) is not one. A count of lands of one basic type is your
#: lands times this times one over the colours of the card's identity.
BASIC_LAND_SHARE = 0.6


def _amount(
    link: ManaLink,
    board: Board,
    turn: int = 0,
    card: dict | None = None,
    deck: ManaDeck | None = None,
) -> float:
    """What one use on your turn ``turn`` gives as the link says it: a count
    of the creatures you control from the board, half of them for one type,
    your opponents' permanents of a type, the cards in an opponent's hand,
    your lands, your lands of one basic type (your lands times the colour's
    share of the deck's lands with that type, from ``deck``, else
    :data:`BASIC_LAND_SHARE` times :func:`colour_share`), the greatest power
    among your creatures or all creatures, each at that turn (measured by
    turn: Dan's decision, 2026-11-30); your devotion and the colours among
    your permanents by a stated proxy (``Board.devotion_per_land``; the
    deck's colours, else the card's); the tokens the logs counted a use of the line to
    make ("that many Treasures"); any other count :data:`UNCOUNTED`."""
    if link.amount is not None:
        return float(link.amount)
    if link.kind == "token" and card is not None:
        size = own_counts.size_of_a_use(card, link, board, own_counts.TOKENS)
        if size is not None:
            return size
    if link.own_counter and card and turn:
        return count_on(link.counts, board, turn) + _counters_before(
            link, card, board
        ).get(turn, 0.0)
    if link.counts.startswith(_HANDED):
        return sum(n * p for n, p in _handed_to(link, card or {}, board, turn))
    if link.counts == YOUR_BURIED_LANDS:
        return _buried_lands(link, card or {}, board, turn)
    if link.counts == "tribe" and card and turn:
        counted = _of_a_type(link, card, board, turn)
        if counted is not None:
            return counted
    return count_on(link.counts, board, turn, card, deck)


def _counters_before(link: ManaLink, card: dict, board: Board) -> dict[int, float]:
    """What the logged uses of a line that counts its own power put on the card before
    each turn's (:func:`growing.put_before`); nothing where nobody counted the line."""
    from mtg_utils._analysis.links import growing
    from mtg_utils._analysis.links.impact import printed_value, stays_as

    counted = own_counts.where_read(card, link, board).own_use
    if counted is None:
        return {}
    uses = tuple((turn, n) for turn, n in enumerate(counted.uses, start=1) if n)
    return growing.put_before(uses, printed_value(card), board, stays_as(card))


def _buried_lands(link: ManaLink, card: dict, board: Board, turn: int) -> float:
    """The land cards in your graveyard on own turn ``turn``: the average deck's, and of
    the cards the card itself mills (the same use's, or the ones its other lines put
    there as it came) as many as are lands."""
    from mtg_utils._analysis.links.mill import FIXED, card_mill_links

    there = levels_of(link.counts, card, board, turn, out=False, itself=False)
    dug = link.dug or sum(
        mill.count or 0
        for mill in card_mill_links(card)
        if mill.own_moment and mill.side == "yours" and mill.how_many == FIXED
    )
    return sum(n * p for n, p in there) + dug * ck.off_the_top(("Land",))


#: A count of the permanents a static hands its mana ability to (a key of ``how_many``
#: after it).
_HANDED = "handed:"
_YOUR_CREATURES = having.YOURS + having.CREATURE


def _handed_to(
    link: ManaLink, card: dict, board: Board, turn: int
) -> tuple[tuple[int, float], ...]:
    """How many permanents a static hands ``link``'s mana ability to are there on own
    turn ``turn``, each number with its chance."""
    key = link.counts.removeprefix(_HANDED)
    out = link.creature and key == _YOUR_CREATURES  # "creatures you control": it too
    return levels_of(key, card, board, turn, out=out, itself=out, asker=link)


def _tapped_by_its_own(link: ManaLink, card: dict) -> ManaLink:
    """``link``, or where it is a "{T}: Add ..." a static hands to a kind of permanent
    of yours the card's own lines make ("Eldrazi you control have ..." beside two
    Eldrazi Spawn), the ability of each of them there: used on every own turn, by as
    many as are out, a creature from the turn after (CR 302.6); so is one handed to
    every creature of yours, by the average deck's count of them (HIGH: one that attacks
    is not tapped for mana); so is one handed to a kind the card itself is, by the card
    alone ("Each land and Ally you control has ..." on an Ally; LOW by the others of the
    kind), and two mana handed to each of your lands, by all of them, one each past the
    one it gives already, on every own turn (LOW in a deck built to spend it). Handed to
    any other kind the card does not make, or by one of its options alone, it stays one
    tap a game. "Whenever you tap a creature for mana" on a card that makes a land of
    yours a creature goes off as that land is tapped, once on every own turn
    (Badgermole Cub); "whenever you tap a land for mana" as each of your lands is,
    all of them on every own turn."""
    from mtg_utils._analysis.links import token_counts
    from mtg_utils._analysis.links.deaths import _narrowing

    if taps_a_made_land(link, card):
        return replace(link, unpriced=(), delivery="activated", taps_made_land=True)
    if link.crewed_by:
        # the condition is the crew's: the counted share (:func:`link_mana`)
        left = tuple(one for one in link.unpriced if one != "a condition")
        return replace(link, conditional=False, unpriced=left)
    if _taps_any_land(link, card):
        lands = replace(link, amount=None, counts="lands")
        return replace(lands, unpriced=(), rated_by="enchanted")
    handed = (link.delivery, link.kind) == ("granted:activated", "mana")
    if not handed or not link.tap or link.back_face:
        return link
    if hands_your_lands_more(link, card):
        # one of each land, whose own mana is taken off already
        link = replace(link, amount=None, counts="lands", on_land=False)
        return replace(link, unpriced=(), rated_by="enchanted")
    if link.on_land and _held_by_your_lands(link, card):
        return replace(link, unpriced=(), rated_by="enchanted")
    if link.amount != 1:
        return link
    for tree in trees_for(dict(card)):
        for unit in tree.units if tree.name == link.card else ():
            mods = list_field(unit.node, "modifications")
            to = getattr(unit.node, "affected", None)
            its_own = link.creature and fed.names_itself(card, to)
            if not (its_own or filter_controller(to) == "You") or not any(
                tag_of(mod) == "GrantAbility" for mod in mods
            ):
                continue
            kind = tuple(t for t in _narrowing(to) if t != having.CREATURE)
            if not kind and filter_core_types(to) == (having.CREATURE,):
                every = replace(link, amount=None, counts=_HANDED + _YOUR_CREATURES)
                return replace(every, unpriced=(), sick=True)
            if kind and token_counts.makes_of(card, kind, chosen=False):
                # "creature tokens" keeps its creature, which the average deck's
                # count of tokens asks (``how_many._tokens_of_yours``)
                creatures = having.CREATURE in filter_core_types(to)
                asked = (
                    (having.CREATURE, *kind)
                    if creatures and kind == ("Token",)
                    else kind
                )
                key = _HANDED + having.YOURS + having.AND.join(asked)
                sick = not token_counts.makes_things(card, kind)
                return replace(link, unpriced=(), amount=None, counts=key, sick=sick)
            if its_own:
                return replace(link, unpriced=(), delivery="activated", sick=True)
    return link


def hands_your_lands_more(link: ManaLink, card: dict) -> bool:
    """Whether the mana ability ``link`` hands every land of yours gives one mana past
    the one the land gives already ("Lands you control have '{T}: Add two mana'")."""
    more = link.amount is not None and link.amount - 1 == 1
    return link.on_land and more and _held_by_your_lands(link, card)


def _held_by_your_lands(link: ManaLink, card: dict) -> bool:
    """Whether a static of the card's own hands ``link``'s ability to every land of
    yours ("Lands you control have ..."): one is there on each of your turns."""
    at = gates.unit_of(card, link)
    if at is None or (unit := at[0].units[at[1]]).origin != "static":
        return False
    to = getattr(unit.node, "affected", None)
    return (
        filter_controller(to) == "You"
        and filter_core_types(to) == ("Land",)
        and not filter_subtypes(to)
        and not filter_predicates(to)
    )


def _taps_any_land(link: ManaLink, card: dict) -> bool:
    """Whether ``link`` adds one mana whenever its controller taps a land of theirs, any
    land and for any mana."""
    if link.delivery != "triggered:tapsformana" or link.amount != 1 or link.conditional:
        return False
    at = gates.unit_of(card, link)
    trig = at[0].units[at[1]].node if at else None
    watched = getattr(trig, "valid_card", None)
    return (
        filter_core_types(watched) == ("Land",)
        and filter_controller(watched) == "You"
        and not filter_predicates(watched)
        and not list_field(trig, "taps_for_mana_produced")
    )


def taps_a_made_land(link: ManaLink, card: dict) -> bool:
    """Whether ``link`` goes off on a tap of the land its card made a creature."""
    return link.delivery == "triggered:tapsformana" and _taps_its_own_land(link, card)


def standing_land(board: Board, when: float, stays: Stays) -> Callable[[int], float]:
    """On own turn ``turn``, the share of the copies out then whose land made a creature
    as they came is still there: a made creature's own stay from their arrival (it has
    haste, so its arrival turn is one; a land returned as it dies is no creature, CR
    701.66a)."""
    out: dict[int, tuple[float, float]] = {}
    for arrived, weights in arrival_profiles(when, board, stays):
        there = {
            turn: still / board.reaches[turn]
            for turn, still in from_turn(arrived, board, "creature")
            if board.reaches[turn]
        }
        for turn, weight in weights:
            held, total = out.get(turn, (0.0, 0.0))
            out[turn] = held + weight * there.get(turn, 0.0), total + weight
    return lambda turn: (
        out[turn][0] / out[turn][1] if turn in out and out[turn][1] else 0.0
    )


def _taps_its_own_land(link: ManaLink, card: dict) -> bool:
    """Whether a trigger on a creature tapped for mana is on a card that turns a land of
    yours it targets into one, with haste (earthbend, CR 701.66a)."""
    for tree in trees_for(dict(card)):
        if tree.name != link.card:
            continue
        watches = any(
            ability_key(tree, index, unit) == link.ability
            and "Creature" in filter_core_types(getattr(unit.node, "valid_card", None))
            for index, unit in enumerate(tree.units)
        )
        makes = any(
            tag_of(effect.node) == "Animate"
            and "Land" in filter_core_types(getattr(effect.node, "target", None))
            and "Haste" in list_field(effect.node, "keywords")
            for unit in tree.units
            for effect in unit.effects
        )
        return watches and makes
    return False


def _of_a_type(link: ManaLink, card: dict, board: Board, turn: int) -> float | None:
    """How many creatures of the type a mana ability names ("for each Elf you control")
    there are on own turn ``turn`` (the coordinator's G786): the card itself where it is
    one, the type's counted share of the others in the sets that ask for it, the tokens
    of the type its own lines have made, and on "the battlefield" the opponent's
    creatures at the share too. On a board that counts no type Dan's half of your
    creatures, or the card and its own tokens where they are more. ``None``: no type."""
    from mtg_utils._analysis.links.token_counts import own_number

    kind, anyones = _type_named(link, card)
    tree = next((t for t in trees_for(dict(card)) if t.name == link.card), None)
    if not kind or tree is None:
        return None
    if link.chapter and not (board.face and board.face.chapters):
        # its uses stand on the turn the Saga came (:func:`uses`)
        turn += link.chapter - 1
    out = "Creature" in tree.card_types and not link.own_death
    itself = out and kind in tree.card_subtypes
    narrowed = f"Subtype:{kind}"
    share = having.hitter_share(narrowed, turn, board)
    if board.name != LIMITED.name or share is None:
        own = own_number(card, (narrowed,), link, board, turn)
        return max(count_on(link.counts, board, turn, card), itself + own)
    key = having.YOURS + narrowed
    spread = levels_of(key, card, board, turn, out=out, itself=itself, asker=link)
    theirs = board.opponents * board.mean_on("theirs", turn) * share if anyones else 0
    return sum(n * p for n, p in spread) + theirs


def _type_named(link: ManaLink, card: dict) -> tuple[str, bool]:
    """The creature type a ``tribe`` count names, and whether it counts every player's
    ("on the battlefield")."""
    for tree in trees_for(dict(card)):
        for index, unit in enumerate(tree.units):
            if ability_key(tree, index, unit) != link.ability:
                continue
            for node in _iter_typed_nodes(unit.node):
                if tag_of(node) != "ObjectCount":
                    continue
                filt = getattr(node, "filter", None)
                for kind in filter_subtypes(filt):
                    return kind, not filter_controller(filt)
    return "", False


#: The quick pass's row that states the two colours a deck plays (a body's own count's).
TWO_COLOURS = "B1.2"


def count_on(
    counts: str,
    board: Board,
    turn: int = 0,
    card: dict | None = None,
    deck: ManaDeck | None = None,
    *,
    creatures_by_turn: bool = False,
) -> float:
    """A counted amount (``ManaLink.counts`` / ``DeathLink.counts``) on your
    turn ``turn``, the one read the mana number and the removal number share
    (:func:`_amount`'s counts); :data:`UNCOUNTED` for any other.
    ``creatures_by_turn``: your creatures (and a tribe's half of them) on
    that turn too, the measured mean (``Board.mean_on``), as the counters a
    card enters with for each creature you control are read as it arrives
    (``impact.counter_bound``); else every turn's (``Board.your_creatures``)."""
    if counts.startswith("floor:"):
        # the least the text makes it (``deaths._count_floor``)
        return float(counts.partition(":")[2])
    if counts == "power:mean":
        # a creature's mean power (``Board.power_at_most``)
        return board.mean_power()
    if counts == "toughness:mean":
        # a creature's mean toughness (``Board.toughness_at_most``)
        return board.mean_power(board.toughness_at_most)
    if counts == "attackers":
        # the attacking creatures: the card and the share of your others
        # able to attack that do (``Board.attack_rate``)
        return 1.0 + board.attack_rate * max(0.0, board.your_creatures - 1.0)
    creatures = (
        board.mean_on("yours", turn) if creatures_by_turn else board.your_creatures
    )
    if counts == "creatures":
        return creatures
    if counts == "tribe":
        return TRIBE_SHARE * creatures
    if counts.startswith("theirs:"):
        # the opponents' permanents of those types, measured on each board
        return board.their_permanents(frozenset(counts[7:].split("+")), turn)
    by_turn = {"their_hand": board.their_hand, "lands": board.your_lands}.get(counts)
    if by_turn is not None:
        return board.on_turn(by_turn, turn)
    if counts in ("power:yours", "power:all", "power:others"):
        # the greatest power on the turns there is a creature; with the card
        # itself a creature that is out there always is (Selvala, Heart of
        # the Wilds), else the turns with none count none
        mine = counts != "power:all"
        table = board.your_greatest_power if mine else board.all_greatest_power
        power = board.on_turn(table, turn)
        itself = counts != "power:others"  # "among OTHER creatures you control"
        front = str((card or {}).get("type_line") or "").partition("//")[0]
        if itself and "Creature" in front:
            return power
        none = 1.0 - board.at_least("yours", 1, turn)
        if not mine:
            none *= (1.0 - board.at_least("theirs", 1, turn)) ** board.opponents
        return power * (1.0 - none)
    colours = deck.colours if deck is not None else _identity(card)
    share = 1.0 / max(1, colours)
    lands = board.on_turn(board.your_lands, turn)
    if counts.startswith("basic:"):
        kind = counts.partition(":")[2]
        if deck is not None:
            return lands * deck.basic_shares.get(kind, 0.0)
        return lands * BASIC_LAND_SHARE * share
    if counts == "devotion":
        return board.devotion_per_land * lands * share
    if counts == COLOURS_OUT:
        # the colours among your permanents: the deck's, else the card's own (stated)
        return float(max(1, colours))
    domain = counts.endswith(BASIC_TYPES)
    if domain and deck is None:
        spread = levels_of(counts, card or {}, board, turn, out=False, itself=False)
        return sum(n * share for n, share in spread)
    if counts == "colours" or domain:
        # the colours of the mana spent, or a known deck's basic land types: the
        # deck's, else the two a deck plays, or the card's own where it has more
        # (stated)
        from mtg_utils._analysis.links import quick_pass as qp

        two = qp.factor(qp.row(TWO_COLOURS))
        return float(max(1 if deck is not None else two, colours))
    return UNCOUNTED


def _identity(card: dict | None) -> int:
    """The colours of a card's identity."""
    return len((card or {}).get("color_identity") or ())


def colour_share(card: dict | None) -> float:
    """A colour's share of the deck, where no deck is in hand: one over the
    colours of the card's identity (Dan's decision, 2026-11-30; E25 item 10
    tested "your lands times that colour's share of your deck's lands" at
    1.002 of the measured counts). A card with no colour: one."""
    return 1.0 / max(1, _identity(card))


def _own_mana_in(link: ManaLink, card: dict) -> float:
    """The part of a token link's ``mana_in`` its tokens ask themselves (a
    Lander's {2}): ``mana_in`` less what making them asks — the activation's
    mana, or a spell's own cost, which buys the rest of the card too and is
    the curve's (a Treasure outlasts the turn it is made; a ritual's mana does
    not, and its ``net`` keeps its cost)."""
    made_by = activation_mana(link)
    if link.delivery == "spell":
        made_by = float(card.get("cmc") or 0)
    return max(0.0, float(link.mana_in or 0) - made_by)


def grave_land(
    link: ManaLink, card: dict, board: Board, worth: Callable[[int], float]
) -> Callable[[int], float]:
    """``worth`` on the share of own turns a land card is in your graveyard to be put
    onto the battlefield: there at the end of the turn before, as every return asks it
    (``body_presence.buried_share``; low: nothing waits for one), or among the cards the
    same ability mills or surveils first, each a land as often as a deck's cards are. A
    counted use of a line that targets one had it (CR 602.2b, 601.2c). A land from among
    cards an opponent has just discarded is there where one of the cards their hand
    gave up is one, each as often as a held card is (what they choose may err either
    way)."""
    if link.discarded:

        def given(turn: int) -> float:
            cards = min(link.discarded, board.on_turn(board.their_hand, turn))
            return worth(turn) * (1 - (1 - board.hand_land_share) ** cards)

        return given
    if link.kind != "land" or link.from_zone != "Graveyard" or not link.amount:
        return worth
    if own_counts.aimed(card, link, "Graveyard"):
        return worth
    from mtg_utils._analysis.links import body_presence as bp
    from mtg_utils._analysis.links.card_kinds import off_the_top

    none_dug = (1 - off_the_top(("Land",))) ** link.dug

    def there(turn: int) -> float:
        held = bp.buried_share("land", link.amount or 1, board, turn - 1)
        return worth(turn) * (1 - (1 - held) * none_dug)

    return there


def _each_use(
    link: ManaLink,
    card: dict,
    board: Board,
    *,
    gross: bool = False,
    deck: ManaDeck | None = None,
    share: UseShare | None = None,
) -> Callable[[int], float]:
    """The mana one use on a given turn is worth over the rest of the game.
    With ``gross`` the mana a use asks (a ritual's own cost, an activation's
    mana, a token's own activation) is not taken off: the footing of a
    measure that counts every mana spent. With ``share``, in mana that had a
    use (:func:`_had_a_use`)."""
    asked = 0.0 if gross else _asked(link, card, board)
    # the lands the same use takes: gone from the next turn where each can be
    # tapped for mana before it is paid (CR 601.2g: mana abilities are
    # activated before costs are paid), from the turn of use where it gives
    # none that turn: a land asked to be untapped, and a land whose own {T}
    # pays for a use that is no mana of its own (a fetch land: Windswept
    # Heath; a land's own mana is netted against its land drop below)
    now = link.lands_untapped + (
        1.0
        if link.kind != "mana" and link.land_source and link.tap and link.spends_itself
        else 0.0
    )
    later = link.lands_lost - now

    def taken(turn: int) -> float:
        if not link.lands_lost:
            return 0.0
        return later * _lasting(turn, board, 1, "land") + now * _lasting(
            turn, board, 0, "land"
        )

    if link.kind == "mana":
        cost = 0.0 if gross else float(link.mana_in or 0)
        drop = _land_drop(link, card)
        if link.on_land and link.tap:
            # the land it is handed to taps for one mana of its own already
            drop += 1.0

        def net(turn: int) -> float:
            return _amount(link, board, turn, card, deck) - cost - drop - taken(turn)

        if share is not None and link.counts.startswith(_HANDED):
            # one mana of each permanent there: the share of each number of them, never
            # of their mean, which is none where a turn has less than half of one
            used: UseShare = share
            return lambda turn: sum(
                p * used(turn, n - cost - drop - taken(turn))
                for n, p in _handed_to(link, card, board, turn)
            )
        if share is not None:
            # its net on the turn of use, at that turn's share (:func:`_had_a_use`)
            return lambda turn: share(turn, net(turn))
        return net
    if share is not None:
        return _had_a_use(link, board, share, asked, card, deck)
    if link.kind == "land_play":
        plays = None if link.open_count else int(_amount(link, board))
        return lambda turn: _early_land(turn, board, plays) - taken(turn)
    if link.kind == "land" and link.from_zone == "Hand":
        # a land card from your hand (PuPu UFO, Burgeoning) is a land played
        # early, as an extra land play is (Dan's decision, 2026-11-30)
        plays = None if link.open_count else int(_amount(link, board))
        return lambda turn: _early_land(turn, board, plays) - asked - taken(turn)
    if link.kind == "land":
        # a land that fetches another and goes itself (Evolving Wilds) takes
        # itself with it: ``lands_lost``
        wait = 1 if link.tapped else 0
        last = 1 if link.temporary else None
        return lambda turn: (
            _amount(link, board, turn, card) * _lasting(turn, board, wait, "land", last)
            - asked
            - taken(turn)
        )
    # a token; one a land makes by tapping itself spends the land's mana of
    # that turn (:func:`_land_drop`)
    own_in = 0.0 if gross else _own_mana_in(link, card)
    asked += _land_drop(link, card)
    if link.net is None and link.basic:
        # a Lander: each token's own use puts a basic land tapped (CR 111.10u),
        # taken as used the turn it is made. That use is the token's activated
        # ability, its controller's choice however the token was made (CR
        # 117.1b), so it is worth no less than leaving the token unused: 0.
        # (fix round 1 of the worth-leftovers review floors the Lander's own
        # use only; another token's own use is read as the slice left it)
        return lambda turn: (
            max(
                0.0,
                _amount(link, board, turn, card, deck)
                * _lasting(turn, board, 1, "land")
                - own_in,
            )
            - asked
            - taken(turn)
        )
    if link.spends_itself:
        return lambda turn: (
            _amount(link, board, turn, card, deck) - own_in - asked - taken(turn)
        )
    wait, stay, maker = _token_stay(link, card)
    return lambda turn: (
        (_amount(link, board, turn, card, deck) - own_in)
        * _lasting(turn, board, wait, stay, mana_value=maker)
        - asked
        - taken(turn)
    )


def _token_stay(link: ManaLink, card: dict) -> tuple[int, Stays, float | None]:
    """How a token that stays is there to be tapped: ``(wait, stays,
    mana_value)`` for :func:`_lasting`: a turn later where it is made tapped or
    is a creature whose mana asks its {T} (CR 302.6); a mana creature token on
    the mana-creature curve, any other on the general one; one the card's own
    text removes as it leaves lasts as long as the card, read from the turn it
    is made."""
    wait = 1 if link.tapped or (link.creature and link.tap) else 0
    stay: Stays = "mana_creature" if link.creature else "other"
    maker: float | None = None
    if link.leaves_with_maker:
        stay, maker = stays_as(card), printed_value(card)
    return wait, stay, maker


def _had_a_use(
    link: ManaLink,
    board: Board,
    share: UseShare,
    asked: float,
    card: dict | None = None,
    deck: ManaDeck | None = None,
) -> Callable[[int], float]:
    """:func:`_each_use` in mana that had a use for a kind other than mana (a
    source of mana is its net at the turn's share, in :func:`_each_use`
    itself; the design's section 2.1): a land put onto the battlefield (2.2),
    the lands it nets past the lands the same use gives up, each later turn
    it stays at that turn's share, from the turn after it arrives (the run
    counts out the lands that arrived that turn), less the mana the use asks
    only as far as it would have had a use (the owner's decision 24 of
    2026-12-16: never in full, never nothing): each asked mana at the seam's
    forced share on the turn it is paid (:func:`tapped_price_on`'s ``use``, the
    price of a mana a tapped land withholds; stated: Burnished Hart's {3}). A
    mana token that stays (the design's 2.4: a Meteorite, a mana creature token)
    reads as a source of mana (2.1): each turn it is there, its mana at that
    turn's share, less the mana the use asks as a land put's; a token that spends
    itself is read as a stock by :func:`_held_tokens`, not here. Any other kind
    reads nothing here (``mana_use`` gives it its slice's word). An extra land
    play or a land put from the hand reads the land lead (:func:`_land_lead`)."""
    if is_early_land(link):
        return (lambda _turn: 0.0) if card is None else _land_lead(link, card, board)
    if is_lander(link):
        return _lander_put(link, board, share, asked, card)
    if link.kind == "land" and link.from_zone != "Hand":

        def lands(turn: int) -> float:
            kept = _amount(link, board, turn, card) - link.lands_lost
            return _lasting(turn, board, 1, "land", per_turn=lambda at: share(at, kept))

        return lambda turn: lands(turn) - asked * tapped_price_on(turn, "use")
    if link.kind == "token" and not link.spends_itself and card is not None:
        own_in = _own_mana_in(link, card)
        asked += _land_drop(link, card)
        wait, stay, maker = _token_stay(link, card)

        def stays(turn: int) -> float:
            mana = _amount(link, board, turn, card, deck) - own_in
            return _lasting(
                turn,
                board,
                wait,
                stay,
                mana_value=maker,
                per_turn=lambda at: share(at, mana),
            )

        return lambda turn: stays(turn) - asked * tapped_price_on(turn, "use")
    return lambda _turn: 0.0


def is_lander(link: ManaLink) -> bool:
    """A Lander token (CR 111.10u): its own use asks mana and puts a basic land onto
    the battlefield tapped, so it makes no mana itself (``net`` unread)."""
    return link.kind == "token" and link.net is None and link.basic


def _lander_put(
    link: ManaLink,
    board: Board,
    share: UseShare,
    asked: float,
    card: dict | None,
) -> Callable[[int], float]:
    """A Lander made on a turn, in mana that had a use: read on your next turn
    (stated; in the games that reach it), a land put tapped from then
    (:func:`_had_a_use`'s land put), less the mana its use asks at the forced share
    of that turn. The use is its controller's choice (CR 117.1b), so never below 0.
    ``asked``, what making it costs past a spell's own cost (:func:`_each_use`), is
    taken off after that floor, at the turn it is made."""
    own_in = _own_mana_in(link, card or {})
    reaches = board.reaches

    def put(turn: int) -> float:
        at = turn + 1
        if at >= len(reaches) or reaches[at] <= 0 or reaches[turn] <= 0:
            return 0.0
        lands = _amount(link, board)
        gained = _lasting(at, board, 1, "land", per_turn=lambda on: share(on, lands))
        paid = own_in * tapped_price_on(at, "use")
        return max(0.0, gained - paid) * reaches[at] / reaches[
            turn
        ] - asked * tapped_price_on(turn, "use")

    return put


#: The land lead's two kinds of early land (``data/land_lead.json``; ADR-0070's
#: amendment "extra land plays: the land lead"): one play or put made once, as a
#: spell resolves or as the card enters; and a static extra land play each turn.
LEAD_ONCE = "once"
#: Row R2M.G4: a land put only if the card looked at off a library is one.
LOOKED_LAND_ROW = "R2M.G4"
LEAD_STATIC = "static"


def is_early_land(link: ManaLink) -> bool:
    """An extra land play (CR 305.2, 505.6b) or a land card put from your hand
    (CR 305.4: not a land played): a land played early, as the land lead reads it."""
    return link.kind == "land_play" or (
        link.kind == "land" and link.from_zone == "Hand"
    )


def lead_kind(link: ManaLink) -> str:
    """The land lead's kind of an early land (:func:`is_early_land`), yours alone, a
    fixed number of plays, no condition, nothing it watches or gives up:
    :data:`LEAD_STATIC` for a static extra land play each of your turns;
    :data:`LEAD_ONCE` for a play or put a spell or the card's own entering makes,
    counted once (the run's one-shot: a cast on your own turn); ``""`` for every
    other (a repeating, event-opened or paid use: no cell is measured on its kind,
    the coordinator's G240)."""
    if (
        not is_early_land(link)
        or link.whose == "each"
        or link.x
        or link.open_count
        or link.amount is None
        or link.conditional
        or link.unpriced
        or link.lands_lost
    ):
        return ""
    if link.kind == "land_play" and link.delivery == "static":
        return LEAD_STATIC
    if link.delivery in ("spell", "triggered:enters") and not link.repeatable:
        return LEAD_ONCE
    return ""


def lead_cells(link: ManaLink) -> Mapping[str, Any] | None:
    """The land lead's cells for ``link``'s kind and number of plays (``None``: the
    lead has none: :func:`lead_kind` empty, or more plays at once than the run
    measured)."""
    kind = lead_kind(link)
    if not kind or link.amount is None:
        return None
    return land_lead_input()[kind].get(str(round(link.amount)))


def _land_lead(link: ManaLink, card: dict, board: Board) -> Callable[[int], float]:
    """An early land's mana that had a use, per use on a given own turn, read off
    the land lead (``impact.land_lead_input``; slice M3; G236, G261, G267): the
    lead's lands in play on each later own turn u that had a use (the run's joint
    of the lead and the seam), on the games that reach u and the lands still in
    play (:func:`_lasting`: the board's own reaches and land stay, decision 14).
    Once (:data:`LEAD_ONCE`): the made plays per cast on that turn times the lead
    per made play, by the hand's mix of lands before the drop; a land put tapped
    reads nothing on its own turn (G236's odd offer 1). Static
    (:data:`LEAD_STATIC`): the increment of the lead the source's being out on
    that turn owes, by the turn it arrived (``impact.arrival_profiles``, the share
    of the copies out that turn from each arrival; an arrival past the cells' last
    reads the last by its offsets, stated). Every cell past the play's own turn is
    STATED; the cells are limited's, CARRIED to Brawl and Commander."""
    cells = lead_cells(link)
    if cells is None:
        return lambda _turn: 0.0
    if lead_kind(link) == LEAD_ONCE:
        return _lead_once(cells, 1 if link.tapped else 0, board)
    return _lead_static(cells, link, card, board)


def _lead_once(
    cells: Mapping[str, Any], wait: int, board: Board
) -> Callable[[int], float]:
    """:func:`_land_lead` for one play or put: on own turn ``turn``, the made
    plays per cast times, for each bucket of lands in hand, its share of the made
    plays times the lead's mana that had a use per made play over the turns from
    ``turn`` (``wait`` later: a land put tapped)."""
    lead, per_cast = cells["lead"], cells["per_cast"]
    last = max(int(turn) for turn in per_cast)

    def worth(turn: int) -> float:
        made = str(min(turn, last))

        def bucket_lead(bucket: str) -> float:
            row = lead[bucket][made]
            return _lasting(turn, board, wait, "land", per_turn=lambda at: row[str(at)])

        cast = per_cast[made]
        return cast["made"] * sum(
            share * bucket_lead(bucket) for bucket, share in cast["mix"].items()
        )

    return worth


def _lead_static(
    cells: Mapping[str, Any], link: ManaLink, card: dict, board: Board
) -> Callable[[int], float]:
    """:func:`_land_lead` for a static extra land play: on own turn ``turn``, over
    the copies out that turn by the turn each arrived, the lead's mana that had a
    use on each later turn u with the source out through ``turn`` less through the
    turn before (the run's increment q)."""
    wait, _share = _wait(link, board)
    profiles = arrival_profiles(printed_value(card), board, _stays(card, link), wait)
    out: dict[int, list[tuple[int, float]]] = {}
    for arrived, weights in profiles:
        for turn, weight in weights:
            if weight:
                out.setdefault(turn, []).append((arrived, weight))
    last = max(int(arrived) for arrived in cells)

    def lead(arrived: int, through: int, at: int) -> float:
        if through < arrived:
            return 0.0
        shift = max(0, arrived - last)
        return cells[str(arrived - shift)][str(through - shift)][str(at - shift)]

    def worth(turn: int) -> float:
        held = out.get(turn, [])
        total = sum(weight for _arrived, weight in held)
        if not total:
            return 0.0
        return (
            sum(
                weight
                * _lasting(
                    turn,
                    board,
                    0,
                    "land",
                    per_turn=lambda at, arrived=arrived: (
                        lead(arrived, turn, at) - lead(arrived, turn - 1, at)
                    ),
                )
                for arrived, weight in held
            )
            / total
        )

    return worth


def holds_itself(link: ManaLink) -> bool:
    """A mana token that spends itself (a Treasure, Gold; CR 111.10a), or a
    permanent whose own ability is a Treasure's (:func:`spent_as_a_treasure`):
    read in mana that had a use as a stock held from turn to turn
    (:func:`_held_tokens`)."""
    return (link.kind == "token" and link.spends_itself) or spent_as_a_treasure(link)


#: What phase calls the count of the cards a permanent exiled (CR 607.2a).
_EXILED_WITH_IT = "CardsExiledBySource"


def _exiled_with_it(link: ManaLink, card: dict, board: Board) -> float | None:
    """The chance the card exiled a card of your hand with its other ability, where that
    is what the mana's condition asks (Ugin's Labyrinth); ``None`` for any other."""
    if _EXILED_WITH_IT not in link.condition:
        return None
    from mtg_utils._analysis.links.draw_impact import exiled_with_it

    return exiled_with_it(card, board)


def spent_as_a_treasure(link: ManaLink) -> bool:
    """A permanent's own ability of a Treasure's structure (the coordinator's
    G200 of 2026-12-16; CR 111.10a: "{T}, Sacrifice this token: Add one mana of
    any color."): an activated ability whose cost taps the permanent and spends
    it, asking no mana, that adds one mana and nothing the link's facts qualify
    (no restriction, condition, count or X), on the card's own front face (not
    granted, not reached by transforming): Lotus Petal. A creature that spends
    itself for mana (Goldhound) is a body as well, never this kind."""
    return (
        link.kind == "mana"
        and link.delivery == "activated"
        and not link.repeatable
        and link.tap
        and link.spends_itself
        and link.amount == 1
        and link.mana_in == 0
        and not link.creature
        and not link.back_face
        and not link.restricted
        and not link.conditional
        and not link.counted
        and not link.x
    )


def _opponents_turns(link: ManaLink, board: Board) -> float:
    """The share of a link's uses made on an opponent's turn, where the rules
    give its rate by a player's draw (``ManaLink.rated_by``; CR 504.1: the
    active player draws in each draw step): an opponent's draw, every use
    (Smothering Tithe); each player's, all but yours. A token made then is held
    from your next own turn (the design's 2.4)."""
    if link.rated_by == "draws:opponents":
        return 1.0
    if link.rated_by == "draws:each":
        return board.opponents / (board.opponents + 1)
    return 0.0


@dataclass(frozen=True)
class _CastOn(Arrival):
    """The arrival of one cast: the copy comes out on own turn ``cast`` in every
    game that reaches it, a use that waits for more mana than the card's
    ``mana_value`` (an activation asking more, an Equipment's equip) on the later
    of that turn and the first it can be paid (Dan's decision of 2026-11-29: "the
    card cast on an earlier turn"). :func:`_held_by_cast` reads a token maker's
    stock one cast at a time through it; the board's own table stays in ``rows``,
    so every read that asks whether the board has one answers as before."""

    cast: int = 1
    mana_value: float = 0.0

    def turns(
        self, mana_value: float, reaches: tuple[float, ...], cls: str = ""
    ) -> tuple[tuple[int, float], ...]:
        turn = self.cast
        if math.ceil(mana_value) > math.ceil(self.mana_value):
            turn = max(turn, self.first(mana_value))
        return ((turn, 1.0),) if turn < len(reaches) and reaches[turn] > 0 else ()

    def mean_turn(
        self, first: float, reaches: tuple[float, ...], cls: str = ""
    ) -> float:
        turns = self.turns(first, reaches, cls)
        return float(turns[0][0]) if turns else first


@functools.cache
def _cast_on(board: Board, cast: int, mana_value: float) -> Board:
    """``board`` with its card cast on own turn ``cast`` (:class:`_CastOn`)."""
    pinned = _CastOn(
        name=f"cast on {cast}",
        rows=board.arrival.rows,
        cast=cast,
        mana_value=mana_value,
    )
    return replace(board, arrival=pinned)


def _held_by_cast(
    link: ManaLink,
    card: dict,
    board: Board,
    when: float,
    stays: Stays,
    held: HeldShare,
    deck: ManaDeck | None = None,
    chance: float = 1.0,
    *,
    gross: bool = False,
) -> float:
    """A token that spends itself read PER CAST (the coordinator's G199 of
    2026-12-16): under the stated hazard the expectation is the mean of the
    stock's spending over the casts, never the spending of the mean stock, so
    each cast turn of the card (``Board.arrival``, as :func:`uses` reads it) is
    one stock holding every use of that cast (:func:`_held_tokens` on the board
    of that cast, :func:`_cast_on`), weighted by the share of games that cast it
    then; a card cast on one turn only (on curve) reads as before. Within one cast a
    use that comes once, on one of several turns, is a stock of its own on each (There
    and Back Again's fourteen Treasures, as its Dragon dies). A line's own count
    (:func:`used`) is of all casts together: a repeating one raises or lowers each
    cast's uses alike, so that all of them add up to the count. That of a trigger handed
    to the creature the card is on (``impact.given_fires``) is held once, on its own
    turns (the mean stock: HIGH by a hundredth for a Treasure at each attack)."""
    handed = link.given_event is not None
    if handed and own_counts.where_read(card, link, board).own_use is not None:
        whole = uses(link, when, as_it_ends(card, link, board), stays)
        made = tuple((turn, count) for turn, count in whole if count)
        return _held_tokens(link, card, board, made, held, deck, chance, gross=gross)

    def turn_by_turn(
        at: Board,
        profile: Sequence[tuple[int, float]],
        priced: Board | None = None,
    ) -> float:
        """Each turn of ``profile`` as a stock of its own: it is used on one of them,
        and every token it makes comes then."""
        return sum(
            count
            / board.reaches[turn]
            * _held_tokens(
                link,
                card,
                at,
                ((turn, board.reaches[turn]),),
                held,
                deck,
                chance,
                gross=gross,
                priced=priced,
            )
            for turn, count in profile
            if count and board.reaches[turn] > 0
        )

    plain = sum(n for _t, n in uses(link, when, as_it_ends(card, link, board), stays))
    counted = used(link, card, board, when, stays)
    by_cast = link.repeatable or link.counted  # an amount counted by the cast's turn
    if link.own_use is not None and not (by_cast and plain):
        # one use a cast, each on its counted turn, is one stock
        return turn_by_turn(board, counted)
    casts = [
        (share, at, uses(link, when, as_it_ends(card, link, at), stays))
        for cast, share in board.arrival.turns(
            when, board.reaches, arrival_class(stays)
        )
        for at in (_cast_on(board, cast, when),)
    ]
    made = sum(n for _t, n in counted)
    times = 1.0
    if made != plain:
        whole = sum(share * n for share, _at, used_so in casts for _t, n in used_so)
        times = made / whole if whole else 1.0
    total = 0.0
    for share, at, used_so in casts:
        profile = tuple((turn, n * times) for turn, n in used_so if n)
        if profile and not by_cast:
            # used once, on one of several turns (its token's death): never a part of
            # the batch on each, which would all find a use
            total += share * turn_by_turn(at, profile, board)
        elif profile:
            total += share * _held_tokens(
                link, card, at, profile, held, deck, chance, gross=gross, priced=board
            )
    return total


def _held_tokens(
    link: ManaLink,
    card: dict,
    board: Board,
    profile: Sequence[tuple[int, float]],
    held: HeldShare,
    deck: ManaDeck | None = None,
    chance: float = 1.0,
    *,
    gross: bool = False,
    priced: Board | None = None,
) -> float:
    """A token that spends itself in mana that had a use (the design's 2.4): the
    tokens each use makes (:func:`uses`' profile, the delivery machinery
    :func:`mana_made` reads), on the turn it makes them or, made on an
    opponent's turn, from your next own turn (:func:`_opponents_turns`) in the
    games that reach it, held as one stock (``held``), less the mana each use
    asks only as far as it would have had a use (the owner's decision 24: the
    seam's forced share on the turn it is paid, as a land put's). A use's
    ``chance`` (the one condition value
    for a condition or another player's choice, an outcome's chance) scales the
    tokens PUT IN the stock, each use its own draw, never the stock's output
    (G199: Smothering Tithe's "unless they pay"); what it asks is scaled the
    same, as before. A use its controller chooses (:func:`chooses`) whose own
    tokens are worth less than what it asks is declined: nothing, as
    :func:`_declined` reads a use in mana that had a use. ``gross``: nothing is taken
    off for what a use asks, and no stock is played out: each token made is mana as
    often as the card's Treasures were counted spent
    (``mana_use.is_kept_for_later``: uses that were counted). ``priced``: the board
    what a use asks is read on, where ``board`` is one cast's (:func:`_cast_on`): a
    prepared spell's copy is priced by the arrival it was read apart on."""
    if gross:
        # uses that were counted: of the tokens they make, the share counted spent
        spent, _own = own_counts.treasures_spent(card)
        return spent * sum(
            chance * _amount(link, board, turn, card, deck) * count
            for turn, count in profile
        )
    own_in = _own_mana_in(link, card)
    priced = board if priced is None else priced
    asked = _asked(link, card, priced) + _land_drop(link, card)
    later = _opponents_turns(link, board)
    made: list[tuple[int, float]] = []
    paid = 0.0
    for turn, count in profile:
        mana = _amount(link, board, turn, card, deck) - own_in
        cost = chance * asked * tapped_price_on(turn, "use")
        reach = board.reaches[turn] if turn < len(board.reaches) else 0.0
        nxt = board.reaches[turn + 1] if turn + 1 < len(board.reaches) else 0.0
        # one made on an opponent's turn is held only in the games that reach
        # your next turn, as the stock carried there is
        batch = [
            (turn, chance * mana * (1 - later)),
            (turn + 1, chance * mana * later * (nxt / reach if reach > 0 else 0.0)),
        ]
        batch = [(at, got) for at, got in batch if got]
        if _may_decline(link, card, priced) and (
            reach <= 0
            # the use's own tokens alone, in the games that reach its turn
            or held([(at, got * reach) for at, got in batch]) < cost * reach
        ):
            continue
        made += [(at, count * got) for at, got in batch]
        paid += count * cost
    return held(made) - paid


def _front_is_land(card: dict) -> bool:
    """Whether the card's front face is a land (Havengul Laboratory): a back
    face's mana is then the same land's, past the same land drop."""
    faces = card.get("card_faces") or [card]
    return "Land" in str(faces[0].get("type_line") or "").partition("//")[0]


def _land_drop(link: ManaLink, card: dict) -> float:
    """The land drop a use's worth (:func:`_each_use`) takes off: a land's own
    mana is what it adds past the one mana its land drop gives that turn
    (:data:`LAND_DROP`), and a token a land's ability makes by tapping it
    (:func:`_of_the_tap`) spends that tap, so it too is worth what it adds
    past the mana the land would have made ("{3}, {T}: Create a tapped
    Vibranium token" beside "{T}: Add {C}" — The Great Mound). A land reached
    only by transforming was never a land drop."""
    if not link.land_source or (link.back_face and not _front_is_land(card)):
        return 0.0
    spends_the_tap = link.kind == "token" and _of_the_tap(link)
    return LAND_DROP if link.kind == "mana" or spends_the_tap else 0.0


def _of_the_tap(link: ManaLink) -> bool:
    """Whether ``link`` is one of the card's abilities that tap it, one use a
    turn between them (``deaths.ability_key``'s ``tap``; CR 107.5: "A
    permanent that's already tapped can't be tapped again to pay the
    cost")."""
    return link.ability.partition("|")[2] == "tap"


def _declined(
    link: ManaLink,
    card: dict,
    board: Board,
    *,
    gross: bool = False,
    deck: ManaDeck | None = None,
    share: UseShare | None = None,
) -> Callable[[int], float]:
    """What declining a use its controller chooses (:func:`chooses`) leaves on
    a turn, on :func:`_each_use`'s footing. A land's own ability that taps it
    (:func:`_of_the_tap`) is worth what it adds past the land drop
    (:func:`_land_drop`), so declining it leaves the land's best other use
    of the same tap whose worth is past the drop too ("{T}: Add {C}", worth
    0 — Nykthos, Shrine to Nyx), or, where it has none, a land that makes
    nothing: minus the drop (Cabal Coffers, whose one ability is "{2}, {T}:
    Add {B} for each Swamp you control"). The other use is one there to be
    made on every turn the land is (:func:`_every_turn`): not one a
    condition gates or that counts once (Urza's Tower's "add {C}{C}{C}
    instead"), nor one asking more than the tap, which :func:`uses` makes
    only as often as what it asks is there (Phyrexian Tower's "{T},
    Sacrifice a creature: Add {B}{B}", Castle Garenbrig's "{2}{G}{G}, {T}:
    Add six {G}"). Anything else leaves nothing: 0. With ``share`` (mana
    that had a use) nothing either: a land's other use of its tap is its own
    link, read apart, and mana that had a use reads a land's own mana as
    nothing past its land drop (its extra is slice M5's, ``mana_use``), so a
    use is floored at 0 (the design's section 2.7)."""
    drop = _land_drop(link, card)
    if share is not None or not drop or not _of_the_tap(link):
        return lambda _turn: 0.0
    others = [
        _each_use(other, card, board, gross=gross, deck=deck)
        for other in counted_links(card)
        if other != link
        and other.ability == link.ability
        and _land_drop(other, card)
        and _every_turn(other, board)
    ]
    if not others:
        return lambda _turn: -drop
    return lambda turn: max(-drop, *(each(turn) for each in others))


def _every_turn(link: ManaLink, board: Board) -> bool:
    """Whether ``link`` can be used each of your turns its card is out, as
    :func:`uses` counts it: repeatable, every cost and limit read
    (``unpriced`` empty), what it watches read by the board, asking nothing
    past its tap (no mana, no X, no creature, land or other supply given
    up), and nothing gating it — no condition, no second copy to discard, no
    other face, no cast from another zone, no counters it runs out of, no
    count to wait for."""
    return (
        _repeats(link, board)
        and link.mana_in == 0
        and not (
            link.x
            or link.sacrifices
            or link.spends
            or link.lands_lost
            or link.conditional
            or link.needs_copy
            or link.back_face
            or link.cast_elsewhere
            or link.opponent_pays
            or link.delay
        )
        and link.counter_uses is None
    )


def land_losses(card: dict, board: Board, *, cast_on: float | None = None) -> float:
    """The mana the card's own text costs its controller over a game by taking
    their lands apart from any one use (``links.mana.card_land_costs``): on
    entering, once, in the games that reach the cast turn (Lotus Field's two
    lands, Lotus Vale's entering cost, a bounce land's returned land, Coral
    Atoll's "unless you return an untapped Island"); on leaving, in the share
    of games the card leaves play each turn (Molten Man's "When Molten Man
    leaves the battlefield, sacrifice a land": what it fetched is counted over
    the turns it stays); and at a step of each of your turns while it is out
    (The Gitrog Monster's upkeep land). Each land would have given a mana each
    of your turns from the next, or from that turn where it has to be
    untapped (Lotus Vale's "sacrifice two untapped lands instead")."""
    when = printed_value(card) if cast_on is None else cast_on
    stays = stays_as(card) if "Land" not in str(card.get("type_line") or "") else "land"
    total = 0.0
    for cost in card_land_costs(card):
        if cost.when == "enters":
            profile = own_casts.enters(card, board) or (
                (board.arrival.first(when), cast_by(when, board)),
            )
        elif cost.when == "leaves":
            profile = leave_turns(when, board, stays)
        else:
            profile = turn_weights(when, board, stays)
        # lands that must be untapped give no mana the turn they go
        wait = 0 if cost.untapped else 1
        total += cost.lands * sum(
            count * _lasting(turn, board, wait, "land") for turn, count in profile
        )
    return total


def card_use_turns(
    link: ManaLink, card: dict, board: Board
) -> tuple[tuple[int, float], ...]:
    """When the mana number uses ``link`` over a game, ``(own turn, uses)`` per seen
    copy (:func:`uses`), on the link's own reading: before the count-once ceiling, the
    wait a summoning-sick use takes and the chances of a use; at the line's own count
    where ``board`` reads one."""
    link = own_counts.on(card, link, board)
    return used(link, card, board, printed_value(card), stays_as(card))


def link_mana(
    link: ManaLink,
    card: dict,
    board: Board,
    *,
    cast_on: float | None = None,
    gross: bool = False,
    deck: ManaDeck | None = None,
    share: UseShare | None = None,
    held: HeldShare | None = None,
) -> float:
    """The extra mana ``link`` is expected to give ``card``'s controller over
    a game: each use (:func:`uses`) at what it is worth from its turn on (no
    less than what declining it leaves where its controller chooses it,
    :func:`chooses`, :func:`_declined`),
    times the one condition value ``Board.conditional`` where a stated
    condition gates it, whoever's it is (as a removal link's ``_chance``), or
    another player decides it (``ManaLink.opponent_pays``: "each opponent may
    create a Treasure token. For each opponent who does, you create a
    Treasure token." — Tempting Contract; the owner's ruling "one value for
    every condition", "another player's choice"),
    none where it waits on a cast from another zone than the hand
    (``ManaLink.cast_elsewhere``), less the lands the card's own text takes
    (:func:`land_losses`), each route of a use that waits out summoning
    sickness at its weight (``impact.wait_routes``). None where the mana is
    another player's.
    ``cast_on`` takes the card as cast on that turn rather than its mana
    value's, and ``gross`` leaves the mana a use asks on (both for a
    measurement: casts on later turns, every mana spent counted); ``deck``
    what is known of the deck the card is in (:class:`ManaDeck`); ``share``
    reads it in mana that had a use (:data:`UseShare`; ``mana_use``), and
    ``held`` a token that spends itself there as a stock (:data:`HeldShare`)."""
    link = _tapped_by_its_own(link, card)
    if _is_tapped_entry(link):
        return tapped_entry_price(link, card, board)
    return (
        sum(
            weight * (once if again is None else min(once, again))
            for weight, once, again in _route_reads(
                link,
                card,
                board,
                cast_on=cast_on,
                gross=gross,
                deck=deck,
                share=share,
                held=held,
            )
        )
        or 0.0
    )


def link_once_and_again(
    link: ManaLink,
    card: dict,
    board: Board,
    *,
    deck: ManaDeck | None = None,
    share: UseShare | None = None,
    held: HeldShare | None = None,
) -> tuple[float, float | None]:
    """:func:`link_mana`'s two readings of ``link``, before the count-once
    ceiling takes the smaller: counted once, and repeating at its own rate
    (``None`` where a route has no such reading), each route at its weight.
    ``impact.upgrade_worths`` reads the ceiling on what an "instead" upgrade
    adds from them (the owner's ruling G57)."""
    once = again = 0.0
    rated = True
    for weight, one, more in _route_reads(
        link, card, board, deck=deck, share=share, held=held
    ):
        once += weight * one
        if more is None:
            rated = False
        else:
            again += weight * more
    return once, (again if rated else None)


def _route_reads(
    link: ManaLink,
    card: dict,
    board: Board,
    *,
    cast_on: float | None = None,
    gross: bool = False,
    deck: ManaDeck | None = None,
    share: UseShare | None = None,
    held: HeldShare | None = None,
) -> list[tuple[float, float, float | None]]:
    """Each route of a use of ``link`` (``impact.wait_routes``): its weight,
    its mana counted once and repeating at its own rate (``None`` where it has
    no such reading); none where the mana is another player's or waits on a
    cast from another zone than the hand."""
    if not counts_as_yours(link) or link.cast_elsewhere:
        # another player's, or gated on a cast from another zone than the
        # hand, which the cast counted never is
        return []
    sunburst = isinstance(link.counter_uses, int) and link.counter_uses < 0
    if sunburst and "{X}" not in (card.get("mana_cost") or ""):
        # counters it enters with by the colours spent to cast it (sunburst —
        # Pentad Prism): no more than its mana value
        link = replace(link, counter_uses=max(1, math.ceil(printed_value(card))))
    if not link.opponent_pays:
        link = gates.on(link, card)
    link = own_counts.on(card, fed.on(link, card, board), board)
    stays = _stays(card, link)
    when = printed_value(card) if cast_on is None else cast_on
    each_use = grave_land(
        link,
        card,
        board,
        _each_use(link, card, board, gross=gross, deck=deck, share=share),
    )
    worth: Callable[[int], float] = each_use
    if _may_decline(link, card, board):
        declined = _declined(link, card, board, gross=gross, deck=deck, share=share)

        def floored(turn: int) -> float:
            return max(declined(turn), each_use(turn))

        worth = floored

    def made(read: ManaLink) -> float:
        # a second copy of the card to discard, as often as a game sees one
        copy = board.second_copy() if read.needs_copy else 1.0
        chance = 1.0
        if link.if_it_is_one:
            chance *= ck.off_the_top((ck.LAND,)) * qp.factor(qp.row(LOOKED_LAND_ROW))
        if read.again:
            # the second search, where you are still behind with the first one's land:
            # no file counts two lands behind, so the ladder's step
            chance *= 1 + qp.step("sometimes")
        if read.in_place:
            chance *= 1 - board.conditional
        elif as_it_turns_over(read, card, board) is not None:
            pass  # what it asks was met where the other face came up
        elif read.conditional or read.opponent_pays:
            # a condition, or another player's decision, at the one value
            # (the owner's ruling "one value for every condition": "another
            # player's choice"; record fixes, part five, fix 8)
            exiled = _exiled_with_it(read, card, board)
            chance *= board.conditional if exiled is None else exiled
        # each exclusive outcome the number weighs: this arm its chance (the
        # removal number's reading, ``impact.outcomes_chance``)
        chance *= outcomes_chance(
            read,
            board,
            WEIGHED,
            reads_its_own_doing=read.opponent_pays or read.if_it_is_one,
        )
        if read.lent_waits and read.own_use is None:
            # a permanent hands it out on any turn it stands, not as it arrives
            often = replace(read, unpriced=()) if read.repeatable else read
            lent = used(often, card, board, when, stays)
            own = own_counts.followed_up(card, read, board)
            comes = sum(n * comes_that_turn(read.lent_waits, t, own) for t, n in lent)
            chance *= comes / (sum(n for _t, n in lent) or 1)
        if share is not None and held is not None and holds_itself(read):
            # a token that spends itself: every use of a cast held as one stock
            # (the design's 2.4), each use's chance on the tokens put in (G199)
            return copy * _held_by_cast(
                read, card, board, when, stays, held, deck, chance, gross=gross
            )
        profile = used(read, card, board, when, stays)
        if read.taps_made_land:
            there = standing_land(board, when, stays)
            profile = tuple((turn, count * there(turn)) for turn, count in profile)
        if read.crewed_by:
            # how often it IS crewed, counted, not how often the board could crew it
            crewed = float(vehicle_crew_input()["share"])
            profile = tuple((turn, count * crewed) for turn, count in profile)
        if share is not None:
            # in mana that had a use, a turn of no use reads nothing (and notes
            # no input of the share's)
            profile = tuple((turn, count) for turn, count in profile if count)
        return copy * chance * sum(count * worth(turn) for turn, count in profile)

    def readings(route: ManaLink) -> tuple[float, float | None]:
        repeating = _at_its_rate(route, board, stays)
        if repeating is not None:
            repeating = own_counts.at_its_rate(route, repeating)
            if route.own_use and route.own_use.holds and not route.conditional:
                # the word on "whenever equipped creature ..." is in the count
                repeating = replace(repeating, conditional=False)
        # counting once is a ceiling (the owner's ruling of 2026-12-02)
        return made(route), (None if repeating is None else made(repeating))

    # each route of a use that waits out summoning sickness at its weight
    return [
        (weight, *readings(read))
        for weight, read in wait_routes(link, board, link.skip_wait)
    ]


def _at_its_rate(link: ManaLink, board: Board, stays: Stays) -> ManaLink | None:
    """``link`` read repeating at its own rate (``impact.repeat_reading``),
    or ``None`` where there is no such reading or :func:`uses` still counts
    it once (a face reached by transforming, a use on the card's leaving, a
    watched narrowing the board has no share for)."""
    if link.back_face or on_its_leaving(link, stays) or not board.reads(link.watched):
        return None
    return repeat_reading(
        link,
        link.unpriced,
        # a mana ability is read each turn, as paying for itself, never at
        # the use-rate table: no measured rate (a loyalty ability's is the
        # rules', CR 606.3)
        use_kind="",
        # its own combat, a land of yours, a creature of yours leaving, a
        # player drawing (the rules' rate); an enchanted land's tap is stated
        event_rated=bool(
            link.combat
            or link.landfall
            or link.rate_event
            or link.rated_by.startswith("draws:")
        ),
    )


def mana_impact(
    card: dict,
    board: Board,
    *,
    accepts: Callable[[ManaLink], bool] | None = None,
    deck: ManaDeck | None = None,
) -> tuple[float, ManaLink | None]:
    """The card's extra mana over a game and its largest link: the best of
    its counted links (:func:`counted_links`) within each ability, added over
    its separate abilities (a mana ability and a land search), the best of
    its faces (``impact.sum_by_ability``; Dan's decision, 2026-11-30), less
    the lands the card's own text takes (:func:`land_losses`), once; no less
    than 0, then less the price of a land's own tapped entry
    (:func:`tapped_entries_price`), the one part that reads below 0: the
    mana a tapped land drop costs (ADR-0070's amendment "the price of a land
    entering tapped"). A card with an Adventure or an Omen: each half at its own
    counted casts, of the same copies (``faces.reads``)."""
    from mtg_utils._analysis.links import faces

    apart = card.get("layout") == "adventure" or is_split(card)
    if apart and (halves := faces.reads(card, board)):
        got = [
            mana_impact(one.card, one.board, accepts=accepts, deck=deck)
            for one in halves
        ]
        best = max(got, key=lambda pair: pair[0])
        return faces.joined(halves, [each for each, _link in got]), best[1]
    counted = counted_links(card, accepts=accepts)
    tapped = [link for link in counted if _is_tapped_entry(link)]
    links = [link for link in counted if not _is_tapped_entry(link)]
    # a land's tapped entry: a cost of its land drop, never a use its
    # controller chooses, so added past the floor below (the part the floor
    # reads stays as it was)
    price = tapped_entries_price(tapped, card, board)
    if not links:
        return (price, None)
    scored, combined = links_combined(
        links,
        lambda link: link_mana(link, card, board, deck=deck),
        lambda link: link_once_and_again(link, card, board, deck=deck),
        board,
        card,
    )
    total = combined - land_losses(card, board)
    best = max(scored, key=lambda pair: pair[0])
    return (total + price, best[1]) if total > 0 else (price, None)


def links_combined(
    links: list[ManaLink],
    read: Callable[[ManaLink], float],
    once_and_again: Callable[[ManaLink], tuple[float, float | None]],
    board: Board,
    card: dict,
) -> tuple[list[tuple[float, ManaLink]], float]:
    """A card's links, each read by ``read``, and their total: the best of
    them within each ability, added over its separate abilities, the best of
    its faces (``impact.sum_by_ability``), each exclusive outcome at its
    chance (``impact.outcomes_weighed``), and an "instead" on a repeating
    ability the plain part in full with the ceiling on what the upgrade adds
    (``once_and_again``; the owner's ruling G57). :func:`mana_impact`'s
    combination, shared with the reading in mana that had a use
    (``mana_use``)."""
    scored = [(read(link), link) for link in links]
    weighed = outcomes_weighed(
        upgrade_worths(scored, read, once_and_again), board, WEIGHED, card=card
    )
    return scored, sum_by_ability(
        own_counts.counted_apart(card, weighed, board), event_rate=board.event_rate
    )


def _is_tapped_entry(link: object) -> bool:
    """Whether a counted link is a land's own tapped entry (``mana.TAPPED_ENTRY``)."""
    return getattr(link, "kind", "") == TAPPED_ENTRY


def mana_made(
    card: dict,
    board: Board,
    *,
    accepts: Callable[[ManaLink], bool] | None = None,
    deck: ManaDeck | None = None,
) -> float:
    """The extra mana ``card`` is expected to give its controller over a game
    beyond their land drops (:func:`mana_impact`), in ``deck`` where it is
    known (:class:`ManaDeck`)."""
    return mana_impact(card, board, accepts=accepts, deck=deck)[0]


# ── the price of a land entering tapped ─────────────────────────────────────

#: Which of the measured file's prices the number reads (the owner's decision
#: 1 of 2026-12-16, "As played"; ``data/tapped_land_price.json``'s ``read``):
#: ``as_played``, the share of tapped-land drops spending every mana the other
#: lands made, weighted by the turns tapped lands were really played on
#: (:func:`tapped_drop_turns`); or ``use``, the FORCED price, the share of
#: untapped land drops on which all land mana was spent, over every land drop
#: alike (:func:`land_drop_turns`): the ceiling, printed beside. Read when a
#: price is computed (a ``read`` of ``None``), not bound at import.
TAPPED_PRICE_READ: str = "as_played"
#: The quick pass's rows of a land drop's mana: the land cracked on this turn or the
#: next, and a permanent tapped to keep the land (``data/quick_pass.json``).
WAITS_ROW = "LP.1"
TAPS_ROW = "LP.2"
#: A land found tapped that the same use untaps: with a number of lands of yours, and
#: under anything else (``data/quick_pass.json``).
UNTAPS_ROW, UNTAPS_IF_ROW = "R6.1", "R6.2"


def _read(read: str | None) -> str:
    return TAPPED_PRICE_READ if read is None else read


def tapped_price_on(turn: int, read: str | None = None) -> float:
    """One mana's use on your own turn ``turn`` and the opponent's turn after
    it (a land played tapped untaps at its controller's next untap step, CR
    502.3), in mana per land drop, from ``data/tapped_land_price.json``
    (``card_classify.tapped_land_price``): the read's table
    (:data:`TAPPED_PRICE_READ`), measured on limited's own turns 1..10, the
    run's INFO rows past them, past the last its last value. ``as_played`` at
    own turn 1 reads the file's ``as_played_turn1`` (the owner's decision 23:
    of turn-1 tapped drops of a land that always enters tapped, the share that
    cost a mana with a use, on the hands players held; carried), where the
    file has it, else ``use(1)``, the forced ceiling (stated): the as-played
    table's turn 1 is 1 by construction (L(1) - 1 = 0), no measurement. The
    forced read (``use``) is the file's ``use`` table on every turn."""
    price = tapped_land_price()["price"]
    as_played = _read(read) == "as_played"
    if as_played and turn <= 1 and "as_played_turn1" in price:
        return float(price["as_played_turn1"]["pooled"])
    table = price["as_played" if as_played and turn > 1 else "use"]
    turns = sorted(int(t) for t in table)
    return float(table[str(min(max(turn, turns[0]), turns[-1]))])


def tapped_drop_turns() -> tuple[tuple[int, float], ...]:
    """``(turn, q)``: the share of unconditional tapped-land drops made on own
    turn ``t`` (the file's ``tapped_drop_share``: K1 drops on the held-out cut,
    own turns 1..20; measured on limited, carried to Brawl and Commander): the
    turns tapped lands were really played on, which the as-played price is
    weighted by."""
    share = tapped_land_price()["tapped_drop_share"]
    return tuple(sorted((int(t), float(q)) for t, q in share.items()))


def land_drop_turns(board: Board) -> tuple[tuple[int, float], ...]:
    """``(turn, share)``: the own turn a land card is played on, as the share
    of a game's land drops on that turn: the board's measured land-drop rate
    (``Board.land_drop_on``) times the share of games that reach it
    (``Board.reaches``), over their sum (stated: a land is any one of the
    game's land drops, as likely the one played on a late turn as an early
    one; the board says when land drops are made, not which land)."""
    weights = [
        (turn, board.land_drop_on(turn) * board.reaches[turn])
        for turn in range(1, len(board.reaches))
    ]
    total = sum(weight for _turn, weight in weights)
    if total <= 0:
        return ()
    return tuple((turn, weight / total) for turn, weight in weights if weight > 0)


def _entry_keys(card: dict) -> dict[str, str]:
    """The :func:`card_classify.untapped_key` of each tapped entry of
    ``card``, by the ability key its link carries (``mana.ManaLink.ability``)."""
    return {
        ability_key(tree, entry.index, entry.unit): untapped_key(entry)
        for tree in trees_for(dict(card))
        for entry in tapped_entries(tree)
    }


def tapped_entries_price(
    links: list[ManaLink], card: dict, board: Board, read: str | None = None
) -> float:
    """The mana ``card``'s tapped entries cost over a game, negative.

    A counted land's price is a seen copy's: its own plays by turn stand in the place
    of the drops' (``own_casts.plays``), and how often it is played goes in once.

    AS PLAYED (:data:`TAPPED_PRICE_READ`, the owner's decision 1), each kind
    on its own measured rows (the owner's decision 13): a land that always
    enters tapped (``card_classify.ALWAYS``) ``-sum_t q(t) x as_played(t)``
    (:func:`tapped_drop_turns`, :func:`tapped_price_on`); a conditional kind
    (``card_classify.as_played_row``) ``-T_k x sum_t r_k(t) x a_k(t)``: T_k
    its share of drops that entered tapped, r_k(t) the turn mix of those
    TAPPED drops (the chance of entering tapped is already in it, so it is
    never multiplied by ``1 - u(t)`` again), a_k(t) the as-played share on
    them (a thin turn cell the kind's share pooled over its turns 2..20, the
    file's own reading); own turn 1 reads the measured turn-1 cell where the
    file has one for the kind (:func:`_turn_one_price`, carried), else
    ``use(1)`` (stated). A link whose kind has no row carries
    ``mana.AS_PLAYED_WORD`` and prices nothing.

    FORCED (``use``, the ceiling): on each own turn ``t`` the land is played on
    (:func:`land_drop_turns`), the chance it enters tapped, ``1 - u(t)``,
    times that turn's forced price; ``u(t)`` the chance every one of
    ``links`` lets it enter untapped (``card_classify.untapped_on`` of each,
    multiplied, as ``card_classify.untapped_chance`` reads them).

    A link with a word of ``mana.NO_PRICE_WORDS`` (a shock land's, another
    paid skip, a land a card's own text takes a land with) prices nothing
    under either read; a shock land's does where its life was counted
    (:func:`_left_tapped`).

    Beside the land's own entry, never joined with it, a land it fetches tapped and
    what it pays to be kept (:func:`_played_price`)."""
    own = [link for link in links if link.delivery == OWN_ENTRY]
    return _own_entries_price(own, card, board, read) - sum(
        _played_price(link, card, board, read)
        for link in links
        if link.delivery != OWN_ENTRY
    )


def _paid_to_keep(card: dict) -> bool:
    """Whether ``card`` is a land its player pays for as it enters: on own turn 1
    nothing is there to pay with (it enters tapped itself, CR 107.5), so it is
    played from own turn 2 on."""
    return any(
        link.kind == TAPPED_ENTRY and link.verb == KEPT
        for link in card_mana_links(card)
    )


def land_plays(card: dict, board: Board) -> tuple[tuple[int, float], ...]:
    """``(turn, share)``: the own turns a seen copy of ``card``, a land, is played on:
    its own plays where they are counted (``own_casts.plays``), else once, as any land
    drop is (:func:`land_drop_turns`)."""
    own = own_casts.plays(card, board)
    return land_drop_turns(board) if own is None else own


def _played_on(
    card: dict, board: Board, read: str | None
) -> tuple[tuple[int, float], ...]:
    """``(turn, share)``: the own turns the priced land ``card`` is played on, as the
    read weighs them (:func:`tapped_drop_turns`, or every land drop's:
    :func:`land_drop_turns`), or its own plays where they are counted; over own turns 2
    on alone where it is paid for as it enters (:func:`_paid_to_keep`)."""
    own = own_casts.plays(card, board)
    as_played = _read(read) == "as_played"
    turns = own or (tapped_drop_turns() if as_played else land_drop_turns(board))
    if not _paid_to_keep(card):
        return turns
    after = [(turn, share) for turn, share in turns if turn > 1]
    if own:
        return tuple(after)
    total = sum(share for _turn, share in after)
    return tuple((turn, share / total) for turn, share in after)


def _played_price(link: ManaLink, card: dict, board: Board, read: str | None) -> float:
    """The mana that had a use a land drop costs on its turn by ``link``, a
    :data:`~links.mana.TAPPED_ENTRY` that is not its own text's entry, positive.

    A LAND FETCHED TAPPED (Evolving Wilds, Maestros Theater): the price of a land
    that always enters tapped, whole: neither gives mana the turn it is played and
    both do from the next untap step on.

    A LAND THAT TAPS FOR MANA TILL IT IS CRACKED, as counted (``ManaLink.
    till_cracked``, ``land_uses.cracks``): over the own turns such lands go, the share
    that goes times what that turn's mana was worth (own turn 1 a tapped land's price
    there), once for its own mana and once for each mana the crack asks. The turns are
    these lands' own, on every board. A crack nobody counted (``mana.WAITS_WORD``, row
    LP.1), and the forced read of either: cracked on the turn it is played where that
    turn leaves its mana over, else on the next, ``sum_t q(t) x as_played(t) x
    use(t + 1)``, never more than the whole price.

    A LAND FOUND TAPPED THAT THE SAME USE UNTAPS (``mana.UNTAPS_WORD``): the whole
    price on the turns it stays tapped (:func:`_stays_tapped`).

    A LAND BARE OF MANA (``mana.BARE``): that turn's price on each turn from the one it
    is played on that begins with no permanent of a colour out (:func:`_bare_on`).

    A PAYMENT (``mana.KEPT``): the mana paid (a tapped permanent as one land's,
    ``mana.TAPS_WORD``, row LP.2) times the chance the last mana the other lands
    made had a use, which is what as_played(t) counts."""
    turns = _played_on(card, board, read)
    if link.verb == BARE:
        last = max(turn for turn, _share in turns)
        return sum(
            share
            * math.fsum(
                _bare_on(out) * tapped_price_on(out, read)
                for out in range(turn, last + 1)
            )
            for turn, share in turns
        )
    whole = sum(share * tapped_price_on(turn, read) for turn, share in turns)
    if link.verb == KEPT:
        paid = (link.mana_in or 0) * whole
        return paid * qp.factor(qp.row(TAPS_ROW)) if link.unpriced else paid
    if UNTAPS_WORD in link.unpriced:
        return sum(
            share * tapped_price_on(turn, read) * _stays_tapped(link, board, turn)
            for turn, share in turns
        )
    asked = 1 + (link.mana_in or 0)
    if link.till_cracked and _read(read) == "as_played":
        return _times_played(card, board) * (
            asked
            * sum(
                share * (tapped_price_on(turn, read) if cost is None else cost)
                for turn, share, cost in land_uses.cracks(link.mana_in or 0)
            )
        )
    if not link.till_cracked and WAITS_WORD not in link.unpriced:
        return whole
    waited = sum(
        share * tapped_price_on(turn, read) * tapped_price_on(turn + 1, "use")
        for turn, share in turns
    )
    return min(whole, asked * waited) * qp.factor(qp.row(WAITS_ROW))


def _bare_on(turn: int) -> float:
    """The chance that own turn ``turn`` begins with no permanent of yours of a colour:
    no nonland permanent out at the end of the turn before (``board_counts``; stated:
    one with no colour, an artifact, is read as one that has)."""
    if turn <= 1:
        return 1.0
    return dict(having.or_more(board_counts()["nonland"], turn - 1)).get(0, 0.0)


def _stays_tapped(link: ManaLink, board: Board, turn: int) -> float:
    """The chance that the land ``link`` finds tapped on own turn ``turn`` stays so:
    its use untaps it with ``untaps_with`` lands of yours, at the counted share of own
    turns that end with as many (``having``; row R6.1), or under a condition no file
    counts, at the one condition value (row R6.2)."""
    if not link.untaps_with:
        return 1 - qp.factor(qp.row(UNTAPS_IF_ROW))
    met = having.chance(
        having.LANDS, link.untaps_with, board, turn, out=False, itself=False
    )
    return 1 - (met or 0.0) * qp.factor(qp.row(UNTAPS_ROW))


def _times_played(card: dict, board: Board) -> float:
    """How often a seen copy of ``card``, a land, is played, for a price counted a land
    drop with the turns of its kind's drops inside: its own plays, else 1."""
    own = own_casts.plays(card, board)
    return 1 if own is None else sum(share for _turn, share in own)


def _left_tapped(links: list[ManaLink], card: dict, board: Board) -> float:
    """The mana lost by a land that enters tapped unless life is paid
    (``mana.SHOCK_WORD``), on the board such lands were counted on (the owner's
    decision 279), positive: on each own turn it is played on, the share of land drops
    whose mana has a use (``tapped_price_on``'s ``use``) less the share of such lands'
    plays that paid (``land_uses.life_paid``), never below 0. Stated: life is paid only
    where the mana has a use, so every play that paid is one of those (LOW where it was
    paid for nothing). 0 on any other board, where the life is paid whenever the mana
    has a use (his decision 2 of 2026-12-16), and for an amount nobody counted."""
    if not having.counted_on(board):
        return 0.0
    if not any(SHOCK_WORD in link.unpriced for link in links):
        return 0.0
    asked = [
        life_to_enter_untapped(entry.unit)
        for tree in trees_for(dict(card))
        for entry in tapped_entries(tree)
    ]
    paid = land_uses.life_paid(next((life for life in asked if life), None))
    if not paid:
        return 0.0
    return math.fsum(
        share * max(0, tapped_price_on(turn, "use") - paid[min(turn, max(paid))])
        for turn, share in land_plays(card, board)
    )


def _own_entries_price(
    links: list[ManaLink], card: dict, board: Board, read: str | None
) -> float:
    """:func:`tapped_entries_price` of the entries the land's own text states."""
    if lost := _left_tapped(links, card, board):
        return -lost
    keys = _entry_keys(card)
    if _read(read) == "as_played":
        sized = [keys.get(link.ability, "") for link in links if not link.unpriced]
        if not sized:
            return 0.0
        if ALWAYS in sized:
            return -sum(
                q * tapped_price_on(turn, "as_played")
                for turn, q in _played_on(card, board, read)
            )
        if (asked := shown_types(sized[0])) and ck.stands(board):
            return -sum(
                q
                * tapped_price_on(turn, "as_played")
                * (1 - _shown(asked, turn, card, board))
                for turn, q in _played_on(card, board, read)
            )
        # a conditional kind's own measured rows (the land's one entry: no card
        # of the bulk has two)
        row = as_played_row(sized[0])
        if row is None:
            return 0.0
        times = _times_played(card, board)
        return (
            -times
            * float(row["tapped_share"])
            * sum(
                float(cell["r"])
                * (_turn_one_price(cell) if turn == "1" else float(cell["a"]))
                for turn, cell in row["by_turn"].items()
            )
        )
    read_keys = [
        keys.get(link.ability, "")
        for link in links
        if not NO_PRICE_WORDS & set(link.unpriced)
    ]
    if not read_keys:
        return 0.0
    opponents = board.opponents
    total = 0.0
    for turn, share in land_plays(card, board):
        untapped = 1.0
        for key in read_keys:
            untapped *= untapped_on(key, turn, opponents=opponents)
        total += share * (1.0 - untapped) * tapped_price_on(turn, "use")
    return -total


def _shown(types: tuple[str, ...], turn: int, card: dict, board: Board) -> float:
    """The chance that a land which asks a card of ``types`` revealed from the hand, or
    one of them in play, finds it on own turn ``turn``: each card of the counted hand
    one with the share of the deck that is of the types, in the land's own sets
    (``card_kinds.of_spells``), and the counted chance that you have one out (stated:
    independent)."""
    spells = ck.of_spells(f"kinds:{'|'.join(types)}", str(card.get("name") or ""))
    each = (1 - board.hand_land_share) * spells
    hand = having.or_more(board_counts()["hand"], turn)
    none = math.fsum(share * (1 - each) ** n for n, share in hand)
    for kind in types:
        out = having.chance(f"Subtype:{kind}", 1, board, turn, out=False, itself=False)
        none *= 1 - (out or 0.0)
    return 1 - none


def tapped_entry_price(
    link: ManaLink, card: dict, board: Board, read: str | None = None
) -> float:
    """One tapped-entry link's own price (:func:`tapped_entries_price` of it
    alone)."""
    return tapped_entries_price([link], card, board, read)


def _turn_one_price(cell: Mapping[str, Any]) -> float:
    """A conditional kind's own turn 1 as played: the file's measured turn-1
    cell (``a``: of the kind's turn-1 tapped drops, the share that cost a mana
    with a use, on its own hand mix; the owner's decision 23, carried), else
    the forced ``use(1)`` (stated: the as-played share is 1 by construction
    there)."""
    if cell["a"] is None:
        return tapped_price_on(1, "use")
    return float(cell["a"])


def _turn_one_status(key: str) -> str | None:
    """How the as-played price of a tapped entry read as ``key``
    (:func:`tapped_entries_price`) stands on own turn 1, ``None`` where it
    does not weigh turn 1: an unconditional tapped land by its turn-1 share
    of tapped drops (:func:`tapped_drop_turns`), a conditional kind by its own
    row's turn-1 mix (``card_classify.as_played_row``; a kind with no row
    prices nothing). Where it does, the file's turn-1 cell's own status
    (carried) when the price reads a measured cell, else ``stated`` (it reads
    the ceiling ``use(1)``)."""
    if key == ALWAYS:
        if not any(turn == 1 and q > 0 for turn, q in tapped_drop_turns()):
            return None
        first = tapped_land_price()["price"].get("as_played_turn1")
        return "stated" if first is None else str(first["status"])
    row = as_played_row(key)
    if row is None:
        return None
    cell = row["by_turn"].get("1")
    if cell is None or float(cell["r"]) <= 0:
        return None
    return "stated" if cell["a"] is None else str(cell["status"])


def tapped_entry_status(
    link: ManaLink, card: dict, board: Board, read: str | None = None
) -> str:
    """How one tapped-entry link's price stands on ``board``: as played, the
    worse of the price's (``data/tapped_land_price.json``'s ``boards``:
    measured on limited, carried to Brawl and Commander) and its own turn 1's
    where it weighs turn 1 (:func:`_turn_one_status`: carried where it reads
    the measured turn-1 cell, so carried on limited too; stated where it reads
    ``use(1)``); forced, the worse of the price's and its chance's
    (``card_classify.untapped_status``: measured, carried, stated, or a
    rule's, which adds none)."""
    price = str(tapped_land_price()["boards"][board.name])
    if link.delivery != OWN_ENTRY and link.unpriced:
        return QUICK
    if link.verb == BARE:
        # what a colour is out by: the nonland permanents (:func:`_bare_on`)
        return "stated"
    if link.verb == KEPT or _left_tapped([link], card, board):
        # that the player pays is this number's own choice (CR 118.12a: may), as is
        # that life is paid only where the mana has a use
        return "stated"
    own = link.delivery == OWN_ENTRY
    key = _entry_keys(card).get(link.ability, "") if own else ALWAYS
    if _read(read) == "as_played":
        # the as-played price reads no chance: q(t) and as_played(t) are the
        # file's, measured on limited and carried to the other boards; its
        # turn 1 is the measured cell (carried) or use(1) (stated)
        first = None if link.unpriced else _turn_one_status(key)
        return price if first is None else _worse(price, first)
    return _worse(price, untapped_status(key, board.name))


#: The quick pass's status (the owner's decisions 74 and 75): ranked worst of all.
QUICK = "quick pass"


def _worse(a: str, b: str) -> str:
    """The worse of two statuses (quick pass, stated, carried, measured; a rule's,
    which adds none, last)."""
    rank = (QUICK, "stated", "carried", "measured")
    return min((a, b), key=lambda s: rank.index(s) if s in rank else 3)
