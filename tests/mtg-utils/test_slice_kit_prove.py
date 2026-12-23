"""``slice-kit prove``: a small git repo, the heavy actions replaced by stubs."""

from __future__ import annotations

import hashlib
import json
import subprocess
from pathlib import Path

import pytest

from mtg_utils import slice_kit
from mtg_utils._slice_kit import declaration, prove
from mtg_utils._slice_kit.roots import KitError

PASSED = "===== 3 passed in 0.1s =====\n"
TABLE = (
    "cells compared 10, differ 2\n"
    "family     board    cells  differ  cards\n"
    "card draw  limited  5      2       1\n"
)


def git(repo: Path, *args: str) -> str:
    return subprocess.run(
        ["git", "-C", str(repo), *args], capture_output=True, text=True, check=True
    ).stdout.strip()


class Stubs:
    def __init__(self, tmp: Path) -> None:
        self.calls: list[str] = []
        self.checks_rc = 0
        self.said = ["1 failed, 2 passed", "FAILED: t.py::test_the_thing"]
        self.table = TABLE
        self.moved = {"Fictional Card"}
        self.changed: list[str] = []
        self.boom: BaseException | None = None

    def hooks(self) -> prove.Hooks:
        def step(name, value):
            def call(*_args):
                self.calls.append(name)
                if self.boom is not None and name == "quick":
                    raise self.boom
                return value()

            return call

        return prove.Hooks(
            checks=step("checks", lambda: (self.checks_rc, "lint\n")),
            pytest=step("targeted", lambda: (0, PASSED)),
            suite=step("suite", lambda: (0, PASSED)),
            mutation=step("mutation", lambda: self.said),
            quick=step("quick", lambda: (0, "QUICK READING: nothing moved\n")),
            census=step("census", lambda: (self.table, self.moved)),
            standing=step(
                "standing", lambda: (0, "commit: abcdef012345\ncheck a: 1\n", "")
            ),
            coverage=step("coverage", lambda: (self.changed, "table\n")),
            prereview=step("prereview", lambda: (0, "LOOK / HARD / FAIL: none\n")),
        )


@pytest.fixture
def kit(tmp_path, monkeypatch):
    main = tmp_path / "main"
    main.mkdir()
    git(main, "init", "-q", "-b", "main")
    git(main, "config", "user.email", "a@b")
    git(main, "config", "user.name", "a")
    (main / "code.txt").write_text("one\n")
    (main / "docs.md").write_text("before\n<CENSUS>\nafter\n")
    git(main, "add", "-A")
    git(main, "commit", "-qm", "base")
    base = git(main, "rev-parse", "--short=9", "HEAD")
    w = tmp_path / "w"
    git(main, "worktree", "add", "-q", "--detach", str(w))
    out = tmp_path / "plan"
    out.mkdir()
    (w / "code.txt").write_text("two\n")
    (w / "new.txt").write_text("new\n")
    git(w, "add", "-A")
    diff = subprocess.run(
        ["git", "-C", str(w), "diff", "--cached"], capture_output=True, check=True
    ).stdout
    git(w, "reset", "-q", "--hard")
    (out / "s.diff").write_bytes(diff)
    (out / "slice.toml").write_text(
        f'name = "s"\nbase = "{base}"\namendment = "docs.md"\n'
    )
    (out / "standing.sh").write_text("")
    (out / "standing.txt").write_text("commit: 0123456789ab\ncheck a: 1\n")
    (out / "names.txt").write_text("Fictional Card\n")
    (out / "proof.toml").write_text(
        f"""slice = "slice.toml"
diff = "s.diff"
sha256 = "{hashlib.sha256(diff).hexdigest()}"
message = "fix(links): a thing"
targeted = ["tests/mtg-utils/test_a.py"]
standing_script = "standing.sh"
standing_base = "standing.txt"
[[mutation]]
id = "M1"
file = "code.txt"
sed = "s/two/one/"
fails = 1
among = "test_the_thing"
[expect]
mtg_utils = "3 passed"
deck_forge = "3 passed"
quick = ["^QUICK READING: nothing"]
census_families = ["card draw"]
census_names = "names.txt"
classes_changed = 0
"""
    )
    (tmp_path / "baseline").mkdir()
    monkeypatch.setattr(declaration, "head_family_names", lambda *_a: ["card draw"])
    return type(
        "Kit",
        (),
        {"main": main, "w": w, "plan": out, "tmp": tmp_path, "stubs": Stubs(tmp_path)},
    )


def run(kit, **kw) -> tuple[int, str]:
    said: list[str] = []
    code = prove.prove(
        kit.plan / "proof.toml",
        kw.pop("worktree", kit.w),
        kit.tmp / "out",
        root=kit.tmp,
        pool=kit.tmp / "pool.csv",
        baseline=kit.tmp / "baseline",
        hooks=kit.stubs.hooks(),
        say=lambda s: said.append(str(s)),
        **kw,
    )
    return code, "\n".join(said)


def assert_at_base(kit) -> None:
    assert git(kit.w, "rev-parse", "HEAD") == git(kit.main, "rev-parse", "main")
    assert git(kit.w, "status", "--porcelain") == ""
    assert git(kit.w, "rev-parse", "--abbrev-ref", "HEAD") == "HEAD"
    assert not (kit.w / "new.txt").exists()


# invariant: a new command, so there is no base code for these to fail on
def test_all_as_expected_runs_the_steps_in_order_and_restores(kit):
    code, page = run(kit)
    assert code == 0, page
    assert kit.stubs.calls == [
        "checks", "targeted", "mutation", "suite", "suite",
        "quick", "census", "standing", "coverage", "prereview",
    ]  # fmt: skip
    assert_at_base(kit)
    assert len(page.splitlines()) <= prove.PAGE_LINES
    out = kit.tmp / "out"
    assert (out / "DONE").read_text() == "0\n"
    assert (out / "page.txt").is_file()
    assert (out / "06-mutations.txt").is_file()
    steps = json.loads((out / "proof.json").read_text())["steps"]
    assert [s["step"] for s in steps] == list(prove.STEPS)
    assert all(s["ok"] for s in steps)


# invariant: a new command
def test_a_wrong_sha256_is_a_must(kit):
    with (kit.plan / "s.diff").open("a") as fh:
        fh.write("\n")
    code, page = run(kit)
    assert code == 1
    assert "2: sha256: expected" in page
    assert kit.stubs.calls == []
    assert_at_base(kit)


# invariant: a new command
def test_a_must_that_fails_stops_the_run(kit):
    kit.stubs.checks_rc = 1
    code, page = run(kit)
    assert code == 1
    assert kit.stubs.calls == ["checks"]
    assert "FAIL" in page
    assert_at_base(kit)


# invariant: a new command
def test_a_dirty_worktree_is_refused_and_left_alone(kit):
    (kit.w / "code.txt").write_text("mine\n")
    code, page = run(kit)
    assert code == 1
    assert "status: expected clean" in page
    assert (kit.w / "code.txt").read_text() == "mine\n"


# invariant: a new command
def test_the_main_checkout_is_refused(kit):
    code, page = run(kit, worktree=kit.main)
    assert code == 1
    assert "main checkout" in page


# invariant: a new command
def test_a_surviving_mutation_and_an_unexpected_family_differ(kit):
    kit.stubs.said = ["3 passed", "SURVIVED: no test failed"]
    kit.stubs.table = TABLE + "removal  limited  5  1  1\n"
    kit.stubs.moved = {"Fictional Card", "Other Card"}
    kit.stubs.changed = ["Fictional Card"]
    code, page = run(kit)
    assert code == 3
    assert "M1: expected 1 fail; got SURVIVED" in page
    assert "census families: expected card draw; got card draw, removal" in page
    assert "1 outside: Other Card" in page
    assert "coverage: expected 0 cards change class" in page
    assert kit.stubs.calls[-1] == "prereview"  # a difference does not stop the run
    assert len(page.splitlines()) <= prove.PAGE_LINES
    assert_at_base(kit)


def test_a_mutation_may_name_several_tests(kit):
    # each text has to be in some failed test; a list once stopped the run
    proof = kit.plan / "proof.toml"
    named = '["test_the_thing", "test_another"]'
    proof.write_text(proof.read_text().replace('"test_the_thing"', named))
    code, page = run(kit)
    assert code == 3
    assert "M1: expected among them test_another" in page


# invariant: a new command
def test_the_page_stays_short():
    rows = [{"n": 9, "step": "census", "ok": False, "got": "x", "diffs": ["d"] * 99}]
    page = prove._page("h", rows, [])
    assert len(page) == prove.PAGE_LINES
    assert "more (proof.json)" in page[-1]


# invariant: a new command
@pytest.mark.parametrize("boom", [RuntimeError("boom"), KeyboardInterrupt()])
def test_the_worktree_is_put_back_after_a_crash_and_an_interrupt(kit, boom):
    kit.stubs.boom = boom
    code, page = run(kit)
    assert code == (1 if isinstance(boom, KeyboardInterrupt) else 3)
    assert ("INTERRUPTED" in page) == isinstance(boom, KeyboardInterrupt)
    assert_at_base(kit)
    assert (kit.tmp / "out" / "DONE").is_file()


# invariant: a new command
def test_only_runs_the_setup_and_the_chosen_steps(kit):
    code, _page = run(kit, only="7,census")
    assert code == 0
    assert kit.stubs.calls == ["suite", "suite", "census"]
    assert_at_base(kit)


# invariant: a new command
def test_from_skips_the_earlier_steps(kit):
    code, _page = run(kit, start="10")
    assert code == 0
    assert kit.stubs.calls == ["standing", "coverage", "prereview"]


# invariant: a new command
def test_commit_keeps_the_branch_with_the_trailer_and_fills_the_census(kit):
    trailer = kit.tmp / "trailer"
    trailer.write_text("Co-Authored-By: Someone <x@y>\n")
    code, page = run(kit, branch="slice/s", trailer=trailer)
    assert code == 0, page
    assert git(kit.w, "rev-parse", "--abbrev-ref", "HEAD") == "slice/s"
    log = git(kit.w, "log", "--format=%B---", "main..HEAD")
    assert log.count("Co-Authored-By: Someone <x@y>") == 2
    assert "fix(links): a thing" in log
    assert "card draw  limited" in (kit.w / "docs.md").read_text()
    assert "<CENSUS>" not in (kit.w / "docs.md").read_text()


# invariant: a new command
def test_commit_refuses_a_branch_that_holds_other_commits(kit):
    git(kit.main, "branch", "slice/s")
    git(kit.main, "switch", "-q", "slice/s")
    git(kit.main, "commit", "-qm", "other", "--allow-empty")
    git(kit.main, "switch", "-q", "main")
    trailer = kit.tmp / "trailer"
    trailer.write_text("T: t\n")
    code, page = run(kit, branch="slice/s", trailer=trailer)
    assert code == 1
    assert "absent or at the base" in page
    assert kit.stubs.calls == []


# invariant: a new command
def test_refusals_exit_2_through_the_command(kit, capsys):
    with pytest.raises(KitError):
        run(kit, branch="slice/s")  # no trailer
    with pytest.raises(SystemExit) as exc:
        slice_kit.main(
            ["prove", str(kit.plan / "none.toml"), "--worktree", str(kit.w),
             "--out", str(kit.tmp / "o"), "--root", str(kit.tmp / "root")]
        )  # fmt: skip
    assert exc.value.code == 2
    assert "REFUSED" in capsys.readouterr().err


# invariant: a new command
def test_init_writes_a_proof_skeleton_beside_the_declaration(tmp_path):
    with pytest.raises(SystemExit) as exc:
        slice_kit.main(
            ["init", "s", "--base", "abc", "--outputs", str(tmp_path), "--proof"]
        )
    assert exc.value.code == 0
    assert (tmp_path / "slice.toml").is_file()
    text = (tmp_path / "proof.toml").read_text()
    assert 'diff = "s.diff"' in text
    assert "[expect]" in text


# invariant: a new command
def test_the_standing_output_is_compared_without_its_commit():
    a = "commit: 0123456789ab\nrun: 1\nfull table: x/draw-012345678.txt\nSUM 1\n"
    b = "commit: abcdef012345\nrun: 2\nfull table: x/draw-abcdef012.txt\nSUM 1\n"
    assert prove._normal(a) == prove._normal(b)
