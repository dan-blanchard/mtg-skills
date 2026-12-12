"""needs_merge.py <out.json.gz> <part> <part> ...: join the PART files that
``needs.py ... shard=I/N`` wrote into the one file a run with no shard writes. Refuses
parts that disagree on anything they share (the commanders' need lists, the cards computed,
the number of groups and of distinct needs, N), a missing or repeated shard, a need in two
parts, or a total of needs other than the distinct count."""

import gzip
import json
import sys

out_path, parts = sys.argv[1], sys.argv[2:]
docs = [json.load(gzip.open(p, "rt")) for p in parts]
first = docs[0]
n = first["shard"][1]
assert sorted(d["shard"][0] for d in docs) == list(range(n)) and all(
    d["shard"][1] == n for d in docs
), [d["shard"] for d in docs]
for d in docs[1:]:
    for k in ("commanders", "computed", "groups", "distinct"):
        assert d[k] == first[k], f"parts disagree on {k}"
needs = {}
for d in docs:
    assert not (set(d["needs"]) & set(needs)), "a need in two parts"
    needs.update(d["needs"])
assert len(needs) == first["distinct"], (len(needs), first["distinct"])
out = {
    "commanders": first["commanders"],
    "needs": needs,
    "computed": first["computed"],
    "entries": sum(d["entries"] for d in docs),
}
with gzip.open(out_path, "wt") as fh:  # kit v2: closed
    json.dump(out, fh, sort_keys=True, default=repr)
print(
    "merged needs",
    len(needs),
    "page entries",
    out["entries"],
    "from",
    n,
    "parts",
    flush=True,
)
