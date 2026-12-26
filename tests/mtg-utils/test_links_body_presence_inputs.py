"""The creature-body inputs file (ADR-0070's amendment "the body presence of a
creature card"; the design ``drafts/design-body-slices.md`` sections 1 and 2):
``data/body_presence.json`` is the output of
``~/mtg/tuner-work/cause-graph/impact/body-slice-2/body_inputs.py`` over the
three body measurements' own files, copied unchanged (its digest pinned), and
the rents it holds satisfy the rent identity on every cell: an average body of a
kind, out at the end of own turn t and staying as its kind stays, collects
exactly its kind's measured rate at t."""

from __future__ import annotations

import hashlib
import json
import pathlib
from importlib.resources import files

import pytest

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
        "d4227fbc96804bc6753611e2838b2a69673805f57a7e3ba1464fe1da9b0a0baa"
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


@pytest.mark.parametrize("side", _SIDES)
def test_a_keyword_cell_is_labelled_by_its_band(side):
    """Body slice 2 (the coordinator's G182 and, fix round 1, G186): a keyword
    cell carries its turn band's label; under "no rate offered" every turn of
    the band reads the band's cautious end (the owner's decision 2, the figure
    he was shown), one value, status stated; under a held label the turn's own
    route B."""
    for keyword, cells in body_presence_input()["keywords"][side].items():
        for t in _RATED:
            cell = cells["turns"][str(t)]
            band = [cells["turns"][str(u)] for u in _band_of(t)]
            assert len({c["label"] for c in band}) == 1, (keyword, t)
            if cell["status"] == "not identified":
                assert cell["r"] == 0
            elif cell["label"] == "no rate offered":
                assert cell["status"] == "stated"
                assert {c["r"] for c in band} == {cell["r"]}, (keyword, t)
            else:
                assert cell["r"] == cell["r_B"], (keyword, t)


def test_the_band_cautious_end_is_the_figure_the_owner_was_shown():
    """The design's example of the owner's decision 2: first strike yours
    4-6, route B +2.659, A +1.927, A' +1.752: the cautious end +1.752 on each
    of turns 4, 5 and 6; and turns 2 and 3 no longer above the band's route B
    (+2.127): the band's +1.477."""
    cells = body_presence_input()["keywords"]["yours"]["first_strike_only"]["turns"]
    for t in (4, 5, 6):
        assert cells[str(t)]["r"] == pytest.approx(1.752, abs=5e-4)
    for t in (1, 2, 3):
        assert cells[str(t)]["r"] == pytest.approx(1.477, abs=5e-4)


def _band_of(turn: int) -> range:
    start = 1 + 3 * ((turn - 1) // 3)
    return range(start, start + 3)


# ── The identity (design section 1): r_k(t) = sum over u >= t of rho_k(u) s_k(u|t)


def _collected(side: str, kind: str, t: int) -> float:
    """What an average body of ``kind`` out at the end of own turn ``t``
    collects through the rents over its kind's stay ``s(u | t)``, u = t..20,
    the rent past the last rated turn held flat at that turn's (stated); a
    null ``s`` (too few games reach u) adds nothing (stated)."""
    data = body_presence_input()
    last = data["meta"]["turns"]["rated"][-1]
    rho = data["rent"][side][kind]
    stay = data["stay"][side][kind][str(t)]
    return sum(
        rho[str(min(t + i, last))] * s for i, s in enumerate(stay) if s is not None
    )


@pytest.mark.parametrize("side", _SIDES)
@pytest.mark.parametrize("kind", _KINDS)
def test_an_average_body_collects_its_kinds_rate(side, kind):
    """The tolerance is 1e-9 points: the solve is exact algebra on the file's
    own numbers, so only the rounding of a sum of at most twenty terms of
    magnitude under 40 points stays (about 1e-14); a rent off by its last
    printed digit, or one solved with another stay, misses it by far more."""
    data = body_presence_input()
    for t in _RATED:
        r = data["kinds"][side][kind][str(t)]["r"]
        assert _collected(side, kind, t) == pytest.approx(r, abs=1e-9), t
        assert abs(data["identity"][side][kind][str(t)]) < 1e-9


def test_the_identity_fails_for_a_rent_solved_as_if_the_body_stayed():
    """The check is not vacuous: rents read at the first report's stated stay
    s = 1 (rho(t) = r(t) - r(t+1)) do not reproduce the rate under the
    measured stay."""
    data = body_presence_input()
    side, kind = "yours", "neither small"
    r = {t: data["kinds"][side][kind][str(t)]["r"] for t in _RATED}
    naive = {t: r[t] - r[t + 1] for t in range(1, 12)} | {12: r[12]}
    stay = data["stay"][side][kind]["6"]
    collected = sum(naive[min(6 + i, 12)] * s for i, s in enumerate(stay) if s)
    assert abs(collected - r[6]) > 1


# ── The file's copy and pooling against the runs' outputs ──────────────────────
#
# The identity is true by construction (the solve on the file's own r and s): it
# cannot catch a wrong r or s. These two tests check the FILE'S COPY AND POOLING of
# one rate cell and one stay cell against the runs' own outputs
# (``tests/fixtures/body_presence_cells.json``, written by
# ``impact/body-slice-1/extract_cells.py``, its sources named with their sha256): the
# kind's model L route-B coefficient in the two rows of the turn, pooled by route A's
# states, and the stay as J / N from the stay run's own table. A regression check:
# they check neither the runs themselves (the stay table comes from the same run as
# the stay the file copies; the column is the builder's own rule, report2.py's
# ``kindpos``) nor any rent; the independent check of those is the review's
# re-derivation from the runs' aggregates.

_CELLS = (
    pathlib.Path(__file__).resolve().parents[1]
    / "fixtures"
    / "body_presence_cells.json"
)


def test_one_rate_cell_re_derives_from_the_runs_coefficients():
    cells = json.loads(_CELLS.read_text(encoding="utf-8"))["rate"]
    rows = cells["rows"]
    pooled = sum(r["beta_fe"] * r["states_A"] for r in rows) / sum(
        r["states_A"] for r in rows
    )
    cell = body_presence_input()["kinds"][cells["side"]][cells["kind"]][
        str(cells["turn"])
    ]
    # the file's unit is points: the run's fractions times 100
    assert cell["r"] == pytest.approx(100 * pooled, abs=1e-9)
    assert cell["status"] == "held"


def test_one_stay_cell_re_derives_from_the_runs_counts():
    cells = json.loads(_CELLS.read_text(encoding="utf-8"))["stay"]
    stay = body_presence_input()["stay"][cells["side"]][cells["kind"]][str(cells["t"])]
    t = cells["t"]
    for row in cells["cells"]:
        # stay-inputs.json prints s to six places
        assert stay[row["u"] - t] == pytest.approx(row["J"] / row["N"], abs=5e-7)
