"""needs_quick.py <out.json.gz> <baseline dir> <head dump dir> [format]: the QUICK need pages.

NOT a merge proof (see README-quick.md). It writes the file ``needs.py`` writes for the
same format, recomputing only what a change of a card's dumped values can move:

- the DIRTY cards: every card whose ``pool.json`` row (kit v2: with the removal floor's
  ``events`` and the card's basics), ``facts.jsonl.gz`` line or ``lanes.json`` row differs
  between the baseline (a FULL dump) and the head dump (``dump.sh ... quick``, already run),
  or that is on one side only (kit v2's tier b, ``poolx.json`` and ``linkvals.jsonl.gz``, is
  in full dumps only and not read here);
- every commander's list of needs, recomputed for ALL commanders (about 15 s);
- a DIRTY commander: its card is dirty, or its list of needs differs from the baseline's;
- a need recomputed IN FULL: a need the baseline does not hold, or a need of a dirty
  commander; every other need is PATCHED: the baseline's per-card rows of the clean cards
  are carried, the dirty cards' rows recomputed (a dirty card that no longer supplies the
  need drops off, a new one is added), and the page re-ordered over the patched rows.

No page logic is copied: this script parses ``needs.py`` (its bytes, beside this file)
and executes ``needs.py``'s OWN statements in one namespace: the whole prelude (pool,
cards, commanders, every commander's needs, the function groups, the output dict) as
written, the ``linked`` comprehension over the dirty cards only, and, per function group,
the loop body's own statements (``fvals``, ``rest``, ``vals``, ``lead``, ``sup``, ``tail``,
``page``, ``entries``, the output entry) with ``linked`` bound to the dirty cards (patched
needs) or to every linked card (full needs). The one thing put in between is the patch:
``vals`` is replaced by the baseline's clean rows plus the dirty rows before ``lead`` binds
it. ``linked`` in full (its count is the output's ``computed``) is read off the head's
``facts.jsonl.gz`` (its leave, death and body links, built by the same calls), checked on
the dirty cards against ``needs.py``'s own comprehension. The structure of ``needs.py`` is
asserted statement by statement: if it changes, this script refuses to run.

THE CLEAN-CARD SAMPLE (the review of 2026-12-12, change 2): a seeded sample of CLEAN linked
cards of the format (``QUICK_SAMPLE_SIZE``, default 300; ``QUICK_SAMPLE_SEED``, default
20261212; ``dump_quick.sh`` sets both and writes them into the QUICK stamp) is recomputed
through the very same statements as the dirty cards (the ``linked`` comprehension, ``fvals``,
``vals``), and each sampled card's row on every need the baseline holds is compared exactly
with the baseline's row (after the same JSON round trip). A clean card's row can only differ
when the code a page reads changed in a way no dump records (the blind spots), so ANY
difference makes the run "QUICK NOT VALID". The sampled cards' recomputed rows are the ones
written (they equal the baseline's when the sample passes). A ``SAMPLE`` line on stdout (and
the report's ``sample``) gives the seed, the cards, the rows compared and the cards that
differ.

A report ``quick-<format>.json`` beside the output names every dirty card (and why),
every dirty commander, the needs recomputed in full and patched, and the sample.

    (the kit's runner: _proof_kit.dump.run_worker) needs_quick.py <out.json.gz> <baseline dir> <head dump dir> [format]
"""

from __future__ import annotations

import ast
import gzip
import json
import os
import random
import sys
import time
from pathlib import Path

OUT, BASE, HEAD = sys.argv[1], sys.argv[2].rstrip("/"), sys.argv[3].rstrip("/")
FORMAT = sys.argv[4] if len(sys.argv) > 4 else "commander"
NEEDS_FILE = {"commander": "needs.json.gz", "historic_brawl": "needs-brawl.json.gz"}[
    FORMAT
]
NEEDS_PY = Path(__file__).resolve().parent / "needs.py"
SAMPLE_SEED = int(os.environ.get("QUICK_SAMPLE_SEED", "20261212"))
SAMPLE_SIZE = int(os.environ.get("QUICK_SAMPLE_SIZE", "300"))
T0 = time.time()


def say(*a):
    print("[quick]", *a, round(time.time() - T0), flush=True)


# ---------------------------------------------------------------- the dirty cards
def dirty_cards() -> tuple[dict[str, list[str]], set[str]]:
    """Every card whose dumped values differ, with the dumps it differs in; and the head's
    linked names (a leave, death or body link: ``needs.py``'s ``linked`` test)."""
    why: dict[str, list[str]] = {}
    a, b = json.load(open(f"{BASE}/pool.json")), json.load(open(f"{HEAD}/pool.json"))
    for n in set(a) | set(b):
        if a.get(n) != b.get(n):
            why.setdefault(n, []).append("pool")
    del a, b
    a, b = json.load(open(f"{BASE}/lanes.json")), json.load(open(f"{HEAD}/lanes.json"))
    for n in set(a) | set(b):
        if a.get(n) != b.get(n):
            why.setdefault(n, []).append("lanes")
    del a, b
    lines = {}
    for line in gzip.open(f"{BASE}/facts.jsonl.gz", "rt"):
        lines[json.loads(line)["name"]] = line
    linked = set()
    seen = set()
    for line in gzip.open(f"{HEAD}/facts.jsonl.gz", "rt"):
        row = json.loads(line)
        n = row["name"]
        seen.add(n)
        if lines.get(n) != line:  # sort_keys dumps: equal lines <=> equal rows
            why.setdefault(n, []).append("facts")
        for fam in ("leave", "death", "body"):
            if isinstance(row[fam], str):
                sys.exit(
                    f"REFUSED: head facts {fam} of {n} is {row[fam][:80]!r}: needs.py would fail"
                )
        if row["leave"] or row["death"] or row["body"]:
            linked.add(n)
    for n in set(lines) - seen:
        why.setdefault(n, []).append("facts")
    return why, linked


if os.path.exists(f"{BASE}/QUICK") or not os.path.exists(f"{BASE}/DONE"):
    sys.exit(f"REFUSED: the baseline {BASE} is not a finished full dump")
for stamp in ("DATA", "KITHASH"):
    sa = open(f"{BASE}/{stamp}").read().strip()
    sb = open(f"{HEAD}/{stamp}").read().strip().removeprefix("QUICK-not-a-full-dump:")
    if sa != sb:
        sys.exit(
            f"REFUSED: {stamp} differs between the baseline ({sa}) and the head ({sb})"
        )
WHY, LINKED_NAMES = dirty_cards()
say("dirty cards (whole pool)", len(WHY))

# ---------------------------------------------------------------- needs.py, statement by statement
SRC = NEEDS_PY.read_text()
MOD = ast.parse(SRC, filename=str(NEEDS_PY))
body = MOD.body


def code(nodes):
    return compile(ast.Module(body=list(nodes), type_ignores=[]), str(NEEDS_PY), "exec")


def find(pred, nodes, what):
    hits = [i for i, s in enumerate(nodes) if pred(s)]
    if len(hits) != 1:
        sys.exit(f"REFUSED: needs.py has changed: {what} found {len(hits)} times")
    return hits[0]


def assigns(name):
    return lambda s: (
        isinstance(s, ast.Assign)
        and any(isinstance(t, ast.Name) and t.id == name for t in s.targets)
    )


i_linked = find(assigns("linked"), body, "the linked assignment")
i_loop = find(
    lambda s: (
        isinstance(s, ast.For)
        and ast.unparse(s.iter) == "enumerate(sorted(groups.items()))"
    ),
    body,
    "the group loop",
)
i_dump = (
    find(  # kit v2: needs.py writes its output in a ``with gzip.open(OUT, ...)`` block
        lambda s: (
            isinstance(s, ast.With)
            and ast.unparse(s.items[0].context_expr).startswith("gzip.open(OUT,")
            and len(s.body) == 1
            and ast.unparse(s.body[0]).startswith("json.dump(out,")
        ),
        body,
        "the json.dump in a with block",
    )
)
assert i_linked < i_loop < i_dump, (i_linked, i_loop, i_dump)
loop = body[i_loop]
lb = loop.body
expect_loop = ["If", "Assign", "Assign", "For", "For", "If"]
if [type(s).__name__ for s in lb] != expect_loop or ast.unparse(
    lb[1]
) != "need0 = members[0][1]":
    sys.exit("REFUSED: needs.py has changed: the group loop's body")
member_loop = lb[4]
mb = member_loop.body
expect_member = [
    "Assign",
    "Assign",
    "For",
    "FunctionDef",
    "Assign",
    "Assign",
    "Assign",
    "AugAssign",
    "Assign",
]
names = [
    ast.unparse(s.targets[0]) if isinstance(s, ast.Assign) else getattr(s, "name", "")
    for s in mb
]
if (
    [type(s).__name__ for s in mb] != expect_member
    or ast.unparse(member_loop.target) != "(key, need)"
    or names[:2] != ["rest", "vals"]
    or names[3:7] != ["lead", "sup", "tail", "page"]
    or names[8] != "out['needs'][key]"
):
    sys.exit("REFUSED: needs.py has changed: the per-need body")

ns: dict = {"__name__": "needs_quick_exec", "__file__": str(NEEDS_PY)}
sys.argv = [
    str(NEEDS_PY),
    OUT + ".partial",
    FORMAT,
]  # needs.py reads OUT and FORMAT from argv
exec(
    code(body[:i_linked]), ns
)  # the prelude: pool, cards, commanders, every commander's needs

# ``linked``: needs.py's own comprehension over the dirty cards; in full from the head's facts
cards = ns["cards"]
legal_names = {c["name"] for c in cards}
dirty_legal = [c for c in cards if c["name"] in WHY]
# the clean-card sample: clean linked cards of this format, by the fixed seed, over the
# names in needs.py's own card order; recomputed beside the dirty cards (below)
clean_linked = [
    c["name"] for c in cards if c["name"] in LINKED_NAMES and c["name"] not in WHY
]
sample_names = set(
    random.Random(SAMPLE_SEED).sample(clean_linked, min(SAMPLE_SIZE, len(clean_linked)))
)
recompute = [c for c in cards if c["name"] in WHY or c["name"] in sample_names]
ns["cards"] = recompute
exec(code([body[i_linked]]), ns)
linked_recompute = ns[
    "linked"
]  # the dirty cards' and the sample's, by needs.py's comprehension
ns["cards"] = cards
check = {c["name"] for c in linked_recompute}
from_facts = {c["name"] for c in recompute if c["name"] in LINKED_NAMES}
if check != from_facts:
    sys.exit(
        f"REFUSED: linked from facts and from needs.py disagree on {sorted(check ^ from_facts)[:10]}"
    )
linked_dirty = [c for c in linked_recompute if c["name"] in WHY]
linked_full = [c for c in cards if c["name"] in LINKED_NAMES]
dirty_names = {c["name"] for c in dirty_legal}
recomputed_names = dirty_names | sample_names  # rows never carried from the baseline
ns["linked"] = linked_full
say(
    "format",
    FORMAT,
    "legal dirty cards",
    len(dirty_legal),
    "of which linked",
    len(linked_dirty),
    "linked in full",
    len(linked_full),
)
say(
    "sample",
    FORMAT,
    "seed",
    SAMPLE_SEED,
    "clean linked cards",
    len(sample_names),
    "of",
    len(clean_linked),
)

exec(code(body[i_linked + 1 : i_loop]), ns)  # print, fkey, groups, out, entries

base = json.load(gzip.open(f"{BASE}/{NEEDS_FILE}", "rt"))
say("baseline pages loaded", len(base["needs"]))
per_commander = ns["per_commander"]
dirty_commanders = sorted(
    c["name"]
    for c in ns["commanders"]
    if c["name"] in WHY
    or per_commander.get(c["name"]) != base["commanders"].get(c["name"])
)
full_keys = {k for k in ns["distinct"] if k not in base["needs"]}
new_keys = set(full_keys)
for name in dirty_commanders:
    full_keys.update(per_commander.get(name, ()))
say(
    "dirty commanders",
    len(dirty_commanders),
    "needs in full",
    len(full_keys),
    "of",
    len(ns["distinct"]),
    "new",
    len(new_keys),
)

c_head = code(lb[1:4])  # need0, fvals, fvals over linked
c_print = code([lb[5]])
c_rows = code(mb[0:3])  # rest, vals, vals over linked
c_page = code(mb[3:])  # lead, sup, tail, page, entries, the output entry


def as_json(rows):
    """The dirty rows in the types a baseline row has after its JSON round trip, so a
    patched page orders one kind of value (needs.py writes them with default=repr)."""
    return json.loads(json.dumps(rows, sort_keys=True, default=repr))


patched = []
sample_rows = 0  # (need, sampled card) pairs compared: a row on either side
sample_diff: dict[str, list[str]] = {}  # sampled card -> the needs its row differs on
for n, (gk, members) in enumerate(sorted(ns["groups"].items())):
    any_full = any(k in full_keys for k, _ in members)
    ns.update(
        n=n,
        gk=gk,
        members=members,
        linked=linked_full if any_full else linked_recompute,
    )
    exec(c_head, ns)
    for key, need in members:
        full = key in full_keys
        ns.update(key=key, need=need, linked=linked_full if full else linked_recompute)
        exec(c_rows, ns)
        if key in base["needs"]:  # the sample against the baseline's rows, exactly
            bvals = base["needs"][key]["values"]
            hvals = as_json({s: ns["vals"][s] for s in sample_names if s in ns["vals"]})
            for s in sample_names:
                if s in bvals or s in hvals:
                    sample_rows += 1
                    if bvals.get(s) != hvals.get(s):
                        sample_diff.setdefault(s, []).append(key)
        if not full:
            rows = {
                k: v
                for k, v in base["needs"][key]["values"].items()
                if k not in recomputed_names
            }
            rows.update(as_json(ns["vals"]))
            ns["vals"] = rows
            patched.append(key)
        exec(c_page, ns)
    exec(c_print, ns)
del base
ns["linked"] = linked_full
exec(
    code(body[i_loop + 1 :]), ns
)  # entries, the json.dump to OUT.partial, the closing print
os.replace(OUT + ".partial", OUT)

report = {
    "format": FORMAT,
    "baseline": BASE,
    "head": HEAD,
    "dirty_cards": {n: WHY[n] for n in sorted(WHY)},
    "dirty_legal": len(dirty_legal),
    "dirty_linked": len(linked_dirty),
    "dirty_commanders": dirty_commanders,
    "needs_full": sorted(full_keys),
    "needs_new": sorted(new_keys),
    "needs_patched": len(patched),
    "needs": len(ns["distinct"]),
    "seconds": round(time.time() - T0),
    "sample": {
        "seed": SAMPLE_SEED,
        "size": SAMPLE_SIZE,
        "cards": sorted(sample_names),
        "rows_compared": sample_rows,
        "differ": {s: sample_diff[s] for s in sorted(sample_diff)},
    },
}
json.dump(
    report,
    open(Path(OUT).parent / f"quick-{FORMAT}.json", "w"),
    indent=0,
    sort_keys=True,
)
say(
    "quick done",
    FORMAT,
    "dirty cards",
    len(WHY),
    "dirty commanders",
    len(dirty_commanders),
    "full",
    len(full_keys),
    "patched",
    len(patched),
)
# read by dump_quick.sh into the QUICK stamp: one line, names joined by " | " (names hold commas)
print(
    f"SAMPLE {FORMAT} seed={SAMPLE_SEED} cards={len(sample_names)} rows={sample_rows} "
    f"differ={len(sample_diff)} names={' | '.join(sorted(sample_diff)[:3])}",
    flush=True,
)
