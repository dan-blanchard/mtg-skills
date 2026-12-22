"""rulings-lookup's offline reading modes: --with-rules and --grep.

Real cards from the testkit; the rulings on them here are invented machinery."""

from __future__ import annotations

import json
import re
import textwrap
from unittest.mock import patch

import pytest
from click.testing import CliRunner

from mtg_utils.card_pool import CardPool
from mtg_utils.rules_lookup import parse_rules
from mtg_utils.rulings_lookup import (
    grep_rulings,
    keyword_rules,
    main,
    read_cards,
    render_cards,
    render_grep,
)
from mtg_utils.testkit import test_card

# An excerpt of the Comprehensive Rules in the layout the parser reads.
_RULES = textwrap.dedent(
    """\
    Magic: The Gathering Comprehensive Rules

    These rules are effective as of November 6, 2026

    Contents

    1. Game Concepts
    7. Additional Rules

    Glossary
    Credits

    1. Game Concepts

    303. Enchantments

    303.1. A player may cast an enchantment card during their main phase.

    7. Additional Rules

    702. Keyword Abilities

    702.5. Enchant

    702.5a Enchant is a static ability.

    702.9. Flying

    702.9a Flying is an evasion ability.

    702.9b A creature with flying can be blocked only by flying or reach.

    702.29. Cycling

    702.29a Cycling is an activated ability.

    Glossary

    Enchant
    A keyword ability. See rule 303, "Enchantments," and rule 702.5, "Enchant."

    Flying
    A keyword ability. See rule 702.9, "Flying."

    Plainscycling
    See Typecycling.

    Typecycling
    A variant of cycling. See rule 702.29, "Cycling."

    Vigilance
    A keyword ability that lets a creature attack without tapping.

    Credits
    """
)

_WITCH = "Accursed Witch // Infectious Curse"
_NAMES = ["Serra Angel", "Baneslayer Angel", "Lotus Cobra", _WITCH]
_GENERIC = "A generic reminder."


def _pool() -> CardPool:
    return CardPool.from_cards([test_card(n) for n in _NAMES])


def _oid(name: str) -> str:
    return test_card(name)["oracle_id"]


def _ruling(text: str, date: str = "2020-01-01") -> dict[str, str]:
    return {"date": date, "text": text}


def _index() -> dict:
    index = {
        _oid("Serra Angel"): (_ruling(_GENERIC), _ruling("Angel\nonly note.")),
        _oid("Lotus Cobra"): (_ruling("Cobra note."),),
    }
    # The generic text stands on ten cards in all.
    for i in range(9):
        index[f"made-up-{i}"] = (_ruling(_GENERIC),)
    return index


def _read(names, **kwargs) -> dict:
    return read_cards(
        names, pool=_pool(), index=_index(), parsed=parse_rules(_RULES), **kwargs
    )


class TestReadCards:
    def test_every_face_is_printed(self):
        report = render_cards(_read([_WITCH]))
        for face in test_card(_WITCH)["card_faces"]:
            assert face["oracle_text"].splitlines()[0] in report
            assert face["type_line"] in report

    def test_generic_rulings_go_last(self):
        card = _read(["Serra Angel"])["cards"][0]
        assert [r["comment"] for r in card["rulings"]] == [
            "Angel\nonly note.",
            _GENERIC,
        ]

    def test_max_rulings_cuts_the_generic_one_and_says_so(self):
        result = _read(["Serra Angel"], max_rulings=1)
        report = render_cards(result)
        assert "Rulings (1 of 2)" in report
        assert _GENERIC not in report

    def test_each_keyword_once_for_the_batch(self):
        report = render_cards(_read(["Serra Angel", "Baneslayer Angel"]))
        assert report.count("[702.9a]") == 1
        assert report.count("[702.9b]") == 1

    def test_known_keywords_are_left_out_and_handed_on(self):
        result = _read(["Serra Angel"], known=frozenset({"flying"}))
        assert [k["keyword"] for k in result["keywords"]] == ["Vigilance"]
        assert result["seen"] == ["flying", "vigilance"]

    def test_a_keyword_without_a_rule_prints_its_definition(self):
        report = render_cards(_read(["Serra Angel"]))
        assert "- Vigilance: A keyword ability that lets" in report

    def test_an_ability_word_has_no_rules_text(self):
        report = render_cards(_read(["Lotus Cobra"]))
        assert "- Landfall: no glossary entry" in report
        assert "CR 207.2c" in report

    def test_unknown_card(self):
        result = _read(["Made Up Card"])
        assert "Made Up Card: NOT FOUND" in render_cards(result)


class TestKeywordRules:
    def _numbers(self, word: str) -> list[str]:
        return [r["number"] for r in keyword_rules(parse_rules(_RULES), word)["rules"]]

    def test_the_keyword_rule_wins_over_an_earlier_reference(self):
        assert self._numbers("Enchant") == ["702.5a"]

    def test_a_see_term_reference_is_followed(self):
        assert self._numbers("Plainscycling") == ["702.29a"]

    def test_an_entry_without_a_rule_gives_its_definition(self):
        word = keyword_rules(parse_rules(_RULES), "Vigilance")
        assert word["rules"] == []
        assert "without tapping" in word["definition"]


class TestGrep:
    def _grep(self, pattern: str, names=None) -> dict:
        return grep_rulings(
            re.compile(pattern, re.IGNORECASE),
            pool=_pool(),
            index=_index(),
            names=names,
        )

    def test_counts_cards_and_rulings(self):
        found = self._grep("NOTE")
        assert (found["ruling_count"], found["card_count"]) == (2, 2)

    def test_names_narrow_and_unknown_names_are_reported(self):
        found = self._grep("note", names=["Lotus Cobra", "Made Up Card"])
        assert [h["name"] for h in found["hits"]] == ["Lotus Cobra"]
        assert found["not_found"] == ["Made Up Card"]

    def test_limit_and_one_line_a_hit(self):
        report = render_grep(self._grep("note"), 1)
        assert "  Lotus Cobra [2020-01-01] Cobra note." in report
        assert "Angel" not in report
        assert "1 more" in report
        assert "Angel only note." in render_grep(self._grep("only"), 5)


def _no_network():
    """Fail the test if a reading mode takes either path to Scryfall."""
    fail = AssertionError("a reading mode reached for Scryfall")
    return (
        patch("mtg_utils.rulings_lookup.lookup_single", side_effect=fail),
        patch("mtg_utils.rulings_lookup._new_client", side_effect=fail),
    )


class TestReadingCLI:
    @pytest.fixture
    def run(self, tmp_path):
        def _run(*args: str):
            lookup, client = _no_network()
            local = (_pool(), _index())
            with (
                lookup,
                client,
                patch("mtg_utils.rulings_lookup._local_data", return_value=local),
            ):
                out = str(tmp_path / "out.json")
                return CliRunner().invoke(main, [*args, "--output", out])

        return _run

    def test_with_rules_takes_several_cards(self, run, tmp_path):
        rules = tmp_path / "comprehensive-rules.txt"
        rules.write_text(_RULES, encoding="utf-8")
        result = run(
            "--with-rules",
            "--card",
            "Serra Angel",
            "--card",
            "Lotus Cobra",
            "--rules-file",
            str(rules),
        )
        assert result.exit_code == 0, result.output
        assert "Cobra note." in result.output
        assert "[702.9a]" in result.output
        data = json.loads((tmp_path / "out.json").read_text())
        assert [c["name"] for c in data["cards"]] == ["Serra Angel", "Lotus Cobra"]

    def test_grep_reads_a_names_file_of_lines(self, run, tmp_path):
        names = tmp_path / "names.txt"
        names.write_text("Lotus Cobra\n\n", encoding="utf-8")
        result = run("--grep", "note", "--names-file", str(names))
        assert result.exit_code == 0, result.output
        assert "1 ruling(s) on 1 card(s)" in result.output
        data = json.loads((tmp_path / "out.json").read_text())
        assert data["hits"][0]["name"] == "Lotus Cobra"

    @pytest.mark.parametrize(
        "args",
        [
            ["--grep", "x", "--card", "Serra Angel"],
            ["--grep", "("],
            ["--card", "Serra Angel", "--max-rulings", "1"],
            ["--card", "Serra Angel", "--names-file", __file__],
        ],
    )
    def test_mixed_up_flags_are_refused(self, run, args):
        result = run(*args)
        assert result.exit_code == 2, result.output


class TestWithoutABulk:
    @pytest.mark.parametrize(
        "args", [["--grep", "x"], ["--with-rules", "--card", "Serra Angel"]]
    )
    def test_no_bulk_says_so_and_never_fetches(self, args):
        lookup, client = _no_network()
        with (
            lookup,
            client,
            patch("mtg_utils.card_pool.default_bulk_path", return_value=None),
        ):
            result = CliRunner().invoke(main, args)
        assert result.exit_code == 1, result.output
        assert "download-mtgjson" in result.output

    def test_a_bulk_without_rulings_says_so(self, tmp_path):
        bulk = tmp_path / "bulk.json"
        bulk.write_text(json.dumps([test_card("Serra Angel")]), encoding="utf-8")
        lookup, client = _no_network()
        with lookup, client:
            result = CliRunner().invoke(main, ["--grep", "x", "--bulk-data", str(bulk)])
        assert result.exit_code == 1, result.output
        assert "carries no rulings" in result.output
