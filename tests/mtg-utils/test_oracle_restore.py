"""Our parser against phase's own parse (``_card_ir/oracle``): every sentence phase
types on the snapshot's cards is parked on the record as it stands, our parser writes it
back, and the two are compared. The tally is pinned: a rule that comes to read more,
less or otherwise than it did moves a number here."""

import copy
import json
import pickle
from collections import Counter

import pytest

from mtg_utils._card_ir import oracle
from mtg_utils._card_ir.oracle import assembly, doc, oracle_trigger, read_own_words
from mtg_utils._card_ir.oracle.walk import links, parked, places
from mtg_utils.testkit import snapshot_records, test_phase_records

SELF = {"type": "SelfRef"}

#: Fields that say nothing of what a sentence does.
_QUIET = {
    "kind",
    "target_prompt",
    "target_choice_timing",
    "description",
    "printed_clause",
    "sub_link",
}
#: A part of the cards by the first letter of the name, and the tally of each. The parts
#: run side by side where the tests do.
TALLIES = {
    "ABC": {"differs": 11, "refused": 1994, "same": 845, "twice": 3, "unaligned": 247},
    "DEFGHI": {
        "differs": 25,
        "refused": 2342,
        "same": 918,
        "twice": 2,
        "unaligned": 297,
    },
    "JKLMNOPQR": {"differs": 18, "refused": 2486, "same": 1001, "unaligned": 327},
    "STUVWXYZ": {
        "differs": 26,
        "refused": 2613,
        "same": 1003,
        "twice": 2,
        "unaligned": 366,
    },
}


def _norm(node: object) -> object:
    """``node`` with what is at rest taken out and lists of filters in one order."""
    if isinstance(node, dict):
        return {
            key: (
                sorted(map(json.dumps, map(_norm, value)))
                if key in ("type_filters", "properties", "filters")
                and isinstance(value, list)
                else _norm(value)
            )
            for key, value in sorted(node.items())
            if not (
                value is None
                or value is False
                or (value in ([], {}, "") and value != 0)
                or key in _QUIET
            )
        }
    if isinstance(node, int) and not isinstance(node, bool) and node >= 2**31:
        return "chosen"  # a number counted over the card's chosen players
    return [_norm(held) for held in node] if isinstance(node, list) else node


def _said(place) -> dict:
    trig = place.trig or {}
    return _norm(
        {"t": trig.get("condition"), "o": trig.get("optional"), "h": place.head}
    )


def _records(letters: str) -> list[dict]:
    """Each phase record of the snapshot whose name begins with one of ``letters``;
    anything else beside a letter goes with the last part."""
    seen: set[str] = set()
    out = []
    for card in snapshot_records():
        for face in dict.fromkeys((card["name"], *card["name"].split(" // "))):
            try:
                records = test_phase_records(face)
            except KeyError:
                continue
            for record in records:
                first = record.get("name", "")[:1].upper()
                part = first if first.isalpha() and first.isascii() else "Z"
                key = json.dumps(record, sort_keys=True)
                if first != "_" and part in letters and key not in seen:
                    seen.add(key)
                    out.append(record)
    return out


def _groups(chain: list[dict]) -> list[list[int]]:
    """The bodies of ``chain``, one list a sentence."""
    out: list[list[int]] = []
    for i, body in enumerate(chain):
        if i == 0 or body.get("sub_link") == "SequentialSibling":
            out.append([i])
        else:
            out[-1].append(i)
    return out


def _is_tail(words: str) -> bool:
    return words.lower().startswith(
        ("activate ", "this ability triggers only", "activate only")
    )


def _parked_record(record: dict, at: int, group: list[int], words: str) -> dict:
    """``record`` with the sentence of the ``group`` of bodies at place ``at`` parked."""
    new = pickle.loads(pickle.dumps(record, -1))
    place = list(places(new))[at]
    chain = list(links(place.head))
    first = chain[group[0]]
    rest = chain[group[-1] + 1] if group[-1] + 1 < len(chain) else None
    for key in ("duration", "condition", "multi_target", "player_scope"):
        if key in first:
            first[key] = None
    for key in ("declares_chosen_group", "else_ability"):
        if key in first:
            first[key] = None
    if "optional" in first:
        first["optional"] = False
    first["effect"] = {"type": "Unimplemented", "name": "x", "description": words}
    first["sub_ability"] = rest
    if group[0] == 0 and place.trig is not None:
        if words.lower().startswith("if "):
            place.trig["condition"] = None
        if place.trig.get("optional"):
            place.trig["optional"] = False
    return new


def _tally(records: list[dict]) -> Counter[str]:
    stat: Counter[str] = Counter()
    for record in records:
        for at, place in enumerate(places(record)):
            chain = list(links(place.head))
            if place.behind or not place.words or any(map(parked, chain)):
                continue
            sentences = doc.sentences(place.words)
            said = [s for s in sentences if not _is_tail(place.words[slice(*s)])]
            groups = _groups(chain)
            if len(groups) != len(said) or said != sentences[: len(said)]:
                stat["unaligned"] += 1
                continue
            for n, (group, span) in enumerate(zip(groups, said, strict=True)):
                start = assembly._start(place, span) if n == 0 else span[0]
                if start is None:
                    continue
                words = place.words[start : span[1]]
                if doc.standing_at(words, place.words) is None:
                    stat["twice"] += 1
                    continue
                new = _parked_record(record, at, group, words)
                if not oracle.type_parked_sentences(new):
                    stat["refused"] += 1
                    continue
                same = _said(list(places(new))[at]) == _said(place)
                stat["same" if same else "differs"] += 1
    return stat


@pytest.mark.parametrize("letters", list(TALLIES))
def test_what_phase_types_is_written_back_as_often_as_before(letters):
    assert dict(_tally(_records(letters))) == TALLIES[letters]


# ── Ten sentences no card of the snapshot puts to the test ───────────────────

DRAWN = {"mode": "Drawn", "execute": {}}


def _parked(words: str) -> dict:
    return {
        "kind": "Spell",
        "effect": {"type": "Unimplemented", "name": "x", "description": words},
        "sub_ability": None,
        "description": None,
        "condition": None,
    }


def _spell(words: str) -> dict:
    return {"abilities": [{**_parked(words), "description": words}]}


def _attacks(words: str) -> dict:
    trig = {
        "mode": "Attacks",
        "execute": _parked(words),
        "valid_card": SELF,
        "description": f"Whenever ~ attacks, {words}",
        "constraint": None,
        "condition": None,
        "optional": False,
    }
    return {"triggers": [trig]}


def _dies_beside(words: str) -> dict:
    """A trigger on another creature's death, whose ``words`` ask of the card."""
    other = {"type": "Typed", "type_filters": ["Creature"], "controller": "You"}
    trig = {
        **_attacks(words)["triggers"][0],
        "mode": "ChangesZone",
        "origin": "Battlefield",
        "destination": "Graveyard",
        "valid_card": {**other, "properties": [{"type": "Another"}]},
        "description": f"Whenever another creature you control dies, {words}",
    }
    return {"triggers": [trig]}


def _read(record: dict) -> dict | None:
    made = read_own_words(record)
    return None if made is record else made


@pytest.mark.parametrize(
    "record",
    [
        _attacks("if an opponent cast two or more spells this turn, draw a card."),
        _spell(
            "Destroy target creature. If it had a +1/+1 counter on it, draw a card."
        ),
        _spell("Put a +1/+1 counter on two target creatures."),
        _spell("Put a +1/+1 counter on each of target creature."),
        _spell("Return target creature card to your hand."),
        _spell("Exile target creature card."),
        _dies_beside("if ~ had a +1/+1 counter on it, draw a card."),
        _spell("Target player draws a card. Loses 2 life."),
        _attacks(
            "if you control an artifact and you have 10 or more life or you control a"
            " Goblin, draw a card."
        ),
    ],
    ids=[
        "one opponent's two spells",
        "had of a destroyed creature",
        "two targets without each of",
        "each of one target",
        "a card with no zone",
        "a card exiled from no zone",
        "had of another than the one that died",
        "who acts over the full stop",
        "and beside or",
    ],
)
def test_a_sentence_no_rule_can_hold_stays_parked(record):
    assert _read(record) is None


def test_untapped_is_not_tapped():
    trig = _read(_attacks("if it's untapped, draw a card."))["triggers"][0]
    untapped = {"type": "Not", "condition": {"type": "SourceIsTapped"}}
    assert trig["condition"] == untapped


def test_a_neighbour_typed_as_another_instruction_than_its_words_is_not_read_over():
    """Phase's own "draw" stands where the words say "scry": nothing is written."""
    words = "Scry 2, then draw a card."
    second = _parked("draw a card")
    head = {**_spell(words)["abilities"][0], "sub_ability": second}
    head["effect"] = {"type": "Draw"}
    record = {"abilities": [head]}
    assert _read(record) is None
    head["effect"] = {"type": "Scry"}
    assert _read(record) is not None


@pytest.mark.parametrize(
    ("limit", "held"),
    [
        ({"type": "OnlyDuringYourTurn"}, None),
        (None, {"type": "DuringPlayersTurn", "player": {"type": "Controller"}}),
    ],
    ids=["as its limit", "as its condition"],
)
def test_a_turn_an_event_holds_already_is_not_laid_on_it_again(limit, held):
    words = "Whenever you draw a card during your turn, draw a card."
    trig = {**DRAWN, "description": words, "constraint": limit, "condition": held}
    assert not oracle_trigger.type_whose_turn({"triggers": [trig]})


def test_a_trailing_if_is_laid_on_the_last_instruction():
    words = "Draw a card, then discard a card if you control an artifact."
    head = _read(_spell(words))["abilities"][0]
    assert head["condition"] is None
    assert head["sub_ability"]["condition"]["type"] == "QuantityCheck"
    assert head["sub_ability"]["effect"]["type"] == "Discard"


# invariant: the copy the tally parks in leaves the record it was made from as it was
def test_parking_leaves_the_record_as_it_stands():
    (record,) = test_phase_records("Lightning Strike")
    before = copy.deepcopy(record)
    _tally([record])
    assert record == before
