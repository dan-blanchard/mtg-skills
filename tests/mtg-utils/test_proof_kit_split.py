"""``--jobs=N`` of the kit's two long workers (``workers/_split.py``): the real worker
scripts, run by the kit's own runner over a fake target tree and a private cache in
``tmp_path``. No card data is read; card names are fictional (ADR-0056).
"""

from __future__ import annotations

import gzip
import os
import shutil
import textwrap
import threading
import time
from pathlib import Path

import pytest

from mtg_utils._proof_kit import coverage as kit_coverage
from mtg_utils._proof_kit import dump as kit_dump
from mtg_utils._proof_kit.workers import _kit_guard

WORKERS = ("values.py", "coverage.py")

# what the fake target does with a card is said in the card's name
CARD = """\
import os, time
from pathlib import Path


def act(name):
    seen = Path(os.environ["FAKE_SEEN"]) / str(os.getpid())
    seen.write_text(os.environ.get("http_proxy", ""))
    if "slow" in name:
        time.sleep(0.3)
    if "hang" in name:
        time.sleep(120)
    if "dies" in name:
        os._exit(9)
    if "quits" in name:
        raise SystemExit(0)
    if "bad" in name:
        raise ValueError(name)
"""
FAKE_TARGET = {
    "__init__.py": "",
    "fake_card.py": CARD,
    "card_pool.py": """\
        import os
        from types import SimpleNamespace


        class CardPool:
            @staticmethod
            def load(_):
                names = os.environ["FAKE_CARDS"].split(",")
                return SimpleNamespace(
                    by_name={n: {"name": n, "oracle_id": n} for n in names if n}
                )
        """,
    "_analysis/__init__.py": "",
    "_analysis/write_back.py": "def detach_all():\n    pass\n",
    "_analysis/value_readout.py": """\
        from types import SimpleNamespace

        from mtg_utils.fake_card import act


        def card_readout(card, board):
            act(card["name"])
            return SimpleNamespace(board=board, families=[], errors=[card["name"][:4]])
        """,
    "_analysis/links/__init__.py": "",
    "_analysis/links/impact.py": 'BOARDS = {"brawl": 1}\n',
    "_analysis/links/families.py": """\
        from mtg_utils.fake_card import act


        def card_row(card, *on):
            act(card["name"])
            return {"name": card["name"], "units": [card["name"]]}
        """,
}


@pytest.fixture
def kit(tmp_path, monkeypatch):
    home = tmp_path / "home"
    home.mkdir()
    monkeypatch.setenv("HOME", str(home))
    source = tmp_path / "source"
    for name, text in FAKE_TARGET.items():
        p = source / "mtg-utils" / "src" / "mtg_utils" / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(textwrap.dedent(text))
    cache = tmp_path / "cache"
    (cache / "mtgjson").mkdir(parents=True)
    (cache / _kit_guard.MARKER).write_text("")
    (tmp_path / "bulk").write_text("{}")
    os.link(tmp_path / "bulk", cache / "mtgjson" / "AllPrintings.json")

    def run(script, names, *args, out="out.gz"):
        seen = tmp_path / f"seen-{out}"
        seen.mkdir(exist_ok=True)
        monkeypatch.setenv("FAKE_CARDS", ",".join(names))
        monkeypatch.setenv("FAKE_SEEN", str(seen))
        log = tmp_path / f"{out}.log"
        rc = kit_dump.run_worker(
            source, script, [str(tmp_path / out), *args], log, cache
        )
        return rc, tmp_path / out, log.read_text(), seen

    return run


def _read(path: Path) -> bytes:
    with gzip.open(path, "rb") as fh:
        return fh.read()


def _lines(log: str) -> list[str]:
    """The log's ``BAD`` lines, then its last line without the seconds."""
    lines = log.splitlines()
    return [x for x in lines if x.startswith("BAD")] + [lines[-1].rsplit(" ", 1)[0]]


def _names(n: int) -> list[str]:
    # the first block is slow and the later ones are done before it: the order must
    # still be the cards'; "bad" cards raise their own error
    names = [f"Card {i:03d}" for i in range(n)]
    for i, word in ((0, "slow"), (5, "bad"), (70, "bad"), (199, "bad")):
        if i < n:
            names[i] += f" {word}"
    return names


@pytest.mark.parametrize("script", WORKERS)
def test_more_processes_write_the_same_file_in_card_order(kit, script):
    names = _names(200)
    rc, one, log, seen = kit(script, names, out="one.gz")
    assert rc == 0, log
    assert len(list(seen.iterdir())) == 1
    rc, three, log3, seen = kit(script, names, "--jobs=3", out="three.gz")
    assert rc == 0, log3
    assert len(list(seen.iterdir())) > 1  # really shared out
    # the network is closed in every child
    assert {p.read_text() for p in seen.iterdir()} == {"http://127.0.0.1:9"}
    assert _read(three) == _read(one)
    assert _read(one).count(b"\n") == 200
    assert _lines(log3) == _lines(log)
    said = "errors 200" if script == "values.py" else "with an error 3"
    assert said in log3.splitlines()[-1]


@pytest.mark.parametrize("script", WORKERS)
@pytest.mark.parametrize("n", [0, 1, 2])
# invariant: any N ends well; the base, which reads no --jobs, writes every card too
def test_more_processes_than_cards(kit, script, n):
    names = [f"Card {i}" for i in range(n)]
    rc, out, log, _ = kit(script, names, "--jobs=8")
    assert rc == 0, log
    assert _read(out).count(b"\n") == n


@pytest.mark.parametrize("script", WORKERS)
@pytest.mark.parametrize("word", ["dies", "quits"])
def test_a_child_that_dies_ends_the_worker(kit, script, word):
    names = [f"Card {i:03d}" for i in range(200)]
    names[130] += f" {word}"
    rc, _, log, _ = kit(script, names, "--jobs=3")
    assert rc != 0, log
    assert not log.splitlines()[-1].startswith("done")


def test_an_interrupt_ends_the_children(kit, monkeypatch, tmp_path):
    monkeypatch.setattr(kit_dump, "_STOP", threading.Event())
    monkeypatch.setattr(kit_dump, "GRACE_SECONDS", 5.0)
    names = [f"Card {i:03d} hang" for i in range(200)]
    got: list[int] = []
    t = threading.Thread(
        target=lambda: got.append(kit("values.py", names, "--jobs=3")[0])
    )
    t.start()
    seen = tmp_path / "seen-out.gz"
    deadline = time.monotonic() + 60
    while len(list(seen.glob("*"))) < 3:
        assert time.monotonic() < deadline
        time.sleep(0.05)
    children = [int(p.name) for p in seen.iterdir()]
    kit_dump.stop()
    t.join(30)
    assert got
    assert got[0] != 0
    for pid in children:
        while _alive(pid):
            assert time.monotonic() < deadline, f"child {pid} outlived the interrupt"
            time.sleep(0.05)


def _alive(pid: int) -> bool:
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    return True


@pytest.mark.parametrize(("env", "args"), [(None, []), ("1", []), ("3", ["--jobs=3"])])
def test_only_the_two_long_steps_are_given_the_jobs(tmp_path, monkeypatch, env, args):
    monkeypatch.setenv("HOME", str(tmp_path / "home"))
    if env is None:
        monkeypatch.delenv(kit_dump.JOBS_ENV, raising=False)
    else:
        monkeypatch.setenv(kit_dump.JOBS_ENV, env)
    source, out = tmp_path / "source", tmp_path / "out"
    (source / "mtg-utils" / "src" / "mtg_utils").mkdir(parents=True)
    (source / "mtg-utils" / "src" / "mtg_utils" / "__init__.py").write_text("")
    monkeypatch.setattr(kit_dump.kit_cache, "refuse", lambda _cache: None)
    monkeypatch.setattr(kit_dump.kit_cache, "phase_refusal", lambda *_: (None, []))
    monkeypatch.setattr(kit_dump.kit_cache, "data_stamp", lambda _cache: "data")
    calls: dict[str, list[str]] = {}

    def fake(_source, script, worker_args, _log, _cache, **_):
        calls.setdefault(script, []).extend(
            a for a in worker_args if a.startswith("--jobs")
        )
        (out / ".tmp").mkdir(parents=True, exist_ok=True)
        for name in (*kit_dump.FILES, kit_coverage.rows_name("brawl")):
            (out / ".tmp" / name).write_text("x")
        return 0

    monkeypatch.setattr(kit_dump, "run_worker", fake)
    # one track after the other: the fake writes every dump file, so two at once would
    # take each other's
    monkeypatch.setattr(kit_dump, "_side_by_side", lambda *calls: [c() for c in calls])
    assert kit_dump.dump(source, out, tmp_path / "cache") == 0
    assert kit_coverage.add_rows(source, out, tmp_path / "cache") == 0
    assert calls.pop("values.py") == args
    assert calls.pop("coverage.py") == args
    assert len(calls) > 5
    assert not any(calls.values())


def test_the_split_module_is_part_of_the_kit_stamp():
    assert kit_dump.WORKERS / "_split.py" in kit_dump.STAMPED


def test_the_split_module_is_part_of_the_coverage_stamp(monkeypatch, tmp_path):
    for name in (kit_coverage.WORKER, "_split.py"):
        shutil.copy(kit_dump.WORKERS / name, tmp_path / name)
    before = kit_coverage.coverhash()
    monkeypatch.setattr(kit_dump, "WORKERS", tmp_path)
    assert kit_coverage.coverhash() == before
    (tmp_path / "_split.py").write_text("# another way of sharing\n")
    assert kit_coverage.coverhash() != before
