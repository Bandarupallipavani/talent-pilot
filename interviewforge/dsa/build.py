#!/usr/bin/env python3
"""
Build DSA problem candidates.

  python3 dsa/build.py [--total 3000]   -> dsa/build/candidates.json
  python3 dsa/validate.py               -> validates candidates, writes web/public/dsa-data/*.json + dsa/REPORT.md

Sources:
  * dsa/problems/p*.py   hand-written problems (always included)
  * dsa/problems/f*.py   problem families (FAMILIES = [...]); each expands into many named variants

A planner splits the target total over the 23 topics and 5 difficulties (15/25/30/20/10 %) and fills every
topic × difficulty cell round-robin across that cell's families. For each candidate the builder:
  1. assembles test inputs (hand-picked edge cases + seeded random ones, including one max-size case),
  2. computes expected outputs with the brute-force oracle (or the reference solution if there is none),
  3. checks the reference solution on every test and cross-checks it against the oracle on extra random inputs.
A candidate that fails any step is skipped and the next variant takes its place.
"""
import argparse
import importlib
import importlib.util
import json
import pathlib
import random
import re
import sys
import zlib
from collections import defaultdict

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "dsa/problems"))
spec = importlib.util.spec_from_file_location("harness", ROOT / "web/src/dsa/runner/harness.py")
H = importlib.util.module_from_spec(spec)
spec.loader.exec_module(H)
from _lib import DIFFICULTIES, SUBTOPICS, TOPICS, canonical_pattern  # noqa: E402

SPLIT = [15, 25, 30, 20, 10]
JS_SAFE = 2**53 - 1


def topic_slug(topic):
    return re.sub(r"[^a-z0-9]+", "-", topic.lower()).strip("-")


def quotas(total):
    """Topic × difficulty matrix with exact row totals (even split) and exact column totals (SPLIT %)."""
    nt = len(TOPICS)
    rows = [total // nt + (1 if i < total % nt else 0) for i in range(nt)]
    cols = [total * s // 100 for s in SPLIT]
    cols[2] += total - sum(cols)
    q = [[rows[i] * cols[j] // total for j in range(5)] for i in range(nt)]
    frac = sorted(((rows[i] * cols[j] / total) - q[i][j], i, j) for i in range(nt) for j in range(5))[::-1]
    for _, i, j in frac:
        if sum(q[i]) < rows[i] and sum(q[k][j] for k in range(nt)) < cols[j]:
            q[i][j] += 1
    for i in range(nt):
        for j in range(5):
            while sum(q[i]) < rows[i] and sum(q[k][j] for k in range(nt)) < cols[j]:
                q[i][j] += 1
    return q


class Oracle:
    """Compiles a function once, then runs it on many inputs (much faster than run_test per input)."""

    def __init__(self, src, fn, types, ret):
        self.f, _ = H.load_function(src, fn)
        self.types, self.ret = types, ret

    def __call__(self, args):
        return H.convert_out(self.f(*[H.convert_in(a, t) for a, t in zip(args, self.types)]), self.ret)


def unsafe(v):
    if isinstance(v, bool):
        return False
    if isinstance(v, int):
        return abs(v) > JS_SAFE
    if isinstance(v, (list, tuple)):
        return any(unsafe(x) for x in v)
    return False


def starter(p):
    params = ", ".join(f"{n}: {t}" for n, t in p["params"])
    head = ""
    kinds = " ".join(t for _, t in p["params"]) + " " + p["ret"]
    if "ListNode" in kinds:
        head += "# class ListNode:\n#     def __init__(self, val=0, next=None):\n#         self.val = val\n#         self.next = next\n\n"
    if "TreeNode" in kinds:
        head += "# class TreeNode:\n#     def __init__(self, val=0, left=None, right=None):\n#         self.val = val\n#         self.left = left\n#         self.right = right\n\n"
    sig = f"def {p['fn']}({params}) -> {p['ret']}:"
    return sig, head + sig + "\n    pass\n"


def build_problem(p):
    types = [t for _, t in p["params"]]
    rng = random.Random(zlib.crc32(p["title"].encode()))
    inputs, keys = [], set()

    def add(args):
        k = json.dumps(args, sort_keys=True)
        if k not in keys:
            keys.add(k)
            inputs.append(list(args))

    for c in p["cases"]:
        if len(inputs) < p["n_tests"]:
            add(c)
    guard = 0
    while p["gen"] and len(inputs) < p["n_tests"] and guard < 200:
        guard += 1
        add(p["gen"](rng, len(inputs) == p["n_tests"] - 1))
    if not 5 <= len(inputs) <= 10:
        return None, f"needs 5-10 tests, has {len(inputs)}"

    oracle = Oracle(p["brute"] or p["solution"], p["fn"], types, p["ret"])
    tests = []
    for i, args in enumerate(inputs):
        try:
            got = oracle(args)
        except Exception as e:
            return None, f"oracle failed on test {i + 1} {json.dumps(args)[:120]}: {type(e).__name__}: {e}"
        if unsafe(args) or unsafe(got):
            return None, "integer beyond ±2^53 (not exact in JavaScript)"
        tests.append({"input": args, "expected": got, "hidden": i >= p["visible"]})

    sol = Oracle(p["solution"], p["fn"], types, p["ret"])
    for i, t in enumerate(tests):
        try:
            got = sol(t["input"])
        except Exception as e:
            return None, f"solution crashed on test {i + 1}: {type(e).__name__}: {e}"
        if not H.same(got, t["expected"], p["compare"]):
            return None, f"solution disagrees with oracle on {json.dumps(t['input'])[:160]}: got {got!r} expected {t['expected']!r}"
    if p["brute"] and p["gen"]:
        for _ in range(p.get("checks", 40)):
            args = p["gen"](rng, False)
            try:
                a, b = oracle(args), sol(args)
            except Exception as e:
                return None, f"cross-check crashed on {json.dumps(args)[:160]}: {type(e).__name__}: {e}"
            if not H.same(b, a, p["compare"]):
                return None, f"solution disagrees with brute force on {json.dumps(args)[:160]}: got {b!r} expected {a!r}"

    sig, start = starter(p)
    out = {k: p[k] for k in ("title", "topic", "subtopic", "difficulty", "companies", "statement", "constraints", "fn", "ret", "compare", "hint", "approach", "complexity", "solution", "viz")}
    out["params"] = [{"name": n, "type": t} for n, t in p["params"]]
    out["signature"] = sig
    out["starter"] = start
    out["tests"] = tests
    if p.get("family"):
        out["family"] = p["family"]
    return out, None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--total", type=int, default=3000)
    ap.add_argument("--only", help="comma-separated: build only families whose file name contains one of these (for authoring)")
    ap.add_argument("--out", default="dsa/build/candidates.json", help="where to write candidates (use your own path while authoring in parallel)")
    args = ap.parse_args()

    hand, families = [], []
    for f in sorted((ROOT / "dsa/problems").glob("p*.py")):
        hand += importlib.import_module(f.stem).PROBLEMS
    for f in sorted((ROOT / "dsa/problems").glob("f*.py")):
        if args.only and not any(o in f.stem for o in args.only.split(",")):
            continue
        families += importlib.import_module(f.stem).FAMILIES

    problems, skipped, titles = [], [], set()

    def accept(p, origin):
        p["subtopic"] = canonical_pattern(p["topic"], p["subtopic"])
        if p["subtopic"] not in SUBTOPICS[p["topic"]]:
            skipped.append({"title": p["title"], "file": origin, "reason": f"unknown pattern {p['subtopic']!r} for {p['topic']}"})
            print(f"REJECT {p['title']}: unknown pattern {p['subtopic']!r} (add it to SUBTOPICS or PATTERN_ALIASES)", file=sys.stderr)
            return False
        key = re.sub(r"\s+", " ", p["title"].strip().lower())
        if key in titles:
            skipped.append({"title": p["title"], "file": origin, "reason": "duplicate title"})
            return False
        try:
            built, err = build_problem(p)
        except Exception as e:
            built, err = None, f"build error: {type(e).__name__}: {e}"
        if err:
            skipped.append({"title": p["title"], "file": origin, "reason": err})
            print(f"REJECT {p['title']}: {err}", file=sys.stderr)
            return False
        titles.add(key)
        problems.append(built)
        return True

    for p in hand:
        accept(p, "hand-written")

    q = quotas(args.total)
    have = defaultdict(int)
    for p in problems:
        have[(p["topic"], p["difficulty"])] += 1
    shortfall = []
    for ti, topic in enumerate(TOPICS):
        for di, diff in enumerate(DIFFICULTIES):
            need = q[ti][di] - have[(topic, diff)]
            pools = [[v for v in fam if v["topic"] == topic and v["difficulty"] == diff] for fam in families]
            pools = [pl for pl in pools if pl]
            idx = [0] * len(pools)
            while need > 0 and any(idx[k] < len(pools[k]) for k in range(len(pools))):
                for k in range(len(pools)):
                    if need <= 0:
                        break
                    if idx[k] < len(pools[k]):
                        cand = pools[k][idx[k]]
                        idx[k] += 1
                        if accept(cand, cand.get("family", "?")):
                            need -= 1
            if need > 0:
                shortfall.append(f"{topic} / {diff}: short by {need}")

    problems.sort(key=lambda p: (TOPICS.index(p["topic"]), DIFFICULTIES.index(p["difficulty"])))
    counters = {}
    for i, p in enumerate(problems, 1):
        s = topic_slug(p["topic"])
        counters[s] = counters.get(s, 0) + 1
        p["id"] = f"{s}-{counters[s]:04d}"
        p["n"] = i
    out_file = ROOT / args.out
    out_file.parent.mkdir(parents=True, exist_ok=True)
    real = [r for r in skipped if r["reason"] != "duplicate title"]
    out_file.write_text(json.dumps({"problems": problems, "rejected": [], "build_skipped": real, "target": args.total}))
    print(f"built {len(problems)} candidates (target {args.total}); {len(real)} variants failed checks and were replaced -> {args.out}")
    for s in shortfall:
        print("  SHORTFALL", s)
    return 1 if shortfall else 0


if __name__ == "__main__":
    sys.exit(main())
