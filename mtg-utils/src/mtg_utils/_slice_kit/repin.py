"""``slice-kit repin``: bring failing test values up to date from the code, keeping each
test's form.

After a board input changed: runs the named tests (default all of ``tests/mtg-utils``)
with a capture plugin (``probes/repin_plugin.py``), reads each failing assert's REAL values
and rewrites the expected literal in its own form: ``pytest.approx(lit, ...)`` keeps its
tolerance and gets enough digits; an exact ``== lit`` stays exact; ``lo <= v <= hi`` keeps
its relative width around the new value (a centred ``c - w <= v <= c + w`` its width); the
literal may sit in the assert or in the test's parametrize rows. Adds the marker as a
trailing comment on each edited line. A literal shared with a case that passes, or that
two cases want differently, a parametrize list another test function also reads, a row
whose value a second assert reads that this round did not check, a helper whose body does
not say which argument is the expected one, a computed expected value, an unknown form:
LISTED (reason in the table), never guessed. A test or a row marked ``xfail`` pins a value the
code does not give yet: it is named and left alone, for today's value there is a known fault. ``--dry-run`` writes no test file.
``--rounds N`` re-runs the touched files to reach asserts behind a first failure. Run
``ruff format`` on the files afterwards. No network; an empty HOME and cache per run.
"""

import collections
import glob
import io
import json
import os
import shutil
import subprocess
import tempfile
import tokenize
from pathlib import Path

from mtg_utils._slice_kit import isolation

PROBES = isolation.PROBES
EXPECTED = "expected to fail"  # how ``probes/repin_plugin.py`` begins an xfail's reason


def run_tests(W, repo, targets, out):
    tmp = tempfile.mkdtemp(prefix="repin-home-")
    env = isolation.env(Path(tmp), Path(tmp) / "cache")
    # the worktree's OWN code first: its tests must import its modules, never those of the
    # checkout the kit runs from
    env.update(
        PYTHONPATH=os.pathsep.join([f"{W}/mtg-utils/src", str(PROBES)]), REPIN_OUT=out
    )
    for x in (out, out + ".counts"):
        if os.path.exists(x):
            os.remove(x)
    r = subprocess.run(
        [
            *isolation.pytest_cmd(repo),
            *targets,
            "-q",
            "-p",
            "repin_plugin",
            "-p",
            "no:cacheprovider",
            "--tb=short",
        ],
        cwd=W + "/mtg-utils",
        env=env,
        capture_output=True,
        text=True,
    )
    shutil.rmtree(tmp, ignore_errors=True)
    tail = r.stdout.strip().splitlines()[-1:] or r.stderr.strip().splitlines()[-3:]
    return (
        tail[0] if tail else "",
        [json.loads(l) for l in open(out)] if os.path.exists(out) else [],
        {tuple(k[:-1]): k[-1] for k in json.load(open(out + ".counts"))}
        if os.path.exists(out + ".counts")
        else {},
    )


def plan(W, recs, counts):
    """-> (sites: key -> dict(edit, nodes, test rows), listed: [(nodeid, why)])"""
    listed, bysite = [], collections.defaultdict(list)
    for r in recs:
        if r["status"] != "plan":
            listed.append((r["nodeid"], r["why"]))
            continue
        for e in r["edits"]:
            bysite[(r["file"], e["line"], e["col"])].append((r, e))
    sites, nodes_of = {}, {}
    bad = {n for n, _ in listed}
    for k, lst in bysite.items():
        news = {e["new"] for _, e in lst}
        e0 = lst[0][1]
        nodes = {r["nodeid"] for r, _ in lst}
        total = counts.get((k[0], e0["func"], *e0["shared"]), len(nodes))
        if len(news) > 1:
            why = f"site {os.path.basename(k[0])}:{k[1]} wants {len(news)} different values (cases disagree)"
        elif len(nodes) < total:
            why = f"literal at {os.path.basename(k[0])}:{k[1]} is shared with {total - len(nodes)} case(s) that pass"
        else:
            sites[k], nodes_of[k] = (e0, lst), nodes
            continue
        for n in nodes:
            if n not in bad:
                bad.add(n)
                listed.append((n, why))
    changed = True
    while (
        changed
    ):  # a test half-rewritten, or a site shared with a listed test, is listed whole
        changed = False
        for k in list(sites):
            if nodes_of[k] & bad:
                for n in nodes_of[k] - bad:
                    bad.add(n)
                    listed.append((n, "shares a literal with a listed test"))
                del sites[k]
                changed = True
    rows = []
    for k, (e0, lst) in sites.items():
        for r, e in lst:
            rows.append(
                (
                    os.path.relpath(k[0], W),
                    r["nodeid"].split("::", 1)[-1],
                    k[1],
                    r["form"],
                    e["old"],
                    e["new"],
                    k,
                    e["val"],
                )
            )
    return {k: v[0] for k, v in sites.items()}, rows, listed


def apply(sites, marker):
    byf = collections.defaultdict(list)
    for (f, ln, col), e in sites.items():
        byf[f].append((ln, col, e))
    for f, ed in byf.items():
        lines = open(f, encoding="utf-8").read().split("\n")
        for ln, col, e in sorted(ed, key=lambda t: (-t[0], -t[1])):
            b = lines[ln - 1].encode()
            lines[ln - 1] = (b[:col] + e["new"].encode() + b[e["end"] :]).decode()
        text = "\n".join(lines)
        cm = {}
        for t in tokenize.generate_tokens(io.StringIO(text).readline):
            if t.type == tokenize.COMMENT:
                cm[t.start[0]] = t.start[1]
        lines = text.split("\n")
        for ln in {ln for ln, _, _ in ed}:
            if marker in lines[ln - 1]:
                continue
            lines[ln - 1] = lines[ln - 1] + (
                "  ; " + marker.lstrip("# ") if ln in cm else "  " + marker
            )
        open(f, "w", encoding="utf-8").write("\n".join(lines))


def repin(
    repo,
    worktree,
    marker,
    only=(),
    files_from=None,
    dry_run=False,
    rounds=1,
    table="",
    say=print,
):
    W = os.path.abspath(worktree)
    TESTS = W + "/tests/mtg-utils"
    files = []
    if files_from:
        files += [ln.strip() for ln in open(files_from) if ln.strip()]
    for g in only:
        files += sorted(glob.glob(g if os.path.isabs(g) else f"{TESTS}/{g}"))
    if not files:
        files = [TESTS]
    marker = marker if marker.lstrip().startswith("#") else "# " + marker
    os.makedirs(os.path.dirname(table), exist_ok=True)
    total_rows, L = [], {}
    targets = files
    for rnd in range(1, rounds + 1):
        out = os.path.join(tempfile.gettempdir(), f"repin-{os.getpid()}.jsonl")
        summary, recs, counts = run_tests(W, repo, targets, out)
        sites, rows, listed = plan(W, recs, counts)
        say(
            f"round {rnd}: {summary}; {len(recs)} failing; {len(sites)} literal sites to rewrite; {len(listed)} listed"
        )
        total_rows += rows
        for r in rows:
            L.pop(r[1] if "::" in r[1] else r[1], None)
        for n, why in listed:
            L[n.split("::", 1)[-1]] = why
        if dry_run or not sites:
            break
        apply(sites, marker)
        targets = sorted({k[0] for k in sites})
        for x in (out, out + ".counts"):
            if os.path.exists(x):
                os.remove(x)

    total_listed = sorted(L.items())
    with open(table, "w") as fh:
        fh.write("file\ttest\tline\tform\told\tnew\tratio\n")
        for f, t, ln, form, old, new, k, val in total_rows:
            try:
                ratio = f"{float(new) / float(old):.4g}"
            except (ValueError, ZeroDivisionError):
                ratio = ""
            fh.write(
                f"{os.path.basename(f)}\t{t}\t{ln}\t{form}\t{old}\t{new}\t{ratio}\n"
            )
        for n, why in total_listed:
            fh.write(f"LISTED\t{n}\t\t\t\t\t{why}\n")
    sites_n = len({(r[0], r[2]) for r in total_rows})
    byform = collections.Counter(r[3] for r in total_rows)
    tests_n = len({r[1] for r in total_rows})
    say(
        f"{'WOULD REWRITE' if dry_run else 'REWROTE'}: {sites_n} literal sites covering {tests_n} failing tests; by form "
        + ", ".join(f"{k} {v}" for k, v in sorted(byform.items()))
    )
    why = collections.Counter(
        w.split(":")[0][:60] if "shared" not in w else "shared with a passing case"
        for _, w in total_listed
    )
    say(
        f"LISTED (not rewritten): {len(total_listed)} tests"
        + "".join(f"\n  {v:4} {k}" for k, v in why.most_common(8))
    )
    waiting = [n for n, w in total_listed if w.startswith(EXPECTED)]
    if waiting:
        say(f"{EXPECTED} (xfail), left alone: " + ", ".join(waiting))
    say(f"table: {table}")
    return 0
