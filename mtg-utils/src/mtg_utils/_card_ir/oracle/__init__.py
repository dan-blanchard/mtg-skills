"""OUR PARSER of a card's words, beside phase's (``docs/adr/0070/2026-12-23-our-parser-
reads-the-line-or-nobody-does.md``).

IN: a face's printed words and phase's record of it. OUT: the same record, a sentence
phase parked or misread written as the card says it, in phase's own typed nodes. A rule
reads a sentence's PATTERN: the whole sentence or nothing, no card by its name, no word
said otherwise, no estimate. It could go into phase's parser as it stands, and the files
are named as phase's:

* ``oracle_nom``: numbers, articles, counters, colors, keywords, times.
* ``context`` (``ParseContext``): what "it", "that creature", "that player" stand for.
* ``oracle_target``: the phrase that says which objects.
* ``oracle_condition``: a condition, read once and written for each layer.
* ``oracle_quantity``: what an amount counts ("where X is", "equal to", "for each").
* ``oracle_effect``: the instructions and the sentence of them.
* ``oracle_trigger``: the words of a trigger's event.
* ``doc``, ``walk``, ``assembly``: the printed sentence a parked fragment stands in,
  the places phase parks one, and what was read put in its place.
* ``shapes``: the nodes phase's types allow and no record of its shows.

To add a sentence: an arm in the table of the file it belongs to (``KINDS`` in
``oracle_condition``, a file's ``ARMS`` in ``oracle_effect``), or a rule of its own in a
file's ``RULES``. Where phase parks nothing and one field of its node is missing or
wrong, or the few that say one thing together are, the arm has a line in
``assembly.WRITES_OVER`` as well.
"""

from __future__ import annotations

import copy
from collections.abc import Callable
from dataclasses import replace

from mtg_utils._card_ir.oracle import assembly, oracle_condition, oracle_trigger
from mtg_utils._card_ir.oracle.assembly import type_every_parked
from mtg_utils._card_ir.oracle.walk import links, next_group, parked, places


def type_parked_sentences(rec: dict) -> bool:
    """Every parked instruction of ``rec`` whose printed sentence is read whole."""
    done = False
    for place in list(places(rec)):
        if any(parked(body) for body in links(place.head)):
            numbered = replace(place, group=next_group(rec))
            done = type_every_parked(numbered) or done
    return done


def write_over_phase(rec: dict) -> bool:
    """What a rule of ``assembly.WRITES_OVER`` may write, in every sentence phase typed
    and typed wrongly there."""
    rules = _over(rec)
    if not rules:
        return False
    group = next_group(rec)
    done = [
        assembly.write_over(replace(place, group=group), rules)
        for place in list(places(rec))
    ]
    return any(done)


def _over(rec: dict) -> tuple[assembly.WriteOver, ...]:
    """The rules that may write over phase in ``rec``: those of whose words it prints
    one."""
    printed = str(rec.get("oracle_text") or "")
    return assembly.of_words(assembly.WRITES_OVER, printed)


#: Each rule types what it reads in the record it is given and says whether it did.
RULES: tuple[Callable[[dict], bool], ...] = (
    type_parked_sentences,
    write_over_phase,
    *oracle_trigger.RULES,
    *oracle_condition.RULES,
)


def _worth_reading(rec: dict) -> bool:
    """Whether a rule can have work in ``rec``: something parked, a turn said, an "if"
    behind an event, a condition left as text, or the words of a rule that writes over
    phase."""
    if _over(rec) or oracle_condition.leaves_a_condition(rec):
        return True
    said = (oracle_trigger.says_a_turn, oracle_trigger.asks_first)
    if any(says(trig) for trig in rec.get("triggers") or () for says in said):
        return True
    return any(parked(body) for place in places(rec) for body in links(place.head))


def read_own_words(rec: dict) -> dict:
    """``rec`` with each sentence a rule reads typed (a copy when any)."""
    if not _worth_reading(rec):
        return rec
    out = copy.deepcopy(rec)
    done = [rule(out) for rule in RULES]
    return out if any(done) else rec
