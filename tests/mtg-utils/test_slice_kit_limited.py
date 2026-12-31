"""The census's pool: its digest in the cached table's name, and limited's own cards."""

from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
import types
from pathlib import Path

import pytest

from mtg_utils._slice_kit import census, isolation, pool, roots, values
from mtg_utils._slice_kit.roots import KitError

KIT = Path(values.__file__).parent


def probe_module():
    spec = importlib.util.spec_from_file_location(
        "values_probe_under_test", KIT / "probes" / "values_probe.py"
    )
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


def test_another_pool_is_another_table(tmp_path):
    a = pool.digest({"A": 0.5}, None)
    assert pool.digest({"A": 0.5}, None) == a
    others = [
        pool.digest({"A": 0.6}, None),
        pool.digest({"B": 0.5}, None),
        pool.digest({"A": 0.5}, {"C": 1.0}),
    ]
    assert len({a, *others}) == 4
    assert values.cached_path(tmp_path, "t", "played", a, "d") != values.cached_path(
        tmp_path, "t", "played", others[0], "d"
    )


def test_renewed_card_data_is_another_table(tmp_path, monkeypatch):
    """A table made before the card data was renewed is not today's: its name holds the
    stamp of the data in the work root's private cache, which the probe reads."""
    home, root = tmp_path / "home", tmp_path / "root"
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.delenv("MTG_SKILLS_CACHE_DIR", raising=False)
    file = home / ".cache" / "mtg-skills" / "mtgjson" / "AllPrintings.json"
    file.parent.mkdir(parents=True)
    file.write_text("{}")
    first = isolation.card_data(root)
    assert isolation.card_data(root) == first
    (root / "cache" / "mtgjson" / "AllPrintings.json").unlink()
    file.unlink()
    file.write_text('{"data": 1}')
    renewed = isolation.card_data(root)
    assert values.cached_path(root, "t", "all", "p", first) != values.cached_path(
        root, "t", "all", "p", renewed
    )


def test_card_data_a_download_replaced_is_said(tmp_path, monkeypatch):
    """A download puts a new file in place of the one the work root is linked to: the
    kit goes on with the old data, and says so."""
    home, root, said = tmp_path / "home", tmp_path / "root", []
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.delenv("MTG_SKILLS_CACHE_DIR", raising=False)
    file = home / ".cache" / "mtg-skills" / "mtgjson" / "AllPrintings.json"
    file.parent.mkdir(parents=True)
    file.write_text("{}")
    first = isolation.card_data(root, said.append)
    assert said == []
    new = file.with_name("new.json")
    new.write_text('{"data": 1}')
    new.replace(file)
    assert isolation.card_data(root, said.append) == first
    assert len(said) == 1
    assert "OLD CARD DATA" in said[0]
    assert "mtgjson/AllPrintings.json" in said[0]


def test_the_limited_pool_is_read_and_refused(tmp_path, monkeypatch):
    monkeypatch.delenv(roots.LIMITED_ENV, raising=False)
    assert roots.limited_pool() is None
    f = tmp_path / "limited.jsonl"
    f.write_text('{"name": "Fictional Card", "play_weight": 1.5, "is_land": true}\n')
    monkeypatch.setenv(roots.LIMITED_ENV, str(f))
    assert roots.limited_pool() == f
    assert pool.limited_weights(f) == {"Fictional Card": 1.5}
    with pytest.raises(KitError, match="not a file"):
        roots.limited_pool(tmp_path / "none.jsonl")
    f.write_text("{}\n")
    with pytest.raises(KitError, match="cannot read"):
        pool.limited_weights(f)


def test_limiteds_own_cards_are_those_under_neither_name():
    probe = probe_module()
    played = {"Aa // Bb": 0.5, "Cc": 0.2, "Dd": 0.1}
    limited = {"Aa": 1.0, "Cc // Ee": 2.0, "Ff // Gg": 3.0, "Dd": 4.0}
    names, lim = probe.pools(played, limited)
    assert names == ["Aa // Bb", "Cc", "Dd", "Ff // Gg"]
    assert [lim(n) for n in names] == [1.0, 2.0, 4.0, 3.0]


def make_table(tmp_path, monkeypatch, value: float, limited: dict | None) -> Path:
    """The kit's probe and pack on a made-up card pool: the parquet."""
    probe = probe_module()
    cards = {n: {"name": n, "oracle_id": n} for n in ("Fictional Ace", "Fictional Own")}
    monkeypatch.setattr(
        probe,
        "CardPool",
        types.SimpleNamespace(load=lambda _p: types.SimpleNamespace(by_name=cards)),
    )
    monkeypatch.setattr(probe, "BOARDS", {"limited": None})
    figure = types.SimpleNamespace(
        part="yours", unit="cards", value=value, status="stated", words=()
    )
    family = types.SimpleNamespace(family="fictional family", figures=[figure], left=[])
    monkeypatch.setattr(
        probe.vr,
        "card_readout",
        lambda _rec, _board: types.SimpleNamespace(
            errors=[], families=[family], not_read=[]
        ),
    )
    d = tmp_path / f"v{value}-{limited is not None}"
    d.mkdir()
    (d / "w.json").write_text(json.dumps({"Fictional Ace": 0.5}))
    argv = ["p", "--out", str(d / "t.parquet"), "--weights", str(d / "w.json")]
    if limited is not None:
        (d / "l.json").write_text(json.dumps(limited))
        argv += ["--limited", str(d / "l.json")]
    monkeypatch.setattr(sys, "argv", argv)
    probe.main()
    pack = KIT / "duck" / "values_pack.py"
    subprocess.run(
        [sys.executable, str(pack), str(d / "t.tsv.gz"), str(d / "t.parquet")],
        check=True,
    )
    return d / "t.parquet"


@pytest.mark.skipif(
    importlib.util.find_spec("duckdb") is None,
    reason="duckdb is not this package's dependency; run with `uv run --with duckdb`",
)
def test_limiteds_cards_are_in_the_table_and_the_census_prints_their_weight(
    tmp_path, monkeypatch, capfd
):
    import duckdb

    limited = {"Fictional Own": 2.5, "Fictional Ace": 0.75}
    a = make_table(tmp_path, monkeypatch, 1.0, limited)
    b = make_table(tmp_path, monkeypatch, 2.0, limited)
    got = duckdb.execute(
        f"SELECT name, play_weight, limited_weight FROM read_parquet('{a}') ORDER BY 1"
    ).fetchall()
    assert got == [("Fictional Ace", 0.5, 0.75), ("Fictional Own", 0.0, 2.5)]
    plain = make_table(tmp_path, monkeypatch, 1.0, None)
    cols = duckdb.execute(f"DESCRIBE SELECT * FROM read_parquet('{plain}')").fetchall()
    assert "limited_weight" not in [c[0] for c in cols]
    capfd.readouterr()
    _rc, text = census.values_census(a, b, family="fictional", capture=True)
    assert "limited_weight" in text
    assert "limited_w" in text
    assert "3.25" in text  # both cards' limited weight, each once
    _rc, text = census.values_census(plain, plain, capture=True)
    assert "limited_w" not in text


def test_a_build_names_its_table_by_the_pools_and_hands_limited_to_the_probe(
    tmp_path, monkeypatch
):
    asked: list[list[str]] = []

    def probe(_root, _repo, _src, _name, args, **_kw):
        asked.append(args)
        out = Path(args[args.index("--out") + 1])
        out.with_suffix(".tsv.gz").write_bytes(b"")
        return types.SimpleNamespace(stdout="", stderr="")

    def pack(_script, args, **_kw):
        Path(args[1]).write_bytes(b"x")
        return types.SimpleNamespace(returncode=0)

    monkeypatch.setattr(isolation, "run_probe", probe)
    monkeypatch.setattr(values.duckrun, "run", pack)
    monkeypatch.setattr(values.gitutil, "is_worktree", lambda _s: False)
    monkeypatch.setattr(values.gitutil, "src_tree_hash", lambda _r, _s: "tree")
    played = tmp_path / "pool.csv"
    played.write_text("name,play_weight\nFictional Ace,0.5\n")
    own = tmp_path / "limited.jsonl"
    own.write_text('{"name": "Fictional Own", "play_weight": 2.5}\n')
    root = tmp_path / "root"
    without = values.build(root, tmp_path, "c", pool_file=played, say=str)
    with_own = values.build(
        root, tmp_path, "c", pool_file=played, limited_file=own, say=str
    )
    assert without != with_own
    assert "--limited" not in asked[0]
    assert "--limited" in asked[1]
