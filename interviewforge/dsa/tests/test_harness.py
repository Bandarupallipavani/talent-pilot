"""Unit tests for the DSA runner and tracer (web/src/dsa/runner/harness.py).

Run:  python3 -I -m unittest discover -s dsa/tests     (from the repo root)
The same harness file runs in Pyodide in the browser; web/src/dsa/runner/pyodide.test.ts re-runs key cases there.
"""
import importlib.util
import json
import pathlib
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("harness", ROOT / "web/src/dsa/runner/harness.py")
H = importlib.util.module_from_spec(spec)
spec.loader.exec_module(H)


def run(code, fn, inp, expected=None, types=None, compare="exact", ret=None):
    p = {"code": code, "fn": fn, "input": inp, "types": types, "ret": ret}
    if expected is not None:
        p["expected"] = expected
        p["compare"] = compare
    return json.loads(H.run_test(json.dumps(p)))


def trace(code, fn, inp, types=None, max_steps=3000):
    return json.loads(H.trace_run(json.dumps({"code": code, "fn": fn, "input": inp, "types": types, "maxSteps": max_steps})))


class RunnerTests(unittest.TestCase):
    def test_pass_and_fail(self):
        code = "def add(a, b):\n    return a + b\n"
        self.assertTrue(run(code, "add", [2, 3], 5)["ok"])
        r = run(code, "add", [2, 3], 6)
        self.assertFalse(r["ok"])
        self.assertEqual(r["got"], 5)

    def test_function_name_detection(self):
        self.assertEqual(run("def twoSum(a, t):\n    return [0, 1]\n", "two_sum", [[1, 2], 3], [0, 1])["fn"], "twoSum")
        self.assertEqual(run("def two_sum(a, t):\n    return [0, 1]\n", "twoSum", [[1, 2], 3], [0, 1])["fn"], "two_sum")
        self.assertTrue(run("def solve(a, t):\n    return [0, 1]\n", "two_sum", [[1, 2], 3], [0, 1])["ok"])
        cls = "class Solution:\n    def twoSum(self, a, t):\n        return [0, 1]\n"
        self.assertTrue(run(cls, "two_sum", [[1, 2], 3], [0, 1])["ok"])
        r = run("def a():\n    pass\ndef b():\n    pass\n", "two_sum", [], None)
        self.assertIn("Several functions", r["error"])

    def test_helper_functions_are_allowed_when_main_name_matches(self):
        code = "def helper(x):\n    return x * 2\n\ndef double_all(xs):\n    return [helper(x) for x in xs]\n"
        self.assertTrue(run(code, "double_all", [[1, 2]], [2, 4])["ok"])

    def test_errors_report_line(self):
        r = run("def f(xs):\n    return xs[10]\n", "f", [[1]], 1)
        self.assertFalse(r["ok"])
        self.assertIn("IndexError", r["error"])
        self.assertIn("line 2", r["error"])
        r = run("def f(:\n  pass", "f", [], 1)
        self.assertIn("SyntaxError", r["error"])
        self.assertTrue(r.get("compile"))

    def test_recursion_error_is_friendly(self):
        r = run("def f(n):\n    return f(n + 1)\n", "f", [1], 1)
        self.assertIn("base case", r["error"])

    def test_inputs_are_copied_between_tests(self):
        code = "def f(xs):\n    xs.append(1)\n    return len(xs)\n"
        self.assertEqual(run(code, "f", [[5]], 2)["got"], 2)

    def test_linked_list_and_tree_conversion(self):
        rev = "def reverse_list(head):\n    prev = None\n    while head:\n        head.next, prev, head = prev, head, head.next\n    return prev\n"
        self.assertTrue(run(rev, "reverse_list", [[1, 2, 3]], [3, 2, 1], ["ListNode"])["ok"])
        self.assertTrue(run(rev, "reverse_list", [[]], [], ["ListNode"], ret="ListNode")["ok"])
        inv = "def invert(root):\n    if root:\n        root.left, root.right = invert(root.right), invert(root.left)\n    return root\n"
        self.assertTrue(run(inv, "invert", [[4, 2, 7, 1, 3, 6, 9]], [4, 7, 2, 9, 6, 3, 1], ["TreeNode"])["ok"])
        self.assertEqual(H.tree_to_py(H.build_tree([1, None, 2, 3])), [1, None, 2, 3])

    def test_list_of_nodes_return_type(self):
        code = "def split(head):\n    return [head, None]\n"
        r = run(code, "split", [[1, 2]], [[1, 2], []], ["ListNode"], ret="List[ListNode]")
        self.assertTrue(r["ok"], r)

    def test_compare_modes(self):
        self.assertTrue(H.same([[2, 1], [3]], [[3], [1, 2]], "unordered_nested"))
        self.assertFalse(H.same([[2, 1], [3]], [[3], [1, 2]], "exact"))
        self.assertTrue(H.same([3, 1, 2], [1, 2, 3], "unordered"))
        self.assertTrue(H.same([0.1 + 0.2, 2.5], [0.3, 2.5], "float"))
        self.assertTrue(run("def f():\n    return (1, 2)\n", "f", [], [1, 2])["ok"])

    def test_stdout_captured(self):
        r = run("def f():\n    print('hi')\n    return 1\n", "f", [], 1)
        self.assertEqual(r["stdout"], "hi\n")


class TracerTests(unittest.TestCase):
    def ev(self, t, kind):
        return [e for s in t["steps"] for e in s["ev"] if e[0] == kind]

    def test_reads_writes_and_lines(self):
        code = "def f(a):\n    x = a[0]\n    a[1] = 9\n    return a\n"
        t = trace(code, "f", [[1, 2, 3]], ["List[int]"])
        self.assertIsNone(t["error"])
        self.assertEqual(t["result"], [1, 9, 3])
        self.assertEqual([s["l"] for s in t["steps"]], [2, 3, 4])
        reads, writes = self.ev(t, "r"), self.ev(t, "w")
        self.assertEqual(reads[0][1], t["argIds"]["a"])  # events point at the argument's id
        self.assertEqual(reads[0][2:], [0, 1])
        self.assertEqual(writes[0][2:], [1, 9])
        self.assertEqual(t["steps"][0]["v"]["x"], 1)  # locals after the line ran

    def test_swap_is_two_reads_two_writes_on_one_line(self):
        code = "def f(a):\n    a[0], a[2] = a[2], a[0]\n    return a\n"
        t = trace(code, "f", [[1, 2, 3]], ["List[int]"])
        step = t["steps"][0]
        self.assertEqual([e[0] for e in step["ev"] if e[0] not in ("call", "ret")], ["r", "r", "w", "w"])
        self.assertEqual(t["result"], [3, 2, 1])

    def test_pointer_variables_tracked(self):
        code = (
            "def search(a, x):\n    lo, hi = 0, len(a) - 1\n    while lo <= hi:\n        mid = (lo + hi) // 2\n"
            "        if a[mid] == x:\n            return mid\n        if a[mid] < x:\n            lo = mid + 1\n        else:\n            hi = mid - 1\n    return -1\n"
        )
        t = trace(code, "search", [[1, 3, 5, 7, 9, 11], 9], ["List[int]", "int"])
        self.assertEqual(t["result"], 4)
        mids = [s["v"]["mid"] for s in t["steps"] if "v" in s and "mid" in s["v"]]
        self.assertEqual(mids, [2, 4])

    def test_recursion_calls_and_returns(self):
        code = "def fib(n):\n    if n < 2:\n        return n\n    return fib(n - 1) + fib(n - 2)\n"
        t = trace(code, "fib", [4])
        self.assertEqual(t["result"], 3)
        self.assertEqual(len(t["calls"]), 9)  # fib(4) makes 9 calls
        self.assertEqual(t["calls"][0]["args"], "4")
        self.assertEqual(t["calls"][0]["ret"], "3")
        self.assertEqual(max(c["depth"] for c in t["calls"]), 3)
        children = [c for c in t["calls"] if c["parent"] == 1]
        self.assertEqual([c["args"] for c in children], ["3", "2"])

    def test_step_cap_stops_infinite_loops_even_with_except(self):
        code = "def f():\n    while True:\n        try:\n            pass\n        except Exception:\n            pass\n"
        t = trace(code, "f", [], max_steps=500)
        self.assertTrue(t["truncated"])
        self.assertEqual(len(t["steps"]), 500)

    def test_linked_list_heap(self):
        code = "def reverse_list(head):\n    prev = None\n    cur = head\n    while cur:\n        nxt = cur.next\n        cur.next = prev\n        prev = cur\n        cur = nxt\n    return prev\n"
        t = trace(code, "reverse_list", [[1, 2, 3]], ["ListNode"])
        self.assertEqual(t["result"], [3, 2, 1])
        self.assertEqual(len(t["argHeap"]), 3)
        first = t["args"]["head"]["$n"]
        self.assertEqual(t["argHeap"][str(first)]["v"], 1)
        # some step rewires node 1's next to None
        rewired = [s for s in t["steps"] if s.get("h", {}).get(str(first), {}).get("next", "x") is None]
        self.assertTrue(rewired)

    def test_tree_heap(self):
        code = "def depth(root):\n    if not root:\n        return 0\n    return 1 + max(depth(root.left), depth(root.right))\n"
        t = trace(code, "depth", [[3, 9, 20, None, None, 15, 7]], ["TreeNode"])
        self.assertEqual(t["result"], 3)
        self.assertEqual(len(t["argHeap"]), 5)

    def test_dp_table_writes_visible_via_locals(self):
        code = "def f(n):\n    dp = [0] * (n + 1)\n    dp[1] = 1\n    for i in range(2, n + 1):\n        dp[i] = dp[i - 1] + dp[i - 2]\n    return dp[n]\n"
        t = trace(code, "f", [5])
        self.assertEqual(t["result"], 5)
        last = [s["v"]["dp"]["$l"] for s in t["steps"] if "v" in s and "dp" in s["v"]][-1]
        self.assertEqual(last, [0, 1, 1, 2, 3, 5])

    def test_string_reads_are_tracked(self):
        code = "def f(s):\n    i, j = 0, len(s) - 1\n    while i < j and s[i] == s[j]:\n        i += 1\n        j -= 1\n    return i >= j\n"
        t = trace(code, "f", ["abba"], ["str"])
        self.assertTrue(t["result"])
        reads = self.ev(t, "r")
        self.assertTrue(reads and all(e[1] == t["argIds"]["s"] for e in reads))

    def test_errors_inside_trace(self):
        t = trace("def f(a):\n    return a[5]\n", "f", [[1]], ["List[int]"])
        self.assertIn("IndexError", t["error"])
        self.assertTrue(t["steps"])

    def test_graph_containers_serialised(self):
        code = (
            "from collections import deque\n"
            "def bfs(n, edges, s):\n    g = {i: [] for i in range(n)}\n    for u, v in edges:\n        g[u].append(v)\n        g[v].append(u)\n"
            "    seen = {s}\n    q = deque([s])\n    order = []\n    while q:\n        u = q.popleft()\n        order.append(u)\n"
            "        for v in sorted(g[u]):\n            if v not in seen:\n                seen.add(v)\n                q.append(v)\n    return order\n"
        )
        t = trace(code, "bfs", [4, [[0, 1], [0, 2], [2, 3]], 0], ["int", "List[List[int]]", "int"])
        self.assertEqual(t["result"], [0, 1, 2, 3])
        kinds = {next(iter(v)) for s in t["steps"] for k, v in s.get("v", {}).items() if isinstance(v, dict) and k in ("q", "seen")}
        self.assertEqual(kinds, {"$q", "$s"})


if __name__ == "__main__":
    unittest.main()
