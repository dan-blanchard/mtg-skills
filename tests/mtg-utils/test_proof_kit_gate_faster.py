"""The merge gate's checks side by side (``score.ci_checks``), CI beside the dump and
``gate --suite-file``."""

from __future__ import annotations

import json
import subprocess
import threading
from pathlib import Path

import pytest
from test_proof_kit import FakeMachine

from mtg_utils._proof_kit import gate as kit_gate
from mtg_utils._proof_kit import lock as kit_lock
from mtg_utils._proof_kit import score as kit_score


def suite_tree(tmp_path: Path, sizes: list[int]) -> Path:
    folder = tmp_path / "tree" / "tests" / "mtg-utils"
    (folder / "sub").mkdir(parents=True)
    (folder / "conftest.py").write_text("")
    (folder / "helpers.py").write_text("")
    for i, n in enumerate(sizes):
        where = folder / "sub" if i == 0 else folder
        (where / f"test_{i}.py").write_text("#" * n)
    return tmp_path / "tree"


SIZES = [900, 500, 400, 300, 300, 200, 100, 100, 50]


def test_the_split_takes_every_test_file_once_and_is_balanced(tmp_path):
    folder = suite_tree(tmp_path, SIZES) / "tests" / "mtg-utils"
    parts = kit_score.split_tests(folder)
    assert len(parts) == 4
    names = sorted(f.name for part in parts for f in part)
    assert names == sorted(f"test_{i}.py" for i in range(len(SIZES)))
    totals = [sum(f.stat().st_size for f in part) for part in parts]
    assert max(totals) - min(totals) <= 300
    assert parts[0][0].name == "test_0.py"  # the largest first


def test_the_split_refuses_a_file_it_would_leave_out(tmp_path):
    folder = suite_tree(tmp_path, [1]) / "tests" / "mtg-utils"
    (folder / "odd_test.py").write_text("")
    with pytest.raises(ValueError, match="does not take"):
        kit_score.split_tests(folder)


class FakeRuns:
    """``subprocess.run`` for CI: each part says its own count; ``fail`` and ``mute``
    name the mtg-utils part (by its first file) that fails or says nothing."""

    def __init__(self, fail: str = "", mute: str = "") -> None:
        self.fail, self.mute = fail, mute
        self.cmds: list[tuple[list[str], dict]] = []
        self.live = self.most = 0
        self.guard = threading.Lock()

    def __call__(self, cmd, **kw):
        with self.guard:
            self.cmds.append((cmd, kw))
            self.live += 1
            self.most = max(self.most, self.live)
        threading.Event().wait(0.02)
        with self.guard:
            self.live -= 1
        files = [x for x in cmd if x.endswith(".py")]
        first = Path(files[0]).name if files else ""
        if first and first == self.fail:
            return subprocess.CompletedProcess(cmd, 1, "boom\n1 failed, 2 passed", "")
        if first and first == self.mute:
            return subprocess.CompletedProcess(cmd, 0, "Killed", "")
        said = f"{len(files) or 7} passed, 1 skipped in 1s"
        return subprocess.CompletedProcess(cmd, 0, said, "")


def run_ci(tmp_path, monkeypatch, fake: FakeRuns) -> list[str]:
    tree = suite_tree(tmp_path, SIZES)
    monkeypatch.setattr(kit_score.subprocess, "run", fake)
    log = tmp_path / "ci.log"
    kit_score.ci_checks(tree, log)
    return log.read_text().splitlines()


def test_ci_checks_run_side_by_side_and_keep_the_logs_shape(tmp_path, monkeypatch):
    fake = FakeRuns()
    lines = run_ci(tmp_path, monkeypatch, fake)
    assert 1 < fake.most <= kit_score.CI_WORKERS
    done = [x for x in lines if x.startswith("== ")]
    assert done == [f"== {s} done" for s in kit_score.SUITES]  # the old order, once
    before = lines[: lines.index("== mtg-utils done")]
    assert len([x for x in before if " passed" in x]) == 3 + 4  # three checks, 4 parts
    homes = {
        kw["env"]["HOME"] for cmd, kw in fake.cmds if "pytest" in cmd
    }  # each its own empty one
    assert len(homes) == 4 + len(kit_score.SUITES) - 1
    for cmd, kw in fake.cmds:
        if "pytest" in cmd:
            assert cmd[-4:] == ["-q", "-x", "-p", "no:cacheprovider"]
            assert kw["pass_fds"] == kit_lock.pass_fds()
    # what the gate reads of it is what the one-process log gave
    one = [
        "3 passed",
        "3 passed",
        "3 passed",
        "9 passed, 4 skipped",
        "== mtg-utils done",
        *(x for s in kit_score.SUITES[1:] for x in ("7 passed", f"== {s} done")),
    ]
    old, new = kit_gate.ci_fields(one), kit_gate.ci_fields(lines)
    for key in ("failed", "tests_failed", "suites_done", "bad_lines"):
        assert new[key] == old[key]
    assert sum(new["passed"][3:7]) == len(SIZES)  # one count a part, adding up


@pytest.mark.parametrize(("how", "said"), [("fail", "exit 1"), ("mute", "no passed")])
def test_a_failing_part_fails_the_step_and_the_others_still_report(
    tmp_path, monkeypatch, how, said
):
    lines = run_ci(tmp_path, monkeypatch, FakeRuns(**{how: "test_1.py"}))
    fields = kit_gate.ci_fields(lines)
    assert len(fields["failed"]) == 1
    assert "mtg-utils part 2 of 4" in fields["failed"][0]
    assert said in fields["failed"][0]
    assert fields["suites_done"] == len(kit_score.SUITES)
    assert len([x for x in lines if x.endswith("1 skipped in 1s")]) >= 3 + 8


def test_the_worker_count_comes_from_the_environment(tmp_path, monkeypatch):
    monkeypatch.setenv(kit_score.CI_WORKERS_ENV, "1")
    fake = FakeRuns()
    run_ci(tmp_path, monkeypatch, fake)
    assert fake.most == 1
    monkeypatch.setenv(kit_score.CI_WORKERS_ENV, "0")
    with pytest.raises(ValueError, match="above 0"):
        kit_score.ci_workers()


def test_the_copy_is_synced_folder_by_folder_before_the_checks(tmp_path, monkeypatch):
    fake = FakeRuns()
    for s in ("mtg-utils", "deck-forge"):
        (tmp_path / s).mkdir()
        (tmp_path / s / "pyproject.toml").write_text("")
    monkeypatch.setattr(kit_score.subprocess, "run", fake)
    assert kit_score.ready(tmp_path) == []
    assert [(c[:2], kw["cwd"].name) for c, kw in fake.cmds] == [
        (["uv", "sync"], "mtg-utils"),
        (["uv", "sync"], "deck-forge"),
    ]
    assert fake.most == 1


def overlap_machine(tmp_path, **plan):
    """A gate whose dump and CI each record their start and end, and wait (a short
    while) for the other to have started."""
    m = FakeMachine(tmp_path, plan=plan)
    events: list[str] = []
    started = {"dump": threading.Event(), "ci": threading.Event()}

    def recorded(name, other, fn):
        def hook(*a, **kw):
            events.append(f"{name} start")
            started[name].set()
            started[other].wait(0.5)
            got = fn(*a, **kw)
            events.append(f"{name} end")
            return got

        return hook

    m.hooks.dump = recorded("dump", "ci", m.dump)
    m.hooks.ci = recorded("ci", "dump", m.ci)
    m.hooks.ready = lambda _w: events.append("ready")
    return m, events


def test_ci_starts_with_the_dump_on_a_copy_made_ready(tmp_path):
    m, events = overlap_machine(tmp_path)
    assert kit_gate.gate(m.plan, m.hooks, lambda _s: None) == 0
    assert events[0] == "ready"
    assert {x.split()[1] for x in events[1:3]} == {"start"}
    doc = json.loads((tmp_path / "out" / "gate-abc123.json").read_text())
    assert [s["name"] for s in doc["steps"]][-1] == "ci"  # the report's order


def test_ci_after_gives_the_old_order_back(tmp_path):
    m, events = overlap_machine(tmp_path, ci_after=True)
    assert kit_gate.gate(m.plan, m.hooks, lambda _s: None) == 0
    assert events == ["dump start", "dump end", "ci start", "ci end"]


def test_a_ci_that_raises_beside_the_dump_is_raised_at_its_step(tmp_path):
    m = FakeMachine(tmp_path)

    def broken(_tree, _log):
        raise RuntimeError("no uv")

    m.hooks.ci = broken
    with pytest.raises(RuntimeError, match="no uv"):
        kit_gate.gate(m.plan, m.hooks, lambda _s: None)


def test_the_ci_thread_does_not_take_the_dumps_lock(tmp_path):
    with (
        kit_lock.held(tmp_path / "x.lock", "a dump"),
        kit_lock.passing(()),
    ):
        assert kit_lock.pass_fds() == ()
    with kit_lock.held(tmp_path / "x.lock", "a dump"):
        assert len(kit_lock.pass_fds()) == 1


def suite_gate(tmp_path, name: str, text: str):
    """A gate that is given a suite file, on a head of ``len(SIZES)`` test files."""
    said_by = tmp_path / name
    said_by.write_text(text)
    suite_tree(tmp_path, SIZES).rename(tmp_path / "review")
    m = FakeMachine(tmp_path, plan={"suite_file": said_by})
    m.copy_state = ("abc123def456", 1, [])
    m.plan.head = "abc123def"
    seen: list = []
    m.hooks.ci = lambda tree, log, suite_file=None: (
        seen.append(suite_file),
        m.ci(tree, log),
    )
    said: list[str] = []
    return m, seen, said, kit_gate.gate(m.plan, m.hooks, said.append)


GOOD = "chunk 0: ok\n1200 passed, 3 skipped (9 files in 4 chunks, 99 s)\n"


# invariant: a whole run's file was always taken
def test_the_gate_takes_a_suite_file_of_the_same_commit(tmp_path):
    _m, seen, _said, code = suite_gate(tmp_path, "suite-abc123def.txt", GOOD)
    assert code == 0
    assert seen == [tmp_path / "suite-abc123def.txt"]


# invariant: the same, with tests that wait for a rule
def test_a_test_that_is_expected_to_fail_is_no_failure(tmp_path):
    waits = "1200 passed, 3 skipped, 66 xfailed (9 files in 4 chunks, 99 s)\n"
    _m, seen, _said, code = suite_gate(tmp_path, "suite-abc123def.txt", waits)
    assert code == 0
    assert seen == [tmp_path / "suite-abc123def.txt"]


# the last lines of a real file of 2026-12-24, whose run was stopped after its eighth chunk
CUT_SHORT = (
    "chunk 6: 1207 passed, 7 xfailed in 39.31s\n"
    "chunk 7: 815 passed, 8 xfailed in 65.94s (0:01:05)\n"
)
WAITS = "25124 passed, 989 skipped, 66 xfailed (494 files in 21 chunks, 234 s)"


def test_the_ci_step_takes_a_run_with_tests_that_wait_for_a_rule(tmp_path):
    """The same words in CI's log (2026-12-24: a gate of 75 minutes ended "FAILED at
    step ci" on a run in which nothing had failed)."""
    log = f"All checks passed!\n{WAITS}\n" + "".join(
        f"== {suite} done\n" for suite in kit_score.SUITES
    )
    m = FakeMachine(tmp_path, ci_text=log)
    assert kit_gate.gate(m.plan, m.hooks, lambda _line: None) == kit_gate.OK
    assert kit_gate.ci_fields([WAITS])["bad_lines"] == []


@pytest.mark.parametrize(
    "line",
    [
        "1 failed, 9 passed, 66 xfailed in 3.1s",
        "FAILED tests/mtg-utils/test_x.py::test_y - assert 1 == 2",
        "!! uvx ty check src/ FAILED (exit 1)",
        "9 passed, 1 error in 3.1s",
        "2 files would be reformatted, 1140 files already formatted",
        "Found 3 errors.",
    ],
)
def test_the_ci_step_still_sees_every_real_failure(tmp_path, line):
    log = f"{WAITS}\n{line}\n" + "".join(
        f"== {suite} done\n" for suite in kit_score.SUITES
    )
    m = FakeMachine(tmp_path, ci_text=log)
    assert kit_gate.gate(m.plan, m.hooks, lambda _line: None) == kit_gate.FAILED
    assert kit_gate.ci_fields(log.splitlines())["bad_lines"] == [line]


@pytest.mark.parametrize(
    ("name", "text", "why"),
    [
        ("suite-fff000fff.txt", GOOD, "does not hold the head's"),
        ("suite-abc123def.txt", "### chunk 0\n", "does not end as a whole run"),
        ("suite-abc123def.txt", "", "does not end as a whole run"),
        (
            "suite-abc123def.txt",
            "FAILED: chunks [1]: 9 passed, 1 failed (9 files in 4 chunks, 9 s)\n",
            "failed or error",
        ),
        (
            "suite-abc123def.txt",
            "9 passed, 1 error (9 files in 4 chunks, 9 s)\n",
            "failed or error",
        ),
        (
            "suite-abc123def.txt",
            "9 passed (only test_a*: 9 files in 1 chunks, 9 s)\n",
            "part of the suite",
        ),
        (
            "suite-abc123def.txt",
            CUT_SHORT,
            "does not end as a whole run",
        ),
        (
            "suite-abc123def.txt",
            "1200 passed, 3 skipped (8 files in 4 chunks, 99 s)\n",
            "ran 8 test files, the head has 9",
        ),
    ],
)
def test_the_gate_refuses_another_suite_file(tmp_path, name, text, why):
    m, _seen, said, code = suite_gate(tmp_path, name, text)
    assert code == kit_gate.REFUSED
    assert said[0].startswith("REFUSED: --suite-file")
    assert why in said[0]
    assert [c[0] for c in m.calls] == ["freeze"]  # nothing ran


# invariant: the gate has always counted the suites; no test held that it does
@pytest.mark.parametrize("missing", kit_score.SUITES)
def test_a_suite_that_never_ran_fails_the_ci_step(tmp_path, missing):
    log = f"{WAITS}\n" + "".join(
        f"== {suite} done\n" for suite in kit_score.SUITES if suite != missing
    )
    m = FakeMachine(tmp_path, ci_text=log)
    assert kit_gate.gate(m.plan, m.hooks, lambda _line: None) == kit_gate.FAILED


def test_the_taken_suite_is_not_run_and_the_log_says_so(tmp_path, monkeypatch):
    tree = suite_tree(tmp_path, SIZES)
    fake = FakeRuns()
    monkeypatch.setattr(kit_score.subprocess, "run", fake)
    said_by = tmp_path / "suite.txt"
    said_by.write_text(GOOD)
    log = tmp_path / "ci.log"
    kit_score.ci_checks(tree, log, suite_file=said_by)
    lines = log.read_text().splitlines()
    at = lines.index(f"mtg-utils: taken from {said_by}")
    assert lines[at - 1].startswith("1200 passed, 3 skipped")
    assert lines[at + 1] == "== mtg-utils done"
    assert sum("pytest" in c for c, _ in fake.cmds) == len(kit_score.SUITES) - 1
    assert kit_gate.ci_fields(lines)["suites_done"] == len(kit_score.SUITES)
