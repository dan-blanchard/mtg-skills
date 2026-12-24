"""CI's parts (``tests/ci_parts.py``): no test file is left out, no failure is lost."""

from types import SimpleNamespace

import ci_parts
import pytest


@pytest.mark.parametrize("parts", [1, 2, 4, 50])
def test_every_test_file_is_in_exactly_one_part(parts):
    split = ci_parts.split(ci_parts.find(ci_parts.ROOT), parts)
    assert len(split) == parts
    tests = ci_parts.ROOT / "tests"
    held = [
        (suite, f) for part in split for suite, files in part.items() for f in files
    ]
    assert all(f.is_relative_to(tests / suite) for suite, f in held)
    there = {*tests.rglob("test_*.py"), *tests.rglob("*_test.py")}
    assert sorted(f for _, f in held) == sorted(there)


def test_a_test_file_no_environment_would_run_stops_the_build(tmp_path):
    folder = tmp_path / "tests" / "new-skill"
    folder.mkdir(parents=True)
    (folder / "test_it.py").touch()
    with pytest.raises(SystemExit, match="new-skill"):
        ci_parts.find(tmp_path)


@pytest.mark.parametrize("failing", ["cube-wizard", "twohg-guide", None])
def test_one_failing_suite_fails_its_part_and_the_others_still_run(
    monkeypatch, failing
):
    ran = []

    def run(cmd, cwd, check):
        assert cmd[:4] == ["uv", "run", "pytest", "-v"]
        assert not check
        ran.extend((cwd / path).resolve() for path in cmd[4:])
        return SimpleNamespace(returncode=int(cwd.name == failing))

    monkeypatch.setattr(ci_parts.subprocess, "run", run)
    suites = ci_parts.find(ci_parts.ROOT)
    assert ci_parts.main(0, 1) == (1 if failing else 0)
    assert sorted(ran) == sorted(f for files in suites.values() for f in files)
