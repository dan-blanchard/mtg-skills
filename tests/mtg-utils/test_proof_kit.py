"""The proof kit and the scoring runs (ADR-0072): the pure logic, on small synthetic dumps
in tmp dirs. Nothing here reads card data or a real cache: the workers that read the
card pool are replaced by fake scripts, and every "real" cache is a tmp HOME's.

Card names are fictional (synthetic records test machinery only, ADR-0056).
"""

from __future__ import annotations

import dataclasses
import gzip
import importlib.util
import io
import json
import os
import shutil
import signal
import subprocess
import sys
import textwrap
import threading
import time
import types
from contextlib import redirect_stdout
from pathlib import Path

import pytest

from mtg_utils._proof_kit import adopt as kit_adopt
from mtg_utils._proof_kit import cache as kit_cache
from mtg_utils._proof_kit import cleanup as kit_cleanup
from mtg_utils._proof_kit import dump as kit_dump
from mtg_utils._proof_kit import lock as kit_lock
from mtg_utils._proof_kit import roots as kit_roots
from mtg_utils._proof_kit import score as kit_score
from mtg_utils._proof_kit.quick_verdict import quick_verdict, reading
from mtg_utils._proof_kit.verdict import verdict
from mtg_utils._proof_kit.workers import _kit_guard

REPO = Path(__file__).resolve().parents[2]


WORKER_SCRIPTS = (
    "poolall.py", "facts.py", "lanesall.py", "tablescan.py", "linkvals.py", "poolx.py",
    "needs.py", "needs_merge.py", "needs_quick.py", "coverage.py", "values.py",
)  # fmt: skip
FAIL_FAST = (
    'import sys\nsys.exit("FAIL-FAST: a test reached a worker without asking for the '
    'fake kit (fake_kit) or the real workers (real_workers)")\n'
)


@pytest.fixture(autouse=True)
def _isolated(tmp_path, monkeypatch):
    """Whatever HOME the developer runs under, no test reaches the real cache, a real
    worker or the real card data: HOME, every kit root, the cache and the lock folder
    point into ``tmp_path``, and the workers folder at fail-fast dummies (a test asks
    for ``fake_kit`` or ``real_workers`` to get workers)."""
    (tmp_path / "home").mkdir(exist_ok=True)
    monkeypatch.setenv("HOME", str(tmp_path / "home"))
    monkeypatch.setenv("MTG_SKILLS_CACHE_DIR", str(tmp_path / "no-cache"))
    monkeypatch.setenv(kit_roots.PROOF_KIT_ENV, str(tmp_path / "kit-root"))
    monkeypatch.setenv(kit_roots.PRECON_SCORE_ENV, str(tmp_path / "score-root"))
    monkeypatch.setenv(kit_lock.LOCK_DIR_ENV, str(tmp_path / "locks"))
    fail = tmp_path / "fail-fast-workers"
    fail.mkdir()
    for f in WORKER_SCRIPTS:
        (fail / f).write_text(FAIL_FAST)
    monkeypatch.setattr(kit_dump, "WORKERS", fail)


@pytest.fixture
def real_workers(monkeypatch):
    """The kit's own workers, for a test of their guard (under a tmp HOME)."""
    monkeypatch.setattr(kit_dump, "WORKERS", kit_dump.HERE / "workers")


def test_no_test_reaches_a_real_worker_unasked(tmp_path):
    source = _fake_source(tmp_path)
    log = tmp_path / "w.log"
    rc = kit_dump.run_worker(source, "poolall.py", [], log, tmp_path / "c")
    assert rc != 0
    assert "FAIL-FAST" in log.read_text()
    assert Path.home() == tmp_path / "home"


def _lock_is_held(path: Path) -> bool:
    """Whether some process holds ``path``'s lock, asked in a subprocess under its own
    short timeout: a lock that ignored its deadline FAILS the test, never hangs it."""
    code = textwrap.dedent(
        f"""
        from pathlib import Path
        from mtg_utils._proof_kit import lock
        try:
            with lock.held(Path({str(path)!r}), "probe", wait=0.2, poll=0.05,
                           say=lambda _m: None):
                print("FREE")
        except lock.LockTimeout:
            print("HELD")
        """
    )
    r = subprocess.run(
        [sys.executable, "-c", code],
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )
    assert r.stdout.strip() in ("FREE", "HELD"), r.stdout + r.stderr
    return r.stdout.strip() == "HELD"


def _within(seconds: float, fn):
    """``fn()`` in a daemon thread: its result, or its exception raised here; the test
    FAILS (never hangs) when it takes longer than ``seconds``."""
    box: dict = {}

    def go() -> None:
        try:
            box["value"] = fn()
        except BaseException as exc:  # noqa: BLE001 - handed back to the test
            box["error"] = exc

    t = threading.Thread(target=go, daemon=True)
    t.start()
    t.join(seconds)
    if t.is_alive():
        pytest.fail(f"still waiting after {seconds} s (a lock deadline ignored?)")
    if "error" in box:
        raise box["error"]
    return box.get("value")


BOARDS = ("limited", "brawl", "commander")
CARDS = ("Zyx Test Golem", "Quorble Fixture Mage", "Plinth of the Testing Grounds")


# ------------------------------------------------------------------ synthetic dumps


def _leave_link(name: str) -> dict:
    return {
        "card": repr(name),
        "route": repr("destroy"),
        "whose": repr("theirs"),
        "reach": repr("one"),
        "repeatable": "False",
        "narrowed": [],
        "amount": repr(1),
    }


def _row(theirs: float) -> dict:
    cells = {
        "theirs": theirs,
        "yours": 0.0,
        "bodies": 0.0,
        "removal_row": theirs > 0,
        "wipe_row": False,
        "mana": 0.0,
        "gained": 0.0,
        "events": theirs,
    }
    return {
        **{b: dict(cells) for b in BOARDS},
        "facts": {"removal": [], "mana": [], "draw": []},
        "legal": True,
        "card": {
            "type_line": "Sorcery",
            "mana_value": 2.0,
            "legal_in": ["commander"],
            "restricted_in": [],
        },
    }


def _need_key(label: str) -> str:
    parts = [
        ["supplies_deaths", "()", "[]"],
        None,
        None,
        None,
        ["death_impact", "()", "[]"],
    ]
    return json.dumps([parts, [], [], [], label])


def make_dump(
    d: Path,
    *,
    values: dict[str, float] | None = None,
    kithash: str = "K1",
    data: str = "D1",
    done: bool = True,
    srchash: str = "S1",
    tier_b: bool = True,
    family_values: dict[str, list] | None = None,
    with_values: bool = True,
    registry_facts: bool = True,
    boost_link: dict | None = None,
    values_errors: dict[str, list] | None = None,
) -> Path:
    """A finished full dump of the kit's shapes, three fictional cards."""
    d.mkdir(parents=True, exist_ok=True)
    values = values or {}
    vals = {n: values.get(n, 1.0 if i == 0 else 0.0) for i, n in enumerate(CARDS)}
    pool = {n: _row(v) for n, v in vals.items()}
    (d / "pool.json").write_text(json.dumps(pool, indent=0, sort_keys=True))
    facts = []
    for n in CARDS:
        leave = [[_leave_link(n), True, False, False]] if vals[n] else []
        facts.append(
            {
                "name": n,
                "legal": True,
                "leave": leave,
                "death": [_leave_link(n)] if vals[n] else [],
                "draw": [],
                "mana": [],
                "body": [],
                "waits": [],
                "labels": [bool(vals[n]), False, False, [], []],
                **(
                    {
                        "boost": [boost_link] if boost_link and vals[n] else [],
                        "protection": [],
                    }
                    if registry_facts
                    else {}
                ),
            }
        )
    with gzip.open(d / "facts.jsonl.gz", "wt") as fh:
        for r in facts:
            fh.write(json.dumps(r, sort_keys=True) + "\n")
    if with_values:
        with gzip.open(d / "values.jsonl.gz", "wt") as fh:
            for n in CARDS:
                rows = (family_values or {}).get(n, [])
                fh.write(
                    json.dumps(
                        {
                            "name": n,
                            "rows": rows,
                            "errors": (values_errors or {}).get(n, []),
                        },
                        sort_keys=True,
                    )
                    + "\n"
                )
    lanes = {
        n: {
            "signals": ["removal|theirs||high|destroy"] if vals[n] else [],
            "cc": [[], "None", [], False, False, "None"],
            "tuner": [False, "None"],
        }
        for n in CARDS
    }
    (d / "lanes.json").write_text(json.dumps(lanes, indent=0, sort_keys=True))
    for fn in ("needs.json.gz", "needs-brawl.json.gz"):
        key = _need_key("creatures that die")
        page = [n for n in CARDS if vals[n]]
        doc = {
            "commanders": {CARDS[2]: [key]},
            "needs": {
                key: {
                    "label": "creatures that die",
                    "page": page,
                    "values": {n: [True, None, None, None, vals[n]] for n in page},
                }
            },
            "computed": 1,
            "entries": len(page),
        }
        with gzip.open(d / fn, "wt") as fh:
            json.dump(doc, fh, sort_keys=True)
    (d / "scan.txt").write_text(
        f"# {d}/mtg_utils/__init__.py  cards 3 (Commander-legal 3)\n\n"
        "## DRAW: 1 rows; links {}; errors 0 []\n"
        "raw atoms (full vs empty) 0 on 0 cards; by field {}; unexplained 0\n"
        "L1    stated    0 recount(legal)    0 ok | bulk 0\n"
        "pairs with an atom neither full's nor empty's (both closures removed): {}\n"
        "\ndone 3s\n"
    )
    scan = {
        "DRAW": {
            "moves": {"L1": []},
            "applies": {},
            "move_detail": {},
            "alone_neither": {},
            "clos_neither": {},
            "pair_neither": {},
            "unexplained": [],
            "errors": [],
        }
    }
    (d / "scan.json").write_text(json.dumps(scan, indent=0))
    if tier_b:
        cells = dict.fromkeys(
            (
                "any",
                "theirs_dies",
                "yours_dies",
                "any_dies",
                "theirs_blinks",
                "yours_blinks",
                "any_blinks",
            ),
            0.0,
        )
        poolx = {n: {b: dict(cells) for b in BOARDS} for n in CARDS}
        (d / "poolx.json").write_text(json.dumps(poolx, indent=0, sort_keys=True))
        with gzip.open(d / "linkvals.jsonl.gz", "wt") as fh:
            for n in CARDS:
                fh.write(
                    json.dumps(
                        {
                            "name": n,
                            "removal": {"theirs": [], "yours": []},
                            "draw": [],
                            "mana": [],
                            "body": [],
                        },
                        sort_keys=True,
                    )
                    + "\n"
                )
    for name, val in (("KITHASH", kithash), ("DATA", data), ("SRCHASH", srchash)):
        (d / name).write_text(val + "\n")
    made = [
        f"{f} {kit_dump.sha256_file(d / f)}" for f in kit_dump.FILES if (d / f).exists()
    ]
    (d / "MADE").write_text("\n".join(made) + "\n")
    if done:
        (d / "DONE").write_text("today\n")
    return d


def run_verdict(a: Path, b: Path) -> list[str]:
    buf = io.StringIO()
    with redirect_stdout(buf):
        verdict(str(a), str(b))
    return buf.getvalue().splitlines()


# ------------------------------------------------------------------ the verdict


def test_verdict_nothing_moved(tmp_path):
    a, b = make_dump(tmp_path / "a"), make_dump(tmp_path / "b")
    out = run_verdict(a, b)
    assert out[-1] == "VERDICT: nothing the tuner reads moved (no scoring run needed)"


def test_verdict_a_moved_value_is_tuner_read(tmp_path):
    a = make_dump(tmp_path / "a")
    b = make_dump(tmp_path / "b", values={CARDS[0]: 2.0})
    out = run_verdict(a, b)
    assert out[-1].startswith("VERDICT: TUNER-READ VALUES MOVED (scoring run needed): ")
    assert "theirs on 1 cards" in out[-1]
    assert "events on 1 cards" in out[-1]
    assert "need pages (Commander board): 0 in order, 1 in values" in out[-1]


# ------------------------------------------------------------------ the family values (values.jsonl.gz)


def _fig(family: str, part: str, value: float, **kw) -> list:
    """One ROW of ``workers/values.py``: [board, family, part, unit, value, status, info,
    words]."""
    return [
        kw.get("board", "limited"),
        family,
        part,
        kw.get("unit", "mana"),
        value,
        kw.get("status", "measured"),
        kw.get("info", False),
        kw.get("words", ""),
    ]


def _word(family: str, word: str, board: str = "limited") -> list:
    return [board, family, "", "", None, "", False, word]


def _fv_line(out: list[str]) -> str:
    (line,) = (x for x in out if x.startswith("FAMILY VALUES"))
    return line


def test_family_values_nothing_moved_prints_none(tmp_path):
    rows = {CARDS[0]: [_fig("mana", "made", 1.0), _word("boosts", "no number yet")]}
    a = make_dump(tmp_path / "a", family_values=rows)
    b = make_dump(tmp_path / "b", family_values=rows)
    out = run_verdict(a, b)
    assert "FAMILY VALUES: cards differing 0; none;" in _fv_line(out)
    assert out[-1] == "VERDICT: nothing the tuner reads moved (no scoring run needed)"


@pytest.mark.parametrize(
    ("after", "counted"),
    [
        ([_fig("mana", "made", 2.0)], "moved 1"),
        ([_fig("mana", "made", 1.0), _fig("mana", "extra", 3.0)], "gained a figure 1"),
        ([], "lost a figure 1"),
        ([_fig("mana", "made", 1.0, status="stated")], "changed status 1"),
        ([_fig("mana", "made", 1.0, words="a word")], "changed word 1"),
    ],
)
def test_family_values_each_kind_of_move_is_counted_and_never_tuner_read(
    tmp_path, after, counted
):
    a = make_dump(tmp_path / "a", family_values={CARDS[0]: [_fig("mana", "made", 1.0)]})
    b = make_dump(tmp_path / "b", family_values={CARDS[0]: after})
    out = run_verdict(a, b)
    line = _fv_line(out)
    assert "cards differing 1; mana 1 cards" in line
    assert counted in line
    assert "printed, not counted again" in line
    # the VERDICT line's rule is unchanged: nothing here is a number the tuner reads
    assert out[-1] == "VERDICT: nothing the tuner reads moved (no scoring run needed)"


def test_family_values_a_changed_unsized_word_is_a_changed_word(tmp_path):
    a = make_dump(tmp_path / "a", family_values={CARDS[1]: [_word("boosts", "x")]})
    b = make_dump(tmp_path / "b", family_values={CARDS[1]: [_word("boosts", "y")]})
    assert "boosts 1 cards, 0 cells (changed word 1)" in _fv_line(run_verdict(a, b))


def test_family_values_a_dump_without_the_file_is_not_checked(tmp_path):
    a = make_dump(tmp_path / "a", with_values=False)
    b = make_dump(tmp_path / "b")
    out = run_verdict(a, b)
    assert "not in base" in _fv_line(out)
    assert _fv_line(out).endswith(": NOT CHECKED")
    assert "no difference" not in _fv_line(out)
    # the VERDICT line carries it too (and the dump pair's not_checked list)
    assert out[-1].startswith("VERDICT: nothing the tuner reads moved")
    assert "NOT CHECKED: family values" in out[-1]
    assert "not in base" in out[-1].split("NOT CHECKED")[-1]
    c = make_dump(tmp_path / "c", with_values=False)
    both = run_verdict(a, c)
    assert "NOT CHECKED" in _fv_line(both)
    assert "family values" in both[-1].split("NOT CHECKED")[-1]


def test_family_values_a_raising_readout_is_counted_not_invalid(tmp_path):
    a = make_dump(tmp_path / "a")
    b = make_dump(tmp_path / "b", values_errors={CARDS[2]: ["limited: ERR boom"]})
    out = run_verdict(a, b)
    assert "cards whose readout raised: base 0, head 1" in _fv_line(out)
    assert not out[-1].startswith("VERDICT: PROOF NOT VALID")


def test_family_values_different_card_lists_are_not_valid(tmp_path):
    a = make_dump(tmp_path / "a")
    b = make_dump(tmp_path / "b")
    with gzip.open(b / "values.jsonl.gz", "wt") as fh:
        fh.write(json.dumps({"name": "Other", "rows": [], "errors": []}) + "\n")
    assert "family values card lists differ" in run_verdict(a, b)[-1]


def test_a_boost_link_fact_is_printed_and_never_tuner_read(tmp_path):
    link = {"kind": "'counter'", "held": "True"}
    a = make_dump(tmp_path / "a", boost_link=link)
    b = make_dump(tmp_path / "b", boost_link={**link, "held": "False"})
    out = run_verdict(a, b)
    (facts,) = (x for x in out if x.startswith("LINK FACTS"))
    assert "boost 1" in facts
    assert out[-1] == "VERDICT: nothing the tuner reads moved (no scoring run needed)"


def test_cmp_facts_lists_a_moved_boost_field(tmp_path, capsys):
    from mtg_utils._proof_kit.cmp import cmp

    link = {"kind": "'counter'", "held": "True"}
    a = make_dump(tmp_path / "a", boost_link=link)
    b = make_dump(tmp_path / "b", boost_link={**link, "held": "False"})
    cmp("facts", str(a / "facts.jsonl.gz"), str(b / "facts.jsonl.gz"))
    out = capsys.readouterr().out
    assert "FIELD boost.held: 1 cards" in out
    old = make_dump(tmp_path / "c", registry_facts=False)
    cmp("facts", str(old / "facts.jsonl.gz"), str(b / "facts.jsonl.gz"))  # no KeyError


def test_a_registry_fact_one_side_lacks_is_not_compared_not_invalid(tmp_path):
    a = make_dump(tmp_path / "a", registry_facts=False)
    b = make_dump(tmp_path / "b", boost_link={"kind": "'counter'"})
    out = run_verdict(a, b)
    (facts,) = (x for x in out if x.startswith("LINK FACTS"))
    assert "not compared (held on one side only): boost, protection" in facts
    assert out[-1] == "VERDICT: nothing the tuner reads moved (no scoring run needed)"


def test_a_fact_row_with_a_key_nobody_knows_is_not_valid(tmp_path):
    a, b = make_dump(tmp_path / "a"), make_dump(tmp_path / "b")
    for d in (a, b):
        with gzip.open(d / "facts.jsonl.gz", "rt") as fh:
            rows = [json.loads(x) for x in fh]
        with gzip.open(d / "facts.jsonl.gz", "wt") as fh:
            for r in rows:
                fh.write(json.dumps({**r, "zzz": []}, sort_keys=True) + "\n")
    assert "facts: 6 rows" in run_verdict(a, b)[-1]


def test_the_values_worker_rows_and_a_family_added_to_the_registry(monkeypatch):
    """The worker's rows are the readout's, one per figure, and a family declared in the
    registry appears with no change to the worker (a fake one is added here)."""
    import importlib.util

    from mtg_utils import testkit
    from mtg_utils._analysis.links import families as fm
    from mtg_utils._analysis.links.impact import BOARDS as IM_BOARDS

    path = kit_dump.HERE / "workers" / "values.py"
    spec = importlib.util.spec_from_file_location("proof_kit_values_worker", path)
    assert spec is not None
    assert spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    card = testkit.test_card("Llanowar Elves")
    row = mod.card_row(card, IM_BOARDS)
    assert row["errors"] == []
    assert {r[0] for r in row["rows"]} == set(IM_BOARDS)
    mana = [r for r in row["rows"] if r[1] == "mana" and r[4] is not None]
    assert mana
    assert all(len(r) == 8 and type(r[4]) is float and r[5] for r in mana)
    assert json.loads(json.dumps(row, sort_keys=True)) == row
    # a family the registry gains: one figure and one word, rows with no kit change
    fake = fm.Family(
        "zzfake",
        label="fake family",
        built=lambda _card, _side: [types.SimpleNamespace(unit="")],
        counted=lambda _card, _side: [],
        read=lambda _c, _b, _d: (
            fm.Figure("only", 2.5, "fake units", "measured", ("INFO: shown only",)),
        ),
        units=("fake units",),
    )
    monkeypatch.setattr(fm, "FAMILIES", (*fm.FAMILIES, fake))
    got = mod.card_row(card, {"limited": IM_BOARDS["limited"]})
    fakes = [r for r in got["rows"] if r[1] == "fake family"]
    assert fakes == [
        ["limited", "fake family", "only", "fake units", 2.5, "measured", True,
         "INFO: shown only"]
    ]  # fmt: skip


def test_the_values_worker_writes_a_word_row_for_a_family_with_no_figure():
    import importlib.util

    from mtg_utils._analysis import value_readout as vr

    path = kit_dump.HERE / "workers" / "values.py"
    spec = importlib.util.spec_from_file_location("proof_kit_values_worker2", path)
    assert spec is not None
    assert spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    readout = vr.CardReadout(
        "X",
        "limited",
        (vr.FamilyReadout("boosts", (), ("w1", "w2")),),
        "c",
        (),
    )
    assert mod.figure_rows(readout) == [
        ["limited", "boosts", "", "", None, "", False, "w1"],
        ["limited", "boosts", "", "", None, "", False, "w2"],
    ]


@pytest.mark.parametrize(
    ("name", "family", "word"),
    [
        # Arni Slays the Troll (the review's first) is not in the snapshot either:
        # Ardent Electromancer shows the same one-shot-mana word beside a figure
        ("Ardent Electromancer", "mana", "unsized: one-shot mana a permanent adds"),
        # its plain way counts no sacrifice; the paid way's is ``yours: paid``
        ("Ice Out", "removal", "not counted: a permanent of yours given up"),
        # Restless Cottage (the review's third) is not in the snapshot and
        # build-card-snapshot needs the bulk and phase data: Abandoned Campground
        # shows the same "the land drop" word beside a mana figure
        ("Abandoned Campground", "mana", "the land drop"),
    ],
)
def test_the_values_worker_keeps_a_left_at_0_word_beside_a_figure(name, family, word):
    """The review's three cards: a family with a figure still writes its left-at-0
    words (``FamilyReadout.left``), so a link that comes or goes beside an unchanged
    figure shows in FAMILY VALUES."""
    import importlib.util

    from mtg_utils import testkit
    from mtg_utils._analysis import value_readout as vr
    from mtg_utils._analysis.links.impact import BOARDS as IM_BOARDS

    path = kit_dump.HERE / "workers" / "values.py"
    spec = importlib.util.spec_from_file_location("proof_kit_values_worker3", path)
    assert spec is not None
    assert spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    card = testkit.test_card(name)
    seen = 0
    for board in IM_BOARDS.values():
        ro = vr.card_readout(card, board)
        for fr in ro.families:
            hit = [w for w in fr.left if w.startswith(word)]
            if fr.family == family and hit and fr.figures:
                seen += 1
                rows = mod.figure_rows(ro)
                assert [board.name, family, "", "", None, "", False, hit[0]] in [
                    r for r in rows if r[1] == family
                ]
    assert seen, f"{name}: no board has a figure and the word {word!r} together"


def test_family_values_a_word_that_comes_or_goes_beside_a_figure_is_a_change(tmp_path):
    fig = _fig("mana", "made", 1.0)
    a = make_dump(tmp_path / "a", family_values={CARDS[0]: [fig, _word("mana", "x")]})
    b = make_dump(tmp_path / "b", family_values={CARDS[0]: [fig, _word("mana", "y")]})
    c = make_dump(tmp_path / "c", family_values={CARDS[0]: [fig]})
    assert "mana 1 cards, 0 cells (changed word 1)" in _fv_line(run_verdict(a, b))
    assert "mana 1 cards, 0 cells (changed word 1)" in _fv_line(run_verdict(a, c))


@pytest.mark.parametrize(
    ("change", "why"),
    [
        ({"done": False}, "b has no DONE (dump unfinished or failed)"),
        ({"kithash": "K2"}, "KITHASH differs or is missing (K1 vs K2)"),
        ({"data": "D2"}, "DATA differs or is missing (D1 vs D2)"),
    ],
)
def test_verdict_refuses_an_incomparable_pair(tmp_path, change, why):
    a, b = make_dump(tmp_path / "a"), make_dump(tmp_path / "b", **change)
    out = run_verdict(a, b)
    assert out[-1].startswith("VERDICT: PROOF NOT VALID: ")
    assert why in out[-1]


def test_verdict_a_quick_dump_is_said_first_and_last(tmp_path):
    a = make_dump(tmp_path / "a")
    b = make_dump(tmp_path / "b", kithash=kit_dump.QUICK_MARK + "K1", tier_b=False)
    out = run_verdict(a, b)
    assert out[0].startswith("=== QUICK DUMP (b)")
    assert out[-1] == out[0]
    assert "not in head (quick)" in "\n".join(out)


def test_verdict_a_dump_before_tier_b_is_not_checked(tmp_path):
    a = make_dump(tmp_path / "a", tier_b=False)
    b = make_dump(tmp_path / "b", tier_b=False)
    out = run_verdict(a, b)
    assert " || NOT CHECKED: the need-read numbers" in out[-1]


def test_quick_reading_takes_off_the_two_quick_marks_only():
    expect = ("q has no DONE (dump unfinished or failed)", "KITHASH differs")
    line = f"VERDICT: PROOF NOT VALID: {expect[0]}; {expect[1]} | also moved: lanes on 2 cards"
    assert reading(line, expect, "", "") == (
        "QUICK READING: tuner-read values moved: lanes on 2 cards"
    )
    line = f"VERDICT: PROOF NOT VALID: {expect[0]}; {expect[1]}"
    assert "nothing the tuner reads moved" in reading(line, expect, "", " || NC")
    line = f"VERDICT: PROOF NOT VALID: {expect[0]}; a table row not ok"
    assert reading(line, expect, "UNVERIFIED (x): ", "").startswith(
        "UNVERIFIED (x): QUICK READING: NOT VALID beyond the quick marks: a table row"
    )


def test_quick_verdict_refuses_another_baseline(tmp_path, capsys):
    base = make_dump(tmp_path / "base")
    other = make_dump(tmp_path / "other")
    q = make_dump(tmp_path / "q", done=False, tier_b=False)
    (q / "QUICK").write_text(f"baseline (patched from): {other}\n")
    assert quick_verdict(str(base), str(q)) == 2
    assert "REFUSED" in capsys.readouterr().out
    (q / "QUICK").unlink()
    assert quick_verdict(str(base), str(q)) == 2


def test_quick_verdict_reads_a_valid_quick_dump(tmp_path, capsys):
    base = make_dump(tmp_path / "base")
    q = make_dump(
        tmp_path / "q",
        done=False,
        tier_b=False,
        kithash=kit_dump.QUICK_MARK + "K1",
        values={CARDS[1]: 3.0},
    )
    (q / "QUICK").write_text(
        f"QUICK dump: NOT a full dump\nbaseline (patched from): {base.resolve()}\n"
        "clean-card sample (seed 1, 300 per format; ...):\n"
    )
    assert quick_verdict(str(base), str(q)) == 0
    out = capsys.readouterr().out.splitlines()
    readings = [ln for ln in out if "QUICK READING" in ln]
    assert len(readings) == 1
    assert readings[0].startswith("QUICK READING: tuner-read values moved: ")
    assert "theirs on 1 cards" in readings[0]


# ------------------------------------------------------------------ cache safety


def _real_home(tmp_path: Path, monkeypatch) -> Path:
    """A tmp HOME whose ``.cache/mtg-skills`` is the "real" cache, with a bulk."""
    home = tmp_path / "home"
    real = home / ".cache" / "mtg-skills"
    (real / "mtgjson").mkdir(parents=True)
    (real / "mtgjson" / "AllPrintings.json").write_text("{}")
    (real / "mtgjson" / "AllPricesToday.json").write_text("{}")
    (real / "phase" / "card-data").mkdir(parents=True)
    (real / "phase" / "card-data" / "card-data-v0.json").write_text("{}")
    (real / "phase" / "known-tokens").mkdir(parents=True)
    (real / "phase" / "known-tokens" / "known-tokens-v0.toml").write_text("")
    (real / "card-ir").mkdir(parents=True)
    (real / "card-ir" / "card-ir-crosswalk.json").write_text("{}")
    monkeypatch.setenv("HOME", str(home))
    return real


def test_cache_refusal_reasons(tmp_path, monkeypatch):
    real = _real_home(tmp_path, monkeypatch)
    assert "not set" in _kit_guard.refusal(None)
    assert "real cache" in _kit_guard.refusal(str(real))
    assert "real cache" in _kit_guard.refusal(str(real / "phase"))
    assert "real cache" in _kit_guard.refusal(str(tmp_path / "home"))
    private = tmp_path / "private"
    private.mkdir()
    assert _kit_guard.MARKER in _kit_guard.refusal(str(private))  # no marker
    (private / _kit_guard.MARKER).write_text("")
    assert "missing" in _kit_guard.refusal(str(private))  # the loader would fall back
    (private / "mtgjson").mkdir()
    (private / "mtgjson" / "AllPrintings.json").write_text("{}")
    assert "no other link" in _kit_guard.refusal(str(private))
    kit_cache.prepare(tmp_path / "linked")
    assert _kit_guard.refusal(str(tmp_path / "linked")) is None
    sym = tmp_path / "sym" / "mtgjson"
    sym.mkdir(parents=True)
    (sym / "AllPrintings.json").symlink_to(real / "mtgjson" / "AllPrintings.json")
    kit_cache.mark(tmp_path / "sym")  # a link to the real file is the kit's own link
    assert _kit_guard.refusal(str(tmp_path / "sym")) is None


# Every folder of a cache the kit links card data into, and the cache itself: a LITERAL
# list, so a folder dropped from the guard's list fails a test instead of dropping it
CARD_DATA_FOLDERS = (
    "", "mtgjson", "phase", "phase/card-data", "phase/known-tokens", "card-ir",
)  # fmt: skip


def test_the_guard_and_the_links_cover_every_card_data_folder():
    literal = set(CARD_DATA_FOLDERS) - {""}
    assert literal <= set(_kit_guard.FOLDERS)
    linked = {folder for folder, _pattern in kit_cache.LINKED}
    parents = {Path(f).parent.as_posix() for f in linked} - {"."}
    assert linked | parents == literal
    assert linked | parents <= set(_kit_guard.FOLDERS)
    assert kit_cache.LINKED is _kit_guard.LINKED


@pytest.mark.parametrize("folder", CARD_DATA_FOLDERS)
def test_a_symlinked_folder_is_refused(tmp_path, monkeypatch, folder):
    """The review's H1: a private cache whose folder is a link to the real one. The
    refusal names that folder (not a link found while listing its parent)."""
    real = _real_home(tmp_path, monkeypatch)
    cache = tmp_path / "cache"
    kit_cache.prepare(cache)
    assert _kit_guard.refusal(str(cache)) is None
    if folder:
        shutil.rmtree(cache / folder)
        (cache / folder).symlink_to(real / folder)
        named = f"the cache's {folder}/ {cache / folder} is a symbolic link"
    else:  # the cache directory itself a link (here to another private cache)
        cache.rename(tmp_path / "elsewhere")
        cache.symlink_to(tmp_path / "elsewhere")
        named = f"the cache {cache} is a symbolic link"
    assert named in _kit_guard.refusal(str(cache))
    with pytest.raises(kit_cache.CacheError, match="symbolic link"):
        kit_cache.prepare(cache)


def test_a_cache_lying_in_the_real_cache_is_refused(tmp_path, monkeypatch):
    """A cache reached through a linked PARENT (not itself a link) is refused by its
    resolved path, as the guard-demo's HOME case."""
    real = _real_home(tmp_path, monkeypatch)
    (tmp_path / "via").symlink_to(real.parent)  # .../home/.cache
    assert "real cache" in _kit_guard.refusal(str(tmp_path / "via" / "mtg-skills"))
    assert "real cache" in _kit_guard.refusal(
        str(tmp_path / "via" / "mtg-skills" / "phase")
    )


def test_the_real_cache_is_found_from_the_password_database(tmp_path, monkeypatch):
    """The review's M2: with HOME changed, the account's real cache is still found."""
    real = _real_home(tmp_path, monkeypatch)
    monkeypatch.setenv("HOME", str(tmp_path / "another-home"))
    account = types.SimpleNamespace(pw_dir=str(tmp_path / "home"))
    monkeypatch.setattr(_kit_guard.pwd, "getpwuid", lambda _uid: account)
    assert _kit_guard.account_cache_root() == real
    assert "real cache" in _kit_guard.refusal(str(real))
    assert "real cache" in _kit_guard.refusal(str(real / "mtgjson"))
    with pytest.raises(kit_cache.CacheError, match="real cache"):
        kit_cache.prepare(real)


def test_the_real_cache_is_found_by_device_and_inode(tmp_path, monkeypatch):
    """With the path rule switched off, the device and inode rule alone refuses each
    folder that IS the real cache's (moved into a cache, the real name a link to it),
    and the refusal names that folder."""
    real = _real_home(tmp_path, monkeypatch)
    monkeypatch.setattr(_kit_guard, "_within", lambda _a, _b: False)
    assert "same device and inode" in _kit_guard.refusal(str(real))
    for folder in CARD_DATA_FOLDERS[1:]:  # a cache whose one folder is the real one's
        cache = tmp_path / f"c-{folder.replace('/', '-')}"
        (cache / folder).parent.mkdir(parents=True, exist_ok=True)
        (real / folder).rename(cache / folder)  # the same inode, another path
        twin = real / folder
        twin.parent.mkdir(parents=True, exist_ok=True)
        twin.symlink_to(cache / folder)  # the real cache's name still reaches it
        why = _kit_guard.folder_refusal(cache)
        assert why is not None, folder
        assert f"the cache's {folder}/ {cache / folder} is (or lies in)" in why
        assert "same device and inode" in why, folder
        twin.unlink()
        (cache / folder).rename(real / folder)
    # a private cache's folders are other folders: allowed
    kit_cache.prepare(tmp_path / "cache")
    assert _kit_guard.refusal(str(tmp_path / "cache")) is None


@pytest.mark.skipif(
    not Path("/System/Volumes/Data/private").is_dir(), reason="macOS firmlinks only"
)
def test_a_firmlinked_path_to_the_real_cache_is_refused(tmp_path, monkeypatch):
    """The same folder under a second path no link resolves (a macOS firmlink)."""
    real = _real_home(tmp_path, monkeypatch)
    other = Path("/System/Volumes/Data" + str(real.resolve()))
    if not other.is_dir() or other.resolve() == real.resolve():
        pytest.skip("no firmlinked second path here")
    assert "same device and inode" in _kit_guard.refusal(str(other))


def test_prepare_marks_only_a_cache_it_could_have_made(tmp_path, monkeypatch):
    real = _real_home(tmp_path, monkeypatch)
    own = tmp_path / "own-download"
    (own / "mtgjson").mkdir(parents=True)
    (own / "mtgjson" / "AllPrintings.json").write_text('{"mine": 1}')
    with pytest.raises(kit_cache.CacheError, match="did not link"):
        kit_cache.prepare(own)
    assert not (own / _kit_guard.MARKER).exists()
    # an older private cache, the real files hard-linked in but no marker: marked
    older = tmp_path / "older"
    (older / "mtgjson").mkdir(parents=True)
    os.link(
        real / "mtgjson" / "AllPrintings.json", older / "mtgjson" / "AllPrintings.json"
    )
    kit_cache.prepare(older)
    assert (older / _kit_guard.MARKER).is_file()
    assert _kit_guard.refusal(str(older)) is None


@pytest.mark.parametrize(("platform", "wrapped"), [("darwin", True), ("linux", False)])
def test_a_timed_worker_is_wrapped_in_bsd_time_on_macos_alone(
    tmp_path, monkeypatch, platform, wrapped
):
    """``/usr/bin/time -l`` is BSD time's flag: GNU time, at the same path on a Linux
    runner, refuses it, which failed every timed worker in CI."""
    seen: list[list[str]] = []

    def spawn(cmd, **_kwargs):
        seen.append(list(cmd))
        return 0

    monkeypatch.setattr(kit_dump, "_spawn", spawn)
    monkeypatch.setattr(kit_dump.sys, "platform", platform)
    source = _fake_source(tmp_path)
    rc = kit_dump.run_worker(
        source, "poolall.py", [], tmp_path / "w.log", tmp_path / "c", timed=True
    )
    assert rc == 0
    is_wrapped = seen[0][:2] == ["/usr/bin/time", "-l"]
    assert is_wrapped == (wrapped and Path("/usr/bin/time").exists())


@pytest.mark.usefixtures("real_workers")
def test_a_worker_refuses_a_cache_with_no_marker(tmp_path, monkeypatch):
    real = _real_home(tmp_path, monkeypatch)
    source = _fake_source(tmp_path)
    cache = tmp_path / "unmarked"
    (cache / "mtgjson").mkdir(parents=True)
    os.link(
        real / "mtgjson" / "AllPrintings.json", cache / "mtgjson" / "AllPrintings.json"
    )
    log = tmp_path / "w.log"
    rc = kit_dump.run_worker(
        source, "poolall.py", [str(tmp_path / "x.json")], log, cache
    )
    assert rc != 0
    assert f"holds no {_kit_guard.MARKER}" in log.read_text()


def test_prepare_links_and_reports_a_new_download(tmp_path, monkeypatch):
    real = _real_home(tmp_path, monkeypatch)
    cache = tmp_path / "cache"
    made, stale = kit_cache.prepare(cache)
    assert "mtgjson/AllPrintings.json" in made
    assert stale == []
    assert (cache / "mtgjson" / "AllPrintings.json").samefile(
        real / "mtgjson" / "AllPrintings.json"
    )
    stamp = kit_cache.data_stamp(cache)
    (real / "mtgjson" / "AllPrintings.json").unlink()
    (real / "mtgjson" / "AllPrintings.json").write_text('{"new": 1}')
    made, stale = kit_cache.prepare(cache)
    assert made == []
    assert stale == ["mtgjson/AllPrintings.json"]
    assert kit_cache.data_stamp(cache) == stamp  # the kit keeps the data it has


@pytest.mark.usefixtures("real_workers")
def test_a_worker_refuses_an_unsafe_cache(tmp_path, monkeypatch):
    real = _real_home(tmp_path, monkeypatch)
    source = _fake_source(tmp_path)
    log = tmp_path / "w.log"
    rc = kit_dump.run_worker(
        source, "poolall.py", [str(tmp_path / "x.json")], log, real
    )
    assert rc != 0
    assert "REFUSED (proof kit cache safety)" in log.read_text()
    assert not (tmp_path / "x.json").exists()


@pytest.mark.usefixtures("real_workers")
def test_a_worker_refuses_the_kits_own_mtg_utils(tmp_path, monkeypatch):
    _real_home(tmp_path, monkeypatch)
    cache = tmp_path / "cache"
    kit_cache.prepare(cache)
    empty = tmp_path / "empty-tree"
    (empty / "mtg-utils" / "src").mkdir(
        parents=True
    )  # no mtg_utils: the kit's is found
    log = tmp_path / "w.log"
    rc = kit_dump.run_worker(
        empty, "poolall.py", [str(tmp_path / "x.json")], log, cache
    )
    assert rc != 0
    assert "not the target tree's mtg_utils" in log.read_text()


# ------------------------------------------------------------------ the lock


def test_the_lock_waits_and_times_out(tmp_path):
    path = tmp_path / "dump.lock"
    said = []

    def wait_for_it() -> None:
        with kit_lock.held(path, "second", wait=0.2, poll=0.05, say=said.append):
            pass

    with kit_lock.held(path, "first"):
        assert "first" in path.read_text()
        with pytest.raises(kit_lock.LockTimeout, match="first"):
            _within(20, wait_for_it)
    assert said
    assert "first" in said[0]
    with kit_lock.held(path, "third", wait=0):
        assert "third" in path.read_text()


def test_the_lock_gives_up_at_its_deadline(tmp_path):
    """A waiter that ignored its deadline would wait forever: here it FAILS the test
    (the probe's own timeout), it never hangs it."""
    path = tmp_path / "locks" / "proof-kit.lock"
    with kit_lock.held(path, "holder"):
        t0 = time.monotonic()
        assert _lock_is_held(path)
        assert time.monotonic() - t0 < 25
    assert not _lock_is_held(path)


def test_an_interrupted_holder_never_unlocks(tmp_path):
    """``held`` closes its descriptor and never unlocks: a worker that inherited the
    lock keeps it after the holder was interrupted, until that worker exits; and a
    normal finish frees it."""
    path = tmp_path / "locks" / "proof-kit.lock"
    started: list[subprocess.Popen] = []

    def interrupted() -> None:
        with kit_lock.held(path, "interrupted"):
            started.append(
                subprocess.Popen(
                    [sys.executable, "-c", "import time; time.sleep(60)"],
                    pass_fds=kit_lock.pass_fds(),
                )
            )
            raise KeyboardInterrupt

    with pytest.raises(KeyboardInterrupt):
        interrupted()
    (child,) = started
    try:
        assert _lock_is_held(path)
        assert "interrupted" in path.read_text()  # the holder's line stays
    finally:
        child.kill()
        child.wait()
    assert not _lock_is_held(path)
    with kit_lock.held(path, "finished"):
        pass
    assert not _lock_is_held(path)
    assert path.read_text() == ""


def test_the_lock_is_held_across_processes(tmp_path):
    path = tmp_path / "dump.lock"
    code = textwrap.dedent(
        f"""
        import time
        from pathlib import Path
        from mtg_utils._proof_kit.lock import held
        with held(Path({str(path)!r}), "other process"):
            print("held", flush=True)
            time.sleep(1.5)
        """
    )
    proc = subprocess.Popen(
        [sys.executable, "-c", code], stdout=subprocess.PIPE, text=True
    )
    assert proc.stdout is not None
    assert proc.stdout.readline().strip() == "held"
    t0 = time.monotonic()
    with kit_lock.held(path, "me", wait=10, poll=0.1, say=lambda _m: None):
        assert time.monotonic() - t0 > 0.5
    proc.wait()


def test_a_dead_holder_leaves_the_lock_free(tmp_path):
    path = tmp_path / "dump.lock"
    code = (
        "import os\nfrom pathlib import Path\nfrom mtg_utils._proof_kit.lock import held\n"
        f"with held(Path({str(path)!r}), 'dies'):\n    os._exit(0)\n"
    )
    subprocess.run([sys.executable, "-c", code], check=True)
    with kit_lock.held(path, "me", wait=0):
        pass


# ------------------------------------------------------------------ roots


def test_roots_come_from_the_option_then_the_environment(tmp_path, monkeypatch):
    _real_home(tmp_path, monkeypatch)
    monkeypatch.setenv(kit_roots.PROOF_KIT_ENV, str(tmp_path / "env-root"))
    assert kit_roots.proof_kit_root() == (tmp_path / "env-root").resolve()
    assert (
        kit_roots.proof_kit_root(tmp_path / "given") == (tmp_path / "given").resolve()
    )
    monkeypatch.delenv(kit_roots.PROOF_KIT_ENV)
    assert (
        kit_roots.proof_kit_root()
        == (tmp_path / "home" / "mtg-skills-work" / "proof-kit").resolve()
    )
    monkeypatch.delenv(kit_roots.PRECON_SCORE_ENV, raising=False)
    assert kit_roots.precon_score_root().name == "precon-score"


def test_a_root_in_the_repo_or_the_real_cache_is_refused(tmp_path, monkeypatch):
    real = _real_home(tmp_path, monkeypatch)
    with pytest.raises(kit_roots.RootError, match="real cache"):
        kit_roots.proof_kit_root(real / "kit")
    with pytest.raises(kit_roots.RootError, match="repo"):
        kit_roots.proof_kit_root(REPO / "dumps")


# ------------------------------------------------------------------ the dump's orchestration

FAKE_WORKER = """
import os, sys
outs = [a for a in sys.argv[1:] if a.startswith("/")]
name = os.path.basename(sys.argv[0])
if os.environ.get("FAKE_FAIL") == name:
    sys.exit(3)
assert os.environ["PYTHONPATH"].endswith("mtg-utils/src"), os.environ["PYTHONPATH"]
assert os.environ["PYTHONHASHSEED"] == "0"
assert os.environ["MTG_SKILLS_TREE_STORE"] == "none"
assert os.environ["https_proxy"] == "http://127.0.0.1:9"  # the network closed
if name == "tablescan.py":
    outs = [outs[0] + ".txt", outs[0] + ".json"]
for o in outs[:1] if name == "needs_merge.py" else outs:
    open(o, "w").write(name + " " + " ".join(sys.argv[1:]) + "\\n")
print("done", name)
"""


FAKE_NEEDS_QUICK = """
import json, sys
target, base, out, fmt = sys.argv[1:5]
open(target, "w").write("pages\\n")
open(f"{out}/quick-{fmt}.json", "w").write(json.dumps({"fmt": fmt}))
print(f"[quick] quick done {fmt} dirty 0")
print(f"SAMPLE {fmt} cards=1 rows=1 differ=0 names=")
"""


def _fake_source(tmp_path: Path) -> Path:
    src = tmp_path / "tree" / "mtg-utils" / "src" / "mtg_utils"
    src.mkdir(parents=True, exist_ok=True)
    (src / "__init__.py").write_text("")
    (src / "a.py").write_text("A = 1\n")
    (src / "_phase.py").write_text(
        'PHASE_TAG: str = "v0"  # the private cache holds v0\n'
    )
    return tmp_path / "tree"


@pytest.fixture
def fake_kit(tmp_path, monkeypatch):
    """A private cache under a tmp HOME, a fake source tree and fake workers."""
    _real_home(tmp_path, monkeypatch)
    workers = tmp_path / "workers"
    workers.mkdir()
    for f in (
        "poolall.py",
        "facts.py",
        "lanesall.py",
        "tablescan.py",
        "linkvals.py",
        "poolx.py",
        "values.py",
        "needs.py",
        "needs_merge.py",
        "coverage.py",
        "_split.py",
    ):
        (workers / f).write_text(FAKE_WORKER)
    (workers / "needs_quick.py").write_text(FAKE_NEEDS_QUICK)
    monkeypatch.setattr(kit_dump, "WORKERS", workers)
    cache = tmp_path / "cache"
    kit_cache.prepare(cache)
    return _fake_source(tmp_path), cache


FULL = (
    "pool.json",
    "facts.jsonl.gz",
    "lanes.json",
    "scan.txt",
    "scan.json",
    "linkvals.jsonl.gz",
    "poolx.json",
    "values.jsonl.gz",
    "needs.json.gz",
    "needs-brawl.json.gz",
)


# invariant: the fake kit holds one more file; what it shows holds on the base too
def test_a_full_dump_stamps_and_records_every_file(fake_kit, tmp_path):
    source, cache = fake_kit
    out = tmp_path / "out"
    assert kit_dump.dump(source, out, cache) == 0
    assert (out / "DONE").exists()
    for f in FULL:
        assert (out / f).exists()
    assert not (out / "needs.part0.json.gz").exists()  # joined, then removed
    made = (out / "MADE").read_text()
    for f in FULL:
        assert f"{f} {kit_dump.sha256_file(out / f)}" in made
    assert (out / "SRCHASH").read_text().strip() == kit_dump.srchash(source)
    assert (out / "KITHASH").read_text().strip() == kit_dump.kithash()
    assert (out / "DATA").read_text().strip() == kit_cache.data_stamp(cache)
    assert (
        "needs.part1.json.gz" in (out / "needs.json.gz").read_text()
    )  # the merge's input
    # a second run keeps what exists and finishes again
    assert kit_dump.dump(source, out, cache) == 0


def test_srchash_is_the_installed_definition(tmp_path):
    source = _fake_source(tmp_path)
    (source / "mtg-utils" / "src" / "x.toml").write_text("a = 1\n")
    (source / "mtg-utils" / "src" / "x.txt").write_text("not hashed\n")
    out = subprocess.run(
        "find . -type f -name '*.py' -o -type f -name '*.json' -o -type f -name '*.toml'"
        " | LC_ALL=C sort | xargs shasum | shasum | cut -d' ' -f1",
        shell=True,
        cwd=source / "mtg-utils" / "src",
        capture_output=True,
        text=True,
        check=True,
    )
    assert kit_dump.srchash(source) == out.stdout.strip()


# invariant: the fake kit holds one more file; what it shows holds on the base too
def test_a_quick_mode_dump_never_writes_done(fake_kit, tmp_path):
    source, cache = fake_kit
    out = tmp_path / "out"
    assert kit_dump.dump(source, out, cache, "quick") == 0
    assert not (out / "DONE").exists()
    assert not (out / "poolx.json").exists()
    assert (out / "values.jsonl.gz").exists()  # the values are in a quick dump too
    assert not (out / "needs.json.gz").exists()


# invariant: the fake kit holds one more file; what it shows holds on the base too
def test_a_failed_step_writes_no_done(fake_kit, tmp_path, monkeypatch):
    source, cache = fake_kit
    monkeypatch.setenv("FAKE_FAIL", "facts.py")
    out = tmp_path / "out"
    assert kit_dump.dump(source, out, cache) == kit_dump.FAILED
    assert not (out / "DONE").exists()
    assert not (out / "facts.jsonl.gz").exists()
    assert (out / "poolx.json").exists()  # the next step of its track still ran


# invariant: the fake kit holds one more file; what it shows holds on the base too
def test_a_failed_values_step_writes_no_done_in_a_full_or_quick_dump(
    fake_kit, tmp_path, monkeypatch
):
    source, cache = fake_kit
    monkeypatch.setenv("FAKE_FAIL", "values.py")
    for mode in ("", "quick"):
        out = tmp_path / f"out{mode}"
        assert kit_dump.dump(source, out, cache, mode) == kit_dump.FAILED
        assert not (out / "DONE").exists()
        assert not (out / "values.jsonl.gz").exists()
        assert (out / "facts.jsonl.gz").exists()  # the steps before it ran


# invariant: the fake kit holds one more file; what it shows holds on the base too
def test_the_dump_refusals(fake_kit, tmp_path, capsys):
    source, cache = fake_kit
    out = tmp_path / "out"
    out.mkdir()
    (out / "notes.txt").write_text("mine")
    assert kit_dump.dump(source, out, cache) == kit_dump.REFUSED
    assert "holds files but no source stamp" in capsys.readouterr().err
    out = tmp_path / "out2"
    assert kit_dump.dump(source, out, cache, "noneeds") == 0
    (out / "KITHASH").write_text("another kit\n")
    assert kit_dump.dump(source, out, cache) == kit_dump.REFUSED
    assert "another KITHASH" in capsys.readouterr().err
    out = tmp_path / "out3"
    assert kit_dump.dump(source, out, cache, "noneeds") == 0
    (out / "needs.json.gz").write_text("placed by hand")
    assert kit_dump.dump(source, out, cache) == kit_dump.REFUSED
    assert "was not made by the proof kit's dump" in capsys.readouterr().err


# invariant: the fake kit holds one more file; what it shows holds on the base too
def test_the_dump_refuses_an_unsafe_cache(fake_kit, tmp_path):
    source, _cache = fake_kit
    with pytest.raises(kit_cache.CacheError):
        kit_dump.dump(
            source, tmp_path / "out", tmp_path / "home" / ".cache" / "mtg-skills"
        )


# ------------------------------------------------------------------ adopting old baselines


def test_compare_ignores_only_the_scan_texts_run_lines(tmp_path):
    a, b = make_dump(tmp_path / "a"), make_dump(tmp_path / "b", kithash="K2")
    said = []
    assert kit_adopt.compare(
        a, b, said.append
    )  # scan.txt's first line names the folder
    with gzip.open(b / "facts.jsonl.gz", "at") as fh:
        fh.write("{}\n")
    assert not kit_adopt.compare(a, b, said.append)
    assert any("facts.jsonl.gz: DIFFERS" in s for s in said)


def test_prove_then_adopt(tmp_path, monkeypatch):
    monkeypatch.setattr(kit_adopt, "kithash", lambda: "NEWKIT")
    root = tmp_path / "root"
    old = make_dump(
        tmp_path / "old-baselines" / "tree1", kithash="OLDKIT", data="OLDDATA"
    )
    other_old = make_dump(
        tmp_path / "old-baselines" / "tree2", kithash="OLDKIT", data="OLDDATA",
        values={CARDS[1]: 4.0},
    )  # fmt: skip
    new = make_dump(tmp_path / "new", kithash="NEWKIT", data="NEWDATA")
    said = []
    assert kit_adopt.adopt(root, other_old, said.append) == 2  # no proof yet
    assert kit_adopt.prove(root, old, new, said.append) == 0
    assert kit_adopt.adopt(root, other_old, said.append) == 0
    dest = root / "baselines" / "tree2"
    assert (dest / "KITHASH").read_text().strip() == "NEWKIT"
    assert (dest / "DATA").read_text().strip() == "NEWDATA"
    assert (dest / "pool.json").read_bytes() == (other_old / "pool.json").read_bytes()
    assert (dest / "ADOPTED").exists()
    assert kit_adopt.adopt(root, other_old, said.append) == 2  # exists


def test_adopt_refuses_a_changed_file(tmp_path, monkeypatch):
    monkeypatch.setattr(kit_adopt, "kithash", lambda: "NEWKIT")
    root = tmp_path / "root"
    old = make_dump(tmp_path / "old", kithash="OLDKIT")
    new = make_dump(tmp_path / "new", kithash="NEWKIT")
    assert kit_adopt.prove(root, old, new, lambda _m: None) == 0
    (old / "lanes.json").write_text("{}")
    said = []
    assert kit_adopt.adopt(root, old, said.append) == 2
    assert "not recorded in MADE" in said[-1]


def test_prove_refuses_a_quick_or_unfinished_dump(tmp_path, monkeypatch):
    monkeypatch.setattr(kit_adopt, "kithash", lambda: "NEWKIT")
    old = make_dump(tmp_path / "old", done=False)
    new = make_dump(tmp_path / "new", kithash="NEWKIT")
    assert kit_adopt.prove(tmp_path / "root", old, new, lambda _m: None) == 2


# ------------------------------------------------------------------ cleanup


def _cleanup_root(tmp_path: Path) -> Path:
    root = tmp_path / "root"
    make_dump(root / "baselines" / "keepme")
    make_dump(root / "baselines" / "oldtree")
    make_dump(root / "cache-like" / "dump-1")
    make_dump(root / "cache-like" / "dump-2")
    (root / "cache-like" / "pool-loose.json").write_text("x" * 2_000_000)
    make_dump(tmp_path / "outside" / "dump-x")
    return root


def test_cleanup_without_delete_removes_nothing(tmp_path):
    """The review's mutation 6: the dry run is the default."""
    root = _cleanup_root(tmp_path)
    said = []
    rc = kit_cleanup.cleanup(root, [root], baselines=["oldtree"], say=said.append)
    assert rc == 0
    assert said[0].startswith("3 dump folders that --delete would remove")
    for d in ("cache-like/dump-1", "cache-like/dump-2", "baselines/oldtree"):
        assert (root / d / "pool.json").exists()
        assert any(str(root.resolve() / d) in s for s in said)


def test_cleanup_deletes_only_named_dumps_inside_the_root(tmp_path):
    root = _cleanup_root(tmp_path)
    (root / "cache-like" / "dump-2" / "KEEP").write_text("")
    half = root / "cache-like" / "half"
    half.mkdir()
    (half / "SRCHASH").write_text("S\n")  # SRCHASH alone: no dump
    said = []
    rc = kit_cleanup.cleanup(root, [root / "cache-like"], delete=True, say=said.append)
    assert rc == 0
    assert not (root / "cache-like" / "dump-1").exists()
    assert (root / "cache-like" / "dump-2" / "pool.json").exists()  # KEEP
    assert (half / "SRCHASH").exists()
    assert (root / "cache-like" / "pool-loose.json").exists()  # no loose file goes
    assert (root / "baselines" / "keepme").exists()  # never named
    assert (root / "baselines" / "oldtree").exists()
    rc = kit_cleanup.cleanup(
        root, [], baselines=["oldtree"], delete=True, say=said.append
    )
    assert rc == 0
    assert not (root / "baselines" / "oldtree").exists()
    assert (root / "baselines" / "keepme").exists()  # an unnamed baseline survives
    assert kit_cleanup.cleanup(root, [], baselines=["../outside"], say=said.append) == 2


def test_cleanup_never_leaves_the_root(tmp_path):
    root = _cleanup_root(tmp_path)
    outside = tmp_path / "outside"
    said = []
    assert kit_cleanup.cleanup(root, [outside], delete=True, say=said.append) == 2
    assert "not inside the work root" in said[-1]
    (root / "link").symlink_to(outside)
    assert kit_cleanup.cleanup(root, [root / "link"], delete=True, say=said.append) == 2
    assert "symbolic link" in said[-1]
    (root / "deep").mkdir()
    (root / "deep" / "out").symlink_to(outside / "dump-x")  # a link below: skipped
    assert kit_cleanup.cleanup(root, [root / "deep"], delete=True, say=said.append) == 0
    assert (outside / "dump-x" / "pool.json").exists()


# ------------------------------------------------------------------ the scoring runs


def _diffswaps():
    spec = importlib.util.spec_from_file_location(
        "diffswaps", REPO / "docs" / "plans" / "precon-audit" / "diffswaps.py"
    )
    assert spec is not None
    assert spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _misses(swaps):
    return {
        "Fictional Deck": {
            "swaps": swaps,
            "cuts": [["Old Fictional Card", "cut"]],
            "adds": [["New Fictional Card", "added"]],
            "pages": [
                {"head": ["New Fictional Card"], "kind": "theme", "label": "test page"}
            ],
        }
    }


def test_the_swap_diff():
    ds = _diffswaps()
    same = [["removal", "Old Fictional Card", "New Fictional Card", "why"]]
    assert ds.diff(_misses(same), _misses(same)) == [
        "TOTAL {'changed_pairs': 0, 'changed_adds': 0, 'changed_cuts': 0}"
    ]
    other = [["removal", "Old Fictional Card", "Other Fictional Card", "why"]]
    lines = ds.diff(_misses(same), _misses(other), ["test"])
    assert lines[0].startswith("## Fictional Deck: swaps 1->1, pairs -1 +1;")
    assert "A pages: *theme:test page@0" in lines[1]
    assert (
        lines[-1] == "TOTAL {'changed_pairs': 1, 'changed_adds': 1, 'changed_cuts': 0}"
    )


def test_a_scoring_run_refuses_to_overwrite_or_to_run_without_its_base(tmp_path):
    root = tmp_path / "score"
    for s in kit_score.SETS:
        (root / "roots" / s / "decks").mkdir(parents=True)
    run = kit_score.Run(root, REPO, "quick", "K9", "HEAD", "N1", say=lambda _m: None)
    assert "base run's files are missing" in run.refusal()
    for s in kit_score.SETS:
        (root / f"misses-{s}-N1.json").write_text("{}")
    assert run.refusal() is None
    (root / "misses-ho-K9.json").write_text("{}")
    assert "never overwrites" in run.refusal()
    full = kit_score.Run(root, REPO, "full", "K8", "HEAD", "N1", say=lambda _m: None)
    assert "scoreboard base" in full.refusal()
    with pytest.raises(ValueError, match="tag"):
        kit_score.Run(root, REPO, "quick", "../x", "HEAD", "N1")


# invariant: the scan admits the slice kit and holds on the base; mutation: add `from mtg_utils import _proof_kit` to any production module and it fails
def test_no_production_module_imports_the_kit():
    """The kit is audit-only: nothing but its two CLIs imports it."""
    src = REPO / "mtg-utils" / "src" / "mtg_utils"
    users = [
        p.relative_to(src).as_posix()
        for p in src.rglob("*.py")
        if "_proof_kit" not in p.parts
        and "_slice_kit" not in p.parts  # the second developer command reads the kit
        and p.name not in ("proof_kit.py", "precon_score.py", "slice_kit.py")
        and "_proof_kit" in p.read_text(errors="replace")
    ]
    assert users == []


def test_a_script_names_its_packages_at_one_exact_version():
    # they are downloaded without asking, so a version is fixed on purpose
    pinned: dict[str, set[str]] = {}
    for path in (REPO / "mtg-utils" / "src" / "mtg_utils").rglob("*.py"):
        head, opens, block = path.read_text().partition("# /// script\n")
        if head or not opens:  # the block stands first in a script of ours
            continue
        for line in block.partition("# ///\n")[0].splitlines():
            if line.startswith("# dependencies = "):
                for wanted in json.loads(line.removeprefix("# dependencies = ")):
                    name, _, version = wanted.partition("==")
                    assert version, f"{path.name}: {wanted}"
                    assert "*" not in version, f"{path.name}: {wanted}"
                    pinned.setdefault(name, set()).add(version)
    assert {name: len(versions) for name, versions in pinned.items()} == {
        "duckdb": 1,
        "polars": 1,
        "pyarrow": 1,
    }


def test_the_duckdb_scripts_are_not_on_the_import_path():
    for p in (REPO / "mtg-utils" / "src" / "mtg_utils" / "_proof_kit" / "duck").glob(
        "*.py"
    ):
        assert "# /// script" in p.read_text()
    assert not (
        REPO / "mtg-utils" / "src" / "mtg_utils" / "_proof_kit" / "duck" / "__init__.py"
    ).exists()
    deps = (
        (REPO / "mtg-utils" / "pyproject.toml")
        .read_text()
        .split("[project.scripts]")[0]
    )
    for dep in ("duckdb", "polars", "pyarrow"):
        assert dep not in deps


@pytest.mark.skipif(
    importlib.util.find_spec("duckdb") is None
    or importlib.util.find_spec("pyarrow") is None,
    reason="duckdb and pyarrow are not this package's dependencies (ADR-0072); run with "
    "`uv run --with duckdb --with pyarrow --with polars pytest` to include this test",
)
def test_duck_build_and_its_round_trip_proof(tmp_path):
    d = make_dump(tmp_path / "dump")
    duck = REPO / "mtg-utils" / "src" / "mtg_utils" / "_proof_kit" / "duck"
    env = {**os.environ}
    build = subprocess.run(
        [sys.executable, str(duck / "duck_build.py"), str(d)],
        capture_output=True,
        text=True,
        env=env,
        check=False,
    )
    assert build.returncode == 0, build.stdout + build.stderr
    proof = subprocess.run(
        [sys.executable, str(duck / "duck_proof.py"), str(d)],
        capture_output=True,
        text=True,
        env=env,
        check=False,
    )
    assert proof.returncode == 0, proof.stdout + proof.stderr
    q = subprocess.run(
        [
            sys.executable,
            str(duck / "duck_query.py"),
            str(d),
            "SELECT count(*) AS n FROM cells WHERE cell = 'theirs'",
        ],
        capture_output=True,
        text=True,
        env=env,
        check=False,
    )
    assert q.returncode == 0, q.stderr
    assert "9" in q.stdout  # three cards on three boards


@pytest.mark.skipif(
    importlib.util.find_spec("duckdb") is None
    or importlib.util.find_spec("pyarrow") is None,
    reason="duckdb and pyarrow are not this package's dependencies (ADR-0072)",
)
def test_duck_holds_the_family_values_and_the_registry_facts(tmp_path):
    """The table of figures and the boost facts come back byte for byte (the round-trip
    proof), and one example query over the table answers."""
    rows = {
        CARDS[0]: [
            _fig("mana", "made", 1.5, info=True, words="INFO: made"),
            _fig("removal", "theirs", 0.25, status="stated"),
            _word("boosts", "no number yet"),
        ],
        CARDS[1]: [],
    }
    d = make_dump(
        tmp_path / "dump",
        family_values=rows,
        boost_link={"kind": "'counter'", "held": "True", "count": "3"},
        values_errors={CARDS[2]: ["limited: ERR boom", "brawl: ERR bang"]},
    )
    duck = REPO / "mtg-utils" / "src" / "mtg_utils" / "_proof_kit" / "duck"
    env = {**os.environ}
    for script in ("duck_build.py", "duck_proof.py"):
        done = subprocess.run(
            [sys.executable, str(duck / script), str(d)],
            capture_output=True,
            text=True,
            env=env,
            check=False,
        )
        assert done.returncode == 0, done.stdout + done.stderr
    q = subprocess.run(
        [
            sys.executable,
            str(duck / "duck_query.py"),
            str(d),
            (
                "SELECT family, count(*) AS n, sum(value) AS total FROM "
                "family_values WHERE NOT info GROUP BY family ORDER BY family"
            ),
        ],
        capture_output=True,
        text=True,
        env=env,
        check=False,
    )
    assert q.returncode == 0, q.stderr
    assert "removal" in q.stdout
    assert "mana" not in q.stdout  # its only row is INFO: the query leaves it out
    links = subprocess.run(
        [
            sys.executable,
            str(duck / "duck_query.py"),
            str(d),
            "SELECT count(*) AS n FROM links WHERE family = 'boost'",
        ],
        capture_output=True,
        text=True,
        env=env,
        check=False,
    )
    assert links.returncode == 0, links.stderr
    assert "1" in links.stdout


# invariant: the fake kit holds one more file; what it shows holds on the base too
def test_the_quick_dump_refusals(fake_kit, tmp_path, capsys):
    from mtg_utils._proof_kit.quick import quick

    source, cache = fake_kit
    root = tmp_path / "root"
    base = make_dump(root / "baselines" / "notatree")
    args = (REPO, root, source)
    assert quick(*args, root / "baselines" / "q", base, cache) == kit_dump.REFUSED
    assert "a baseline is always a FULL dump" in capsys.readouterr().err
    busy = tmp_path / "busy"
    busy.mkdir()
    (busy / "x").write_text("x")
    assert quick(*args, busy, base, cache) == kit_dump.REFUSED
    assert "not empty" in capsys.readouterr().err
    unfinished = make_dump(tmp_path / "unfinished", done=False)
    assert quick(*args, tmp_path / "q1", unfinished, cache) == kit_dump.REFUSED
    assert "has no DONE" in capsys.readouterr().err
    (base / "QUICK").write_text("x")
    assert quick(*args, tmp_path / "q2", base, cache) == kit_dump.REFUSED
    assert "is a QUICK dump" in capsys.readouterr().err
    (base / "QUICK").unlink()
    assert quick(*args, tmp_path / "q3", base, cache) == kit_dump.REFUSED
    assert "no tree git knows" in capsys.readouterr().err


# ------------------------------------------------------------------ one lock a machine


def _cli(module, argv: list[str]) -> int:
    with pytest.raises(SystemExit) as exc:
        module.main(argv)
    return exc.value.code


@pytest.mark.usefixtures("fake_kit")
@pytest.mark.parametrize(
    "argv",
    [
        ["dump", "SRC", "OUT"],
        ["quick", "SRC", "OUT", "BASE"],
        ["baseline", "HEAD"],
        ["adopt", "OLD"],
        ["cleanup"],
    ],
)
def test_every_heavy_command_takes_the_one_dump_lock(tmp_path, capsys, argv):
    """The review's mutation 5b: the CLI takes the lock, the same one whatever the
    root (two roots, one lock). Under ``fake_kit`` (a tmp HOME, fake workers), so a
    command that wrongly ran would touch only dummies."""
    from mtg_utils import proof_kit

    with kit_lock.held(kit_lock.lock_path(kit_lock.DUMP_LOCK), "another dump"):
        for root in ("root-a", "root-b"):
            argv_r = ["--root", str(tmp_path / root), "--wait", "0", *argv]
            assert _within(30, lambda a=argv_r: _cli(proof_kit, a)) == 2
            assert "TIMED OUT" in capsys.readouterr().err
            assert not (tmp_path / root / "dump.lock").exists()
    assert kit_lock.lock_path(kit_lock.DUMP_LOCK).name == "proof-kit.lock"


def test_a_scoring_run_takes_the_one_scoring_lock(tmp_path, capsys):
    from mtg_utils import precon_score

    with kit_lock.held(kit_lock.lock_path(kit_lock.SCORE_LOCK), "another run"):
        argv = [
            "--root",
            str(tmp_path / "s"),
            "--wait",
            "0",
            "quick",
            "K1",
            "HEAD",
            "N1",
        ]
        assert _within(30, lambda: _cli(precon_score, argv)) == 2
        assert "TIMED OUT" in capsys.readouterr().err
    # a dump and a scoring run may overlap
    with kit_lock.held(kit_lock.lock_path(kit_lock.DUMP_LOCK), "dump"):
        assert not _lock_is_held(kit_lock.lock_path(kit_lock.SCORE_LOCK))


def test_brawl_set_takes_the_scoring_lock_for_its_whole_run(
    tmp_path, capsys, monkeypatch
):
    from mtg_utils import precon_score

    built: list[Path] = []
    monkeypatch.setattr(
        precon_score.kit_brawl, "build", lambda *a, **_k: built.append(a[0]) or 0
    )
    argv = ["--root", str(tmp_path / "s"), "--wait", "0", "brawl-set", str(tmp_path)]
    with kit_lock.held(kit_lock.lock_path(kit_lock.SCORE_LOCK), "a scoring run"):
        assert _within(30, lambda: _cli(precon_score, argv)) == 2
        assert "TIMED OUT" in capsys.readouterr().err
    assert built == []  # nothing was built (or deleted) under the running run
    assert _within(30, lambda: _cli(precon_score, argv)) == 0
    assert len(built) == 1


def test_the_lock_dir_is_the_accounts_real_cache_root(monkeypatch):
    monkeypatch.delenv(kit_lock.LOCK_DIR_ENV)
    assert kit_lock.lock_path("x").parent == _kit_guard.account_cache_root()


def test_a_child_that_inherited_the_lock_keeps_it_after_its_parent_is_killed(tmp_path):
    path = tmp_path / "locks" / "proof-kit.lock"
    code = textwrap.dedent(
        f"""
        import subprocess, sys, time
        from pathlib import Path
        from mtg_utils._proof_kit import lock
        with lock.held(Path({str(path)!r}), "parent"):
            child = subprocess.Popen(
                [sys.executable, "-c", "import time; time.sleep(60)"],
                pass_fds=lock.pass_fds(),
            )
            print(child.pid, flush=True)
            time.sleep(60)
        """
    )
    parent = subprocess.Popen(
        [sys.executable, "-c", code], stdout=subprocess.PIPE, text=True
    )
    assert parent.stdout is not None
    child = int(parent.stdout.readline())
    try:
        parent.send_signal(signal.SIGKILL)
        parent.wait()
        assert _lock_is_held(path)
    finally:
        os.kill(child, signal.SIGKILL)
    deadline = time.monotonic() + 10
    while time.monotonic() < deadline:  # the orphan is reaped by init
        try:
            os.kill(child, 0)
        except ProcessLookupError:
            break
        time.sleep(0.05)
    with kit_lock.held(path, "me", wait=5, poll=0.05, say=lambda _m: None):
        pass


FD_WORKER = """
import os, sys
inodes = []
for fd in range(3, 256):
    try:
        inodes.append(os.fstat(fd).st_ino)
    except OSError:
        pass
open(sys.argv[1], "w").write(" ".join(map(str, inodes)))
"""


# invariant: the fake kit holds one more file; what it shows holds on the base too
def test_every_worker_inherits_the_lock(fake_kit, tmp_path):
    source, cache = fake_kit
    (kit_dump.WORKERS / "fds.py").write_text(FD_WORKER)
    path = kit_lock.lock_path(kit_lock.DUMP_LOCK)
    with kit_lock.held(path, "dump"):
        rc = kit_dump.run_worker(
            source, "fds.py", [str(tmp_path / "fds.txt")], tmp_path / "w.log", cache
        )
    assert rc == 0, (tmp_path / "w.log").read_text()
    inodes = (tmp_path / "fds.txt").read_text().split()
    assert str(path.stat().st_ino) in inodes


# ------------------------------------------------------------------ git trees for quick, baseline, adopt


def _git(repo: Path, *args: str) -> str:
    return subprocess.run(
        ["git", "-C", str(repo), "-c", "user.name=t", "-c", "user.email=t@t",
         "-c", "commit.gpgsign=false", *args],
        capture_output=True, text=True, check=True,
    ).stdout.strip()  # fmt: skip


NEED_FILES = ("need_reads.py", "need_model.py", "need_builders.py", "commander_need.py")


def _repo(tmp_path: Path) -> tuple[Path, str, str]:
    """A tmp git repo holding a small mtg-utils/src: (repo, commit, its src tree)."""
    repo = tmp_path / "repo"
    pkg = repo / "mtg-utils" / "src" / "mtg_utils"
    (pkg / "_analysis" / "links").mkdir(parents=True)
    (pkg / "__init__.py").write_text("")
    (pkg / "_phase.py").write_text('PHASE_TAG = "v0"\n')
    for f in NEED_FILES:
        (pkg / "_analysis" / f).write_text(f"# {f}\n")
    for f in ("impact.py", "bodies.py", "deaths.py"):
        (pkg / "_analysis" / "links" / f).write_text(f"# {f}\n")
    (repo / "tests" / "fixtures").mkdir(parents=True)  # what a revision source archives
    (repo / "tests" / "fixtures" / "phase_mirror_schema.json").write_text("{}")
    _git(repo, "init", "-q")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-qm", "c")
    return (
        repo,
        _git(repo, "rev-parse", "HEAD"),
        _git(repo, "rev-parse", "HEAD:mtg-utils/src"),
    )


def _head(tmp_path: Path, repo: Path, change: str) -> Path:
    head = tmp_path / "head"
    shutil.copytree(repo / "mtg-utils", head / "mtg-utils")
    p = head / "mtg-utils" / "src" / "mtg_utils" / "_analysis" / change
    p.write_text(p.read_text() + "# changed\n")
    return head


def _base_for(fake_kit, tmp_path: Path, tree: str) -> Path:
    _source, cache = fake_kit
    return make_dump(
        tmp_path / "root" / "baselines" / tree,
        kithash=kit_dump.kithash(),
        data=kit_cache.data_stamp(cache),
    )


# invariant: the fake kit holds one more file; what it shows holds on the base too
def test_quick_refuses_changed_need_code(fake_kit, tmp_path, capsys):
    """The review's mutation 7, the refusal."""
    from mtg_utils._proof_kit.quick import quick

    _source, cache = fake_kit
    repo, _sha, tree = _repo(tmp_path)
    base = _base_for(fake_kit, tmp_path, tree)
    head = _head(tmp_path, repo, "need_reads.py")
    out = tmp_path / "q"
    rc = quick(repo, tmp_path / "root", head, out, base, cache)
    assert rc == kit_dump.REFUSED
    assert "need code differs from the baseline's" in capsys.readouterr().err
    assert not out.exists()  # refused before any step


# invariant: the fake kit holds one more file; what it shows holds on the base too
def test_quick_marks_changed_links_code_unverified(fake_kit, tmp_path):
    """The review's mutation 7, the warning."""
    from mtg_utils._proof_kit.quick import quick

    _source, cache = fake_kit
    repo, _sha, tree = _repo(tmp_path)
    base = _base_for(fake_kit, tmp_path, tree)
    head = _head(tmp_path, repo, "links/impact.py")
    out = tmp_path / "q"
    assert quick(repo, tmp_path / "root", head, out, base, cache) == 0
    stamp_text = (out / "QUICK").read_text()
    assert "UNVERIFIED: changed from the baseline: impact.py" in stamp_text
    assert not (out / "DONE").exists()
    same = _head(tmp_path / "same", repo, "need_reads.py")  # copied, then restored
    for f in NEED_FILES:
        shutil.copy(repo / "mtg-utils/src/mtg_utils/_analysis" / f,
                    same / "mtg-utils/src/mtg_utils/_analysis" / f)  # fmt: skip
    out2 = tmp_path / "q2"
    assert quick(repo, tmp_path / "root", same, out2, base, cache) == 0
    assert (
        "links code (impact.py bodies.py deaths.py): equal"
        in (out2 / "QUICK").read_text()
    )


# invariant: the fake kit holds one more file; what it shows holds on the base too
def test_baseline_refuses_a_folder_of_another_kit(fake_kit, tmp_path, capsys):
    """The review's mutation 8."""
    from mtg_utils._proof_kit.sources import baseline

    _source, cache = fake_kit
    repo, sha, tree = _repo(tmp_path)
    root = tmp_path / "root"
    out = make_dump(root / "baselines" / tree, kithash="another kit")
    before = (out / "MADE").read_text()
    assert baseline(repo, sha, root, cache) == kit_dump.REFUSED
    assert "was dumped by another kit" in capsys.readouterr().err
    assert (out / "MADE").read_text() == before
    assert not (out / "COMMIT").exists()


# invariant: the fake kit holds one more file; what it shows holds on the base too
def test_the_coverage_rows_are_added_beside_a_finished_dump(fake_kit, tmp_path):
    """Outside KITHASH: the dump's stamps and files are what they were, the rows and
    their own stamp beside them."""
    from mtg_utils._proof_kit import coverage as kit_coverage

    source, cache = fake_kit
    out = tmp_path / "out"
    assert kit_coverage.add_rows(source, out, cache) == kit_dump.REFUSED  # no dump yet
    assert kit_dump.dump(source, out, cache) == 0
    kithash = (out / "KITHASH").read_text()
    assert kit_coverage.add_rows(source, out, cache) == 0
    assert (out / kit_coverage.ROWS).read_text().startswith("coverage.py ")
    assert (out / kit_coverage.STAMP).read_text().strip() == kit_coverage.coverhash()
    assert f"{kit_coverage.ROWS} " in (out / "MADE").read_text()
    assert (out / "KITHASH").read_text() == kithash
    assert not (out / ".tmp").exists()


# invariant: the fake kit holds one more file; what it shows holds on the base too
def test_baseline_of_a_commit_dumps_it_once(fake_kit, tmp_path, capsys):
    from mtg_utils._proof_kit.sources import baseline

    _source, cache = fake_kit
    repo, sha, tree = _repo(tmp_path)
    root = tmp_path / "root"
    assert baseline(repo, sha, root, cache) == 0
    out = root / "baselines" / tree
    assert (out / "DONE").exists()
    assert (out / "COMMIT").read_text().strip() == sha
    assert baseline(repo, sha, root, cache) == 0
    assert "baseline exists" in capsys.readouterr().out


def test_adopt_refuses_a_folder_not_named_by_its_commits_tree(tmp_path, monkeypatch):
    monkeypatch.setattr(kit_adopt, "kithash", lambda: "NEWKIT")
    repo, sha, tree = _repo(tmp_path)
    root = tmp_path / "root"
    proof_old = make_dump(tmp_path / "p-old", kithash="OLDKIT", data="OLDDATA")
    proof_new = make_dump(tmp_path / "p-new", kithash="NEWKIT", data="NEWDATA")
    assert kit_adopt.prove(root, proof_old, proof_new, lambda _m: None) == 0
    wrong = make_dump(
        tmp_path / "old" / "not-the-tree", kithash="OLDKIT", data="OLDDATA"
    )
    (wrong / "COMMIT").write_text(sha + "\n")
    said = []
    assert kit_adopt.adopt(root, wrong, said.append, repo=repo) == 2
    assert "is not the mtg-utils/src tree of its COMMIT" in said[-1]
    right = make_dump(tmp_path / "old" / tree, kithash="OLDKIT", data="OLDDATA")
    (right / "COMMIT").write_text(sha + "\n")
    assert kit_adopt.adopt(root, right, said.append, repo=repo) == 0
    assert (root / "baselines" / tree / "COMMIT").exists()


# ------------------------------------------------------------------ a dump never downloads


# invariant: the fake kit holds one more file; what it shows holds on the base too
def test_a_dump_refuses_missing_phase_data(fake_kit, tmp_path, capsys):
    source, cache = fake_kit
    phase = source / "mtg-utils" / "src" / "mtg_utils" / "_phase.py"
    phase.write_text('PHASE_TAG: str = "v9.9.9"\n')
    out = tmp_path / "out"
    assert kit_dump.dump(source, out, cache) == kit_dump.REFUSED
    err = capsys.readouterr().err
    assert "card-data-v9.9.9.json is missing" in err
    assert not (out / "SRCHASH").exists()  # refused before any stamp or worker
    (cache / "phase" / "card-data" / "card-data-v9.9.9.json").write_text("{}")
    assert kit_dump.dump(source, out, cache) == kit_dump.REFUSED
    assert "known-tokens-v9.9.9.toml is missing" in capsys.readouterr().err
    fallback = source / "mtg-utils" / "src" / kit_cache.KNOWN_TOKENS_FALLBACK
    fallback.parent.mkdir(parents=True)
    fallback.write_text("")
    assert kit_dump.dump(source, out, cache, "noneeds") == 0  # the fallback, offline
    assert "known_tokens_fallback.toml" in capsys.readouterr().out
    phase.unlink()
    assert kit_dump.dump(source, tmp_path / "out2", cache) == kit_dump.REFUSED
    assert "cannot read PHASE_TAG" in capsys.readouterr().err


def test_phase_tag_is_parsed_never_imported(tmp_path):
    src = tmp_path / "t" / "mtg-utils" / "src" / "mtg_utils"
    src.mkdir(parents=True)
    (src / "_phase.py").write_text(
        'raise SystemExit("imported")\nPHASE_TAG: str = "v1.2.3"  # pinned\n'
    )
    assert kit_cache.phase_tag(tmp_path / "t") == "v1.2.3"


# ------------------------------------------------------------------ KITHASH


def test_kithash_covers_what_can_change_a_dumps_bytes_only():
    names = [p.name for p in kit_dump.STAMPED]
    assert names == [
        "poolall.py", "facts.py", "lanesall.py", "tablescan.py", "linkvals.py",
        "poolx.py", "needs.py", "needs_merge.py", "needs_quick.py", "values.py",
        "_split.py", "dump.py",
        "quick.py",
    ]  # fmt: skip
    for safety in ("_kit_guard.py", "cache.py", "lock.py", "cleanup.py", "adopt.py"):
        assert safety not in names


# ------------------------------------------------------------------ a source of no tree (item 9)


@pytest.mark.parametrize("shape", ["missing", "no-package", "no-py"])
# invariant: the fake kit holds one more file; what it shows holds on the base too
def test_a_dump_refuses_a_source_of_no_tree(fake_kit, tmp_path, capsys, shape):
    _source, cache = fake_kit
    src = tmp_path / "bad"
    if shape == "no-package":
        (src / "mtg-utils" / "src" / "other").mkdir(parents=True)
        (src / "mtg-utils" / "src" / "other" / "x.py").write_text("")
    elif shape == "no-py":
        (src / "mtg-utils" / "src" / "mtg_utils").mkdir(parents=True)
        (src / "mtg-utils" / "src" / "mtg_utils" / "data.json").write_text("{}")
    out = tmp_path / "out"
    assert kit_dump.dump(src, out, cache) == kit_dump.REFUSED
    assert "REFUSED: the source" in capsys.readouterr().err
    assert not out.exists()  # no stamp, no worker


def test_the_cli_and_quick_refuse_a_source_of_no_tree(fake_kit, tmp_path, capsys):
    from mtg_utils import proof_kit
    from mtg_utils._proof_kit.quick import quick
    from mtg_utils._proof_kit.sources import Source, SourceError

    _source, cache = fake_kit
    missing = tmp_path / "does-not-exist"
    with pytest.raises(SourceError, match="neither a folder nor a revision"):
        Source(str(missing), REPO, tmp_path / "tmp")
    argv = ["--root", str(tmp_path / "root"), "--wait", "0", "dump", str(missing),
            str(tmp_path / "out")]  # fmt: skip
    assert _cli(proof_kit, argv) == 2
    assert "neither a folder nor a revision" in capsys.readouterr().err
    assert not (tmp_path / "out").exists()
    base = make_dump(tmp_path / "base")
    assert quick(REPO, tmp_path / "root", missing, tmp_path / "q", base, cache) == 2
    assert not (tmp_path / "q").exists()


def test_the_hash_of_no_file_is_an_empty_srchash(tmp_path):
    empty = tmp_path / "t" / "mtg-utils" / "src"
    empty.mkdir(parents=True)
    shell = subprocess.run(  # the installed definition over no file at all
        "find . -type f -name '*.py' | LC_ALL=C sort | xargs shasum | shasum "
        "| cut -d' ' -f1",
        shell=True, cwd=empty, capture_output=True, text=True, check=True,
    ).stdout.strip()  # fmt: skip
    assert kit_dump.empty_srchash(shell)
    assert kit_dump.empty_srchash(kit_dump.srchash(tmp_path / "t"))
    assert kit_dump.empty_srchash("")
    assert kit_dump.empty_srchash(None)
    assert not kit_dump.empty_srchash("S1")


@pytest.mark.parametrize("value", ["", "EMPTY_PORT", "EMPTY_SHELL", None])
def test_verdict_refuses_a_dump_of_no_source(tmp_path, value):
    empties = sorted(kit_dump.EMPTY_SRCHASHES)
    value = {"EMPTY_PORT": kit_dump.sha1(b""), "EMPTY_SHELL": None}.get(value, value)
    if value is None:
        value = next(e for e in empties if e != kit_dump.sha1(b""))
    a = make_dump(tmp_path / "a")
    b = make_dump(tmp_path / "b", srchash=value)
    out = run_verdict(a, b)
    assert out[-1].startswith("VERDICT: PROOF NOT VALID: ")
    assert "b's SRCHASH is missing, empty or the hash of no file" in out[-1]


# invariant: the fake kit holds one more file; what it shows holds on the base too
def test_baseline_refuses_a_folder_of_no_source(fake_kit, tmp_path, capsys):
    from mtg_utils._proof_kit.sources import baseline

    _source, cache = fake_kit
    repo, sha, tree = _repo(tmp_path)
    root = tmp_path / "root"
    make_dump(root / "baselines" / tree, kithash=kit_dump.kithash(), srchash="")
    assert baseline(repo, sha, root, cache) == kit_dump.REFUSED
    assert "SRCHASH is empty or the hash of no file" in capsys.readouterr().err


# invariant: the fake kit holds one more file; what it shows holds on the base too
def test_a_worker_refuses_a_shadowed_mtg_utils(fake_kit, tmp_path):
    """The worker-side check: an ``mtg_utils`` found before the target's (here a
    package beside the worker script, first on ``sys.path``) is refused."""
    source, cache = fake_kit
    workers = tmp_path / "shadow-workers"
    real_workers = Path(kit_dump.__file__).resolve().parent / "workers"
    workers.mkdir()
    for f in ("poolx.py", "_kit_guard.py"):
        shutil.copy(real_workers / f, workers / f)
    shadow = workers / "mtg_utils"
    for rel, text in {
        "__init__.py": "",
        "_analysis/__init__.py": "",
        "_analysis/write_back.py": "",
        "_analysis/links/__init__.py": "",
        "_analysis/links/impact.py": "",
        "card_pool.py": "class CardPool:\n    pass\n",
    }.items():
        (shadow / rel).parent.mkdir(parents=True, exist_ok=True)
        (shadow / rel).write_text(text)
    log = tmp_path / "w.log"
    rc = subprocess.run(
        [sys.executable, str(workers / "poolx.py"), str(tmp_path / "x.json")],
        env={
            **os.environ,
            "PYTHONPATH": str(source / "mtg-utils" / "src"),
            "PROOF_KIT_SOURCE": str(source / "mtg-utils" / "src"),
            "MTG_SKILLS_CACHE_DIR": str(cache),
        },
        stdout=log.open("w"),
        stderr=subprocess.STDOUT,
        check=False,
    ).returncode
    assert rc != 0
    assert "not the target tree's mtg_utils" in log.read_text()
    assert str(workers / "mtg_utils") in log.read_text()


# ------------------------------------------------------------------ the real cache, by what it is (fix round 2)


def _listing(folder: Path) -> list[tuple[str, bool]]:
    """Every path under ``folder`` (links not followed), and whether it is a link."""
    out = []
    for d, dirs, files in os.walk(folder):
        for n in (*dirs, *files):
            p = Path(d) / n
            out.append((p.relative_to(folder).as_posix(), p.is_symlink()))
    return sorted(out)


def _case_insensitive(tmp_path: Path) -> bool:
    """Whether ``tmp_path``'s file system ignores case (detected, never assumed)."""
    probe = tmp_path / "CaseProbe"
    probe.mkdir()
    other = tmp_path / "caseprobe"
    try:
        return other.exists() and other.samefile(probe)
    finally:
        probe.rmdir()


def _account_is(monkeypatch, home: Path) -> None:
    """The password database names ``home`` as the account's home folder."""
    account = types.SimpleNamespace(pw_dir=str(home))
    monkeypatch.setattr(_kit_guard.pwd, "getpwuid", lambda _uid: account)


def test_a_case_variant_spelling_of_the_real_cache_is_refused(tmp_path, monkeypatch):
    real = _real_home(tmp_path, monkeypatch)
    if not _case_insensitive(tmp_path):
        pytest.skip("this file system tells case apart: no case variant exists")
    before = _listing(real)
    variant = tmp_path / "home" / ".Cache" / "MTG-skills"
    assert "real cache" in _kit_guard.refusal(str(variant))
    assert "real cache" in _kit_guard.refusal(str(variant / "Kit-Cache"))
    sub = tmp_path / "home" / ".cache" / "mtg-skills" / "MTGJSON"  # a subfolder
    assert "real cache" in _kit_guard.real_cache_refusal(sub)
    with pytest.raises(kit_roots.RootError, match="real cache"):
        kit_roots.proof_kit_root(variant / "kit")
    with pytest.raises(kit_roots.RootError, match="real cache"):
        kit_roots.precon_score_root(variant / "score")
    with pytest.raises(kit_cache.CacheError, match="real cache"):
        kit_cache.prepare(variant / "kit" / "cache")
    with pytest.raises(kit_roots.RootError, match="holds the real cache"):
        kit_roots.proof_kit_root(tmp_path / "HOME" / ".CACHE")
    assert _listing(real) == before  # nothing made there


def test_a_real_cache_not_made_yet_is_matched_from_its_nearest_folder(
    tmp_path, monkeypatch
):
    """With no real cache yet, a path that would make one is refused (the names still
    to come compared without case: the safer reading)."""
    home = tmp_path / "home"
    monkeypatch.setenv("HOME", str(home))
    _account_is(monkeypatch, home)
    assert not (home / ".cache").exists()
    for p in (home / ".cache" / "mtg-skills" / "kit", home / ".Cache" / "MTG-Skills"):
        assert "real cache" in _kit_guard.real_cache_refusal(p)
    assert _kit_guard.real_cache_refusal(home / ".cache" / "other") is None
    assert "holds the real cache" in _kit_guard.real_cache_refusal(home)
    assert not (home / ".cache").exists()


@pytest.mark.parametrize("which", ["/", "home", "cache parent", "cache"])
def test_a_root_holding_or_being_the_real_cache_is_refused(
    tmp_path, monkeypatch, which
):
    real = _real_home(tmp_path, monkeypatch)
    root = {
        "/": Path("/"),
        "home": tmp_path / "home",
        "cache parent": real.parent,
        "cache": real,
    }[which]
    for get in (kit_roots.proof_kit_root, kit_roots.precon_score_root):
        with pytest.raises(kit_roots.RootError, match="real cache"):
            get(root)
    monkeypatch.setenv(kit_roots.PROOF_KIT_ENV, str(root))
    with pytest.raises(kit_roots.RootError, match="real cache"):
        kit_roots.proof_kit_root()


def test_adopt_and_cleanup_refuse_a_root_holding_the_real_cache(tmp_path, monkeypatch):
    """The functions themselves refuse such a root, writing and removing nothing."""
    monkeypatch.setattr(kit_adopt, "kithash", lambda: "NEWKIT")
    real = _real_home(tmp_path, monkeypatch)
    home = tmp_path / "home"
    old = make_dump(tmp_path / "old" / "tree", kithash="OLDKIT", data="OLDDATA")
    new = make_dump(tmp_path / "new", kithash="NEWKIT", data="NEWDATA")
    stamped = make_dump(home / "some-dump")
    said = []
    for root in (home, real.parent, real):
        before = _listing(home)
        assert kit_adopt.prove(root, old, new, said.append) == 2
        assert kit_adopt.adopt(root, old, said.append) == 2
        assert kit_cleanup.cleanup(root, [root], delete=True, say=said.append) == 2
        assert "real cache" in said[-1]
        assert _listing(home) == before
    assert (stamped / "pool.json").exists()


def _real_elsewhere(tmp_path: Path, monkeypatch) -> Path:
    """The account's real cache (by the password database) at ``tmp/home``, with
    ``HOME`` changed to another folder that holds no cache."""
    real = tmp_path / "home" / ".cache" / "mtg-skills"
    if not real.exists():  # fake_kit made it already
        _real_home(tmp_path, monkeypatch)
    _account_is(monkeypatch, tmp_path / "home")
    (tmp_path / "another-home").mkdir()
    monkeypatch.setenv("HOME", str(tmp_path / "another-home"))
    return real


@pytest.mark.usefixtures("fake_kit")
@pytest.mark.parametrize(
    "argv",
    [
        ["dump", "SRC", "OUT"],
        ["quick", "SRC", "OUT", "BASE"],
        ["baseline", "HEAD"],
        ["adopt", "OLD"],
        ["adopt", "--prove", "OLD", "NEW"],
        ["cleanup", "ROOT", "--delete"],
        ["duck-build", "OLD"],
    ],
)
def test_home_changed_a_root_in_the_real_cache_makes_nothing(
    tmp_path, monkeypatch, capsys, argv
):
    real = _real_elsewhere(tmp_path, monkeypatch)
    from mtg_utils import proof_kit

    root = real / "kit"
    old = make_dump(tmp_path / "old" / "tree", kithash="OLDKIT")
    names = {
        "SRC": str(tmp_path / "tree"),
        "OUT": str(tmp_path / "out"),
        "BASE": str(old),
        "OLD": str(old),
        "NEW": str(make_dump(tmp_path / "new")),
        "ROOT": str(root),
    }
    before = _listing(real)
    argv = ["--root", str(root), "--wait", "0", *(names.get(a, a) for a in argv)]
    assert _within(30, lambda: _cli(proof_kit, argv)) == 2
    assert "real cache" in capsys.readouterr().err
    assert _listing(real) == before
    assert not (tmp_path / "out").exists()


@pytest.mark.parametrize("kind", ["quick", "full"])
def test_home_changed_a_scoring_root_in_the_real_cache_makes_nothing(
    tmp_path, monkeypatch, capsys, kind
):
    real = _real_elsewhere(tmp_path, monkeypatch)
    from mtg_utils import precon_score

    def fake_go(self) -> int:  # what a run would write first, were it let through
        (self.root / "ran").write_text("x")
        return 0

    monkeypatch.setattr(kit_score.Run, "go", fake_go)
    before = _listing(real)
    argv = ["--root", str(real / "score"), "--wait", "0", kind, "K1", "HEAD", "N1"]
    assert _within(30, lambda: _cli(precon_score, argv)) == 2
    assert "real cache" in capsys.readouterr().err
    assert _listing(real) == before


def test_home_changed_prepare_makes_nothing_in_the_real_cache(tmp_path, monkeypatch):
    real = _real_elsewhere(tmp_path, monkeypatch)
    before = _listing(real)
    for cache in (real / "kit" / "cache", real / "mtgjson" / "cache", real):
        with pytest.raises(kit_cache.CacheError, match="real cache"):
            kit_cache.prepare(cache)
        with pytest.raises(kit_cache.CacheError, match="real cache"):
            kit_cache.mark(cache)
        assert "real cache" in _kit_guard.refusal(str(cache))
    assert _listing(real) == before


# invariant: the fake kit holds one more file; what it shows holds on the base too
def test_an_output_in_the_real_cache_is_refused(fake_kit, tmp_path, capsys):
    from mtg_utils import proof_kit
    from mtg_utils._proof_kit.quick import quick

    source, cache = fake_kit
    real = tmp_path / "home" / ".cache" / "mtg-skills"
    before = _listing(real)
    assert kit_dump.dump(source, real / "out", cache) == kit_dump.REFUSED
    assert "real cache" in capsys.readouterr().err
    base = make_dump(tmp_path / "base")
    assert quick(REPO, tmp_path / "root", source, real / "q", base, cache) == 2
    assert "real cache" in capsys.readouterr().err
    for command in (
        ["dump", str(source), str(real / "out")],
        ["quick", str(source), str(real / "phase" / "q"), str(base)],
    ):
        argv = ["--root", str(tmp_path / "root"), "--wait", "0", *command]
        assert _within(30, lambda a=argv: _cli(proof_kit, a)) == 2
        assert "real cache" in capsys.readouterr().err
    assert _listing(real) == before
    assert not (tmp_path / "root").exists()  # refused before the private cache is made


def test_duck_build_refuses_a_database_in_the_real_cache(tmp_path, monkeypatch, capsys):
    """``duck-build`` writes beside the dump or to ``--out``: refused in the real cache
    before ``uv`` runs (here a dummy ``uv`` that would write there)."""
    from mtg_utils import proof_kit

    real = _real_home(tmp_path, monkeypatch)
    uv = tmp_path / "uv"
    uv.write_text(
        '#!/bin/sh\nfor a in "$@"; do case $a in /*) [ -d "$a" ] && '
        'touch "$a/dump.duckdb";; esac; done\n'
    )
    uv.chmod(0o755)
    monkeypatch.setattr(shutil, "which", lambda _name: str(uv))
    dump_in_real = make_dump(real / "a-dump")
    elsewhere = make_dump(tmp_path / "elsewhere")
    before = _listing(real)
    for rest in (
        [str(dump_in_real)],
        [str(elsewhere), "--out", str(real / "x.duckdb")],
        [str(elsewhere), f"--out={real / 'x.duckdb'}"],
    ):
        argv = ["--root", str(tmp_path / "root"), "duck-build", *rest]
        assert _cli(proof_kit, argv) == 2
        assert "real cache" in capsys.readouterr().err
    assert _listing(real) == before
    assert _cli(proof_kit, ["--root", str(tmp_path / "root"), "duck-build",
                            str(elsewhere)]) == 0  # fmt: skip
    assert (elsewhere / "dump.duckdb").exists()  # the dummy ran: outside, allowed


def test_a_link_planted_in_a_private_cache_is_refused(tmp_path, monkeypatch):
    """The verifier's planted ``AllPrintings.json.idx.pkl.tmp``: code opening it to
    write would write THROUGH it into the real sidecar."""
    real = _real_home(tmp_path, monkeypatch)
    (real / "mtgjson" / "AllPrintings.json.idx.pkl").write_text("the real sidecar")
    cache = tmp_path / "cache"
    kit_cache.prepare(cache)
    assert _kit_guard.refusal(str(cache)) is None
    planted = cache / "mtgjson" / "AllPrintings.json.idx.pkl.tmp"
    planted.symlink_to(real / "mtgjson" / "AllPrintings.json.idx.pkl")
    assert f"{planted} is a symbolic link the kit did not make" in (
        _kit_guard.refusal(str(cache))
    )
    with pytest.raises(kit_cache.CacheError, match="did not make"):
        kit_cache.prepare(cache)
    planted.unlink()
    deep = cache / "scryfall" / "lookup"  # a folder the guard does not list
    deep.mkdir(parents=True)
    (deep / "x.json").symlink_to(real / "mtgjson" / "AllPrintings.json")
    with pytest.raises(kit_cache.CacheError, match="did not make"):
        kit_cache.prepare(cache)  # prepare walks every folder
    (deep / "x.json").unlink()
    (cache / "scryfall-linked").symlink_to(real)
    with pytest.raises(kit_cache.CacheError, match="did not make"):
        kit_cache.prepare(cache)
    (cache / "scryfall-linked").unlink()
    # the links prepare itself makes (where a hard link is impossible) are allowed
    bulk = cache / "mtgjson" / "AllPrintings.json"
    bulk.unlink()
    bulk.symlink_to(real / "mtgjson" / "AllPrintings.json")
    kit_cache.prepare(cache)
    assert _kit_guard.refusal(str(cache)) is None
    bulk.unlink()
    bulk.symlink_to(real / "mtgjson" / "AllPricesToday.json")  # another file's name
    assert "did not make" in _kit_guard.refusal(str(cache))


# ------------------------------------------------------------------ an interrupt (fix round 2)

INTERRUPT_PARENT = """
import signal, sys
from pathlib import Path
from mtg_utils._proof_kit import dump, lock
# a parent started from a job run in the background inherits SIGINT ignored, and
# Python then installs no Ctrl-C handler: the test is of the kit's reaction to the
# usual disposition, so it sets that one
signal.signal(signal.SIGINT, signal.default_int_handler)
tmp, workers, source = map(Path, sys.argv[1:4])
dump.WORKERS = workers
dump.GRACE_SECONDS = 20
out = tmp / "out"
(out / ".tmp").mkdir(parents=True)
run = dump._Run(source, out, tmp / "cache")
def steps(*names):
    return [((n + ".out",), n + ".py", (str(out / ".tmp" / (n + ".out")),))
            for n in names]
with dump.stop_on_signals():
    try:
        with lock.held(lock.lock_path(lock.DUMP_LOCK), "interrupt test"):
            dump._side_by_side(
                lambda: run.track(steps("slow1", "next1")),
                lambda: run.track(steps("slow2", "next2")),
            )
            if not run.failed:
                (out / "DONE").write_text("done\\n")
    except KeyboardInterrupt:
        sys.exit(130)
"""
SLEEPER = """
import os, signal, sys, time
from pathlib import Path
name = Path(sys.argv[0]).stem
signal.signal(signal.SIGTERM, signal.SIG_IGN)  # ends on its own, a while later
Path(sys.argv[1]).parent.parent.parent.joinpath(f"started-{name}").write_text(
    str(os.getpid()))
time.sleep(float(os.environ.get("SLEEP", "0")))
Path(sys.argv[1]).write_text(name)
"""


def _gone(pid: int, seconds: float = 30) -> bool:
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        try:
            os.kill(pid, 0)
        except ProcessLookupError:
            return True
        time.sleep(0.05)
    return False


@pytest.mark.parametrize("sig", [signal.SIGINT, signal.SIGTERM, None])
def test_an_interrupt_keeps_the_lock_and_starts_nothing(tmp_path, monkeypatch, sig):
    """Dummy sleeping workers (never a real one) under the kit's own ``held``,
    ``_side_by_side`` and ``run_worker``: a signal to the parent while two workers
    run leaves the lock held while they run, starts no further worker, writes no DONE,
    exits non-zero, and the lock is free once the workers have exited; a normal finish
    frees it."""
    workers = tmp_path / "sleepers"
    workers.mkdir()
    for n in ("slow1", "slow2", "next1", "next2"):
        (workers / f"{n}.py").write_text(SLEEPER)
    source = _fake_source(tmp_path)
    # long enough that a probe started on a loaded machine still finds the workers
    # (and so the lock) alive
    monkeypatch.setenv("SLEEP", "12" if sig else "0")
    lock = kit_lock.lock_path(kit_lock.DUMP_LOCK)
    parent = subprocess.Popen(
        [sys.executable, "-c", INTERRUPT_PARENT, str(tmp_path), str(workers),
         str(source)],
    )  # fmt: skip
    try:
        if sig is None:
            assert parent.wait(timeout=60) == 0
            assert (tmp_path / "out" / "DONE").exists()
            assert (tmp_path / "started-next1").exists()
            assert not _lock_is_held(lock)
            return
        deadline = time.monotonic() + 30
        while not all((tmp_path / f"started-slow{i}").exists() for i in (1, 2)):
            assert time.monotonic() < deadline, "the workers never started"
            assert parent.poll() is None
            time.sleep(0.05)
        pids = [int((tmp_path / f"started-slow{i}").read_text()) for i in (1, 2)]
        parent.send_signal(sig)
        time.sleep(0.5)
        assert _lock_is_held(lock)  # the workers still run, and hold it
        assert parent.wait(timeout=60) != 0
        # the parent ended its workers (or waited for them) before it exited
        assert all(_gone(pid, 2) for pid in pids)
        assert not _lock_is_held(lock)  # free once the last worker exited
        assert not (tmp_path / "started-next1").exists()  # no step started after
        assert not (tmp_path / "started-next2").exists()
        assert not (tmp_path / "out" / "DONE").exists()
    finally:
        if parent.poll() is None:
            parent.kill()
            parent.wait()


# invariant: the fake kit holds one more file; what it shows holds on the base too
def test_a_stopped_run_starts_no_worker(fake_kit, tmp_path, monkeypatch):
    """Once the stop flag is set, no step and no worker starts, and no DONE is
    written."""
    source, cache = fake_kit
    monkeypatch.setattr(kit_dump, "_STOP", threading.Event())
    kit_dump._STOP.set()
    out = tmp_path / "out"
    assert kit_dump.dump(source, out, cache) == kit_dump.FAILED
    assert not (out / "DONE").exists()
    assert not (out / "pool.log").exists()  # no worker ran
    log = tmp_path / "w.log"
    assert kit_dump.run_worker(source, "poolall.py", [], log, cache) == (
        kit_dump.STOPPED
    )
    assert not log.read_text().count("done")
    # each layer on its own: a track starts no step, a step starts no worker
    run = kit_dump._Run(source, tmp_path / "out2", cache)
    (run.out / ".tmp").mkdir(parents=True)
    called = []
    monkeypatch.setattr(run, "step", lambda *a: called.append(a))
    run.track([(("pool.json",), "poolall.py", ("x",))])
    assert called == []
    assert run.failed
    run = kit_dump._Run(source, tmp_path / "out3", cache)
    (run.out / ".tmp").mkdir(parents=True)
    assert run.step(("pool.json",), "poolall.py", str(run.tmp / "pool.json")) is False
    assert not (run.out / "pool.log").exists()  # not even its log was opened


# ------------------------------------------------------------------ the survivors (fix round 2)


def test_cleanup_never_walks_the_roots_cache(tmp_path):
    root = _cleanup_root(tmp_path)
    in_cache = make_dump(root / "cache" / "dump-c")
    said = []
    assert kit_cleanup.cleanup(root, [root], delete=True, say=said.append) == 0
    assert (in_cache / "pool.json").exists()
    assert not any("dump-c" in s for s in said)
    assert not (root / "cache-like" / "dump-1").exists()  # the walk did run


@pytest.mark.parametrize("change", ["keep", "no-longer-a-dump"])
def test_cleanup_checks_each_folder_again_before_removing_it(
    tmp_path, monkeypatch, change
):
    root = _cleanup_root(tmp_path)
    listed = kit_cleanup.targets

    def then_changed(*a, **kw):
        out, keep, kept = listed(*a, **kw)
        for d in out:  # changed after the listing
            if change == "keep":
                (d / kit_cleanup.KEEP).write_text("")
            else:
                (d / "MADE").unlink()
        return out, keep, kept

    monkeypatch.setattr(kit_cleanup, "targets", then_changed)
    said = []
    rc = kit_cleanup.cleanup(root, [root / "cache-like"], delete=True, say=said.append)
    assert rc == 2
    assert "changed since it was listed" in said[-1]
    for d in ("dump-1", "dump-2"):
        assert (root / "cache-like" / d / "pool.json").exists()


def test_adopt_with_no_checkout_refuses_a_folder_with_a_commit(tmp_path, monkeypatch):
    monkeypatch.setattr(kit_adopt, "kithash", lambda: "NEWKIT")
    root = tmp_path / "root"
    proof_old = make_dump(tmp_path / "p-old", kithash="OLDKIT", data="OLDDATA")
    proof_new = make_dump(tmp_path / "p-new", kithash="NEWKIT", data="NEWDATA")
    assert kit_adopt.prove(root, proof_old, proof_new, lambda _m: None) == 0
    old = make_dump(tmp_path / "old" / "tree", kithash="OLDKIT", data="OLDDATA")
    (old / "COMMIT").write_text("0" * 40 + "\n")
    said = []
    assert kit_adopt.adopt(root, old, said.append) == 2  # no checkout: no tree known
    assert "unknown to the checkout" in said[-1]
    assert not (root / "baselines" / "tree").exists()


def test_a_scoring_run_hands_its_lock_to_every_process(tmp_path, monkeypatch):
    """Every process a scoring run starts (but git's own) holds the scoring lock's
    descriptor. Nothing runs: the processes are recorded, their outputs faked."""
    _real_home(tmp_path, monkeypatch)
    repo, sha, _tree = _repo(tmp_path)
    audit = repo / "docs" / "plans" / "precon-audit"
    audit.mkdir(parents=True)
    (audit / "diffswaps.py").write_text("")
    root = tmp_path / "score"
    for s in kit_score.SETS:
        (root / "roots" / s / "decks").mkdir(parents=True)
        for f in (f"misses-{s}-N1.json", f"sb-{s}-N1.json"):
            (root / f).write_text("{}")
    (root / "roots" / "brawl" / "decks").mkdir(parents=True)  # the optional fourth set
    lock = kit_lock.lock_path(kit_lock.SCORE_LOCK)
    real_run = subprocess.run
    seen: list[tuple[str, bool]] = []

    def recorded(cmd, *a, **kw):
        if cmd[0] == "git":
            return real_run(cmd, *a, **kw)
        inodes = {os.fstat(fd).st_ino for fd in kw.get("pass_fds", ())}
        seen.append((" ".join(map(str, cmd)), lock.stat().st_ino in inodes))
        if any(str(c).endswith("misses.py") for c in cmd):
            Path(cmd[-3], "misses.json").write_text(
                "{}"
            )  # [.., shim, misses, root, ..]
        return subprocess.CompletedProcess(cmd, 0, "", "")

    monkeypatch.setattr(kit_score.subprocess, "run", recorded)
    run = kit_score.Run(root, repo, "full", "K1", sha, "N1", say=lambda _m: None)
    with kit_lock.held(lock, "scoring"):
        assert run.go() == 0
    assert (
        len(seen) >= 3 + 3 + 3 + 3 + 1 + 1
    )  # ci, index, misses (+ brawl), boards, diffs
    assert [c for c, has in seen if not has] == []


# invariant: the fake kit holds one more file; what it shows holds on the base too
def test_baseline_refuses_a_root_holding_the_real_cache(fake_kit, tmp_path, capsys):
    from mtg_utils._proof_kit.sources import baseline

    _source, cache = fake_kit
    repo, sha, _tree = _repo(tmp_path)
    home = tmp_path / "home"
    before = _listing(home)
    assert baseline(repo, sha, home, cache) == kit_dump.REFUSED
    assert "holds the real cache" in capsys.readouterr().err
    assert _listing(home) == before


# ------------------------------------------------------------------ the gate and the land
COVERAGE_TEXT = """## Coverage (the played pool: 100 cards)
| pool | covered | the land drop | partly | unread | other |
|---|---|---|---|---|---|
| nonland, cards (80) | 29.2% (23) | 0.0% (0) | 10.0% (8) | 60.8% (49) | 0.0% (0) |
| nonland, play-weighted | 35.5% | 0.0% | 9.0% | 55.5% | 0.0% |

## Against the other dump
covered +1
"""
CI_TEXT = "All checks passed!\n" + "".join(
    f"1200 passed in 9s\n== {s} done\n" for s in kit_score.SUITES
)


class FakeMachine:
    """Hooks for a gate that touches nothing: records every call in order."""

    def __init__(self, tmp_path: Path, **kw) -> None:
        from mtg_utils._proof_kit import gate as kit_gate

        self.calls: list = []
        self.kw = kw
        self.dump_attempts = 0
        self.slept: list[float] = []
        self.copy_state: tuple[str, int, list[str]] = ("abc123", 1, [])
        self.hooks = kit_gate.Hooks(
            frozen_state=lambda _w: self.copy_state,
            freeze=self.freeze,
            dump=self.dump,
            run=self.run,
            ci=self.ci,
            sleep=self.slept.append,
            now=lambda: "NOW",
            free=lambda: "30Gi",
            tree_hash=lambda _w: kw.get("tree", "S1"),
            main_short=lambda _repo: "deadbee",
        )
        self.plan = kit_gate.Plan(
            head="abc123",
            outputs=tmp_path / "out",
            baseline=make_dump(tmp_path / "base"),
            repo=tmp_path / "repo",
            review_copy=tmp_path / "review",
            pool=tmp_path / "pool.csv",
            **kw.get("plan", {}),
        )

    def freeze(self, copy, head):
        self.calls.append(("freeze", copy.name, head))
        return self.kw.get("freeze", True)

    def dump(self, head, out):
        self.calls.append(("dump", head))
        self.copy_state = self.kw.get("during_dump", self.copy_state)
        print(f"dump of {head} said this")
        print("and this on stderr", file=sys.stderr)
        self.dump_attempts += 1
        fail = self.kw.get("dump_fail", 0)
        if self.dump_attempts <= self.kw.get("locked", 0):
            raise kit_lock.LockTimeout("held by another run")
        if self.dump_attempts <= fail:
            make_dump(out, done=False)
            return 1
        make_dump(out, **self.kw.get("dump_args", {}))
        return 0

    def run(self, cmd, cwd, log, env=None):
        which = cmd[3] if cmd[2] == "proof-kit" else cmd[2]
        self.calls.append(
            ("run", which, cwd.parts[-2:], (env or {}).get("PYTHONHASHSEED"))
        )
        log.write_text(COVERAGE_TEXT if which == "coverage" else "done\n")
        return self.kw.get("run_rc", {}).get(which, 0)

    def ci(self, tree, log):
        self.calls.append(("ci", tree.name))
        self.copy_state = self.kw.get("during_ci", self.copy_state)
        log.write_text(self.kw.get("ci_text", CI_TEXT))


@pytest.mark.parametrize("there", [True, False])
def test_the_gate_reads_limiteds_meter_from_limiteds_pool(tmp_path, monkeypatch, there):
    from mtg_utils._proof_kit import gate as kit_gate

    pool = tmp_path / "limited-pool.jsonl"
    if there:
        pool.write_text("{}\n")
    monkeypatch.setattr(kit_gate, "LIMITED_POOL", pool)
    m = FakeMachine(tmp_path)
    seen: list[list[str]] = []

    def run(cmd, cwd, log, env=None):
        rc = m.run(cmd, cwd, log, env)
        if "--board" in cmd and str(pool) in cmd:
            seen.append(cmd[cmd.index("--board") :])
            if not pool.exists():
                return 1
            log.write_text("READ (nonland): 80.0% of play (8 of 10 cards)\n")
        return rc

    hooks = dataclasses.replace(m.hooks, run=run)
    code = kit_gate.gate(m.plan, hooks, lambda _s: None)
    doc = json.loads((tmp_path / "out" / "gate-abc123.json").read_text())
    assert seen == [["--board", "limited", "--summary"]]
    if there:
        assert code == 0
        assert doc["coverage"]["meter_limited"] == [
            "READ (nonland): 80.0% of play (8 of 10 cards)"
        ]
    else:
        assert code == kit_gate.FAILED
        assert doc["failed_step"] == "coverage"


def test_the_gate_runs_every_step_in_order_and_saves_text_and_json(tmp_path):
    from mtg_utils._proof_kit import gate as kit_gate

    m = FakeMachine(tmp_path, plan={"score": ("N1", "N0")})
    said: list[str] = []
    assert kit_gate.gate(m.plan, m.hooks, said.append) == 0
    assert m.calls.count(("ci", "review")) == 1  # beside the dump
    calls = [c for c in m.calls if c[0] != "ci"]
    assert [c[:2] for c in calls] == [
        ("freeze", "review"),
        ("dump", "abc123"),
        ("run", "coverage-rows"),
        ("run", "coverage-rows"),
        ("run", "coverage"),
        ("run", "coverage"),  # limited's meter
        ("run", "precon-score"),
    ]
    # the slice's own kit, in the frozen copy's mtg-utils, for the coverage steps
    assert calls[2][2] == ("review", "mtg-utils")
    assert calls[4][3] == calls[5][3] == "0"  # PYTHONHASHSEED, as the script ran it
    out = tmp_path / "out"
    text = (out / "coordinator-gate-abc123.txt").read_text().splitlines()
    assert text[0].startswith("# coordinator's merge gate for abc123 on main deadbee")
    assert text[-1] == "## done NOW"
    assert "dump rc=0 (tries 1)" in text
    assert "verdict rc=0" in text
    assert any(
        x.endswith("VERDICT: nothing the tuner reads moved (no scoring run needed)")
        for x in text
    )
    assert any(x.startswith("FAMILY VALUES") or ":FAMILY VALUES" in x for x in text)
    assert "dump SRCHASH S1" in text
    assert "coverage-rows rc=0" in text
    assert "coverage-rows --board limited rc=0" in text
    assert "ci rc=0" in text
    for f in ("verdict-abc123.txt", "coverage-abc123.txt", "ci-abc123.log",
              "coverage-rows-abc123.log", "precon-quick-N1.log"):  # fmt: skip
        assert (out / f).exists(), f
    doc = json.loads((out / "gate-abc123.json").read_text())
    assert set(doc) >= {"head", "ok", "exit", "failed_step", "baseline", "steps",
                        "verdict", "coverage", "ci", "source_stamp", "main"}  # fmt: skip
    assert doc["ok"] is True
    assert doc["failed_step"] is None
    assert [s["name"] for s in doc["steps"]] == [
        "dump", "verdict", "source stamp", "coverage rows", "coverage", "ci",
        "precon-score",
    ]  # fmt: skip
    assert all(set(s) == {"name", "rc", "seconds", "lines"} for s in doc["steps"])
    v = doc["verdict"]
    assert v["proof_valid"] is True
    assert v["nothing_the_tuner_reads_moved"] is True
    assert v["tuner_read_moved"] is False
    assert v["verdict_line"].startswith("VERDICT: nothing the tuner reads moved")
    assert v["family_values"][0].startswith("FAMILY VALUES: cards differing 0")
    assert doc["coverage"]["headline"]["nonland, play-weighted"]["covered"] == "35.5%"
    assert doc["coverage"]["headline"]["nonland, cards (80)"]["covered"] == "29.2% (23)"
    assert doc["ci"]["passed"] == [1200] * len(kit_score.SUITES)
    assert doc["ci"]["failed"] == []
    assert doc["source_stamp"]["same"] is True
    assert any(s.startswith("dump rc=0") for s in said)


RUFF_FAIL = (
    "src/a.py:1:1: F401 unused import\nFound 3 errors.\n"
    "[*] 3 fixable with the `--fix` option."
)


def _ci_log_with_a_failing_ruff(tmp_path, monkeypatch) -> Path:
    """``score.ci_checks`` over a fake machine where only ``ruff check`` exits 1."""

    def fake(cmd, *_a, **_kw):
        if cmd[:3] == ["uv", "run", "ruff"] and cmd[3] == "check":
            return subprocess.CompletedProcess(cmd, 1, RUFF_FAIL, "")
        if cmd[3:5] == ["format", "--check"]:
            return subprocess.CompletedProcess(cmd, 0, "9 files already formatted", "")
        return subprocess.CompletedProcess(cmd, 0, "1200 passed in 9s", "")

    monkeypatch.setattr(kit_score.subprocess, "run", fake)
    log = tmp_path / "ci.log"
    kit_score.ci_checks(tmp_path, log)
    return log


def test_ci_checks_says_a_failing_command_failed_and_keeps_its_last_lines(
    tmp_path, monkeypatch
):
    text = _ci_log_with_a_failing_ruff(tmp_path, monkeypatch).read_text()
    assert "!! uv run ruff check src/ ../tests/ FAILED (exit 1)" in text
    assert "Found 3 errors." in text
    assert "[*] 3 fixable with the `--fix` option." in text
    assert text.count("!!") == 1  # only the one that failed
    assert "9 files already formatted" in text  # a success prints as it did


def test_the_gate_fails_its_ci_step_on_a_non_zero_exit_and_names_it(
    tmp_path, monkeypatch
):
    from mtg_utils._proof_kit import gate as kit_gate

    (tmp_path / "x").mkdir()
    log = _ci_log_with_a_failing_ruff(tmp_path / "x", monkeypatch)
    ci_text = log.read_text() + "".join(f"== {s} done\n" for s in kit_score.SUITES)
    m = FakeMachine(tmp_path, ci_text=ci_text)
    assert kit_gate.gate(m.plan, m.hooks, lambda _s: None) == kit_gate.FAILED
    out = tmp_path / "out"
    doc = json.loads((out / "gate-abc123.json").read_text())
    assert doc["ok"] is False
    assert doc["failed_step"] == "ci"
    assert doc["ci"]["failed"] == ["uv run ruff check src/ ../tests/ FAILED (exit 1)"]
    text = (out / "coordinator-gate-abc123.txt").read_text()
    assert "ci rc=1" in text
    assert "Found 3 errors." in text
    assert "would be reformatted" not in text
    # ruff format's own failure line reads as bad too
    assert kit_gate.CI_BAD.search("1 file would be reformatted")
    assert doc["steps"][-1]["name"] == "ci"  # nothing ran after it


def test_the_gate_refuses_a_copy_it_cannot_freeze_and_a_missing_baseline(tmp_path):
    from mtg_utils._proof_kit import gate as kit_gate

    m = FakeMachine(tmp_path, freeze=False)
    said: list[str] = []
    assert kit_gate.gate(m.plan, m.hooks, said.append) == kit_gate.REFUSED
    assert said == [f"cannot freeze {m.plan.review_copy} at abc123"]
    assert [c[0] for c in m.calls] == ["freeze"]
    assert not (tmp_path / "out").exists()
    m2 = FakeMachine(tmp_path / "two")
    m2.plan.baseline = tmp_path / "no-such-baseline"
    assert kit_gate.gate(m2.plan, m2.hooks, said.append) == kit_gate.REFUSED
    assert m2.calls == []  # nothing frozen, nothing dumped


def test_the_gate_waits_out_a_held_lock_and_says_so(tmp_path):
    from mtg_utils._proof_kit import gate as kit_gate

    m = FakeMachine(tmp_path, locked=2)
    assert kit_gate.gate(m.plan, m.hooks, lambda _s: None) == 0
    assert m.slept == [kit_gate.RETRY_SLEEP, kit_gate.RETRY_SLEEP]
    text = (tmp_path / "out" / "coordinator-gate-abc123.txt").read_text()
    assert "dump try 1 lock: held by another run" in text
    assert "dump try 2 lock: held by another run" in text
    assert "dump rc=0 (tries 3)" in text


def test_the_gate_gives_up_after_its_tries(tmp_path):
    from mtg_utils._proof_kit import gate as kit_gate

    m = FakeMachine(tmp_path, locked=99, plan={"tries": 3})
    assert kit_gate.gate(m.plan, m.hooks, lambda _s: None) == kit_gate.FAILED
    assert m.dump_attempts == 3
    doc = json.loads((tmp_path / "out" / "gate-abc123.json").read_text())
    assert doc["failed_step"] == "dump"
    assert doc["ok"] is False
    assert [c[0] for c in m.calls if c[0] != "ci"] == ["freeze", *["dump"] * 3]
    assert m.calls.count(("ci", "review")) == 1  # waited for, though the dump failed


def test_a_dump_that_failed_after_stamping_is_not_retried_and_stops_the_gate(tmp_path):
    from mtg_utils._proof_kit import gate as kit_gate

    m = FakeMachine(tmp_path, dump_fail=1)
    assert kit_gate.gate(m.plan, m.hooks, lambda _s: None) == kit_gate.FAILED
    assert m.dump_attempts == 1
    assert m.slept == []
    out = tmp_path / "out"
    text = (out / "coordinator-gate-abc123.txt").read_text().splitlines()
    assert "dump rc=1 (tries 1)" in text
    assert "## FAILED at step dump: the gate stopped" in text
    assert text[-1] == "## done NOW"  # the file still ends as a finished gate's does
    assert not (out / "verdict-abc123.txt").exists()  # no later step ran
    assert [c[0] for c in m.calls if c[0] != "ci"] == ["freeze", "dump"]
    assert m.calls.count(("ci", "review")) == 1


@pytest.mark.parametrize(
    ("kw", "failed"),
    [
        ({"tree": "OTHER"}, "source stamp"),
        ({"run_rc": {"coverage-rows": 1}}, "coverage rows"),
        ({"run_rc": {"coverage": 2}}, "coverage"),
        ({"ci_text": "1 failed, 3 passed in 2s\n"}, "ci"),
        ({"ci_text": CI_TEXT + "Would reformat: a.py\n"}, "ci"),
        ({"run_rc": {"precon-score": 1}, "plan": {"score": ("N1", "N0")}}, "precon-score"),
    ],
)  # fmt: skip
def test_a_failed_step_stops_the_gate_and_names_itself(tmp_path, kw, failed):
    from mtg_utils._proof_kit import gate as kit_gate

    m = FakeMachine(tmp_path, **kw)
    assert kit_gate.gate(m.plan, m.hooks, lambda _s: None) == kit_gate.FAILED
    out = tmp_path / "out"
    doc = json.loads((out / "gate-abc123.json").read_text())
    assert doc["failed_step"] == failed
    assert doc["steps"][-1]["name"] == failed  # nothing ran after it
    text = (out / "coordinator-gate-abc123.txt").read_text().splitlines()
    assert f"## FAILED at step {failed}: the gate stopped" in text
    assert text[-1] == "## done NOW"


def test_a_verdict_that_reads_proof_not_valid_ends_the_gate_with_three(tmp_path):
    from mtg_utils._proof_kit import gate as kit_gate

    m = FakeMachine(tmp_path, dump_args={"kithash": "K2"})
    assert kit_gate.gate(m.plan, m.hooks, lambda _s: None) == kit_gate.NOT_VALID
    doc = json.loads((tmp_path / "out" / "gate-abc123.json").read_text())
    assert doc["verdict"]["proof_valid"] is False
    assert [s["name"] for s in doc["steps"]][-1] == "ci"  # every step ran
    assert doc["failed_step"] is None


def test_a_tuner_read_move_is_a_field_not_a_failure(tmp_path):
    from mtg_utils._proof_kit import gate as kit_gate

    m = FakeMachine(tmp_path, dump_args={"values": {CARDS[0]: 2.0}})
    assert kit_gate.gate(m.plan, m.hooks, lambda _s: None) == 0
    v = json.loads((tmp_path / "out" / "gate-abc123.json").read_text())["verdict"]
    assert v["tuner_read_moved"] is True
    assert v["proof_valid"] is True


class FakeLand:
    def __init__(self, tmp_path: Path, trees=None, **kw) -> None:
        from mtg_utils._proof_kit import gate as kit_gate

        self.calls: list = []
        self.kw = kw
        self.root = tmp_path / "root"
        (self.root / "baselines" / "old-tree").mkdir(parents=True)
        self.out = tmp_path / "out"
        make_dump(self.out / "gate-dump-abc123")
        (self.out / "coverage-abc123.txt").write_text(COVERAGE_TEXT)
        (self.out / "gate-abc123.json").write_text(json.dumps({"exit": 0, "ok": True}))
        self.kept = tmp_path / "kept"
        self.trees = trees or {"HEAD": "T1", "abc123": "T1"}
        self.said: list[str] = []
        self.hooks = kit_gate.LandHooks(
            tree_of=lambda _repo, rev: self.trees.get(rev, ""),
            clone=self.clone,
            sync=lambda _repo: self.call("sync", 0),
            register=lambda: self.call("register", self.kw.get("register", 0)),
            duck_build=lambda p: self.call("duck", self.kw.get("duck", 0), p.name),
            remove=lambda t: self.call("remove", 0, t),
            kithash=lambda: "K1",  # make_dump's stamp
            say=self.said.append,
        )

    def call(self, name, rc, *arg):
        self.calls.append((name, *arg))
        return rc

    def clone(self, src, dst):
        self.calls.append(("clone", src.name, dst.name))
        shutil.copytree(src, dst)

    def land(self, **kw):
        from mtg_utils._proof_kit import gate as kit_gate

        return kit_gate.land(
            "abc123",
            self.out,
            repo=self.out,
            root=self.root,
            coverage_kept=self.kept,
            hooks=self.hooks,
            **kw,
        )


def test_land_refuses_unless_main_holds_the_gated_trees_source(tmp_path):
    from mtg_utils._proof_kit import gate as kit_gate

    ld = FakeLand(tmp_path, trees={"HEAD": "T2", "abc123": "T1"})
    assert ld.land() == kit_gate.REFUSED
    assert ld.calls == []  # nothing copied, registered or removed
    assert (ld.out / "gate-dump-abc123").is_dir()
    assert not (ld.root / "baselines" / "T2").exists()
    gone = FakeLand(tmp_path / "x", trees={"HEAD": "", "abc123": ""})
    assert gone.land() == kit_gate.REFUSED


def test_land_refuses_a_baseline_that_exists_and_a_missing_dump(tmp_path):
    from mtg_utils._proof_kit import gate as kit_gate

    ld = FakeLand(tmp_path)
    (ld.root / "baselines" / "T1").mkdir()
    assert ld.land() == kit_gate.REFUSED
    assert ld.calls == []
    nodump = FakeLand(tmp_path / "y")
    shutil.rmtree(nodump.out / "gate-dump-abc123")
    assert nodump.land() == kit_gate.REFUSED


def test_land_copies_registers_builds_and_removes_only_what_it_is_told(tmp_path):
    from mtg_utils._proof_kit import gate as kit_gate

    ld = FakeLand(tmp_path)
    (ld.root / "baselines" / "keep-me").mkdir()
    assert ld.land(remove=["old-tree"]) == kit_gate.OK
    assert [c[0] for c in ld.calls] == ["clone", "sync", "register", "duck", "remove"]
    assert ld.calls[-1] == ("remove", "old-tree")
    assert ld.calls[3] == ("duck", "T1")
    assert (ld.root / "baselines" / "T1" / "DONE").exists()  # the dump is the baseline
    assert not (ld.out / "gate-dump-abc123").exists()  # moved, not copied twice
    assert (ld.kept / "coverage-T1.txt").read_text() == COVERAGE_TEXT
    assert (ld.root / "baselines" / "keep-me").is_dir()  # never named: never touched


def test_the_gate_saves_the_dumps_output_as_a_log(tmp_path):
    from mtg_utils._proof_kit import gate as kit_gate

    m = FakeMachine(tmp_path)
    assert kit_gate.gate(m.plan, m.hooks, lambda _s: None) == 0
    log = (tmp_path / "out" / "gate-dump-abc123.log").read_text()
    assert "dump of abc123 said this" in log
    assert "and this on stderr" in log


def test_land_refuses_a_remove_naming_the_tree_it_just_landed(tmp_path):
    from mtg_utils._proof_kit import gate as kit_gate

    ld = FakeLand(tmp_path)
    assert ld.land(remove=["old-tree", "T1"]) == kit_gate.REFUSED
    assert ld.calls == []  # nothing cloned, registered or removed
    assert (ld.out / "gate-dump-abc123").is_dir()
    assert any("T1" in x and "just landed" in x for x in ld.said)
    byfolder = FakeLand(tmp_path / "z")
    assert byfolder.land(remove=[str(byfolder.root / "baselines" / "T1")]) == (
        kit_gate.REFUSED
    )


@pytest.mark.parametrize(
    ("spoil", "line"),
    [
        (lambda d, _o: (d / "DONE").unlink(), "has no DONE"),
        (lambda d, _o: (d / "KITHASH").write_text("OTHER\n"), "KITHASH"),
        (lambda _d, o: (o / "gate-abc123.json").unlink(), "gate-abc123.json"),
        (
            lambda _d, o: (o / "gate-abc123.json").write_text('{"exit": 1}'),
            "exit 1",
        ),
    ],
)
def test_land_checks_the_gate_dump_before_it_clones_anything(tmp_path, spoil, line):
    from mtg_utils._proof_kit import gate as kit_gate

    ld = FakeLand(tmp_path)
    spoil(ld.out / "gate-dump-abc123", ld.out)
    assert ld.land() == kit_gate.REFUSED
    assert ld.calls == []  # not cloned, not registered
    assert (ld.out / "gate-dump-abc123").is_dir()  # not removed
    assert not (ld.root / "baselines" / "T1").exists()
    assert any(line in x for x in ld.said), ld.said


def test_land_names_a_baseline_by_its_folder_too(tmp_path):
    ld = FakeLand(tmp_path)
    assert ld.land(remove=[str(ld.root / "baselines" / "old-tree")]) == 0
    assert ld.calls[-1] == ("remove", "old-tree")


@pytest.mark.parametrize(
    ("kw", "stops_before"),
    [({"register": 1}, "duck"), ({"duck": 1}, "remove")],
)
def test_land_stops_at_a_failed_step_and_removes_nothing(tmp_path, kw, stops_before):
    from mtg_utils._proof_kit import gate as kit_gate

    ld = FakeLand(tmp_path, **kw)
    assert ld.land(remove=["old-tree"]) == kit_gate.FAILED
    assert stops_before not in [c[0] for c in ld.calls]
    assert "remove" not in [c[0] for c in ld.calls]


def test_the_cli_takes_the_gate_and_the_land():
    from mtg_utils.proof_kit import parser

    a = parser().parse_args(
        ["gate", "abc", "/o", "/b", "--score", "N2", "N1", "--review-copy", "/r"]
    )
    assert (a.head, a.outputs, a.baseline, a.score, a.review_copy) == (
        "abc", "/o", "/b", ["N2", "N1"], "/r",
    )  # fmt: skip
    b = parser().parse_args(["land", "abc", "/o", "--remove", "x", "--remove", "y"])
    assert (b.head, b.outputs, b.remove) == ("abc", "/o", ["x", "y"])


@pytest.mark.parametrize(
    ("kw", "step", "what"),
    [
        (
            {"during_ci": ("fff000", 2, [])},
            "ci",
            "HEAD is fff000, not abc123; its HEAD reflog grew by 1",
        ),
        # switched away and back: the same HEAD, two more reflog entries
        ({"during_dump": ("abc123", 3, [])}, "dump", "its HEAD reflog grew by 2"),
        (
            {"during_ci": ("abc123", 1, ["M x.py"])},
            "ci",
            "tracked files changed: M x.py",
        ),
    ],
)
def test_the_gate_fails_when_its_frozen_copy_moves(tmp_path, kw, step, what):
    from mtg_utils._proof_kit import gate as kit_gate

    # ``--ci-after``: the step that names the move is then the one that did it
    m = FakeMachine(tmp_path, plan={"ci_after": True}, **kw)
    assert kit_gate.gate(m.plan, m.hooks, lambda _s: None) == kit_dump.FAILED
    out = tmp_path / "out"
    text = (out / "coordinator-gate-abc123.txt").read_text()
    assert f"the frozen copy moved during {step}: {what}" in text
    doc = json.loads((out / "gate-abc123.json").read_text())
    assert doc["ok"] is False
    assert doc["failed_step"] == step
    assert doc["frozen_copy_moved"] == {"step": step, "what": what}
    if step == "dump":  # the gate stops there
        assert [c[0] for c in m.calls] == ["freeze", "dump"]


def test_an_untouched_frozen_copy_passes_and_says_nothing(tmp_path):
    from mtg_utils._proof_kit import gate as kit_gate

    m = FakeMachine(tmp_path)
    assert kit_gate.gate(m.plan, m.hooks, lambda _s: None) == 0
    text = (tmp_path / "out" / "coordinator-gate-abc123.txt").read_text()
    assert "frozen copy" not in text


def test_the_frozen_state_is_read_from_git(tmp_path):
    from mtg_utils._proof_kit import gate as kit_gate

    repo, sha, _tree = _repo(tmp_path)
    head, n, changed = kit_gate.frozen_state(repo)
    assert (head.startswith(sha), changed) == (True, [])
    for args in (["checkout", "-q", "--detach"], ["checkout", "-q", "-"]):
        subprocess.run(["git", "-C", str(repo), *args], check=True)
    assert kit_gate.frozen_state(repo)[:2] == (head, n + 2)


def test_every_heavy_gate_command_runs_the_slices_own_kit_for_coverage():
    """The coverage steps are the frozen copy's own ``proof-kit`` (its registry rows)."""
    text = (kit_dump.HERE / "gate.py").read_text()
    assert '"coverage-rows"' in text
    assert "mu,\n" in text  # run in the copy's mtg-utils


def _records(dump: Path, *reprs: str) -> None:
    """The dump's need pages, a need for each of ``reprs``."""
    for fn in ("needs.json.gz", "needs-brawl.json.gz"):
        keys = [
            json.dumps([[["supplies_deaths", r, "[]"]], [], [], [], f"need {i}"])
            for i, r in enumerate(reprs)
        ]
        page = {"label": "x", "page": [CARDS[0], CARDS[1]], "values": {}}
        doc = {
            "commanders": {CARDS[2]: keys},
            "needs": dict.fromkeys(keys, page),
            "computed": 1,
            "entries": 1,
        }
        with gzip.open(dump / fn, "wt") as fh:
            json.dump(doc, fh, sort_keys=True)


def test_verdict_takes_a_new_field_at_its_one_value_out_of_the_need_keys(tmp_path):
    a, b = make_dump(tmp_path / "a"), make_dump(tmp_path / "b")
    _records(a, "(Wait(card='A, (b)', n=1),)", '(Wait(card="C\'s", n=2),)')
    _records(
        b,
        "(Wait(card='A, (b)', n=1, own=()),)",
        '(Wait(card="C\'s", n=2, own=()),)',
    )
    out = run_verdict(a, b)
    said = (
        "NEED PAGES (Commander board): Wait.own=() (head only) taken out of 2 need keys"
    )
    assert said in out
    assert any(
        ln.startswith(
            "NEED PAGES (Commander board): 2 needs; needs on one side only 0;"
        )
        and ln.endswith("commanders' need lists differ False")
        for ln in out
    )
    assert out[-1] == "VERDICT: nothing the tuner reads moved (no scoring run needed)"


def test_verdict_takes_out_a_field_that_stands_first_on_the_base(tmp_path):
    a, b = make_dump(tmp_path / "a"), make_dump(tmp_path / "b")
    _records(a, "Wait(old=1.0, card='A')")
    _records(b, "Wait(card='A')")
    assert any("(base only) taken out of 1 need keys" in ln for ln in run_verdict(a, b))
    assert run_verdict(a, b)[-1].startswith("VERDICT: nothing the tuner reads moved")


# invariant: a field that says two things is a difference, as before
def test_verdict_a_new_field_with_two_values_stays_a_difference(tmp_path):
    a, b = make_dump(tmp_path / "a"), make_dump(tmp_path / "b")
    _records(a, "Wait(card='A')", "Wait(card='B')")
    _records(b, "Wait(card='A', own=1)", "Wait(card='B', own=2)")
    out = run_verdict(a, b)
    assert not any("taken out" in ln for ln in out)
    assert "needs on one side only" in out[-1]


def test_verdict_names_the_cards_that_came_to_a_page_or_left_it(tmp_path):
    a = make_dump(tmp_path / "a")
    b = make_dump(tmp_path / "b", values={CARDS[0]: 0.0})
    said = f"NEED PAGES (Commander board): 1 cards came to a page or left one: {CARDS[0]} (came to 0, left 1)"
    assert said in run_verdict(a, b)
