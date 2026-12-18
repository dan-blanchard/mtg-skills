"""``slice-kit measure compare <old.json> <new.json> [--rtol 1e-9] [--ignore KEY ...]``

Every numeric leaf by its path (a/b/0/c): how many compared, how many differ beyond rtol (relative to the larger
magnitude; an absolute 1e-12 floor), the 20 largest relative changes; non-numeric leaves that differ are listed.
--ignore KEY drops every leaf with KEY as a path component. Leaves present on one side only are counted and listed."""

import json


def leaves(o, p=()):
    if isinstance(o, dict):
        for k, v in o.items():
            yield from leaves(v, p + (str(k),))
    elif isinstance(o, list):
        for i, v in enumerate(o):
            yield from leaves(v, p + (str(i),))
    else:
        yield "/".join(p), p, o


def compare(old, new, rtol=1e-9, ignore=(), say=print):
    ig = set(ignore)
    load = lambda f: {
        k: v for k, p, v in leaves(json.load(open(f))) if not (ig & set(p))
    }
    o, n = load(old), load(new)
    isnum = lambda v: isinstance(v, (int, float)) and not isinstance(v, bool)
    cmp_n = 0
    diffs, other = [], []
    for k in sorted(o.keys() & n.keys()):
        x, y = o[k], n[k]
        if isnum(x) and isnum(y):
            cmp_n += 1
            d = abs(x - y)
            if d > max(rtol * max(abs(x), abs(y)), 1e-12):
                diffs.append((d / max(abs(x), abs(y)), k, x, y))
        elif x != y:
            other.append((k, x, y))
    say(f"numeric leaves compared: {cmp_n}; differing beyond rtol {rtol}: {len(diffs)}")
    for r, k, x, y in sorted(diffs, reverse=True)[:20]:
        say(f"  rel {r:.3g}  {k}: {x} -> {y}")
    say(f"non-numeric leaves that differ: {len(other)}")
    for k, x, y in other[:50]:
        say(f"  {k}: {str(x)[:80]!r} -> {str(y)[:80]!r}")
    only = sorted(o.keys() ^ n.keys())
    say(f"leaves on one side only: {len(only)}")
    for k in only[:20]:
        say(f"  {'old' if k in o else 'new'} only: {k}")
