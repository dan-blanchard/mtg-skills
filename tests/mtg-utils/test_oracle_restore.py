"""Our parser against phase's own parse (``_card_ir/oracle``): every sentence phase
types on the snapshot's cards is parked on the record as it stands, our parser writes it
back, and the two are compared. What came of each card's sentences is pinned, a line a
record, in ``tests/fixtures/oracle_restore.tsv``: a rule that comes to read more, less or
otherwise than it did moves a line there. A card new to the snapshot has no line, and
fails only where our parser writes one of its sentences otherwise than phase does: read
it. The file is written again, with what moved printed, by
``uv run python ../tests/mtg-utils/test_oracle_restore.py``."""

import copy
import json
import pickle
from pathlib import Path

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
#: The cards by the first letter of the name, in parts that run side by side.
PARTS = ("ABC", "DEFGHI", "JKLMNOPQR", "STUVWXYZ")
#: What came of a sentence, a letter each, in the order of the record.
SAME, DIFFERS, REFUSED, TWICE, UNALIGNED = "s", "d", "r", "t", "u"
PINNED = Path(__file__).parents[1] / "fixtures" / "oracle_restore.tsv"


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
    held = {"t": "condition", "o": "optional", "u": "unless_pay"}
    of_the_trigger = {name: trig.get(field) for name, field in held.items()}
    return _norm({**of_the_trigger, "h": place.head})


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
        instead = (body.get("condition") or {}).get("type") == "ConditionInstead"
        if i == 0 or instead or body.get("sub_link") == "SequentialSibling":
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
    for key in ("declares_chosen_group", "else_ability", "unless_pay"):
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
        if place.trig.get("unless_pay"):
            place.trig["unless_pay"] = None
    return new


def _outcomes(record: dict) -> str:
    """A letter for each sentence phase types in ``record``."""
    out = []
    for at, place in enumerate(places(record)):
        chain = list(links(place.head))
        if place.behind or not place.words or any(map(parked, chain)):
            continue
        sentences = doc.sentences(place.words)
        said = [s for s in sentences if not _is_tail(place.words[slice(*s)])]
        groups = _groups(chain)
        if len(groups) != len(said) or said != sentences[: len(said)]:
            out.append(UNALIGNED)
            continue
        for n, (group, span) in enumerate(zip(groups, said, strict=True)):
            start = assembly._start(place, span) if n == 0 else span[0]
            if start is None:
                continue
            words = place.words[start : span[1]]
            if doc.standing_at(words, place.words) is None:
                out.append(TWICE)
                continue
            new = _parked_record(record, at, group, words)
            read = oracle.type_parked_sentences(new)
            made = list(places(new))[at]
            if not read or any(map(parked, links(made.head))):  # another of its lines
                out.append(REFUSED)
                continue
            same = _said(made) == _said(place)
            out.append(SAME if same else DIFFERS)
    return "".join(out)


def _now(letters: str) -> dict[str, str]:
    """The outcomes of each record of a part, by its name (a second record of one name
    counts on: ``Name#2``)."""
    out: dict[str, str] = {}
    for record in _records(letters):
        name, n = record["name"], 1
        while (key := name if n == 1 else f"{name}#{n}") in out:
            n += 1
        out[key] = _outcomes(record)
    return out


def _pinned() -> dict[str, str]:
    lines = PINNED.read_text(encoding="utf-8").splitlines()
    return dict(line.split("\t") for line in lines)


def _moved(now: dict[str, str], pinned: dict[str, str]) -> list[str]:
    return [
        f"{key}: {pinned.get(key, 'no line')} -> {came}"
        for key, came in now.items()
        if (came != pinned[key] if key in pinned else DIFFERS in came)
    ]


@pytest.mark.parametrize("letters", PARTS)
def test_what_phase_types_is_written_back_as_before(letters):
    now, pinned = _now(letters), _pinned()
    assert sum(map(len, now.values())) > 1000
    assert len(now.keys() & pinned.keys()) > 500
    assert _moved(now, pinned) == []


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


# invariant: the copy a sentence is parked in leaves its record as it was
def test_parking_leaves_the_record_as_it_stands():
    (record,) = test_phase_records("Lightning Strike")
    before = copy.deepcopy(record)
    assert _outcomes(record) == SAME
    assert record == before


if __name__ == "__main__":
    every = {key: came for part in PARTS for key, came in _now(part).items() if came}
    before = _pinned() if PINNED.exists() else {}
    print(*_moved(every, before)[:200], sep="\n")
    text = "".join(f"{key}\t{came}\n" for key, came in sorted(every.items()))
    PINNED.write_text(text, encoding="utf-8")
    print(f"{len(every)} records, {sum(map(len, every.values()))} sentences")
