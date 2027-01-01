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

Restricted mana (CR 106.6; slice M4, the owner's decision 20 of 2026-12-16; ADR-0070's
amendment "mana that had a use: restricted mana"): what it may be spent on is read off
the tree (``ManaLink.spend_on``, :func:`spend`), and mana for a kind of spell the
cast-rate file (``data/own_cast_rates.json``, ``cost_impact.own_casts``) has a row for
reads the same source's unrestricted reading times ``min(1, c_kind(t) / c_all(t))``,
your casts of the kind over all your casts on that own turn (:func:`kind_share`),
STATED (:data:`KIND_SHARE`); a union no row gives its larger single kind
(:data:`LARGER_KIND`), mana it may also spend on abilities by its spells alone
(:data:`ABILITY_PART`). Mana only for abilities (:data:`ABILITIES`) or for a kind no
row names (:data:`NO_ROW`: a creature type, legendary spells) stays unsized; a land's
own restricted mana keeps the land drop's reading or slice M5's word.

The quick pass, batch Q5b (ADR-0070's amendment "the quick pass: one-shot mana and
sweeps"; row Q5.4): one-shot mana a permanent adds (:data:`ONE_SHOT`) by a trigger
that fires once on your own turn, or by an activated ability that spends its own
permanent, reads the ritual's reading (:func:`reads_as_a_ritual`,
:func:`_as_a_ritual`), status quick pass; every other kind keeps the word.
"""

from __future__ import annotations

import math
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import replace
from typing import TYPE_CHECKING, Any, NamedTuple, cast

from mtg_utils._analysis.links import card_kinds as ck
from mtg_utils._analysis.links import cost_impact as ci
from mtg_utils._analysis.links import (
    fed,
    gates,
    having,
    holds,
    how_many,
    how_often,
    own_counts,
)
from mtg_utils._analysis.links import mana_impact as mi
from mtg_utils._analysis.links import quick_pass as qp
from mtg_utils._analysis.links.choices import own_choice
from mtg_utils._analysis.links.cost_changes import A_CONDITION
from mtg_utils._analysis.links.cost_impact import own_cast_rates_input
from mtg_utils._analysis.links.counter_impact import share_of_its_casts
from mtg_utils._analysis.links.deaths import ability_blockers
from mtg_utils._analysis.links.impact import (
    Board,
    _figure,
    arrival_profiles,
    mana_use_input,
)
from mtg_utils._analysis.links.mana import (
    TAPPED_ENTRY,
    YOUR_BURIED_LANDS,
    ManaLink,
    card_land_costs,
    card_mana_links,
)
from mtg_utils._card_ir.crosswalk.reads import SPEND_ABILITY, SPEND_SPELL
from mtg_utils._card_ir.paid_costs import split_id
from mtg_utils._card_ir.trees import trees_for

if TYPE_CHECKING:
    from mtg_utils._analysis.links.deaths import DeathLink

#: The quick pass's status (the owner's decisions 74 and 75): ranked worst of all.
QUICK = "quick pass"
#: The statuses of an input, worst last.
_RANK = ("measured", "carried", "stated", QUICK)
STATED = "stated"

# ── the words of a link the number reads at 0 (the design's sections 2 and 7) ──
#: Restricted mana (CR 106.6) spent only on abilities: the run held restricted
#: mana's turns out, and the cast-rate file counts casts, never activations (the
#: owner's decision 20 of 2026-12-16: unsized).
ABILITIES = "unsized: restricted mana only for abilities: no casts to read"
#: Restricted mana spent only on a kind of spell ``own_cast_rates.json`` has no row
#: for (a creature type, legendary spells, a mana value, a spell from a zone, a
#: chosen type, a spell with {X}) or under a restriction no read names (the owner's
#: decision 20: unsized; decision 13: no borrowed figure).
NO_ROW = "unsized: restricted mana: a kind of spell the cast-rate file has no row for"
#: :data:`NO_ROW`'s link that names a kind a deck plays, on a board whose decks
#: nobody counted by kind (Brawl, Commander): limited has a number for the line, so
#: it stays open, not learned (G520).
NO_COUNT = (
    "unsized: restricted mana: a kind of spell no count of this board's decks holds"
)
#: A part of a sized link: restricted mana read at the unrestricted share times the
#: share of your casts on that turn the restriction allows (the owner's decision
#: 20), stated.
KIND_SHARE = "stated: restricted mana read at its kind's share of your casts"
#: A part of a sized link: restricted mana that may also pay for abilities (a
#: Powerstone's, CR 111.10h), read by its spells' share alone: its spending on
#: abilities is unread.
ABILITY_PART = "unread: restricted mana's spending on abilities"
#: A part of a sized link: restricted mana for any of several kinds whose union the
#: file has no row for (creature or enchantment spells), read on each turn as its
#: larger single kind (the brief of 2026-12-16), stated.
LARGER_KIND = "stated: a union of kinds read as its larger single kind"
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
#: A land the card made a creature is tapped only while that creature stands, at a made
#: creature's own stay (``mana_impact.standing_land``).
MADE_LAND = "stated: a land made a creature taps while that creature stands"
#: A part of a sized link: mana tokens that spend themselves (a Treasure, Gold)
#: and a permanent with a Treasure's own ability (Lotus Petal, G200), read as a
#: stock held from turn to turn (the design's 2.4), one stock a cast with a use's
#: chance on what is put in (G199): stated (a held token's turns independent in
#: the hazard; the expected held count read between the two whole rows of the
#: table).
HELD = "stated: mana tokens held as one stock"
#: A part of a sized link: a creature token sacrificed for mana (an Eldrazi Spawn or
#: Scion). The run counts a Treasure or Gold token as extra mana, never such a body: the
#: quick pass reads it as the Treasure it could be (row :data:`GIVEN_UP_ROW`, HIGH:
#: colourless, and it is a body until then). The token's body is the other option of the
#: same choice (``choices.is_given_up``): the two figures are never added.
CREATURE_TOKEN = (
    "quick pass W1.spawn: a creature token held for its mana, as a Treasure"
)
GIVEN_UP_ROW = "W1.spawn"
#: The mana a card gives an opponent alone, read as your own of the same words
#: (:func:`used_by_them`).
FOR_THEM = "quick pass W1.theirs: the mana an opponent gets, as yours by the same words"
THEIRS_ROW = "W1.theirs"
#: phase's instruction for a promised gift.
_GIFT = "GiftDelivery"
#: A token that puts a land onto the battlefield (a Lander, CR 111.10u): a land
#: put, not mana; row B7.3 reads it (:func:`_as_a_land_put`), and this is its word
#: where that reads nothing.
LANDER = "unsized: a token that puts a land (a Lander): reads nothing"
#: A part of a sized link: a ritual's mana read at its measured share, pooled over
#: adjacent turns to 2,000 turns (the owner's decision 21 of 2026-12-16).
POOLED = "measured, pooled over turns"
#: Mana a Saga's later chapter adds, at the share of any extra mana on its turn.
AT_ITS_STEP = "at its own step, wanted or not: the share of any extra mana that turn"
#: Row R2M.G4: a land put only if the card looked at off a library is one.
IF_A_LAND = "quick pass: a land put as often as the card looked at is one"
#: A part of a sized link: a ritual's net mana past the net the pooled share was
#: measured on (``rituals.read_to_net`` in the inputs file: 3,318 of its 3,447 turns
#: were net 2; the coordinator's G202 of 2026-12-16), unmeasured; the link is still
#: read by its first net mana, as M1's :data:`FOURTH`.
RITUAL_BEYOND = "unmeasured: a ritual's third net mana and beyond"
#: A ritual whose mana a stated condition gates (Cabal Ritual's threshold): the
#: run's ritual share is of every ritual cast, never of a condition met.
RITUAL_CONDITION = "unsized: a ritual's mana under a condition: not in the table"
#: A ritual whose amount is COUNTED (The Last Agni Kai's "add that much {R}") and
#: whose mana a condition gates: the counted word comes first (G291.5), the lifted
#: reading of the count is read by no row (it would charge the spell's cost against
#: a count of 0).
RITUAL_COUNTED = (
    "unsized: a ritual's counted amount under a condition: the count is not read"
)
#: Mana a permanent or an ability adds once in any shape but a Treasure's own
#: ability (a trigger, a granted or loyalty ability, a creature that spends
#: itself, more than one mana, mana asked: Goldspan Dragon's granted "Sacrifice:
#: add two"): the run's rituals are spells only (cast as an instant or a sorcery),
#: and the run counted a Treasure, never a nontoken permanent that sacrifices itself
#: for mana. A permanent whose own ability is a Treasure's (Lotus
#: Petal) is read by the Treasure's stock (``mana_impact.spent_as_a_treasure``,
#: G200), stated.
THEIR_TURN = "unsized: mana on another player's turn"
ONE_SHOT = "unsized: one-shot mana a permanent adds: not in the table"
#: The deliveries of one-shot mana a permanent adds that the quick pass reads as a
#: ritual (row Q5.4 of ``data/quick_pass.json``; batch Q5b): a trigger the tree
#: says fires once on your own turn (the card's own enters, a Saga's chapter as its
#: lore counter is added, CR 715.2b; a beginning-of-phase trigger read once; a
#: delayed trigger is NOT one: a spell's "whenever ..., add" repeats). An
#: activated ability reads so only where it spends its own permanent
#: (:func:`reads_as_a_ritual`).
ONCE_TRIGGERS: frozenset[str] = frozenset(
    {"triggered:enters", "triggered:counter_added", "triggered:phase"}
)
#: An extra land play, or a land put from your hand, under a condition (Druid Class,
#: Thranduil's Company, Joint Exploration's kicker): the land lead measured none
#: (slice M3; the condition value of decision 80 is not this kind's).
PLAY_CONDITION = (
    "unsized: an extra land play or a land put from the hand under a condition: "
    "no cell of the land lead"
)
#: An extra land play, or a land put from your hand, the land lead has no cell for:
#: a repeating, event-opened or paid use (an activation, a loyalty ability, a
#: trigger on another event; Burgeoning's opponent-paced put is slice M3c's), or
#: more plays at once than the run measured (the coordinator's G236 and G240).
PLAY_NO_CELL = (
    "unsized: a repeating, event-opened or paid land put or extra land play "
    "(an opponent-paced one is slice M3c's): no cell of the land lead"
)
#: An extra land play on a card whose own text gives lands up apart from any one use
#: (``links.mana.card_land_costs``: The Gitrog Monster's upkeep sacrifice, Zell
#: Dincht's end-step return): the lead's spare lands are the ones it gives up, and the
#: run measured no such card (the check's section G).
PLAY_LANDS_GIVEN = (
    "unsized: an extra land play on a card whose own text gives lands up: "
    "no cell of the land lead"
)
#: A source whose mana every player gets (Mana Flare): two parts, slice M4's.
SYMMETRIC = "a symmetric source: slice M4's"
#: A land's own mana past its land drop (Ancient Tomb, Gaea's Cradle, a bounce land,
#: Lotus Field): slice M5's.
LAND_EXTRA = "a land's own extra mana: slice M5's"
#: A card whose own text takes lands (Lotus Field's two, The Gitrog Monster's): its net
#: is slice M5's (the coverage words' renamed ``BOUNCE_WORD``).
LAND_TAKEN = "a land taken as it enters: its net is slice M5's"
#: The own mana of a land that returns as many lands to the hand as it makes mana past
#: one (Arid Archway's {C}{C} for the land it returns, the bounce lands): on the turns
#: after, N lands with it give what N + 1 lands would, so its second mana is the
#: returned land's own and none is extra (the coordinator's G709.1). Its price is the
#: tapped entry's; the land card back in the hand is the draw family's.
RETURNED_LAND = "the returned land's own mana: no mana more than the two lands'"
#: An X in the source, or an open count ("any number"): its amount is not read here,
#: where the design's 2.10 offered a stated net (G196: no measured share fits an X).
X_AMOUNT = "an X or open amount: not in this slice"
#: A land given up for each land put (Crop Rotation, Knight of the Reliquary): no
#: extra land, as the run counts a fetch land's swap ("nets 0 by construction"); a
#: land's own swap (a fetch land) keeps the land drop's word.
SWAP = "a land given up for each land put: no extra land"
#: A mana ability that makes no mana beyond what it asks (a filter: ``net`` 0 or
#: less, "{1}, {T}: Add one mana of any color") or a {T} mana ability handed to a land
#: that already taps for one of its own (``on_land``: Abundant Growth's): the number's
#: answer is 0, it fixes colours (the quick pass's Q0: a zero answer).
NO_NET = "no net mana: a filter or a land's own mana in another colour"
#: A mana token that stays on the battlefield and makes less than its use asked (an
#: Icy Manalith, a Planet): it taps for one every later turn, so 0 is not its answer
STAYS_TOKEN = "a mana token that stays: its later turns unread"
#: A counted amount (a sacrificed creature's mana value, lands given up for as many,
#: up to X lands) that reads 0: the count and what it gives up or asks are not
#: netted against each other.
COUNTED_NOTHING = (
    "unsized: a counted amount that reads no mana: its count unread, or not netted "
    "against what it gives up"
)
#: A token made beside another outcome of a use that asks as much as the token makes
#: or more (Spiked Pit Trap's other die rows, Reckless Lackey's card): what is asked
#: pays for the other outcome too.
BESIDE_ANOTHER = (
    "unsized: a mana token beside another outcome of a use that asks as much or more"
)
#: The same token where the other outcome is nothing a number counts: a coin flip's
#: nothing (The Gold Saucer's {2} for half a Treasure). The token gives back less than
#: the ability asks, so it is not used for the mana, and 0 is the answer (G709.2).
ABOVE_ITS_PRICE = "a price that buys less mana than it costs: not used for the mana"
#: Lands there for one turn (Will Riker, First in the Field): the run counts out the
#: lands that arrived that turn, so their mana is not in the table.
ONE_TURN = "a land put for one turn: not in the table"


class ManaUsed(NamedTuple):
    """The mana number in mana that had a use, by part, NEVER summed (the owner's
    decisions 3 and 11): ``yours`` the extra mana the card makes you that had a use;
    ``theirs`` the opponents': their half of a symmetric source, and what the card gives
    them alone (:func:`for_them`);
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
    if getattr(link, "their_turn", False):
        return THEIR_TURN
    if _each_time(link):
        return ONE_SHOT
    if mi.is_early_land(link):
        # the land lead (slice M3): a symmetric play M4's, an X or open count, a
        # condition, and a kind the run has no cell for each keep a word
        if link.whose == "each":
            return SYMMETRIC
        if link.x or link.open_count or link.amount is None:
            return X_AMOUNT
        if link.conditional:
            return PLAY_CONDITION
        return "" if mi.lead_cells(link) is not None else PLAY_NO_CELL
    if link.kind == "mana" and link.land_source and not link.back_face:
        # a land's own mana: past its land drop slice M5's; else the land drop,
        # nothing by the definition, whatever restricts its spending (Cavern of Souls)
        if link.counted or link.x or link.amount is None or (link.net or 0) > 1:
            return LAND_EXTRA
        return ""
    if link.whose == "each":
        # mana handed to a land that already taps for one is nothing whoever's
        # land it is (:data:`NO_NET`)
        return NO_NET if link.on_land and no_net(link) else SYMMETRIC
    if link.restricted:
        word = spend(link).word
        if word:
            return word
    if link.lasts == "combat":
        return COMBAT
    if link.lasts == "opponent_turn":
        return OPPONENT_TURN
    if link.gives_x and no_net(link):
        return NO_NET
    if link.x or link.open_count or (link.amount is None and not link.counted):
        return X_AMOUNT
    if link.kind == "token":
        # a mana token (the design's 2.4): one that spends itself held as a stock,
        # one that stays a source of mana; restricted, symmetric, combat-only and
        # X tokens keep the words above
        if mi.is_lander(link):
            return LANDER
        if given_up(link) and no_net(link):
            # an ability that asks as much for the token as the token gives is used for
            # the body (Propagator Drone's {3}{G} for one Spawn)
            return ABOVE_ITS_PRICE
        if _beside_another(link) and not link.beside_answer:
            return ABOVE_ITS_PRICE
        return ""
    if link.kind == "mana" and not link.repeatable:
        # a ritual (the design's 2.5): a one-shot mana link a spell delivers, as
        # the run held its turns out; a permanent with a Treasure's own ability,
        # the Treasure's stock (G200)
        if mi.spent_as_a_treasure(link):
            return ""
        if link.delivery != "spell":
            # a use that asks as much as it makes: declining it is worth as much
            return NO_NET if no_net(link) else ONE_SHOT
        if link.conditional:
            return RITUAL_COUNTED if link.counted else RITUAL_CONDITION
        return ""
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


def _each_time(link: ManaLink) -> bool:
    """Whether a delayed trigger adds the mana each time its event comes this turn
    ("until end of turn, whenever you tap a Mountain for mana, add an additional {R}":
    Molten Tide, High Tide): no one shot and no source that stays, and what its spell
    asks is not on the link, so no number reads it."""
    return link.kind == "mana" and link.delivery == "delayed" and link.repeatable


def net_word(link: ManaLink) -> str:
    """The word of a link that makes no mana beyond what it asks (:func:`no_net`):
    :data:`NO_NET`, but :data:`STAYS_TOKEN` for a token that does not spend itself."""
    if link.kind == "token" and not link.spends_itself:
        return STAYS_TOKEN
    return NO_NET


def given_up(link: ManaLink) -> bool:
    """Whether ``link`` is a creature token sacrificed for mana, as
    :data:`CREATURE_TOKEN` reads it."""
    return link.kind == "token" and link.creature and link.spends_itself


def _body_status(link: ManaLink) -> set[str]:
    """The quick pass's status where the row of such a token reads it."""
    return {str(qp.row(GIVEN_UP_ROW)["status"])} if given_up(link) else set()


def shared(link: ManaLink) -> bool:
    """Whether what a token link's use asks buys another outcome too: an outcome
    it excludes (``branch``) or another instruction of the same ability
    (``beside``)."""
    return bool(link.branch) or link.beside


def no_net(link: ManaLink) -> bool:
    """Whether ``link`` makes no mana beyond what it asks (:data:`NO_NET`): a fixed
    amount, no X and no count, and a net of 0 or less, or one mana handed to a land
    as a {T} ability (the land taps for one of its own). A mana token the same, but
    for one made beside another outcome (:data:`BESIDE_ANOTHER`) and one a spell
    makes (the spell's cost is its cast's, not the token's)."""
    if link.gives_x:
        # X paid for X mana, now or later; {X}{X} for half of it: a use its player has
        # no gain from, whatever the X (LOW: idle mana kept as Treasures)
        return True
    if link.kind not in ("mana", "token") or link.amount is None:
        return False
    if link.x or link.counted or (link.kind == "token" and shared(link)):
        return False
    if link.kind == "token" and link.delivery == "spell":
        return False
    if link.net is not None and link.net <= 0:
        return True
    return bool(link.on_land and link.tap) and link.amount - (link.mana_in or 0) <= 1


#: The cast-rate file's row of every spell.
_EVERY = "all"
#: A spell type a spend restriction names (phase's string after
#: ``reads.SPEND_SPELL``), as the card types and narrowing tokens
#: ``cost_impact.kind_of`` reads to name the cast-rate file's row. Phase writes
#: "instant and sorcery spells" (Tablet of Discovery) and "instant and/or sorcery
#: spells" (Cormela, Glamour Thief) as one name: a spell of either type. Any other
#: name (a creature type, ``Legendary``, ``Colorless Eldrazi``) has no row.
_SPELL_KINDS: dict[str, tuple[tuple[str, ...], tuple[str, ...]]] = {
    "Creature": (("Creature",), ()),
    "Artifact": (("Artifact",), ()),
    "Enchantment": (("Enchantment",), ()),
    "Planeswalker": (("Planeswalker",), ()),
    "Battle": (("Battle",), ()),
    "Instant": (("Instant",), ()),
    "Sorcery": (("Sorcery",), ()),
    "Instant and Sorcery": (("Instant", "Sorcery"), ()),
    "Instant And/or Sorcery": (("Instant", "Sorcery"), ()),
    "Noncreature": ((), ("Non:Creature",)),
    "Colorless": ((), ("ColorCount:EQ:0",)),
    "Multicolored": ((), ("ColorCount:GE:2",)),
    "Historic": ((), ("Historic",)),
}


#: Those of them that name a type and nothing more.
_PLAIN_KINDS = frozenset(n for n, (_types, more) in _SPELL_KINDS.items() if not more)


class Spend(NamedTuple):
    """How restricted mana is read (the owner's decision 20): ``kinds`` the
    cast-rate file's rows of the spells it may pay for (one; or several whose union
    no row gives, read on each turn as the larger, :data:`LARGER_KIND`), empty for
    mana that can be spent on anything or that is unsized; ``abilities`` whether it
    may pay for abilities too (unread, :data:`ABILITY_PART`); ``word`` the word of
    restricted mana the number leaves unsized (:data:`ABILITIES`, :data:`NO_ROW`),
    ``""`` where it reads."""

    kinds: tuple[str, ...]
    abilities: bool
    word: str


def _union(forms: list[tuple[tuple[str, ...], tuple[str, ...]]]) -> str:
    """The cast-rate file's row of the spells of any of the types ``forms`` name
    (:data:`_SPELL_KINDS`); ``""`` where it has none, or one asks more than a type."""
    if not forms or any(narrowed for _types, narrowed in forms):
        return ""
    return ci.kind_of(sorted({t for types, _n in forms for t in types}), ())


def spend(link: ManaLink) -> Spend:
    """How ``link``'s mana is read by what it may be spent on
    (``ManaLink.spend_on``): any spell (``SpellOnly``) every spell's row; spell
    types the union's row where the file has one (instant or sorcery:
    ``instant_sorcery``), else each type's own; abilities alone, a type no row
    names (:data:`_SPELL_KINDS`), any other restriction, or a restriction with no
    alternative read: unsized."""
    if not link.restricted:
        return Spend((), abilities=False, word="")
    alts = link.spend_on
    abilities = SPEND_ABILITY in alts
    spells = tuple(
        dict.fromkeys(
            one.removeprefix(SPEND_SPELL) for one in alts if one.startswith(SPEND_SPELL)
        )
    )
    others = [
        one for one in alts if one != SPEND_ABILITY and not one.startswith(SPEND_SPELL)
    ]
    if not alts or others:
        return Spend((), abilities, NO_ROW)
    if not spells:
        return Spend((), abilities, ABILITIES)
    if "" in spells:
        return Spend((_EVERY,), abilities, "")
    if any(one not in _SPELL_KINDS for one in spells):
        return Spend((), abilities, NO_ROW)
    forms = [_SPELL_KINDS[one] for one in spells]
    if whole := _union(forms):
        return Spend((whole,), abilities, "")
    singles = tuple(dict.fromkeys(ci.kind_of(*form) for form in forms))
    if "" in singles:
        return Spend((), abilities, NO_ROW)
    return Spend(singles, abilities, "")


#: The mark of a kind read off what a deck plays (``card_kinds``), not off the
#: cast-rate file.
_PLAYED = "played:"
#: Between it and the card that asks, whose sets the share is read in.
_ASKED_BY = "@"


def played_kinds(link: ManaLink) -> tuple[str, ...]:
    """The kinds of spell restricted mana with no cast-rate row (:data:`NO_ROW`)
    reads (row B7.2): each named spell type's cast-rate row where it has one
    (Creeping Peeper's enchantments), else its row of what a deck plays
    (:data:`_PLAYED`; ``card_kinds.spell_share``: a creature type, an artifact
    subtype, legendary spells). Empty where no spell it names has either: a
    restriction by zone, by cost or to turning a permanent face up alone. The spell
    types it names stand as one where the file has a row of their union ("an instant or
    sorcery spell or a kicked spell"), as :func:`spend` reads them."""
    named = [
        alt.removeprefix(SPEND_SPELL)
        for alt in link.spend_on
        if alt.startswith(SPEND_SPELL) and alt != SPEND_SPELL
    ]
    whole = _union([_SPELL_KINDS[n] for n in named if n in _PLAIN_KINDS])
    out: list[str] = [whole] if whole else []
    for name in named:
        if whole and name in _PLAIN_KINDS:
            continue
        row = ci.kind_of(*_SPELL_KINDS[name]) if name in _SPELL_KINDS else ""
        if row:
            out.append(row)
        elif ck.spell_share(name) is not None:
            out.append(f"{_PLAYED}{name}{_ASKED_BY}{link.card}")
    return tuple(dict.fromkeys(out))


def board_word(word: str, link: ManaLink, card: dict, board: Board) -> str:
    """``word`` of ``card``'s ``link`` as ``board`` says it: :data:`NO_COUNT` for a
    :data:`NO_ROW` link naming a kind no count of ``board``'s decks holds;
    :data:`ABOVE_ITS_PRICE` for a Lander read as made, and on no turn worth what its
    use asks."""
    if word == NO_ROW and played_kinds(link) and not ck.stands(board):
        return NO_COUNT
    if word == LANDER and not getattr(link, "parked", False):
        return _as_a_land_put(fed.on(link, card, board), card, board, None)[1] or word
    return word


def _by_what_is_played(
    link: ManaLink, card: dict, board: Board, note: Callable[[str], None] | None
) -> tuple[float, str]:
    """Row B7.2's reading: the link's mana that had a use times the larger named
    kind's share of your spells (:func:`kind_share`), its other uses (an ability, a
    door, a card turned face up) unread; ``(0, NO_COUNT)`` off limited, where no
    composition was counted (:func:`board_word`), ``(0, NO_ROW)`` where no kind it
    names has a row."""
    kinds = played_kinds(link)
    if kinds and not ck.stands(board):
        return 0.0, NO_COUNT
    if not kinds or link.x or link.open_count:
        return 0.0, NO_ROW
    got = mi.link_mana(link, card, board, share=_Shares(board, kinds))
    if not got:
        return 0.0, NO_ROW
    if note is not None:
        note(qp.QUICK)
    return got, KIND_SHARE


def _as_a_land_put(
    link: ManaLink, card: dict, board: Board, note: Callable[[str], None] | None
) -> tuple[float, str]:
    """Row B7.3's reading of a Lander token: a basic land put tapped by the token's
    own use (``mana_impact._lander_put``), made as often as the card makes the token
    (a repeating trigger at its event's rate); ``(0, LANDER)`` where none is read as
    made, ``(0, ABOVE_ITS_PRICE)`` where each is made too late to be worth its use."""
    if link.repeatable:
        link = replace(link, unpriced=())
    got = mi.link_mana(link, card, board, share=_Shares(board))
    if not got:
        made = mi.link_mana(link, card, board, gross=True)
        return 0.0, ABOVE_ITS_PRICE if made else LANDER
    if note is not None:
        note(qp.QUICK)
    return got, ""


def _beside_plain_mana(link: ManaLink, links: Iterable[ManaLink]) -> bool:
    """Whether restricted mana made by tapping stands beside another mana ability of
    the card's own {T} that is read (Delighted Halfling): one tap makes one of the
    two, so the card's total keeps the plain one and adds nothing."""
    return link.tap and any(
        other.tap and other.kind == "mana" and not link_word(other) for other in links
    )


def kind_share(kinds: Sequence[str], turn: int, board: Board | None = None) -> float:
    """The share of your casts on own turn ``turn`` that restricted mana for
    ``kinds`` may pay for: ``min(1, c_kind(t) / c_all(t))``, the larger kind's for
    several (``cost_impact.own_casts``: your mean casts a turn, measured on
    limited, on a ``board`` in the asking card's own sets theirs); a :data:`_PLAYED`
    kind its share of the nonland cards a deck plays, on every turn."""
    every = ci.own_casts(_EVERY, turn, board)
    if every <= 0:
        return 0.0

    def share(one: str) -> float:
        if one.startswith(_PLAYED):
            name, _, asker = one.removeprefix(_PLAYED).partition(_ASKED_BY)
            return ck.settled(lambda at: ck.spell_share(name, at) or 0.0, asker)
        return ci.own_casts(one, turn, board) / every

    return min(1.0, max(share(one) for one in kinds))


class _Shares:
    """The measured share, read for one board, noting every input it reads (the
    worst is the record's status). A call is the mana of ``extra`` mana on own turn
    ``turn`` that had a use; of restricted mana for ``kinds`` (:class:`Spend`), that
    times the kinds' share of your casts on that turn (:func:`kind_share`), stated."""

    def __init__(self, board: Board, kinds: tuple[str, ...] = ()) -> None:
        self.kinds = kinds
        data = mana_use_input()
        self.table: Mapping[str, Mapping[str, Any]] = data["share"]
        self.turns = sorted(int(t) for t in self.table)
        #: the table's range of j: its widest row ("3+")
        self.widest = max(
            len(cell["shares"])
            for cells in self.table.values()
            for cell in cells.values()
        )
        self.at = board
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
        got = sum(self._cell(turn, k)["shares"][:k])
        return _allowed(self, turn, got)

    def spent(self, turn: int, held: float) -> float:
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
        :meth:`spent` on each turn; what had a use is that spending, in every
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
            spent = reach * self.spent(turn, stock / reach)
            used += spent
            after = self.reaches[turn + 1] if turn + 1 < len(self.reaches) else 0.0
            carried = (stock - spent) * after / reach
        return used


def saved_share(board: Board) -> _Shares:
    """The use share a mana SAVED on a cast is read at (the owner's decision 114;
    ADR-0070's amendment "a saved mana that had a use"; ``cost_impact``'s had-a-use
    parts): the table's share for mana that can be spent on anything, on ``board``.
    :meth:`_Shares.spent` of the mana saved on an own turn, held as that many extra
    mana that turn, is the part of it that had a use; the object notes each input it
    read (``statuses``) and a saving past the widest row (``beyond``)."""
    return _Shares(board)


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

    def __init__(self, board: Board, kinds: tuple[str, ...] = ()) -> None:
        self.kinds = kinds
        data = mana_use_input()
        self.cells: Mapping[str, Mapping[str, Any]] = data["tokens_and_rituals"][
            "rituals"
        ]["cells"]
        self.turns = sorted(int(t) for t in self.cells)
        self.at = board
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
        return _allowed(self, turn, extra * float(self.cells[str(at)]["share"]))


def _allowed(shares: _Shares | _RitualShares, turn: int, got: float) -> float:
    """``got``, a share's reading on own turn ``turn``, times the share of your
    casts its restricted mana may pay for (:func:`kind_share`), stated; as it is for
    mana that can be spent on anything."""
    if not shares.kinds:
        return got
    shares.statuses.add(STATED)
    return got * kind_share(shares.kinds, turn, shares.at)


def is_ritual(link: ManaLink) -> bool:
    """A ritual the number reads (the design's 2.5): a one-shot mana link a spell
    delivers, its word empty (no condition, no X)."""
    return (
        link.kind == "mana"
        and not link.repeatable
        and link.delivery == "spell"
        and not link_word(link)
    )


def reads_as_a_ritual(link: ManaLink) -> bool:
    """One-shot mana a permanent adds (:data:`ONE_SHOT`) that the quick pass reads
    at the ritual's pooled share (row Q5.4): a fixed amount on the card's own front
    face, delivered by a trigger of :data:`ONCE_TRIGGERS` or by an activated ability
    that spends its own permanent (sacrificed, or returned to the hand). Not a
    granted ability (a Treasure's own mana raised by another card: the token
    stock's), a loyalty ability, an attack or death trigger, a counted amount, a
    back face, or an activated ability that keeps its permanent (a repeatable
    ability the link reads once): each keeps :data:`ONE_SHOT`."""
    if link_word(link) != ONE_SHOT or link.back_face or link.counted:
        return False
    if link.delivery == "activated":
        return link.spends_itself
    return link.delivery in ONCE_TRIGGERS


def is_past_its_share(link: ManaLink, board: Board) -> bool:
    """Whether one-shot mana a permanent adds (:func:`reads_as_a_ritual`) nets more
    than its share was measured on (:data:`RITUAL_BEYOND`): the rest counts nothing."""
    return reads_as_a_ritual(link) and (link.net or 0) > _RitualShares(board).read_to


def _comes_unasked(link: ManaLink, card: dict) -> bool:
    """Whether the mana comes as its permanent enters and its trigger asks nothing else
    (a condition its cast always holds, "if you cast it", is none; "if it was bargained"
    asks a price, on the cast that paid it too: the card as printed says it). A mode of
    a choice is picked when the mana is wanted ("choose one: put a +1/+1 counter ...;
    add two mana of any one color"). More than ONE mana is what the card is played for:
    its player waits for the turn that has a use for it, as for a ritual's."""
    if (
        link.delivery != "triggered:enters"
        or link.option is not None
        or link.amount != 1
    ):
        return False
    printed = {**card, "oracle_id": split_id(str(card.get("oracle_id") or ""))[0]}
    at = gates.unit_of(printed, link)
    if at is None:
        return False
    tree, index = at
    return A_CONDITION not in ability_blockers(tree, tree.units[index])


def _as_a_ritual(
    link: ManaLink, card: dict, board: Board, note: Callable[[str], None] | None
) -> tuple[float, str]:
    """Row Q5.4's reading of one-shot mana a permanent adds: the ritual's reading
    (:class:`_RitualShares`: its net, read to the net the share was measured on, at
    the pooled share of its turn of use; the turn and the uses ``mana_made``'s own),
    status quick pass. A Saga's chapter past its first comes as your first main phase
    begins, whether you want the mana or not (CR 505.4): the share of any extra mana of
    that turn, not a ritual's, cast when it is wanted. So does the ONE mana a permanent
    adds as it enters and asks nothing for ("When this creature enters, add one mana of
    any color"): it is cast for itself. One that adds more is cast for its mana, and
    one that asks something first ("if you attacked this turn"; a bargain) is held until
    that is so, and for a use of its mana with it: the ritual's share. ``(0, ONE_SHOT)``
    where :func:`reads_as_a_ritual` refuses it or it makes no net mana."""
    if not reads_as_a_ritual(link):
        return 0.0, ONE_SHOT
    forced = (link.chapter or 0) > 1 or _comes_unasked(link, card)
    kinds = spend(link).kinds
    shares = _Shares(board, kinds) if forced else _RitualShares(board, kinds)
    got = mi.link_mana(link, card, board, share=shares)
    if not got:
        return 0.0, ONE_SHOT
    if note is not None:
        note(qp.QUICK)
    if isinstance(shares, _Shares):
        return got, AT_ITS_STEP
    return got, RITUAL_BEYOND if shares.beyond else POOLED


def _share_of(link: ManaLink, board: Board) -> _Shares | _RitualShares:
    """The share a link reads: a ritual its own pooled share, any other link the
    table's (:class:`_Shares`); restricted mana either times its kinds' share of
    your casts (:func:`spend`)."""
    kinds = spend(link).kinds
    return _RitualShares(board, kinds) if is_ritual(link) else _Shares(board, kinds)


def _spend_words(links: Iterable[ManaLink]) -> list[str]:
    """The words of the restricted mana among ``links`` the number reads
    (:data:`KIND_SHARE`, :data:`ABILITY_PART`, :data:`LARGER_KIND`)."""
    words: list[str] = []
    for link in links:
        got = spend(link)
        if got.kinds:
            words.append(KIND_SHARE)
            if got.abilities:
                words.append(ABILITY_PART)
            if len(got.kinds) > 1:
                words.append(LARGER_KIND)
    return words


def _counted_status(link: ManaLink) -> set[str]:
    """A ritual's amount counted off the board (Jeska's Will's cards in a hand):
    the count is ``mana_impact.count_on``'s reading, stated (as a counted k)."""
    return {STATED} if is_ritual(link) and link.counted else set()


def _arrives_untapped(link: ManaLink) -> bool:
    """A land put onto the battlefield untapped: its arrival turn reads nothing
    (:data:`ARRIVAL`). Not a land put from the hand: the land lead reads its own
    turn (G236's odd offer 3)."""
    return link.kind == "land" and not link.tapped and not mi.is_early_land(link)


def _lead_status(link: ManaLink) -> set[str]:
    """An early land read off the land lead (``mana_impact.lead_kind``): stated,
    every cell past the play's own turn and the static's every cell being stated
    (the owner's decision 25; the coordinator's G261: QUICK PASS readings)."""
    if link.if_it_is_one:
        return {qp.QUICK}
    return {STATED} if mi.lead_kind(link) else set()


def handed_to_its_kind(link: ManaLink, card: dict) -> bool:
    """Whether the number reads a mana ability a static hands to a kind of yours on
    ``card`` alone, itself one of the kind (``mana_impact._tapped_by_its_own``)."""
    if link.delivery != "granted:activated":
        return False
    return mi._tapped_by_its_own(link, card).delivery == "activated"  # noqa: SLF001


def _handed_status(link: ManaLink, card: dict) -> set[str]:
    """That the card stands for its whole kind is stated, whatever its tap's share."""
    return {STATED} if handed_to_its_kind(link, card) else set()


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


#: The words a row of the quick pass answers with the family's own reading of the link
#: (:func:`_by_word`), each with its row.
_BY_WORD: dict[str, str] = {
    LAND_EXTRA: "WW.1",
    SYMMETRIC: "WW.2",
    PLAY_CONDITION: "WW.3",
    PLAY_NO_CELL: "WW.4",
    ONE_SHOT: "WW.5",
    BESIDE_ANOTHER: "WW.6",
    THEIR_TURN: "R2M.their-turn.e5",
}


def _once_they_lost(
    share: _RitualShares, least: int, board: Board
) -> Callable[[int, float], float]:
    """``share`` on the turns an opponent has lost ``least`` life or more."""
    return lambda turn, extra: (
        share(turn, extra) * how_many.their_loss(least, board, turn)
    )


def _on_their_turn(board: Board) -> Callable[[int, float], float]:
    """Mana you have on each other player's turn: used where you cast a spell then, the
    counted casts of yours a turn that is not your own (``own_cast_rates.json``)."""
    casts = own_cast_rates_input()["yours"]["other"]["all"]["mean"]

    def used(turn: int, extra: float) -> float:
        return extra * board.opponents * casts[min(turn, len(casts)) - 1]

    return used


def _mean_chance(link: ManaLink, card: dict, board: Board) -> float | None:
    """The counted chance that what a land play waits for is there over the turns
    ``card`` is out, another creature of a kind ("another Elf": Thranduil's Company) or
    a Class's level (``gates.share``: Druid Class); ``None`` where it asks for none or
    no file answers."""
    if link.asks is None:
        return None
    kind, least, _others = link.asks
    if kind == holds.LEVEL:
        return gates.share(link, card, board)
    out = [
        (weight, having.chance(kind, least, board, turn, out=True, itself=False))
        for turn, weight in mi.turn_weights(
            mi.printed_value(card), board, mi.stays_as(card)
        )
    ]
    whole = sum(weight for weight, _chance in out)
    if not whole or any(chance is None for _weight, chance in out):
        return None
    return sum(weight * (chance or 0) for weight, chance in out) / whole


def _by_word(
    link: ManaLink,
    card: dict,
    board: Board,
    note: Callable[[str], None] | None,
    word: str,
) -> tuple[float, str]:
    """A link its slice left at ``word``, read by the word's row (:data:`_BY_WORD`):
    ``(0, word)`` where no row holds it, the link stands on another face, its mana is
    gone with the combat, or it makes nothing. A land's own mana past its drop and
    either half of a symmetric source at the use share of any other extra mana; an
    extra land play under a condition, by an event or a paid use as the static one, a
    play each own turn the card is out; one-shot mana at the ritual's share; a mana
    token beside an answer to a permanent, a card or a counter with nothing asked for
    it (what the use asks is that one's price; any other :data:`ABOVE_ITS_PRICE`). A
    condition is read at the one condition value ("if an opponent lost life this turn"
    at its counted chance, by turn; another creature of a kind at the counted chance
    you have one),
    an event at ``Board.event_rate``, the mana of the creature's own attack each attack
    at the use share of any extra mana (Conduit of Storms). LEFT at its word: mana
    only abilities or an unread kind of
    spell may spend, a land that taps itself for the put, a land turned face up (its
    turning is paid), one-shot mana by an activated, granted or counted ability, or
    by a delayed trigger that goes off each time this turn."""
    row_id = _BY_WORD.get(word, "")
    if (
        not row_id
        or link.back_face
        or link.lasts == "combat"
        or link.cast_elsewhere
        or getattr(link, "parked", False)
    ):
        return 0.0, word
    row = qp.row(row_id)
    kinds, _abilities, no_row = spend(link)
    paid_by_a_land = word == PLAY_NO_CELL and link.land_source
    turned_up = word == LAND_EXTRA and link.delivery != "activated"
    # "whenever this creature attacks, add {R} at the beginning of your next main phase"
    own_attack = word == ONE_SHOT and link.delivery == "delayed" and link.sick
    uncounted = (
        word == ONE_SHOT
        and not own_attack
        and (
            link.counted
            or _each_time(link)
            or not link.delivery.startswith(("triggered", "delayed"))
        )
    )
    if no_row or paid_by_a_land or turned_up or uncounted:
        return 0.0, word
    comes, factor = 1.0, qp.factor(row)
    shares: Callable[[int, float], float] = _Shares(board, kinds)
    if word == SYMMETRIC:
        link = replace(link, whose="yours")
        if mi.is_lander(link):
            got, _why = _as_a_land_put(link, card, board, note)
            return got, "" if got else word
    if word in (PLAY_CONDITION, PLAY_NO_CELL):
        if link.delivery.startswith("triggered"):
            comes = how_often.a_turn(
                link.rate_event,
                board,
                arrival_profiles(mi.printed_value(card), board, mi.stays_as(card)),
            )
        there = _mean_chance(link, card, board)
        comes *= 1.0 if there is None else there / factor
        counted = own_counts.on(card, link, board).own_use
        link = replace(
            link,
            kind="land_play",
            delivery="static",
            repeatable=True,
            tap=False,
            sick=False,
            mana_in=0,
            conditional=False,
            unpriced=(),
        )
        if counted is not None and counted.holds:
            # the event, the condition and the price are in the line's own count
            comes = factor = 1.0
        elif counted is not None:
            board = replace(board, own_counts=False)
            ours = sum(n for _turn, n in mi.card_use_turns(link, card, board))
            ours *= comes * factor
            capped = own_counts.level(replace(link, own_use=counted), ((1, ours),))
            comes *= capped[0][1] / ours if ours else 1.0
    elif own_attack and link.amount:
        got = (
            link.amount
            * float(_figure("delivered_share", "value"))
            * sum(
                weight * board.attack_rate * shares(turn, link.amount)
                for turn, weight in mi.turn_weights(
                    mi.printed_value(card), board, mi.stays_as(card), 1
                )
            )
        )
        if note is not None:
            note(qp.QUICK)
        return got * qp.factor(row), ""
    elif word == ONE_SHOT:
        shares = _RitualShares(board, kinds)
        if link.asks is not None and link.asks[0] == how_many.THEIR_LOSS:
            # "if an opponent lost life this turn": counted by turn, never the value
            link, shares = (
                replace(link, conditional=False),
                _once_they_lost(shares, link.asks[1], board),
            )
    elif word == BESIDE_ANOTHER:
        link = replace(link, mana_in=0, net=link.amount)
    elif word == THEIR_TURN:
        link, shares = replace(link, their_turn=False), _on_their_turn(board)
    elif link.repeatable and link.delivery.startswith("triggered"):
        link = replace(link, unpriced=())
    held = shares.held if isinstance(shares, _Shares) else None
    got = mi.link_mana(link, card, board, share=shares, held=held)
    got *= factor * comes
    if got <= 0:
        return 0.0, word
    if note is not None:
        note(qp.QUICK)
    return got, ""


def _beside_another(link: ManaLink) -> bool:
    """Whether a mana token is made beside another outcome of a use that asks as much
    or more, or a spell adds mana beside another effect (Narset's Rebuke; a mode is
    alone in its cast) (:data:`BESIDE_ANOTHER`)."""
    if link.kind == "mana":
        return link.beside and link.option is None
    asks = link.net is not None and link.net <= 0
    return link.kind == "token" and shared(link) and asks and not no_net(link)


def counted_gross(link: ManaLink) -> bool:
    """Whether a mana token is counted at every use of an ability that asks as much mana
    as the token gives, or more, for what else it does (a card, a counter, an answer):
    no family charges what the use asks (the coordinator's G805)."""
    return link.delivery == "activated" and link.beside_answer and _beside_another(link)


def is_kept_for_later(link: ManaLink, card: dict, board: Board) -> bool:
    """Whether a mana token that is no creature is bought with as much mana as it
    gives, or more, by an ability the card's own copies were counted using: their
    players turned mana with no use that turn into mana of a later one, which is no
    filter. Nothing is taken off for the mana asked (HIGH where it had a use)."""
    return (
        link.kind == "token"
        and link.delivery == "activated"
        and link.spends_itself
        and not link.creature
        and no_net(link)
        and own_counts.on(card, link, board).own_use is not None
    )


def _land_cost_word(link: ManaLink, card: dict) -> str:
    """The word of a link of a card whose own text takes lands of yours
    (``mana.card_land_costs``), which no number counts; ``""`` on every other card."""
    costs = card_land_costs(card)
    if not costs or link.kind == TAPPED_ENTRY:
        return ""
    if mi.lead_kind(link):
        return PLAY_LANDS_GIVEN
    back = sum(cost.lands for cost in costs)
    if (
        all(cost.when == "enters" and cost.returned for cost in costs)
        and link.kind == "mana"
        and link.land_source
        and link.amount is not None
        and link.amount == link.net == mi.LAND_DROP + back
    ):
        return RETURNED_LAND
    if link.kind == "land" and link.lands_lost:
        return SWAP  # "sacrifice it. When you do, search your library for a basic ..."
    return LAND_TAKEN


def card_link_word(link: ManaLink, card: dict) -> str:
    """:func:`link_word`, and first the word of a card whose own text gives lands up
    (:func:`_land_cost_word`)."""
    return _land_cost_word(link, card) or link_word(link)


def link_used(
    link: ManaLink, card: dict, board: Board, note: Callable[[str], None] | None = None
) -> tuple[float, str]:
    """One link's mana that had a use on ``board`` and its word (``""`` where it is
    read). ``note`` takes each input's status (the coverage row's). A word a
    quick-pass row reads (``quick_pass``: decision 80) reads the lifted link's mana
    times the row's factor, its status quick pass; one-shot mana a permanent adds
    (row Q5.4) the ritual's reading (:func:`_as_a_ritual`)."""
    link = fed.on(link, card, board)
    word = card_link_word(link, card)
    if word == RITUAL_CONDITION and not (met := gates.on(link, card)).conditional:
        # a condition a file counts by turn (Dark Petition's spell mastery)
        return link_used(met, card, board, note)
    if word:
        if word in _BY_WORD:
            if word == ONE_SHOT and qp.admits(link):
                got, why = _as_a_ritual(link, card, board, note)
                if got:
                    return got, why
            return _by_word(link, card, board, note, word)
        row = qp.row_for(qp.MANA, word, link)
        if word == LANDER and not getattr(link, "parked", False):
            # its condition, whatever it asks, is read at the one condition value
            return _as_a_land_put(link, card, board, note)
        if row is None:
            return 0.0, word
        if word == NO_ROW:
            return _by_what_is_played(link, card, board, note)
        got, why = link_used(qp.lifted(link), card, board, note)
        if not got:
            return 0.0, word
        if note is not None:
            note(qp.QUICK)
        return got * qp.factor(row), why
    if _beside_another(link):
        got, _why = _by_word(link, card, board, note, BESIDE_ANOTHER)
        return got, ""
    if any(one.kind == "instead" for one in link.branch):
        left = [other for other in mi.counted_links(card) if link_word(other)]
        (link,) = _plain_in_full([link], left)
    shares = _share_of(link, board)
    held = shares.held if isinstance(shares, _Shares) else None
    kept = is_kept_for_later(link, card, board)
    got = mi.link_mana(link, card, board, share=shares, held=held, gross=kept)
    got = left_for_mana(link, card, board, got)
    if note is not None and got:
        for status in (
            shares.statuses
            | _asked_status(link)
            | _counted_status(link)
            | _lead_status(link)
            | _body_status(link)
            | _handed_status(link, card)
        ):
            note(status)
    if got and spend(link).kinds:
        return got, KIND_SHARE
    if isinstance(shares, _Shares) and shares.beyond and got:
        return got, FOURTH
    if isinstance(shares, _RitualShares) and shares.beyond and got:
        return got, RITUAL_BEYOND
    if got and link.if_it_is_one:
        return got, IF_A_LAND
    if got and is_ritual(link):
        return got, POOLED
    if got and given_up(link):
        return got, CREATURE_TOKEN
    if got and isinstance(shares, _Shares) and shares.stock:
        return got, HELD
    if got and _arrives_untapped(link):
        return got, ARRIVAL
    return got, ""


def _made_of(card: dict, kind: str) -> list[ManaLink]:
    """The card's lines that make tokens of ``kind`` ("Treasure") that spend
    themselves."""
    return [
        link
        for link in mi.counted_links(card)
        if link.kind == "token" and link.verb == kind and link.spends_itself
    ]


def _both_halves(card: dict, board: Board) -> tuple[dict, Board]:
    """The card with the lines of its other face, where ``card`` is one of two
    (``faces.reads``), on the board that asks nothing of which is up."""
    tree = next(iter(trees_for(card)), None)
    if board.face is None or tree is None:
        return card, board
    return {**card, "oracle_id": tree.oracle_id}, replace(board, face=None)


def _eaten(card: dict, kind: str) -> list[DeathLink]:
    """The payments of the card that name a token of ``kind``."""
    from mtg_utils._analysis.links import paid
    from mtg_utils._analysis.links.deaths import card_leave_links

    named = f"Subtype:{kind}"
    links = card_leave_links(card, "you")
    return [one for one in links if paid.is_payment(one) and named in one.narrowed]


def given_up_of(card: dict, kind: str, board: Board) -> float:
    """Of the tokens of ``kind`` ("Treasure") the card makes itself, the part its own
    OTHER lines, of either face, give up ("Sacrifice a Treasure: ..."), 0 where none
    does: given over made, both from one source (the coordinator's G809 (2)), the logs'
    counts where they hold every line of the two, else our own readings. No token is
    both given up and spent on mana (CR 701.21a)."""
    from mtg_utils._analysis.links import paid

    makers = _made_of(card, kind)
    both, on = _both_halves(card, board)
    gives = [
        one
        for one in _eaten(both, kind)
        if one.ability not in {link.ability for link in makers}
    ]
    counts = [
        own_counts.on(both, one, on).own_use for one in (*_made_of(both, kind), *gives)
    ]
    if not all(seen is not None and seen.holds for seen in counts):
        board, on = (replace(each, own_counts=False) for each in (board, on))
    given = math.fsum(
        paid.split(both, one, on).get(paid.TOKEN, 0.0) * paid.price(one)
        for one in gives
    )
    if not given:
        return 0.0
    made = math.fsum(mi.link_mana(one, card, board, gross=True) for one in makers)
    return min(1.0, given / made) if made else 0.0


def left_for_mana(link: ManaLink, card: dict, board: Board, got: float) -> float:
    """``got``, the mana that had a use of the tokens ``link`` makes, less what the
    card's own other lines eat of them (:func:`given_up_of`). Where the logs say of the
    same copies that they made AT LEAST so many, which is no reading of ours, what is
    left is that less what they gave up, at the counted share of such tokens that are
    used, never more than ``got`` (G785 (1), G809 (2): Professional Face-Breaker)."""
    from mtg_utils._analysis.links.token_counts import used_share

    if got <= 0 or not (link.kind == "token" and link.spends_itself):
        return got
    kind = str(link.verb)
    if not (eaten := given_up_of(card, kind, board)):
        return got
    logged = _logged_left(card, kind, board)
    if logged is None:
        return got * (1 - eaten)
    return min(got, logged * used_share(card, {kind}, board))


def _logged_left(card: dict, kind: str, board: Board) -> float | None:
    """The tokens of ``kind`` that the logged copies made at least, less those they gave
    up, both as counted among their own players; ``None`` where a line of either is not
    counted so."""
    from mtg_utils._analysis.links import paid

    both, on = _both_halves(card, board)

    def counted(link: ManaLink | DeathLink, each: int, mark: str) -> float:
        seen = own_counts.on(both, link, on).own_use
        if seen is None or seen.mark != mark:
            return math.nan
        # (a count brought to the average deck is taken back to its own players')
        return each * seen.taken * math.fsum(seen.uses) / (seen.average or 1)

    made = [
        counted(one, one.amount or 1, own_counts.AT_LEAST)
        for one in _made_of(both, kind)
    ]
    gone = [counted(one, paid.price(one), own_counts.OWN) for one in _eaten(both, kind)]
    left = math.fsum(made) - math.fsum(gone)
    return None if math.isnan(left) else max(0.0, left)


def counted_too_late(link: ManaLink, card: dict, board: Board) -> bool:
    """Whether ``link`` puts lands on the turns its line was used, each too late to give
    what its use asks (:data:`ABOVE_ITS_PRICE`; Thrasios, Triton Hero). Not said of a
    number of lands nobody read ("all land cards from your graveyard"), which the mana
    here counts as one."""
    if link.counted and link.amount is None and link.counts != YOUR_BURIED_LANDS:
        return False
    return (
        own_counts.on(card, link, board).own_use is not None
        and mi.link_mana(link, card, board, gross=True) > 0
    )


def for_them(link: ManaLink) -> bool:
    """Whether a link's mana is an opponent's alone (row :data:`THEIRS_ROW`), by what
    the card does without a choice of yours: a token or a land its text gives an
    opponent, or the controller of what the spell removes or counters (``either``,
    nobody chosen: Buy Your Silence); the ability an Aura leaves on the permanent it
    answers (Minimus Containment, Imprisoned in the Moon). Not one: a promised gift (the
    ways to cast's), a mode that names either player (you aim it), what your own
    activation gives beside its use, an ability handed out elsewhere (Kitesail
    Larcenist's "for each player")."""
    if link.verb == _GIFT or link.whose not in ("theirs", "either") or link.chosen:
        return False
    if link.rated_by == "enchanted":
        return True
    if link.whose == "either" and own_choice(link.option) is not None:
        return False
    made = link.kind == "token" or (link.kind == "land" and link.whose == "theirs")
    return made and not link.delivery.startswith(("granted", "activated", "loyalty"))


def _turned(link: ManaLink) -> ManaLink:
    """``link`` with its side turned: the same words had they named you. A permanent an
    Aura makes a Treasure is one, there from the Aura's cast (CR 111.10a)."""
    link = replace(link, whose="yours", opponent_pays=False)
    if link.kind == "mana" and link.spends_itself:
        return replace(link, kind="token", delivery="spell", rated_by="")
    return link


def used_by_them(
    link: ManaLink, card: dict, board: Board, note: Callable[[str], None] | None = None
) -> float:
    """The mana an opponent gets by ``link`` (:func:`for_them`) that has a use, read as
    your own of the same words (row :data:`THEIRS_ROW`), and by a counterspell only as
    often as it stops a spell. A part of its own, never netted against yours."""
    got = abs(link_used(_turned(link), card, board)[0])
    got *= share_of_its_casts(card, link.ability, board)
    if got and note is not None:
        note(qp.QUICK)
    return got * qp.factor(qp.row(THEIRS_ROW))


def their_links(card: dict) -> list[ManaLink]:
    """``card``'s links whose mana is an opponent's alone (:func:`for_them`)."""
    return [link for link in card_mana_links(card) if for_them(link)]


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
        left += [(_land_cost_word(link, card), link.verb) for link in links]
        links = []
    read: list[ManaLink] = []
    unsized: list[ManaLink] = []
    quick = 0.0
    theirs = sum(used_by_them(link, card, board) for link in their_links(card))
    for link in links:
        word = link_word(link)
        alone = word or _beside_another(link)
        got = link_used(link, card, board)[0] if alone else 0.0
        if got and word == SYMMETRIC:
            theirs += got * board.opponents
        if got:
            # a quick-pass row's reading (decision 80), apart from the joint reading
            if word == NO_ROW and _beside_plain_mana(link, links):
                left.append((word, link.verb))
            else:
                quick += got
        elif word:
            left.append((board_word(word, link, card, board), link.verb))
            unsized.append(link)
        else:
            read.append(link)
    read = _plain_in_full(read, unsized)
    # one share a kind of reading: the table's or a ritual's, for mana that can be
    # spent on anything or for each restriction's kinds (:func:`spend`)
    made_shares: dict[tuple[bool, tuple[str, ...]], _Shares | _RitualShares] = {}

    def shares_for(kinds: tuple[str, ...], *, ritual: bool) -> _Shares | _RitualShares:
        key = (ritual, kinds)
        if key not in made_shares:
            made_shares[key] = (
                _RitualShares(board, kinds) if ritual else _Shares(board, kinds)
            )
        return made_shares[key]

    def share(link: ManaLink) -> _Shares | _RitualShares:
        return shares_for(spend(link).kinds, ritual=is_ritual(link))

    def held(link: ManaLink) -> mi.HeldShare:
        return cast("_Shares", shares_for(spend(link).kinds, ritual=False)).held

    shares = cast("_Shares", shares_for((), ritual=False))
    yours = total = 0.0
    if read:
        _scored, total = mi.links_combined(
            read,
            lambda link: left_for_mana(
                link,
                card,
                board,
                mi.link_mana(
                    link,
                    card,
                    board,
                    deck=deck,
                    share=share(link),
                    held=held(link),
                    gross=is_kept_for_later(link, card, board),
                ),
            ),
            lambda link: mi.link_once_and_again(
                link, card, board, deck=deck, share=share(link), held=held(link)
            ),
            board,
            card,
        )
        yours = max(0.0, total)
    if quick:
        # floored with the joint reading, as a read link's negative mana is
        yours = max(0.0, total + quick)
        if yours:
            statuses.add(qp.QUICK)
    if yours:
        tables = [one for one in made_shares.values() if isinstance(one, _Shares)]
        rituals = [
            one for one in made_shares.values() if isinstance(one, _RitualShares)
        ]
        for one in made_shares.values():
            statuses |= one.statuses
        for link in read:
            statuses |= _asked_status(link) | _counted_status(link) | _lead_status(link)
            statuses |= _body_status(link) | _handed_status(link, card)
        if any(one.beyond for one in tables):
            left.append((FOURTH, ""))
        if any(one.beyond for one in rituals):
            left.append((RITUAL_BEYOND, ""))
        if any(one.statuses for one in rituals):
            left.append((POOLED, ""))
        if any(one.stock for one in tables):
            left.append((HELD, ""))
        if any(given_up(link) for link in read):
            left.append((CREATURE_TOKEN, ""))
        if any(_arrives_untapped(link) for link in read):
            left.append((ARRIVAL, ""))
        if any(mi.taps_a_made_land(link, card) for link in read):
            statuses.add(STATED)
            left.append((MADE_LAND, ""))
        left += [(word, "") for word in _spend_words(read)]
    return ManaUsed(
        yours=yours,
        theirs=theirs,
        tapped_entry=price,
        made=made,
        status=_worst(statuses) or (shares.board if yours or price else ""),
        left=tuple(dict.fromkeys(left)),
    )
