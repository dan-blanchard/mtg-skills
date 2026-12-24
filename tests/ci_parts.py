"""CI's tests in parts that run side by side, every test file in exactly one part.

``.github/workflows/ci.yml`` starts one machine a part, and each one calls::

    python3 tests/ci_parts.py <its number, from 0> <how many parts>

Suites and files are found, never listed, so a new one runs without a change here or
there. ``SLOW`` only keeps the parts equally long: a file it does not name still runs.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
#: about how many seconds a slow file takes on GitHub's machine when it runs alone
#: (2026-12-23: 101 is the mean of three runs there, the others were timed on a Mac, times
#: 1.545; not every slow file is here): the first file of a part pays for what the next ones
#: share, such as the trees of every snapshot card. Any other file counts as ``REST``, a
#: binary fraction: with 0.35 the sums are rounded, and two versions of Python can then
#: split the files differently
SLOW = {
    "mtg-utils/test_signals_index_live.py": 130,
    "mtg-utils/test_crosswalk.py": 128,
    "mtg-utils/test_signals_index_arms.py": 102,
    "deck-forge/test_signal_keys_real_cards.py": 101,
    "mtg-utils/test_boost_lines.py": 72,
    "deck-forge/test_roles.py": 71,
    "mtg-utils/test_proof_kit.py": 52,
    "mtg-utils/test_links_own_turns_2.py": 35,
    "mtg-utils/test_every_row_is_read.py": 30,
    "mtg-utils/test_links_legacy.py": 29,
    "mtg-utils/test_links_terms.py": 28,
    "mtg-utils/test_links_removal_keys.py": 27,
    "mtg-utils/test_links_removes_under_you.py": 27,
    "mtg-utils/test_links_edict_label.py": 26,
    "mtg-utils/test_links_terms_deciders.py": 26,
    "mtg-utils/test_links_removal_label.py": 25,
    "mtg-utils/test_links_wipe_keys.py": 24,
    "mtg-utils/test_links_choices.py": 22,
    "mtg-utils/test_links_pairs.py": 22,
    "mtg-utils/test_links_blink_keys.py": 21,
    "mtg-utils/test_links_blink_label.py": 21,
    "mtg-utils/test_tuner_fixing_search.py": 19,
    "mtg-utils/test_slice_kit_prereview.py": 18,
    "deck-forge/test_ranking.py": 16,
    "deck-forge/test_rate.py": 16,
    "mtg-utils/test_phase_bump.py": 12,
    "mtg-utils/test_links_class_guards.py": 10,
    "mtg-utils/test_slice_kit_repin_helper.py": 10,
}
REST = 0.375


def seconds(files: list[Path]) -> float:
    return sum(SLOW.get(f"{f.parent.name}/{f.name}", REST) for f in files)


def find(root: Path) -> dict[str, list[Path]]:
    """Each suite's test files, by both names pytest itself collects. A file that no
    skill's environment would run stops the build instead of being left out."""
    tests, suites = root / "tests", {}
    for f in sorted(tests.rglob("*.py")):
        if f.name.startswith("test_") or f.name.endswith("_test.py"):
            suites.setdefault(f.relative_to(tests).parts[0], []).append(f)
    for suite in suites:
        if not (root / suite / "pyproject.toml").is_file():
            raise SystemExit(f"tests/{suite}: no {suite}/pyproject.toml to run it with")
    return suites


def split(suites: dict[str, list[Path]], parts: int) -> list[dict[str, list[Path]]]:
    """Every file in exactly one part, the parts about equally long: a suite that fits
    into one part stays whole, a longer one is spread file by file."""
    share = seconds([f for files in suites.values() for f in files]) / parts
    units = []
    for suite, files in suites.items():
        whole = seconds(files) <= share
        units += [(suite, files)] if whole else [(suite, [f]) for f in files]
    out: list[dict[str, list[Path]]] = [{} for _ in range(parts)]
    load = [0.0] * parts
    for suite, files in sorted(units, key=lambda unit: -seconds(unit[1])):
        i = load.index(min(load))
        out[i].setdefault(suite, []).extend(files)
        load[i] += seconds(files)
    return out


def main(number: int, parts: int) -> int:
    part, failed = split(find(ROOT), parts)[number], []
    if not part:
        raise SystemExit(f"no test files for part {number} of {parts} under {ROOT}")
    for suite, files in part.items():
        print(f"== {suite}: {len(files)} test files", flush=True)
        paths = [str(Path("..") / f.relative_to(ROOT)) for f in sorted(files)]
        cmd = ["uv", "run", "pytest", "-v", *paths]
        if subprocess.run(cmd, cwd=ROOT / suite, check=False).returncode != 0:
            failed.append(suite)
    print(f"== FAILED: {', '.join(failed)}" if failed else "== all passed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(int(sys.argv[1]), int(sys.argv[2])))
