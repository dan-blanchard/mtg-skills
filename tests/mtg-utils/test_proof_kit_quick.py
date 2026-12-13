"""The proof kit's QUICK mode (ADR-0072): the dirty-card rule, the page patching and the
clean-card sample of ``workers/needs_quick.py``, which runs ``workers/needs.py``'s OWN
statements.

The real workers need the card pool and phase's card data, which CI does not have; so
here they run, as subprocesses through the kit's own runner, on a STUB ``mtg_utils``
written into a tmp source tree: a few fictional cards with one or two needs each. The
quick pages must equal the full pages byte for byte (decompressed), the report must name
exactly the dirty cards, and a clean card whose row moves with no dumped value moving must
make the sample report it.
"""

from __future__ import annotations

import gzip
import json
from pathlib import Path

import pytest

from mtg_utils._proof_kit import cache as kit_cache
from mtg_utils._proof_kit import dump as kit_dump
from mtg_utils._proof_kit import lock as kit_lock
from mtg_utils._proof_kit import roots as kit_roots

STUB = {
    "mtg_utils/__init__.py": "",
    "mtg_utils/_analysis/__init__.py": "",
    "mtg_utils/_analysis/write_back.py": "def detach_all():\n    pass\n",
    "mtg_utils/_analysis/need_model.py": "def satisfies(card, need):\n    return False\n",
    "mtg_utils/_analysis/commander_need.py": """
import dataclasses
import functools


@dataclasses.dataclass(frozen=True)
class Need:
    label: str
    predicate: object = None
    weak: object = None
    strength: object = None
    breadth: object = None
    impact: object = None
    keys: tuple = ()
    idents: tuple = ()
    types: tuple = ()


def supplies_deaths(tag, card):
    return card["vals"].get(tag, 0) > 0


def death_impact(tag, card):
    return card["vals"].get(tag, 0)


def commander_needs(commanders, board):
    return [
        Need(
            label=f"need {tag}",
            predicate=functools.partial(supplies_deaths, tag),
            impact=functools.partial(death_impact, tag),
        )
        for c in commanders
        for tag in c["needs"]
    ]
""",
    "mtg_utils/card_pool.py": """
import json
import os


class CardPool:
    def __init__(self, cards):
        self.by_name = {c["name"]: c for c in cards}

    @classmethod
    def load(cls, _path):
        return cls(json.load(open(os.environ["STUB_CARDS"])))
""",
    "mtg_utils/formats.py": """
class _Format:
    def __init__(self, board):
        self.board = board

    def is_legal(self, r):
        return r["legal"]

    def commander_eligibility(self, c):
        return {"eligible": c["commander"]}


def get_format(name):
    return _Format("commander" if name == "commander" else "brawl")
""",
    "mtg_utils/_analysis/links/__init__.py": "",
    "mtg_utils/_analysis/links/impact.py": 'BOARDS = {"commander": "C", "brawl": "B"}\n',
    "mtg_utils/_analysis/links/deaths.py": (
        "def card_leave_links(c):\n    return c['leave']\n\n\n"
        "def card_death_links(c):\n    return []\n"
    ),
    "mtg_utils/_analysis/links/bodies.py": "def card_body_links(c):\n    return []\n",
}


@pytest.fixture(autouse=True)
def _isolated(tmp_path, monkeypatch):
    """Whatever HOME the developer runs under, no test reaches the real cache, a real
    worker or the real card data: HOME, every kit root, the cache and the lock folder
    point into ``tmp_path``, and the workers folder at fail-fast dummies, until
    ``stub_kit`` runs the kit's workers on its STUB ``mtg_utils``."""
    (tmp_path / "home").mkdir(exist_ok=True)
    monkeypatch.setenv("HOME", str(tmp_path / "home"))
    monkeypatch.setenv("MTG_SKILLS_CACHE_DIR", str(tmp_path / "no-cache"))
    monkeypatch.setenv(kit_roots.PROOF_KIT_ENV, str(tmp_path / "kit-root"))
    monkeypatch.setenv(kit_roots.PRECON_SCORE_ENV, str(tmp_path / "score-root"))
    monkeypatch.setenv(kit_lock.LOCK_DIR_ENV, str(tmp_path / "locks"))
    fail = tmp_path / "fail-fast-workers"
    fail.mkdir()
    for f in ("needs.py", "needs_quick.py"):
        (fail / f).write_text('import sys\nsys.exit("FAIL-FAST: no stub_kit")\n')
    monkeypatch.setattr(kit_dump, "WORKERS", fail)


def _card(name, vals, *, commander=False, needs=(), linked=True):
    return {
        "name": name,
        "oracle_id": name.lower().replace(" ", "-"),
        "legal": True,
        "commander": commander,
        "needs": list(needs),
        "vals": vals,
        "leave": [{"verb": "destroy"}] if linked else [],
    }


def _cards(b_value=2.0, c_value=0.2):
    return [
        _card(
            "Aldo Fictional Warlord",
            {"t1": 1.0, "t2": 0.5},
            commander=True,
            needs=("t1", "t2"),
        ),
        _card("Brindle Test Hound", {"t1": b_value}),
        _card("Cobble Sample Wurm", {"t1": c_value, "t2": 3.0}),
        _card("Dross Placeholder Rock", {}, linked=False),
    ]


@pytest.fixture
def stub_kit(tmp_path, monkeypatch):
    home = tmp_path / "home"
    real = home / ".cache" / "mtg-skills" / "mtgjson"
    real.mkdir(parents=True)
    (real / "AllPrintings.json").write_text("{}")
    monkeypatch.setenv("HOME", str(home))
    # the kit's own workers, on the STUB mtg_utils below
    monkeypatch.setattr(kit_dump, "WORKERS", kit_dump.HERE / "workers")
    cache = tmp_path / "cache"
    kit_cache.prepare(cache)
    tree = tmp_path / "tree"
    for rel, text in STUB.items():
        p = tree / "mtg-utils" / "src" / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text)
    return tree, cache


def _dumps(d: Path, cards: list[dict], kithash: str) -> None:
    """The three dumps the quick mode reads, written from the stub cards."""
    d.mkdir(parents=True, exist_ok=True)
    pool = {c["name"]: {"vals": c["vals"]} for c in cards}
    (d / "pool.json").write_text(json.dumps(pool, sort_keys=True))
    (d / "lanes.json").write_text(json.dumps({c["name"]: {} for c in cards}))
    with gzip.open(d / "facts.jsonl.gz", "wt") as fh:
        for c in cards:
            row = {"name": c["name"], "leave": c["leave"], "death": [], "body": []}
            fh.write(json.dumps(row, sort_keys=True) + "\n")
    for name, val in (("KITHASH", kithash), ("DATA", "D"), ("SRCHASH", "S")):
        (d / name).write_text(val + "\n")


def _needs(tree, cache, cards, tmp_path, out: Path, fmt: str) -> None:
    data = tmp_path / f"cards-{out.parent.name}-{fmt}.json"
    data.write_text(json.dumps(cards))
    rc = kit_dump.run_worker(
        tree,
        "needs.py",
        (str(out), fmt),
        out.with_suffix(".log"),
        cache,
        env={"STUB_CARDS": str(data)},
    )
    assert rc == 0, out.with_suffix(".log").read_text()


def _quick(tree, cache, cards, tmp_path, base, head, fmt="commander") -> Path:
    data = tmp_path / f"cards-quick-{fmt}.json"
    data.write_text(json.dumps(cards))
    out = head / ("needs.json.gz" if fmt == "commander" else "needs-brawl.json.gz")
    log = head / f"quick-{fmt}.log"
    rc = kit_dump.run_worker(
        tree,
        "needs_quick.py",
        (str(out), str(base), str(head), fmt),
        log,
        cache,
        env={
            "STUB_CARDS": str(data),
            "QUICK_SAMPLE_SEED": "1",
            "QUICK_SAMPLE_SIZE": "300",
        },
    )
    assert rc == 0, log.read_text()
    return log


def _base(stub_kit, tmp_path) -> Path:
    tree, cache = stub_kit
    base = tmp_path / "base"
    cards = _cards()
    _dumps(base, cards, "K")
    for fn, fmt in (
        ("needs.json.gz", "commander"),
        ("needs-brawl.json.gz", "historic_brawl"),
    ):
        _needs(tree, cache, cards, tmp_path, base / fn, fmt)
    (base / "DONE").write_text("today\n")
    return base


def _read(p: Path) -> bytes:
    return gzip.decompress(p.read_bytes())


def test_quick_pages_equal_the_full_pages(stub_kit, tmp_path):
    tree, cache = stub_kit
    base = _base(stub_kit, tmp_path)
    cards = _cards(b_value=0.1)  # one card's number moves: it is dirty
    head = tmp_path / "head"
    _dumps(head, cards, kit_dump.QUICK_MARK + "K")
    log = _quick(tree, cache, cards, tmp_path, base, head)
    full = tmp_path / "full" / "needs.json.gz"
    full.parent.mkdir()
    _needs(tree, cache, cards, tmp_path, full, "commander")
    assert _read(head / "needs.json.gz") == _read(full)
    assert _read(head / "needs.json.gz") != _read(base / "needs.json.gz")
    report = json.loads((head / "quick-commander.json").read_text())
    assert report["dirty_cards"] == {"Brindle Test Hound": ["pool"]}
    assert report["dirty_commanders"] == []
    assert report["needs_full"] == []
    assert report["needs_patched"] == 2
    assert report["sample"]["differ"] == {}
    assert " differ=0 " in log.read_text()
    page = json.loads(_read(head / "needs.json.gz"))["needs"]
    t1 = next(v for v in page.values() if v["label"] == "need t1")
    assert t1["page"][-1] == "Brindle Test Hound"  # re-ordered over the patched rows


def test_a_dirty_commander_recomputes_its_needs_in_full(stub_kit, tmp_path):
    tree, cache = stub_kit
    base = _base(stub_kit, tmp_path)
    cards = _cards()
    cards[0]["vals"] = {"t1": 1.5, "t2": 0.5}  # the commander card itself is dirty
    head = tmp_path / "head"
    _dumps(head, cards, kit_dump.QUICK_MARK + "K")
    _quick(tree, cache, cards, tmp_path, base, head)
    report = json.loads((head / "quick-commander.json").read_text())
    assert report["dirty_commanders"] == ["Aldo Fictional Warlord"]
    assert len(report["needs_full"]) == 2


def test_the_sample_reports_a_clean_card_that_moved(stub_kit, tmp_path):
    """A row moving with no dumped value moving (a blind spot): the sample sees it."""
    tree, cache = stub_kit
    base = _base(stub_kit, tmp_path)
    head = tmp_path / "head"
    _dumps(head, _cards(), kit_dump.QUICK_MARK + "K")  # the dumps say nothing moved
    log = _quick(tree, cache, _cards(c_value=0.9), tmp_path, base, head)
    report = json.loads((head / "quick-commander.json").read_text())
    assert report["dirty_cards"] == {}
    assert list(report["sample"]["differ"]) == ["Cobble Sample Wurm"]
    assert " differ=1 names=Cobble Sample Wurm" in log.read_text()


def test_quick_refuses_a_baseline_of_another_kit_or_unfinished(stub_kit, tmp_path):
    tree, cache = stub_kit
    base = _base(stub_kit, tmp_path)
    head = tmp_path / "head"
    _dumps(head, _cards(), kit_dump.QUICK_MARK + "OTHER")
    data = tmp_path / "c.json"
    data.write_text(json.dumps(_cards()))
    log = tmp_path / "q.log"
    args = (str(head / "needs.json.gz"), str(base), str(head), "commander")
    env = {"STUB_CARDS": str(data)}
    assert kit_dump.run_worker(tree, "needs_quick.py", args, log, cache, env=env) != 0
    assert "REFUSED: KITHASH differs" in log.read_text()
    (base / "DONE").unlink()
    assert kit_dump.run_worker(tree, "needs_quick.py", args, log, cache, env=env) != 0
    assert "not a finished full dump" in log.read_text()
