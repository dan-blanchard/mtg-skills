"""The signals index stores every concept arm as the live predicate answers it, on every
card of the committed snapshot (its idents: ``test_signals_index_live.py``)."""

import pytest

from mtg_utils import theme_presets

pytestmark = pytest.mark.usefixtures("signals_index_on")


def test_served_concept_arms_match_the_live_predicates(
    snapshot_records, snapshot_sidecar
):
    """Every registry concept arm, served from the sidecar and seeded the way
    production seeds it, answers exactly what the live predicate does — on
    every snapshot card."""
    bulk, _pairs = snapshot_sidecar
    assert theme_presets.seed_signal_key_index(bulk) is True

    concept_presets = [p for p in theme_presets.PRESETS.values() if p.concept]
    assert concept_presets
    held: dict[str, int] = {}
    for rec in snapshot_records:
        oid = rec.get("oracle_id")
        if not oid:
            continue
        assert oid in theme_presets._CONCEPT_INDEX, rec["name"]
        for preset in concept_presets:
            live = bool(preset.concept and preset.concept(rec))
            served = theme_presets._concept_holds(preset, rec)
            assert served == live, (preset.name, rec["name"])
            held[preset.name] = held.get(preset.name, 0) + live
    # Not vacuous: every arm holds for some snapshot card (its should_match).
    assert all(held.get(p.name) for p in concept_presets), held
