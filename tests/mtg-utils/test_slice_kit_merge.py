"""`slice-kit merge`: the guarded merge, over tmp git repos, a bare repo as the remote and a
stand-in for `gh`. Nothing here reaches the real origin or GitHub."""

from __future__ import annotations

import fcntl
import json
import os
import re
import shutil
import subprocess
import sys
import time
from collections.abc import Mapping
from pathlib import Path
from types import SimpleNamespace

import pytest

from mtg_utils import proof_kit, slice_kit
from mtg_utils._guards import files, methods
from mtg_utils._guards.state import State
from mtg_utils._slice_kit import candidate, merge
from mtg_utils._slice_kit.roots import KitError, StepFailed

REPO = Path(__file__).resolve().parents[2]

FAKE_LAND = [
    sys.executable,
    "-c",
    "import sys, pathlib; pathlib.Path(sys.argv[2], 'land.txt').write_text(' '.join(sys.argv[1:]))",
]
FAILING_LAND = [sys.executable, "-c", "print('boom'); raise SystemExit(3)"]

#: `gh` as the merge asks it: one answer a call, the last again and again. It writes down
#: what it was asked and which branches stood on origin then.
GH = """#!{python}
import json, pathlib, subprocess, sys
here = pathlib.Path(__file__).resolve().parent
answers = json.loads((here / "answers.json").read_text())
answer = answers[0]
if len(answers) > 1:
    (here / "answers.json").write_text(json.dumps(answers[1:]))
refs = subprocess.run(
    ["git", "-C", {origin!r}, "for-each-ref", "--format=%(refname) %(objectname)"],
    capture_output=True, text=True, check=True).stdout.splitlines()
with (here / "asked.jsonl").open("a") as log:
    log.write(json.dumps([sys.argv[1:], refs]) + "\\n")
if isinstance(answer, str):
    sys.exit("gh: " + answer)
print(json.dumps({{"total_count": len(answer), "check_runs": answer}}))
"""
UNKNOWN = "No commit found for SHA (HTTP 422)"  # a commit GitHub has not seen yet


def told(name: str, ended: str | None = "success", n: int = 1) -> dict:
    """One check run; `ended` None: still running."""
    return {
        "id": n,
        "name": name,
        "status": "completed" if ended else "in_progress",
        "conclusion": ended,
        "html_url": f"https://example.invalid/{name}/{n}",
    }


GREEN = [told("test"), told("deck-forge-dist")]


@pytest.fixture(autouse=True)
def _guards(monkeypatch):
    """The hooks' half of the guards, stood in for: on, and passing their own examples."""
    on = {
        "selftest": {"main": lambda _argv: 0},
        "install": {"hooks_on": lambda _m: None},
    }
    for name, held in on.items():
        module = f"mtg_utils._guards.{name}"
        monkeypatch.setitem(sys.modules, module, SimpleNamespace(**held))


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


def write(root: Path, files: Mapping[str, str | None]) -> None:
    """Each file with its text; ``None``: the file goes."""
    for rel, text in files.items():
        p = root / rel
        if text is None:
            p.unlink()
            continue
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text)


def commit(repo: Path, files: Mapping[str, str | None], msg: str) -> str:
    write(repo, files)
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", msg)
    return git(repo, "rev-parse", "HEAD")


def refs(*repos: Path) -> list[str]:
    return [git(r, "for-each-ref") + git(r, "rev-parse", "HEAD") for r in repos]


class Setup:
    """A main, its origin, a gated slice and a `gh`, all under `tmp`. It puts its own `gh`
    on the path and its own folder in the guards' place by the `monkeypatch` it is given:
    whoever uses it, nothing is written into a folder the environment names."""

    def __init__(self, tmp: Path, monkeypatch, gate: dict | list | None = None):
        tmp.mkdir(parents=True, exist_ok=True)
        self.bin = tmp / "bin"
        self.bin.mkdir()
        path = f"{self.bin}{os.pathsep}{os.environ['PATH']}"
        self.env = {"PATH": path, "MTG_SKILLS_GUARDS_DIR": str(tmp / "guards")}
        self.monkeypatch = monkeypatch
        self.stand_here()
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
            self.main,
            {"docs/x.md": "merged\n", "CLAUDE.md": "c2\n", "AGENTS.md": "a2\n"},
            "text",
        )
        git(self.main, "checkout", "-q", "main")
        self.out = tmp / "out"
        self.out.mkdir()
        passed = {"ok": True, "exit": 0, "head": self.head}
        (self.out / f"gate-{self.head}.json").write_text(
            json.dumps(passed if gate is None else gate)
        )
        self.said: list[str] = []
        gh = GH.format(python=sys.executable, origin=str(self.origin))
        (self.bin / "gh").write_text(gh)
        (self.bin / "gh").chmod(0o755)
        self.github(UNKNOWN, GREEN)
        self.review = self.reviewed(self.head)

    def stand_here(self) -> None:
        """This one's `gh` and guards' folder, where a test makes two."""
        for name, value in self.env.items():
            self.monkeypatch.setenv(name, value)

    def github(self, *answers) -> None:
        (self.bin / "asked.jsonl").unlink(missing_ok=True)
        (self.bin / "answers.json").write_text(json.dumps(answers))

    def asked(self) -> list:
        lines = (self.bin / "asked.jsonl").read_text().splitlines()
        return [json.loads(line) for line in lines]

    def reviewed(
        self, head: str, word="MERGE", *, name="verdict", kind="slice-reviewer"
    ) -> Path:
        """A verdict file, and what the guards' state saw handed back (`kind` "": nothing)."""
        path = self.out / f"{name}.json"
        (self.out / "review.md").write_text("read\n")
        held = {"slice": "fictional", "head": head, "verdict": word}
        held |= {"cards_read": ["Divination"], "rules_read": [], "report": "review.md"}
        path.write_text(json.dumps(held))
        if kind:
            with State() as state:
                state.record_verdict(head, word, path.resolve(), "an agent", kind)
        return path

    def on_the_slice(self, held: dict[str, str], msg: str, branch="slice") -> str:
        git(self.main, "checkout", "-q", branch)
        self.tip = commit(self.main, held, msg)
        git(self.main, "checkout", "-q", "main")
        return self.tip

    def gated(self, head: str) -> None:
        """The merge gate and the review again, on another head."""
        self.head = head
        passed = {"ok": True, "exit": 0, "head": head}
        (self.out / f"gate-{head}.json").write_text(json.dumps(passed))
        self.review = self.reviewed(head)

    def run(
        self,
        branch="slice",
        remove=(),
        land=FAKE_LAND,
        head=None,
        reviews=None,
        limit=5.0,
    ):
        self.stand_here()
        return merge.merge(
            head or self.head,
            self.out,
            branch,
            remove,
            main=self.main,
            reviews=[self.review] if reviews is None else reviews,
            land_cmd=land,
            sync_cmd=[],
            every=0.01,
            limit=limit,
            say=self.said.append,
        )


def refused(s: Setup, why: str, **kw) -> None:
    before = refs(s.main, s.origin)
    with pytest.raises(KitError, match=f"^REFUSED: .*{why}") as e:
        s.run(**kw)
    assert not isinstance(e.value, StepFailed)
    assert "\n" not in str(e.value)
    assert refs(s.main, s.origin) == before  # main unmoved, no candidate branch left
    assert not (s.out / "land.txt").exists()


def nobody_moves_main(s: Setup) -> None:
    """Origin takes every push but one of main."""
    hook = s.origin / "hooks" / "update"
    hook.parent.mkdir(exist_ok=True)
    hook.write_text('#!/bin/sh\n[ "$1" != refs/heads/main ]\n')
    hook.chmod(0o755)


def test_the_setup_writes_nowhere_but_in_its_own_folder(tmp_path, monkeypatch):
    """Without this file's fixture too: once it put its `gh`, which answers that all is
    green, into the folder first on the path, where another project's session found it."""
    first, home = tmp_path / "first-on-the-path", tmp_path / "home"
    first.mkdir()
    home.mkdir()
    monkeypatch.setenv("PATH", f"{first}{os.pathsep}{os.environ['PATH']}")
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.delenv("MTG_SKILLS_GUARDS_DIR", raising=False)
    s = Setup(tmp_path / "own", monkeypatch)
    assert s.run() == 0
    assert sorted(p.name for p in tmp_path.iterdir()) == [
        "first-on-the-path",
        "home",
        "own",
    ]
    assert list(first.iterdir()) == list(home.iterdir()) == []


def test_no_test_of_the_kits_takes_a_folder_from_the_environment():
    """A path read off `PATH` or the home folder is a real one on whoever runs them."""
    names = r"environ\[.PATH.\]\.(?:split|partition)|Path\(os\.environ|Path\.home\(\)|expanduser"
    here = Path(__file__)
    for path in (
        *here.parent.glob("test_guards_*.py"),
        *here.parent.glob("test_slice_kit*.py"),
    ):
        lines = path.read_text(encoding="utf-8").splitlines()
        assert [
            ln for ln in lines if re.search(names, ln) and "names = " not in ln
        ] == [], path


def test_a_passing_merge_fast_forwards_pushes_and_lands(tmp_path, monkeypatch):
    s = Setup(tmp_path, monkeypatch)
    assert s.run(remove=("old-1", "old-2")) == 0
    assert git(s.main, "rev-parse", "main") == s.tip
    assert git(s.origin, "rev-parse", "main") == s.tip
    landed = (s.out / "land.txt").read_text().split(" ")
    assert landed == [s.head, str(s.out), "--remove", "old-1", "--remove", "old-2"]
    # the REAL `proof-kit land` takes exactly that argument list (a fake that took the
    # old baselines as bare words once hid that the real command refused them)
    args = proof_kit.parser().parse_args(["land", *landed])
    assert (args.head, args.remove) == (s.head, ["old-1", "old-2"])
    # it deletes no branch but its own candidate
    assert "slice" in git(s.main, "branch", "--list")
    assert "candidate" not in git(s.origin, "for-each-ref")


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
def test_a_gate_that_did_not_pass_is_refused_and_changes_nothing(
    tmp_path, monkeypatch, gate
):
    refused(Setup(tmp_path, monkeypatch, gate=gate), "did not pass")


def test_a_missing_or_unreadable_gate_file_is_refused(tmp_path, monkeypatch):
    s = Setup(tmp_path, monkeypatch)
    refused(s, "no .*gate-nope.json", head="nope")
    (s.out / f"gate-{s.head}.json").write_text("{not json")
    refused(s, "not JSON")


def test_a_dirty_checkout_or_one_not_on_main_is_refused(tmp_path, monkeypatch):
    s = Setup(tmp_path, monkeypatch)
    (s.main / "docs/x.md").write_text("edited\n")
    refused(s, "not clean")
    git(s.main, "checkout", "-q", "--", "docs/x.md")
    git(s.main, "checkout", "-q", "slice")
    refused(s, "on slice, not main")


def test_a_branch_that_lacks_the_gated_head_is_refused(tmp_path, monkeypatch):
    s = Setup(tmp_path, monkeypatch)
    git(s.main, "branch", "other", "main")
    refused(s, "does not contain the gated head", branch="other")
    refused(s, "not a branch or commit", branch="no-such-branch")


def test_a_tip_that_changed_anything_outside_docs_and_claude_md_is_refused(
    tmp_path, monkeypatch
):
    s = Setup(tmp_path, monkeypatch)
    git(s.main, "checkout", "-q", "slice")
    commit(s.main, {"mtg-utils/src/a.py": "A = 3\n"}, "sneaked")
    git(s.main, "checkout", "-q", "main")
    refused(s, "outside docs, AGENTS.md and CLAUDE.md: mtg-utils/src/a.py")


def test_a_branch_that_is_not_a_fast_forward_is_refused(tmp_path, monkeypatch):
    s = Setup(tmp_path, monkeypatch)
    commit(s.main, {"docs/y.md": "main moved\n"}, "main moved on")
    git(s.main, "push", "-q", "origin", "main")
    refused(s, "not a fast-forward")


def test_a_commit_made_by_hand_on_main_is_named_and_does_not_ride_in(
    tmp_path, monkeypatch
):
    s = Setup(tmp_path, monkeypatch)
    by_hand = commit(s.main, {"docs/y.md": "typed here\n"}, "a hand's commit")
    git(s.main, "checkout", "-q", "slice")
    git(s.main, "rebase", "-q", "main")
    s.head = git(s.main, "rev-parse", "HEAD~1")
    s.tip = git(s.main, "rev-parse", "HEAD")
    git(s.main, "checkout", "-q", "main")
    s.gated(s.head)
    refused(
        s, f"made by hand that origin's main lacks: {by_hand[:7]}.* a hand's commit"
    )


def test_a_main_that_is_only_behind_comes_up_with_the_merge(tmp_path, monkeypatch):
    """Nobody may `git pull` there by hand, so the merge itself brings it up."""
    s = Setup(tmp_path, monkeypatch)
    git(s.main, "checkout", "-q", "slice")
    base = git(s.main, "rev-parse", "main")
    git(s.main, "push", "-q", "origin", f"{s.head}:main")
    git(s.main, "checkout", "-q", "main")
    assert git(s.main, "rev-parse", "HEAD") == base
    assert s.run() == 0
    assert git(s.main, "rev-parse", "main") == s.tip


def test_a_failure_after_the_merge_exits_with_the_step_and_the_state(
    tmp_path, monkeypatch
):
    s = Setup(tmp_path / "first", monkeypatch)
    with pytest.raises(
        KitError, match=r"FAILED at land \(exit 3\): main is merged and pushed"
    ):
        s.run(land=FAILING_LAND)
    assert git(s.origin, "rev-parse", "main") == s.tip
    # a push that fails: merged locally, not pushed, said plainly
    t = Setup(tmp_path / "second", monkeypatch)
    nobody_moves_main(t)
    with pytest.raises(
        KitError, match=r"FAILED at push .*merged locally but NOT pushed"
    ):
        t.run()
    assert git(t.main, "rev-parse", "main") == t.tip
    assert not (t.out / "land.txt").exists()
    assert "candidate" not in git(t.origin, "for-each-ref")
    # ... and the same command again finishes it once the cause is mended
    (t.origin / "hooks" / "update").unlink()
    assert t.run() == 0
    assert git(t.origin, "rev-parse", "main") == t.tip


def test_the_command_exits_2_with_one_line_on_a_refusal(tmp_path, monkeypatch, capsys):
    s = Setup(tmp_path, monkeypatch, gate={"ok": False, "exit": 1})
    with pytest.raises(SystemExit) as e:
        slice_kit.main(["merge", s.head, str(s.out), "slice", "--main", str(s.main)])
    assert e.value.code == 2
    err = capsys.readouterr().err.strip().splitlines()
    assert len(err) == 1
    assert err[0].startswith("REFUSED: ")


def test_a_gate_json_for_another_commit_under_the_right_name_is_refused(
    tmp_path, monkeypatch
):
    s = Setup(tmp_path, monkeypatch)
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
        {"data/list.tsv": "a\tb\n"},
        {"docs/notes.md.bak": "x\n"},
        {"docs/sub/README": "x\n"},
    ],
)
def test_only_claude_md_and_markdown_under_docs_pass(tmp_path, monkeypatch, files):
    s = Setup(tmp_path, monkeypatch)
    git(s.main, "checkout", "-q", "slice")
    commit(s.main, files, "sneaked")
    git(s.main, "checkout", "-q", "main")
    refused(s, "outside docs, AGENTS.md and CLAUDE.md")


def test_a_claude_md_directory_and_a_rename_across_docs_are_refused(
    tmp_path, monkeypatch
):
    s = Setup(tmp_path / "dir", monkeypatch)
    git(s.main, "checkout", "-q", "slice")
    git(s.main, "rm", "-q", "CLAUDE.md")
    commit(s.main, {"CLAUDE.md/inner.txt": "x\n"}, "a directory")
    git(s.main, "checkout", "-q", "main")
    refused(s, "outside docs, AGENTS.md and CLAUDE.md")
    t = Setup(tmp_path / "ren", monkeypatch)
    git(t.main, "checkout", "-q", "slice")
    git(t.main, "mv", "mtg-utils/src/a.py", "docs/a.py")
    git(t.main, "commit", "-q", "-m", "moved into docs")
    git(t.main, "checkout", "-q", "main")
    refused(t, "outside docs, AGENTS.md and CLAUDE.md")
    u = Setup(tmp_path / "out", monkeypatch)
    git(u.main, "checkout", "-q", "slice")
    git(u.main, "mv", "docs/x.md", "mtg-utils/src/x.py")
    git(u.main, "commit", "-q", "-m", "moved out of docs")
    git(u.main, "checkout", "-q", "main")
    refused(u, "outside docs, AGENTS.md and CLAUDE.md")


def test_the_tip_is_resolved_once_a_commit_made_mid_run_does_not_ride_in(
    tmp_path, monkeypatch
):
    s = Setup(tmp_path, monkeypatch)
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


def test_the_command_exits_1_when_a_step_fails_after_the_merge_began(
    tmp_path, monkeypatch, capsys
):
    s = Setup(tmp_path, monkeypatch)
    nobody_moves_main(s)  # the push will fail, after main was fast-forwarded
    argv = ["merge", s.head, str(s.out), "slice", "--main", str(s.main)]
    with pytest.raises(SystemExit) as e:
        slice_kit.main([*argv, "--review", str(s.review)])
    assert e.value.code == 1
    err = capsys.readouterr().err
    assert "FAILED at push" in err
    assert "merged locally but NOT pushed" in err
    assert git(s.main, "rev-parse", "main") == s.tip


def test_a_step_failure_is_its_own_error_and_a_refusal_is_not(tmp_path, monkeypatch):
    s = Setup(tmp_path, monkeypatch)
    with pytest.raises(StepFailed):
        s.run(land=FAILING_LAND)
    with pytest.raises(KitError) as e:
        Setup(tmp_path / "two", monkeypatch, gate={"ok": False}).run()
    assert not isinstance(e.value, StepFailed)


# ── the guards ───────────────────────────────────────────────────────────────


def guard(monkeypatch, name: str, **held) -> None:
    monkeypatch.setitem(
        sys.modules, f"mtg_utils._guards.{name}", SimpleNamespace(**held)
    )


def test_guards_that_are_off_or_wrong_stop_the_merge(tmp_path, monkeypatch):
    s = Setup(tmp_path, monkeypatch)

    def failing(argv):
        assert argv == ["selftest"]
        print("commands: `rm -rf` passed")
        return 1

    guard(monkeypatch, "selftest", main=failing)
    refused(s, "fail their self-test: commands: `rm -rf` passed")
    guard(monkeypatch, "selftest", main=lambda _argv: 1 / 0)
    refused(s, "cannot be asked: ZeroDivisionError")
    monkeypatch.setitem(sys.modules, "mtg_utils._guards.selftest", None)
    refused(s, "cannot be asked: ModuleNotFoundError")
    guard(monkeypatch, "selftest", main=lambda _argv: 0)
    asked = []
    guard(monkeypatch, "install", hooks_on=lambda m: asked.append(m) or "no Bash hook")
    refused(s, "not on: no Bash hook")
    assert asked == [s.main]


def test_a_kit_of_another_checkout_does_not_merge_into_a_main_that_has_its_own(
    tmp_path, monkeypatch
):
    s = Setup(tmp_path, monkeypatch)
    (s.main / merge.GUARDS).mkdir(parents=True)
    refused(s, "run the one of")


# ── the review ───────────────────────────────────────────────────────────────


def test_a_merge_needs_a_review_that_says_merge_and_was_handed_back(
    tmp_path, monkeypatch
):
    s = Setup(tmp_path, monkeypatch)
    refused(s, "no --review", reviews=[])
    refused(s, "no such file", reviews=[s.out / "none.json"])
    mend = s.reviewed(s.head, "MEND FIRST", name="mend")
    refused(s, "says MEND FIRST, not MERGE", reviews=[mend])
    refused(s, "says MEND FIRST, not MERGE", reviews=[s.review, mend])
    unseen = s.reviewed(s.head, name="unseen", kind="")
    refused(s, "the guards saw nothing", reviews=[unseen])
    builder = s.reviewed(s.head, name="builder", kind="slice-builder")
    refused(s, "the guards saw MERGE by a slice-builder", reviews=[builder])
    # the word changed after the hand-back: the state keeps what was handed back
    mend.write_text(mend.read_text().replace("MEND FIRST", "MERGE"))
    refused(s, "the guards saw MEND FIRST by a slice-reviewer", reviews=[mend])


def test_a_head_handed_back_as_not_done_is_no_merge(tmp_path, monkeypatch):
    s = Setup(tmp_path, monkeypatch)
    with State() as state:
        state.record_check("hand-back", s.head, "", 1, clean=True)
    refused(s, "was handed back as NOT DONE")
    with State() as state:  # finished on the same commit after all
        state.record_check("hand-back", s.head, "", 0, clean=True)
    assert s.run() == 0


def test_the_newest_hand_back_of_a_verdict_counts(tmp_path, monkeypatch):
    s = Setup(tmp_path, monkeypatch)
    s.reviewed(s.head, "SEND BACK")
    s.review.write_text(s.review.read_text().replace("SEND BACK", "MERGE"))
    refused(s, "the guards saw SEND BACK")
    s.reviewed(s.head, "MERGE")
    assert s.run() == 0


def test_a_review_of_an_earlier_commit_holds_while_only_text_changed(
    tmp_path, monkeypatch
):
    s = Setup(tmp_path, monkeypatch)
    earlier = s.head
    text = {
        "docs/plans/x.md": "1\n",
        "AGENTS.md": "a\n",
        "tests/fixtures/card_snapshot.json": "{}\n",
    }
    s.gated(s.on_the_slice(text, "the merge text and the snapshot"))
    s.reviewed(earlier)
    assert s.run() == 0
    # (a program under `docs/` is no text: the gate runs some of them)
    for k, path in enumerate(("tests/test_a.py", "docs/plans/precon-audit/x.py")):
        t = Setup(tmp_path / f"code-{k}", monkeypatch)
        earlier = t.head
        t.gated(t.on_the_slice({path: "1\n"}, "a mend nobody reviewed"))
        review = t.reviewed(earlier)
        refused(t, f"more than text changed: {path}", reviews=[review])


def test_another_reviewers_last_word_holds_the_merge_up(tmp_path, monkeypatch):
    """The one whose file is not given: in the state, or only in the outputs folder."""
    s = Setup(tmp_path, monkeypatch)
    with State() as state:
        state.started("b2", "a session", "slice-reviewer", "")
        state.adopt("b2", "review-two", "", "", 0.0)
        path = s.out / "two.json"
        state.record_verdict(s.head, "SEND BACK", path, "b2", "slice-reviewer")
    refused(s, f"review-two said SEND BACK on {s.head[:9]}")
    with State() as state:  # the same reviewer again: its last word counts
        state.record_verdict(s.head, "STANDS", path, "b2", "slice-reviewer")
    (s.out / "three").mkdir()
    unseen = s.reviewed(s.head, "MEND FIRST", name="three/verdict", kind="")
    refused(s, f"three/verdict.json says MEND FIRST on {s.head[:9]}")
    unseen.write_text(unseen.read_text().replace(s.head, "0" * 40))  # another head's
    assert s.run() == 0


def test_a_reviewers_word_on_a_commit_between_the_gate_and_the_tip_holds(
    tmp_path, monkeypatch
):
    s = Setup(tmp_path, monkeypatch)
    between = s.on_the_slice({"docs/y.md": "y\n"}, "between")
    s.on_the_slice({"docs/y.md": "z\n"}, "the tip")
    with State() as state:
        state.started("b2", "a session", "slice-reviewer", "")
        state.adopt("b2", "review-two", "", "", 0.0)
        path = s.out / "two.json"
        state.record_verdict(between, "SEND BACK", path, "b2", "slice-reviewer")
    refused(s, f"review-two said SEND BACK on {between[:9]}")
    with State() as state:
        state.record_verdict(between, "STANDS", path, "b2", "slice-reviewer")
    unseen = s.reviewed(between, "MEND FIRST", name="other", kind="")
    refused(s, f"other.json says MEND FIRST on {between[:9]}")
    unseen.unlink()
    assert s.run() == 0


def test_a_review_of_a_commit_outside_the_slice_is_refused(tmp_path, monkeypatch):
    s = Setup(tmp_path, monkeypatch)
    git(s.main, "checkout", "-q", "-b", "other", "main")
    other = commit(s.main, {"docs/z.md": "z\n"}, "elsewhere")
    git(s.main, "checkout", "-q", "main")
    for head in (other, "0" * 40):
        refused(s, "which the tip does not contain", reviews=[s.reviewed(head)])


# ── the files and their notes ────────────────────────────────────────────────

TABLE = f"{files.TABLES}fictional.json"
#: A parser file, and below its note of the kind that ended: a ruled one still counts.
NEW = f"{files.PARSER}fictional_reader.py"
NOTE = f"{methods.FOLDER}fictional.md"


def with_files(
    tmp: Path,
    monkeypatch,
    held: Mapping[str, str | None],
    base: dict[str, str] | None = None,
):
    """A slice whose gated head holds `held`, on a main that is a checkout of ours."""
    s = Setup(tmp, monkeypatch)
    commit(s.main, {f"{files.PARSER}__init__.py": "", **(base or {})}, "ours")
    git(s.main, "push", "-q", "origin", "main")
    git(s.main, "checkout", "-q", "-B", "slice", "main")
    s.head = s.tip = commit(s.main, held, "a new file")
    git(s.main, "checkout", "-q", "main")
    s.gated(s.head)
    return s


def test_a_file_that_may_not_stand_is_refused_by_the_kit_that_merges(
    tmp_path, monkeypatch
):
    s = with_files(
        tmp_path, monkeypatch, {TABLE: "{}", f"{files.TABLES}more.json": "{}"}
    )
    refused(s, r"the file checks: .*fictional.json:1: \[note\] .*and 1 more")


def test_a_note_is_allowed_by_a_checkers_ruling_on_its_text_alone(
    tmp_path, monkeypatch
):
    typed = files._example_note(NEW, "parser", "allowed")
    s = with_files(tmp_path, monkeypatch, {NEW: "", NOTE: typed})
    refused(s, "no method-checker ruled so on its text")
    digest = methods.read(files_of(s, NOTE)).digest
    with State() as state:
        state.record_verdict(digest, "allowed", Path(NOTE), "a", "slice-builder")
    refused(s, "no method-checker ruled so on its text")
    with State() as state:
        state.record_verdict(digest, "allowed", Path(NOTE), "a", "method-checker")
        state.record_verdict(digest, "refused", Path(NOTE), "a", "method-checker")
    refused(s, "no method-checker ruled so on its text")
    with State() as state:
        state.record_verdict(digest, "allowed", Path(NOTE), "a", "method-checker")
    assert s.run() == 0
    assert any("allowed: fictional_reader.py" in line for line in s.said)


def files_of(s: Setup, path: str) -> Path:
    """`path` as it stands in the tip, in a file."""
    out = s.out / "read" / path
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(git(s.main, "show", f"{s.tip}:{path}") + "\n")
    return out


@pytest.mark.parametrize("word", ["pending", "refused", "ask the owner"])
def test_no_note_reaches_main_without_its_ruling(tmp_path, monkeypatch, word):
    """Even one whose file is not there yet."""
    s = with_files(
        tmp_path, monkeypatch, {NOTE: files._example_note(TABLE, "table", word)}
    )
    refused(s, f'says "{word}", not "allowed"')


def test_a_measured_note_and_one_main_has_already_need_no_ruling(tmp_path, monkeypatch):
    s = with_files(
        tmp_path,
        monkeypatch,
        {
            TABLE: '{"share": 0.5}\n',
            f"{methods.FOLDER}counted.md": files._example_note(
                TABLE, "measured", "", b'{"share": 0.5}\n'
            ),
        },
        base={NEW: "", NOTE: files._example_note(NEW, "parser", "allowed")},
    )
    assert s.run() == 0
    (said,) = [line for line in s.said if line.startswith("note: ")]
    assert "counted.md: measured by tools/count_a_thing.py: fictional.json" in said


def test_the_list_of_old_files_may_only_shrink(tmp_path, monkeypatch):
    listed = {merge.FROZEN: "a.py\nb.py\n"}
    s = with_files(
        tmp_path / "grown", monkeypatch, {merge.FROZEN: "a.py\nc.py\n"}, base=listed
    )
    # (this main has guards of its own, so its own kit must be the one that merges)
    refused(s, "run the one of")
    with pytest.raises(KitError, match=r"may only shrink; the tip adds c\.py"):
        merge._files_may_stand(s.main, s.tip, State(), s.said.append)
    t = with_files(
        tmp_path / "shrunk", monkeypatch, {merge.FROZEN: "b.py\n"}, base=listed
    )
    merge._files_may_stand(t.main, t.tip, State(), t.said.append)


def test_a_table_of_cards_said_otherwise_goes_and_does_not_come_back(
    tmp_path, monkeypatch
):
    path = f"{files.TABLES}misread_abilities.json"
    held = {path: json.dumps({"rows": [{"card": "Fictional"}]})}
    s = with_files(tmp_path / "back", monkeypatch, held)
    refused(s, r"misread_abilities.json:1: \[gone\]")
    t = with_files(tmp_path / "gone", monkeypatch, {path: None}, base=held)
    assert t.run() == 0


def test_what_a_slice_changes_of_the_guards_is_printed(tmp_path, monkeypatch):
    held = {".claude/agents/slice-builder.md": "x\n", ".github/workflows/ci.yml": "y\n"}
    s = with_files(tmp_path, monkeypatch, {**held, "tests/test_a.py": "1\n"})
    assert s.run() == 0
    looked = [line for line in s.said if line.startswith("LOOK, it holds everybody: ")]
    assert [line.rpartition(" ")[2] for line in looked] == sorted(held)


# ── a merge that changes no program ──────────────────────────────────────────


@pytest.mark.parametrize(
    "path", [".github/workflows/ci.yml", "tests/test_a.py", ".claude/skills/a/SKILL.md"]
)
def test_a_merge_that_changes_no_program_needs_no_gate(tmp_path, monkeypatch, path):
    s = with_files(tmp_path, monkeypatch, {path: "x\n"})
    (s.out / f"gate-{s.head}.json").unlink()
    refused(s, "no --review", reviews=[])  # all else is asked as ever
    s.github(UNKNOWN, [told("test", "failure"), GREEN[1]])
    refused(s, "`test` is red")
    s.github(UNKNOWN, GREEN)
    assert s.run(land=FAILING_LAND) == 0
    assert git(s.origin, "rev-parse", "main") == s.tip
    assert len([line for line in s.said if "no program changed" in line]) == 3


@pytest.mark.parametrize(
    "path", ["mtg-utils/src/b.py", "cube-wizard/pyproject.toml", "deck-forge/uv.lock"]
)
def test_a_merge_that_changes_a_program_needs_its_gate(tmp_path, monkeypatch, path):
    s = with_files(tmp_path, monkeypatch, {path: "x = 1\n"})
    (s.out / f"gate-{s.head}.json").unlink()
    refused(s, f"no .*gate-{s.head}.json")


def test_a_gate_that_ran_is_asked_whatever_the_slice_changed(tmp_path, monkeypatch):
    """So a merge cut short, run again, lands its dump; and a red gate holds."""
    s = with_files(tmp_path, monkeypatch, {"tests/test_a.py": "1\n"})
    path = s.out / f"gate-{s.head}.json"
    passed = path.read_text()
    path.write_text(passed.replace("true", "false"))
    refused(s, "did not pass")
    path.write_text(passed)
    assert s.run() == 0
    assert (s.out / "land.txt").exists()


def test_a_program_merged_here_by_hand_and_not_on_origin_needs_its_gate(
    tmp_path, monkeypatch
):
    s = Setup(tmp_path, monkeypatch)
    (s.out / f"gate-{s.head}.json").unlink()
    git(s.main, "merge", "-q", "--ff-only", "slice")
    refused(s, f"no .*gate-{s.head}.json")


# ── what the merge clears away ───────────────────────────────────────────────


def after(s: Setup, *told: object) -> None:
    folder = Path(s.env["MTG_SKILLS_GUARDS_DIR"])
    folder.mkdir(exist_ok=True)
    (folder / "config.json").write_text(json.dumps({"after_merge": list(told)}))


def clears(s: Setup, name: str, ends: int = 0) -> list[str]:
    """A command that writes down where main stood when it ran."""
    asks = (
        f"git -C {s.origin} rev-parse main > {s.out}/{name}; echo a; echo {name} done"
    )
    return ["sh", "-c", f"{asks}; exit {ends}"]


def test_the_merge_cleans_up_once_main_has_moved(tmp_path, monkeypatch):
    s = Setup(tmp_path, monkeypatch)
    after(s, clears(s, "one"), clears(s, "two"))
    refused(s, "no --review", reviews=[])
    assert not (s.out / "one").exists()
    assert s.run() == 0
    assert (s.out / "one").read_text().strip() == s.tip
    assert (s.out / "two").exists()
    assert [line.rpartition(": ")[2] for line in s.said[-2:]] == [
        "one done",
        "two done",
    ]


def test_a_clean_up_that_fails_is_named_and_the_others_run(tmp_path, monkeypatch):
    s = Setup(tmp_path, monkeypatch)
    monkeypatch.setattr(merge, "AFTER_SECONDS", 0.5)
    after(
        s, clears(s, "one", 3), ["/no/such/program"], ["sleep", "30"], clears(s, "two")
    )
    with pytest.raises(StepFailed) as e:
        s.run()
    said = str(e.value)
    assert said.startswith("FAILED at after_merge: main is merged, pushed and landed; ")
    assert "(exit 3); /no/such/program ([Errno 2]" in said
    assert "sleep 30 (not done after" in said
    assert (s.out / "two").exists()
    assert git(s.origin, "rev-parse", "main") == s.tip


def _runs(pid: int) -> bool:
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    return True


# invariant: the base ends the whole group; a `kill` of the one program would not
def test_a_clean_up_that_hangs_ends_with_what_it_started(tmp_path, monkeypatch):
    s = Setup(tmp_path, monkeypatch)
    monkeypatch.setattr(merge, "AFTER_SECONDS", 1.0)
    pids = s.out / "pids"
    after(s, ["sh", "-c", f"sleep 20 & echo $$ $! > {pids}; wait"])
    with pytest.raises(StepFailed, match="not done after"):
        s.run()
    both = [int(word) for word in pids.read_text().split()]
    assert len(both) == 2
    until = time.monotonic() + 5  # an orphan is gone once init has taken it in
    while any(map(_runs, both)) and time.monotonic() < until:
        time.sleep(0.05)
    assert not any(map(_runs, both))


@pytest.mark.parametrize("wrong", ["rm x", [["rm", 1]], [[]], ["rm"]])
def test_a_list_nobody_can_run_stops_the_merge_before_it_begins(
    tmp_path, monkeypatch, wrong
):
    s = Setup(tmp_path, monkeypatch)
    after(s)
    path = Path(s.env["MTG_SKILLS_GUARDS_DIR"]) / "config.json"
    path.write_text(json.dumps({"after_merge": wrong}))
    refused(s, "config.json: `after_merge` is a list of commands, each a list of words")
    path.write_text("{")
    refused(s, "config.json is no JSON")


# ── GitHub's checks ──────────────────────────────────────────────────────────


def test_the_required_checks_are_the_jobs_of_the_workflow():
    """Each required name is a job, or it would be waited for in vain; and `test` stands
    for every other job: it needs them all, asks that each succeeded, and runs even when
    one failed (GitHub counts a skipped required check as passed)."""
    text = (REPO / ".github" / "workflows" / "ci.yml").read_text()
    parts = re.split(r"(?m)^  ([\w-]+):$", text.partition("\njobs:\n")[2])
    jobs = dict(zip(parts[1::2], parts[2::2], strict=True))
    assert set(candidate.REQUIRED) <= set(jobs)
    others = set(jobs) - set(candidate.REQUIRED)
    assert others
    needs = re.search(r"(?m)^    needs: \[(.*)\]$", jobs["test"])
    assert needs is not None
    assert set(needs.group(1).split(", ")) == others
    assert re.search(r"(?m)^    if: always\(\)$", jobs["test"])
    asked = re.search(r'(?m)^      - run: test "(.*)" = "(.*)"$', jobs["test"])
    assert asked is not None
    results = re.findall(r"\$\{\{ needs\.([\w-]+)\.result \}\}", asked.group(1))
    assert set(results) == others
    assert asked.group(2).split() == ["success"] * len(results)


def test_github_is_asked_for_the_very_commit_that_stands_as_the_candidate(
    tmp_path, monkeypatch
):
    s = Setup(tmp_path, monkeypatch)
    s.github(UNKNOWN, [], [told("test", None)], GREEN)
    before = git(s.main, "rev-parse", "main")
    assert s.run() == 0
    first, *polls = s.asked()
    assert len(polls) == 3
    for argv, standing in polls:
        assert argv[0] == "api"
        assert f"/commits/{s.tip}/check-runs" in argv[1]
        # while GitHub is asked, the candidate stands and main has not moved
        assert f"refs/heads/candidate/out {s.tip}" in standing
        assert f"refs/heads/main {before}" in standing
    assert "candidate" not in str(first[1])
    assert "waiting for deck-forge-dist, test" in s.said


@pytest.mark.parametrize("ended", ["failure", "cancelled", "timed_out", "skipped"])
def test_a_red_job_is_named_with_its_address_and_main_stays(
    tmp_path, monkeypatch, ended
):
    s = Setup(tmp_path, monkeypatch)
    s.github(UNKNOWN, [told("test", ended), told("deck-forge-dist", None)])
    refused(s, rf"`test` is red on GitHub \({ended}\): https://example.invalid/test/1")
    assert s.asked()


def test_a_job_that_is_not_required_counts_too(tmp_path, monkeypatch):
    s = Setup(tmp_path, monkeypatch)
    s.github(UNKNOWN, [*GREEN, told("another", "failure")])
    refused(s, "`another` is red")
    s.github(UNKNOWN, [*GREEN, told("another", "skipped")])
    assert s.run() == 0


def test_checks_that_never_finish_run_out_of_time(tmp_path, monkeypatch):
    s = Setup(tmp_path, monkeypatch)
    s.github(UNKNOWN, [told("test"), told("deck-forge-dist", None)])
    refused(s, r"not green after .* \(waiting for deck-forge-dist\)", limit=0.2)
    s.github(UNKNOWN, [told("test")])  # a job GitHub never started
    refused(s, r"\(waiting for deck-forge-dist\)", limit=0.2)


def test_of_two_runs_of_one_job_neither_may_be_red_or_still_running(
    tmp_path, monkeypatch
):
    s = Setup(tmp_path, monkeypatch)
    s.github(UNKNOWN, [*GREEN, told("test", "failure", 2)])
    refused(s, "`test` is red")
    s.github(UNKNOWN, [told("test", "failure"), told("test", n=2), GREEN[1]])
    refused(s, "`test` is red")
    s.github(UNKNOWN, [*GREEN, told("test", None, 2)])
    refused(s, r"\(waiting for test\)", limit=0.2)
    s.github(UNKNOWN, [*GREEN, told("test", None, 2)], [*GREEN, told("test", n=2)])
    assert s.run() == 0


def test_a_red_run_of_an_earlier_push_is_waited_past_never_counted_green(
    tmp_path, monkeypatch
):
    """The same commit pushed again after a flaky test: GitHub starts its jobs anew."""
    s = Setup(tmp_path, monkeypatch)
    old = [told("test", "failure", 1), told("deck-forge-dist", n=2)]
    s.github(old, old)
    refused(s, r"\(waiting for test\)", limit=0.2)
    s.github(old, [*old, told("test", "failure", 3)])
    refused(s, "`test` is red")
    s.github(old, old, [*old, told("test", None, 3)], [*old, told("test", n=3)])
    assert s.run() == 0


def test_a_gh_that_cannot_answer_stops_it_before_anything_is_pushed(
    tmp_path, monkeypatch
):
    s = Setup(tmp_path, monkeypatch)
    s.github("Bad credentials (HTTP 401)")
    refused(s, "cannot read the checks: gh: Bad credentials")
    assert len(s.asked()) == 1
    # one that stops answering later is asked again, until the time is up
    s.github(UNKNOWN, "a gateway (HTTP 502)")
    refused(s, "not green after .*HTTP 502", limit=0.2)
    s.github(UNKNOWN, "a gateway (HTTP 502)", GREEN)
    assert s.run() == 0


def test_an_origin_that_does_not_answer_or_moved_on_is_refused(tmp_path, monkeypatch):
    s = Setup(tmp_path, monkeypatch)
    git(s.main, "checkout", "-q", "-b", "theirs", "main")
    ahead = commit(s.main, {"docs/theirs.md": "t\n"}, "someone else's")
    git(s.main, "push", "-q", "origin", "theirs:main")
    git(s.main, "checkout", "-q", "main")
    refused(s, f"origin's main .{ahead[:9]}. has commits slice lacks")
    shutil.rmtree(s.origin)
    with pytest.raises(KitError, match="REFUSED: origin does not answer"):
        s.run()


def test_a_main_that_moved_while_github_was_asked_is_not_merged_over(
    tmp_path, monkeypatch
):
    s = Setup(tmp_path, monkeypatch)
    real = candidate.wait

    def wait(*args, **kw):
        (s.main / "docs/x.md").write_text("somebody edits\n")
        return real(*args, **kw)

    monkeypatch.setattr(candidate, "wait", wait)
    refused(s, "main's checkout is not clean")


def test_a_candidate_a_killed_run_left_is_replaced(tmp_path, monkeypatch):
    s = Setup(tmp_path, monkeypatch)
    git(s.main, "checkout", "-q", "-b", "another-try", "main")
    commit(s.main, {"docs/x.md": "another try\n"}, "no commit before this tip")
    git(s.main, "checkout", "-q", "main")
    for left in ("out", "of-another-slice"):  # each a killed run's
        git(s.main, "push", "-q", "origin", f"another-try:refs/heads/candidate/{left}")
    assert s.run() == 0
    assert "candidate" not in git(s.origin, "for-each-ref")


def test_one_merge_at_a_time(tmp_path, monkeypatch):
    s = Setup(tmp_path, monkeypatch)
    with (s.main / ".git" / "slice-kit-merge.lock").open("w") as held:
        fcntl.flock(held, fcntl.LOCK_EX)
        refused(s, "another `slice-kit merge` is running")
    assert s.run() == 0


def test_the_candidate_is_named_after_the_outputs_folder(tmp_path):
    assert candidate.branch_of(tmp_path / "a stack..14 ") == "candidate/a-stack-14"
    with pytest.raises(KitError, match="no name"):
        candidate.branch_of(Path("/"))


# ── a sent-back word ─────────────────────────────────────────────────────────


def _objects(s: Setup, head: str, word: str) -> Path:
    """Another reviewer's word on one commit, as its hand-back wrote it down."""
    with State() as state:
        state.started("b2", "a session", "slice-reviewer", "")
        state.adopt("b2", "review-two", "", "", 0.0)
        path = s.out / "two.json"
        state.record_verdict(head, word, path, "b2", "slice-reviewer")
    return path


@pytest.mark.parametrize("word", ["SEND BACK", "MEND FIRST"])
def test_a_merge_on_a_later_commit_answers_a_sent_back_word(
    tmp_path, monkeypatch, word
):
    s = Setup(tmp_path, monkeypatch)
    text = s.on_the_slice({"docs/y.md": "wrong\n"}, "text after the gate")
    _objects(s, text, word)
    mended = s.on_the_slice({"docs/y.md": "right\n"}, "mended")
    refused(s, f"review-two said {word}")  # the review of the gated head is older
    assert s.run(reviews=[s.review, s.reviewed(mended, name="mended")]) == 0


def test_a_hook_less_sent_back_file_is_answered_the_same_way(tmp_path, monkeypatch):
    s = Setup(tmp_path, monkeypatch)
    text = s.on_the_slice({"docs/y.md": "wrong\n"}, "text after the gate")
    s.reviewed(text, "SEND BACK", name="unseen", kind="")
    mended = s.on_the_slice({"docs/y.md": "right\n"}, "mended")
    refused(s, "unseen.json says SEND BACK")
    assert s.run(reviews=[s.reviewed(mended, name="mended")]) == 0


def test_a_sent_back_word_nobody_answered_holds(tmp_path, monkeypatch):
    s = Setup(tmp_path, monkeypatch)
    text = s.on_the_slice({"docs/y.md": "wrong\n"}, "text after the gate")
    mended = s.on_the_slice({"docs/y.md": "right\n"}, "mended")
    later = s.reviewed(mended, name="mended")
    _objects(s, text, "SEND BACK")  # said after the later MERGE: not seen by it
    refused(s, f"review-two said SEND BACK on {text[:9]}", reviews=[later])
    # a MERGE on the same commit, or on one before it, answers nothing
    _objects(s, mended, "SEND BACK")
    again = s.reviewed(text, name="of-the-text")
    refused(s, "review-two said SEND BACK", reviews=[again])
    same = s.reviewed(mended, name="same")
    refused(s, f"said SEND BACK on {mended[:9]}", reviews=[same])


def test_a_later_commit_that_changed_nothing_answers_nothing(tmp_path, monkeypatch):
    s = Setup(tmp_path, monkeypatch)
    text = s.on_the_slice({"docs/y.md": "wrong\n"}, "text after the gate")
    _objects(s, text, "SEND BACK")
    git(s.main, "checkout", "-q", "slice")
    git(s.main, "commit", "-q", "--allow-empty", "-m", "nothing")
    s.tip = git(s.main, "rev-parse", "HEAD")
    git(s.main, "checkout", "-q", "main")
    refused(s, "said SEND BACK", reviews=[s.reviewed(s.tip, name="empty")])


def test_a_word_between_an_earlier_review_and_the_gated_head_holds(
    tmp_path, monkeypatch
):
    s = Setup(tmp_path, monkeypatch)
    earlier = s.head
    between = s.on_the_slice({"docs/y.md": "y\n"}, "between")
    s.gated(s.on_the_slice({"docs/y.md": "z\n"}, "the gated head"))
    review = s.reviewed(earlier)
    _objects(s, between, "SEND BACK")
    refused(s, f"said SEND BACK on {between[:9]}", reviews=[review])
    assert s.run(reviews=[review, s.reviewed(s.head, name="on-the-head")]) == 0
