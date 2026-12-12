"""Per-deck swap diff between two misses.json runs, with the pages behind each
changed add (the theme/job pages whose recorded head holds the card).

    python3 diffswaps.py A.json B.json [--keys k1,k2,...] > out.txt
    precon-score diff A.json B.json [--keys k1,k2,...]

A = before, B = after. For each deck: swaps only in A (-) and only in B (+),
each "+" add with the labels of the B pages holding it (and its position),
each "-" add with the labels of the A pages holding it. Labels containing one
of --keys are starred. The last line, ``TOTAL {...}``, counts the changed pairs,
adds and cuts over every deck (``precon-score`` prints it per set).

Moved here from the scoring folder (ADR-0072); the lines it prints are unchanged.
"""
import collections
import json
import sys


def where(run, name, keys=(), limit=4):
    hits = []
    for p in run.get("pages", []):
        if name in p["head"]:
            hits.append((p["head"].index(name), p["kind"], p["label"]))
    hits.sort()
    out = []
    for pos, kind, label in hits[:limit]:
        lab = label if len(label) < 90 else label[:87] + "..."
        star = "*" if any(k in label for k in keys) else ""
        out.append(f"{star}{kind}:{lab}@{pos}")
    return "; ".join(out) or "(no recorded page head)"


def hits(run, side):
    return {g for g, why in run[side] if why in ("cut", "added")}


def diff(A, B, keys=()):
    """The lines the script prints for runs ``A`` (before) and ``B`` (after)."""
    lines = []
    tot = collections.Counter()
    for deck in sorted(set(A) | set(B)):
        a, b = A.get(deck), B.get(deck)
        if a is None or b is None:
            lines.append(f"## {deck}: only in {'A' if b is None else 'B'}")
            continue
        sa = {(s[1], s[2]) for s in a["swaps"]}
        sb = {(s[1], s[2]) for s in b["swaps"]}
        ia = {(s[1], s[2]): s for s in a["swaps"]}
        ib = {(s[1], s[2]): s for s in b["swaps"]}
        gone, new = sa - sb, sb - sa
        adds_a = {s[2] for s in a["swaps"]}; adds_b = {s[2] for s in b["swaps"]}
        cuts_a = {s[1] for s in a["swaps"]}; cuts_b = {s[1] for s in b["swaps"]}
        gc_a, gc_b = hits(a, "cuts"), hits(b, "cuts")
        ga_a, ga_b = hits(a, "adds"), hits(b, "adds")
        tot["changed_pairs"] += len(new)
        tot["changed_adds"] += len(adds_b - adds_a)
        tot["changed_cuts"] += len(cuts_b - cuts_a)
        if not gone and not new:
            continue
        lines.append(f"## {deck}: swaps {len(sa)}->{len(sb)}, pairs -{len(gone)} +{len(new)}; "
              f"adds -{len(adds_a - adds_b)} +{len(adds_b - adds_a)}; cuts -{len(cuts_a - cuts_b)} +{len(cuts_b - cuts_a)}; "
              f"guide cuts {len(gc_a)}->{len(gc_b)} (lost {sorted(gc_a - gc_b)} won {sorted(gc_b - gc_a)}); "
              f"guide adds {len(ga_a)}->{len(ga_b)} (lost {sorted(ga_a - ga_b)} won {sorted(ga_b - ga_a)})")
        for p in sorted(gone, key=str):
            s = ia[p]
            flag = " [add kept, recut]" if s[2] in adds_b else ""
            lines.append(f"  - {s[0]}: {s[1]} -> {s[2]}{flag} | {s[3][:90]} | A pages: {where(a, s[2], keys)}")
        for p in sorted(new, key=str):
            s = ib[p]
            flag = " [add was in A]" if s[2] in adds_a else ""
            lines.append(f"  + {s[0]}: {s[1]} -> {s[2]}{flag} | {s[3][:90]} | B pages: {where(b, s[2], keys)}")
    lines.append(f"TOTAL {dict(tot)}")
    return lines


def main(argv):
    a_path, b_path = argv[1], argv[2]
    keys = []
    if "--keys" in argv:
        keys = argv[argv.index("--keys") + 1].split(",")
    A, B = json.load(open(a_path)), json.load(open(b_path))
    for line in diff(A, B, keys):
        print(line)


if __name__ == "__main__":
    main(sys.argv)
