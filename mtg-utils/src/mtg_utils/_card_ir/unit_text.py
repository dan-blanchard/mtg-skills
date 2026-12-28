"""A unit's own phase strings, as the coverage rows record them (``_analysis/links/
families.card_row``): the unit's description (phase's "CR 702.Nx" marker of a unit it
built for a keyword, empty for a unit phase built with none) and each parked clause's
name and description. Read here, in ``_card_ir`` where a clause's text is read, so the
row's code under ``_analysis/links`` reads none (ADR-0070's amendment "link code reads
the tree, never a clause's text"): the row records the strings, no number reads them.

And the key of the printed paragraph a unit was read from (``unit_key``), by which a
count kept for one ability of one card finds its unit: link code sees the key alone.
"""

from __future__ import annotations

import functools
import hashlib
from collections.abc import Callable, Iterable, Iterator
from typing import Any, NamedTuple

from mtg_utils._card_ir import _combinators as comb
from mtg_utils._card_ir.card_subtypes import (
    ARTIFACT_TYPES,
    BATTLE_TYPES,
    ENCHANTMENT_TYPES,
)
from mtg_utils._card_ir.crosswalk.core import AbilityUnit, ConceptTree, tag_of
from mtg_utils._card_ir.crosswalk.reads import (
    is_parked_otherwise,
    parked_otherwise_weighed,
    parked_unless_discard,
)
from mtg_utils._card_ir.parked_marks import READ_BESIDE


def phase_description(node: object) -> str:
    """``node``'s phase description, ``""`` for none."""
    return str(getattr(node, "description", "") or "")


#: phase's one static for "you may look at the top card of your library any time",
#: and that sentence. Phase writes the same static, alone, for a longer sentence
#: that also lets you play the card ("..., and you may play lands from the top of
#: your library": the Solved Cases, Radha) or look at more (Lens of Clarity), and
#: types no part of the rest: a parse gap, recorded as a parked clause on the unit
#: (no tree changes, so no lane sees it).
LOOK_MODE = "MayLookAtTopOfLibrary"
LOOK_ALONE = "You may look at the top card of your library any time"
LOOK_DROPPED = "look_at_top_says_more"


def _dropped_past_the_look(unit: AbilityUnit) -> str:
    """The description of a look static that says more than the look, else ``""``."""
    if str(getattr(unit.node, "mode", "") or "") != LOOK_MODE:
        return ""
    said = phase_description(unit.node)
    return "" if said.rstrip(".") == LOOK_ALONE else said


def _weighed(unit: AbilityUnit) -> Iterator[int]:
    """The ids of ``unit``'s parked nodes a shared read already weighs
    (``parked_marks.READ_BESIDE``)."""
    for n in unit.iter_typed():
        if is_parked_otherwise(n) and parked_otherwise_weighed(unit.node, n):
            yield id(getattr(n, "effect", None))
        elif parked_unless_discard(n) is not None:
            yield id(n)


def parked_clauses(unit: AbilityUnit, width: int = 120) -> list[list[Any]]:
    """[name, the first ``width`` characters of the description] of each
    ``Unimplemented`` node under ``unit``, and a third entry, the node's
    ``ConceptNode.no_value`` mark, where the recovery stage set one (a rider on
    the owner's no-value list: ``parked_marks.PRISMATIC_RIDER``) or a shared read
    weighs the clause (``parked_marks.READ_BESIDE``)."""
    marks = {id(c.node): c.no_value for c in unit.effects if c.no_value}
    marks |= dict.fromkeys(_weighed(unit), READ_BESIDE)
    more = _dropped_past_the_look(unit)
    return ([[LOOK_DROPPED, more[:width]]] if more else []) + [
        [str(getattr(n, "name", "") or ""), phase_description(n)[:width]]
        + ([marks[id(n)]] if id(n) in marks else [])
        for n in unit.iter_typed()
        if tag_of(n) == "Unimplemented"
    ]


# ── A paragraph's key ─────────────────────────────────────────────────────────
# What tells one printed paragraph of a card from its others without its words: the
# digest of the paragraph in one normal form. The replay log's texts, the printed card
# and phase's descriptions say one paragraph in three spellings; the key is one.


def _run(held: Callable[[str], bool]) -> comb.Parser[str]:
    """The characters that stand next and are ``held``, one at least."""

    def go(s: str) -> tuple[str, str] | None:
        end = next((i for i, char in enumerate(s) if not held(char)), len(s))
        return (s[:end], s[end:]) if end else None

    return comb.Parser(go)


def _as_said(parser: comb.Parser[Any]) -> comb.Parser[str]:
    """What ``parser`` reads, as it stands."""

    def go(s: str) -> tuple[str, str] | None:
        read = parser.run(s)
        return None if read is None else (s[: len(s) - len(read[1])], read[1])

    return comb.Parser(go)


def _between(opens: str, shuts: str, inside: comb.Parser[Any]) -> comb.Parser[str]:
    """What stands between two marks, read by ``inside``."""
    held = comb.seq(comb.tag(opens), _as_said(comb.many(inside)), comb.tag(shuts))
    return held.map(lambda read: read[1])


def _but(marks: str) -> comb.Parser[str]:
    return _run(lambda char: char not in marks)


def _is_letter(char: str) -> bool:
    return char.isalnum() or char == "_"


_DIGITS = _run(str.isdigit)
_LETTERS = _run(_is_letter)
_SIGN = comb.opt(comb.alt(comb.tag("+"), comb.tag("-")))
_JOINED = comb.many(comb.seq(comb.alt(comb.tag("/"), comb.tag("-")), _SIGN, _LETTERS))
#: "+1/+1" and "end-step" are one word, "can't" is two.
_WORD = _as_said(comb.seq(_SIGN, _LETTERS, _JOINED))
_MARKUP = _between("<", ">", _but("<>"))
_IN_BRACES = _between("{", "}", _but("{}"))
#: The log's ``{o2o(W/P)}`` is the card's ``{2}{W/P}``.
_LOGGED = comb.many(
    comb.preceded(comb.tag("o"), comb.alt(_between("(", ")", _but("()")), _but("o()")))
)
#: A paragraph's reminder text.
_ASIDE = _between("(", ")", comb.alt(_IN_BRACES, _but("(){}")))
_ANY = _run(lambda char: not _is_letter(char) and char not in "({<~+-").map(
    lambda _: ""
)
_ONE = comb.Parser(lambda s: ("", s[1:]) if s else None)

_NUMERAL = _run(lambda char: char in "ivxIVX")
_CHAPTERS = comb.seq(
    _NUMERAL, comb.many(comb.preceded(comb.tag(", "), _NUMERAL)), comb.tag(" - ")
).map(lambda read: [read[0], *read[1]])
#: What stands before a paragraph's own words: a Saga's chapters, a loyalty price, the
#: charge a Spacecraft asks, "Max speed", a side's name. The log leaves them out.
_BEFORE = comb.preceded(
    comb.ws(),
    comb.alt(
        _CHAPTERS,
        comb.seq(
            comb.opt(comb.tag("[")),
            _SIGN,
            _run(lambda char: char.isdigit() or char in "xX"),
            comb.opt(comb.tag("]")),
            comb.tag(": "),
        ),
        comb.seq(_DIGITS, comb.tag("+ | ")),
        comb.tag("max speed - "),
        comb.seq(comb.tag("\u2022 "), _but("-"), comb.tag("- ")),
    ),
)
_DASHES = "\u2014\u2013\u2212\u2010\u2011"
_ONE_SIGN = str.maketrans({**dict.fromkeys(_DASHES, "-"), "\u2019": "'"})

#: What a card calls itself beside its name: phase writes ``~`` for some, the printed
#: card and the log the words.
_KINDS = frozenset(
    {
        *("card", "spell", "token", "permanent", "creature", "artifact", "enchantment"),
        *("land", "planeswalker", "battle", "emblem", "mount", "planet"),
        *ARTIFACT_TYPES,
        *ENCHANTMENT_TYPES,
        *BATTLE_TYPES,
    }
)


def _symbols(held: str) -> list[str]:
    parts = _LOGGED.run(held) if held.startswith("o") else None
    return ["{" + part + "}" for part in (parts[0] if parts else [held])]


def _ending(literal: str) -> comb.Parser[str]:
    """``literal`` where a word ends after it ("Loran's" holds "Loran")."""

    def go(s: str) -> tuple[str, str] | None:
        rest = s[len(literal) :]
        return (
            (literal, rest)
            if s.startswith(literal) and not _LETTERS.run(rest)
            else None
        )

    return comb.Parser(go)


@functools.lru_cache(maxsize=4096)
def _reader(name: str) -> comb.Parser[list[list[str]]]:
    """Reads a paragraph of the card ``name`` into its pieces. The card is called by
    each face's name and by the names that one begins with ("Loran" for Loran of the
    Third Path, "King Darien" for King Darien XLVIII), the longest first, and by the
    log's CARDNAME."""
    names = {name, "cardname"}
    for face in name.split(" // "):
        words = face.split()
        names |= {" ".join(words[:n]).rstrip(",") for n in range(1, len(words) + 1)}
    called = sorted(names - {"", "the", "a", "an"}, key=len, reverse=True)
    itself = comb.alt(comb.tag("~"), *map(_ending, called))
    kinds = comb.alt(*map(_ending, sorted(_KINDS, key=len, reverse=True)))
    this = comb.preceded(comb.tag("this "), comb.alt(itself, kinds))
    return comb.many(
        comb.alt(
            comb.value([], _MARKUP),
            comb.value([], _ASIDE),
            _IN_BRACES.map(_symbols),
            comb.value(["~"], comb.alt(this, itself)),
            _WORD.map(lambda word: [word]),
            comb.value([], comb.alt(_ANY, _ONE)),
        )
    )


def _past(parser: comb.Parser[Any], words: str) -> str:
    """``words`` after what ``parser`` reads at their beginning, all of them where it
    reads nothing."""
    read = parser.run(words)
    return words if read is None else read[1]


def _pieces(words: str, name: str) -> tuple[str, ...]:
    """``words`` in the one normal form: its words and symbols alone."""
    said = _past(_BEFORE, words.translate(_ONE_SIGN).lower())
    read = _reader(name.translate(_ONE_SIGN).lower()).run(said)
    return tuple(piece for held in (read[0] if read else ()) for piece in held)


def paragraph_key(words: str, name: str) -> str:
    """The key of a printed paragraph, ``""`` for one that says nothing outside its
    reminder text: the first sixteen hex digits of the sha256 of its normal form."""
    said = " ".join(_pieces(words, name))
    return hashlib.sha256(said.encode()).hexdigest()[:16] if said else ""


#: A line that belongs to the paragraph above it: an option of a choice, a price of
#: spree, a row of a die's table.
_GOES_ON = comb.preceded(
    comb.ws(),
    comb.alt(
        comb.tag("\u2022"),
        comb.tag("+ {"),
        comb.tag("{P}"),
        comb.seq(
            _DIGITS,
            comb.opt(comb.seq(comb.tag("\u2014"), _DIGITS)),
            comb.tag(" |"),
        ),
    ),
)
#: "As this enchantment enters, choose Khans or Dragons": each line under it is an
#: ability by itself.
_ANCHORS = comb.alt(comb.tag("As "), comb.tag("\u2022"))
#: The marks of a unit phase built for a keyword ("CR 702.86a: Annihilator 1 \u2014
#: whenever ...", "Job select \u2014 create Hero token and attach") or a Saga's chapter.
_KEYWORD_RULE = comb.seq(comb.tag("CR "), _but(":"), comb.tag(": "))
_CHAPTER = comb.preceded(comb.tag("Chapter "), _DIGITS)
_ROMAN = ("I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X")
_WORD_OF_ITS_OWN = " \u2014 "
_ASIDES = comb.many(comb.alt(_ASIDE, comb.value("", comb.alt(_but("("), _ONE))))


class _Paragraph(NamedTuple):
    key: str
    words: tuple[str, ...]
    #: Without its ability word, which phase leaves out.
    bare: tuple[str, ...]
    #: Its reminder text: what phase says of a keyword it writes out (undying).
    reminded: tuple[str, ...]
    chapters: frozenset[str]


def _paragraphs(printed: str) -> list[str]:
    out: list[str] = []
    for line in printed.split("\n"):
        if out and _GOES_ON.run(line) and not _ANCHORS.run(out[-1]):
            out[-1] += "\n" + line
        elif line.strip():
            out.append(line)
    return out


def _reminders(said: str) -> str:
    read = _ASIDES.run(said)
    return " ".join(read[0]) if read else ""


def _chapters(said: str) -> frozenset[str]:
    read = _CHAPTERS.run(said.translate(_ONE_SIGN))
    return frozenset(read[0]) if read else frozenset()


@functools.lru_cache(maxsize=4096)
def _printed(printed: str, name: str) -> tuple[_Paragraph, ...]:
    return tuple(
        _Paragraph(
            key,
            _pieces(said, name),
            _pieces(said.partition(_WORD_OF_ITS_OWN)[2], name),
            _pieces(_reminders(said), name),
            _chapters(said),
        )
        for said in _paragraphs(printed)
        if (key := paragraph_key(said, name))
    )


def _holds(paragraph: tuple[str, ...], said: tuple[str, ...]) -> bool:
    """Whether ``said`` is ``paragraph``, or it with one run of its words left out:
    phase says each event of "when ~ enters or dies, ..." by itself, and gives a
    paragraph's last sentence to another unit. The card is "it" once it was named."""
    paragraph, said = (
        tuple("~" if word == "it" else word for word in words)
        for words in (paragraph, said)
    )
    ahead = 0
    while ahead < len(said) and paragraph[ahead : ahead + 1] == said[ahead : ahead + 1]:
        ahead += 1
    after = said[ahead:]
    return ahead + len(after) <= len(paragraph) and (
        paragraph[len(paragraph) - len(after) :] == after
    )


def _one(keys: Iterable[str]) -> str:
    found = set(keys)
    return found.pop() if len(found) == 1 else ""


def _said(unit: AbilityUnit) -> str:
    """What phase says of ``unit``: its description, or its modes for a choice phase
    describes no other way."""
    return phase_description(unit.node) or " ".join(_modes(unit))


def _modes(unit: AbilityUnit) -> list[str]:
    """What phase says of each option of the unit's choice (a trigger's is what it
    does); none for any other."""
    for node in (unit.node, getattr(unit.node, "execute", None)):
        modes = getattr(getattr(node, "modal", None), "mode_descriptions", None)
        if isinstance(modes, list):
            return [str(mode) for mode in modes]
    return []


def _worded_key(unit: AbilityUnit, tree: ConceptTree) -> str:
    said, printed = _said(unit), _printed(tree.oracle, tree.name)
    if (chapter := _CHAPTER.run(said)) and not chapter[1]:
        asked = _ROMAN[int(chapter[0]) - 1]
        return _one(p.key for p in printed if asked in p.chapters)
    ruled = _past(_KEYWORD_RULE, said)
    if not (words := _pieces(ruled, tree.name)):
        return ""
    if whole := _one(
        p.key
        for p in printed
        if words in (p.words, p.bare, p.reminded, p.words + p.reminded)
    ):
        return whole
    if held := _one(
        p.key for p in printed if _holds(p.words, words) or _holds(p.bare, words)
    ):
        return held
    # "When ~ enters or dies, choose one": phase words the second event without the
    # choice, whose last option ends the paragraph
    last = _pieces(modes[-1], tree.name) if (modes := _modes(unit)) else ()
    if last and (chosen := _one(p.key for p in printed if _holds(p.words, last))):
        return chosen
    keyword = _pieces(ruled.partition(_WORD_OF_ITS_OWN)[0], tree.name)
    return _one(p.key for p in printed if p.words[: len(keyword)] == keyword)


def _is_unworded(unit: AbilityUnit) -> bool:
    """An activated keyword (cycling, craft, unearth): phase builds it with no words."""
    return unit.kind == "Activated" and not _said(unit)


def _keyword_key(unit: AbilityUnit, tree: ConceptTree) -> str:
    """The key of the line a wordless unit was read from: the one its tag names, else
    the one line with a price that no other unit answers, for the one such unit."""
    printed = _printed(tree.oracle, tree.name)
    tag = tag_of(getattr(unit.node, "ability_tag", None))
    if tag:
        named = tag.lower()
        return _one(
            p.key for p in printed if any(w.endswith(named) for w in p.words[:2])
        )
    if sum(_is_unworded(u) for u in tree.units) > 1:
        return ""
    answered = {_worded_key(u, tree) for u in tree.units}
    return _one(
        p.key
        for p in printed
        if p.key not in answered and any(w.startswith("{") for w in p.words)
    )


def unit_key(unit: AbilityUnit, tree: ConceptTree) -> str:
    """The key of the printed paragraph ``unit`` was read from, ``""`` where that is not
    sure: the paragraph phase's description is, else the one that holds it (or that is
    the keyword or the chapter it names). Two units of one paragraph share one."""
    if _is_unworded(unit):
        return _keyword_key(unit, tree)
    return _worded_key(unit, tree)
