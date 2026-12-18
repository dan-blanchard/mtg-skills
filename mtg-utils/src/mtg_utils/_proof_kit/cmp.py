"""``proof-kit cmp <mode> <a> <b>``: the installed kit's ``cmp.py`` (a reviewer's own
comparisons of two dump files, in detail), ported line for line.

    python cmp.py pool  <a.json> <b.json>          numbers + row answers, cell by cell
    python cmp.py facts <a.jsonl.gz> <b.jsonl.gz>   every link field, waits, labels
    python cmp.py lanes <a.json> <b.json>           lanes.py dumps, card by card
    python cmp.py needs <a.json.gz> <b.json.gz>     need pages, exact JSON equality
"""

from __future__ import annotations

import collections
import gzip
import json
import re


def cmp(mode: str, A: str, B: str) -> None:  # noqa: N803 - the script's names
    if mode == "pool":
        a, b = json.load(open(A)), json.load(open(B))
        assert set(a) == set(b), (len(set(a) ^ set(b)), sorted(set(a) ^ set(b))[:5])
        cells = diff = 0
        cards = set()
        keys = collections.Counter()
        for name in sorted(a):
            for board in ("limited", "brawl", "commander"):
                for k, v in a[name][board].items():
                    cells += 1
                    if b[name][board][k] != v:  # exact: floats via JSON repr, bools
                        diff += 1
                        cards.add(name)
                        keys[(board, k)] += 1
                        if diff <= 20:
                            print("DIFF", name, board, k, v, b[name][board][k])
            if set(a[name]) != set(b[name]) or set(a[name]["limited"]) != set(
                b[name]["limited"]
            ):
                print("SHAPE", name)
        print(
            f"cards {len(a)}; cells compared {cells}; cells differing {diff} on {len(cards)} cards; {dict(keys)}"
        )
        fd = [n for n in a if a[n]["facts"] != b[n]["facts"]]
        print(
            f"diagnostic 'facts' column (condition facts on counted links) differs on {len(fd)} cards: {fd[:40]}"
        )
    elif mode == "facts":
        ra = [json.loads(line) for line in gzip.open(A, "rt")]
        rb = [json.loads(line) for line in gzip.open(B, "rt")]
        assert [r["name"] for r in ra] == [r["name"] for r in rb]
        per_field = collections.defaultdict(set)
        cards = collections.defaultdict(set)
        other = []
        loose = collections.Counter()
        for x, y in zip(ra, rb):
            n = x["name"]
            for side, row in (("a", x), ("b", y)):
                for k, v in row.items():
                    if isinstance(v, str) and v[:5] in ("LOOSE", "ERR "):
                        loose[(side, k)] += 1
            for fam in (
                "leave",
                "death",
                "draw",
                "mana",
                "body",
                # the registry's families (facts.py): compared where both dumps hold them
                *(k for k in ("boost", "protection") if k in x and k in y),
            ):
                p, q = x[fam], y[fam]
                if p == q:
                    continue
                if isinstance(p, str) or isinstance(q, str) or len(p) != len(q):
                    other.append((n, fam, "count/err"))
                    continue
                for i, (lp, lq) in enumerate(zip(p, q)):
                    if fam == "leave":
                        if lp[1:] != lq[1:]:
                            other.append((n, fam, i, "LEAVE LABELS", lp[1:], lq[1:]))
                        lp, lq = lp[0], lq[0]
                    for f in set(lp) | set(lq):
                        if lp.get(f) != lq.get(f):
                            per_field[(fam, f)].add(n)
                            cards[fam].add(n)
                            print(
                                f"  {n} | {fam}[{i}] {lp.get('verb')} | {f}: {lp.get(f)} -> {lq.get(f)}"
                            )
            if x["waits"] != y["waits"]:
                other.append((n, "waits"))
            if x["labels"] != y["labels"]:
                # split: the boolean labels vs the outlet links / payoff waits listed under them
                bools = x["labels"][:3] != y["labels"][:3]
                other.append(
                    (
                        n,
                        "labels",
                        "BOOLEANS DIFFER"
                        if bools
                        else "only the outlet links' / payoff waits' facts",
                        x["labels"][:3],
                        y["labels"][:3],
                    )
                )
        print("loose/err", dict(loose))
        for (fam, f), ns in sorted(per_field.items()):
            print(f"FIELD {fam}.{f}: {len(ns)} cards")
        allc = set().union(*cards.values()) if cards else set()
        print(
            f"cards with a link field differing: {len(allc)}; per family { {k: len(v) for k, v in cards.items()} }"
        )
        print("ALL", sorted(allc))
        for o in other:
            print("OTHER", o)
    elif mode == "lanes":
        rx = re.compile(r"frozenset\(\{([^}]*)\}\)")

        def canon(x):
            if isinstance(x, str):
                return rx.sub(
                    lambda m: (
                        "frozenset({" + ", ".join(sorted(m.group(1).split(", "))) + "})"
                    ),
                    x,
                )
            if isinstance(x, list):
                return [canon(v) for v in x]
            if isinstance(x, dict):
                return {k: canon(v) for k, v in x.items()}
            return x

        a, b = json.load(open(A)), json.load(open(B))
        assert set(a) == set(b)
        raw = sum(a[n] != b[n] for n in a)
        changed = [n for n in a if canon(a[n]) != canon(b[n])]
        errs = sum("ERR" in json.dumps(a[n]) for n in a)
        print(
            f"cards {len(a)}; raw-unequal {raw}; unequal after frozenset canon {len(changed)} {changed[:20]}; cards with an ERR value {errs}"
        )
    elif mode == "needs":
        rx = re.compile(r"frozenset\(\{([^}]*)\}\)")

        def canon(s):
            return rx.sub(
                lambda m: (
                    "frozenset({" + ", ".join(sorted(m.group(1).split(", "))) + "})"
                ),
                s,
            )

        a, b = json.load(gzip.open(A, "rt")), json.load(gzip.open(B, "rt"))
        na = {canon(k): v for k, v in a["needs"].items()}
        nb = {canon(k): v for k, v in b["needs"].items()}
        print("needs", len(na), len(nb), "same keys", set(na) == set(nb))
        pages = sum(na[k]["page"] == nb.get(k, {}).get("page") for k in na)
        vals = sum(na[k]["values"] == nb.get(k, {}).get("values") for k in na)
        print(
            f"pages identical in full order: {pages}/{len(na)}; per-card values identical: {vals}/{len(na)}"
        )
        print(
            "page entries",
            sum(len(v["page"]) for v in na.values()),
            "computed",
            a["computed"],
            b["computed"],
        )
        ca = {c: sorted(map(canon, ks)) for c, ks in a["commanders"].items()}
        cb = {c: sorted(map(canon, ks)) for c, ks in b["commanders"].items()}
        print("commanders", len(ca), "per-commander need lists identical", ca == cb)
