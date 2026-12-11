#!/usr/bin/env python3
"""
Validate DSA problem candidates and publish the ones that pass.

Every reference solution is executed against ALL of its own test cases (visible and hidden) in a fresh,
isolated Python process per topic (`python3 -I`), with a 3-second limit per test — the same limit the
browser runner uses. A problem is rejected if any test fails, errors or times out, if its schema is
incomplete, or if its title duplicates another problem's.

Outputs:
  web/public/dsa-data/<topic>.json   one file per topic, loaded lazily by the app
  web/public/dsa-data/index.json     light index (id, number, title, topic, pattern, difficulty, companies)
  dsa/REPORT.md                      counts per topic and difficulty, plus every rejection
"""
import json
import pathlib
import re
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "dsa/problems"))
from _lib import DIFFICULTIES, TOPICS  # noqa: E402

import os

HARNESS = ROOT / "web/src/dsa/runner/harness.py"
OUT = pathlib.Path(os.environ.get("DSA_OUT", ROOT / "web/public/dsa-data"))
CANDIDATES = pathlib.Path(os.environ.get("DSA_CANDIDATES", ROOT / "dsa/build/candidates.json"))
REPORT = pathlib.Path(os.environ.get("DSA_REPORT", ROOT / "dsa/REPORT.md"))
REQUIRED = ["id", "n", "title", "topic", "subtopic", "difficulty", "statement", "fn", "params", "ret", "tests", "hint", "approach", "complexity", "solution", "signature", "starter"]
PER_TEST_SECONDS = 3

WORKER = r"""
import json, signal, sys, importlib.util
spec = importlib.util.spec_from_file_location("harness", sys.argv[1])
H = importlib.util.module_from_spec(spec); spec.loader.exec_module(H)
class Timeout(BaseException): pass
def on_alarm(*_): raise Timeout()
signal.signal(signal.SIGALRM, on_alarm)
out = []
for p in json.load(sys.stdin):
    fails = []
    for i, t in enumerate(p["tests"]):
        payload = {"code": p["solution"], "fn": p["fn"], "input": t["input"], "types": [x["type"] for x in p["params"]],
                   "ret": p["ret"], "expected": t["expected"], "compare": p.get("compare", "exact")}
        signal.alarm(int(sys.argv[2]))
        try:
            r = json.loads(H.run_test(json.dumps(payload)))
        except Timeout:
            r = {"ok": False, "error": "timed out"}
        finally:
            signal.alarm(0)
        if not r["ok"]:
            fails.append({"test": i + 1, "error": r.get("error"), "got": r.get("got"), "expected": t["expected"]})
    out.append({"id": p["id"], "fails": fails})
print(json.dumps(out))
"""


def topic_slug(topic):
    return re.sub(r"[^a-z0-9]+", "-", topic.lower()).strip("-")


JS_SAFE = 2**53 - 1


def _unsafe_int(v):
    if isinstance(v, bool):
        return False
    if isinstance(v, int):
        return abs(v) > JS_SAFE
    if isinstance(v, list):
        return any(_unsafe_int(x) for x in v)
    if isinstance(v, dict):
        return any(_unsafe_int(x) for x in v.values())
    return False


def schema_errors(p):
    errs = [f"missing {k}" for k in REQUIRED if not p.get(k)]
    if p.get("topic") not in TOPICS:
        errs.append(f"unknown topic {p.get('topic')}")
    if p.get("difficulty") not in DIFFICULTIES:
        errs.append(f"unknown difficulty {p.get('difficulty')}")
    tests = p.get("tests") or []
    if not 5 <= len(tests) <= 10:
        errs.append(f"{len(tests)} tests (need 5-10)")
    if not any(not t["hidden"] for t in tests) or not any(t["hidden"] for t in tests):
        errs.append("needs both visible and hidden tests")
    if any(_unsafe_int(t["input"]) or _unsafe_int(t["expected"]) for t in tests):
        errs.append("a test uses an integer beyond ±2^53, which JavaScript (the browser) can't represent exactly")
    if f"def {p.get('fn')}" not in (p.get("solution") or ""):
        errs.append("solution doesn't define the required function name")
    return errs


def main():
    data = json.loads(CANDIDATES.read_text())
    problems, rejected = data["problems"], list(data.get("rejected", []))

    # 1) schema + duplicate titles
    seen, ok = {}, []
    for p in problems:
        errs = schema_errors(p)
        key = re.sub(r"\s+", " ", p.get("title", "").strip().lower())
        if key in seen:
            errs.append(f"duplicate title of {seen[key]}")
        if errs:
            rejected.append({"title": p.get("title"), "id": p.get("id"), "reason": "; ".join(errs)})
            continue
        seen[key] = p["id"]
        ok.append(p)

    # 2) execute every reference solution against its own tests, one isolated process per topic
    by_topic = {}
    for p in ok:
        by_topic.setdefault(p["topic"], []).append(p)
    failed = set()
    for topic, items in by_topic.items():
        try:
            proc = subprocess.run([sys.executable, "-I", "-c", WORKER, str(HARNESS), str(PER_TEST_SECONDS)], input=json.dumps(items),
                                  capture_output=True, text=True, timeout=PER_TEST_SECONDS * 12 * len(items) + 30)
            results = json.loads(proc.stdout)
        except Exception as e:  # the whole topic process died
            for p in items:
                failed.add(p["id"])
                rejected.append({"title": p["title"], "id": p["id"], "reason": f"validator process failed: {e}"})
            continue
        for r in results:
            if r["fails"]:
                p = next(x for x in items if x["id"] == r["id"])
                failed.add(p["id"])
                f = r["fails"][0]
                detail = f["error"] or f"got {f['got']!r}, expected {f['expected']!r}"
                rejected.append({"title": p["title"], "id": p["id"], "reason": f"test {f['test']} failed: {detail}"})
    passed = [p for p in ok if p["id"] not in failed]

    # 3) publish
    OUT.mkdir(parents=True, exist_ok=True)
    for f in OUT.glob("*.json"):
        if f.name != "patterns.json":  # published separately by dsa/patterns.py
            f.unlink()
    files = {}
    for p in passed:
        files.setdefault(topic_slug(p["topic"]), []).append(p)
    for slug, items in files.items():
        (OUT / f"{slug}.json").write_text(json.dumps({"topic": items[0]["topic"], "problems": items}, separators=(",", ":")))
    index = {
        "version": 1,
        "total": len(passed),
        "topics": [{"name": t, "slug": topic_slug(t), "count": sum(1 for p in passed if p["topic"] == t)} for t in TOPICS],
        "difficulties": DIFFICULTIES,
        "problems": [{"id": p["id"], "n": p["n"], "title": p["title"], "topic": p["topic"], "subtopic": p["subtopic"], "difficulty": p["difficulty"], "companies": p["companies"]} for p in passed],
    }
    (OUT / "index.json").write_text(json.dumps(index, separators=(",", ":")))

    # 4) report
    lines = ["# DSA problem bank — validation report", "", f"**{len(passed)} problems published**, {len(rejected)} rejected.", "",
             "Every published problem's reference solution passed all of its own tests (visible + hidden) in an isolated process.", "",
             "| Topic | " + " | ".join(DIFFICULTIES) + " | Total |", "|---|" + "---:|" * (len(DIFFICULTIES) + 1)]
    for t in TOPICS:
        row = [sum(1 for p in passed if p["topic"] == t and p["difficulty"] == d) for d in DIFFICULTIES]
        lines.append(f"| {t} | " + " | ".join(map(str, row)) + f" | {sum(row)} |")
    tot = [sum(1 for p in passed if p["difficulty"] == d) for d in DIFFICULTIES]
    lines.append("| **Total** | " + " | ".join(f"**{x}** ({x * 100 // max(1, len(passed))}%)" for x in tot) + f" | **{len(passed)}** |")
    if rejected:
        lines += ["", "## Rejected", ""] + [f"- **{r['title']}** — {r['reason']}" for r in rejected]
    REPORT.write_text("\n".join(lines) + "\n")
    print(f"published {len(passed)} problems, rejected {len(rejected)} -> web/public/dsa-data, dsa/REPORT.md")
    for r in rejected:
        print(f"  REJECTED {r['title']}: {r['reason']}")
    return 1 if rejected else 0


if __name__ == "__main__":
    sys.exit(main())
