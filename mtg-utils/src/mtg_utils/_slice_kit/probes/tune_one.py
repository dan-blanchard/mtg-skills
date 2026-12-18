"""tune_one.py <misses.py> <root>: run the commit's own misses.py on a one-deck root, with
(1) Commander Spellbook closed (no network: a combo ask raises, combo_search degrades to
"no combos", the same at both commits) and (2) the tune's scorecard saved to
<root>/scorecards.json. Run by ``slice-kit tune-diff`` inside a worktree's mtg-utils, private cache."""

import importlib.util
import json
import multiprocessing
import pathlib
import sys

mpath, root = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
spec = importlib.util.spec_from_file_location("misses", mpath)
m = importlib.util.module_from_spec(spec)
sys.modules["misses"] = m
spec.loader.exec_module(m)


def closed(cache, combo_search):
    class Session:
        headers = {}

        def post(self, *a, **k):
            raise ConnectionError(
                "tune_diff: Commander Spellbook is closed (no network)"
            )

        get = post

    combo_search.requests = type("ClosedRequests", (), {"Session": Session})
    return []


m.cache_spellbook = closed

import importlib

T = importlib.import_module("mtg_utils._tuner.tune")
real = T.tune


def saving(hd, **kw):
    import dataclasses
    import os

    if os.environ.get("TUNE_DIFF_MEDIUM"):
        kw["params"] = dataclasses.replace(
            kw["params"], medium=os.environ["TUNE_DIFF_MEDIUM"]
        )
    res = real(hd, **kw)
    (root / "scorecards.json").write_text(json.dumps(res.get("scorecard"), default=str))
    (root / "tune-extra.json").write_text(
        json.dumps(
            {k: v for k, v in res.items() if k not in ("scorecard", "swaps")},
            default=str,
        )[:200000]
    )
    return res


T.tune = saving
multiprocessing.set_start_method("fork", force=True)
m.WORKERS = 1
m.main(root, [])
