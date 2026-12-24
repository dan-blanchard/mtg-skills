"""The correctness bar of the signals index (task #90): a pure CACHE of the live run, never
a divergent second system, on every card of the committed snapshot (no bulk / phase /
network needed in CI). The stored concept arms have a file of their own,
``test_signals_index_arms.py``: CI spreads the tests by file, and each of these takes over
a minute there."""

import pytest

from mtg_utils._analysis import signals_index
from mtg_utils._analysis.signals import extract_signals

pytestmark = pytest.mark.usefixtures("signals_index_on")


def _idents(sigs):
    return [f"{s.key}|{s.scope}|{s.subject}" for s in sigs]


def test_every_stored_ident_set_equals_the_live_run(snapshot_sidecar):
    """Each card's stored idents equal a fresh ``extract_signals`` on the same card, with
    the membership floor and without it, and the one-pass pair the build read them from
    equals both runs in their order. On some card the floor adds idents, so the two sets
    are not the same map."""
    records, bulk, pairs = snapshot_sidecar
    served = signals_index.load_signals_sidecar(bulk, records=records)
    assert served is not None
    assert signals_index.load_signals_index(bulk, records=records) == served.index
    cards = {rec["oracle_id"]: rec for rec in reversed(records) if rec.get("oracle_id")}
    assert served.index.keys() == served.no_membership.keys() == cards.keys()
    for oid, rec in cards.items():
        live = _idents(extract_signals(rec))
        live_bare = _idents(extract_signals(rec, include_membership=False))
        assert served.index[oid] == tuple(sorted(live)), rec["name"]
        assert served.no_membership[oid] == tuple(sorted(live_bare)), rec["name"]
        assert _idents(pairs[oid].with_membership) == live, rec["name"]
        assert _idents(pairs[oid].without_membership) == live_bare, rec["name"]
    assert served.no_membership != served.index
