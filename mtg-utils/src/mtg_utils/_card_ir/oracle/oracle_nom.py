"""The words every rule is made of (phase: ``parser/oracle_nom/primitives.rs``,
``duration.rs`` and ``filter.rs``).

A phrase is said part by part: ``say("put", COUNT, COUNTER_NOUN, "on", thing)``. One
space stands between two parts, and every word ends where the printed word ends, so
that "a" is not read off "any" nor "ten" off "tenth". Every list of words here is
closed: a word that is not in it is not read.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable

from mtg_utils._card_ir import _combinators as comb
from mtg_utils._card_ir.card_subtypes import (
    ARTIFACT_TYPES,
    BATTLE_TYPES,
    ENCHANTMENT_TYPES,
    PLANESWALKER_TYPES,
)
from mtg_utils._card_ir.card_subtypes import (
    SPELL_TYPES as SPELL_SUBTYPES,
)
from mtg_utils._card_ir.creature_types import CREATURE_TYPES

# ── How a phrase is said ─────────────────────────────────────────────────────

#: What may stand inside a printed word: "+1/+1", "end-step", "player's", "{T}".
_INSIDE = frozenset("'\u2019-/+*{}")


def _ends_a_word(rest: str) -> bool:
    return not rest or not (rest[0].isalnum() or rest[0] in _INSIDE)


#: Each parser ``lit`` made: every sentence asks for the same few, a rule's own words.
_MADE: dict[str, comb.Parser[str]] = {}


def lit(literal: str) -> comb.Parser[str]:
    """``literal``, ending where a printed word ends (phase: ``tag`` with
    ``word_boundary``)."""
    if (made := _MADE.get(literal)) is not None:
        return made
    return _MADE.setdefault(literal, as_it_stands(literal))


def as_it_stands(literal: str) -> comb.Parser[str]:
    """``lit`` of words phase took from a card, which no other sentence asks for."""
    said = comb.tag(literal)

    def go(s: str) -> tuple[str, str] | None:
        read = said.run(s)
        if read is None or (literal[-1].isalnum() and not _ends_a_word(read[1])):
            return None
        return read

    return comb.Parser(go)


def one_of[T](table: dict[str, T]) -> comb.Parser[T]:
    """The first of ``table``'s words that stands next, longest first, as its value."""
    longest = sorted(table, key=len, reverse=True)
    return comb.alt(*(comb.value(table[word], lit(word)) for word in longest))


def say(*parts: str | comb.Parser) -> comb.Parser[list]:
    """``parts`` one after another with a space between (none before a comma), as the
    values of those that are parsers. A part that reads nothing takes no space."""
    slots = [(p, lit(p)) if isinstance(p, str) else (None, p) for p in parts]

    def go(s: str) -> tuple[list, str] | None:
        out: list = []
        rest, begun = s, False
        for literal, parser in slots:
            glued = literal is not None and literal[0] in ",.;"
            gap = begun and not glued and rest[:1] == " "
            read = parser.run(rest[1:] if gap else rest)
            if read is None:
                return None
            moved = read[1] != (rest[1:] if gap else rest)
            if moved and begun and not gap and not glued:
                return None
            rest = read[1] if moved else rest
            begun = begun or moved
            if literal is None:
                out.append(read[0])
        return out, rest

    return comb.Parser(go)


def only_behind[T, U](
    opens: comb.Parser[T], then: Callable[[], comb.Parser[U]]
) -> comb.Parser[tuple[T, U]]:
    """What ``opens`` reads and, a space on, what the parser that ``then`` builds does:
    built where ``opens`` has read, for one that is made anew in each context."""

    def go(s: str) -> tuple[tuple[T, U], str] | None:
        read = opens.run(s)
        after = read and read[1][:1] == " " and then().run(read[1][1:])
        return ((read[0], after[0]), after[1]) if read and after else None

    return comb.Parser(go)


def words_of(listing: str) -> list[str]:
    """The words of one of the closed lists below."""
    read = comb.many(comb.word()).run(listing)
    return read[0] if read else []


def map_opt[T, U](parser: comb.Parser[T], f: Callable[[T], U | None]) -> comb.Parser[U]:
    """What ``f`` makes of ``parser``'s value; no reading where that is nothing (nom's
    ``map_opt``)."""

    def go(s: str) -> tuple[U, str] | None:
        read = parser.run(s)
        made = f(read[0]) if read is not None else None
        return None if read is None or made is None else (made, read[1])

    return comb.Parser(go)


#: What stands between the words any one of which will do: "blue or red".
ANY_OF = (" or ", " and/or ")
#: The joints of a list of which each one is meant.
ALL_OF = (", and ", ", ", " and ")
#: The two words that join two of a kind, by phase's word for both.
JOINED = {"and": "And", "or": "Or"}


def separated[T](
    parser: comb.Parser[T], *joints: str
) -> comb.Parser[tuple[list[T], list[str]]]:
    """One ``parser`` or several with one of ``joints`` between: the values and the
    joints that were said (nom's ``separated_list1``)."""
    joint = comb.alt(*(comb.tag(j) for j in joints))

    def go(s: str) -> tuple[tuple[list[T], list[str]], str] | None:
        read = parser.run(s)
        if read is None:
            return None
        values, said, rest = [read[0]], [], read[1]
        while (between := joint.run(rest)) is not None:
            more = parser.run(between[1])
            if more is None:
                break
            values.append(more[0])
            said.append(between[0])
            rest = more[1]
        return (values, said), rest

    return comb.Parser(go)


def whole[T](parser: comb.Parser[T], words: str) -> T | None:
    """What ``parser`` reads of ``words``, all of them up to the full stop; ``None``
    where a word is left (nom's ``all_consuming``)."""
    read = parser.run(words)
    return read[0] if read is not None and read[1].strip() in ("", ".") else None


# ── Numbers ──────────────────────────────────────────────────────────────────

_NUMBERS = (
    "one two three four five six seven eight nine ten eleven twelve thirteen"
    " fourteen fifteen sixteen seventeen eighteen nineteen twenty"
)
_DIGITS = {str(n): n for n in range(100)}
_NUMBER_WORDS = {word: n for n, word in enumerate(words_of(_NUMBERS), start=1)}

#: "two", "2" (phase ``parse_number``).
NUMBER = one_of({**_NUMBER_WORDS, **_DIGITS})


def symbols[T](table: dict[str, T]) -> comb.Parser[T]:
    """One mana symbol of ``table`` ("{U}", "{2}": CR 107.4), as its value."""
    return one_of({f"{{{sign}}}": value for sign, value in table.items()})


#: "{2}": generic mana (CR 107.4b).
GENERIC_MANA = symbols(_DIGITS)
#: What handed an ability out, where that ability calls it by its name: phase masks the
#: name so, too (``GRANTING_SELF_PLACEHOLDER``).
GRANTER = "@"

#: "It has base power 0", "you may have ~ deal ...", "that player has ~ deal ...".
HAS = comb.alt(lit("has"), lit("have"))
ARTICLE = comb.value(1, comb.alt(lit("an"), lit("a")))
#: "a", "an" or a number (phase ``parse_count``).
COUNT = comb.alt(ARTICLE, NUMBER)


#: "X" where a sentence says behind itself what it is (", where X is ..."): what stands
#: in an instruction until ``sequence`` puts the amount in its place.
X = {"type": "Ref", "qty": {"type": "Variable", "name": "X"}}
#: "a", "two", "X".
AMOUNT = comb.alt(COUNT, comb.value(X, lit("X")))


def fixed(count: int | dict) -> dict:
    """``count`` as phase writes it; an amount that is counted stays as it is."""
    return count if isinstance(count, dict) else {"type": "Fixed", "value": count}


#: "3 or greater", "two or less", "3": the comparator and the bound.
BOUND = comb.alt(
    say(NUMBER, comb.value("GE", comb.alt(lit("or greater"), lit("or more")))),
    say(NUMBER, comb.value("LE", comb.alt(lit("or less"), lit("or fewer")))),
    NUMBER.map(lambda n: [n, "EQ"]),
).map(lambda read: (read[1], read[0]))

# ── Closed lists ─────────────────────────────────────────────────────────────

#: The five colors (CR 105.1), the card types of a permanent (CR 110.4) and the two of
#: a spell that never is one, by phase's names.
COLORS = ("White", "Blue", "Black", "Red", "Green")
#: A color's sign in a mana cost.
MANA_SIGNS = {"White": "W", "Blue": "U", "Black": "B", "Red": "R", "Green": "G"}
PERMANENT_TYPES = (
    "Creature",
    "Artifact",
    "Enchantment",
    "Land",
    "Planeswalker",
    "Battle",
)
SPELL_TYPES = ("Instant", "Sorcery")
CARDS = comb.alt(lit("cards"), lit("card"))
#: Where a card of yours lies when it is not in play, by phase's zone.
CARDS_LIE = {"in exile": "Exile", "in your graveyard": "Graveyard"}
TOKENS = comb.alt(lit("tokens"), lit("token"))

COLOR = one_of({c.lower(): c for c in COLORS})
PLAIN_KEYWORDS = {
    said: "".join(word.capitalize() for word in words_of(said))
    for said in (
        "flying",
        "first strike",
        "double strike",
        "deathtouch",
        "flash",
        "haste",
        "hexproof",
        "indestructible",
        "lifelink",
        "menace",
        "reach",
        "shroud",
        "trample",
        "vigilance",
    )
}
#: A keyword that is one word of the rules and nothing beside it (CR 702).
KEYWORD = one_of(PLAIN_KEYWORDS)
#: "flying", "trample and haste", "flying, vigilance, and lifelink".
KEYWORDS = separated(KEYWORD, *ALL_OF).map(lambda read: read[0])

#: The kinds of counter the pool prints on an object (CR 122.1), by the name phase
#: keeps for each: the word itself, but for the two that change a size by one.
_COUNTER_NAMES = """
acorn aegis age aim arrow arrowhead awakening bait blaze blessing blight blood
bloodline bloodstain book bore bounty bribery brick burden cage carrion cell
charge chorus coin collection component conqueror contested corpse corruption
credit crystal cube currency death deathtouch decayed defense delay depletion
descent despair devotion discovery divinity doom dread dream duty echo egg
elixir ember enlightened eon everything exalted eyeball fade fate feather
feeding fellowship fetch filibuster film finality fire flame flood flying
foreshadow fungus fury fuse gem ghostform gold growth harmony haste hatching
hatchling healing hexproof hit hone hoofprint hope hour hourglass hunger ice
impostor incarnation incubation indestructible infection influence ingenuity
ingredient intel intervention invasion invitation isolation javelin judgment
ki kick knowledge landmark level lifelink loot lore loyalty luck magnet
mannequin matrix memory menace midway mine mining mire music muster nest net
night odor oil omen ore page pain palliation paralyzation peace petal
petrification phylactery phyresis pin plague plan plot point polyp possession
pressure prey promotion pupa quest rally reach refine rejection reprieve rev
revival ribbon ritual rope rust saurian scream shadow shell shield shred
silver skewer sleep sleight slime slumber soot soul spite spore stash storage
story strife study stun supply suspect takeover task theft tide time tower
training trample trap treasure unity unlock valor velocity verse vigilance
vitality void vortex vow voyage wage winch wind wish wreck
"""
COUNTER_KINDS = {
    "+1/+1": "P1P1",
    "-1/-1": "M1M1",
    "first strike": "first strike",
    "double strike": "double strike",
    **{name: name for name in words_of(_COUNTER_NAMES)},
}
_COUNTER = comb.alt(lit("counters"), lit("counter"))
#: "+1/+1 counter", "loyalty counters".
COUNTER_NOUN = say(one_of(COUNTER_KINDS), _COUNTER).map(lambda read: read[0])
#: The same, or a bare "counters": of any kind (``None``).
ANY_COUNTER_NOUN = comb.alt(COUNTER_NOUN, comb.value(None, _COUNTER))

#: The land types (CR 205.3i) beside the lists the package has already.
_LAND_TYPES = (
    "plains island swamp mountain forest cave desert gate lair locus mine planet "
    "power-plant sphere tower town urza's"
)
_SUBTYPES = frozenset(
    (
        *CREATURE_TYPES,
        *ARTIFACT_TYPES,
        *ENCHANTMENT_TYPES,
        *PLANESWALKER_TYPES,
        *BATTLE_TYPES,
        *SPELL_SUBTYPES,
        *words_of(_LAND_TYPES),
    )
)
_IRREGULAR = {
    "Elves": "Elf",
    "Wolves": "Wolf",
    "Werewolves": "Werewolf",
    "Dwarves": "Dwarf",
    "Mice": "Mouse",
    "Oxen": "Ox",
}


def _subtype(s: str) -> tuple[str, str] | None:
    """The next printed word as a subtype (CR 205.3), "Goblin" or "Goblins": said with
    a capital, which tells "a Wall" from any other word."""
    read = comb.word().run(s)
    if s[:1].isspace() or read is None or not read[0][:1].isupper():
        return None
    said = read[0].rstrip(".,:;")
    for name in (_IRREGULAR.get(said, said), said.removesuffix("s")):
        if name.lower() in _SUBTYPES:
            return name, s[len(said) :]
    return None


SUBTYPE: comb.Parser[str] = comb.Parser(_subtype)

# ── Times ────────────────────────────────────────────────────────────────────

#: "until end of turn" (phase: ``oracle_nom/duration.rs``).
DURATION = one_of(
    {
        "until end of turn": "UntilEndOfTurn",
        "until end of combat": "UntilEndOfCombat",
    }
)


def bag(words: Iterable[str], value: object) -> dict[str, object]:
    """Each of ``words`` under one ``value``, for :func:`one_of`."""
    return dict.fromkeys(words, value)


# ── In front of a line ───────────────────────────────────────────────────────

#: The ability words: they tie cards together and "have no special rules meaning"
#: (CR 207.2c, every one it names).
_ABILITY_WORDS = {
    "adamant",
    "addendum",
    "alliance",
    "battalion",
    "battlefront",
    "bloodrush",
    "celebration",
    "channel",
    "chroma",
    "cohort",
    "constellation",
    "converge",
    "council's dilemma",
    "coven",
    "delirium",
    "descend 4",
    "descend 8",
    "disappear",
    "domain",
    "eerie",
    "eminence",
    "enrage",
    "fateful hour",
    "fathomless descent",
    "federation",
    "ferocious",
    "flurry",
    "formidable",
    "grandeur",
    "hellbent",
    "heroic",
    "imprint",
    "infusion",
    "inspired",
    "join forces",
    "kinship",
    "landfall",
    "lieutenant",
    "magecraft",
    "metalcraft",
    "morbid",
    "opus",
    "pack tactics",
    "paradox",
    "parley",
    "radiance",
    "raid",
    "rally",
    "renew",
    "repartee",
    "revolt",
    "rulebreaker",
    "secret council",
    "seek out",
    "spell mastery",
    "strange new worlds",
    "strive",
    "survival",
    "sweep",
    "tempting offer",
    "threshold",
    "undergrowth",
    "valiant",
    "vivid",
    "void",
    "will of the council",
}
#: "Radiance — ".
ABILITY_WORD = comb.seq(one_of(dict.fromkeys(_ABILITY_WORDS)), comb.tag(" — "))
