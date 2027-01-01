"""The life number: the life a card is expected to move over a game.

A life link (``links.life``) says how a card's text changes a player's life
total. This turns a link's facts into life points over a game, per seen copy,
the sister of the card-draw number (``links.draw_impact``) and built on the
same machinery: a :class:`~links.impact.Board` for what a game looks like,
its arrival and stays (``impact.use_turns``, ``impact.paced``), the count-once
ceiling (``impact.repeat_reading``, ``impact.count_once_ceiling``), the
shared weighing of exclusive outcomes (``outcomes.combine``) and the shared
summing rule (``impact.best_by_ability``, :func:`impact.sum_by_ability`'s rule
over a value of three parts). Every input is read from the ``Board`` or the
general inputs file ``data/general_inputs.json``; this module holds no number
of its own.

The number is in LIFE POINTS, in three parts kept apart (:class:`Life`):

* YOURS: the life you gain, less the life you lose and the life you pay;
* THEIRS: the life your opponents lose, less the life they gain, ADDED over
  the opponents a use reaches ("each opponent loses 1 life" is 1 on a
  one-opponent board and 3 on the Commander board's three opponents; "target
  opponent", "target player" aimed at an opponent, and an opponent's own
  loss, 1 opponent). :attr:`LifeMoved.reach` keeps the most opponents one
  counted use reaches, so a later reader can weigh it;
* EVERYONE'S: a symmetric change to every player ("each player loses 1
  life", "each player's upkeep … that player"), per player: the life each
  player, you among them, moves.

Beside them, AIMED: the life an "any target" or "target player or
planeswalker" use moves where its controller aims it at an opponent. The
removal number reads the same use at the creature it can kill instead; the
two are alternatives of ONE use, so the life number keeps this part out of
THEIRS and neither number's own reading changes: a later reader takes one of
the two for a use, never both.

Reading rules (each stated with its reason in ADR-0070's amendment "the life
number"):

* a drain's two halves (``LifeLink.pair``) are one use, counted once on each
  side: both halves take the loss half's uses and chance, and a gain of "the
  life lost this way" the loss half's amount, over every player it reached;
* a payment is negative for you; one that is a cost of an ability is counted
  here once, at the ability's own uses, which the shared ``impact.paced``
  already holds to the life the board can spare (``Board.supply``): the cap
  belongs to the uses, never applied twice; a payment that is one arm of its
  payer's choice ("pay 4 life or put the card on top": ``choice_arm``) reads
  the arm that loses no life, the payer's choice worth no less than declining
  it (``mana_impact.chooses``' rule); a use the controller chooses, whose
  life is all it moves (no other family's link on its ability), is worth no
  less than declining it;
* an amount: stated; counted where a board carries the count
  (``mana_impact.count_on``); an X at the shared stated X; any other counted
  amount by what it counts (``how_many.amount_key``, ``amount_on``; quick pass),
  nothing with a word where nothing answers (:func:`amount_word`); "that much"
  of an event ONE; each at every use;
* a player the controller picks: a gain read as yours, a loss as one
  opponent's (the owner's ruling G12: a free choice reads the outcome best for
  the thing counted);
* life on the card's own combat damage, or on its bearer's ("whenever this
  creature deals combat damage to a player, you draw a card and lose 1 life"),
  comes at the counted rate the card-draw number reads for the same trigger
  (``Board.combat_rate``, each way to cast it at its weight: :func:`_routes`);
  under a condition no gate answers it keeps a word (:data:`COMBAT_ASKS`).
  A keyword's (lifelink) counts the damage itself and is not sized here
  (:data:`COMBAT`): such a link counts 0 and is listed; a
  printed lifelinker's own value is the body number's measured lifelink rent
  (body slice 2's ``body_presence.presence``), and this number's combat lifelink,
  once sized, feeds plan value only (lifegain payoffs: the owner's decision 3
  of 2026-12-15, "Yes: measured figure alone");
* a land's payment to enter untapped (``life.ENTRY_PAYMENT``: a shock land's
  "you may pay 2 life. If you don't, it enters tapped") is paid as often as counted
  on limited's lands of the kind, and elsewhere on the land
  drops whose mana had a use (the owner's decision 2 of 2026-12-16):
  ``-(life) x sum_t P(t) x use(t)`` (:func:`entry_payment`), yours;
* doubling your own life total gains your life on that turn
  (``Board.your_life``), setting it moves the difference; setting, doubling
  or exchanging another player's life total, and any exchange, are left
  marked (:data:`UNSIZED`): the board carries no opponent's life total.

Nothing reads this number yet: the tuner's swap loop is unchanged.
"""

from __future__ import annotations

import math
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass, replace
from typing import TYPE_CHECKING, Any, NamedTuple, Protocol

from mtg_utils._analysis.card_reads import whole
from mtg_utils._analysis.costs import X_COST_VALUE
from mtg_utils._analysis.links import (
    at_once,
    fed,
    gates,
    having,
    how_many,
    how_often,
    land_uses,
    own_counts,
    own_deck,
    quick_pass,
    rare_conditions,
    taken_together,
    token_counts,
    turn_events,
)
from mtg_utils._analysis.links.bodies import BodyLink, body_links, token_makers
from mtg_utils._analysis.links.deaths import (
    EXERTED,
    RETYPE,
    ability_key,
    card_death_links,
    card_leave_links,
    its_holders_choice,
)
from mtg_utils._analysis.links.impact import (
    Again,
    Board,
    Stays,
    _figure,
    arrival_profiles,
    as_it_ends,
    at_chapter,
    best_by_ability,
    card_per_use,
    cast_turns,
    count_once_ceiling,
    inputs,
    leave_turns,
    on_its_leaving,
    own_turn_step,
    paced,
    passed_step_share,
    printed_value,
    refill_of,
    repeat_reading,
    sick_wait,
    stays_as,
    transformed_once,
    turn_weights,
    use_turns,
    wait_routes,
)
from mtg_utils._analysis.links.life import (
    ENTRY_PAYMENT,
    KEYWORD_ROUTES,
    LAND_PLAYED,
    LIFE_TOKENS,
    LifeLink,
    card_life_links,
)
from mtg_utils._analysis.links.mana_impact import (
    UNCOUNTED,
    count_on,
    land_plays,
    rules_rate,
    tapped_price_on,
)
from mtg_utils._analysis.links.mana_impact import card_use_turns as mana_use_turns
from mtg_utils._analysis.links.outcomes import add, combine, taken, turned_down
from mtg_utils._card_ir.crosswalk import tag_of
from mtg_utils._card_ir.crosswalk.core import iter_cost_leaves
from mtg_utils._card_ir.trees import trees_for

if TYPE_CHECKING:
    from mtg_utils._analysis.links.mana import ManaLink
    from mtg_utils._card_ir.crosswalk.core import AbilityUnit

#: Why a link counts 0 where the number does not size it.
COMBAT = "combat: life that waits on combat damage (a later design)"
#: Life on the card's own combat damage under a condition no reader answers ("if you
#: control five or more Ninjas"): the one condition value is not read for it.
COMBAT_ASKS = "unsized: life on combat damage under a condition no file counts"
UNSIZED = "unsized: another player's life total, or an exchange"
NO_SIDE = "unsized: a player the parse names with no side"
#: "If you would gain life, you gain that much life plus 1 instead": with no other gain
#: nothing is gained (CR 119.10), and no card says how often a deck gains.
MORE_LIFE = "unsized: a replacement of life you would gain: nothing without a gain"
#: The quick-pass row of one that gives YOU more ("you gain that much life plus 1
#: instead").
MORE_LIFE_ROW = "R2L.G1"
#: A counted amount nothing answers, and "that much" life you lose, which ONE would
#: read as a smaller loss than it is.
UNREAD_AMOUNT = "unsized: an amount of life the card counts, which no file holds"
ITS_OWN = "unsized: the life counts what the card itself makes, which no file holds"
YOUR_LOSS = "unsized: 'that much' life of yours, whose amount is not read"
#: The quick pass's rows (``data/quick_pass.json``): a counted amount at the count the
#: card or the board carries; "that much" as ONE.
COUNTED_ROW = "LA.1"
#: The counted share of Foods eaten, by its name in the general inputs.
FOOD_EATEN = "food_eaten"
#: How often a land's life is paid to have it untapped (``data/land_life.json``).
LAND_LIFE_PAID = "land_life/paid"
#: ... and what the taps of a land cost that has a painless one beside them.
LAND_LIFE_TAPS = "land_life/taps"
THAT_MUCH_ROW = "LA.2"
ONE_ROW = "WW.9"
#: Life an opponent gains by giving up the creature the card enchants: seldom.
THEIR_PRICE_ROW = "LA.3"
CHOICE = "the payer's choice: the arm that loses no life"
#: Your half of "whenever a player casts a spell, if it's not their turn"
#: (:func:`yours_to_hold`) of a card whose own hits nobody counted: left out, the
#: opponents' read alone (G698 as G802 (2) mends it).
YOURS_TO_HOLD = (
    "unsized: your own spells on their turn, yours to hold: no file counts them"
)
#: Life a keyword's cost pays for the card's other cast (:func:`_of_its_other_cast`).
OTHER_CAST = "paid by the card's other cast, never by the one from the hand"
#: A line that asks a total over all your creatures so high that no file counts it.
UNCOUNTED_TOTAL = (
    "unsized: a total power or toughness of all your creatures almost never met,"
    " which no file counts"
)

#: The payment surfaces paid as the ability is used or the spell cast, whether
#: or not it resolves (CR 601.2h, 602.2b): no delivered share.
_PAID_ON_USE: frozenset[str] = frozenset(
    {"activation", "additional", "alternative", "keyword", "static"}
)

#: A gain that counts what its drain's loss half made a player lose ("You
#: gain life equal to the life lost this way"; "that much").
_THAT_MUCH: frozenset[str] = frozenset({"PreviousEffectAmount", "EventContextAmount"})


class Life(NamedTuple):
    """Life points moved, by whose: :attr:`yours` (gained less lost and paid),
    :attr:`theirs` (your opponents' losses less their gains, added over the
    opponents reached), :attr:`everyone` (a symmetric change, per player) and
    :attr:`aimed` (an "any target" use aimed at an opponent: the alternative
    of the removal number's reading of the same use)."""

    yours: float = 0.0
    theirs: float = 0.0
    everyone: float = 0.0
    aimed: float = 0.0

    def __add__(self, other: object) -> Life:  # type: ignore[override]
        if not isinstance(other, Life):
            return NotImplemented
        return Life(*(a + b for a, b in zip(self, other, strict=True)))

    def times(self, by: float) -> Life:
        """Each part times ``by``."""
        return Life(*(a * by for a in self))

    @property
    def worth(self) -> float:
        """The scalar a choice among alternatives is made by (a card's modes,
        its faces, a use from the hand): the life you gain and your opponents
        lose, aimed included; a symmetric change moves no player ahead."""
        return self.yours + self.theirs + self.aimed


@dataclass(frozen=True)
class LifeMoved:
    """A card's life over a game, per seen copy (:class:`Life`'s parts), with
    the most opponents one counted use reaches and the links counted 0, each
    with why (:data:`COMBAT`, :data:`UNSIZED`, :data:`NO_SIDE`,
    :data:`CHOICE`)."""

    yours: float = 0.0
    theirs: float = 0.0
    everyone: float = 0.0
    aimed: float = 0.0
    reach: int = 0
    left: tuple[tuple[str, str], ...] = ()


#: Notes what a link reads (:func:`input_status` names), or ``None``.
Note = Callable[[str], None] | None


def _note(note: Note, name: str) -> None:
    if note is not None:
        note(name)


#: The inputs read from outside the file, each stated or measured as the
#: ``Board`` says: an X (``costs.X_COST_VALUE``, Dan's decision, 2026-11-29);
#: an amount counted off what no board carries (``mana_impact.UNCOUNTED``);
#: a trigger's rate where no event is measured (``Board.event_rate``); your
#: life total by turn (``Board.your_life``: E25 item 7 on limited; E24 on
#: Brawl and Commander, rough, survivors only past turn 10); an activated
#: ability's use rate (``Board.use_rate``, E28) and the card's own combat
#: (``Board.combat_rate``, E20): measured on limited, carried to the others.
#: The casts "whenever a player casts" counts, by whose (``data/own_cast_rates.json``):
#: measured casts, read as the uses of a card nobody measured: stated.
OWN_CASTS = "casts of a kind, by whose and on whose turn (own_cast_rates.json)"
_ELSEWHERE: dict[str, str] = {
    MORE_LIFE_ROW: quick_pass.QUICK,
    "X_COST_VALUE": "stated",
    "UNCOUNTED": "stated",
    "Board.event_rate": "stated",
    OWN_CASTS: "stated",
    "Board.your_life": "measured",
    own_counts.COUNTED_USES: "measured",
    "the smaller outcome": "stated",
    # the land-drop share by own turn (``mana_impact.land_plays``):
    # every land drop alike, stated
    "land drops by own turn": "stated",
    # read on the board it was counted on alone (:func:`entry_payment`)
    LAND_LIFE_PAID: "measured",
    LAND_LIFE_TAPS: "measured",
    COUNTED_ROW: quick_pass.QUICK,
    THAT_MUCH_ROW: quick_pass.QUICK,
    ONE_ROW: quick_pass.QUICK,
    THEIR_PRICE_ROW: quick_pass.QUICK,
}

#: The board inputs measured on limited and carried to the other boards.
_CARRIED_OFF_LIMITED: frozenset[str] = frozenset(
    {"Board.use_rate", "Board.combat_rate", "tapped_land_price/use"}
)


def input_status(name: str, board: Board, link: LifeLink | None = None) -> str:
    """How an input stands on ``board``: ``measured``, ``carried`` or
    ``stated``, from the file (the nearest ``boards`` flag along its keys, a
    ``carried`` or ``stated`` status below it kept) or :data:`_ELSEWHERE`.
    With ``link``, an input the file measured is ``carried`` for a link
    outside the population it was measured on: every measured input of the
    file but one was measured on the card family's links (the condition value on
    one-shot draws and searches, E39; the share of tokens cracked on Clues),
    so on a life link it is carried; the share of Foods eaten (:data:`FOOD_EATEN`)
    was measured on what the link itself is."""
    if name in _ELSEWHERE:
        return _ELSEWHERE[name]
    if name in _CARRIED_OFF_LIMITED:
        return "measured" if board.name == "limited" else "carried"
    node: Any = inputs()
    status = ""
    for key in name.split("/"):
        node = node.get(key) if isinstance(node, Mapping) else None
        if not isinstance(node, Mapping):
            break
        boards = node.get("boards")
        if isinstance(boards, Mapping):
            status = str(boards.get(board.name, status))
        if node.get("status") in ("carried", "stated") and status in ("measured", ""):
            status = str(node["status"])
    if status == "measured" and link is not None and name != FOOD_EATEN:
        return "carried"
    return status


# ── what one use moves ──────────────────────────────────────────────────────


def link_status(link: LifeLink) -> str:
    """Why the number counts ``link`` 0 (:data:`COMBAT`, :data:`UNSIZED`,
    :data:`NO_SIDE`, :data:`CHOICE`, :data:`MORE_LIFE`, :data:`UNCOUNTED_TOTAL`),
    ``""`` for a link it sizes."""
    if link.verb in KEYWORD_ROUTES or (link.combat_damage and not link.combat):
        # a keyword's life counts the damage itself, and nobody counts how often
        # another creature's damage lands; the card's own, or its bearer's, has its
        # counted rate (:func:`uses`)
        return COMBAT
    if link.choice_arm:
        return CHOICE
    if link.replaces == "GainLife" and not _adds_to_your_gains(link):
        return MORE_LIFE
    if link.total_asked >= quick_pass.beyond("creatures_total_from"):
        return UNCOUNTED_TOTAL
    if link.route == "exchange":
        return UNSIZED
    if link.route == "double" and _side(link) != "yours":
        return UNSIZED
    if link.route == "set" and (link.whose != "yours" or link.amount is None):
        # a total set to a number on your own life alone: a player picked
        # may be any (Magister Sphinx), and a total counted off the game
        # (a starting life total) is no number the board carries
        return UNSIZED
    if _side(link) == "":
        return NO_SIDE
    return ""


def _side(link: LifeLink) -> str:
    """Whose life a use moves, as the number counts it: ``yours``,
    ``theirs`` (one opponent, or each one where it reaches every one),
    ``everyone`` (each player, per player), ``aimed`` (a target its
    controller may aim at a player or a permanent), ``""`` for no side. A
    player the controller picks is yours for a gain, a double or a set, and
    an opponent for a loss (the owner's ruling G12), but yours where the same
    target draws the ability's cards, which are read yours; the controller of an
    object the ability names is yours where only your objects qualify, else
    an opponent (a removal is aimed at another player's object)."""
    whose = link.whose
    loss = link.route in ("lose", "damage", "pay")
    if whose == "chosen":
        if link.any_target and link.creature_target:
            return "aimed"
        return "theirs" if loss and not link.with_a_draw else "yours"
    if whose == "controller_of":
        return "yours" if link.target_side == "yours" else "theirs"
    return {"yours": "yours", "theirs": "theirs", "each": "everyone"}.get(whose, "")


def reach(link: LifeLink, board: Board) -> int:
    """The opponents one use of ``link`` reaches: every one where it names
    each opponent ("each opponent", a loss of every player read per player),
    else one."""
    if _side(link) in ("theirs", "everyone") and link.per_player:
        return board.opponents
    return 1 if _side(link) in ("theirs", "aimed") else 0


def _amount(link: LifeLink, turn: int, board: Board, card: dict, note: Note) -> float:
    """The life one use names: its fixed number (the most, for "up to"); a
    repeated amount each repetition's times the repeats (an X at the shared
    stated X, a count at the board's); an X; a count the board carries
    (``mana_impact.count_on``); any other by its key (:func:`_counted_amount`)."""
    if link.verb in LIFE_TOKENS:
        each = float(link.amount or link.each or 0)
        return _token(link, turn, board, card, note) * each
    if link.amount is not None:
        return float(link.amount)
    if link.amount_kind == "counted":
        whose = (
            own_counts.YOUR_LIFE if _side(link) == "yours" else own_counts.THEIR_LIFE
        )
        if (size := own_counts.size_of_a_use(card, link, board, whose)) is not None:
            return size
    times = 1.0
    if link.amount_kind == "x":
        _note(note, "X_COST_VALUE")
        times = X_COST_VALUE + link.x_plus
    elif link.board_count:
        times = count_on(link.board_count, board, turn, card)
    elif link.amount_kind == "counted" and not _takes_its_pairs(link):
        times = _counted_amount(link, turn, board, card, note)
    else:
        _note(note, "UNCOUNTED")
        times = UNCOUNTED
    return times * (link.each if link.each is not None else 1)


def _holders(link: LifeLink, turn: int, board: Board, card: dict, note: Note) -> float:
    """How many permanents the ability just put there hold the one it hands out, or of
    your attackers do (:attr:`LifeLink.holders`: row LA.1's counts), each used as often
    as a token made with such an ability is cracked where the use ends it; 1 for any
    other link."""
    if not link.holders:
        return 1.0
    _note(note, COUNTED_ROW)
    held = how_many.amount_on(link.holders, link, card, board, turn) or 0.0
    if not link.spends_itself:
        return held
    _note(note, "token_cracked")
    return held * float(_figure("token_cracked", "value"))


def _its_dead(link: LifeLink, card: dict, board: Board) -> float:
    """How many creatures one use of the ability itself kills, where a delayed trigger
    it makes goes off on each creature that dies this turn (:attr:`LifeLink.each_dead`):
    "All creatures get -2/-2 until end of turn. Whenever a creature dies this turn, you
    gain 1 life." The kills are the removal number's own; what else dies that turn is
    left out (LOW). 1 for any other link, and where the ability kills none itself."""
    if not link.each_dead:
        return 1.0
    kills = [
        card_per_use(card, kill, board, side)
        for kill in card_death_links(card)
        if kill.ability == link.ability and kill.reach == "all"
        for side in link.each_dead
        if kill.whose in ("either", side)
    ]
    return sum(kills) or 1.0


def _takes_its_pairs(link: LifeLink) -> bool:
    """Whether a drain's gain counts "the life lost this way": its loss half's amount
    (:func:`_pair_reads`), not its own."""
    return bool(link.pair) and link.route == "gain" and link.counts in _THAT_MUCH


def _counted_amount(
    link: LifeLink, turn: int, board: Board, card: dict, note: Note
) -> float:
    """An amount the card counts, by its key (``how_many.amount_on``, row LA.1), with
    what the same ability made of it just before; "that much" of an event ONE, a floor
    (row LA.2), but nothing where the life is yours to lose (a floor of a loss reads
    the card better than it is); 0 where nothing answers (:func:`amount_word`)."""
    if link.amount_key == how_many.SOME:
        loss = link.route != "gain" and _side(link) in ("yours", "everyone")
        if loss and not link.casts:
            # (a cast counted among "that much" is the one itself)
            return _its_own_damage(link, card)
        _note(note, THAT_MUCH_ROW)
        return quick_pass.factor(quick_pass.row(THAT_MUCH_ROW))
    if not link.amount_key or _its_own_unread(link, card):
        return _as_one(link, note)
    got = how_many.one_use((link.amount_key, 1), link, card, board, turn)
    if got is None and not link.amount_made:
        return _as_one(link, note)
    if not got and not link.amount_made:
        return 0.0
    _note(note, COUNTED_ROW)
    whole_amount = link.amount_times * ((got or 0.0) + link.amount_made)
    return whole_amount * quick_pass.factor(quick_pass.row(COUNTED_ROW))


def _its_own_damage(link: LifeLink, card: dict) -> float:
    """The damage of a trigger that waits on the card's own ("Whenever Cecil deals
    damage, you lose that much life"): its printed power (CR 510.1a), as the energy read
    has it (``deaths._that_many``); 0 for any other event, whose amount is not read."""
    at = gates.unit_of(card, link)
    if at is None or link.delivery != "triggered:deals_damage":
        return 0.0
    tree, index = at
    own = tag_of(getattr(tree.units[index].node, "valid_source", None)) == "SelfRef"
    return float(tree.power) if own and isinstance(tree.power, int) else 0.0


#: phase's tag of a share of a number ("half their life"): ONE does not stand for it.
_A_SHARE_OF = frozenset({"DivideRounded"})


def _its_own_unread(link: LifeLink, card: dict) -> bool:
    """Whether an amount counts what the card itself makes and no count holds it: one no
    file reads (``how_many.counts_its_own``), or one that costs you life, for a player
    uses first the Treasures that would."""
    if not how_many.makes_its_own(link.amount_key, card):
        return False
    loss = link.route != "gain" and _side(link) in ("yours", "everyone")
    return loss or not how_many.counts_its_own(link.amount_key, card)


def _as_one(link: LifeLink, note: Note) -> float:
    """A counted amount no file holds, or one the card itself makes: ONE, a floor (row
    WW.9), where its least is one or more (:attr:`LifeLink.amount_least`); nothing where
    it can be none (ruling G795 (4)), for a loss of yours, or for a share of a number,
    which ONE does not stand for."""
    yours = link.route != "gain" and _side(link) in ("yours", "everyone")
    if yours or not link.amount_least or link.counts in _A_SHARE_OF:
        return 0.0
    _note(note, ONE_ROW)
    return quick_pass.factor(quick_pass.row(ONE_ROW))


def amount_word(link: LifeLink, card: dict, board: Board) -> str:
    """Why a counted amount reads 0 (:data:`UNREAD_AMOUNT`, :data:`YOUR_LOSS`), ``""``
    for one that is read on some turn."""
    link = gates.by_its_uses(link, card)
    if link_status(link) or link.amount_kind != "counted" or link.amount is not None:
        return ""
    if link.route in ("set", "double", "exchange") or link.verb in LIFE_TOKENS:
        return ""
    turns = range(1, len(board.reaches))
    if any(_amount(link, turn, board, card, None) for turn in turns):
        return ""
    if _its_own_unread(link, card):
        return ITS_OWN
    return YOUR_LOSS if link.amount_key == how_many.SOME else UNREAD_AMOUNT


def _made(link: LifeLink, turn: int, board: Board, card: dict, note: Note) -> float:
    """The predefined tokens one use of ``link`` makes on own turn ``turn``: its number;
    one for each of a group, as many as the card's own player had where that was counted
    (``own_deck.levels``); else what it counts ("half X, rounded up",
    ``how_many.amount_on``); any other count one, a floor (the stated
    :data:`~mana_impact.UNCOUNTED`)."""
    held = own_deck.levels(link.amount_key, card, board, turn)
    if link.made is None and not held and link.amount_key:
        got = how_many.amount_on(link.amount_key, link, card, board, turn)
        if got:
            _note(note, COUNTED_ROW)
            return got
    if link.made is None:
        _note(note, "UNCOUNTED")
    made = float(link.made) if link.made is not None else UNCOUNTED
    return made * (sum(n * share for n, share in held) if held else 1)


def _token(link: LifeLink, turn: int, board: Board, card: dict, note: Note) -> float:
    """The uses one making of a predefined token gives (a Food's "{2}, {T},
    Sacrifice this token: You gain 3 life", CR 111.10b): the tokens made
    (:func:`_made`) at the counted share of Foods eaten, those a line of the card gives
    up for its own effect left out of it (``token_counts.used_share``)."""
    made = _made(link, turn, board, card, note)
    if link.own_death:
        # nobody cracks it: it goes with its creature (a Wicked Role)
        return made
    _note(note, FOOD_EATEN)
    return made * token_counts.used_share(card, (link.verb,), board)


def link_life(
    link: LifeLink,
    turn: int,
    board: Board,
    card: dict,
    *,
    amount: float | None = None,
    note: Note = None,
) -> Life:
    """The life one use of ``link`` on your own turn ``turn`` moves, before
    the chance it happens (:func:`chance`): by route and side
    (:func:`_side`), its amount (:func:`_amount`, or ``amount`` where a
    drain's gain counts its loss half's), THEIRS times the opponents it
    reaches (:func:`reach`); doubling or setting your own life total by your
    life on that turn (``Board.your_life``). A link the number does not size
    (:func:`link_status`) moves nothing."""
    if link_status(link):
        return Life()
    side = _side(link)
    if link.route in ("set", "double"):
        _note(note, "Board.your_life")
        life = board.on_turn(board.your_life, turn)
        if link.route == "double":
            return Life(yours=life)
        return Life(yours=_amount(link, turn, board, card, note) - life)
    got = amount if amount is not None else _amount(link, turn, board, card, note)
    got *= _holders(link, turn, board, card, note)
    got *= _its_dead(link, card, board)
    signed = got if link.route == "gain" else -got
    if side == "yours":
        return Life(yours=signed)
    if side == "everyone":
        return Life(everyone=signed)
    if side == "aimed":
        return Life(aimed=-signed)
    return Life(theirs=-signed * reach(link, board))


def _condition(note: Note) -> float:
    """The one condition value (``condition``), whoever's the condition is."""
    _note(note, "condition")
    return float(_figure("condition", "value"))


#: Damage a player takes to be let off what the line does to them (its route and
#: ``LifeLink.surface``).
_LET_OFF = ("damage", "unless")


def chance(link: LifeLink, *, note: Note = None) -> float:
    """The share of a use's life that moves: none for a link gated on a
    cast from another zone than the hand (``cast_elsewhere``); a payment made
    as the ability is used or the spell cast (:data:`_PAID_ON_USE`) in full;
    any other the one general ``delivered_share`` (the owner's ruling G6 of
    2026-12-02: every effect that is not removal); times the one condition
    value for a conditional link and the arm an "instead" or an "otherwise"
    condition gives, and once more for one another player decides
    (``outcomes.taken``; its other arm weighed by the rest, ``outcomes.combine``). An
    optional link
    ("you may") reads as an unconditional one (the owner's rulings of
    2026-12-02)."""
    if link.cast_elsewhere:
        return 0.0
    share = 1.0
    # a link of a family with no payment route (an enter link) reads the
    # delivered share
    route, surface = getattr(link, "route", ""), getattr(link, "surface", "")
    if not (route == "pay" and surface in _PAID_ON_USE):
        _note(note, "delivered_share")
        share = float(_figure("delivered_share", "value"))
    arm = taken(link.branch) is not None or turned_down(link)
    if arm or link.conditional:
        share *= _condition(note)
    kept = rare_conditions.their_answer(link, "life")
    if kept is not None:
        _note(note, rare_conditions.THEIR_CHOICE)
        return share * kept
    if link.opponent_decides and not arm:
        # their choice beside the line's own condition (the arm they pick is one);
        # where it is what paying leaves (a made body's ``in_place``) or the price
        # (damage "unless": the removal number holds the other arm), the rest of it
        taken_up = _condition(note)
        rest = getattr(link, "in_place", False) or (route, surface) == _LET_OFF
        share *= 1 - taken_up if rest else taken_up
    return share


# ── how often ───────────────────────────────────────────────────────────────


def held_back(link: LifeLink, board: Board) -> tuple[str, ...]:
    """Why a repeatable link counts once: the conservative rule's tests that
    failed (:attr:`LifeLink.unpriced`), a watched object the
    board has no share for; empty where it counts each turn."""
    if not link.repeatable:
        return ()
    words = list(link.unpriced)
    if link.route in ("set", "double"):
        # a later use moves only what changed since the last, which no board
        # carries: the life total set or doubled again
        words.append("a life total set or doubled again")
    if not board.reads(link.watched):
        words.append("a watched object the board has no share for")
    return tuple(words)


def _step_rate(link: LifeLink, board: Board) -> float:
    """A step trigger's uses a round by the rules (the card-draw number's
    reading): on every player's turn one a turn, on each opponent's one an
    opponent, on one player's one a round; where it moves the active
    player's life ("each player's upkeep … that player": whose ``each``),
    one a round, each player once (EVERYONE'S is per player)."""
    if link.whose == "each" and not link.per_player:
        return 1.0
    return {"each": board.opponents + 1.0, "opponents": float(board.opponents)}.get(
        link.turns, 1.0
    )


@gates.gated(held_back)
def uses(
    link: LifeLink,
    mana_value: float,
    board: Board,
    stays: Stays = "",
    *,
    note: Note = None,
) -> tuple[tuple[int, float], ...]:
    """How many times ``link`` is expected to be used on each of your turns,
    as ``(turn, uses)``, by the other numbers' machinery
    (``impact.use_turns``, ``impact.paced``): one held back
    (:func:`held_back`) once, in the share of games that reach its turn; a
    repeatable one each turn the card is out at its rate: a step trigger the
    rules' (:func:`_step_rate`), a player drawing the rules'
    (``mana_impact.rules_rate``), the card's own combat the board's measured
    shares (``Board.combat_rate``), an activated ability the measured
    use-rate table, no more often than the life, creatures and counters its
    cost spends allow (``impact.paced``). A link on a face the card reaches by
    transforming counts once, a turn later; one on the card's own leaving on
    the turn it leaves (``impact.leave_turns``); a Saga's chapter on its
    chapter's turn (``impact.at_chapter``)."""
    # (another family's link, read by name, carries no key)
    theirs = getattr(link, "amount_key", "") == how_many.THEIR_LOSS
    if theirs and link.turns == "each":
        # the loss counted is the one on your own turn; the other players' turns'
        # loss is uncounted (LOW), so their steps are too
        link = replace(link, turns="")
    if link.back_face:
        once = transformed_once(mana_value, board, link.loyalty_wait, link.loyalty)
        return at_once.on_turns(link, board, once)
    if getattr(link, "casts", "") and not held_back(link, board):
        _note(note, OWN_CASTS)
        if (hits := _off_turn_hits(link)) is not None:
            return hits
        if yours_to_hold(link):
            return ()  # left out with its word (:data:`YOURS_TO_HOLD`)
        return as_they_cast(link, mana_value, board, stays)
    if board.given_fires and getattr(link, "given_event", None) is not None:
        return at_once.on_turns(link, board, board.given_fires)
    if on_its_leaving(link, stays):
        token = link.delivery.startswith("granted:")
        # a chapter's token comes that many turns after the card
        made_at = mana_value + (max(0, link.chapter - 1) if token else 0)
        gone = leave_turns(made_at, board, "creature" if token else stays, token=token)
        return at_once.on_turns(link, board, gone)
    repeatable = link.repeatable and not held_back(link, board)
    start = mana_value if link.hosted is None else max(mana_value, link.hosted)
    activated = link.delivery in ("activated", "loyalty")
    rate: float | None = None
    if link.combat:
        _note(note, "Board.combat_rate")
        rate = board.combat_rate(link.combat)
    elif link.rated_by and not how_often.is_counted(link.rate_event):
        rate = rules_rate(link, board)
    elif repeatable and link.delivery == "triggered:attacks":
        _note(note, "Board.combat_rate")
    elif (
        repeatable
        and link.delivery.startswith("triggered")
        and link.delivery != "triggered:phase"
        and not (link.landfall or how_often.is_counted(link.rate_event))
    ):
        _note(note, "Board.event_rate")
    if repeatable and activated and link.use_kind:
        _note(note, "Board.use_rate")
    wait, arrival_share = sick_wait(link, board)
    step = own_turn_step(link)
    phase_step = repeatable and link.delivery == "triggered:phase"
    each = _step_rate(link, board) if phase_step else 1.0
    if phase_step and not step:
        arrival_share = passed_step_share(link, each, share=arrival_share)
    profile = use_turns(
        link.delivery,
        start,
        board,
        repeatable=repeatable,
        mana=max(0, link.mana_in - link.x) if activated else None,
        loyalty=(
            link.loyalty
            if link.delivery == "loyalty" or link.loyalty_wait != 0
            else None
        ),
        loyalty_wait=link.loyalty_wait,
        x=link.x if activated else 0,
        attacked=link.attacked,
        rate=rate,
        stays=stays,
        wait=wait,
        arrival_share=arrival_share,
        step=step,
        landfall=link.landfall,
        event=link.rate_event,
        use_kind=link.use_kind,
        refill=refill_of(link),
        exerted=link.untapped_by == EXERTED,
        animation=link.animation,
    )
    if phase_step:
        profile = tuple((turn, count * each) for turn, count in profile)
    profile = at_chapter(profile, link.chapter, board)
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
    paid = bounded / total
    if getattr(link, "own_use", None) is None:
        profile = _of_what_moved(link, profile)
    if getattr(link, "lone_attacker", False):
        # its target is there on a turn exactly one creature attacks
        alone = having.attacks_alone
        return tuple((turn, n * paid * alone(turn)) for turn, n in profile)
    return tuple((turn, count * paid) for turn, count in profile)


def _of_what_moved(
    link: LifeLink, profile: tuple[tuple[int, float], ...]
) -> tuple[tuple[int, float], ...]:
    """``profile`` cut to the uses that move one of the kind the line asks for as it
    resolves ("If you put a Cave onto the battlefield this way")."""
    if (moved := getattr(link, "this_way", None)) is None:
        return profile
    return tuple((t, n * having.moved_is(*moved, t)) for t, n in profile)


def as_they_cast(
    link: LifeLink, mana_value: float, board: Board, stays: Stays
) -> tuple[tuple[int, float], ...]:
    """The uses of one half of "whenever a player casts" (:attr:`LifeLink.casts`), or of
    "whenever a land an opponent controls enters" (their land drops, one a turn): that
    side's counted casts of the kind in each round the card is out
    (``data/own_cast_rates.json``), those on your own turn from the turn after it
    arrives (LOW: what is cast after it that turn), those on the turn after yours in
    every round; with ``casts_off`` the casts on the other player's turn alone. Each
    opponent casts at the counted rate."""
    from mtg_utils._analysis.links.cost_impact import casts_on

    def often(whose: str, which: str, kind: str, turn: int) -> float:
        if kind == LAND_PLAYED:
            # a land is played on its player's own turn, theirs as often as yours
            return board.land_drop_on(turn) if which == "own" else 0.0
        return casts_on(whose, which, kind, turn, board)

    side, _, kind = link.casts.partition(":")
    yours = side == "yours"
    mine, after = ("own", "other") if yours else ("other", "own")
    on_mine = 0.0 if link.casts_off and yours else 1.0
    on_after = 0.0 if link.casts_off and not yours else 1.0
    each = 1 if yours else board.opponents
    out: dict[int, float] = {}
    for arrived, weights in arrival_profiles(mana_value, board, stays):
        for turn, weight in weights:
            rate = on_after * often(side, after, kind, turn)
            if turn > arrived:
                rate += on_mine * often(side, mine, kind, turn)
            out[turn] = out.get(turn, 0.0) + weight * rate * each
    return tuple(sorted(out.items()))


def yours_to_hold(link: LifeLink) -> bool:
    """Whether ``link`` is your half of "whenever a player casts a spell, if it's not
    their turn" (Scytheclaw Raptor): a spell of your own you can keep for your turn."""
    return getattr(link, "casts_off", False) and link.whose == "yours"


def _held_unread(link: LifeLink, card: dict, board: Board) -> bool:
    """Whether :func:`yours_to_hold` is so of a card whose log holds no count of it."""
    if not yours_to_hold(link):
        return False
    return _off_turn_hits(own_counts.on(card, link, board)) is None


def _off_turn_hits(link: LifeLink) -> tuple[tuple[int, float], ...] | None:
    """The uses of one half of "whenever a player casts a spell, if it's not their
    turn": the card's own logged hits by turn, which are both players', at that side's
    counted share of them (``turn_events.off_turn``); ``None`` for any other line, and
    where either is not counted."""
    counted = getattr(link, "own_use", None)
    if not getattr(link, "casts_off", False) or counted is None or not counted.uses:
        return None
    share = turn_events.off_turn(link.card)
    if share is None:
        return None
    part = share if link.whose == "yours" else 1 - share
    return tuple((turn, hits * part) for turn, hits in enumerate(counted.uses, 1))


def _at_its_rate(link: LifeLink, board: Board, stays: Stays) -> LifeLink | None:
    """``link`` read repeating at its own rate (``impact.repeat_reading``),
    or ``None`` where there is no such reading or :func:`uses` still counts
    it once (a face reached by transforming, a use on the card's leaving)."""
    if link.back_face or on_its_leaving(link, stays):
        return None
    return repeat_reading(
        link,
        held_back(link, board),
        use_kind=link.use_kind,
        loyalty=link.loyalty is not None,
        event_rated=bool(
            link.combat
            or link.landfall
            or link.rate_event
            or link.rated_by
            or getattr(link, "casts", "")
        ),
    )


def _over_a_game(
    link: LifeLink,
    card: dict,
    board: Board,
    *,
    amount: Callable[[int], float] | None = None,
    note: Note = None,
) -> Life:
    """The life one reading of a link moves over a game: each use
    (:func:`uses`) at what it moves on its turn (:func:`link_life`), times
    :func:`chance`."""
    total = Life()
    board = as_it_ends(card, link, board)
    for turn, count in counted_uses(link, card, board, note=note):
        got = amount(turn) if amount is not None else None
        total += link_life(link, turn, board, card, amount=got, note=note).times(count)
    return total.times(chance(link, note=note))


def condition_word(link: LifeLink, card: dict, board: Board) -> str:
    """Why life on the card's own combat damage reads 0 where its condition has no
    reader (:data:`COMBAT_ASKS`), ``""`` for any other link: a condition the shared
    gates answer (``gates.on``), or the line's own count holds, is no condition left."""
    if not (link.combat_damage and link.conditional):
        return ""
    read = own_counts.on(card, gates.on(link, card), board)
    return COMBAT_ASKS if read.conditional else ""


def left_word(link: LifeLink, card: dict, board: Board) -> str:
    """Why the number counts ``link`` of ``card`` 0, ``""`` for one it sizes: its own
    facts, its condition, its amount."""
    return (
        link_status(link)
        or condition_word(link, card, board)
        or gates.since_word(own_counts.where_read(card, link, board), card)
        or gates.namesake_word(link, card, board)
        or gates.chosen_name_word(link, card)
        or amount_word(link, card, board)
        or (YOURS_TO_HOLD if _held_unread(link, card, board) else "")
        or (OTHER_CAST if _of_its_other_cast(link, card, board) else "")
    )


def _of_its_other_cast(link: LifeLink, card: dict, board: Board) -> bool:
    """Whether ``link`` is life that a keyword's cost pays for the card's OTHER cast
    ("Flashback—{1}{U}, Pay 3 life"; blitz, asked by the cast from the graveyard): the
    cast from the hand pays the mana cost (CR 118.9, 702.34a). The second cast's own
    figure holds it (``cast_turn.second_cast``), or the return's
    (``arriving_bodies.price``)."""
    from mtg_utils._analysis.links.cast_turn import second_cast
    from mtg_utils._analysis.links.enters import card_enter_links

    if (link.route, link.surface) != ("pay", "keyword"):
        return False
    if second_cast(card, printed_value(card)) is not None:
        return not isinstance(board.arrival, Again)
    return any(one.route == "cast" and one.gives_life for one in card_enter_links(card))


def _routes(
    link: LifeLink, card: dict, board: Board
) -> tuple[tuple[float, LifeLink], ...]:
    """The ways a use on the card's own combat damage can come, each with its weight
    (``impact.wait_routes``): one cast for its sneak or ninjutsu cost is attacking as it
    enters, and skips the wait. The card-draw number reads the same event so, and the
    two halves of one trigger ("you draw a card and lose 1 life") come equally often.
    Any other link has one way, itself."""
    from mtg_utils._analysis.links.draw_impact import skip_wait

    # (another family's link, read by its uses alone, carries no such fact)
    skip = skip_wait(link, card) if getattr(link, "combat_damage", False) else ""
    return wait_routes(link, board, skip)


def _uses_over_a_game(link: LifeLink, card: dict, board: Board) -> float:
    """How many times one reading of a link is expected to move life over a
    game: the count-once ceiling's measure (``impact.count_once_ceiling``)."""
    board = as_it_ends(card, link, board)
    profile = counted_uses(link, card, board)
    return sum(count for _turn, count in profile) * chance(link)


def counted_uses(
    link: LifeLink, card: dict, board: Board, *, note: Note = None
) -> tuple[tuple[int, float], ...]:
    """:func:`uses` of a reading of ``card``'s line, at the line's own count where
    ``board`` reads one (``own_counts.level``)."""
    note = own_counts.told(link, note)
    profile = _used_on(own_counts.before_its_gates(link), card, board, note)
    counted = getattr(link, "own_use", None)
    if counted is None:
        return profile
    left = _condition(None) if link.conditional and counted.asked else 1.0
    level = own_counts.level(link, profile, lambda _turn: left)
    level = own_counts.at_its_gates(link, level, card, board)
    return _of_what_moved(link, level)


def reading(link: LifeLink, card: dict, board: Board) -> LifeLink:
    """The reading of ``link`` the number counts: counting once is a ceiling
    on what it reads repeating at its own rate (the owner's ruling of
    2026-12-02, ``impact.count_once_ceiling``: the reading with fewer uses)."""
    link = fed.on(gates.on(link, card), card, board)
    link = own_counts.where_read(card, link, board)
    again = own_counts.at_its_rate(link, _at_its_rate(link, board, stays_as(card)))
    return count_once_ceiling(
        link, again, lambda one: _uses_over_a_game(one, card, board)
    )


#: The concepts of an instruction that makes mana, or a token that does.
_MAKES_MANA = frozenset({"ramp", "make_token"})


def mana_it_buys(link: LifeLink, card: dict) -> ManaLink | None:
    """The mana link of the ability a payment of life is the price of ("{T}, Pay 1 life:
    Add one mana of any color"; "{1}, {T}, Pay 1 life: Create a Treasure token"), or
    ``None``: its ability makes no mana, or it is no such payment."""
    from mtg_utils._analysis.links import gates
    from mtg_utils._analysis.links.mana import card_mana_links

    if link.route != "pay" or link.whose != "yours" or link.surface != "activation":
        return None
    unit = gates.unit_named(card, link.unit)
    if unit is None or not any(one.concept in _MAKES_MANA for one in unit.effects):
        return None
    # abilities of one {T} share a key: the mana asked tells them apart
    made = (
        one
        for one in card_mana_links(card)
        if one.ability == link.ability
        and one.kind in ("mana", "token")
        and (one.delivery, one.mana_in) == (link.delivery, link.mana_in)
    )
    found = list(made)
    # two abilities of one {T}: the one spending life is the paid one ({C} is free)
    paying = (one for one in found if any(what == "life" for what, _n in one.spends))
    return next(paying, next(iter(found), None))


def _spent_share(made: ManaLink, board: Board) -> Callable[[int], float] | None:
    """The share of your casts on a turn the mana of ``made`` may be spent on, where it
    may only be spent on some spells (``mana_use.spend``): a life paid for it is paid
    only where it is spent. ``None`` for any other mana, and where no count reads the
    kind."""
    from mtg_utils._analysis.links import card_kinds, mana_use

    got = mana_use.spend(made)
    kinds = got.kinds
    if got.word == mana_use.NO_ROW and card_kinds.stands(board):
        kinds = mana_use.played_kinds(made)
    if not kinds:
        return None
    return lambda turn: mana_use.kind_share(kinds, turn)


def _used_on(
    link: LifeLink, card: dict, board: Board, note: Note = None
) -> tuple[tuple[int, float], ...]:
    """:func:`uses` of one reading of ``card``'s: life paid for mana as often as the
    mana number makes it (one activation, one rate), as a pain land's damage is read."""
    made = mana_it_buys(link, card)
    # a token whose making also asks a creature is paid for when it is made, at the
    # activation's own uses (CR 602.2b: one use, one rate), not when it is spent
    if made is not None and not (made.kind == "token" and made.sacrifices):
        turns = mana_use_turns(made, card, board)
        share = _spent_share(made, board)
        if share is None:
            return turns
        return tuple((turn, count * share(turn)) for turn, count in turns)
    return uses(link, printed_value(card), board, stays_as(card), note=note)


def card_use_turns(
    link: LifeLink, card: dict, board: Board
) -> tuple[tuple[int, float], ...]:
    """When the number uses ``link`` over a game, ``(own turn, uses)`` per seen copy:
    the uses its value adds up (:func:`uses` on the :func:`reading` the count-once
    ceiling takes, each route of a use at its weight: :func:`_routes`), for a reader of
    a card's options turn by turn."""
    out: dict[int, float] = {}
    for weight, route in _routes(link, card, board):
        read = reading(route, card, board)
        profile = counted_uses(read, card, as_it_ends(card, read, board))
        if weight == 1:
            return profile
        for turn, used in profile:
            out[turn] = out.get(turn, 0.0) + weight * used
    return tuple(sorted(out.items()))


def permanents_given(card: dict, board: Board) -> float:
    """The permanents opponents give to be spared the life ``card`` takes
    (``rare_conditions.their_answer``), as often as its lines come."""
    given = 0.0
    for link in counted_links(card):
        kept = rare_conditions.their_answer(link, "life")
        if not kept or left_word(link, card, board):
            continue
        # the same uses, each of one life: the life they lose is that arm's share
        one = replace(link, amount=1, amount_kind="fixed", counts="", amount_key="")
        lost = link_moved(one, card, board).theirs / kept
        given += lost * (rare_conditions.their_answer(link, "permanent") or 0.0)
    return given


def link_moved(
    link: LifeLink,
    card: dict,
    board: Board,
    *,
    amount: Callable[[int], float] | None = None,
    note: Note = None,
) -> Life:
    """The life ``link`` is expected to move over a game for ``card``'s
    controller, at its counted reading (:func:`reading`); a land's payment to
    enter untapped by :func:`entry_payment`."""
    if link.surface == ENTRY_PAYMENT:
        return Life(yours=entry_payment(link, card, board, note=note))
    if (by_taps := _paid_by_taps(link, card, board, note)) is not None:
        return Life(yours=by_taps)
    if _adds_to_your_gains(link):
        return _more_life(link, card, board, note)
    if (
        condition_word(link, card, board)
        or gates.since_word(own_counts.where_read(card, link, board), card)
        or gates.namesake_word(link, card, board)
        or gates.chosen_name_word(link, card)
    ):
        return Life()
    moved = Life()
    routes = _routes(link, card, board)
    if len(routes) > 1:
        _note(note, "condition")
    for weight, route in routes:
        read = reading(route, card, board)
        got = _over_a_game(read, card, board, amount=amount, note=note)
        moved += got.times(weight)
    if _gives_its_creature_up(link, card):
        _note(note, THEIR_PRICE_ROW)
        return moved.times(quick_pass.factor(quick_pass.row(THEIR_PRICE_ROW)))
    if (there := _its_target_there(link, card, board)) < 1:
        _note(note, "stated")
        moved = moved.times(there)
    held = own_counts.on(card, link, board).own_use
    # (its own count holds no use after its bearer died)
    lives = 1.0 if held and held.holds else _bearer_lives(link, card, board)
    if lives == 1:
        return moved
    _note(note, "stated")
    return moved.times(lives)


def _adds_to_your_gains(link: LifeLink) -> bool:
    """Whether it makes your own life gains larger ("If you would gain life, you gain
    twice that much life instead")."""
    return (
        link.replaces == "GainLife"
        and link.route == "gain"
        and _side(link) == "yours"
        and link.counts in ("Offset", "Multiply")
    )


def _more_life(link: LifeLink, card: dict, board: Board, note: Note) -> Life:
    """What a larger gain adds (row R2L.G1): on each round it is out, the counted
    gains of yours, on your turn and the opponent's after it (``having.GAINED``), times
    what it adds to a gain of ONE ("that much", ``how_many.SOME``), where its condition
    holds on that turn (``gates.by_turn``: "while you have 5 or less life")."""
    from mtg_utils._analysis.links import having

    _note(note, MORE_LIFE_ROW)
    some = quick_pass.factor(quick_pass.row(MORE_LIFE_ROW))
    turns = turn_weights(printed_value(card), board, stays_as(card))
    link, met = gates.by_turn(link, card, board)

    def adds(turn: int) -> float:
        times = link.counts == "Multiply"
        became = link.amount_times if times else _amount(link, turn, board, card, None)
        return float(became or 0) - some

    got = sum(
        weight * met(turn) * adds(turn) * having.a_round(having.GAINED, turn)
        for turn, weight in turns
    )
    return Life(yours=got).times(chance(link, note=note))


def _its_target_there(link: LifeLink, card: dict, board: Board) -> float:
    """Of the casts a MODE of a spell is read on, the share that finds the artifact or
    enchantment it must destroy to bring you the life beside it ("Destroy target
    artifact or enchantment. You gain 2 life"): without a target the mode can't be
    chosen (CR 700.2a), so its life goes with the removals counted of it. 1 for any
    other line: a spell with no other mode is held until its target is there."""
    from mtg_utils._analysis.links.deaths import card_leave_links
    from mtg_utils._analysis.links.noncreature_impact import link_events

    if link.option is None or link.delivery != "spell" or link.route != "gain":
        return 1.0
    for one in card_leave_links(card):
        if (
            one.option == link.option
            and one.targeted
            and (one.route, one.reach) == ("destroy", "one")
            and not {"Creature", "Permanent"} & set(one.types)
        ):
            casts = math.fsum(
                share
                for _turn, share in cast_turns(
                    printed_value(card), board, stays_as(card)
                )
            )
            found = link_events(card, one, board, "theirs")
            return min(1.0, found / casts) if casts else 1.0
    return 1.0


def _gives_its_creature_up(link: LifeLink, card: dict) -> bool:
    """Whether a life link of an opponent's is what they get for sacrificing the
    creature the card enchants (``deaths.its_holders_choice``), one it leaves a creature
    (a Food or a Treasure it made of it is of no other use to them)."""
    if link.whose != "theirs" or not link.spends_itself:
        return False
    hosts = [lk for lk in card_leave_links(card) if lk.on_host]
    return any(map(its_holders_choice, hosts)) and not any(
        lk.route == RETYPE for lk in hosts
    )


def _bearer_lives(link: LifeLink, card: dict, board: Board) -> float:
    """The share of an Aura's casts its bearer outlives, for a trigger that repeats
    while the Aura is out: one whose own shrink kills the creature it is on goes to its
    owner's graveyard with it (CR 704.5f, 704.5m) and triggers no more (Stab Wound).
    The kills are the removal number's own, a use, on an opponent's creature."""
    if not (link.repeatable and link.delivery.startswith("triggered")):
        return 1.0
    kills = [
        card_per_use(card, shrink, board, "theirs")
        for shrink in card_leave_links(card)
        if shrink.on_host and shrink.role == "static" and shrink.route == "shrink"
    ]
    return max(0.0, 1.0 - max(kills)) if kills else 1.0


def _is_a_dearer_tap(link: LifeLink, card: dict) -> bool:
    """Whether ``link`` is the 1 life of a land's tap for mana that has another beside
    it which asks nothing but the tap ("{T}: Add {C}."): the free one is taken wherever
    the colour is not needed."""
    if not (link.tap and link.amount == 1 and _side(link) == "yours"):
        return False
    at = gates.unit_of(card, link)
    if at is None or "Land" not in at[0].card_types:
        return False

    def says(unit: AbilityUnit) -> list[str | None]:
        return [tag_of(effect.node) for effect in unit.effects]

    def is_free(unit: AbilityUnit) -> bool:
        asks = [tag_of(leaf) for c in unit.costs for leaf in iter_cost_leaves(c.node)]
        return says(unit) == ["Mana"] and asks == ["Tap"]

    return "Mana" in says(at[0].units[at[1]]) and any(map(is_free, at[0].units))


def _paid_by_taps(link: LifeLink, card: dict, board: Board, note: Note) -> float | None:
    """The life the coloured taps of such a land cost over a game, negative, yours: what
    one in play was counted to cost (its own count, else the six painlands' together),
    at the land's plays; ``None`` for any other link, or on a board nobody counted."""
    if not (having.counted_on(board) and _is_a_dearer_tap(link, card)):
        return None
    counted = land_uses.life()["taps"]
    own = counted["lands"].get(card.get("oracle_id"), counted["any"])
    _note(note, LAND_LIFE_TAPS)
    return -own["life"] * sum(share for _turn, share in land_plays(card, board))


def entry_payment(
    link: LifeLink, card: dict, board: Board, *, note: Note = None
) -> float:
    """The life a land-drop face pays to enter untapped over a game, negative, yours. On
    the board such lands were counted on, the share of their plays that paid as much
    life as this one asks (``data/land_life.json``: .33 for 3 life, .22 for 2). On any
    other, or for an amount nobody counted, a stated rule (the
    owner's decision 2 of 2026-12-16: a shock land pays its life when the
    mana has a use and never loses mana), negative, yours:
    ``-(life paid) x sum_t P(t) x use(t)``. ``P(t)`` is the share of a game's
    land drops made on own turn ``t`` (``mana_impact.land_drop_turns``: the
    board's land-drop rate times its reach; stated, every land drop alike), or
    the land's own plays where they are counted (``mana_impact.land_plays``),
    ``use(t)`` the FORCED share of untapped land drops on which all land mana
    was spent (``data/tapped_land_price.json``, measured on limited, carried
    to Brawl and Commander). The forced pair is right here, where the
    as-played pair is right for a land that always enters tapped: a shock land
    can enter untapped, so it is never held for an idle turn and is played on
    any land drop (``P(t)``), and its player pays exactly on the drops whose
    mana had a use, the share ``use(t)`` measured on untapped drops."""
    paid_on = land_uses.life()["paid"] if having.counted_on(board) else {}
    counted = paid_on.get(str(link.amount))
    if counted is not None:
        _note(note, LAND_LIFE_PAID)
        plays = sum(share for _turn, share in land_plays(card, board))
        return -float(link.amount or 0) * counted["share"] * plays
    _note(note, "land drops by own turn")
    _note(note, "tapped_land_price/use")
    paid = float(link.amount or 0)
    return -paid * sum(
        share * tapped_price_on(turn, "use") for turn, share in land_plays(card, board)
    )


# ── a card ──────────────────────────────────────────────────────────────────


def _loss_amount(loss: LifeLink, card: dict, board: Board) -> Callable[[int], float]:
    """What a drain's loss half made its players lose in one use on a turn:
    its amount over every player it reached (:func:`reach`; "each opponent
    loses 5 life. You gain life equal to the life lost this way")."""

    def lost(turn: int) -> float:
        players = reach(loss, board) if _side(loss) == "theirs" else 1
        return _amount(loss, turn, board, card, None) * max(1, players)

    return lost


def _pair_reads(links: list[LifeLink]) -> dict[int, LifeLink]:
    """For each drain half that counts "the life lost this way", the loss
    half whose uses and amount it takes (by position in ``links``)."""
    losses = {
        link.pair: link
        for link in links
        if link.pair and link.route in ("lose", "damage")
    }
    return {
        i: losses[link.pair]
        for i, link in enumerate(links)
        if link.pair in losses and link.route == "gain"
    }


def body_links_by_ability(card: dict) -> dict[str, tuple[BodyLink, ...]]:
    """The card's token links (``bodies.body_links``) by the ability key of
    the unit that makes them (``deaths.ability_key``, the key every other
    family's link carries; a ``BodyLink`` carries none): each face's units
    walked as ``body_links`` walks them, an instruction that makes creature
    tokens (``bodies.token_makers``) taking that face's next token link."""
    out: dict[str, tuple[BodyLink, ...]] = {}
    for tree in trees_for(dict(card)):
        made = iter(body_links(tree))
        for index, unit in enumerate(tree.units):
            if count := len(token_makers(tree, unit)):
                key = ability_key(tree, index, unit)
                out[key] = out.get(key, ()) + tuple(next(made) for _ in range(count))
    return out


def _others_on(card: dict, ability: str) -> bool:
    """Whether another family's link of ``card`` sits on the ability
    ``ability`` (``deaths.ability_key``): what the use moves beside life,
    cards, creatures removed, mana or tokens (:func:`body_links_by_ability`)."""
    from mtg_utils._analysis.links.deaths import card_leave_links
    from mtg_utils._analysis.links.draws import card_draw_links
    from mtg_utils._analysis.links.mana import card_mana_links

    return (
        ability in body_links_by_ability(card)
        or any(
            link.ability == ability
            for read in (card_draw_links, card_mana_links)
            for link in read(card)
        )
        or any(link.ability == ability for link in card_leave_links(card))
    )


def chosen_use(link: LifeLink) -> bool:
    """Whether a use is its controller's choice: an activated or loyalty
    ability, or one they may decline (``mana_impact.chooses``' reading)."""
    if link.delivery == "granted:activated":
        # its holder's controller uses it: an opponent's choice where it is on theirs
        return link.whose != "theirs"
    return link.delivery in ("activated", "loyalty") or link.optional


def _a_player_each(
    pairs: list[tuple[Life, LifeLink]], board: Board
) -> list[tuple[Life, LifeLink]]:
    """The links of one use, less the damage no player is left for: of several targets
    that must differ (:attr:`LifeLink.other_target`) each opponent is one, so one
    opponent takes the greatest of it and what is left hits something else."""
    if not any(link.other_target for _got, link in pairs):
        return pairs
    aimed = [pair for pair in pairs if pair[1].any_target]
    kept = sorted(aimed, key=lambda pair: -pair[0].worth)[: board.opponents]
    return [pair for pair in pairs if not pair[1].any_target or pair in kept]


def _by_unit(
    scored: list[tuple[Life, LifeLink]], card: dict, board: Board, paid: Paying | None
) -> list[tuple[Life, LifeLink]]:
    """Links of one ability unit added (a drain's halves are one use),
    exclusive outcomes weighed (``outcomes.combine``, part by part, its arms
    each link at its chance, ``together`` added), the best of its modes by
    :attr:`Life.worth`; a use its controller chooses whose life is all it
    moves is worth no less than declining it (``mana_impact.chooses``'
    rule); with ``paid``, whatever family counts something else of it."""
    units: dict[str, dict[int | None, list[tuple[Life, LifeLink]]]] = {}
    for got, link in scored:
        random = any(branch.kind == "random" for branch in link.branch)
        units.setdefault(link.unit or link.ability, {}).setdefault(
            None if random else link.mode, []
        ).append((got, link))
    read: list[tuple[Life, LifeLink]] = []
    for modes in units.values():
        for both in modes.values():
            pairs = _a_player_each(both, board)
            held = gates.arm_share((link for _got, link in pairs), card, board)
            value = _condition(None) if held is None else held
            parts = [
                combine(
                    [(got[part], link) for got, link in pairs],
                    value=value,
                    together=add,
                    reads_its_own_doing=_reads_its_own_doing,
                    reads_its_share=gates.weighs_its_arm(card),
                    opponents=board.opponents,
                )
                for part in range(len(Life._fields))
            ]
            got = Life(*parts)
            first = pairs[0][1]
            if (
                got.worth < 0
                and all(chosen_use(link) for _got, link in pairs)
                and not (
                    paid.buys_more(first.ability)
                    if paid
                    else _others_on(whole(card), first.ability)
                )
            ):
                got = Life()
            read.append((got, first))
    return taken_together.of_each_unit(
        read, card, board, worth=_worth, plus=Life.__add__, times=Life.times
    )


def _reads_its_own_doing(link: LifeLink) -> bool:
    """A link in the other arm of an "if you don't" reads the doing it asks
    about at a value of its own where another player decides it (the
    card-draw number's hook, ``outcomes.weighed``)."""
    return link.opponent_decides


def counted_links(card: dict) -> list[LifeLink]:
    """The card's life links, each read at its own ability's uses: a link of
    an ability whose every token link the token count holds at once a round
    (``BodyLink.once_a_round``: a maker whose amount or condition counts
    this turn's events, read on your own turn only) is held there too, so a
    payment that buys those tokens is paid as often as they are made (Elenda
    and Azor's "you may pay 4 life. If you do, create … equal to the number
    of cards you've drawn this turn")."""
    links = list(card_life_links(card))
    held = {
        key
        for key, bodies in body_links_by_ability(card).items()
        if bodies and all(body.once_a_round for body in bodies)
    }
    if not held:
        return links
    return [
        replace(link, turns="")
        if link.ability in held and link.turns in _ROUND_TURNS
        else link
        for link in links
    ]


#: A step trigger's turns that come round more than once a round.
_ROUND_TURNS: frozenset[str] = frozenset({"each", "opponents"})


class Paying(Protocol):
    """What the life a card pays buys (``paid.of_a_life``)."""

    def __call__(self, link: LifeLink, own: float, /) -> float:
        """The share of the payment's ``own`` uses that are paid."""
        ...

    def buys_more(self, ability: str) -> bool:
        """Whether any other family reads something the ability does."""
        ...


def link_paid(link: LifeLink, card: dict, board: Board, paid: Paying | None) -> Life:
    """:func:`link_moved`, a payment on the share of its own uses that what it buys
    counts (``paid``): what the card's figure holds of the line."""
    got = link_moved(link, card, board)
    if not paid or link.route != "pay":
        return got
    if link.surface not in ("activation", "resolution"):
        return got
    own = sum(used for _turn, used in card_use_turns(link, card, board))
    return got.times(paid(link, own))


def life_moved(
    card: dict,
    board: Board,
    deck: object = None,
    *,
    paid: Paying | None = None,
) -> LifeMoved:
    """The life ``card`` is expected to move over a game on ``board``, per
    seen copy (:class:`LifeMoved`): each life link's life (:func:`link_moved`;
    a drain's gain at its loss half's uses and amount), added within its
    ability unit (the best of its modes), then over the card's abilities by
    the shared summing rule (``impact.best_by_ability``: separate abilities
    added, the best within one, a use from the hand the alternative to
    casting, the best face; a drawback taken as it is). ``deck`` is not read
    yet (the counts are the board's). ``paid``, where given, is the share of a
    life payment's own uses that what it buys counts (``paid.of_a_life``)."""
    del deck
    links = counted_links(card)
    if not links:
        return LifeMoved()
    partners = _pair_reads(links)
    scored: list[tuple[Life, LifeLink]] = []
    left: list[tuple[str, str]] = []
    for i, link in enumerate(links):
        status = left_word(link, card, board)
        if status:
            # counted nowhere: a link the number does not size is no face's
            # or ability's value, so it never stands in for a sized one
            # (Westvale Abbey's payment against its back face's lifelink)
            left.append((status, link.verb))
            continue
        loss = partners.get(i)
        if loss is not None and link.counts in _THAT_MUCH and link.amount is None:
            # the gain of "the life lost this way": the loss half's reading,
            # its uses and its amount over every player it reached
            read = reading(loss, card, board)
            got = _over_a_game(
                _as_gain(link, read),
                card,
                board,
                amount=_loss_amount(loss, card, board),
            )
        else:
            got = link_paid(link, card, board, paid)
        scored.append((got, link))
    total = best_by_ability(
        own_counts.counted_apart(card, _by_unit(scored, card, board, paid), board),
        board.event_rate,
        zero=Life(),
        plus=Life.__add__,
        total=_total,
        times=Life.times,
        worth=_worth,
        floor=False,
        losses_stay=True,
        even=lambda life: bool(life.yours) and not life.worth,
    )
    counted = [link for link in links if not link_status(link)]
    return LifeMoved(
        *total,
        reach=max((reach(link, board) for link in counted), default=0),
        left=tuple(left),
    )


def _total(values: Iterable[Life]) -> Life:
    """``values`` added one after another from nothing."""
    out = Life()
    for value in values:
        out += value
    return out


def _worth(life: Life) -> float:
    return life.worth


def _as_gain(gain: LifeLink, loss: LifeLink) -> LifeLink:
    """The gain half of a drain read at its loss half's counted reading: the
    loss's use facts and amount facts (its uses, its chance, what holds it
    back), the gain's route and side; the amount itself is the loss's over
    the players it reached (:func:`_loss_amount`)."""
    return replace(
        loss,
        route=gain.route,
        verb=gain.verb,
        whose=gain.whose,
        per_player=gain.per_player,
        any_target=gain.any_target,
        target_side=gain.target_side,
    )
