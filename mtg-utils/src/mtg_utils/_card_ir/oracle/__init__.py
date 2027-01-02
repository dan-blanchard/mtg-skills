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
* ``oracle_cost``: what stands in front of an ability's colon.
* ``oracle_static``, ``oracle_replacement``: a line that is no instruction and no
  trigger; ``oracle_dispatch``: which of them reads it, and phase's nodes for it.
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
from collections.abc import Callable, Iterator
from dataclasses import replace

from mtg_utils._card_ir.oracle import (
    assembly,
    doc,
    oracle_condition,
    oracle_cost,
    oracle_dispatch,
    oracle_modal,
    oracle_trigger,
)
from mtg_utils._card_ir.oracle.assembly import type_every_parked
from mtg_utils._card_ir.oracle.walk import links, next_group, parked, places


def type_parked_sentences(rec: dict) -> bool:
    """Every parked instruction of ``rec`` whose printed sentence is read whole."""
    done = False
    for place in list(places(rec)):
        if any(parked(body) is not None for body in links(place.head)):
            numbered = replace(place, group=next_group(rec))
            done = type_every_parked(numbered) or done
    return done


def part_the_two(rec: dict) -> bool:
    """Both subjects of "~ gets +1/+0 and creatures you control gain trample until end
    of turn", where phase has one."""
    done = [assembly.part_the_two(place) for place in list(places(rec))]
    return any(done)


def split_the_found(rec: dict) -> bool:
    """Each of the two cards a search found where the words put it."""
    done = [assembly.split_the_found(place) for place in list(places(rec))]
    return any(done)


def keep_of_the_looks(rec: dict) -> bool:
    """What is kept of the cards looked at, where phase took it back from the
    graveyard."""
    done = [assembly.keep_of_a_look(place) for place in list(places(rec))]
    return any(done)


def give_to_the_exiled(rec: dict) -> bool:
    """What an exiled card has "for as long as it remains exiled"."""
    done = [assembly.give_to_the_exiled(place) for place in list(places(rec))]
    return any(done)


def mend_the_chains(rec: dict) -> bool:
    """What phase let go of between the instructions of one ability: the cards looked at
    that are cloaked, what waits for a payment asked later, and every "Activate only
    if ..." and "This ability triggers only ..." it parked as an instruction."""
    mends = (
        assembly.cloak_of_a_look,
        assembly.ask_in_the_delay,
        assembly.limit_the_activation,
    )
    done = [mend(place) for place in list(places(rec)) for mend in mends]
    if rec.get("additional_cost"):
        done += [assembly.return_both_later(rec, place) for place in list(places(rec))]
    return any(done)


def write_over_phase(rec: dict) -> bool:
    """What a rule of ``assembly.WRITES_OVER`` may write, in every sentence phase typed
    and typed wrongly there, and in every line it typed as a static ability or as a
    replacement."""
    rules = _over(rec)
    if not rules:
        return False
    group = next_group(rec)
    done = [
        assembly.write_over(replace(place, group=group), rules)
        for place in list(places(rec))
    ]
    done.append(assembly.put_down(_of_lines(rec, rules)))
    return any(done)


def beside_phase(rec: dict) -> Iterator[assembly.Beside]:
    """Every sentence and every line of ``rec`` that a rule of ``assembly.WRITES_OVER``
    has a word in and that is read whole, beside phase's own nodes for it."""
    rules = _over(rec)
    for place in places(rec) if rules else ():
        yield from assembly.beside(place, rules)
    yield from _of_lines(rec, rules)


def _of_lines(
    rec: dict, rules: tuple[assembly.WriteOver, ...]
) -> Iterator[assembly.Beside]:
    yield from oracle_dispatch.beside_events(rec, rules)
    yield from oracle_dispatch.beside_lines(rec, rules)


def _printed(rec: dict) -> str:
    return str(rec.get("oracle_text") or "")


def _over(rec: dict) -> tuple[assembly.WriteOver, ...]:
    """The rules that may write over phase in ``rec``: those of whose words it prints
    one, and where a rule reads a token's note, those it has one for."""
    words = _printed(rec)
    rules = assembly.of_words(assembly.WRITES_OVER, words)
    if any(rule.noted for rule in rules) and not doc.notes_of_tokens(words):
        return tuple(rule for rule in rules if not rule.noted)
    return rules


#: Each rule types what it reads in the record it is given and says whether it did.
RULES: tuple[Callable[[dict], bool], ...] = (
    oracle_dispatch.type_the_events,
    type_parked_sentences,
    oracle_dispatch.type_parked_lines,
    oracle_dispatch.lower_the_equip_cost,
    oracle_dispatch.lower_its_own_cost,
    oracle_dispatch.type_the_empty_statics,
    oracle_dispatch.type_the_quoted_replacements,
    part_the_two,
    split_the_found,
    keep_of_the_looks,
    give_to_the_exiled,
    mend_the_chains,
    write_over_phase,
    oracle_cost.type_the_costs,
    *oracle_trigger.RULES,
    *oracle_condition.RULES,
    *oracle_modal.RULES,
)


def _worth_reading(rec: dict) -> bool:
    """Whether a rule can have work in ``rec``: something parked, an event left as
    words, an "if" behind an event, a condition left as text, a static
    ability that does nothing, a part of a cost, or the words of a rule that writes over
    phase."""
    if _over(rec) or oracle_condition.leaves_a_condition(rec):
        return True
    if oracle_cost.leaves_a_cost(rec) or assembly.finds_two(rec):
        return True
    if oracle_modal.leaves_a_choice(rec) or assembly.changes_two(_printed(rec)):
        return True
    if oracle_dispatch.leaves_an_event(rec) or oracle_dispatch.leaves_a_static(rec):
        return True
    said = (
        oracle_trigger.asks_first,
        oracle_trigger.leaves_a_part,
    )
    if any(says(trig) for trig in rec.get("triggers") or () for says in said):
        return True
    stand = [*places(rec)]
    if any(assembly.buries_a_look(place) is not None for place in stand):
        return True
    if any(map(assembly.told_of_the_exiled, stand)):
        return True
    if any(assembly.asks_too_soon(place) for place in stand):
        return True
    held = [body for place in stand for body in links(place.head)]
    if any(map(assembly.leaves_the_kept_out, held)):
        return True
    return any(parked(body) is not None for body in held)


def read_own_words(rec: dict) -> dict:
    """``rec`` with each sentence a rule reads typed (a copy when any)."""
    if not _worth_reading(rec):
        return rec
    out = copy.deepcopy(rec)
    done = [rule(out) for rule in RULES]
    return out if any(done) else rec
