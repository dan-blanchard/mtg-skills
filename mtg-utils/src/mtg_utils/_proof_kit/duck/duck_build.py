# /// script
# dependencies = ["duckdb==2.0.1", "polars==2.2.0", "pyarrow==26.0.1"]
# ///
"""duck_build.py <dump dir> [--out PATH] [--force] | --check <dump dir> [--out PATH]

One kit dump folder (``dump.sh``: pool.json, facts.jsonl.gz, lanes.json, scan.txt/.json,
needs.json.gz, needs-brawl.json.gz and the stamps) as DuckDB tables, so a question about a
dump is a query. Reads ONLY the dump's own files: no repo import, no card pool, no cache.
See README-duck.md (what ONE ROW of each table is, the worked queries, the traps).

Writes ``<dump dir>/dump.duckdb`` (or ``--out``), built in a temporary file beside it and
renamed into place only when complete, so a reader never sees half a database. An existing
database whose ``files`` table matches the dump's files byte for byte (sha256) is kept
unless ``--force``. ``--check`` only says whether the database matches the dump's files.

Nothing is dropped silently. Every value of the dump files lands in a table; a link field
whose values cannot all be typed is kept as JSON (``link_fields.kind``); a shape this
script does not know makes it STOP with a message, never guess. ``duck_proof.py`` rebuilds
every dump file from the tables alone and compares bytes.

Where each file's shape comes from (read the writer, not this script, for a field's
meaning): pool.json ``poolall.py``; facts.jsonl.gz ``facts.py`` (``norm``: every scalar of a
link is its Python ``repr``; a list or tuple a list; a dataclass or named tuple a dict;
a set a sorted list of element reprs); lanes.json ``lanesall.py``; needs*.json.gz
``needs.py`` (+ ``needs_merge.py``); scan.* ``tablescan.py``.
"""

from __future__ import annotations

import ast
import gzip
import hashlib
import json
import os
import shutil
import sys
import time

import duckdb
import pyarrow as pa

STAMPS = ("SRCHASH", "KITHASH", "DATA", "DONE", "QUICK", "COMMIT")
DUMP_FILES = (
    "pool.json",
    "facts.jsonl.gz",
    "lanes.json",
    "scan.txt",
    "scan.json",
    "needs.json.gz",
    "needs-brawl.json.gz",
    "linkvals.jsonl.gz",
    "poolx.json",
    "values.jsonl.gz",
    "MADE",
) + STAMPS
NEED_FILES = {"commander": "needs.json.gz", "historic_brawl": "needs-brawl.json.gz"}
BOARDS = ("limited", "brawl", "commander")
CELLS_NUM = ("theirs", "yours", "mana", "bodies", "gained")
CELLS_BOOL = ("removal_row", "wipe_row")
# kit v2, tier a (poolall.py, every dump): the removal floor's events on every board and the
# card's basics; tier b (poolx.py, full dumps only): the removal number as the need reads
# call it, loaded into ``cells`` beside the rest. A dump made before v2 has none of them.
CELLS_NUM_V2 = ("events",)
CELLS_POOLX = (
    "any",
    "theirs_dies",
    "yours_dies",
    "any_dies",
    "theirs_blinks",
    "yours_blinks",
    "any_blinks",
)
POOL_ROW_KEYS = {"limited", "brawl", "commander", "facts", "legal"}
POOL_ROW_KEYS_V2 = POOL_ROW_KEYS | {"card"}
CARD_BASICS = (
    ("type_line", str),
    ("mana_value", float),
    ("legal_in", list),
    ("restricted_in", list),
)
# kit v2 (linkvals.py): the cells of each family's link values, and the row keys
LV_CELLS = {
    "removal": ("value", "once", "again", "per_use", "uses"),
    "draw": ("gained", "taken", "filtered", "worth", "uses"),
    "mana": ("value", "once", "again"),
    "body": ("value", "chance"),
}
LV_ALL_CELLS = (
    "value",
    "once",
    "again",
    "per_use",
    "uses",
    "gained",
    "taken",
    "filtered",
    "worth",
    "chance",
)
LV_ROW_KEYS = {
    "removal": {"idx", "key", "aligned", "boards"},
    "draw": {"idx", "key", "boards"},
    "mana": {"idx", "key", "boards"},
    "body": {"idx", "boards"},
}
POOL_FACT_KEYS = ("removal", "mana", "draw")
FACT_ROW_KEYS = {
    "name",
    "legal",
    "leave",
    "death",
    "draw",
    "mana",
    "body",
    "waits",
    "labels",
}
FAMILIES = ("leave", "death", "draw", "mana", "body")
# the registry's families (``workers/facts.py``): a dump made before them has no such key
OPTIONAL_FACT_FAMILIES = ("boost", "protection")
VALUES_ROW_KEYS = {"name", "rows", "errors"}
LEAVE_LABELS = ("removes", "sweeps", "makes_you_sacrifice")
CARD_LABELS = ("is_removal", "is_sweep", "is_sacrifice_outlet")
LANE_KEYS = {"signals", "cc", "tuner"}
CC_COLS = (  # lanesall.py: the cc list, in order
    ("own_land_colors", list),
    ("mana_source", str),
    ("color_sources", list),
    ("is_land", bool),
    ("is_creature", bool),
    ("land_fetch_profile", str),
)
TUNER_COLS = (("makes_tokens_repeatedly", bool), ("limited_closer_reason", str))
NEED_ATTRS = ("predicate", "weak", "strength", "breadth", "impact")


class Stop(Exception):
    """A shape this script does not know: stop, never guess."""


def stop(msg):
    raise Stop(msg)


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def file_rows(d):
    rows = []
    for f in DUMP_FILES:
        p = os.path.join(d, f)
        if os.path.exists(p):
            st = os.stat(p)
            rows.append(
                {
                    "file": f,
                    "bytes": st.st_size,
                    "sha256": sha256(p),
                    "mtime": time.strftime(
                        "%Y-%m-%dT%H:%M:%S", time.localtime(st.st_mtime)
                    ),
                }
            )
    return rows


# ------------------------------------------------------------------ the link-field ladder
class Raw(str):
    """A dump string that is not the repr of a Python scalar (kept as the dump wrote it)."""


def decode(v):
    """The dump form (facts.py ``norm``) back to Python values: a scalar's repr is parsed
    (only if re-repr gives the same text), lists and dicts element by element."""
    if isinstance(v, str):
        try:
            x = ast.literal_eval(v)
        except Exception:  # noqa: BLE001
            return Raw(v)
        if type(x) in (bool, int, float, str, type(None)) and repr(x) == v:
            return x
        return Raw(v)
    if isinstance(v, list):
        return [decode(e) for e in v]
    if isinstance(v, dict):
        return {k: decode(e) for k, e in v.items()}
    stop(
        f"facts: a link value of JSON type {type(v).__name__} ({v!r:.80}): norm() writes only strings, lists and dicts"
    )


def encode(x):
    """decode()'s inverse: Python values back to the dump form."""
    if isinstance(x, Raw):
        return str(x)
    if isinstance(x, list):
        return [encode(e) for e in x]
    if isinstance(x, dict):
        return {k: encode(e) for k, e in x.items()}
    return repr(x)


def has_raw(x):
    if isinstance(x, Raw):
        return True
    if isinstance(x, list):
        return any(has_raw(e) for e in x)
    if isinstance(x, dict):
        return any(has_raw(e) for e in x.values())
    return False


SCALAR_SQL = {
    bool: ("bool", "BOOLEAN"),
    int: ("int", "BIGINT"),
    float: ("float", "DOUBLE"),
    str: ("str", "VARCHAR"),
}


def classify(values):
    """values: every decoded value of one field (None included). Returns (kind, sql type).
    Kinds: bool / int / float / str (a scalar column, NULL = the dump's None); num (ints and
    floats mixed: a DOUBLE plus <col>_is_int); list:<scalar> (a list column); json (the
    decoded value as JSON: dicts, nested or mixed lists, mixed scalars); raw (a value that is
    not a Python literal: the dump's own JSON text, kept verbatim)."""
    if any(has_raw(v) for v in values):
        return "raw", "JSON"
    tops = {type(v) for v in values if v is not None}
    if not tops:
        return "str", "VARCHAR"
    if tops <= set(SCALAR_SQL) and len(tops) == 1:
        return SCALAR_SQL[next(iter(tops))]
    if tops == {int, float}:
        return "num", "DOUBLE"
    if tops == {list}:
        els = {type(e) for v in values if v is not None for e in v}
        if not els:
            return "list:str", "VARCHAR[]"
        if len(els) == 1 and next(iter(els)) in SCALAR_SQL:
            k, s = SCALAR_SQL[next(iter(els))]
            return f"list:{k}", f"{s}[]"
    return "json", "JSON"


def column_value(kind, x):
    """A decoded value as stored in a column of that kind (the second item: <col>_is_int)."""
    if kind == "raw":
        return json.dumps(encode(x)), None
    if kind == "json":
        return (None if x is None else json.dumps(x)), None
    if kind == "num":
        return (None if x is None else float(x)), (
            None if x is None else type(x) is int
        )
    return x, None


def typed_table(
    con, table, key_cols, key_types, records, field_table_rows, group_at=None
):
    """records: list of (key values tuple, decoded record dict). Each field gets a column typed
    by the ladder (``classify``). Where a field's kind differs between groups (``group_at``:
    the key position of the family, or of a wait's kind), each kind gets its own column: the
    kind with the most rows keeps the field's name, the others are ``<field>__<kind>``
    (links: ``narrowed`` is a list on leave / death links and a boolean on draw links, so
    ``narrowed`` and ``narrowed__bool``). A group whose values are all None reads the main
    column. ``absent`` lists the fields of the table a record does not have. Every column is
    described in ``link_fields`` (its field, kind, SQL type and the groups it holds)."""
    fields = sorted({f for _, rec in records for f in rec})
    grp = (lambda keys: keys[group_at]) if group_at is not None else (lambda keys: "")
    by_group = {}
    for keys, rec in records:
        g = grp(keys)
        for f, v in rec.items():
            by_group.setdefault((f, g), []).append(v)
    plan = {}  # field -> {group: (col, kind, sql)}
    columns = []  # (col, field, kind, sql, groups)
    taken = set(key_cols) | {"absent"}
    for f in fields:
        groups = sorted(g for (ff, g) in by_group if ff == f)
        gk = {g: classify(by_group[(f, g)]) for g in groups}
        nonnull = {g: sum(v is not None for v in by_group[(f, g)]) for g in groups}
        kinds = {}
        for g in groups:
            if nonnull[g]:
                kinds.setdefault(gk[g], []).append(g)
        if (
            len(kinds) > 1
        ):  # one ladder over the union first: if it types everything, one column
            union = classify([v for g in groups for v in by_group[(f, g)]])
            if union[0] not in ("json", "raw"):
                kinds = {union: [g for g in groups if nonnull[g]]}
        if not kinds:
            kinds = {classify([]): []}
        order = sorted(
            kinds, key=lambda k: -sum(len(by_group[(f, g)]) for g in kinds[k])
        )
        plan[f] = {}
        for i, k in enumerate(order):
            col = f if i == 0 else f"{f}__{k[0].replace(':', '_')}"
            if col in taken or col.endswith("_is_int"):
                col = f"f_{col}"
            taken.add(col)
            gs = list(kinds[k]) + (
                [g for g in groups if not nonnull[g]] if i == 0 else []
            )
            for g in gs:
                plan[f][g] = (col, k[0], k[1])
            columns.append((col, f, k[0], k[1], sorted(gs)))
    cols = {c: [] for c in key_cols}
    cols["absent"] = []
    for col, f, kind, sql, gs in columns:
        cols[col] = []
        if kind == "num":
            cols[col + "_is_int"] = []
    for keys, rec in records:
        g = grp(keys)
        for c, v in zip(key_cols, keys):
            cols[c].append(v)
        cols["absent"].append([f for f in fields if f not in rec])
        here = {}
        for f, v in rec.items():
            col, kind, _ = plan[f][g]
            here[col] = column_value(kind, v)
        for col, f, kind, sql, gs in columns:
            v, is_int = here.get(col, (None, None))
            cols[col].append(v)
            if kind == "num":
                cols[col + "_is_int"].append(is_int)
    pa_types = {
        "BOOLEAN": pa.bool_(),
        "BIGINT": pa.int64(),
        "DOUBLE": pa.float64(),
        "VARCHAR": pa.string(),
        "JSON": pa.string(),
        "INTEGER": pa.int32(),
    }
    schema = [pa.field(c, pa_types[t]) for c, t in zip(key_cols, key_types)]
    schema.append(pa.field("absent", pa.list_(pa.string())))
    select = [f'"{c}"' for c in (*key_cols, "absent")]
    for col, f, kind, sql, gs in columns:
        if sql.endswith("[]"):
            schema.append(pa.field(col, pa.list_(pa_types[sql[:-2]])))
        else:
            schema.append(pa.field(col, pa_types[sql]))
        select.append(f'"{col}"::JSON AS "{col}"' if sql == "JSON" else f'"{col}"')
        if kind == "num":
            schema.append(pa.field(col + "_is_int", pa.bool_()))
            select.append(f'"{col}_is_int"')
        vals = [v for g in gs for v in by_group.get((f, g), [])]
        field_table_rows.append(
            {
                "tbl": table,
                "field": f,
                "col": col,
                "kind": kind,
                "sql_type": sql,
                "groups": gs,
                "n_present": len(vals),
                "n_none": sum(v is None for v in vals),
            }
        )
    t = pa.table(cols, schema=pa.schema(schema))
    con.register("_t", t)
    con.execute(f"CREATE TABLE {table} AS SELECT {', '.join(select)} FROM _t")
    con.unregister("_t")


def create(con, table, rows, schema, json_cols=(), append=False):
    """rows: a list of dicts, or a dict of column lists. append: INSERT into an existing table."""
    if isinstance(
        rows, dict
    ):  # a column of repeated strings goes in dictionary-encoded (no copy per row)
        arrs = []
        for f in schema:
            col = rows[f.name]
            if f.type == pa.string():
                index, codes = {}, []
                for x in col:
                    codes.append(None if x is None else index.setdefault(x, len(index)))
                arrs.append(
                    pa.DictionaryArray.from_arrays(
                        pa.array(codes, pa.int32()), pa.array(list(index), pa.string())
                    )
                )
            else:
                arrs.append(pa.array(col, f.type))
        t = pa.table(arrs, names=[f.name for f in schema])
    elif rows:
        t = pa.Table.from_pylist(rows, schema=pa.schema(schema))
    else:
        t = pa.table(
            {f.name: pa.array([], f.type) for f in schema}, schema=pa.schema(schema)
        )
    con.register("_t", t)
    sel = ", ".join(
        f'"{f.name}"::JSON AS "{f.name}"'
        if f.name in json_cols
        else (
            f'"{f.name}"::VARCHAR AS "{f.name}"'
            if f.type == pa.string()
            else f'"{f.name}"'
        )
        for f in schema
    )
    if append:
        con.execute(f"INSERT INTO {table} SELECT {sel} FROM _t")
    else:
        con.execute(f"CREATE TABLE {table} AS SELECT {sel} FROM _t")
    con.unregister("_t")
    del t


def say(*a):
    print("[duck_build]", *a, f"{time.time() - T0:.1f}s", flush=True)


# ------------------------------------------------------------------ the build
def build(d, out):
    con = duckdb.connect(out)
    con.execute(
        f"SET memory_limit='2GB'; SET threads=4; SET preserve_insertion_order=false; "
        f"SET temp_directory='{out}.spill'; SET max_temp_directory_size='4GB'"
    )
    meta, errors = [], []

    # stamps and files
    for s in STAMPS:
        p = os.path.join(d, s)
        if os.path.exists(p):
            raw = open(p).read()
            meta.append({"name": s, "value": raw.strip(), "raw": raw})
    files = file_rows(d)
    create(
        con,
        "files",
        files,
        [
            pa.field("file", pa.string()),
            pa.field("bytes", pa.int64()),
            pa.field("sha256", pa.string()),
            pa.field("mtime", pa.string()),
        ],
    )

    # pool.json -> cells, cards (part)
    cards = {}
    if not os.path.exists(f"{d}/pool.json"):
        stop("no pool.json: not a dump folder")
    pool = json.load(open(f"{d}/pool.json"))
    cells = []
    # kit v2: every card carries the v2 keys, or none does (a dump made before v2)
    version = 2 if pool and "card" in next(iter(pool.values())) else 1
    row_keys, nums = (
        (POOL_ROW_KEYS_V2, CELLS_NUM + CELLS_NUM_V2)
        if version == 2
        else (POOL_ROW_KEYS, CELLS_NUM)
    )
    meta.append({"name": "pool.version", "value": str(version), "raw": None})
    for n, row in pool.items():
        if set(row) != row_keys:
            stop(
                f"pool.json: {n} holds keys {sorted(row)}, expected {sorted(row_keys)} (kit version {version})"
            )
        for b in BOARDS:
            if set(row[b]) != set(nums) | set(CELLS_BOOL):
                stop(f"pool.json: {n} {b} holds {sorted(row[b])}")
            for c in nums:
                v = row[b][c]
                if type(v) is not float:
                    stop(
                        f"pool.json: {n} {b} {c} is {type(v).__name__} {v!r} (only floats are expected)"
                    )
                cells.append(
                    {"name": n, "board": b, "cell": c, "value": v, "answer": None}
                )
            for c in CELLS_BOOL:
                v = row[b][c]
                if type(v) is not bool:
                    stop(f"pool.json: {n} {b} {c} is {type(v).__name__}")
                cells.append(
                    {"name": n, "board": b, "cell": c, "value": None, "answer": v}
                )
        if type(row["legal"]) is not bool or set(row["facts"]) != set(POOL_FACT_KEYS):
            stop(f"pool.json: {n} legal / facts shape")
        rf = {}
        for k in POOL_FACT_KEYS:
            if not all(type(x) is str for x in row["facts"][k]):
                stop(f"pool.json: {n} facts.{k} holds a non-string")
            rf[f"{k}_facts"] = row["facts"][k]
        basics = {}
        if version == 2:
            cb = row["card"]
            if set(cb) != {k for k, _ in CARD_BASICS}:
                stop(f"pool.json: {n} card holds {sorted(cb)}")
            for k, t in CARD_BASICS:
                v = cb[k]
                if not (v is None or type(v) is t) or (
                    t is list and not all(type(x) is str for x in v)
                ):
                    stop(f"pool.json: {n} card.{k} is {type(v).__name__} {v!r:.60}")
                basics[k] = v
        cards[n] = {"name": n, "in_pool": True, "legal": row["legal"], **rf, **basics}
    if os.path.exists(f"{d}/poolx.json"):  # kit v2, tier b
        px = json.load(open(f"{d}/poolx.json"))
        if set(px) != set(pool):
            stop(
                f"poolx.json: its cards differ from pool.json's by {len(set(px) ^ set(pool))}"
            )
        for n, row in px.items():
            if set(row) != set(BOARDS) or any(
                set(row[b]) != set(CELLS_POOLX) for b in BOARDS
            ):
                stop(f"poolx.json: {n} holds {sorted(row)}")
            for b in BOARDS:
                for c in CELLS_POOLX:
                    if type(row[b][c]) is not float:
                        stop(f"poolx.json: {n} {b} {c} is {type(row[b][c]).__name__}")
                    cells.append(
                        {
                            "name": n,
                            "board": b,
                            "cell": c,
                            "value": row[b][c],
                            "answer": None,
                        }
                    )
        nums = nums + CELLS_POOLX
        meta.append({"name": "poolx", "value": "dumped", "raw": None})
        del px
    else:
        meta.append({"name": "poolx", "value": "not dumped", "raw": None})
    create(
        con,
        "cells",
        cells,
        [
            pa.field("name", pa.string()),
            pa.field("board", pa.string()),
            pa.field("cell", pa.string()),
            pa.field("value", pa.float64()),
            pa.field("answer", pa.bool_()),
        ],
    )
    meta.append({"name": "pool.cards", "value": str(len(pool)), "raw": None})
    del pool, cells
    say("cells")

    # facts.jsonl.gz -> links, waits, labels, labels_outlet_links, labels_payoff_waits
    link_recs, wait_recs, out_recs, pay_recs, label_rows = [], [], [], [], []
    fact_registry: set[str] = set()
    for line_no, line in enumerate(gzip.open(f"{d}/facts.jsonl.gz", "rt")):
        r = json.loads(line)
        if set(r) - set(OPTIONAL_FACT_FAMILIES) != FACT_ROW_KEYS:
            stop(f"facts: line {line_no} holds keys {sorted(r)}")
        n = r["name"]
        c = cards.setdefault(n, {"name": n})
        c["facts_line"] = line_no
        c["facts_legal"] = r["legal"]
        fact_registry |= set(r) & set(OPTIONAL_FACT_FAMILIES)
        for fam in FAMILIES + tuple(k for k in OPTIONAL_FACT_FAMILIES if k in r):
            v = r[fam]
            if isinstance(v, str):
                errors.append(
                    {"name": n, "file": "facts.jsonl.gz", "field": fam, "message": v}
                )
                continue
            for i, x in enumerate(v):
                if fam == "leave":
                    if not (
                        isinstance(x, list)
                        and len(x) == 4
                        and isinstance(x[0], dict)
                        and all(type(y) is bool for y in x[1:])
                    ):
                        stop(f"facts: {n} leave[{i}] is not [link, 3 booleans]")
                    rec, labs = x[0], x[1:]
                else:
                    if not isinstance(x, dict):
                        stop(f"facts: {n} {fam}[{i}] is not a dict")
                    rec, labs = x, (None, None, None)
                dec = {k: decode(y) for k, y in rec.items()}
                link_recs.append(((n, fam, i, *labs), dec))
        v = r["waits"]
        if isinstance(v, str):
            errors.append(
                {"name": n, "file": "facts.jsonl.gz", "field": "waits", "message": v}
            )
        else:
            for i, x in enumerate(v):
                if not (
                    isinstance(x, list)
                    and len(x) == 3
                    and type(x[0]) is str
                    and isinstance(x[1], dict)
                    and type(x[2]) is bool
                ):
                    stop(f"facts: {n} waits[{i}] is not [kind, wait, boolean]")
                wait_recs.append(
                    ((n, i, x[0], x[2]), {k: decode(y) for k, y in x[1].items()})
                )
        v = r["labels"]
        if isinstance(v, str):
            errors.append(
                {"name": n, "file": "facts.jsonl.gz", "field": "labels", "message": v}
            )
        else:
            if not (
                isinstance(v, list)
                and len(v) == 5
                and all(type(y) is bool for y in v[:3])
                and isinstance(v[3], list)
                and isinstance(v[4], list)
            ):
                stop(
                    f"facts: {n} labels is not [3 booleans, outlet links, payoff waits]"
                )
            label_rows.append(
                {
                    "name": n,
                    **dict(zip(CARD_LABELS, v[:3])),
                    "n_outlet_links": len(v[3]),
                    "n_payoff_waits": len(v[4]),
                }
            )
            for i, x in enumerate(v[3]):
                if not isinstance(x, dict):
                    stop(f"facts: {n} labels outlet link {i} is not a dict")
                out_recs.append(((n, i), {k: decode(y) for k, y in x.items()}))
            for i, x in enumerate(v[4]):
                if not isinstance(x, dict):
                    stop(f"facts: {n} labels payoff wait {i} is not a dict")
                pay_recs.append(((n, i), {k: decode(y) for k, y in x.items()}))
    fields = []
    typed_table(
        con,
        "links",
        ("name", "family", "idx", *LEAVE_LABELS),
        ("VARCHAR", "VARCHAR", "INTEGER", "BOOLEAN", "BOOLEAN", "BOOLEAN"),
        link_recs,
        fields,
        group_at=1,
    )
    typed_table(
        con,
        "waits",
        ("name", "idx", "kind", "pays_off_your_sacrifice"),
        ("VARCHAR", "INTEGER", "VARCHAR", "BOOLEAN"),
        wait_recs,
        fields,
        group_at=2,
    )
    typed_table(
        con,
        "labels_outlet_links",
        ("name", "idx"),
        ("VARCHAR", "INTEGER"),
        out_recs,
        fields,
    )
    typed_table(
        con,
        "labels_payoff_waits",
        ("name", "idx"),
        ("VARCHAR", "INTEGER"),
        pay_recs,
        fields,
    )
    create(
        con,
        "labels",
        label_rows,
        [pa.field("name", pa.string())]
        + [pa.field(c, pa.bool_()) for c in CARD_LABELS]
        + [
            pa.field("n_outlet_links", pa.int32()),
            pa.field("n_payoff_waits", pa.int32()),
        ],
    )
    create(
        con,
        "link_fields",
        fields,
        [
            pa.field("tbl", pa.string()),
            pa.field("field", pa.string()),
            pa.field("col", pa.string()),
            pa.field("kind", pa.string()),
            pa.field("sql_type", pa.string()),
            pa.field("groups", pa.list_(pa.string())),
            pa.field("n_present", pa.int64()),
            pa.field("n_none", pa.int64()),
        ],
    )
    meta.append(
        {
            "name": "facts.registry",
            "value": json.dumps(sorted(fact_registry)),
            "raw": None,
        }
    )
    meta.append(
        {
            "name": "facts.lines",
            "value": str(sum(1 for c in cards.values() if "facts_line" in c)),
            "raw": None,
        }
    )
    del link_recs, wait_recs, out_recs, pay_recs, label_rows
    say("links")

    # lanes.json -> lanes, cards (part)
    lanes = json.load(open(f"{d}/lanes.json"))
    lane_rows = []
    for n, v in lanes.items():
        if set(v) != LANE_KEYS:
            stop(f"lanes.json: {n} holds {sorted(v)}")
        c = cards.setdefault(n, {"name": n})
        c["in_lanes"] = True
        if isinstance(v["signals"], str):
            errors.append(
                {
                    "name": n,
                    "file": "lanes.json",
                    "field": "signals",
                    "message": v["signals"],
                }
            )
        else:
            for i, s in enumerate(v["signals"]):
                parts = s.split("|", 4)
                if type(s) is not str or len(parts) != 5:
                    stop(
                        f"lanes.json: {n} signal {s!r:.80} is not key|scope|subject|confidence|text"
                    )
                key, scope, subject, conf, text = parts
                lane_rows.append(
                    {
                        "name": n,
                        "idx": i,
                        "signal": s,
                        "lane": f"{key}|{scope}|{subject}",
                        "key": key,
                        "scope": scope,
                        "subject": subject,
                        "confidence": conf,
                        "text": text,
                    }
                )
            c["n_signals"] = len(v["signals"])
        for part, spec in (("cc", CC_COLS), ("tuner", TUNER_COLS)):
            x = v[part]
            if isinstance(x, str):
                errors.append(
                    {"name": n, "file": "lanes.json", "field": part, "message": x}
                )
                continue
            if not (
                isinstance(x, list)
                and len(x) == len(spec)
                and all(type(y) is t for y, (_, t) in zip(x, spec))
            ):
                stop(
                    f"lanes.json: {n} {part} is {x!r:.120}, not the shape lanesall.py writes"
                )
            for y, (col, t) in zip(x, spec):
                if t is list and not all(type(e) is str for e in y):
                    stop(f"lanes.json: {n} {col} holds a non-string")
                c[col] = y
    confs = {r["confidence"] for r in lane_rows}
    if not confs <= {"high", "low", "medium"}:
        stop(
            f"lanes.json: confidence values {sorted(confs)}: a '|' inside key, scope or subject? (the split would be wrong)"
        )
    create(
        con,
        "lanes",
        lane_rows,
        [
            pa.field(k, pa.int32() if k == "idx" else pa.string())
            for k in (
                "name",
                "idx",
                "signal",
                "lane",
                "key",
                "scope",
                "subject",
                "confidence",
                "text",
            )
        ],
    )
    meta.append({"name": "lanes.cards", "value": str(len(lanes)), "raw": None})
    del lanes, lane_rows
    say("lanes")

    # kit v2: linkvals.jsonl.gz -> link_values (one row per link x board x side), cards (part)
    lv = {
        c: []
        for c in (
            "name",
            "family",
            "side",
            "idx",
            "board",
            "key_face",
            "key_ability",
            "aligned",
            *LV_ALL_CELLS,
            "int_cells",
        )
    }
    if os.path.exists(f"{d}/linkvals.jsonl.gz"):
        for line_no, line in enumerate(gzip.open(f"{d}/linkvals.jsonl.gz", "rt")):
            r = json.loads(line)
            if set(r) != {"name", *LV_CELLS}:
                stop(f"linkvals: line {line_no} holds keys {sorted(r)}")
            n = r["name"]
            c = cards.setdefault(n, {"name": n})
            c["linkvals_line"] = line_no
            for fam in LV_CELLS:
                v = r[fam]
                if isinstance(v, str):
                    errors.append(
                        {
                            "name": n,
                            "file": "linkvals.jsonl.gz",
                            "field": fam,
                            "message": v,
                        }
                    )
                    continue
                if fam == "removal":
                    if not (isinstance(v, dict) and set(v) == {"theirs", "yours"}):
                        stop(f"linkvals: {n} removal is not {{theirs, yours}}")
                    groups = [("theirs", v["theirs"]), ("yours", v["yours"])]
                else:
                    groups = [(None, v)]
                for side, rows in groups:
                    if not isinstance(rows, list):
                        stop(f"linkvals: {n} {fam} {side} is not a list")
                    last = -1
                    for x in rows:
                        if not isinstance(x, dict) or set(x) != LV_ROW_KEYS[fam]:
                            stop(f"linkvals: {n} {fam} row {x!r:.80}")
                        if type(x["idx"]) is not int or x["idx"] <= last:
                            stop(
                                f"linkvals: {n} {fam} {side}: idx {x['idx']!r} not increasing"
                            )
                        last = x["idx"]
                        key = x.get("key")
                        if key is not None and not (
                            isinstance(key, list)
                            and len(key) == 2
                            and all(type(k) is str for k in key)
                        ):
                            stop(f"linkvals: {n} {fam} key {key!r}")
                        if "aligned" in x and type(x["aligned"]) is not bool:
                            stop(f"linkvals: {n} {fam} aligned {x['aligned']!r}")
                        if set(x["boards"]) != set(BOARDS):
                            stop(f"linkvals: {n} {fam} boards {sorted(x['boards'])}")
                        for b in BOARDS:
                            cb = x["boards"][b]
                            if set(cb) != set(LV_CELLS[fam]):
                                stop(f"linkvals: {n} {fam} {b} cells {sorted(cb)}")
                            ints = []
                            for cell in LV_ALL_CELLS:
                                y = cb.get(cell)
                                if cell in cb and not (
                                    y is None or type(y) in (int, float)
                                ):
                                    stop(
                                        f"linkvals: {n} {fam} {b} {cell} is {type(y).__name__}"
                                    )
                                if type(y) is int:
                                    ints.append(cell)
                                lv[cell].append(None if y is None else float(y))
                            for col, val in (
                                ("name", n),
                                ("family", fam),
                                ("side", side),
                                ("idx", x["idx"]),
                                ("board", b),
                                ("key_face", None if key is None else key[0]),
                                ("key_ability", None if key is None else key[1]),
                                ("aligned", x.get("aligned")),
                                ("int_cells", ints),
                            ):
                                lv[col].append(val)
        meta.append(
            {
                "name": "linkvals.lines",
                "value": str(sum(1 for c in cards.values() if "linkvals_line" in c)),
                "raw": None,
            }
        )
        meta.append({"name": "linkvals", "value": "dumped", "raw": None})
    else:
        meta.append({"name": "linkvals", "value": "not dumped", "raw": None})
    s_ = pa.string()
    create(
        con,
        "link_values",
        lv,
        [
            pa.field("name", s_),
            pa.field("family", s_),
            pa.field("side", s_),
            pa.field("idx", pa.int32()),
            pa.field("board", s_),
            pa.field("key_face", s_),
            pa.field("key_ability", s_),
            pa.field("aligned", pa.bool_()),
            *[pa.field(c, pa.float64()) for c in LV_ALL_CELLS],
            pa.field("int_cells", pa.list_(s_)),
        ],
    )
    del lv
    say("link_values")

    # the value readout (values.py): values.jsonl.gz -> family_values (one row per figure or
    # per word a family leaves at 0, in the card's order), errors -> dump_errors
    fv = {
        c: []
        for c in (
            "name",
            "ord",
            "board",
            "family",
            "part",
            "unit",
            "value",
            "status",
            "info",
            "words",
        )
    }
    if os.path.exists(f"{d}/values.jsonl.gz"):
        for line_no, line in enumerate(gzip.open(f"{d}/values.jsonl.gz", "rt")):
            r = json.loads(line)
            if set(r) != VALUES_ROW_KEYS:
                stop(f"values: line {line_no} holds keys {sorted(r)}")
            n = r["name"]
            c = cards.setdefault(n, {"name": n})
            c["values_line"] = line_no
            for i, x in enumerate(r["rows"]):
                if not (
                    isinstance(x, list)
                    and len(x) == 8
                    and all(type(y) is str for y in (*x[:4], x[5], x[7]))
                    and type(x[6]) is bool
                    and (x[4] is None or type(x[4]) is float)
                ):
                    stop(f"values: {n} row {i} {x!r:.80}")
                for col, val in zip(
                    (
                        "board",
                        "family",
                        "part",
                        "unit",
                        "value",
                        "status",
                        "info",
                        "words",
                    ),
                    x,
                    strict=True,
                ):
                    fv[col].append(val)
                fv["name"].append(n)
                fv["ord"].append(i)
            for i, e in enumerate(r["errors"]):
                if type(e) is not str:
                    stop(f"values: {n} error {i} is not a string")
                errors.append(
                    {
                        "name": n,
                        "file": "values.jsonl.gz",
                        "field": str(i),
                        "message": e,
                    }
                )
        meta.append(
            {
                "name": "values.lines",
                "value": str(sum(1 for c in cards.values() if "values_line" in c)),
                "raw": None,
            }
        )
        meta.append({"name": "values", "value": "dumped", "raw": None})
    else:
        meta.append({"name": "values", "value": "not dumped", "raw": None})
    create(
        con,
        "family_values",
        fv,
        [
            pa.field("name", s_),
            pa.field("ord", pa.int32()),
            pa.field("board", s_),
            pa.field("family", s_),
            pa.field("part", s_),
            pa.field("unit", s_),
            pa.field("value", pa.float64()),
            pa.field("status", s_),
            pa.field("info", pa.bool_()),
            pa.field("words", s_),
        ],
    )
    del fv
    say("family_values")

    # cards
    schema = [
        pa.field("name", pa.string()),
        pa.field("in_pool", pa.bool_()),
        pa.field("legal", pa.bool_()),
        pa.field("facts_line", pa.int64()),
        pa.field("facts_legal", pa.bool_()),
        pa.field("in_lanes", pa.bool_()),
    ]
    schema += [pa.field(f"{k}_facts", pa.list_(pa.string())) for k in POOL_FACT_KEYS]
    schema += [
        pa.field(
            c,
            pa.list_(pa.string())
            if t is list
            else (pa.bool_() if t is bool else pa.string()),
        )
        for c, t in CC_COLS + TUNER_COLS
    ]
    schema += [pa.field("n_signals", pa.int32())]
    # kit v2: the card's basics (pool.json's ``card``; NULL in a dump made before v2) and
    # its line in linkvals.jsonl.gz
    schema += [
        pa.field("type_line", pa.string()),
        pa.field("mana_value", pa.float64()),
        pa.field("legal_in", pa.list_(pa.string())),
        pa.field("restricted_in", pa.list_(pa.string())),
        pa.field("linkvals_line", pa.int64()),
        pa.field("values_line", pa.int64()),
    ]
    for c in cards.values():
        c.setdefault("in_pool", False)
        c.setdefault("in_lanes", False)
    create(con, "cards", sorted(cards.values(), key=lambda c: c["name"]), schema)
    say("cards")

    # need pages: one board at a time, inserted as columns (memory stays one file's)
    s = pa.string()
    nschema = [
        pa.field("board", s),
        pa.field("need_key", s),
        pa.field("need_no", pa.int32()),
        pa.field("label", s),
        pa.field("key_label", s),
        pa.field("keys", pa.list_(s)),
        pa.field("idents", pa.list_(s)),
        pa.field("types", pa.list_(s)),
        pa.field("page_len", pa.int32()),
        pa.field("n_values", pa.int32()),
    ]
    for a in NEED_ATTRS:
        nschema += [
            pa.field(a, s),
            pa.field(f"{a}_args", s),
            pa.field(f"{a}_kwargs", s),
        ]
    pschema = [
        pa.field("board", s),
        pa.field("need_no", pa.int32()),
        pa.field("name", s),
        pa.field("place", pa.int32()),
        pa.field("part", s),
        pa.field("satisfies", pa.bool_()),
        pa.field("weak", pa.bool_()),
        pa.field("strength", pa.list_(pa.int64())),
        pa.field("breadth", pa.bool_()),
        pa.field("impact", pa.float64()),
    ]
    cschema = [
        pa.field("board", s),
        pa.field("commander", s),
        pa.field("idx", pa.int32()),
        pa.field("need_key", s),
    ]
    for tbl, sch in (
        ("needs", nschema),
        ("need_page_rows", pschema),
        ("commander_needs", cschema),
    ):
        create(con, tbl, [], sch)
    for board, fn in NEED_FILES.items():
        p = f"{d}/{fn}"
        if not os.path.exists(p):
            meta.append({"name": f"needs.{board}", "value": "not dumped", "raw": None})
            continue
        doc = json.load(gzip.open(p, "rt"))
        if not {"commanders", "needs"} <= set(doc):
            stop(f"{fn}: no commanders / needs")
        for k, v in doc.items():
            if k not in ("commanders", "needs"):
                meta.append(
                    {
                        "name": f"needs.{board}.{k}",
                        "value": json.dumps(v),
                        "raw": json.dumps(v),
                    }
                )
        meta.append({"name": f"needs.{board}", "value": "dumped", "raw": None})
        cmd_rows = [
            {"board": board, "commander": cmd, "idx": i, "need_key": k}
            for cmd, keys in doc["commanders"].items()
            for i, k in enumerate(keys)
        ]
        create(con, "commander_needs", cmd_rows, cschema, append=True)
        need_rows = []
        pc = {f.name: [] for f in pschema}
        for no, (k, v) in enumerate(doc["needs"].items()):
            if set(v) != {"label", "page", "values"}:
                stop(f"{fn}: need {k[:80]} holds {sorted(v)}")
            try:
                parts, keys, idents, types, label = json.loads(k)
            except Exception as exc:  # noqa: BLE001
                stop(f"{fn}: need key not [parts, keys, idents, types, label]: {exc}")
            if len(parts) != len(NEED_ATTRS):
                stop(f"{fn}: need key parts {len(parts)}")
            row = {
                "board": board,
                "need_key": k,
                "need_no": no,
                "label": v["label"],
                "key_label": label,
                "keys": keys,
                "idents": idents,
                "types": types,
                "page_len": len(v["page"]),
                "n_values": len(v["values"]),
            }
            for a, pt in zip(NEED_ATTRS, parts):
                row[a] = None if pt is None else pt[0]
                row[f"{a}_args"] = None if pt is None else pt[1]
                row[f"{a}_kwargs"] = None if pt is None else pt[2]
            need_rows.append(row)
            place = {}
            for i, card in enumerate(v["page"]):
                if card in place:
                    stop(f"{fn}: {card} twice on page {label}")
                place[card] = i + 1
            if not set(place) <= set(v["values"]):
                stop(f"{fn}: a page card with no values row on {label}")
            for card, vals in v["values"].items():
                if not (isinstance(vals, list) and len(vals) == 5):
                    stop(f"{fn}: {card} on {label}: values row {vals!r:.80}")
                sat, weak, strength, breadth, impact = vals
                if (
                    type(sat) is not bool
                    or weak not in (None, True, False)
                    or breadth not in (None, True, False)
                    or not (impact is None or type(impact) is float)
                    or not (
                        strength is None
                        or (
                            isinstance(strength, list)
                            and all(type(x) is int for x in strength)
                        )
                    )
                ):
                    stop(
                        f"{fn}: {card} on {label}: values row of an unexpected type {vals!r:.120}"
                    )
                pl = place.get(card)
                for col, x in (
                    ("board", board),
                    ("need_no", no),
                    ("name", card),
                    ("place", pl),
                    ("part", None if pl is None else ("supplier" if sat else "weak")),
                    ("satisfies", sat),
                    ("weak", weak),
                    ("strength", strength),
                    ("breadth", breadth),
                    ("impact", impact),
                ):
                    pc[col].append(x)
        del doc
        create(con, "needs", need_rows, nschema, append=True)
        create(con, "need_page_rows", pc, pschema, append=True)
        del pc, need_rows
        say("needs", board)

    # the table scan, as stored (verdict.py stays its reader)
    scan_rows, text_rows = [], []
    if os.path.exists(f"{d}/scan.json"):
        sj = json.load(open(f"{d}/scan.json"))
        o = 0
        for t, secs in sj.items():
            for sec, x in secs.items():
                if isinstance(x, dict):
                    for k, y in x.items():
                        scan_rows.append(
                            {
                                "ord": o,
                                "tbl": t,
                                "section": sec,
                                "key": k,
                                "value": json.dumps(y),
                            }
                        )
                        o += 1
                    if not x:
                        scan_rows.append(
                            {
                                "ord": o,
                                "tbl": t,
                                "section": sec,
                                "key": None,
                                "value": "{}",
                            }
                        )
                        o += 1
                else:
                    scan_rows.append(
                        {
                            "ord": o,
                            "tbl": t,
                            "section": sec,
                            "key": None,
                            "value": json.dumps(x),
                        }
                    )
                    o += 1
    if os.path.exists(f"{d}/scan.txt"):
        raw = open(f"{d}/scan.txt").read()
        text_rows = [
            {"line_no": i + 1, "line": ln} for i, ln in enumerate(raw.split("\n"))
        ]
    create(
        con,
        "scan",
        scan_rows,
        [
            pa.field("ord", pa.int32()),
            pa.field("tbl", s),
            pa.field("section", s),
            pa.field("key", s),
            pa.field("value", s),
        ],
        json_cols=("value",),
    )
    create(
        con,
        "scan_text",
        text_rows,
        [pa.field("line_no", pa.int32()), pa.field("line", s)],
    )

    create(
        con,
        "dump_errors",
        errors,
        [
            pa.field("name", s),
            pa.field("file", s),
            pa.field("field", s),
            pa.field("message", s),
        ],
    )
    meta += [
        {"name": "built_at", "value": time.strftime("%Y-%m-%dT%H:%M:%S"), "raw": None},
        {
            "name": "built_by",
            "value": f"duck_build.py sha256 {sha256(__file__)}",
            "raw": None,
        },
        {"name": "duckdb", "value": duckdb.__version__, "raw": None},
        {"name": "dump_dir", "value": os.path.abspath(d), "raw": None},
    ]
    create(
        con,
        "meta",
        meta,
        [pa.field("name", s), pa.field("value", s), pa.field("raw", s)],
    )

    # views
    con.execute(f"""CREATE VIEW cells_wide AS
        SELECT name, board, {", ".join(f"max(value) FILTER (cell = '{c}') AS {c}" for c in nums)},
               {", ".join(f"bool_or(answer) FILTER (cell = '{c}') AS {c}" for c in CELLS_BOOL)}
        FROM cells GROUP BY name, board""")
    con.execute("""CREATE VIEW need_pages AS
        SELECT r.board, r.need_no, n.need_key, n.label, r.name, r.place, r.part, r.satisfies, r.weak,
               r.strength, r.breadth, r.impact
        FROM need_page_rows r JOIN needs n USING (board, need_no)""")
    con.close()


def matches(d, out):
    if not os.path.exists(out):
        return False, "no database"
    con = duckdb.connect(out, read_only=True)
    have = {
        r[0]: r[1] for r in con.execute("SELECT file, sha256 FROM files").fetchall()
    }
    con.close()
    now = {r["file"]: r["sha256"] for r in file_rows(d)}
    if have != now:
        diff = sorted(set(have.items()) ^ set(now.items()))
        return (
            False,
            f"the dump's files differ from the ones the database was built from: {sorted({f for f, _ in diff})}",
        )
    return True, "the database matches the dump's files"


T0 = time.time()
if __name__ == "__main__":
    args = sys.argv[1:]
    check = "--check" in args
    force = "--force" in args
    out = None
    if "--out" in args:
        out = args[args.index("--out") + 1]
        args = [a for a in args if a != out]
    args = [a for a in args if not a.startswith("--")]
    if len(args) != 1:
        sys.exit(__doc__)
    d = os.path.abspath(args[0].rstrip("/"))
    out = os.path.abspath(out or os.path.join(d, "dump.duckdb"))
    ok, why = matches(d, out)
    if check:
        print(("OK: " if ok else "STALE: ") + why, out)
        sys.exit(0 if ok else 1)
    if ok and not force:
        print("up to date:", out)
        sys.exit(0)
    tmp = f"{out}.tmp-{os.getpid()}"
    try:
        build(d, tmp)
        os.replace(tmp, out)
    except Stop as exc:
        print("STOPPED:", exc, file=sys.stderr)
        sys.exit(2)
    finally:
        for p in (tmp, tmp + ".wal"):
            if os.path.exists(p):
                os.remove(p)
        if os.path.isdir(tmp + ".spill"):
            shutil.rmtree(tmp + ".spill")
    say("built", out, f"{os.path.getsize(out) / 1e6:.1f} MB")
