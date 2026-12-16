"""COVERAGE as a standing query: which abilities of which cards a family's number reads.

The finish line (the owner's decisions of 2026-12-15): every ability of every PLAYED
card is COVERED, that is it has a link with a number in some family, or it is on the
short reviewed no-value list; a stated number counts, counted apart. A one-off census
measured it once (``~/mtg/tuner-work/cause-graph/drafts/coverage-census.md``); this
module makes it a query over any full dump:

- THE ROWS (``workers/coverage.py``, the step ``add_rows``): one row per ability unit of
  every card, with the links each family builds from that unit's own instructions and
  each link's number on the Brawl board. The row of a card and the registry of families
  it reads are the TARGET tree's (``_analysis/links/families.py``, the neutral module
  the value readout reads too), so its ``SRCHASH`` covers them. Written beside a full dump as
  ``coverage.jsonl.gz``, stamped ``COVERHASH`` (the worker's bytes). Neither is in
  ``KITHASH`` nor compared by the verdict: a readout, so a change to it invalidates no
  baseline (ADR-0072's amendment "coverage rows").
- THE CLASSIFICATION (``classify``): a pure function of one card's rows and ``Rules``.
  The default rules are the census's with its independent check's corrections and the
  owner's no-value list; ``Rules.census()`` is the census's own definitions, read off
  the same rows, so the two headlines can be put side by side and every difference
  attributed (``attribute``).
- THE QUERY (``proof-kit coverage``, ``report`` / ``diff``): the headline, the work list
  by class with its "alone" counts, the parser's share, and a diff against another dump.

No card name and no card text is read here: the classes are phase's structure (tags,
modes, the affected filter, a ChangeZone's zones and target), and a keyword's own unit
is told by phase's "CR 702.N" marker against CR 702's section names
(``KEYWORD_SECTIONS``, the Comprehensive Rules of 2026-11-06).
"""

from __future__ import annotations

import csv
import gzip
import json
import re
import shutil
import sys
from collections import Counter, defaultdict
from collections.abc import Iterable, Iterator
from dataclasses import dataclass, replace
from pathlib import Path

from mtg_utils._proof_kit import dump as kit_dump

ROWS = "coverage.jsonl.gz"
STAMP = "COVERHASH"
WORKER = "coverage.py"  # in ``dump.WORKERS``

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
#: the rule, not an ability of the card's text.
TYPE_RULE_COUNTERS: dict[str, tuple[str, str]] = {
    "lore": ("subtype", "Saga"),
    "loyalty": ("type", "Planeswalker"),
    "defense": ("type", "Battle"),
}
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

# THE NO-VALUE LIST as the owner left it (2026-12-15: "AFTER THE COVERAGE CENSUS" (3)
# and "THE ZONE MOVES" (2); 2026-12-16, by picker: an Aura's Enchant line and "as it
# enters, choose" join it), and the two that stay uncovered, each for what it waits on
NO_VALUE = {
    "N1": "restriction on the card itself",
    "N2": "kicker or additional-cost line",
    "N3": "a spell's own exile line",
    "N4": "madness's discard replacement",
    "N5": "an Aura's Enchant line",
    "N6": "as it enters, choose",
}
NEEDS_READING = {
    "U3": "changeling: needs a plan-value reading",
    "U4": "can't be countered: needs a small stated number",
}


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
    #: a keyword counted once: phase's duplicate dropped, and a keyword its own unit
    #: carries told by CR 702's number (else the census's U2)
    keyword_once: bool = True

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
    #: a Z ability's "<family>: <status word>" of each link its number does not count
    reasons: tuple[str, ...] = ()


def _links(links: Iterable[dict], rules: Rules) -> list[dict]:
    fams = rules.families
    return [lk for lk in links if fams is None or lk["family"] in fams]


#: N6, "as it enters, choose": a replacement that types nothing but the choice (a
#: nested "pay 2 life or it enters tapped" is no bare choice: Multiversal Passage)
CHOICE_ONLY = frozenset({"Choose", "Mandatory", "SelfRef", "Random"})

#: an input's rank, worst first: an ability's or card's input is its worst
WORST = ("stated", "unknown", "carried", "measured")


def _worst(inputs: Iterable[str]) -> str:
    got = {i or "unknown" for i in inputs}
    return next((s for s in WORST if s in got), "unknown")


#: What a land's own mana ability types beyond the land drop it reads: its mana, or a
#: fetch's search, move and shuffle. A unit typing anything else (a destroy, a win,
#: counters, an untap) holds text the land drop does not read.
LAND_DROP_EFFECTS = frozenset({"Mana", "SearchLibrary", "ChangeZone", "Shuffle"}) | GLUE


def _a_class(
    links: list[dict], rules: Rules, effects: list[str] | None = None
) -> tuple[str, str, str, float, str] | None:
    """(cls, sub, families, number, input) for a unit's links, or ``None``. A: a
    link reading the ability's own effect with a number that counts it (sized, a
    count-once reading included), the input the WORST of those links'; G: only a
    land's own mana, 0 by the mana number's definition; Z: links whose number does
    not count them (not counted, 0, or a status word); L: links of a family with no
    number yet. The census's rules took any link as A."""
    if not links:
        return None
    reading = (
        [lk for lk in links if lk["role"] != "cost"] if rules.own_effect else links
    )
    if not reading:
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
    if b["status"] != "unread" and b["value"] > 0:
        return Ability(
            b["face"], -1, A, "A", A, PRESENCE, b["value"], b["status"], keyword=BODY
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
    if body is None or not b or face != body.face:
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
    why = (b.get("keyword_reasons") or {}).get(n)
    if why:
        sub = f"Z its number does not count it: {why}"
        return Ability(
            face, -1, Z, sub, sub, PRESENCE, 0.0, "", keyword=kw, reasons=(why,)
        )
    return None


def _type_rule(u: dict) -> bool:
    """A replacement that puts the counter a card type's own rule gives
    (``TYPE_RULE_COUNTERS``) on the card itself, on a face of that type."""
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


def _z_reasons(links: list[dict], rules: Rules) -> tuple[str, ...]:
    """A Z ability's links, each as "<family>: <the word its number gives>" (not
    counted, 0, a family's status word)."""
    return tuple(
        sorted(
            {
                f"{lk['family']}: {lk['why'] or '0'}"
                for lk in _links(links, rules)
                if lk["role"] != "cost" and lk["state"] == "unsized"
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


def _no_value(u: dict, rules: Rules) -> tuple[str, str] | None:
    """(class, sub) of a unit on the no-value list or one that needs a reading, by
    structure."""
    eff = [t for t in u["effects"] if t not in GLUE]
    if not u["effects"] and not u["statics"] and u["costs"]:
        if rules.owner_list:
            return N, "N2 " + NO_VALUE["N2"]
        return "C", "C3 cost only"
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
        return (
            (N, "N1 " + NO_VALUE["N1"])
            if rules.owner_list
            else ("C", "C2 restriction on itself")
        )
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
        return N, "N3 " + NO_VALUE["N3"]
    if (
        u["origin"] == "replacement"
        and u["repl_event"] == "Discard"
        and eff == ["ChangeZone"]
        and selfexile
        and KEYWORD_SECTIONS.get(section(u["cr"])) == "Madness"
    ):
        return N, "N4 " + NO_VALUE["N4"]
    if (
        u["origin"] == "replacement"
        and "Choose" in u["deep"]
        and set(u["deep"]) <= CHOICE_ONLY
    ):
        return N, "N6 " + NO_VALUE["N6"]
    if self_static and u["statics"] == ["AddAllCreatureTypes"]:
        return U, "U3 " + NEEDS_READING["U3"]
    if self_static and u["mode"] == "CantBeCountered":
        return U, "U4 " + NEEDS_READING["U4"]
    return None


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


def _carriers(face_units: list[dict], keywords: set[tuple[str, str]]) -> dict:
    """(face, keyword) -> the unit key of the face unit phase built for that printed
    keyword: its "CR 702.N" marker names the keyword's section; the static that gives
    every creature type (changeling); a unit of costs alone (a kicker's cost line); a
    unit whose one instruction is the keyword's own (encore)."""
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


def classify(card: dict, rules: Rules = DEFAULT) -> list[Ability]:
    """One card's abilities, each classed: the first that applies of A (a link with a
    number), L (a link of a family with no number yet), B (a payoff wait with no link),
    D (the parser: parked clause, unparsed quantity or condition, empty unit, no trees),
    N (the no-value list), U (needs a reading: changeling, can't be countered;
    uncovered), E (the rest, by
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
    for u in face_units:
        parked_any = any(p[0] != "unparsed_quantity" for p in u["parked"])
        links = placed[(u["face"], u["unit"])]
        if rules.owner_list and _type_rule(u):
            sub = "R a rule of the card's type (an intrinsic ability)"
            out.append(Ability(u["face"], u["unit"], R, sub, sub))
            continue
        a = _a_class(links, rules, u["effects"])
        if a is not None:
            cls, sub, fams, total, best = a
            out.append(
                Ability(
                    u["face"],
                    u["unit"],
                    cls,
                    sub,
                    sub if cls in (L, Z, G) else cls,
                    fams,
                    total,
                    best,
                    parked_any,
                    reasons=_z_reasons(links, rules) if cls == Z else (),
                )
            )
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
        if own_waits:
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
        if u["parked"]:
            sub = "D1 parked clause" if parked_any else "D2 unparsed quantity"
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
        nv = _no_value(u, rules)
        if nv is not None:
            out.append(Ability(u["face"], u["unit"], nv[0], nv[1], nv[1]))
            continue
        out.append(Ability(u["face"], u["unit"], E, "E", _e_group(u)))
    body = _body(card, rules)
    for k, links in keyword_rows:
        kw, face = k["keyword"], k["face"]
        priced = _body_keyword(card, body, face, kw)
        if priced is not None:
            out.append(priced)
            continue
        a = _a_class(links, rules)
        if a is not None:
            cls, sub, fams, total, best = a
            out.append(
                Ability(
                    face,
                    -1,
                    cls,
                    sub,
                    sub if cls in (L, Z, G) else cls,
                    fams,
                    total,
                    best,
                    keyword=kw,
                    reasons=_z_reasons(links, rules) if cls == Z else (),
                )
            )
            continue
        n = norm(kw)
        if not rules.numbers and any(lk["family"] == "life" for lk in links):
            out.append(Ability(face, -1, B, "B1 life link", "B1 life link (no number)"))
        elif n == "defender":
            sub = (
                "N1 " + NO_VALUE["N1"]
                if rules.owner_list
                else "C2 restriction on itself"
            )
            out.append(Ability(face, -1, N if rules.owner_list else "C", sub, sub))
        elif not rules.owner_list and n == "flash":
            out.append(
                Ability(face, -1, "C", "C1 timing permission", "C1 timing permission")
            )
        elif rules.owner_list and n == "kicker":
            out.append(
                Ability(face, -1, N, "N2 " + NO_VALUE["N2"], "N2 " + NO_VALUE["N2"])
            )
        elif rules.owner_list and n == "enchant":
            out.append(
                Ability(face, -1, N, "N5 " + NO_VALUE["N5"], "N5 " + NO_VALUE["N5"])
            )
        elif rules.owner_list and n == "changeling":
            out.append(
                Ability(
                    face,
                    -1,
                    U,
                    "U3 " + NEEDS_READING["U3"],
                    "U3 " + NEEDS_READING["U3"],
                )
            )
        else:
            out.append(Ability(face, -1, E, "E", f"keyword:{kw}"))
    if body is not None:
        out.append(body)
    if rules.keyword_once:
        # an other way to cast a face that no keyword names (Force of Negation's
        # pitch cost): an ability no family reads yet
        for face, kind in card.get("casting_options") or ():
            group = f"casting option: {kind}"
            out.append(Ability(face, -1, E, "E", group, keyword=group))
    if not out:
        return [Ability("", -1, V, "V no abilities", "V no abilities (vanilla)")]
    if not rules.owner_list:  # the census's C is the corrected reading's N
        out = [replace(a, cls=N) if a.cls == "C" else a for a in out]
    return out


def card_class(abilities: list[Ability]) -> str:
    """K1: COVERED when every ability is A, the land drop (G), a rule of the card's
    type (R) or on the no-value list (N), one is A or G, and no covered ability holds
    a parked clause; "covered (the land drop)" where one ability rests on G; PARTLY
    with some A or G; UNREAD with none."""
    cl = [a.cls for a in abilities]
    if cl == [V]:
        return "vanilla"
    if X in cl:
        return "error"
    read = A in cl or G in cl
    parked = any(a.parked for a in abilities if a.cls in (A, G))
    if all(c in (A, G, N, R) for c in cl) and not parked:
        if not read:
            return "covered (no-value only)"
        return "covered (the land drop)" if G in cl else "covered"
    return "partly" if read else "unread"


def covered_input(abilities: list[Ability]) -> str:
    """A covered card's input: the WORST of its A abilities' (each the worst of the
    sized links it rests on): stated, then unknown (a family that notes no per-link
    input: the removal, mana and token numbers), then carried, then measured."""
    return _worst(a.input for a in abilities if a.cls == A)


# ── the dump's rows and the pool ────────────────────────────────────────────────
def read_rows(dump_dir: Path) -> dict[str, dict]:
    p = Path(dump_dir) / ROWS
    if not p.is_file():
        raise FileNotFoundError(
            f"{p} does not exist: dump the tree with this kit (`proof-kit dump`), or "
            "add "
            f"the rows to a finished dump (`proof-kit coverage-rows <source> <dump>`)"
        )
    with gzip.open(p, "rt") as fh:
        return {(r := json.loads(line))["name"]: r for line in fh if line.strip()}


@dataclass(frozen=True)
class PoolCard:
    weight: float
    land: bool


def read_pool(path: Path) -> tuple[dict[str, PoolCard], dict[str, str]]:
    """The played pool: ``name``, ``play_weight`` (or ``weight``) and ``is_land`` per
    card, from .parquet (needs pyarrow or duckdb importable: ``uv run --with pyarrow
    proof-kit coverage ...``), .jsonl or .csv; and, where the file carries it, each
    card's ``card_class`` as an earlier census put it (its known answer)."""
    path = Path(path)
    rows: list[dict]
    if path.suffix == ".parquet":
        try:
            import pyarrow.parquet as pq  # ty: ignore[import-not-found]

            rows = pq.read_table(path).to_pylist()
        except ImportError:
            try:
                import duckdb  # ty: ignore[import-not-found]
            except ImportError as exc:
                raise SystemExit(
                    "a .parquet pool needs pyarrow or duckdb: run `uv run --with "
                    "pyarrow "
                    "proof-kit coverage ...`, or pass the pool as .jsonl or .csv"
                ) from exc
            rel = duckdb.sql(f"SELECT * FROM read_parquet('{path}')")
            rows = [dict(zip(rel.columns, r, strict=True)) for r in rel.fetchall()]
    elif path.suffix == ".csv":
        with path.open() as fh:
            rows = list(csv.DictReader(fh))
    else:
        rows = [json.loads(x) for x in path.read_text().splitlines() if x.strip()]
    out, old = {}, {}
    for r in rows:
        w = r.get("play_weight", r.get("weight"))
        land = r.get("is_land")
        if isinstance(land, str):
            land = land.strip().lower() in ("1", "true", "yes")
        out[str(r["name"])] = PoolCard(float(w or 0.0), bool(land))
        if r.get("card_class"):
            # the census called a card covered by its proposed C alone "covered (C
            # only)"; its C is the no-value list here
            old[str(r["name"])] = str(r["card_class"]).replace(
                "covered (C only)", "covered (no-value only)"
            )
    return out, old


def whole_bulk(rows: dict[str, dict]) -> dict[str, PoolCard]:
    """No pool: every card of the dump, each its share of its side (lands apart)."""
    lands = [n for n, r in rows.items() if r.get("land")]
    rest = [n for n in rows if n not in set(lands)]
    out = {n: PoolCard(1 / len(rest), land=False) for n in rest}
    out.update({n: PoolCard(1 / len(lands), land=True) for n in lands})
    return out


# ── the query ────────────────────────────────────────────────────────────────────
@dataclass
class Census:
    """Every pool card's abilities and class under one set of rules."""

    abilities: dict[str, list[Ability]]
    classes: dict[str, str]
    pool: dict[str, PoolCard]

    @classmethod
    def of(
        cls, rows: dict[str, dict], pool: dict[str, PoolCard], rules: Rules = DEFAULT
    ) -> Census:
        abil = {
            n: classify(rows[n], rules)
            if n in rows
            else [Ability("", -1, X, "X not in the dump", "X not in the dump")]
            for n in pool
        }
        return cls(abil, {n: card_class(a) for n, a in abil.items()}, pool)


HEAD = ("covered", "covered (the land drop)", "partly", "unread", "other")
PARKED_INSIDE = "D1 a parked clause inside a covered ability"
COVERED = frozenset({"covered", "covered (the land drop)"})


def _bucket(c: str) -> str:
    return c if c in HEAD else "other"


def headline(cen: Census) -> list[str]:
    """The table (covered by a number; covered resting on the land drop; partly;
    unread; other), then per side the covered cards by their input, and the lines of
    the abilities that have a link and no counting number (``pending``)."""
    lines = [
        "| pool | covered | the land drop | partly | unread | other |",
        "|---|---|---|---|---|---|",
    ]
    for land in (False, True):
        names = [n for n, p in cen.pool.items() if p.land == land]
        tot_w = sum(cen.pool[n].weight for n in names) or 1.0
        cards = Counter(_bucket(cen.classes[n]) for n in names)
        wts: defaultdict[str, float] = defaultdict(float)
        for n in names:
            wts[_bucket(cen.classes[n])] += cen.pool[n].weight
        kind = "lands" if land else "nonland"
        lines.append(
            f"| {kind}, cards ({len(names):,}) | "
            + " | ".join(
                f"{cards[h] / max(len(names), 1):.1%} ({cards[h]:,})" for h in HEAD
            )
            + " |"
        )
        lines.append(
            f"| {kind}, play-weighted | "
            + " | ".join(f"{wts[h] / tot_w:.1%}" for h in HEAD)
            + " |"
        )
    lines.append("")
    lines.append(
        "Covered by a number, by input (each covered card's WORST input: stated, then "
        "`unknown` (the removal, mana and token numbers note none), then carried, "
        "then measured; the land drop is no input):"
    )
    for land in (False, True):
        names = [n for n, p in cen.pool.items() if p.land == land]
        tot = sum(cen.pool[n].weight for n in names) or 1.0
        cov = [n for n in names if cen.classes[n] == "covered"]
        by_in = Counter(covered_input(cen.abilities[n]) for n in cov)
        w_in: defaultdict[str, float] = defaultdict(float)
        for n in cov:
            w_in[covered_input(cen.abilities[n])] += cen.pool[n].weight
        lines.append(
            f"- {'lands' if land else 'nonland'}: "
            + ", ".join(
                f"{s} {by_in[s]:,} ({w_in[s] / tot:.1%})"
                for s in ("measured", "carried", "stated", "unknown")
            )
        )
    other = Counter(
        cen.classes[n]
        for n, p in cen.pool.items()
        if not p.land and _bucket(cen.classes[n]) == "other"
    )
    if other:
        lines.append(
            "Other (nonland): "
            + ", ".join(f"{k} {v:,}" for k, v in sorted(other.items()))
        )
    lines.append("")
    lines += pending(cen)
    return lines


def worklist(cen: Census, *, land: bool = False, top: int = 40) -> list[str]:
    """The census's table 3: each class (group) of the abilities that are not covered,
    with the play weight of the cards holding it and of the cards it ALONE keeps from
    being covered."""
    abil = Counter()
    cards: dict[str, set[str]] = defaultdict(set)
    alone: dict[str, set[str]] = defaultdict(set)
    for n, p in cen.pool.items():
        if p.land != land:
            continue
        open_ = [a for a in cen.abilities[n] if a.cls not in (A, G, N, R, V)] + [
            replace(a, group=PARKED_INSIDE)
            for a in cen.abilities[n]
            if a.cls in (A, G) and a.parked
        ]
        for a in open_:
            abil[a.group] += 1
            cards[a.group].add(n)
        groups = {a.group for a in open_}
        if len(groups) == 1:
            alone[next(iter(groups))].add(n)
    w = lambda s: sum(cen.pool[n].weight for n in s)  # noqa: E731
    order = sorted(cards, key=lambda g: (-w(cards[g]), g))
    lines = [
        "| # | class | abil. | cards | play wt | alone cards (wt) |",
        "|---|---|---|---|---|---|",
    ]
    for i, g in enumerate(order[:top], 1):
        lines.append(
            f"| {i} | {g} | {abil[g]:,} | {len(cards[g]):,} | {w(cards[g]):.3f} "
            f"| {len(alone[g]):,} ({w(alone[g]):.3f}) |"
        )
    return lines


def parser_share(cen: Census) -> list[str]:
    """The parser's side of the gap (D: a parked clause counted WHEREVER it sits, an
    unparsed quantity or condition, an empty unit, no trees) against the links' side
    (every other uncovered class)."""
    nl = {n: p for n, p in cen.pool.items() if not p.land}
    parked = {n for n in nl if any(a.parked for a in cen.abilities[n])}
    d = {n for n in nl if any(a.cls == D for a in cen.abilities[n])}
    links = {n for n in nl if any(a.cls in (B, L, U, E, Z) for a in cen.abilities[n])}
    w = lambda s: sum(nl[n].weight for n in s)  # noqa: E731
    return [
        (
            f"parked clause wherever it sits: {len(parked):,} cards, "
            f"{w(parked):.4f} of play weight"
        ),
        (
            f"parser (D, or a parked clause anywhere): {len(d | parked):,} cards, "
            f"{w(d | parked):.4f}"
        ),
        f"links' side (B, L, U, E, Z): {len(links):,} cards, {w(links):.4f}",
    ]


def _covered_if(
    abilities: list[Ability], family: str | None = None, *, uncounted: bool = False
) -> bool:
    """Whether a card would be COVERED once ``family`` (every pending family where
    ``None``) has a number, or (``uncounted``) once its numbers count the links they
    do not count yet: each such L or Z ability read as A."""

    def ok(a: Ability) -> bool:
        if a.cls == L and not uncounted:
            return family is None or family in a.families.split(",")
        if a.cls == Z:
            return uncounted
        return a.cls in (A, G, N, R)

    return (
        all(ok(a) for a in abilities)
        and any(a.cls in (A, G, L, Z) for a in abilities)
        and not any(a.parked for a in abilities if a.cls in (A, G, L, Z))
    )


def pending(cen: Census) -> list[str]:
    """The abilities with a link and no counting number, each kind its own line: Z
    (a link its family's number does not count yet) and, per family with links and
    no number yet, L (ward's keyword rows apart: the countering family's): the cards
    that hold such an ability, their play weight, and how many of those would be
    fully covered once that number counts them."""
    lines = []
    for land in (False, True):
        names = [n for n, p in cen.pool.items() if p.land == land]
        tot = sum(cen.pool[n].weight for n in names) or 1.0
        w = lambda s, tot=tot: sum(cen.pool[n].weight for n in s) / tot  # noqa: E731
        kind = "lands" if land else "nonland"
        held = [n for n in names if any(a.cls == Z for a in cen.abilities[n])]
        if held:
            would = [
                n
                for n in held
                if cen.classes[n] not in COVERED
                and _covered_if(cen.abilities[n], uncounted=True)
            ]
            lines.append(
                f"- {kind}: has a link, its number does not count it yet: "
                f"{len(held):,} cards ({w(held):.1%} of play weight); {len(would):,} "
                f"of them ({w(would):.1%}) fully covered once it counts them"
            )
        zs = {n for n in names if any(a.cls == Z for a in cen.abilities[n])}
        ls = {n for n in names if any(a.cls == L for a in cen.abilities[n])}
        if zs or ls:
            both = zs & ls
            lines.append(
                f"  ({kind}: the uncounted-link and the facts-no-number lines OVERLAP, "
                f"{len(both):,} cards ({w(both):.1%}) in both, and every card in them "
                "sits inside partly or unread: never add them to the table)"
            )
        fams = sorted(
            {
                f
                for n in names
                for a in cen.abilities[n]
                if a.cls == L
                for f in a.families.split(",")
            }
        )
        for f in [*fams, None]:
            held = [
                n
                for n in names
                if any(
                    a.cls == L and (f is None or f in a.families.split(","))
                    for a in cen.abilities[n]
                )
            ]
            if not held:
                continue
            would = [
                n
                for n in held
                if cen.classes[n] not in COVERED and _covered_if(cen.abilities[n], f)
            ]
            label = f or "any pending family"
            lines.append(
                f"- {kind}, {label}: has facts, no number yet: {len(held):,} cards "
                f"({w(held):.1%} of play weight); {len(would):,} of them "
                f"({w(would):.1%}) fully covered once it has a number"
            )
            if f == "countering":
                ward = [
                    n
                    for n in held
                    if any(
                        a.cls == L and norm(a.keyword) == "ward"
                        for a in cen.abilities[n]
                    )
                ]
                lines.append(
                    f"  - of which ward (its keyword's countering link): "
                    f"{len(ward):,} cards ({w(ward):.1%})"
                )
    return lines


def lands_lost(legacy: Census, now: Census, top: int = 10) -> list[str]:
    """The lands the census's rules call covered and the corrected ones do not, by
    cause: each card's first ability that the census's rules read as covered (A or
    its proposed no-value C) and the corrected ones do not, named by the two
    readings' classes; ten lands by play weight each."""
    tot = sum(p.weight for p in now.pool.values() if p.land) or 1.0
    by: dict[str, list[str]] = defaultdict(list)
    for n, p in now.pool.items():
        if not p.land or legacy.classes[n] != "covered" or now.classes[n] in COVERED:
            continue
        before = {(a.face, a.unit, a.keyword): a for a in legacy.abilities[n]}
        cause = "other"
        for a in now.abilities[n]:
            if a.cls in (A, G, N, R):
                continue
            b = before.get((a.face, a.unit, a.keyword))
            if b is None:
                if a.unit == -1:
                    cause = (
                        f"a keyword the census's U2 dropped, an ability now ({a.group})"
                    )
                    break
                continue
            if b.sub.startswith("C2 restriction on itself (enters tapped)"):
                cause = (
                    "enters tapped and its kin: off the no-value list by the "
                    f"owner's decision ({a.group})"
                )
            elif b.cls == A and a.cls == L:
                cause = "its only effect link is of a family with no number yet"
            elif b.cls == A:
                cause = (
                    "its only link reads a payment (the check's pattern 1): "
                    "the effect is unread"
                )
            else:
                cause = f"census {b.sub} -> now {a.group}"
            break
        by[cause].append(n)
    lines = [
        "| cause | lands | land play wt | ten by play weight |",
        "|---|---|---|---|",
    ]
    for cause, ns in sorted(
        by.items(), key=lambda kv: -sum(now.pool[n].weight for n in kv[1])
    ):
        ns.sort(key=lambda n: -now.pool[n].weight)
        wt = sum(now.pool[n].weight for n in ns) / tot
        lines.append(f"| {cause} | {len(ns):,} | {wt:.1%} | {'; '.join(ns[:top])} |")
    return lines


def uncounted(cen: Census, *, land: bool = False, top: int = 5) -> list[str]:
    """Class Z by family and status word: for each "<family>: <word>" the cards
    holding an ability whose link that family's number does not count for that
    reason, their play weight, and the top cards by play weight."""
    by: dict[str, set[str]] = defaultdict(set)
    for n, p in cen.pool.items():
        if p.land != land:
            continue
        for a in cen.abilities[n]:
            if a.cls == Z:
                for r in a.reasons:
                    by[r].add(n)
    tot = sum(p.weight for p in cen.pool.values() if p.land == land) or 1.0
    w = lambda s: sum(cen.pool[n].weight for n in s) / tot  # noqa: E731
    lines = [
        "| family: status word | cards | play wt | top cards |",
        "|---|---|---|---|",
    ]
    for r, ns in sorted(by.items(), key=lambda kv: -w(kv[1])):
        names = sorted(ns, key=lambda n: -cen.pool[n].weight)
        lines.append(f"| {r} | {len(ns):,} | {w(ns):.2%} | {'; '.join(names[:top])} |")
    return lines


def class_counts(cen: Census) -> Counter[str]:
    return Counter(
        a.sub for n, p in cen.pool.items() if not p.land for a in cen.abilities[n]
    )


def diff(a: Census, b: Census) -> list[str]:
    """Which pool cards changed class between two censuses, and how much play weight."""
    moves: dict[tuple[str, str], list[str]] = defaultdict(list)
    for n in a.pool:
        x, y = a.classes.get(n, "absent"), b.classes.get(n, "absent")
        if x != y:
            moves[(x, y)].append(n)
    lines = [
        "| from | to | cards | play wt (nonland) | top cards |",
        "|---|---|---|---|---|",
    ]
    for (x, y), ns in sorted(
        moves.items(),
        key=lambda kv: -sum(a.pool[n].weight for n in kv[1] if not a.pool[n].land),
    ):
        ns.sort(key=lambda n: -a.pool[n].weight)
        wt = sum(a.pool[n].weight for n in ns if not a.pool[n].land)
        lines.append(f"| {x} | {y} | {len(ns):,} | {wt:.4f} | {'; '.join(ns[:5])} |")
    if not moves:
        lines.append("| (no card changed class) | | | | |")
    return lines


# ── the old census's own rows, for the known answer ─────────────────────────────
def attribute(
    rows: dict[str, dict], pool: dict[str, PoolCard], old: dict[str, str] | None = None
) -> list[str]:
    """The census's headline beside the corrected one, every difference attributed:
    (c) OTHER, the census's own rules on these rows against the census's own classes
    (``old``: name -> card class, from its ``pool.parquet``) — the links changed since
    its baseline, and what its text tests read that these structural ones do not; (a)
    the check's CORRECTIONS (the corrected rules on the census's families); (b) the
    FAMILIES landed since (life's number, the countering and enters links)."""
    legacy = Census.of(rows, pool, Rules.census())
    corrected = Census.of(rows, pool, replace(Rules(), families=CENSUS_FAMILIES))
    now = Census.of(rows, pool, Rules())
    out = []
    if old is not None:
        census = Census(legacy.abilities, {n: old.get(n, "absent") for n in pool}, pool)
        out += ["### the census as published (its own classes)", *headline(census), ""]
        out += [
            "### (c) other: the census's rules on these rows, against its own classes",
            *diff(census, legacy),
            "",
        ]
    out += ["### the census's rules on these rows", *headline(legacy), ""]
    out += [
        "### (a) the check's corrections and the owner's no-value list",
        *diff(legacy, corrected),
        "",
    ]
    out += [
        "### (b) the families landed since (life's number; countering, enters)",
        *diff(corrected, now),
        "",
    ]
    out += ["### now", *headline(now), ""]
    out += [
        "### Lands covered by the census's rules and not now, by cause",
        *lands_lost(legacy, now),
    ]
    return out


def diff_totals(a: Census, b: Census) -> list[str]:
    """One line a side: the cards that changed class and their play weight, and
    the net move of covered."""
    lines = []
    for land in (False, True):
        ns = [n for n, p in a.pool.items() if p.land == land]
        moved = [n for n in ns if a.classes.get(n) != b.classes.get(n)]
        tot = sum(a.pool[n].weight for n in ns) or 1.0
        gained = [n for n in moved if b.classes.get(n) in COVERED]
        lost = [n for n in moved if a.classes.get(n) in COVERED]
        w = lambda s, tot=tot: sum(a.pool[n].weight for n in s) / tot  # noqa: E731
        lines.append(
            f"- {'lands' if land else 'nonland'}: {len(moved):,} cards changed class "
            f"({w(moved):.2%} of play weight); covered +{len(gained):,} "
            f"({w(gained):.2%}), -{len(lost):,} ({w(lost):.2%})"
        )
    return lines


def summary(
    rows: dict[str, dict],
    pool: dict[str, PoolCard] | None,
    against: dict[str, dict] | None = None,
) -> Iterator[str]:
    """One screen for the merge log: the headline, the families with facts and no
    number, the top ten of the work list, and with ``against`` the cards and play
    weight that changed class."""
    whole = pool is None
    pool = pool if pool is not None else whole_bulk(rows)
    cen = Census.of(rows, pool)
    what = "the whole bulk" if whole else "the played pool"
    yield f"## Coverage ({what}: {len(pool):,} cards)"
    yield from headline(cen)
    yield ""
    yield "## The work list's top ten (nonland)"
    yield from worklist(cen, top=10)
    yield ""
    yield "## A link no number counts, by family and status word (nonland)"
    yield from uncounted(cen)
    if against is not None:
        yield ""
        yield "## Against the other dump"
        before = Census.of(against, pool)
        yield from diff_totals(before, cen)
        yield from diff(before, cen)


def report(
    rows: dict[str, dict],
    pool: dict[str, PoolCard] | None,
    against: dict[str, dict] | None = None,
) -> Iterator[str]:
    whole = pool is None
    pool = pool if pool is not None else whole_bulk(rows)
    cen = Census.of(rows, pool)
    what = "the whole bulk, each card weighted alike" if whole else "the played pool"
    yield f"## Coverage ({what}: {len(pool):,} cards)"
    yield from headline(cen)
    yield ""
    yield (
        "## The work list (nonland; alone = the cards this class alone keeps from "
        "covered)"
    )
    yield from worklist(cen)
    yield ""
    yield "## A link no number counts, by family and status word"
    yield "Nonland:"
    yield from uncounted(cen)
    yield "Lands:"
    yield from uncounted(cen, land=True)
    yield ""
    yield "## Lands"
    yield from worklist(cen, land=True, top=12)
    yield ""
    yield "## The parser's share (nonland)"
    yield from parser_share(cen)
    yield ""
    yield "## Abilities by class (nonland)"
    for k, v in sorted(class_counts(cen).items(), key=lambda kv: -kv[1]):
        yield f"- {k}: {v:,}"
    unplaced = Counter(
        lk["family"] for n in pool if n in rows for lk in rows[n].get("unplaced") or ()
    )
    errs = Counter(f for n in pool if n in rows for f in rows[n].get("errors") or {})
    yield ""
    yield (
        f"Links on no unit (listed, not classed): {dict(unplaced)}; a family's read "
        f"failed: {dict(errs)}"
    )
    if against is not None:
        yield ""
        yield "## Against the other dump (which cards changed class)"
        before = Census.of(against, pool)
        yield from diff_totals(before, cen)
        yield from diff(before, cen)


# ── the step: the rows beside a full dump ──────────────────────────────────────
def coverhash() -> str:
    """The coverage rows' stamp: the bytes of the worker that makes them (the kit
    checkout's, which every dump runs; the row of a card it writes is the target's
    ``families.card_row``, covered by the dump's ``SRCHASH``)."""
    return kit_dump.sha1((kit_dump.WORKERS / WORKER).read_bytes())


def add_rows(source: Path, out: Path, cache: Path) -> int:
    """Run the coverage worker on ``source`` into ``out`` (a finished dump of that
    source: ``SRCHASH`` equal), stamped ``COVERHASH`` and recorded in ``MADE``; rows of
    another worker are made again. 0 made, 1 failed, 2 refused."""
    out, source = Path(out), Path(source)
    if not (out / "DONE").exists() or kit_dump.stamp(
        out, "SRCHASH"
    ) != kit_dump.srchash(source):
        print(f"REFUSED: {out} is no finished dump of {source}", file=sys.stderr)
        return kit_dump.REFUSED
    made = out / "MADE"
    rows = out / ROWS
    recorded = made.read_text().splitlines() if made.exists() else []
    if (
        kit_dump.stamp(out, STAMP) == coverhash()
        and rows.is_file()
        and f"{ROWS} {kit_dump.sha256_file(rows)}" in recorded
    ):
        return 0
    rows.unlink(missing_ok=True)
    (out / STAMP).unlink(missing_ok=True)
    tmp = out / ".tmp"
    tmp.mkdir(exist_ok=True)
    log = out / "coverage.log"
    try:
        rc = kit_dump.run_worker(source, WORKER, [str(tmp / ROWS)], log, cache)
        made_now = tmp / ROWS
        if rc != 0 or not (made_now.is_file() and made_now.stat().st_size):
            print(f"FAILED: the coverage rows (see {log})", file=sys.stderr)
            return kit_dump.FAILED
        made_now.replace(rows)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    with made.open("a") as fh:
        fh.write(f"{ROWS} {kit_dump.sha256_file(rows)}\n")
    (out / STAMP).write_text(coverhash() + "\n")
    lines = log.read_text(errors="replace").splitlines() if log.exists() else []
    print((lines[-1] if lines else "")[:120], flush=True)
    return 0


def stamps_differ(a: Path, b: Path) -> str | None:
    x, y = kit_dump.stamp(Path(a), STAMP), kit_dump.stamp(Path(b), STAMP)
    if x != y:
        return (
            f"NOTE: the two dumps' rows were made by different coverage workers ({x} / "
            f"{y}): a class change may be the worker's"
        )
    return None
