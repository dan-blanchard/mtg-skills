# /// script
# dependencies = ["duckdb==2.0.1", "polars==2.2.0", "pyarrow==26.0.1"]
# ///
"""duck_proof.py <dump dir> [db]: the completeness proof of ``duck_build.py``.

Rebuilds EVERY dump file from the tables alone (pool.json, facts.jsonl.gz, lanes.json,
needs.json.gz, needs-brawl.json.gz, scan.json, scan.txt and the stamps), writing each the
way its own writer does (``poolall.py``, ``facts.py``, ``lanesall.py``, ``needs.py``,
``tablescan.py``), and compares the bytes with the dump's (decompressed for .gz). Also
prints each table's row count beside the count read straight from the dump file. Exits 1
on any difference. Reads the database read-only; writes nothing.
"""

from __future__ import annotations

import gzip
import json
import os
import sys
import time
from collections import defaultdict

import duckdb

T0 = time.time()
d = os.path.abspath(sys.argv[1].rstrip("/"))
db = sys.argv[2] if len(sys.argv) > 2 else os.path.join(d, "dump.duckdb")
con = duckdb.connect(db, read_only=True)
con.execute("SET memory_limit='2GB'; SET threads=4")
fails = []


def rows(sql):
    cur = con.execute(sql)
    names = [c[0] for c in cur.description]
    return [dict(zip(names, r)) for r in cur.fetchall()]


def same(label, rebuilt: bytes, path, gz=False):
    orig = (gzip.open(path, "rb") if gz else open(path, "rb")).read()
    ok = rebuilt == orig
    if not ok:
        n = next(
            (i for i, (a, b) in enumerate(zip(rebuilt, orig)) if a != b),
            min(len(rebuilt), len(orig)),
        )
        fails.append(label)
        print(
            f"  {label}: DIFFERS at byte {n} (rebuilt {len(rebuilt)} bytes, dump {len(orig)}): "
            f"{rebuilt[max(0, n - 60) : n + 60]!r} vs {orig[max(0, n - 60) : n + 60]!r}"
        )
    else:
        print(
            f"  {label}: byte-identical ({len(orig):,} bytes{' decompressed' if gz else ''}) {time.time() - T0:.1f}s"
        )
    return orig


def count(label, table_n, file_n):
    flag = "ok" if table_n == file_n else "DIFFERS"
    if table_n != file_n:
        fails.append(f"count {label}")
    print(f"  rows {label}: table {table_n:,}  dump {file_n:,}  {flag}")


# ------------------------------------------------------------------ the field plan
FIELDS = defaultdict(list)  # (tbl, group) -> [(field, col, kind)]
for r in rows("SELECT tbl, field, col, kind, groups FROM link_fields"):
    for g in r["groups"]:
        FIELDS[(r["tbl"], g)].append((r["field"], r["col"], r["kind"]))


def enc(x):
    if isinstance(x, list):
        return [enc(e) for e in x]
    if isinstance(x, dict):
        return {k: enc(e) for k, e in x.items()}
    return repr(x)


def dump_value(kind, v, is_int):
    if kind == "raw":
        return json.loads(v)
    if v is None:
        return "None"
    if kind == "json":
        return enc(json.loads(v))
    if kind == "num":
        return repr(int(v)) if is_int else repr(v)
    if kind.startswith("list:"):
        return [repr(e) for e in v]
    return repr(v)


def record(tbl, group, r):
    absent = set(r["absent"])
    out = {}
    for field, col, kind in FIELDS[(tbl, group)]:
        if field in absent:
            continue
        out[field] = dump_value(kind, r[col], r.get(col + "_is_int"))
    return out


def by_name(tbl, group_col=None, order="name, idx"):
    res = defaultdict(list)
    for r in rows(f"SELECT * FROM {tbl} ORDER BY {order}"):
        res[r["name"]].append(r)
    return res


# ------------------------------------------------------------------ pool.json
print("pool.json")
cards = rows("SELECT * FROM cards ORDER BY name")
meta = {r["name"]: r for r in rows("SELECT * FROM meta")}
V2 = (
    meta.get("pool.version", {}).get("value") == "2"
)  # kit v2: the card's basics in pool.json
POOLX = (
    "any",
    "theirs_dies",
    "yours_dies",
    "any_dies",
    "theirs_blinks",
    "yours_blinks",
    "any_blinks",
)
cells = defaultdict(dict)
xcells = defaultdict(dict)  # kit v2, tier b: poolx.json's cells
for r in rows("SELECT * FROM cells"):
    (xcells if r["cell"] in POOLX else cells)[(r["name"], r["board"])][r["cell"]] = (
        r["answer"] if r["value"] is None else r["value"]
    )
pool = {}
for c in cards:
    if not c["in_pool"]:
        continue
    row = {b: cells[(c["name"], b)] for b in ("limited", "brawl", "commander")}
    row["legal"] = c["legal"]
    row["facts"] = {k: c[f"{k}_facts"] for k in ("removal", "mana", "draw")}
    if V2:
        mv = c["mana_value"]
        row["card"] = {
            "type_line": c["type_line"],
            "mana_value": mv,
            "legal_in": c["legal_in"],
            "restricted_in": c["restricted_in"],
        }
    pool[c["name"]] = row
orig = same(
    "pool.json", json.dumps(pool, indent=0, sort_keys=True).encode(), f"{d}/pool.json"
)
src = json.loads(orig)
count("cards in pool", len(pool), len(src))
n_cells = sum(
    len(v[b]) for v in src.values() for b in ("limited", "brawl", "commander")
)
if os.path.exists(f"{d}/poolx.json"):
    px = {
        c["name"]: {
            b: xcells[(c["name"], b)] for b in ("limited", "brawl", "commander")
        }
        for c in cards
        if c["in_pool"]
    }
    xorig = same(
        "poolx.json",
        json.dumps(px, indent=0, sort_keys=True).encode(),
        f"{d}/poolx.json",
    )
    n_cells += sum(
        len(v[b])
        for v in json.loads(xorig).values()
        for b in ("limited", "brawl", "commander")
    )
    del px, xorig
elif xcells:
    fails.append("poolx cells in the tables, no poolx.json in the dump")
count(
    "cells (pool.json and poolx.json)",
    con.execute("SELECT count(*) FROM cells").fetchone()[0],
    n_cells,
)
del cells, xcells, pool, src, orig

# ------------------------------------------------------------------ facts.jsonl.gz
print("facts.jsonl.gz")
links = by_name("links", order="name, family, idx")
waits = by_name("waits")
outl = by_name("labels_outlet_links")
payw = by_name("labels_payoff_waits")
labels = {r["name"]: r for r in rows("SELECT * FROM labels")}
errs = {
    (r["name"], r["field"]): r["message"]
    for r in rows("SELECT * FROM dump_errors WHERE file = 'facts.jsonl.gz'")
}
# the registry's families the dump's facts hold (a dump made before them holds none)
FACT_FAMILIES = ("leave", "death", "draw", "mana", "body") + tuple(
    json.loads(meta.get("facts.registry", {}).get("value") or "[]")
)
lines = []
for c in sorted(
    (c for c in cards if c["facts_line"] is not None), key=lambda c: c["facts_line"]
):
    n = c["name"]
    row = {"name": n, "legal": c["facts_legal"]}
    fams = defaultdict(list)
    for r in links.get(n, []):
        fams[r["family"]].append(r)
    for fam in FACT_FAMILIES:
        if (n, fam) in errs:
            row[fam] = errs[(n, fam)]
            continue
        lst = sorted(fams[fam], key=lambda r: r["idx"])
        if [r["idx"] for r in lst] != list(range(len(lst))):
            fails.append(f"links idx gap {n} {fam}")
        if fam == "leave":
            row[fam] = [
                [
                    record("links", fam, r),
                    r["removes"],
                    r["sweeps"],
                    r["makes_you_sacrifice"],
                ]
                for r in lst
            ]
        else:
            row[fam] = [record("links", fam, r) for r in lst]
    if (n, "waits") in errs:
        row["waits"] = errs[(n, "waits")]
    else:
        row["waits"] = [
            [r["kind"], record("waits", r["kind"], r), r["pays_off_your_sacrifice"]]
            for r in waits.get(n, [])
        ]
    if (n, "labels") in errs:
        row["labels"] = errs[(n, "labels")]
    else:
        lb = labels[n]
        row["labels"] = [
            lb["is_removal"],
            lb["is_sweep"],
            lb["is_sacrifice_outlet"],
            [record("labels_outlet_links", "", r) for r in outl.get(n, [])],
            [record("labels_payoff_waits", "", r) for r in payw.get(n, [])],
        ]
    lines.append(json.dumps(row, sort_keys=True) + "\n")
orig = same("facts.jsonl.gz", "".join(lines).encode(), f"{d}/facts.jsonl.gz", gz=True)
src = [json.loads(x) for x in orig.decode().splitlines()]
for fam in FACT_FAMILIES:
    count(
        f"links {fam}",
        con.execute(f"SELECT count(*) FROM links WHERE family = '{fam}'").fetchone()[0],
        sum(len(r[fam]) for r in src if isinstance(r[fam], list)),
    )
count(
    "waits",
    con.execute("SELECT count(*) FROM waits").fetchone()[0],
    sum(len(r["waits"]) for r in src if isinstance(r["waits"], list)),
)
count("labels", len(labels), sum(isinstance(r["labels"], list) for r in src))
count(
    "labels_outlet_links",
    con.execute("SELECT count(*) FROM labels_outlet_links").fetchone()[0],
    sum(len(r["labels"][3]) for r in src if isinstance(r["labels"], list)),
)
count(
    "labels_payoff_waits",
    con.execute("SELECT count(*) FROM labels_payoff_waits").fetchone()[0],
    sum(len(r["labels"][4]) for r in src if isinstance(r["labels"], list)),
)
n_fields = sum(
    len(x[0]) if f == "leave" else len(x)
    for r in src
    for f in ("leave", "death", "draw", "mana", "body")
    if isinstance(r[f], list)
    for x in r[f]
)
print(f"  link fields in the dump (link x field): {n_fields:,}")
del links, waits, outl, payw, labels, lines, src, orig

# ------------------------------------------------------------------ lanes.json
print("lanes.json")
lanes = by_name("lanes")
errs = {
    (r["name"], r["field"]): r["message"]
    for r in rows("SELECT * FROM dump_errors WHERE file = 'lanes.json'")
}
CC = (
    "own_land_colors",
    "mana_source",
    "color_sources",
    "is_land",
    "is_creature",
    "land_fetch_profile",
)
TU = ("makes_tokens_repeatedly", "limited_closer_reason")
out = {}
for c in cards:
    if not c["in_lanes"]:
        continue
    n = c["name"]
    out[n] = {
        "signals": errs.get((n, "signals"), [r["signal"] for r in lanes.get(n, [])]),
        "cc": errs.get((n, "cc"), [c[k] for k in CC]),
        "tuner": errs.get((n, "tuner"), [c[k] for k in TU]),
    }
    if any(
        r["signal"]
        != "|".join((r["key"], r["scope"], r["subject"], r["confidence"], r["text"]))
        or r["lane"] != "|".join((r["key"], r["scope"], r["subject"]))
        for r in lanes.get(n, [])
    ):
        fails.append(f"lanes split {n}")
orig = same(
    "lanes.json", json.dumps(out, indent=0, sort_keys=True).encode(), f"{d}/lanes.json"
)
src = json.loads(orig)
count(
    "lanes (signals)",
    con.execute("SELECT count(*) FROM lanes").fetchone()[0],
    sum(len(v["signals"]) for v in src.values() if isinstance(v["signals"], list)),
)
del lanes, out, src, orig

# ------------------------------------------------------------------ linkvals.jsonl.gz (kit v2)
LV_CELLS = {
    "removal": ("value", "once", "again", "per_use", "uses"),
    "draw": ("gained", "taken", "filtered", "worth", "uses"),
    "mana": ("value", "once", "again"),
    "body": ("value", "chance"),
}
BOARDS = ("limited", "brawl", "commander")
if os.path.exists(f"{d}/linkvals.jsonl.gz"):
    print("linkvals.jsonl.gz")
    lvr = defaultdict(list)
    for r in rows("SELECT * FROM link_values ORDER BY name, family, side, idx, board"):
        lvr[r["name"]].append(r)
    errs = {
        (r["name"], r["field"]): r["message"]
        for r in rows("SELECT * FROM dump_errors WHERE file = 'linkvals.jsonl.gz'")
    }

    def cell(r, c):
        v = r[c]
        return None if v is None else (int(v) if c in r["int_cells"] else v)

    def lv_rows(rs, fam):
        out, by = [], defaultdict(dict)
        for r in rs:
            by[r["idx"]][r["board"]] = r
        for idx in sorted(by):
            bs = by[idx]
            if set(bs) != set(BOARDS):
                fails.append(f"link_values boards {fam} {idx}")
            r0 = bs[BOARDS[0]]
            x = {
                "idx": idx,
                "boards": {b: {c: cell(bs[b], c) for c in LV_CELLS[fam]} for b in bs},
            }
            if fam != "body":
                x["key"] = [r0["key_face"], r0["key_ability"]]
            if fam == "removal":
                x["aligned"] = r0["aligned"]
            out.append(x)
        return out

    lines = []
    for c in sorted(
        (c for c in cards if c["linkvals_line"] is not None),
        key=lambda c: c["linkvals_line"],
    ):
        n = c["name"]
        mine = lvr.get(n, [])
        row = {"name": n}
        for fam in LV_CELLS:
            if (n, fam) in errs:
                row[fam] = errs[(n, fam)]
            elif fam == "removal":
                row[fam] = {
                    side: lv_rows(
                        [r for r in mine if r["family"] == fam and r["side"] == side],
                        fam,
                    )
                    for side in ("theirs", "yours")
                }
            else:
                row[fam] = lv_rows([r for r in mine if r["family"] == fam], fam)
        lines.append(json.dumps(row, sort_keys=True) + "\n")
    orig = same(
        "linkvals.jsonl.gz", "".join(lines).encode(), f"{d}/linkvals.jsonl.gz", gz=True
    )
    src = [json.loads(x) for x in orig.decode().splitlines()]
    n_src = 0
    for r in src:
        for fam in LV_CELLS:
            v = r[fam]
            if isinstance(v, dict):
                n_src += sum(len(x) for x in v.values()) * len(BOARDS)
            elif isinstance(v, list):
                n_src += len(v) * len(BOARDS)
    count(
        "link_values (link x board x side)",
        con.execute("SELECT count(*) FROM link_values").fetchone()[0],
        n_src,
    )
    count("cards in linkvals", len(lines), len(src))
    del lvr, lines, src, orig
else:
    print(
        "linkvals.jsonl.gz not in the dump;",
        "meta says",
        meta.get("linkvals", {}).get("value"),
    )

# ------------------------------------------------------------------ values.jsonl.gz (the value readout)
if os.path.exists(f"{d}/values.jsonl.gz"):
    print("values.jsonl.gz")
    fvr = defaultdict(list)
    for r in rows("SELECT * FROM family_values ORDER BY name, ord"):
        fvr[r["name"]].append(r)
    verrs = defaultdict(list)
    for r in rows("SELECT * FROM dump_errors WHERE file = 'values.jsonl.gz'"):
        verrs[r["name"]].append(r)
    lines = []
    for c in sorted(
        (c for c in cards if c["values_line"] is not None),
        key=lambda c: c["values_line"],
    ):
        n = c["name"]
        mine = fvr.get(n, [])
        if [r["ord"] for r in mine] != list(range(len(mine))):
            fails.append(f"family_values ord gap {n}")
        row = {
            "name": n,
            "rows": [
                [
                    r["board"],
                    r["family"],
                    r["part"],
                    r["unit"],
                    r["value"],
                    r["status"],
                    r["info"],
                    r["words"],
                ]
                for r in mine
            ],
            "errors": [
                e["message"]
                for e in sorted(verrs.get(n, []), key=lambda e: int(e["field"]))
            ],
        }
        lines.append(json.dumps(row, sort_keys=True) + "\n")
    orig = same(
        "values.jsonl.gz", "".join(lines).encode(), f"{d}/values.jsonl.gz", gz=True
    )
    src = [json.loads(x) for x in orig.decode().splitlines()]
    count(
        "family_values (one row per figure or word)",
        con.execute("SELECT count(*) FROM family_values").fetchone()[0],
        sum(len(r["rows"]) for r in src),
    )
    count("cards in values", len(lines), len(src))
    del fvr, lines, src, orig
else:
    print(
        "values.jsonl.gz not in the dump;",
        "meta says",
        meta.get("values", {}).get("value"),
    )

# ------------------------------------------------------------------ needs
for board, fn in (
    ("commander", "needs.json.gz"),
    ("historic_brawl", "needs-brawl.json.gz"),
):
    if not os.path.exists(f"{d}/{fn}"):
        print(
            fn,
            "not in the dump;",
            "meta says",
            meta.get(f"needs.{board}", {}).get("value"),
        )
        continue
    print(fn)
    needs = rows(f"SELECT * FROM needs WHERE board = '{board}' ORDER BY need_no")
    page = defaultdict(list)
    vals = defaultdict(dict)
    for r in rows(
        f"SELECT need_no, name, place, satisfies, weak, strength, breadth, impact FROM need_page_rows WHERE board = '{board}' ORDER BY need_no, name"
    ):
        vals[r["need_no"]][r["name"]] = [
            r["satisfies"],
            r["weak"],
            r["strength"],
            r["breadth"],
            r["impact"],
        ]
        if r["place"] is not None:
            page[r["need_no"]].append((r["place"], r["name"]))
    doc = {"commanders": defaultdict(list), "needs": {}}
    for r in rows(
        f"SELECT * FROM commander_needs WHERE board = '{board}' ORDER BY commander, idx"
    ):
        doc["commanders"][r["commander"]].append(r["need_key"])
    for k, m in meta.items():
        if k.startswith(f"needs.{board}.") and m["raw"] is not None:
            doc[k[len(f"needs.{board}.") :]] = json.loads(m["raw"])
    for nd in needs:
        pg = [n for _, n in sorted(page[nd["need_no"]])]
        if [p for p, _ in sorted(page[nd["need_no"]])] != list(range(1, len(pg) + 1)):
            fails.append(f"page places {board} {nd['label']}")
        doc["needs"][nd["need_key"]] = {
            "label": nd["label"],
            "page": pg,
            "values": vals[nd["need_no"]],
        }
    orig = same(
        fn, json.dumps(doc, sort_keys=True, default=repr).encode(), f"{d}/{fn}", gz=True
    )
    src = json.loads(orig)
    count(f"needs {board}", len(needs), len(src["needs"]))
    count(
        f"need_page_rows {board} (values rows)",
        sum(len(v) for v in vals.values()),
        sum(len(v["values"]) for v in src["needs"].values()),
    )
    count(
        f"need_page_rows {board} on a page",
        sum(len(v) for v in page.values()),
        sum(len(v["page"]) for v in src["needs"].values()),
    )
    count(
        f"commander_needs {board}",
        sum(len(v) for v in doc["commanders"].values()),
        sum(len(v) for v in src["commanders"].values()),
    )
    del needs, page, vals, doc, src, orig

# ------------------------------------------------------------------ scan, stamps
if os.path.exists(f"{d}/scan.json"):
    print("scan.json / scan.txt")
    sj = {}
    for r in rows("SELECT * FROM scan ORDER BY ord"):
        t = sj.setdefault(r["tbl"], {})
        v = json.loads(r["value"])
        if r["key"] is None:
            t[r["section"]] = v
        else:
            t.setdefault(r["section"], {})[r["key"]] = v
    same("scan.json", json.dumps(sj, indent=0, default=list).encode(), f"{d}/scan.json")
    same(
        "scan.txt",
        "\n".join(
            r["line"] for r in rows("SELECT * FROM scan_text ORDER BY line_no")
        ).encode(),
        f"{d}/scan.txt",
    )
print("stamps")
for s in ("SRCHASH", "KITHASH", "DATA", "DONE", "QUICK", "COMMIT"):
    p = f"{d}/{s}"
    if os.path.exists(p) or s in meta:
        if not os.path.exists(p) or s not in meta:
            fails.append(f"stamp {s} on one side only")
            print(f"  {s}: on one side only")
        else:
            same(s, meta[s]["raw"].encode(), p)
print(
    f"PROOF {'FAILED: ' + '; '.join(fails) if fails else 'PASSED: every dump file rebuilt from the tables byte for byte'} ({time.time() - T0:.1f}s)"
)
sys.exit(1 if fails else 0)
