"""The creature-body inputs file (ADR-0070's amendment "the body presence of a
creature card"; the design ``drafts/design-body-slices.md`` sections 1 and 2):
``data/body_presence.json`` is the output of
``~/mtg/tuner-work/cause-graph/impact/body-slice-1/body_inputs.py`` over the
three body measurements' own files, copied unchanged (its digest pinned), and
the rents it holds satisfy the rent identity on every cell: an average body of a
kind, out at the end of own turn t and staying as its kind stays, collects
exactly its kind's measured rate at t."""

from __future__ import annotations

import hashlib
from importlib.resources import files

from mtg_utils._analysis.links.impact import body_presence_input

_KINDS = (
    "neither small",
    "neither medium",
    "neither large",
    "flying small",
    "flying medium",
    "flying large",
    "reach",
)
_SIDES = ("yours", "theirs")
_RATED = range(1, 13)


def test_the_data_file_is_the_scripts_byte_for_byte():
    raw = files("mtg_utils").joinpath("data/body_presence.json").read_bytes()
    assert hashlib.sha256(raw).hexdigest() == (
        "614474207ac6e51b05ce94028ce4cff9f750c0bf0108d7f6264ed1c59e20667a"
    )


def test_the_input_says_what_it_is():
    meta = body_presence_input()["meta"]
    assert meta["boards"] == {
        "limited": "measured",
        "brawl": "carried",
        "commander": "carried",
    }
    assert meta["label"] == "association, deck and pilot held"
    assert "GROSS" in meta["gross"]
    assert meta["unit"].startswith("points")
    assert meta["turns"] == {"rated": [1, 12], "last": 20}
    assert list(meta["bands"]) == ["small", "medium", "large"]
    assert meta["kinds"] == list(_KINDS)
    # every source named with its digest
    assert all(len(s["sha256"]) == 64 for s in meta["sources"])
    assert len(meta["sets"]) == 24


def test_every_cell_has_a_rate_a_status_and_a_rent():
    data = body_presence_input()
    statuses = set(data["meta"]["statuses"])
    for side in _SIDES:
        for kind in _KINDS:
            for t in _RATED:
                cell = data["kinds"][side][kind][str(t)]
                assert cell["status"] in statuses
                assert isinstance(cell["r"], float)
                assert isinstance(data["rent"][side][kind][str(t)], float)
                # a stated cell holds the cautious end: never larger in
                # magnitude than route B
                if cell["status"] == "stated":
                    assert abs(cell["r"]) <= abs(cell["r_B"])

