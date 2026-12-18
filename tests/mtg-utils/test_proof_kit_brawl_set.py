"""The scoring runs' optional Brawl set (ADR-0072's scoring tool): the set is optional,
``brawl-set`` builds and refuses, the purse reaches the tune's params through the
shim, the diff's summary lines, the precon sets' removal-floor line.

Every deck here is a tiny fictional one made in the test: the real lists are private.
"""

from __future__ import annotations

import hashlib
import importlib
import json
import subprocess
import sys
from pathlib import Path

import pytest

from mtg_utils._proof_kit import brawl_set as kit_brawl
from mtg_utils._proof_kit import score as kit_score
from mtg_utils._proof_kit import score_tune

REPO = Path(__file__).resolve().parents[2]


def _lists(tmp_path: Path) -> Path:
    """A lists folder of the real shape, with fictional decks and a SHA256SUMS."""
    folder = tmp_path / "lists-in"
    sums = []
    for group, d, count in (
        ("own", folder / "own", 1),
        ("historic_brawl", folder / "lists" / "historic_brawl", 2),
        ("competitive_brawl", folder / "lists" / "competitive_brawl", 1),
    ):
        d.mkdir(parents=True)
        for i in range(count):
            p = d / f"{group}-{i}.json"
            fmt = "competitive_brawl" if group == "competitive_brawl" else "brawl"
            p.write_text(json.dumps({"format": fmt, "cards": [], "commanders": []}))
            digest = hashlib.sha256(p.read_bytes()).hexdigest()
            sums.append(f"{digest}  {p.relative_to(folder)}")
    (folder / "SHA256SUMS").write_text("\n".join(sums) + "\n")
    return folder


def _legal(_p: Path) -> list[str]:
    return []


def _run(root: Path, **kw) -> kit_score.Run:
    return kit_score.Run(
        root, REPO, "quick", "K9", "HEAD", "N1", say=lambda _m: None, **kw
    )


def _precon_dirs(root: Path, *extra: str) -> None:
    for s in (*kit_score.SETS, *extra):
        (root / "roots" / s / "decks").mkdir(parents=True)


# ------------------------------------------------------------------ the set is optional


def test_the_brawl_set_runs_only_when_it_is_built(tmp_path):
    root = tmp_path / "score"
    _precon_dirs(root)
    assert _run(root).sets == kit_score.SETS
    (root / "roots" / "brawl" / "decks").mkdir(parents=True)
    run = _run(root)
    assert run.sets == (*kit_score.SETS, "brawl")
    # a base run that kept no brawl file is no refusal: the diff says "first run"
    for s in kit_score.SETS:
        (root / f"misses-{s}-N1.json").write_text("{}")
    assert run.refusal() is None
    only = _run(root, only=("brawl",))
    assert only.sets == ("brawl",)
    assert "diff-brawl-N1-K9.txt" in {p.name for p in only.outputs()}
    with pytest.raises(ValueError, match="no such set"):
        _run(root, only=("nope",))


def test_a_run_without_the_brawl_set_cannot_name_it(tmp_path):
    root = tmp_path / "score"
    _precon_dirs(root)
    with pytest.raises(ValueError, match="no brawl set: skipped"):
        _run(root, only=("brawl",))


# ------------------------------------------------------------------ brawl-set builds


def test_brawl_set_builds_the_root_from_a_lists_folder(tmp_path):
    folder, root = _lists(tmp_path), tmp_path / "score"
    said: list[str] = []
    assert kit_brawl.build(root, folder, _legal, say=said.append) == 0
    decks = sorted(p.name for p in (root / "roots" / "brawl" / "decks").iterdir())
    assert decks == [
        "competitive_brawl-0",
        "historic_brawl-0",
        "historic_brawl-1",
        "own-0",
    ]
    assert (root / "roots" / "brawl" / "decks" / "own-0" / "deck.json").is_file()
    assert (root / "roots" / "brawl" / "articles" / "own-0.md").is_file()
    man = kit_brawl.manifest(root)
    sums = hashlib.sha256((folder / "SHA256SUMS").read_bytes()).hexdigest()
    assert man["source_sums_sha256"] == sums
    assert man["decks"]["own-0"]["group"] == "own"
    src = folder / "lists" / "historic_brawl" / "historic_brawl-1.json"
    assert man["decks"]["historic_brawl-1"] == {
        "group": "historic_brawl",
        "sha256": hashlib.sha256(src.read_bytes()).hexdigest(),
    }
    assert kit_brawl.build(root, folder, _legal, say=said.append) == 2
    assert "exists" in said[-1]
    assert kit_brawl.build(root, folder, _legal, replace=True, say=said.append) == 0


def test_brawl_set_refuses_a_list_the_audit_fails_and_writes_nothing(tmp_path):
    folder, root = _lists(tmp_path), tmp_path / "score"
    said: list[str] = []

    def audit(p: Path) -> list[str]:
        return ["format_legality: not legal"] if p.stem == "historic_brawl-1" else []

    assert kit_brawl.build(root, folder, audit, say=said.append) == 2
    assert "historic_brawl-1.json" in said[-1]
    assert not (root / "roots").exists()


def test_brawl_set_refuses_a_sum_that_does_not_match(tmp_path):
    folder, root = _lists(tmp_path), tmp_path / "score"
    (folder / "lists" / "historic_brawl" / "historic_brawl-0.json").write_text("{}")
    said: list[str] = []
    assert kit_brawl.build(root, folder, _legal, say=said.append) == 2
    assert "SHA256SUMS does not match" in said[-1]
    assert not root.exists()


def test_brawl_set_refuses_a_list_the_sums_do_not_name_and_copies_nothing(tmp_path):
    folder, root = _lists(tmp_path), tmp_path / "score"
    (folder / "own" / "extra-deck.json").write_text(
        json.dumps({"format": "brawl", "cards": [], "commanders": []})
    )
    said: list[str] = []
    assert kit_brawl.build(root, folder, _legal, say=said.append) == 2
    assert "own/extra-deck.json is not in SHA256SUMS" in said[-1]
    assert "5 files found, 4 lines" in said[-1]
    assert not root.exists()


def test_brawl_set_names_the_file_whose_digest_differs_and_counts(tmp_path):
    folder, root = _lists(tmp_path), tmp_path / "score"
    (folder / "own" / "own-0.json").write_text(json.dumps({"format": "brawl", "x": 1}))
    said: list[str] = []
    assert kit_brawl.build(root, folder, _legal, say=said.append) == 2
    assert "does not match own/own-0.json" in said[-1]
    assert "4 files found, 4 lines" in said[-1]
    assert not root.exists()


def test_brawl_set_writes_only_inside_the_scoring_root(tmp_path):
    folder = _lists(tmp_path)
    root = tmp_path / "scoring" / "root"
    root.mkdir(parents=True)

    def outside() -> set[Path]:
        return {p for p in tmp_path.rglob("*") if root not in (p, *p.parents)}

    before = outside()
    assert kit_brawl.build(root, folder, _legal, say=lambda _m: None) == 0
    assert outside() == before  # the source folder is not touched either


def test_brawl_set_refuses_a_root_inside_the_repo(tmp_path):
    repo = tmp_path / "checkout"
    (repo / "scores").mkdir(parents=True)
    said: list[str] = []
    code = kit_brawl.build(
        repo / "scores", _lists(tmp_path), _legal, repo=repo, say=said.append
    )
    assert code == 2
    assert "inside the repo" in said[-1]
    assert not (repo / "scores" / "roots").exists()


def test_no_scoring_root_path_is_tracked_in_the_repo():
    tracked = subprocess.run(
        ["git", "-C", str(REPO), "ls-files"], capture_output=True, text=True, check=True
    ).stdout.splitlines()
    assert [t for t in tracked if t.startswith("roots/") or "/roots/brawl" in t] == []


# ------------------------------------------------------------------ the purse and the shim


class _Recorder:
    """A fake ``misses`` module and a recording fake ``tune`` for the shim."""

    def __init__(self, monkeypatch, tmp_path, fail=()):
        self.tune_mod = importlib.import_module("mtg_utils._tuner.tune")
        self.params: list = []
        self.spellbook: list = []
        self.root = tmp_path / "set"
        self.root.mkdir()
        outer = self
        row = {
            "measure": "events",
            "events": 1.5,
            "events_floor": 2.0,
            "min": 3,
            "target": 4,
            "current": 2,
            "ignored": 9,
        }

        def fake_tune(_hd, **kw):
            outer.params.append(kw["params"])
            return {
                "swaps": [],
                "scorecard": {"template": {"budgets": {"interaction": row}}},
            }

        monkeypatch.setattr(self.tune_mod, "tune", fake_tune)

        class Misses:
            @staticmethod
            def cache_spellbook(_cache, _combo_search):
                outer.spellbook.append("opened")
                return []

            @staticmethod
            def run_deck(args):
                _root, name = args
                if name in fail:
                    raise RuntimeError("boom")
                Misses.cache_spellbook(None, type("CS", (), {}))
                params = outer.tune_mod.TuneParams(budget=440.0, max_swaps=30)
                outer.tune_mod.tune(None, params=params)
                return name, {"swaps": []}

        self.m = Misses


def test_the_purse_reaches_the_tunes_params_as_an_arena_tune(monkeypatch, tmp_path):
    rec = _Recorder(monkeypatch, tmp_path)
    score_tune.install(rec.m, rec.root, "brawl", kit_brawl.PURSE)
    assert rec.m.run_deck((rec.root, "d1")) == ("d1", {"swaps": []}), list(
        (rec.root / "skipped").glob("*")
    )
    (params,) = rec.params
    assert params.medium == "digital"
    assert params.wildcard_budget == {
        "mythic": 4,
        "rare": 8,
        "uncommon": 12,
        "common": 12,
    }
    assert params.budget is None  # no dollars on Arena
    assert params.max_swaps == 30  # the precon sets' own
    assert rec.spellbook == []  # closed: the commit's cache_spellbook is replaced
    saved = json.loads((rec.root / "scorecards" / "d1.json").read_text())
    assert saved["interaction"] == {
        "measure": "events",
        "events": 1.5,
        "events_floor": 2.0,
        "min": 3,
        "target": 4,
        "current": 2,
    }


def test_the_closed_spellbook_raises_so_combo_search_degrades(monkeypatch, tmp_path):
    rec = _Recorder(monkeypatch, tmp_path)
    holder = type("CS", (), {})
    score_tune.install(rec.m, rec.root, "brawl", kit_brawl.PURSE)
    assert rec.m.cache_spellbook(tmp_path, holder) == []
    with pytest.raises(ConnectionError, match="closed"):
        holder.requests.Session().post("https://example.invalid", json={})


def test_a_precon_set_keeps_the_commits_own_tune(monkeypatch, tmp_path):
    rec = _Recorder(monkeypatch, tmp_path)
    score_tune.install(rec.m, rec.root, "precon", None)
    rec.m.run_deck((rec.root, "d1"))
    (params,) = rec.params
    assert (params.medium, params.wildcard_budget, params.budget) == (None, None, 440.0)
    assert rec.spellbook == ["opened"]  # the commit's own cache is untouched
    assert (rec.root / "scorecards" / "d1.json").is_file()  # only the rows are saved


def test_a_brawl_deck_whose_tune_fails_is_skipped_with_its_reason(
    monkeypatch, tmp_path
):
    rec = _Recorder(monkeypatch, tmp_path, fail={"bad"})
    score_tune.install(rec.m, rec.root, "brawl", kit_brawl.PURSE)
    name, out = rec.m.run_deck((rec.root, "bad"))
    assert name == "bad"
    assert out["swaps"] == []
    assert out["cuts"] == []
    assert "RuntimeError: boom" in (rec.root / "skipped" / "bad.txt").read_text()
    assert not (rec.root / "scorecards" / "bad.json").exists()


def _fake_run(tmp_path, monkeypatch, run, cmds):
    run.tree = tmp_path / "tree"
    (run.tree / "mtg-utils").mkdir(parents=True)
    real = subprocess.run

    def recorded(cmd, *a, **kw):
        if cmd[0] == sys.executable:
            return real(cmd, *a, **kw)  # the diffswaps run is real
        cmds.append([str(c) for c in cmd])
        if any(str(c).endswith("score_tune.py") for c in cmd):
            Path(cmd[-3], "misses.json").write_text("{}")
        return subprocess.CompletedProcess(cmd, 0, "", "")

    monkeypatch.setattr(kit_score.subprocess, "run", recorded)


def test_the_run_hands_the_shim_the_purse_and_the_mode(tmp_path, monkeypatch):
    root = tmp_path / "score"
    _precon_dirs(root, "brawl")
    run = _run(root)
    cmds: list[list[str]] = []
    _fake_run(tmp_path, monkeypatch, run, cmds)
    assert run._steps() == 0
    tunes = [c for c in cmds if c[3:4] and c[3].endswith("score_tune.py")]
    assert [(c[-3].split("/")[-1], c[-2]) for c in tunes] == [
        ("25", "precon"),
        ("ho", "precon"),
        ("fresh", "precon"),
        ("brawl", "brawl"),
    ]
    assert json.loads(tunes[-1][-1]) == kit_brawl.PURSE


def test_a_brawl_set_that_fails_is_skipped_and_never_fails_the_run(
    tmp_path, monkeypatch
):
    """The Brawl set is never a gate: its tuning process exiting 1 skips the set, says
    why in the run's last lines, and the precon sets' diffs are written as before."""
    root = tmp_path / "score"
    _precon_dirs(root, "brawl")
    for s in kit_score.SETS:
        (root / f"misses-{s}-N1.json").write_text("{}")
    said: list[str] = []
    run = kit_score.Run(root, REPO, "quick", "K9", "HEAD", "N1", say=said.append)
    _fake_run(tmp_path, monkeypatch, run, [])
    ok = kit_score.subprocess.run

    def failing(cmd, *a, **kw):
        if cmd[0] != sys.executable and str(cmd[-2]) == "brawl":
            return subprocess.CompletedProcess(cmd, 1, "", "")
        return ok(cmd, *a, **kw)

    monkeypatch.setattr(kit_score.subprocess, "run", failing)
    assert run._steps() == 0
    for s in kit_score.SETS:
        assert (root / f"diff-{s}-N1-K9.txt").is_file()
    assert any(ln.startswith("brawl: skipped:") for ln in said[-15:])
    assert not (root / "diff-brawl-N1-K9.txt").exists()


def _brawl_run(tmp_path, monkeypatch, shim):
    """A run over the precon sets and a Brawl set whose tuning step is ``shim(cmd)``."""
    root = tmp_path / "score"
    _precon_dirs(root, "brawl")
    for s in kit_score.SETS:
        (root / f"misses-{s}-N1.json").write_text("{}")
    said: list[str] = []
    run = kit_score.Run(root, REPO, "quick", "K9", "HEAD", "N1", say=said.append)
    _fake_run(tmp_path, monkeypatch, run, [])
    ok = kit_score.subprocess.run

    def fake(cmd, *a, **kw):
        if cmd[0] != sys.executable and str(cmd[-2]) == "brawl":
            return shim(cmd)
        return ok(cmd, *a, **kw)

    monkeypatch.setattr(kit_score.subprocess, "run", fake)
    return root, run, said


def _precon_diffs_and_skip(root, run, said):
    assert run._steps() == 0
    for s in kit_score.SETS:
        assert (root / f"diff-{s}-N1-K9.txt").is_file()
    assert any(ln.startswith("brawl: skipped:") for ln in said[-15:])


def _writes_nothing(cmd):
    return subprocess.CompletedProcess(cmd, 0, "", "")


def test_a_brawl_step_that_exits_0_and_writes_nothing_is_skipped(tmp_path, monkeypatch):
    root, run, said = _brawl_run(tmp_path, monkeypatch, _writes_nothing)
    _precon_diffs_and_skip(root, run, said)
    assert not (root / "misses-brawl-K9.json").exists()


def test_a_stale_brawl_misses_file_is_never_taken_for_this_runs(tmp_path, monkeypatch):
    root, run, said = _brawl_run(tmp_path, monkeypatch, _writes_nothing)
    (root / "roots" / "brawl" / "misses.json").write_text('{"old": {}}')
    _precon_diffs_and_skip(root, run, said)
    assert not (root / "misses-brawl-K9.json").exists()


def test_a_brawl_diff_that_raises_is_skipped(tmp_path, monkeypatch):
    def writes(cmd):
        Path(cmd[-3], "misses.json").write_text("{}")
        return subprocess.CompletedProcess(cmd, 0, "", "")

    root, run, said = _brawl_run(tmp_path, monkeypatch, writes)

    def boom(*_a, **_k):
        raise RuntimeError("diff boom")

    monkeypatch.setattr(kit_score.kit_brawl, "diff_lines", boom)
    _precon_diffs_and_skip(root, run, said)
    assert any("diff boom" in ln for ln in said[-15:])


def test_the_end_of_a_run_says_every_sets_total_and_floor_in_its_last_lines(
    tmp_path, monkeypatch
):
    """The gate tails the last 15 lines of the run's log: they carry every set's TOTAL
    and floor line, and the brawl set's summary."""
    root = tmp_path / "score"
    _precon_dirs(root, "brawl")
    for s in kit_score.SETS:
        (root / f"misses-{s}-N1.json").write_text("{}")
    said: list[str] = []
    run = kit_score.Run(root, REPO, "quick", "K9", "HEAD", "N1", say=said.append)
    _fake_run(tmp_path, monkeypatch, run, [])
    assert run._steps() == 0
    tail = said[-15:]
    for s in kit_score.SETS:
        assert any(ln.startswith(f"{s}: TOTAL") for ln in tail)
        assert any(ln.startswith(f"{s}: decks under the removal floor") for ln in tail)
    assert "brawl: no base: first run" in tail
    assert any(ln.startswith("brawl: decks with a changed swap") for ln in tail)
    assert any(ln.startswith("brawl: decks under the removal floor") for ln in tail)


# ------------------------------------------------------------------ the diff and the floor


def _misses(*swaps) -> dict:
    return {"swaps": [list(s) for s in swaps], "cuts": [], "adds": [], "pages": []}


def _rows(events: float, floor: float = 2.0) -> dict:
    return {
        "interaction": {"measure": "events", "events": events, "events_floor": floor}
    }


META = {
    "o": {"group": "own"},
    "h": {"group": "historic_brawl"},
    "c": {"group": "competitive_brawl"},
}


def test_the_brawl_diff_has_its_header_and_three_summary_lines():
    base = {
        "o": _misses(("removal", "Cut A", "Add A", "why")),
        "h": _misses(("removal", "Cut B", "Add B", "why")),
        "c": _misses(),
    }
    run = {
        "o": _misses(("removal", "Cut A", "Add A", "why")),
        "h": _misses(("removal", "Cut B", "Add Z", "why")),
        "c": _misses(),
    }
    cards_a = {"o": _rows(1.0), "h": _rows(1.0), "c": _rows(3.0)}
    cards_b = {"o": _rows(1.0), "h": _rows(2.5), "c": _rows(3.0)}
    lines = kit_brawl.diff_lines(
        REPO, base, run, cards_a, cards_b, META, {"c": "boom"}, "abc123"
    )
    text = "\n".join(lines)
    assert "mythic 4, rare 8, uncommon 12, common 12 wildcards" in text
    assert "lists digest (SHA256SUMS): abc123" in text
    assert "decks tuned: 2 of 3" in text
    assert "skipped c: boom" in text
    assert "no role-row swaps by design" in text
    assert "## h: swaps in A 1, in B 1, unchanged 0" in text
    assert "interaction.events: 1.0 -> 2.5" in text
    assert (
        lines[-3] == "TOTAL {'changed_pairs': 1, 'changed_adds': 1, 'changed_cuts': 0}"
    )
    assert lines[-2] == (
        "decks with a changed swap: 1 of 3 (own 0 of 1, historic 1 of 1, "
        "competitive 0 of 1)"
    )
    # events against the floor: A had o and h under (1.0 < 2.0), B only o
    assert (
        lines[-1]
        == "decks under the removal floor (the decks as submitted, before their swaps): base run 2, this run 1 of 3"
    )


def test_the_brawl_diff_of_a_first_run_is_no_refusal():
    run = {"o": _misses(("removal", "Cut A", "Add A", "why"))}
    lines = kit_brawl.diff_lines(
        REPO, None, run, None, {"o": _rows(1.0)}, META, {}, "abc"
    )
    assert "no base: first run (the base run kept no brawl file)" in lines
    assert lines[-2].startswith("decks with a changed swap: 0 of 1")
    assert (
        lines[-1]
        == "decks under the removal floor (the decks as submitted, before their swaps): base run not recorded, this run 1 of 1"
    )


def test_the_floor_line_counts_only_decks_with_a_measured_row():
    after = {"a": _rows(1.0), "b": {"interaction": {"measure": "cards"}}, "c": _rows(5)}
    assert kit_brawl.floor_line({"a": _rows(3.0), "c": _rows(1)}, after) == (
        "decks under the removal floor (the decks as submitted, before their swaps): base run 1, this run 1 of 2"
    )
    assert kit_brawl.floor_line(None, after) == (
        "decks under the removal floor (the decks as submitted, before their swaps): base run not recorded, this run 1 of 2"
    )


def test_a_precon_diff_file_ends_with_the_floor_line(tmp_path):
    root = tmp_path / "score"
    (root / "roots" / "25" / "decks").mkdir(parents=True)
    run = _run(root, only=("25",))
    misses = {"d": _misses(("removal", "Cut", "Add", "why"))}
    for tag in ("N1", "K9"):
        (root / f"misses-25-{tag}.json").write_text(json.dumps(misses))
    (root / "scorecards-25-K9.json").write_text(json.dumps({"d": _rows(1.0)}))
    diff = root / "diff-25-N1-K9.txt"
    # an older base run with no scorecards: "base run not recorded"
    summary = run._diff("25", diff)
    lines = diff.read_text().splitlines()
    assert (
        lines[-1]
        == "decks under the removal floor (the decks as submitted, before their swaps): base run not recorded, this run 1 of 1"
    )
    assert lines[-2].startswith("TOTAL")
    assert summary == [f"25: {lines[-2]}", f"25: {lines[-1]}"]
    (root / "scorecards-25-N1.json").write_text(json.dumps({"d": _rows(3.0)}))
    diff.unlink()
    run._diff("25", diff)
    assert diff.read_text().splitlines()[-1] == (
        "decks under the removal floor (the decks as submitted, before their swaps): base run 0, this run 1 of 1"
    )


# ------------------------------------------------------------------ the committed set


def test_the_repos_brawl_set_is_forty_named_lists_of_about_99_cards():
    """Pure files, no card data: the set committed under ``docs/plans/precon-audit/``."""
    folder = REPO / "docs" / "plans" / "precon-audit" / "brawl-set"
    lists = sorted(
        p
        for d in (folder / "own", *(folder / "lists").iterdir())
        for p in d.glob("*.json")
    )
    assert len(lists) == 40
    named = {}
    for line in (folder / "SHA256SUMS").read_text().splitlines():
        digest, _, rel = line.partition("  ")
        named[rel] = digest
    assert len(named) == 40
    for p in lists:
        rel = str(p.relative_to(folder))
        assert named.get(rel) == hashlib.sha256(p.read_bytes()).hexdigest(), rel
        deck = json.loads(p.read_text())
        assert deck["format"] in ("historic_brawl", "competitive_brawl"), rel
        assert deck["commanders"], rel
        assert 97 <= sum(c.get("quantity", 1) for c in deck["cards"]) <= 100, rel
        assert "owned_cards" not in deck, rel
    assert kit_brawl._check_sums(folder, kit_brawl._sources(folder))


def test_brawl_set_with_no_folder_builds_from_the_running_checkouts_set(
    tmp_path, monkeypatch
):
    from mtg_utils import precon_score

    seen: list[Path] = []
    monkeypatch.setattr(
        precon_score.kit_brawl, "build", lambda _r, f, *_a, **_k: seen.append(f) or 0
    )
    monkeypatch.setattr(precon_score, "checkout", lambda: Path("/the/checkout"))
    with pytest.raises(SystemExit) as e:
        precon_score.main(["--root", str(tmp_path / "s"), "brawl-set"])
    assert e.value.code == 0
    assert seen == [Path("/the/checkout/docs/plans/precon-audit/brawl-set")]
