"""
DSA Practice runner + tracer. Runs inside Pyodide (Web Worker) in the browser, and with plain CPython
in the problem builder, the validator and the unit tests — the same file everywhere.

Public entry points (all take/return JSON strings so the JS bridge stays trivial):
  run_test(payload_json)   -> one test case: PASS/FAIL, got, runtime, error, stdout
  trace_run(payload_json)  -> step-by-step execution trace for the visualizer
"""
import sys, json, time, math, io, re, copy, traceback, contextlib

USER_FILE = "<user>"


# ----------------------------------------------------------------------------- data structures
class ListNode:
    def __init__(self, val=0, next=None):
        self.val = val
        self.next = next

    def __repr__(self):
        return f"ListNode({self.val})"


class TreeNode:
    def __init__(self, val=0, left=None, right=None):
        self.val = val
        self.left = left
        self.right = right

    def __repr__(self):
        return f"TreeNode({self.val})"


def build_list(xs):
    head = cur = None
    for x in xs or []:
        node = ListNode(x)
        if head is None:
            head = cur = node
        else:
            cur.next = node
            cur = node
    return head


def list_to_py(node, cap=10000):
    out, seen = [], set()
    while node is not None and len(out) < cap:
        if id(node) in seen:
            out.append("<cycle>")
            break
        seen.add(id(node))
        out.append(node.val)
        node = node.next
    return out


def build_tree(xs):
    """Level-order list (LeetCode style, None for gaps) -> TreeNode."""
    if not xs or xs[0] is None:
        return None
    root = TreeNode(xs[0])
    queue, i = [root], 1
    qi = 0
    while qi < len(queue) and i < len(xs):
        node = queue[qi]
        qi += 1
        if i < len(xs) and xs[i] is not None:
            node.left = TreeNode(xs[i])
            queue.append(node.left)
        i += 1
        if i < len(xs) and xs[i] is not None:
            node.right = TreeNode(xs[i])
            queue.append(node.right)
        i += 1
    return root


def tree_to_py(root, cap=10000):
    if root is None:
        return []
    out, queue, qi = [], [root], 0
    while qi < len(queue) and len(out) < cap:
        node = queue[qi]
        qi += 1
        if node is None:
            out.append(None)
            continue
        out.append(node.val)
        queue.append(node.left)
        queue.append(node.right)
    while out and out[-1] is None:
        out.pop()
    return out


# ----------------------------------------------------------------------------- tracked containers (tracer only)
_EVENTS = None  # list while tracing, else None
_QUIET = [0]


def _ev(e):
    if _EVENTS is not None and not _QUIET[0]:
        _EVENTS.append(e)


class TrackedList(list):
    """A list that logs element reads and writes for the visualizer."""

    def _norm(self, i):
        return i + len(self) if isinstance(i, int) and i < 0 else i

    def __getitem__(self, i):
        v = list.__getitem__(self, i)
        if isinstance(i, int):
            _ev(("r", self, self._norm(i), v))
        return v

    def __setitem__(self, i, v):
        if isinstance(i, int):
            j = self._norm(i)
            list.__setitem__(self, i, v)
            _ev(("w", self, j, v))
        else:
            list.__setitem__(self, i, v)
            _ev(("W", self))

    def __iter__(self):
        i = 0
        while i < len(self):
            v = list.__getitem__(self, i)
            _ev(("r", self, i, v))
            yield v
            i += 1

    def append(self, v):
        list.append(self, v)
        _ev(("push", self, len(self) - 1, v))

    def pop(self, i=-1):
        j = self._norm(i)
        v = list.pop(self, i)
        _ev(("pop", self, j, v))
        return v

    def insert(self, i, v):
        list.insert(self, i, v)
        _ev(("ins", self, min(self._norm(i), len(self) - 1), v))


class TrackedStr(str):
    """A str that logs character reads."""

    def __getitem__(self, i):
        v = str.__getitem__(self, i)
        if isinstance(i, int):
            _ev(("r", self, i + len(self) if i < 0 else i, v))
        return v


def _track(v):
    if type(v) is list:
        return TrackedList(_track(x) for x in v)
    if type(v) is str and len(v) <= 400:
        return TrackedStr(v)
    return v


def _untrack(v):
    if isinstance(v, list):
        return [_untrack(x) for x in list.__iter__(v)]
    if isinstance(v, TrackedStr):
        return str.__str__(v)
    if isinstance(v, tuple):
        return [_untrack(x) for x in v]
    return v


# ----------------------------------------------------------------------------- conversion & comparison
def convert_in(value, typ, tracked=False):
    t = (typ or "").replace(" ", "")
    if t == "ListNode":
        return build_list(value)
    if t == "TreeNode":
        return build_tree(value)
    if t in ("List[ListNode]", "list[ListNode]"):
        return [build_list(x) for x in value]
    v = copy.deepcopy(value)
    return _track(v) if tracked else v


def convert_out(value, ret_type=None):
    rt = (ret_type or "").replace(" ", "")
    if value is None and rt in ("ListNode", "TreeNode", "Optional[ListNode]", "Optional[TreeNode]"):
        return []
    if isinstance(value, list) and rt in ("List[ListNode]", "List[TreeNode]", "List[Optional[ListNode]]", "List[Optional[TreeNode]]"):
        inner = "ListNode" if "ListNode" in rt else "TreeNode"
        return [convert_out(x, inner) for x in list.__iter__(value)]
    _QUIET[0] += 1
    try:
        if isinstance(value, ListNode):
            return list_to_py(value)
        if isinstance(value, TreeNode):
            return tree_to_py(value)
        if isinstance(value, (set, frozenset)):
            return sorted((convert_out(x) for x in value), key=_key)
        if isinstance(value, dict):
            return {str(k): convert_out(v) for k, v in value.items()}
        if isinstance(value, list):
            return [convert_out(x) for x in list.__iter__(value)]
        if isinstance(value, tuple):
            return [convert_out(x) for x in value]
        if isinstance(value, TrackedStr):
            return str.__str__(value)
        if isinstance(value, float) and (math.isinf(value) or math.isnan(value)):
            return str(value)
        if value is None or isinstance(value, (bool, int, float, str)):
            return value
        if hasattr(value, "__iter__"):
            return [convert_out(x) for x in value]
        return repr(value)
    finally:
        _QUIET[0] -= 1


def _key(x):
    return json.dumps(x, sort_keys=True, default=str)


def _close(a, b):
    if isinstance(a, bool) or isinstance(b, bool):
        return a == b
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return math.isclose(a, b, rel_tol=1e-6, abs_tol=1e-6)
    if isinstance(a, list) and isinstance(b, list):
        return len(a) == len(b) and all(_close(x, y) for x, y in zip(a, b))
    return a == b


def same(got, expected, mode="exact"):
    if mode == "float":
        return _close(got, expected)
    if mode == "unordered" and isinstance(got, list) and isinstance(expected, list):
        return sorted(map(_key, got)) == sorted(map(_key, expected))
    if mode == "unordered_nested" and isinstance(got, list) and isinstance(expected, list):
        norm = lambda xs: sorted(_key(sorted(x, key=_key) if isinstance(x, list) else x) for x in xs)
        return norm(got) == norm(expected)
    return _key(got) == _key(expected)


# ----------------------------------------------------------------------------- loading user code
def _snake(name):
    s = re.sub(r"(?<=[a-z0-9])([A-Z])", r"_\1", name)
    return s.lower()


def _camel(name):
    parts = name.split("_")
    return parts[0] + "".join(p[:1].upper() + p[1:] for p in parts[1:])


class UserCodeError(Exception):
    pass


def load_function(code, required):
    """Compile user code and find the function: required name, its snake/camel form,
    a `class Solution` method of that name, or the only top-level def in the file."""
    ns = {"__name__": "__user__", "ListNode": ListNode, "TreeNode": TreeNode}
    exec("from typing import *\nimport collections, heapq, math, bisect, itertools, functools", ns)
    try:
        compiled = compile(code, USER_FILE, "exec")
    except SyntaxError as e:
        raise UserCodeError(f"SyntaxError on line {e.lineno}: {e.msg}")
    with contextlib.redirect_stdout(io.StringIO()):
        exec(compiled, ns)
    for name in (required, _snake(required), _camel(required)):
        f = ns.get(name)
        if callable(f) and not isinstance(f, type):
            return f, name
    sol = ns.get("Solution")
    if isinstance(sol, type):
        inst = sol()
        for name in (required, _snake(required), _camel(required)):
            if hasattr(inst, name):
                return getattr(inst, name), f"Solution.{name}"
    user_defs = [
        (k, v)
        for k, v in ns.items()
        if callable(v) and getattr(getattr(v, "__code__", None), "co_filename", "") == USER_FILE and not isinstance(v, type)
    ]
    if len(user_defs) == 1:
        return user_defs[0][1], user_defs[0][0]
    if not user_defs:
        raise UserCodeError(f"Define a function named {required}(…).")
    raise UserCodeError(f"Several functions found ({', '.join(k for k, _ in user_defs)}); name the main one {required}.")


def _error_text(e, code_lines=None):
    tb = traceback.extract_tb(e.__traceback__)
    user = [f for f in tb if f.filename == USER_FILE]
    where = f" (line {user[-1].lineno})" if user else ""
    return f"{type(e).__name__}: {e}{where}"


# ----------------------------------------------------------------------------- run one test
def run_test(payload_json):
    p = json.loads(payload_json)
    out = io.StringIO()
    res = {"ok": False, "got": None, "ms": 0, "error": None, "stdout": ""}
    try:
        fn, used = load_function(p["code"], p["fn"])
        res["fn"] = used
        args = [convert_in(v, t) for v, t in zip(p["input"], p.get("types") or [None] * len(p["input"]))]
        with contextlib.redirect_stdout(out):
            t0 = time.perf_counter()
            got = fn(*args)
            res["ms"] = round((time.perf_counter() - t0) * 1000, 3)
        res["got"] = convert_out(got, p.get("ret"))
        if "expected" in p:
            res["ok"] = same(res["got"], p["expected"], p.get("compare") or "exact")
    except UserCodeError as e:
        res["error"] = str(e)
        res["compile"] = True
    except RecursionError as e:
        res["error"] = "RecursionError: maximum recursion depth exceeded — check your base case."
    except Exception as e:
        res["error"] = _error_text(e)
    res["stdout"] = out.getvalue()[-2000:]
    return json.dumps(res, default=str)


# ----------------------------------------------------------------------------- tracer
class TraceLimit(BaseException):
    """BaseException so a user's `except Exception:` can't swallow the step cap."""


class _Ids:
    def __init__(self):
        self.ids = {}
        self.keep = []

    def of(self, obj):
        k = id(obj)
        if k not in self.ids:
            self.ids[k] = len(self.ids) + 1
            self.keep.append(obj)  # keep alive so ids are never reused during the trace
        return self.ids[k]


MAX_SEQ = 80
MAX_NODES = 80


class Tracer:
    def __init__(self, max_steps):
        self.max_steps = max_steps
        self.steps = []
        self.calls = []
        self.heap = {}  # node id -> serialized (last emitted)
        self.ids = _Ids()
        self.pending = {}  # frame -> line
        self.frame_call = {}  # frame -> call id
        self.last_locals = {}  # call id -> {name: json}
        self.events = []
        self.truncated = False
        self.stack = []

    # ---- serialization
    def ser(self, v, depth=0, nodes=None):
        if v is None or isinstance(v, bool):
            return v
        if isinstance(v, int):
            return v if abs(v) < 2**53 else str(v)
        if isinstance(v, float):
            return v if math.isfinite(v) else str(v)
        if isinstance(v, str):
            return str.__str__(v)[:200]
        if isinstance(v, ListNode) or isinstance(v, TreeNode):
            nid = self.ids.of(v)
            if nodes is not None:
                nodes.append(v)
            return {"$n": nid}
        if depth >= 3:
            return {"$o": type(v).__name__}
        if isinstance(v, list):
            items = list.__getitem__(v, slice(0, MAX_SEQ))
            return {"$l": [self.ser(x, depth + 1, nodes) for x in items], "id": self.ids.of(v), "n": len(v)}
        if isinstance(v, tuple):
            return {"$t": [self.ser(x, depth + 1, nodes) for x in v[:MAX_SEQ]]}
        if isinstance(v, (set, frozenset)):
            items = sorted(v, key=_key)[:MAX_SEQ]
            return {"$s": [self.ser(x, depth + 1, nodes) for x in items], "n": len(v)}
        if isinstance(v, dict):
            items = list(v.items())[:40]
            return {"$d": [[self.ser(k, depth + 1, nodes), self.ser(x, depth + 1, nodes)] for k, x in items], "n": len(v)}
        tname = type(v).__name__
        if tname == "deque":
            return {"$q": [self.ser(x, depth + 1, nodes) for x in list(v)[:MAX_SEQ]], "n": len(v), "id": self.ids.of(v)}
        if callable(v) or tname in ("module", "type"):
            return None
        return {"$o": tname}

    def snapshot(self, frame, cid):
        nodes = []
        cur = {}
        for k, v in list(frame.f_locals.items()):
            if k.startswith("__") or k == "self":
                continue
            s = self.ser(v, 0, nodes)
            if s is None and v is not None:
                continue
            cur[k] = json.dumps(s, separators=(",", ":"))
        prev = self.last_locals.get(cid, {})
        changed = {k: json.loads(j) for k, j in cur.items() if prev.get(k) != j}
        removed = [k for k in prev if k not in cur]
        self.last_locals[cid] = cur
        heap = self.heap_delta(nodes)
        return changed, removed, heap

    def heap_delta(self, roots):
        out = {}
        seen = set()
        todo = list(roots)
        while todo and len(seen) < MAX_NODES:
            n = todo.pop()
            nid = self.ids.of(n)
            if nid in seen:
                continue
            seen.add(nid)
            if isinstance(n, ListNode):
                nxt = n.next if isinstance(n.next, ListNode) else None
                rec = {"k": "l", "v": self.ser(n.val, 2), "next": self.ids.of(nxt) if nxt else None}
                if nxt:
                    todo.append(nxt)
            else:
                l = n.left if isinstance(n.left, TreeNode) else None
                r = n.right if isinstance(n.right, TreeNode) else None
                rec = {"k": "t", "v": self.ser(n.val, 2), "left": self.ids.of(l) if l else None, "right": self.ids.of(r) if r else None}
                if l:
                    todo.append(l)
                if r:
                    todo.append(r)
            j = json.dumps(rec, separators=(",", ":"))
            if self.heap.get(nid) != j:
                self.heap[nid] = j
                out[str(nid)] = rec
        return out

    def flush_events(self):
        out = []
        for e in self.events:
            kind, obj = e[0], e[1]
            oid = self.ids.of(obj)
            if kind in ("r", "w", "push", "pop", "ins"):
                out.append([kind, oid, e[2], self.ser(e[3], 2)])
            elif kind == "W":
                out.append(["W", oid])
            else:
                out.append(list(e))
        self.events.clear()
        return out

    def emit(self, frame, line, extra=None):
        cid = self.frame_call.get(frame)
        changed, removed, heap = self.snapshot(frame, cid)
        step = {"l": line, "c": cid, "ev": self.flush_events()}
        if changed:
            step["v"] = changed
        if removed:
            step["x"] = removed
        if heap:
            step["h"] = heap
        if extra:
            step.update(extra)
        self.steps.append(step)
        if len(self.steps) >= self.max_steps:
            self.truncated = True
            raise TraceLimit()

    # ---- sys.settrace hooks
    def global_trace(self, frame, event, arg):
        if event != "call" or frame.f_code.co_filename != USER_FILE or frame.f_code.co_name.startswith("<"):
            return None
        parent = self.stack[-1] if self.stack else None
        # the caller's current line has run partly (it made this call): record that progress first
        caller = frame.f_back
        if caller in self.pending and self.events:
            self.emit(caller, self.pending[caller])
        cid = len(self.calls) + 1
        args, pnames = [], []
        for name in frame.f_code.co_varnames[: frame.f_code.co_argcount]:
            if name == "self":
                continue
            v = frame.f_locals.get(name)
            args.append(_short(v))
            pnames.append(name)
        self.calls.append({"id": cid, "parent": parent, "fn": frame.f_code.co_name, "args": ", ".join(args), "argv": args, "params": pnames, "line": frame.f_lineno, "depth": len(self.stack)})
        self.stack.append(cid)
        self.frame_call[frame] = cid
        self.events.append(("call", cid))
        return self.local_trace

    def local_trace(self, frame, event, arg):
        if event == "line":
            if frame in self.pending:
                self.emit(frame, self.pending[frame])
            self.pending[frame] = frame.f_lineno
        elif event == "return":
            line = self.pending.pop(frame, frame.f_lineno)
            cid = self.frame_call.get(frame)
            ret = self.ser(arg)
            self.emit(frame, line, {"ret": ret})
            if self.calls and cid:
                self.calls[cid - 1]["ret"] = _short(arg)
            if self.stack:
                self.stack.pop()
            self.events.append(("ret", cid))
            self.frame_call.pop(frame, None)
        elif event == "exception":
            pass
        return self.local_trace


def _short(v):
    try:
        if isinstance(v, (ListNode, TreeNode)):
            return f"node({v.val})"
        if isinstance(v, list):
            r = repr(_untrack(v))
        elif isinstance(v, TrackedStr):
            r = repr(str.__str__(v))
        else:
            r = repr(v)
    except Exception:
        r = type(v).__name__
    return r if len(r) <= 40 else r[:37] + "…"


def trace_run(payload_json):
    """Execute the user's function on one input with sys.settrace, recording every executed line."""
    global _EVENTS
    p = json.loads(payload_json)
    tr = Tracer(int(p.get("maxSteps") or 3000))
    res = {"steps": tr.steps, "calls": tr.calls, "truncated": False, "error": None, "result": None, "stdout": ""}
    out = io.StringIO()
    try:
        fn, used = load_function(p["code"], p["fn"])
        res["fn"] = used
        args = [convert_in(v, t, tracked=True) for v, t in zip(p["input"], p.get("types") or [None] * len(p["input"]))]
        # The visualizer's "primary" structures: ids of the (tracked) arguments, by parameter name
        res["args"] = {}
        names = list(getattr(getattr(fn, "__code__", None), "co_varnames", ()))
        names = [n for n in names[: fn.__code__.co_argcount] if n != "self"] if hasattr(fn, "__code__") else []
        res["argIds"] = {}
        for i, a in enumerate(args):
            name = names[i] if i < len(names) else f"arg{i}"
            res["args"][name] = tr.ser(a)
            if isinstance(a, (list, str)):
                res["argIds"][name] = tr.ids.of(a)
        res["argHeap"] = {}
        nodes = []
        for a in args:
            tr.ser(a, 0, nodes)
        res["argHeap"] = tr.heap_delta(nodes)
        _EVENTS = tr.events
        sys.settrace(tr.global_trace)
        try:
            with contextlib.redirect_stdout(out):
                got = fn(*args)
        finally:
            sys.settrace(None)
            _EVENTS = None
        res["result"] = convert_out(got, p.get("ret"))
    except TraceLimit:
        res["truncated"] = True
    except UserCodeError as e:
        res["error"] = str(e)
    except RecursionError:
        res["error"] = "RecursionError: maximum recursion depth exceeded — check your base case."
    except Exception as e:
        res["error"] = _error_text(e)
    finally:
        sys.settrace(None)
        _EVENTS = None
    res["truncated"] = res["truncated"] or tr.truncated
    res["stdout"] = out.getvalue()[-2000:]
    return json.dumps(res, default=str, separators=(",", ":"))
