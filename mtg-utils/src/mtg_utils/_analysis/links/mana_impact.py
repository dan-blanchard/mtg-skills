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

import math
from collections.abc import Callable
from dataclasses import replace

from mtg_utils._analysis.costs import X_COST_VALUE
from mtg_utils._analysis.links.impact import (
    Board,
    Stays,
    cast_by,
    leave_turns,
    paced,
    printed_value,
    stays_as,
    turn_weights,
    use_turns,
)
from mtg_utils._analysis.links.labels import makes_mana
from mtg_utils._analysis.links.mana import ManaLink, card_land_costs, card_mana_links

#: Who gets the mana for it to count toward the card's controller's own:
#: you, or every player, you among them (Mana Flare). A player the card picks
#: and another player's do not count (the brief's reading of ``whose``).
YOURS: frozenset[str] = frozenset({"yours", "each"})

#: Stated, not measured: the amount taken for a count the board does not
#: carry (another player's permanents — Dockside Extortionist; a creature type
#: — Elvish Archdruid; counters; a multiplier — Nyxbloom Ancient). Such a link
#: also counts once (``ManaLink.unpriced``: "an amount counted off the board").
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
#: card is built on the type.
TRIBE_SHARE = 0.5


def counts_as_yours(link: ManaLink) -> bool:
    """Whether what ``link`` makes counts toward the card's controller's own
    mana: yours, every player's (you among them), or a player or object the
    card's controller chooses (``ManaLink.chosen``: a target player, the land
    an Aura enchants — Dan's decision, 2026-11-30: "where the card's
    controller chooses the object a benefit lands on, it is their own")."""
    return link.whose in YOURS or (link.whose == "either" and link.chosen)


#: The combat events that need the card to attack first (``deaths.COMBAT_EVENTS``):
#: a creature can't attack until it has been yours since your turn began (CR 302.6).
_ATTACKING_EVENTS: frozenset[str] = frozenset(
    {"becomes_blocked", "exerted", "damage_player", "attacksorblocks"}
)


def counted_links(
    card: dict, *, accepts: Callable[[ManaLink], bool] | None = None
) -> list[ManaLink]:
    """The card's links the number counts: in the mana family's label
    (``labels.makes_mana``) and its controller's own (:data:`YOURS`); with
    ``accepts``, only links it admits (a row's conditions: ``net``,
    ``lasts``, ``land_source``)."""
    return [
        link
        for link in card_mana_links(card)
        if makes_mana(link)
        and counts_as_yours(link)
        and (accepts is None or accepts(link))
    ]


def _stays(card: dict, link: ManaLink | None = None) -> Stays:
    """How long the card stays once it is out, on its kind's own measured
    curve (Dan's decision, 2026-11-30: "Each kind's own measured curve"): a
    land on the land curve (``Board.survives_land``); a mana rock (a link that
    adds mana, on a noncreature permanent that is no land, Aura or
    planeswalker) on the rock curve and a mana creature on the mana-creature
    curve (``survives_rock`` / ``survives_mana_creature``); anything else as
    ``impact.stays_as`` reads it (an Aura that adds mana to a land — Wild
    Growth — and a Treasure maker on the general noncreature curve)."""
    front = str(card.get("type_line") or "").partition("//")[0].partition("—")[0]
    if "Land" in front:
        return "land"
    if link is not None and link.kind == "mana":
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


def _activation_mana(link: ManaLink) -> float:
    """The mana an activated use asks (an X at ``costs.X_COST_VALUE``); 0 for
    a spell, a trigger or a static."""
    if link.delivery not in ("activated", "loyalty"):
        return 0.0
    return float(link.mana_in or 0) + link.x * (X_COST_VALUE - 1)


def _waits(link: ManaLink, stays: Stays) -> int:
    """The turns after the cast before a repeatable link can first be used: a
    creature's own {T} ability, and any trigger of a creature that needs it to
    attack (its own combat, whatever it makes: Ragavan, Nimble Pilferer's
    Treasure; not another creature's attack — Avatar Roku, Firebender's
    "Whenever a player attacks"), wait out summoning sickness (CR 302.6: a
    creature's activated ability with the tap symbol "can't be activated
    unless the creature has been under its controller's control continuously
    since their most recent turn began"; "A creature can't attack unless …");
    an activated ability of a card that enters tapped (CR 614.1d: Worn
    Powerstone) waits for its next untap step, and one that asks mana for a
    turn whose mana the cast did not spend (stated)."""
    attacks = link.own_attack or link.attacked or link.combat in _ATTACKING_EVENTS
    if stays in ("creature", "mana_creature") and attacks:
        return 1
    if link.kind != "token" and link.creature and link.tap:
        return 1
    if link.delivery == "activated" and link.enters_tapped:
        return 1
    if link.kind == "mana" and _activation_mana(link) > 0:
        return 1
    return 0


#: The steps a permanent cast in a main phase has already passed that turn:
#: your upkeep, your draw step and your first main phase (taken as the main
#: phase a permanent is cast in, since most are cast before combat).
_PASSED_STEPS: frozenset[str] = frozenset({"Upkeep", "Draw", "PreCombatMain"})


def _step_wait(link: ManaLink) -> int:
    """One turn for a step trigger whose step the cast turn has passed
    (:data:`_PASSED_STEPS`: Thran Turbine's upkeep, Karolina Dean's first
    main phase); a trigger at beginning of combat or the end step can still
    go off the turn the card is cast."""
    return int(link.delivery == "triggered:phase" and link.step in _PASSED_STEPS)


def _rules_rate(link: ManaLink, board: Board) -> float | None:
    """A trigger's uses on each of your turns where the rules give its rate
    (``ManaLink.rated_by``): a player drawing a card goes off once on each of
    their turns, which is the board's opponents a round for "an opponent"
    (CR 504.1: the active player draws in each draw step; Dan's decision,
    2026-11-30); the land an Aura enchants is tapped for mana once each of
    your turns (stated; Dan's decision, 2026-11-30). ``None``: the delivery's
    own rate (``impact.use_turns``)."""
    return {
        "draws:opponents": float(board.opponents),
        "draws:each": float(board.opponents + 1),
        "draws:you": 1.0,
        "enchanted": 1.0,
    }.get(link.rated_by)


def uses(
    link: ManaLink, mana_value: float, board: Board, stays: Stays = ""
) -> tuple[tuple[int, float], ...]:
    """How many times ``link`` is expected to be used on each of your turns,
    as ``(turn, uses)``, by the removal number's own machinery
    (``impact.use_turns``, ``impact.paced``): a link that does not repeat, or
    that the conservative rule holds back (``unpriced``; a watched narrowing
    the board has no share for), once, in the share of games that reach its
    turn; a repeatable one each of your turns the card is out and able
    (:func:`_waits`), at its trigger's rate, no more often than the counters,
    creatures and supplies its cost spends allow. An ability that adds mana
    pays for itself, so it gets no share of your mana (``spare=False``). A
    trigger on the card's own death goes off once, in the share of games the
    card leaves play on each turn (``impact.leave_turns``). A link on a face
    the card reaches only by transforming counts once, on the turn after the
    front face's mana value at the earliest (stated; pending Dan's word: the
    coordinator's reading of the conservative rule, 2026-11-30, that what the
    number cannot price counts once). A step trigger whose step has passed
    by the time the card is cast in a main phase — your upkeep, draw step or
    first main phase — first goes off the turn after (:func:`_step_wait`); a
    one-shot {T} ability of a creature waits out summoning sickness as a
    repeatable one does (CR 302.6)."""
    if link.back_face:
        turn = max(1, math.ceil(mana_value)) + 1
        share = cast_by(turn, board)
        return ((turn, share),) if share else ()
    if link.own_death:
        # a made token's own death waits on the token (a creature token: the
        # creature curve), counted from the turn the card is cast (stated)
        token = link.delivery.startswith("granted:")
        return leave_turns(mana_value, board, "creature" if token else stays)
    repeatable = link.repeatable and not link.unpriced and board.reads(link.watched)
    start = mana_value if link.hosted is None else max(mana_value, link.hosted)
    activated = link.delivery in ("activated", "loyalty")
    rate = board.combat_rate(link.combat) if link.combat else _rules_rate(link, board)
    if link.delay:
        start = max(start, math.ceil(start) + link.delay)
    # an upkeep count's delay already starts the turn after the cast
    # (Replicating Ring): the step's wait is in it
    wait = _waits(link, stays) + (0 if link.delay else _step_wait(link))
    if not repeatable:
        start += wait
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
        wait=wait if repeatable else 0,
        spare=False,
    )
    if repeatable and link.sacrifices and link.kind in ("mana", "land"):
        # a sacrifice for mana, or for a land put onto the battlefield (Wight
        # of the Reliquary), is used at half the rate creatures arrive, not
        # capped by the creatures standing (Dan's decisions, 2026-11-30: "Only
        # the creatures that arrive, not the standing board"; "Half the
        # arriving creatures": you feed it spare bodies; ``Board.arrivals``)
        each = board.arrivals * SACRIFICE_SHARE / link.sacrifices
        profile = tuple((turn, count * each) for turn, count in profile)
        link = replace(link, sacrifices=0)
    total = sum(count for _turn, count in profile)
    if total <= 0:
        return ()
    bounded = paced(
        total, link, mana_value, board, repeatable=repeatable, start=start, stays=stays
    )
    return tuple((turn, count * bounded / total) for turn, count in profile)


def _lasting(
    turn: int, board: Board, wait: int, stays: Stays, turns: int | None = None
) -> float:
    """Your turns, from ``turn`` (``wait`` turns later: a land or token that
    enters tapped), that something put onto the battlefield on ``turn`` is
    there to be tapped, in the games that reach ``turn``: each later turn by
    the share of those games that reach it and, for a token, the share of
    permanents still in play (``Board.survives_other``); with ``turns``, no
    more than that many of them."""
    if turn >= len(board.reaches) or board.reaches[turn] <= 0:
        return 0.0
    weights = turn_weights(turn, board, stays, wait=wait)
    if turns is not None:
        weights = weights[:turns]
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


def _amount(link: ManaLink, board: Board, turn: int = 0) -> float:
    """What one use on your turn ``turn`` gives as the link says it: a count
    of the creatures you control from the board, half of them for one type,
    your opponents' permanents of a type at that turn (measured by turn), any
    other count :data:`UNCOUNTED`."""
    if link.amount is not None:
        return float(link.amount)
    if link.counts == "creatures":
        return board.your_creatures
    if link.counts == "tribe":
        return TRIBE_SHARE * board.your_creatures
    if link.counts.startswith("theirs:"):
        # the opponents' permanents of those types, measured on each board
        return board.their_permanents(frozenset(link.counts[7:].split("+")), turn)
    return UNCOUNTED


def _own_mana_in(link: ManaLink, card: dict) -> float:
    """The part of a token link's ``mana_in`` its tokens ask themselves (a
    Lander's {2}): ``mana_in`` less what making them asks — the activation's
    mana, or a spell's own cost, which buys the rest of the card too and is
    the curve's (a Treasure outlasts the turn it is made; a ritual's mana does
    not, and its ``net`` keeps its cost)."""
    made_by = _activation_mana(link)
    if link.delivery == "spell":
        made_by = float(card.get("cmc") or 0)
    return max(0.0, float(link.mana_in or 0) - made_by)


def _each_use(
    link: ManaLink, card: dict, board: Board, *, gross: bool = False
) -> Callable[[int], float]:
    """The mana one use on a given turn is worth over the rest of the game.
    With ``gross`` the mana a use asks (a ritual's own cost, an activation's
    mana, a token's own activation) is not taken off: the footing of a
    measure that counts every mana spent."""
    asked = 0.0 if gross else _activation_mana(link)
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
        # a land's own mana is what it adds past the one mana its land drop
        # gives that turn; a land reached only by transforming was never a
        # land drop
        drop = (
            LAND_DROP
            if link.land_source and (not link.back_face or _front_is_land(card))
            else 0.0
        )
        if link.on_land and link.tap:
            # the land it is handed to taps for one mana of its own already
            drop += 1.0
        return lambda turn: _amount(link, board, turn) - cost - drop - taken(turn)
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
        lands = _amount(link, board)
        wait = 1 if link.tapped else 0
        last = 1 if link.temporary else None
        return lambda turn: (
            lands * _lasting(turn, board, wait, "land", last) - asked - taken(turn)
        )
    # a token
    own_in = 0.0 if gross else _own_mana_in(link, card)
    if link.net is None and link.basic:
        # a Lander: each token's own use puts a basic land tapped (CR 111.10u),
        # taken as used the turn it is made
        return lambda turn: (
            _amount(link, board, turn) * _lasting(turn, board, 1, "land")
            - own_in
            - asked
            - taken(turn)
        )
    if link.spends_itself:
        return lambda turn: _amount(link, board, turn) - own_in - asked - taken(turn)
    wait = 1 if link.tapped or (link.creature and link.tap) else 0
    return lambda turn: (
        (_amount(link, board, turn) - own_in)
        * _lasting(turn, board, wait, "mana_creature" if link.creature else "other")
        - asked
        - taken(turn)
    )


def _front_is_land(card: dict) -> bool:
    """Whether the card's front face is a land (Havengul Laboratory): a back
    face's mana is then the same land's, past the same land drop."""
    faces = card.get("card_faces") or [card]
    return "Land" in str(faces[0].get("type_line") or "").partition("//")[0]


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
            profile: tuple[tuple[int, float], ...] = (
                (max(1, math.ceil(when)), cast_by(when, board)),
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


def link_mana(
    link: ManaLink,
    card: dict,
    board: Board,
    *,
    cast_on: float | None = None,
    gross: bool = False,
) -> float:
    """The extra mana ``link`` is expected to give ``card``'s controller over
    a game: each use (:func:`uses`) at what it is worth from its turn on,
    times ``Board.conditional`` where a stated condition gates it (as a
    removal link's ``_chance``), less the lands the card's own text takes
    (:func:`land_losses`). None where the mana is another player's.
    ``cast_on`` takes the card as cast on that turn rather than its mana
    value's, and ``gross`` leaves the mana a use asks on (both for a
    measurement: casts on later turns, every mana spent counted)."""
    if not counts_as_yours(link):
        return 0.0
    if link.needs_copy and board.singleton:
        # a second copy of the card to discard, which a singleton deck lacks
        return 0.0
    sunburst = link.counter_uses is not None and link.counter_uses < 0
    if sunburst and "{X}" not in (card.get("mana_cost") or ""):
        # counters it enters with by the colours spent to cast it (sunburst —
        # Pentad Prism): no more than its mana value
        link = replace(link, counter_uses=max(1, math.ceil(printed_value(card))))
    stays = _stays(card, link)
    when = printed_value(card) if cast_on is None else cast_on
    profile = uses(link, when, board, stays)
    worth = _each_use(link, card, board, gross=gross)
    chance = board.conditional if link.conditional else 1.0
    return chance * sum(count * worth(turn) for turn, count in profile)


def mana_impact(
    card: dict,
    board: Board,
    *,
    accepts: Callable[[ManaLink], bool] | None = None,
) -> tuple[float, ManaLink | None]:
    """The card's extra mana over a game and the link that gives it: the best
    of its counted links (:func:`counted_links`; two links of one card are
    most often two choices of one ability, so they are not added, as the
    removal number takes them)."""
    best: tuple[float, ManaLink | None] = (0.0, None)
    links = counted_links(card, accepts=accepts)
    if not links:
        return best
    lost = land_losses(card, board)
    for link in links:
        got = link_mana(link, card, board) - lost
        if got > best[0]:
            best = (got, link)
    return best


def mana_made(
    card: dict,
    board: Board,
    *,
    accepts: Callable[[ManaLink], bool] | None = None,
) -> float:
    """The extra mana ``card`` is expected to give its controller over a game
    beyond their land drops (:func:`mana_impact`)."""
    return mana_impact(card, board, accepts=accepts)[0]
