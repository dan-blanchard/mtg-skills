"""``proof-kit verdict <base-dir> <head-dir>`` (the installed kit's ``verdict.py``, ported
line for line: the same comparisons and the same printed lines): two dump.sh folders compared; says what moved and
whether anything THE TUNER READS moved (the removal number on either side, the removal and
wipe row answers, the token count, lanes, commander need pages on the Commander and the
Historic Brawl boards). The card-draw and mana numbers have no reader outside
_analysis/links/.

Comparisons are RAW (dump.sh fixes PYTHONHASHSEED, so set order is the same on both sides).
The last line is the verdict a scoring run is decided on. It is one of:
  VERDICT: nothing the tuner reads moved (no scoring run needed)
  VERDICT: TUNER-READ VALUES MOVED (scoring run needed): ...
  VERDICT: PROOF NOT VALID: ...      (a dump missing or failed, the two sides not comparable,
                                      a loose or errored link, a table row not ok)
Changes after the kit's code review of 2026-12-04 (K2 to K7): raw comparison, key sets
compared both ways, loose links / errors / table-scan failures and a kit or card-data
mismatch all reach the verdict line.
Changes after the second check (the verification of phase C part one's fix round,
2026-12-04): a value key missing on BOTH sides, an ERR in lanes on either side, and the table
scan's own anomalies (errors, pair atoms, closure-neither atoms, a row missing from the scan,
an unexplained atom the base does not also have) reach the verdict line too.
The in-repo kit (2026-12-14): a side whose SRCHASH is missing, empty or the hash of no
file makes the proof not valid (a dump of a source that did not exist).
Kit v2 (2026-12-12, drafts/brief-kit-v2.md). Tier a, in every dump: ``events`` per board in
pool.json (the removal floor's per-card value, which the tuner reads: a move is a tuner-read
move) and each card's basics (``card``: type line, mana value, formats). Tier b, in FULL
dumps only: ``poolx.json`` (the removal number as the need reads call it, ``any`` and
``<side>_dies`` / ``<side>_blinks``: read by the need pages, which are compared below, so
printed and not counted again) and ``linkvals.jsonl.gz`` (each counted link's own number,
the pieces of numbers compared above: printed; a loose or errored read makes the proof not
valid, as in the facts). A side that lacks them (a quick dump, or a dump made before v2) is
said plainly ("not in head (quick)" ...) and is NOT a difference; where NEITHER side holds a
value (two dumps made before v2: events; no full v2 dump on either side: tier b) it is NOT
CHECKED, said on its line and at the end of the VERDICT line (" || NOT CHECKED: ..."). A QUICK dump on
either side (a QUICK stamp, or a quick KITHASH) is said FIRST and LAST: a quick dump is no
merge proof (the VERDICT line stays the last but one; verdict_quick.sh reads it by its head).
"""

from __future__ import annotations

import collections
import gzip
import json
import os
import re

from mtg_utils._proof_kit.dump import empty_srchash

TUNER = {"theirs", "yours", "bodies", "removal_row", "wipe_row", "events"}
NEED_READ = {
    "any",
    "theirs_dies",
    "yours_dies",
    "any_dies",
    "theirs_blinks",
    "yours_blinks",
    "any_blinks",
}
BOARDS = ("limited", "brawl", "commander")
POOL_KEYS = {"limited", "brawl", "commander", "facts", "legal"}
VALUE_KEYS = {"theirs", "yours", "bodies", "removal_row", "wipe_row", "mana", "gained"}
V2_POOL_KEYS = {"card"}
V2_VALUE_KEYS = {"events"}
QUICK_MARK = "QUICK-not-a-full-dump:"
FACT_KEYS = {
    "name",
    "legal",
    "body",
    "death",
    "draw",
    "labels",
    "leave",
    "mana",
    "waits",
}
# facts the registry gives (``workers/facts.py``): a side may hold them or not (a tree
# without the family, or a dump of an older kit); a key held on one side only is
# "not compared", never a difference and never invalid
OPTIONAL_FACT_KEYS = {"boost", "protection"}
VALUES_FILE = "values.jsonl.gz"


def _figure_cells(rows):
    """One card's rows of one family: ``{(board, part, unit, n): (value, status, info,
    words)}`` for the figures (``n``: the figure's place among equals, so a repeated
    part still compares) and the set of ``(board, word)`` the family leaves at 0."""
    seen = collections.Counter()
    cells, left = {}, set()
    for board, _fam, part, unit, value, status, info, words in rows:
        if value is None:
            left.add((board, words))
            continue
        key = (board, part, unit)
        cells[(*key, seen[key])] = (value, status, info, words)
        seen[key] += 1
    return cells, left


def family_values(ra, rb):
    """The FAMILY VALUES comparison of two dumps' ``values.jsonl.gz`` rows (lists of the
    per-card lines, same cards in the same order): per family, the cards that moved, the
    cells that moved, the figures gained or lost, the statuses and the words that changed,
    and the cards whose readout raised on either side."""
    per = collections.defaultdict(lambda: collections.defaultdict(set))
    cells_moved = collections.Counter()
    errors = {"base": set(), "head": set()}
    for x, y in zip(ra, rb, strict=True):
        n = x["name"]
        for side, row in (("base", x), ("head", y)):
            if row["errors"]:
                errors[side].add(n)
        by = {}
        for side, row in (("a", x), ("b", y)):
            fams = collections.defaultdict(list)
            for r in row["rows"]:
                fams[r[1]].append(r)
            by[side] = fams
        for fam in sorted(set(by["a"]) | set(by["b"])):
            ca, la = _figure_cells(by["a"].get(fam, ()))
            cb, lb = _figure_cells(by["b"].get(fam, ()))
            for key in set(ca) | set(cb):
                if key not in cb:
                    per[fam]["lost a figure"].add(n)
                    cells_moved[fam] += 1
                elif key not in ca:
                    per[fam]["gained a figure"].add(n)
                    cells_moved[fam] += 1
                else:
                    (va, sa, _ia, wa), (vb, sb, _ib, wb) = ca[key], cb[key]
                    if va != vb:
                        per[fam]["moved"].add(n)
                        cells_moved[fam] += 1
                    if sa != sb:
                        per[fam]["changed status"].add(n)
                    if wa != wb:
                        per[fam]["changed word"].add(n)
            if la != lb:
                per[fam]["changed word"].add(n)
    return per, cells_moved, errors


# A need's key holds the repr of its records whole, so a record that gains a field at its
# default renames every key, and pages that are all there stand "on one side only".
_FIELD = re.compile(r"\s*(\w+)=")


def _arguments(text):
    """``(type, field, value, start, end)`` of each ``field=value`` of each repr in
    ``text``; ``start:end`` is what to cut to take it out, its comma too."""
    open_: list[list] = []  # [name, where the argument begins, is it a later one]
    i, n = 0, len(text)
    while i < n:
        c = text[i]
        if c in "'\"":
            i += 1
            while i < n and text[i] != c:
                i += 2 if text[i] == "\\" else 1
        elif c in "([{":
            at = i
            while c == "(" and at and (text[at - 1].isalnum() or text[at - 1] == "_"):
                at -= 1
            open_.append([text[at:i], i + 1, False])
        elif c in ",)]}" and open_:
            name, at, later = open_[-1]
            if name and (m := _FIELD.match(text, at, i)):
                # the first field takes its own comma and space, not the one before
                cut = (at - 1, i) if later else (at, i + 2 if c == "," else i)
                yield name, m[1], text[m.end() : i], *cut
            if c == ",":
                open_[-1] = [name, i + 1, True]
            else:
                open_.pop()
        i += 1


def _strings(value, change):
    if isinstance(value, str):
        return change(value)
    if isinstance(value, list):
        return [_strings(v, change) for v in value]
    if isinstance(value, dict):
        return {k: _strings(v, change) for k, v in value.items()}
    return value


def _fields(keys):
    """What the keys' records know: each type's fields, each with the values it has."""
    held: dict[tuple[str, str], set[str]] = collections.defaultdict(set)

    def note(text):
        for name, field, value, _start, _end in _arguments(text):
            held[(name, field)].add(value)
        return text

    for key in keys:
        _strings(json.loads(key), note)
    return held


def _without(key, gone):
    def cut(text):
        spans = sorted((s, e) for t, f, _v, s, e in _arguments(text) if (t, f) in gone)
        out, done = [], 0
        for start, end in spans:
            if start >= done:  # else it lies in one that is already cut
                out.append(text[done:start])
                done = end
        return "".join(out) + text[done:]

    return json.dumps(_strings(json.loads(key), cut))


def _renamed(a, b):
    """The two need dumps with each field that only one side's keys know, and that has one
    value wherever it stands, taken out of that side's keys; and what was said of it."""
    sides = [a, b]
    known = [_fields(side["needs"]) for side in sides]
    said = []
    for at, word in enumerate(("base", "head")):
        types = {t for t, _ in known[1 - at]}
        gone = {
            k: next(iter(values))
            for k, values in known[at].items()
            if k not in known[1 - at] and k[0] in types and len(values) == 1
        }
        if not gone:
            continue
        side = sides[at]
        names = {key: _without(key, gone) for key in side["needs"]}
        fields = ", ".join(f"{t}.{f}={v}" for (t, f), v in sorted(gone.items()))
        if len(set(names.values())) < len(names):
            said.append(f"{fields} ({word} only) left in: without it two keys are one")
            continue
        sides[at] = {
            **side,
            "needs": {names[k]: v for k, v in side["needs"].items()},
            "commanders": {
                c: [names.get(k, k) for k in keys]
                for c, keys in side["commanders"].items()
            },
        }
        changed = sum(k != v for k, v in names.items())
        said.append(f"{fields} ({word} only) taken out of {changed} need keys")
    return sides[0], sides[1], said


def _came_and_left(na, nb):
    """The cards that came to a page or left one, the twenty with the most pages."""
    came, left = collections.Counter(), collections.Counter()
    for k in set(na) & set(nb):
        was, now = set(na[k]["page"]), set(nb[k]["page"])
        came.update(now - was)
        left.update(was - now)
    total = came + left
    most = sorted(total, key=lambda c: (-total[c], c))[:20]
    told = "; ".join(f"{c} (came to {came[c]}, left {left[c]})" for c in most)
    return f"{len(total)} cards came to a page or left one: {told}" if total else ""


def verdict(base: str, head: str) -> None:
    """Print the comparison of two dump folders, ending with the VERDICT line."""
    A, B = base.rstrip("/"), head.rstrip("/")
    tuner_moved, invalid = [], []
    not_checked = []  # kit v2: values neither side holds (both dumps made before v2, or no tier b)

    def stamp(d, name):
        p = f"{d}/{name}"
        return open(p).read().strip() if os.path.exists(p) else None

    quick = [
        os.path.basename(side)
        for side in (A, B)
        if os.path.exists(f"{side}/QUICK")
        or (stamp(side, "KITHASH") or "").startswith(QUICK_MARK)
    ]
    QUICK_BANNER = (
        f"=== QUICK DUMP ({', '.join(quick)}): need pages recomputed for changed cards only; "
        "a quick dump is NO MERGE PROOF (one full dump.sh run is the gate before every merge) ==="
    )
    if quick:
        print(QUICK_BANNER)
    for side in (A, B):
        if not os.path.exists(f"{side}/DONE"):
            invalid.append(
                f"{os.path.basename(side)} has no DONE (dump unfinished or failed)"
            )
    for side in (A, B):  # the in-repo kit: a dump of no source tree compares as nothing
        if empty_srchash(stamp(side, "SRCHASH")):
            invalid.append(
                f"{os.path.basename(side)}'s SRCHASH is missing, empty or the hash of no "
                "file (the dump ran on no source tree)"
            )
    for name in ("KITHASH", "DATA"):
        a, b = stamp(A, name), stamp(B, name)
        if a is None or b is None or a != b:
            invalid.append(
                f"{name} differs or is missing ({a} vs {b}): the two sides were not dumped by the same kit over the same card data"
            )

    a, b = json.load(open(f"{A}/pool.json")), json.load(open(f"{B}/pool.json"))
    if set(a) != set(b):
        invalid.append(f"pool card sets differ by {len(set(a) ^ set(b))}")

    def pool_version(side):
        """2 where every card carries v2's keys and cells, 1 where none does; None (a fault)
        where some do, or where a card lacks a value either version has or carries one neither
        knows."""
        v2 = [
            set(v) == POOL_KEYS | V2_POOL_KEYS
            and all(set(v[x]) == VALUE_KEYS | V2_VALUE_KEYS for x in BOARDS)
            for v in side.values()
        ]
        v1 = [
            set(v) == POOL_KEYS and all(set(v[x]) == VALUE_KEYS for x in BOARDS)
            for v in side.values()
        ]
        return 2 if all(v2) else (1 if all(v1) else None)

    va, vb = pool_version(a), pool_version(b)
    if va is None or vb is None:
        invalid.append(
            f"pool: cards {'(base)' if va is None else ''}{'(head)' if vb is None else ''} lack a value this script expects, or carry one it does not know, or mix the kit's two versions"
        )
    if va == 1 and vb == 1:
        print(
            "NUMBERS: events (the removal floor's, which the tuner reads) and card basics: not in base and head (dumps made before kit v2): NOT CHECKED"
        )
        not_checked.append("events and card basics (dumps made before kit v2)")
    elif va == 1 and vb == 2:
        print(
            "NUMBERS: kit v2's events and card basics: not in base (a dump made before kit v2): compared on the cells both hold"
        )
    elif va == 2 and vb == 1:
        print(
            "NUMBERS: kit v2's events and card basics: not in head (a dump made before kit v2): compared on the cells both hold"
        )
    per = collections.defaultdict(set)
    cells = 0
    basics = set()
    for n in sorted(set(a) & set(b)):
        for board in BOARDS:
            ka, kb = a[n][board], b[n][board]
            for k in set(ka) & set(kb):
                cells += 1
                if ka[k] != kb[k]:
                    per[k].add(n)
        if "card" in a[n] and "card" in b[n] and a[n]["card"] != b[n]["card"]:
            basics.add(n)
    print(
        f"NUMBERS: {len(a)} cards, {cells} cells; cards moved per value: "
        + (", ".join(f"{k} {len(v)}" for k, v in sorted(per.items())) or "none")
    )
    for k in sorted(per):
        print(f"  {k}: {sorted(per[k])[:25]}{' ...' if len(per[k]) > 25 else ''}")
        if k in TUNER:
            tuner_moved.append(f"{k} on {len(per[k])} cards")
        elif k not in ("mana", "gained"):
            tuner_moved.append(
                f"{k} (a value this script does not know) on {len(per[k])} cards"
            )
    if va == 2 and vb == 2:
        print(
            f"CARD BASICS: type line, mana value and formats differ on {len(basics)} cards {sorted(basics)[:25]}"
        )
        if basics:
            tuner_moved.append(f"card basics (the card record) on {len(basics)} cards")

    ra = [json.loads(l) for l in gzip.open(f"{A}/facts.jsonl.gz", "rt")]
    rb = [json.loads(l) for l in gzip.open(f"{B}/facts.jsonl.gz", "rt")]
    if [r["name"] for r in ra] != [r["name"] for r in rb]:
        invalid.append("facts card lists differ")
    short = sum(set(r) - OPTIONAL_FACT_KEYS != FACT_KEYS for r in ra + rb)
    if short:
        invalid.append(
            f"facts: {short} rows (both sides counted) lack a field this script expects, or carry one it does not know"
        )
    fam = collections.defaultdict(set)
    bad = collections.Counter()
    not_compared = set()  # optional fact keys one side holds and the other does not
    for x, y in zip(ra, rb):
        if set(x) - OPTIONAL_FACT_KEYS != set(y) - OPTIONAL_FACT_KEYS:
            invalid.append(
                f"facts keys differ on {x['name']}: {sorted(set(x) ^ set(y))}"
            )
        not_compared |= (set(x) ^ set(y)) & OPTIONAL_FACT_KEYS
        for side, row in (("base", x), ("head", y)):
            for k, v in row.items():
                if (
                    isinstance(v, str)
                    and k not in ("name",)
                    and v[:5] in ("LOOSE", "ERR ")
                ):
                    bad[(side, k)] += 1
        for k in set(x) & set(y):  # a key on one side only is not compared
            if k in ("name", "legal"):
                if x[k] != y[k]:
                    invalid.append(f"{k} differs on {x['name']}")
                continue
            if x[k] != y[k]:
                if (
                    k == "labels"
                    and isinstance(x[k], list)
                    and isinstance(y[k], list)
                    and x[k][:3] == y[k][:3]
                ):
                    fam["labels (link facts under a label only)"].add(x["name"])
                else:
                    fam[k].add(x["name"])
    allc = set().union(*fam.values()) if fam else set()
    print(
        f"LINK FACTS: cards differing {len(allc)}; "
        + (", ".join(f"{k} {len(v)}" for k, v in sorted(fam.items())) or "none")
        + f"; loose or errored: {dict(bad) or 0}"
        + (
            f"; not compared (held on one side only): {', '.join(sorted(not_compared))}"
            if not_compared
            else ""
        )
    )
    if bad:
        invalid.append(f"loose or errored links: {dict(bad)}")
    if "labels" in fam:
        tuner_moved.append(f"label booleans on {len(fam['labels'])} cards")
    if "waits" in fam:
        tuner_moved.append(f"waits on {len(fam['waits'])} cards")

    def missing(fn):
        """Kit v2's tier b is in full dumps only: where a side lacks ``fn``, why (a quick dump,
        or a dump made before kit v2), for a 'not in ...' line."""
        out = []
        for word, side in (("base", A), ("head", B)):
            if not os.path.exists(f"{side}/{fn}"):
                out.append(
                    f"{word} ({'quick' if os.path.basename(side) in quick else 'a dump made before kit v2'})"
                )
        return " and ".join(out)

    # kit v2, tier b: the removal number as the need reads call it (poolx.py), per card and board
    def on_both(fn):
        return not os.path.exists(f"{A}/{fn}") and not os.path.exists(f"{B}/{fn}")

    if on_both("poolx.json"):
        print(f"NEED-READ NUMBERS: not in {missing('poolx.json')}: NOT CHECKED")
        not_checked.append(
            "the need-read numbers (poolx.json, full dumps of kit v2 only)"
        )
    elif missing("poolx.json"):
        print(
            f"NEED-READ NUMBERS: not in {missing('poolx.json')}: not compared (no difference)"
        )
    else:
        xa, xb = json.load(open(f"{A}/poolx.json")), json.load(open(f"{B}/poolx.json"))
        if set(xa) != set(xb):
            invalid.append(f"poolx card sets differ by {len(set(xa) ^ set(xb))}")
        if any(
            set(v) != set(BOARDS) or any(set(v[b]) != NEED_READ for b in BOARDS)
            for side in (xa, xb)
            for v in side.values()
        ):
            invalid.append(
                "poolx: cards lack a cell this script expects, or carry one it does not know"
            )
        xper = collections.defaultdict(set)
        for n in set(xa) & set(xb):
            for b in BOARDS:
                for k in NEED_READ:
                    if xa[n].get(b, {}).get(k) != xb[n].get(b, {}).get(k):
                        xper[k].add(n)
        print(
            "NEED-READ NUMBERS: cards moved per value: "
            + (", ".join(f"{k} {len(v)}" for k, v in sorted(xper.items())) or "none")
            + " (read by the need pages, compared below: printed, not counted again)"
        )
        for k in sorted(xper):
            print(f"  {k}: {sorted(xper[k])[:25]}{' ...' if len(xper[k]) > 25 else ''}")
        del xa, xb

    # kit v2, tier b: each counted link's own number (linkvals.py), compared line by line per family
    LV_FAMILIES = ("removal", "draw", "mana", "body")
    if on_both("linkvals.jsonl.gz"):
        print(f"LINK VALUES: not in {missing('linkvals.jsonl.gz')}: NOT CHECKED")
        not_checked.append("link values (linkvals.jsonl.gz, full dumps of kit v2 only)")
    elif missing("linkvals.jsonl.gz"):
        print(
            f"LINK VALUES: not in {missing('linkvals.jsonl.gz')}: not compared (no difference)"
        )
    else:
        la = [json.loads(l) for l in gzip.open(f"{A}/linkvals.jsonl.gz", "rt")]
        lb = [json.loads(l) for l in gzip.open(f"{B}/linkvals.jsonl.gz", "rt")]
        if [r["name"] for r in la] != [r["name"] for r in lb]:
            invalid.append("link values card lists differ")
        if any(set(r) != {"name", *LV_FAMILIES} for r in la + lb):
            invalid.append(
                "link values: rows lack a family this script expects, or carry one it does not know"
            )
        lfam = collections.defaultdict(set)
        lbad = collections.Counter()
        for x, y in zip(la, lb):
            for side, row in (("base", x), ("head", y)):
                for k in LV_FAMILIES:
                    v = row.get(k)
                    if isinstance(v, str) and v[:5] in ("LOOSE", "ERR "):
                        lbad[(side, k)] += 1
            for k in LV_FAMILIES:
                if x.get(k) != y.get(k):
                    lfam[k].add(x["name"])
        allv = set().union(*lfam.values()) if lfam else set()
        print(
            f"LINK VALUES: cards differing {len(allv)}; "
            + (", ".join(f"{k} {len(v)}" for k, v in sorted(lfam.items())) or "none")
            + f"; loose or errored: {dict(lbad) or 0} (the pieces of the numbers above: printed, not counted again)"
        )
        for k in sorted(lfam):
            print(f"  {k}: {sorted(lfam[k])[:25]}{' ...' if len(lfam[k]) > 25 else ''}")
        if lbad:
            invalid.append(f"loose or errored link values: {dict(lbad)}")
        del la, lb

    # the value readout's rows (values.py): every family's figures, one row per figure
    def values_rows(side):
        return [json.loads(l) for l in gzip.open(f"{side}/{VALUES_FILE}", "rt")]

    if on_both(VALUES_FILE):
        print(f"FAMILY VALUES: not in {missing(VALUES_FILE)}: NOT CHECKED")
        not_checked.append(
            f"family values ({VALUES_FILE}, dumps of the kit from kit v3)"
        )
    elif missing(VALUES_FILE):
        # every dump of this kit writes the file (a quick one too): a side without it is
        # an ADOPTED older baseline or a worker that failed, and the families only this
        # block covers are unchecked, never "no difference"
        sides = " and ".join(
            word
            for word, side in (("base", A), ("head", B))
            if not os.path.exists(f"{side}/{VALUES_FILE}")
        )
        print(
            f"FAMILY VALUES: not in {sides} (an adopted older baseline, or the values "
            "worker failed): NOT CHECKED"
        )
        not_checked.append(
            f"family values ({VALUES_FILE}: not in {sides}, an adopted older baseline "
            "or a failed worker)"
        )
    else:
        va_rows, vb_rows = values_rows(A), values_rows(B)
        if [r["name"] for r in va_rows] != [r["name"] for r in vb_rows]:
            invalid.append("family values card lists differ")
            va_rows = vb_rows = []
        fper, fcells, ferrs = family_values(va_rows, vb_rows)
        allf = (
            set().union(*(s for d in fper.values() for s in d.values()))
            if fper
            else set()
        )
        parts = []
        for fam in sorted(fper):
            moved = set().union(*fper[fam].values())
            what = ", ".join(f"{k} {len(v)}" for k, v in sorted(fper[fam].items()))
            parts.append(f"{fam} {len(moved)} cards, {fcells[fam]} cells ({what})")
        print(
            f"FAMILY VALUES: cards differing {len(allf)}; "
            + ("; ".join(parts) or "none")
            + f"; cards whose readout raised: base {len(ferrs['base'])}, head "
            f"{len(ferrs['head'])} (every family's figures, the five families the "
            "lines above count among them: printed, not counted again; the tuner "
            "never reads the readout)"
        )
        for fam in sorted(fper):
            moved = sorted(set().union(*fper[fam].values()))
            print(f"  {fam}: {moved[:25]}{' ...' if len(moved) > 25 else ''}")
        del va_rows, vb_rows

    a, b = json.load(open(f"{A}/lanes.json")), json.load(open(f"{B}/lanes.json"))
    if set(a) != set(b):
        invalid.append(f"lanes card sets differ by {len(set(a) ^ set(b))}")
    ch = sorted(n for n in set(a) & set(b) if a[n] != b[n])
    errs = [sum("ERR" in json.dumps(side[n]) for n in side) for side in (a, b)]
    print(
        f"LANES: {len(a)} cards; changed {len(ch)} {ch[:25]}; cards with an ERR value in base {errs[0]}, in head {errs[1]}"
    )
    if any(errs):
        invalid.append(
            f"lanes: cards with an ERR value, base {errs[0]}, head {errs[1]}"
        )
    if ch:
        tuner_moved.append(f"lanes on {len(ch)} cards")

    for label, fn in (
        ("Commander board", "needs.json.gz"),
        ("Historic Brawl board", "needs-brawl.json.gz"),
    ):
        pa, pb = f"{A}/{fn}", f"{B}/{fn}"
        if os.path.exists(pa) and os.path.exists(pb):
            a, b = json.load(gzip.open(pa, "rt")), json.load(gzip.open(pb, "rt"))
            if set(a["needs"]) != set(b["needs"]) or a["commanders"] != b["commanders"]:
                a, b, said = _renamed(a, b)
                for line in said:
                    print(f"NEED PAGES ({label}): {line}")
            na, nb = a["needs"], b["needs"]
            only = set(na) ^ set(nb)
            pages = [k for k in set(na) & set(nb) if na[k]["page"] != nb[k]["page"]]
            vals = [k for k in set(na) & set(nb) if na[k]["values"] != nb[k]["values"]]
            coms = a["commanders"] != b["commanders"]
            print(
                f"NEED PAGES ({label}): {len(na)} needs; needs on one side only {len(only)}; pages changed in order {len(pages)}; per-card values changed {len(vals)}; commanders' need lists differ {coms}"
            )
            if moved := _came_and_left(na, nb):
                print(f"NEED PAGES ({label}): {moved}")
            if pages or vals or only or coms:
                tuner_moved.append(
                    f"need pages ({label}): {len(pages)} in order, {len(vals)} in values, {len(only)} needs on one side only"
                )
        else:
            print(f"NEED PAGES ({label}): not dumped on both sides")
            tuner_moved.append(f"need pages ({label}) NOT CHECKED")

    for side in (A, B):
        p = f"{side}/scan.txt"
        if not os.path.exists(p):
            invalid.append(f"{os.path.basename(side)} has no table scan")
            continue
        rows = [l for l in open(p) if " recount" in l]
        notok = [l for l in rows if " ok " not in l]
        print(
            f"TABLE SCAN {os.path.basename(side)}: rows {len(rows)}, not ok {len(notok)}"
            + "".join("\n  " + l.strip()[:160] for l in notok[:10])
        )
        if notok or not rows:
            invalid.append(
                f"table scan of {os.path.basename(side)}: {len(notok)} rows not ok of {len(rows)}"
            )

    # The scan's own anomalies, from its JSON: an error, a pair atom, a closure-neither atom, a
    # row the scan dropped (its header's count against the rows it printed), and an unexplained
    # atom, which is allowed only where the base has the very same one (a standing one, printed).
    scans = {}
    for side in (A, B):
        name = os.path.basename(side)
        pj, pt = f"{side}/scan.json", f"{side}/scan.txt"
        if not (os.path.exists(pj) and os.path.exists(pt)):
            invalid.append(f"{name} has no scan.json")
            continue
        sj = scans[side] = json.load(open(pj))
        stated = {
            l.split()[1].rstrip(":"): int(l.split()[2])
            for l in open(pt)
            if l.startswith("## ")
        }
        for table, v in sj.items():
            for key in (
                "moves",
                "applies",
                "alone_neither",
                "clos_neither",
                "pair_neither",
                "unexplained",
                "errors",
            ):
                if key not in v:
                    invalid.append(f"table scan of {name}: {table} has no {key}")
            if v.get("errors"):
                invalid.append(
                    f"table scan of {name}: {table} errors {len(v['errors'])}"
                )
            if v.get("pair_neither"):
                invalid.append(
                    f"table scan of {name}: {table} pair atoms {len(v['pair_neither'])}"
                )
            cn = sum(len(x) for x in v.get("clos_neither", {}).values())
            if cn:
                invalid.append(
                    f"table scan of {name}: {table} closure-neither atoms {cn}"
                )
            if stated.get(table) != len(v.get("moves", {})):
                invalid.append(
                    f"table scan of {name}: {table} states {stated.get(table)} rows, scanned {len(v.get('moves', {}))}"
                )
        if set(stated) != set(sj):
            invalid.append(
                f"table scan of {name}: tables in the text {sorted(stated)} against the JSON {sorted(sj)}"
            )
    if len(scans) == 2:
        for table in scans[B]:
            ua = {json.dumps(x) for x in scans[A].get(table, {}).get("unexplained", [])}
            ub = {json.dumps(x) for x in scans[B][table].get("unexplained", [])}
            if ub - ua:
                invalid.append(
                    f"table scan: {table} unexplained atoms the base does not have: {sorted(ub - ua)[:3]}"
                )
            if ua | ub:
                print(
                    f"TABLE SCAN {table}: unexplained atoms, base {len(ua)}, head {len(ub)} (standing where equal): {sorted(ub)[:3]}"
                )

    # what neither side holds is said in the VERDICT line too, after " || " (verdict_quick.sh
    # takes it off before it reads the line, and puts it back on its QUICK READING line)
    NC = (" || NOT CHECKED: " + "; ".join(not_checked)) if not_checked else ""
    if invalid:
        print(
            "VERDICT: PROOF NOT VALID: "
            + "; ".join(invalid)
            + (" | also moved: " + "; ".join(tuner_moved) if tuner_moved else "")
            + NC
        )
    elif tuner_moved:
        print(
            "VERDICT: TUNER-READ VALUES MOVED (scoring run needed): "
            + "; ".join(tuner_moved)
            + NC
        )
    else:
        print("VERDICT: nothing the tuner reads moved (no scoring run needed)" + NC)
    if quick:
        print(QUICK_BANNER)
