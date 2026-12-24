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


@pytest.fixture(scope="module")
def live_run(snapshot_records):
    """Each card's name and idents by a fresh ``extract_signals``, with the membership floor
    and without it, read BEFORE the sidecar is built: a build that changes a record or
    fills a memo then can't change what it is compared with."""
    cards = {rec["oracle_id"]: rec for rec in reversed(snapshot_records)}
    return {
        oid: (
            rec["name"],
            _idents(extract_signals(rec)),
            _idents(extract_signals(rec, include_membership=False)),
        )
        for oid, rec in cards.items()
    }


def test_every_stored_ident_set_equals_the_live_run(
    live_run, snapshot_records, snapshot_sidecar
):
    """Each card's stored idents equal the live run's on the same card, with the membership
    floor and without it, and the one-pass pair the build read them from equals both runs
    in their order. On some card the floor adds idents, so the two sets are not the same
    map."""
    bulk, pairs = snapshot_sidecar
    served = signals_index.load_signals_sidecar(bulk, records=snapshot_records)
    assert served is not None
    index = signals_index.load_signals_index(bulk, records=snapshot_records)
    assert index == served.index
    assert served.index.keys() == served.no_membership.keys() == live_run.keys()
    for oid, (name, live, live_bare) in live_run.items():
        assert served.index[oid] == tuple(sorted(live)), name
        assert served.no_membership[oid] == tuple(sorted(live_bare)), name
        assert _idents(pairs[oid].with_membership) == live, name
        assert _idents(pairs[oid].without_membership) == live_bare, name
    assert served.no_membership != served.index
