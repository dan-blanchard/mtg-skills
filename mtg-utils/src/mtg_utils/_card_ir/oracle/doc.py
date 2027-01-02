"""Where a printed ability's sentences stand (phase: ``parser/oracle_ir/doc.rs``, the
source each unit is addressed by).

Phase parks a fragment. It says WHERE the unread words are and no more: phase cuts
"this turn" off one, an article off another. What a rule reads is the whole printed
sentence the fragment stands in, found here."""

from __future__ import annotations

from collections.abc import Iterator

from mtg_utils._card_ir import _combinators as comb
from mtg_utils._card_ir.oracle.oracle_nom import (
    GRANTER,
    JOINED,
    NUMBER,
    as_it_stands,
    lit,
    one_of,
    say,
    separated,
    whole,
)

Span = tuple[int, int]

_OPENS, _SHUTS = frozenset("(“"), frozenset(")”")


_NOTE = comb.tag(" (unless: ")


def _depths(words: str) -> list[int]:
    """How deep each character stands in quotes and brackets."""
    depth, quoted, out = 0, False, []
    for char in words:
        if char == '"':
            quoted = not quoted
        elif char in _OPENS:
            depth += 1
        elif char in _SHUTS:
            depth -= 1
        out.append(depth + quoted)
    return out


def is_a_reminder(words: str) -> bool:
    """Whether ``words`` are one text in brackets: it tells the rules, it makes none."""
    held = words.strip().removesuffix(".")
    shut = held[:1] in _OPENS and held[-1:] in _SHUTS
    return shut and 0 not in _depths(held)[:-1]


#: What is said of a copy behind the instruction that makes it, and is part of that.
OF_THE_COPY = say("You may choose", "new targets", "for the copy")
#: The same of a land that becomes a creature.
STILL_A_LAND = say("It's still", "a land")
#: What a token just made enters with, the whole of which its maker reads.
THE_TOKEN_ENTERS = say("the token enters", "with")
_OF_IT = comb.alt(OF_THE_COPY, STILL_A_LAND)


def sentences(words: str) -> list[Span]:
    """The span of each sentence of ``words``, its full stop in it. A full stop inside
    quotes ends the quoted sentence, and the one around it where the quote ends. What is
    said of the copy just made, or of the land, stands with the sentence in front."""
    out: list[Span] = []
    for span in _full_stops(words):
        said = words[slice(*span)].lstrip()
        of_it = whole(_OF_IT, said) is not None or THE_TOKEN_ENTERS.run(said)
        out.append((out.pop()[0], span[1]) if out and of_it else span)
    return out


def _full_stops(words: str) -> list[Span]:
    out, depths, start = [], _depths(words), 0
    for i, char in enumerate(words):
        ends = char == "\n" or (
            depths[i] == 0
            and (char == "." or (char in '"”' and words[i - 1 : i] == "."))
            and words[i + 1 : i + 2] in ("", " ", "\n")
        )
        if ends:
            if words[start : i + 1].strip():
                out.append((start, i + (char != "\n")))
            start = i + 2 if words[i + 1 : i + 2] == " " else i + 1
    if words[start:].strip():
        out.append((start, len(words)))
    return out


def _as_printed(fragment: str) -> list[str]:
    """``fragment``, and with its verb as a third person says it: phase takes "that
    player" off "that player loses 1 life" and keeps "lose 1 life". And with the "any
    number of" that phase takes out behind the verb: of "choose any number of
    creatures" it keeps "choose creatures"."""
    read = comb.word().run(fragment)
    if read is None:
        return [fragment]
    verb, rest = read
    return [fragment, f"{verb}s{rest}", f"{verb} any number of{rest}"]


def _without_its_note(fragment: str) -> str:
    """Phase says the "unless" of a fragment again behind it, in brackets."""
    begins = [i for i in range(len(fragment)) if _NOTE.run(fragment[i:]) is not None]
    return fragment[: begins[-1]] if begins and fragment[-1:] == ")" else fragment


def standing_at(fragment: str, words: str) -> Span | None:
    """The one place of ``words`` where ``fragment`` stands, from a word's beginning to
    a word's end; ``None`` where it is not there, or there twice."""
    said = _without_its_note(fragment.strip()).removesuffix(".")
    spans = [_one_place(form, words) for form in _as_printed(said)] if said else []
    return next((span for span in spans if span), None)


def _one_place(said: str, words: str) -> Span | None:
    here, found = as_it_stands(said), []
    for i in range(len(words)):
        begins = i == 0 or not (words[i - 1].isalnum() or words[i - 1] in "'-")
        if begins and here.run(words[i:]) is not None:
            found.append((i, i + len(said)))
    return found[0] if len(found) == 1 else None


#: How many, which phase takes out from behind the verb of the words it parks and keeps
#: beside them: "choose up to that many creatures" is parked as "choose creatures".
_SO_MANY = comb.seq(
    comb.opt(comb.tag("up to ")),
    comb.alt(NUMBER, lit("that many"), lit("any number of")),
    comb.tag(" "),
)


def standing_around_its_number(fragment: str, words: str) -> Span | None:
    """The one place of ``words`` where ``fragment`` stands but for how many behind its
    first word; ``None`` where it is not there, or there twice."""
    said = _without_its_note(fragment.strip()).removesuffix(".")
    begun = comb.seq(comb.word(), comb.tag(" ")).run(said)
    if begun is None:
        return None
    (verb, _space), rest = begun
    here = comb.seq(lit(verb), comb.tag(" "), _SO_MANY, as_it_stands(rest))
    found = []
    for i in range(len(words)):
        begins = i == 0 or not (words[i - 1].isalnum() or words[i - 1] in "'-")
        read = here.run(words[i:]) if begins else None
        if read is not None:
            found.append((i, len(words) - len(read[1])))
    return found[0] if len(found) == 1 else None


def commas(words: str, span: Span) -> list[int]:
    """Where the words after each comma of a sentence begin, outside quotes."""
    depths = _depths(words)
    comma = comb.tag(", ")
    return [
        i + 2
        for i in range(*span)
        if depths[i] == 0 and comma.run(words[i:]) is not None
    ]


def after_the_cost(words: str, span: Span) -> int | None:
    """Where an activated ability's instructions begin: behind its colon."""
    depths = _depths(words)
    colon = comb.tag(": ")
    ends = (i for i in range(*span) if depths[i] == 0 and colon.run(words[i:]))
    first = next(ends, None)
    return None if first is None else first + 2


# ── The printed lines of a face ──────────────────────────────────────────────

#: What a card calls itself beside its name (CR 201.5), where phase writes "~". "This
#: spell" and "this card" stay as they are printed.
_CALLS_ITSELF = tuple(
    f"this {kind}"
    for kind in (
        "creature",
        "permanent",
        "artifact",
        "land",
        "enchantment",
        "Aura",
        "Equipment",
        "Vehicle",
        "planeswalker",
        "token",
        "Attraction",
        "Spacecraft",
        "Saga",
        "Class",
        "Case",
        "Room",
        "battle",
        "source",
    )
)
_CALLED = comb.alt(*map(comb.tag, _CALLS_ITSELF))


def lines(words: str) -> list[Span]:
    """The span of each printed line."""
    out, start = [], 0
    for i, char in enumerate(f"{words}\n"):
        if char == "\n":
            out.append((start, i))
            start = i + 1
    return out


#: The Roman numerals of chapters, and what stands in front of a chapter's instructions:
#: "I, II — " (CR 715.2a).
_NUMERALS = ("I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X")
_NUMERAL = one_of({numeral: n for n, numeral in enumerate(_NUMERALS, start=1)})
_THIS_SAGA = comb.tag("this Saga")
_CHAPTERS = comb.seq(separated(_NUMERAL, ", "), comb.tag(" — "))


def chapter(words: str, number: int) -> str | None:
    """What the chapter ``number`` of a Saga of these ``words`` does: the line that has
    it among its symbols, behind them, with "~" for the Saga as phase writes it."""
    for start, end in lines(words):
        read = _CHAPTERS.run(words[start:end])
        if read is not None and number in read[0][0][0]:
            return _signed(_without_reminders(read[1]))
    return None


_OTHERWISE = comb.tag("Otherwise, ")


def otherwise(words: str) -> str | None:
    """What an ability of these ``words`` does otherwise, to its end: None where no
    sentence, or more than one, opens so."""
    opened = [(at, _OTHERWISE.run(words[slice(*at)])) for at in sentences(words)]
    behind = [words[at[1] - len(read[1]) :] for at, read in opened if read]
    return behind[0] if len(behind) == 1 else None


_TIED = comb.seq(comb.tag(" or the vote"), comb.tag(" is tied"))
_OF_A_TOKEN = comb.alt(lit("token."), lit("tokens."))


def notes_of_tokens(text: str) -> tuple[tuple[str, str], ...]:
    """Each note in brackets of the printed ``text`` that stands behind "... token.",
    with the line up to it."""
    out: list[tuple[str, str]] = []
    for span in lines(text):
        line = text[slice(*span)]
        for at in (i for i, c in enumerate(line) if c in _OPENS):
            spaces = [i for i, c in enumerate(line[:at].rstrip()) if c == " "]
            last = spaces[-1] if spaces else 0
            if _OF_A_TOKEN.run(line[last:].lstrip()) is None:
                continue
            depths = _depths(line)
            end = next((i for i in range(at, len(line)) if depths[i] == 0), None)
            if end is not None and depths[at] == 1:
                out.append((line[:last], line[at + 1 : end]))
    return tuple(out)


_MOST_VOTES = comb.seq(comb.tag(" gets more votes"), comb.opt(_TIED), comb.tag(", "))


def voted_for(words: str, choices: list[str]) -> list[str | None]:
    """What is done for each of ``choices`` where it "gets more votes", to the sentence
    of the next or to the end; ``None`` for one that has no such sentence, or more."""
    said: list[tuple[str, int, int]] = []
    for at in sentences(words):
        for choice in choices:
            opens = comb.seq(comb.tag("If "), comb.tag(choice), _MOST_VOTES)
            if (read := opens.run(words[slice(*at)])) is not None:
                said.append((choice, at[0], at[1] - len(read[1])))
    ends = [start for _choice, start, _begins in said[1:]] + [len(words)]
    does = [
        (choice, words[begins:end].rstrip())
        for (choice, _start, begins), end in zip(said, ends, strict=False)
    ]
    held = [[done for of, done in does if of == choice] for choice in choices]
    return [one[0] if len(one) == 1 else None for one in held]


def _signed(line: str) -> str:
    """``line`` with "~" where it says "this Saga"."""
    return of_itself(line, _THIS_SAGA)


def of_itself(line: str, its_name: comb.Parser) -> str:
    """``line`` with "~" wherever ``its_name`` is read."""
    out, rest = "", line
    while rest:
        itself = its_name.run(rest)
        out, rest = (f"{out}~", itself[1]) if itself else (out + rest[0], rest[1:])
    return out


def _told_apart(words: str, line: str, *, quoted: bool) -> tuple[str, str] | None:
    """``words`` with the ``GRANTER`` where the printed ``line`` has, inside its quotes,
    the card's name for phase's "~", and that name; ``None`` where they say two
    things."""
    out, name = "", ""
    for i, char in enumerate(words):
        if char == "~":
            for end in _itself(line[i:]):
                behind = _told_apart(words[i + 1 :], line[i + end :], quoted=quoted)
                if behind is None:
                    continue
                said = line[i : i + end]
                granter = quoted and whole(_CALLED, said) is None
                again, called = behind
                mark, called = (GRANTER, said) if granter else ("~", called)
                return f"{out}{mark}{again}", called
            return None
        if line[i : i + 1] != char:
            return None
        out, quoted = out + char, quoted != (char == '"')
    return (out, name) if len(words) == len(line) else None


def with_its_granter(words: str, line: str) -> tuple[str, str]:
    """Phase's ``words`` of a printed ``line`` that hands out an ability in quotes, with
    what hands it out told apart from the object that has it: inside the quotes the
    card's name is the first and "this creature" the other (CR 201.5a), and phase has
    "~" for both. Beside them the name it is called by, "" where it is not."""
    said = words.strip().removesuffix(".")
    read = _told_apart(said, _without_reminders(line).removesuffix("."), quoted=False)
    return read or (words, "")


def _without_reminders(line: str) -> str:
    """``line`` with the text in brackets gone, as phase takes it off (CR 207.2a)."""
    out: list[str] = []
    depth = 0
    for char in line:
        depth += char == "("
        space_again = char == " " and out[-1:] == [" "]
        if not depth and not space_again:
            out.append(char)
        depth -= char == ")"
    return "".join(out).strip()


#: The words a card's name holds in small letters, beside the two that join.
_INSIDE_A_NAME = (
    "a",
    "an",
    "at",
    "by",
    "de",
    "del",
    "for",
    "from",
    "in",
    "into",
    "la",
    "le",
    "of",
    "on",
    "the",
    "to",
    "under",
    "upon",
    "with",
    "von",
)
_IN_SMALL = comb.keyword((*_INSIDE_A_NAME, *JOINED))
_OPENS_A_NAME = frozenset("\"'_")


def _in_a_name(s: str) -> tuple[str, str] | None:
    read = comb.word().run(s)
    opens = read is not None and not s[:1].isspace() and s[:1].isupper()
    return read if opens or _IN_SMALL.run(s) is not None else None


#: "Form a Party — ": the name a mode has, with no rules meaning (CR 207.2d).
_MODES_NAME = comb.seq(separated(comb.Parser(_in_a_name), " "), comb.tag(" — "))


def past_its_name(mode: str) -> str:
    """The words of a mode behind the name it is printed with."""
    named = _MODES_NAME.run(mode)
    return mode if named is None else named[1]


def _itself(line: str) -> Iterator[int]:
    """Where what a card calls itself may end at the head of ``line``: behind "this
    creature", or behind each word a name may end with. Phase told which it is where it
    wrote its "~"."""
    calls = _CALLED.run(line)
    if calls is not None:
        yield len(line) - len(calls[1])
    rest = line
    while (read := comb.word().run(rest)) is not None:
        said, left = read
        if said[0].isupper() or said[0].isdigit() or said[0] in _OPENS_A_NAME:
            ends = len(line) - len(left)
            yield from (n for n in range(ends - len(said) + 1, ends + 1))
        elif _IN_SMALL.run(rest) is None:
            return
        rest = left.lstrip(" ")


def _alike(words: str, line: str) -> bool:
    for i, char in enumerate(words):
        if char == "~":
            ends = _itself(line[i:])
            return any(_alike(words[i + 1 :], line[i + end :]) for end in ends)
        if line[i : i + 1] != char:
            return False
    return len(words) == len(line)


def says_the_line(words: str, line: str) -> bool:
    """Whether phase's ``words``, with "~" for the card, are the whole printed ``line``:
    no word fewer."""
    said = words.strip().removesuffix(".")
    return _alike(said, _without_reminders(line).removesuffix("."))
