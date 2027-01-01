"""The per-card tree reads' write-back sidecar (``card_reads``): a process
attached to a bulk persists each read's value per card, and the next one serves it
without building the card's trees — real cards (ADR-0056)."""

import ast
from pathlib import Path

import pytest

from mtg_utils._analysis import card_reads, roles, signals, signals_index
from mtg_utils._analysis.lanes import card_advantage
from mtg_utils._analysis.write_back import MISSING
from mtg_utils._card_ir import trees
from mtg_utils.testkit import test_card, test_phase_records, test_signals


def _real(name: str) -> dict:
    test_signals(name)  # seed the concept-tree memo (CI-safe, no sidecar)
    return test_card(name)


def _reads(signet: dict, opal: dict, crawler: dict) -> tuple:
    return (
        roles._mana_effects(signet),
        roles._conditionally_gated(opal),
        card_reads.has_trees(signet),
        card_advantage.card_self_return_routes(crawler),
        signals._membership_free_signals(crawler),
    )


def test_the_card_read_sidecar_serves_what_a_process_wrote_back(monkeypatch, tmp_path):
    """Arcane Signet's mana, Mox Opal's metalcraft gate, Gravecrawler's return from
    the graveyard and its signals are written back at the first process's flush
    and served to the next as the live reads' values, with no tree read; another
    bulk (its identity is the key) serves nothing."""
    bulk = tmp_path / "AllPrintings.json"
    bulk.write_text("[]")
    signet, opal = _real("Arcane Signet"), _real("Mox Opal")
    crawler = _real("Gravecrawler")

    card_reads.CARD_READS.detach()
    assert card_reads.attach_card_read_sidecar(bulk)
    live = _reads(signet, opal, crawler)
    assert all(live)
    card_reads.CARD_READS.flush()
    assert (tmp_path / "AllPrintings.json.card-reads.pkl").is_file()

    card_reads.CARD_READS.detach()
    assert card_reads.attach_card_read_sidecar(bulk)

    def no_trees(*_a, **_k):
        raise AssertionError("served from the sidecar, never read off the trees")

    for module in (roles, card_reads, trees):
        monkeypatch.setattr(module, "trees_for", no_trees)
    monkeypatch.setattr(signals, "extract_signals", no_trees)
    assert _reads(signet, opal, crawler) == live

    bulk.write_text("[ ]")  # another bulk: another key
    assert card_reads.attach_card_read_sidecar(bulk)
    assert card_reads.CARD_READS.served("has_trees", signet["oracle_id"]) is MISSING


def test_a_card_with_no_phase_records_is_never_persisted(tmp_path):
    """A process without the card's phase records reads it empty: that answer is
    memoized for the process, never written back for one that has them."""
    bulk = tmp_path / "AllPrintings.json"
    bulk.write_text("[]")
    card_reads.CARD_READS.detach()
    assert card_reads.attach_card_read_sidecar(bulk)
    stranger = {"name": "Card Nobody Printed", "oracle_id": "no-such-oracle-id"}
    assert card_reads.has_trees(stranger) is False
    card_reads.CARD_READS.flush()
    card_reads.CARD_READS.detach()
    assert card_reads.attach_card_read_sidecar(bulk)
    assert card_reads.CARD_READS.served("has_trees", "no-such-oracle-id") is MISSING


def test_a_read_is_read_again_when_its_trees_are_replaced(monkeypatch):
    """A value is kept with the trees it was read from: replacing them (the
    testkit seeding real trees over a phase-less process's empty ones) re-reads."""
    calls = []

    @card_reads.card_read("test_tree_count")
    def tree_count(card: dict) -> int:
        calls.append(card["name"])
        return len(trees.trees_for(card))

    opal = _real("Mox Opal")
    oid = opal["oracle_id"]
    real = trees.memoized_trees(oid)
    assert real
    assert tree_count(opal) == len(real)
    assert tree_count(opal) == len(real)
    assert calls == ["Mox Opal"]
    monkeypatch.setitem(trees._TREES_MEMO, oid, ())
    assert tree_count(opal) == 0
    assert calls == ["Mox Opal", "Mox Opal"]


@pytest.mark.parametrize("name", ["Arcane Signet", "Mox Opal", "Gravecrawler"])
def test_a_card_read_is_the_live_read(name):
    """The memoized read answers what the undecorated read computes."""
    card = _real(name)
    assert roles._mana_effects(card) == roles._mana_effects.__wrapped__(card)
    assert card_reads.has_trees(card) == card_reads.has_trees.__wrapped__(card)


# invariant: asked as phase v0.155.0 says it, and the base has that pin
@pytest.mark.parametrize("bulk_first", [True, False])
def test_a_bulk_face_cards_reads_never_depend_on_their_order(bulk_first, monkeypatch):
    """Claim // Fame with no record of its Fame half (every such half has one since
    phase v0.155.0, so the test leaves it out): its trees read with the
    bulk faces hold a text-only Fame tree the plain ones don't. Each read has its
    own memo, so either answers the same whichever a process runs first, and a
    per-card read of the card is memoized like any other's."""
    claim = _real("Claim // Fame")
    oid = claim["oracle_id"]
    # A process that has read neither: both reads build off the card's records.
    half = tuple(r for r in test_phase_records("Claim // Fame") if r["name"] != "Fame")
    records = {oid: half}
    monkeypatch.setattr(trees, "_phase_record_index", lambda: records)
    for memo in ("_RECORDS_MEMO", "_BULK_FACES_MEMO", "_FACE_NAMES"):
        monkeypatch.setattr(trees, memo, {})
    assert trees.reads_bulk_faces(claim)
    monkeypatch.delitem(trees._TREES_MEMO, oid)
    monkeypatch.delitem(trees._BULK_TREES_MEMO, oid, raising=False)
    reads = (
        (lambda: trees.trees_for(claim, bulk=claim), lambda: trees.trees_for(claim))
        if bulk_first
        else (
            lambda: trees.trees_for(claim),
            lambda: trees.trees_for(claim, bulk=claim),
        )
    )
    first, second = (read() for read in reads)
    with_faces, plain = (first, second) if bulk_first else (second, first)
    assert [t.name for t in with_faces] == [*(t.name for t in plain), "Fame"]

    calls = []

    @card_reads.card_read("test_bulk_face_reads")
    def fame_read(card: dict) -> int:
        calls.append(card["name"])
        return len(trees.trees_for(card, bulk=card))

    assert fame_read(claim) == fame_read(claim) == len(with_faces)
    assert calls == ["Claim // Fame"]
    # Reseeded records drop the bulk-face trees the value was read from: read again.
    trees.seed_records(oid, records[oid])
    assert fame_read(claim) == len(with_faces)
    assert calls == ["Claim // Fame", "Claim // Fame"]


@pytest.mark.parametrize(
    ("name", "repeatedly"),
    [
        ("Bitterblossom", True),  # a Faerie each upkeep
        ("Loyal Apprentice", True),  # a Thopter each combat
        ("Dreadhorde Invasion", True),  # amass each upkeep: a keyword action
        ("Raise the Alarm", False),  # two Soldiers once
        ("Marionette Apprentice", False),  # fabricate, as it enters
        ("Chasm Skulker", False),  # Squids as it dies
        ("Idol of Oblivion", False),  # an Eldrazi for its sacrifice
        ("Doubling Season", False),  # makes no token of its own
    ],
)
def test_makes_tokens_repeatedly(name, repeatedly):
    assert card_reads.makes_tokens_repeatedly(test_card(name)) is repeatedly


@pytest.mark.parametrize(
    ("name", "repeatable"),
    [
        ("Exploration", True),
        ("Azusa, Lost but Seeking", True),
        ("Oracle of Mul Daya", True),
        ("Explore", False),  # this turn only
        ("Escape to the Wilds", False),
        ("Burgeoning", False),  # a land put onto the battlefield, not a play
    ],
)
def test_plays_extra_lands(name, repeatable):
    assert card_reads.plays_extra_lands(test_card(name)) is repeatable


def _persists(decorator: ast.expr) -> bool:
    """``@card_read(...)`` naming no sidecar of its own, so ``CARD_READS``."""
    return (
        isinstance(decorator, ast.Call)
        and getattr(decorator.func, "id", "") == "card_read"
        and not any(k.arg == "sidecar" for k in decorator.keywords)
    )


def test_the_key_sees_every_module_with_a_persisted_read():
    """A module the key does not hash would go on being served its old values
    after an edit."""
    package = Path(card_reads.__file__).parents[1]
    defining = {
        path.resolve()
        for path in package.rglob("*.py")
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8")))
        if isinstance(node, ast.FunctionDef)
        and any(map(_persists, node.decorator_list))
    }
    seen = signals_index.signal_source_files(*card_reads._READERS)
    assert Path(card_reads.__file__).resolve() in defining
    assert defining <= {p.resolve() for p in seen}
