"""Shared card classification helpers for hydrated card dicts."""

from __future__ import annotations

import functools
import json
import re
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from functools import cached_property
from importlib.resources import files
from typing import Any, NamedTuple

from mtg_utils._card_ir.crosswalk import (
    BASIC_LAND_TYPE_COLORS,
    land_searches,
    mana_colors,
    normalised_keyword_name,
)
from mtg_utils._card_ir.crosswalk.core import AbilityUnit, ConceptTree
from mtg_utils._card_ir.crosswalk.reads import (
    PAID_LAND,
    LandSearch,
    TypedMirrorNode,
    _present,
    ability_cost,
    could_produce,
    effect_conditional,
    entry_condition,
    filter_subtypes,
    harm_to_you,
    iter_cost_leaves,
    iter_typed_nodes,
    list_field,
    mana_restriction_kinds,
    mana_spell_types,
    produced_colors,
    replaces_mana_on_land_drop,
    self_tap_conditions,
    tag_of,
    taps_itself_entering,
    unit_land_search,
    unit_own_mana,
)
from mtg_utils._card_ir.trees import trees_for
from mtg_utils._name_index import NameIndex, build_name_index
from mtg_utils.card_colours import card_colours

SKIP_LAYOUTS = frozenset(
    # token / art_series / reversible_card are non-gameplay or cosmetic-reprint
    # printings. "reversible_card" is the Secret Lair novelty layout (e.g. Krark,
    # the Thumbless // Krark, the Thumbless): legally single-faced, with a null
    # top-level cmc/type_line, and always backed by a canonical printing — so it
    # would otherwise show up as a duplicate, mis-parsed search entry.
    ("token", "double_faced_token", "art_series", "reversible_card")
)


def is_meld_result(card: dict) -> bool:
    """Whether *card* is the combined back face of a meld pair (a melded
    permanent's characteristics), not a card. A meld card has a Magic card face on
    one side and half of an oversized card face on the other (CR 713.1); the two
    halves are used only to determine the characteristics of the melded permanent
    the pair becomes on the battlefield (CR 713.1b), which exists only once both
    cards meld (CR 701.42a). So no deck holds a meld result; its two parts are the
    cards.

    Read off the record's own ``all_parts``, never its name: the result lists its
    parts as ``meld_part`` components and is not one of them. The MTGJSON adapter
    gives the result one ``meld_part`` per part and each part one ``meld_result``
    (``_mtgjson.adapter.meld_parts``); a Scryfall record lists all three on every
    meld card, the result's own entry its ``meld_result``, so a part (which names
    itself as a ``meld_part``) is never a result under either shape."""
    if card.get("layout") != "meld":
        return False
    parts = {
        p.get("name")
        for p in card.get("all_parts") or ()
        if p.get("component") == "meld_part"
    }
    return bool(parts) and card.get("name") not in parts


def _terminate_face(text: str) -> str:
    """Ensure a DFC face's oracle ends with sentence punctuation. A single-face effect
    must not be 'completed' by text on the OTHER side of the card, but the folded text
    joins faces, so a sentence-scoped regex (``[^.]*`` and friends) could otherwise
    bridge the ``// `` boundary — e.g. 'flying' on one face + 'create a token' on the
    other reading as 'creates flying tokens'. A trailing period is the hard stop
    ``[^.]*`` respects. Most faces already end in one; keyword-only faces ('Flying',
    'Daybound') don't, so add it."""
    stripped = text.rstrip()
    if stripped and not stripped.endswith((".", "!", '"', ")", "”")):
        return stripped + "."
    return text


def get_oracle_text(card: dict) -> str:
    """Get oracle text, falling back to joined card_faces for DFCs/split cards. Each
    face is sentence-terminated first (see ``_terminate_face``) so a ``[^.]*`` regex
    can't bridge two faces of the joined text."""
    oracle = card.get("oracle_text") or ""
    if not oracle:
        # `or []`, not a .get default: the MTGJSON adapter emits `card_faces: null`
        # on single-faced records, and a vanilla creature has no oracle_text either.
        faces = card.get("card_faces") or []
        oracle = "\n// \n".join(
            _terminate_face(f.get("oracle_text", ""))
            for f in faces
            if f.get("oracle_text")
        )
    return oracle


#: The layouts a card is cast and enters by its front face alone, whose back
#: face is reached only by turning over: a nonmodal double-faced card (CR
#: 712.6a, 712.8, 712.11), a flip card (710.2), a meld card (713.1a; its
#: record is the front face).
FRONT_FACE_LAYOUTS = frozenset({"transform", "flip", "meld"})


def get_colors(card: dict) -> set[str]:
    """The card's CASTABLE colors (its ``colors`` — the mana cost's, plus a color
    indicator), folding ``card_faces`` when the top level carries none: a transform
    / flip card is cast as its FRONT face (the back never enters from hand, the same
    rule ``classifying_type_line`` applies to its type), an MDFC as either face.
    Distinct from ``color_identity``, which also counts activation and rules-text
    symbols and is the Commander family's axis; a 60-card deck's colors are the
    colors it casts."""
    colors = card.get("colors")
    if colors:
        return set(colors)
    faces = card.get("card_faces") or []
    if card.get("layout") in FRONT_FACE_LAYOUTS:
        faces = faces[:1]
    out: set[str] = set()
    for face in faces:
        out.update(face.get("colors") or [])
    return out


def get_mana_cost(card: dict) -> str:
    """Get the displayable mana cost, falling back to ``card_faces`` for DFCs.

    Transform / flip cards (and many MDFCs) carry an empty — or absent, hence
    ``None`` — top-level ``mana_cost``; the real cost lives on the front face,
    while the back of a transform card has none. Return the first face with a
    non-empty cost so a transform Saga shows its front cost and a land-front MDFC
    still finds the spell side. Single cost only (no " // " join) so the existing
    symbol renderer needs no separator handling."""
    cost = card.get("mana_cost") or ""
    if cost:
        return cost
    for face in card.get("card_faces") or []:
        face_cost = face.get("mana_cost") or ""
        if face_cost:
            return face_cost
    return ""


def extract_price(card: dict | None) -> float | None:
    """Extract USD price from a card dict, preferring usd over usd_foil."""
    if card is None:
        return None
    prices = card.get("prices") or {}
    usd = prices.get("usd")
    if usd is not None:
        return float(usd)
    usd_foil = prices.get("usd_foil")
    if usd_foil is not None:
        return float(usd_foil)
    return None


#: The price key for a finish (foil / etched); the nonfoil price is ``usd``.
FINISH_PRICE_KEYS: dict[str, str] = {"foil": "usd_foil", "etched": "usd_etched"}


def finish_price(card: Mapping | None, finish: str | None) -> float | None:
    """*card*'s USD price in *finish* — ``usd_foil`` / ``usd_etched`` for a foil or
    etched finish, ``usd`` otherwise — or None when that price isn't listed."""
    if card is None:
        return None
    value = (card.get("prices") or {}).get(FINISH_PRICE_KEYS.get(finish or "", "usd"))
    return float(value) if value is not None else None


def build_card_lookup(hydrated: Sequence[dict | None]) -> NameIndex:
    """Build a folding name -> card index from a hydrated (resolved-records) list.

    The keying — NFKD folding, every-face DFC aliases, Arena printed_name / flavor_name
    — is the shared ``_name_index`` core, so a deck author's spelling resolves to the
    canonical record regardless of case, diacritics ("Lim-Dul's Vault"), or which face
    they typed ("Hengegate Pathway"). Hydration already picked one record per name, so
    there's nothing to dedup (first-seen) and no prefilter. The returned ``NameIndex``
    folds the query on ``.get`` / ``in`` the same way the keys were folded — without
    that, a miss silently drops the card from every downstream count (lands, CMC,
    colors, legality).
    """
    return build_name_index(hydrated)


def color_identity_subset(card_identity: list[str], allowed: set[str]) -> bool:
    """Check whether a card's color identity is a subset of the allowed colors."""
    return set(card_identity).issubset(allowed)


def classifying_type_line(card: dict) -> str:
    """The type line to classify a card by. A transform/flip card enters as its FRONT
    face, so use that face's type — the back (e.g. a Saga that transforms into a Land or
    Creature) only appears conditionally and must not count for deckbuilding. Modal DFCs
    (either face is playable) and single-faced cards use the full type line.

    Use this anywhere a card's type is matched by substring (``card_type`` filters,
    serve/score classification) so a transform DFC's back-face type can't leak in —
    e.g. a Saga-front // Land-back card must not read as 'Land' for a manland search."""
    if card.get("layout") in FRONT_FACE_LAYOUTS:
        faces = card.get("card_faces")
        if faces:
            return faces[0].get("type_line", "") or card.get("type_line", "")
    return card.get("type_line", "")


#: The front-face keywords that play a nonmodal double-faced card back face up
#: (normalised): disturb casts it transformed (CR 702.146a, 712.6b), More Than
#: Meets the Eye casts it converted (702.162a), craft returns it to the
#: battlefield transformed (702.167a, 712.11a).
_BACK_FACE_PLAYED_BY = frozenset({"disturb", "morethanmeetstheeye", "craft"})


def _back_face_played(front: object) -> bool:
    """Whether a nonmodal double-faced card's back face is a face it is played
    by: its front face has a keyword that casts or returns it back face up
    (:data:`_BACK_FACE_PLAYED_BY`), or it is a Siege, which its defeat lets you
    cast transformed (CR 310.12b). A back face reached by a condition while on
    the battlefield (a Werewolf's, Cryptolith Fragment's) is not."""
    printed = {normalised_keyword_name(k) for k in getattr(front, "card_keywords", ())}
    return bool(printed & _BACK_FACE_PLAYED_BY) or "Siege" in getattr(
        front, "card_subtypes", ()
    )


def classifying_keywords(card: dict) -> tuple[str, ...]:
    """The record's ``keywords`` a card's body is classified by, as
    :func:`classifying_type_line` is its type line. The record's ``keywords``
    join the faces', so the keywords only another face prints (phase's per-face
    ``card_keywords``, compared by ``normalised_keyword_name``) come off where
    that face isn't the card's:

    - a transforming or flip card has only its front face's characteristics
      until it turns over (CR 712.6a, 712.6c, 710.2): Cryptolith Fragment, an
      artifact, is no deathtouch or flying body because Aurora of Emrakul has
      both; Delver of Secrets doesn't fly. A back face it is cast or returned
      by (disturb, More Than Meets the Eye, craft, a Siege's defeat —
      :func:`_back_face_played`) keeps its keywords;
    - an adventurer card has only its normal characteristics except on the
      stack as an Adventure (716.4): the creature's keywords, not the
      Adventure's.

    A modal double-faced card is cast or played as either face (712.8b,
    712.9) and a split card as either half (709.3), so all their keywords are
    their own. A meld card's record is its front face already. A card with no
    trees keeps the record's.

    The reads of a spell as it is cast (a cost reducer, a copy keyword) take
    the same keywords: a transforming card is cast front face up (712.8). An
    Adventure cast as one has its own characteristics (716.3a, 716.3b), but no
    adventurer card prints a keyword on its Adventure half alone (2026-11-01),
    so none loses one there."""
    keywords = tuple(card.get("keywords") or ())
    faces = card.get("card_faces") or ()
    layout = card.get("layout")
    if not keywords or not faces or layout not in (*FRONT_FACE_LAYOUTS, "adventure"):
        return keywords
    front_name = faces[0].get("name")
    trees = trees_for(card)
    front = next((t for t in trees if t.name == front_name), None)
    if front is None or (layout != "adventure" and _back_face_played(front)):
        return keywords
    printed = {
        t.name: {normalised_keyword_name(k) for k in t.card_keywords} for t in trees
    }
    other_only = set().union(
        *(kws for name, kws in printed.items() if name != front_name)
    )
    other_only -= printed[front_name]
    return tuple(k for k in keywords if normalised_keyword_name(k) not in other_only)


def _type_token_re(token: str) -> re.Pattern[str]:
    pat = _TYPE_TOKEN_CACHE.get(token)
    if pat is None:
        # A subtype is one token even when it holds a hyphen or an apostrophe
        # ("Power-Plant", "Urza's", "Assembly-Worker"), so neither is a boundary:
        # 'plant' is not Urza's Power-Plant.
        inner = r"\w'\u2019-"  # word characters, both apostrophes, a hyphen
        pat = re.compile(rf"(?<![{inner}]){re.escape(token)}(?![{inner}])")
        _TYPE_TOKEN_CACHE[token] = pat
    return pat


_TYPE_TOKEN_CACHE: dict[str, re.Pattern[str]] = {}


def type_line_has(type_line_lower: str, token_lower: str) -> bool:
    """Word-boundary type-line membership (both args pre-lowercased).

    A type filter must match whole type-line TOKENS, never substrings of
    another type: 'rat' is not a Pirate ("pi[rat]e"), 'orc' is not a Sorcery,
    'mount' is not a Mountain, 'bat' is not a Battle (CR 205.3 — each subtype
    is its own word), and 'plant' is not Urza's Power-Plant (a hyphen or an
    apostrophe sits inside one subtype, CR 205.3i). Multi-word filters ("basic
    land") match as a bounded phrase."""
    return _type_token_re(token_lower).search(type_line_lower) is not None


def is_land(card: dict) -> bool:
    """Check if the card's (front-face) type line contains 'Land'."""
    return "Land" in classifying_type_line(card)


def nonland_face(card: dict) -> bool:
    """Whether a land card has a face that is no land: a modal double-faced
    spell // land (Tangled Florahedron // Tangled Vale), which is cast as its
    spell face (CR 712.8) or played as a land with its land face up (CR
    712.9). A Pathway's two faces are both lands; a transform card is its
    front face (:func:`classifying_type_line`)."""
    faces = classifying_type_line(card).split("//")
    return len(faces) > 1 and any("Land" not in face for face in faces)


def is_creature(card: dict) -> bool:
    """Check if the card's (front-face) type line contains 'Creature'."""
    return "Creature" in classifying_type_line(card)


def is_creature_or_planeswalker(card: dict) -> bool:
    """Whether the card's (front-face) type line is a creature's or a
    planeswalker's — what a polymorph reveals for (Jace, Multiverse Architect's
    -3: "until you reveal a creature or planeswalker card")."""
    line = classifying_type_line(card)
    return "Creature" in line or "Planeswalker" in line


#: The basic land names: the five basic land types (CR 305.6) plus Wastes; a
#: Snow-Covered basic shares the name with its prefix stripped.
BASIC_LAND_NAMES: frozenset[str] = frozenset(
    {"Plains", "Island", "Swamp", "Mountain", "Forest", "Wastes"}
)


def is_basic_land_name(name: str) -> bool:
    """Whether a card NAME is a basic land's (for a names-only read with no record —
    ``is_basic_land`` is the record read)."""
    return name.removeprefix("Snow-Covered ") in BASIC_LAND_NAMES


def is_basic_land(card: dict) -> bool:
    """A basic land, including Snow basics: a land whose type line says 'Basic'.

    The ``is_land`` guard keeps a non-land card that merely mentions "basic" in
    its text from matching. Centralizes the basic-land test that had drifted into
    three incompatible private helpers (legality_audit, tuner swaps, deck-forge).
    """
    return is_land(card) and "basic" in (card.get("type_line") or "").lower()


#: The evasion keyword abilities (a body that gets past blockers, CR 509.1b) —
#: read off the record's ``keywords``. Landwalk is one (702.14c: "can't be blocked
#: as long as the defending player controls" a land of its type); a record lists
#: "Landwalk" beside the specific "Islandwalk".
EVASION_KEYWORDS: frozenset[str] = frozenset(
    {
        "Flying",
        "Menace",
        "Trample",
        "Shadow",
        "Fear",
        "Intimidate",
        "Skulk",
        "Horsemanship",
        "Landwalk",
    }
)


def has_evasion(card: dict) -> bool:
    """Whether a card carries one of ``EVASION_KEYWORDS`` (its classifying
    face's, :func:`classifying_keywords`)."""
    return any(k in EVASION_KEYWORDS for k in classifying_keywords(card))


def card_pt_int(card: dict, field: str = "power") -> int:
    """A creature's printed power/toughness as an int, defaulting non-numeric
    values (``*``, ``X``, missing) to 0. Centralizes the parse that had been
    reimplemented in the gauntlet builder, tuner metrics, and signal specs."""
    try:
        return int(str(card.get(field) or 0))
    except (TypeError, ValueError):
        return 0


_COLOR_PIP_RE = re.compile(r"\{([WUBRG])\}")


def count_color_pips(mana_cost: str) -> dict[str, int]:
    """Count colored mana pips (W/U/B/R/G) in a mana-cost string.

    The shared primitive behind every pip tally (mana_audit pip demand, the
    goldfish color model, the custom-format classifier), which had reimplemented
    the same ``{([WUBRG])}`` scan. Callers that need a card's faces (modal DFCs)
    pick the cost string first, then pass it here.
    """
    out: dict[str, int] = {}
    for m in _COLOR_PIP_RE.finditer(mana_cost or ""):
        out[m.group(1)] = out.get(m.group(1), 0) + 1
    return out


# The regexes from here to ``ramp_by_text`` are ITS no-coverage text degrade (ADR-0051)
# and stay; every other card read in this module goes through phase's trees.
# ``_REMINDER_RE`` is also ``twohg_scan``'s oracle-text fallback.
#
# Reminder text (always parenthetical) describes a TOKEN's ability, not the card's own
# — so a counterspell that hands an opponent Treasures carries "(… Add one mana …)" even
# though it produces no mana for you.
_REMINDER_RE = re.compile(r"\([^)]*\)")
# Firebending's reminder ("add {R}. This mana lasts until end of combat.", CR
# 702.189a): combat-only mana, never ramp (Dan, 2026-10-09).
_COMBAT_MANA_REMINDER_RE = re.compile(r"\([^)]*until end of combat[^)]*\)")
_ADD_MANA_RE = re.compile(
    r"add\s+(?:\{|(?:one|two|three|four|five|six|seven|eight|nine|ten|x) mana\b"
    r"|mana of|an amount of (?:mana|\{))"
)
# Mana AMPLIFIERS: "add(s) an additional {X}/mana" when you tap a land (Nirkana
# Revenant, Crypt Ghast, Caged Sun, Gauntlet of Power, High Tide, Bubbling Muck). The
# mana symbol isn't adjacent to "add", so _ADD_MANA_RE misses it — but they ramp you
# (extra mana per land); symmetric ones (Mana Flare) still ramp the controller.
_AMPLIFY_MANA_RE = re.compile(
    r"adds? an additional (?:\{|mana|one mana)", re.IGNORECASE
)
# Land-acceleration ramp that adds no mana directly: extra land drops (Azusa,
# Exploration, Dryad of the Ilysian Grove) and putting a land from hand into play
# (Arboreal Grazer, Burgeoning) — both accelerate your mana via lands.
_EXTRA_LAND_RE = re.compile(r"play [^.]{0,18}additional lands?", re.IGNORECASE)
_LAND_FROM_HAND_RE = re.compile(
    r"put a land card from your hand onto the battlefield", re.IGNORECASE
)
# A land search naming basic land types ("a Forest card", "a Plains or Island card").
_FETCH_BASIC_LAND_PATTERN = re.compile(
    r"[Ss]earch your library for (?:a |an )?(?:basic )?"
    r"((?:Plains|Island|Swamp|Mountain|Forest)"
    r"(?:(?:,|,? or) (?:Plains|Island|Swamp|Mountain|Forest))*)"
    r"(?: card| land)"
)
# Phrases that hand a created token to someone other than you (An Offer You Can't
# Refuse: "Its controller creates two Treasure tokens").
_OPPONENT_DIRECTED = (
    "its controller",
    "target opponent",
    "each opponent",
    "target player",
)


def ramp_by_text(card: dict) -> bool:
    """Oracle-text read of "is this nonland card ramp" — the NO-COVERAGE DEGRADE only.

    ``_analysis.roles.is_ramp`` owns the ramp answer (the ``ramp`` preset, a view
    over the signal path — ADR-0051) and falls back here ONLY for a card the signal
    path cannot see: a synthetic record with no ``oracle_id``, or a run with no
    phase card-data. Do not call this to classify a real card — ask ``roles.is_ramp``.

    Note: mana-token makers (Treasure/Gold/Powerstone) are detected only via the
    token's "Add … mana" reminder text (the second ``_ADD_MANA_RE`` branch below).
    A printing that omits that reminder text is not counted as ramp here — counting
    raw "create a Treasure" would also sweep in one-shot value tokens, so widening
    it is a deliberate policy choice, not made here.
    """
    if is_land(card):
        return False

    oracle = get_oracle_text(card)
    oracle_lower = _COMBAT_MANA_REMINDER_RE.sub("", oracle.lower())

    # Non-land cards that add mana in any form:
    #   "Add {C}{C}" / "Add {G}" — mana symbols
    #   "Add one mana of any color" — flexible mana (e.g. Birds of Paradise)
    #   "add mana of that color" — conditional mana (e.g. Bloom Tender)
    #   "Add X mana" — scaled mana (e.g. Nykthos)
    # The card ITSELF adds mana when the match survives stripping reminder text.
    if _ADD_MANA_RE.search(_REMINDER_RE.sub("", oracle_lower)):
        return True
    # Otherwise the only "add mana" is a token's reminder (Treasure/Gold/…). That's ramp
    # when YOU keep the token (Dockside, Smothering Tithe), NOT when it's handed to an
    # opponent (An Offer You Can't Refuse counters a spell, Treasuring its controller).
    if _ADD_MANA_RE.search(oracle_lower):
        return not any(p in oracle_lower for p in _OPPONENT_DIRECTED)

    # Mana amplifiers ("add an additional {X}" per land tapped) ramp you too.
    if _AMPLIFY_MANA_RE.search(oracle_lower):
        return True
    # Cards that search the library for a LAND and put it onto the battlefield are ramp.
    # Require the battlefield destination — a land TUTOR to hand (Moonsilver Key, Sylvan
    # Scrying) adds no mana and drops no land, so it is not acceleration — and match the
    # land by basic-land subtype name / "land card" / "basic land", not a raw "land"
    # substring (which missed "Forest card" yet let "Island" slip through).
    if (
        "search your library for" in oracle_lower
        and "onto the battlefield" in oracle_lower
        and (
            _FETCH_BASIC_LAND_PATTERN.search(oracle)
            or "land card" in oracle_lower
            or "basic land" in oracle_lower
        )
    ):
        return True
    # Land-acceleration that adds no mana: extra land drops (Azusa) and put-a-land-from-
    # hand (Arboreal Grazer, Burgeoning) — both ramp your lands ahead of the curve.
    return bool(
        _EXTRA_LAND_RE.search(oracle_lower) or _LAND_FROM_HAND_RE.search(oracle_lower)
    )


# The removal text degrade (:func:`removal_reach_by_text`): a card that destroys,
# exiles, burns, shrinks, forces the sacrifice of, or bounces a permanent on the
# board, whether it can take a planeswalker, and its mana-value floor.
_TEXT_REMOVAL = re.compile(
    r"\b(?:destroy|exile) (?:up to \w+ )?(?:target|all|each)\b"
    r"|\bdeals? (?:\w+ )?damage to (?:any target|each creature"
    r"|(?:up to \w+ )?target (?!opponent|player))"
    # a toughness cut that can kill — never Pradesh Gypsies' "-2/-0"
    r"|\bgets? -\d+/-[1-9]\d*"
    r"|\bsacrifices? (?:a|an|\w+) (?:[\w-]+ )*?(?:creature|planeswalker|permanent)"
    r"|\breturn (?:up to \w+ )?target (?:[\w-]+ )*?(?:creature|permanent)\b(?! card)"
)
_TEXT_BOARD = re.compile(
    r"\bany target\b|\btarget (?:[\w-]+ )*?(?:creature|planeswalker|permanent)\b"
    r"|\b(?:each|all) (?:[\w-]+ )*?(?:creatures?|planeswalkers?|permanents?)\b"
)
_TEXT_WALKERS = re.compile(
    r"\bany target\b|\bplaneswalkers?\b|\btarget (?:nonland |nontoken )?permanent\b"
)
_TEXT_MV_FLOOR = re.compile(r"\bmana value (\d+) or greater\b")


class TextRemovalReach(NamedTuple):
    """What :func:`removal_reach_by_text` reads off a card's oracle text."""

    removes: bool  # removes a permanent on the board
    walkers: bool  # can take a planeswalker
    mv_floor: int | None  # the lowest "mana value N or greater" it names


def removal_reach_by_text(card: dict) -> TextRemovalReach:
    """Oracle-text read of a card's removal — the NO-COVERAGE DEGRADE only, like
    :func:`ramp_by_text`.

    ``_analysis.roles.role_of`` owns the removal answer (the interaction presets, a
    view over the signal path) and falls back here ONLY for a card phase has no
    concept trees for — a set newer than the phase pin, a synthetic record — and so
    does ``twohg_scan``'s removal reach, on the same gate. Do not call this to
    classify a covered card.
    """
    text = _REMINDER_RE.sub("", get_oracle_text(card)).lower()
    floors = [int(n) for n in _TEXT_MV_FLOOR.findall(text)]
    return TextRemovalReach(
        removes=bool(_TEXT_REMOVAL.search(text) and _TEXT_BOARD.search(text)),
        walkers=bool(_TEXT_WALKERS.search(text)),
        mv_floor=min(floors) if floors else None,
    )


def _face_basic_land_colors(card: dict) -> set[str]:
    """The colours of the basic land types on the card's own type line: a land
    with a basic land type taps for that type's colour by its intrinsic ability
    (CR 305.6), even with no text box. Per " // " face, so a non-land face's
    subtypes never count. A type-line read: it holds for a card phase has no
    trees for (a new-set dual)."""
    out: set[str] = set()
    for face in (card.get("type_line") or "").split(" // "):
        if "Land" not in face:
            continue
        low = face.lower()
        out.update(
            color
            for land_type, color in BASIC_LAND_TYPE_COLORS.items()
            if type_line_has(low, land_type.lower())
        )
    return out


def _taps_for_mana(card: dict) -> bool:
    """Whether the card itself adds mana: a ``Mana`` effect in its trees, or a basic
    land type on a land's type line (CR 305.6)."""
    return bool(_face_basic_land_colors(card)) or any(
        mana_colors(tree) for tree in trees_for(card)
    )


def color_sources(card: dict, deck: DeckLands | None = None) -> set[str]:
    """Which colours of mana a card can produce: ``{"any"}``, a set of colour letters,
    ``{"C"}`` for colorless only, or empty.

    With ``deck`` (a caller that has the deck in hand: the mana audit) the answer is
    :func:`mana_source`'s for that deck, any-use and restricted mana together: a
    basic land search makes only the colours of the deck's own basics, a typed one
    those of the deck's lands with its types, and a commander-identity source the
    identity. ``{"any"}`` then means all five.

    Read off phase's trees: the card's own ``Mana`` effects
    (``crosswalk.mana_colors`` — Arcane Sanctum's {W}, {U}, or {B} is all three;
    a filter land's combinations, Cascade Bluffs U/R; a deck-dependent kind such as
    Command Tower reads ``"any"``), plus a land search of YOURS that puts the land
    onto the battlefield (``crosswalk.land_searches`` — a fetch land's types; a basic
    land of any type reads ``"any"``), plus the basic land types on a land's type line
    (CR 305.6). A Treasure maker is not a colour source — this module's own
    decision: the Treasure is a one-shot sacrifice, so ramp counts it and colour
    balance doesn't — and a landcycling card's search puts the land into hand (CR
    702.29e), so it adds no colour. A card phase has no trees for reads its type
    line only."""
    if deck is not None:
        source = mana_source(card, deck)
        if source is None:
            # No source for the measure (a ritual's one-shot mana: Culling
            # Ritual; a trigger's: Omnath, Locus of the Void): the card's own
            # colours, as the balance always read them.
            return color_sources(card)
        made = set(source.colors)
        for restricted in source.restricted:
            made |= restricted.colors
        if made >= _WUBRG:
            return {"any"}
        if made == {"C"}:
            return {"C"}
        made.discard("C")
        return made
    colors = _face_basic_land_colors(card)
    for tree in trees_for(card):
        produced = mana_colors(tree)
        if produced == "any":
            return {"any"}
        colors |= produced
        for search in land_searches(tree):
            if not search.to_battlefield:
                continue
            if not isinstance(search.colors, frozenset):  # any / any_basic
                return {"any"}
            colors |= search.colors
    if colors == {"C"}:
        return {"C"}
    colors.discard("C")
    return colors


class LandFetch(NamedTuple):
    """What a "search your library for a land" effect actually delivers.

    ``color_sources`` answers the coarse question (which colors could this make,
    with a generic basic search collapsing to ``{"any"}``). Simulators need three
    more facts before they can credit mana for the effect, so they live here rather
    than being re-derived per consumer:

    * ``colors`` — resolved against the deck's own basics, because a generic
      "basic land" search can only find what the deck actually runs.
    * ``to_battlefield`` — a search that puts the land in *hand* produces no mana
      now; only "onto the battlefield" does.
    * ``enters_tapped`` — delays the land by a turn.
    * ``on_etb`` — True for the card's own enters trigger (Wood Elves; Primeval
      Herald's "enters or attacks", whose enters event is an ETB per CR 603.6a).
      False means the fetch sits behind
      an activation cost the caller must price itself. Note CR 302.6 scopes summoning
      sickness to *creatures*, so an artifact fetcher may legally tap the turn it
      enters; the unmodeled cost, not sickness, is why callers generally skip these.
    * ``count`` — lands it puts where it puts them. Explosive Vegetation and Krosan
      Verge fetch two.
    """

    colors: frozenset[str]
    to_battlefield: bool
    enters_tapped: bool
    on_etb: bool
    count: int


def land_fetch_profile(
    card: dict, *, deck_basic_colors: frozenset[str] = frozenset()
) -> LandFetch | None:
    """Resolve the card's land search, or ``None`` when it has none of YOUR library.

    Scryfall leaves ``produced_mana`` empty for every land whose only mana ability
    is sacrificing itself to fetch a basic (Evolving Wilds, Hobbit Hole), so a
    model keyed solely off ``produced_mana`` scores them as colorless while still
    counting them toward available mana — reporting *more* color screw the more
    fixing a deck runs. See tests/mtg-utils/test_playtest_goldfish.py.

    Read off phase's trees (``crosswalk.land_searches``): an opponent's compensation
    search (Path to Exile, Ghost Quarter) is not the card's, and a landcycling
    search is left out — it functions only while the card is in your hand (CR
    702.29a). The search that reaches the battlefield is the profile's; a basic land
    of any type, or any land card, resolves to ``deck_basic_colors`` — what the
    deck's own basics can make.

    ``None`` means "no land-search effect here". A returned profile with an EMPTY
    ``colors`` means "there is one, but it can't be resolved" — a generic basic
    search in a deck running no basics. Keeping those distinct lets a caller label
    the card a fetch (deck-stats) or warn about it, instead of silently treating an
    unresolvable fetch as if the card had no such ability at all. A card phase has
    no trees for has no profile.
    """
    searches = [
        s for tree in trees_for(card) for s in land_searches(tree) if not s.cycling
    ]
    if not searches:
        return None
    landing = [s for s in searches if s.to_battlefield] or searches
    primary = landing[0]
    colors: set[str] = set()
    for search in landing:
        if isinstance(search.colors, frozenset):
            colors |= search.colors
        else:  # any_basic / any: what the deck's own basics can make
            colors |= deck_basic_colors
    return LandFetch(
        colors=frozenset(colors),
        to_battlefield=primary.to_battlefield,
        enters_tapped=primary.enters_tapped,
        on_etb=primary.on_self_etb,
        count=primary.count,
    )


_WUBRG = frozenset("WUBRG")
_COLOR_LETTERS = "WUBRG"


def _front_permanent(card: Mapping) -> bool:
    """Whether a card is a permanent card (its front face is no instant or sorcery)."""
    line = classifying_type_line(dict(card)).split(" // ")[0]
    return not ("Instant" in line or "Sorcery" in line)


def _granted_land_types(card: dict) -> frozenset[str]:
    """The basic land types a card's own static ability gives every land (or
    every land you control): Urborg, Tomb of Yawgmoth's Swamp, Yavimaya's
    Forest, Prismatic Omen's five (CR 305.7: a land that gains a basic land type
    keeps its own and gains the type's mana ability)."""
    out: set[str] = set()
    for sdef in _land_statics(card):
        for mod in list_field(sdef, "modifications"):
            tag = tag_of(mod)
            if tag == "AddSubtype":
                sub = getattr(mod, "subtype", None)
                if sub in BASIC_LAND_TYPE_COLORS:
                    out.add(sub)
            elif tag == "AddAllBasicLandTypes":
                out.update(BASIC_LAND_TYPE_COLORS)
    return frozenset(out)


def _land_statics(card: dict) -> Iterable[object]:
    """The card's static abilities that affect every land, or every land you
    control (an ``affected`` of plain lands: no other property or type), while
    the card is on the battlefield: not one that works only from another zone
    (Riftstone Portal's grant "as long as this card is in your graveyard", whose
    ``active_zones`` name only the graveyard; the measure counts the cards seen,
    not a graveyard)."""
    for tree in trees_for(card):
        for unit in tree.units:
            if unit.origin != "static":
                continue
            for sdef in unit.static_defs():
                zones = list_field(sdef, "active_zones")
                if zones and "Battlefield" not in zones:
                    continue
                aff = getattr(sdef, "affected", None)
                if tag_of(aff) != "Typed":
                    continue
                if getattr(aff, "controller", None) not in (None, "You"):
                    continue
                if list_field(aff, "properties"):
                    continue
                if list(getattr(aff, "type_filters", None) or ()) != ["Land"]:
                    continue
                yield sdef


@dataclass(frozen=True)
class DeckLands:
    """What a mana source makes depends on the deck it is in: the lands a land
    search can find (CR 701.23a: a search finds a card in that zone matching the
    description), the commander's colour identity a Command Tower or an Arcane
    Signet adds (CR 903.4f: with no commander that part of the ability does
    nothing), the permanents whose colours a Bloom Tender counts, and which
    colour a land that chooses one as it enters is given. ``identity`` is
    ``None`` for a deck with no commander. ``demand`` is the deck's colours, the
    most pips first; ``copies`` the copies of each card the deck holds."""

    lands: tuple[dict, ...]
    identity: frozenset[str] | None = None
    permanents: tuple[dict, ...] = ()
    demand: tuple[str, ...] = ()
    copies: tuple[tuple[str, int], ...] = ()
    #: A land read as a candidate add (:meth:`with_land`): its search is served
    #: after the deck's own fetches.
    candidate: str = ""

    @classmethod
    def of(
        cls,
        records: Iterable[Mapping],
        identity: Iterable[str] | None = None,
        *,
        quantities: Mapping[str, int] | None = None,
    ) -> DeckLands:
        """The deck read from its records (any order; a repeated record is a
        copy, unless ``quantities`` gives each name's copies) and its
        commander's colour identity (``None`` without a commander)."""
        lands: dict[str, dict] = {}
        permanents: dict[str, dict] = {}
        nonland: dict[str, dict] = {}
        counts: dict[str, int] = {}
        for r in records:
            name = str(r.get("name", ""))
            counts[name] = counts.get(name, 0) + 1
            if counts[name] > 1:
                continue
            rec = dict(r)
            if is_land(rec):
                lands[name] = rec
            else:
                nonland[name] = rec
            if _front_permanent(rec):
                permanents[name] = rec
        if quantities is not None:
            counts = {n: int(quantities.get(n, c)) for n, c in counts.items()}
        pips: dict[str, int] = dict.fromkeys(_COLOR_LETTERS, 0)
        for name, rec in nonland.items():
            for c, n in count_color_pips(get_mana_cost(rec)).items():
                pips[c] += n * counts.get(name, 1)
        demand = tuple(
            sorted(
                (c for c in _COLOR_LETTERS if pips[c]),
                key=lambda c: (-pips[c], _COLOR_LETTERS.index(c)),
            )
        )
        return cls(
            lands=tuple(lands.values()),
            identity=None if identity is None else frozenset(identity) & _WUBRG,
            permanents=tuple(permanents.values()),
            demand=demand,
            copies=tuple(counts.items()),
        )

    def copies_of(self, name: str) -> int:
        """The copies of ``name`` the deck holds (1 for a card it doesn't)."""
        return dict(self.copies).get(name, 1)

    def with_land(self, card: Mapping) -> DeckLands:
        """This deck with one copy of ``card`` added as its last land (a
        candidate add: the deck's own fetches find their lands first)."""
        name = str(card.get("name", ""))
        if any(r.get("name") == name for r in self.lands):
            return self
        return DeckLands(
            lands=(*self.lands, dict(card)),
            identity=self.identity,
            permanents=(*self.permanents, dict(card)),
            demand=self.demand,
            copies=(*self.copies, (name, 1)),
            candidate=name,
        )

    @cached_property
    def land_types(self) -> frozenset[str]:
        """The basic land types the deck's lands have, printed or given by one
        of the deck's own permanents (Urborg makes every land a Swamp)."""
        out: set[str] = set()
        for land in self.lands:
            low = classifying_type_line(land).lower()
            out.update(
                t for t in BASIC_LAND_TYPE_COLORS if type_line_has(low, t.lower())
            )
        for perm in self.permanents:
            out |= _granted_land_types(perm)
        return frozenset(out)

    @cached_property
    def granted_land_types(self) -> frozenset[str]:
        """The basic land types one of the deck's permanents gives every land
        (Urborg, Tomb of Yawgmoth's Swamp)."""
        out: set[str] = set()
        for perm in self.permanents:
            out |= _granted_land_types(perm)
        return frozenset(out)

    @cached_property
    def pool_colors(self) -> frozenset[str]:
        """The colours the deck's lands could produce themselves (CR 106.7), for
        a land whose mana is "any type a land you control could produce"
        (Reflecting Pool): each land's own colours, never its searches', and
        never another such land's."""
        out: set[str] = set()
        for land in self.lands:
            out |= _direct_colors(land, self)
        return frozenset(out) - {"C"}

    @cached_property
    def fetch_colors(self) -> dict[str, frozenset[str]]:
        """``name -> colours`` each of the deck's fetch lands can give untapped,
        the lands the deck holds shared among them (:func:`_allocate`)."""
        return _allocate(self)

    @cached_property
    def fetch_targets(self) -> tuple[tuple[dict, int], ...]:
        """``(land, copies)`` for every land of the deck one of its fetch lands
        can find: the supply the fetches share (the colour-screw measure caps
        what the fetches seen can pay together by it)."""
        names: dict[str, dict] = {}
        for land in self.lands:
            for found, _ok in _found_by(land, self) or ():
                names.setdefault(str(found.get("name", "")), found)
        return tuple((r, self.copies_of(n)) for n, r in names.items())


def _allocate(deck: DeckLands) -> dict[str, frozenset[str]]:
    """Which colours each of the deck's fetch lands can give untapped when
    several share the same targets: for each colour, the fetches are served one
    at a time, the one with the fewest reachable lands of that colour first (a
    candidate add, last), each copy taking one copy of a land that makes it;
    a fetch gets the colour if a copy of it is served. One Sunken Hollow makes
    one fetch black, not five."""
    fetchers: list[tuple[str, int, list[tuple[dict, bool]]]] = []
    for land in deck.lands:
        found = _found_by(land, deck)
        if found is not None:
            name = str(land.get("name", ""))
            fetchers.append((name, deck.copies_of(name), found))
    made = {str(r.get("name", "")): _direct_colors(r, deck) for r in deck.lands}
    out: dict[str, set[str]] = {n: set() for n, _q, _f in fetchers}
    for colour in (*_COLOR_LETTERS, "C"):
        left: dict[str, int] = {}
        wants: list[tuple[bool, int, int, str, int, list[str]]] = []
        for order, (name, q, found) in enumerate(fetchers):
            targets = [
                str(r.get("name", ""))
                for r, untapped in found
                if untapped and colour in made.get(str(r.get("name", "")), frozenset())
            ]
            if not targets:
                continue
            for t in targets:
                left[t] = deck.copies_of(t)
            reach = sum(deck.copies_of(t) for t in targets)
            wants.append((name == deck.candidate, reach, order, name, q, targets))
        for *_key, name, q, targets in sorted(wants):
            need = q
            for t in sorted(targets, key=lambda t: -left[t]):
                take = min(need, left[t])
                left[t] -= take
                need -= take
                if not need:
                    break
            if need < q:
                out[name].add(colour)
    return {n: frozenset(c) for n, c in out.items()}


class RestrictedMana(NamedTuple):
    """Mana a source makes that may be spent only on some spells (CR 106.6):
    ``kinds`` are phase's restriction tags (``reads.mana_restriction_kinds``),
    ``spell_types`` the spell types it is limited to (``reads.mana_spell_types``)."""

    colors: frozenset[str]
    kinds: tuple[str, ...]
    spell_types: tuple[str, ...]


class ManaSource(NamedTuple):
    """What one card gives a deck's mana, read for THAT deck (:func:`mana_source`).

    ``colors`` are the colours (``W``..``G``; ``C`` for colorless) of the mana it
    can spend on any spell; ``restricted`` the mana it can spend only on some
    (:func:`restricted_mana_pays`). ``kind`` is ``land`` (a land, whatever it
    makes), ``permanent`` (a nonland permanent with a mana ability of its own, or
    one that gives every land a colour) or ``search`` (a nonland card whose spell
    or enters trigger puts a land onto the battlefield: Rampant Growth, Wood
    Elves). ``mana_value`` is what it costs to cast (0 for a land). ``grants``
    are the colours every land of yours also makes while it is on the
    battlefield (Urborg's black, Chromatic Lantern's five); ``found`` a land's
    colours that come only from the lands its search finds."""

    kind: str
    colors: frozenset[str]
    restricted: tuple[RestrictedMana, ...]
    mana_value: int
    grants: frozenset[str] = frozenset()
    #: For a land, the colours it makes only by the lands its search finds.
    found: frozenset[str] = frozenset()
    #: For a land, the colours it makes only while another land of yours makes
    #: them (Reflecting Pool: :func:`echo_colors`); not in ``colors``.
    echo: frozenset[str] = frozenset()


def _among_permanents(node: object, deck: DeckLands) -> frozenset[str]:
    """The colours among the deck's permanents a "colors among permanents you
    control" mana reads (Bloom Tender; Plaza of Heroes' legendary ones): those
    of the deck's permanent cards the filter names, as if they were on the
    battlefield (a stated reading)."""
    filt = getattr(node, "filter", None)
    legendary = any(
        tag_of(p) == "HasSupertype" and getattr(p, "value", None) == "Legendary"
        for p in list_field(filt, "properties")
    )
    out: set[str] = set()
    for perm in deck.permanents:
        if legendary and "Legendary" not in classifying_type_line(perm):
            continue
        out |= get_colors(perm)
    return frozenset(out) & _WUBRG


def _deck_produced(
    node: TypedMirrorNode,
    deck: DeckLands,
    *,
    other: frozenset[str] = frozenset(),
    strict: bool = False,
) -> frozenset[str]:
    """The colours one ``Mana`` effect adds in ``deck``.

    - ``AnyInCommandersColorIdentity``: the commander's identity; none without a
      commander (CR 903.4f).
    - ``AnyTypeProduceableBy`` (Reflecting Pool, Horizon of Progress): none of
      its own. "One mana of any type that a land you control could produce" is
      a colour only while another land of yours makes it (CR 106.7 defines
      "could produce"): it is read apart, as :func:`echo_colors`.
    - ``ChosenColor`` (a Thriving land, Utopia Sprawl): its fixed colour, and
      the deck's most-demanded colour it doesn't otherwise make (``other``: an
      Aura's enchanted land's colour), the colour a player names as it enters (a
      stated reading).
    - ``AnyOneColorAmongPermanents`` / ``DistinctColorsAmongPermanents``:
      :func:`_among_permanents` (none with ``strict``).
    - An opponent's lands (``could_produce``; Exotic Orchard): every colour, those
      lands not being known (a stated reading); none with ``strict``, whose
      colours are the land's own.
    - Any other any-colour kind is every colour."""
    produced = getattr(node, "produced", None)
    tag = tag_of(produced)
    lands = could_produce(node)
    if lands in ("you", PAID_LAND) or (strict and lands is not None):
        return frozenset()
    if tag == "AnyInCommandersColorIdentity":
        return deck.identity or frozenset()
    if tag in ("AnyOneColorAmongPermanents", "DistinctColorsAmongPermanents"):
        # ``strict``: colours that need other permanents on the battlefield are
        # not the land's own (the land pass).
        return frozenset() if strict else _among_permanents(produced, deck)
    if tag == "ChosenColor":
        fixed = _MANA_LETTER.get(str(getattr(produced, "fixed_alternative", "")))
        own = {fixed} if fixed else set()
        chosen = next((c for c in deck.demand if c not in own and c not in other), None)
        if chosen is None:
            return _WUBRG if not deck.demand else frozenset(own)
        return frozenset({*own, chosen})
    got = produced_colors(node)
    return _WUBRG if got == "any" else frozenset(got)


_MANA_LETTER = {
    "White": "W",
    "Blue": "U",
    "Black": "B",
    "Red": "R",
    "Green": "G",
    "Colorless": "C",
}


def _condition_holds(ability: object, deck: DeckLands, *, unknown: bool = True) -> bool:
    """Whether an ability's "Activate only if ..." can hold in ``deck``. A
    condition that you control a land of a basic land type (the Tainted lands'
    Swamp, a Verge's "an Island or a Swamp") holds by the one share rule for "you
    control a land of type X" (:data:`LAND_TYPE_SHARE`), whether or not one is in
    play yet: a stated reading. Any other condition (Spire of Industry's
    artifact) is read as ``unknown`` says: holding by default, as the colour
    balance always read it."""
    for res in list_field(ability, "activation_restrictions"):
        typed = False
        for node in iter_typed_nodes(res):
            if tag_of(node) != "ObjectCount":
                continue
            types = {
                t
                for t in filter_subtypes(getattr(node, "filter", None))
                if t in BASIC_LAND_TYPE_COLORS
            }
            if types:
                typed = True
                if not land_type_held(deck, types):
                    return False
        if not typed and not unknown:
            return False
    return True


def _own_mana(
    card: dict, deck: DeckLands, *, strict: bool = False
) -> tuple[frozenset[str], tuple[RestrictedMana, ...]]:
    """The colours a permanent's own mana abilities make for ``deck``, any use
    and restricted apart.

    An ability counts when its activation condition can hold in the deck
    (:func:`_condition_holds`). Its cost is not weighed: a filter (Cascade
    Bluffs, Prophetic Prism, Shimmering Grotto) turns another mana into its
    colours, so it fixes without adding and is read as a source of them (a
    stated reading: exact unless every other source is needed for a pip of its
    own), and a one-use source (Lotus Petal) pays the one spell it is used for.
    An Aura's "whenever enchanted land is tapped for mana, its controller adds
    an additional" mana (Utopia Sprawl, Wild Growth) is the Aura's own.

    ``strict`` is the land pass's narrower question, a colour the land makes on
    its own, every turn (:data:`_REAL_MANA_EFFECTS`): an activated mana ability
    whose only cost is {T}, with life at most (no mana — a filter, Three Tree
    City's {2} —, no energy — Aether Hub —, no sacrifice — Archaeological Dig —,
    no other permanent — Holdout Settlement, Lazotep Quarry), costing you at
    most :data:`MAX_LAND_HARM` life a use in all (``harm_to_you``: Mana
    Confluence's 1 paid, a pain land's 1 damage; not Tarnished Citadel's 3),
    whose ability does nothing else but deal its damage to you or make you lose
    life (an unparsed rider — Corrupted Crossroads' devoid restriction —, or an
    opponent taking the land — Rainbow Vale — is something else), whose mana is
    not conditional (Gemstone Caverns' luck counter) and not spend-restricted,
    and with no activation condition but a land type the deck runs (a Verge, a
    Tainted land; a stated reading)."""
    colors: set[str] = set()
    restricted: list[RestrictedMana] = []
    for tree in trees_for(card):
        enchanted: frozenset[str] = frozenset()
        aura = "Aura" in tree.card_subtypes
        if aura:
            enchanted = frozenset(
                BASIC_LAND_TYPE_COLORS[t]
                for t in filter_subtypes(tree.card_enchant_filter)
                if t in BASIC_LAND_TYPE_COLORS
            )
        for unit in tree.units:
            if unit.origin == "trigger" and not aura:
                continue
            if unit.origin not in ("ability", "static", "trigger"):
                continue
            if strict and (
                unit.origin != "ability"
                or any(tag_of(c.node) not in _REAL_MANA_EFFECTS for c in unit.effects)
                or (harm := harm_to_you(unit)) is None
                or harm > MAX_LAND_HARM
            ):
                continue
            pairs = list(unit_own_mana(unit))
            # River of Tears: "add {U}. If you played a land this turn, add {B}
            # instead" — on the turns the measure asks about (a land drop made),
            # the instead colour, the other never (stated)
            if any(replaces_mana_on_land_drop(ab, eff) for eff, ab in pairs):
                pairs = [
                    (eff, ab)
                    for eff, ab in pairs
                    if replaces_mana_on_land_drop(ab, eff)
                ]
            for eff, ability in pairs:
                if unit.origin == "trigger" and (
                    getattr(getattr(eff, "produced", None), "contribution", None)
                    != "Additional"
                ):
                    continue
                if not _condition_holds(ability, deck, unknown=not strict):
                    continue
                if strict and any(
                    tag_of(leaf) not in ("Tap", "PayLife")
                    for leaf in iter_cost_leaves(getattr(ability, "cost", None))
                ):
                    continue
                if (
                    strict
                    and effect_conditional(ability, eff)
                    and not replaces_mana_on_land_drop(ability, eff)
                ):
                    # Gemstone Caverns' any colour only with its luck counter
                    continue
                made = _deck_produced(eff, deck, other=enchanted, strict=strict)
                kinds = mana_restriction_kinds(eff)
                if kinds:
                    restricted.append(
                        RestrictedMana(made, kinds, mana_spell_types(eff))
                    )
                else:
                    colors |= made
    return frozenset(colors), tuple(restricted)


#: What else a mana ability a land's own colour comes from may do (``strict``):
#: deal its damage to you (a pain land) or make you lose life.
_REAL_MANA_EFFECTS = frozenset({"Mana", "DealDamage", "LoseLife"})
#: The most life one use of a land's mana may cost you for the colour to count
#: as the land's own (``strict``): a pain land's, a horizon land's, City of
#: Brass's and Mana Confluence's 1; not Tarnished Citadel's 3. Stated: a
#: decision for the owner.
MAX_LAND_HARM = 1


#: The events of a land's trigger on its own tapping (City of Brass's "becomes
#: tapped", Forbidden Orchard's "tap this land for mana").
_TAP_EVENTS = frozenset({"taps", "tapsformana"})


def _own_tap_trigger(unit: AbilityUnit) -> bool:
    return (
        unit.origin == "trigger"
        and unit.trigger_event in _TAP_EVENTS
        and tag_of(getattr(unit.node, "valid_card", None)) == "SelfRef"
    )


def land_drawback(card: dict, deck: DeckLands) -> bool:
    """Whether using a land's mana costs you something beyond the tap: life
    (:func:`land_harm`) or a trigger on its own tapping (Forbidden Orchard's
    Spirit for an opponent). The fixing pass takes a land with none first on a
    near tie (a stated order)."""
    if land_harm(card, deck):
        return True
    return any(
        _own_tap_trigger(unit) for tree in trees_for(card) for unit in tree.units
    )


def land_harm(card: dict, deck: DeckLands) -> int:
    """The life one use of a land's coloured mana costs you, at most, among the
    abilities that give it its own colours (``own_land_colors(strict=True)``),
    plus what a trigger on its becoming tapped deals you (City of Brass), and a
    fetch land's life payment (Polluted Delta): 0 for a plain dual or a basic, 1
    for a pain land or a fetch. The fixing pass prefers a land
    with none on a near tie."""
    harm = 0
    for tree in trees_for(card):
        for unit in tree.units:
            if _own_tap_trigger(unit):
                harm += harm_to_you(unit) or 0
                continue
            if unit.origin != "ability" or not any(
                _deck_produced(eff, deck, strict=True) - {"C"}
                for eff, _ab in unit_own_mana(unit)
            ):
                continue
            own = harm_to_you(unit)
            if own is not None and own <= MAX_LAND_HARM:
                harm = max(harm, own)
    if fetch_finds(card, deck) is not None:
        # a fetch land's own life payment (Polluted Delta's 1)
        for tree in trees_for(card):
            for unit in tree.units:
                if unit.origin == "ability":
                    harm = max(harm, harm_to_you(unit) or 0)
    return harm


def land_grants(card: dict, deck: DeckLands) -> frozenset[str]:
    """The colours every land you control also makes while ``card`` is on the
    battlefield: a basic land type its static ability gives every land (CR
    305.7: Urborg, Tomb of Yawgmoth's Swamp makes each land tap for black;
    Prismatic Omen's five), or a mana ability it grants lands you control
    (Chromatic Lantern's "{T}: Add one mana of any color")."""
    out: set[str] = {BASIC_LAND_TYPE_COLORS[t] for t in _granted_land_types(card)}
    for sdef in _land_statics(card):
        for mod in list_field(sdef, "modifications"):
            if tag_of(mod) != "GrantAbility":
                continue
            for node in iter_typed_nodes(getattr(mod, "definition", None)):
                if tag_of(node) == "Mana":
                    out |= _deck_produced(node, deck)
    return frozenset(out) & _WUBRG


def echo_colors(card: dict, deck: DeckLands) -> frozenset[str]:
    """The colours a land makes only as another land of yours does: "one mana
    of any type that a land you control could produce" (Reflecting Pool,
    Horizon of Progress; CR 106.7 defines "could produce"). In ``deck``, the
    colours the deck's other lands make themselves
    (:attr:`DeckLands.pool_colors`); each one only while a land making it is in
    play, so it is a second source of a colour the deck has, never the first:
    the measure reads it so, the colour balance and the land pass not at all."""
    for tree in trees_for(card):
        for unit in tree.units:
            if unit.origin not in ("ability", "static"):
                continue
            for eff, ability in unit_own_mana(unit):
                if could_produce(eff) not in ("you", PAID_LAND):
                    continue
                if _condition_holds(ability, deck):
                    return deck.pool_colors
    return frozenset()


def _lands_found(search: LandSearch, deck: DeckLands) -> tuple[dict, ...]:
    """The deck's lands ``search`` can find: any land for an any-land search
    (Sylvan Scrying); a basic for a basic search (Evolving Wilds; CR 205.4c); a
    land with one of the basic land types the search names (CR 305.6), basic or
    not, for a typed one (Polluted Delta finds Watery Grave, a land with the
    Island and Swamp types) — basic only where the search asks for a basic
    (Bant Panorama). A search naming only nonbasic land types finds nothing
    here."""
    if search.colors == "any":
        return deck.lands
    if search.colors == "any_basic":
        return tuple(r for r in deck.lands if is_basic_land(r))
    wanted = search.colors
    return tuple(
        r
        for r in deck.lands
        if _face_basic_land_colors(r) & wanted
        and (not search.basic or is_basic_land(r))
    )


def _direct_colors(card: dict, deck: DeckLands) -> frozenset[str]:
    """A land's own colours, without its searches: its basic land types (CR
    305.6), its own any-use mana abilities (:func:`_own_mana`) and the colour it
    gives every land, itself among them (:func:`land_grants`: Urborg is a
    Swamp)."""
    own, _restricted = _own_mana(card, deck)
    grants = land_grants(card, deck) if is_land(card) else frozenset()
    return frozenset(_face_basic_land_colors(card)) | own | grants


def own_land_colors(
    card: dict, deck: DeckLands, *, strict: bool = False
) -> frozenset[str]:
    """A land's own any-use colours in ``deck`` (:func:`_direct_colors`), not
    the lands its search finds: what the land pass adds to a fetch's untapped
    finds. ``strict`` (the land pass): only the colours it makes on its own,
    with no mana in the ability's cost and no condition but a land type's
    (:func:`_own_mana`)."""
    if not strict:
        return _direct_colors(card, deck)
    own, _restricted = _own_mana(card, deck, strict=True)
    return frozenset(_face_basic_land_colors(card)) | own | land_grants(card, deck)


class FetchFind(NamedTuple):
    """What a card's land search finds in one deck (:func:`fetch_finds`):
    ``colors`` the found lands make, ``untapped`` whether the search can give one
    of them untapped for no mana: the search does not put it onto the battlefield
    tapped, the found land has no unconditional "enters tapped" of its own (CR
    614.12: a permanent's own replacement applies as it enters), and the ability
    asks no mana (Polluted Delta's {T}, pay 1 life; not Field of Ruin's {2}, nor
    a Panorama's {1}: CR 602.2b, the cost is paid as a spell's is).
    ``untapped_colors`` are the colours of the found lands it can give so: a
    Polluted Delta in a deck whose only Forest-typed land is a tapped Haunted
    Mire finds green, but not untapped. For a fetch land the untapped colours
    are the deck's lands shared among its fetches (:func:`_allocate`); its
    ``colors`` are all it can find (the measure caps the fetches' joint supply
    itself: :attr:`DeckLands.fetch_targets`)."""

    colors: frozenset[str]
    untapped: bool
    untapped_colors: frozenset[str] = frozenset()


def _found_by(card: dict, deck: DeckLands) -> list[tuple[dict, bool]] | None:
    """``(found land, can enter untapped by it for no mana)`` for each land the
    card's land searches of YOUR library can put onto the battlefield in
    ``deck``, or ``None`` when it has no such search (a landcycling search puts
    the land into your hand: CR 702.29e)."""
    searches = [
        (s, ability_cost(getattr(unit.node, "cost", None)).mana)
        for tree in trees_for(card)
        for unit in tree.units
        if (s := unit_land_search(unit)) is not None
        and s.to_battlefield
        and not s.cycling
    ]
    if not searches:
        return None
    out: list[tuple[dict, bool]] = []
    for search, mana in searches:
        for land in _lands_found(search, deck):
            out.append(
                (
                    land,
                    not mana
                    and not search.enters_tapped
                    and not enters_tapped_unconditionally(land),
                )
            )
    return out


def fetch_finds(card: dict, deck: DeckLands) -> FetchFind | None:
    """The colours a card's land search of YOUR library can put onto the
    battlefield in ``deck``, or ``None`` when it has no such search. The found
    lands are :func:`_lands_found`'s, their colours their own
    (:func:`_direct_colors`), not their searches'. A fetch land's untapped
    colours are read against the lands the deck holds, shared with its other
    fetches (:attr:`DeckLands.fetch_colors`); a card not in the deck is read as
    one more copy, served last (:meth:`DeckLands.with_land`)."""
    found = _found_by(card, deck)
    if found is None:
        return None
    untapped = any(ok for _land, ok in found)
    if not is_land(card):
        colors: set[str] = set()
        free: set[str] = set()
        for land, ok in found:
            made = _direct_colors(land, deck)
            colors |= made
            if ok:
                free |= made
        return FetchFind(frozenset(colors), untapped, frozenset(free))
    every: set[str] = set()
    for land, _ok in found:
        every |= _direct_colors(land, deck)
    name = str(card.get("name", ""))
    shared = deck.with_land(card).fetch_colors.get(name, frozenset())
    return FetchFind(frozenset(every), untapped, shared)


def _is_permanent_card(card: dict) -> bool:
    return _front_permanent(card)


def mana_source(card: dict, deck: DeckLands) -> ManaSource | None:
    """What ``card`` gives ``deck``'s mana, or ``None`` when it is no source.

    A land always is one (``kind="land"``), with the colours of its basic land
    types (CR 305.6), its own mana abilities (:func:`_own_mana`), the colour it
    gives every land (:func:`land_grants`) and the lands its search finds in
    this deck (:func:`fetch_finds`: a basic search finds the deck's basics, so
    Evolving Wilds makes no blue in a deck with no Island). A nonland permanent
    with a mana ability of its own, or one that gives every land a colour, is a
    ``permanent`` source (a Signet, Birds of Paradise, Chromatic Lantern; a
    Treasure maker is not: CR 111.10a, the Treasure is the object with the
    ability); a nonland card whose spell or own enters trigger puts a land onto
    the battlefield is a ``search`` source (Rampant Growth, Wood Elves), and so is
    one whose search is an activated ability (Sakura-Tribe Elder's sacrifice,
    Wayfarer's Bauble's {2}: the activation read as paid on an earlier turn, a
    stated reading)."""
    mv = int(card.get("cmc") or 0)
    if is_land(card):
        _own, restricted = _own_mana(card, deck)
        colors = _direct_colors(card, deck)
        found = fetch_finds(card, deck)
        searched = found.colors - colors if found is not None else frozenset()
        return ManaSource(
            "land",
            colors | searched,
            restricted,
            0,
            land_grants(card, deck),
            searched,
            echo_colors(card, deck),
        )
    if _is_permanent_card(card):
        own, restricted = _own_mana(card, deck)
        grants = land_grants(card, deck)
        if own or restricted or grants:
            return ManaSource("permanent", own, restricted, mv, grants)
    searches = [
        s
        for tree in trees_for(card)
        for unit in tree.units
        if (s := unit_land_search(unit)) is not None
        and s.to_battlefield
        and not s.cycling
    ]
    if searches:
        found_colors: set[str] = set()
        for search in searches:
            for land in _lands_found(search, deck):
                found_colors |= _direct_colors(land, deck)
        return ManaSource("search", frozenset(found_colors), (), mv)
    return None


def restricted_mana_pays(mana: RestrictedMana, spell: dict) -> bool:
    """Whether restricted mana (CR 106.6) can be spent to cast ``spell``.
    "Spend this mana only to cast a creature spell of the chosen type" (Cavern of
    Souls) is read as any creature spell (the type is chosen for the deck: a
    stated reading); a spell-type restriction admits a spell whose front face
    has every word of one alternative ("Dragon Creature": a Dragon creature
    spell; "Multicolored": two or more colours; "Colorless": none); "only on
    costs that contain {X}" a spell with {X} in its cost; anything else (only to
    activate abilities) pays for no spell."""
    kinds = set(mana.kinds) - {"SpellType", "SpellTypeOrAbilityActivation"}
    line = classifying_type_line(spell).split(" // ")[0].lower()
    colours = card_colours(spell) or frozenset()
    if kinds - {"ChosenCreatureType", "SpellOnly", "XCostOnly"}:
        return False
    if "ChosenCreatureType" in kinds and not type_line_has(line, "creature"):
        return False
    if "XCostOnly" in kinds and "{X}" not in str(get_mana_cost(spell)):
        return False
    if mana.spell_types:

        def admits(alternative: str) -> bool:
            for word in alternative.split():
                w = word.lower()
                if w == "multicolored":
                    if len(colours) < 2:
                        return False
                elif w == "colorless":
                    if colours:
                        return False
                elif not type_line_has(line, w):
                    return False
            return True

        return any(admits(alt) for alt in mana.spell_types)
    return bool(kinds) or not mana.kinds


def enters_tapped_unconditionally(record: dict, *, multiplayer: bool = True) -> bool:
    """A land that enters tapped whatever else holds: a replacement of its own
    that taps it as it enters with no condition and no choice
    (``crosswalk.reads.self_tap_conditions`` — Guildgates, Thriving lands, the
    tapped duals; not Glacial Fortress's "unless", Hallowed Fountain's "you may
    pay 2 life", Echoing Deeps's "you may have this land enter tapped as a
    copy", Captivating Crossroads's "if you were the starting player"). In a
    two-player game (``multiplayer`` False) a bond land's "unless you have two
    or more opponents" never holds — a player's opponent is the other player
    (CR 102.2) —, so a bond land enters tapped there too."""
    if not is_land(record):
        return False
    return any(
        cond is None or (not multiplayer and tag_of(cond) == "UnlessMultipleOpponents")
        for tree in trees_for(dict(record))
        for cond in self_tap_conditions(tree)
    )


#: "You control a land of type X" (a Plains, a Swamp, a basic land), wherever it
#: gates a land's colour, is read as holding when at least this share of the
#: deck's other lands are of the type, or one of the deck's permanents makes
#: every land one (Urborg): a check land's "enters tapped unless", a Tainted
#: land's or a Verge's "activate only if", Realm of Koh's "unless you control a
#: basic land". Stated, a decision for the owner: a third (two earlier land
#: drops then find one more often than not).
LAND_TYPE_SHARE = 1 / 3
#: When a reveal land ("you may reveal a Plains or Island card from your hand")
#: counts as entering untapped (:func:`enters_untapped`): an eighth of the deck's
#: cards of a named type (a hand of nine then holds one seven times in ten).
#: Stated.
REVEAL_SHARE = 1 / 8
#: A count of your own lands an "unless you control N or more" asks: at most
#: this many, and the lands it counts at least half the deck's lands (a slow
#: land's two other lands, a battle land's two basics: untapped from the third
#: land drop on). Mystic Sanctuary's three other Islands is a tapped land.
COUNT_CONDITION_MAX = 2


def _typed_share(
    deck: DeckLands, subtypes: Iterable[str], *, lands_only: bool
) -> float:
    """The share of the deck's lands (``lands_only``) or of all its cards that
    have one of ``subtypes``, copies counted; the candidate itself left out."""
    wanted = [t.lower() for t in subtypes]
    pool = deck.lands if lands_only else (*deck.lands, *deck.permanents)
    seen: set[str] = set()
    hits = 0
    for rec in pool:
        name = str(rec.get("name", ""))
        if name in seen or name == deck.candidate:
            continue
        seen.add(name)
        low = classifying_type_line(rec).lower()
        if any(type_line_has(low, t) for t in wanted):
            hits += deck.copies_of(name)
    if lands_only:
        total = sum(
            deck.copies_of(str(r.get("name", "")))
            for r in deck.lands
            if r.get("name") != deck.candidate
        )
    else:
        total = sum(q for n, q in deck.copies if n != deck.candidate)
    return hits / total if total else 0.0


def land_type_share(deck: DeckLands, types: Iterable[str]) -> float:
    """The share of the deck's other lands that have one of ``types`` (basic
    land types, or ``"Basic"`` for the supertype); 1.0 when one of the deck's
    permanents makes every land of one (Urborg's Swamp, Yavimaya's Forest)."""
    wanted = set(types)
    if wanted & deck.granted_land_types:
        return 1.0
    if wanted == {"Basic"}:
        lands = [r for r in deck.lands if r.get("name") != deck.candidate]
        total = sum(deck.copies_of(str(r.get("name", ""))) for r in lands)
        basics = sum(
            deck.copies_of(str(r.get("name", ""))) for r in lands if is_basic_land(r)
        )
        return basics / total if total else 0.0
    return _typed_share(deck, wanted, lands_only=True)


def land_type_held(deck: DeckLands, types: Iterable[str]) -> bool:
    """Whether "you control a land of type X" is read as holding in ``deck``:
    :data:`LAND_TYPE_SHARE`."""
    return land_type_share(deck, types) >= LAND_TYPE_SHARE


def _count_kind(cond: object) -> str:
    """What an "unless you control N or more [lands]" condition counts, as
    :func:`_count_condition_met` reads it: ``lands`` (your lands, or your
    other lands: a slow land), ``basic`` (your basic lands: a battle land),
    ``typed`` (lands of a subtype: Mystic Sanctuary), or ``""`` for a count
    past :data:`COUNT_CONDITION_MAX` or any other filter."""
    minimum = getattr(cond, "minimum", None)
    if not isinstance(minimum, int) or minimum > COUNT_CONDITION_MAX:
        return ""
    filt = getattr(cond, "filter", None)
    if list(getattr(filt, "type_filters", None) or ()) != ["Land"]:
        return "typed"
    props = {tag_of(p): p for p in list_field(filt, "properties")}
    if set(props) - {"Another", "HasSupertype"}:
        return ""
    if "HasSupertype" in props:
        if getattr(props["HasSupertype"], "value", None) != "Basic":
            return ""
        return "basic"
    return "lands"


def _count_condition_met(cond: object, deck: DeckLands) -> bool:
    """An "unless you control N or more [lands]" condition (a slow land, a
    battle land, Mystic Sanctuary): see :data:`COUNT_CONDITION_MAX`."""
    kind = _count_kind(cond)
    if kind == "typed":
        types = filter_subtypes(getattr(cond, "filter", None))
        return bool(types) and _typed_share(deck, types, lands_only=True) >= 0.5
    if kind == "basic":
        lands = [r for r in deck.lands if r.get("name") != deck.candidate]
        total = sum(deck.copies_of(str(r.get("name", ""))) for r in lands)
        basics = sum(
            deck.copies_of(str(r.get("name", ""))) for r in lands if is_basic_land(r)
        )
        return bool(total) and basics / total >= 0.5
    return kind == "lands"


def _basic_land_condition(cond: object) -> bool:
    """ "Unless you control a basic land" (Realm of Koh, Abandoned Air Temple)."""
    filt = getattr(cond, "filter", None)
    if list(getattr(filt, "type_filters", None) or ()) != ["Land"]:
        return False
    props = list_field(filt, "properties")
    return len(props) == 1 and getattr(props[0], "value", None) == "Basic"


def _early_turns_condition(cond: object) -> bool:
    """ "Unless it's your first, second, or third turn of the game" (Starting
    Town): untapped on the early turns, like a fast land (stated)."""
    lhs = getattr(cond, "lhs", None)
    return getattr(cond, "comparator", None) == "LE" and any(
        tag_of(n) == "TurnsTaken" for n in iter_typed_nodes(lhs)
    )


#: :attr:`TappedEntry.kind` of a replacement the player may decline by paying
#: (``MayCost``: a shock land's "you may pay 2 life"; CR 119.4).
CHOICE = "MayCost"
#: :attr:`TappedEntry.kind` of a replacement that reveals a card from the hand
#: (``RevealFromHand``: Port Town, a Snarl).
REVEAL = "RevealFromHand"
#: :attr:`TappedEntry.kind` of a replacement that taps the card itself as it
#: enters with no condition (CR 614.1d, 603.6d: "This land enters tapped").
ALWAYS = "SetTapState"


@dataclass(frozen=True)
class TappedEntry:
    """One replacement of a card's own that bears on whether it enters the
    battlefield tapped (CR 614.1d: "[This permanent] enters . . ." is a
    replacement effect; CR 603.6d: its effect occurs as part of the event that
    puts the permanent onto the battlefield), as :func:`enters_untapped` reads
    them, in the tree's order: its tree, the unit's index there and the unit,
    and its ``kind``: :data:`CHOICE` (every ``MayCost`` replacement),
    :data:`REVEAL` (``reveal`` its ``RevealFromHand`` node), :data:`ALWAYS`
    (one that taps the card itself with no condition), or the tag of the
    condition it states (``cond``)."""

    tree: ConceptTree
    index: int
    unit: AbilityUnit
    kind: str
    cond: object | None = None
    reveal: object | None = None


def tapped_entries(tree: ConceptTree) -> tuple[TappedEntry, ...]:
    """The replacements of ``tree`` that bear on whether the card enters
    tapped (:class:`TappedEntry`): the one walk :func:`enters_untapped` and
    :func:`untapped_chance` read. A replacement that taps the card itself is
    ``reads.taps_itself_entering``'s (never one the player may decline other
    than by paying, Echoing Deeps's "you may have this land enter tapped as a
    copy", nor one that taps other permanents, Gond Gate); its condition is
    ``reads.entry_condition``'s."""
    out: list[TappedEntry] = []
    for index, unit in enumerate(tree.units):
        if unit.origin != "replacement":
            continue
        node = unit.node
        if tag_of(getattr(node, "mode", None)) == CHOICE:
            out.append(TappedEntry(tree, index, unit, CHOICE))
            continue
        reveal = next(
            (
                n
                for n in iter_typed_nodes(getattr(node, "execute", None))
                if tag_of(n) == REVEAL
            ),
            None,
        )
        if reveal is not None:
            out.append(TappedEntry(tree, index, unit, REVEAL, reveal=reveal))
            continue
        if not taps_itself_entering(unit):
            continue  # declinable (Echoing Deeps), or not its own tapping
        cond = entry_condition(unit)
        kind = ALWAYS if cond is None else str(tag_of(cond))
        out.append(TappedEntry(tree, index, unit, kind, cond))
    return tuple(out)


#: The layouts whose second face the card reaches only by transforming or
#: flipping it (CR 712.2, 712.8): never played as a land drop.
_TURNED_LAYOUTS: frozenset[str] = frozenset({"transform", "flip", "meld"})


def land_drop_faces(record: dict) -> list[ConceptTree]:
    """The faces of ``record`` played as a land drop (CR 305.2): a face tree of
    the card (not a made token's) that is a land, never one the card reaches
    only by transforming (a modal double-faced card's land face is played as a
    land with that face up, CR 712.9)."""
    faces = str(record.get("name") or "").split(" // ")
    turned = record.get("layout") in _TURNED_LAYOUTS
    return [
        tree
        for tree in trees_for(dict(record))
        if tree.name in faces
        and tree.is_type("Land")
        and not (turned and tree.name != faces[0])
    ]


def enters_untapped(record: dict, deck: DeckLands, *, multiplayer: bool) -> bool:
    """Whether a land enters untapped in ``deck``, for an automatic add: with no
    "enters tapped" of its own, or one the player may pay to skip (a shock
    land's 2 life) or decline (Echoing Deeps's "you may have this land enter
    tapped as a copy"), or one whose "unless" this deck and game meet, read off the
    replacement's condition:

    - "unless you control a [type]" (a check land) or "a basic land" (Realm of
      Koh): :data:`LAND_TYPE_SHARE`;
    - "you may reveal a [type] card from your hand" (Port Town, a Snarl,
      Murmuring Bosk's Treefolk): :data:`REVEAL_SHARE`;
    - "unless you have two or more opponents" (a bond land): a multiplayer game;
    - "unless you control two or fewer other lands" (a fast land) or "unless
      it's your first, second, or third turn" (Starting Town): met, stated —
      untapped through the third land drop, the early turns the colour screw
      weighs most;
    - "unless you control two or more [lands]" (a slow land, a battle land):
      :data:`COUNT_CONDITION_MAX`.

    Any other condition, read or not (a life total, a planeswalker, Mystic
    Sanctuary's three Islands), is a land that enters tapped."""
    if not is_land(record):
        return False
    for tree in trees_for(dict(record)):
        for entry in tapped_entries(tree):
            if entry.kind == CHOICE:
                continue  # the player's choice: pay and it enters untapped
            if entry.kind == REVEAL:
                types = filter_subtypes(getattr(entry.reveal, "filter", None))
                if (
                    not types
                    or _typed_share(deck, types, lands_only=False) < REVEAL_SHARE
                ):
                    return False
                continue
            cond = entry.cond
            if cond is None:
                return False
            kind = entry.kind
            if kind == "UnlessControlsSubtype":
                met = land_type_held(deck, getattr(cond, "subtypes", ()) or ())
            elif kind == "UnlessControlsMatching":
                met = _basic_land_condition(cond) and land_type_held(deck, {"Basic"})
            elif kind == "UnlessQuantity":
                # Starting Town: "unless it's your first, second, or third turn"
                met = _early_turns_condition(cond)
            elif kind == "UnlessMultipleOpponents":
                met = multiplayer
            elif kind == "UnlessControlsOtherLeq":
                met = True
            elif kind == "UnlessControlsCountMatching":
                met = _count_condition_met(cond, deck)
            else:
                met = False
            if not met:
                return False
    return True


# ── the chance a land enters untapped, by kind and land-drop turn ────────────

#: :func:`untapped_key` of a replacement that does not bear on the card's own
#: tapped entry (a ``MayCost`` that does not tap it), or of a card with none.
UNTAPPED = ""
#: :func:`untapped_key` of a condition the read places nowhere: read as a land
#: that enters tapped, as :func:`enters_untapped` reads it (a planeswalker, a
#: coloured permanent, Mystic Sanctuary's three other Islands, an opponent's
#: eight lands).
NEVER = "never"
#: :func:`untapped_key` of "unless you have two or more opponents" (a bond land):
#: by the board's opponents (CR 102.2: in a two-player game a player's
#: opponent is the other player).
OPPONENTS = "opponents"
#: :func:`untapped_key` of "If you were the starting player, it enters tapped"
#: (Desert Cenote): you are the starting player in one game of each player's
#: seat, by symmetry (CR 103.1: the starting player is chosen; stated).
STARTING = "starting"
#: The prefix of :func:`untapped_key` of "unless it's your first, second, or
#: third turn of the game" (Starting Town): ``early:<N>``, untapped on your own
#: turns 1..N by the rule.
EARLY = "early:"
#: :func:`untapped_key` of "unless you control two or more basic lands" (a
#: battle land): read at the slow land's measured share (the design's K3d
#: groups them; stated, the count of basics read as the count of lands).
BASICS = "basic_ge"
#: The measured met share a key reads where it is not its own file key.
_READS_AS: dict[str, str] = {BASICS: "other_ge"}
#: A land that asks a card revealed from the hand: of a basic land type, the measured
#: kind; of another ("you may reveal a Dragon card"), that kind with its types behind a
#: colon, which reads the measured row wherever nothing counts the types.
REVEALED = "reveal"


def shown_types(key: str) -> tuple[str, ...]:
    """The types no land is dealt for that a reveal land's ``key``
    (:func:`untapped_key`) asks, ``()`` for every other key."""
    kind, _, types = key.partition(":")
    return tuple(types.split("|")) if kind == REVEALED and types else ()


def _row_key(key: str) -> str:
    """The measured kind ``key`` is read at."""
    return REVEALED if shown_types(key) else _READS_AS.get(key, key)


@functools.cache
def tapped_land_price() -> Mapping[str, Any]:
    """The price of a land entering tapped (``data/tapped_land_price.json``,
    written by ``~/mtg/tuner-work/cause-graph/impact/tapped-land-price/
    tapped_land_inputs.py`` from that run's ``price.csv`` and
    ``conditional.csv``, each named with its sha256): ``price`` (use(t), the
    forced price, and as-played(t) by own turn), ``conditional`` (each
    conditional kind's measured share of drops that entered untapped, by own
    turn), the boards' flags (measured on limited, carried to Brawl and
    Commander) and the known answers."""
    path = files("mtg_utils").joinpath("data/tapped_land_price.json")
    return json.loads(path.read_text(encoding="utf-8"))


def _matching_key(cond: object) -> str:
    """The measured kind of an "unless you control a [permanent]" condition
    (``UnlessControlsMatching``), by its filter's structure: a basic land
    (:func:`_basic_land_condition`), a legendary creature (Minas Tirith), an
    Equipment (The Lonely Mountain), a Mount or Vehicle (Country Roads);
    :data:`NEVER` for any other."""
    if _basic_land_condition(cond):
        return "basic_any"
    filt = getattr(cond, "filter", None)
    props = list_field(filt, "properties")
    if tag_of(filt) == "Typed":
        if (
            list(getattr(filt, "type_filters", None) or ()) == ["Creature"]
            and len(props) == 1
            and tag_of(props[0]) == "HasSupertype"
            and getattr(props[0], "value", None) == "Legendary"
        ):
            return "leg_cre"
        if not props and filter_subtypes(filt) == ("Equipment",):
            return "equip"
    if tag_of(filt) == "Or" and sorted(filter_subtypes(filt)) == ["Mount", "Vehicle"]:
        arms = list_field(filt, "filters")
        if all(tag_of(a) == "Typed" and not list_field(a, "properties") for a in arms):
            return "mount_vehicle"
    return NEVER


def untapped_key(entry: TappedEntry) -> str:
    """How :func:`untapped_on` reads ``entry``'s chance of letting the card
    enter untapped, over :func:`enters_untapped`'s own kinds: :data:`UNTAPPED`
    (no bearing), :data:`CHOICE` (pay and it enters untapped: a shock land),
    :data:`ALWAYS` (it enters tapped), a key of the measured file's
    ``conditional`` (a check land ``sub_any``, a fast land ``other_le``, a slow
    land ``other_ge``, a creature land's "If you control two or more other
    lands" ``if_other_ge``, ``basic_any``, ``leg_cre``, ``equip``,
    ``mount_vehicle``, a life total ``life_le``, a reveal land ``reveal``,
    with its types where they are no land's: :func:`shown_types`), or a
    rule's key (:data:`OPPONENTS`, :data:`STARTING`, :data:`EARLY`), the battle
    land's :data:`BASICS`, else :data:`NEVER`."""
    kind, cond = entry.kind, entry.cond
    if kind == CHOICE:
        return CHOICE if taps_itself_entering(entry.unit, declinable=True) else UNTAPPED
    if kind == REVEAL:
        types = filter_subtypes(getattr(entry.reveal, "filter", None))
        if set(types) & set(BASIC_LAND_TYPE_COLORS):
            return REVEALED
        return f"{REVEALED}:{'|'.join(types)}" if types else NEVER
    if cond is None:
        return ALWAYS
    if kind == "UnlessControlsSubtype":
        return "sub_any"
    if kind == "UnlessControlsMatching":
        return _matching_key(cond)
    if kind == "UnlessQuantity":
        bound = getattr(getattr(cond, "rhs", None), "value", None)
        if _early_turns_condition(cond) and isinstance(bound, int):
            return f"{EARLY}{bound}"
        return NEVER
    if kind == "UnlessMultipleOpponents":
        return OPPONENTS
    if kind == "UnlessControlsOtherLeq":
        return "other_le"
    if kind == "UnlessControlsCountMatching":
        return {"lands": "other_ge", "basic": BASICS}.get(_count_kind(cond), NEVER)
    if kind == "IfControlsMatching":
        return "if_other_ge" if _count_kind(cond) == "lands" else NEVER
    if kind == "UnlessPlayerLifeAtMost":
        return "life_le"
    if kind == "WasStartingPlayer":
        return STARTING
    return NEVER


def _by_turn(table: Mapping[str, float], turn: int) -> float:
    """A by-own-turn table of the file at ``turn`` (before its first turn, the
    first; past its last, the last)."""
    turns = sorted(int(t) for t in table)
    return float(table[str(min(max(turn, turns[0]), turns[-1]))])


def untapped_on(key: str, turn: int, *, opponents: int) -> float:
    """The chance a replacement read as ``key`` (:func:`untapped_key`) lets the
    card enter untapped as the land drop of your own turn ``turn``, with
    ``opponents`` opponents: a measured key the file's share of drops of the
    kind that entered untapped on that own turn (as played, limited's;
    :func:`untapped_status`); a rule's key by the rule; :data:`ALWAYS` and
    :data:`NEVER` none; :data:`CHOICE` and :data:`UNTAPPED` all."""
    if key in (UNTAPPED, CHOICE):
        return 1.0
    if key in (ALWAYS, NEVER):
        return 0.0
    if key == OPPONENTS:
        return 1.0 if opponents > 1 else 0.0
    if key == STARTING:
        # tapped only for the starting player: one seat of the game's players
        return 1.0 - 1.0 / (opponents + 1)
    if key.startswith(EARLY):
        return 1.0 if turn <= int(key.removeprefix(EARLY)) else 0.0
    measured = tapped_land_price()["conditional"][_row_key(key)]
    return _by_turn(measured["untapped_by_turn"], turn)


def as_played_row(key: str) -> Mapping[str, Any] | None:
    """The measured as-played row of the conditional kind read as ``key``
    (:func:`untapped_key`; the file's ``conditional_as_played``: its tapped
    share and, by own turn, the turn mix of its tapped drops and the as-played
    share on them), ``None`` where the run measured none or the kind is too
    thin: a battle land, a bond land, Starting Town, the starting player, a
    condition read nowhere (the owner's decision 13 of 2026-12-16: a figure is
    used only for the kind of card it was measured on)."""
    row = tapped_land_price()["conditional_as_played"].get(
        REVEALED if shown_types(key) else key
    )
    return row if row is not None and row["status"] == "measured" else None


def untapped_status(key: str, board: str) -> str:
    """How :func:`untapped_on`'s chance for ``key`` stands on the board named
    ``board``: ``measured`` / ``carried`` (a measured key: the file's
    ``boards`` flag), ``stated`` (:data:`NEVER`, :data:`STARTING`,
    :data:`BASICS`), or ``rule`` (a chance the rules give: :data:`ALWAYS`,
    :data:`CHOICE`, :data:`OPPONENTS`, :data:`EARLY`, :data:`UNTAPPED`)."""
    if key in (NEVER, STARTING, BASICS):
        return "stated"
    if (REVEALED if shown_types(key) else key) in tapped_land_price()["conditional"]:
        return str(tapped_land_price()["boards"][board])
    return "rule"


def untapped_chance(record: dict, turn: int, *, opponents: int) -> float:
    """The chance ``record`` enters the battlefield untapped as the land drop
    of your own turn ``turn``, with ``opponents`` opponents: each of its
    replacements that bears on it (:func:`tapped_entries`, the walk
    :func:`enters_untapped` reads) at :func:`untapped_on`, every one of them
    letting it (a product: two replacements read as independent, stated). A
    card with none enters untapped. :func:`enters_untapped` stays the deck's
    yes or no for an automatic add; this is the board's chance, by turn, which
    the mana number's price of a tapped entry reads."""
    chance = 1.0
    for tree in trees_for(dict(record)):
        for entry in tapped_entries(tree):
            chance *= untapped_on(untapped_key(entry), turn, opponents=opponents)
    return chance


def enters_on_condition(record: dict) -> bool:
    """Whether a land enters tapped unless a condition holds or a card is
    revealed (a check land, a Snarl, a fast land, a bond land): the fixing pass
    takes a land with no such condition first among equals."""
    for tree in trees_for(dict(record)):
        for unit in tree.units:
            if unit.origin != "replacement":
                continue
            node = unit.node
            if any(
                tag_of(n) == "RevealFromHand"
                for n in iter_typed_nodes(getattr(node, "execute", None))
            ):
                return True
            if any(c.concept == "tap_untap" for c in unit.effects) and _present(
                getattr(node, "condition", None)
            ):
                return True
    return False


def gives_on_tapping(record: dict) -> bool:
    """Whether tapping a land sets off a trigger of its own that does anything
    but hurt you (Forbidden Orchard's Spirit for an opponent): never an
    automatic add (a stated rule). City of Brass's damage to you is
    :func:`land_harm`'s."""
    for tree in trees_for(dict(record)):
        for unit in tree.units:
            if not _own_tap_trigger(unit):
                continue
            for concept in unit.effects:
                node = concept.node
                if not (
                    tag_of(node) in ("DealDamage", "LoseLife")
                    and tag_of(getattr(node, "target", None)) == "Controller"
                ):
                    return True
    return False


def is_commander(
    card: dict,
    *,
    planeswalker_commander_requires_text: bool = True,
) -> dict:
    """Commander eligibility from the card's TYPE LINE and phase's trees alone.

    Returns {"eligible": bool, "requires_partner": bool}.

    Knows nothing about formats: legality is ``formats.Format.legality``, and
    ``Format.commander_eligibility`` composes the two. The one format-dependent rule
    — whether a legendary planeswalker needs "can be your commander" (Commander) or
    is eligible outright (the Brawl family, CR 903.12c) — arrives as the flag.

    A legendary creature, Vehicle or Spacecraft with power/toughness is eligible by
    type (CR 903.3); "can be your commander" is phase's ``root.is_commander``
    (``ConceptTree.can_be_commander`` — Grist, the Hunger Tide's ruling: it "can be
    your commander as its first ability works before the game begins during deck
    construction"); choose a Background is phase's ``Partner`` keyword. A legendary
    Background enchantment is eligible only beside a choose-a-Background commander
    (CR 702.124k). A card phase has no trees for is judged on its type line alone.
    """
    type_line = card.get("type_line", "")
    if "Legendary" not in type_line:
        return {"eligible": False, "requires_partner": False}

    trees = trees_for(card)
    chooses_background = any(
        variant == "ChooseABackground"
        for tree in trees
        for variant, _data in tree.card_partner_kinds
    )

    # Legendary Creature — always eligible; a choose-a-Background creature pairs
    # with a Background.
    if "Creature" in type_line:
        return {"eligible": True, "requires_partner": chooses_background}

    # Legendary Vehicle — always eligible
    if "Vehicle" in type_line:
        return {"eligible": True, "requires_partner": False}

    # Legendary Spacecraft with P/T — always eligible
    if "Spacecraft" in type_line and card.get("power") and card.get("toughness"):
        return {"eligible": True, "requires_partner": False}

    # Brawl family: any Legendary Planeswalker is eligible; Commander keeps requiring
    # "can be your commander". The format's flag decides, never a name tuple.
    if "Planeswalker" in type_line and not planeswalker_commander_requires_text:
        return {"eligible": True, "requires_partner": False}

    # Legendary Background enchantment — eligible only as partner (CR 702.124k).
    if "Background" in type_line and "Enchantment" in type_line:
        return {"eligible": True, "requires_partner": True}

    # "Choose a Background" — eligible but needs a Background partner.
    if chooses_background:
        return {"eligible": True, "requires_partner": True}

    # "can be your commander" — phase's own verdict.
    if any(tree.can_be_commander for tree in trees):
        return {"eligible": True, "requires_partner": False}

    return {"eligible": False, "requires_partner": False}


class PartnerAbility(NamedTuple):
    """One partner ability (CR 702.124a): ``kind`` is ``plain`` (partner,
    702.124h), ``group`` (partner—[text], 702.124i; ``value`` the text),
    ``with`` (partner with [name], 702.124j; ``value`` the name),
    ``choose_background`` / ``background`` (702.124k), or
    ``doctors_companion`` / ``doctor`` (702.124m)."""

    kind: str
    value: str = ""


#: Phase's ``Partner`` keyword variant → ``(kind, value)``; a None value passes the
#: keyword's own data through (the named partner, the corrected partner—[text]
#: group — ``crosswalk.PARTNER_GROUPS_PHASE_COLLAPSES``). CR 702.124a's abilities:
#: partner (702.124h), partner—[text] (702.124i), partner with [name] (702.124j),
#: choose a Background (702.124k), Doctor's companion (702.124m).
_PARTNER_KIND_OF_VARIANT: dict[str, tuple[str, str | None]] = {
    "Generic": ("plain", ""),
    "Group": ("group", None),
    "FriendsForever": ("group", "Friends forever"),
    "CharacterSelect": ("group", "Character select"),
    "With": ("with", None),
    "ChooseABackground": ("choose_background", ""),
    "DoctorsCompanion": ("doctors_companion", ""),
}


def partner_abilities(card: dict) -> frozenset[PartnerAbility]:
    """Every partner ability the card has (CR 702.124a) — a SET, since a card can
    print two (Amy Pond: Doctor's companion and partner with Rory Williams; CR
    702.124g lets you use either, never both).

    Read off the trees' ``Partner`` keywords (``ConceptTree.card_partner_kinds``);
    a Background and a Time Lord Doctor are type-line reads (they have no keyword
    of their own). A card phase has no trees for keeps only those type-line kinds.

    CR 702.124a: a partner ability lets you designate two LEGENDARY cards as your
    commander, so a nonlegendary card has none to use — checked first, off the
    front face's type line, before any tree is built (a partner search walks the
    whole pool)."""
    types, _, subtypes = (
        classifying_type_line(card).split(" // ")[0].partition("\u2014")
    )
    if "Legendary" not in types:
        return frozenset()
    out: set[PartnerAbility] = set()
    for tree in trees_for(card):
        for variant, data in tree.card_partner_kinds:
            mapped = _PARTNER_KIND_OF_VARIANT.get(variant)
            if mapped is not None:
                kind, value = mapped
                out.add(PartnerAbility(kind, data if value is None else value))
    # A Background enchantment (CR 702.124k); a Time Lord Doctor creature with no
    # other creature types (CR 702.124m).
    if "Enchantment" in types and type_line_has(subtypes.lower(), "background"):
        out.add(PartnerAbility("background"))
    if "Creature" in types and subtypes.strip() == "Time Lord Doctor":
        out.add(PartnerAbility("doctor"))
    return frozenset(out)


#: The kind each one-sided ability pairs with (CR 702.124k, 702.124m).
_PARTNER_COMPLEMENT = {
    "choose_background": "background",
    "background": "choose_background",
    "doctors_companion": "doctor",
    "doctor": "doctors_companion",
}


def can_partner(abilities: Iterable[Sequence[str]], candidate: dict) -> bool:
    """Whether ``candidate`` can be the second commander of a card with
    ``abilities`` (``(kind, value)`` pairs — :class:`PartnerAbility` or their JSON
    form). One ability of each card must match, the SAME ability on both for
    partner and partner—[text] (CR 702.124f, 702.124h, 702.124i), the named card
    for partner with [name] (702.124j), the other half for choose a Background
    (702.124k) and Doctor's companion (702.124m)."""
    theirs = partner_abilities(candidate)
    name = candidate.get("name") or ""
    for kind, value in abilities:
        if kind == "with":
            if value and (name == value or name.split(" // ")[0] == value):
                return True
        elif kind in _PARTNER_COMPLEMENT:
            if PartnerAbility(_PARTNER_COMPLEMENT[kind]) in theirs:
                return True
        elif PartnerAbility(kind, value) in theirs:
            return True
    return False


def valid_partner_search(card: dict) -> dict | None:
    """``card_search`` filter that finds the cards legally eligible to be ``card``'s
    paired second commander (CR 702.124), or ``None`` if it has no partner ability.

    ``partner_of`` carries the card's partner abilities (JSON-shaped
    ``[kind, value]`` pairs); ``card_search`` keeps a candidate when
    :func:`can_partner` says it pairs. Color-agnostic on purpose: partner legality
    has no color-identity restriction — the pair's identity is the union of the two
    (CR 702.124c) — so we pass ``color_identity`` "WUBRG" (every identity is a
    subset) to disable the color filter rather than wrongly hide an off-color legal
    partner (e.g. a "partner with [name]" target in a new color).
    """
    abilities = partner_abilities(card)
    if not abilities:
        return None
    return {
        "color_identity": "WUBRG",
        "partner_of": [[a.kind, a.value] for a in sorted(abilities)],
    }


def has_any_number_exemption(card: dict) -> bool:
    """Whether a deck can have any number of cards with this name ("A deck can have
    any number of cards named X" — Relentless Rats, Hare Apparent), read off phase's
    ``deck_copy_limit: Unlimited``. Its rulings: the ability "lets you ignore the
    'four-of' rule" (CR 100.2a) — it doesn't let you ignore format legality.

    False for the "up to N" variant, which still has a numeric cap
    (``named_card_cap``), and for a card phase has no trees for."""
    return any(t.many_copies and t.deck_copy_cap is None for t in trees_for(card))


def named_card_cap(card: dict) -> int | None:
    """The cap from "A deck can have up to N cards named X" (Seven Dwarves 7,
    Nazgûl 9), read off phase's ``deck_copy_limit: UpTo``; None if the card has no
    such clause (or phase has no trees for it)."""
    return next(
        (t.deck_copy_cap for t in trees_for(card) if t.deck_copy_cap is not None),
        None,
    )


def land_search_fixes(card: dict) -> bool:
    """Whether the card searches YOUR library for a land that finds you a colour,
    wherever the land goes: any land card (Sylvan Scrying), a basic land of any
    type (Evolving Wilds, Ash Barrens' basic landcycling — CR 702.29e: into your
    hand, still a colour of your choice), or 2+ basic land types (Farseek). A
    single basic type ("a Forest card") is mono-colour ramp, not fixing. The one
    fixing rule for a land search: ``is_fixing_land`` and the tuner's
    ``swaps._is_fixing`` both read it."""
    return any(
        not isinstance(search.colors, frozenset) or len(search.colors) >= 2
        for tree in trees_for(card)
        for search in land_searches(tree)
    )


def is_fixing_land(card: dict) -> bool:
    """True if a land counts toward the "fixing density" metric.

    This is the BROAD Lucky Paper definition used in ``cube-balance``'s
    fixing density check — it counts any land that helps a drafter cast
    multi-color spells:

    * Multi-color mana producers: duals (Overgrown Tomb), triomes, Command
      Tower, Exotic Orchard.
    * Any-color producers: City of Brass, Mana Confluence, Lotus Field.
    * Land-fetchers that don't tap for mana: Evolving Wilds, Fabled Passage,
      fetchlands (Polluted Delta, Flooded Strand, etc.).
    * A land whose search finds a colour (:func:`land_search_fixes` — Ash Barrens'
      basic landcycling).

    Mono-color basic-producing lands and mono-color taplands are NOT fixing.

    Distinct from ``classify_cube_category`` which uses cube-utils' pack-
    template semantics (multi-color duals fill the L slot; only mana rocks
    and non-mana lands fill the F slot). Lucky Paper's published fixing
    numbers (17-28% at 360) measure the broader definition here.
    """
    if not is_land(card):
        return False
    sources = color_sources(card)
    if "any" in sources or len(sources) >= 2 or land_search_fixes(card):
        return True
    # A land that fetches a land onto the battlefield without tapping for mana itself.
    fetch = land_fetch_profile(card)
    return fetch is not None and fetch.to_battlefield and not _taps_for_mana(card)


def classify_cube_category(card: dict) -> str:
    """Classify a hydrated card into one of nine cube draft categories.

    Returns one of:
      "W" / "U" / "B" / "R" / "G" — mono-color non-land. Includes mana
            dorks and land-fetchers that have a color in their identity
            (Llanowar Elves, Birds of Paradise, Cultivate, Sakura-Tribe
            Elder). These slot into their mono-color pack position so
            every pack offers a color-specific card for each color.
      "M" — multicolor non-land (includes multicolor ramp like Golos).
      "L" — land that taps for mana directly (duals, Command Tower,
            basic-typed lands, utility lands with mana abilities).
      "F" — *colorless* fixing: cards with no color identity that
            produce mana of any kind (Sol Ring, Arcane Signet, Chromatic
            Lantern, Chromatic Sphere) or fetch lands (Wayfarer's Bauble,
            Expedition Map), *plus* lands that only sacrifice to fetch a
            land without tapping for mana themselves (Evolving Wilds,
            Fabled Passage, all fetch lands). Packs reserve one F slot
            so every pack offers a drafter a colorless fixing option.
      "C" — colorless non-land non-fixing (token generators, utility
            artifacts like Sensei's Divining Top, colorless threats).

    The key distinction from simpler "produces mana = fixing" rules:
    cube-utils pack templates put one-of-each-color in every pack, so a
    mana dork with color identity G belongs in the G slot (where it
    helps drafters building green) rather than the colorless F slot.
    Only cards with NO color identity compete for the F slot.

    Basic lands are unlimited outside the cube and not part of the draft
    pool, so ``F`` isn't about mana availability — it's about the
    colorless slot reserved for generically-useful fixing tools.

    Priority:
      land → (L vs F based on direct mana production)
      colorless non-land mana rock / land-fetcher → F
      multicolor → M
      mono-color (including colored mana dorks / colored ramp) → W/U/B/R/G
      colorless non-fixing → C
    """
    identity = card.get("color_identity", []) or []

    if is_land(card):
        return "L" if _taps_for_mana(card) else "F"

    # Non-land F is restricted to COLORLESS fixing. Colored mana sources
    # (Llanowar Elves, Birds of Paradise, Cultivate) slot into their
    # mono-color position so each pack offers drafters color-specific
    # fixing help.
    if not identity:
        # Lazy: ``_analysis.roles`` sits above this module (it reads the presets,
        # which read this module's text helpers).
        from mtg_utils._analysis.roles import is_ramp

        if is_ramp(card):
            return "F"

    if len(identity) >= 2:
        return "M"

    if len(identity) == 1:
        return identity[0]

    return "C"
