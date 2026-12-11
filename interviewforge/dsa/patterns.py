#!/usr/bin/env python3
"""
Validate and publish the DSA pattern guides.

  python3 -I dsa/patterns.py            -> checks dsa/patterns/*.json, writes web/public/dsa-data/patterns.json
  python3 -I dsa/patterns.py --check    -> checks only

One file per topic: dsa/patterns/<topic-slug>.json

{
  "topic": "Two pointers",
  "summary": "2-4 sentences on what the topic is and why interviewers love it.",
  "patterns": [
    {
      "name": "Opposite ends",                 # exactly one of SUBTOPICS[topic] in dsa/problems/_lib.py
      "idea": "markdown explanation, 300-3000 chars",
      "when_to_use": ["recognition cues, 2-6"],
      "template": "runnable Python template (a def ...)",
      "complexity": "O(n) time, O(1) space",
      "pitfalls": ["2-5 common bugs"],
      "example": "a worked walk-through on a small input, markdown, 100-2500 chars"
    }
  ]
}

Every pattern in SUBTOPICS must have a guide. Templates must compile. Markdown: paragraphs, "- " bullets,
"1. " lists, **bold**, `code`, ``` fences, "### " headings.
"""
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "dsa/problems"))
from _lib import SUBTOPICS, TOPICS  # noqa: E402

SRC = ROOT / "dsa/patterns"
OUT = ROOT / "web/public/dsa-data/patterns.json"


def slug(topic):
    return re.sub(r"[^a-z0-9]+", "-", topic.lower()).strip("-")


def text(v, lo, hi):
    return isinstance(v, str) and lo <= len(v.strip()) <= hi


def strs(v, lo, hi):
    return isinstance(v, list) and lo <= len(v) <= hi and all(text(x, 3, 400) for x in v)


def check_topic(topic, errors):
    f = SRC / f"{slug(topic)}.json"
    if not f.exists():
        errors.append(f"{f.name}: missing")
        return None
    try:
        d = json.loads(f.read_text())
    except Exception as e:
        errors.append(f"{f.name}: invalid JSON: {e}")
        return None
    err = lambda m: errors.append(f"{f.name}: {m}")
    if d.get("topic") != topic:
        err(f"topic must be {topic!r}")
    if not text(d.get("summary"), 40, 600):
        err("summary must be 40-600 chars")
    extra = set(d) - {"topic", "summary", "patterns"}
    if extra:
        err(f"unknown keys {sorted(extra)}")
    pats = d.get("patterns") or []
    names = [p.get("name") for p in pats]
    for want in SUBTOPICS[topic]:
        if want not in names:
            err(f"no guide for pattern {want!r}")
    for p in pats:
        n = p.get("name")
        where = f"pattern {n!r}"
        if n not in SUBTOPICS[topic]:
            err(f"{where}: not a pattern of {topic} (choose from {SUBTOPICS[topic]})")
        if names.count(n) > 1:
            err(f"{where}: duplicated")
        extra = set(p) - {"name", "idea", "when_to_use", "template", "complexity", "pitfalls", "example"}
        if extra:
            err(f"{where}: unknown keys {sorted(extra)}")
        if not text(p.get("idea"), 300, 3000):
            err(f"{where}: idea must be 300-3000 chars")
        if not strs(p.get("when_to_use"), 2, 6):
            err(f"{where}: when_to_use needs 2-6 cues")
        if not strs(p.get("pitfalls"), 2, 5):
            err(f"{where}: pitfalls needs 2-5 items")
        if not text(p.get("complexity"), 4, 200):
            err(f"{where}: complexity missing")
        if not text(p.get("example"), 100, 2500):
            err(f"{where}: example must be 100-2500 chars")
        tpl = p.get("template")
        if not text(tpl, 30, 3000):
            err(f"{where}: template must be 30-3000 chars")
        else:
            try:
                compile(tpl, f"{n} template", "exec")
            except SyntaxError as e:
                err(f"{where}: template does not compile: {e}")
        for k in ("idea", "example"):
            if isinstance(p.get(k), str) and p[k].count("```") % 2:
                err(f"{where}: unbalanced code fence in {k}")
    order = {name: i for i, name in enumerate(SUBTOPICS[topic])}
    d["patterns"] = sorted([p for p in pats if p.get("name") in order], key=lambda p: order[p["name"]])
    return d


def main():
    errors, out = [], []
    only = [a for a in sys.argv[1:] if not a.startswith("--")]
    for topic in TOPICS:
        if only and slug(topic) not in only:
            continue
        d = check_topic(topic, errors)
        if d:
            out.append(d)
    for e in errors:
        print("ERROR", e)
    print(f"{len(out)} topic guides read, {len(errors)} errors")
    if errors:
        return 1
    if "--check" not in sys.argv and not only:
        OUT.write_text(json.dumps({"topics": out}, ensure_ascii=False))
        print(f"published {sum(len(d['patterns']) for d in out)} pattern guides -> {OUT.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
