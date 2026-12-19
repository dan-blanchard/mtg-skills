"""``slice-kit measure lint-sql <script>``: a POINTER, not a proof. Greps a script's lines for SQL picks that need a total order and for
float sums outside exact_sum; prints file:line: text. Silence is not a determinism proof: run twice.py."""

import re

RULES = [
    (r"row_number\(\)\s+OVER\s*\(\s*\)", "row_number() OVER () : no order at all"),
    (
        r"row_number\(\)\s+OVER\s*\([^)]*ORDER BY\s+[^,)]+\)",
        "row_number() with ONE order key: ties pick arbitrarily",
    ),
    (r"\bany_value\(", "any_value: arbitrary pick"),
    (r"\bfirst\(", "first(: arbitrary pick without an order"),
    (r"\bDISTINCT ON\b", "DISTINCT ON: needs a total ORDER BY"),
    (
        r"\b(arg_max|arg_min)\(\s*[^,()]+,\s*(?!\()",
        "arg_max/arg_min on a single key: a tie picks arbitrarily (a tuple key ending in an id is a total order)",
    ),
]
# A narrow integer: a polars cast / dtype, or a SQL cast / declared type. A pattern, not a
# type check: it cannot know what a column was declared as in another file.
NARROW = re.compile(
    r"\bpl\.(U?Int(8|16))\b|\b(U?TINYINT|U?SMALLINT)\b",
    re.I,
)
ARITH = re.compile(r"[)\w\"'\]]\s*[*+]\s*[(\w\"'\[]")
LIMIT = re.compile(r"\bLIMIT\b", re.I)
SUM = re.compile(r"\bsum\(", re.I)


def lint(p, say=print):
    n = 0
    for i, line in enumerate(open(p), 1):
        s = line.rstrip()
        why = [w for rx, w in RULES if re.search(rx, s, re.I)]
        if LIMIT.search(s) and "ORDER BY" not in s.upper():
            why.append(
                "LIMIT without ORDER BY on the line (check the query's ORDER BY)"
            )
        if SUM.search(s) and "DECIMAL" not in s.upper() and "exact_sum" not in s:
            why.append(
                "sum( outside exact_sum/DECIMAL: a DOUBLE weight sums order-dependently (ignore for integer columns)"
            )
        m = NARROW.search(s)
        if m:
            if ARITH.search(s[m.start() :]) or ARITH.search(s[: m.start()]):
                why.append(
                    "arithmetic (* or +) on a line with a narrow integer (Int8/Int16/UInt8/UInt16/"
                    "TINYINT/SMALLINT): it overflows BEFORE any later widening cast; widen the "
                    "operands first (a PATTERN, not a type check)"
                )
            else:
                why.append(
                    "narrow integer cast (Int8/Int16/UInt8/UInt16/TINYINT/SMALLINT): LOOK: is it ever "
                    "an operand of arithmetic or an index? (a PATTERN, not a type check)"
                )
        for w in why:
            n += 1
            say(f"{p}:{i}: [{w}] {s.strip()[:160]}")
    say(f"{n} pointer(s)")
    return n
