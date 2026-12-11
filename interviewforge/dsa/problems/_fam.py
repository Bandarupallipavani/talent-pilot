"""Problem families: one validated idea, many named variants.

A family declares shared fields (topic, difficulty, subtopic, templates) and a list of `variants`; every
variant is a dict whose keys fill `${placeholders}` in the text/code templates and may override any field
(title, fn, params, ret, statement, solution, brute, gen, cases, diff, sub, ...).
The builder turns each variant into a full problem, computes expected outputs with the brute-force oracle,
and cross-checks the reference solution against it on random inputs.
"""
import textwrap
from string import Template

from _lib import P

TEXT = ("title", "fn", "statement", "solution", "brute", "hint", "approach", "time", "space", "sub")
KEEP = ("title", "topic", "sub", "diff", "fn", "ret", "statement", "solution", "hint", "approach", "time", "space",
        "brute", "constraints", "companies", "compare", "visible", "n_tests", "viz")


def _sub(x, v):
    vals = {k: str(val) for k, val in v.items() if isinstance(val, (str, int, float))}
    if isinstance(x, str):
        return Template(x).safe_substitute(vals)
    if isinstance(x, (list, tuple)):
        return [_sub(y, v) for y in x]
    return x


def code(sig, body):
    """`def ...:` line + dedented body, indented by 4 spaces."""
    lines = textwrap.dedent(body).strip("\n").split("\n")
    return sig + "\n" + "\n".join(("    " + l) if l.strip() else "" for l in lines) + "\n"


def Fam(key, *, variants, gen=None, cases=None, checks=15, **base):
    out = []
    for i, v in enumerate(variants):
        m = {**base, **v}
        if "st" in m:
            m["statement"] = m.pop("st")
        for f in TEXT:
            if f in m and m[f] is not None:
                m[f] = _sub(m[f], v)
        if "constraints" in m:
            m["constraints"] = _sub(list(m["constraints"]), v)
        g = m.get("gen", gen)
        c = m.get("cases", cases)
        cs = c(v) if callable(c) else list(c or [])
        params = [(_sub(a, v), _sub(b, v)) for a, b in m["params"]]
        keep = {k: m[k] for k in KEEP if k in m}
        p = P(params=params, cases=cs, gen=(lambda r, big, g=g, v=v: g(r, big, v)) if g else None, **keep)
        p["family"] = key
        p["vidx"] = i
        p["checks"] = m.get("checks", checks)
        out.append(p)
    return out


# ------------------------------------------------------------------ random input helpers
def arr(r, big, lo=-20, hi=20, mn=0, mx=12, large=300):
    n = large if big else r.randint(mn, mx)
    return [r.randint(lo, hi) for _ in range(n)]


def sarr(r, big, lo=-20, hi=20, mn=0, mx=12, large=300, unique=False):
    if unique:
        n = large if big else r.randint(mn, mx)
        n = min(n, hi - lo + 1)
        return sorted(r.sample(range(lo, hi + 1), n))
    return sorted(arr(r, big, lo, hi, mn, mx, large))


def text(r, big, alphabet="abc", mn=0, mx=12, large=300):
    n = large if big else r.randint(mn, mx)
    return "".join(r.choice(alphabet) for _ in range(n))


def grid(r, big, lo=0, hi=9, mn=1, mx=5, large=20):
    rows = large if big else r.randint(mn, mx)
    cols = large if big else r.randint(mn, mx)
    return [[r.randint(lo, hi) for _ in range(cols)] for _ in range(rows)]
