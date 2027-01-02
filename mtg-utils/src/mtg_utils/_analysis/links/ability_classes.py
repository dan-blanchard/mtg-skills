"""THE CLASSES OF A CARD'S ABILITIES: which abilities of a card a family's number reads.

The finish line (ADR-0073, the owner's decisions of 2026-12-15): every ability of every
played card is COVERED, that is it has a link with a number in some family, or it is on
the reviewed list of lines COUNTED ELSEWHERE (each names its carrier), or its worth is
LEARNED from games (``data/learned_lines.json``: decisions 159 to 170); a stated
number counts, counted apart. A card is READ when it is covered and PRICED when every
read ability also has a worth today (:func:`priced`). A read line with no worth is
LEARNED (the refit learns it) or OWED (:data:`OWED`: a number of its own is known how
to make, and it stands in no group). ``classify`` is
a pure function of one card's row (``families.card_row``: one row per ability unit
with the links each family builds from it and each link's number) and ``Rules``;
``card_class`` names the card covered, partly or unread. Two readers: the proof kit's
coverage query over a full dump (``proof-kit coverage``), and the value readout
(``deck-tune --values``), each card of a deck on the deck's own board. Moved here from
the kit's query, unchanged, so production code reads it without importing the kit
(ADR-0072).

No card name and no card text is read here: the classes are phase's structure (tags,
modes, the affected filter, a ChangeZone's zones and target), and a keyword's own unit
is told by phase's "CR 702.N" marker against CR 702's section names
(``KEYWORD_SECTIONS``, the Comprehensive Rules of 2026-11-06).
"""

from __future__ import annotations

import json
import re
from collections import defaultdict
from collections.abc import Iterable
from dataclasses import dataclass, replace
from functools import cache
from importlib.resources import files
from typing import Any

from mtg_utils._analysis.links import ability_boost_impact as ab
from mtg_utils._analysis.links import ambush_impact as am
from mtg_utils._analysis.links import (
    answers,
    lock_impact,
    own_counts,
    picks,
    tap_impact,
)
from mtg_utils._analysis.links import arrivals_impact as ar
from mtg_utils._analysis.links import blink_impact as bk
from mtg_utils._analysis.links import boost_impact as bi
from mtg_utils._analysis.links import boosts as bo
from mtg_utils._analysis.links import card_kinds as ck
from mtg_utils._analysis.links import cast_turn as ct
from mtg_utils._analysis.links import cost_impact as ci
from mtg_utils._analysis.links import counter_impact as cn
from mtg_utils._analysis.links import draw_impact as di
from mtg_utils._analysis.links import effect_events_impact as ei
from mtg_utils._analysis.links import fight_impact as fi
from mtg_utils._analysis.links import life_impact as lim
from mtg_utils._analysis.links import mana_use as mu
from mtg_utils._analysis.links import noncreature_impact as nc
from mtg_utils._analysis.links import paid as pa
from mtg_utils._analysis.links import protection as pr
from mtg_utils._analysis.links import protection_impact as pi
from mtg_utils._analysis.links import quick_pass as qp
from mtg_utils._analysis.links import save_impact as sv
from mtg_utils._analysis.links import token_counts as tk
from mtg_utils._analysis.links import trick_impact as tr
from mtg_utils._analysis.links.deaths import CHAPTERS
from mtg_utils._analysis.links.opened import RIDER
from mtg_utils._card_ir.crosswalk.reads import PARKED_UNLESS
from mtg_utils._card_ir.parked_marks import (
    PRISMATIC_RIDER,
    READ_BESIDE,
)

# ── CR 702's section names (comprehensive-rules-20261106.txt, "702.N. <Name>") ─────
# A keyword's name as CR 702 heads its section: phase's "CR 702.Nx: ..." marker on a
# unit it built for a keyword names the keyword by this number.
KEYWORD_SECTIONS: dict[str, str] = {
    "702.2": "Deathtouch",
    "702.3": "Defender",
    "702.4": "Double Strike",
    "702.5": "Enchant",
    "702.6": "Equip",
    "702.7": "First Strike",
    "702.8": "Flash",
    "702.9": "Flying",
    "702.10": "Haste",
    "702.11": "Hexproof",
    "702.12": "Indestructible",
    "702.13": "Intimidate",
    "702.14": "Landwalk",
    "702.15": "Lifelink",
    "702.16": "Protection",
    "702.17": "Reach",
    "702.18": "Shroud",
    "702.19": "Trample",
    "702.20": "Vigilance",
    "702.21": "Ward",
    "702.22": "Banding",
    "702.23": "Rampage",
    "702.24": "Cumulative Upkeep",
    "702.25": "Flanking",
    "702.26": "Phasing",
    "702.27": "Buyback",
    "702.28": "Shadow",
    "702.29": "Cycling",
    "702.30": "Echo",
    "702.31": "Horsemanship",
    "702.32": "Fading",
    "702.33": "Kicker",
    "702.34": "Flashback",
    "702.35": "Madness",
    "702.36": "Fear",
    "702.37": "Morph",
    "702.38": "Amplify",
    "702.39": "Provoke",
    "702.40": "Storm",
    "702.41": "Affinity",
    "702.42": "Entwine",
    "702.43": "Modular",
    "702.44": "Sunburst",
    "702.45": "Bushido",
    "702.46": "Soulshift",
    "702.47": "Splice",
    "702.48": "Offering",
    "702.49": "Ninjutsu",
    "702.50": "Epic",
    "702.51": "Convoke",
    "702.52": "Dredge",
    "702.53": "Transmute",
    "702.54": "Bloodthirst",
    "702.55": "Haunt",
    "702.56": "Replicate",
    "702.57": "Forecast",
    "702.58": "Graft",
    "702.59": "Recover",
    "702.60": "Ripple",
    "702.61": "Split Second",
    "702.62": "Suspend",
    "702.63": "Vanishing",
    "702.64": "Absorb",
    "702.65": "Aura Swap",
    "702.66": "Delve",
    "702.67": "Fortify",
    "702.68": "Frenzy",
    "702.69": "Gravestorm",
    "702.70": "Poisonous",
    "702.71": "Transfigure",
    "702.72": "Champion",
    "702.73": "Changeling",
    "702.74": "Evoke",
    "702.75": "Hideaway",
    "702.76": "Prowl",
    "702.77": "Reinforce",
    "702.78": "Conspire",
    "702.79": "Persist",
    "702.80": "Wither",
    "702.81": "Retrace",
    "702.82": "Devour",
    "702.83": "Exalted",
    "702.84": "Unearth",
    "702.85": "Cascade",
    "702.86": "Annihilator",
    "702.87": "Level Up",
    "702.88": "Rebound",
    "702.89": "Umbra Armor",
    "702.90": "Infect",
    "702.91": "Battle Cry",
    "702.92": "Living Weapon",
    "702.93": "Undying",
    "702.94": "Miracle",
    "702.95": "Soulbond",
    "702.96": "Overload",
    "702.97": "Scavenge",
    "702.98": "Unleash",
    "702.99": "Cipher",
    "702.100": "Evolve",
    "702.101": "Extort",
    "702.102": "Fuse",
    "702.103": "Bestow",
    "702.104": "Tribute",
    "702.105": "Dethrone",
    "702.106": "Hidden Agenda",
    "702.107": "Outlast",
    "702.108": "Prowess",
    "702.109": "Dash",
    "702.110": "Exploit",
    "702.111": "Menace",
    "702.112": "Renown",
    "702.113": "Awaken",
    "702.114": "Devoid",
    "702.115": "Ingest",
    "702.116": "Myriad",
    "702.117": "Surge",
    "702.118": "Skulk",
    "702.119": "Emerge",
    "702.120": "Escalate",
    "702.121": "Melee",
    "702.122": "Crew",
    "702.123": "Fabricate",
    "702.124": "Partner",
    "702.125": "Undaunted",
    "702.126": "Improvise",
    "702.127": "Aftermath",
    "702.128": "Embalm",
    "702.129": "Eternalize",
    "702.130": "Afflict",
    "702.131": "Ascend",
    "702.132": "Assist",
    "702.133": "Jump-Start",
    "702.134": "Mentor",
    "702.135": "Afterlife",
    "702.136": "Riot",
    "702.137": "Spectacle",
    "702.138": "Escape",
    "702.139": "Companion",
    "702.140": "Mutate",
    "702.141": "Encore",
    "702.142": "Boast",
    "702.143": "Foretell",
    "702.144": "Demonstrate",
    "702.145": "Daybound and Nightbound",
    "702.146": "Disturb",
    "702.147": "Decayed",
    "702.148": "Cleave",
    "702.149": "Training",
    "702.150": "Compleated",
    "702.151": "Reconfigure",
    "702.152": "Blitz",
    "702.153": "Casualty",
    "702.154": "Enlist",
    "702.155": "Read Ahead",
    "702.156": "Ravenous",
    "702.157": "Squad",
    "702.158": "Space Sculptor",
    "702.159": "Visit",
    "702.160": "Prototype",
    "702.161": "Living Metal",
    "702.162": "More Than Meets the Eye",
    "702.163": "For Mirrodin!",
    "702.164": "Toxic",
    "702.165": "Backup",
    "702.166": "Bargain",
    "702.167": "Craft",
    "702.168": "Disguise",
    "702.169": "Solved",
    "702.170": "Plot",
    "702.171": "Saddle",
    "702.172": "Spree",
    "702.173": "Freerunning",
    "702.174": "Gift",
    "702.175": "Offspring",
    "702.176": "Impending",
    "702.177": "Exhaust",
    "702.178": "Max Speed",
    "702.179": "Start Your Engines!",
    "702.180": "Harmonize",
    "702.181": "Mobilize",
    "702.182": "Job Select",
    "702.183": "Tiered",
    "702.184": "Station",
    "702.185": "Warp",
    "702.186": "∞ (Infinity)",
    "702.187": "Mayhem",
    "702.188": "Web-slinging",
    "702.189": "Firebending",
    "702.190": "Sneak",
    "702.191": "Increment",
    "702.192": "Paradigm",
    "702.193": "Power-up",
    "702.194": "Teamwork",
    "702.195": "Storied",
    "702.196": "Beam me up",
}
# phase's keyword names that are not CR 702's heading: a renamed keyword, a subrule's
# variant, a two-named section (phase's name -> CR 702's)
KEYWORD_ALIASES: dict[str, str] = {
    "totemarmor": "umbraarmor",
    "hexprooffrom": "hexproof",
    "typecycling": "cycling",
    "landcycling": "cycling",
    "daybound": "dayboundandnightbound",
    "nightbound": "dayboundandnightbound",
    "partnerwith": "partner",
    "trampleoverplaneswalkers": "trample",
    "multikicker": "kicker",
}


def norm(name: str) -> str:
    """A keyword's name, letters only, lower case (phase writes "LevelUp", CR "Level
    Up"; phase can write one keyword twice in two cases)."""
    n = re.sub(r"[^a-z]", "", name.lower())
    return KEYWORD_ALIASES.get(n, n)


_SECTION_OF = {norm(v): k for k, v in KEYWORD_SECTIONS.items()}


def section(cr: str) -> str:
    """``702.35a`` -> ``702.35``."""
    return re.sub(r"[a-z]$", "", cr)


# ── the classes ──────────────────────────────────────────────────────────────────
A, L, B, D, N, U, E, V, X = "A", "L", "B", "D", "N", "U", "E", "V", "X"
# G: covered by the land drop alone (a land's own mana, 0 by the mana number's
# definition); Z: a link no number counts yet (uncovered); R: a rule of the card's
# type, no ability of its text (excused)
G, Z, R = "G", "Z", "R"
LAND_DROP = "the land drop: zero by the mana number's definition"
#: The intrinsic abilities the Comprehensive Rules give a card type (2026-11-06):
#: CR 715.3a "Each Saga without read ahead has the intrinsic ability 'This Saga
#: enters with a lore counter on it.'"; 306.5b "A planeswalker has the intrinsic
#: ability 'This permanent enters with a number of loyalty counters on it equal to
#: its printed loyalty number.'"; 310.4b, a battle's defense counters likewise. A
#: replacement that puts that counter on the card itself, on a face of that type, is
#: the rule, not an ability of the card's text. And CR 310.12b: "Sieges have the
#: intrinsic ability 'When the last defense counter is removed from this permanent,
#: exile it, then you may cast it transformed without paying its mana cost.'" (the
#: trigger phase builds for it: :data:`SIEGE_EFFECTS`, ``_type_rule``).
TYPE_RULE_COUNTERS: dict[str, tuple[str, str]] = {
    "lore": ("subtype", "Saga"),
    "loyalty": ("type", "Planeswalker"),
    "defense": ("type", "Battle"),
}
#: A Siege's intrinsic exile (CR 310.12b) as phase builds it: a trigger on the last
#: defense counter's removal typing only the exile of the card itself and its cast.
SIEGE_EFFECTS = frozenset({"ChangeZone", "CastFromZone"})
#: Mobilize's own trigger (CR 702.181a: "Whenever this creature attacks, create N 1/1
#: red Warrior creature tokens that are tapped and attacking. Sacrifice them at the
#: beginning of the next end step."), which phase builds with no mark: an attack
#: trigger making the tokens and the delayed sacrifice.
MOBILIZE_TAGS = frozenset({"Token", "CreateDelayedTrigger", "Sacrifice"})
#: The typed tags of an Equipment's own trigger that creates a creature token and
#: attaches itself to it: living weapon (CR 702.92a), job select (CR 702.182a) and
#: For Mirrodin! (CR 702.163a), each "When this Equipment enters, create a ...
#: creature token, then attach this Equipment to it", which phase writes with no
#: mark; the keyword's row is that trigger's.
OWN_CARRIER_TAGS = frozenset({"Token", "Attach", "LastCreated"})
OWN_CARRIER_KEYWORDS = ("LivingWeapon", "JobSelect", "ForMirrodin")
GLUE = frozenset({"TargetOnly", "Shuffle", ""})
# the census's plain keywords (its choice U2): a keyword row whatever its face holds
PLAIN_KEYWORDS = frozenset(
    norm(k)
    for k in (
        "Flying",
        "Vigilance",
        "Trample",
        "Haste",
        "Reach",
        "Deathtouch",
        "Lifelink",
        "FirstStrike",
        "DoubleStrike",
        "Menace",
        "Hexproof",
        "Indestructible",
        "Defender",
        "Flash",
        "Shroud",
        "Ward",
        "Protection",
        "Intimidate",
        "Fear",
        "Skulk",
        "Shadow",
        "Horsemanship",
        "Landwalk",
        "Changeling",
        "Prowess",
        "Infect",
        "Wither",
        "Toxic",
        "Flanking",
        "Banding",
        "Devoid",
        "SplitSecond",
    )
)
# keywords that stay a row of their own whatever unit their face holds: an Aura's
# Enchant line is on the owner's no-value list as a row of its own (N5)
KEPT_ROWS = frozenset({norm("Enchant")})
RESTRICTION = re.compile(
    r"^(Cant|Must)(Attack|Block)"
)  # not "CantBeBlocked...": evasion
TAP_ONLY = frozenset({"Tap", "SetTapped", "TapAll", "SetTapState"})
# the families the census read (its baseline dump had no life number, no countering or
# enters links)
CENSUS_FAMILIES = frozenset({"leave", "draw", "mana", "body"})

# THE LINES READ WITHOUT A NUMBER OF THEIR OWN, as the owner left them (2026-12-15:
# "AFTER THE COVERAGE CENSUS" (3)
# and "THE ZONE MOVES" (2); 2026-12-16, by picker: an Aura's Enchant line and "as it
# enters, choose" join it; 2026-12-18, decisions 62 and 63: the card turning to its
# other face joins it, and a card ending its own stay is a restriction on the card
# itself), and the two that stay uncovered, each for what it waits on
#: COUNTED ELSEWHERE (class N) or LEARNED (class W): no line is worth nothing by
#: decree (decision 159). The keys and the names are the old list's.
W = "W"


@dataclass(frozen=True)
class Elsewhere:
    """A kind of line another line, or another part of the value, carries."""

    name: str
    carrier: str
    #: what of the carrier is not read yet: the line is OWED
    missing: str = ""


@dataclass(frozen=True)
class LearnedKind:
    """A kind of line whose worth the refit learns from games."""

    name: str
    #: the group it shares a worth with, ``""`` for none
    group: str
    #: ``benefit`` / ``drawback``; ``none`` for a kind in no group
    side: str
    #: ``turns`` (in force) / ``events`` / ``a card`` (one a card)
    measure: str
    #: the effects the kind is made of, by their names in ``answers``: it answers them
    reads: tuple[str, ...] = ()
    #: the kind is a text handed out: it answers that text's one effect
    hands_out: bool = False
    #: the share of its turns it holds where it is laid on ONE creature (an Aura's),
    #: and why it is not all of them
    on_its_host: float = 1.0
    host_why: str = ""


MISSING_COST = "the extra cost"
MISSING_CUT = "the earlier cast"
MISSING_BODY = "its body's worth"
MISSING_BACK = "the back creature"
#: A back with a word of its own (``back_face.unread_back``).
MISSING_RETURN = "the creature it returns as"
MISSING_LAND_BACK = "the creature behind a land"
_BACKS = (MISSING_BACK, MISSING_RETURN, MISSING_LAND_BACK)
#: ``back_face.unread_back``'s reasons, in order, to their words.
_BACK_WORDS = {"returns": MISSING_RETURN, "land front": MISSING_LAND_BACK}
#: What an OWED line is owed: a number of our own to make, never a learned worth.
OWED = (MISSING_COST, MISSING_CUT, MISSING_BODY, *_BACKS)

COUNTED_ELSEWHERE: dict[str, Elsewhere] = {
    "N1d": Elsewhere("restriction on the card itself", "the body (a measured keyword)"),
    "N1s": Elsewhere(
        "restriction on the card itself", "the line its own sacrifice sets off"
    ),
    "N2": Elsewhere(
        "kicker or additional-cost line", "the line it makes bigger", MISSING_COST
    ),
    "N2e": Elsewhere(
        "kicker or additional-cost line, its mana read",
        "every other line, read on the casts that pay it and on those that do not",
    ),
    "N2w": Elsewhere(
        "waterbend, a cost another line of the card asks", "the line whose cost it is"
    ),
    "N3": Elsewhere("a spell's own exile line", "the spell's own lines, for one cast"),
    "N4": Elsewhere("madness's discard replacement", "the madness cast"),
    "N5": Elsewhere("an Aura's Enchant line", "the Aura's other lines"),
    "N6": Elsewhere("as it enters, choose", "the line that reads the choice"),
    "N7": Elsewhere("the card turning to its other face", "the other face's lines"),
    "N8": Elsewhere(
        "its own cost paid another way or cut by a count",
        "the curve cap (a deck's score alone)",
        MISSING_CUT,
    ),
    "N8e": Elsewhere(
        "its own cost cut by a count, or paid by what is counted",
        "every other line, read on its earlier casts",
    ),
    "N10": Elsewhere("fuel for its own ability", "the ability that spends it"),
    "N11": Elsewhere("a step that unlocks its abilities", "the lines it unlocks"),
    "N12": Elsewhere("its own colour or type", "fit"),
    "N13": Elsewhere("partner or companion", "fit"),
    "N14": Elsewhere("becoming prepared", "the prepared spell's face"),
    "N16": Elsewhere("a choice another unit reads", "that unit"),
    "N17": Elsewhere("a conjured card's prismatic rider", "the conjured card's count"),
    "N22": Elsewhere(
        "the tap, the shrink or the lost abilities of a creature the same card takes",
        "the creature taken",
    ),
    "N23": Elsewhere(
        "the return of what the card's own exile took",
        "the removal, read until the card leaves",
    ),
    "N24": Elsewhere(
        "the mana ability left on a creature its Aura ended",
        "the removal number, which counts it gone",
    ),
    "own-body-save": Elsewhere(
        "the save of a body a planeswalker makes of itself for a turn",
        "that body's turns, which no attack ends",
    ),
    "N19": Elsewhere(
        "an attach that gives its creature no boost", "the attached card's other lines"
    ),
    "N20": Elsewhere(
        "an action another line waits on", "the line that waits on that action"
    ),
    "N28": Elsewhere(
        "an attach of the card as it turns over", "the boosts of its other side"
    ),
    "N27": Elsewhere(
        "an ability that untaps the creature an Aura locks",
        "the lock, which falls on the turns they pay for it",
    ),
    "N29": Elsewhere(
        "an exhaust ability used once more",
        "its own exhaust line, whose counted uses hold the second one (LOW: what it "
        "gives the deck's other exhaust cards is in no figure)",
    ),
    "N30": Elsewhere(
        "the leave to play the cards its own line marks",
        "the cards that line exiles, counted as drawn (HIGH: one a turn is not asked)",
    ),
}
#: The words of the lines left open by their typed shape (``families.unit_row``), one
#: a shape: a payoff at the Nth counter, and a copy of a card that may be cast.
FREE_COPY = "a copy cast for free"
PARKED_CLAUSE = "D1 parked clause"


@cache
def learned_table() -> dict:
    """The pinned table (``data/learned_lines.json``): ``groups``, ``kinds``,
    ``statics`` (a class name to its kind) and ``events`` (a verb or a family to its
    kind)."""
    path = files("mtg_utils").joinpath("data/learned_lines.json")
    return json.loads(path.read_text(encoding="utf-8"))


LEARNED: dict[str, LearnedKind] = {
    key: LearnedKind(
        row["name"],
        row["group"],
        row["side"],
        row["measure"],
        tuple(row.get("reads", ())),
        bool(row.get("hands_out")),
        row.get("on_its_host", 1.0),
        row.get("host_why", ""),
    )
    for key, row in learned_table()["kinds"].items()
}
#: The old list's name of a learned kind that keeps one; else the table's own.
_OLD_NAMES = {
    "N1": "restriction on the card itself",
    "N1e": "restriction on the card itself",
    "N1t": "restriction on the card itself",
    "N9": "combat-only mana",
    "N15": "no maximum hand size",
    "N18": "information alone",
}


def filed_name(key: str) -> str:
    """A kind's name, counted elsewhere or learned."""
    if key in COUNTED_ELSEWHERE:
        return COUNTED_ELSEWHERE[key].name
    return _OLD_NAMES.get(key) or LEARNED[key].name


#: Every filed kind's name, by key.
NAMES: dict[str, str] = {k: filed_name(k) for k in (*COUNTED_ELSEWHERE, *LEARNED)}


def _filed(key: str) -> tuple[str, str]:
    """(class, sub) of a kind: W where its worth is learned, else N. A kind filed
    in neither raises."""
    cls = W if key in LEARNED else N
    return cls, f"{key} {filed_name(key)}"


#: The leave family's words (``families._leave_left``, from the link's own facts) for
#: a link its number does not count that the no-value list holds: the card exiling
#: itself to return transformed (``whose`` self, ``transformed``: CR 712.11a, it
#: returns with its back face up), N7; the card ending its own stay (``whose`` self,
#: not to its owner's hand, no blink: an end-step or upkeep sacrifice of itself,
#: fading, cumulative upkeep, "exile it instead"), N1. A unit whose every link the
#: number reads is one of them, and that types nothing but their move
#: (:func:`_only_the_move`), is N; beside other links they are no reason of a Z.
TURNS_TO_ITS_OTHER_FACE = "not counted: the card turning to its other face"
ITS_OWN_END = "not counted: the card's own end"
#: The word of a permanent of yours given up: no number counts it beside what it buys.
YOURS_GIVEN_UP = "not counted: a permanent of yours given up"
#: The leave family's words (``families._leave_left``) for the cleanup of the card's
#: own tokens (``tokens_only``: the token count's) and for a link that takes only the
#: opponents' on the yours side: zero answers (:data:`ZERO_ANSWERS`).
OWN_TOKENS_CLEANED_UP = (
    "not counted: the cleanup of the card's own tokens (the token count's)"
)
#: A card that lowers its own toughness when you choose: you stop before it dies.
LOWERS_ITSELF = "not counted: it lowers itself when you choose, never to its death"
NOTHING_ON_THIS_SIDE = "not counted: takes nothing on this side"
#: The mana ability an Aura leaves on the permanent it ends as a creature: the removal
#: number counts that permanent gone (``families._mana_left``).
LEFT_ON_THE_ENDED = "not counted: the mana ability left on a creature its Aura ended"

#: The lock that ends it: the same removal's (``families._lock_why``).
ENDED_AND_GONE = "not counted: its Aura ends the creature: the removal number's"

#: and, since the quick pass's batch Q0, a family's word for a link the no-value
#: list holds: the card's own cost paid another way or cut by a count (convoke,
#: delve, improvise, CR 702.51a, 702.66a, 702.126a: priced per deck by the tuner's
#: curve cap; affinity and kin, CR 702.41a; a cut by a count or a sum, as a
#: commander's own cost is priced; a cut of it for an additional cost paid, the
#: March cycle's exiled cards and a bargain's sacrifice, inside the owner's words
#: "paid another way" though no curve cap prices it, batch Q5c), N8; mana that
#: lasts only through combat
#: (firebending, CR 702.189a: the owner's "not ramp"), N9
NO_VALUE_LINKS = {
    LEFT_ON_THE_ENDED: "N24",
    ENDED_AND_GONE: "N24",
    sv.ITS_OWN_BODY: "own-body-save",
    TURNS_TO_ITS_OTHER_FACE: "N7",
    ITS_OWN_END: "N1e",
    ci.PAYS_INSTEAD_CURVE_CAP: "N8",
    ci.OWN_ARRIVAL_CURVE_CAP: "N8",
    ci.OWN_ARRIVAL_COMMANDER: "N8",
    ci.OWN_CUT_PAID: "N8",
    ci.EARLIER_CAST: "N8e",
    mu.COMBAT: "N9",
    # THE SWEEP (the amendment "the long tail, first sweep"): each word's kind
    bi.NOTHING_HELD: "N19",
    bi.TURNED_OVER: "N28",
    tap_impact.STOLEN: "N22",
    lock_impact.STOLEN: "N22",
    bi.ON_THE_TAKEN: "N22",
    bi.MOVES_ANOTHER: "moves-equipment",
    bi.MOVES_WORN: "moves-equipment",
    bi.TURN_REACH: "turn-reach",
    bi.TRIGGER_KEYWORD: "GenericEffect/GrantTrigger",
    bi.TRIGGER_KEYWORD_HELD: "static:Continuous/GrantTrigger",
    bi.MOVES_ITSELF: "moves-equipment",
    bi.ONE_MORE: "replacement:AddCounter",
    pi.NONCREATURE: "protected-stay",
    pr.YOUR_HEXPROOF: "your-hexproof",
    ci.ABILITIES_CUT: "static:AlternativeKeywordCost",
    ci.ABILITIES_TAXED: "abilities-taxed",
    # the second sweep: mana for abilities alone, or for a kind no count of ours reads
    mu.ABILITIES: "narrow-mana",
    mu.NO_ROW: "narrow-mana",
    # an Enduring card that dies and comes back without its body
    ar.ITSELF_NO_CREATURE: "back-no-creature",
    # an attack or a block the opponents may pay for
    lock_impact.TAX: "attacks-taxed",
    # "exile it, then return it to the battlefield transformed"
    ar.TURNS_OVER: "N7",
}
#: The key of the return of what the card's own exile took (:func:`_ends_its_exile`).
EXILE_ENDS = "N23"
#: the list's key of an attach counted on the attached card's other lines
ATTACH_CARRIED = "N19"
#: THE ZERO ANSWERS (the quick pass, batch Q0; the Z design's (a) rows): a family's
#: word for a link its number reads at 0 because 0 IS the number's answer, not a gap:
#: a change that adds nothing to its creature, a cost reduction the removal number's
#: cast turn already reads, an other cost (sneak, plot, madness) that saves no mana,
#: a land given up for each land put, a mana ability that makes no net mana, the
#: cleanup of the card's own tokens, a side that takes nothing (a blink read on the
#: other side), damage to a battle, a size that is the card's own body's, the attach
#: of a token read as worn, the card a price could have taken and did not, another copy
#: of the card in a singleton deck, a permanent of your choice that may be a land or
#: a token (no creature). Beside a link
#: of another word such a link is no reason; ALONE its unit is class A, sub
#: :data:`ZERO` ("A-zero: <word>"), number 0, input stated.
ZERO_ANSWERS = frozenset(
    {
        bi.NO_GAIN,
        tr.SMALL_PUMP,
        bi.HANDED_ON,
        di.NEVER_DRAWN,
        di.LOOK_OF_A_CAST,
        ei.WON_ALREADY,
        bi.PLAYER_BEARER,
        bi.HASTE_BY_ITS_BODY,
        bi.HASTE_AS_IT_DIED,
        bi.HASTE_AFTER_COMBAT,
        bi.FLIES_AS_A_LAND,
        ab.KEEPS_ITS_SIZE,
        ab.ABOVE_ITS_WORTH,
        bi.BESTOWED_NO_MORE,
        bi.HOST_REMOVED,
        tap_impact.ALREADY_REMOVED,
        tap_impact.NO_CREATURE_PAID,
        tap_impact.UNTAPS_FIRST,
        bi.ON_ITS_RETURN,
        tr.FIGHTS,
        tr.NO_POWER,
        tr.RIDER_POOLED,
        tr.RIDER_HASTE,
        bi.GRANTER_SPENT,
        bi.ITS_BODY,
        bi.ITS_TOKENS_ATTACH,
        tk.GIVEN_FOR_A_TOKEN,
        bk.OTHER_SIDE,
        am.CAST_ON_A_SPELL,
        am.ENTERS_TAPPED_THERE,
        ci.OWN_ARRIVAL_CAST_TURN,
        ci.OWN_RAISE_TARGET,
        ci.NOT_CHEAPER,
        pi.NO_SUCH_ANSWER,
        sv.NEVER_LEAVES,
        mu.SWAP,
        mu.NO_NET,
        mu.RETURNED_LAND,
        mu.ABOVE_ITS_PRICE,
        OWN_TOKENS_CLEANED_UP,
        NOTHING_ON_THIS_SIDE,
        LOWERS_ITSELF,
        ct.WARPED_NOTHING,
        ct.IN_ITS_OWN_COUNT,
        own_counts.IN_THE_PRINTED_LINE,
        di.PAID_OTHERWISE,
        di.AS_IT_WOULD_HAVE,
        di.AT_ITS_SECOND_CAST,
        di.GIVEN_BACK,
        fi.UNHURT,
        nc.NO_LOSS,
        pa.NOTHING_BOUGHT,
        lim.OTHER_CAST,
        ck.NO_SECOND_COPY,
        picks.LEAST_GIVEN,
        picks.LEAST_AGAIN,
    }
)
#: Of them, those counted beside another effect of the line too: a raise under the
#: run's, a pick that costs no creature, a token another line of the card gives up.
_ZERO_BESIDE = frozenset(
    {
        bi.NO_GAIN,
        tr.SMALL_PUMP,
        picks.LEAST_GIVEN,
        picks.LEAST_AGAIN,
    }
)
#: Of them, the readings a quick-pass ROW chose (SF.1, SF.2, S2.1; G609), and the zero
#: answer that is a quick reading, not a stated one (G614 (A): LOW, it wins fights):
#: counted quick pass, never stated.
QUICK_ZEROS = frozenset(
    {
        am.CAST_ON_A_SPELL,
        tr.RIDER_POOLED,
        tr.RIDER_HASTE,
        ci.OWN_RAISE_TARGET,
        pi.NO_SUCH_ANSWER,
        sv.NEVER_LEAVES,
        ab.KEEPS_ITS_SIZE,
        bi.GRANTER_SPENT,
        mu.RETURNED_LAND,
        mu.ABOVE_ITS_PRICE,
        ct.WARPED_NOTHING,
    }
)
ZERO = "A-zero"
#: THE DOUBLE LISTINGS (the Z design's (e) rows): a family's word for a link whose
#: unit another family's link reads (a ward or "becomes the target" counter: the
#: protection family's; a protective keyword boost; a body the body family leaves
#: unread; a pump beside a leave link). Beside another family's link it is dropped;
#: alone it keeps its word.
LISTED_ELSEWHERE = frozenset(
    {
        cn.PROTECTION,
        bo.PROTECTION_WORD,
        bi.UNREAD_BODY,
        pi.UNREAD_BODY,
        tr.WITH_REMOVAL,
        tr.PROTECTIVE_RIDER,
    }
)
#: The marks a parked clause's row carries (``unit_text.parked_clauses``'s third
#: entry, ``ConceptNode.no_value``) for a rider the no-value list holds: "it
#: perpetually gains prismatic" on a card the same chain conjured or drafted, N17
#: (the owner's decision 71). Such a clause is no parked clause of its unit.
NO_VALUE_CLAUSES = {PRISMATIC_RIDER: "N17"}
#: What a unit those links excuse may type beside their own verbs: the glue, and the
#: wrappers whose contents phase lists beside them (a delayed trigger: Necromancy's
#: cleanup sacrifice; an optional payment the move waits on, "you may pay {G}. If you
#: do, exile it, then return it transformed")
MOVE_WRAPPERS = frozenset({"CreateDelayedTrigger", "PayCost"}) | GLUE
#: and, on a unit phase built for a keyword (its "CR 702.N" marker), the counter its
#: own rule moves: CR 702.24a, cumulative upkeep's age counter; 702.32a, fading's
#: fade counter
KEYWORD_COUNTERS = frozenset({"PutCounter", "RemoveCounter"})
#: The typed permission an other cost's keyword unit holds beside its cost link
OTHER_COST_PERMISSIONS = frozenset({"GrantCastingPermission", "MadnessCast"})
#: What a unit whose mana reads 0 net (``mana_use.NO_NET``) types to make that mana:
#: a Treasure-like token, or a mana ability it hands to a land while its card waits in
#: exile to be cast (the "{2}, Exile this card from your hand: Target land gains"
#: cycle: the card's own cast is its other lines')
FILTER_MAKES = frozenset({"Token"})
#: and a unit that flips or rolls for the token its price is too high for (The Gold
#: Saucer: ``mana_use.ABOVE_ITS_PRICE``)
FLIPPED_FOR = FILTER_MAKES | {"FlipCoins", "FlipCoin", "RollDie"}
FILTER_GRANTS = frozenset({"GenericEffect", "GrantCastingPermission"})
GRANTED_ABILITY = frozenset({"GrantAbility"})
#: A search's own tail: the put of what it found (a link on the search reads it)
SEARCH = "SearchLibrary"
SEARCH_TAIL = frozenset({"ChangeZone"})
#: "It's not a creature": what a return does to the card it brings back
BODY_TAKEN_OFF = frozenset({"Animate"})
#: The keywords whose own rule moves a counter of theirs on the card, and that counter
#: (CR 702.62a suspend: "exile it with N time counters on it", "remove a time counter
#: from it"; 702.63a vanishing: "enters with N time counters", "remove a time
#: counter"; 702.176a impending: it enters with time counters and isn't a creature
#: while it has one; 702.32a fading: "enters with N fade counters"): a unit typing only
#: that counter's move, carrying the keyword's "CR 702.N" marker or, with no marker,
#: on a face printing the keyword, is the keyword's own rule (class R,
#: :data:`KEYWORD_RULE`), and so is impending's "isn't a creature" static.
TIME = "time"
KEYWORD_OWN_COUNTERS = {
    norm("Suspend"): TIME,
    norm("Vanishing"): TIME,
    norm("Impending"): TIME,
    norm("Fading"): "fade",
}
KEYWORD_RULE = "R a keyword's own rule (its own counters)"
#: The counters with a rule of their own (CR 122.1a +X/+Y and -X/-Y; 122.1b keyword
#: counters, by :data:`PLAIN_KEYWORDS` and the two 122.1b names it lacks; 122.1c
#: shield; 122.1d stun; 122.1e loyalty; 122.1f poison; 122.1g defense; 122.1h
#: finality; 122.1i rad; a Saga's lore, CR 715; fading's fade and cumulative upkeep's
#: age, CR 702.32a and 702.24a) or a keyword's time counter: never a card's own fuel.
RULED_COUNTERS = frozenset(
    {
        "p1p1",
        "m1m1",
        "decayed",
        "exalted",
        "shield",
        "stun",
        "loyalty",
        "poison",
        "defense",
        "finality",
        "rad",
        "lore",
        "fade",
        "age",
        TIME,
    }
)
#: What a unit typing a read of its card's own counters names (a removal as a cost or
#: an effect, a count of them, a threshold, a trigger on one added or removed).
COUNTER_READS = frozenset(
    {"RemoveCounter", "HasCounters", "CountersOn", "PerCounter", "CounterThreshold"}
)
COUNTER_MODES = frozenset({"CounterAdded", "CounterRemoved"})
#: Energy paid (CR 107.14: "To pay {E}, a player removes one energy counter").
PAY_ENERGY = "PayEnergy"
#: The static that lets you look at the top card of your library (its mode), and
#: does nothing else: information alone, N18 (the owner's decision 154). Playing or
#: casting that card is its own unit; a static whose sentence goes on past the look
#: carries a parked clause (``unit_text.parked_clauses``) and is never read here.
LOOK_AT_TOP = "MayLookAtTopOfLibrary"
#: The instruction that shows you once what a face-down creature is, learned as the
#: static that lets you look at them is.
LOOK_AT_FACE_DOWN = "LookAtFaceDown"
#: CR 402.2's maximum hand size, removed for a player by a static (its mode).
NO_MAXIMUM_HAND_SIZE = "NoMaximumHandSize"
#: Its learned kind.
_NO_MAXIMUM = "N15"
#: The statics that give the card itself a subtype or a colour (a subtype it adds, a
#: colour it sets, a type or colour chosen as it enters): its own colour or type, N12
#: (a TYPE it adds is not here: the row does not say which type, and "it's an artifact
#: creature" is a body).
OWN_KIND_STATICS = frozenset(
    {"AddSubtype", "SetColor", "AddChosenSubtype", "AddChosenColor"}
)
#: The no-value list's keyword rows, by the keyword's name (CR 702's section): N2's
#: additional-cost kin (702.166a bargain, 702.153a casualty, 702.56a replicate,
#: 702.174a gift, 701.67a waterbend, 702.194a teamwork); N7, the day/night faces
#: (702.145a); N11 the
#: steps that unlock abilities (702.184a station, 702.171a saddle, 702.179a "start
#: your engines!", 702.195a storied: the lines they unlock stay their own units);
#: N12 devoid
#: (702.114a); N13 partner (702.124a) and companion (702.139a).
KEYWORD_NO_VALUE = {
    **{
        norm(k): "N2"
        for k in (
            "Bargain",
            "Casualty",
            "Replicate",
            "Gift",
            "Waterbend",
            "Teamwork",
            # paid in place of the card's own cost (702.96a), read on its casts
            "Overload",
            # the same (702.148a), the words in square brackets removed
            "Cleave",
            # the same (702.113a), its land a body of the paid way's
            "Awaken",
        )
    },
    **{norm(k): "N7" for k in ("Daybound", "Nightbound")},
    **{
        norm(k): "N11"
        for k in ("Station", "Saddle", "StartYourEngines", "Storied", "Bestow")
    },
    norm("Devoid"): "N12",
    # every creature type (702.73a): fit's list of the kind (``wants.CHANGELING``)
    norm("Changeling"): "N12",
    **{norm(k): "N13" for k in ("Partner", "Companion")},
}
#: The units the no-value list holds by their one typed instruction (beside the
#: glue): N7 the card turning to its other face (a Transform of itself, day and night
#: turning the daybound cards, a specialized face); N11 a Class's level (CR 717.2a)
#: and a Case's solve (720.3a); N14 becoming prepared; N16 a bare choice.
CHOOSE = "Choose"
#: Day and night turning the card's own daybound / nightbound faces (CR 702.145a): N7
#: only on a card that has such a face; on any other card (a bare "it becomes day") it
#: turns every daybound card, and stays open. Specialize is NOT on the list (the
#: specialized faces' abilities have no rows yet).
SET_DAY_NIGHT = "SetDayNight"
DAY_NIGHT_KEYWORDS = frozenset(norm(k) for k in ("Daybound", "Nightbound"))
#: The actions a line only performs for another line of its card that waits on them
#: ("Whenever you forage", "Whenever you collect evidence"): forage (CR 701.61a) and
#: collect evidence (CR 701.59a), N20; and that wait's modes.
PLAYER_ACTIONS = frozenset({"Forage", "CollectEvidence"})
ACTIONS_DONE = frozenset({"PlayerPerformedAction", "CollectEvidence"})
PREPARES = "BecomePrepared"
ONE_INSTRUCTION_NO_VALUE = {
    SET_DAY_NIGHT: "N7",
    "SetClassLevel": "N11",
    "SolveCase": "N11",
    PREPARES: "N14",
    CHOOSE: "N16",
    LOOK_AT_FACE_DOWN: "static:MayLookAtFaceDown",
}
# (U4, "can't be countered", is the protection family's link since slice P0: a link
# no number counts, with its word)


@dataclass(frozen=True)
class Rules:
    """How abilities are classed. The default is the corrected reading; ``census()``
    the census's own definitions over the same rows."""

    #: the families whose links count
    families: frozenset[str] | None = None
    #: class A needs a link reading the ability's own effect (not a payment of it)
    own_effect: bool = True
    #: a link stays on the unit it names (the census moved one whose verb another unit
    #: types: its U3)
    own_unit: bool = True
    #: a family with links and no number puts an ability in its own class L, not A
    numbers: bool = True
    #: a wait on the card's own death or leaving is no payoff wait
    self_wait_is_effect: bool = True
    #: the owner's no-value list (else the census's proposed C1 to C3)
    owner_list: bool = True
    #: an attach that gives no boost is counted on the attached card's other lines
    #: (N19): only where every one of them is read
    attach_carried: bool = True
    #: a keyword counted once: phase's duplicate dropped, and a keyword its own unit
    #: carries told by CR 702's number (else the census's U2)
    keyword_once: bool = True
    #: any link of the answering family answers for an effect, a word too: the events
    #: family's own question (which effects has no family a link for), never the meter's
    words_answer: bool = False

    @classmethod
    def census(cls) -> Rules:
        return cls(
            families=CENSUS_FAMILIES,
            own_effect=False,
            own_unit=False,
            numbers=False,
            self_wait_is_effect=False,
            owner_list=False,
            keyword_once=False,
        )


DEFAULT = Rules()


@dataclass(frozen=True)
class Ability:
    """One classed ability of a card."""

    face: str
    unit: int  # -1 for a keyword row or a card-level row
    cls: str  # A / L / B / D / N / U / E / V / X
    sub: str
    group: str
    families: str = ""
    number: float | None = None
    input: str = ""  # the A ability's best input: measured / carried / stated / unknown
    parked: bool = False  # a parked clause sits in it, whatever its class
    keyword: str = ""  # a keyword row's keyword
    #: a Z or L ability's "<family>: <status word>" of each link no number counts
    reasons: tuple[str, ...] = ()
    #: every learned kind (:data:`LEARNED`) of a line with no worth of its own yet
    kinds: tuple[str, ...] = ()
    #: whether the line has a worth today (:func:`priced`)
    worth: bool = True
    #: what an OWED line is owed (:data:`OWED`), else ``""``
    owed: str = ""
    #: the kind that files it (:data:`COUNTED_ELSEWHERE`, :data:`LEARNED`)
    key: str = ""
    #: it states a condition
    conditional: bool = False
    #: a counted or learned line's effects nobody answers for (``answers``): OPEN
    silent: tuple[str, ...] = ()
    #: the word each of :attr:`silent` has in place of a figure (``answers.word``)
    silent_words: tuple[str, ...] = ()


def _links(links: Iterable[dict], rules: Rules) -> list[dict]:
    fams = rules.families
    return [lk for lk in links if fams is None or lk["family"] in fams]


#: N6, "as it enters, choose": a replacement that types nothing but the choice (a
#: nested "pay 2 life or it enters tapped" is no bare choice: Multiversal Passage)
CHOICE_ONLY = frozenset({"Choose", "Mandatory", "SelfRef", "Random"})

#: The status of a reading the quick pass chose (the owner's decisions 74 and 75; G258:
#: a fourth status, ranked worse than stated, counted apart and upgradable).
#: The quick pass's status (``quick_pass.QUICK``: one place).
QUICK = qp.QUICK
STATED = "stated"
#: an input's rank, worst first: an ability's or card's input is its worst
WORST = (QUICK, STATED, "unknown", "carried", "measured")


def _no_value_link(lk: dict, rules: Rules) -> bool:
    """A link the owner's no-value list holds (:data:`NO_VALUE_LINKS`)."""
    if lk.get("why") == bi.NOTHING_HELD and not rules.attach_carried:
        return False
    return rules.owner_list and lk["state"] == "unsized" and lk["why"] in NO_VALUE_LINKS


def _no_value_clause(parked: list, rules: Rules) -> bool:
    """A parked clause the owner's no-value list holds (:data:`NO_VALUE_CLAUSES`), or
    one a shared read already weighs (``parked_marks.READ_BESIDE``). A row an older dump
    wrote may carry a list where the mark stands (a row of the hand-made ledger that is
    gone): no mark of today's, so the clause is unread."""
    mark = parked[2] if len(parked) > 2 else ""
    if not isinstance(mark, str):
        return False
    return mark == READ_BESIDE or (rules.owner_list and mark in NO_VALUE_CLAUSES)


#: The effects of a line that sets cards aside for a later line of its card ("search
#: your library for ... cards, exile them", "put a card exiled with this Saga into its
#: owner's hand").
_SET_ASIDE = frozenset({"ChangeZone/Exile", "SearchLibrary"})
#: A creature made no longer suspected, or kept from it.
_CLEARED = "Unsuspect"


def _standing(card: dict) -> answers.Standing:
    """Every link of the card's row, and the carriers its figures show."""
    rows = [*card["units"], *card["keywords"]]
    links = [lk for u in rows for lk in u["links"]] + list(card["unplaced"])
    return answers.Standing(links, frozenset(card.get("figured") or ()))


def _silent_words(a: Ability, u: dict, card: dict) -> tuple[str, ...]:
    """The word each silent effect of ``a`` has in place of a figure."""
    names, standing = tuple(u.get("typed") or ()), _standing(card)
    return tuple(
        answers.word(name, u["links"], names=names, standing=standing)
        for name in a.silent
    )


def _silent(
    u: dict,
    face_units: list[dict],
    kinds: tuple[str, ...] = (),
    standing: answers.Standing | None = None,
) -> tuple[str, ...]:
    """The effects of the counted or learned unit ``u`` nobody answers for
    (``answers.unanswered``; G553), with the count or the condition the parser left
    out of it."""
    others = [o for o in face_units if o is not u]
    # the line itself may pay what it gets, as it may tally its own counters
    energy = any(
        PAY_ENERGY in o["deep"] or PAY_ENERGY in o["costs"] for o in face_units
    )
    counters = any(
        o["face"] == u["face"]
        # its own line may count them too (a tally it then reads)
        and (
            COUNTER_READS & set(o["deep"])
            or (o is not u and o["mode"] in COUNTER_MODES)
        )
        for o in face_units
    )
    names = u.get("typed") or ()
    if _keeps_every_card(u):
        names = [name for name in names if name != answers.EMBLEM]  # N15's own
    if any(lk["verb"] == "HideawayConceal" for o in others for lk in o["links"]):
        # the hideaway's own link counts the play this line makes (CR 607.2a)
        names = [name for name in names if name != "CastFromZone"]
    if any(o["face"] != u["face"] and o["links"] for o in others):
        # the prepared spell's own face counts it, as the line alone is (N14)
        names = [name for name in names if name != "BecomePrepared"]
    if any(
        o["face"] == u["face"]
        and "ExiledBySource" in o["deep"]
        and any(lk["family"] == "draw" and lk["state"] == "sized" for lk in o["links"])
        for o in others
    ):
        # what the line sets aside is counted where another line hands it out
        names = [name for name in names if name not in _SET_ASIDE]
    if u["kind"] == "static" and any(
        o["face"] == u["face"] and _CLEARED in (o.get("typed") or ()) for o in others
    ):
        # "it can't become suspected" keeps what the card's other line cleared: learned
        # there, once
        names = [name for name in names if name != _CLEARED]
    if answers.COPY_AS_IT_ENTERS in names and HANDED_TRIGGER in kinds:
        # all the rest is the trigger the copy adds, learned whole
        names = [answers.COPY_AS_IT_ENTERS]
    spent = energy if "GainEnergy" in names else counters
    out = answers.unanswered(names, u["links"], spent=spent, standing=standing)
    # the line's learned kinds answer what they are made of (G568)
    mine = [LEARNED[key] for key in kinds]
    out = answers.beside_learned(
        names,
        out,
        reads={name for kind in mine for name in kind.reads},
        hands_out=any(kind.hands_out for kind in mine),
        handed=u.get("handed") or (),
    )
    # a discard under an "unless" is read beside its draw only where a link of the
    # line holds it (``Family.folds``); with none, nobody reads it
    unless = any(p[0] == PARKED_UNLESS and p[2:3] == [READ_BESIDE] for p in u["parked"])
    if unless and not any("Discard" in lk.get("folds", ()) for lk in u["links"]):
        out += ("Discard",)
    if any(p[0] == "unparsed_quantity" and len(p) == 2 for p in u["parked"]):
        out += (answers.NO_QUANTITY,)
    return out + ((answers.NO_CONDITION,) if u["conditions"] else ())


def _zero_answer(lk: dict) -> bool:
    return lk["state"] == "unsized" and lk["why"] in ZERO_ANSWERS


def _zero_input(lk: dict) -> str:
    """A zero answer's input: a reading a quick-pass row chose is QUICK, else stated."""
    return QUICK if lk["why"] in QUICK_ZEROS else STATED


def _sorted_out(reading: list[dict], rules: Rules) -> list[dict]:
    """``reading`` less the links no class or reason reads (the quick pass's Q0): a
    link listed elsewhere (:data:`LISTED_ELSEWHERE`) beside a link of another family
    not itself listed elsewhere, then a zero answer (:data:`ZERO_ANSWERS`) beside a
    link that is none. Unchanged under the census's rules."""
    if not rules.owner_list:
        return reading
    if any(lk["why"] == mu.COMBAT for lk in reading):
        # firebending a static gives: its mana is the line, the keyword its name
        reading = [lk for lk in reading if lk["why"] != bo.KEYWORD_WORD]
    out = [
        lk
        for lk in reading
        if not (
            lk["why"] in LISTED_ELSEWHERE
            and any(
                o["family"] != lk["family"] and o["why"] not in LISTED_ELSEWHERE
                for o in reading
            )
        )
    ]
    # the bestowed casting is compared whole, what the line grants in its stock: its 0
    # answers for the unit on any board, as its sized figure does (G504 R3)
    if any(
        _zero_answer(lk) and lk["why"] == bi.BESTOWED_NO_MORE for lk in out
    ) and not any(lk["state"] == "sized" for lk in out):
        return [lk for lk in out if _zero_answer(lk)]
    if all(_zero_answer(lk) for lk in out):
        return out
    return [lk for lk in out if not _zero_answer(lk)]


#: The instruction of a tap whose link names it by its own verb (``taps.TapLink``).
THE_TAP = frozenset({"SetTapState"})
#: The words of a tap another number answers: of a creature the card takes, or removes.
TAPS_NOTHING_MORE = frozenset({tap_impact.STOLEN, tap_impact.ALREADY_REMOVED})


#: "transform this enchantment, then attach it": the turn, on the attach's own line
THE_TURN = frozenset({"Transform"})


def _only_the_move(
    excused: list[dict],
    effects: list[str] | None,
    *,
    cr: str,
    parked: bool,
    statics: Iterable[str] = (),
) -> bool:
    """Whether a unit whose every link the number reads is on the no-value list types
    nothing but their move (:data:`MOVE_WRAPPERS`, :data:`KEYWORD_COUNTERS`) and holds
    no parked clause: a payoff in the same unit (Death to Our Enemies' damage after
    its own sacrifice, The Great Work's chapter before it turns) keeps it open. A
    keyword row (no effects of its own) is the keyword's links alone."""
    if parked:
        return False
    if effects is None:
        return True
    allowed = {lk["verb"] for lk in excused} | MOVE_WRAPPERS
    if all(lk["why"] == ci.NOT_CHEAPER for lk in excused):
        allowed |= OTHER_COST_PERMISSIONS  # plot's and madness's own instruction
    # (the sacrifice of the card itself, its price, beside it: Treasure Vault)
    made = [lk for lk in excused if lk["why"] != ITS_OWN_END]
    if made and all(lk["why"] == mu.NO_NET for lk in made):
        allowed |= FILTER_MAKES
        if set(statics) == GRANTED_ABILITY:
            allowed |= FILTER_GRANTS
    if all(lk["why"] == mu.ABOVE_ITS_PRICE for lk in excused):
        allowed |= FLIPPED_FOR
    if all(lk["why"] in TAPS_NOTHING_MORE for lk in excused):
        allowed |= THE_TAP
    if any(lk["why"] == sv.NEVER_LEAVES for lk in excused):
        allowed |= THE_TAP  # "Tap it.", read beside the save (``effect_events``)
    if all(lk["why"] == ar.ITSELF_NO_CREATURE for lk in excused):
        allowed |= BODY_TAKEN_OFF
    if all(lk["why"] == ck.NO_SECOND_COPY for lk in excused):
        allowed |= {SEARCH}  # the search that finds none, on a line that puts one out
    if all(lk["why"] == bi.TURNED_OVER for lk in excused):
        allowed |= THE_TURN
    if SEARCH in allowed:
        allowed |= SEARCH_TAIL
    if cr and section(cr) in KEYWORD_SECTIONS:
        allowed |= KEYWORD_COUNTERS
    return set(effects) <= allowed


def _worst(inputs: Iterable[str]) -> str:
    got = {i or "unknown" for i in inputs}
    return next((s for s in WORST if s in got), "unknown")


#: What a land's own mana ability types beyond the land drop it reads: its mana, or a
#: fetch's search, move and shuffle. A unit typing anything else (a destroy, a win,
#: counters, an untap) holds text the land drop does not read.
LAND_DROP_EFFECTS = frozenset({"Mana", "SearchLibrary", "ChangeZone", "Shuffle"}) | GLUE


def _a_class(
    links: list[dict],
    rules: Rules,
    effects: list[str] | None = None,
    *,
    cr: str = "",
    parked: bool = False,
    origin: str = "",
    into_library: bool = False,
    statics: Iterable[str] = (),
) -> tuple[str, str, str, float, str] | None:
    """(cls, sub, families, number, input) for a unit's links, or ``None``. A: a
    link reading the ability's own effect with a number that counts it (sized, a
    count-once reading included), the input the WORST of those links'; G: only a
    land's own mana, 0 by the mana number's definition; Z: links whose number does
    not count them (not counted, 0, or a status word); L: links of a family with no
    number yet; N: links the no-value list holds alone (:data:`NO_VALUE_LINKS`). The
    census's rules took any link as A."""
    if not links:
        return None
    reading = (
        [lk for lk in links if lk["role"] != "cost"] if rules.own_effect else links
    )
    # a cut of the ability that turns the card over is read in its turning: the line is
    # what it does
    reading = [lk for lk in reading if lk["why"] != ci.OWN_TURNING_CUT]
    if not reading:
        return None
    reading = _sorted_out(reading, rules)
    if (
        rules.owner_list
        and all(_zero_answer(lk) for lk in reading)
        and (
            _only_the_move(links, effects, cr=cr, parked=parked, statics=statics)
            or (not parked and {lk["why"] for lk in reading} <= _ZERO_BESIDE)
        )
    ):
        # every link reads 0 as its number's own answer and the unit's links (of any
        # role) type every effect it has: counted (the Q0 batch). One of
        # :data:`_ZERO_BESIDE` beside another effect is counted as one of its own is,
        # and the other effect is asked for by name (:func:`_silent`)
        fams = ",".join(sorted({lk["family"] for lk in reading}))
        why = min(lk["why"] for lk in reading)
        return A, f"{ZERO}: {why}", fams, 0.0, _worst(map(_zero_input, reading))
    excused = [lk for lk in reading if _no_value_link(lk, rules)]
    rest = [lk for lk in reading if not _no_value_link(lk, rules)]
    if excused and rest:
        reading = rest
    elif excused and _only_the_move(excused, effects, cr=cr, parked=parked):
        key = min(NO_VALUE_LINKS[lk["why"]] for lk in excused)
        if key == "N1e" and origin == "ability":
            key = "N1s"  # a sacrifice its owner pays for: fuel, never a drawback
        elif key == "N1e" and into_library:
            key = "N1t"
        fams = ",".join(sorted({lk["family"] for lk in excused}))
        cls, sub = _filed(key)
        return cls, sub, fams, 0.0, ""
    if (
        effects
        and all(lk["why"] == YOURS_GIVEN_UP for lk in reading)
        and not set(effects) <= {lk["verb"] for lk in reading} | MOVE_WRAPPERS
    ):
        # what is given up is read, what it is given up for is not ("you may sacrifice
        # an artifact. If you do, copy that spell" — Mica, Reader of Ruins): the unit
        # is its unread effect's, as a cost's is
        return None
    numbered = (
        [lk for lk in reading if lk["state"] != "no number"]
        if rules.numbers
        else reading
    )
    fams = ",".join(sorted({lk["family"] for lk in reading}))
    if not numbered:
        return L, f"L {fams} link (no number)", fams, 0.0, ""
    total = sum(lk["value"] or 0.0 for lk in numbered)
    sized = [lk for lk in numbered if lk["state"] == "sized"]
    best = _worst(lk["input"] for lk in sized)
    if not sized:
        why = min(lk["why"] or "0" for lk in numbered)
        if not rules.numbers:  # the census: any link is A
            return A, f"A-zero: {why}", fams, total, best
        if (
            all(lk["why"] == LAND_DROP for lk in numbered)
            and set(effects or ()) <= LAND_DROP_EFFECTS
        ):
            return G, f"G {LAND_DROP}", fams, total, ""
        return Z, f"Z its number does not count it: {why}", fams, total, ""
    if all(lk["once"] for lk in sized):
        return A, f"A-once: {sized[0]['once']}", fams, total, best
    return A, "A", fams, total, best


BODY = "body"  # the row's kind (its keyword field)
#: the creature-body family's name (``body_presence``; the token links are "body")
PRESENCE = "presence"


def _body(card: dict, rules: Rules) -> Ability | None:
    """A creature card's printed body as one row of its own (no ability unit carries
    it): A where the body family's number sizes it (its input the number's status:
    measured, or carried off the board it was measured on), Z with its reason word
    where it is unread (a drawback, a star size, a Vehicle)."""
    b = card.get("body")
    if not b or (rules.families is not None and PRESENCE not in rules.families):
        return None
    if b["status"] != "unread" and (b["value"] > 0 or b.get("answer")):
        # a body worth no more than the creatures tapped for it: 0 is the answer
        sub = "A" if b["value"] > 0 else f"{ZERO}: {b['answer']}"
        return Ability(
            b["face"], -1, A, sub, A, PRESENCE, b["value"], b["status"], keyword=BODY
        )
    why = f"{PRESENCE}: {b['unread'] or '0'}"
    sub = f"Z its number does not count it: {why}"
    return Ability(
        b["face"], -1, Z, sub, sub, PRESENCE, 0.0, "", keyword=BODY, reasons=(why,)
    )


#: The sub of a haste row covered by its arrival-turn attack on a body the
#: presence leaves unread (body slice 4's fix round: it sacrifices itself after
#: the attack).
ARRIVAL_ON_UNREAD_BODY = (
    "A presence: the arrival-turn attack (its body unread: it sacrifices itself)"
)


def _body_keyword(
    card: dict, body: Ability | None, face: str, kw: str
) -> Ability | None:
    """A printed keyword row the creature-body family answers, or None.

    Covered (A, the body's family): flying or reach where the body's kind reads it
    (slice 1), and a measured keyword the body number prices (slice 2: the worker's
    ``body.keywords``, read from ``body_presence.keyword_columns``, the number's own
    set), its input the keyword's own: stated where a turn the copy can be out reads
    a band at its cautious end, else the body's (measured, or carried off the board
    it was measured on). Printed lifelink is one of them (the owner's "measured
    figure alone"); a lifelink the card grants, or a combat-damage life trigger, is
    another unit's row and stays the life family's. Printed haste is covered by its
    arrival-turn attack where that prices it above 0 (slice 4), its input the
    attack's own status (slice 4b: measured or carried, stated for menace),
    also on a body left unread only because it sacrifices itself (the worker's
    ``body.arrival``; :data:`ARRIVAL_ON_UNREAD_BODY`).
    Not covered (Z, with its reason word): a haste that attack prices at 0 or
    leaves unread (the rule's word), and every keyword it knows on a body it leaves
    unread (a drawback, a star or X size: the body's reason word). A
    keyword the card only names counts as printed: phase's keyword list is the
    record's and the tree cannot tell them apart (the body slice 2 amendment's
    stop). Every other keyword row is not the body family's."""
    b = card.get("body")
    if body is None or not b:
        return None
    back = b.get("back")
    if back and face == back["face"]:
        b, body = back, replace(body, face=face)
    if face != body.face:
        return None
    n = norm(kw)
    if body.cls == A:
        if n in ("flying", "reach") and b.get(n):
            return replace(body, unit=-1, keyword=kw)
        status = (b.get("keywords") or {}).get(n)
        if status:
            return replace(body, unit=-1, keyword=kw, input=status)
    status = (b.get("arrival") or {}).get(n)
    if status:
        # a haste priced by its arrival-turn attack on a body left unread (it
        # sacrifices itself after the attack): the row says so
        return Ability(
            face,
            -1,
            A,
            ARRIVAL_ON_UNREAD_BODY,
            ARRIVAL_ON_UNREAD_BODY,
            PRESENCE,
            None,
            status,
            keyword=kw,
        )
    zero = (b.get("keyword_zeros") or {}).get(n)
    if zero:
        sub = f"{ZERO}: {zero}"
        return Ability(face, -1, A, sub, A, PRESENCE, 0.0, STATED, keyword=kw)
    why = (b.get("keyword_reasons") or {}).get(n)
    if why:
        sub = f"Z its number does not count it: {why}"
        return Ability(
            face, -1, Z, sub, sub, PRESENCE, 0.0, "", keyword=kw, reasons=(why,)
        )
    return None


#: The flash ambush's family (``families.CARD_FAMILIES``, the owner's decision 66): the
#: card row's key and the families field of the keyword row it answers.
AMBUSH = "ambush"
_FLASH = "flash"
#: phase's property of the creature an Aura enchants.
HOST = "EnchantedBy"


def _into_library(u: dict) -> bool:
    """Its own move puts it into a library."""
    return "PutAtLibraryPosition" in u["effects"] or any(
        m[1] == "Library" for m in u["moves"]
    )


def _ambush_keyword(card: dict, face: str, kw: str, rules: Rules) -> Ability | None:
    """A printed flash row the flash ambush answers (the owner's decision 66), or
    None: A where its number sizes the card on the board the row was read on (its
    input the number's status: stated), Z with its word where M-F's population
    leaves the card out (a noncreature, a body whose kill another number counts, a
    countering link, a star or X body)."""
    a = card.get(AMBUSH)
    if not a or norm(kw) != _FLASH or face != a["face"]:
        return None
    if rules.families is not None and AMBUSH not in rules.families:
        return None
    if a["status"] != "unread" and a["value"] > 0:
        return Ability(face, -1, A, "A", A, AMBUSH, a["value"], a["status"], keyword=kw)
    creature_back = face != card.get("name", "").split(" // ")[0] and card.get(
        "back_creature"
    )
    if rules.owner_list and a["word"] == am.NONCREATURE and not creature_back:
        return _learned_line(face, -1, "flash", keyword=kw)
    if rules.owner_list and a["word"] in ZERO_ANSWERS:
        sub = f"{ZERO}: {a['word']}"
        status = _zero_input({"why": a["word"]})
        return Ability(face, -1, A, sub, sub, AMBUSH, 0.0, status, keyword=kw)
    why = f"{AMBUSH}: {a['word'] or '0'}"
    sub = f"Z its number does not count it: {why}"
    return Ability(face, -1, Z, sub, sub, AMBUSH, 0.0, "", keyword=kw, reasons=(why,))


def _learned_line(
    face: str, unit: int, key: str, *, keyword: str = "", conditional: bool = False
) -> Ability:
    cls, sub = _filed(key)
    return Ability(
        face,
        unit,
        cls,
        sub,
        sub,
        keyword=keyword,
        kinds=(key,),
        key=key,
        worth=False,
        conditional=conditional,
    )


#: The learned kind of a combat keyword or "can't be blocked" on a land that nothing of
#: its own card makes a creature (CR 508.1a, 509.1a: creatures attack and block).
NO_BODY = "N26"
COMBAT_KEYWORDS = frozenset(
    norm(k)
    for k in (
        "Vigilance",
        "Flying",
        "Reach",
        "Menace",
        "Trample",
        "Haste",
        "Lifelink",
        "Deathtouch",
        "First Strike",
        "Double Strike",
    )
)


def _waits_for_a_body(card: dict, face: str, keyword: str) -> bool:
    """Whether ``keyword`` stands on a front face that is a land no ability of the card
    makes a creature (Rumble Arena's vigilance)."""
    return (
        keyword in COMBAT_KEYWORDS
        and bool(card.get("land"))
        and face == card["name"].partition(" // ")[0]
        and not any(u.get("animates") for u in card["units"])
    )


def _own_flash(u: dict) -> bool:
    """A line of a card that is no creature, instant or sorcery that lets the card
    itself be cast at instant speed under a condition (Dragon Grip): phase types a cast
    with no card named."""
    return (
        u["origin"] == "ability"
        and u["kind"] == "Spell"
        and [t for t in u["effects"] if t not in GLUE] == ["CastFromZone"]
        and "Any" in u["deep"]
        and not {"Creature", "Instant", "Sorcery"} & set(u.get("types") or ())
    )


#: "You may activate exhaust abilities as though they haven't been activated".
ONCE_MORE = "ActivateAsThoughUnactivated"


#: "You may play a card from exile with a collection counter on it if it was exiled by
#: an ability you controlled".
PLAYS_ITS_MARKED = "LinkedCollectionCounterPlayPermission"
MARKED = answers.MARKED


def _plays_its_marked(u: dict, face_units: list[dict]) -> bool:
    """Whether a permission to play the cards another line of the card exiles and marks
    stands beside that line's figure, which counts those cards (CR 607.2a)."""
    return u["mode"] == PLAYS_ITS_MARKED and any(
        MARKED in o["typed"]
        and any(lk["family"] == "draw" and lk["state"] == "sized" for lk in o["links"])
        for o in face_units
    )


def _uses_its_own_again(u: dict, face_units: list[dict]) -> bool:
    """Whether a permission to use exhaust abilities once more (CR 702.177a) stands on
    a card whose own exhaust line has a figure by its own counted uses (G825 (1)): the
    log counted the second use there. A card with the permission alone stays open."""
    return u["mode"] == ONCE_MORE and any(
        o["origin"] == "ability"
        and "Exhaust" in o["deep"]
        and o.get("counted")
        and any(lk["state"] == "sized" for lk in o["links"])
        for o in face_units
    )


#: The card itself cast again, from a graveyard or from exile.
ITSELF_AGAIN = "static:GraveyardCastPermission/self"


def _again_by_its_keyword(card: dict, u: dict, rules: Rules) -> Ability | None:
    """The line that lets the card be cast from the graveyard by a keyword whose second
    cast has a number ("using its warp ability"): the casts it allows are among those
    that number counts, so it is that number's; ``None`` where there is none."""
    answered = _second_cast_keyword(card, u["face"], str(u.get("variant") or ""), rules)
    if answered is None or answered.cls != A:
        return None
    return replace(answered, unit=u["unit"], keyword="")


def _learned_static(u: dict) -> str:
    """The learned kind of a static or a replacement that changes the rules while
    in play (``learned_lines.json``' ``statics``), or ``""``. Read ahead is a
    Saga's choice alone (CR 702.155a); a damage replacement that prevents is a
    shield, the protection family's."""
    if u["origin"] not in ("static", "replacement"):
        return ""
    group = _e_group(u)
    if u.get("variant") == "unread":
        return ""
    if group == "static:CantBeBlocked" and u["affected"] == "SelfRef":
        types = set(u.get("types") or ())
        return NO_BODY if types == {"Land"} else ""  # its own body's
    if group == "static:GraveyardCastPermission" and u["affected"] == "SelfRef":
        return ITSELF_AGAIN
    if u.get("variant") == TAPPED and {"Creature", "Land"} & set(u.get("types") or ()):
        return ""  # its body's to read; a land's is the mana number's
    if group == "replacement:Choose" and "Saga" not in (u.get("subtypes") or ()):
        return ""
    if group == "replacement:DamageDone" and u.get("shield"):
        return ""
    table = learned_table()["statics"]
    variant = u.get("variant") or ""
    return table.get(f"{group}/{variant}" if variant else group, table.get(group, ""))


#: ``families._static_variant``'s name for a permanent that enters tapped.
TAPPED = "tapped"
#: and for the card's own body exiled instead of going to a graveyard.
EXILED = "exiled"
#: and for counters you get yourself, {E} among them (CR 107.14), not a permanent's.
YOU_GET = "you get"
#: The other way to cast a face that gives it flash on a condition or at a price
#: (phase's casting option).
FLASH_OPTION = "AsThoughHadFlash"
#: The other cost a face may be cast for (CR 118.9; phase's casting option).
OTHER_COST = "AlternativeCost"


#: The second cast's family (``families.CARD_FAMILIES``, the owner's decision 83):
#: the card row's key and the families field of the keyword row it answers.
SECOND_CAST = "second cast"
SECOND_CAST_KINDS = frozenset(ct.SECOND_CAST_COSTS) | frozenset(ct.SECOND_CAST_WORDS)


def _second_cast_keyword(
    card: dict, face: str, kw: str, rules: Rules
) -> Ability | None:
    """A printed keyword row that casts the card a second time (flashback,
    escape, ...), answered by the second cast's number (the owner's decision 83),
    or None: A where some family's figure read again is not 0 (its input the
    quick pass), Z with its word where the second cast reads nothing."""
    a = card.get(SECOND_CAST)
    if not a or norm(kw) not in SECOND_CAST_KINDS or face != a["face"]:
        return None
    if norm(kw) != norm(a["keyword"]):
        return None
    if rules.families is not None and SECOND_CAST not in rules.families:
        return None
    if a["status"] != "unread" and a["value"] > 0:
        return Ability(face, -1, A, "A", A, SECOND_CAST, a["value"], QUICK, keyword=kw)
    if rules.owner_list and a["word"] in ZERO_ANSWERS:
        sub = f"{ZERO}: {a['word']}"
        status = _zero_input({"why": a["word"]})
        return Ability(face, -1, A, sub, sub, SECOND_CAST, 0.0, status, keyword=kw)
    why = f"{SECOND_CAST}: {a['word'] or '0'}"
    sub = f"Z its number does not count it: {why}"
    return Ability(
        face, -1, Z, sub, sub, SECOND_CAST, 0.0, "", keyword=kw, reasons=(why,)
    )


def _type_rule(u: dict) -> bool:
    """A replacement that puts the counter a card type's own rule gives
    (``TYPE_RULE_COUNTERS``) on the card itself, on a face of that type; or a Siege's
    intrinsic exile (CR 310.12b): a trigger on a defense counter's removal, on a Siege
    face, typing only the exile of the card itself and its cast
    (:data:`SIEGE_EFFECTS`)."""
    if (
        u["origin"] == "trigger"
        and u["mode"] == "CounterRemoved"
        and "Battle" in (u.get("types") or ())
        and "Siege" in (u.get("subtypes") or ())
        and bool(u["moves"])
        and all(m[1] == "Exile" and m[2] == "SelfRef" for m in u["moves"])
        and set(u["effects"]) <= SIEGE_EFFECTS
    ):
        return True
    if u["origin"] != "replacement" or u["effects"] != ["PutCounter"]:
        return False
    if "SelfRef" not in u["deep"] or len(u.get("counters") or ()) != 1:
        return False
    rule = TYPE_RULE_COUNTERS.get(str(u["counters"][0]).lower())
    if rule is None:
        return False
    field, name = rule
    have = u.get("subtypes") if field == "subtype" else u.get("types")
    return name in (have or ())


#: The keywords that let a card be cast for another price and with another end than its
#: printed cast (blitz, CR 702.152a; dash, CR 702.109a; fuse, both halves in one cast at
#: both prices, CR 702.102a): the printed cast carries every number; that the other cast
#: is there is learned.
_FUSE = "fuse"
#: Its row on the second half.
SAID_ON_BOTH = "R the same keyword on the card's other half"
_OTHER_CASTS: frozenset[str] = frozenset({"blitz", "dash", _FUSE})


def _other_cast_keyword(card: dict, face: str, kw: str, rules: Rules) -> Ability | None:
    if not rules.owner_list or norm(kw) not in _OTHER_CASTS:
        return None
    if norm(kw) == _FUSE and face != card.get("name", "").split(" // ")[0]:
        # both halves print it, for the one cast of the two together
        return Ability(face, -1, R, SAID_ON_BOTH, SAID_ON_BOTH, keyword=kw)
    return _learned_line(face, -1, "another cast", keyword=kw)


def _keyword_rule(u: dict, printed: set[str]) -> bool:
    """A counter keyword's own rule (:data:`KEYWORD_OWN_COUNTERS`): a unit carrying its
    "CR 702.N" marker that types only the counter's move (the upkeep removal, "enters
    with N time counters"), or impending's "isn't a creature" static; or, with no
    marker, a unit typing only that keyword's counter put on the card itself on a face
    that prints the keyword (suspend's exile with N time counters)."""
    eff = [t for t in u["effects"] if t not in GLUE]
    marked = KEYWORD_SECTIONS.get(section(u["cr"])) if u["cr"] else None
    if marked is not None and norm(marked) in KEYWORD_OWN_COUNTERS:
        if eff and set(eff) <= KEYWORD_COUNTERS:
            return True
        if norm(marked) == norm("Suspend") and eff == ["CastFromZone"]:
            return "SelfRef" in u["deep"]  # the last counter gone: its own cast
        return u["origin"] == "static" and u["statics"] == ["RemoveType"]
    kinds = [str(c).lower() for c in u.get("counters") or ()]
    return (
        eff == ["PutCounter"]
        and "SelfRef" in u["deep"]
        and any(
            [KEYWORD_OWN_COUNTERS[k]] == kinds
            for k in printed & set(KEYWORD_OWN_COUNTERS)
        )
    )


#: The families that count a card taken from among those a card exiled.
_TAKES_EXILED = frozenset({"draw", "enters"})


#: Cards exiled from the top of a library and nothing else: one, a number, or "until
#: they exile a nonland card".
_TOP_EXILED = (["ExileTop"], ["ExileFromTopUntil"])
#: What an instruction types that chooses among the cards the card itself exiled.
CHOOSE_EXILED = frozenset({"ChooseFromZone", "ExiledBySource"})
#: The same instruction whole: it chooses one of them and the card remembers which.
_CHOOSES_ONE = ["ChooseFromZone", "RememberCard"]


def _fuel(u: dict, face_units: list[dict]) -> bool:
    """Fuel for its own ability (decision 84; N10): a unit typing only counters put on
    the card itself, of a kind with no rule of its own (:data:`RULED_COUNTERS`), that
    another unit of its face reads (:data:`COUNTER_READS`, :data:`COUNTER_MODES`); or
    only energy given (CR 107.14) that another unit of the card pays; or only cards
    exiled from a library that another unit of the card takes from."""
    eff = [t for t in u["effects"] if t not in GLUE]
    others = [o for o in face_units if (o["face"], o["unit"]) != (u["face"], u["unit"])]
    if eff == ["GainEnergy"]:
        return any(PAY_ENERGY in o["deep"] or PAY_ENERGY in o["costs"] for o in others)
    if eff in _TOP_EXILED:
        # cards exiled "with ~" for another line of the card to play or take (CR
        # 607.2a): that line counts them
        return any(
            ("ExiledBySource" in o["deep"] or o["mode"] == "ExileCastPermission")
            and any(lk["family"] in _TAKES_EXILED for lk in o["links"])
            for o in others
        )
    if u.get("typed") == ["ChangeZone/Exile"] and "TriggeringSource" in u["deep"]:
        # the card that died, exiled for the line that chooses one of those
        return any(CHOOSE_EXILED.issubset(o["deep"]) for o in others)
    counters = u.get("counters") or ()
    if eff != ["PutCounter"] or "SelfRef" not in u["deep"] or not counters:
        return False
    for c in counters:
        kind = str(c).lower()
        if kind in RULED_COUNTERS or norm(kind) in PLAIN_KEYWORDS or "/" in kind:
            return False
    return any(
        o["face"] == u["face"]
        and (COUNTER_READS & set(o["deep"]) or o["mode"] in COUNTER_MODES)
        for o in others
    )


def _z_reasons(links: list[dict], rules: Rules) -> tuple[str, ...]:
    """A Z or L ability's links no number counts, each as "<family>: <word>": the
    word its number gives (not counted, 0, a family's status word), or, for a family
    with facts and no number, the word its registry row gives a link by kind (the
    boosts': "boost: counters")."""
    own = [lk for lk in _links(links, rules) if lk["role"] != "cost"]
    if own:
        own = _sorted_out(own, rules)
    # a no-value link is no reason beside another link; alone (its unit types more
    # than its move: ``_only_the_move``) it keeps its word
    own = [lk for lk in own if not _no_value_link(lk, rules)] or own
    return tuple(
        sorted(
            {
                f"{lk['family']}: {lk['why'] or '0'}"
                for lk in own
                if (
                    lk["state"] == "unsized"
                    or (lk["state"] == "no number" and lk["why"])
                )
            }
        )
    )


def _e_group(u: dict) -> str:
    """The census's E groups, by phase's names."""
    eff = [t for t in u["effects"] if t not in GLUE]
    if u["origin"] == "static":
        st = [t for t in u["statics"] if t]
        return "static:" + (u["mode"] or "?") + ("/" + st[0] if st else "")
    if u["origin"] == "replacement":
        return "replacement:" + (
            eff[0] if eff else (u["repl_event"] or u["mode"] or "?")
        )
    if eff:
        if eff[0] == "GenericEffect" and u["statics"]:
            return "effect:GenericEffect/" + u["statics"][0]
        return "effect:" + eff[0]
    if u["statics"]:
        return "effect:-/" + u["statics"][0]
    if u["mode"]:
        return ("trigger-mode:" if u["origin"] == "trigger" else "mode:") + u["mode"]
    return "other:" + u["origin"]


#: The word of a static or a replacement no family reads (the owner's decision 82:
#: it stays uncovered; the generic events family reads effects only).
STATIC_NO_FAMILY = "E a static no family reads"


#: The word of a damage line whose source and target the tree both leaves out
#: (G480 (c)): whose damage it raises is unread.
ADDED_UNREAD = "E a copy's added ability is unread"
#: and the learned kind of a triggered ability it adds.
HANDED_TRIGGER = "static:Continuous/GrantTrigger"
SIDE_UNREAD = "E who deals the damage and who takes it is left out of the tree"


def _e_sub(u: dict) -> str:
    """An E unit's sub: :data:`SIDE_UNREAD`, else :data:`STATIC_NO_FAMILY` for a
    static or a replacement."""
    if u.get("variant") == "unread":
        return SIDE_UNREAD
    return STATIC_NO_FAMILY if u["origin"] in ("static", "replacement") else E


def _no_value(
    u: dict,
    rules: Rules,
    face_units: list[dict] | None = None,
    *,
    day_night: bool = False,
) -> tuple[str, str] | None:
    """(class, sub) of a unit on the no-value list or one that needs a reading, by
    structure (``face_units``: the card's units, for :func:`_fuel`)."""
    eff = [t for t in u["effects"] if t not in GLUE]
    if not u["effects"] and not u["statics"] and u["costs"]:
        if rules.owner_list:
            return _filed("N2")
        return "C", "C3 cost only"
    if u.get("variant") == "freed" and rules.owner_list:
        return _filed("N27")
    self_static = u["origin"] == "static" and u["affected"] == "SelfRef"
    # a restriction on the card itself is a permanent's: an instant's or sorcery's
    # "can't attack" static is a rule it sets for the game, never the card's own
    permanent = not {"Instant", "Sorcery"} & set(u.get("types") or ())
    if (
        self_static
        and permanent
        and not u["statics"]
        and RESTRICTION.match(u["mode"] or "")
    ):
        return _filed("N1") if rules.owner_list else ("C", "C2 restriction on itself")
    if not rules.owner_list:
        if (
            u["origin"] == "static"
            and "Flash" in (u["mode"] or "")
            and not u["statics"]
        ):
            return "C", "C1 timing permission"
        if (
            u["origin"] == "static"
            and u["mode"] == "CantBeBlockedExceptBy"
            and u["affected"] == "SelfRef"
        ):
            return "C", "C2 restriction on itself"  # the census's list held this one
        if (
            u["origin"] == "replacement"
            and set(eff) <= TAP_ONLY
            and TAP_ONLY & set(u["deep"])
            and "SelfRef" in u["deep"]
        ):
            return "C", "C2 restriction on itself (enters tapped)"
        return None
    selfexile = [m for m in u["moves"] if m[1] == "Exile" and m[2] == "SelfRef"]
    if (
        u["origin"] == "ability"
        and u["kind"] == "Spell"
        and eff == ["ChangeZone"]
        and selfexile
        and set(u["deep"]) <= {"ChangeZone", "SelfRef"}
    ):
        return _filed("N3")
    if (
        u["origin"] == "replacement"
        and u["repl_event"] == "Discard"
        and eff == ["ChangeZone"]
        and selfexile
        and KEYWORD_SECTIONS.get(section(u["cr"])) == "Madness"
    ):
        return _filed("N4")
    if (
        u["origin"] == "replacement"
        and "Choose" in u["deep"]
        and set(u["deep"]) <= CHOICE_ONLY
    ):
        return _filed("N6")
    if self_static and u["statics"] == ["AddAllCreatureTypes"]:
        return _filed("N12")
    key = _no_value_kind(
        u, eff, face_units or [], self_static=self_static, day_night=day_night
    )
    return _filed(key) if key else None


def _ends_its_exile(u: dict, eff: list[str], face_units: list[dict]) -> bool:
    """Whether a unit is the second half of an older exile effect ("When this leaves the
    battlefield, return the exiled card", Journey to Nowhere), whose first half the
    removal number reads until the card leaves, as the one-line form's (CR 610.3)."""
    if u["mode"] == "CounterAdded":
        # a Saga's later chapter returns it ("Return the exiled card")
        return (
            eff == ["ChangeZone"]
            and "TrackedSet" in u["deep"]
            and any(
                lk.get("back") == CHAPTERS for one in face_units for lk in one["links"]
            )
        )
    return (
        u["origin"] == "trigger"
        and u["mode"] == "LeavesBattlefield"
        and eff == ["ChangeZoneAll"]
        and {"ExiledBySource", "SelfRef"} <= set(u["deep"])
        and any(
            lk.get("back") == "until_leaves"
            for unit in face_units
            for lk in unit["links"]
        )
    )


def _turns_over(u: dict) -> bool:
    """Whether a unit only turns the card to its other face, now or at a later step
    (CR 701.27a), or returns it that way as it dies, whatever it waits on: the other
    face's lines carry it."""
    if u.get("back_turned"):
        return True
    eff = {t for t in u["effects"] if t not in GLUE}
    # "transform this land, then untap it": it stands ready to attack
    readied = eff == {"Transform", "SetTapState"} and "SetTapState/Untap" in u["typed"]
    # "remove an ice counter from it. Then if it has none, transform it": the step to it
    readied = readied or eff == {"Transform", "RemoveCounter"}
    return (
        "Transform" in eff
        and (eff <= {"Transform"} | MOVE_WRAPPERS or readied)
        and "SelfRef" in u["deep"]
        and bool(u.get("turns_itself", True))
    )


def _no_value_kind(
    u: dict,
    eff: list[str],
    face_units: list[dict],
    *,
    self_static: bool,
    day_night: bool = False,
) -> str:
    """The quick pass's no-value kinds read off a unit's structure (Q0; the owner's
    decisions 84 and 85 and the coordinator's kin, decision 88), or ``""``: the card
    turning to its other face (a Transform of itself, whatever optional payment it
    waits on: N7), its own death or exile putting it into its library (N1), a unit of
    one instruction (:data:`ONE_INSTRUCTION_NO_VALUE`), fuel for its own ability
    (:func:`_fuel`, N10), its own subtype or colour (:data:`OWN_KIND_STATICS`, N12),
    no maximum hand size (CR 402.2, N15), a look at your library's top card
    (:data:`LOOK_AT_TOP`, N18)."""
    if _turns_over(u):
        return "N7"
    if _ends_its_exile(u, eff, face_units):
        return EXILE_ENDS
    if (
        u["origin"] == "trigger"
        and u["mode"] == "ChangesZone"
        and eff == ["PutAtLibraryPosition"]
        and "SelfRef" in u["deep"]
        and not u.get("optional")
    ):
        # (an OPTIONAL tuck is an upside after the card's stay: not this kind, G281.5)
        return "N1t"
    if (
        len(set(eff)) == 1
        and eff[0] in ONE_INSTRUCTION_NO_VALUE
        and not (eff[0] == CHOOSE and u["origin"] == "replacement")
        and (day_night or eff[0] != SET_DAY_NIGHT)
        # (another creature prepared: that card's spell, which no face here counts)
        and (eff[0] != PREPARES or "SelfRef" in u["deep"])
    ):
        # (a choice as it enters is N6's, bare or not: never N16)
        return ONE_INSTRUCTION_NO_VALUE[eff[0]]
    if _fuel(u, face_units):
        return "N10"
    if _uses_its_own_again(u, face_units):
        return "N29"
    if _plays_its_marked(u, face_units):
        return "N30"
    if eff == _CHOOSES_ONE and any("ChosenCard" in o["deep"] for o in face_units):
        return ONE_INSTRUCTION_NO_VALUE[CHOOSE]
    if (
        len(eff) == 1
        and eff[0] in PLAYER_ACTIONS
        and any(
            o["face"] == u["face"] and o["mode"] in ACTIONS_DONE for o in face_units
        )
    ):
        return "N20"
    if self_static and u["statics"] and set(u["statics"]) <= OWN_KIND_STATICS:
        return "N12"
    if u["origin"] == "static" and u["mode"] == NO_MAXIMUM_HAND_SIZE:
        return "N15"
    if u["origin"] == "static" and u["mode"] == LOOK_AT_TOP and not eff:
        return "N18"
    # an emblem whose only content is that static (CR 114.1; CR 402.2)
    emblem = u.get("emblem") or []
    if eff == ["CreateEmblem"] and emblem and set(emblem) == {NO_MAXIMUM_HAND_SIZE}:
        return "N15"
    return ""


def _place(card: dict, rules: Rules) -> dict[tuple[str, int], list[dict]]:
    """Each face unit's links. With ``own_unit`` a link stays where its family put it;
    without, the census's U3: a link whose verb its unit does not type goes to the first
    unit of the face that types it."""
    face_units = [u for u in card["units"] if u["is_face"]]
    out: dict[tuple[str, int], list[dict]] = {
        (u["face"], u["unit"]): _links(u["links"], rules) for u in face_units
    }
    if rules.own_unit:
        return out
    moved: dict[tuple[str, int], list[dict]] = defaultdict(list)
    for u in face_units:
        for lk in out[(u["face"], u["unit"])]:
            verb = lk["verb"]
            dest = u
            if verb and verb not in u["deep"]:
                dest = next(
                    (
                        o
                        for o in face_units
                        if o["face"] == u["face"] and verb in o["deep"]
                    ),
                    u,
                )
            moved[(dest["face"], dest["unit"])].append(lk)
    return {k: moved.get(k, []) for k in out}


#: What increment's trigger holds and no other clause of a cast trigger that puts a
#: counter does: the mana spent on the spell against the card's own power and
#: toughness (CR 702.191a).
INCREMENT_TAGS = frozenset({"ManaSpentToCast", "Power", "Toughness", "SelfRef"})


def _carriers(face_units: list[dict], keywords: set[tuple[str, str]]) -> dict:
    """(face, keyword) -> the unit key of the face unit phase built for that printed
    keyword: its "CR 702.N" marker names the keyword's section; the static that gives
    every creature type (changeling); a unit of costs alone (a kicker's cost line); a
    unit whose one instruction is the keyword's own (encore); partner with's search and
    mobilize's attack trigger, which phase writes with no mark."""
    out: dict[tuple[str, str], tuple[str, int]] = {}
    for u in face_units:
        key = (u["face"], u["unit"])
        names = []
        if u["cr"] and section(u["cr"]) in KEYWORD_SECTIONS:
            names.append(KEYWORD_SECTIONS[section(u["cr"])])
        if (
            u["origin"] == "static"
            and u["affected"] == "SelfRef"
            and u["statics"] == ["AddAllCreatureTypes"]
        ):
            names.append("Changeling")
        if not u["effects"] and not u["statics"] and u["costs"]:
            names.append("Kicker")
        if u["origin"] == "trigger" and {"SearchLibrary", "Named"} <= set(u["deep"]):
            # partner with's own trigger (CR 702.124j: a search for the named partner
            # as the card enters), which phase writes with no mark
            names.append("Partner")
        if (
            u["origin"] == "trigger"
            and u["effects"] == ["PutCounter"]
            and set(u["deep"]) >= INCREMENT_TAGS
        ):
            # increment's own trigger (:data:`INCREMENT_TAGS`), which phase writes with
            # no mark: its counters are the keyword's
            names.append("Increment")
        if (
            u["origin"] == "trigger"
            and u["event"] == "attacks"
            and set(u["deep"]) >= MOBILIZE_TAGS
        ):
            # mobilize's own trigger (:data:`MOBILIZE_TAGS`), which phase writes with
            # no mark
            names.append("Mobilize")
        if (
            u["origin"] == "trigger"
            and u["event"] == "enters"
            and set(u["deep"]) >= OWN_CARRIER_TAGS
        ):
            # the Equipment's own token trigger (:data:`OWN_CARRIER_TAGS`)
            names.extend(OWN_CARRIER_KEYWORDS)
        eff = [t for t in u["effects"] if t not in GLUE]
        if len(eff) == 1:
            names.append(eff[0])
        for name in names:
            if (u["face"], norm(name)) in keywords:
                out.setdefault((u["face"], norm(name)), key)
        # a unit whose typed tags name the keyword ("Cycling", "NinjutsuFamily",
        # "GiftDelivery", "Plotted"): phase built it for that keyword with no mark
        for face, kw in keywords:
            if (
                face == u["face"]
                and kw not in PLAIN_KEYWORDS
                and kw not in KEPT_ROWS
                and any(norm(t).startswith(kw) for t in u["deep"])
            ):
                out.setdefault((face, kw), key)
    # a non-plain keyword left: a unit phase built with no description and no mark
    # (unearth, embalm, spree's modes, level up), never a land's plain mana ability
    taken = set(out.values())
    for face, kw in sorted(keywords):
        if (face, kw) in out or kw in PLAIN_KEYWORDS or kw in KEPT_ROWS:
            continue
        spare = next(
            (
                (u["face"], u["unit"])
                for u in face_units
                if u["face"] == face
                and u["built"]
                and not u["cr"]
                and [t for t in u["effects"] if t not in GLUE] != ["Mana"]
                and (u["face"], u["unit"]) not in taken
            ),
            None,
        )
        if spare is not None:
            out[(face, kw)] = spare
            taken.add(spare)
    return out


def _keywords(
    card: dict, placed: dict[tuple[str, int], list[dict]], rules: Rules
) -> list[tuple[dict, list[dict]]]:
    """The keyword rows that are abilities of their own, each with its links; a row
    its own unit carries gives that unit its links (``keyword_once``). A link on a face
    unit whose verb is the keyword's name (an overload reading) reads the keyword too.
    The census's rules instead: its U2 (a face with a keyword unit carries every
    non-plain keyword with no link) and U5 (a link goes to the keyword's row only where
    no unit of the face types its verb), and a duplicate row reads the first's links."""
    face_units = [u for u in card["units"] if u["is_face"]]
    present = {(k["face"], norm(k["keyword"])) for k in card["keywords"]}
    carrier = _carriers(face_units, present) if rules.keyword_once else {}
    built_faces = {
        u["face"]
        for u in face_units
        if u["origin"] == "keyword" or u["built"] or u["cr"]
    }
    typed = {(u["face"], t) for u in face_units for t in u["deep"]}
    first: dict[tuple[str, str], list[dict]] = {}
    rows: list[tuple[dict, list[dict]]] = []
    for k in card["keywords"]:
        face, n = k["face"], norm(k["keyword"])
        if k["dup"]:
            if rules.keyword_once:
                continue
            rows.append((k, list(first.get((face, n), []))))
            continue
        links = _links(k["links"], rules)
        for (f, i), ls in placed.items():
            if f != face:
                continue
            named = [lk for lk in ls if lk["verb"] and norm(lk["verb"]) == n]
            if not rules.own_unit:  # the census's U5: moved where no unit types it
                named = [lk for lk in named if (face, lk["verb"]) not in typed]
                placed[(f, i)] = [lk for lk in ls if lk not in named]
            links += named
        if not rules.own_unit:  # and a row's link whose verb a unit types goes there
            for lk in list(links):
                dest = next(
                    (
                        u
                        for u in face_units
                        if u["face"] == face and lk["verb"] in u["deep"]
                    ),
                    None,
                )
                if dest is not None:
                    placed[(dest["face"], dest["unit"])].append(lk)
                    links.remove(lk)
        first[(face, n)] = links
        if (face, n) in carrier:
            placed[carrier[(face, n)]].extend(links)
            continue
        if (
            not rules.keyword_once
            and n not in PLAIN_KEYWORDS
            and face in built_faces
            and not links
        ):
            continue  # the census's U2: the face's keyword unit carries it
        rows.append((k, links))
    return rows


#: Explore's keyword name, and the verb of the draws family's link that reads a Map
#: token's crack ("{1}, {T}, Sacrifice this token: Target creature you control
#: explores"): the Map's own row.
EXPLORE = norm("Explore")
#: A trigger that waits on a creature of yours exploring.
EXPLORED = "Explored"
MAP_VERB = "Map"


def _map_links(placed: dict[tuple[str, int], list[dict]], face: str) -> list[dict]:
    return [
        lk
        for (f, _), ls in placed.items()
        if f == face
        for lk in ls
        if lk["family"] == "draw" and lk["verb"] == MAP_VERB
    ]


def _elsewhere(face: str, key: str, *, keyword: str = "") -> Ability:
    cls, sub = _filed(key)
    return Ability(
        face,
        -1,
        cls,
        sub,
        sub,
        keyword=keyword,
        key=key,
        worth=not COUNTED_ELSEWHERE[key].missing,
        owed=COUNTED_ELSEWHERE[key].missing,
    )


def _worth_of(
    cls: str, sub: str, links: list[dict], u: dict | None = None
) -> dict[str, Any]:
    """An ability's ``key``, ``kinds``, ``worth``, ``owed`` and ``conditional`` from
    its class, its sub and its links: every sized link with no worth gives its
    kinds, whatever the others are worth."""
    conditional = bool(u and u.get("conditional"))
    if cls in (N, W):
        key = sub.split(maxsplit=1)[0]
        filed = COUNTED_ELSEWHERE.get(key)
        owed = filed.missing if cls == N and filed else ""
        return {
            "key": key,
            "kinds": (key,) if cls == W else (),
            "worth": cls == N and not owed,
            "owed": owed,
            "conditional": conditional,
        }
    if cls != A:
        return {}
    unworthed = [
        lk for lk in links if lk["state"] == "sized" and lk.get("worth") is False
    ]
    if not unworthed:
        return {}
    events = learned_table()["events"]
    kinds: dict[str, None] = {}
    owed = ""
    for name, _unit, _amount in (p for lk in unworthed for p in lk["learned"]):
        # a creature put into play is owed its body: by its link, or by the
        # instruction that makes it one
        if name == MISSING_BODY or (
            name == "put into play" and u is not None and u.get("animates")
        ):
            owed = MISSING_BODY
        elif events[name]:  # "": the price of the line, counted elsewhere
            kinds[events[name]] = None
    if not kinds and not owed:
        return {}
    if "AdditionalPhase" in kinds:  # its own untap is part of the extra combat
        kinds.pop("Untap", None)
    return {
        "kinds": tuple(kinds),
        "worth": False,
        "owed": owed,
        "conditional": conditional,
    }


def _with_beside(a: Ability, links: list[dict]) -> Ability:
    """``a``, a line another family counts, with the effects read BESIDE its own
    (``EffectEventLink.alongside``): their learned kinds, their family and their input.
    They never decide its class."""
    beside = [lk for lk in links if lk.get("alongside") and lk["state"] == "sized"]
    if not beside or a.cls not in (A, G, W):
        return a
    kinds = _worth_of(A, "A", beside).get("kinds", ())
    families = {*filter(None, a.families.split(",")), *(lk["family"] for lk in beside)}
    return replace(
        a,
        families=",".join(sorted(families)),
        input=_worst((a.input, *(lk["input"] for lk in beside))) if a.cls == A else "",
        kinds=tuple(dict.fromkeys((*a.kinds, *kinds))),
        worth=a.worth and not kinds,
    )


def _with_its_words_kinds(a: Ability) -> Ability:
    """``a``, a line a number counts, with the learned kind of each effect beside it
    that has only a word the no-value list files as learned (:data:`NO_VALUE_LINKS`), as
    a line of that effect alone is filed: "gains indestructible ... and attach an
    Equipment that was attached to Zack Fair to that creature". A kind that is made of
    the effect answers for it, no other."""
    kinds: dict[str, None] = {}
    silent, words = [], []
    for name, word in zip(a.silent, a.silent_words, strict=True):
        keys = [NO_VALUE_LINKS.get(one, "") for one in word.split(" + ")]
        if all(key in LEARNED and name in LEARNED[key].reads for key in keys):
            kinds |= dict.fromkeys(keys)
        else:
            silent.append(name)
            words.append(word)
    if not kinds:
        return a
    return replace(
        a,
        silent=tuple(silent),
        silent_words=tuple(words),
        kinds=tuple(dict.fromkeys((*a.kinds, *kinds))),
        worth=False,
    )


def _keeps_every_card(u: dict) -> bool:
    """Whether a unit makes an emblem with that static alone (CR 114.1; CR 402.2)."""
    return answers.EMBLEM in u["effects"] and set(u.get("emblem") or ()) == {
        NO_MAXIMUM_HAND_SIZE
    }


def _with_the_tokens_own(out: list[Ability], units: list[dict]) -> list[Ability]:
    """``out`` with what the tokens a counted line makes have of their own to learn
    (``token_learned.kinds``) beside the line's number, and an emblem that says no more
    than "you have no maximum hand size" ("Draw seven cards, and you have ...")."""
    own = {
        (u["face"], u["unit"]): keys
        for u in units
        if (
            keys := (
                *(u.get("token_kinds") or ()),
                *((_NO_MAXIMUM,) if _keeps_every_card(u) else ()),
            )
        )
    }
    return [
        replace(a, kinds=tuple(dict.fromkeys((*a.kinds, *keys))), worth=False)
        if a.cls == A and (keys := own.get((a.face, a.unit)))
        else a
        for a in out
    ]


def _front(card: dict) -> str:
    return str(card.get("name") or "").split(" // ")[0]


def priced(abilities: list[Ability]) -> bool:
    """Whether the card is covered and every ability has a worth today."""
    covered = card_class(abilities) in ("covered", "covered (the land drop)")
    return covered and all(a.worth for a in abilities)


def not_priced(abilities: list[Ability]) -> tuple[str, ...]:
    """Why a card is not priced: each learned kind, or what a line is owed."""
    return tuple(
        dict.fromkeys(
            why for a in abilities if not a.worth for why in (a.owed, *a.kinds) if why
        )
    )


#: What an extra-cost line becomes on a card whose ways to cast it are read
#: (``ways.card_ways``): counted by the lines it makes bigger.
_AT_ITS_CASTS: dict[str, Any] = {"key": "N2e", "worth": True, "owed": ""}


#: The learned kind of the energy a line gives that the card's own uses leave unpaid.
ENERGY_LEFT = "energy-left"


def _with_energy(a: Ability) -> Ability:
    """``a``, a line that gives energy, with its energy left over to learn beside
    what it already is: a number's own line stays counted, no longer wholly priced;
    a line nothing else reads is filed by it."""
    if a.cls in (A, W, N):
        # N: fuel for its own ability (:func:`_fuel`): only what that leaves is learned
        return replace(a, kinds=(*a.kinds, ENERGY_LEFT), worth=False)
    if a.cls == E:
        return _learned_line(a.face, a.unit, ENERGY_LEFT)
    return a


def _rider_read(word: str, links: list[dict]) -> bool:
    """Whether a line opened for a second one-turn effect under a condition
    (``opened.RIDER``) is read after all: a figure on every such effect of it (the row
    R2B.second)."""
    riders = [lk for lk in links if lk.get("rider")]
    return (
        word == RIDER
        and bool(riders)
        and all(lk["state"] == "sized" or _zero_answer(lk) for lk in riders)
    )


def classify(card: dict, rules: Rules = DEFAULT) -> list[Ability]:
    """One card's abilities, each classed: the first that applies of A (a link with a
    number), L (a link of a family with no number yet), B (a payoff wait with no link),
    D (the parser: parked clause, unparsed quantity or condition, empty unit, no trees),
    W (learned), N (counted elsewhere), U (needs a reading; uncovered:
    no line since changeling went to fit, N12), E (the rest, by
    phase's names); V a card with no ability at all; X a card the rows could not
    read."""
    if card.get("error"):
        return [Ability("", -1, X, "X error", "X error")]
    if not card["trees"] and not card["units"]:
        return [Ability("", -1, D, "D3 no trees", "D3 no trees")]
    placed = _place(card, rules)
    out: list[Ability] = []
    face_units = [u for u in card["units"] if u["is_face"]]
    keyword_rows = _keywords(card, placed, rules)
    printed: dict[str, set[str]] = defaultdict(set)
    for k in card["keywords"]:
        printed[k["face"]].add(norm(k["keyword"]))
    body = _body(card, rules)
    # the body's units by the face they stand on (a turned card's back: ``back_face``)
    front_body = card.get("body") or {}
    bodies = {b["face"]: b for b in (front_body, front_body.get("back") or {}) if b}
    out += [
        Ability(face, -1, D, word, word) for face, word in card.get("open_faces") or ()
    ]
    # the units the body reads, whole, and the flash the ambush does
    whole: set[tuple[str, int]] = set()
    for u in face_units:
        word = u.get("open")
        if word and not _rider_read(word, placed[(u["face"], u["unit"])]):
            # a line read wrongly, whatever its links say; what stands on it (a mill)
            # is learned still
            links = placed[(u["face"], u["unit"])]
            read = _a_class(
                links,
                rules,
                u["effects"],
                cr=u["cr"],
                origin=u["origin"],
                into_library=_into_library(u),
                statics=u["statics"],
            )
            kinds = _worth_of(*read[:2], links, u).get("kinds", ()) if read else ()
            out.append(Ability(u["face"], u["unit"], D, word, word, kinds=kinds))
            continue
        parked = [p for p in u["parked"] if not _no_value_clause(p, rules)]
        parked_any = any(p[0] != "unparsed_quantity" for p in parked)
        links = placed[(u["face"], u["unit"])]
        if (
            body is not None
            and body.cls == A
            and u["unit"] in (bodies.get(u["face"], {}).get("units") or ())
        ):
            # the ability is the body's size, or the tier that makes it a creature:
            # the body presence reads it whole (``creature_body.read_units``)
            told = u["unit"] in (bodies[u["face"]].get("stated_units") or ())
            worst = STATED if told and body.input != QUICK else body.input
            row = replace(body, face=u["face"], unit=u["unit"], keyword="", input=worst)
            out.append(row)
            whole.add((u["face"], u["unit"]))
            continue
        if u["unit"] in (bodies.get(u["face"], {}).get("open_units") or ()):
            # a family counts the copy, and the text the copy adds would hide in it
            out.append(Ability(u["face"], u["unit"], E, ADDED_UNREAD, E))
            continue
        if u["unit"] in (bodies.get(u["face"], {}).get("handed_units") or ()):
            # the body presence reads the copy; the trigger it adds is a text handed out
            sub = HANDED_TRIGGER
            worth = _worth_of(W, sub, links, u)
            out.append(Ability(u["face"], u["unit"], W, sub, sub, **worth))
            continue
        if rules.owner_list and _type_rule(u):
            sub = "R a rule of the card's type (an intrinsic ability)"
            out.append(Ability(u["face"], u["unit"], R, sub, sub))
            continue
        if rules.owner_list and _keyword_rule(u, printed.get(u["face"], set())):
            out.append(Ability(u["face"], u["unit"], R, KEYWORD_RULE, KEYWORD_RULE))
            continue
        lent = u.get("variant") == am.ITS_OWN
        ambush = _ambush_keyword(card, u["face"], _FLASH, rules) if lent else None
        if ambush is not None:
            # the flash a line gives its own card is what its ambush counts
            out.append(replace(ambush, unit=u["unit"], keyword=""))
            whole.add((u["face"], u["unit"]))
            continue
        own = [lk for lk in links if not lk.get("alongside")]
        a = _a_class(
            own,
            rules,
            u["effects"],
            cr=u["cr"],
            parked=parked_any,
            origin=u["origin"],
            into_library=_into_library(u),
            statics=u["statics"],
        )
        if a is not None:
            cls, sub, fams, total, best = a
            line = Ability(
                u["face"],
                u["unit"],
                cls,
                sub,
                sub if cls in (L, Z, G, N) else cls,
                fams,
                total,
                best,
                parked_any,
                reasons=_z_reasons(links, rules) if cls in (Z, L) else (),
                **_worth_of(cls, sub, own, u),
            )
            out.append(_with_beside(line, links))
            continue
        own_waits = [
            w for w in u["waits"] if not (rules.self_wait_is_effect and w[1] == "self")
        ]
        life = [lk for lk in _links(u["links"], Rules()) if lk["family"] == "life"]
        if not rules.numbers and life:  # the census: a life link is B1 (no number then)
            out.append(
                Ability(
                    u["face"],
                    u["unit"],
                    B,
                    "B1 life link",
                    "B1 life link (no number)",
                    parked=parked_any,
                )
            )
            continue
        if own_waits and not _turns_over(u) and not _fuel(u, face_units):
            ev = "/".join(sorted({w[0] for w in own_waits}))
            out.append(
                Ability(
                    u["face"],
                    u["unit"],
                    B,
                    "B2 wait",
                    f"B2 wait: {ev}",
                    parked=parked_any,
                )
            )
            continue
        if parked:
            sub = PARKED_CLAUSE if parked_any else "D2 unparsed quantity"
            out.append(Ability(u["face"], u["unit"], D, sub, sub, parked=parked_any))
            continue
        if u["conditions"]:
            out.append(
                Ability(
                    u["face"],
                    u["unit"],
                    D,
                    "D2 unparsed condition",
                    "D2 unparsed condition",
                )
            )
            continue
        if not (
            u["effects"]
            or u["statics"]
            or u["costs"]
            or u["mode"]
            or set(u["deep"]) - {"", "SelfRef"}
        ):
            out.append(
                Ability(
                    u["face"],
                    u["unit"],
                    D,
                    "D4 empty unit",
                    "D4 empty unit (no typed node)",
                )
            )
            continue
        nv = _no_value(
            u,
            rules,
            face_units,
            day_night=any(
                norm(k["keyword"]) in DAY_NIGHT_KEYWORDS for k in card["keywords"]
            ),
        )
        if nv is not None:
            out.append(
                Ability(
                    u["face"],
                    u["unit"],
                    nv[0],
                    nv[1],
                    nv[1],
                    **_worth_of(nv[0], nv[1], links, u),
                )
            )
            continue
        learned = _learned_static(u) if rules.owner_list else ""
        if rules.owner_list and _own_flash(u):
            learned = _FLASH
        on_the_host = learned and HOST in u["deep"]
        if (learned == "static:CantBeBlocked" or on_the_host) and any(
            lk["why"] == bi.BESTOWED_NO_MORE for o in face_units for lk in o["links"]
        ):
            # the bestowed casting's line: its other half's zero answer is its own
            sub = f"{ZERO}: {bi.BESTOWED_NO_MORE}"
            out.append(Ability(u["face"], u["unit"], A, sub, A, "boost", 0.0, STATED))
            continue
        again = (
            _again_by_its_keyword(card, u, rules) if learned == ITSELF_AGAIN else None
        )
        if again is not None:
            out.append(again)
            continue
        if learned:
            line = _learned_line(
                u["face"],
                u["unit"],
                learned,
                conditional=bool(u.get("conditional")),
            )
            half = f"{learned}/yours"
            if u.get("yours_too") and half in LEARNED:
                # a ban on every player: the opponent's half and yours, two kinds
                line = replace(line, kinds=(*line.kinds, half))
            out.append(line)
            continue
        out.append(Ability(u["face"], u["unit"], E, _e_sub(u), _e_group(u)))
    if rules.owner_list:
        by_unit = {(u["face"], u["unit"]): u for u in face_units}
        out = [
            replace(
                a,
                silent=_silent(
                    by_unit[(a.face, a.unit)],
                    face_units,
                    # the energy its uses leave is learned (``_with_energy``)
                    (*a.kinds, ENERGY_LEFT)
                    if by_unit[(a.face, a.unit)].get("energy")
                    else a.kinds,
                    None if rules.words_answer else _standing(card),
                ),
            )
            if a.cls in (A, G, W) and (a.face, a.unit) in by_unit.keys() - whole
            else a
            for a in out
        ]
        out = [
            _with_its_words_kinds(
                replace(
                    a, silent_words=_silent_words(a, by_unit[(a.face, a.unit)], card)
                )
            )
            if a.silent
            else a
            for a in out
        ]
    if rules.owner_list:
        out = _with_the_tokens_own(out, face_units)
    if rules.owner_list:
        given = {(u["face"], u["unit"]) for u in face_units if u.get("energy")}
        out = [_with_energy(a) if (a.face, a.unit) in given else a for a in out]
    for k, row_links in keyword_rows:
        kw, face = k["keyword"], k["face"]
        priced = (
            _body_keyword(card, body, face, kw)
            or _ambush_keyword(card, face, kw, rules)
            or _second_cast_keyword(card, face, kw, rules)
            or _other_cast_keyword(card, face, kw, rules)
        )
        if priced is not None:
            out.append(priced)
            continue
        links = row_links
        if rules.owner_list and not links and norm(kw) == EXPLORE:
            # explore a Map token grants (CR 701.44a): the draws family reads the
            # token's own crack (a link of verb "Map" on the face), the row is its
            links = _map_links(placed, face)
        a = _a_class(links, rules)
        if a is not None:
            cls, sub, fams, total, best = a
            out.append(
                Ability(
                    face,
                    -1,
                    cls,
                    sub,
                    sub if cls in (L, Z, G, N) else cls,
                    fams,
                    total,
                    best,
                    keyword=kw,
                    reasons=_z_reasons(links, rules) if cls in (Z, L) else (),
                    **_worth_of(cls, sub, links),
                )
            )
            continue
        n = norm(kw)
        if not rules.numbers and any(lk["family"] == "life" for lk in links):
            out.append(Ability(face, -1, B, "B1 life link", "B1 life link (no number)"))
        elif n == "defender":
            if rules.owner_list:
                out.append(_elsewhere(face, "N1d"))
            else:
                sub = "C2 restriction on itself"
                out.append(Ability(face, -1, "C", sub, sub))
        elif not rules.owner_list and n == "flash":
            out.append(
                Ability(face, -1, "C", "C1 timing permission", "C1 timing permission")
            )
        elif rules.owner_list and n == "kicker":
            out.append(_elsewhere(face, "N2"))
        elif rules.owner_list and n == "enchant":
            out.append(_elsewhere(face, "N5"))
        elif rules.owner_list and n in KEYWORD_NO_VALUE:
            # an ability's cost, a ward's or an instruction's: no cost of the spell
            named = n == "waterbend" and card.get("waterbends") is False
            key = "N2w" if named else KEYWORD_NO_VALUE[n]
            out.append(_elsewhere(face, key, keyword=kw))
        elif (
            rules.owner_list
            and n == EXPLORE
            and any(u["face"] == face and u["mode"] == EXPLORED for u in face_units)
        ):
            # the action another creature does and a line of this card waits on
            out.append(_elsewhere(face, "N20", keyword=kw))
        elif rules.owner_list and _waits_for_a_body(card, face, n):
            out.append(_learned_line(face, -1, NO_BODY, keyword=kw))
        else:
            out.append(Ability(face, -1, E, "E", f"keyword:{kw}"))
    if body is not None:
        out.append(body)
    if rules.keyword_once:
        # an other way to cast a face that no keyword names (Force of Negation's
        # pitch cost): an ability no family reads yet
        for face, kind in card.get("casting_options") or ():
            group = f"casting option: {kind}"
            types = {t for u in face_units if u["face"] == face for t in u["types"]}
            if (
                rules.owner_list
                and kind == FLASH_OPTION
                and types
                and "Creature" not in types
            ):
                # flash the card has on a condition or at a price (decision 168)
                out.append(
                    _learned_line(face, -1, _FLASH, keyword=group, conditional=True)
                )
                continue
            if kind == FLASH_OPTION and (
                answered := _ambush_keyword(card, face, _FLASH, rules)
            ):
                # a creature's: the ambush, at the share of its casts that may
                out.append(replace(answered, keyword=group))
                continue
            if rules.owner_list and kind == OTHER_COST and card.get("other_cost_read"):
                out.append(_elsewhere(face, "N2", keyword=group))
                continue
            out.append(Ability(face, -1, E, "E", group, keyword=group))
    if (
        rules.owner_list
        and card.get("back_creature")
        and not front_body.get("back")  # read with the front's (``back_face``)
        and not (body is not None and body.cls == A and body.face != _front(card))
    ):
        out = _owe_the_back(card, out)
    if not out:
        return [Ability("", -1, V, "V no abilities", "V no abilities (vanilla)")]
    if not rules.owner_list:  # the census's C is the corrected reading's N
        out = [replace(a, cls=N) if a.cls == "C" else a for a in out]
    if card.get("extra_read"):
        read = {"N2", "N8"} if card.get("cut_paid") else {"N2"}
        out = [replace(a, **_AT_ITS_CASTS) if a.key in read else a for a in out]
    if (
        rules.attach_carried
        and any(a.key == ATTACH_CARRIED for a in out)
        and any(
            a.key != ATTACH_CARRIED and (a.parked or a.cls in (D, E, Z)) for a in out
        )
    ):
        # a carrier must count: a line of the card nobody reads leaves the attach open
        return classify(card, replace(rules, attach_carried=False))
    return out


def _owe_the_back(card: dict, out: list[Ability]) -> list[Ability]:
    """The card turns into a creature nothing reads: the line that turns or
    defeats it is OWED (its turning line, else the unit that transforms or casts
    it, else its first ability)."""
    if any(a.owed in (MISSING_BODY, *_BACKS) for a in out):
        return out
    turns = {
        (u["face"], u["unit"])
        for u in card["units"]
        if {"Transform", "CastFromZone"} & set(u["effects"])
    }
    at = [i for i, a in enumerate(out) if a.key == "N7"]
    at = at or [i for i, a in enumerate(out) if (a.face, a.unit) in turns][:1]
    at = at or [0]
    word = _BACK_WORDS.get(card.get("back_unread") or "", MISSING_BACK)
    return [
        replace(a, owed=word, worth=False) if i in at else a for i, a in enumerate(out)
    ]


def card_class(abilities: list[Ability]) -> str:
    """K1: COVERED when every ability is A, the land drop (G), a rule of the card's
    type (R), counted elsewhere (N) or learned (W), one is A, G or W, and no covered
    ability holds a parked clause; "covered (the land drop)" where one ability rests on
    G; PARTLY with some A, G or W; UNREAD with none. A line with an effect nobody
    answers for (:attr:`Ability.silent`) is open as one with a parked clause is."""
    cl = [a.cls for a in abilities]
    if cl == [V]:
        return "vanilla"
    if X in cl:
        return "error"
    read = A in cl or G in cl or W in cl
    parked = any(a.parked or a.silent for a in abilities if a.cls in (A, G, W))
    if all(c in (A, G, N, R, W) for c in cl) and not parked:
        if not read:
            return "covered (counted elsewhere only)"
        return "covered (the land drop)" if G in cl else "covered"
    return "partly" if read else "unread"


def covered_input(abilities: list[Ability]) -> str:
    """A covered card's input: the WORST of its A abilities' (each the worst of the
    sized links it rests on): quick pass, then stated, then unknown (a family that
    notes no per-link input: the removal, mana and token numbers), then carried, then
    measured."""
    return _worst(a.input for a in abilities if a.cls == A)
