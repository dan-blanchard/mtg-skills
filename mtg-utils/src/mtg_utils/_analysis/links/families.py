"""THE FAMILIES' REGISTRY: one declaration a number family, read by two readers.

Each family of links (ADR-0070) and its number, if it has one, is one row of
:data:`FAMILIES` (or of :data:`CARD_FAMILIES` for a number that reads the card as a
whole, not a link of an ability): how its links are built, which its number counts,
the number of one link with the status of what it read, the word it gives a link it
counts 0, the ability unit a link names, its role, and the number's sides. The two
readers:

- THE COVERAGE ROWS (``proof-kit coverage``, ADR-0072 and ADR-0073): the proof kit's
  coverage worker (its ``workers/coverage.py``) writes :func:`card_row` of every
  card on the Brawl board (:data:`COVERAGE_BOARD`); the kit's query classes them
  (``ability_classes``).
- THE VALUE READOUT (``_analysis/value_readout.py``, ``deck-tune --values``): per card
  of a deck, on the deck's own board, what every family's number says, each figure in
  its own unit (:class:`Figure`), side by side, never added up or converted.

A new family is ONE row here: its link readers and, once it has a number, its
card-level ``read`` (the number's parts, each a :class:`Figure` in its unit). Nothing
here gates anything: the tuner's swap loop reads none of it.

A card row (:func:`card_row`; the coverage worker writes one JSON line per card):

    {"name": ..., "land": bool, "trees": int, "units": [UNIT, ...],
     "keywords": [{"face", "keyword", "dup", "links": [LINK, ...]}, ...],
     "unplaced": [LINK, ...], "conditions_unplaced": int,
     "casting_options": [[face, kind], ...] (phase's other ways to cast a face that no
     keyword names: an alternative cost, a free cast, a flash permission),
     "errors": {family: str},
     "figured": [...] (only where a link's word needs one: the carriers of
     ``answers.CLOSED`` that the card's figures show),
     <a card family's name>: its row or null (:data:`CARD_FAMILIES`: "body", the
     printed creature body; "ambush", a printed flash: {"face", "value", "status",
     "word"}; "second cast", a keyword casting the card again from a graveyard or
     exile: {"face", "keyword", "value", "status", "word"})}

AN ABILITY UNIT is one ``AbilityUnit`` of a ``ConceptTree`` (``trees_for``): one entry
of phase's ``abilities`` (a spell's own instructions, or one mode of a modal spell; an
activated ability), ``triggers``, ``static_abilities`` or ``replacements``, or a
keyword's own effect payload (``origin`` ``keyword``). Its key is ``<tree name>|<index
in tree.units>``, the key the card-draw, life, countering and enters links carry as
``unit``. A made token's own tree is no ability of the card (``is_face`` false); its
links go to the face unit that makes the token. A printed keyword
(``ConceptTree.card_keywords``) is one more ability of its face, unless a unit phase
built for it carries it (the classes decide that from ``cr``; ``ability_classes``).

UNIT = {"face", "tree", "unit", "is_face", "origin", "kind", "event" (a trigger's
derived event), "mode" (a static's or trigger's mode, a replacement's mode),
"repl_event" (a replacement's event), "ability" (``deaths.ability_key``), "zone" (an
activated ability's zone), "types" / "subtypes" (its face's card types and subtypes),
"counters" (the counter kind of each ``PutCounter`` effect), "effects" / "statics" /
"costs" (the role nodes' phase tags, in order), "typed" (every effect of the unit by
its name in ``answers``, the text it hands out included), "deep" (every typed tag under
the unit), "affected" (a static's affected filter's tag), "moves" ([origin, destination,
target tag] of each ``ChangeZone`` effect), "emblem" (the modes of the static defs
the unit's ``CreateEmblem`` effects hand out, ``"<trigger>"`` for each trigger one
holds), "cr" (phase's "CR 702.Nx" marker of a unit it built for a keyword, the
rule number only; "" for none), "built" (the unit has no
description: phase built it), "parked" ([name, description] of each ``Unimplemented``
node), "conditions" (phase's ``unparsed_condition`` warnings placed on the unit: the
warning's description holds the unit's own description, both phase's strings),
"optional" (the trigger's "you may": phase's typed flag on the node), "waits" ([event,
whose] of ``deaths.unit_death_waits`` and ``unit_leave_waits``),
"links": [LINK, ...]}

LINK = {"family", "side" (the removal number's side, else null), "verb", "role"
("cost" where the link reads a payment of the ability: a leave link's ``role`` "cost",
a life link's payment ``surface``; else "effect", or a leave link's "static"), "value"
(the family's number for the link on the board, null where the family has no number or
does not count the link), "state" ("sized": a number not 0; "unsized": 0 or not
counted; "no number": the family has none yet), "why" (an unsized link's word: "not
counted", "0", or the family's own status word), "once" (the first count-once word,
``unpriced``), "input" (measured / carried / stated: the worst input the family's own
note says the number read; "" where the family notes none or has no per-link status),
and for a sized link of a family that words them (the enters family's) "inputs": each
input with its own status, the worst first ("stated: the delivered share (0.95, the
owner's G6); the supply measured on limited, carried elsewhere")}
"""

from __future__ import annotations

import math
import re
from collections import Counter
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass, fields, replace
from typing import Any, NamedTuple, cast

from mtg_utils._analysis.card_reads import PART, kept_in_hand, whole
from mtg_utils._analysis.links import ability_boost_impact as ab
from mtg_utils._analysis.links import ability_classes as ac
from mtg_utils._analysis.links import ambush_impact as am
from mtg_utils._analysis.links import animated as an
from mtg_utils._analysis.links import (
    answers,
    at_once,
    copy_again,
    deaths,
    energy,
    errs,
    fed,
    five_colours,
    gates,
    how_many,
    legacy,
    nth_event,
    own_casts,
    own_counts,
    picks,
    token_learned,
)
from mtg_utils._analysis.links import arrivals_impact as ar
from mtg_utils._analysis.links import arriving_bodies as arb
from mtg_utils._analysis.links import back_face as bf
from mtg_utils._analysis.links import blink_impact as bk
from mtg_utils._analysis.links import bodies as bl
from mtg_utils._analysis.links import body_presence as bp
from mtg_utils._analysis.links import boost_impact as bi
from mtg_utils._analysis.links import boosts as bo
from mtg_utils._analysis.links import card_kinds as ck
from mtg_utils._analysis.links import cast_turn as ct
from mtg_utils._analysis.links import choices as ch
from mtg_utils._analysis.links import cost_impact as ci
from mtg_utils._analysis.links import counter_impact as cn
from mtg_utils._analysis.links import countering as co
from mtg_utils._analysis.links import draw_impact as di
from mtg_utils._analysis.links import effect_events as ev
from mtg_utils._analysis.links import effect_events_impact as ei
from mtg_utils._analysis.links import enters as en
from mtg_utils._analysis.links import face_down as fd
from mtg_utils._analysis.links import faces as fc
from mtg_utils._analysis.links import fight_impact as fi
from mtg_utils._analysis.links import graveyard_impact as gi
from mtg_utils._analysis.links import graveyard_moves as gm
from mtg_utils._analysis.links import impact as im
from mtg_utils._analysis.links import labels as lb
from mtg_utils._analysis.links import life as li
from mtg_utils._analysis.links import life_impact as lim
from mtg_utils._analysis.links import lock_impact as lki
from mtg_utils._analysis.links import locks as lk
from mtg_utils._analysis.links import made_body_impact as mb
from mtg_utils._analysis.links import mana_impact as mi
from mtg_utils._analysis.links import mana_use as mu
from mtg_utils._analysis.links import mill as ml
from mtg_utils._analysis.links import mill_impact as mm
from mtg_utils._analysis.links import noncreature_impact as nc
from mtg_utils._analysis.links import paid as pa
from mtg_utils._analysis.links import phased_impact as ph
from mtg_utils._analysis.links import plan_value as pv
from mtg_utils._analysis.links import prices as asked
from mtg_utils._analysis.links import protection as pr
from mtg_utils._analysis.links import protection_impact as pi
from mtg_utils._analysis.links import quick_pass as qp
from mtg_utils._analysis.links import rare_conditions as rc
from mtg_utils._analysis.links import save_impact as sv
from mtg_utils._analysis.links import takes as tks
from mtg_utils._analysis.links import takes_impact as tki
from mtg_utils._analysis.links import tap_impact as ta
from mtg_utils._analysis.links import taps as tp
from mtg_utils._analysis.links import token_bodies as tkb
from mtg_utils._analysis.links import token_body_impact as tbi
from mtg_utils._analysis.links import token_counts as tk
from mtg_utils._analysis.links import trick_impact as tr
from mtg_utils._analysis.links import uncounterable_impact as uk
from mtg_utils._analysis.links import waits as wt
from mtg_utils._analysis.links.bodies import MadeBodyLink
from mtg_utils._analysis.links.boosts import BoostLink, on_the_other
from mtg_utils._analysis.links.cost_changes import CostLink
from mtg_utils._analysis.links.countering import CounteringLink
from mtg_utils._analysis.links.creature_body import CreatureBody, returns_itself
from mtg_utils._analysis.links.deaths import DeathLink, event_facts
from mtg_utils._analysis.links.draws import DrawLink, draw_links
from mtg_utils._analysis.links.effect_events import EffectEventLink
from mtg_utils._analysis.links.enters import EnterLink
from mtg_utils._analysis.links.graveyard_moves import GraveyardLink
from mtg_utils._analysis.links.life import LifeLink
from mtg_utils._analysis.links.locks import LockLink
from mtg_utils._analysis.links.mana import (
    MANA_TOKENS,
    TAPPED_ENTRY,
    UNTAPS_WORD,
    ManaLink,
    counts_as_yours,
)
from mtg_utils._analysis.links.mill import MillLink
from mtg_utils._analysis.links.opened import as_read, open_lines
from mtg_utils._analysis.links.protection import ProtectionLink
from mtg_utils._analysis.links.supplies import Refill
from mtg_utils._analysis.links.taps import TapLink
from mtg_utils._analysis.links.token_bodies import TokenBodyLink
from mtg_utils._analysis.links.ways import (
    Given,
    Price,
    alternative_price,
    as_cast,
    asked_for_its_size,
    beside_price,
    best_ways,
    card_casts,
    card_ways,
    cast_on,
    emerge_price,
    gift_kind,
    gift_price,
    given_up_at,
    given_ways,
    is_price,
    is_stated,
    lands_at_least,
    mana_arm,
    must_pay,
    other_payment,
)
from mtg_utils._card_ir import unit_text
from mtg_utils._card_ir.crosswalk.core import AbilityUnit, ConceptTree, tag_of
from mtg_utils._card_ir.crosswalk.reads import (
    ATTACKS_CONDITIONALLY,
    WAITS_NTH,
    entry_condition,
    evasion_keyword_kind,
    iter_cost_leaves,
    iter_static_defs,
    list_field,
    names_attached_object,
    replacement_shield_kind,
    replaces_what_a_player_gets,
    settap_state,
    taps_itself_entering,
    waits_for_a_nth_counter,
)
from mtg_utils._card_ir.mirror.runtime import MISSING
from mtg_utils._card_ir.open_lines import open_words, text_reading
from mtg_utils._card_ir.paid_costs import (
    EACH,
    FROM_THE_YARD,
    PAID,
    asks_the_yard,
    picks_of,
    split_id,
    still_asks,
    way_id,
)
from mtg_utils._card_ir.trees import (
    derived_memo,
    phase_face_names,
    phase_records_for,
    trees_for,
)

Board = im.Board
#: Notes the name of an input a link's number read.
Note = Callable[[str], None]

#: The coverage rows' board (the census's choice K2).
COVERAGE_BOARD = im.BOARDS["brawl"]
# a life payment as a cost of the ability (``LifeLink.surface``): an activation cost, an
# additional or alternative cost, a keyword's cost. "resolution" / "unless" / "static"
# are paid as the ability does its work.
LIFE_COST_SURFACES = frozenset({"activation", "additional", "alternative", "keyword"})
CR_MARK = re.compile(r"^CR (702\.\d+[a-z]?)")
#: A status's rank, worst highest (the owner's decision 25: a number's status is its
#: worst input): the quick pass's reading (G258) ranks below stated.
QUICK = ac.QUICK
RANK = {QUICK: 4, "stated": 3, "carried": 2, "measured": 1}
#: The quick pass's row for an exile until the card leaves that gives the card back to
#: its owner's hand (``impact.HANDED_BACK``).
HANDED_BACK_ROW = "EX.1"
#: The quick pass's row for a removal of a counted size, read as a kill of any size
#: (``impact.ANY_SIZE``).
ANY_SIZE_ROW = "R3.2"
#: The quick pass's row for a removal of a size of 1, read by the next size's count
#: (``impact.SMALLEST``).
SMALLEST_ROW = "R3.3"

# ── the units: one string a figure (ADR-0073's amendment "the value readout") ──────
#: The removal number's unit (``impact.impact``): creatures that leave, per side.
CREATURES_REMOVED = "creatures removed"
#: The mana number's unit for a rock or ramp (``mana_impact.mana_made`` less a
#: tapped entry): mana MADE beyond the land drops, two to three times what players
#: spent; never added to :data:`MANA_WITH_A_USE` (the owner's decision 3, 2026-12-16).
MANA_MADE = "mana made"
#: The word on the readout's mana-made figure: INFO beside mana that had a use.
MADE_INFO = "INFO: mana made, never added to mana that had a use"
#: The mana family's unit (ADR-0073, "Mana that had a use"; ``mana_use``): the extra
#: mana a rock, a mana creature, a land put onto the battlefield, a ritual or a mana
#: token makes that had a use, and a land's tapped entry, two parts never added.
MANA_WITH_A_USE = "mana that had a use"
#: The cost-change number's unit (``cost_impact.mana_saved``, its own name), each part
#: signed from your side: + saves you mana or costs the opponents (a tax on them), -
#: saves the opponents mana or costs you (a tax on you). Its parts stay apart (what
#: opponents save or pay is a part of its own), and it is never added to mana made or
#: mana that had a use.
MANA_SAVED = "mana saved (from your side)"
#: The card number's unit (``draw_impact.cards_gained``): cards gained, net.
CARDS = "cards"
#: The card family's discard parts (``draw_impact.cards_lost``), each its own unit,
#: never added to :data:`CARDS` nor to each other (G263 offer 2 (a)): the cards an
#: opponent's hand loses, and the cards of your own hand a discard gives up.
CARDS_LOST = "cards an opponent lost"
CARDS_GIVEN_UP = "cards of yours given up"
#: The parts' names the family numbers give a side by (the value readout's and the
#: coverage row's ``parts``): yours, the opponents'; the card number's discard parts.
YOURS = "yours"
THEIRS = "theirs"
DRAW_THEIRS_LOST = "theirs: cards lost"
#: The opponents' half of a draw for everyone, never netted against yours; below zero
#: where a card of theirs put into their library is drawn again in place of a new one.
DRAW_THEIRS_GAINED = "theirs: cards gained"
DRAW_YOURS_GIVEN_UP = "yours: cards given up"
#: The token count's unit (``impact.bodies``).
CREATURE_TOKENS = "creature tokens"
#: The life number's unit (``life_impact.life_moved``); and haste's arrival-turn
#: attack (``body_presence.arrival_attack``), in ONE opponent's life points.
LIFE_POINTS = "life points"
#: The part those attacks stand under, a card's and a sneaked spell's tokens' alike.
ARRIVAL_ATTACK = "arrival attack (one opponent)"
#: The graveyard number's unit (``graveyard_impact.graveyard_cards_moved``).
GRAVEYARD_CARDS = "cards moved from a graveyard"
#: The counter number's unit (``counter_impact.spells_stopped``).
SPELLS_STOPPED = "opposing spells stopped"
#: The counter number's count beside it (``counter_impact.abilities_countered``).
ABILITIES_COUNTERED = "opposing abilities countered"
#: The arrivals number's unit (events; the arriving card's worth kept beside, never
#: summed: the owner's decision 6). No family reads it yet.
ARRIVALS = "arrivals"
#: The count of noncreature removals' unit (``noncreature_impact
#: .permanents_removed``): opposing artifacts, enchantments, planeswalkers, battles and
#: lands removed, in events, by kind; never added to :data:`CREATURES_REMOVED`.
NONCREATURE_REMOVED = "permanents removed (noncreature)"
#: The status of a figure that rests on a stated choice; also of a measured keyword's
#: rent standing on a "no rate offered" band cell (its cautious end, the owner's
#: decision 2).
_STATED = "stated"
#: The count of blinks' unit (``blink_impact.permanents_reentered``): permanents of
#: yours re-entered by a blink, in events; never added to any other unit.
BLINKS = "permanents of yours re-entered"
#: The count of blinks' other unit: the card back in your hand for a re-use (it
#: comes back by a re-cast, CR 601.2, not an entry); never added to :data:`BLINKS`.
REUSES = "cards of yours back in hand for re-use"
#: The creature body's unit (``body_presence.presence``).
WIN_POINTS = "points of win chance"
#: The protection family's events (``links.protection``): the answers a protection
#: stopped, beside its points of win chance and never added to them (the owner's
#: decision 40).
ANSWERS_STOPPED = "answers stopped"
#: The boost number's events beside its points: counters placed over a game, INFO
#: (``boost_impact.Boosted.events``), never added to the points.
COUNTERS_PLACED = "counters placed"
#: The trick number's kept creatures (``trick_impact.Tricks.kept``): your creatures
#: a one-turn boost kept in the turn it was cast, as events, per seen copy; never
#: added to :data:`WIN_POINTS` or :data:`CREATURES_REMOVED`.
CREATURES_KEPT = "your creatures kept"
#: The power a spell takes from an opposing creature for the turn beside a card it draws
#: (``trick_impact.Tricks.lowered``): learned, never added to any other unit.
POWER_TAKEN = tr.LOWERED_UNIT
PLACED_INFO = "INFO: counters placed, never added to the points"
#: The count of taps' three units (``tap_impact.permanents_tapped``; the owner's
#: decision 67): events per seen copy, never added to each other or to any other
#: unit.
TAPPED = "opposing permanents tapped"
KEPT_DOWN = "untap steps an opposing permanent skipped"
ENTERED_TAPPED = "opposing permanents made to enter tapped"
#: Creatures of yours tapped for what a line does next (``tap_impact._own_price``).
YOURS_TAPPED = "creatures of yours tapped as a price"
#: The count of mills' unit (``mill_impact.cards_milled``; the owner's decision 76):
#: cards put from the top of a library into a graveyard, events per seen copy; its
#: parts (your library's, the opponents', aimed at your own) never added to each
#: other or to any other unit.
MILLED = "cards milled"
#: The count of locks' four units (``lock_impact.creatures_locked``; the owner's
#: decisions 67 and 88): events per seen copy, never added to each other or to any
#: other unit.
KEPT_FROM_ATTACKING = "opposing creatures kept from attacking"
KEPT_FROM_BLOCKING = "opposing creatures kept from blocking"
BLANKED = "opposing creatures blanked"
#: The unit of the creatures taken (``takes_impact.creatures_taken``).
TAKEN = "opposing creatures taken"
TURNS_LOCKED = "turns an attached lock holds an opposing creature"
#: The generic events family's unit (decision 82): an effect no family reads, the
#: times it happened per seen copy; each part one effect on one side, never added
#: to another part or to any other unit.
EVENTS = "events"
#: An Equipment's equips' mana that had a use (``boost_impact.Boosted.asked``,
#: slice B3), in the mana family's unit and sign (spent: negative), never added
#: to the points.
EQUIPS_INFO = (
    "INFO: the equips' mana that had a use (stated), never added to the points"
)
#: What a double-faced card's turning asks (``back_face.asked``).
TURNING_INFO = (
    "INFO: the turning's mana that had a use and its life, never added to the points"
)
#: The {2} of the incubators a card makes (``made_body_impact.Made.asked``, batch B3),
#: in the mana family's unit and sign (spent: negative), never added to the points.
PAYMENTS_INFO = "INFO: the optional payments' mana that had a use, never added"
INCUBATORS_INFO = (
    "INFO: the incubators' mana that had a use (stated), never added to the points"
)
#: The mana of the abilities that make a permanent of yours a creature (rows BC.1
#: and BC.2).
ANIMATED_INFO = (
    "INFO: the mana the abilities that make it a creature ask (stated), never added "
    "to the points"
)
#: A one-shot save's events (``save_impact.Saves``, slice P3a): your creatures
#: kept, opposing creatures killed in the saved combat, your life kept and the
#: opponent's life lost, per seen copy, each in its own unit, never added to the
#: points or to one another.
SAVE_INFO = "INFO: a save's events per seen copy (stated), never added to the points"
#: The mana a one-turn boost's activations spend that had a use
#: (``ability_boost_impact.AbilityBoosts.asked``, slice B5), in the mana family's
#: unit and sign (spent: negative), never added to the points.
ABILITIES_MANA_INFO = (
    "INFO: the boosting abilities' mana that had a use (stated), never added to"
    " the points"
)

#: Every unit a figure can be in; a figure of one is never added to one of another.
UNITS: tuple[str, ...] = (
    CREATURES_REMOVED,
    NONCREATURE_REMOVED,
    BLINKS,
    REUSES,
    MANA_MADE,
    MANA_WITH_A_USE,
    MANA_SAVED,
    CARDS,
    CARDS_LOST,
    CARDS_GIVEN_UP,
    CREATURE_TOKENS,
    LIFE_POINTS,
    GRAVEYARD_CARDS,
    SPELLS_STOPPED,
    ABILITIES_COUNTERED,
    ARRIVALS,
    WIN_POINTS,
    ANSWERS_STOPPED,
    COUNTERS_PLACED,
    CREATURES_KEPT,
    TAPPED,
    KEPT_DOWN,
    ENTERED_TAPPED,
    MILLED,
    EVENTS,
    KEPT_FROM_ATTACKING,
    KEPT_FROM_BLOCKING,
    BLANKED,
    TAKEN,
    TURNS_LOCKED,
    POWER_TAKEN,
    YOURS_TAPPED,
)

#: The status of a modelled part the readout shows beside a measured one and never adds
#: to it (the counter number's inferred term: the owner's rule, every stop figure is
#: measured plus inferred, never summed).
INFERRED = "inferred"

#: The counter number's lower end, a part's name beside the lifted figure, and its
#: word: INFO (``counter_impact.Part.lower_end``, the owner's decision 26), never added
#: to the figure, never counted by coverage (the row's value is the figure's alone).
LOWER_END = "lower end"
LOWER_END_INFO = "INFO: lower end, one opponent a round; never added, never counted"

#: A figure's status where its family records none for it (the removal, mana-made
#: and token numbers: the backlog's "says for each input whether it is measured,
#: carried or stated").
UNRECORDED = "unrecorded"

#: The protection family's own units, first (slices P1 to P3a, P5's ward tax).
PROTECTION_UNITS: tuple[str, ...] = (
    ANSWERS_STOPPED,
    WIN_POINTS,
    MANA_WITH_A_USE,
    CREATURES_KEPT,
    CREATURES_REMOVED,
    LIFE_POINTS,
    MANA_SAVED,
)


@dataclass(frozen=True)
class Figure:
    """One part of one family's number for one card, in its own unit: ``part``
    whose or which part (``theirs``, ``yours``, ``everyone``, ``aimed``, ``made``,
    ``tapped entry``, ...), ``status`` measured / carried / stated / unrecorded
    (``None``: the readout takes the worst input the family's own links noted), and
    the family's words for it."""

    part: str
    value: float
    unit: str
    status: str | None = None
    words: tuple[str, ...] = ()


#: A family's card-level reading: (card, board, the deck's card records or None) ->
#: its figures. ``None`` in a row: the family has no number yet.
Read = Callable[[dict, Board, Sequence[dict] | None], tuple[Figure, ...]]


class UseTurn(NamedTuple):
    """The uses of one link that fall on one of your turns (``Family.turns``)."""

    #: your own turn
    turn: float
    #: the uses expected on it, per seen copy over a game
    uses: float
    #: what one use then takes, where the family's number reads it by turn (the removal
    #: number's creatures: for one target, the chance one it can take is there);
    #: ``None`` elsewhere
    takes: float | None = None


#: One part of a counted link's own figure (``Family.parts``): (part, unit, value).
LinkPart = tuple[str, str, float]


@dataclass(frozen=True)
class Family:
    """One family's row: how its links are built, counted, numbered and placed, and
    how its number reads a whole card."""

    name: str
    #: the card's built links (``side`` is ``None`` for a family with no sides)
    built: Callable[[dict, str | None], Sequence[Any]]
    #: the subset its number counts, in the built order; ``None``: no number yet
    counted: Callable[[dict, str | None], Sequence[Any]] | None = None
    #: the number of one counted link: (card, link, side, board, note) -> float
    value: (
        Callable[[dict, Any, str | None, Board, Callable[[str], None]], float] | None
    ) = None
    #: an input's status for a link: (input name, link, board) -> measured /
    #: carried / stated
    status: Callable[[str, Any, Board], str] | None = None
    #: the family's own word for a link it counts at 0: (card, link, board) ->
    #: word (``""`` for none)
    why: Callable[[dict, Any, Board], str] | None = None
    #: the unit key a link names: "<face>|<index>", "<face>|kw:<keyword>", or ""
    unit: Callable[[Any], str] = lambda link: str(getattr(link, "unit", "") or "")
    #: "effect", or "cost" for a link that reads a payment of its ability
    role: Callable[[Any], str] = lambda _link: "effect"
    #: the sides its number reads (the removal number's two)
    sides: tuple[str | None, ...] = (None,)
    #: the number's reading of a whole card, part by part (``None``: no number)
    read: Read | None = None
    #: the family's name in the value readout (its own name where empty)
    label: str = ""
    #: the units its ``read`` gives its figures in (one each, or two never added)
    units: tuple[str, ...] = ()
    #: a sized link's inputs in words, each with its own status (the coverage row's
    #: ``inputs``): (card, link, board) -> str; ``None`` for a family with none
    note: Callable[[dict, Any, Board], str] | None = None
    #: the family's word for a built link its number does not count, by the link's
    #: own facts: (card, link, side) -> word; ``None``: :data:`NOT_COUNTED`
    left: Callable[[dict, Any, str | None], str] | None = None
    #: a counted link's own figure by the parts its number keeps apart, each as
    #: the family's ``read`` names it: (card, link, side, board) -> ((part, unit,
    #: value), ...), the parts its value is the largest of, signed as the family
    #: signs them; ``None``: one part, the link's ``side`` (``""`` for none) in
    #: the family's first unit at the link's value (the coverage row's
    #: ``parts``, read by plan value alone: ADR-0073's amendment "a plan part
    #: carries its side")
    parts: Callable[[dict, Any, str | None, Board], tuple[LinkPart, ...]] | None = None
    #: when its number uses a counted link: (card, link, side, board) -> the uses by own
    #: turn, before the count-once ceiling and the caps its value is held to;
    #: ``None``: the number holds none it can hand over (a measured figure a cast, a
    #: stock, turns out). Read by ``value_readout.option_readouts`` alone
    turns: Callable[[dict, Any, str | None, Board], tuple[UseTurn, ...]] | None = None
    #: how many times its number counts a sized link used over a game: (card, link,
    #: side, board) -> uses, ``None`` where it holds none; ``None``: the sum of its
    #: ``turns`` (:func:`times_used`, read by ``paid.bought``)
    used: Callable[[dict, Any, str | None, Board], float | None] | None = None
    #: whether a sized link's figure has a worth: (card, link, side, board) -> bool;
    #: ``None``: read from its ``parts``, else its first unit (:data:`UNPRICED`)
    worth: Callable[[dict, Any, str | None, Board], bool] | None = None
    #: the learned kind of a part of a sized link with no worth (``data/
    #: learned_lines.json``' ``events``): (link, the part's name); ``None``: the
    #: family's own name
    learned: Callable[[Any, str], str] | None = None
    #: the effects beside its own that a link's number already holds, by their names in
    #: ``answers`` (a loot's discard, an earthbend's counters), from the link's own
    #: facts; ``None``: none
    folds: Callable[[Any], tuple[str, ...]] | None = None


#: The units whose count no number gives a worth yet: the refit learns it (decision
#: 163; the value table's ``zero_counted`` rows).
UNPRICED: frozenset[str] = frozenset(
    {
        TAPPED,
        KEPT_DOWN,
        ENTERED_TAPPED,
        MILLED,
        KEPT_FROM_ATTACKING,
        KEPT_FROM_BLOCKING,
        BLANKED,
        TURNS_LOCKED,
        EVENTS,
        BLINKS,
        REUSES,
        GRAVEYARD_CARDS,
        POWER_TAKEN,
        YOURS_TAPPED,
    }
)

#: The word of a built link its family's number does not count.
NOT_COUNTED = "not counted"


def _leave_unit(link: DeathLink) -> str:
    if link.unit_index >= 0:
        return f"{link.card}|{link.unit_index}"
    return _kw_key(link.ability)


def _kw_key(ability: str) -> str:
    face, _, rest = (ability or "").partition("|")
    return f"{face}|{rest}" if rest.startswith("kw:") else ""


def _own_unit(
    link: DrawLink
    | LifeLink
    | CounteringLink
    | EnterLink
    | CostLink
    | GraveyardLink
    | BoostLink
    | ProtectionLink
    | TapLink
    | MillLink
    | EffectEventLink,
) -> str:
    return link.unit or _kw_key(link.ability)


#: A mana link whose 0 is the mana number's definition, not an unsized reading: the
#: mana number counts mana BEYOND the land drops (``mana_impact``: a land's own
#: mana is what it adds past the one mana its land drop gives), so a land's own
#: plain mana reads 0 by design. The family exposes no status for it
#: (``mana_impact._land_drop`` is private): told by the link's own facts, a
#: ``mana`` link of a face that is a land (``land_source``), not a back face
#: reached by transforming; and a fetch land (the coordinator's G185): a ``land``
#: link of a land face whose same use gives up a land (``lands_lost`` at least 1),
#: the land found standing for the land given up ("less any land the same use gives
#: up, so a fetch land is nothing"). Either only where its number reads 0: a search
#: that nets a land beyond the drop is sized, as any link.
LAND_DROP = "the land drop: zero by the mana number's definition"


def _land_drop(link: ManaLink) -> bool:
    if not link.land_source or link.back_face:
        return False
    return link.kind == "mana" or (link.kind == "land" and link.lands_lost >= 1)


def _mana_value(
    card: dict, link: ManaLink, _side: str | None, board: Board, note: Note
) -> float:
    """The mana number's reading of one link, in mana that had a use
    (``mana_use.link_used``: the measured share, measured on limited and carried
    to Brawl, stated at an edge, each input noted); a land's tapped entry, its price,
    notes its input's status (``mana_impact.tapped_entry_status``: as played,
    carried where the price reads own turn 1's measured cell, on limited too, stated
    where it reads use(1), else measured on limited and carried to Brawl; forced, the
    worse of that and the chance's). A link the new unit
    leaves unsized reads 0 with its word (:func:`_mana_why`), whatever mana it
    makes."""
    if link.kind == TAPPED_ENTRY:
        note(mi.tapped_entry_status(link, card, board))
        return abs(mi.link_mana(link, card, board))
    if mu.for_them(link):
        return mu.used_by_them(link, card, board, note)
    return abs(mu.link_used(link, card, board, note)[0])


def _mana_why(link: ManaLink, board: Board, card: dict) -> str:
    """A mana link's word where its number reads 0: the slice's word of a link mana
    that had a use does not read yet (``mana_use.link_word``: combat-only or
    opponent-turn mana unsized; since slice M4 restricted mana only for abilities or
    for a kind of spell the cast-rate file has no row for, the rest of it read
    stated at its kind's share of your casts; since slice M2 a ritual under a condition,
    one-shot mana a permanent adds, a creature token sacrificed for mana, a Lander
    and a mana token that gives lands up; since slice M3 an extra land play or a land
    put from the hand under a condition, or of a kind the land lead has no cell for
    (a repeating, event-opened or paid use; an opponent-paced one M3c's), a symmetric
    source M4's, a land's own extra mana M5's), the land drop (a
    land's own mana), or a tapped entry's own word (a shock land's: the owner's
    question 4; a land a card's own text takes a land with as it enters: slice
    A4's)."""
    word = mu.card_link_word(link, card)
    if word:
        return mu.board_word(word, link, card, board)
    if _land_drop(link):
        return LAND_DROP
    if mu.no_net(link) and not mu.is_kept_for_later(link, card, board):
        return mu.net_word(link)
    if (
        link.kind == "token"
        and mu.shared(link)
        and link.net is not None
        and link.net <= 0
    ):
        return mu.BESIDE_ANOTHER
    if link.kind == "land" and mu.counted_too_late(link, card, board):
        return mu.ABOVE_ITS_PRICE
    if link.counted and counts_as_yours(link):
        return mu.COUNTED_NOTHING
    if link.kind == TAPPED_ENTRY and link.unpriced:
        return str(link.unpriced[0])
    return ""


def _ended_and_gone(card: dict, word: str) -> bool:
    """Whether an Aura ends its permanent as a creature (``word``, the lock number's)
    and the removal number counts that permanent gone, by the sacrifice of the ability
    the Aura gives it (Minimus Containment's Treasure)."""
    return word == lki.ENDS_CREATURE and any(
        gone.on_host for gone in deaths.card_leave_links(card, _share("theirs"))
    )


def _lock_why(card: dict, link: LockLink, board: Board) -> str:
    """The lock number's word, or that the removal number counts the creature gone."""
    word = lki.zero_word(card, link, board)
    return ac.ENDED_AND_GONE if _ended_and_gone(card, word) else word


def _mana_left(card: dict, link: ManaLink, _side: str | None) -> str:
    """The word of a mana link the number does not count: the one an Aura leaves on the
    permanent it ends (:func:`_ended_and_gone`), else not counted."""
    if link.spends_itself and any(
        _ended_and_gone(card, lki.zero_word(card, lock, im.LIMITED))
        for lock in lk.card_lock_links(card)
    ):
        return ac.LEFT_ON_THE_ENDED
    return NOT_COUNTED


def _draw_value(
    card: dict, link: DrawLink, _side: str | None, board: Board, note: Note
) -> float:
    if link.route == "discard":
        # a discard's two parts, never added: the row reads the larger
        lost = di.link_lost(card, link, board, note=note)
        # an optional discard of yours that pays for an effect no number reads
        # counts nothing by itself (G293.4); its figure stays in the readout
        if di.price_only(card, link, board):
            return 0.0
        return max(lost.theirs, lost.yours)
    if di.theirs_alone(link):
        note(di.THEY_DRAW)
        return di.theirs_drawn(link, card, board)
    if di.unread_word(link, card, board):
        return 0.0
    got = di.link_draws(link, card, board, note=note)
    return max(abs(got.worth), got.gained)


def _gained_status(card: dict, board: Board) -> tuple[str | None, tuple[str, ...]]:
    """The cards-gained figure's status: the worst input its own sized links
    noted (the readout's rule, ``value_readout._status``, read on the gaining and
    selecting links alone, so a discard part's QUICK PASS does not mark it);
    ``None`` where none is noted. Beside it the noted inputs that err one way, as
    words."""
    noted: list[str] = []
    said: list[str] = []
    for link in di.counted_links(card):
        names: list[str] = []
        if _draw_value(card, link, None, board, names.append):
            noted += [di.input_status(name, board, link) for name in names]
            said += [name for name in names if name in di.ERR_ONE_WAY]
    worst = worst_status(status for status in noted if status)
    return worst, tuple(dict.fromkeys(said))


def _draw_why(card: dict, link: DrawLink, board: Board) -> str:
    """A link's word where it counts 0: a discard's (``draw_impact.lost_word``), or
    a cast on a face no turning is counted for."""
    asks_a_copy = link.own_name or (
        link.amount_at and link.amount_at[0].startswith(how_many.BURIED_NAME)
    )
    if asks_a_copy and (alone := ck.no_second_copy(card, board)):
        return alone
    if link.cast_elsewhere and (again := ct.second_cast(card, im.printed_value(card))):
        # "if this spell was cast from a graveyard, draw a card": there, and only there
        return di.AT_ITS_SECOND_CAST if again.cost is not None else ""
    if di.never_drawn(link, card):
        return di.NEVER_DRAWN
    if link.repeats_event and link.amount == 1:
        return di.AS_IT_WOULD_HAVE
    if link.route != "discard":
        if di.unturned(link, card):
            return di.NO_TURNING
        return di.unread_word(link, card, board)
    if di.price_only(card, link, board):
        # what it is paid for reads 0 as its own answer: so does the price
        nothing = pa.bought(card, link, board).what == (pa.NOTHING_BOUGHT,)
        return pa.NOTHING_BOUGHT if nothing else di.PRICE_ONLY
    return di.lost_word(card, link, board)


def _life_value(
    card: dict, link: LifeLink, _side: str | None, board: Board, note: Note
) -> float:
    return max(abs(x) for x in lim.link_moved(link, card, board, note=note))


def _life_parts(
    card: dict, link: LifeLink, _side: str | None, board: Board
) -> tuple[LinkPart, ...]:
    """The link's life by whose (``life_impact.Life``'s parts: yours, theirs,
    everyone, aimed), as :func:`_life_read` names them, a payment's as that figure
    counts it (:func:`_life_value` holds every use: what it buys is asked of it)."""
    got = lim.link_paid(link, card, board, pa.of_a_life(card, board))
    return tuple(
        (part, LIFE_POINTS, value)
        for part, value in zip(got._fields, got, strict=True)
        if value
    )


def _draw_parts(
    card: dict, link: DrawLink, _side: str | None, board: Board
) -> tuple[LinkPart, ...]:
    """A discard's two parts, the cards an opponent's hand loses and the cards of
    yours given up, each in its own unit; any other link's cards, yours (the
    names :func:`_draw_read` gives them)."""
    if di.theirs_alone(link):
        theirs = di.theirs_drawn(link, card, board)
        return ((DRAW_THEIRS_GAINED, CARDS, theirs),) if theirs else ()
    if link.route != "discard":
        yours = (YOURS, CARDS, _draw_value(card, link, None, board, _no_note))
        theirs = di.theirs_gained(card, board, accepts=lambda other: other == link)
        return (yours, (DRAW_THEIRS_GAINED, CARDS, theirs)) if theirs else (yours,)
    if di.price_only(card, link, board):
        return ()
    lost = di.link_lost(card, link, board)
    parts = (
        (DRAW_THEIRS_LOST, CARDS_LOST, lost.theirs),
        (DRAW_YOURS_GIVEN_UP, CARDS_GIVEN_UP, lost.yours),
    )
    return tuple(part for part in parts if part[2])


def _no_note(_name: str) -> None:
    return None


#: The cost number's statuses a part's input can have (``cost_impact.Part``).
COST_STATUSES = frozenset({"measured", "carried", "stated", QUICK})


def _cost_value(
    card: dict, link: CostLink, _side: str | None, board: Board, note: Note
) -> float:
    """The cost number's reading of one link (``cost_impact.link_parts``): the
    largest of its parts in mana, each sized part's status noted (the part's own
    ``Part.status``: measured on limited for a measured kind of spell, yours or
    the opponents' (``data/own_cast_rates.json``), carried on Brawl and Commander
    and for a colour's no-deck stand-in, stated for a narrowing no kind measures,
    read on the carried cast-trigger groups).
    Your spells' saving and the card's own cut are counted in mana that had a use
    (their ``_used`` parts, the owner's decision 114: stated), the gross beside them
    INFO and never counted; a tax and the opponents' saving by their gross mana.
    A part it leaves at 0 (its own arrival, an ability's cost, an opponent's
    part, a counted amount) gives its word by ``cost_impact.link_status``."""
    parts = [
        (name, part)
        for name, part in ci.link_parts(card, link, board)
        if name not in ci.USED
    ]
    for _name, part in parts:
        if part.status in COST_STATUSES and part.value:
            note(part.status)
    return max((abs(part.value) for _name, part in parts), default=0.0)


def _graveyard_parts(
    card: dict, link: GraveyardLink, _side: str | None, board: Board
) -> tuple[LinkPart, ...]:
    """The cards moved by whose graveyard (``graveyard_impact.Cards``: theirs,
    yours), as :func:`_graveyard_read` names them."""
    got = gi.link_moved(link, card, board)
    return tuple(
        (part, GRAVEYARD_CARDS, value)
        for part, value in zip(got._fields, got, strict=True)
        if value
    )


#: the cost part that is a tax on the opponents (``cost_impact.ManaSaved``)
TAX_THEIRS = "tax_theirs"
#: The opponents' half of a symmetric mana source.
MANA_THEIRS = "theirs: had a use"


def _cost_parts(
    card: dict, link: CostLink, _side: str | None, board: Board
) -> tuple[LinkPart, ...]:
    """The mana a change moves by part (``cost_impact.ManaSaved``'s names: yours,
    the tax on you, the opponents'), as :func:`_cost_read` names them: your saving
    and the card's own cut in mana that had a use (decision 114) under their gross
    part's name, the gross INFO and left out; the rest in mana saved."""
    used = {held: gross for gross, held in ci.USED.items()}
    return tuple(
        (used[name], MANA_WITH_A_USE, part.value)
        if name in used
        else (name, MANA_SAVED, part.value)
        for name, part in ci.link_parts(card, link, board)
        if part.value and name not in ci.USED
    )


def _graveyard_value(
    card: dict, link: GraveyardLink, _side: str | None, board: Board, note: Note
) -> float:
    """The cards moved (theirs, yours); the one input it reads is the graveyard's,
    measured for yours and carried for an opponent's (``graveyard_impact
    .input_status``, the source of ``GraveyardMoved.status``)."""
    note("graveyard")
    return max(abs(x) for x in gi.link_moved(link, card, board))


#: the counter number's part statuses as the coverage input ranks (a part lifted to
#: Brawl or Commander: stated, slice C2)
COUNTER_INPUT = {
    cn.MEASURED_OWN: "measured",
    cn.CARRIED: "carried",
    cn.LIFTED_STATUS: "stated",
    cn.QUICK: QUICK,
}


def _counter_value(
    card: dict, link: CounteringLink, _side: str | None, board: Board, note: Note
) -> float:
    # the MEASURED stops (the number's term; the inferred term is a part apart,
    # never this row's value); its input the curve's status
    got = cn.link_measured(card, link, board)
    if got.value:
        note(COUNTER_INPUT.get(got.status, "stated"))
        return got.value
    if got.status == cn.QUICK:
        # a quick reading whose measured part is 0 by structure (a counter of instants
        # admits no permanent spell: the number's own answer, G310.3): the card is
        # counted by its sized inferred part, quick pass
        inferred = cn.link_inferred(card, link, board)
        if inferred.value:
            note(COUNTER_INPUT[inferred.status])
            return inferred.value
    abilities = cn.abilities_countered(card, link, board)
    if abilities:
        note(QUICK)
        return abilities
    return got.value


def _counter_parts(
    card: dict, link: CounteringLink, side: str | None, board: Board
) -> tuple[LinkPart, ...]:
    """A counter's one part: the spells it stops, or the abilities it counters."""
    if abilities := cn.abilities_countered(card, link, board):
        return (("", ABILITIES_COUNTERED, abilities),)
    value = _counter_value(card, link, side, board, lambda _name: None)
    return (("", SPELLS_STOPPED, value),)


def _phased(card: dict, side: str | None) -> tuple[DeathLink, ...]:
    """The opponents' creatures a spell phases out for a round (``phased_impact``)."""
    return ph.phased_links(card) if _sided(side) == "theirs" else ()


def _leave_built(card: dict, side: str | None) -> tuple[DeathLink, ...]:
    """Every leave link of a side, and beside them what only phases out: gone for a
    round, so no reader of what makes a creature leave finds it (CR 702.26b)."""
    return (*deaths.card_leave_links(card, _share(side)), *_phased(card, side))


def _leave_counted(card: dict, side: str | None) -> list[DeathLink]:
    """The removal number's counted links and, beside them, the leave links it does
    not count (``creature`` false) that the count of noncreature removals sizes
    (``noncreature_impact.counted_links``) and the blinks and re-uses the count of
    blinks sizes (``blink_impact.counted_links``), in the built order; the rest keep
    "not counted"."""
    sided = _sided(side)
    share = im.side_share(sided)
    built = list(_leave_built(card, side))
    removal = [*im.counted_links(card, share=share), *_phased(card, side)]
    mine = nc.counted_links(card, sided)
    blinked = bk.counted_links(card, sided)
    placed = dict(zip(positions(removal, built), removal, strict=True))
    placed.update(zip(positions(mine, built), mine, strict=True))
    placed.update(zip(positions(blinked, built), blinked, strict=True))
    return [placed[i] for i in sorted(placed)]


#: The leave family's words for a link neither the removal number nor the count of
#: noncreature removals counts, by the link's own facts (the slice "the leave links say
#: whose they are"; the no-value list's two, :data:`ac.TURNS_TO_ITS_OTHER_FACE` and
#: :data:`ac.ITS_OWN_END`, are the classes'): the cleanup of the card's own tokens
#: (``tokens_only``: mobilize's, a copy's; the token count's), a blink of a permanent of
#: yours or either side's (``back`` blink, not ``deaths.kept_by_you``), the card
#: returned to its owner's hand (``whose`` self, ``to`` hand), a permanent of yours
#: given up (``whose`` yours), and on either side a link that is counted on the other
#: alone (a permanent of yours returned to hand; the opponents' only).
OWN_TOKENS_CLEANED_UP = ac.OWN_TOKENS_CLEANED_UP
#: The word of a size that can be none (:attr:`DeathLink.amount_least`).
SIZE_UNREAD = (
    "unsized: its damage or -N is a count that can be none, which no file holds"
)
#: The words of an effect that is used all the same: how much of it, no file holds.
AMOUNT_UNREAD = frozenset(
    {
        SIZE_UNREAD,
        di.MAY_BE_NONE,
        di.GIVES_UP_SOME,
        lim.UNREAD_AMOUNT,
        lim.ITS_OWN,
    }
)
KICK_SHARE_UNREAD = (
    "unsized: it returns only when cast unkicked, and how often it is kicked "
    "is not read"
)
A_BLINK = "not counted: a blink (no number yet)"
BACK_TO_HAND = "not counted: the card returned to its owner's hand"
YOURS_GIVEN_UP = ac.YOURS_GIVEN_UP
NOTHING_ON_THIS_SIDE = ac.NOTHING_ON_THIS_SIDE


def _leave_left(_card: dict, link: DeathLink, side: str | None) -> str:
    """The word of a leave link neither number counts, the first that holds: the count
    of noncreature removals' own word for a link it reads and cannot size
    (``nc.link_word``: a narrowing it cannot read, a planeswalker's loyalty, ...); then
    by the link's facts (:data:`OWN_TOKENS_CLEANED_UP` .. :data:`NOTHING_ON_THIS_SIDE`);
    else :data:`NOT_COUNTED`."""
    sided = _sided(side)
    if link.fights_theirs and sided == "yours":
        return fi.UNCOUNTED
    if nc.reads_link(link, sided) and nc.link_word(link):
        return nc.link_word(link)
    if link.tokens_only:
        return OWN_TOKENS_CLEANED_UP
    # a link the count of blinks reads on the other side only, or counts for an
    # opponent's permanent alone, takes its word from that number (never the leave
    # words' blink and return-to-hand words)
    if any(bk.reads_link(link, s) for s in ("yours", "theirs")):
        return bk.OTHER_SIDE
    if link.back == "blink" and link.whose == "theirs" and not deaths.kept_by_you(link):
        return bk.TEMPO
    if link.whose == "self" and link.transformed:
        return ac.TURNS_TO_ITS_OTHER_FACE
    if link.back == "blink" and not deaths.kept_by_you(link):
        return A_BLINK
    if deaths.waits_on_an_unpaid_cost(_card, link):
        return KICK_SHARE_UNREAD
    if link.whose == "self" and link.to == "hand":
        return BACK_TO_HAND
    if deaths.lowers_itself_by_choice(link):
        return ac.LOWERS_ITSELF
    if deaths.sized_by_a_kind_devoured(link):
        return how_many.UNREAD_KIND
    if link.targets_deeds:
        return how_many.NOBODY_COUNTS
    if link.whose == "self":
        return ac.ITS_OWN_END
    counted_there = sided == "theirs" and link in nc.counted_links(_card, "yours")
    if link.whose == "yours" and not counted_there:
        return YOURS_GIVEN_UP
    if link.whose == "yours" or (sided == "yours" and link.whose == "theirs"):
        return NOTHING_ON_THIS_SIDE
    if sided == "theirs" and deaths.its_holders_choice(link):
        return NOTHING_ON_THIS_SIDE
    return NOT_COUNTED


def _leave_value(
    card: dict, link: DeathLink, side: str | None, board: Board, note: Note
) -> float:
    """A blink or a re-use is the count of blinks' (events, its status noted); a
    link the removal number counts keeps its reading; any other is the count of
    noncreature removals' (events, every kind and the artifact or enchantment
    creatures added), its input the part's status. What its line waits for reads the
    card's own figure's chance (``impact.at_its_count``)."""
    link = im.at_its_count(card, link, board)
    if link.to == im.PHASED_OUT:
        note("stated")
        return ph.link_away(card, link, board)
    if im.size_unread(card, link, board):
        return 0.0
    if bk.reads_link(link, _sided(side)):
        got = bk.link_events(card, link, board, _sided(side))
        if got:
            note(bk.link_status(link, board))
        return got
    if _sided(side) == "yours" and link.fights_theirs:
        lost = fi.fighter_lost(card, link, board)
        if lost.value:
            note(lost.status)
        return lost.value
    if _sided(side) == "yours" and (
        _goes_again(card)(link) or tk.counted_with_the_tokens(card, link)
    ):
        return 0.0
    if link.creature:
        whole = abs(im.card_link_impact(card, link, board, _sided(side)))
        if _sided(side) != "theirs":
            if pa.brings_itself_home(link):
                note(QUICK)
            lost = pa.share_lost(card, link, board)
            if lost < 1 and not pa.brings_itself_home(link):
                note("stated")  # counted of the opponents' creatures, carried to yours
            return whole * lost
        if im.sized_by_its_gain(link, board):
            note(QUICK)  # at the gain's own size, not as a kill of any
        elif link.reach != "all" and (link.any_size or link.counted_amount):
            note(str(qp.row(ANY_SIZE_ROW)["status"]))
        if im.size_wait_read(link, board)[1] and im.held_for_its_size(card, link):
            note(str(qp.row(SMALLEST_ROW)["status"]))
        # a card that puts itself away is on no opponent's side to come back to
        kept = 1.0 if link.whose == "self" else im.kept_away(card, link, board)
        if im.waits_for_a_partner(link, "theirs"):
            note("stated")
        if link.bar or _nobody_counted(card, link):
            note("stated")
        if kept < 1:
            if link.handed_back:
                note(str(qp.row(HANDED_BACK_ROW)["status"]))
            elif link.recast and not link.recast_paid:
                note("stated")
            elif board.name != im.LIMITED.name:
                note("carried")
            elif not (
                link.delivery == "activated"
                and im.library_row(card, link) == BY_AN_ABILITY
            ) and (
                (
                    link.back != "until_leaves"
                    and link.delivery not in ("spell", "triggered:enters")
                )
                or (not link.targeted and link.reach == "one")
            ):
                note("stated")
        return whole * kept
    got = nc.link_taken(card, link, board, _sided(side))
    if got.status:
        note(got.status)
    return got.kinds.total + got.creatures.total


#: What a return whose owner cannot cast it again at once reads (:attr:`DeathLink.bar`).
BAR_WORDS: Mapping[str, str] = {
    deaths.BAR_SOURCE: (
        "stated: the card's own static keeps its owner from casting it again, read as"
        " an exile until the card leaves"
    ),
    deaths.BAR_NEXT_TURN: (
        "stated: its owner cannot cast it again until your next turn, in a clause phase"
        " parks: read whole"
    ),
}


#: The word of a removal that may take a spell instead (``DeathLink.or_spell``).
OR_A_SPELL = "a spell on the stack, its other target, stands beside it (one of the two)"

#: The word of a kill held until a creature of a kind has fought (G787).
PARTNER_WAIT = (
    "stated: held until a creature of the kind has fought, by the attacks, blocks and"
    " creatures of the board"
)


#: The row of a library shuffled by an ability, counted on activated ones.
BY_AN_ABILITY = "shuffled_by_an_ability"
#: What a move to a place in a library reads that nobody counted.
UNCOUNTED_PLACE = nc.LIBRARY_UNCOUNTED
#: What a place in a library reads that one card was counted for.
ONE_CARDS_PLACE = (
    "its time away counted on the one card that puts a creature there so ({row})"
)


def _nobody_counted(card: dict, link: DeathLink) -> bool:
    """Whether ``link`` puts a creature at a place in its owner's library that the count
    of its time away does not hold (``impact.library_row``)."""
    return link.to == "library" and not im.library_row(card, link)


def _leave_inputs(card: dict, link: DeathLink, board: Board) -> str:
    """The word of a kill that waits for a fight, of a return its owner cannot take back
    at once, or of a place in a library counted on one card or on none; else ``""``."""
    if im.waits_for_a_partner(link, "theirs"):
        return PARTNER_WAIT
    if link.to != "library" or link.whose in ("self", "yours"):
        return BAR_WORDS.get(link.bar, "")
    if not (row := im.library_row(card, link)):
        return UNCOUNTED_PLACE
    if row not in im.bounce_away_input()["meta"]["library"]["thin: one card"]:
        return ""
    status = "measured" if board.name == im.LIMITED.name else "carried"
    return f"{status}: {ONE_CARDS_PLACE.format(row=row)}"


def _arrivals_inputs(card: dict, link: EnterLink, board: Board) -> str:
    """The part read's inputs, each with its own status, the worst first ("stated:
    the delivered share (0.95, the owner's G6); the supply measured on limited,
    carried elsewhere")."""
    got = arb.link_arrived(link, card, board)
    return ar.input_line(got.presence_inputs if got.events.presence else got.inputs)


def _boost_value(
    card: dict, link: BoostLink, _side: str | None, board: Board, note: Note
) -> float:
    """A boost link's points (``boost_impact.link_boosted``: +1/+1 counters, slice
    B1; a static on a group of yours, slice B2; an Aura's or Equipment's static on
    its creature and an equip's mirror of it, slice B3), its status noted
    (stated: the band difference, the owner's decision 29; a granted keyword's
    printed rent, decision 30); 0 where unsized."""
    if ab.ability_link(link, card):
        # a one-turn boost an ability delivers (slice B5): its unit's points, or the
        # attacks of the haste it gives (life points, batch B6b)
        got = ab.as_its_option(link, card, board)
        worth = got.value or got.life or got.drained or got.damage
        if worth:
            note(got.status)
        return worth
    if tr.one_turn(link):
        # a one-turn boost (slice B4): its events in their own units; the row's
        # value is the largest of them (the arrivals number's rule), never a sum
        trick = tr.link_trick(link, card, board)
        if trick.row:
            note(trick.status)
        if trick.cover:
            return trick.cover
        # a sorcery's keyword beside its counter (points)
        if (brief := ab.spell_keyword(link, card, board)) is not None:
            note(brief.status)
            return brief.value
        # haste for the turn alone: the attack of what it is given to (life points)
        hasty = bi.link_boosted(link, card, board)
        if hasty.life:
            note(hasty.status)
        return hasty.life
    got = bi.link_boosted(link, card, board)
    if got.value or got.life:
        note(got.status)
    # a haste on its own body alone: its arrival attack (life points, Q3)
    return got.value or got.life


def _boost_parts(
    card: dict, link: BoostLink, side: str | None, board: Board
) -> tuple[LinkPart, ...]:
    """One part: a power lowered beside a card drawn in its own unit (learned), the life
    a lifelink for the turn gains you in life, any other link's value in the family's
    first."""
    if ab.ability_link(link, card):
        got = ab.as_its_option(link, card, board)
        if got.drained:
            life = (side or "", LIFE_POINTS, got.drained)
            return (
                *(((side or "", WIN_POINTS, got.value),) if got.value else ()),
                life,
            )
    unit = POWER_TAKEN if tr.lowers_beside_a_draw(link, card) else WIN_POINTS
    return ((side or "", unit, _boost_value(card, link, side, board, _no_note)),)


def _boost_why(card: dict, link: BoostLink, board: Board) -> str:
    """A boost link's word where it reads 0: a one-turn boost's the trick
    number's (slice B4), an ability's the one-turn ability number's (slice B5), any
    other the boost number's."""
    if ab.ability_link(link, card):
        return ab.link_ability_boost(link, card, board).word
    if tr.one_turn(link):
        hasty = bi.link_boosted(link, card, board).word
        if hasty in (bi.HASTE_BY_ITS_BODY, bi.HASTE_AFTER_COMBAT):
            return hasty
        return tr.link_trick(link, card, board).word
    return bi.link_boosted(link, card, board).word


def _boost_inputs(card: dict, link: BoostLink, board: Board) -> str:
    """A sized boost link's inputs, each with its own status, the worst first."""
    got = ab.spell_keyword(link, card, board) or (
        ab.link_ability_boost(link, card, board)
        if ab.ability_link(link, card)
        else tr.link_trick(link, card, board)
        if tr.one_turn(link)
        else bi.link_boosted(link, card, board)
    )
    rows = sorted(got.inputs, key=lambda r: -RANK.get(r[1], 0))
    return "; ".join(f"{status}: {name}" for name, status in rows)


def _arrivals_value(
    card: dict, link: EnterLink, _side: str | None, board: Board, note: Note
) -> float:
    """The presence where it has one (points), else the largest event part (cards);
    its input the status of the part read (the supply's on the Brawl board: carried;
    the presence's: stated, the kind mix read low)."""
    got = arb.link_arrived(link, card, board)
    if got.events.presence:
        note(got.presence_status)
        return got.events.presence
    value = max(got.events[:-1], default=0.0)
    if value:
        note(got.status)
    return value


# ── each number's reading of a whole card, part by part (the value readout) ────────
#: The removal numbers' own side counted over the links that take a permanent of yours
#: only where you choose it (``labels.taken_from_you`` admits none of them): what the
#: card COULD take of yours, aimed at your own (Swords to Plowshares, an Aura on your
#: own creature) or given up by an option you need not take (a bargain, a "may"): an
#: alternative, not a loss. "yours" bare is a loss, counted over the others alone.
AIMED_AT_YOUR_OWN = "yours, if aimed at your own"
#: The count of blinks' parts (``blink_impact``), each after its side: a permanent
#: re-entered, and the card back in hand for a re-use.
REENTERED = "re-entered"
#: The creature of yours that fights an opponent's (:attr:`DeathLink.fights_theirs`):
#: it comes with every use and is no other aim of it (CR 701.14a). Its figure is a loss,
#: a cast's own (``fight_impact.fighter_lost``), never taken off the kill beside it. A
#: fight that may be aimed at your own too has it beside :data:`AIMED_AT_YOUR_OWN` where
#: its like was counted (``fight_impact.costs_its_fighter``).
YOUR_FIGHTER = "yours: your creature in the fight"
FIGHTER_DIES = fi.UNCOUNTED
#: A put creature's own later exile or sacrifice: the arrival lasts that long
#: (``EnterLink.lasts``), and nothing that was there is lost.
GOES_AGAIN = "the creature its own ability put there goes again: nothing of yours lost"
#: A creature's own return to its owner's hand each end step.
SENT_HOME = "its own return each end step: its body's, there on your turns alone"
REUSED = "back in hand"


def _leave_read(
    card: dict, board: Board, _deck: Sequence[dict] | None
) -> tuple[Figure, ...]:
    """The opposing creatures it removes, and your own: a loss counted over the links
    that take one whatever you choose, what an ability gives up as its price apart
    (``paid.PAID``, with what it was paid for), and :data:`AIMED_AT_YOUR_OWN` over the
    rest
    (:func:`_your_side`); the count of blinks' three parts in their own two
    units, never added to these (``blink_impact``)."""
    own = im.counted_links(card, share=im.side_share("yours"))
    blinked = bk.permanents_reentered(card, board)
    sides, again = _your_side(card, own), _goes_again(card)
    whatever = lb.taken_from_you(card)

    def taken(accepts: Accepts) -> float:
        def mine(link: DeathLink) -> bool:
            # what a way's price gives up is ``yours: paid`` alone (:func:`price_paid`);
            # a fight's figure is the kill's, never your own fighter's
            if is_price(card, link) or link.fights_theirs or again(link):
                return False
            if (
                pa.is_an_arm(link)
                and card.get(PART) != link.option  # an option read alone is charged
                and not (whatever(link) or pa.takes_or_discards(card, link))
            ):
                return False  # its other arm is charged: one cast, one price
            return accepts is None or accepts(link)

        paid = pa.counted(card, board)
        return im.impact(card, board, "yours", accepts=mine, counted=paid)[0]

    lost = {part: taken(accepts) for part, accepts in sides}
    itself = any(link.whose == "self" for link in own if pa.is_payment(link))
    home = any(map(pa.brings_itself_home, own))
    if itself and {"yours", pa.PAID} <= set(lost):
        # the card itself leaves once: what is no price is the rest of the two together
        # (a price of another permanent is a loss of its own, beside a sweep's)
        aimed = dict(sides).get(AIMED_AT_YOUR_OWN)
        both = taken(lambda link: aimed is None or not aimed(link))
        lost["yours"] = max(0.0, both - lost[pa.PAID])
    fights = [
        fi.fighter_lost(card, link, board)
        for link in own
        if fi.costs_its_fighter(card, link)
    ]
    if fights:
        lost[YOUR_FIGHTER] = im.impact(
            card,
            board,
            "yours",
            accepts=lambda link: fi.costs_its_fighter(card, link),
            counted=lambda link, _got: fi.fighter_lost(card, link, board).value,
        )[0]
    waits = any(im.waits_for_a_partner(link, "theirs") for link in own)
    theirs = im.counted_links(card, share=im.side_share("theirs"))
    or_spell = any(link.or_spell for link in theirs)
    waited = any(im.sized_by_its_count(card, link, board) for link in theirs)
    beside = nc.reads_creatures_alone(card, "theirs")
    return (
        # the removal number records no status (the backlog): never the worst
        # input the count of noncreature removals notes on the same family's rows;
        # a wait for a fight alone says its own (G787)
        Figure(
            "theirs",
            # what a spell only phases out takes another creature than its kill
            im.impact(card, board, "theirs")[0] + ph.away(card, board),
            CREATURES_REMOVED,
            QUICK
            if any(k.handed_back and im.kept_away(card, k, board) < 1 for k in own)
            else "stated"
            if waits
            else UNRECORDED,
            (
                *((PARTNER_WAIT,) if waits else ()),
                *((OR_A_SPELL,) if or_spell else ()),
                *((im.WAITED_FOR,) if waited else ()),
                *((nc.CREATURES_ALONE,) if beside else ()),
                *picks.words(card, own, board, mine=False),
            ),
        ),
        *(
            Figure(
                part,
                lost[part],
                CREATURES_REMOVED,
                max((one.status for one in fights), key=lambda s: RANK.get(s, 0))
                or UNRECORDED
                if part == YOUR_FIGHTER
                else QUICK
                if part == "yours" and home
                else UNRECORDED,
                pa.words(card, [link for link in own if pa.is_payment(link)], board)
                if part == pa.PAID
                else tuple(dict.fromkeys(one.word for one in fights if one.word))
                if part == YOUR_FIGHTER
                else (
                    *((pa.BROUGHT_HOME,) if home else ()),
                    *picks.words(card, own, board),
                )
                if part == "yours"
                else (),
            )
            for part in lost
        ),
        *_noncreature_figures(card, board),
        *_given_instead(card, board),
        Figure(
            f"yours: {REENTERED}",
            blinked.yours,
            BLINKS,
            blinked.yours_status or None,
            blinked.words,
        ),
        Figure(
            f"{AIMED_AT_YOUR_OWN}: {REENTERED}",
            blinked.aimed,
            BLINKS,
            blinked.aimed_status or None,
            blinked.words,
        ),
        Figure(
            f"yours: {REUSED}",
            blinked.reuse,
            REUSES,
            blinked.reuse_status or None,
            blinked.words,
        ),
    )


def gives_up(card: dict, board: Board) -> bool:
    """Whether the removal family has a figure that is no leave link's: the price a way
    to cast asks, or what opponents give to be spared the life."""
    return bool(price_paid(card, board) or lim.permanents_given(card, board))


def without_a_line(fam: Family, card: dict, board: Board) -> bool:
    """Whether ``fam`` has a figure for a card with none of its lines: what a player
    gives up of their choice, in the removal family (:func:`gives_up`); the draw a
    permanent put into its owner's library costs them, in the card family
    (``draw_impact.theirs_not_drawn``)."""
    if fam.units[0] == CREATURES_REMOVED:
        return gives_up(card, board)
    return fam.read is _draw_read and bool(di.theirs_not_drawn(card, board))


def _given_instead(card: dict, board: Board) -> tuple[Figure, ...]:
    """The permanents opponents give to be spared the life the card takes ("unless they
    sacrifice a nonland permanent of their choice or discard a card"): a creature as
    often as an edict's victim who may pick another gives one, else no creature."""
    given = lim.permanents_given(card, board)
    a_creature = board.victim_creature
    return (
        Figure(GIVEN_INSTEAD, given * a_creature, CREATURES_REMOVED, "stated"),
        Figure(GIVEN_INSTEAD, given * (1 - a_creature), NONCREATURE_REMOVED, "stated"),
    )


def _machine_turns(
    card: dict,
    link: Any,  # noqa: ANN401 - a link the shared machinery reads by name
    _side: str | None,
    board: Board,
) -> tuple[UseTurn, ...]:
    """The uses of a link the shared machinery reads by its use facts' names (the life,
    tap and mill links: ``life_impact.card_use_turns``)."""
    return tuple(UseTurn(*use) for use in lim.card_use_turns(link, card, board))


def by_name(name: str) -> Family:
    """The registry's row of a family."""
    return next(fam for fam in FAMILIES if fam.name == name)


def times_used(
    fam: Family,
    card: dict,
    link: Any,  # noqa: ANN401 - any family's link
    side: str | None,
    board: Board,
) -> float | None:
    """How many times ``fam``'s number counts ``link`` used over a game
    (``Family.used``, else the sum of ``Family.turns``); ``None``: it holds none."""
    if fam.used is not None:
        return fam.used(card, link, side, board)
    if fam.turns is None:
        return None
    return sum(turn.uses for turn in fam.turns(card, link, side, board))


def _leave_used(card: dict, link: DeathLink, side: str | None, board: Board) -> float:
    """A removal's uses: a use that takes one noncreature permanent waits for one (the
    held reading), so it is used no more often than it takes one. A counted use had the
    one it was aimed at (``impact.had_its_object``)."""
    link = im.at_its_count(card, link, board)
    used = sum(
        use for _t, use, _p in nc.card_use_turns(card, link, board, _sided(side))
    )
    if link.creature or link.reach != "one":
        return used * pa.home_share(link)
    if im.had_its_object(link, side):
        return used
    took = _leave_value(card, link, side, board, lambda _status: None)
    # what comes back from a library was there to be taken all the same
    return min(used, took / (nc.in_a_library(card, link, board, _sided(side)) or 1))


def _boost_used(
    card: dict, link: BoostLink, _side: str | None, board: Board
) -> float | None:
    """The uses of a one-turn boost an ability brings, and of the haste given to a
    creature that arrives; no other boost counts any."""
    if not ab.ability_link(link, card):
        return bi.link_boosted(link, card, board).uses or None
    return ab.link_ability_boost(link, card, board).uses or None


def _saves_used(
    card: dict, link: ProtectionLink, _side: str | None, board: Board
) -> float | None:
    """A save's uses: the answers it stops (G503 (1)); a lasting keyword has none."""
    return sv.link_save(link, card, board).kept or None


#: The links a part counts (``None``: every one the number counts).
Accepts = Callable[[DeathLink], bool] | None


def _goes_again(card: dict) -> Callable[[DeathLink], bool]:
    """Whether a leave link only takes away what the same ability put onto the
    battlefield: the delayed exile, sacrifice or return to hand
    :attr:`EnterLink.lasts` names (Whip of Erebos; unearth, CR 702.84a)."""
    put = {(k.ability, k.lasts) for k in en.card_enter_links(card) if k.lasts}
    # one its own text sends home each end step is the body's: cast again for each turn
    home = bp.card_body(card).goes_home
    # a blitz asked of the cast from the graveyard: its sacrifice ends that stay
    # (CR 702.152a), which the return's own figure holds, never the cast from the hand
    recast = any(one.route == "cast" for one in en.card_enter_links(card))
    return lambda link: (
        (link.delivery == "delayed" and (link.ability, link.verb) in put)
        or (home and returns_itself(link))
        or (recast and link.delivery == "delayed" and link.verb == "Blitz")
    )


def _your_side(
    card: dict, links: Sequence[DeathLink]
) -> tuple[tuple[str, Accepts], ...]:
    """The parts a removal number's own side is read in, each with the links it
    counts: ``"yours"`` and, apart, ``paid.PAID`` (what an ability gives up as its
    price, at most once a use of what it buys), a loss, over the ``links`` that take a
    permanent of yours whatever you choose, and :data:`AIMED_AT_YOUR_OWN` over the
    others (``labels.taken_from_you``, one place for every reader). So a sacrifice a
    spell asks is charged alone, never at what its aimed kill could take of yours. A
    number that counts none on your side reads ``"yours"``, 0."""
    taken, again = lb.taken_from_you(card), _goes_again(card)

    def part_of(link: DeathLink) -> str:
        if link.fights_theirs:
            return YOUR_FIGHTER
        if not taken(link) and not link.taken:
            return AIMED_AT_YOUR_OWN
        return pa.PAID if pa.is_payment(link) else "yours"

    there = {
        part_of(link) for link in links if link.whose != "theirs" and not again(link)
    }
    every = ("yours", pa.PAID, YOUR_FIGHTER, AIMED_AT_YOUR_OWN)
    parts = [p for p in every if p in there]
    if len(parts) < 2:
        return ((parts[0] if parts else "yours", None),)
    return tuple((p, lambda link, p=p: part_of(link) == p) for p in parts)


def _leave_parts(
    card: dict, link: DeathLink, side: str | None, board: Board
) -> tuple[LinkPart, ...]:
    """One leave link's figure under its part's name, as :func:`_leave_read` names
    your side (plan value's reading)."""
    part = _sided(side)
    if part == "yours":
        ((part, _accepts),) = _your_side(card, (link,))
        part = "yours" if part == pa.PAID else part
    value = _leave_value(card, link, side, board, lambda _status: None)
    mine = ((part, CREATURES_REMOVED, value),)
    if part != AIMED_AT_YOUR_OWN or not fi.costs_its_fighter(card, link):
        return mine
    lost = fi.fighter_lost(card, link, board).value
    return (*mine, (YOUR_FIGHTER, CREATURES_REMOVED, lost))


#: The part a link the removal number counts reads of the noncreature supply:
#: an alternative to its creature, never added to it (``Removed.alternative``).
ALTERNATIVE = "alternative to its creature"
#: What an opponent gives of their choice to be spared a loss of life.
GIVEN_INSTEAD = "theirs: given up to be spared the life"
#: A counter that changes a size, as the table of answers names its placement.
_SIZE_COUNTERS = "PutCounter/size"
#: The effect of a keyword handed out.
_KEYWORD_GIVEN = "GenericEffect/AddKeyword"
#: The keyword that is a kind of body, not one of its rents.
_FLYING = "flying"


def _taught_is_read(link: TokenBodyLink) -> bool:
    """Whether the token's body reads every keyword the next sentence gives it for good:
    by its rents, flying by its kind (haste never, ``body_presence.HASTE_MARK``)."""
    return bool(link.taught) and all(
        keyword == _FLYING or keyword in bp.KEYWORD_COLUMNS for keyword in link.taught
    )


def _noncreature_figures(card: dict, board: Board) -> tuple[Figure, ...]:
    """The count of noncreature removals, by side and kind (events): the noncreature
    permanents in :data:`NONCREATURE_REMOVED`; the artifact and enchantment creatures
    those links take, which no other number counts, in :data:`CREATURES_REMOVED`; and
    what the removal number's own links could take instead, as :data:`ALTERNATIVE`
    parts. Never added to the removal number's creatures. Your own side is read in the
    removal number's own two parts (:func:`_your_side`)."""
    got = nc.permanents_removed(card, board)
    links = (
        *nc.counted_links(card, "yours"),
        *nc.counted_links_of_the_removal_number(card, "yours"),
    )
    sides = [("theirs", got.theirs)]
    for part, accepts in _your_side(card, links):
        some = nc.permanents_removed(card, board, yours=accepts) if accepts else got
        sides.append((part, some.yours))
    out: list[Figure] = []
    for side, removed in sides:
        rows = (
            (removed.kinds, side, "", NONCREATURE_REMOVED, removed.status),
            (
                removed.creatures,
                side,
                " creature",
                CREATURES_REMOVED,
                removed.creatures_status,
            ),
            (
                removed.alternative,
                side,
                f", {ALTERNATIVE}",
                NONCREATURE_REMOVED,
                removed.alternative_status,
            ),
        )
        for kinds, who, suffix, unit, status in rows:
            out.extend(
                Figure(
                    f"{who}: {kind}{suffix}",
                    value,
                    unit,
                    status if status in RANK else None,
                    removed.words,
                )
                for kind, value in zip(nc.Kinds._fields, kinds, strict=True)
            )
    out.extend(
        Figure(
            f"{pa.PAID} {kind}",
            value,
            NONCREATURE_REMOVED,
            _STATED,
            pa.words(card, links, board),
        )
        for kind, (value, links) in pa.given(card, board).items()
    )
    return tuple(out)


def _arrivals_read(
    card: dict, board: Board, _deck: Sequence[dict] | None
) -> tuple[Figure, ...]:
    """Arrivals as events, creatures and noncreatures, yours and theirs apart, and the
    presence of the creatures arriving under your control beside them in points of
    win chance: two units never added (the owner's decision 6)."""
    got = arb.arrivals(card, board)
    mana, from_hand = arb.asked(card, board)
    cards, life, given = arb.price(card, board)
    hasty = arb.first_attacks(card, board)
    parts = (
        ("yours creature", got.yours_creature, ARRIVALS),
        ("yours noncreature", got.yours_noncreature, ARRIVALS),
        ("theirs creature", got.theirs_creature, ARRIVALS),
        ("theirs noncreature", got.theirs_noncreature, ARRIVALS),
        ("yours, the arrivals' presence", got.presence, WIN_POINTS),
    )
    return (
        *(
            Figure(
                name,
                part.value,
                unit,
                part.status if part.status in RANK else None,
                part.why,
            )
            for name, part, unit in parts
        ),
        Figure(
            "a return's mana",
            -mana,
            MANA_WITH_A_USE,
            QUICK if mana else None,
            (arb.RETURN_MANA,),
        ),
        Figure(
            "cards put from your hand",
            -from_hand,
            CARDS,
            QUICK if from_hand else None,
            (arb.FROM_HAND,),
        ),
        Figure(
            "a return's discards",
            -cards,
            CARDS,
            QUICK if cards else None,
            (arb.RETURN_DISCARDS,),
        ),
        Figure(
            "a return's life",
            -life,
            LIFE_POINTS,
            QUICK if life else None,
            (arb.RETURN_LIFE,),
        ),
        Figure(
            "a return's permanents",
            -given,
            CARDS,
            QUICK if given else None,
            (arb.GIVES_PERMANENT,),
        ),
        Figure(
            "the arrivals' first attack",
            hasty,
            LIFE_POINTS,
            QUICK if hasty else None,
            (arb.FIRST_ATTACKS, arb.RETURNED_ATTACKS)
            if arb.attacks_of_one_returned(card, board)
            else (arb.FIRST_ATTACKS,),
        ),
    )


#: The word of a boost on the very creature a removal of the card takes, anyone's.
ON_WHAT_IT_TAKES = f"{AIMED_AT_YOUR_OWN}: on the creature its own removal takes"


def _on_what_it_takes(card: dict) -> bool:
    """Whether a boost of ``card`` that may be anyone's goes to the creature its own
    removal takes (``acts_on``: Parting Gust's counter on the card it brings back); a
    -2/-2 is that removal itself."""
    taken = {
        (link.ability, link.acts_on)
        for link in deaths.card_leave_links(card, "you")
        if link.whose == "either" and link.acts_on
    }
    return any(
        link.side == "either"
        and (link.ability, link.acts_on) in taken
        and all(n is not None and n > 0 for n in (link.power, link.toughness))
        for link in bo.card_boost_links(card)
    )


def _boost_read(
    card: dict, board: Board, _deck: Sequence[dict] | None
) -> tuple[Figure, ...]:
    """The +1/+1 counters', the anthems' and the Auras' and Equipment's points
    (stated, the owner's decisions 29 and 30), the unsized links' words beside,
    the counters placed, INFO, in their own unit, never added (an anthem places
    none), and an Equipment's equips' mana that had a use, spent (negative),
    stated, in the mana family's unit, never added (slice B3), and a one-turn
    boost's three trick events (slice B4): creatures removed, your creatures kept, the
    opponent's life points, stated, never added; a one-turn boost an ability
    delivers (slice B5) in the points, its uses' mana beside, spent (negative),
    stated, never added; one on the creature an Equipment is on pays its equips as a
    static's does, once a card."""
    got = bi.boosted(card, board)
    trick = tr.tricks(card, board)
    ability = ab.ability_boosts(card, board)
    to_others = {
        (row, QUICK)
        for row in (
            bi.HASTE_ROW,
            bi.MADE_HASTE_ROW,
            bi.ENTERS_HASTE_ROW,
            bi.WORN_HASTE_ROW,
        )
    }
    hasty = [p for p in got.parts if p.life and bi.EQUIP_MIRROR not in p.marks]
    given = sum(p.life for p in hasty if to_others & set(p.inputs))
    equips = got.asked or ability.equips
    own_life = (
        got.life
        if not given
        else sum(p.life for p in hasty if not to_others & set(p.inputs))
    )
    status = trick.status or None
    told = (fed.TALLIED, fed.TALLIED_LOW)
    of_type = tuple(
        dict.fromkeys(m for p in trick.parts for m in p.marks if m == tr.TYPE_PART_LOW)
    )
    # a one-turn link's word is the trick number's (slice B4) or the ability
    # number's (slice B5), never the points' kind word
    words = tuple(
        dict.fromkeys(
            [
                *((ON_WHAT_IT_TAKES,) if _on_what_it_takes(card) else ()),
                *(w for w in got.words if w != bo.ONE_TURN_WORD),
                *ability.words,
                *(m for p in got.parts if p.value for m in p.marks if m in told),
            ]
        )
    )
    yours_status = worst_status([s for s in (got.status, ability.status) if s])
    return (
        Figure("yours", got.yours + ability.yours, WIN_POINTS, yours_status, words),
        Figure(
            "counters placed", got.events, COUNTERS_PLACED, UNRECORDED, (PLACED_INFO,)
        ),
        Figure(
            "equips",
            -equips,
            MANA_WITH_A_USE,
            bi.STATED if equips else None,
            (EQUIPS_INFO,),
        ),
        Figure(
            "abilities' mana",
            -ability.asked,
            MANA_WITH_A_USE,
            ability.status if ability.asked else None,
            (ABILITIES_MANA_INFO,),
        ),
        Figure(
            "theirs, killed by a trick",
            trick.kills,
            CREATURES_REMOVED,
            status,
            of_type,
        ),
        Figure("yours, kept by a trick", trick.kept, CREATURES_KEPT, status, of_type),
        Figure(
            "theirs, a trick's damage",
            trick.damage + ability.damage,
            LIFE_POINTS,
            status or (ability.status if ability.damage else None),
            of_type,
        ),
        Figure(
            "yours, a trick's lifelink",
            trick.life + (drained := bi.made_lifelink(card, board) + ability.drained),
            LIFE_POINTS,
            QUICK if trick.life + drained else None,
            (
                *((ab.ONE_OPTION.format(ability.one_of),) if ability.one_of else ()),
                *(
                    (ab.OR_ITS_HASTE.format(ability.or_haste),)
                    if ability.or_haste
                    else ()
                ),
            ),
        ),
        Figure(
            "theirs, power lowered beside a card drawn",
            trick.lowered,
            POWER_TAKEN,
            QUICK if trick.lowered else None,
        ),
        Figure(
            "theirs, its own haste's arrival attack",
            own_life,
            LIFE_POINTS,
            got.status if own_life else None,
        ),
        Figure(
            "theirs, attacks of your creatures it gives haste",
            given + ability.life,
            LIFE_POINTS,
            QUICK if given + ability.life else None,
        ),
    )


def _protection_value(
    card: dict, link: ProtectionLink, _side: str | None, board: Board, note: Note
) -> float:
    """A protection link's points alone (``protection_impact.link_protected``: the
    attributed cause shares, measured on limited, carried elsewhere), a cast lock's
    events (batch A6: the opposing casts it forbids, quick pass); 0 where
    unsized."""
    got = pi.link_protected(link, card, board)
    if got.value:
        note(got.status)
    return got.value


def _protection_inputs(card: dict, _link: ProtectionLink, board: Board) -> str:
    """A sized protection link's inputs, each with its own status (the card's)."""
    got = pi.protected(card, board)
    rows = sorted(got.inputs, key=lambda r: -RANK.get(r[1], 0))
    return "; ".join(f"{status}: {name}" for name, status in rows)


def _lock_words(card: dict, board: Board) -> tuple[str, ...]:
    """The words of the card's read cast locks (batch A6), each once."""
    return tuple(
        dict.fromkeys(
            word
            for link in pr.card_protection_links(card)
            if link.verb == pr.CAST_LOCK and not pi.cast_lock_word(link)
            for word in pi.lock_words(link, board)
        )
    )


def _protection_read(
    card: dict, board: Board, _deck: Sequence[dict] | None
) -> tuple[Figure, ...]:
    """The protected body's points (the card's sized links together, its own
    body's and its grants to others', slices P1 and P2), the busy turns' split
    (stated) and the redirected answer (stated, at most 0) apart and never netted
    (the owner's decision 38), the answers stopped beside, in their own unit,
    never added (decision 40), two INFO figures of the grants (slice P2): the
    second order (stated, an upper end) and an Equipment's equips' mana that had a
    use, spent (negative), where the boost number prices none; and a one-shot save's
    four events (slice P3a, ``save_impact``), each in its own unit, never added;
    ward's tax on the opponents (slice P5, INFO, mana saved); "can't be countered"
    (slice P4): each kept part outside points in its own unit, INFO, never added
    (its points are in "yours")."""
    got = pi.protected(card, board)
    kept = tuple(
        Figure(f"kept from a counter: {name}", value, unit, status, (uk.KEPT_INFO,))
        for name, value, unit, status in got.uncountered
        if unit != WIN_POINTS
    )
    return (
        Figure(
            "yours",
            got.yours,
            WIN_POINTS,
            got.status or None,
            (
                *got.words,
                *pi.tallied_words(card, board),
                *(m for m in got.marks if m == sv.COUNTED_A_MOST),
            ),
        ),
        Figure("split", got.split, WIN_POINTS, pi.STATED, (pi.SPLIT_INFO,)),
        Figure(
            "redirected", got.redirected, WIN_POINTS, pi.STATED, (pi.REDIRECT_INFO,)
        ),
        Figure(
            "answers stopped",
            got.stops,
            ANSWERS_STOPPED,
            got.status or None,
            (pi.STOPS_INFO,),
        ),
        Figure(
            "opposing casts a cast lock forbids",
            got.locks,
            ANSWERS_STOPPED,
            QUICK if got.locks else None,
            (pi.LOCK_INFO, *_lock_words(card, board)),
        ),
        Figure(
            "second order",
            got.second,
            WIN_POINTS,
            pi.STATED if got.second else None,
            (pi.SECOND_INFO,),
        ),
        Figure(
            "equips",
            -got.asked,
            MANA_WITH_A_USE,
            pi.STATED if got.asked else None,
            (EQUIPS_INFO,),
        ),
        Figure(
            "yours, kept by a save",
            got.kept,
            CREATURES_KEPT,
            got.kept_status if got.kept else None,
            (SAVE_INFO, *(m for m in got.marks if m == sv.COUNTED_A_MOST)),
        ),
        Figure(
            "theirs, killed in the saved combat",
            got.kills,
            CREATURES_REMOVED,
            pi.STATED if got.kills else None,
            (SAVE_INFO,),
        ),
        Figure(
            "your life kept by a save",
            got.life,
            LIFE_POINTS,
            pi.STATED if got.life else None,
            (SAVE_INFO,),
        ),
        Figure(
            "their life lost in the saved combat",
            got.damage,
            LIFE_POINTS,
            pi.STATED if got.damage else None,
            (SAVE_INFO,),
        ),
        Figure(
            "ward's tax on them",
            got.tax,
            MANA_SAVED,
            pi.STATED if got.tax else None,
            (pi.WARD_TAX_INFO,),
        ),
        *kept,
    )


def _tap_value(
    card: dict, link: TapLink, _side: str | None, board: Board, note: Note
) -> float:
    """A tap link's events alone (``tap_impact.link_value``: a tap's opposing
    permanents tapped, a replacement's made to enter tapped, a lock's untap steps
    kept down), a row of a die at its share of the roll; 0 where unsized."""
    value, status = ta.link_value(card, link, board)
    if value:
        note(status)
    return value * ta.row_chance(link, ta.card_tap_links(card), board)


#: The unit of each part of the count of taps (:class:`tap_impact.Tapped`).
_TAP_UNITS = {
    "tapped": TAPPED,
    "kept": KEPT_DOWN,
    "entered": ENTERED_TAPPED,
    "own": YOURS_TAPPED,
}


def _tap_parts(
    card: dict, link: TapLink, side: str | None, board: Board
) -> tuple[LinkPart, ...]:
    """A tap link's own figure and the untap steps its riders add beside it
    (``tap_impact.link_parts``), each in its own unit, at its row's share of a die."""
    chance = ta.row_chance(link, ta.card_tap_links(card), board)
    return tuple(
        (side or "", _TAP_UNITS[part], value * chance)
        for part, value in ta.link_parts(card, link, board)
    )


def _tap_read(
    card: dict, board: Board, _deck: Sequence[dict] | None
) -> tuple[Figure, ...]:
    """The count of taps' parts, each in its own unit, never added (the
    owner's decision 67): opposing permanents tapped, untap steps an opposing
    permanent skipped, opposing permanents made to enter tapped."""
    got = ta.permanents_tapped(card, board)
    left = tuple(dict.fromkeys(word for word, _verb in got.left))
    return (
        Figure(
            "theirs: tapped",
            got.tapped,
            TAPPED,
            got.tapped_status or None,
            (*got.words, *left),
        ),
        Figure("theirs: kept down", got.kept, KEPT_DOWN, got.kept_status or None),
        Figure(
            "theirs: entered tapped",
            got.entered,
            ENTERED_TAPPED,
            got.entered_status or None,
        ),
        Figure(
            "yours: tapped as a price", got.own, YOURS_TAPPED, got.own_status or None
        ),
    )


def _take_value(
    card: dict, link: tks.TakeLink, _side: str | None, board: Board, note: Note
) -> float:
    """A take's opposing creatures taken (``takes_impact.link_taken``); 0 where
    unsized."""
    got = tki.link_taken(card, link, board)
    if got.events:
        note(got.status)
    return got.events


def _take_read(
    card: dict, board: Board, _deck: Sequence[dict] | None
) -> tuple[Figure, ...]:
    """The takes' four parts, each in its own unit, never added."""
    got = tki.creatures_taken(card, board)
    status = got.status or None
    return (
        Figure("theirs: taken", got.events, TAKEN, status, (*got.words, *got.left)),
        Figure(
            "theirs: the body gone", got.gone, WIN_POINTS, status if got.gone else None
        ),
        Figure(
            "yours: the body gained",
            got.gained,
            WIN_POINTS,
            status if got.gained else None,
        ),
        Figure(
            "theirs: its attack", got.life, LIFE_POINTS, status if got.life else None
        ),
    )


def _lock_value(
    card: dict, link: LockLink, _side: str | None, board: Board, note: Note
) -> float:
    """A lock link's events alone (``lock_impact.link_value``: the opposing
    creatures it keeps from attacking or blocking, or blanks); 0 where unsized."""
    value, status = lki.link_value(card, link, board)
    if value:
        note(status)
    return value


def _lock_read(
    card: dict, board: Board, _deck: Sequence[dict] | None
) -> tuple[Figure, ...]:
    """The count of locks' four parts, each in its own unit, never added (the
    owner's decisions 67 and 88)."""
    got = lki.creatures_locked(card, board)
    left = tuple(dict.fromkeys(word for word, _what in got.left))
    status = got.status or None
    return (
        Figure(
            "theirs: kept from attacking",
            got.attack,
            KEPT_FROM_ATTACKING,
            status if got.attack else None,
            left,
        ),
        Figure(
            "theirs: kept from blocking",
            got.block,
            KEPT_FROM_BLOCKING,
            status if got.block else None,
        ),
        Figure(
            "theirs: blanked", got.blanked, BLANKED, status if got.blanked else None
        ),
        Figure(
            "theirs: turns locked",
            got.turns,
            TURNS_LOCKED,
            status if got.turns else None,
        ),
        Figure(
            "theirs: the body locked",
            got.body.value,
            WIN_POINTS,
            got.body.status or None,
            tuple(word for word in (got.body.word,) if word),
        ),
    )


def _mill_parts(
    card: dict, link: MillLink, _side: str | None, board: Board
) -> tuple[LinkPart, ...]:
    """Cards milled from your library and from the opponents' (the two parts its
    value is the larger of), as :func:`_mill_read` names them."""
    got = mm.link_milled(card, link, board)
    parts = ((YOURS, MILLED, got.yours), (THEIRS, MILLED, got.theirs))
    return tuple(part for part in parts if part[2])


def _mill_value(
    card: dict, link: MillLink, _side: str | None, board: Board, note: Note
) -> float:
    """A mill link's events (``mill_impact.link_value``: the larger of its cards
    milled from your library and from the opponents', never their sum); 0 where
    unsized."""
    value, status = mm.link_value(card, link, board)
    if value:
        note(status)
    return value


def _mill_read(
    card: dict, board: Board, _deck: Sequence[dict] | None
) -> tuple[Figure, ...]:
    """The count of mills' parts in one unit, never added (the owner's decision
    76): cards milled from your library, from the opponents', and a target
    player's mill aimed at your own (:data:`AIMED_AT_YOUR_OWN`, information)."""
    got = mm.cards_milled(card, board)
    left = tuple(dict.fromkeys(word for word, _side in got.left))
    return (
        Figure(YOURS, got.yours, MILLED, got.yours_status or None, (*got.words, *left)),
        Figure(
            THEIRS,
            got.theirs,
            MILLED,
            got.theirs_status or None,
            () if got.yours else got.words,
        ),
        Figure(AIMED_AT_YOUR_OWN, got.aimed, MILLED, got.aimed_status or None),
    )


#: The generic events family's name (the owner's decision 82).
EFFECT_EVENTS = "effect_events"
#: The keyword whose two abilities attach and unattach (CR 702.151), and the effect
#: of the second.
RECONFIGURE = "Reconfigure"
UNATTACH_ALL = "UnattachAll"
#: The cards whose generic event links are being read: the class test reads every
#: other family, one of which (the protection number's "can't be countered") reads
#: this one again.
_READING: set[str] = set()


#: phase's instruction that hands a promised gift over (CR 702.174b).
_GIFT_DELIVERY = "GiftDelivery"


def _no_gift[L: (ManaLink, DrawLink)](links: Iterable[L]) -> tuple[L, ...]:
    """``links`` but a promised gift's: a Treasure or a card is the same learned
    drawback as a Food or a Fish, on the casts that promise it, and no family's word."""
    return tuple(link for link in links if link.verb != _GIFT_DELIVERY)


def _no_raise_of_theirs(links: Iterable[BoostLink]) -> tuple[BoostLink, ...]:
    """``links`` but a +1/+1 counter put on an opponent's creature: what an opponent
    gets of you is that same learned drawback (``effect_events.THEIR_GIFT``)."""
    return tuple(
        link
        for link in links
        if not (link.counter == "P1P1" and link.side == "theirs" and link.targeted)
    )


def effect_event_links(card: dict) -> tuple[EffectEventLink, ...]:
    """The card's generic event links on the units NO OTHER FAMILY reads: class E by
    the coverage classes (``ability_classes.classify``) on the card's row built from
    every other family of :data:`FAMILIES` read at call time, so a unit a later
    family reads leaves this family by itself; and, BESIDE an effect another family
    counts, the effects that row says nobody answers for (``Ability.silent``), with
    the payment, if any, left to the counted effect. Read again inside that row (the
    protection number reading every family), it reads none."""
    links = ev.card_effect_event_links(card)
    key = str(card.get("oracle_id") or card.get("name") or "")
    if not links or key in _READING:
        return ()
    _READING.add(key)
    try:
        others = tuple(f for f in FAMILIES if f.name != EFFECT_EVENTS)
        # the whole card's units: a part of a card (``card_reads.part_of``) leaves its
        # other units with no link, not unread
        row = card_row(whole(card), families=others)
    finally:
        _READING.discard(key)
    left = ac.classify(row, replace(ac.DEFAULT, words_answer=True))
    # (a keyword's own row by the keyword, as its link names it: storm)
    unread = {
        f"{a.face}|{a.unit}" if a.unit >= 0 else f"{a.face}|{_kw_of(a.group)}"
        for a in left
        if a.cls == ac.E
    }
    unread -= _reconfigure_unattach(row)
    # a payoff wait no family links ("whenever a creature you control dies, ..."): its
    # own effect, a narrowed wait at the board's own share of its kind
    waits = {f"{a.face}|{a.unit}" for a in left if a.cls == ac.B}
    silent = {f"{a.face}|{a.unit}": a.silent for a in left if a.silent}
    # ... or that a text it hands out holds: the hand-out itself is the event
    text = {f"{u['face']}|{u['unit']}": set(u["handed"]) for u in row["units"]}
    out = []
    for link in links:
        alone = link.unit in unread or link.unit in waits
        mine = set(silent.get(link.unit, ()))
        if link.verb in ev.HANDS_OUT and mine & text.get(link.unit, set()):
            mine.add(link.verb)
        if link.whole and alone:
            out.append(link)
        elif link.verb in mine and not link.misnamed:
            out.append(replace(link, alongside=True, pays=False, asked=0))
    return tuple(out)


def _kw_of(group: str) -> str:
    return group.replace("keyword:", "kw:", 1)


def _reconfigure_unattach(row: dict) -> set[str]:
    """The units of a keyword's second ability another family has a word for on the
    first: reconfigure (CR 702.151a) is one keyword with two abilities, the attach
    half (the boosts family's, with its word) and the unattach half; a face that
    prints the keyword (its static, CR 702.151b) and whose attach half a family
    reads has its unattach half taken away from this family too."""
    units = [u for u in row["units"] if u["is_face"]]
    printed = {
        u["face"]
        for u in units
        if u["cr"] and ac.KEYWORD_SECTIONS.get(ac.section(u["cr"])) == RECONFIGURE
    }
    read = {u["face"] for u in units if "Attach" in u["effects"] and u["links"]}
    return {
        f"{u['face']}|{u['unit']}"
        for u in units
        if u["face"] in printed & read and u["effects"] == [UNATTACH_ALL]
    }


def _effect_events_parts(
    card: dict, link: EffectEventLink, _side: str | None, board: Board
) -> tuple[LinkPart, ...]:
    """The link's events on each side (the two its value is the larger of), as
    :func:`_effect_events_read` names them: "<verb>: <side>"."""
    got = ei.link_events(card, link, board)
    chance = ei.outcome_chance(link, board)
    parts = ((ei.YOURS, got.yours), (ei.THEIRS, got.theirs))
    return tuple(
        (f"{link.verb}: {side}", EVENTS, value * chance)
        for side, value in parts
        if value
    )


def _effect_events_used(
    card: dict, link: EffectEventLink, side: str | None, board: Board
) -> float | None:
    """The uses of an effect whose line asks a counted condition ("Max speed — {1},
    Sacrifice this creature: Copy target spell"): as many as its events, so its price is
    paid no more often than the condition holds; no other effect's uses are held."""
    if not link.conditional or link.asks is None or (link.amount or 1) != 1:
        return None
    return _effect_events_value(card, link, side, board, lambda _name: None)


def _effect_events_value(
    card: dict, link: EffectEventLink, _side: str | None, board: Board, note: Note
) -> float:
    """A generic event link's events (``effect_events_impact.link_value``: the
    larger of its two sides, never their sum); 0 where unsized."""
    value, status = ei.link_value(card, link, board)
    if value:
        note(status)
    return value


def _effect_events_read(
    card: dict, board: Board, _deck: Sequence[dict] | None
) -> tuple[Figure, ...]:
    """The generic events, one part per effect and side, each in events, never
    added (the owner's decision 82), QUICK PASS; the words of the links counted 0
    on a part of value 0."""
    got = ei.events(card, board)
    left = tuple(dict.fromkeys(word for word, _verb in got.left))
    figs = tuple(
        Figure(f"{verb}: {side}", value, EVENTS, QUICK, got.words)
        for (verb, side), value in got.parts
    )
    if left and not figs:
        figs = (Figure(EVENTS, 0.0, EVENTS, None, left),)
    if got.asked:
        figs += (
            Figure(
                "payments' mana",
                -got.asked,
                MANA_WITH_A_USE,
                QUICK,
                (PAYMENTS_INFO,),
            ),
        )
    return figs


def _they_gain_words(card: dict) -> tuple[str, ...]:
    """Which rows read the cards your opponents gain: a draw for everyone's, a line's
    that has them draw alone."""
    links = di.card_draw_links(card)
    both = any(di.for_everyone(link) for link in links)
    alone = any(di.theirs_alone(link) for link in links)
    words = (di.FOR_EVERYONE,) if both else ()
    return (
        (*words, f"quick pass {di.THEY_DRAW_ROW}: {di.THEY_DRAW}") if alone else words
    )


def _draw_read(
    card: dict, board: Board, _deck: Sequence[dict] | None
) -> tuple[Figure, ...]:
    lost = di.cards_lost(card, board, paid=pa.of_a_discard(card, board))
    gained = di.theirs_gained(card, board)
    # below zero: the card they draw again in place of a new one
    creature, other = di.draws_not_drawn(card, board)
    missed = creature + other
    status, words = _gained_status(card, board)
    return (
        Figure(YOURS, di.cards_gained(card, board), CARDS, status, words),
        Figure(
            DRAW_THEIRS_GAINED,
            gained + missed,
            CARDS,
            QUICK if gained else "stated" if other else "carried" if creature else None,
            (
                *(_they_gain_words(card) if gained else ()),
                *((di.OLD_CARD_DRAWN,) if creature else ()),
                *(di.permanent_words(card) if other else ()),
            ),
        ),
        Figure(
            DRAW_THEIRS_LOST,
            lost.theirs,
            CARDS_LOST,
            QUICK if lost.theirs else None,
            (*lost.words, *lost.left),
        ),
        Figure(
            DRAW_YOURS_GIVEN_UP,
            lost.yours,
            CARDS_GIVEN_UP,
            QUICK if lost.yours else None,
        ),
    )


def _mana_read(
    card: dict, board: Board, _deck: Sequence[dict] | None
) -> tuple[Figure, ...]:
    """Three figures (and the opponents' half of a symmetric source, where it has one),
    two units, never added (the owner's decision 3;
    ``mana_use.mana_with_a_use``): the extra mana that had a use (its status the
    worst input read) and a land's tapped entry (its price, negative, with its own
    status), each in mana that had a use and two figures; and today's count of mana
    made (``mana_made`` less the tapped entry), INFO, in its own unit."""
    got = mu.mana_with_a_use(card, board)
    tapped = [link for link in mi.counted_links(card) if link.kind == TAPPED_ENTRY]
    status = worst_status(mi.tapped_entry_status(link, card, board) for link in tapped)
    card_words = tuple(
        word
        for word, _verb in got.left
        if word
        in (
            mu.LAND_TAKEN,
            mu.PLAY_LANDS_GIVEN,
            mu.FOURTH,
            mu.ARRIVAL,
            mu.MADE_LAND,
            mu.POOLED,
            mu.AT_ITS_STEP,
            mu.RITUAL_BEYOND,
            mu.HELD,
            mu.KIND_SHARE,
            mu.ABILITY_PART,
            mu.LARGER_KIND,
        )
    )
    given = (mu.FOR_THEM,) if mu.their_links(card) else ()
    return (
        Figure("had a use", got.yours, MANA_WITH_A_USE, got.status, card_words),
        # the opponents': their half of a symmetric source, or what the card gives them
        # alone, never netted
        *(
            (Figure(MANA_THEIRS, got.theirs, MANA_WITH_A_USE, qp.QUICK, given),)
            if got.theirs
            else ()
        ),
        Figure("tapped entry", got.tapped_entry, MANA_WITH_A_USE, status),
        Figure("made", got.made, MANA_MADE, UNRECORDED, (MADE_INFO,)),
    )


def _body_read(
    card: dict, board: Board, _deck: Sequence[dict] | None
) -> tuple[Figure, ...]:
    words = tk.beside_words(bl.card_body_links(card))
    return (Figure("yours", im.bodies(card, board), CREATURE_TOKENS, words=words),)


def _made_body_value(
    card: dict, link: MadeBodyLink, _side: str | None, board: Board, note: Note
) -> float:
    """A made-body link's points (``made_body_impact.link_value``), quick pass; 0
    with its word."""
    value = mb.link_value(card, link, board)
    if value:
        note(QUICK)
    return value


def _token_body_value(
    card: dict, link: TokenBodyLink, _side: str | None, board: Board, note: Note
) -> float:
    """What a link's creature tokens are worth, in points (quick pass)."""
    value = tbi.link_value(card, link, board)
    if value:
        note(QUICK)
    return value


def _token_body_read(
    card: dict, board: Board, _deck: Sequence[dict] | None
) -> tuple[Figure, ...]:
    """The creature tokens' bodies and their own boosts, beside their count."""
    got = tbi.token_bodies(card, board)
    status = QUICK if got.rows else None
    return (
        Figure(
            "yours", got.body, WIN_POINTS, status, (*got.rows, *got.left, *got.said)
        ),
        Figure("their own boosts", got.boost, WIN_POINTS, status),
        *(
            (Figure(ARRIVAL_ATTACK, got.attack, LIFE_POINTS, QUICK),)
            if got.attack
            else ()
        ),
    )


def _made_body_read(
    card: dict, board: Board, _deck: Sequence[dict] | None
) -> tuple[Figure, ...]:
    """The bodies made that are no token, in points of win chance (quick pass)."""
    got = mb.made_bodies(card, board)
    animates = bool({mb.ROWS[bl.ANIMATED], mb.TURN_ROW, mb.ITSELF_ROW} & set(got.rows))
    risk = errs.said((errs.A_LAND_AT_RISK,)) if mb.risks_a_land(card) else ()
    return (
        Figure(
            "yours",
            got.value,
            WIN_POINTS,
            got.status or None,
            (*got.rows, *got.left, *(risk if got.value else ())),
        ),
        Figure(
            "the bodies' mana" if animates else "incubators' mana",
            -got.asked,
            MANA_WITH_A_USE,
            got.status if got.asked else None,
            (ANIMATED_INFO if animates else INCUBATORS_INFO,),
        ),
        # what an opponent gets: a part of its own (the owner's decision 11)
        *(
            (Figure(THEIRS, got.theirs, WIN_POINTS, got.status or None),)
            if got.theirs
            else ()
        ),
    )


def _life_read(
    card: dict, board: Board, _deck: Sequence[dict] | None
) -> tuple[Figure, ...]:
    """Kept apart (the owner's decision 11: a symmetric effect's parts): yours,
    theirs (over the opponents a use reaches), everyone's (per player), aimed (an
    "any target" use, the alternative of the removal number's reading)."""
    got = lim.life_moved(card, board, paid=pa.of_a_life(card, board))
    return tuple(
        Figure(part, getattr(got, part), LIFE_POINTS)
        for part in ("yours", "theirs", "everyone", "aimed")
    )


def _counter_read(
    card: dict, board: Board, _deck: Sequence[dict] | None
) -> tuple[Figure, ...]:
    """The measured stops, its input the curve's status, and the inferred term as a
    part apart (never added), its status :data:`INFERRED` whatever the curve, but a
    quick-pass reading's own :data:`QUICK` (the part's own status, never better than
    its input): the number gives both parts the curve's status (``Part.status``
    says which curve was read), but the inferred term is a modelled share, never an
    observed stop.
    Beside each lifted part whose one-opponent reading differs from it, that reading
    (:data:`LOWER_END`, INFO with :data:`LOWER_END_INFO`; the owner's decision 26):
    a figure apart, never added, which no coverage row reads."""
    got = cn.spells_stopped(card, board)
    measured = got.measured
    status = (
        None
        if measured.status == cn.UNSIZED
        else COUNTER_INPUT.get(measured.status, "stated")
    )
    parts = (
        ("measured", measured, status),
        (
            "inferred",
            got.inferred,
            QUICK if got.inferred.status == cn.QUICK else INFERRED,
        ),
    )
    figures = [
        Figure(name, part.value, SPELLS_STOPPED, part_status, part.why)
        for name, part, part_status in parts
    ]
    figures += [
        Figure(
            f"{name} {LOWER_END}",
            part.lower_end,
            SPELLS_STOPPED,
            part_status,
            (LOWER_END_INFO,),
        )
        for name, part, part_status in parts
        if part.lower_end is not None and part.lower_end != part.value
    ]
    figures += [
        Figure(
            "abilities",
            value,
            ABILITIES_COUNTERED,
            QUICK,
            cn.ability_words(link),
        )
        for link in co.card_stack_links(card)
        if (value := cn.abilities_countered(card, link, board))
    ]
    return tuple(figures)


def _cost_read(
    card: dict, board: Board, deck: Sequence[dict] | None
) -> tuple[Figure, ...]:
    """The mana a card's cost changes move by part (``cost_impact.mana_saved``):
    your saving and the card's own cut in mana that had a use (``yours_used``,
    ``own_arrival_used``: decision 114), their gross parts beside them INFO, never
    added; the taxes and the opponents' saving in mana saved."""
    got = ci.mana_saved(card, board, deck)
    used = set(ci.USED.values())
    out = []
    for f in fields(got):
        part = getattr(got, f.name)
        status = part.status if part.status in COST_STATUSES else None
        unit = MANA_WITH_A_USE if f.name in used else MANA_SAVED
        words = (*part.why, ci.SAVED_INFO) if f.name in ci.USED else part.why
        out.append(Figure(f.name, part.value, unit, status, words))
    return tuple(out)


def _graveyard_read(
    card: dict, board: Board, _deck: Sequence[dict] | None
) -> tuple[Figure, ...]:
    got = gi.graveyard_cards_moved(card, board)
    return tuple(
        Figure(part, getattr(got, part), GRAVEYARD_CARDS, got.status or None)
        for part in ("theirs", "yours")
    )


def worst_status(statuses: Iterable[str]) -> str | None:
    """The worst of ``statuses`` (quick pass, stated, carried, measured), ``None``
    with none."""
    got = [s for s in statuses if s in RANK]
    return max(got, key=lambda s: RANK[s]) if got else None


def on_its_turn(status: str, board: Board) -> str:
    """``status``, no better than stated where the card's own cut gave the cast turn
    (``ways.as_cast``: the rule is stated; G495 (c)), or a share of its own casts
    did, or where its turns are past the arrival table's last row
    (``impact.past_the_table``)."""
    if status in RANK and (is_stated(board.arrival) or board.arrival.stated):
        return worst_status((status, "stated")) or status
    return status


def figure_status(own: str | None, rows: Iterable[dict]) -> str:
    """A figure's status as the readout and the "can't be countered" kept parts read
    it: its own, else the worst input its family's sized links noted (``rows``: the
    family's link records), else :data:`UNRECORDED`."""
    if own:
        return own
    noted = [lk["input"] for lk in rows if lk["state"] == "sized" and lk["input"]]
    return worst_status(noted) or UNRECORDED


def _sided(side: str | None) -> str:
    """A side the removal number reads (its row's ``sides``: never ``None``)."""
    if side is None:
        raise ValueError("the removal number reads a side")
    return side


def _share(side: str | None) -> im.Share:
    return im.side_share(_sided(side))


def _by_side(kind: str) -> Callable[[Any, str], str]:
    """A zone family's learned name by whose graveyard or library the part is."""
    return lambda _link, part: f"{kind} theirs" if part == THEIRS else kind


#: A graveyard part that leaves your own graveyard for exile, before the unit says
#: whether it pays for something (:func:`_graveyard_exiles`); ``ALL`` where the
#: move reaches every graveyard.
EXILED = "graveyard exiled"
EXILED_ALL = "graveyard exiled from all"


def _graveyard_learned(link: GraveyardLink, part: str) -> str:
    """The graveyard family's learned name (G480 (b)): an opponent's, a return to
    a library, or an exile of your own cards, still to be placed by its unit."""
    if part == THEIRS:
        return "graveyard theirs"
    if link.to.startswith("library"):
        return "graveyard"
    if link.zone_whose == "yours":
        return EXILED
    return EXILED_ALL if link.zone_whose in ("all", "each") else "graveyard"


def _reads_the_exiled(u: dict) -> bool:
    """A unit reads cards another one exiled: ``ExiledBySource``, or a move out of
    exile by a unit that exiles nothing of its own."""
    if "ExiledBySource" in u["deep"]:
        return True
    own = "ExileTop" in u["effects"] or any(m[1] == "Exile" for m in u["moves"])
    return not own and any(m[0] == "Exile" for m in u["moves"])


def _graveyard_exiles(units: list[dict]) -> None:
    """Each exile of your own graveyard, by what its card does with it: the price
    of its line (another instruction in the unit, or another unit reads the exiled
    cards), else every graveyard's (a limit), else yours for nothing."""
    for u in units:
        for row in u["links"]:
            for part in row.get("learned") or ():
                if part[0] not in (EXILED, EXILED_ALL):
                    continue
                price = len([t for t in u["effects"] if t not in ac.GLUE]) > 1 or any(
                    o is not u and o["face"] == u["face"] and _reads_the_exiled(o)
                    for o in units
                )
                if price:
                    part[0] = "graveyard price"
                else:
                    part[0] = (
                        "graveyard all" if part[0] == EXILED_ALL else "graveyard lost"
                    )


def _leave_learned(link: DeathLink, _part: str) -> str:
    if bk.is_reuse(link):
        return "back in hand"
    return "re-entered" if bk.is_blink(link) else "leave"


def _mana_folds(link: ManaLink) -> tuple[str, ...]:
    """What a mana link's number reads beside its own instruction: an untap it makes its
    mana by, and the land its own line gives up, taken off the lands it brings
    (``ManaLink.lands_lost``: "Sacrifice a land. Search your library for up to two
    basic land cards", Cycle of Renewal)."""
    untaps = ("Untap",) if UNTAPS_WORD in link.unpriced else ()
    given = ("Sacrifice",) if link.lands_lost and not mi.is_early_land(link) else ()
    return (*untaps, *given)


def _boost_folds(link: bo.BoostLink) -> tuple[str, ...]:
    """What a boost's number reads beside its own instruction."""
    if link.untaps_attacker and link.held == bo.ATTACHED:
        # an attacker its Equipment untaps is read as vigilance (row R2B.untapped.p2)
        return ("Untap", "SetTapState/Untap")
    if link.held == "counter" and set(link.keywords) - bo.PROTECTIVE_KEYWORDS:
        return (answers.KEYWORD_PUT,)
    # the creatures kept are the damage prevented (row W3.unharmed)
    return ("PreventDamage",) if tr.keeps_it_whole(link) else ()


def _shows(link: object, card: dict) -> list[str]:
    """What a boost's or a lock's row shows of its link for the meter's carriers
    (``answers.SHOWS``)."""
    if isinstance(link, bo.BoostLink):
        out = [
            (answers.LOWERS_A_CREATURE, bi.lowers(link) or link.lowered_count),
            (answers.SAVES_ONLY, not bi.folded_keywords(link) - bo.PROTECTIVE_KEYWORDS),
            (answers.SIZES, link.sets_base),
            (answers.ON_THE_SAVED, sv.holds_beside(link, card)),
        ]
        return [name for name, so in out if so]
    if isinstance(link, lk.LockLink) and link.left_size is not None:
        return [answers.SIZES]
    return []


FAMILIES: tuple[Family, ...] = (
    Family(
        "leave",
        units=(CREATURES_REMOVED, NONCREATURE_REMOVED, BLINKS, REUSES),
        label="removal",
        built=_leave_built,
        # the removal number's links, and beside them those the count of
        # noncreature removals sizes (slice A1) and the count of blinks's
        counted=_leave_counted,
        value=_leave_value,
        status=lambda name, _link, _board: name,
        note=_leave_inputs,
        why=lambda card, link, board: (
            (SENT_HOME if returns_itself(link) else GOES_AGAIN)
            if _goes_again(card)(link)
            else tk.GIVEN_FOR_A_TOKEN
            if tk.counted_with_the_tokens(card, link)
            else bk.zero_word(link, board)
            if bk.is_blink(link) or bk.is_reuse(link)
            else fi.fighter_lost(card, link, board).word
            if link.fights_theirs
            else picks.word(card, link, board)
            if picks.takes_none(link, board)
            else SIZE_UNREAD
            if im.size_unread(card, link, board)
            else ("" if link.creature else nc.zero_word(link, board))
        ),
        unit=_leave_unit,
        role=lambda link: link.role,
        sides=("theirs", "yours"),
        read=_leave_read,
        parts=_leave_parts,
        turns=lambda card, link, side, board: tuple(
            UseTurn(*use) for use in nc.card_use_turns(card, link, board, _sided(side))
        ),
        left=_leave_left,
        # an opponent's permanent that never comes back is removed, whatever the same
        # exile is for one of yours
        worth=lambda _card, link, side, _board: (
            not (bk.is_blink(link) or bk.is_reuse(link))
            or (_sided(side) == "theirs" and deaths.kept_by_you(link))
        ),
        learned=_leave_learned,
        used=_leave_used,
        # the change that brings its target to the size its kill asks (Depressurize)
        folds=lambda link: ("Pump",) if link.pumped else (),
    ),
    Family(
        "draw",
        units=(CARDS, CARDS_LOST, CARDS_GIVEN_UP),
        label="card draw",
        built=lambda card, _side: _no_gift(di.card_draw_links(card)),
        counted=lambda card, _side: di.family_links(card),
        # what an ability's own cost discards is its price, no reading of its line
        role=lambda link: "cost" if di.is_price(link) else "effect",
        value=_draw_value,
        parts=_draw_parts,
        why=_draw_why,
        status=lambda name, link, board: di.input_status(name, board, link),
        unit=_own_unit,
        read=_draw_read,
        turns=lambda card, link, _side, board: tuple(
            UseTurn(*use) for use in di.card_use_turns(link, card, board)
        ),
        # "that many cards plus one": the draw makes good what is discarded; "minus
        # one": the discard is what it does not
        folds=lambda link: (
            ("Draw",)
            if link.route == "discard" and link.counts == "Offset"
            else ("Discard", "GrantCastingPermission")
            if link.hand_played
            else ("Discard",)
            if link.discards != 0 or link.hand or link.counts == "Offset"
            else ()
        ),
    ),
    Family(
        "mana",
        units=(MANA_MADE, MANA_WITH_A_USE),
        built=lambda card, _side: _no_gift(mi.card_mana_links(card)),
        counted=lambda card, _side: [*mi.counted_links(card), *mu.their_links(card)],
        value=_mana_value,
        # a noted name is the input's own status (a land's tapped entry only)
        status=lambda name, _link, _board: name,
        why=lambda card, link, board: _mana_why(link, board, card),
        unit=lambda _link: "",  # no unit: placed by its ability key (``_mana_units``)
        read=_mana_read,
        left=_mana_left,
        turns=lambda card, link, _side, board: tuple(
            UseTurn(*use) for use in mi.card_use_turns(link, card, board)
        ),
        # the untap of the land found is in its price (rows R6.1 and R6.2)
        folds=_mana_folds,
    ),
    Family(
        "body",
        units=(CREATURE_TOKENS,),
        label="tokens",
        built=lambda card, _side: bl.card_body_links(card),
        counted=lambda card, _side: im.arms_held(
            list(bl.card_body_links(card)), bl.body_arms_read(card)
        ),
        value=lambda card, link, _side, board, _note: abs(
            im.body_worth(card, link, board)
        ),
        why=lambda _card, link, _board: (
            how_many.NOBODY_COUNTS if link.counts == how_many.DEEDS else ""
        ),
        # no unit: placed by the units' token walk (``_body_units``)
        unit=lambda _link: "",
        read=_body_read,
    ),
    Family(
        "life",
        units=(LIFE_POINTS,),
        built=lambda card, _side: li.card_life_links(card),
        counted=lambda card, _side: lim.counted_links(card),
        value=_life_value,
        parts=_life_parts,
        status=lambda name, link, board: lim.input_status(name, board, link),
        why=lambda card, link, board: lim.left_word(link, card, board),
        unit=_own_unit,
        role=lambda link: "cost" if link.surface in LIFE_COST_SURFACES else "effect",
        read=_life_read,
        turns=_machine_turns,
        # the permanent an opponent gives to be spared it: a figure of its own
        # (:func:`_given_instead`)
        folds=lambda link: ("Sacrifice",) if rc.their_answer(link, "permanent") else (),
    ),
    Family(
        "countering",
        units=(SPELLS_STOPPED, ABILITIES_COUNTERED),
        label="counterspells",
        built=lambda card, _side: co.card_stack_links(card),
        # every link is counted, each read 0 with its word where the number does
        # not size it
        counted=lambda card, _side: co.card_stack_links(card),
        value=_counter_value,
        status=lambda name, _link, _board: name,
        why=cn.link_word_alone,
        used=lambda card, link, _side, board: cn.held_stops(card, link, board),
        unit=_own_unit,
        read=_counter_read,
        parts=_counter_parts,
        worth=lambda card, link, _side, board: (
            not cn.abilities_countered(card, link, board)
        ),
        learned=lambda _link, _part: "abilities countered",
    ),
    Family(
        "enters",
        units=(ARRIVALS, WIN_POINTS),
        label="arrivals",
        # the put creature's own exile at the next end step: its stay is read so long
        folds=lambda link: (
            *(("ChangeZone/Exile",) if link.lasts == "ChangeZone" else ()),
            # a Role attached to what it puts is in that body's size
            *(("Token",) if link.role else ()),
        ),
        built=lambda card, _side: en.card_enter_links(card),
        # every link is counted, each read 0 with its word where the number does not
        # size it (slice A1 sizes one-shot reanimation and each-player puts from a
        # graveyard, slice A2 repeating reanimation from one with its cap)
        counted=lambda card, _side: en.card_enter_links(card),
        value=_arrivals_value,
        status=lambda name, _link, _board: name,
        why=lambda card, link, board: (
            (ar.seeks_a_copy(link) and ck.no_second_copy(card, board))
            or ar.left_word(link)
        ),
        note=_arrivals_inputs,
        unit=_own_unit,
        read=_arrivals_read,
        worth=lambda card, link, _side, board: (
            arb.counted_face(link, card, board) is not None
            or bool(arb.link_arrived(link, card, board).events.presence)
            or arb.nothing_to_read(link, card)
        ),
        learned=lambda link, _part: (
            ac.MISSING_BODY
            if link.creature
            and link.returns_as != "noncreature"
            and link.delivery not in ("begin_game", "emblem")
            # a number nobody knows how to make is the games' to teach
            and not (link.nobody_counts and not link.itself)
            else "begins in play"
            if link.creature and link.delivery == "begin_game"
            else "put into play"
        ),
    ),
    Family(
        "cost",
        units=(MANA_SAVED, MANA_WITH_A_USE),
        label="cost changes",
        built=lambda card, _side: ci.figured_links(card),
        # every link is read: a card's own discount at 0 with its word, "its own
        # arrival", and where that arrival is read (``links.cast_turn``,
        # ``commander_cost``) or "unpriced"
        counted=lambda card, _side: ci.figured_links(card),
        value=_cost_value,
        parts=_cost_parts,
        # a noted name is the part's own status
        status=lambda name, _link, _board: name,
        why=lambda _card, link, _board: ci.link_status(link),
        unit=_own_unit,
        read=_cost_read,
        worth=lambda card, link, _side, board: (
            not any(
                name == TAX_THEIRS and part.value
                for name, part in ci.link_parts(card, link, board)
            )
        ),
        learned=lambda _link, part: (
            "opponents taxed" if part == TAX_THEIRS else "price"
        ),
    ),
    Family(
        "boost",
        units=(
            WIN_POINTS,
            COUNTERS_PLACED,
            MANA_WITH_A_USE,
            CREATURES_REMOVED,
            CREATURES_KEPT,
            LIFE_POINTS,
            POWER_TAKEN,
        ),
        label="boosts",
        built=lambda card, _side: _no_raise_of_theirs(bo.card_boost_links(card)),
        # every link is counted (slices B1, B2, B3; B4: one-turn pumps sized by the
        # trick number): +1/+1 counters, statics on a
        # group of yours and on an Aura's or Equipment's creature sized (an
        # equip reads its statics' worth, the card counting it once), each other
        # link read 0 with its word
        # (``boost_impact.link_boosted``' word: the number's own for a counter or
        # a static group link it leaves unsized, else by kind, ``boosts.link_word``)
        counted=lambda card, _side: _no_raise_of_theirs(bi.counter_links(card)),
        value=_boost_value,
        status=lambda name, _link, _board: name,
        why=_boost_why,
        note=_boost_inputs,
        unit=_own_unit,
        read=_boost_read,
        used=_boost_used,
        parts=_boost_parts,
        worth=lambda card, link, _side, _board: not tr.lowers_beside_a_draw(link, card),
        learned=lambda _link, _part: "power lowered",
        folds=_boost_folds,
    ),
    Family(
        "graveyard",
        units=(GRAVEYARD_CARDS,),
        built=lambda card, _side: gm.card_graveyard_links(card),
        counted=lambda card, _side: gi.counted_links(card),
        value=_graveyard_value,
        parts=_graveyard_parts,
        status=lambda _name, link, _board: gi.input_status(link),
        unit=_own_unit,
        read=_graveyard_read,
        learned=_graveyard_learned,
    ),
    Family(
        "protection",
        # "can't be countered" keeps a part of each of the card's own numbers in
        # its own unit (slice P4): every unit after ward's tax (slice P5)
        units=(
            *PROTECTION_UNITS,
            *(u for u in UNITS if u not in PROTECTION_UNITS),
        ),
        built=lambda card, _side: pr.card_protection_links(card),
        # every link is counted (slices P1, P2): a lasting protective keyword on
        # a creature card's own body and a lasting grant to a group of yours, an
        # Equipment's or an Aura's creature sized on M-P1's cause shares (an
        # equip's mirror reads its static's worth, the card counting it once), a
        # one-shot instant saving one chosen creature on M-P3 (slice P3a), each
        # other link read 0 with its word (``protection_impact.unsized_word``)
        counted=lambda card, _side: pr.card_protection_links(card),
        value=_protection_value,
        status=lambda name, _link, _board: name,
        why=lambda card, link, board: pi.link_protected(link, card, board).word,
        note=_protection_inputs,
        unit=_own_unit,
        read=_protection_read,
        worth=lambda _card, link, _side, _board: link.verb != pr.CAST_LOCK,
        learned=lambda _link, _part: "cast lock",
        used=_saves_used,
    ),
    Family(
        "taps",
        units=(TAPPED, KEPT_DOWN, ENTERED_TAPPED, YOURS_TAPPED),
        built=lambda card, _side: tp.card_tap_links(card),
        # every link is counted (decision 67): a tap of an opposing (or either
        # side's) creature, its riders' untap steps, an Aura's lock on the
        # creature it taps and "opposing creatures enter tapped" sized; each other
        # link read 0 with its word (``tap_impact.zero_word``)
        counted=lambda card, _side: tp.card_tap_links(card),
        value=_tap_value,
        parts=_tap_parts,
        status=lambda name, _link, _board: name,
        why=ta.zero_word,
        unit=_own_unit,
        read=_tap_read,
        turns=_machine_turns,
        # a creature of yours tapped is a drawback, never the taps' benefit
        learned=lambda link, _part: (
            "SetTapState/Tap" if ta.is_own_price(link) else "taps"
        ),
        # the riders it counts as untap steps kept down are its own numbers' parts
        folds=lambda link: (
            *(("PutCounter/stun",) if tp.STUN in link.kept_by else ()),
            *(("ChooseFromZone",) if any(on.one for on in link.riders) else ()),
            *(
                ("GenericEffect/AddStaticMode",)
                if {tp.NEXT_UNTAP, tp.WHILE_CONTROLLED} & set(link.kept_by.split("+"))
                else ()
            ),
            *(
                ("AddTargetReplacement",)
                if tp.WHILE_CONTROLLED in link.kept_by.split("+")
                else ()
            ),
        ),
    ),
    Family(
        "token body",
        units=(WIN_POINTS, LIFE_POINTS),
        label="creature tokens' bodies",
        built=lambda card, _side: tkb.card_token_body_links(card),
        # every token maker is counted: a body of a known size, or a copy's average
        # creature, sized (quick pass); one of an unread size 0 with its word
        counted=lambda card, _side: tkb.card_token_body_links(card),
        value=_token_body_value,
        status=lambda name, _link, _board: name,
        why=tbi.zero_word,
        unit=lambda link: link.unit,
        read=_token_body_read,
        folds=lambda link: (
            *(("Pump",) if any(map(tbi.reads_boost, link.boosts)) else ()),
            *((_KEYWORD_GIVEN,) if _taught_is_read(link) else ()),
            *(
                (_SIZE_COUNTERS,)
                if link.laid
                or link.own_counters
                or any(map(tbi.reads_growth, link.boosts))
                else ()
            ),
        ),
    ),
    Family(
        "made body",
        units=(WIN_POINTS, MANA_WITH_A_USE),
        label="bodies made (no token)",
        built=lambda card, _side: bl.card_made_body_links(card),
        # every link is counted: an earthbend's, a face-down, an amassed or incubated
        # body or a target player's token sized (quick pass), each other read 0 with
        # its word
        # (``made_body_impact.zero_word``)
        counted=lambda card, _side: bl.card_made_body_links(card),
        value=_made_body_value,
        status=lambda name, _link, _board: name,
        why=mb.zero_word,
        unit=lambda link: link.unit,
        read=_made_body_read,
        folds=lambda link: (
            link.body_effects
            if link.kind == bl.ANIMATED
            else ()
            if (link.counters is None and not link.counts) or link.kind == bl.ENDURE
            else ("PutCounter/size",)
        ),
    ),
    Family(
        "mill",
        units=(MILLED,),
        built=lambda card, _side: ml.card_mill_links(card),
        # every link is counted (decision 76): a mill of a printed number of cards
        # of your library, the opponents' or each player's sized; each other link
        # read 0 with its word (``mill_impact.zero_word``)
        counted=lambda card, _side: ml.card_mill_links(card),
        value=_mill_value,
        parts=_mill_parts,
        status=lambda name, _link, _board: name,
        why=mm.zero_word,
        unit=_own_unit,
        read=_mill_read,
        learned=_by_side("mill"),
        turns=_machine_turns,
    ),
    Family(
        "locks",
        units=(
            KEPT_FROM_ATTACKING,
            KEPT_FROM_BLOCKING,
            BLANKED,
            TURNS_LOCKED,
            WIN_POINTS,
        ),
        built=lambda card, _side: lk.card_lock_links(card),
        # every link is counted (decisions 67 and 88): an Aura's lock or blank of
        # the creature it is attached to sized; a one-shot builds no link; each other
        # link read 0 with its word (``lock_impact.zero_word``)
        counted=lambda card, _side: lk.card_lock_links(card),
        value=_lock_value,
        status=lambda name, _link, _board: name,
        why=_lock_why,
        unit=_own_unit,
        read=_lock_read,
        # the defender it leaves the creature with is the attack the lock takes
        folds=lambda link: (_KEYWORD_GIVEN,) if link.left_defender else (),
        label="locks",
        worth=lambda card, _link, _side, board: bool(
            lki.body_locked(card, board).value
        ),
    ),
    Family(
        "taken",
        units=(TAKEN, WIN_POINTS, LIFE_POINTS),
        built=lambda card, _side: tks.card_take_links(card),
        # every link is counted: a creature taken for good, while an Aura or the card
        # stays, or for a turn with haste sized; each other read 0 with its word
        counted=lambda card, _side: tks.card_take_links(card),
        value=_take_value,
        status=lambda name, _link, _board: name,
        why=tki.zero_word,
        unit=_own_unit,
        read=_take_read,
        label="creatures taken",
        # its one attack is an untapped creature's (CR 508.1a): the untap is that step;
        # a creature that can neither attack nor block for you gains you no body
        folds=lambda link: (
            *(("Untap",) if link.hasty and link.lasts == tks.ONE_TURN else ()),
            *(() if link.fights else ("GenericEffect/AddStaticMode",)),
        ),
        worth=lambda card, link, _side, board: bool(
            tki.link_taken(card, link, board).events
        ),
    ),
    Family(
        EFFECT_EVENTS,
        units=(EVENTS,),
        # the effects no other family reads (decision 82): every link on a unit
        # the coverage classes put in E without this family is counted, each other
        # IN effect read 0 with its word (``effect_events_impact.zero_word``)
        built=lambda card, _side: effect_event_links(card),
        counted=lambda card, _side: effect_event_links(card),
        # an experience counter is your own fuel (N10): priced by what spends it
        worth=lambda _card, link, _side, _board: link.variant == "fuel",
        value=_effect_events_value,
        used=_effect_events_used,
        parts=_effect_events_parts,
        status=lambda name, _link, _board: name,
        why=ei.zero_word,
        unit=_own_unit,
        read=_effect_events_read,
        learned=lambda link, _part: (
            f"{link.verb}/{link.variant}" if link.variant else str(link.verb)
        ),
        label="effect events",
    ),
)


# ── the card numbers: a family whose number reads the card as a whole ─────────────
#: The presence family's name in a reason word (the classes' ``PRESENCE``).
PRESENCE = "presence"


@dataclass(frozen=True)
class CardFamily:
    """A family whose number reads the card as a whole, not a link of a unit: its
    coverage row (``row(card, board)`` -> the card's record or ``None``) and its
    reading for the value readout."""

    name: str
    row: Callable[[dict, Board], dict | None]
    read: Read
    #: the family's name in the value readout
    label: str = ""
    #: the units its ``read`` gives its figures in
    units: tuple[str, ...] = ()


def _body(card: dict, board: Board) -> dict | None:
    """The creature body (``body_presence.presence``): a creature card's printed
    body has no ability unit of its own, so the card row carries it as ``body`` (its
    face, its number on the board, its status: measured / carried / unread, its kind,
    why it is unread, its marks, and whether the kind reads flying or reach), and the
    classes make it one row of kind "body"."""
    got = an.presence(card, board)
    if got.unread == bp.NOT_A_CREATURE and bf.NO_MATERIAL not in got.marks:
        return None
    woken = an.becomes(card)
    body = bp.card_body(card)
    if woken is not None and woken.body is not None and not body.size:
        body = woken.body  # a Vehicle with no crew: the body its own line wakes
    face, _, other = str(card.get("name") or "").partition(" // ")
    behind = bf.back(card)
    if behind is not None and not body.creature:
        return _back_row(card, other, behind, got, board)
    return {
        **(
            {"back": _back_row(card, other, behind, got, board)}
            if behind is not None
            else {}
        ),
        "face": face,
        "value": got.value,
        "status": got.status,
        "kind": got.kind or "",
        "unread": got.unread,
        "marks": list(got.marks),
        "flying": bool(body.flying),
        "reach": bool(body.reach),
        # the abilities whose whole text the body reads (its size, a station tier),
        # and why a body it reads is worth 0
        "units": (
            [*body.read_units, *body.attack_units, *_evasion_units(body)]
            + list(woken.units if woken is not None else ())
            + (
                list(body.tapped_units)
                if bp.waits_untapped(body) or body.untap_units
                else []
            )
            if got.status != bp.UNREAD
            else []
        ),
        # a copy's line whose added ability nobody reads: no family covers it
        "open_units": list(woken.open_units if woken is not None else ()),
        "handed_units": list(woken.handed_units if woken is not None else ()),
        # a "can attack as though it didn't have defender" under a condition reads the
        # one condition value, stated, whatever the body's own input
        "stated_units": (
            list(body.attack_units)
            if body.attacks_with_defender == ATTACKS_CONDITIONALLY
            else []
        )
        # an evasion that reads 0 is a stated answer: the body's own status stays
        + _evasion_units(body),
        "answer": bp.nothing(body) if got.status != bp.UNREAD and not got.value else "",
        **_body_keywords(card, body, got, board),
    }


def _back_attack(card: dict, board: Board) -> bp.ArrivalAttack | None:
    """The arrival-turn attack of a printed haste on the back face of a card that comes
    back turned over (a Siege, a craft: a new object, CR 302.6), on the turns the back
    comes (``faces.reads``); ``None`` for none and where it turns where it stands."""
    if bf.turns_where_it_stands(card):
        return None
    faces = (f for f in fc.reads(card, board) if f.part == fc.TURNED_PART)
    turned = next((f for f in faces if f.back), None)
    got = None if turned is None else bp.arrival_attack(turned.card, turned.board)
    return got if got is not None and got.life > 0 else None


def _back_row(
    card: dict, face: str, body: bp.CreatureBody, got: bp.Presence, board: Board
) -> dict:
    """The body on a card's back face (``back_face``), in :func:`_body`'s fields: the
    number is the card's, one for both faces. Its haste is worth nothing on a card that
    turns over where it stands (CR 701.27c: no new object, so it attacks if it came on
    an earlier turn, CR 302.6), and is its arrival attack on one that comes back turned
    (:func:`_back_attack`), left unread where that has none."""
    read = set(bp.keyword_columns(body))
    kinds = {k: evasion_keyword_kind(k) for k in body.keywords}
    names = {k for k in body.keywords if bp.KEYWORD_COLUMNS.get(k) in read}
    names |= {
        n for k, kind in kinds.items() if kind and kind != _MENACE for n in (k, kind)
    }
    # crew is what a Vehicle's reading is net of (CR 702.122a)
    names |= {"crew"} if body.crew is not None else set()
    haste = f"{PRESENCE}: {bp.HASTE_MARK}"
    stays = bf.turns_where_it_stands(card)
    hasty = [k for k in body.keywords if k == bp.HASTE]
    if hasty and _back_attack(card, board) is not None:
        names |= set(hasty)
        hasty = []
    # a craft whose material no file counts leaves the line open with its word
    word = bf.NO_MATERIAL if not got.value and bf.NO_MATERIAL in got.marks else ""
    return {
        "face": face,
        "value": got.value,
        "status": bp.UNREAD if word else got.status,
        "kind": bp.kind_of(body) or "",
        "unread": word,
        "marks": list(got.marks),
        "flying": bool(body.flying),
        "reach": bool(body.reach),
        "units": []
        if word
        else [
            *body.read_units,
            *body.attack_units,
            *_evasion_units(body),
            *(an.woken_behind(whole(card)) if body.crew is not None else ()),
        ],
        "stated_units": _evasion_units(body),
        "answer": "" if got.value or word else bp.NO_BETTER,
        "keywords": dict.fromkeys(sorted(names), got.status),
        "keyword_reasons": {} if stays else dict.fromkeys(hasty, haste),
        "keyword_zeros": dict.fromkeys(hasty, bf.HASTE_TURNED) if stays else {},
    }


_MENACE = "menace"


def _evasion_units(body: bp.CreatureBody) -> list[int]:
    """The units the body's evasion, block and untap readings read whole (a printed
    keyword has none)."""
    uncounted = {unit for unit, key, _least in body.evasion_levels if not key}
    units = [e.unit for e in body.evasions if e.unit >= 0 and e.unit not in uncounted]
    return sorted({*units, *body.untap_units, *body.each_step_units, *body.only_fliers})


def _body_keywords(
    card: dict, body: CreatureBody, got: bp.Presence, board: Board
) -> dict:
    """The printed keywords the body number prices (body slice 2,
    ``body_presence.keyword_columns``, the number's own set: never retyped here)
    with each one's input: stated where a turn the copy can be out reads a stated
    cell (the cautious end), else the body's own status (measured, or carried off
    the board it was measured on); printed haste priced by its arrival-turn attack
    (body slice 4, ``body_presence.arrival_attack``), with the attack's own status
    (body slice 4b: measured on limited, carried elsewhere, stated for menace; 4c:
    carried rates on the board's own arrival); and
    the printed keywords it knows and does not read, each with its reason word: a
    haste that attack prices at 0 or leaves unread (the rule's word), every one of
    them on a body it leaves unread (the body's reason). A keyword a card only
    names reads as printed (phase's keyword list is the record's; the tree cannot
    tell them apart: the body slice 2 amendment's stop)."""
    # the measured columns the number leaves unread (haste: the owner's decision 1),
    # each named in the inputs file as the printed keyword it measures
    columns = set(bp.body_presence_input()["curve"]["keywords"]["yours"])
    unread = columns - set(bp.KEYWORD_COLUMNS.values())
    printed = [
        k for k in sorted(body.keywords) if k in bp.KEYWORD_COLUMNS or k in unread
    ]
    # haste's arrival-turn attack (body slice 4): a priced attack covers the
    # keyword (its input the attack's own status), one priced at 0 by a rule
    # keeps that rule's word
    attack = bp.arrival_attack(card, board)
    if got.unread or got.status == "unread":
        word = f"{PRESENCE}: {got.unread or '0'}"
        # a body unread only because it sacrifices itself still makes its
        # arrival-turn attack (the fix round's G190): its haste row is covered
        # by that attack, the body and its other keywords stay unread
        arrival = (
            {k: attack.status for k in printed if k == bp.HASTE}
            if attack is not None and attack.life > 0
            else {}
        )
        reasons = {k: word for k in printed if k not in arrival}
        # one whose attack its own sacrifice comes before or with (body slice
        # 4b: champion's, one on its own attack) says so on its haste row
        if attack is not None and attack.reason and attack.reason != got.unread:
            reasons.update(
                {
                    k: f"{PRESENCE}: haste: {attack.reason}"
                    for k in reasons
                    if k == bp.HASTE
                }
            )
        return {"keywords": {}, "keyword_reasons": reasons, "arrival": arrival}
    reasons = {k: f"{PRESENCE}: {bp.HASTE_MARK}" for k in printed if k in unread}
    haste: dict[str, str] = {}
    if attack is not None:
        for k in [k for k in printed if k == bp.HASTE]:
            if attack.life > 0:
                haste[k] = attack.status
                reasons.pop(k, None)
            elif attack.reason:
                reasons[k] = f"{PRESENCE}: haste: {attack.reason}"
    read = set(bp.keyword_columns(body))
    turns = [t for t, w in bp.weights(card, board) if w > 0]
    inputs = {}
    for keyword in printed:
        column = bp.KEYWORD_COLUMNS.get(keyword)
        if column not in read:
            continue
        stated = any(bp.keyword_status_of("yours", column, t) == _STATED for t in turns)
        inputs[keyword] = _STATED if stated and got.status != QUICK else got.status
    for keyword in body.keywords:
        # its own evasion (menace has a rent of its own); a landwalk reads
        # under its own name and the keyword's
        kind = evasion_keyword_kind(keyword)
        if kind is not None and kind != _MENACE:
            inputs.update({keyword: got.status, kind: got.status})
    if body.crew is not None:
        # crew is what the reading is net of (CR 702.122a)
        inputs["crew"] = got.status
    turns = fd.turning(card)
    if turns is not None:
        # the keyword is the body's second casting (``face_down``, row B5.1)
        inputs[turns[0]] = str(qp.row(fd.ROW)["status"])
    if not got.value:  # ended by its own text on the turn it comes: that attack alone
        return {"keywords": inputs, "keyword_reasons": reasons, "arrival": haste}
    return {"keywords": {**inputs, **haste}, "keyword_reasons": reasons}


def _presence_read(
    card: dict, board: Board, _deck: Sequence[dict] | None
) -> tuple[Figure, ...]:
    """The body's presence in points of win chance, and haste's arrival-turn attack
    apart in one opponent's life points (never added: ``Presence.arrival_attack``)."""
    got = an.presence(card, board)
    if got.unread == bp.NOT_A_CREATURE:
        return ()
    words = (f"unread: {got.unread}",) if got.unread else ()
    if not got.unread and not got.value:
        words = (bp.nothing(bp.card_body(card)),)
    status = got.status if got.status != bp.UNREAD else None
    out = [Figure("yours", got.value, WIN_POINTS, status, words)]
    # cast face down it has no haste as it arrives (CR 708.2a)
    down = got.casting == ch.CASTINGS[1]
    attack = None if down else bp.arrival_attack(whole(card), board)
    if attack is not None:
        out.append(
            Figure(
                ARRIVAL_ATTACK,
                attack.life,
                LIFE_POINTS,
                attack.status if attack.status in RANK else None,
                (f"haste: {attack.reason}",) if attack.reason else (),
            )
        )
    slyly = None if down or attack else bp.sneaked_attack(whole(card), board)
    if slyly is not None:
        status = slyly.status if slyly.status in RANK else None
        said = slyly.reason or bp.SNEAKED
        out.append(Figure(ARRIVAL_ATTACK, slyly.life, LIFE_POINTS, status, (said,)))
    behind = _back_attack(card, board)
    if behind is not None:
        out.append(
            Figure(
                "turned over: arrival attack (one opponent)",
                behind.life,
                LIFE_POINTS,
                qp.QUICK,
            )
        )
    waking = an.asked(card, board)
    if waking:
        out.append(
            Figure(
                "waking's mana",
                -waking,
                MANA_WITH_A_USE,
                qp.QUICK,
                (TURNING_INFO, *an.paid_said(card, board)),
            )
        )
    again = an.paid_again(card, board)
    if again:
        out.append(
            Figure("cast again, its mana", -again, MANA_WITH_A_USE, qp.QUICK, (AGAIN,))
        )
    turning = bf.asked(card, board)
    paid = bf.paid_said(card, bf.turning(whole(card)), board)
    if turning.mana:
        out.append(
            Figure(
                "turning's mana",
                -turning.mana,
                MANA_WITH_A_USE,
                qp.QUICK,
                (TURNING_INFO, *paid),
            )
        )
    if turning.life:
        out.append(
            Figure(
                "turning's life", -turning.life, LIFE_POINTS, qp.QUICK, (TURNING_INFO,)
            )
        )
    return tuple(out)


#: What the mana of a creature cast again each turn it attacks is.
AGAIN = "INFO: its mana value each later turn it attacks, never added to the points"

#: A card-family row's status where its number leaves the card unsized.
_UNREAD = "unread"


def _ambush(card: dict, board: Board) -> dict | None:
    """The flash ambush (``ambush_impact.ambush``, the owner's decision 66): a
    printed flash is a keyword row of its face, so the card row carries the number
    as ``ambush`` (the face printing it, the value the row reads: the largest event
    part, never a sum; the status: stated, or ``unread`` with the word where M-F's
    population leaves it out); ``None`` for a card printing no flash."""
    got = am.ambush(card, board)
    if not got.face:
        return None
    return {
        "face": got.face,
        "value": got.cover,
        "status": got.status or _UNREAD,
        "word": got.word,
    }


def _ambush_read(
    card: dict, board: Board, _deck: Sequence[dict] | None
) -> tuple[Figure, ...]:
    """The ambush's three events per seen copy, each in its own unit and never
    added (opposing creatures killed, your creatures kept, life points you keep);
    a part read as 0 carries its word, and an unsized card's word is on its first
    part alone (the readout lists the words of every part at 0)."""
    got = am.ambush(card, board)
    if not got.face:
        return ()
    parts = (
        (
            "theirs, killed by an ambush",
            got.kills,
            CREATURES_REMOVED,
            got.word or am.COUNTED_KILL,
        ),
        ("yours, kept by an ambush", got.kept, CREATURES_KEPT, am.KEPT_IN_ERROR),
        ("yours, life kept by an ambush", got.life, LIFE_POINTS, am.OWN_LIFE_LINK),
    )
    return tuple(
        Figure(
            part,
            value,
            unit,
            (got.status or None) if value else None,
            tuple(w for w in (*got.words, got.word) if w and w == word),
        )
        for part, value, unit, word in parts
    )


#: The second cast's family (the owner's decision 83): the card row's key, the
#: readout's label and the head of each of its parts.
SECOND_CAST = "second cast"
#: The families that read the tokens a card makes: a copy makes none of its own.
_OF_THE_TOKENS = frozenset({"token body"})
#: The word of a second cast whose card's spell no family's number reads.
NOTHING_AGAIN = "no family's number reads the card"
#: The row of a warped cast's one turn (``data/quick_pass.json``).
WARPED = "SC.warp.h5"
_INFO = "INFO:"


def _info(fig: Figure) -> bool:
    """Whether ``fig`` is information beside a number, never one (its word)."""
    return any(w.startswith(_INFO) for w in fig.words)


def _from_the_yard(card: dict) -> dict:
    """``card`` as its second cast finds it: where its text asks whether it was cast
    from a graveyard, the card with that condition met (``FROM_THE_YARD``)."""
    oid = str(card.get("oracle_id") or "")
    if split_id(oid)[1] or not any(map(asks_the_yard, phase_records_for(oid))):
        return card
    return {**card, "oracle_id": way_id(oid, FROM_THE_YARD)}


def _waits_on_your_turn(card: dict) -> bool:
    """Whether a line of ``card`` waits for an event of the one turn a warped cast is
    there: a land of yours entering, or a step of your turn not yet passed."""
    for tree in trees_for(dict(card)):
        for unit in tree.units:
            facts = event_facts(tree, unit)
            step = facts.get("step")
            if facts.get("landfall") or (
                step
                and step not in im.PASSED_STEPS
                and facts.get("turns") != "opponents"
            ):
                return True
    return False


def _second_cast_read(
    card: dict, board: Board, deck: Sequence[dict] | None
) -> tuple[Figure, ...]:
    """A card cast a SECOND time from a graveyard or exile (the owner's decision
    83, QUICK PASS): every family's figures for the card read again on the board of
    its second cast (``impact.cast_again``: at the second cast's mana value, from
    the turn after the first, the first cast's chance inside), its printed body's
    presence among them (a second stay), each figure in its own family's unit and
    part, never added to the first cast's or to another unit; a figure not 0 is
    QUICK (an INFO part keeps its own status), its part named by its family's
    label (two families can name a part alike: "yours"). One figure at 0 with the
    word where the second cast is read as nothing (``cast_turn.SECOND_CAST_WORDS``,
    ``NO_COST``) or no family's number reads the card."""
    got = ct.second_cast(card, im.printed_value(card))
    if got is None:
        return _copy_read(card, board, deck)
    head = f"{SECOND_CAST} ({got.kind})"
    if got.cost is None:
        return (Figure(head, 0, "", None, (got.word,)),)
    own = own_counts.of(card) if board.own_counts else None
    again = own_counts.once(card, im.cast_again(board, got.cost, got.kind, own))
    how_often = () if own and own.again else ct.again_words(got.kind, board)
    if got.kind == ct.WARP:
        # one full stay in all, the card's own: this cast's is its one turn
        again = replace(again, face=im.OneTurn(turn=qp.factor(qp.row(WARPED))))
    card = _from_the_yard(card)
    if bf.counted(whole(card)) is not None:
        card = fc.front_alone(card)
    reads = [(f.name, f.label or f.name, f.read) for f in FAMILIES if f.read]
    if card.get(PART) is None:
        # its body comes with the card, not with one option of a choice it prints
        body = next(c for c in CARD_FAMILIES if c.read is _presence_read)
        reads.append((body.name, body.label, _presence_read))

    def figures(on: Board) -> tuple[Figure, ...]:
        return tuple(
            replace(
                fig,
                part=f"{head}: {label}: {fig.part}",
                status=fig.status if _info(fig) else QUICK,
                words=(*fig.words, *how_often),
            )
            for name, label, read in reads
            # an opened line gives no number at the second cast either
            for fig in read(as_read(card, name, SECOND_CAST), on, deck)
            if fig.value
        )

    out = figures(again)
    if any(not _info(f) for f in out):
        return out
    idle = (
        got.kind == ct.WARP
        and bp.card_body(card).creature
        and not _waits_on_your_turn(card)
    )
    none = ct.WARPED_NOTHING if idle else NOTHING_AGAIN
    held = again.read_before and not idle
    if held and any(
        not _info(f) for f in figures(replace(again, read_before=frozenset()))
    ):
        none = ct.IN_ITS_OWN_COUNT
    return (*out, Figure(head, 0, "", None, (none,)))


def _copy_read(
    card: dict, board: Board, deck: Sequence[dict] | None
) -> tuple[Figure, ...]:
    """The lines a token copy of the card itself has again (``copy_again.lines``): every
    family's figures for each line alone, at the copies a cast makes, QUICK, each in its
    own family's unit and part, never added to the card's own."""
    figures: dict[tuple[str, str], Figure] = {}
    for alone, way, share in copy_again.lines(card, board):
        # its own counts hold the copies' uses too
        on = own_counts.once(card, way)
        for fam in FAMILIES:
            if fam.read is None or fam.name in _OF_THE_TOKENS:
                continue
            for fig in fam.read(alone, on, deck):
                if not fig.value or _info(fig):
                    continue
                part = f"{copy_again.HEAD}: {fam.label or fam.name}: {fig.part}"
                old = figures.get((part, fig.unit))
                value = fig.value * share + (old.value if old else 0)
                figures[part, fig.unit] = replace(
                    fig, part=part, value=value, status=QUICK
                )
    return tuple(figures.values())


def _second_cast(card: dict, board: Board) -> dict | None:
    """The second cast's row (:func:`_second_cast_read`): the face printing the
    keyword, the keyword, the value the row reads (the largest figure not INFO,
    never a sum), the status (QUICK, or ``unread`` with the word); ``None`` for a
    card with no second cast."""
    got = ct.second_cast(card, im.printed_value(card))
    figs = [f for f in _second_cast_read(card, board, None) if not _info(f)]
    value = max((abs(f.value) for f in figs), default=0)
    if got is None:
        # a token copy of the card has its lines again: no keyword's row
        name = str(card.get("name") or "").partition(" // ")[0]
        row = {"face": name, "keyword": "", "value": value, "status": QUICK, "word": ""}
        return row if value else None
    word = next((w for f in figs if not f.value for w in f.words), "")
    return {
        "face": got.face,
        "keyword": got.keyword,
        "value": value,
        "status": QUICK if value else _UNREAD,
        "word": "" if value else word,
    }


#: The family of the prices no effect's number holds (``prices``): what its figures are
#: called.
PRICES = "prices"
CREATURES_TAPPED = "yours: creatures tapped as a price"
COUNTERS_TAKEN = "yours: counters taken off as a price"
KEPT_BY_MANA = "what keeps it: mana"
LAND_EXILED = "yours: its land exiled as a price"
LIFE_FOR_A_CUT = "yours: life paid as a price"
#: Each kind of price's part and unit; a counter's is the rest.
_PRICED = {
    asked.TAPPED: (CREATURES_TAPPED, WIN_POINTS),
    asked.KEPT: (KEPT_BY_MANA, MANA_WITH_A_USE),
    asked.ITSELF: (LAND_EXILED, NONCREATURE_REMOVED),
    asked.LIFE: (LIFE_FOR_A_CUT, LIFE_POINTS),
}


def _prices_read(
    card: dict, board: Board, _deck: Sequence[dict] | None
) -> tuple[Figure, ...]:
    """What the card's lines ask that is no permanent, card or life given up, by kind,
    each below 0 and never netted against what the line brings (``prices.prices``)."""
    parts: dict[tuple[str, str], list[asked.Price]] = {}
    for one in asked.prices(card, board):
        if one.value:
            at = _PRICED.get(one.what, (COUNTERS_TAKEN, WIN_POINTS))
            parts.setdefault(at, []).append(one)
    return tuple(
        Figure(
            part,
            sum(one.value for one in ones),
            unit,
            QUICK,
            tuple(dict.fromkeys(one.word for one in ones)),
        )
        for (part, unit), ones in parts.items()
    )


def _prices(card: dict, board: Board) -> dict | None:
    """The prices' row: ``None`` for a card with no such price that has a figure. It
    covers no ability: a price is no effect."""
    figures = _prices_read(card, board, None)
    if not figures:
        return None
    return {"parts": {f.part: f.value for f in figures}, "status": QUICK}


#: The body's family.
BODY = "body"
CARD_FAMILIES: tuple[CardFamily, ...] = (
    CardFamily(
        BODY,
        row=_body,
        read=_presence_read,
        label="creature body",
        units=(WIN_POINTS, MANA_WITH_A_USE, LIFE_POINTS),
    ),
    CardFamily(
        "ambush",
        row=_ambush,
        read=_ambush_read,
        label="flash ambush",
        units=(CREATURES_REMOVED, CREATURES_KEPT, LIFE_POINTS),
    ),
    CardFamily(
        SECOND_CAST,
        row=_second_cast,
        read=_second_cast_read,
        label=SECOND_CAST,
        units=UNITS,
    ),
    CardFamily(
        PRICES,
        row=_prices,
        read=_prices_read,
        label=PRICES,
        units=(WIN_POINTS, MANA_WITH_A_USE, NONCREATURE_REMOVED, LIFE_POINTS),
    ),
)


# ── plan value: the payoff waits (ADR-0073) ───────────────────────────────────────
@dataclass(frozen=True)
class PlanFamily:
    """One wait family of plan value (ADR-0073's amendment "the payoff waits:
    casts"): the events it waits for, the card's waits, what a card supplies, the
    feeding rule, the number and how each of its inputs stands. Apart from
    :data:`FAMILIES`: a wait is no ability's number, so the coverage meter does not
    read it; the value readout does (``value_readout.deck_values``)."""

    name: str
    events: tuple[str, ...]
    #: the card's waits of the family
    waits: Callable[[dict], Sequence[Any]]
    #: what a card supplies to them (``None``: nothing)
    supplies: Callable[[dict], Any]
    #: can this supply set that wait off
    feeds: Callable[[Any, Any], bool]
    #: the card's plan value in a deck: (card, deck, board, commanders) -> Planned
    value: Callable[[dict, Sequence[dict], Board, Sequence[str]], pv.Planned]
    #: each input of the number and how it stands on limited (Brawl and Commander
    #: carry a measured input: the board's own arrival, limited's kind mix)
    inputs: tuple[tuple[str, str], ...]
    #: the words of a wait the number counts 0
    words: tuple[str, ...] = ()


PLAN_FAMILIES: tuple[PlanFamily, ...] = (
    PlanFamily(
        "casts",
        events=(wt.CAST,),
        waits=wt.card_wait_links,
        supplies=wt.card_cast_supply,
        feeds=wt.feeds_cast,
        value=lambda card, deck, board, commanders: pv.plan_value(
            card, deck, board, commanders=commanders, events=pv.CAST_EVENTS
        ),
        inputs=(
            ("the payoff's turns out (impact.turn_weights)", "measured"),
            ("a supplier's casts by turn (impact.cast_turns)", "measured"),
            ("seen copies (Board.cards_seen over the deck's size)", "pinned board"),
            ("the average deck's casts by kind (own_cast_rates.json)", "measured"),
            ("the payoff unit's own number (its family's)", "its family's status"),
            ("a firing's worth: the own number over the average firings", "stated"),
            (
                (
                    "an any wait's opponents' casts of the kind, its firing's worth "
                    "alone (own_cast_rates.json theirs/own, times the opponents)"
                ),
                "measured on limited; carried on Brawl and Commander",
            ),
            ("the payoff unit's parts by side (families.Family.parts)", "stated"),
            ("a commander out on curve, seen every game", "stated"),
        ),
        words=pv.WORDS,
    ),
    PlanFamily(
        "deaths",
        events=pv.DEATH_EVENTS,
        waits=wt.card_wait_links,
        supplies=deaths.card_leave_links,
        feeds=wt.feeds_death,
        value=lambda card, deck, board, commanders: pv.plan_value(
            card, deck, board, commanders=commanders, events=pv.DEATH_EVENTS
        ),
        inputs=(
            ("the payoff's turns out (impact.turn_weights)", "measured"),
            (
                "your creatures dying or leaving a round (Board.your_deaths)",
                (
                    "measured on limited (E25); E24's fit on the engine pilot "
                    "on Brawl and Commander"
                ),
            ),
            ("the average deck's sacrifices (Board.event_rate)", "stated"),
            (
                (
                    "the deaths anyway scaled by the deck's creature casts "
                    "(the average's denominator: limited's own_casts)"
                ),
                "stated; the denominator carried from limited",
            ),
            ("a supplier's deaths of yours (impact.impact, feeds_death)", "unrecorded"),
            ("seen copies (Board.cards_seen over the deck's size)", "pinned board"),
            ("the payoff unit's own number (its family's)", "its family's status"),
            ("a firing's worth: the own number over the average firings", "stated"),
            (
                (
                    "an any wait's opponents' creatures dying or leaving, its "
                    "firing's worth alone (Board.your_deaths read as any player's, "
                    "times the opponents)"
                ),
                "stated symmetry",
            ),
            ("the payoff unit's parts by side (families.Family.parts)", "stated"),
            ("a commander out on curve, seen every game", "stated"),
        ),
        words=pv.WORDS,
    ),
)


# ── the coverage rows ─────────────────────────────────────────────────────────────
def positions(counted: Sequence[Any], built: Sequence[Any]) -> list[int]:
    """Each counted link's position in the list it was counted from (``linkvals.py``'s
    reading: as itself, as an equal, or as equal but for ``branch``)."""
    out, j = [], 0
    for link in counted:
        while j < len(built) and not (
            built[j] is link
            or built[j] == link
            or (
                "branch" in {f.name for f in fields(built[j])}
                and replace(built[j], branch=link.branch) == link
            )
        ):
            j += 1
        if j == len(built):
            raise LookupError("a counted link not in the built list")
        out.append(j)
        j += 1
    return out


def _has_worth(
    fam: Family,
    card: dict,
    link: Any,  # noqa: ANN401 - a link of any family
    side: str | None,
    board: Board,
) -> bool:
    if fam.worth is not None:
        return fam.worth(card, link, side, board)
    if fam.parts is not None:
        return any(
            unit not in UNPRICED
            for _part, unit, _value in fam.parts(card, link, side, board)
        )
    return fam.units[0] not in UNPRICED


#: The tree has these answers kept: a tool that would keep them from outside leaves
#: it alone.
KEEPS_READS = True
_LINK_ROWS: dict = derived_memo()


def forget_rows() -> None:
    """Drop the link records kept, so the next :func:`link_rows` reads them anew: for
    a tool that watches the reading at work."""
    _LINK_ROWS.clear()


def link_rows(
    fam: Family, card: dict, board: Board = COVERAGE_BOARD, *, parts: bool = False
) -> list[tuple[Any, dict]]:
    """Every built link of ``fam`` with its record (no unit yet), on ``board``;
    with ``parts``, a sized link's record holds its ``parts`` (:attr:`Family.parts`:
    plan value's reading; the coverage rows a dump writes hold none).

    Kept while the card is in hand, for this family, board object, ``parts`` and the
    cards whose class test is running (:data:`_READING`: the records read inside it
    leave their family silenced) (``card_reads.kept_in_hand``); the records are the
    caller's own."""
    # the card as the family reads it: the opened lines taken out of it
    read = as_read(card, fam.name).get("oracle_id")
    held = kept_in_hand(
        _LINK_ROWS,
        card,
        (id(fam), id(board), parts, read, frozenset(_READING)),
        (fam, board),
        lambda: _link_rows(fam, card, board, parts=parts),
    )
    return [(link, _own_record(row)) for link, row in held]


def _own_record(row: dict) -> dict:
    """A copy of a kept record: its callers mark and change what they are given,
    ``learned``'s own lists too (:func:`_graveyard_exiles` writes into them)."""
    out = {
        key: value.copy() if isinstance(value, dict | list) else value
        for key, value in row.items()
    }
    if "learned" in out:
        out["learned"] = [list(part) for part in out["learned"]]
    return out


def _held_to_once(link: Any, card: dict, board: Board) -> str:  # noqa: ANN401
    """The first word that holds ``link`` to one use where its number reads it: a
    condition a file counts by turn is none (``gates.on``, ``gates.settled``)."""
    words = getattr(link, "unpriced", ()) or ()
    if legacy.A_CONDITION in words and hasattr(link, "waits_for"):
        words = gates.on(link, card).unpriced
    elif legacy.A_CONDITION in words and hasattr(link, "held_share"):
        words = gates.settled(link, card, board).unpriced
    return next(iter(words), "")


def _link_rows(
    fam: Family, card: dict, board: Board, *, parts: bool
) -> list[tuple[Any, dict]]:
    out = []
    card = as_read(card, fam.name)
    for side in fam.sides:
        built = list(fam.built(card, side))
        counted = {}
        if fam.counted is not None:
            got = list(fam.counted(card, side))
            # a family that counts every link, each read again (the life number's
            # ``counted_links``: a link held at once a round), keeps the built order
            where = range(len(got)) if len(got) == len(built) else positions(got, built)
            counted = dict(zip(where, got, strict=True))
        for i, link in enumerate(built):
            row = {
                "family": fam.name,
                "side": side,
                "verb": str(getattr(link, "verb", "") or ""),
                "role": fam.role(link),
                "value": None,
                "state": "no number",
                "why": "",
                "once": _held_to_once(link, card, board),
                "input": "",
            }
            if back := getattr(link, "back", ""):
                row["back"] = back  # a removal its card's leaving ends
            if fam.value is None and fam.why is not None:
                # a family with facts and no number: its word by kind (the boosts')
                row["why"] = fam.why(card, link, board)
            if fam.value is not None:
                if i not in counted:
                    word = fam.left(card, link, side) if fam.left else NOT_COUNTED
                    row.update(state="unsized", why=word)
                else:
                    noted: list[str] = []
                    value = fam.value(card, counted[i], side, board, noted.append)
                    own = (
                        fam.why(card, counted[i], board) if fam.why is not None else ""
                    )
                    if not value and own_counts.was_read_before(
                        card, counted[i], board
                    ):
                        own = ct.IN_ITS_OWN_COUNT
                    if not value and own_counts.in_the_printed_line(card, link, board):
                        own = own_counts.IN_THE_PRINTED_LINE
                    row["value"] = value
                    if value:
                        row["state"] = "sized"
                        row["worth"] = _has_worth(fam, card, counted[i], side, board)
                        if not row["worth"]:
                            row["learned"] = _learned_parts(
                                fam, card, counted[i], side, board, value
                            )
                            if option := getattr(link, "option", None):
                                row["option"] = option
                        if parts:
                            row["parts"] = (
                                fam.parts(card, counted[i], side, board)
                                if fam.parts is not None
                                else ((side or "", fam.units[0], value),)
                            )
                        if fam.note is not None:
                            row["inputs"] = fam.note(card, counted[i], board)
                    else:
                        # what an effect's price reads nothing for goes first
                        asked = at_once.unread(link, board)
                        if row["role"] == "cost" or not asked:
                            asked = own or _unpaid(link) or "0"
                        row.update(state="unsized", why=asked)
                    if fam.status is not None and noted:
                        got_status = [fam.status(n, counted[i], board) for n in noted]
                        row["input"] = max(
                            got_status, key=lambda s: RANK.get(s, 0), default=""
                        )
                        row["input"] = on_its_turn(row["input"], board)
                    if value and _one_event(card, link):
                        row["input"], row["once"] = QUICK, energy.ONE_EVENT
                    elif value and at_once.own_made(link):
                        row["input"], row["once"] = QUICK, at_once.OWN_MADE
                    elif value and at_once.narrower(link):
                        row["input"], row["once"] = QUICK, at_once.NARROWER_KIND
            row.update(dict.fromkeys(_shows(link, card), True))
            if getattr(link, "alongside", False):
                row["alongside"] = True
            if _second_effect(link, card):
                row["rider"] = True
            if fam.folds is not None and (held := fam.folds(link)):
                row["folds"] = list(held)
            out.append((link, row))
    return out


def _second_effect(link: object, card: dict) -> bool:
    """Whether ``link`` reads a second one-turn effect under a condition of its own,
    beside one with none: a pump's or a keyword's by the boost family, a shrink's by the
    removal family, whose number it is."""
    if isinstance(link, BoostLink):
        if (link.power or 0) < 0 or (link.toughness or 0) < 0:
            return False
        return tr.one_turn(link) and tr.rider(link, card)
    return (
        isinstance(link, DeathLink)
        and link.verb in ("Pump", "PumpAll")
        and link.conditional
    )


#: A figure of a back face, and the part it names.
TURNED_PART = fc.TURNED_PART


def _faces(card: dict, board: Board) -> tuple[fc.FaceRead, ...]:
    """The reads ``card``'s lines are taken a face at a time (``faces.reads``), or a
    casting at a time, which add as halves do (``face_down.line_reads``); ``()`` for a
    card read whole."""
    return fc.reads(card, board) or tuple(
        fc.FaceRead(part, on, str(part["name"]), back=False, half=True)
        for part, on in fd.line_reads(card, board)
    )


def rows_by_face(
    fam: Family, card: dict, board: Board = COVERAGE_BOARD, *, parts: bool = False
) -> list[tuple[Any, dict]]:
    """:func:`link_rows`, a card that turns over read a face at a time by the counted
    turning (``faces.reads``): a value that differs from the card's read whole rests on
    the counted share, QUICK."""
    faces = _faces(card, board)
    if not faces:
        return link_rows(fam, card, board, parts=parts)
    plain = {
        (row["side"], row["verb"], row["value"])
        for _link, row in link_rows(fam, card, board)
    }
    out = []
    # in the order of the card's own trees, as a reader that counts them expects
    place = {t.name: -i for i, t in enumerate(reversed(trees_for(dict(card))))}
    for face in sorted(faces, key=lambda f: place.get(f.name, 0)):
        for link, row in link_rows(fam, face.card, face.board, parts=parts):
            same = (row["side"], row["verb"], row["value"]) in plain
            # each half of a card cast as either has a counted arrival of its own
            if row["value"] and not face.half and (face.back or not same):
                row["input"] = QUICK
            out.append((link, row))
    return out


def read_by_face(
    fam: Family, card: dict, board: Board, deck: Sequence[dict] | None
) -> tuple[Figure, ...]:
    """``fam.read``, a card that turns over read a face at a time (``faces.reads``):
    the back's parts named apart, never added to the front's; a figure that differs
    from the card's read whole is QUICK (an INFO part keeps its status)."""
    card = as_read(card, fam.name)
    faces = _faces(card, board)
    if fam.read is None:
        return ()
    whole = fam.read(card, board, deck)
    if any(_one_event(card, lk) for side in fam.sides for lk in fam.built(card, side)):
        whole = tuple(
            replace(fig, status=QUICK) if fig.value and not _info(fig) else fig
            for fig in whole
        )
    if not faces:
        return whole
    if faces[0].half:
        return _of_halves(fam, faces, deck)
    out: list[Figure] = []
    for face in faces:
        for fig in fam.read(face.card, face.board, deck):
            if face.back and not fig.value:
                continue
            same = not face.back and fig in whole
            part = f"{face.part}: {fig.part}" if face.back else fig.part
            status = fig.status if same or _info(fig) or not fig.value else QUICK
            words = (*fig.words, face.word) if face.word else fig.words
            out.append(replace(fig, part=part, status=status, words=words))
    return tuple(out)


def _of_halves(
    fam: Family, faces: Sequence[fc.FaceRead], deck: Sequence[dict] | None
) -> tuple[Figure, ...]:
    """The figures of a card with an Adventure or an Omen (``FaceRead.half``), a part of
    both halves one figure: their sum, each counted over the same copies seen. Of a
    split card's two halves the larger, as either is cast (``FaceRead.either``)."""
    out: dict[tuple, Figure] = {}
    for face in faces:
        for fig in cast("Read", fam.read)(face.card, face.board, deck):
            key = (fig.part, fig.unit)
            held = out.get(key)
            larger = face.either and abs(fig.value or 0) > abs((held or fig).value or 0)
            if held is None or not held.value or larger:
                out[key] = fig
            elif fig.value and not face.either:
                both = (held.status, fig.status)
                status = (
                    None
                    if None in both
                    else (worst_status(map(str, both)) or held.status)
                )
                value = held.value + fig.value
                words = tuple(dict.fromkeys((*held.words, *fig.words)))
                out[key] = replace(held, value=value, status=status, words=words)
    return tuple(out.values())


def _one_event(card: dict, link: object) -> bool:
    """Whether a link's cost is energy one happening of an unrated event pays
    (``deaths.one_event_energy``), or asks all five colours (``five_colours``): its
    figures are the quick pass's."""
    if five_colours.counted(str(getattr(link, "use_kind", "")), COVERAGE_BOARD):
        return True
    return "energy" in getattr(link, "unpriced", ()) and any(
        deaths.one_event_energy(tree) for tree in trees_for(dict(card))
    )


def _unpaid(link: object) -> str:
    """The word of an ability whose energy its card's own text never pays
    (``supplies.Refill.never``), ``""`` for any other."""
    refill = getattr(link, "counter_uses", None)
    return energy.NOT_GIVEN if isinstance(refill, Refill) and refill.never else ""


def _learned_parts(
    fam: Family, card: dict, link: object, side: str | None, board: Board, value: float
) -> list[list]:
    """A link with no worth, as ``[learned name, unit, amount]`` a part: each side
    and each unit apart, never added."""
    parts = (
        fam.parts(card, link, side, board)
        if fam.parts is not None
        else ((side or "", fam.units[0], value),)
    )
    verb = str(getattr(link, "verb", "") or "")
    return [
        [
            fam.learned(link, part) if fam.learned is not None else fam.name,
            f"{fam.name}:{verb}:{unit}",
            amount,
        ]
        for part, unit, amount in parts
    ]


def mode_name(m: object) -> str:
    if m is None:
        return ""
    if isinstance(m, str):
        return m
    key = getattr(m, "key", None)
    if key:
        return str(key)
    return str(tag_of(m) or type(m).__name__)


#: The keywords a granted casting keyword gives an extra effect with (G476)
_EXTRA_GRANTS = frozenset({"Cascade", "Storm", "Casualty"})


def _on_the_enchanted(node: object) -> bool:
    """A static on the creature its Aura is put on."""
    held = getattr(getattr(node, "affected", None), "properties", None) or ()
    return any(tag_of(p) == "EnchantedBy" for p in held)


def _exiled_instead(node: object, effect: object) -> bool:
    """The card's own body is exiled instead of going to a graveyard (CR 614.6). An
    exile that puts counters on it sets up a later return and is another shape."""
    return (
        tag_of(getattr(node, "valid_card", None)) == "SelfRef"
        and getattr(node, "destination_zone", None) == "Graveyard"
        and tag_of(effect) == "ChangeZone"
        and str(getattr(effect, "destination", "")) == "Exile"
        and getattr(effect, "enter_with_counters", MISSING) in (None, MISSING, [], ())
    )


#: Keywords whose cost a static changes for another card's ability (CR 702.6a,
#: 702.122a).
_ABILITY_KEYWORDS = frozenset({"Equip", "Crew"})


def _handed_keyword(node: object) -> str:
    """What a static that hands out one keyword or equip ability hands it to, where
    that is no creature: ``graveyard`` or ``hand``, your cards there given another way
    to be cast (flashback, sneak, retrace, escape; miracle, warp), ``dredge``;
    ``abilities``, another price for your equips or crews; ``vehicles``, a combat
    keyword on your Vehicles, which are no creatures until crewed (CR 301.7a);
    ``land``, the land type; ``crews``, the rule that your creatures crew or station
    by another number (CR 702.122a, 702.184a); ``freed``, the untap an Aura hands the
    creature it locks (the lock reads it: ``lock_impact._freed``)."""
    changes = list_field(node, "modifications")
    if [getattr(c, "core_type", None) for c in changes] == ["Land"]:
        return "land"  # "it's a land in addition to its other types": no mana of it
    modes = [getattr(getattr(c, "mode", None), "key", None) for c in changes]
    if modes == ["CrewContribution"]:
        return "crews"
    if len(changes) != 1 or tag_of(changes[0]) not in ("AddKeyword", "GrantAbility"):
        return ""
    if lki.freed_for(node):
        return "freed"
    keyword = getattr(changes[0], "keyword", None)
    name = str(getattr(keyword, "key", keyword or ""))
    made = getattr(getattr(changes[0], "definition", None), "ability_tag", None)
    if name in _ABILITY_KEYWORDS or tag_of(made) in _ABILITY_KEYWORDS:
        return "abilities"
    affected = getattr(node, "affected", None)
    arms = list_field(affected, "filters") or [affected]
    if tag_of(changes[0]) != "AddKeyword" or not all(
        getattr(arm, "controller", None) == "You" for arm in arms
    ):
        return ""
    zones = {
        str(getattr(p, "zone", ""))
        for arm in arms
        for p in list_field(arm, "properties")
        if tag_of(p) == "InZone"
    }
    if zones == {"Graveyard"}:
        return "dredge" if name == "Dredge" else "graveyard"
    if zones == {"Hand"}:
        return "hand"
    kinds = [
        str(getattr(t, "inner", ""))
        for arm in arms
        for t in list_field(arm, "type_filters")
        if getattr(t, "key", None) == "Subtype"
    ]
    return "vehicles" if kinds == ["Vehicle"] and not zones else ""


def _cant_transform(node: object) -> bool:
    """Whether a static says the card itself can't transform. Only a double-faced
    permanent can (CR 701.27a), so on a card of one face it is about other creatures
    ("Non-Human Werewolves you control can't transform"), whom the tree leaves out."""
    return (
        str(getattr(getattr(node, "mode", None), "inner", "")) == "CantTransform"
        and tag_of(getattr(node, "affected", None)) == "SelfRef"
    )


def _static_variant(node: object, origin: str, *, two_faced: bool = False) -> str:
    """Whom a static or a replacement binds, where its class name says it wrong
    (``learned_lines.json``' ``<kind>/<variant>``), else ``""``."""
    mode = getattr(node, "mode", None)
    key = getattr(mode, "key", None)
    if mode == "BlockRestriction" or key == "BlockRestriction":
        own = tag_of(getattr(node, "affected", None)) == "SelfRef"
        if own:
            return "self"
        # an Aura's "otherwise ... can't block Detectives", on a creature of theirs
        on_host = names_attached_object(getattr(node, "affected", None))
        other = on_the_other(getattr(node, "condition", None))
        return "host" if on_host and other else ""
    inner = getattr(getattr(mode, "inner", None), "inner", None)
    if key == "CantBeCast":
        return "yours" if str(inner) == "Controller" else ""
    if key == "GraveyardCastPermission":
        # "using its warp ability": the keyword the card is cast by, and by no other
        permits = getattr(mode, "inner", None)
        keyword = getattr(permits, "required_cast_keyword", MISSING)
        return "" if keyword in (None, MISSING) else str(keyword)
    if key == "PerTurnCastLimit":
        who = str(getattr(getattr(mode, "inner", None), "who", ""))
        return "yours" if who == "Controller" else ""
    if mode == "CantGainLife":
        # "You can't gain life" binds you (Platinum Emperion): a drawback
        bound = getattr(getattr(node, "affected", None), "controller", None)
        return "yours" if bound == "You" else ""
    if key == "Other" and _on_the_enchanted(node):
        return str(getattr(mode, "inner", ""))
    if key == "Other" and not two_faced and _cant_transform(node):
        return "CantTransform/others"
    if mode == "Continuous" and origin == "static":
        return am.ITS_OWN if am.gives_itself_flash(node) else _handed_keyword(node)
    if origin == "replacement":
        effect = getattr(getattr(node, "execute", None), "effect", None)
        state = (
            settap_state(cast("Any", effect))
            if tag_of(effect) == "SetTapState"
            else None
        )
        if state == "Untap":
            return "untapped"
        if state == "Tap" and tag_of(getattr(effect, "target", None)) == "SelfRef":
            return ac.TAPPED
        if _exiled_instead(node, effect):
            return ac.EXILED
    if key == "CastWithKeyword":
        word = str(getattr(inner, "key", inner))
        if word == "Flash":
            return "flash"
        return "extra" if word in _EXTRA_GRANTS else ""
    if mode == "MustAttack":
        aff = getattr(node, "affected", None)
        held = {tag_of(p) for p in getattr(aff, "properties", None) or ()}
        yours = getattr(aff, "controller", None) == "You"
        return "yours" if yours or held & {"EnchantedBy", "EquippedBy"} else ""
    if origin == "replacement" and replaces_what_a_player_gets(cast("Any", node)):
        return ac.YOU_GET
    if origin == "replacement" and getattr(node, "event", None) == "DamageDone":
        # no source named and dealt to you or unfiltered: damage you take
        # raised damage only: a prevention is no modification
        if getattr(node, "damage_modification", MISSING) in (None, MISSING):
            return ""
        if tag_of(getattr(node, "damage_source_filter", None)) not in (None, ""):
            return ""
        target = getattr(node, "damage_target_filter", None)
        if target in (None, MISSING):
            # dealt to the card itself: a drawback; else the tree leaves out who
            # deals and who takes it, and no side is guessed
            itself = tag_of(getattr(node, "valid_card", None)) == "SelfRef"
            return "yours" if itself else "unread"
        player = getattr(getattr(target, "inner", None), "inner", None)
        return "yours" if tag_of(player) == "Controller" else ""
    return ""


def _binds_you_too(node: object) -> bool:
    """Whether a static's ban on spells, abilities or life gained is every player's
    ("Each player can't cast more than one spell each turn": Rule of Law), so that half
    of it is yours. A ban on a card you name or on what an Aura is on is meant for
    theirs."""
    mode = getattr(node, "mode", None)
    affected = getattr(node, "affected", None)
    if mode == "CantGainLife":  # "players can't gain life"
        return _of_any_player(affected)
    said = getattr(mode, "inner", None)
    if str(getattr(said, "who", "")) != "AllPlayers":
        return False
    if getattr(mode, "key", None) == "CantBeActivated":
        whole = affected in (None, MISSING)
        return whole and _of_any_player(getattr(said, "source_filter", None))
    return getattr(mode, "key", None) == "PerTurnCastLimit"


def _of_any_player(filt: object) -> bool:
    """Whether a filter names a kind of thing or player with no word on whose."""
    if tag_of(filt) == "Or":
        return all(_of_any_player(arm) for arm in cast("Any", filt).filters)
    whose = getattr(filt, "controller", None)
    return tag_of(filt) == "Typed" and whose in (None, MISSING)


def _animates(unit: AbilityUnit) -> bool:
    """An instruction of the unit makes what it returns a creature."""
    return any(
        tag_of(n) == "AddType" and str(getattr(n, "core_type", "")) == "Creature"
        for n in unit.iter_typed()
    )


def _back_turned(unit: AbilityUnit) -> bool:
    """Whether a unit's one effect returns its own card to the battlefield with its
    other face up."""
    return [
        (tag_of(getattr(c.node, "target", None)), getattr(c.node, "destination", None))
        for c in unit.effects
        if bf.comes_in_transformed(c.node)
    ] == [("SelfRef", "Battlefield")] and len(unit.effects) == 1


def _turns_itself(unit: AbilityUnit) -> bool:
    """No transform the unit types names other objects (``ParentTarget`` is the
    card itself on its own trigger: "you may transform it")."""
    return all(
        tag_of(getattr(c.node, "target", None)) in (None, "", "SelfRef", "ParentTarget")
        for c in unit.effects
        if tag_of(c.node) == "Transform"
    )


def _open_shape(tree: ConceptTree, unit: AbilityUnit) -> str:
    """The word of a line whose typed shape says it is read wrongly, else ``""``: one
    at its Nth counter is read where the card's own lines count it (``nth_event``)."""
    if waits_for_a_nth_counter(unit) and nth_event.counter_line(tree) is None:
        return WAITS_NTH
    if any(tag_of(n) == "CastCopyOfCard" for n in unit.iter_typed()):
        # read where the card copied is one of your graveyard's (``draws``)
        here = f"{tree.name}|{tree.units.index(unit)}"
        read = (lk for lk in draw_links(tree) if lk.unit == here)
        copied = any(lk.verb == "CastCopyOfCard" for lk in read)
        return "" if copied else ac.FREE_COPY
    return ""


def _open_faces(card: dict, faces: set[str]) -> list[list[str]]:
    """``[face, word]`` of each face phase has no record for that ``open_words``
    holds."""
    words = open_words()
    return [
        [str(face.get("name")), word]
        for face in card.get("card_faces") or ()
        if str(face.get("name") or "").lower() not in faces
        and (word := words.get(text_reading(str(face.get("oracle_text") or ""))))
    ]


def unit_row(
    tree: ConceptTree, ti: int, idx: int, unit: AbilityUnit, *, is_face: bool
) -> dict:
    node = unit.node
    desc = unit_text.phase_description(node)
    mark = CR_MARK.match(desc)
    aff = getattr(node, "affected", None)
    moves = []
    for c in unit.effects:
        if tag_of(c.node) == "ChangeZone":
            moves.append(
                [
                    str(getattr(c.node, "origin", None) or ""),
                    str(getattr(c.node, "destination", None) or ""),
                    str(tag_of(getattr(c.node, "target", None)) or ""),
                ]
            )
    emblem = [
        mode_name(getattr(d, "mode", None))
        for c in unit.effects
        if tag_of(c.node) == "CreateEmblem"
        for d in iter_static_defs(c.node, emblem=True)
    ] + [
        "<trigger>"
        for c in unit.effects
        if tag_of(c.node) == "CreateEmblem"
        for _t in getattr(c.node, "triggers", None) or ()
    ]
    return {
        "face": tree.name,
        "tree": ti,
        "unit": idx,
        "is_face": is_face,
        "origin": unit.origin,
        "kind": unit.kind or "",
        "event": unit.trigger_event or "",
        "mode": mode_name(getattr(node, "mode", None)),
        "repl_event": mode_name(getattr(node, "event", None))
        if unit.origin == "replacement"
        else "",
        "ability": deaths.ability_key(tree, idx, unit),
        "zone": str(getattr(node, "activation_zone", "") or ""),
        "open": _open_shape(tree, unit),
        "effects": [tag_of(c.node) or "" for c in unit.effects],
        "statics": [bo.change_name(c.node) for c in unit.statics],
        "costs": [tag_of(c.node) or "" for c in unit.costs],
        "energy": deaths.energy_given(unit),
        "deep": sorted({t for n in unit.iter_typed() if (t := tag_of(n))}),
        "typed": list(answers.typed(unit)),
        "handed": list(answers.handed(unit)),
        "token_kinds": list(token_learned.kinds(unit)),
        "mana_tokens": sorted(
            {
                name
                for c in unit.effects
                if tag_of(c.node) == "Token"
                and (name := str(getattr(c.node, "name", ""))) in MANA_TOKENS
            }
        ),
        "affected": str(tag_of(aff) or "") if aff is not None else "",
        "types": list(tree.card_types),
        "subtypes": list(tree.card_subtypes),
        "counters": [
            str(getattr(c.node, "counter_type", "") or "")
            for c in unit.effects
            if tag_of(c.node) == "PutCounter"
        ],
        "moves": moves,
        "emblem": emblem,
        "cr": mark.group(1) if mark else "",
        "built": not desc,
        "parked": unit_text.parked_clauses(unit),
        "conditions": 0,
        "conditional": getattr(node, "condition", MISSING) not in (MISSING, None),
        "shield": unit.origin == "replacement"
        and replacement_shield_kind(node) is not None,
        "optional": bool(getattr(node, "optional", False)),
        "variant": _static_variant(
            node, unit.origin, two_faced=len(phase_face_names(tree.oracle_id)) > 1
        ),
        "yours_too": unit.origin == "static" and _binds_you_too(node),
        "animates": _animates(unit),
        "turns_itself": _turns_itself(unit),
        "back_turned": _back_turned(unit),
        "waits": [
            [w.event, w.whose]
            for w in (
                *deaths.unit_death_waits(tree, unit),
                *deaths.unit_leave_waits(tree, unit),
            )
        ],
        "links": [],
        "_desc": desc,
    }


def _mana_units(
    rows_by_key: dict[str, dict], units: list[dict], link: ManaLink, row: dict
) -> str:
    """A mana link names no unit, only its ability key, which several units of a face
    share (every {T} ability keys ``tap``): the key's units, those typing the link's
    verb first, taken in order as their links come (``mana._tree_links`` builds them
    unit by unit)."""
    ability = str(link.ability or "")
    kw = _kw_key(ability)
    if kw:
        return kw
    face, _, key = ability.partition("|")
    key = key.removeprefix("alt:")
    mine = [u for u in units if u["ability"] == f"{face}|{key}"]
    if not mine:
        return ""
    verb = "Token" if link.kind == "token" else row["verb"]
    # the unit that DOES it, before one that only names it (a cost's "Mana")
    typed = (
        [u for u in mine if row["verb"] in u.get("mana_tokens", ())]
        or [u for u in mine if verb and verb in u["effects"]]
        or [u for u in mine if row["verb"] and row["verb"] in u["deep"]]
        or mine
    )
    seen = rows_by_key.setdefault(f"{ability}/{row['verb']}", {"n": -1})
    seen["n"] += 1
    u = typed[min(seen["n"], len(typed) - 1)]
    return f"{u['face']}|{u['unit']}"


#: The word of a mana row placed on the replacement that has the card itself enter
#: tapped (CR 614.1d: "This artifact enters tapped", Worn Powerstone): the mana number
#: holds the card's activated mana abilities a turn for it (``mana_impact._wait``, from
#: ``ManaLink.enters_tapped``), so the replacement is read where that number reads it.
OWN_ENTRY_WAIT = (
    "its own tapped entry: the mana number waits its first activation a turn"
)


def _own_tapped_entries(tree: ConceptTree) -> list[int]:
    """The units of ``tree`` that have the card itself enter tapped whatever else holds
    (``reads.taps_itself_entering`` and no ``reads.entry_condition``: the replacements
    ``reads.enters_tapped_itself`` reads, unit by unit) and do nothing else: a unit that
    also puts counters on it ("enters tapped with five slumber counters", Arixmethes,
    Slumbering Isle) types more than the wait."""
    return [
        idx
        for idx, unit in enumerate(tree.units)
        if taps_itself_entering(unit)
        and entry_condition(unit) is None
        and all(tag_of(c.node) == "SetTapState" for c in unit.effects)
    ]


def _guarded(
    read: Callable[[dict, Board], dict | None],
    card: dict,
    board: Board,
    errors: dict[str, str],
    name: str,
) -> dict | None:
    try:
        return read(card, board)
    except Exception as exc:  # noqa: BLE001
        errors[name] = f"ERR {type(exc).__name__}: {str(exc)[:160]}"
        return None


def _body_slots(tree: ConceptTree) -> list[str]:
    """The unit of each body link of ``tree``, in the built order; a line read at its
    Nth counter (``faces.reads``) after the rest of its card."""
    slots = [
        f"{tree.name}|{idx}"
        for idx, unit in enumerate(tree.units)
        for _node in bl.token_makers(tree, unit)
    ]
    if (found := nth_event.counter_line(tree)) is not None:
        idx = found[0]
        late = bl.token_makers(tree, tree.units[idx], at_its_nth=True)
        slots += [f"{tree.name}|{idx}" for _node in late]
    return slots


def _both_ways(one: dict, other: dict) -> dict:
    """The record of a link both ways to cast a card hold: their figures added (they
    share out one cast), the worse status, one way's where the other's has none."""
    if not (one["value"] and other["value"]):
        return one if one["value"] or not other["value"] else other
    out = {**one, "value": one["value"] + other["value"]}
    out["input"] = max(one["input"], other["input"], key=lambda s: RANK.get(s, 0))
    if "worth" in one:
        out["worth"] = one["worth"] or other["worth"]
    # what either way's link counts inside its own figure (a stun counter only the
    # casts that pay put on)
    if folds := dict.fromkeys((*one.get("folds", ()), *other.get("folds", ()))):
        out["folds"] = list(folds)
    added: dict[tuple, float] = {}
    for name in ("learned", "parts"):
        added.clear()
        for a, b, c in (*one.get(name, ()), *other.get(name, ())):
            # ``learned``: (name, unit, amount); ``parts``: (part, unit, value)
            added[a, b] = added.get((a, b), 0) + c
        if added:
            out[name] = [[*key, amount] for key, amount in added.items()]
    return out


#: The word of a figure whose bigger way no number reads: the plain card's on the
#: casts that pay, never below the plain card.
FLOOR = (
    "stated: a floor, LOW: the casts that pay the extra cost read the plain card "
    "(the bigger way has no number)"
)


def floored(
    fam: Family, ways: Sequence[tuple[dict, Board]]
) -> tuple[tuple[tuple[dict, Board], ...], bool]:
    """``ways`` as ``fam`` reads them, and whether the floor stands: where no link of
    the paid way is sized and one is unsized that the plain way sizes, the casts that
    pay read the plain card."""
    if len(ways) == 1:
        return tuple(ways), False
    sized, unsized = [], []
    for card, board in ways:
        rows = link_rows(fam, card, board)
        for state, held in (("sized", sized), ("unsized", unsized)):
            held.append(
                {
                    (fam.unit(link), r["side"], r["verb"], r["role"])
                    for link, r in rows
                    if r["state"] == state
                }
            )
    (plain, plain_board), (_paid, paid_board) = ways
    if sized[1] or not sized[0] & unsized[1]:
        return tuple(ways), False
    return ((plain, plain_board), (plain, paid_board)), True


def rows_by_way(
    fam: Family, ways: Sequence[tuple[dict, Board]], *, parts: bool = False
) -> tuple[list[tuple[Any, dict]], list[str]]:
    """:func:`link_rows` over a card's ways to cast it (``ways.card_ways``), a link
    both ways hold read once with its figures added, and each link's unit."""
    held: dict[tuple, tuple[Any, dict]] = {}
    for card, board in floored(fam, ways)[0]:
        for mine, (link, row) in _keyed(fam, card, board, parts=parts).items():
            if mine in held:
                held[mine] = (held[mine][0], _both_ways(held[mine][1], row))
            else:
                held[mine] = (link, row)
    return list(held.values()), [key[0] for key in held]


def _keyed(
    fam: Family, card: dict, board: Board, *, parts: bool
) -> dict[tuple, tuple[Any, dict]]:
    """:func:`rows_by_face` by what tells a card's link rows apart, its unit first."""
    slots = [s for t in trees_for(dict(card)) for s in _body_slots(t)]
    seen: Counter[tuple] = Counter()
    out: dict[tuple, tuple[Any, dict]] = {}
    for i, (link, row) in enumerate(rows_by_face(fam, card, board, parts=parts)):
        unit = fam.unit(link)
        if fam.name == "body":
            unit = slots[i] if i < len(slots) else ""
        key = (unit, row["side"], row["verb"], row["role"])
        seen[key] += 1
        out[*key, seen[key]] = (link, row)
    return out


def _over_casts[K, V](
    card: dict,
    board: Board,
    read: Callable[[dict, Board], dict[K, V]],
    worth: Callable[[V], float],
) -> dict[K, list[V]]:
    """What ``read`` holds of a card with more ways than two (``ways.card_casts``), each
    of its keys on the ways that are best for it: their values add."""
    held: dict[tuple, dict[K, V]] = {}

    def got(way: dict, on: Board) -> dict[K, V]:
        share = getattr(on.arrival, "share", ())
        key = (way["oracle_id"], way["cmc"], share, on.read_before)
        if key not in held:
            held[key] = read(way, on)
        return held[key]

    keys: dict[K, V] = {}
    for one in card_casts(card):
        for key, value in got(*cast_on(card, board, one, one)).items():
            keys.setdefault(key, value)

    def figure(key: K) -> list[V]:
        def value(way: dict, on: Board) -> float:
            mine = got(way, on)
            return worth(mine[key]) if key in mine else 0.0

        ways = best_ways(card, board, value)
        return [got(*way)[key] for way in ways if key in got(*way)] or [keys[key]]

    return {key: figure(key) for key in keys}


def rows_of(
    fam: Family, card: dict, board: Board, *, parts: bool = False
) -> tuple[list[tuple[Any, dict]], list[str]]:
    """:func:`rows_by_way` of ``card``, each row on the ways that are best for it where
    the card has more than two."""
    if mana_arm(card) is not None and (given := given_ways(card, board)):
        # a line only the way that gives something up holds is read there
        # (``value_readout.way_readouts``); every other is the arm of mana's
        both: dict[tuple, tuple[Any, dict]] = {}
        for way, on in (*reversed(given.always), *given.never):
            both |= _keyed(fam, way, on, parts=parts)
        return list(both.values()), [key[0] for key in both]
    if not card_casts(card):
        return rows_by_way(fam, card_ways(card, board), parts=parts)
    rows = _over_casts(
        card,
        board,
        lambda way, on: _keyed(fam, way, on, parts=parts),
        lambda pair: pair[1]["value"] or 0.0,
    )
    out = []
    for (link, first), *rest in rows.values():
        row = first
        for _link, more in rest:
            row = _both_ways(row, more)
        out.append((link, row))
    return out, [key[0] for key in rows]


def _read_way(
    fam: Family | CardFamily, card: dict, board: Board, deck: Sequence[dict] | None
) -> tuple[Figure, ...]:
    """``fam``'s figures of one way to cast a card: a family's a face at a time
    (:func:`read_by_face`), a card family's of the card whole."""
    if isinstance(fam, Family):
        figures = read_by_face(fam, card, board, deck)
    else:
        figures = cast("Read", fam.read)(card, board, deck)
    own, way = split_id(str(card.get("oracle_id") or ""))
    # casualty's copy is in the paid way's figures already (``ways._two_ways``)
    price = other_payment({**card, "oracle_id": own}) if way == PAID else None
    if price is not None and price.copies:
        figures = tuple(f for f in figures if not f.part.startswith(_COPY))
    return figures


def _held_by_a_number(card: dict, units: list[dict]) -> list[dict]:
    """``units`` with nothing left to learn of what another number of the card holds:
    casualty's copy, in the paid way's own figures (``ways.other_payment``), and a
    craft's return as a creature, which is the turned body (``back_face``: its counted
    chance, the material it asks with it)."""
    price = other_payment(card)
    turned = bf.turning(card)
    held = {_COPY} if price is not None and price.copies else set()
    if turned is not None and turned.kind == bf.CRAFT:
        held.add("ChangeZone")
    for unit in units if held else ():
        crafts = "ExileMaterials" in unit["deep"]
        for link in unit["links"]:
            if link.get("verb") in held and (link["verb"] == _COPY or crafts):
                link |= {"worth": True, "learned": []}
    return units


#: phase's effect of a spell's copy.
_COPY = "CopySpell"
#: The unit of what a way gives up, by phase's cost type. A gift is none of yours
#: (:func:`gift_word`).
_GIVEN_UP = {
    "Sacrifice": "permanents of yours",
    "ReturnToHand": "lands returned to your hand",
}


#: The word of a price whose share of the card's own casts is counted
#: (``ways.given_up_at``).
GIVEN_COUNTED = "given up on the counted share of its own casts"
#: The words of what is given up in place of mana by a card nobody counted
#: (:func:`_casts_in_place_of_mana`), and of the creature an emerge takes, whose mana
#: value comes off the cost.
IN_PLACE_OF_MANA = (
    "stated: given up on the casts made before the lands for the mana were there, the "
    "mana paid on the rest (by the counted ones HIGH for an emerge, LOW for a "
    "choice of costs)"
)
#: The word of a price that takes mana off, on a card nobody counted.
FOR_ITS_CUT = "stated: as often as the counted cards whose payment takes mana off"
WORN_CREATURE = (
    "HIGH: the creature taken is an average one of its low mana value (stated), out "
    "for a while: worth less than a fresh one"
)


def price_unit(price: Price) -> str:
    """The unit of what ``price`` gives up, "" for nothing of yours."""
    return _GIVEN_UP.get(price.row.partition(":")[0], "")


def price_paid(card: dict, board: Board) -> Figure | None:
    """What ``card`` gives up where it gives whenever it can (``ways.given_ways``), once
    a cast that pays, under ``paid.PAID``. An arm of mana's card is read on that arm,
    so it pays nothing here. A permanent every cast returns to your hand
    (``ways.Must.returns``) is paid once a cast."""
    given = given_ways(card, board)
    must = must_pay(card) if given is None else None
    if must is not None and must.returns:
        casts = sum(_casts_of(card, way, on) for way, on in card_ways(card, board))
        return Figure(pa.PAID, casts, _GIVEN_UP[must.returns], QUICK)
    if given is None and (gone := _exiled_as_a_price(card, board)):
        return Figure(pa.PAID, gone, CREATURES_REMOVED)
    unit = "" if given is None else price_unit(given.price)
    if given is None or not unit:
        return None
    if mana_arm(card) is not None or given.price.beside:
        casts = _casts_in_place_of_mana(card, board)
        if casts is None:
            return None
        worn = () if emerge_price(card) is None else (WORN_CREATURE,)
        often = IN_PLACE_OF_MANA if given_up_at(card, board) is None else GIVEN_COUNTED
        said = (often, *worn)
        return Figure(pa.PAID, casts * given.price.count, unit, QUICK, said)
    _share, said = _beside_its_casts(card, given, board)
    paid = paid_casts(card, given) * given.price.count
    return Figure(pa.PAID, paid, unit, QUICK, said)


def _exiled_as_a_price(card: dict, board: Board) -> float:
    """How often a creature card is itself exiled off the battlefield for an ability of
    its own ("{1}{B}{G}, Exile this creature: ...", Nyx Weaver), by the logs' count of
    its uses, 0 where nobody counted them: no leave link says it (a sacrifice has one).
    A craft exiles its materials too, and its card comes back (CR 702.167a): none."""
    if im.stays_as(card) != "creature" or not board.own_counts:
        return 0.0
    gone = 0.0
    for tree in trees_for(dict(card)):
        for at, unit in enumerate(tree.units):
            leaves = iter_cost_leaves(getattr(unit.node, "cost", None))
            exiled = [leaf for leaf in leaves if tag_of(leaf) == "Exile"]
            itself = [
                leaf
                for leaf in exiled
                if tag_of(getattr(leaf, "filter", None)) == "SelfRef"
                and getattr(leaf, "zone", None) in (None, "Battlefield")
            ]
            counted = own_counts.use(card, f"{tree.name}|{at}")
            if itself and itself == exiled and counted is not None:
                gone += math.fsum(counted.uses)
    return gone


def _casts_in_place_of_mana(card: dict, board: Board) -> float | None:
    """The casts of ``card``, one that gives something up IN PLACE of mana ("sacrifice
    an artifact or creature or pay {4}", CR 118.8; emerge, CR 702.119a; a Flare, CR
    118.9), that did: the counted share of its own (``ways.given_up_at``: the mana spent
    tells), else those on turns its player has not the lands for the mana (stated: a
    Treasure or a Spawn may have paid, and a spare one is given with the lands there).
    ``None`` where its own casts are not read: it is cast there when a card of the whole
    mana is."""
    way, on = card_ways(card, board)[0]
    if not own_casts.are_read(on):
        return None
    counted = given_up_at(card, board)
    if counted is not None:
        return counted * _casts_of(card, way, on)
    return sum(
        n * on.reaches[turn] * (1 - lands_at_least(way["cmc"], on, turn))
        for turn, n in _cast_turns_of(card, way, on)
    )


def paid_casts(card: dict, given: Given) -> float:
    """The casts a seen copy makes on the way that pays, of a removal that pays for its
    size those the smaller one would not do for (:func:`_beside_its_casts`)."""
    share, _said = _beside_its_casts(card, given, given.paying()[1])
    # a copied spell's casts are doubled for its figures, not for its price
    return share * _casts_of(card, *given.paying()) / (1 + int(given.price.copies))


def _beside_its_casts(
    card: dict, given: Given, board: Board
) -> tuple[float, tuple[str, ...]]:
    """What the casts of the way that pays are still multiplied with for its price, and
    the word of how often that is. Where a board reads the cards' own counts the way
    itself is on the casts that paid (``ways._as_often_as_given``), so its price and
    what it buys stand at one share; elsewhere it is on all that could."""
    share, said = asked_for_its_size(given, board)
    if not board.own_counts:
        return share, said
    if given_up_at(card, board) is not None:
        said = (GIVEN_COUNTED,)
    elif given.price.cut:
        said = (FOR_ITS_CUT,)
    return 1.0, said


def _casts_of(card: dict, way: dict, on: Board) -> float:
    """The casts a seen copy makes of ``card`` on one ``way`` to cast it."""
    return sum(n * on.reaches[turn] for turn, n in _cast_turns_of(card, way, on))


def _cast_turns_of(card: dict, way: dict, on: Board) -> Iterable[tuple[int, float]]:
    cls = im.arrival_class(im.stays_as(card))
    return on.arrival.turns(way["cmc"], on.reaches, cls)


def gift_word(card: dict) -> str:
    """The word of the gift ``card`` may promise (CR 702.174a), "" for none: what the
    opponent gets is a learned drawback, no family's figure."""
    oid = split_id(str(card.get("oracle_id") or ""))[0]
    front = next(iter(phase_records_for(oid)), {})
    if (gift := gift_price(oid, front)) is None:
        return ""
    often = "every cast" if gift.taken == 1 else f"{gift.taken:.3f} of the casts"
    return f"theirs: a gift ({gift_kind(front)}) on {often}, a learned drawback"


def _figured(card: dict, board: Board, links: Sequence[dict]) -> list[str]:
    """The carriers of the closed list that ``card``'s figures show on ``board``
    (``answers.FIGURED``), asked only where a link's word names one: the price given
    up (by either face of the card), the cards given up, and the second cast's own
    figure of the link's family."""
    words = answers.closed_words()
    asked: dict[str, set[str]] = {}
    for link in links:
        if (carrier := words.get(link["why"])) in answers.FIGURED:
            asked.setdefault(carrier, set()).add(link["family"])
    named = {f.name: f for f in FAMILIES}
    out: list[str] = []
    if answers.PRICE_PAID in asked and any(
        f.value and f.part.removeprefix(f"{fc.TURNED_PART}: ").startswith(pa.PAID)
        for f in figures_of(named["leave"], card, board, None)
    ):
        out.append(answers.PRICE_PAID)
    if answers.CARDS_GIVEN in asked and any(
        f.value and f.part == DRAW_YOURS_GIVEN_UP
        for f in figures_of(named["draw"], card, board, None)
    ):
        out.append(answers.CARDS_GIVEN)
    casts = {c for c in (answers.SECOND_CASTS,) if c in asked}
    if answers.YARD_HALVES in asked and _only_asks_the_yard(card):
        casts.add(answers.YARD_HALVES)
    if casts:
        again = [f for f in _second_cast_read(card, board, None) if f.value]
        out += [
            f"{carrier}:{name}"
            for carrier in sorted(casts)
            for name in sorted(asked[carrier])
            if any(f": {named[name].label or name}: " in f.part for f in again)
        ]
    return out


def _only_asks_the_yard(card: dict) -> bool:
    """Whether every conditional boost of ``card`` waits only for its being cast
    from a graveyard (phase's ``WasCast``), which its second cast meets."""
    conditions = {lk.condition for lk in bo.card_boost_links(card) if lk.conditional}
    return (
        bool(conditions)
        and conditions <= {"WasCast", "Instead(WasCast)", "And(Not(WasCast),WasCast)"}
        and _from_the_yard(card) is not card
    )


def figures_of(
    fam: Family | CardFamily, card: dict, board: Board, deck: Sequence[dict] | None
) -> tuple[Figure, ...]:
    """:func:`figures_by_way` of ``card``, each figure on the ways that are best for it
    where the card has more than two. A family whose first unit is the creatures
    removed reads every part on one way alone where ``impact.whole_way`` takes it (the
    floor); the coverage rows (:func:`rows_of`) say which lines are read, so they keep
    every way's."""
    removes = isinstance(fam, Family) and fam.units[0] == CREATURES_REMOVED
    after = fam.name == EFFECT_EVENTS and any(
        link.done_to for link in effect_event_links(card)
    )
    if (removes or after) and (whole := im.whole_way(card, board)) is not None:
        # (what is done for each thing removed is read on the way its removal is)
        return _read_way(fam, *whole, deck)
    if not card_casts(card):
        figures = figures_by_way(fam, card_ways(card, board), deck)
        if removes and (paid := price_paid(card, board)) is not None:
            figures = (*figures, paid)
        return figures
    found = _over_casts(
        card,
        board,
        lambda way, on: {(f.part, f.unit): f for f in _read_way(fam, way, on, deck)},
        lambda f: f.value,
    )
    return tuple(
        Figure(
            part,
            sum(f.value for f in figs),
            unit,
            max((f.status for f in figs), key=lambda s: RANK.get(s or "", 0)),
            tuple(dict.fromkeys(word for f in figs for word in f.words)),
        )
        for (part, unit), figs in found.items()
    )


def figures_by_way(
    fam: Family | CardFamily,
    ways: Sequence[tuple[dict, Board]],
    deck: Sequence[dict] | None,
) -> tuple[Figure, ...]:
    """A family's ``read`` over a card's ways to cast it (``ways.card_ways``), the
    figures of one part and unit added; one way: the family's own."""
    if len(ways) == 1:
        return _read_way(fam, *ways[0], deck)
    floor = False
    if isinstance(fam, Family):
        ways, floor = floored(fam, ways)
    held: dict[tuple[str, str], Figure] = {}
    for card, board in ways:
        for fig in _read_way(fam, card, board, deck):
            was = held.get((fig.part, fig.unit))
            if was is None or not (was.value and fig.value):
                if was is None or fig.value:
                    held[fig.part, fig.unit] = fig
                continue
            status = max(was.status, fig.status, key=lambda s: RANK.get(s or "", 0))
            held[fig.part, fig.unit] = Figure(
                fig.part,
                was.value + fig.value,
                fig.unit,
                status,
                tuple(dict.fromkeys((*was.words, *fig.words))),
            )
    if floor:
        return tuple(
            replace(f, words=(*f.words, FLOOR)) if f.value else f for f in held.values()
        )
    return tuple(held.values())


def _row_by_way(
    row: Callable[[dict, Board], dict | None], ways: Sequence[tuple[dict, Board]]
) -> dict | None:
    """A card family's row over a card's ways to cast it: the values added."""
    got = [r for r in (row(card, board) for card, board in ways) if r]
    if len(got) < len(ways):
        return got[0] if got else None
    best = max(got, key=lambda r: abs(r.get("value") or 0))
    return {**best, "value": sum(r.get("value") or 0 for r in got)}


def _overload_unread(ways: Sequence[tuple[dict, Board]]) -> bool:
    """A card's overloaded way (CR 702.96a) that no family reads a figure on: its cost
    buys nothing anybody counts, so the extra mana stays owed."""
    return any(
        picks_of(split_id(str(way["oracle_id"]))[1]) == (EACH, (1,))
        and not any(
            figure.value
            for fam in (*FAMILIES, *CARD_FAMILIES)
            if fam.read is not None
            for figure in figures_of(fam, way, on, None)
        )
        for way, on in ways
    )


def card_row(
    card: dict,
    board: Board = COVERAGE_BOARD,
    *,
    families: Sequence[Family] | None = None,
    parts: bool = False,
) -> dict:
    """One card's coverage row (the module docstring's shape), every number read on
    ``board``; ``families`` (the registry's :data:`FAMILIES` where ``None``) the link
    families read, the card families read only with the whole registry; ``parts``:
    each sized link's ``parts`` (:func:`link_rows`)."""
    ways, printed_on, must = card_ways(card, board), board, must_pay(card)
    casts = card_casts(card)
    if casts:  # more ways than two: the dearest's record says whether it is read
        ways = tuple(cast_on(card, board, one, one) for one in casts)
    board = as_cast(card, board)
    oid = str(card.get("oracle_id") or "")
    trees = trees_for(dict(card))
    opened, made = open_lines(card), trees_for(as_read(card, "body"))
    faces = {x.lower() for x in phase_face_names(oid)}
    units: list[dict] = []
    body_slots: list[str] = []  # the unit of each body link, in the built order
    keywords: list[dict] = []
    # the face's units that have the card itself enter tapped, by face
    own_entries: dict[str, list[str]] = {}
    for ti, tree in enumerate(trees):
        is_face = tree.name.lower() in faces or (not faces and ti == 0)
        if is_face and "Land" not in tree.card_types:
            # a land face's own tapped entry is the land drop's (``TAPPED_ENTRY``)
            own_entries[tree.name] = [
                f"{tree.name}|{idx}" for idx in _own_tapped_entries(tree)
            ]
        seen_kw: set[str] = set()
        body_slots += _body_slots(made[ti])
        for idx, unit in enumerate(tree.units):
            units.append(unit_row(tree, ti, idx, unit, is_face=is_face))
            # how often it is used is the log's own count of this very line
            units[-1]["counted"] = own_counts.is_counted(
                card, f"{tree.name}|{idx}", board
            )
            if (ti, idx) in opened:
                units[-1]["open"] = opened[ti, idx].word
        if is_face:
            for kw in tree.card_keywords:
                norm = re.sub(r"[^a-z]", "", kw.lower())
                # phase can list a keyword twice ("Escape" and "escape"): the second
                # is marked, its links go to the first
                keywords.append(
                    {
                        "face": tree.name,
                        "keyword": kw,
                        "dup": norm in seen_kw,
                        "links": [],
                    }
                )
                seen_kw.add(norm)
    by_key = {f"{u['face']}|{u['unit']}": u for u in units}
    face_trees = sum(
        1
        for i, t in enumerate(trees)
        if t.name.lower() in faces or (not faces and i == 0)
    )
    # a made token's links go to the face unit that makes it (the census's U4)
    maker = next(
        (
            u
            for u in units
            if u["is_face"] and {"Token", "CopyTokenOf"} & set(u["deep"])
        ),
        None,
    )
    errors: dict[str, str] = {}
    unplaced: list[dict] = []
    mana_seen: dict[str, dict] = {}
    for fam in FAMILIES if families is None else families:
        try:
            slots = body_slots
            if len(ways) > 1 or must is not None:
                pairs, slots = rows_of(fam, card, printed_on, parts=parts)
            else:
                pairs = rows_by_face(fam, card, board, parts=parts)
        except LookupError as exc:
            errors[fam.name] = f"LOOSE {type(exc).__name__}: {exc}"[:200]
            continue
        except Exception as exc:  # noqa: BLE001
            errors[fam.name] = f"ERR {type(exc).__name__}: {str(exc)[:160]}"
            continue
        built_n = 0
        for link, row in pairs:
            if fam.name == "body":
                key = slots[built_n] if built_n < len(slots) else ""
                built_n += 1
                if built_n == len(pairs) and len(pairs) != len(slots):
                    errors["body"] = f"UNALIGNED {len(pairs)} links, {len(slots)} slots"
            elif fam.name == "mana":
                key = _mana_units(mana_seen, units, link, row)
            else:
                key = fam.unit(link)
            face, _, rest = key.partition("|")
            if rest.startswith("kw:"):
                name = re.sub(r"[^a-z]", "", rest[3:].lower())
                hit = next(
                    (
                        k
                        for k in keywords
                        if k["face"] == face
                        and not k["dup"]
                        and re.sub(r"[^a-z]", "", k["keyword"].lower()) == name
                    ),
                    None,
                )
                if hit is not None:
                    hit["links"].append(row)
                    continue
                unplaced.append({**row, "key": key})
                continue
            u = by_key.get(key)
            if u is not None and not u["is_face"]:
                u = maker
            if u is None:
                unplaced.append({**row, "key": key})
                continue
            u["links"].append(row)
            if isinstance(link, ManaLink) and mi.waits_for_its_entry(link):
                # the wait ``mana_impact._wait`` reads is the face's own tapped entry
                for entry in own_entries.get(face, ()):
                    by_key[entry]["links"].append(
                        {**row, "why": row["why"] or OWN_ENTRY_WAIT}
                    )
    unplaced_conditions = 0
    casting: list[list[str]] = []  # an other way to cast a face that no keyword names
    for rec in phase_records_for(oid):
        rec_name = str(rec.get("name") or "")
        if rec_name.lower() in faces or not faces:
            for opt in rec.get("casting_options") or ():
                if isinstance(opt, dict):
                    casting.append([rec_name, str(opt.get("kind") or "")])
        for w in rec.get("parse_warnings") or ():
            gap = (w.get("gap") or {}) if isinstance(w, dict) else {}
            if gap.get("kind") != "unparsed_condition":
                continue
            text = str(w.get("description") or "")
            hit = next(
                (
                    u
                    for u in units
                    if u["is_face"] and u["_desc"] and u["_desc"][:40] in text
                ),
                None,
            )
            if hit is None:
                unplaced_conditions += 1
            else:
                hit["conditions"] += 1
    for u in units:
        del u["_desc"]
    _graveyard_exiles(units)
    front = str(card.get("type_line") or "").partition(" // ")[0]
    permanent = not {"Instant", "Sorcery"} & set(front.split())
    figured: list[str] = []
    if families is None:  # a part of the registry's rows is the events family's ask
        every = [lk for u in (*units, *keywords) for lk in u["links"]] + unplaced
        try:
            figured = _figured(card, printed_on, every)
        except Exception as exc:  # noqa: BLE001
            errors["figured"] = f"ERR {type(exc).__name__}: {str(exc)[:160]}"
    return {
        **({"figured": figured} if figured else {}),
        "name": card["name"],
        # the turns a line of this card's front face is in force, per seen copy
        "in_force": im.turns_out(im.printed_value(card), board, im.stays_as(card))
        if permanent
        else 0.0,
        # the same of a card that turns over, by the face that is up
        "in_force_by_face": {
            face.name: im.turns_out(
                im.printed_value(face.card), face.board, im.stays_as(card)
            )
            for face in fc.reads(card, board)
        },
        "condition": board.conditional,
        "back_creature": any(
            "Creature" in face.partition("\u2014")[0].split()
            for face in str(card.get("type_line") or "").split(" // ")[1:]
        )
        and not arb.reads_the_back(card, board),
        "land": "Land" in front.split(),
        # its optional extra mana is read: the ways to cast it, each on its casts
        "extra_read": bool(
            len(ways) > 1
            or other_payment(card)
            or mana_arm(card)
            or must is not None
            or beside_price(card) is not None
        )
        and not any(map(still_asks, phase_records_for(str(ways[-1][0]["oracle_id"]))))
        and not _overload_unread(ways),
        # "costs {2} less if it's bargained": the mana of the way that pays
        # a cost paid in place of its own that no keyword names (CR 118.9)
        "other_cost_read": alternative_price(card) is not None,
        "cut_paid": bool((price := other_payment(card)) and price.cut)
        or beside_price(card) is not None,
        # waterbend as a cost of the spell itself, not of another line of the card
        "waterbends": any(
            rec.get("additional_cost") and not rec.get("face_index")
            for rec in phase_records_for(str(card.get("oracle_id")))
        ),
        "back_unread": bf.unread_back(card),
        "trees": face_trees,
        "units": _held_by_a_number(card, units),
        "keywords": keywords,
        "unplaced": unplaced,
        "conditions_unplaced": unplaced_conditions,
        "casting_options": casting,
        "open_faces": _open_faces(card, faces) if faces else [],
        **{
            fam.name: _guarded(
                fam.row
                if len(ways) == 1
                else lambda _card, _board, row=fam.row: _row_by_way(
                    row,
                    best_ways(
                        card,
                        printed_on,
                        lambda way, on: (row(way, on) or {}).get("value") or 0.0,
                    ),
                ),
                *(ways[0] if must is not None else (card, board)),
                errors,
                fam.name,
            )
            for fam in (CARD_FAMILIES if families is None else ())
        },
        "errors": errors,
    }
