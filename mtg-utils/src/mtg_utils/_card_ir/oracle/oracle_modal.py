"""How many modes are chosen (phase: ``oracle_modal.rs``)."""

from __future__ import annotations

from collections.abc import Iterator

from mtg_utils._card_ir import _combinators as comb
from mtg_utils._card_ir.oracle import doc
from mtg_utils._card_ir.oracle.oracle_nom import NUMBER, lit, say, whole

#: "Choose up to four", "choose five": the first sentence of a list of modes.
_CHOOSE = say(comb.alt(lit("Choose"), lit("choose")), comb.opt(lit("up to")), NUMBER)


#: The one sentence that may stand behind it, which phase holds as a mark
#: (``allow_repeat_modes``). Any other could change the number ("If this spell was
#: kicked, choose five instead").
_AGAIN = say("You may choose", "the same mode", "more than once")


def _headers(rec: dict) -> Iterator[tuple[int, int]]:
    """The least and the most each line that opens a list of modes says, where the whole
    line is read."""
    words = str(rec.get("oracle_text") or "")
    for line in (words[slice(*span)] for span in doc.lines(words)):
        said = [line[slice(*span)].removesuffix(".") for span in doc.sentences(line)]
        match said:
            case [choose, again]:
                read = whole(_CHOOSE, choose)
                if read is not None and whole(_AGAIN, again) is not None:
                    _choose, fewer, most = read
                    yield (0 if fewer else most), most


def _capped(rec: dict) -> list[dict]:
    """Each choice of modes that phase lets one mode be taken more than once in (CR
    700.2d) and holds to as many as there are modes."""
    heads = [rec, *((trig.get("execute") or {}) for trig in rec.get("triggers") or ())]
    choices = [head.get("modal") for head in heads]
    return [
        modal
        for modal in choices
        if modal
        and modal.get("allow_repeat_modes")
        and modal.get("max_choices") == modal.get("mode_count")
        and not modal.get("mode_pawprints")
    ]


def leaves_a_choice(rec: dict) -> bool:
    return bool(_capped(rec))


def uncap_the_choice(rec: dict) -> bool:
    """The most modes a card lets you choose, where one may be taken again."""
    capped = _capped(rec)
    said = [*_headers(rec)] if len(capped) == 1 else []
    if len(said) != 1:
        return False
    (modal,), ((least, most),) = capped, said
    if most <= modal["mode_count"]:
        return False
    modal.update(min_choices=least, max_choices=most)
    return True


RULES = (uncap_the_choice,)
