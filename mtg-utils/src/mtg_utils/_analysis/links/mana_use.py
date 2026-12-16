"""The mana number in the owner's unit, MANA THAT HAD A USE: mana a player would
have spent (ADR-0073's glossary; the owner's decisions 3 and 17 of 2026-12-16).

ADR-0070's amendment "mana that had a use: rocks, mana creatures and lands put onto
the battlefield" (slice M1 of ``drafts/design-mana-that-had-a-use.md``). Beside
:func:`~links.mana_impact.mana_made`, which stays as it is (mana MADE beyond the land
drops) and is never added to this.

The input is the measured use share (``data/mana_use_share.json``,
``impact.mana_use_input``): on your own turn t with k mana beyond the land drops
(``1``, ``2``, ``3+``), the share of turns on which the j-th of them was spent
(over the turn and the opponent's turn after), measured on limited's 17Lands
replays and CARRIED to Brawl and Commander (the owner's decision 14: own timing,
carried worth). A card alone is the extra (the design's section 2: its own value,
no deck): a source of m extra mana on turn t reads ``sum over j = 1..m of
share_j(t, k = m)``.

When the mana comes is :func:`~links.mana_impact.mana_made`'s own reading, called,
never copied (``mana_impact.link_mana`` with a :data:`~links.mana_impact.UseShare`):
the board's arrival, reaches and stays, the wait, the conservative rule, the
count-once ceiling, a use its controller chooses floored at nothing, and the
combination over abilities and faces (``mana_impact.links_combined``). Two kinds
are read (M1): a rock, a mana creature or another repeatable source of mana, each
use its net on that turn at that turn's share; and a land put onto the
battlefield, from the turn after it arrives, each turn it stays at that turn's
share (the run counts out a land that arrived that turn). Every other link reads 0
with its slice's word (:func:`link_word`): the record never borrows a share for a
kind of mana the table does not hold (the owner's decision 13).

The edges (the design's section 2, "Edges, decided"): turn 1 at k of 2 or more has
no cell and reads the next turn's (stated); turns 11..20 are the run's INFO rows,
read as measured; past the table's last turn its last (stated; the boards stop at
turn 20 today); a k from a counted amount is the nearest whole mana (stated); the
fourth extra mana and beyond is unsized (:data:`FOURTH`); an untapped land put's
arrival turn reads nothing, with its word (:data:`ARRIVAL`; G196); an X reads 0 with
its word (:data:`X_AMOUNT`; G196).
"""

from __future__ import annotations

import math
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import replace
from typing import Any, NamedTuple

from mtg_utils._analysis.links import mana_impact as mi
from mtg_utils._analysis.links.impact import Board, mana_use_input
from mtg_utils._analysis.links.mana import TAPPED_ENTRY, ManaLink, card_land_costs

#: The statuses of an input, worst last.
_RANK = ("measured", "carried", "stated")
STATED = "stated"

# ── the words of a link the number reads at 0 (the design's sections 2 and 7) ──
#: Restricted mana (CR 106.6): the run held its turns out, so the unrestricted
#: share is not its (the owner's decision 13; the owner's question Q1).
RESTRICTED = "unsized: restricted mana: not in the table"
#: Firebending and the like (CR 702.189a): the owner, "firebending isn't ramp".
COMBAT = "unsized: combat-only mana: not ramp (the owner)"
#: "Activate only during an opponent's turn": the run's export kept no such link.
OPPONENT_TURN = "unsized: made only on an opponent's turn: not in the table"
#: A part of a sized link: its fourth extra mana and beyond (the owner's decision 13).
FOURTH = "unmeasured: the fourth extra mana and beyond"
#: A part of a sized link: an untapped land put's mana on the turn it arrives, read as
#: nothing (G196): the run counts out the lands that arrived that turn, so the table
#: has no cell for it (Nature's Lore).
ARRIVAL = "unmeasured: an untapped land's mana on the turn it arrives"
#: A part of a sized link: mana tokens that spend themselves (a Treasure, Gold)
#: and a permanent with a Treasure's own ability (Lotus Petal, G200), read as a
#: stock held from turn to turn (the design's 2.4), one stock a cast with a use's
#: chance on what is put in (G199): stated (a held token's turns independent in
#: the hazard; the expected held count read between the two whole rows of the
#: table).
HELD = "stated: mana tokens held as one stock"
#: A creature token sacrificed for mana (an Eldrazi Spawn or Scion): the run counts
#: a Treasure or Gold token as extra mana, never such a body (the owner's decision
#: 13: no borrowed share).
CREATURE_TOKEN = "unsized: a creature token sacrificed for mana: not in the table"
#: A token that puts a land onto the battlefield (a Lander, CR 111.10u): a land
#: put, not mana; no slice reads it yet.
LANDER = "unsized: a token that puts a land (a Lander): not in this slice"
#: A mana token whose use gives lands up: its net in lands is no slice's yet.
TOKEN_LANDS = "unsized: a mana token that gives lands up: not in this slice"
#: A part of a sized link: a ritual's mana read at its measured share, pooled over
#: adjacent turns to 2,000 turns (the owner's decision 21 of 2026-12-16).
POOLED = "measured, pooled over turns"
#: A part of a sized link: a ritual's net mana past the net the pooled share was
#: measured on (``rituals.read_to_net`` in the inputs file: 3,318 of its 3,447 turns
#: were net 2; the coordinator's G202 of 2026-12-16), unmeasured; the link is still
#: read by its first net mana, as M1's :data:`FOURTH`.
RITUAL_BEYOND = "unmeasured: a ritual's third net mana and beyond"
#: A ritual whose mana a stated condition gates (Cabal Ritual's threshold): the
#: run's ritual share is of every ritual cast, never of a condition met.
RITUAL_CONDITION = "unsized: a ritual's mana under a condition: not in the table"
#: Mana a permanent or an ability adds once in any shape but a Treasure's own
#: ability (a trigger, a granted or loyalty ability, a creature that spends
#: itself, more than one mana, mana asked: Goldspan Dragon's granted "Sacrifice:
#: add two"): the run's rituals are spells only (cast as an instant or a sorcery)
#: and it counted a Treasure or Gold token, never a nontoken permanent that
#: spends itself for mana. A permanent whose own ability is a Treasure's (Lotus
#: Petal) is read by the Treasure's stock (``mana_impact.spent_as_a_treasure``,
#: G200), stated.
ONE_SHOT = "unsized: one-shot mana a permanent adds: not in the table"
#: An extra land play, or a land put from your hand: slice M3's, at the seam.
LAND_PLAY = "an extra land play or a land from the hand: slice M3's"
#: A source whose mana every player gets (Mana Flare): two parts, slice M4's.
SYMMETRIC = "a symmetric source: slice M4's"
#: A land's own mana past its land drop (Ancient Tomb, Gaea's Cradle, a bounce land,
#: Lotus Field): slice M5's.
LAND_EXTRA = "a land's own extra mana: slice M5's"
#: A card whose own text takes lands (a bounce land's returned land, Lotus Field's
#: two): its net is slice M5's (the coverage words' renamed ``BOUNCE_WORD``).
LAND_TAKEN = "a land taken as it enters: its net is slice M5's"
#: An X in the source, or an open count ("any number"): its amount is not read here,
#: where the design's 2.10 offered a stated net (G196: no measured share fits an X).
X_AMOUNT = "an X or open amount: not in this slice"
#: A land given up for each land put (Crop Rotation, Knight of the Reliquary): no
#: extra land, as the run counts a fetch land's swap ("nets 0 by construction"); a
#: land's own swap (a fetch land) keeps the land drop's word.
SWAP = "a land given up for each land put: no extra land"
#: Lands there for one turn (Will Riker, First in the Field): the run counts out the
#: lands that arrived that turn, so their mana is not in the table.
ONE_TURN = "a land put for one turn: not in the table"


class ManaUsed(NamedTuple):
    """The mana number in mana that had a use, by part, NEVER summed (the owner's
    decisions 3 and 11): ``yours`` the extra mana the card makes you that had a use;
    ``theirs`` a symmetric source's for the opponents (slice M4's: 0 here);
    ``tapped_entry`` a land's tapped entry, negative, already in this unit
    (``mana_impact.tapped_entries_price``); ``made`` today's count of mana made
    (``mana_made`` less the tapped entry), in its own unit, INFO; ``status`` the
    worst input of the parts read (measured on limited, carried to Brawl and
    Commander, stated at an edge); ``left`` the links read at 0, each ``(word,
    verb)``."""

    yours: float
    theirs: float
    tapped_entry: float
    made: float
    status: str
    left: tuple[tuple[str, str], ...]


def _worst(statuses: set[str]) -> str:
    return max(statuses, key=_RANK.index) if statuses else ""


def link_word(link: ManaLink) -> str:
    """The word of a link the number reads at 0, by its own facts; ``""`` for a
    link it reads (a source of mana, a land put onto the battlefield, or a land's
    own plain mana, the land drop, which reads 0 by the definition)."""
    if link.kind == TAPPED_ENTRY:
        return ""
    if link.kind == "land_play" or (link.kind == "land" and link.from_zone == "Hand"):
        return LAND_PLAY
    if link.kind == "mana" and link.land_source and not link.back_face:
        # a land's own mana: past its land drop slice M5's; else the land drop,
        # nothing by the definition, whatever restricts its spending (Cavern of Souls)
        if link.counted or link.x or link.amount is None or (link.net or 0) > 1:
            return LAND_EXTRA
        return ""
    if link.whose == "each":
        return SYMMETRIC
    if link.restricted:
        return RESTRICTED
    if link.lasts == "combat":
        return COMBAT
    if link.lasts == "opponent_turn":
        return OPPONENT_TURN
    if link.x or link.open_count or (link.amount is None and not link.counted):
        return X_AMOUNT
    if link.kind == "token":
        # a mana token (the design's 2.4): one that spends itself held as a stock,
        # one that stays a source of mana; restricted, symmetric, combat-only and
        # X tokens keep the words above
        if link.net is None and link.basic:
            return LANDER
        if link.creature and link.spends_itself:
            return CREATURE_TOKEN
        if link.lands_lost:
            return TOKEN_LANDS
        return ""
    if link.kind == "mana" and not link.repeatable:
        # a ritual (the design's 2.5): a one-shot mana link a spell delivers, as
        # the run held its turns out; a permanent with a Treasure's own ability,
        # the Treasure's stock (G200)
        if mi.spent_as_a_treasure(link):
            return ""
        if link.delivery != "spell":
            return ONE_SHOT
        return RITUAL_CONDITION if link.conditional else ""
    if link.kind == "land" and link.temporary:
        return ONE_TURN
    if (
        link.kind == "land"
        and not link.land_source
        and link.amount is not None
        and link.lands_lost >= link.amount
    ):
        return SWAP
    return ""


class _Shares:
    """The measured share, read for one board, noting every input it reads (the
    worst is the record's status). A call is the mana of ``extra`` mana on own turn
    ``turn`` that had a use."""

    def __init__(self, board: Board) -> None:
        data = mana_use_input()
        self.table: Mapping[str, Mapping[str, Any]] = data["share"]
        self.turns = sorted(int(t) for t in self.table)
        #: the table's range of j: its widest row ("3+")
        self.widest = max(
            len(cell["shares"])
            for cells in self.table.values()
            for cell in cells.values()
        )
        self.board = str(data["meta"]["boards"][board.name])
        self.reaches = board.reaches
        self.statuses: set[str] = set()
        self.beyond = False
        self.stock = False

    def _cell(self, turn: int, k: int) -> Mapping[str, Any]:
        """The cell of own turn ``turn`` for ``k`` extra: the row whose shares run
        to k, the widest past it ("3+", the fourth extra mana and beyond noted
        unsized); a turn with none (turn 1 at k of 2 or more) the next turn's, past
        the table's last turn its last, each stated."""
        if k > self.widest:
            self.beyond = True
        want = min(k, self.widest)
        first, last = self.turns[0], self.turns[-1]
        start = min(max(turn, first), last)
        for at in range(start, last + 1):
            for cell in self.table[str(at)].values():
                if len(cell["shares"]) == want:
                    if at != turn:
                        self.statuses.add(STATED)
                    return cell
        msg = f"no cell of {want} shares from own turn {start}"
        raise KeyError(msg)

    def __call__(self, turn: int, extra: float) -> float:
        k = round(extra)
        if k < 1:
            return 0.0
        if k != extra:
            # a k from a counted amount: the nearest whole mana (stated)
            self.statuses.add(STATED)
        self.statuses.add(self.board)
        return sum(self._cell(turn, k)["shares"][:k])

    def _spent(self, turn: int, held: float) -> float:
        """Of ``held`` extra mana held on own turn ``turn``, the mana spent: the
        whole rows' ``sum over j = 1..n of share_j(turn, k = n)`` for n = min(held,
        3), a fractional held read between the two whole rows (stated); past the
        widest row the rest is held, unspent that turn (the fourth extra mana and
        beyond, unmeasured)."""
        if held <= 0:
            return 0.0
        if held > self.widest:
            self.beyond = True
            held = float(self.widest)
        low = math.floor(held)
        below = self(turn, low) if low else 0.0
        if low == held:
            return below
        return below + (held - low) * (self(turn, low + 1) - below)

    def held(self, made: Sequence[tuple[int, float]]) -> float:
        """Mana tokens that spend themselves (the design's 2.4): ``made`` the mana
        in them made on each own turn, per game; each is spent on the first turn
        its mana has a use. The expected held mana carried from turn to turn (in
        the games that reach the next turn, ``Board.reaches``) spends
        :meth:`_spent` on each turn; what had a use is that spending, in every
        game. Stated: the held turns are independent, and the stock is the
        expected held count."""
        adds: dict[int, float] = {}
        for turn, mana in made:
            adds[turn] = adds.get(turn, 0.0) + mana
        if not adds:
            return 0.0
        self.stock = True
        self.statuses.add(STATED)
        used = carried = 0.0
        for turn in range(min(adds), len(self.reaches)):
            reach = self.reaches[turn]
            if reach <= 0:
                break
            stock = carried + adds.get(turn, 0.0)
            spent = reach * self._spent(turn, stock / reach)
            used += spent
            after = self.reaches[turn + 1] if turn + 1 < len(self.reaches) else 0.0
            carried = (stock - spent) * after / reach
        return used


class _RitualShares:
    """A ritual's measured share (the owner's decision 21: ``tokens_and_rituals``'
    ``rituals``, pooled over adjacent turns to 2,000 turns), read for one board,
    noting every input it reads. A call is the mana of a ritual's ``net`` on own
    turn ``turn`` that had a use: the net times the share of the turns with a ritual
    and no other extra mana on which the whole net was spent (the design's 2.5), the
    net read no further than the net the share was measured on (G202: the third net
    mana and beyond unmeasured, :data:`RITUAL_BEYOND`). A net below nothing keeps
    its sign, as ``mana_made`` keeps it: a spell's own cost is no use its controller
    chooses (``mana_impact.chooses``)."""

    def __init__(self, board: Board) -> None:
        data = mana_use_input()
        self.cells: Mapping[str, Mapping[str, Any]] = data["tokens_and_rituals"][
            "rituals"
        ]["cells"]
        self.turns = sorted(int(t) for t in self.cells)
        self.board = str(data["meta"]["boards"][board.name])
        self.statuses: set[str] = set()
        #: the net the share was measured on (G202): a ritual's net past it reads
        #: only that far, the rest unmeasured (:data:`RITUAL_BEYOND`)
        self.read_to = int(data["tokens_and_rituals"]["rituals"]["read_to_net"])
        self.beyond = False

    def __call__(self, turn: int, extra: float) -> float:
        if not extra:
            return 0.0
        if extra > self.read_to:
            self.beyond = True
            extra = float(self.read_to)
        first, last = self.turns[0], self.turns[-1]
        at = min(max(turn, first), last)
        if at != turn:
            # past the table's last turn its last (stated)
            self.statuses.add(STATED)
        self.statuses.add(self.board)
        return extra * float(self.cells[str(at)]["share"])


def is_ritual(link: ManaLink) -> bool:
    """A ritual the number reads (the design's 2.5): a one-shot mana link a spell
    delivers, its word empty (no condition, no X)."""
    return (
        link.kind == "mana"
        and not link.repeatable
        and link.delivery == "spell"
        and not link_word(link)
    )


def _share_of(link: ManaLink, board: Board) -> _Shares | _RitualShares:
    """The share a link reads: a ritual its own pooled share, any other link the
    table's (:class:`_Shares`)."""
    return _RitualShares(board) if is_ritual(link) else _Shares(board)


def _counted_status(link: ManaLink) -> set[str]:
    """A ritual's amount counted off the board (Jeska's Will's cards in a hand):
    the count is ``mana_impact.count_on``'s reading, stated (as a counted k)."""
    return {STATED} if is_ritual(link) and link.counted else set()


def _arrives_untapped(link: ManaLink) -> bool:
    """A land put onto the battlefield untapped: its arrival turn reads nothing
    (:data:`ARRIVAL`)."""
    return link.kind == "land" and not link.tapped


def _asked_status(link: ManaLink) -> set[str]:
    """A land put by a use that asks mana: the asked mana is priced at the seam's
    forced share (``mana_impact._had_a_use``; the owner's decision 24), a share
    measured for a mana a tapped land withholds, read here for another kind of
    mana: stated."""
    if link.kind == "land" and mi.activation_mana(link) > 0:
        return {STATED}
    return set()


def _plain_in_full(
    read: Iterable[ManaLink], left: Iterable[ManaLink]
) -> list[ManaLink]:
    """The links ``read``, each plain arm of an "instead" whose upgrade arm is
    ``left`` unsized (with its word) read on EVERY use (the coordinator's G201 of
    2026-12-16): every use adds at least the plain arm (Cabal Ritual's {B}{B}{B};
    threshold adds five "instead"), so its arm's chance is off, as the owner's
    ruling G57 reads a plain part in full ("a card never reads below what it does
    with no condition met", ``impact.upgrade_worths``); the upgrade's extra stays
    unsized under the upgrade's word."""
    held = {
        one.group
        for link in left
        for one in link.branch
        if one.kind == "instead" and one.arm == "taken" and one.group is not None
    }
    return [
        replace(
            link,
            branch=tuple(
                one
                for one in link.branch
                if not (
                    one.kind == "instead" and one.arm == "rest" and one.group in held
                )
            ),
        )
        if any(one.kind == "instead" and one.group in held for one in link.branch)
        else link
        for link in read
    ]


def link_used(
    link: ManaLink, card: dict, board: Board, note: Callable[[str], None] | None = None
) -> tuple[float, str]:
    """One link's mana that had a use on ``board`` and its word (``""`` where it is
    read). ``note`` takes each input's status (the coverage row's)."""
    word = link_word(link)
    if word:
        return 0.0, word
    if any(one.kind == "instead" for one in link.branch):
        left = [other for other in mi.counted_links(card) if link_word(other)]
        (link,) = _plain_in_full([link], left)
    shares = _share_of(link, board)
    held = shares.held if isinstance(shares, _Shares) else None
    got = mi.link_mana(link, card, board, share=shares, held=held)
    if note is not None and got:
        for status in shares.statuses | _asked_status(link) | _counted_status(link):
            note(status)
    if isinstance(shares, _Shares) and shares.beyond and got:
        return got, FOURTH
    if isinstance(shares, _RitualShares) and shares.beyond and got:
        return got, RITUAL_BEYOND
    if got and is_ritual(link):
        return got, POOLED
    if got and isinstance(shares, _Shares) and shares.stock:
        return got, HELD
    if got and _arrives_untapped(link):
        return got, ARRIVAL
    return got, ""


def mana_with_a_use(
    card: dict, board: Board, deck: mi.ManaDeck | None = None
) -> ManaUsed:
    """``card``'s mana that had a use on ``board``, by part (:class:`ManaUsed`).
    ``deck`` only as :func:`~links.mana_impact.mana_made` reads it, for a counted
    amount (the deck's basic land types); which j a card's mana is in a deck is plan
    value's, never read here (the design's section 3)."""
    counted = mi.counted_links(card)
    tapped = [link for link in counted if link.kind == TAPPED_ENTRY]
    links = [link for link in counted if link.kind != TAPPED_ENTRY]
    price = mi.tapped_entries_price(tapped, card, board) if tapped else 0.0
    made = mi.mana_made(card, board, deck=deck) - price
    statuses: set[str] = set()
    if price:
        statuses |= {mi.tapped_entry_status(link, card, board) for link in tapped}
    left: list[tuple[str, str]] = []
    if links and card_land_costs(card):
        # its links stand on the lands it takes: the net is slice M5's
        left += [(LAND_TAKEN, link.verb) for link in links]
        links = []
    read: list[ManaLink] = []
    unsized: list[ManaLink] = []
    for link in links:
        word = link_word(link)
        if word:
            left.append((word, link.verb))
            unsized.append(link)
        else:
            read.append(link)
    read = _plain_in_full(read, unsized)
    shares = _Shares(board)
    rituals = _RitualShares(board)

    def share(link: ManaLink) -> _Shares | _RitualShares:
        return rituals if is_ritual(link) else shares

    yours = 0.0
    if read:
        _scored, total = mi.links_combined(
            read,
            lambda link: mi.link_mana(
                link, card, board, deck=deck, share=share(link), held=shares.held
            ),
            lambda link: mi.link_once_and_again(
                link, card, board, deck=deck, share=share(link), held=shares.held
            ),
            board,
        )
        yours = max(0.0, total)
    if yours:
        statuses |= shares.statuses | rituals.statuses
        for link in read:
            statuses |= _asked_status(link) | _counted_status(link)
        if shares.beyond:
            left.append((FOURTH, ""))
        if rituals.beyond:
            left.append((RITUAL_BEYOND, ""))
        if rituals.statuses:
            left.append((POOLED, ""))
        if shares.stock:
            left.append((HELD, ""))
        if any(_arrives_untapped(link) for link in read):
            left.append((ARRIVAL, ""))
    return ManaUsed(
        yours=yours,
        theirs=0.0,
        tapped_entry=price,
        made=made,
        status=_worst(statuses) or (shares.board if yours or price else ""),
        left=tuple(dict.fromkeys(left)),
    )
