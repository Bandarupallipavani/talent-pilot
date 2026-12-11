from _fam import Fam, arr, code

T = "Queue"
SVC = ["Infosys", "TCS", "Wipro", "Accenture", "Cognizant"]
PROD = ["Amazon", "Microsoft", "Google", "Flipkart", "Adobe"]


def Q(title, fn, st, body, brute, sub, ret="List[int]", params=None, **kw):
    params = params or [("nums", "List[int]")]
    sig = ", ".join(p for p, _ in params)
    bb = brute if brute.startswith("def ") else f"def {fn}({sig}):\n    return {brute}\n"
    return dict(title=title, fn=fn, statement=st, solution=code(f"def {fn}({sig}):", body), brute=bb, sub=sub, ret=ret, params=params, **kw)


N = [("n", "int")]
GRID = [("grid", "List[List[int]]")]


def hot_potato(k):
    return Q(f"Elimination Order With Step {k}", f"elimination_order_{k}", f"People 1..n stand in a circle (a queue). Repeatedly move the front person to the back {k - 1} time{'s' if k > 2 else ''}, then remove the next person. Return the order in which people are removed.",
             f"from collections import deque\nq = deque(range(1, n + 1))\nout = []\nwhile q:\n    q.rotate(-({k} - 1))\n    out.append(q.popleft())\nreturn out",
             f"def elimination_order_{k}(n):\n    people, i, out = list(range(1, n + 1)), 0, []\n    while people:\n        i = (i + {k} - 1) % len(people)\n        out.append(people.pop(i))\n    return out\n", "Simulation", params=N, kind="n")


def rotate_q(k):
    return Q(f"Rotate a Queue {k} Time{'s' if k > 1 else ''}", f"rotate_queue_{k}", f"Dequeue the front element and enqueue it at the back, {k} time{'s' if k > 1 else ''}. Return the queue (front first).",
             f"from collections import deque\nq = deque(nums)\nfor _ in range({k} if q else 0):\n    q.append(q.popleft())\nreturn list(q)", f"nums[{k} % len(nums):] + nums[:{k} % len(nums)] if nums else []", "Simulation")


def reverse_first(k):
    return Q(f"Reverse the First {k} Elements of a Queue", f"reverse_first_{k}", f"Reverse the order of the first {k} elements of the queue (all of them if there are fewer), keeping the rest in order. Use a stack for the first {k}.",
             f"from collections import deque\nq = deque(nums)\nstack = []\nfor _ in range(min({k}, len(q))):\n    stack.append(q.popleft())\nout = []\nwhile stack:\n    out.append(stack.pop())\nreturn out + list(q)", f"nums[:{k}][::-1] + nums[{k}:]", "Simulation")


BASIC = [hot_potato(k) for k in range(2, 8)] + [rotate_q(k) for k in range(1, 6)] + [reverse_first(k) for k in range(1, 6)] + [
    Q("Queue Operations", "queue_operations", "Process ops: [\"enqueue\", x], [\"dequeue\"] (returns the removed front), [\"front\"], [\"empty\"] (bool). Return the outputs of every non-enqueue operation; dequeue/front are only called on a non-empty queue.",
      "from collections import deque\nq, out = deque(), []\nfor op in ops:\n    if op[0] == 'enqueue':\n        q.append(op[1])\n    elif op[0] == 'dequeue':\n        out.append(q.popleft())\n    elif op[0] == 'front':\n        out.append(q[0])\n    else:\n        out.append(not q)\nreturn out",
      "def queue_operations(ops):\n    q, out = [], []\n    for op in ops:\n        if op[0] == 'enqueue':\n            q = q + [op[1]]\n        elif op[0] == 'dequeue':\n            out.append(q[0])\n            q = q[1:]\n        elif op[0] == 'front':\n            out.append(q[0])\n        else:\n            out.append(len(q) == 0)\n    return out\n", "Simulation", "List", [("ops", "List[List]")], kind="qops"),
    Q("Reverse a Queue", "reverse_queue", "Reverse the queue using a stack (dequeue everything onto the stack, then pop back).", "from collections import deque\nq = deque(nums)\nstack = []\nwhile q:\n    stack.append(q.popleft())\nwhile stack:\n    q.append(stack.pop())\nreturn list(q)", "nums[::-1]", "Simulation"),
    Q("Interleave the Halves of a Queue", "interleave_halves", "The queue has even length. Interleave its first half with its second half: a1, b1, a2, b2, …", "from collections import deque\nq = deque(nums)\nhalf = deque(q.popleft() for _ in range(len(nums) // 2))\nout = []\nwhile half:\n    out.append(half.popleft())\n    out.append(q.popleft())\nreturn out", "[x for pair in zip(nums[:len(nums) // 2], nums[len(nums) // 2:]) for x in pair]", "Simulation", kind="even"),
    Q("Generate Binary Numbers 1 to n", "generate_binary", "Return the binary representations of 1..n as strings, generated with a queue (start from '1', append '0' and '1').", "from collections import deque\nq = deque(['1'])\nout = []\nfor _ in range(n):\n    x = q.popleft()\n    out.append(x)\n    q.append(x + '0')\n    q.append(x + '1')\nreturn out", "[bin(i)[2:] for i in range(1, n + 1)]", "BFS", "List[str]", N, kind="n"),
]


def circular(c):
    return Q(f"Circular Queue With Capacity {c}", f"circular_queue_{c}", f"Simulate a circular queue of capacity {c} backed by a fixed array of size {c}. Ops: [\"enqueue\", x] → bool (False if full), [\"dequeue\"] → bool (False if empty), [\"front\"]/[\"rear\"] → value or -1 if empty, [\"full\"]/[\"empty\"] → bool. Return every op's result.",
             f"buf = [0] * {c}\nhead = size = 0\nout = []\nfor op in ops:\n    name = op[0]\n    if name == 'enqueue':\n        if size == {c}:\n            out.append(False)\n        else:\n            buf[(head + size) % {c}] = op[1]\n            size += 1\n            out.append(True)\n    elif name == 'dequeue':\n        if size == 0:\n            out.append(False)\n        else:\n            head = (head + 1) % {c}\n            size -= 1\n            out.append(True)\n    elif name == 'front':\n        out.append(buf[head] if size else -1)\n    elif name == 'rear':\n        out.append(buf[(head + size - 1) % {c}] if size else -1)\n    elif name == 'full':\n        out.append(size == {c})\n    else:\n        out.append(size == 0)\nreturn out",
             f"def circular_queue_{c}(ops):\n    q, out = [], []\n    for op in ops:\n        n = op[0]\n        if n == 'enqueue':\n            ok = len(q) < {c}\n            if ok:\n                q.append(op[1])\n            out.append(ok)\n        elif n == 'dequeue':\n            out.append(bool(q))\n            q = q[1:]\n        elif n == 'front':\n            out.append(q[0] if q else -1)\n        elif n == 'rear':\n            out.append(q[-1] if q else -1)\n        elif n == 'full':\n            out.append(len(q) == {c})\n        else:\n            out.append(not q)\n    return out\n", "Circular queue", "List", [("ops", "List[List]")], kind="circ")


def recent_calls(t):
    return Q(f"Number of Recent Calls Within {t} ms", f"recent_calls_{t}", f"`nums` are increasing request times. For each request at time x, return how many requests happened in [x − {t}, x] (including it). Use a queue of times.",
             f"from collections import deque\nq, out = deque(), []\nfor x in nums:\n    q.append(x)\n    while q[0] < x - {t}:\n        q.popleft()\n    out.append(len(q))\nreturn out", f"[sum(1 for y in nums[:i + 1] if y >= x - {t}) for i, x in enumerate(nums)]", "Simulation", kind="times", span=t)


def moving_avg(k):
    return Q(f"Moving Average of the Last {k}", f"moving_average_{k}", f"For each new value in the stream `nums`, return the average of the last {k} values (or all values so far if fewer).",
             f"from collections import deque\nq, total, out = deque(), 0, []\nfor x in nums:\n    q.append(x)\n    total += x\n    if len(q) > {k}:\n        total -= q.popleft()\n    out.append(total / len(q))\nreturn out", f"[sum(nums[max(0, i - {k} + 1):i + 1]) / len(nums[max(0, i - {k} + 1):i + 1]) for i in range(len(nums))]", "Simulation", "List[float]", compare="float")


def josephus(k):
    return Q(f"Josephus Survivor With Step {k}", f"josephus_survivor_{k}", f"People 1..n stand in a circle; every {k}-th person is removed until one remains. Return the survivor (use the recurrence J(n) = (J(n − 1) + {k}) mod n).",
             f"survivor = 0\nfor m in range(2, n + 1):\n    survivor = (survivor + {k}) % m\nreturn survivor + 1", f"def josephus_survivor_{k}(n):\n    from collections import deque\n    q = deque(range(1, n + 1))\n    while len(q) > 1:\n        q.rotate(-({k} - 1))\n        q.popleft()\n    return q[0]\n", "Simulation", "int", N, kind="n1")


def round_robin(qt):
    return Q(f"Round-Robin Completion Order With Quantum {qt}", f"round_robin_{qt}", f"Process i needs nums[i] units of CPU (≥ 1). A round-robin scheduler with time quantum {qt} serves a queue of processes in index order. Return the indices in the order the processes finish.",
             f"from collections import deque\nq = deque((i, t) for i, t in enumerate(nums))\nout = []\nwhile q:\n    i, t = q.popleft()\n    if t <= {qt}:\n        out.append(i)\n    else:\n        q.append((i, t - {qt}))\nreturn out", f"sorted(range(len(nums)), key=lambda i: ((nums[i] - 1) // {qt}, i))", "Simulation", kind="pos")


EASY = [circular(c) for c in range(1, 7)] + [recent_calls(t) for t in [3, 10, 50, 100]] + [moving_avg(k) for k in range(2, 7)] + [josephus(k) for k in range(2, 9)] + [round_robin(q) for q in range(1, 7)] + [
    Q("Time Needed to Buy Tickets", "time_required_to_buy", "People queue to buy tickets; person i wants nums[i] tickets and each purchase takes 1 second, after which they rejoin the back if they need more. Return how long person `k` takes to finish.", "total = 0\nfor i, t in enumerate(nums):\n    total += min(t, nums[k]) if i <= k else min(t, nums[k] - 1)\nreturn total",
      "def time_required_to_buy(nums, k):\n    from collections import deque\n    q, t = deque(enumerate(nums)), 0\n    while True:\n        i, need = q.popleft()\n        t += 1\n        if need == 1:\n            if i == k:\n                return t\n        else:\n            q.append((i, need - 1))\n", "Simulation", "int", [("nums", "List[int]"), ("k", "int")], kind="tickets"),
    Q("Students Unable to Eat Lunch", "count_students", "Students (queue) and sandwiches (stack, index 0 on top) are 0/1 preferences. The front student takes the top sandwich if it matches, otherwise goes to the back. Return how many students can't eat.", "from collections import Counter\nc = Counter(students)\nfor s in sandwiches:\n    if c[s] == 0:\n        break\n    c[s] -= 1\nreturn c[0] + c[1]",
      "def count_students(students, sandwiches):\n    from collections import deque\n    q, st = deque(students), list(sandwiches)\n    misses = 0\n    while q and misses < len(q):\n        if q[0] == st[0]:\n            q.popleft()\n            st.pop(0)\n            misses = 0\n        else:\n            q.append(q.popleft())\n            misses += 1\n    return len(q)\n", "Simulation", "int", [("students", "List[int]"), ("sandwiches", "List[int]")], kind="lunch"),
    Q("First Unique Number After Each Addition", "first_unique_stream", "Numbers arrive one by one. After each arrival, return the first number (in arrival order) that has appeared exactly once so far, or -1.", "from collections import deque, Counter\nc, q, out = Counter(), deque(), []\nfor x in nums:\n    c[x] += 1\n    q.append(x)\n    while q and c[q[0]] > 1:\n        q.popleft()\n    out.append(q[0] if q else -1)\nreturn out", "[next((y for y in nums[:i + 1] if nums[:i + 1].count(y) == 1), -1) for i in range(len(nums))]", "Amortised design", lo=0, hi=5),
    Q("Stack Using Two Queues", "stack_with_queues", "Implement a stack with queues only. Ops: [\"push\", x], [\"pop\"] → value, [\"top\"] → value, [\"empty\"] → bool (pop/top only on non-empty). Return the outputs of non-push ops.", "from collections import deque\nq, out = deque(), []\nfor op in ops:\n    if op[0] == 'push':\n        q.append(op[1])\n        for _ in range(len(q) - 1):\n            q.append(q.popleft())\n    elif op[0] == 'pop':\n        out.append(q.popleft())\n    elif op[0] == 'top':\n        out.append(q[0])\n    else:\n        out.append(not q)\nreturn out",
      "def stack_with_queues(ops):\n    st, out = [], []\n    for op in ops:\n        if op[0] == 'push':\n            st.append(op[1])\n        elif op[0] == 'pop':\n            out.append(st.pop())\n        elif op[0] == 'top':\n            out.append(st[-1])\n        else:\n            out.append(not st)\n    return out\n", "Amortised design", "List", [("ops", "List[List]")], kind="sops"),
]


def knight(n):
    return Q(f"Minimum Knight Moves on a {n}×{n} Board", f"knight_moves_{n}", f"Return the minimum number of knight moves from (sr, sc) to (tr, tc) on an {n}×{n} board, or -1 if unreachable. Use BFS.",
             f"from collections import deque\nif (sr, sc) == (tr, tc):\n    return 0\nseen = {{(sr, sc)}}\nq = deque([(sr, sc, 0)])\nwhile q:\n    r, c, d = q.popleft()\n    for dr, dc in ((1, 2), (2, 1), (-1, 2), (-2, 1), (1, -2), (2, -1), (-1, -2), (-2, -1)):\n        nr, nc = r + dr, c + dc\n        if 0 <= nr < {n} and 0 <= nc < {n} and (nr, nc) not in seen:\n            if (nr, nc) == (tr, tc):\n                return d + 1\n            seen.add((nr, nc))\n            q.append((nr, nc, d + 1))\nreturn -1",
             f"def knight_moves_{n}(sr, sc, tr, tc):\n    INF = 10**9\n    d = {{(r, c): INF for r in range({n}) for c in range({n})}}\n    d[(sr, sc)] = 0\n    for _ in range({n} * {n}):\n        for (r, c), v in list(d.items()):\n            for dr, dc in ((1, 2), (2, 1), (-1, 2), (-2, 1), (1, -2), (2, -1), (-1, -2), (-2, -1)):\n                if (r + dr, c + dc) in d and v + 1 < d[(r + dr, c + dc)]:\n                    d[(r + dr, c + dc)] = v + 1\n    return d[(tr, tc)] if d[(tr, tc)] < INF else -1\n",
             "BFS", "int", [("sr", "int"), ("sc", "int"), ("tr", "int"), ("tc", "int")], kind="knight", n=n)


def ops_to_reach(m):
    return Q(f"Fewest Operations to Reach n With +1 and ×{m}", f"min_ops_plus1_times_{m}", f"Starting from 1, each operation is +1 or ×{m}. Return the fewest operations to reach n (n ≥ 1), using BFS over values ≤ n.",
             f"from collections import deque\ndist = {{1: 0}}\nq = deque([1])\nwhile q:\n    x = q.popleft()\n    if x == n:\n        return dist[x]\n    for y in (x + 1, x * {m}):\n        if y <= n and y not in dist:\n            dist[y] = dist[x] + 1\n            q.append(y)\nreturn -1",
             f"def min_ops_plus1_times_{m}(n):\n    best = [0] * (n + 1)\n    for v in range(2, n + 1):\n        best[v] = best[v - 1] + 1\n        if v % {m} == 0 and v // {m} >= 1:\n            best[v] = min(best[v], best[v // {m}] + 1)\n    return best[n]\n", "BFS", "int", N, kind="n1big")


def reachable_k(k):
    return Q(f"Cells Reachable in At Most {k} Steps", f"cells_within_{k}_steps", f"0 = open, 1 = wall. Starting from the top-left cell (always open), count the open cells reachable within at most {k} up/down/left/right steps.",
             f"from collections import deque\nrows, cols = len(grid), len(grid[0])\nseen = {{(0, 0)}}\nq = deque([(0, 0, 0)])\nwhile q:\n    r, c, d = q.popleft()\n    if d == {k}:\n        continue\n    for dr, dc in ((1, 0), (-1, 0), (0, 1), (0, -1)):\n        nr, nc = r + dr, c + dc\n        if 0 <= nr < rows and 0 <= nc < cols and grid[nr][nc] == 0 and (nr, nc) not in seen:\n            seen.add((nr, nc))\n            q.append((nr, nc, d + 1))\nreturn len(seen)",
             f"def cells_within_{k}_steps(grid):\n    R, C = len(grid), len(grid[0])\n    frontier = {{(0, 0)}}\n    seen = set(frontier)\n    for _ in range({k}):\n        nxt = set()\n        for r, c in frontier:\n            for dr, dc in ((1, 0), (-1, 0), (0, 1), (0, -1)):\n                p = (r + dr, c + dc)\n                if 0 <= p[0] < R and 0 <= p[1] < C and grid[p[0]][p[1]] == 0 and p not in seen:\n                    nxt.add(p)\n        seen |= nxt\n        frontier = nxt\n    return len(seen)\n", "BFS", "int", GRID, kind="grid01")


def rot_after(t):
    return Q(f"Fresh Oranges Left After {t} Minute{'s' if t > 1 else ''}", f"fresh_after_{t}_minutes", f"0 empty, 1 fresh, 2 rotten. Each minute, fresh oranges next to a rotten one rot. Return how many fresh oranges remain after {t} minute{'s' if t > 1 else ''}.",
             f"from collections import deque\nrows, cols = len(grid), len(grid[0])\ng = [row[:] for row in grid]\nq = deque((r, c) for r in range(rows) for c in range(cols) if g[r][c] == 2)\nfor _ in range({t}):\n    for _ in range(len(q)):\n        r, c = q.popleft()\n        for dr, dc in ((1, 0), (-1, 0), (0, 1), (0, -1)):\n            nr, nc = r + dr, c + dc\n            if 0 <= nr < rows and 0 <= nc < cols and g[nr][nc] == 1:\n                g[nr][nc] = 2\n                q.append((nr, nc))\nreturn sum(row.count(1) for row in g)",
             f"def fresh_after_{t}_minutes(grid):\n    g = [row[:] for row in grid]\n    for _ in range({t}):\n        rot = [(r, c) for r in range(len(g)) for c in range(len(g[0])) if g[r][c] == 1 and any(0 <= r + a < len(g) and 0 <= c + b < len(g[0]) and g[r + a][c + b] == 2 for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)))]\n        for r, c in rot:\n            g[r][c] = 2\n    return sum(row.count(1) for row in g)\n", "BFS", "int", GRID, kind="oranges")


MED = [knight(n) for n in range(4, 13)] + [ops_to_reach(m) for m in range(2, 9)] + [reachable_k(k) for k in range(1, 9)] + [rot_after(t) for t in range(1, 6)] + [
    Q("Shortest Path in a Binary Matrix", "shortest_path_binary_matrix", "0 = open, 1 = blocked. Return the length (cells) of the shortest 8-directional path from top-left to bottom-right through open cells, or -1.", "from collections import deque\nn, m = len(grid), len(grid[0])\nif grid[0][0] or grid[-1][-1]:\n    return -1\nq = deque([(0, 0, 1)])\nseen = {(0, 0)}\nwhile q:\n    r, c, d = q.popleft()\n    if (r, c) == (n - 1, m - 1):\n        return d\n    for dr in (-1, 0, 1):\n        for dc in (-1, 0, 1):\n            nr, nc = r + dr, c + dc\n            if 0 <= nr < n and 0 <= nc < m and not grid[nr][nc] and (nr, nc) not in seen:\n                seen.add((nr, nc))\n                q.append((nr, nc, d + 1))\nreturn -1",
      "def shortest_path_binary_matrix(grid):\n    n, m = len(grid), len(grid[0])\n    if grid[0][0] or grid[-1][-1]:\n        return -1\n    INF = 10**9\n    d = [[INF] * m for _ in range(n)]\n    d[0][0] = 1\n    for _ in range(n * m):\n        for r in range(n):\n            for c in range(m):\n                if grid[r][c] or d[r][c] == INF:\n                    continue\n                for dr in (-1, 0, 1):\n                    for dc in (-1, 0, 1):\n                        a, b = r + dr, c + dc\n                        if 0 <= a < n and 0 <= b < m and not grid[a][b]:\n                            d[a][b] = min(d[a][b], d[r][c] + 1)\n    return d[-1][-1] if d[-1][-1] < INF else -1\n", "BFS", "int", GRID, kind="grid01any"),
    Q("Distance to the Nearest Zero", "update_matrix", "For each cell of the binary matrix (at least one 0), return the distance to the nearest 0 (up/down/left/right steps). Multi-source BFS from all zeros.", "from collections import deque\nrows, cols = len(grid), len(grid[0])\ndist = [[-1] * cols for _ in range(rows)]\nq = deque()\nfor r in range(rows):\n    for c in range(cols):\n        if grid[r][c] == 0:\n            dist[r][c] = 0\n            q.append((r, c))\nwhile q:\n    r, c = q.popleft()\n    for dr, dc in ((1, 0), (-1, 0), (0, 1), (0, -1)):\n        nr, nc = r + dr, c + dc\n        if 0 <= nr < rows and 0 <= nc < cols and dist[nr][nc] == -1:\n            dist[nr][nc] = dist[r][c] + 1\n            q.append((nr, nc))\nreturn dist",
      "def update_matrix(grid):\n    zeros = [(r, c) for r in range(len(grid)) for c in range(len(grid[0])) if grid[r][c] == 0]\n    return [[min(abs(r - a) + abs(c - b) for a, b in zeros) for c in range(len(grid[0]))] for r in range(len(grid))]\n", "BFS", "List[List[int]]", GRID, kind="haszero"),
    Q("Open the Lock", "open_lock", "A 4-wheel lock starts at '0000'. One move turns one wheel one step up or down (9↔0 wraps). Avoid the `deadends`. Return the fewest moves to reach `target`, or -1.", "from collections import deque\ndead = set(deadends)\nif '0000' in dead:\n    return -1\nq = deque([('0000', 0)])\nseen = {'0000'}\nwhile q:\n    s, d = q.popleft()\n    if s == target:\n        return d\n    for i in range(4):\n        for step in (1, -1):\n            t = s[:i] + str((int(s[i]) + step) % 10) + s[i + 1:]\n            if t not in seen and t not in dead:\n                seen.add(t)\n                q.append((t, d + 1))\nreturn -1",
      "def open_lock(deadends, target):\n    dead = set(deadends)\n    if '0000' in dead:\n        return -1\n    if target in dead:\n        return -1\n    import itertools\n    from collections import deque\n    dist = {'0000': 0}\n    q = deque(['0000'])\n    while q:\n        s = q.popleft()\n        for i in range(4):\n            for st in (1, 9):\n                t = s[:i] + str((int(s[i]) + st) % 10) + s[i + 1:]\n                if t not in dist and t not in dead:\n                    dist[t] = dist[s] + 1\n                    q.append(t)\n    return dist.get(target, -1)\n", "BFS", "int", [("deadends", "List[str]"), ("target", "str")], kind="lock"),
    Q("Word Ladder Length", "ladder_length", "Transform `begin` into `end` changing one letter at a time; every intermediate word must be in `words`. Return the number of words in the shortest sequence (including both ends), or 0.", "from collections import deque\nwordset = set(words)\nif end not in wordset:\n    return 0\nq = deque([(begin, 1)])\nseen = {begin}\nwhile q:\n    w, d = q.popleft()\n    if w == end:\n        return d\n    for i in range(len(w)):\n        for ch in 'abcdefghijklmnopqrstuvwxyz':\n            t = w[:i] + ch + w[i + 1:]\n            if t in wordset and t not in seen:\n                seen.add(t)\n                q.append((t, d + 1))\nreturn 0",
      "def ladder_length(begin, end, words):\n    if end not in words:\n        return 0\n    nodes = list(set(words) | {begin})\n    adj = lambda a, b: sum(x != y for x, y in zip(a, b)) == 1\n    dist = {begin: 1}\n    frontier = [begin]\n    while frontier:\n        nxt = []\n        for a in frontier:\n            for b in nodes:\n                if b not in dist and adj(a, b):\n                    dist[b] = dist[a] + 1\n                    nxt.append(b)\n        frontier = nxt\n    return dist.get(end, 0)\n", "BFS", "int", [("begin", "str"), ("end", "str"), ("words", "List[str]")], kind="ladder"),
    Q("Perfect Squares (BFS)", "num_squares", "Return the least number of perfect squares that sum to n (n ≥ 1), using BFS over remainders.", "from collections import deque\nsquares = [i * i for i in range(1, int(n ** 0.5) + 1)]\nq = deque([(n, 0)])\nseen = {n}\nwhile q:\n    x, d = q.popleft()\n    for s in squares:\n        if s > x:\n            break\n        if s == x:\n            return d + 1\n        if x - s not in seen:\n            seen.add(x - s)\n            q.append((x - s, d + 1))\nreturn -1",
      "def num_squares(n):\n    dp = [0] + [10**9] * n\n    for v in range(1, n + 1):\n        j = 1\n        while j * j <= v:\n            dp[v] = min(dp[v], dp[v - j * j] + 1)\n            j += 1\n    return dp[n]\n", "BFS", "int", N, kind="n1big"),
    Q("Jump Game III", "can_reach_zero", "From index `start` you can jump to i + nums[i] or i − nums[i]. Return True if you can reach any index holding 0.", "from collections import deque\nq, seen = deque([start]), {start}\nwhile q:\n    i = q.popleft()\n    if nums[i] == 0:\n        return True\n    for j in (i + nums[i], i - nums[i]):\n        if 0 <= j < len(nums) and j not in seen:\n            seen.add(j)\n            q.append(j)\nreturn False",
      "def can_reach_zero(nums, start):\n    seen, stack = set(), [start]\n    while stack:\n        i = stack.pop()\n        if 0 <= i < len(nums) and i not in seen:\n            seen.add(i)\n            stack += [i + nums[i], i - nums[i]]\n    return any(nums[i] == 0 for i in seen)\n", "BFS", "bool", [("nums", "List[int]"), ("start", "int")], kind="jump3"),
    Q("Dota2 Senate", "predict_party_victory", "Senators 'R' and 'D' vote in order; each can ban the next opposing senator. Banned senators skip; the rest go again next round. Return 'Radiant' or 'Dire' for the winning party.", "from collections import deque\nn = len(s)\nr = deque(i for i, c in enumerate(s) if c == 'R')\nd = deque(i for i, c in enumerate(s) if c == 'D')\nwhile r and d:\n    a, b = r.popleft(), d.popleft()\n    if a < b:\n        r.append(a + n)\n    else:\n        d.append(b + n)\nreturn 'Radiant' if r else 'Dire'",
      "def predict_party_victory(s):\n    q = list(s)\n    while len(set(q)) > 1:\n        nxt, ban = [], {'R': 0, 'D': 0}\n        for c in q:\n            if ban[c]:\n                ban[c] -= 1\n            else:\n                ban['D' if c == 'R' else 'R'] += 1\n                nxt.append(c)\n        # pending bans carry over to the start of the next round\n        q2 = []\n        for c in nxt:\n            if ban[c]:\n                ban[c] -= 1\n            else:\n                q2.append(c)\n        q = q2 if q2 else nxt\n    return 'Radiant' if q[0] == 'R' else 'Dire'\n", "Simulation", "str", [("s", "str")], kind="senate"),
    Q("Reveal Cards in Increasing Order", "deck_revealed_increasing", "Order the distinct card values so that repeatedly revealing the top card and moving the next card to the bottom reveals them in increasing order.", "from collections import deque\nidx = deque(range(len(nums)))\nout = [0] * len(nums)\nfor card in sorted(nums):\n    out[idx.popleft()] = card\n    if idx:\n        idx.append(idx.popleft())\nreturn out",
      "def deck_revealed_increasing(nums):\n    from itertools import permutations\n    from collections import deque\n    for p in permutations(sorted(nums)):\n        q, seen = deque(p), []\n        while q:\n            seen.append(q.popleft())\n            if q:\n                q.append(q.popleft())\n        if seen == sorted(nums):\n            return list(p)\n", "Simulation", kind="distinct_small"),
    Q("Shortest Path Around Walls", "shortest_path_walls", "0 = open, 1 = wall. Return the fewest 4-directional steps from the top-left to the bottom-right cell, or -1.", "from collections import deque\nrows, cols = len(grid), len(grid[0])\nif grid[0][0] or grid[-1][-1]:\n    return -1\nq, seen = deque([(0, 0, 0)]), {(0, 0)}\nwhile q:\n    r, c, d = q.popleft()\n    if (r, c) == (rows - 1, cols - 1):\n        return d\n    for dr, dc in ((1, 0), (-1, 0), (0, 1), (0, -1)):\n        nr, nc = r + dr, c + dc\n        if 0 <= nr < rows and 0 <= nc < cols and not grid[nr][nc] and (nr, nc) not in seen:\n            seen.add((nr, nc))\n            q.append((nr, nc, d + 1))\nreturn -1",
      "def shortest_path_walls(grid):\n    R, C = len(grid), len(grid[0])\n    if grid[0][0] or grid[-1][-1]:\n        return -1\n    INF = 10**9\n    d = [[INF] * C for _ in range(R)]\n    d[0][0] = 0\n    for _ in range(R * C):\n        for r in range(R):\n            for c in range(C):\n                if not grid[r][c]:\n                    for a, b in ((r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1)):\n                        if 0 <= a < R and 0 <= b < C and not grid[a][b]:\n                            d[a][b] = min(d[a][b], d[r][c] + 1)\n    return d[-1][-1] if d[-1][-1] < INF else -1\n", "BFS", "int", GRID, kind="grid01any"),
    Q("Can Visit All Rooms", "can_visit_all_rooms", "Room 0 is unlocked; rooms[i] lists the keys found in room i. Return True if every room can be visited.", "from collections import deque\nseen, q = {0}, deque([0])\nwhile q:\n    for k in rooms[q.popleft()]:\n        if k not in seen:\n            seen.add(k)\n            q.append(k)\nreturn len(seen) == len(rooms)",
      "def can_visit_all_rooms(rooms):\n    seen, changed = {0}, True\n    while changed:\n        changed = False\n        for r in list(seen):\n            for k in rooms[r]:\n                if k not in seen:\n                    seen.add(k)\n                    changed = True\n    return len(seen) == len(rooms)\n", "BFS", "bool", [("rooms", "List[List[int]]")], kind="rooms"),
]


def obstacles(k):
    return Q(f"Shortest Path With {k} Obstacle Removal{'s' if k != 1 else ''}", f"shortest_path_remove_{k}", f"0 = empty, 1 = obstacle. You may remove up to {k} obstacle{'s' if k != 1 else ''}. Return the fewest 4-directional steps from top-left to bottom-right, or -1. BFS over (cell, removals left).",
             f"from collections import deque\nrows, cols = len(grid), len(grid[0])\nstart = {k} - grid[0][0]\nif start < 0:\n    return -1\nq = deque([(0, 0, start, 0)])\nbest = {{(0, 0): start}}\nwhile q:\n    r, c, left, d = q.popleft()\n    if (r, c) == (rows - 1, cols - 1):\n        return d\n    for dr, dc in ((1, 0), (-1, 0), (0, 1), (0, -1)):\n        nr, nc = r + dr, c + dc\n        if 0 <= nr < rows and 0 <= nc < cols:\n            nl = left - grid[nr][nc]\n            if nl >= 0 and best.get((nr, nc), -1) < nl:\n                best[(nr, nc)] = nl\n                q.append((nr, nc, nl, d + 1))\nreturn -1",
             f"def shortest_path_remove_{k}(grid):\n    from collections import deque\n    R, C = len(grid), len(grid[0])\n    s0 = {k} - grid[0][0]\n    if s0 < 0:\n        return -1\n    dist = {{(0, 0, s0): 0}}\n    q = deque([(0, 0, s0)])\n    while q:\n        r, c, l = q.popleft()\n        for a, b in ((r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1)):\n            if 0 <= a < R and 0 <= b < C and l - grid[a][b] >= 0 and (a, b, l - grid[a][b]) not in dist:\n                dist[(a, b, l - grid[a][b])] = dist[(r, c, l)] + 1\n                q.append((a, b, l - grid[a][b]))\n    ds = [v for (r, c, l), v in dist.items() if (r, c) == (R - 1, C - 1)]\n    return min(ds) if ds else -1\n", "BFS", "int", GRID, kind="grid01any")


def deque_max(k):
    return Q(f"Window Maxima With a Deque (Size {k})", f"deque_window_max_{k}", f"Return the maximum of every window of {k} consecutive elements using a deque of candidate indices.", f"from collections import deque\ndq, out = deque(), []\nfor i, x in enumerate(nums):\n    while dq and nums[dq[-1]] <= x:\n        dq.pop()\n    dq.append(i)\n    if dq[0] <= i - {k}:\n        dq.popleft()\n    if i >= {k} - 1:\n        out.append(nums[dq[0]])\nreturn out", f"[max(nums[i:i + {k}]) for i in range(len(nums) - {k} + 1)]", "Monotonic deque")


def jump6(k):
    return Q(f"Jump Game VI With Maximum Jump {k}", f"max_result_jump_{k}", f"Start at index 0 and reach the last index; from i you may jump to i + 1 … i + {k}. Your score is the sum of the values you land on (including both ends). Return the maximum score, using a monotonic deque.",
             f"from collections import deque\nscore = [0] * len(nums)\nscore[0] = nums[0]\ndq = deque([0])\nfor i in range(1, len(nums)):\n    while dq[0] < i - {k}:\n        dq.popleft()\n    score[i] = nums[i] + score[dq[0]]\n    while dq and score[dq[-1]] <= score[i]:\n        dq.pop()\n    dq.append(i)\nreturn score[-1]",
             f"def max_result_jump_{k}(nums):\n    best = [None] * len(nums)\n    best[0] = nums[0]\n    for i in range(1, len(nums)):\n        best[i] = nums[i] + max(best[j] for j in range(max(0, i - {k}), i))\n    return best[-1]\n", "Monotonic deque", "int", kind="nonempty")


def home(a, b):
    return Q(f"Minimum Jumps Home (Forward {a}, Back {b})", f"minimum_jumps_{a}_{b}", f"A bug starts at 0 and wants to reach x. It can jump {a} forward or {b} backward, but never two backward jumps in a row, never to a negative position, and never onto a forbidden position. Return the fewest jumps, or -1 (positions are capped at 2000).",
             f"from collections import deque\nbad = set(forbidden)\nlimit = 2000\nq = deque([(0, False, 0)])\nseen = {{(0, False)}}\nwhile q:\n    p, back, d = q.popleft()\n    if p == x:\n        return d\n    nxt = [(p + {a}, False)]\n    if not back:\n        nxt.append((p - {b}, True))\n    for np_, nb in nxt:\n        if 0 <= np_ <= limit and np_ not in bad and (np_, nb) not in seen:\n            seen.add((np_, nb))\n            q.append((np_, nb, d + 1))\nreturn -1",
             f"def minimum_jumps_{a}_{b}(forbidden, x):\n    bad = set(forbidden)\n    INF = 10**9\n    dist = {{(0, False): 0}}\n    frontier = [(0, False)]\n    d = 0\n    while frontier:\n        d += 1\n        nxt = []\n        for p, back in frontier:\n            cands = [(p + {a}, False)] + ([(p - {b}, True)] if not back else [])\n            for q, nb in cands:\n                if 0 <= q <= 2000 and q not in bad and (q, nb) not in dist:\n                    dist[(q, nb)] = d\n                    nxt.append((q, nb))\n        frontier = nxt\n    ds = [v for (p, _), v in dist.items() if p == x]\n    return min(ds) if ds else -1\n", "BFS", "int", [("forbidden", "List[int]"), ("x", "int")], kind="home")


HARD = [obstacles(k) for k in range(0, 7)] + [deque_max(k) for k in range(2, 8)] + [jump6(k) for k in range(1, 7)] + [home(a, b) for a, b in [(3, 15), (16, 9), (8, 6), (5, 2)]] + [
    Q("Minimum Cost Path With 0-1 BFS", "min_cost_arrows", "Each cell holds a direction 1 right, 2 left, 3 down, 4 up. Moving along a cell's arrow is free; moving another way costs 1. Return the minimum cost from top-left to bottom-right (0-1 BFS with a deque).", "from collections import deque\nrows, cols = len(grid), len(grid[0])\ndirs = {1: (0, 1), 2: (0, -1), 3: (1, 0), 4: (-1, 0)}\ndist = [[float('inf')] * cols for _ in range(rows)]\ndist[0][0] = 0\ndq = deque([(0, 0)])\nwhile dq:\n    r, c = dq.popleft()\n    for k, (dr, dc) in dirs.items():\n        nr, nc = r + dr, c + dc\n        if 0 <= nr < rows and 0 <= nc < cols:\n            w = 0 if grid[r][c] == k else 1\n            if dist[r][c] + w < dist[nr][nc]:\n                dist[nr][nc] = dist[r][c] + w\n                if w:\n                    dq.append((nr, nc))\n                else:\n                    dq.appendleft((nr, nc))\nreturn dist[-1][-1]",
      "def min_cost_arrows(grid):\n    R, C = len(grid), len(grid[0])\n    INF = 10**9\n    d = [[INF] * C for _ in range(R)]\n    d[0][0] = 0\n    dirs = {1: (0, 1), 2: (0, -1), 3: (1, 0), 4: (-1, 0)}\n    for _ in range(R * C * 4):\n        for r in range(R):\n            for c in range(C):\n                for k, (a, b) in dirs.items():\n                    if 0 <= r + a < R and 0 <= c + b < C:\n                        d[r + a][c + b] = min(d[r + a][c + b], d[r][c] + (grid[r][c] != k))\n    return d[-1][-1]\n", "BFS", "int", GRID, kind="arrows"),
    Q("Snakes and Ladders", "snakes_and_ladders", "Board cells 1..n² are numbered boustrophedon from the bottom-left; board[r][c] = -1 or a destination. From cell s you roll 1–6; landing on a snake/ladder moves you to its destination. Return the fewest rolls to reach n², or -1.", "from collections import deque\nn = len(board)\ndef cell(k):\n    r, c = divmod(k - 1, n)\n    if r % 2:\n        c = n - 1 - c\n    return board[n - 1 - r][c]\nq, seen = deque([(1, 0)]), {1}\nwhile q:\n    s, d = q.popleft()\n    if s == n * n:\n        return d\n    for t in range(s + 1, min(s + 6, n * n) + 1):\n        dest = cell(t) if cell(t) != -1 else t\n        if dest not in seen:\n            seen.add(dest)\n            q.append((dest, d + 1))\nreturn -1",
      "def snakes_and_ladders(board):\n    n = len(board)\n    def cell(k):\n        r, c = divmod(k - 1, n)\n        if r % 2:\n            c = n - 1 - c\n        return board[n - 1 - r][c]\n    INF = 10**9\n    d = [INF] * (n * n + 1)\n    d[1] = 0\n    for _ in range(n * n):\n        for s in range(1, n * n + 1):\n            if d[s] < INF:\n                for t in range(s + 1, min(s + 6, n * n) + 1):\n                    dest = cell(t) if cell(t) != -1 else t\n                    d[dest] = min(d[dest], d[s] + 1)\n    return d[n * n] if d[n * n] < INF else -1\n", "BFS", "int", [("board", "List[List[int]]")], kind="snakes"),
    Q("Bus Routes", "num_buses_to_destination", "routes[i] lists the stops bus i loops through. Return the fewest buses needed to travel from `source` to `target`, or -1 (0 if source == target).", "from collections import deque, defaultdict\nif source == target:\n    return 0\nby_stop = defaultdict(list)\nfor i, r in enumerate(routes):\n    for s in r:\n        by_stop[s].append(i)\nq, seen_bus, seen_stop = deque([(source, 0)]), set(), {source}\nwhile q:\n    stop, d = q.popleft()\n    for b in by_stop[stop]:\n        if b in seen_bus:\n            continue\n        seen_bus.add(b)\n        for s in routes[b]:\n            if s == target:\n                return d + 1\n            if s not in seen_stop:\n                seen_stop.add(s)\n                q.append((s, d + 1))\nreturn -1",
      "def num_buses_to_destination(routes, source, target):\n    if source == target:\n        return 0\n    n = len(routes)\n    INF = 10**9\n    d = [1 if source in r else INF for r in routes]\n    for _ in range(n):\n        for i in range(n):\n            for j in range(n):\n                if set(routes[i]) & set(routes[j]):\n                    d[j] = min(d[j], d[i] + 1)\n    best = min([d[i] for i in range(n) if target in routes[i]] or [INF])\n    return best if best < INF else -1\n", "BFS", "int", [("routes", "List[List[int]]"), ("source", "int"), ("target", "int")], kind="bus"),
]


def equation(k):
    return Q(f"Max Value of Equation With Distance At Most {k}", f"max_value_equation_{k}", f"points[i] = [x, y] sorted by distinct x. Return the maximum of y_i + y_j + |x_i − x_j| over pairs i < j with |x_i − x_j| ≤ {k}. A pair is guaranteed to exist.",
             f"from collections import deque\ndq = deque()  # (y - x, x), decreasing y - x\nbest = float('-inf')\nfor x, y in points:\n    while dq and x - dq[0][1] > {k}:\n        dq.popleft()\n    if dq:\n        best = max(best, dq[0][0] + y + x)\n    while dq and dq[-1][0] <= y - x:\n        dq.pop()\n    dq.append((y - x, x))\nreturn best",
             f"def max_value_equation_{k}(points):\n    return max(a[1] + b[1] + abs(a[0] - b[0]) for i, a in enumerate(points) for b in points[i + 1:] if abs(a[0] - b[0]) <= {k})\n", "Monotonic deque", "int", [("points", "List[List[int]]")], kind="points", k=k)


def k_flips(k):
    return Q(f"Minimum Number of {k}-Consecutive Bit Flips", f"min_k_bit_flips_{k}", f"`nums` is binary. One flip inverts {k} consecutive bits. Return the minimum flips to make every bit 1, or -1. Track active flips with a queue.",
             f"from collections import deque\nflips = deque()\ncount = 0\nfor i, b in enumerate(nums):\n    while flips and flips[0] <= i - {k}:\n        flips.popleft()\n    if (b + len(flips)) % 2 == 0:\n        if i + {k} > len(nums):\n            return -1\n        flips.append(i)\n        count += 1\nreturn count",
             f"def min_k_bit_flips_{k}(nums):\n    a, count = list(nums), 0\n    for i in range(len(a)):\n        if a[i] == 0:\n            if i + {k} > len(a):\n                return -1\n            for j in range(i, i + {k}):\n                a[j] ^= 1\n            count += 1\n    return count\n", "Simulation", "int", lo=0, hi=1, kind="binary")


ADV = [equation(k) for k in range(1, 7)] + [k_flips(k) for k in range(1, 7)] + [
    Q("Sliding Puzzle", "sliding_puzzle", "A 2×3 board holds tiles 1–5 and an empty 0. A move swaps 0 with an adjacent tile. Return the fewest moves to reach [[1, 2, 3], [4, 5, 0]], or -1.", "from collections import deque\nstart = ''.join(str(x) for row in board for x in row)\ngoal = '123450'\nnbrs = {0: (1, 3), 1: (0, 2, 4), 2: (1, 5), 3: (0, 4), 4: (1, 3, 5), 5: (2, 4)}\nq, seen = deque([(start, 0)]), {start}\nwhile q:\n    s, d = q.popleft()\n    if s == goal:\n        return d\n    z = s.index('0')\n    for j in nbrs[z]:\n        t = list(s)\n        t[z], t[j] = t[j], t[z]\n        t = ''.join(t)\n        if t not in seen:\n            seen.add(t)\n            q.append((t, d + 1))\nreturn -1",
      "def sliding_puzzle(board):\n    from itertools import permutations\n    nbrs = {0: (1, 3), 1: (0, 2, 4), 2: (1, 5), 3: (0, 4), 4: (1, 3, 5), 5: (2, 4)}\n    states = [''.join(p) for p in permutations('012345')]\n    dist = {'123450': 0}\n    frontier = ['123450']\n    while frontier:\n        nxt = []\n        for s in frontier:\n            z = s.index('0')\n            for j in nbrs[z]:\n                t = list(s)\n                t[z], t[j] = t[j], t[z]\n                t = ''.join(t)\n                if t not in dist:\n                    dist[t] = dist[s] + 1\n                    nxt.append(t)\n        frontier = nxt\n    return dist.get(''.join(str(x) for r in board for x in r), -1)\n", "BFS", "int", [("board", "List[List[int]]")], kind="puzzle"),
    Q("Shortest Path Visiting All Nodes", "shortest_path_length_all", "`graph` is an undirected connected graph as an adjacency list. Return the length of the shortest walk that visits every node (start and end anywhere; revisits allowed). BFS over (node, visited mask).", "from collections import deque\nn = len(graph)\nfull = (1 << n) - 1\nq = deque((i, 1 << i, 0) for i in range(n))\nseen = {(i, 1 << i) for i in range(n)}\nwhile q:\n    u, mask, d = q.popleft()\n    if mask == full:\n        return d\n    for v in graph[u]:\n        state = (v, mask | (1 << v))\n        if state not in seen:\n            seen.add(state)\n            q.append((v, state[1], d + 1))\nreturn 0",
      "def shortest_path_length_all(graph):\n    n = len(graph)\n    INF = 10**9\n    d = [[INF] * n for _ in range(n)]\n    for i in range(n):\n        d[i][i] = 0\n        for j in graph[i]:\n            d[i][j] = 1\n    for k in range(n):\n        for i in range(n):\n            for j in range(n):\n                d[i][j] = min(d[i][j], d[i][k] + d[k][j])\n    from itertools import permutations\n    return min(sum(d[p[i]][p[i + 1]] for i in range(n - 1)) for p in permutations(range(n))) if n > 1 else 0\n", "BFS", "int", [("graph", "List[List[int]]")], kind="allnodes"),
]


def _gen(r, big, v):
    k = v.get("kind")
    if k == "n":
        return (r.randint(0, 60 if big else 9),)
    if k == "n1":
        return (r.randint(1, 500 if big else 12),)
    if k == "n1big":
        return (r.randint(1, 2000 if big else 60),)
    if k == "even":
        return ([r.randint(-9, 9) for _ in range(2 * r.randint(0, 80 if big else 5))],)
    if k in ("qops", "sops"):
        word = "enqueue" if k == "qops" else "push"
        out, size = [], 0
        for _ in range(120 if big else r.randint(1, 10)):
            x = r.random()
            if size == 0 or x < 0.45:
                out.append([word, r.randint(-9, 9)]); size += 1
            elif x < 0.7:
                out.append(["dequeue" if k == "qops" else "pop"]); size -= 1
            elif x < 0.9:
                out.append(["front" if k == "qops" else "top"])
            else:
                out.append(["empty"])
        return (out,)
    if k == "circ":
        return ([r.choice([["enqueue", r.randint(1, 9)], ["dequeue"], ["front"], ["rear"], ["full"], ["empty"]]) for _ in range(120 if big else r.randint(1, 12))],)
    if k == "times":
        t = 0
        out = []
        for _ in range(200 if big else r.randint(0, 10)):
            t += r.randint(1, max(1, v["span"] // 2))
            out.append(t)
        return (out,)
    if k == "pos":
        return (arr(r, big, 1, 9, 0, 10, 200),)
    if k == "tickets":
        a = arr(r, big, 1, 6, 1, 8, 100)
        return (a, r.randrange(len(a)))
    if k == "lunch":
        n = r.randint(0, 100 if big else 8)
        return ([r.randint(0, 1) for _ in range(n)], [r.randint(0, 1) for _ in range(n)])
    if k == "knight":
        n = v["n"]
        return (r.randrange(n), r.randrange(n), r.randrange(n), r.randrange(n))
    if k in ("grid01", "grid01any"):
        R, C = (12, 12) if big else (r.randint(1, 5), r.randint(1, 5))
        g = [[1 if r.random() < 0.25 else 0 for _ in range(C)] for _ in range(R)]
        if k == "grid01":
            g[0][0] = 0
        return (g,)
    if k == "haszero":
        R, C = (12, 12) if big else (r.randint(1, 5), r.randint(1, 5))
        g = [[r.randint(0, 1) for _ in range(C)] for _ in range(R)]
        g[r.randrange(R)][r.randrange(C)] = 0
        return (g,)
    if k == "oranges":
        R, C = (10, 10) if big else (r.randint(1, 5), r.randint(1, 5))
        return ([[r.choice([0, 1, 1, 2]) for _ in range(C)] for _ in range(R)],)
    if k == "lock":
        dead = list({"".join(str(r.randint(0, 9)) for _ in range(4)) for _ in range(r.randint(0, 8))})
        return (dead, "".join(str(r.randint(0, 3)) for _ in range(4)))
    if k == "ladder":
        words = list({"".join(r.choice("abc") for _ in range(3)) for _ in range(r.randint(1, 12))})
        return ("aaa", r.choice(words), words)
    if k == "jump3":
        a = arr(r, big, 0, 4, 1, 10, 200)
        return (a, r.randrange(len(a)))
    if k == "senate":
        return ("".join(r.choice("RD") for _ in range(r.randint(1, 60 if big else 8))),)
    if k == "distinct_small":
        return (r.sample(range(1, 30), r.randint(0, 6)),)
    if k == "rooms":
        n = r.randint(1, 30 if big else 6)
        return ([r.sample(range(n), r.randint(0, min(2, n))) for _ in range(n)],)
    if k == "nonempty":
        return (arr(r, big, -9, 9, 1, 10, 300),)
    if k == "home":
        return (r.sample(range(1, 40), r.randint(0, 6)), r.randint(0, 40))
    if k == "arrows":
        R, C = (r.randint(1, 4), r.randint(1, 4))
        return ([[r.randint(1, 4) for _ in range(C)] for _ in range(R)],)
    if k == "snakes":
        n = r.randint(2, 5)
        b = [[-1] * n for _ in range(n)]
        for _ in range(r.randint(0, n)):
            b[r.randrange(n)][r.randrange(n)] = r.randint(1, n * n)
        b[n - 1][0] = -1
        return (b,)
    if k == "bus":
        routes = [r.sample(range(0, 12), r.randint(1, 4)) for _ in range(r.randint(1, 5))]
        return (routes, r.randint(0, 11), r.randint(0, 11))
    if k == "points":
        xs = sorted(r.sample(range(-20, 20), r.randint(2, 40 if big else 8)))
        pts = [[x, r.randint(-10, 10)] for x in xs]
        # make sure some pair is within distance k
        pts[1][0] = pts[0][0] + min(v["k"], max(1, pts[1][0] - pts[0][0]))
        pts.sort()
        return (pts,)
    if k == "binary":
        return (arr(r, big, 0, 1, 0, 12, 300),)
    if k == "puzzle":
        p = r.sample(range(6), 6)
        return ([p[:3], p[3:]],)
    if k == "allnodes":
        n = r.randint(1, 6)
        edges = set()
        for i in range(1, n):
            edges.add((r.randrange(i), i))
        for _ in range(r.randint(0, n)):
            a, b = r.sample(range(n), 2) if n > 1 else (0, 0)
            if a != b:
                edges.add((min(a, b), max(a, b)))
        g = [[] for _ in range(n)]
        for a, b in edges:
            g[a].append(b)
            g[b].append(a)
        return ([sorted(x) for x in g],)
    return (arr(r, big, -9, 9, 0, 12, 300),)


def _cases(v):
    k = v.get("kind")
    if k == "n":
        return [(0,), (1,), (5,), (7,)]
    if k == "n1":
        return [(1,), (5,), (7,), (40,)]
    if k == "n1big":
        return [(1,), (12,), (13,), (100,)]
    if k == "even":
        return [([],), ([1, 2],), ([11, 12, 13, 14, 15, 16],)]
    if k in ("qops", "sops", "circ", "pos", "times", "lunch", "tickets", "knight", "grid01", "grid01any", "haszero", "oranges", "lock", "ladder", "jump3", "senate", "distinct_small", "rooms", "home", "arrows", "snakes", "bus", "points", "binary", "puzzle", "allnodes", "nonempty"):
        fixed = {
            "qops": [([["enqueue", 1], ["enqueue", 2], ["front"], ["dequeue"], ["front"], ["empty"]],), ([["empty"]],)],
            "sops": [([["push", 1], ["push", 2], ["top"], ["pop"], ["empty"]],), ([["empty"]],)],
            "circ": [([["enqueue", 1], ["enqueue", 2], ["enqueue", 3], ["enqueue", 4], ["rear"], ["full"], ["dequeue"], ["enqueue", 4], ["rear"]],), ([["front"], ["dequeue"], ["empty"]],)],
            "pos": [([5, 3, 1],), ([1],), ([4, 4, 4],), ([],)],
            "times": [([1, 100, 3001, 3002],), ([],), ([1, 2, 3],)],
            "lunch": [([1, 1, 0, 0], [0, 1, 0, 1]), ([1, 1, 1, 0, 0, 1], [1, 0, 0, 0, 1, 1]), ([], [])],
            "tickets": [([2, 3, 2], 2), ([5, 1, 1, 1], 0), ([1], 0)],
            "knight": [(0, 0, v.get("n", 4) - 1, v.get("n", 4) - 1), (0, 0, 0, 0), (0, 0, 1, 2)],
            "grid01": [([[0, 0, 1], [1, 0, 0], [0, 0, 0]],), ([[0]],), ([[0, 1], [1, 0]],)],
            "grid01any": [([[0, 1], [1, 0]],), ([[0, 0, 0], [1, 1, 0], [1, 1, 0]],), ([[1, 0, 0], [1, 1, 0], [1, 1, 0]],), ([[0]],)],
            "haszero": [([[0, 0, 0], [0, 1, 0], [0, 0, 0]],), ([[0, 0, 0], [0, 1, 0], [1, 1, 1]],), ([[0]],)],
            "oranges": [([[2, 1, 1], [1, 1, 0], [0, 1, 1]],), ([[0, 2]],), ([[1]],)],
            "lock": [(["0201", "0101", "0102", "1212", "2002"], "0202"), (["8888"], "0009"), (["0000"], "8888"), ([], "0000")],
            "ladder": [("hit", "cog", ["hot", "dot", "dog", "lot", "log", "cog"]), ("hit", "cog", ["hot", "dot", "dog", "lot", "log"]), ("a", "c", ["a", "b", "c"])],
            "jump3": [([4, 2, 3, 0, 3, 1, 2], 5), ([4, 2, 3, 0, 3, 1, 2], 0), ([3, 0, 2, 1, 2], 2)],
            "senate": [("RD",), ("RDD",), ("R",), ("DDRRR",)],
            "distinct_small": [([17, 13, 11, 2, 3, 5, 7],)] if False else [([1, 1000],), ([2, 3, 5],), ([],)],
            "rooms": [([[1], [2], [3], []],), ([[1, 3], [3, 0, 1], [2], [0]],), ([[]],)],
            "home": [([14, 4, 18, 1, 15], 9), ([8, 3, 16, 6, 12, 20], 11), ([], 0)],
            "arrows": [([[1, 1, 1, 1], [2, 2, 2, 2], [1, 1, 1, 1], [2, 2, 2, 2]],), ([[1, 1, 3], [3, 2, 2], [1, 1, 4]],), ([[4]],)],
            "snakes": [([[-1, -1, -1, -1, -1, -1], [-1, -1, -1, -1, -1, -1], [-1, -1, -1, -1, -1, -1], [-1, 35, -1, -1, 13, -1], [-1, -1, -1, -1, -1, -1], [-1, 15, -1, -1, -1, -1]],), ([[-1, -1], [-1, 3]],)],
            "bus": [([[1, 2, 7], [3, 6, 7]], 1, 6), ([[7, 12], [4, 5, 15], [6], [15, 19], [9, 12, 13]], 15, 12), ([[1]], 1, 1)],
            "points": [([[1, 3], [2, 0], [5, 10], [6, -10]],), ([[0, 0], [3, 0], [9, 2]],)] if v.get("k", 1) >= 3 else [([[1, 3], [2, 0], [5, 10], [6, -10]],), ([[0, 0], [1, 5]],)],
            "binary": [([0, 1, 0],), ([1, 1, 0],), ([0, 0, 0, 1, 0, 1, 1, 0],), ([],)],
            "puzzle": [([[1, 2, 3], [4, 0, 5]],), ([[1, 2, 3], [5, 4, 0]],), ([[4, 1, 2], [5, 0, 3]],)],
            "allnodes": [([[1, 2, 3], [0], [0], [0]],), ([[1], [0, 2, 4], [1, 3, 4], [2], [1, 2]],), ([[]],)],
            "nonempty": [([1, -1, -2, 4, -7, 3],), ([10, -5, -2, 4, 0, 3],), ([5],)],
        }
        return fixed[k]
    return [([],), ([1, 2, 3, 4, 5],), ([7],), ([3, 3, 1],)]


COMMON = dict(topic=T, hint="A queue processes things in arrival order — perfect for simulations and for BFS, where it guarantees the shortest number of steps.",
              approach="Use collections.deque: append to the back, popleft from the front (BFS explores level by level). The brute force simulates naively or relaxes distances repeatedly.", time="O(n) / O(V + E)", space="O(n)",
              gen=_gen, cases=_cases, companies=SVC, viz="bars")

FAMILIES = [
    Fam("q-basic", diff="Basic", variants=BASIC, **COMMON, sub="Simulation", params=[("nums", "List[int]")], ret="List[int]"),
    Fam("q-easy", diff="Easy", variants=EASY, **COMMON, sub="Simulation", params=[("nums", "List[int]")], ret="List[int]"),
    Fam("q-medium", diff="Medium", variants=MED, **{**COMMON, "companies": PROD + SVC[:2]}, sub="BFS", params=[("nums", "List[int]")], ret="int"),
    Fam("q-hard", diff="Hard", variants=HARD, **{**COMMON, "companies": PROD}, sub="BFS", params=[("nums", "List[int]")], ret="int"),
    Fam("q-adv", diff="Advanced", variants=ADV, **{**COMMON, "companies": PROD}, sub="Monotonic deque", params=[("nums", "List[int]")], ret="int"),
]
