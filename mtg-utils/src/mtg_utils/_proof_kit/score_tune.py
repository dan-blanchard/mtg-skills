# ruff: noqa: ANN401
"""The scoring runs' tune shim: a commit's OWN ``misses.py`` run on one set, with the
tune's scorecard rows saved and, for the Brawl set, the tune changed to an Arena one.

Run by ``score.Run`` inside the commit's worktree (``uv run python score_tune.py
<misses.py> <set root> <mode> <purse json>``), so an OLDER commit is scored the same way
and ``misses.py`` itself is never edited. This file imports nothing of ``mtg_utils`` at
load: it reaches the tree's own ``mtg_utils._tuner.tune`` only when a deck is tuned.

Modes:

- ``precon``: the tune is the commit's own, untouched; only each deck's template rows
  are saved to ``<set root>/scorecards/<deck>.json`` (the removal-floor count reads
  them).
- ``brawl``: the same, and the tune is the deck's OWN format on Arena wildcards:
  ``TuneParams`` gets ``medium="digital"``, ``wildcard_budget`` the purse and no USD
  budget (nothing owned: ``misses.py`` passes no collection), and Commander Spellbook is
  closed (a combo ask raises, ``combo_search`` degrades to "no combos", the same at
  every commit: no network in a scoring run for this set). A deck whose tune raises is
  skipped, its reason in ``<set root>/skipped/<deck>.txt``, and the run goes on.
"""

from __future__ import annotations

import dataclasses
import importlib
import importlib.util
import json
import multiprocessing
import pathlib
import sys
from typing import Any

#: the template-row keys a scorecard keeps (the brawl diff and the floor line read them)
ROW_KEYS = ("current", "min", "target", "events", "events_floor", "measure")


def _closed(cache: Any, combo_search: Any) -> list:  # noqa: ARG001
    class Session:
        headers: dict = {}  # noqa: RUF012

        def post(self, *a: Any, **k: Any) -> None:
            raise ConnectionError("scoring: Commander Spellbook is closed (no network)")

        get = post

    combo_search.requests = type("ClosedRequests", (), {"Session": Session})
    return []


def _rows(scorecard: Any) -> dict:
    budgets = ((scorecard or {}).get("template") or {}).get("budgets") or {}
    return {
        row: {k: b[k] for k in ROW_KEYS if k in b}
        for row, b in budgets.items()
        if isinstance(b, dict)
    }


def install(m: Any, root: pathlib.Path, mode: str, purse: dict | None) -> None:
    """Patch the loaded ``misses`` module ``m`` and the tree's ``tune`` for ``mode``."""
    current: dict[str, str] = {}
    tune_mod = importlib.import_module("mtg_utils._tuner.tune")
    real_tune = tune_mod.tune
    (root / "scorecards").mkdir(exist_ok=True)
    (root / "skipped").mkdir(exist_ok=True)

    def tune(hd: Any, **kw: Any) -> dict:
        if mode == "brawl":
            kw["params"] = dataclasses.replace(
                kw["params"], budget=None, medium="digital", wildcard_budget=purse
            )
        res = real_tune(hd, **kw)
        out = root / "scorecards" / f"{current['name']}.json"
        out.write_text(json.dumps(_rows(res.get("scorecard")), default=str))
        return res

    tune_mod.__dict__["tune"] = tune
    if mode == "brawl":
        m.cache_spellbook = _closed
    real_run_deck = m.run_deck

    def run_deck(args: Any) -> Any:
        current["name"] = args[1]
        if mode != "brawl":
            return real_run_deck(args)
        try:
            return real_run_deck(args)
        except Exception as exc:  # noqa: BLE001 - one deck's failure skips that deck
            (root / "skipped" / f"{args[1]}.txt").write_text(
                f"{type(exc).__name__}: {exc}"[:400]
            )
            empty = {"cuts": [], "adds": [], "seconds": 0, "swaps": [], "pages": []}
            return args[1], {**empty, "page_pos": {}, "identity_violations": []}

    run_deck.__module__, run_deck.__qualname__ = "misses", "run_deck"
    m.run_deck = run_deck


def main(argv: list[str]) -> None:
    mpath, sroot, mode = pathlib.Path(argv[1]), pathlib.Path(argv[2]), argv[3]
    purse = json.loads(argv[4]) if len(argv) > 4 else None
    spec = importlib.util.spec_from_file_location("misses", mpath)
    assert spec is not None
    assert spec.loader is not None
    m = importlib.util.module_from_spec(spec)
    sys.modules["misses"] = m
    spec.loader.exec_module(m)
    multiprocessing.set_start_method("fork", force=True)
    install(m, sroot, mode, purse)
    m.main(sroot, [])


if __name__ == "__main__":
    main(sys.argv)
