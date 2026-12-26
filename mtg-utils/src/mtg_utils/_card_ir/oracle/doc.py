"""Where a printed ability's sentences stand (phase: ``parser/oracle_ir/doc.rs``, the
source each unit is addressed by).

Phase parks a fragment. It says WHERE the unread words are and no more: phase cuts
"this turn" off one, an article off another. What a rule reads is the whole printed
sentence the fragment stands in, found here."""

from __future__ import annotations

from mtg_utils._card_ir import _combinators as comb
from mtg_utils._card_ir.oracle.oracle_nom import lit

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


def sentences(words: str) -> list[Span]:
    """The span of each sentence of ``words``, its full stop in it. A full stop inside
    quotes ends the quoted sentence, and the one around it where the quote ends."""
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
    here, found = lit(said), []
    for i in range(len(words)):
        begins = i == 0 or not (words[i - 1].isalnum() or words[i - 1] in "'-")
        if begins and here.run(words[i:]) is not None:
            found.append((i, i + len(said)))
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
