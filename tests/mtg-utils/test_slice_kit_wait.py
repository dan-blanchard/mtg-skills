"""``slice-kit wait`` and ``merge-text --write`` (slice-kit-3)."""

from __future__ import annotations

import json
import subprocess
import sys
import threading
from pathlib import Path

import pytest

from mtg_utils import slice_kit
from mtg_utils._slice_kit import declaration, mergetext
from mtg_utils._slice_kit import wait as wait_mod
from mtg_utils._slice_kit.roots import KitError

FAST = {"every": 0.02}


def fake_gate() -> dict:
    return {
        "head": "abc123456",
        "ok": True,
        "main": "def789012",
        "verdict": {
            "verdict_line": "VERDICT: nothing moved",
            "tuner_read_moved": False,
        },
        "ci": {"passed": [3], "failed": [], "tests_failed": [], "suites_done": 1},
    }


def test_a_pid_that_ends(capsys):
    proc = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(0.3)"])
    t = threading.Thread(target=proc.wait)
    t.start()
    try:
        code = wait_mod.wait(pid=proc.pid, timeout=10, **FAST)
    finally:
        t.join()
    assert code == 0
    assert capsys.readouterr().out.startswith("done after ")


def test_a_pid_that_does_not_exist_is_done_at_once(capsys):
    proc = subprocess.Popen([sys.executable, "-c", "pass"])
    proc.wait()
    assert wait_mod.wait(pid=proc.pid, timeout=5, **FAST) == 0
    assert capsys.readouterr().out == "done after 0 s\n"


def test_a_pid_that_stays_times_out(capsys):
    code = wait_mod.wait(pid=__import__("os").getpid(), timeout=0.1, **FAST)
    assert code == 4
    out = capsys.readouterr().out
    assert out.startswith("TIMEOUT after ")
    assert "still waiting: process" in out


def test_a_file_that_appears(tmp_path, capsys):
    f = tmp_path / "r.txt"
    threading.Timer(0.15, lambda: f.write_text("x")).start()
    assert wait_mod.wait(file=str(f), timeout=10, **FAST) == 0
    assert "done after" in capsys.readouterr().out


def test_contains_waits_for_a_later_line(tmp_path, capsys):
    f = tmp_path / "r.txt"
    f.write_text("start\n")
    threading.Timer(0.15, lambda: f.write_text("start\nDONE here\n")).start()
    assert wait_mod.wait(file=str(f), contains="DONE", timeout=10, **FAST) == 0
    f.write_text("nothing\n")
    assert wait_mod.wait(file=str(f), contains="DONE", timeout=0.1, **FAST) == 4
    assert "not holding 'DONE'" in capsys.readouterr().out


def test_contains_reads_only_the_tail(tmp_path):
    f = tmp_path / "r.txt"
    f.write_text("EARLY" + "x" * (wait_mod.TAIL_BYTES + 10))
    assert not wait_mod.file_ready(f, "EARLY")


def test_a_file_that_never_appears_times_out(tmp_path, capsys):
    assert wait_mod.wait(file=str(tmp_path / "no"), timeout=0.1, **FAST) == 4
    assert "TIMEOUT after" in capsys.readouterr().out


def test_gone(tmp_path, capsys):
    f = tmp_path / "lock"
    f.write_text("")
    threading.Timer(0.15, f.unlink).start()
    assert wait_mod.wait(gone=str(f), timeout=10, **FAST) == 0
    f.write_text("")
    assert wait_mod.wait(gone=str(f), timeout=0.1, **FAST) == 4
    assert "still there" in capsys.readouterr().out


def test_bad_arguments_exit_2(capsys):
    for argv in (
        ["wait"],
        ["wait", "--pid", "1", "--file", "x"],
        ["wait", "--pid", "1", "--contains", "x"],
        ["wait", "--pid", "0"],
    ):
        with pytest.raises(SystemExit) as e:
            slice_kit.main(argv)
        assert e.value.code == 2, argv
    capsys.readouterr()


def test_the_command_exits_0_and_4(tmp_path):
    f = tmp_path / "there"
    f.write_text("")
    with pytest.raises(SystemExit) as e:
        slice_kit.main(["wait", "--file", str(f)])
    assert e.value.code == 0
    with pytest.raises(SystemExit) as e:
        slice_kit.main(
            ["wait", "--gone", str(f), "--timeout", "0.1", "--every", "0.02"]
        )
    assert e.value.code == 4


def test_it_needs_no_work_root(tmp_path, monkeypatch):
    for k in (
        "MTG_SKILLS_SLICE_KIT_DIR",
        "MTG_SKILLS_PLAYED_POOL",
        "MTG_SKILLS_REPLAY_FACTS",
    ):
        monkeypatch.delenv(k, raising=False)
    f = tmp_path / "x"
    f.write_text("")
    with pytest.raises(SystemExit) as e:
        slice_kit.main(["wait", "--file", str(f)])
    assert e.value.code == 0


def test_no_process_name_matching_in_the_module():
    text = Path(wait_mod.__file__).read_text()
    assert "pgrep" not in text
    assert "pkill" not in text


# ------------------------------------------------------- merge-text --write
ADR = "docs/adr/0070-card-fit-is-derived-from-causes-and-waits.md"


def tree(tmp_path: Path):
    wt = tmp_path / "wt"
    (wt / "docs/adr/0070").mkdir(parents=True)
    (wt / ADR).write_text(
        "# ADR\n\n- 2026-12-17: [older](0070/a.md)\n- 2026-12-18: [newer](0070/b.md)\n\n## Consequences\n- 2026-01-01 not an index line\n"
    )
    (wt / "docs/adr/0070/2026-12-18-fiction.md").write_text("# Fiction\n\ntext\n")
    gate = tmp_path / "g.json"
    gate.write_text(json.dumps(fake_gate()))
    d = tmp_path / "slice.toml"
    d.write_text(
        'name = "s"\nbase = "b"\namendment = "docs/adr/0070/2026-12-18-fiction.md"\nadr_title = "fiction"\n'
    )
    return wt, gate, declaration.load(d)


def test_write_appends_once_and_puts_the_index_line_after_the_last(tmp_path):
    wt, gate, decl = tree(tmp_path)
    mergetext.write(gate, decl, wt, date="2026-12-19")
    am = (wt / decl.amendment).read_text()
    assert "\n## Merged (2026-12-19)\n" in am
    assert am.endswith("\n")
    assert "### Merged" not in am
    lines = (wt / ADR).read_text().split("\n")
    i = lines.index("- 2026-12-19: [fiction](0070/2026-12-18-fiction.md)")
    assert lines[i - 1].startswith("- 2026-12-18: [newer]")
    assert lines[i + 1] == ""


def test_write_replaces_a_placeholder_merged_section(tmp_path):
    wt, gate, decl = tree(tmp_path)
    am = wt / decl.amendment
    am.write_text("# Fiction\n\ntext\n\n### Merged (DATE)\n\nfill me\n")
    mergetext.write(gate, decl, wt, date="2026-12-19")
    out = am.read_text()
    assert "(DATE)" not in out
    assert "fill me" not in out
    assert out.count("Merged (") == 1
    assert "\n## Merged (2026-12-19)\n" in out


def test_write_keeps_a_section_after_the_placeholder(tmp_path):
    wt, gate, decl = tree(tmp_path)
    am = wt / decl.amendment
    am.write_text("# F\n\n## Merged (DATE)\n\nx\n\n## After\n\nkept\n")
    mergetext.write(gate, decl, wt, date="2026-12-19")
    out = am.read_text()
    assert "## After\n\nkept" in out
    assert out.index("## Merged (2026-12-19)") < out.index("## After")


def test_write_refuses_a_real_dated_merged_section(tmp_path):
    wt, gate, decl = tree(tmp_path)
    am = wt / decl.amendment
    am.write_text("# F\n\n## Merged (2026-12-17)\n\nx\n")
    with pytest.raises(KitError, match="already holds"):
        mergetext.write(gate, decl, wt, date="2026-12-19")


def test_the_default_date_is_the_local_one(tmp_path, monkeypatch):
    import datetime

    class D(datetime.date):
        @classmethod
        def today(cls):
            return cls(2026, 12, 18)

    monkeypatch.setattr(mergetext.datetime, "date", D)
    _wt, gate, decl = tree(tmp_path)
    assert "2026-12-18" in mergetext.render(gate, decl)


def test_write_is_refused_twice_and_changes_nothing_then(tmp_path):
    wt, gate, decl = tree(tmp_path)
    mergetext.write(gate, decl, wt, date="2026-12-19")
    before = [(wt / decl.amendment).read_text(), (wt / ADR).read_text()]
    with pytest.raises(KitError, match="already holds"):
        mergetext.write(gate, decl, wt, date="2026-12-19")
    assert before == [(wt / decl.amendment).read_text(), (wt / ADR).read_text()]


def test_write_refused_when_only_the_index_line_is_there(tmp_path):
    wt, gate, decl = tree(tmp_path)
    adr = wt / ADR
    adr.write_text(
        adr.read_text().replace(
            "- 2026-12-18: [newer]",
            "- 2026-12-19: [fiction](0070/2026-12-18-fiction.md)\n- 2026-12-18: [newer]",
        )
    )
    with pytest.raises(KitError, match="index already holds"):
        mergetext.write(gate, decl, wt, date="2026-12-19")
    assert "Merged" not in (wt / decl.amendment).read_text()


def test_write_with_a_note_and_the_command(tmp_path, capsys):
    wt, gate, decl = tree(tmp_path)
    d = tmp_path / "slice.toml"
    with pytest.raises(SystemExit) as e:
        slice_kit.main(
            [
                "merge-text",
                str(gate),
                str(d),
                "--write",
                "--worktree",
                str(wt),
                "--date",
                "2026-12-19",
                "--note",
                "Built by one agent; reviewed by two.",
            ]
        )
    assert e.value.code == 0
    assert "- Built by one agent; reviewed by two." in (wt / decl.amendment).read_text()
    # without --write it prints, with the note, and --worktree alone is refused
    with pytest.raises(SystemExit) as e:
        slice_kit.main(["merge-text", str(gate), str(d), "--note", "N"])
    assert e.value.code == 0
    assert "- N" in capsys.readouterr().out
    with pytest.raises(SystemExit) as e:
        slice_kit.main(["merge-text", str(gate), str(d), "--worktree", str(wt)])
    assert e.value.code == 2
