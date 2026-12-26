"""Method notes (``_guards/methods.py``) and the ruling a method checker writes on one."""

from __future__ import annotations

import contextlib
from pathlib import Path

import pytest

from mtg_utils._guards import cli, files, methods
from mtg_utils._guards.state import State

REPO = Path(__file__).resolve().parents[2]
NEW = f"{files.TABLES}fictional_facts.json"
PENDING = files._example_note(NEW, "table", "pending")


@pytest.fixture
def note(tmp_path, monkeypatch) -> Path:
    monkeypatch.setenv("MTG_SKILLS_GUARDS_DIR", str(tmp_path / "state"))
    path = tmp_path / methods.FOLDER / "fictional.md"
    path.parent.mkdir(parents=True)
    path.write_text(PENDING)
    return path


# invariant: a ruling is written as it was; the example was a parser file's note
def test_a_note_is_read_by_its_front_matter_and_its_four_parts(note):
    said = methods.read(note)
    assert (said.kind, said.verdict, said.files) == ("table", "pending", (NEW,))
    assert said.title == "A fictional file"


@pytest.mark.parametrize(
    ("old", "new", "why"),
    [
        ("---\ntitle", "title", "front matter"),
        ("title: A fictional file", "title:", "no title"),
        (f"  - {NEW}\n", "", "names no file"),
        ("kind: table", "kind: rule", 'kind is "rule"'),
        ("kind: table", "kind: parser", 'kind is "parser"'),
        ("kind: table\nverdict: pending", "kind: parser\nverdict: refused", None),
        ("verdict: pending", "verdict: yes", 'verdict is "yes"'),
        ("verdict: pending", "verdct: pending", 'holds "verdct: pending"'),
        ("verdict: pending", "verdict: pending\nverdict: allowed", "twice"),
        ("verdict: pending", "verdict: pending\n  - allowed", "under no list"),
        ("## HOW IT ENDS\nSaid.", "## HOW IT ENDS\n", '"HOW IT ENDS" is missing'),
        ("## WHAT IT DOES", "## What", '"WHAT IT DOES" is missing'),
        ("kind: table", "kind: measured", None),
        ("script: tools/count_a_thing.py\n", "", None),
    ],
)
def test_what_a_note_lacks_is_said_in_one_line(note, old, new, why):
    assert old in PENDING
    note.write_text(PENDING.replace(old, new))
    if why is None:
        methods.read(note)
        return
    with pytest.raises(ValueError) as said:  # noqa: PT011  # its line is read below
        methods.read(note)
    assert why in str(said.value)
    assert "\n" not in str(said.value)


# invariant: a ruling is written as it was; the example was a parser file's note
@pytest.mark.parametrize(
    ("old", "new", "why"),
    [
        ("script: tools/count_a_thing.py\n", "", "names the script"),
        (f"  - {NEW}\n", f"  - {NEW}\n  - b.json\n", "2 file(s), 1 sum(s)"),
        ("sha256: e3b0", "sha256: 12", "no sha256"),
    ],
)
def test_a_measured_note_names_its_script_and_a_sum_a_file(note, old, new, why):
    measured = files._example_note(NEW, "measured", "")
    assert old in measured
    note.write_text(measured.replace(old, new))
    with pytest.raises(ValueError) as said:  # noqa: PT011  # its line is read below
        methods.read(note)
    assert why in str(said.value)


def rule(
    note: Path, word: str, why: str = "it reads a pattern", kind: str = methods.CHECKER
) -> int:
    """The command as an agent of ``kind`` runs it: the hook has just seen it begin."""
    with contextlib.suppress(OSError), State() as state:
        state.witness("verdict", "agent-1", kind)
    return cli.main(["verdict", str(note), word, why])


# invariant: a ruling is written as it was; the example was a parser file's note
def test_a_ruling_stands_in_the_note_and_in_the_state(note, capsys):
    before = methods.read(note)
    assert rule(note, "allowed", "it reads\n a pattern") == 0
    assert "fictional.md: allowed" in capsys.readouterr().out
    said = methods.read(note)
    assert (said.verdict, said.by) == ("allowed", "method-checker")
    assert said.why == "it reads a pattern"
    assert len(said.date) == len("2026-12-23")
    assert said.digest == before.digest  # the ruling is no part of what is ruled on
    with State() as state:
        (kept,) = state.verdicts(said.digest)
    assert (kept.verdict, kept.kind) == ("allowed", "method-checker")
    # a second ruling replaces the first, in the note and as the newest in the state
    assert rule(note, "ask the owner", "nothing the owner said covers it") == 0
    assert note.read_text().count("verdict:") == 1
    with State() as state:
        assert [k.verdict for k in state.verdicts(said.digest)] == [
            "ask the owner",
            "allowed",
        ]


def test_the_checkers_own_page_gives_a_command_that_finds_the_note(note):
    """From main's `mtg-utils`, whatever tree the note lies in: by its full path."""
    page = (REPO / ".claude" / "agents" / "method-checker.md").read_text()
    kit = "`uv run --offline dev-guards"
    assert f"{kit} verdict <full path of the note> <allowed|refused|" in page
    assert "run in the MAIN checkout's `mtg-utils/`" in page
    assert f"{kit} pass <number> " in page
    assert note.is_absolute()
    assert rule(note, "refused", "a table of names") == 0


# invariant: a ruling is written as it was; the example was a parser file's note
def test_only_a_method_checker_the_hook_saw_rules(note, capsys):
    held = note.read_text()
    assert cli.main(["verdict", str(note), "allowed", "it reads a pattern"]) == 2
    assert "only a method-checker agent" in capsys.readouterr().err
    assert rule(note, "allowed", kind="slice-builder") == 2
    assert rule(note, "allowed", kind="") == 2  # the coordinator's own session
    assert note.read_text() == held
    with State() as state:
        assert not state.verdicts(methods.read(note).digest)
    assert rule(note, "allowed") == 0


# invariant: a ruling is written as it was; the example was a parser file's note
def test_a_note_edited_after_its_ruling_is_another_note(note):
    assert rule(note, "allowed") == 0
    ruled = methods.read(note).digest
    note.write_text(
        note.read_text().replace(NEW, f"{NEW}\n  - {files.TABLES}more.json")
    )
    assert methods.read(note).digest != ruled


# invariant: a ruling is written as it was; the example was a parser file's note
def test_what_is_no_ruling_changes_nothing(note, capsys):
    held = note.read_text()
    assert rule(note, "pending") == 2
    assert rule(note, "allowed", "  ") == 2
    assert cli.main(["verdict", str(note), "allowed"]) == 2
    assert "usage:" in capsys.readouterr().err
    assert note.read_text() == held
    elsewhere = note.parents[1] / "fictional.md"
    elsewhere.write_text(held)
    assert rule(elsewhere, "allowed") == 2
    assert rule(note.with_name("none.md"), "allowed") == 2
    measured = files._example_note(NEW, "measured", "")
    note.write_text(measured)
    assert rule(note, "allowed") == 2
    assert note.read_text() == measured


def searched(*folders: Path) -> str:
    """The pending note, saying which folders its search in phase read."""
    part = f"## {methods.PARTS[1]}\n"
    assert part in PENDING
    said = "".join(f"Search 5 read `{folder}`.\n" for folder in folders)
    return PENDING.replace(part, part + said)


@pytest.mark.parametrize("folder", ["phase-types-v9", "phase-gone"])
def test_a_note_whose_search_read_no_parser_of_phases_is_not_allowed(
    note, tmp_path, capsys, folder
):
    engines = tmp_path / "engines"
    (engines / "phase-types-v9/crates/engine/src/types").mkdir(parents=True)
    (engines / "phase/crates/phase-parser/src/parser").mkdir(parents=True)
    note.write_text(searched(engines / folder))
    assert rule(note, "allowed") == 2
    assert f"{folder}: no crates/ there holds phase's parser" in capsys.readouterr().err
    assert methods.read(note).verdict == "pending"
    assert rule(note, "refused", "its search in phase read nothing") == 0
    # beside a copy that has the parser, a folder of card data may be named too
    note.write_text(searched(engines / folder, engines / "phase"))
    assert rule(note, "allowed") == 0
    assert "names no copy" not in capsys.readouterr().out


def test_a_note_that_names_no_copy_of_phase_is_told_so(note, capsys):
    assert rule(note, "allowed") == 0
    assert "names no copy of phase's source" in capsys.readouterr().out


# invariant: a ruling is written as it was; the example was a parser file's note
def test_a_state_that_cannot_be_written_leaves_the_note_unruled(note, monkeypatch):
    monkeypatch.setenv("MTG_SKILLS_GUARDS_DIR", str(note / "no-folder"))
    held = note.read_text()
    assert rule(note, "allowed") == 2
    assert note.read_text() == held


def test_the_template_is_a_note_once_its_file_is_named():
    said = methods.read(REPO / methods.FOLDER / "_template.md")
    assert (said.kind, said.verdict) == ("table", "pending")
    assert not methods.is_note(f"{methods.FOLDER}_template.md")
    assert not methods.is_note(f"{methods.FOLDER}README.md")
    assert methods.is_note(f"{methods.FOLDER}a-method.md")
    assert not methods.is_note("docs/dev/rules.md")


def test_the_template_names_no_copy_for_a_note_to_pass_by(note):
    """A note begun from it must name the folders its own search read."""
    note.write_text((REPO / "docs/dev/methods/_template.md").read_text())
    assert methods.copies_searched(note) == []


def test_a_copy_said_with_the_home_variable_is_not_read_as_home(
    note, tmp_path, monkeypatch
):
    """Reading it so would let through what is refused: the owner's to decide."""
    monkeypatch.setenv("HOME", str(tmp_path))
    (tmp_path / "engines/phase/crates/phase-parser/src/parser").mkdir(parents=True)
    note.write_text(searched(Path("$HOME/engines/phase")))
    assert not any(map(methods.holds_the_parser, methods.copies_searched(note)))
