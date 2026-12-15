"""Tests for the phase-rs subprocess wrapper."""

from __future__ import annotations

import hashlib
import io
import json
import subprocess
import urllib.error
from pathlib import Path
from unittest.mock import MagicMock

import pytest

from mtg_utils import _phase

_DATA_URL = "https://data.phase-rs.dev/card-data-deadbeef.json"


def _manifest_body(
    payload: bytes, *, entry: str = "card-data.json", sha256: str | None = ...
) -> bytes:
    """A release-server manifest (schema 1) whose ``entry`` points at
    ``_DATA_URL`` with ``payload``'s real sha256 (pass ``sha256=`` to lie)."""
    digest = hashlib.sha256(payload).hexdigest() if sha256 is ... else sha256
    return json.dumps(
        {"schema": 1, "data": [{"name": entry, "sha256": digest, "url": _DATA_URL}]}
    ).encode()


class _FakeUrlopen:
    """Stand-in for ``urllib.request.urlopen`` that serves bytes and counts hits.

    ``body`` serves every URL; pass ``routes`` to serve the manifest fetch and
    the CDN data fetch different bytes (matched by URL substring, first hit
    wins).
    """

    def __init__(
        self, body: bytes = b"", routes: list[tuple[str, bytes]] | None = None
    ) -> None:
        self._body = body
        self._routes = routes or []
        self.calls: list[str] = []

    def __call__(self, request, *_a, **_kw):
        # ``request`` is a urllib.request.Request — record the URL it targets.
        url = getattr(request, "full_url", str(request))
        self.calls.append(url)
        for fragment, body in self._routes:
            if fragment in url:
                return io.BytesIO(body)
        return io.BytesIO(self._body)


def _fake_card_data_fetch(payload: bytes, **manifest_kwargs) -> _FakeUrlopen:
    """A fake urlopen serving the two-step manifest → CDN card-data flow."""
    return _FakeUrlopen(
        routes=[
            ("releases/download", _manifest_body(payload, **manifest_kwargs)),
            ("data.phase-rs.dev", payload),
        ]
    )


class TestPhaseTag:
    def test_phase_tag_is_pinned(self):
        assert _phase.PHASE_TAG == "v0.133.0"


class TestCacheLayout:
    def test_default_cache_dir(self, monkeypatch, tmp_path):
        monkeypatch.delenv("MTG_SKILLS_CACHE_DIR", raising=False)
        monkeypatch.setenv("HOME", str(tmp_path))
        cache = _phase.cache_dir()
        assert cache == tmp_path / ".cache" / "mtg-skills" / "phase"

    def test_cache_dir_overridable(self, monkeypatch, tmp_path):
        monkeypatch.setenv("MTG_SKILLS_CACHE_DIR", str(tmp_path / "x"))
        cache = _phase.cache_dir()
        assert cache == tmp_path / "x" / "phase"


class TestBinaryLookup:
    def test_uses_env_override_when_set(self, monkeypatch, tmp_path):
        bin_path = tmp_path / "ai-duel"
        bin_path.write_text("#!/bin/sh\n")
        bin_path.chmod(0o755)
        monkeypatch.setenv("MTG_SKILLS_PHASE_BIN", str(bin_path))
        assert _phase.find_binary("ai-duel") == bin_path

    def test_uses_cache_when_built(self, monkeypatch, tmp_path):
        monkeypatch.delenv("MTG_SKILLS_PHASE_BIN", raising=False)
        monkeypatch.setenv("MTG_SKILLS_CACHE_DIR", str(tmp_path))
        target = tmp_path / "phase" / "phase.git" / "target" / "release"
        target.mkdir(parents=True)
        bin_path = target / "ai-duel"
        bin_path.write_text("#!/bin/sh\n")
        bin_path.chmod(0o755)
        assert _phase.find_binary("ai-duel") == bin_path

    def test_raises_clear_error_when_missing(self, monkeypatch, tmp_path):
        monkeypatch.delenv("MTG_SKILLS_PHASE_BIN", raising=False)
        monkeypatch.setenv("MTG_SKILLS_CACHE_DIR", str(tmp_path))
        with pytest.raises(_phase.PhaseNotInstalledError) as excinfo:
            _phase.find_binary("ai-duel")
        assert "playtest-install-phase" in str(excinfo.value)

    def test_env_override_set_but_binary_missing_raises(self, monkeypatch, tmp_path):
        # Env var points to a directory that doesn't contain the requested binary.
        monkeypatch.setenv("MTG_SKILLS_PHASE_BIN", str(tmp_path))
        with pytest.raises(_phase.PhaseNotInstalledError) as excinfo:
            _phase.find_binary("ai-duel")
        msg = str(excinfo.value)
        assert "MTG_SKILLS_PHASE_BIN" in msg
        assert str(tmp_path) in msg


class TestInstall:
    def test_install_runs_clone_then_cargo_binaries_only(self, monkeypatch, tmp_path):
        # Binaries-only now: no card-data-gen (setup.sh) step — card-data comes
        # from ensure_card_data, not from this cargo build.
        monkeypatch.setenv("MTG_SKILLS_CACHE_DIR", str(tmp_path))
        calls: list[list[str]] = []

        def fake_run(cmd, **_kwargs):
            calls.append(cmd)
            r = MagicMock()
            r.returncode = 0
            joined = " ".join(cmd) if isinstance(cmd, list) else str(cmd)
            r.stdout = "abc1234def5678\n" if "rev-parse" in joined else ""
            r.stderr = ""
            return r

        monkeypatch.setattr("subprocess.run", fake_run)
        monkeypatch.setattr(_phase, "_ensure_prereqs", lambda: None)
        # Hermetic: stub card-data (no download) + the ai-duel patch (no repo files
        # exist under the mocked clone — the patch is exercised in its own test).
        stub_cd = tmp_path / "stub-card-data.json"
        stub_cd.write_text("{}")
        monkeypatch.setattr(_phase, "ensure_card_data", lambda: stub_cd)
        monkeypatch.setattr(_phase, "_apply_duel_files_patch", lambda _repo: None)

        _phase.install_phase()

        joined = [" ".join(c) if isinstance(c, list) else c for c in calls]
        clone_idx = next(i for i, c in enumerate(joined) if "git clone" in c)
        build_idx = next(
            i for i, c in enumerate(joined) if "cargo build" in c and "ai-duel" in c
        )
        assert clone_idx < build_idx, f"clone must precede cargo build: {joined}"
        # No card-data-gen step in the binaries-only flow.
        assert not any("setup.sh" in c for c in joined), (
            f"install_phase must not run the card-data-gen setup.sh: {joined}"
        )

        version_file = _phase.cache_dir() / "version.txt"
        assert version_file.exists(), "install_phase must write version.txt"
        assert version_file.read_text().strip() == "abc1234def5678"

    @pytest.mark.parametrize(
        ("checked_out", "expect_move"),
        [
            ("v0.45.0", True),  # a clone left at an earlier pin
            (None, True),  # HEAD untagged (describe fails)
            (_phase.PHASE_TAG, False),  # already at the pin: nothing to fetch
        ],
    )
    def test_existing_clone_is_moved_to_the_pinned_tag(
        self, monkeypatch, tmp_path, checked_out, expect_move
    ):
        """An existing clone (the directory the first install left behind) is
        NOT a clone at the pinned tag: the v0.66.0 pin bump found the cache
        still checked out at v0.45.0 because ``install_phase`` only ever
        cloned when the directory was absent. A stale clone must be fetched
        + checked out at ``PHASE_TAG`` before the cargo build; a clone
        already at the pin must not be touched."""
        monkeypatch.setenv("MTG_SKILLS_CACHE_DIR", str(tmp_path))
        repo = _phase._repo_dir()
        repo.mkdir(parents=True)
        calls: list[list[str]] = []

        def fake_run(cmd, **_kwargs):
            calls.append(cmd)
            r = MagicMock()
            joined = " ".join(cmd)
            if "describe" in joined:
                r.returncode = 0 if checked_out else 128
                r.stdout = (checked_out or "") + "\n"
            else:
                r.returncode = 0
                r.stdout = "abc1234def5678\n" if "rev-parse" in joined else ""
            r.stderr = ""
            return r

        monkeypatch.setattr("subprocess.run", fake_run)
        monkeypatch.setattr(_phase, "_ensure_prereqs", lambda: None)
        stub_cd = tmp_path / "stub-card-data.json"
        stub_cd.write_text("{}")
        monkeypatch.setattr(_phase, "ensure_card_data", lambda: stub_cd)
        monkeypatch.setattr(_phase, "_apply_duel_files_patch", lambda _repo: None)

        _phase.install_phase()

        joined = [" ".join(c) for c in calls]
        assert not any("git clone" in c for c in joined), joined
        fetches = [c for c in joined if c.startswith("git fetch")]
        checkouts = [c for c in joined if c.startswith("git checkout")]
        build_idx = next(i for i, c in enumerate(joined) if "cargo build" in c)
        if expect_move:
            assert fetches == [f"git fetch --depth=1 origin tag {_phase.PHASE_TAG}"]
            assert checkouts == [f"git checkout --force {_phase.PHASE_TAG}"]
            assert joined.index(checkouts[0]) < build_idx
        else:
            assert not fetches, joined
            assert not checkouts, joined


class TestDuelFilesPatch:
    # Minimal ai_duel.rs carrying the five patch anchors (phase v0.133.0's shape:
    # options parsed into a CliOptions struct).
    _FAKE_SRC = (
        "struct CliOptions {\n"
        "    matchup: String,\n"
        "}\n\n"
        "fn parse_cli() -> CliOptions {\n"
        "    let mut cli = CliOptions {\n"
        '            matchup: "red-vs-green".to_string(),\n'
        "    };\n"
        "    while let Some(arg) = args.next() {\n"
        "        match arg {\n"
        '            "--matchup" => cli.matchup = take_value(&mut args, "--matchup")?.clone(),\n'
        "        }\n"
        "    }\n"
        "    cli\n"
        "}\n\n"
        "fn main() {\n"
        "    match cli.mode {\n"
        "        Mode::Single => run_single(),\n"
        "    }\n"
        "}\n\n"
        "fn run_game() {}\n"
    )

    def _write_src(self, tmp_path):
        src = tmp_path / "crates" / "phase-ai" / "src" / "bin" / "ai_duel.rs"
        src.parent.mkdir(parents=True)
        src.write_text(self._FAKE_SRC)
        return src

    def test_applies_every_edit(self, tmp_path):
        src = self._write_src(tmp_path)
        _phase._apply_duel_files_patch(tmp_path)
        text = src.read_text()
        assert _phase._DUEL_FILES_MARKER in text
        assert "matchup_files: Option<(PathBuf, PathBuf)>" in text
        assert '"--matchup-files" =>' in text
        assert "fn run_matchup_files(" in text
        assert "fn read_deck_file(" in text
        # dispatch grafted ahead of the mode match
        assert text.index(
            "if let Some((ref a, ref b)) = cli.matchup_files"
        ) < text.index("match cli.mode {")

    def test_idempotent(self, tmp_path):
        src = self._write_src(tmp_path)
        _phase._apply_duel_files_patch(tmp_path)
        once = src.read_text()
        _phase._apply_duel_files_patch(tmp_path)  # second call is a no-op
        assert src.read_text() == once

    def test_missing_anchor_fails_loud(self, tmp_path):
        src = tmp_path / "crates" / "phase-ai" / "src" / "bin" / "ai_duel.rs"
        src.parent.mkdir(parents=True)
        src.write_text("fn main() {}\n")  # none of the anchors present
        with pytest.raises(_phase.PhaseRuntimeError) as excinfo:
            _phase._apply_duel_files_patch(tmp_path)
        assert "anchor" in str(excinfo.value)


class TestCoverageGate:
    @pytest.fixture
    def phase_card_data(self, monkeypatch, tmp_path):
        """Stand up a cached card-data.json at the tag-versioned cache path.

        Pre-seeding the cache path means ``ensure_card_data`` returns it with no
        download.
        """
        monkeypatch.setenv("MTG_SKILLS_CACHE_DIR", str(tmp_path))
        path = _phase._card_data_path()
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            json.dumps(
                {
                    "cards": [
                        {"name": "Mountain"},
                        {"name": "Lightning Bolt"},
                        {"name": "Goblin Guide"},
                    ],
                }
            )
        )
        # Clear any cached supported-name set from earlier tests.
        _phase.load_supported_card_names.cache_clear()
        return path

    def test_loads_supported_set(self, phase_card_data):
        names = _phase.load_supported_card_names()
        # Supported names are lowercased for case-insensitive matching.
        assert "mountain" in names
        assert "lightning bolt" in names
        assert "goblin guide" in names

    def test_loads_flat_schema(self, monkeypatch, tmp_path):
        # phase v0.1.19 ships card-data.json as a flat {lowercased-name: record}
        # dict, NOT {"cards": [...]}. Reading data.get("cards", []) against it
        # returned an empty set, marking every card unsupported.
        monkeypatch.setenv("MTG_SKILLS_CACHE_DIR", str(tmp_path))
        path = _phase._card_data_path()
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            json.dumps(
                {
                    "sol ring": {"name": "Sol Ring"},
                    "lightning bolt": {"name": "Lightning Bolt"},
                }
            )
        )
        _phase.load_supported_card_names.cache_clear()
        names = _phase.load_supported_card_names()
        assert "sol ring" in names
        assert "lightning bolt" in names
        # Proper-case deck input still resolves against the lowercased set.
        report = _phase.coverage_report(["Sol Ring", "Lightning Bolt"])
        assert report["status"] == "full"
        assert report["supported_pct"] == 1.0
        _phase.load_supported_card_names.cache_clear()

    def test_coverage_full(self, phase_card_data):
        report = _phase.coverage_report(["Mountain", "Lightning Bolt"])
        assert report["status"] == "full"
        assert report["supported_pct"] == 1.0

    def test_coverage_warn(self, phase_card_data):
        # 2 of 3 = 66% — below default 90% threshold => "blocked"
        # but with threshold=0.5 should be "warn"
        report = _phase.coverage_report(
            ["Mountain", "Lightning Bolt", "Foo Bar"],
            threshold=0.5,
        )
        assert report["status"] == "warn"
        assert "Foo Bar" in report["missing"]

    def test_coverage_blocked(self, phase_card_data):
        # 1 of 3 = 33% supported, default threshold 0.9 => blocked
        report = _phase.coverage_report(
            ["Mountain", "Foo", "Bar"],
        )
        assert report["status"] == "blocked"
        assert sorted(report["missing"]) == ["Bar", "Foo"]


class TestDeckConversion:
    def test_to_phase_deck_drops_set_codes_and_extras(self):
        deck = {
            "format": "modern",
            "commanders": [],
            "cards": [
                {"name": "Mountain", "quantity": 20, "set": "FDN"},
                {"name": "Lightning Bolt", "quantity": 4},
            ],
        }
        out = _phase.to_phase_deck(deck, label="Aggro")
        assert out["name"] == "Aggro"
        assert out["format"] == "modern"
        assert {"name": "Mountain", "count": 20} in out["main"]
        assert {"name": "Lightning Bolt", "count": 4} in out["main"]
        # Extra fields stripped
        assert all(set(e.keys()) == {"name", "count"} for e in out["main"])

    def test_to_phase_deck_includes_commander(self):
        deck = {
            "format": "commander",
            "commanders": [{"name": "Krenko, Mob Boss", "quantity": 1}],
            "cards": [{"name": "Mountain", "quantity": 99}],
        }
        out = _phase.to_phase_deck(deck, label="Krenko")
        assert out["commander"] == ["Krenko, Mob Boss"]
        # Commander in main too (phase requires it).
        names = [e["name"] for e in out["main"]]
        assert "Krenko, Mob Boss" in names


def _duel_summary(n: int) -> str:
    """ai-duel's stderr batch summary for an ``n``-game batch: P0 wins half (rounded
    down), P1 all but one of the rest, one draw."""
    p0 = n // 2
    p1 = max(n - p0 - 1, 0)
    draws = n - p0 - p1
    return (
        f"\nResults ({n} games, seed: 0, difficulty: Medium, matchup: files):\n"
        f"  P0 (A) wins:   {p0} (0.0%)\n"
        f"  P1 (B) wins:   {p1} (0.0%)\n"
        f"  Draws/aborted:    {draws} (0.0%)\n"
        "  Avg turns: 7.0\n"
        "  Avg duration: 2000ms\n"
    )


@pytest.fixture
def duel_env(monkeypatch, tmp_path):
    """A fake ai-duel install plus two deck files; returns ``(deck_a, deck_b)``."""
    bin_path = tmp_path / "ai-duel"
    bin_path.write_text("#!/bin/sh\n")
    bin_path.chmod(0o755)
    monkeypatch.setenv("MTG_SKILLS_PHASE_BIN", str(bin_path))
    # v0.8.0: ai-duel reads <data-root>/card-data.json + prints to stderr.
    root = tmp_path / "root"
    root.mkdir()
    (root / "card-data.json").write_text("{}")
    monkeypatch.setattr(_phase, "_binary_data_root", lambda: root)
    deck_a = tmp_path / "a.json"
    deck_b = tmp_path / "b.json"
    deck_a.write_text(json.dumps({"name": "A", "format": "modern", "main": []}))
    deck_b.write_text(json.dumps({"name": "B", "format": "modern", "main": []}))
    return deck_a, deck_b


def _fake_ai_duel(calls: list, *, timeout_on: int | None = None):
    """A ``subprocess.run`` stand-in answering each ``--batch n`` with a summary;
    call number ``timeout_on`` (0-based) times out instead."""

    def fake_run(cmd, **kwargs):
        calls.append((cmd, kwargs))
        if timeout_on is not None and len(calls) - 1 == timeout_on:
            raise subprocess.TimeoutExpired(cmd, kwargs.get("timeout"))
        r = MagicMock()
        r.returncode = 0
        r.stderr = _duel_summary(int(cmd[cmd.index("--batch") + 1]))
        return r

    return fake_run


def _arg(cmd: list[str], flag: str) -> str:
    return cmd[cmd.index(flag) + 1]


class TestRunDuel:
    def test_runs_the_batch_in_chunks_and_aggregates(self, monkeypatch, duel_env):
        a, b = duel_env
        calls: list = []
        monkeypatch.setattr("subprocess.run", _fake_ai_duel(calls))

        result = _phase.run_duel(
            a, b, games=50, seed=42, format_="modern", timeout_s=300
        )

        # 50 games → chunks of 10 (the minimum chunk size).
        assert [int(_arg(c, "--batch")) for c, _ in calls] == [10] * 5
        cmd = calls[0][0]
        assert "--matchup-files" in cmd
        assert str(_phase._binary_data_root()) in cmd  # data-root positional
        assert result["wins_p0"] == 25  # 5 x 5
        assert result["wins_p1"] == 20  # 5 x 4
        assert result["draws"] == 5
        assert result["avg_turns"] == 7.0
        assert result["avg_duration_ms"] == 2000
        assert result["games"] == result["games_completed"] == 50
        assert result["games_requested"] == 50
        assert result["timed_out"] is False
        assert result["status"] == "ok"

    def test_chunk_seeds_replay_a_single_batch(self, monkeypatch, duel_env):
        # ai-duel seeds game i of a batch seed + i, so chunk k starts at seed + its
        # first game's index: the chunked run plays exactly the games one batch would.
        a, b = duel_env
        calls: list = []
        monkeypatch.setattr("subprocess.run", _fake_ai_duel(calls))
        _phase.run_duel(a, b, games=25, seed=100, format_="modern", timeout_s=300)
        assert [
            (int(_arg(c, "--seed")), int(_arg(c, "--batch"))) for c, _ in calls
        ] == [
            (100, 10),
            (110, 10),
            (120, 5),
        ]

    def test_no_seed_draws_one_so_chunks_do_not_overlap(self, monkeypatch, duel_env):
        a, b = duel_env
        calls: list = []
        monkeypatch.setattr("subprocess.run", _fake_ai_duel(calls))
        result = _phase.run_duel(
            a, b, games=30, seed=None, format_="modern", timeout_s=300
        )
        seeds = [int(_arg(c, "--seed")) for c, _ in calls]
        assert seeds == [result["seed"], result["seed"] + 10, result["seed"] + 20]

    def test_timeout_keeps_the_chunks_that_finished(self, monkeypatch, duel_env):
        a, b = duel_env
        calls: list = []
        monkeypatch.setattr("subprocess.run", _fake_ai_duel(calls, timeout_on=2))

        result = _phase.run_duel(
            a, b, games=50, seed=0, format_="modern", timeout_s=300
        )

        assert result["games_completed"] == result["games"] == 20
        assert result["games_requested"] == 50
        assert result["timed_out"] is True
        assert result["status"] == "timeout"
        assert result["wins_p0"] == 10
        assert result["draws"] == 2
        assert result["avg_turns"] == 7.0

    def test_timeout_before_any_game_reports_none(self, monkeypatch, duel_env):
        a, b = duel_env
        calls: list = []
        monkeypatch.setattr("subprocess.run", _fake_ai_duel(calls, timeout_on=0))
        result = _phase.run_duel(
            a, b, games=50, seed=0, format_="modern", timeout_s=300
        )
        assert result["games_completed"] == 0
        assert result["timed_out"] is True
        assert result["avg_turns"] == 0.0
        assert result["avg_duration_ms"] == 0

    def test_each_chunk_gets_only_the_budget_left(self, monkeypatch, duel_env):
        # The budget covers the whole run: each chunk's timeout is what remains, and
        # once it's spent no further chunk starts.
        a, b = duel_env
        clock = iter([0.0, 0.0, 120.0, 250.0, 301.0])
        monkeypatch.setattr(_phase, "_monotonic", lambda: next(clock))
        calls: list = []
        monkeypatch.setattr("subprocess.run", _fake_ai_duel(calls))

        result = _phase.run_duel(
            a, b, games=50, seed=0, format_="modern", timeout_s=300
        )

        assert [kw["timeout"] for _, kw in calls] == [300.0, 180.0, 50.0]
        assert result["games_completed"] == 30
        assert result["timed_out"] is True


class TestDeckConversionPassthrough:
    def test_passes_through_phase_native_input(self):
        phase_deck = {
            "name": "Affinity",
            "format": "modern",
            "main": [{"name": "Mountain", "count": 4}],
        }
        out = _phase.to_phase_deck(phase_deck, label="X")
        assert out["name"] == "X"  # relabeled
        assert out["format"] == "modern"
        assert out["main"] == [{"name": "Mountain", "count": 4}]
        # No commander field if not in input.
        assert "commander" not in out

    def test_passes_through_commander_field_when_present(self):
        phase_deck = {
            "name": "Krenko",
            "format": "commander",
            "main": [{"name": "Mountain", "count": 99}],
            "commander": ["Krenko, Mob Boss"],
        }
        out = _phase.to_phase_deck(phase_deck, label="Y")
        assert out["name"] == "Y"
        assert out["commander"] == ["Krenko, Mob Boss"]

    def test_non_phase_native_still_converts(self):
        deck = {
            "format": "modern",
            "commanders": [],
            "cards": [{"name": "Lightning Bolt", "quantity": 4}],
        }
        out = _phase.to_phase_deck(deck, label="Burn")
        assert {"name": "Lightning Bolt", "count": 4} in out["main"]


class TestRunDuelError:
    def test_called_process_error_raises_phase_runtime(self, monkeypatch, tmp_path):
        bin_path = tmp_path / "ai-duel"
        bin_path.write_text("#!/bin/sh\n")
        bin_path.chmod(0o755)
        monkeypatch.setenv("MTG_SKILLS_PHASE_BIN", str(bin_path))
        root = tmp_path / "root"
        root.mkdir()
        (root / "card-data.json").write_text("{}")
        monkeypatch.setattr(_phase, "_binary_data_root", lambda: root)

        def fake_run(cmd, **_kwargs):
            raise subprocess.CalledProcessError(
                returncode=2,
                cmd=cmd,
                stderr="card 'Foo' not implemented",
            )

        monkeypatch.setattr("subprocess.run", fake_run)

        a = tmp_path / "a.json"
        b = tmp_path / "b.json"
        a.write_text("{}")
        b.write_text("{}")

        with pytest.raises(_phase.PhaseRuntimeError) as excinfo:
            _phase.run_duel(a, b, games=10, seed=0, format_="modern", timeout_s=60)
        assert excinfo.value.stderr == "card 'Foo' not implemented"
        assert "code 2" in str(excinfo.value)


@pytest.fixture
def commander_env(monkeypatch, tmp_path):
    """A fake ai-commander install plus four commander decks; returns the decks."""
    bin_path = tmp_path / "ai-commander"
    bin_path.write_text("#!/bin/sh\n")
    bin_path.chmod(0o755)
    monkeypatch.setenv("MTG_SKILLS_PHASE_BIN", str(bin_path.parent))
    root = tmp_path / "root"
    root.mkdir()
    (root / "card-data.json").write_text("{}")
    monkeypatch.setattr(_phase, "_binary_data_root", lambda: root)
    decks = [tmp_path / f"d{i}.json" for i in range(4)]
    for d in decks:
        d.write_text(json.dumps({"name": d.stem, "main": [], "commander": ["X"]}))
    return decks


def _fake_ai_commander(calls: list, *, timeout_on: int | None = None):
    """A ``subprocess.run`` stand-in playing one game per call, won by seat
    ``call % 4`` in 10 turns; call number ``timeout_on`` (0-based) times out."""

    def fake_run(cmd, **kwargs):
        calls.append((cmd, kwargs))
        if timeout_on is not None and len(calls) - 1 == timeout_on:
            raise subprocess.TimeoutExpired(cmd, kwargs.get("timeout"))
        r = MagicMock()
        r.returncode = 0
        r.stdout = f"Turns played: 10\nWinner: P{(len(calls) - 1) % 4}\n"
        return r

    return fake_run


class TestRunCommanderBudget:
    def test_seeds_each_game_from_the_base_seed(self, monkeypatch, commander_env):
        calls: list = []
        monkeypatch.setattr("subprocess.run", _fake_ai_commander(calls))
        result = _phase.run_commander(commander_env, games=3, seed=7, timeout_s=600)
        assert [int(_arg(c, "--seed")) for c, _ in calls] == [7, 8, 9]
        assert result["seed"] == 7
        assert result["games_completed"] == result["games_requested"] == 3
        assert result["timed_out"] is False

    def test_no_seed_draws_one_so_the_run_replays(self, monkeypatch, commander_env):
        calls: list = []
        monkeypatch.setattr("subprocess.run", _fake_ai_commander(calls))
        result = _phase.run_commander(commander_env, games=3, seed=None, timeout_s=600)
        seeds = [int(_arg(c, "--seed")) for c, _ in calls]
        assert seeds == [result["seed"], result["seed"] + 1, result["seed"] + 2]

    def test_timeout_keeps_the_games_that_finished(self, monkeypatch, commander_env):
        calls: list = []
        monkeypatch.setattr("subprocess.run", _fake_ai_commander(calls, timeout_on=5))
        result = _phase.run_commander(commander_env, games=8, seed=0, timeout_s=600)
        assert result["games_completed"] == result["games"] == 5
        assert result["games_requested"] == 8
        assert result["timed_out"] is True
        assert result["status"] == "timeout"
        assert result["winners_by_seat"] == [2, 1, 1, 1]
        assert result["avg_turns"] == 10.0

    def test_timeout_before_any_game_reports_none(self, monkeypatch, commander_env):
        calls: list = []
        monkeypatch.setattr("subprocess.run", _fake_ai_commander(calls, timeout_on=0))
        result = _phase.run_commander(commander_env, games=4, seed=0, timeout_s=600)
        assert result["games_completed"] == 0
        assert result["timed_out"] is True
        assert result["winners_by_seat"] == [0, 0, 0, 0]
        assert result["avg_turns"] == 0.0

    def test_each_game_gets_only_the_budget_left(self, monkeypatch, commander_env):
        # The budget covers the whole run: each game's timeout is what remains, and
        # once it's spent no further game starts.
        clock = iter([0.0, 0.0, 120.0, 250.0, 301.0])
        monkeypatch.setattr(_phase, "_monotonic", lambda: next(clock))
        calls: list = []
        monkeypatch.setattr("subprocess.run", _fake_ai_commander(calls))
        result = _phase.run_commander(commander_env, games=10, seed=0, timeout_s=300)
        assert [kw["timeout"] for _, kw in calls] == [300.0, 180.0, 50.0]
        assert result["games_completed"] == 3
        assert result["timed_out"] is True


class TestRunCommander:
    def test_runs_4_player_commander(self, monkeypatch, tmp_path):
        bin_path = tmp_path / "ai-commander"
        bin_path.write_text("#!/bin/sh\n")
        bin_path.chmod(0o755)
        monkeypatch.setenv("MTG_SKILLS_PHASE_BIN", str(bin_path.parent))
        # v0.8.0: ai-commander reads <data-root>/card-data.json; stub the root.
        root = tmp_path / "root"
        root.mkdir()
        (root / "card-data.json").write_text("{}")
        monkeypatch.setattr(_phase, "_binary_data_root", lambda: root)

        # One subprocess call per game; aggregate parsed "Winner: P<seat>" lines.
        # 30 games → 12/8/6/4 wins across the four seats.
        seq = [0] * 12 + [1] * 8 + [2] * 6 + [3] * 4
        calls = {"i": 0}

        def fake_run(cmd, **_kwargs):
            # A real feed must be written off-root and passed via --feed.
            feed = cmd[cmd.index("--feed") + 1]
            assert json.loads(Path(feed).read_text())["decks"]  # 4 feed entries
            assert str(root) in cmd  # data-root positional
            seat = seq[calls["i"]]
            calls["i"] += 1
            r = MagicMock()
            r.returncode = 0
            r.stdout = (
                f"=== RESULT ===\nTurns played: 15\n\n"
                f"Game ended cleanly. Winner: P{seat}\n"
            )
            return r

        monkeypatch.setattr("subprocess.run", fake_run)

        decks = [tmp_path / f"d{i}.json" for i in range(4)]
        for d in decks:
            d.write_text(
                json.dumps(
                    {
                        "name": d.stem,
                        "format": "commander",
                        "main": [],
                        "commander": ["X"],
                    }
                )
            )

        result = _phase.run_commander(decks, games=30, seed=1, timeout_s=600)
        assert result["status"] == "ok"
        assert result["winners_by_seat"] == [12, 8, 6, 4]
        assert result["games"] == 30
        assert result["draws"] == 0
        assert result["avg_turns"] == 15.0

    def test_draw_when_no_winner_line(self, monkeypatch, tmp_path):
        bin_path = tmp_path / "ai-commander"
        bin_path.write_text("#!/bin/sh\n")
        bin_path.chmod(0o755)
        monkeypatch.setenv("MTG_SKILLS_PHASE_BIN", str(bin_path.parent))
        root = tmp_path / "root"
        root.mkdir()
        (root / "card-data.json").write_text("{}")
        monkeypatch.setattr(_phase, "_binary_data_root", lambda: root)

        def fake_run(_cmd, **_kwargs):
            r = MagicMock()
            r.returncode = 0
            r.stdout = "=== RESULT ===\nGame aborted at action cap.\n"
            return r

        monkeypatch.setattr("subprocess.run", fake_run)
        decks = [tmp_path / f"d{i}.json" for i in range(4)]
        for d in decks:
            d.write_text(json.dumps({"name": d.stem, "main": [], "commander": ["X"]}))
        result = _phase.run_commander(decks, games=2, seed=1, timeout_s=600)
        assert result["status"] == "ok"
        assert result["winners_by_seat"] == [0, 0, 0, 0]
        assert result["draws"] == 2


class TestEnsureCardData:
    def test_returns_cached_path_without_downloading(self, monkeypatch, tmp_path):
        monkeypatch.setenv("MTG_SKILLS_CACHE_DIR", str(tmp_path))
        dest = _phase._card_data_path()
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text('{"sol ring": {"name": "Sol Ring"}}')

        fake = _FakeUrlopen(b"unused")
        monkeypatch.setattr("urllib.request.urlopen", fake)

        out = _phase.ensure_card_data()
        assert out == dest
        assert fake.calls == [], "must NOT download when the cache exists"

    def test_downloads_via_manifest_to_tag_versioned_path(self, monkeypatch, tmp_path):
        monkeypatch.setenv("MTG_SKILLS_CACHE_DIR", str(tmp_path))
        payload = b'{"lightning bolt": {"name": "Lightning Bolt"}}'
        fake = _fake_card_data_fetch(payload)
        monkeypatch.setattr("urllib.request.urlopen", fake)

        out = _phase.ensure_card_data()

        expected = (
            tmp_path / "phase" / "card-data" / f"card-data-{_phase.PHASE_TAG}.json"
        )
        assert out == expected
        assert out.read_bytes() == payload
        # Two-step: the tag's release manifest, then the CDN data URL it names.
        assert len(fake.calls) == 2
        assert _phase.release_manifest_asset() in fake.calls[0]
        assert _phase.PHASE_TAG in fake.calls[0]
        assert fake.calls[1] == _DATA_URL

    def test_keyed_by_phase_tag_refetches_on_bump(self, monkeypatch, tmp_path):
        monkeypatch.setenv("MTG_SKILLS_CACHE_DIR", str(tmp_path))

        # Seed the cache for the current tag → no download.
        first = _fake_card_data_fetch(b'{"a": {"name": "A"}}')
        monkeypatch.setattr("urllib.request.urlopen", first)
        path_v1 = _phase.ensure_card_data()
        assert len(first.calls) == 2
        # Idempotent: second call for the SAME tag does not re-download.
        again = _phase.ensure_card_data()
        assert again == path_v1
        assert len(first.calls) == 2

        # A tag bump points at a different path and refetches.
        monkeypatch.setattr(_phase, "PHASE_TAG", "v9.9.9")
        second = _fake_card_data_fetch(b'{"b": {"name": "B"}}')
        monkeypatch.setattr("urllib.request.urlopen", second)
        path_v2 = _phase.ensure_card_data()
        assert path_v2 != path_v1
        assert "v9.9.9" in path_v2.name
        assert len(second.calls) == 2
        # Old tag's cache file is untouched.
        assert path_v1.exists()

    def test_fails_loud_when_manifest_lacks_card_data(self, monkeypatch, tmp_path):
        monkeypatch.setenv("MTG_SKILLS_CACHE_DIR", str(tmp_path))
        # Manifest carries only some other data file.
        fake = _fake_card_data_fetch(b"x", entry="draft-pools.json")
        monkeypatch.setattr("urllib.request.urlopen", fake)

        with pytest.raises(RuntimeError) as excinfo:
            _phase.ensure_card_data()
        msg = str(excinfo.value)
        assert "card-data.json" in msg
        assert _phase.PHASE_TAG in msg
        # No partial cache file left behind on failure.
        assert not _phase._card_data_path().exists()

    def test_fails_loud_on_checksum_mismatch(self, monkeypatch, tmp_path):
        monkeypatch.setenv("MTG_SKILLS_CACHE_DIR", str(tmp_path))
        fake = _fake_card_data_fetch(b'{"a": {"name": "A"}}', sha256="0" * 64)
        monkeypatch.setattr("urllib.request.urlopen", fake)

        with pytest.raises(RuntimeError) as excinfo:
            _phase.ensure_card_data()
        assert "checksum mismatch" in str(excinfo.value)
        assert not _phase._card_data_path().exists()


class TestEnsureKnownTokens:
    """task #92 — the known-tokens.toml raw-file fetch. Unlike
    :func:`_phase.ensure_card_data`, this ensure NEVER raises: it degrades to
    ``None`` on any failure (network error, bad tag, whatever)."""

    def test_returns_cached_path_without_downloading(self, monkeypatch, tmp_path):
        monkeypatch.setenv("MTG_SKILLS_CACHE_DIR", str(tmp_path))
        dest = _phase._known_tokens_path()
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text("[[token]]\nid = 'x'\n")

        fake = _FakeUrlopen(b"unused")
        monkeypatch.setattr("urllib.request.urlopen", fake)

        out = _phase.ensure_known_tokens()
        assert out == dest
        assert fake.calls == [], "must NOT download when the cache exists"

    def test_downloads_to_tag_versioned_path(self, monkeypatch, tmp_path):
        monkeypatch.setenv("MTG_SKILLS_CACHE_DIR", str(tmp_path))
        payload = b"[[token]]\nid = 'abc'\n"
        fake = _FakeUrlopen(payload)
        monkeypatch.setattr("urllib.request.urlopen", fake)

        out = _phase.ensure_known_tokens()

        expected = (
            tmp_path
            / "phase"
            / "known-tokens"
            / f"known-tokens-{_phase.PHASE_TAG}.toml"
        )
        assert out == expected
        assert out.read_bytes() == payload
        assert len(fake.calls) == 1
        assert _phase.PHASE_TAG in fake.calls[0]
        assert "known-tokens.toml" in fake.calls[0]
        assert "raw.githubusercontent.com" in fake.calls[0]

    def test_keyed_by_phase_tag_refetches_on_bump(self, monkeypatch, tmp_path):
        monkeypatch.setenv("MTG_SKILLS_CACHE_DIR", str(tmp_path))
        first = _FakeUrlopen(b"[[token]]\nid = 'a'\n")
        monkeypatch.setattr("urllib.request.urlopen", first)
        path_v1 = _phase.ensure_known_tokens()
        assert len(first.calls) == 1

        again = _phase.ensure_known_tokens()
        assert again == path_v1
        assert len(first.calls) == 1  # no re-download for the same tag

        monkeypatch.setattr(_phase, "PHASE_TAG", "v9.9.9")
        second = _FakeUrlopen(b"[[token]]\nid = 'b'\n")
        monkeypatch.setattr("urllib.request.urlopen", second)
        path_v2 = _phase.ensure_known_tokens()
        assert path_v2 != path_v1
        assert "v9.9.9" in path_v2.name
        assert len(second.calls) == 1
        assert path_v1.exists()  # old tag's cache untouched

    def test_degrades_to_none_on_network_error(self, monkeypatch, tmp_path):
        """Graceful, NOT loud — the substrate contributes nothing rather
        than crashing every caller of :func:`_phase.ensure_card_data`'s
        sibling ensure."""
        monkeypatch.setenv("MTG_SKILLS_CACHE_DIR", str(tmp_path))

        def _boom(*_a, **_kw):
            raise urllib.error.URLError("offline")

        monkeypatch.setattr("urllib.request.urlopen", _boom)
        assert _phase.ensure_known_tokens() is None
        assert not _phase._known_tokens_path().exists()

    def test_a_404_is_remembered_for_the_tag(self, monkeypatch, tmp_path):
        monkeypatch.setenv("MTG_SKILLS_CACHE_DIR", str(tmp_path))
        calls = []

        def _missing(request, *_a, **_kw):
            calls.append(request.full_url)
            raise urllib.error.HTTPError(request.full_url, 404, "Not Found", {}, None)

        monkeypatch.setattr("urllib.request.urlopen", _missing)
        assert _phase.ensure_known_tokens() is None
        assert _phase.ensure_known_tokens() is None
        assert len(calls) == 1, "the second call must not ask again"

        # a later tag is asked afresh
        monkeypatch.setattr(_phase, "PHASE_TAG", "v9.9.9")
        assert _phase.ensure_known_tokens() is None
        assert len(calls) == 2
        assert "v9.9.9" in calls[1]

    def test_a_connection_error_is_not_remembered(self, monkeypatch, tmp_path):
        monkeypatch.setenv("MTG_SKILLS_CACHE_DIR", str(tmp_path))
        calls = []

        def _boom(request, *_a, **_kw):
            calls.append(request.full_url)
            raise urllib.error.URLError("offline")

        monkeypatch.setattr("urllib.request.urlopen", _boom)
        assert _phase.ensure_known_tokens() is None
        assert _phase.ensure_known_tokens() is None
        assert len(calls) == 2

    def test_a_server_error_is_not_remembered(self, monkeypatch, tmp_path):
        monkeypatch.setenv("MTG_SKILLS_CACHE_DIR", str(tmp_path))
        calls = []

        def _down(request, *_a, **_kw):
            calls.append(1)
            raise urllib.error.HTTPError(request.full_url, 503, "Down", {}, None)

        monkeypatch.setattr("urllib.request.urlopen", _down)
        _phase.ensure_known_tokens()
        _phase.ensure_known_tokens()
        assert len(calls) == 2


class TestBuildAndCoverageUseEnsure:
    def test_build_sidecar_calls_ensure_card_data(self, monkeypatch, tmp_path):
        # ADR-0039 step 7: the legacy ``build_sidecar`` died with project.py;
        # the same no-explicit-path → ``ensure_card_data`` contract is pinned
        # on the surviving crosswalk builder.
        from mtg_utils._card_ir import build as build_mod

        called = {"n": 0}
        cdp = tmp_path / "card-data.json"
        cdp.write_text("{}")

        def fake_ensure():
            called["n"] += 1
            return cdp

        monkeypatch.setattr(_phase, "ensure_card_data", fake_ensure)
        out = tmp_path / "sidecar.json"
        _path, stats = build_mod.build_crosswalk_sidecar(out_path=out)
        assert called["n"] == 1
        assert out.exists()
        assert stats["phase_tag"] == _phase.PHASE_TAG

    def test_coverage_uses_ensure_card_data(self, monkeypatch, tmp_path):
        monkeypatch.setenv("MTG_SKILLS_CACHE_DIR", str(tmp_path))
        payload = json.dumps({"sol ring": {"name": "Sol Ring"}}).encode()
        fake = _fake_card_data_fetch(payload)
        monkeypatch.setattr("urllib.request.urlopen", fake)
        _phase.load_supported_card_names.cache_clear()

        names = _phase.load_supported_card_names()
        assert "sol ring" in names
        assert len(fake.calls) == 2
        _phase.load_supported_card_names.cache_clear()
