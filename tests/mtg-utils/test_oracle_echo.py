"""Our grammar reads the plain sentences phase reads too, and writes what phase writes
(``_card_ir/oracle``). Over v0.148.0's pool: 12,416 abilities read by both, 12,159 the
same (``tools/box/oracle_run.py --echo``); here two real cards or more an arm."""

import json

import pytest

from mtg_utils._card_ir.oracle import assembly
from mtg_utils._card_ir.oracle.walk import links, places
from mtg_utils.testkit import test_phase_records

#: Fields the words do not say: how a body is paid for and phase's own bookkeeping.
_ASIDE = {
    "kind",
    "description",
    "cost",
    "activation_restrictions",
    "target_prompt",
    "target_choice_timing",
    "sub_link",
}


def _said(node):
    if isinstance(node, dict):
        return {
            k: _said(v)
            for k, v in node.items()
            if k not in _ASIDE and v not in (None, False, [], {})
        }
    return [_said(v) for v in node] if isinstance(node, list) else node


def _both(name: str, starts: str) -> tuple[dict, dict]:
    for rec in test_phase_records(name):
        for place in places(rec):
            if starts in place.words and not place.behind:
                chain = list(links(place.head))
                ctx = assembly._context(place, chain, 0)
                reads = assembly._reads(place, ctx, (0, len(place.words)))
                assert reads, place.words
                made = assembly.chained(reads)
                assert made is not None
                return _said(made), _said(place.head)
    raise AssertionError(f"{name} prints no {starts!r}")


@pytest.mark.parametrize(
    ("name", "starts"),
    [
        ("Force Away", "Return target creature"),
        ("Nobody", "When ~ enters"),
        ("Llawan, Cephalid Empress", "When ~ enters"),
        ("Icy Prison", "When ~ enters"),
        ("Macabre Waltz", "Return up to two"),
        ("Kozilek's Return", "~ deals 2 damage"),
        ("Impact Tremors", "Whenever a creature"),
        ("Lightning Strike", "~ deals 3 damage"),
        ("Hero's Demise", "Destroy target"),
        ("Splinter, Aging Champion", "When ~ enters"),
        ("Mask of Memory", "Whenever equipped"),
        ("Take Out the Trash", "~ deals 3 damage"),
        ("Korvold, Fae-Cursed King", "Whenever you sacrifice"),
        ("Hunter's Talent", "At the beginning of your end step"),
        ("Nadier's Nightblade", "Whenever a token"),
        ("Sheltered Valley", "At the beginning of your upkeep"),
        ("Psemilla, Meletian Poet", "At the beginning of each combat"),
        ("Rowan's Talent", "Up to one target creature"),
        ("Nyx Weaver", "At the beginning of your upkeep"),
        ("Kolaghan, the Storm's Fury", "Whenever a Dragon"),
        ("Prairie Dog", "At the beginning of your end step"),
        ("Jet, Freedom Fighter", "When ~ dies"),
        ("Avenger of Zendikar", "Whenever a land"),
        ("Impaler Shrike", "Whenever ~ deals"),
        ("Motion Sickness", "When ~ enters"),
        ("Lead Astray", "Tap up to two"),
        ("Plan the Heist", "Surveil 3"),
        ("Ophiomancer", "At the beginning of each upkeep"),
        ("Emeria Angel", "Whenever a land"),
        ("Ancestral Recall", "Target player draws"),
        ("Bloodline Recollector // Ancestral Craving", "Target player draws"),
        ("Archive Trap", "Target opponent mills"),
        ("Bump in the Night", "Target opponent loses"),
        ("Aang's Iceberg", "When ~ enters"),
        ("Banisher Priest", "When ~ enters"),
    ],
)
def test_a_plain_sentence_is_written_as_phase_writes_it(name, starts):
    ours, phases = _both(name, starts)
    assert json.dumps(ours, sort_keys=True) == json.dumps(phases, sort_keys=True)
