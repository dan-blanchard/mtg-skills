"""`slice-kit merge`: the guarded merge, over tmp git repos and a bare repo as the remote."""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from mtg_utils import proof_kit, slice_kit
from mtg_utils._slice_kit import merge
from mtg_utils._slice_kit.roots import KitError, StepFailed

FAKE_LAND = [
    sys.executable,
    "-c",
    "import sys, pathlib; pathlib.Path(sys.argv[2], 'land.txt').write_text(' '.join(sys.argv[1:]))",
]
FAILING_LAND = [sys.executable, "-c", "print('boom'); raise SystemExit(3)"]


def git(cwd: Path, *args: str) -> str:
    return subprocess.run(
        [
            "git",
            "-c",
            "user.name=t",
            "-c",
            "user.email=t@example.invalid",
            "-C",
            str(cwd),
            *args,
        ],
        capture_output=True,
        text=True,
        check=True,
    ).stdout.strip()


def write(root: Path, files: dict[str, str]) -> None:
    for rel, text in files.items():
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text)


def commit(repo: Path, files: dict[str, str], msg: str) -> str:
    write(repo, files)
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", msg)
    return git(repo, "rev-parse", "HEAD")


def refs(*repos: Path) -> list[str]:
    return [git(r, "for-each-ref") + git(r, "rev-parse", "HEAD") for r in repos]


class Setup:
    def __init__(self, tmp: Path, gate: dict | list | None = None):
        tmp.mkdir(parents=True, exist_ok=True)
        self.origin = tmp / "origin.git"
        subprocess.run(
            ["git", "init", "-q", "--bare", "-b", "main", str(self.origin)], check=True
        )
        self.main = tmp / "main"
        self.main.mkdir()
        git(self.main, "init", "-q", "-b", "main")
        git(self.main, "remote", "add", "origin", str(self.origin))
        commit(
            self.main,
            {"mtg-utils/src/a.py": "A = 1\n", "docs/x.md": "x\n", "CLAUDE.md": "c\n"},
            "base",
        )
        git(self.main, "push", "-q", "origin", "main")
        git(self.main, "checkout", "-q", "-b", "slice")
        self.head = commit(self.main, {"mtg-utils/src/a.py": "A = 2\n"}, "the slice")
        self.tip = commit(
            self.main, {"docs/x.md": "merged\n", "CLAUDE.md": "c2\n"}, "text"
        )
        git(self.main, "checkout", "-q", "main")
        self.out = tmp / "out"
        self.out.mkdir()
        passed = {"ok": True, "exit": 0, "head": self.head}
        (self.out / f"gate-{self.head}.json").write_text(
            json.dumps(passed if gate is None else gate)
        )

    def run(self, branch="slice", remove=(), land=FAKE_LAND, head=None):
        return merge.merge(
            head or self.head,
            self.out,
            branch,
            remove,
            main=self.main,
            land_cmd=land,
            sync_cmd=[],
            say=lambda _m: None,
        )


def refused(s: Setup, why: str, **kw) -> None:
    before = refs(s.main, s.origin)
    with pytest.raises(KitError, match=f"^REFUSED: .*{why}"):
        s.run(**kw)
    assert refs(s.main, s.origin) == before
    assert not (s.out / "land.txt").exists()


def test_a_passing_merge_fast_forwards_pushes_and_lands(tmp_path):
    s = Setup(tmp_path)
    assert s.run(remove=("old-1", "old-2")) == 0
    assert git(s.main, "rev-parse", "main") == s.tip
    assert git(s.origin, "rev-parse", "main") == s.tip
    landed = (s.out / "land.txt").read_text().split(" ")
    assert landed == [s.head, str(s.out), "--remove", "old-1", "--remove", "old-2"]
    # the REAL `proof-kit land` takes exactly that argument list (a fake that took the
    # old baselines as bare words once hid that the real command refused them)
    args = proof_kit.parser().parse_args(["land", *landed])
    assert (args.head, args.remove) == (s.head, ["old-1", "old-2"])
    # it never deletes a branch
    assert "slice" in git(s.main, "branch", "--list")


@pytest.mark.parametrize(
    "gate",
    [
        {"ok": False, "exit": 0},
        {"ok": True, "exit": 1},
        {"ok": True, "exit": 0, "failed_step": "ci"},
        {"exit": 0},
        [],
    ],
)
def test_a_gate_that_did_not_pass_is_refused_and_changes_nothing(tmp_path, gate):
    refused(Setup(tmp_path, gate=gate), "did not pass")


def test_a_missing_or_unreadable_gate_file_is_refused(tmp_path):
    s = Setup(tmp_path)
    refused(s, "no .*gate-nope.json", head="nope")
    (s.out / f"gate-{s.head}.json").write_text("{not json")
    refused(s, "not JSON")


def test_a_dirty_checkout_or_one_not_on_main_is_refused(tmp_path):
    s = Setup(tmp_path)
    (s.main / "docs/x.md").write_text("edited\n")
    refused(s, "not clean")
    git(s.main, "checkout", "-q", "--", "docs/x.md")
    git(s.main, "checkout", "-q", "slice")
    refused(s, "on slice, not main")


def test_a_branch_that_lacks_the_gated_head_is_refused(tmp_path):
    s = Setup(tmp_path)
    git(s.main, "branch", "other", "main")
    refused(s, "does not contain the gated head", branch="other")
    refused(s, "not a branch or commit", branch="no-such-branch")


def test_a_tip_that_changed_anything_outside_docs_and_claude_md_is_refused(tmp_path):
    s = Setup(tmp_path)
    git(s.main, "checkout", "-q", "slice")
    commit(s.main, {"mtg-utils/src/a.py": "A = 3\n"}, "sneaked")
    git(s.main, "checkout", "-q", "main")
    refused(s, "outside docs and CLAUDE.md: mtg-utils/src/a.py")


def test_a_branch_that_is_not_a_fast_forward_is_refused(tmp_path):
    s = Setup(tmp_path)
    commit(s.main, {"docs/y.md": "main moved\n"}, "main moved on")
    git(s.main, "push", "-q", "origin", "main")
    refused(s, "not a fast-forward")


def test_a_failure_after_the_merge_exits_with_the_step_and_the_state(tmp_path):
    s = Setup(tmp_path / "first")
    with pytest.raises(
        KitError, match=r"FAILED at land \(exit 3\): main is merged and pushed"
    ):
        s.run(land=FAILING_LAND)
    assert git(s.origin, "rev-parse", "main") == s.tip
    # a push that fails (the remote is gone): merged locally, not pushed, said plainly
    t = Setup(tmp_path / "second")
    shutil.rmtree(t.origin)
    with pytest.raises(
        KitError, match=r"FAILED at push .*merged locally but NOT pushed"
    ):
        t.run()
    assert git(t.main, "rev-parse", "main") == t.tip
    assert not (t.out / "land.txt").exists()


def test_the_command_exits_2_with_one_line_on_a_refusal(tmp_path, capsys):
    s = Setup(tmp_path, gate={"ok": False, "exit": 1})
    with pytest.raises(SystemExit) as e:
        slice_kit.main(["merge", s.head, str(s.out), "slice", "--main", str(s.main)])
    assert e.value.code == 2
    err = capsys.readouterr().err.strip().splitlines()
    assert len(err) == 1
    assert err[0].startswith("REFUSED: ")


def test_a_gate_json_for_another_commit_under_the_right_name_is_refused(tmp_path):
    s = Setup(tmp_path)
    other = git(s.main, "rev-parse", "slice~2")
    (s.out / f"gate-{s.head}.json").write_text(
        json.dumps({"ok": True, "exit": 0, "head": other})
    )
    refused(s, "is for .*not for")
    # no head field at all, and a short sha for the same commit, which is accepted
    (s.out / f"gate-{s.head}.json").write_text(json.dumps({"ok": True, "exit": 0}))
    refused(s, "is for .*not for")
    (s.out / f"gate-{s.head}.json").write_text(
        json.dumps({"ok": True, "exit": 0, "head": s.head[:10]})
    )
    assert s.run() == 0


@pytest.mark.parametrize(
    "files",
    [
        {"docs/plans/precon-audit/score.py": "print(1)\n"},
        {"docs/data.json": "{}\n"},
        {"docs/notes.md.bak": "x\n"},
        {"docs/sub/README": "x\n"},
    ],
)
def test_only_claude_md_and_markdown_under_docs_pass(tmp_path, files):
    s = Setup(tmp_path)
    git(s.main, "checkout", "-q", "slice")
    commit(s.main, files, "sneaked")
    git(s.main, "checkout", "-q", "main")
    refused(s, "outside docs and CLAUDE.md")


def test_a_claude_md_directory_and_a_rename_across_docs_are_refused(tmp_path):
    s = Setup(tmp_path / "dir")
    git(s.main, "checkout", "-q", "slice")
    git(s.main, "rm", "-q", "CLAUDE.md")
    commit(s.main, {"CLAUDE.md/inner.txt": "x\n"}, "a directory")
    git(s.main, "checkout", "-q", "main")
    refused(s, "outside docs and CLAUDE.md")
    t = Setup(tmp_path / "ren")
    git(t.main, "checkout", "-q", "slice")
    git(t.main, "mv", "mtg-utils/src/a.py", "docs/a.py")
    git(t.main, "commit", "-q", "-m", "moved into docs")
    git(t.main, "checkout", "-q", "main")
    refused(t, "outside docs and CLAUDE.md")
    u = Setup(tmp_path / "out")
    git(u.main, "checkout", "-q", "slice")
    git(u.main, "mv", "docs/x.md", "mtg-utils/src/x.py")
    git(u.main, "commit", "-q", "-m", "moved out of docs")
    git(u.main, "checkout", "-q", "main")
    refused(u, "outside docs and CLAUDE.md")


def test_the_tip_is_resolved_once_a_commit_made_mid_run_does_not_ride_in(
    tmp_path, monkeypatch
):
    s = Setup(tmp_path)
    git(s.main, "checkout", "-q", "-b", "sneak", "slice")
    sneaked = commit(s.main, {"mtg-utils/src/a.py": "A = 99\n"}, "mid-run")
    git(s.main, "checkout", "-q", "main")
    real, moved = merge.gitutil.run, []

    def run(repo, *args):
        r = real(repo, *args)
        if "--is-ancestor" in args and "HEAD" in args and not moved:
            moved.append(1)  # the builder commits after the last check
            real(repo, "update-ref", "refs/heads/slice", sneaked)
        return r

    monkeypatch.setattr(merge.gitutil, "run", run)
    assert s.run() == 0
    assert moved
    assert git(s.main, "rev-parse", "main") == s.tip
    assert git(s.origin, "rev-parse", "main") == s.tip


def test_the_command_exits_1_when_a_step_fails_after_the_merge_began(tmp_path, capsys):
    s = Setup(tmp_path)
    shutil.rmtree(s.origin)  # the push will fail, after main was fast-forwarded
    with pytest.raises(SystemExit) as e:
        slice_kit.main(["merge", s.head, str(s.out), "slice", "--main", str(s.main)])
    assert e.value.code == 1
    err = capsys.readouterr().err
    assert "FAILED at push" in err
    assert "merged locally but NOT pushed" in err
    assert git(s.main, "rev-parse", "main") == s.tip


def test_a_step_failure_is_its_own_error_and_a_refusal_is_not(tmp_path):
    s = Setup(tmp_path)
    with pytest.raises(StepFailed):
        s.run(land=FAILING_LAND)
    with pytest.raises(KitError) as e:
        Setup(tmp_path / "two", gate={"ok": False}).run()
    assert not isinstance(e.value, StepFailed)
