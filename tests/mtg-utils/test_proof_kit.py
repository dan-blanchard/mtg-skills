"""The proof kit and the scoring runs (ADR-0072): the pure logic, on small synthetic dumps
in tmp dirs. Nothing here reads card data or a real cache: the workers that read the
card pool are replaced by fake scripts, and every "real" cache is a tmp HOME's.

Card names are fictional (synthetic records test machinery only, ADR-0056).
"""

from __future__ import annotations

import gzip
import importlib.util
import io
import json
import os
import subprocess
import sys
import textwrap
import time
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
            }
        )
    with gzip.open(d / "facts.jsonl.gz", "wt") as fh:
        for r in facts:
            fh.write(json.dumps(r, sort_keys=True) + "\n")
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
    assert "missing" in _kit_guard.refusal(str(private))  # the loader would fall back
    (private / "mtgjson").mkdir()
    (private / "mtgjson" / "AllPrintings.json").write_text("{}")
    assert "no other link" in _kit_guard.refusal(str(private))
    kit_cache.prepare(tmp_path / "linked")
    assert _kit_guard.refusal(str(tmp_path / "linked")) is None
    sym = tmp_path / "sym" / "mtgjson"
    sym.mkdir(parents=True)
    (sym / "AllPrintings.json").symlink_to(real / "mtgjson" / "AllPrintings.json")
    assert _kit_guard.refusal(str(tmp_path / "sym")) is None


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
    with kit_lock.held(path, "first"):
        assert "first" in path.read_text()
        with (
            pytest.raises(kit_lock.LockTimeout, match="first"),
            kit_lock.held(path, "second", wait=0.2, poll=0.05, say=said.append),
        ):
            pass
    assert said
    assert "first" in said[0]
    with kit_lock.held(path, "third", wait=0):
        assert "third" in path.read_text()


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
if name == "tablescan.py":
    outs = [outs[0] + ".txt", outs[0] + ".json"]
for o in outs[:1] if name == "needs_merge.py" else outs:
    open(o, "w").write(name + " " + " ".join(sys.argv[1:]) + "\\n")
print("done", name)
"""


def _fake_source(tmp_path: Path) -> Path:
    src = tmp_path / "tree" / "mtg-utils" / "src" / "mtg_utils"
    src.mkdir(parents=True, exist_ok=True)
    (src / "__init__.py").write_text("")
    (src / "a.py").write_text("A = 1\n")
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
        "needs.py",
        "needs_merge.py",
    ):
        (workers / f).write_text(FAKE_WORKER)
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
    "needs.json.gz",
    "needs-brawl.json.gz",
)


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


def test_a_quick_mode_dump_never_writes_done(fake_kit, tmp_path):
    source, cache = fake_kit
    out = tmp_path / "out"
    assert kit_dump.dump(source, out, cache, "quick") == 0
    assert not (out / "DONE").exists()
    assert not (out / "poolx.json").exists()
    assert not (out / "needs.json.gz").exists()


def test_a_failed_step_writes_no_done(fake_kit, tmp_path, monkeypatch):
    source, cache = fake_kit
    monkeypatch.setenv("FAKE_FAIL", "facts.py")
    out = tmp_path / "out"
    assert kit_dump.dump(source, out, cache) == kit_dump.FAILED
    assert not (out / "DONE").exists()
    assert not (out / "facts.jsonl.gz").exists()
    assert (out / "poolx.json").exists()  # the next step of its track still ran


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


def test_cleanup_lists_stamped_dumps_and_never_the_roots_cache(tmp_path):
    root = tmp_path / "root"
    make_dump(root / "baselines" / "keepme")
    make_dump(root / "baselines" / "oldtree")
    work = tmp_path / "slice"
    make_dump(work / "dump-1")
    (work / "notes.md").write_text("mine")
    said = []
    out, _kept = kit_cleanup.targets(
        root, [work, root], baselines=True, keep=["keepme"]
    )
    assert sorted(p.name for p in out) == ["dump-1", "oldtree"]
    kit_cleanup.cleanup(
        root, [work], baselines=True, keep=["keepme"], delete=True, say=said.append
    )
    assert not (work / "dump-1").exists()
    assert (work / "notes.md").exists()
    assert (root / "baselines" / "keepme").exists()
    assert not (root / "baselines" / "oldtree").exists()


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


def test_no_production_module_imports_the_kit():
    """The kit is audit-only: nothing but its two CLIs imports it."""
    src = REPO / "mtg-utils" / "src" / "mtg_utils"
    users = [
        p.relative_to(src).as_posix()
        for p in src.rglob("*.py")
        if "_proof_kit" not in p.parts
        and p.name not in ("proof_kit.py", "precon_score.py")
        and "_proof_kit" in p.read_text(errors="replace")
    ]
    assert users == []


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
