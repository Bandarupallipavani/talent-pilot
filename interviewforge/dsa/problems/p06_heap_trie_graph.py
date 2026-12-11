from _lib import P, ints, sorted_ints, word, graph_edges

SVC = ["Infosys", "TCS", "Wipro", "Accenture", "Cognizant"]
PROD = ["Amazon", "Microsoft", "Google", "Flipkart", "Adobe"]


def _trie_ops(r, n):
    words = [word(r, r.randint(1, 5), "abc") for _ in range(6)]
    ops = []
    for _ in range(n):
        x = r.random()
        w = r.choice(words)
        if x < 0.45:
            ops.append(["insert", w])
        elif x < 0.75:
            ops.append(["search", w])
        else:
            ops.append(["starts_with", w[: r.randint(1, len(w))]])
    return ops


def _graph(r, big, weighted=False, directed_note=False):
    n = r.randint(1, 60 if big else 7)
    m = r.randint(0, min(n * (n - 1) // 2, 150 if big else 9))
    return n, graph_edges(r, n, m, weighted=weighted)


PROBLEMS = [
    # ================================================================== Heap
    P(title="Kth Largest Element in an Array", topic="Heap", sub="Size-k min-heap", diff="Medium", companies=PROD + SVC,
      fn="find_kth_largest", params=[("nums", "List[int]"), ("k", "int")], ret="int",
      statement="Return the k-th largest element in `nums` (k-th in sorted order, not k-th distinct).",
      constraints=["1 <= k <= len(nums) <= 10^5"],
      solution='''
import heapq

def find_kth_largest(nums, k):
    heap = []
    for x in nums:
        heapq.heappush(heap, x)
        if len(heap) > k:
            heapq.heappop(heap)
    return heap[0]
''', brute="def find_kth_largest(nums, k):\n    return sorted(nums, reverse=True)[k - 1]",
      hint="Keep only the k largest values seen so far in a min-heap.",
      approach="Push each value into a min-heap and pop whenever it holds more than k items. The heap's minimum is then the k-th largest.", time="O(n log k)", space="O(k)",
      cases=[([3, 2, 1, 5, 6, 4], 2), ([3, 2, 3, 1, 2, 4, 5, 5, 6], 4), ([1], 1), ([-1, -1], 2), ([7, 7, 7, 7], 3)],
      gen=lambda r, big: (lambda xs: (xs, r.randint(1, len(xs))))(ints(r, 800 if big else r.randint(1, 12), -50, 50))),

    P(title="Top K Frequent Elements", topic="Heap", sub="Counting + heap", diff="Medium", companies=PROD,
      fn="top_k_frequent", params=[("nums", "List[int]"), ("k", "int")], ret="List[int]",
      statement="Return the `k` most frequent values, ordered by frequency (highest first); break ties by the smaller value first.",
      constraints=["1 <= k <= number of distinct values"],
      solution='''
import heapq
from collections import Counter

def top_k_frequent(nums, k):
    counts = Counter(nums)
    return heapq.nsmallest(k, counts, key=lambda x: (-counts[x], x))
''', brute='''
def top_k_frequent(nums, k):
    c = {}
    for x in nums:
        c[x] = c.get(x, 0) + 1
    return sorted(c, key=lambda x: (-c[x], x))[:k]
''', hint="Count first; then you need the k best (count, value) pairs — a heap of size k is enough.",
      approach="Count with a hash map, then select the k keys with the largest count (ties → smaller value) using a heap. Bucket sort by frequency is an O(n) alternative.", time="O(n log k)", space="O(n)",
      cases=[([1, 1, 1, 2, 2, 3], 2), ([1], 1), ([4, 4, 5, 5, 6], 2), ([-1, -1, 2, 2, 2], 1), ([3, 0, 1, 0], 3)],
      gen=lambda r, big: (lambda xs: (xs, r.randint(1, len(set(xs)))))(ints(r, 600 if big else r.randint(1, 14), -5, 5))),

    P(title="Merge K Sorted Lists", topic="Heap", sub="K-way merge", diff="Hard", companies=PROD,
      fn="merge_k_sorted", params=[("lists", "List[List[int]]")], ret="List[int]",
      statement="Merge `k` sorted lists of integers into one sorted list. Aim for O(N log k).",
      constraints=["0 <= k <= 10^4", "total elements N <= 10^5"],
      solution='''
import heapq

def merge_k_sorted(lists):
    heap = [(lst[0], i, 0) for i, lst in enumerate(lists) if lst]
    heapq.heapify(heap)
    out = []
    while heap:
        val, i, j = heapq.heappop(heap)
        out.append(val)
        if j + 1 < len(lists[i]):
            heapq.heappush(heap, (lists[i][j + 1], i, j + 1))
    return out
''', brute="def merge_k_sorted(lists):\n    return sorted(x for l in lists for x in l)",
      hint="The next smallest element is always the head of one of the k lists.",
      approach="Keep one (value, list index, position) entry per list in a min-heap. Pop the smallest, then push that list's next element.", time="O(N log k)", space="O(k)",
      cases=[([[1, 4, 5], [1, 3, 4], [2, 6]],), ([],), ([[]],), ([[5]],), ([[-2, -1], [], [-3, 10]],)],
      gen=lambda r, big: ([sorted_ints(r, r.randint(0, 80 if big else 4), -30, 30) for _ in range(r.randint(0, 12 if big else 4))],)),

    P(title="Running Median", topic="Heap", sub="Two heaps", diff="Advanced", companies=PROD + ["Goldman Sachs"],
      fn="running_median", params=[("nums", "List[int]")], ret="List[float]", compare="float",
      statement="Numbers arrive one at a time. After each arrival, record the median of all numbers so far. Return the list of medians.",
      constraints=["1 <= len(nums) <= 10^5"],
      solution='''
import heapq

def running_median(nums):
    low, high = [], []   # low: max-heap (negated), high: min-heap
    out = []
    for x in nums:
        heapq.heappush(low, -x)
        heapq.heappush(high, -heapq.heappop(low))   # move low's max across
        if len(high) > len(low):
            heapq.heappush(low, -heapq.heappop(high))
        if len(low) > len(high):
            out.append(float(-low[0]))
        else:
            out.append((-low[0] + high[0]) / 2)
    return out
''', brute='''
def running_median(nums):
    out = []
    for i in range(1, len(nums) + 1):
        s = sorted(nums[:i])
        out.append(float(s[i // 2]) if i % 2 else (s[i // 2 - 1] + s[i // 2]) / 2)
    return out
''', hint="Keep the smaller half in a max-heap and the larger half in a min-heap, balanced in size.",
      approach="Every number passes through the max-heap of the lower half into the min-heap of the upper half; rebalance so the lower half has the same size or one more. The median comes from the heap tops.", time="O(n log n)", space="O(n)",
      cases=[([5, 15, 1, 3],), ([2],), ([1, 2],), ([4, 4, 4],), ([-1, -5, 10, 0, 7],)],
      gen=lambda r, big: (ints(r, 400 if big else r.randint(1, 10), -50, 50),)),

    # ================================================================== Trie
    P(title="Implement a Trie", topic="Trie", sub="Prefix tree", diff="Medium", companies=PROD,
      fn="trie_ops", params=[("ops", "List[List[str]]")], ret="List[bool]",
      statement="Implement a prefix tree. Process `ops`: `[\"insert\", w]` adds word w; `[\"search\", w]` returns whether w was inserted; `[\"starts_with\", p]` returns whether any inserted word starts with p. Return the results of every search/starts_with in order.",
      constraints=["1 <= len(ops) <= 3 * 10^4", "lower-case words"],
      solution='''
def trie_ops(ops):
    root = {}
    out = []
    for op, w in ops:
        node = root
        if op == "insert":
            for ch in w:
                node = node.setdefault(ch, {})
            node["$"] = True
            continue
        found = True
        for ch in w:
            if ch not in node:
                found = False
                break
            node = node[ch]
        out.append(found and ("$" in node if op == "search" else True))
    return out
''', brute='''
def trie_ops(ops):
    words, out = set(), []
    for op, w in ops:
        if op == "insert":
            words.add(w)
        elif op == "search":
            out.append(w in words)
        else:
            out.append(any(x.startswith(w) for x in words))
    return out
''', hint="Each node maps a character to a child node; mark nodes where a word ends.",
      approach="Nested dictionaries as nodes. Insert walks/creates the path and marks the end; search needs the end mark, starts_with only needs the path to exist.", time="O(len(word)) per operation", space="O(total characters)",
      cases=[([["insert", "apple"], ["search", "apple"], ["search", "app"], ["starts_with", "app"], ["insert", "app"], ["search", "app"]],), ([["search", "a"]],), ([["insert", "a"], ["starts_with", "a"], ["search", "a"]],), ([["insert", "ab"], ["starts_with", "b"]],), ([["insert", "abc"], ["insert", "ab"], ["search", "abc"], ["starts_with", "abcd"]],)],
      gen=lambda r, big: (_trie_ops(r, 200 if big else r.randint(1, 10)),)),

    P(title="Longest Word Built One Letter at a Time", topic="Trie", sub="Trie + DFS", diff="Hard", companies=PROD,
      fn="longest_word", params=[("words", "List[str]")], ret="str",
      statement="Return the longest word in `words` that can be built one character at a time by other words in `words` (every prefix of it must also be in the list). If there are several, return the lexicographically smallest; if none, return an empty string.",
      constraints=["1 <= len(words) <= 1000", "1 <= len(words[i]) <= 30"],
      solution='''
def longest_word(words):
    root = {}
    for w in words:
        node = root
        for ch in w:
            node = node.setdefault(ch, {})
        node["$"] = w
    best = ""
    stack = [root]
    while stack:
        node = stack.pop()
        for ch, child in node.items():
            if ch != "$" and "$" in child:       # only extend through complete words
                w = child["$"]
                if len(w) > len(best) or (len(w) == len(best) and w < best):
                    best = w
                stack.append(child)
    return best
''', brute='''
def longest_word(words):
    s = set(words)
    best = ""
    for w in words:
        if all(w[:i] in s for i in range(1, len(w))):
            if len(w) > len(best) or (len(w) == len(best) and w < best):
                best = w
    return best
''', hint="Insert every word into a trie, then only walk down through nodes that end a word.",
      approach="Build a trie marking word ends. DFS from the root following only children that are complete words; the deepest such word (ties → smallest) is the answer.", time="O(total characters)", space="O(total characters)",
      cases=[(["w", "wo", "wor", "worl", "world"],), (["a", "banana", "app", "appl", "ap", "apply", "apple"],), (["b"],), (["abc"],), (["a", "b", "ab", "ba"],)],
      gen=lambda r, big: ([word(r, r.randint(1, 4), "ab") for _ in range(r.randint(1, 120 if big else 12))],)),

    # ================================================================== Graphs
    P(title="BFS Traversal Order", topic="Graphs", sub="BFS", diff="Easy", companies=SVC + PROD,
      fn="bfs_order", params=[("n", "int"), ("edges", "List[List[int]]"), ("start", "int")], ret="List[int]",
      statement="An undirected graph has nodes 0..n−1 and the given edges. Return the order in which breadth-first search from `start` visits nodes, exploring neighbours in increasing order.",
      constraints=["1 <= n <= 1000", "0 <= start < n"],
      solution='''
from collections import deque

def bfs_order(n, edges, start):
    graph = [[] for _ in range(n)]
    for u, v in edges:
        graph[u].append(v)
        graph[v].append(u)
    visited = {start}
    queue = deque([start])
    order = []
    while queue:
        node = queue.popleft()
        order.append(node)
        for nb in sorted(graph[node]):
            if nb not in visited:
                visited.add(nb)
                queue.append(nb)
    return order
''', hint="Mark a node visited when you enqueue it, not when you dequeue it.",
      approach="Build an adjacency list, then BFS with a queue, visiting sorted neighbours and marking them on enqueue so no node is added twice.", time="O(V + E log E) with sorting", space="O(V + E)",
      cases=[(5, [[0, 1], [0, 2], [1, 3], [2, 4]], 0), (1, [], 0), (4, [[0, 1], [2, 3]], 2), (4, [[0, 1], [1, 2], [2, 3], [3, 0]], 1), (3, [[0, 1], [0, 2], [1, 2]], 2)],
      gen=lambda r, big: (lambda n, e: (n, e, r.randrange(n)))(*_graph(r, big))),

    P(title="Number of Connected Components", topic="Graphs", sub="Union-find", diff="Medium", companies=PROD,
      fn="count_components", params=[("n", "int"), ("edges", "List[List[int]]")], ret="int",
      statement="Return the number of connected components in an undirected graph with nodes 0..n−1 and the given edges.",
      constraints=["1 <= n <= 2000"],
      solution='''
def count_components(n, edges):
    parent = list(range(n))
    rank = [0] * n

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]   # path halving
            x = parent[x]
        return x

    components = n
    for u, v in edges:
        ru, rv = find(u), find(v)
        if ru != rv:
            if rank[ru] < rank[rv]:
                ru, rv = rv, ru
            parent[rv] = ru
            if rank[ru] == rank[rv]:
                rank[ru] += 1
            components -= 1
    return components
''', brute='''
def count_components(n, edges):
    g = [[] for _ in range(n)]
    for u, v in edges:
        g[u].append(v); g[v].append(u)
    seen, c = set(), 0
    for s in range(n):
        if s not in seen:
            c += 1
            stack = [s]; seen.add(s)
            while stack:
                u = stack.pop()
                for v in g[u]:
                    if v not in seen:
                        seen.add(v); stack.append(v)
    return c
''', hint="Start with n components; every edge joining two different components reduces the count by one.",
      approach="Union-find with path compression and union by rank. Each successful union merges two components.", time="O((V + E) α(V))", space="O(V)",
      cases=[(5, [[0, 1], [1, 2], [3, 4]]), (5, [[0, 1], [1, 2], [2, 3], [3, 4]]), (1, []), (3, []), (4, [[0, 1], [1, 0], [2, 3]])],
      gen=lambda r, big: _graph(r, big)),

    P(title="Dijkstra Shortest Paths", topic="Graphs", sub="Shortest path", diff="Hard", companies=PROD + ["Goldman Sachs"],
      fn="shortest_paths", params=[("n", "int"), ("edges", "List[List[int]]"), ("src", "int")], ret="List[int]",
      statement="A **directed** graph has nodes 0..n−1 and edges `[u, v, w]` with non-negative weight w. Return the shortest distance from `src` to every node, using -1 for unreachable nodes.",
      constraints=["1 <= n <= 10^4", "0 <= w <= 10^4"],
      solution='''
import heapq

def shortest_paths(n, edges, src):
    graph = [[] for _ in range(n)]
    for u, v, w in edges:
        graph[u].append((v, w))
    dist = [float("inf")] * n
    dist[src] = 0
    heap = [(0, src)]
    while heap:
        d, u = heapq.heappop(heap)
        if d > dist[u]:
            continue          # stale entry
        for v, w in graph[u]:
            if d + w < dist[v]:
                dist[v] = d + w
                heapq.heappush(heap, (dist[v], v))
    return [d if d != float("inf") else -1 for d in dist]
''', brute='''
def shortest_paths(n, edges, src):
    dist = [float("inf")] * n
    dist[src] = 0
    for _ in range(n):
        for u, v, w in edges:
            if dist[u] + w < dist[v]:
                dist[v] = dist[u] + w
    return [d if d != float("inf") else -1 for d in dist]
''', hint="Always expand the unsettled node with the smallest known distance — a min-heap gives it to you.",
      approach="Dijkstra with a binary heap and lazy deletion: pop (dist, node); skip it if outdated; relax its outgoing edges and push improved distances.", time="O((V + E) log V)", space="O(V + E)",
      cases=[(4, [[0, 1, 1], [0, 2, 4], [1, 2, 2], [2, 3, 1]], 0), (3, [[0, 1, 5]], 1), (1, [], 0), (3, [[0, 1, 0], [1, 2, 0]], 0), (5, [[0, 1, 2], [1, 2, 3], [0, 2, 10], [3, 4, 1]], 0)],
      gen=lambda r, big: (lambda n: (n, [[r.randrange(n), r.randrange(n), r.randint(0, 9)] for _ in range(r.randint(0, 200 if big else 10))], r.randrange(n)))(r.randint(1, 60 if big else 7))),

    P(title="Course Schedule (Cycle Detection)", topic="Graphs", sub="Topological sort", diff="Hard", companies=PROD,
      fn="can_finish", params=[("num_courses", "int"), ("prerequisites", "List[List[int]]")], ret="bool",
      statement="There are `num_courses` courses 0..n−1. A pair `[a, b]` means you must take b before a. Return True if it's possible to finish all courses (i.e. the prerequisite graph has no cycle).",
      constraints=["1 <= num_courses <= 2000"],
      solution='''
from collections import deque

def can_finish(num_courses, prerequisites):
    graph = [[] for _ in range(num_courses)]
    indegree = [0] * num_courses
    for a, b in prerequisites:
        graph[b].append(a)
        indegree[a] += 1
    queue = deque(i for i in range(num_courses) if indegree[i] == 0)
    taken = 0
    while queue:
        course = queue.popleft()
        taken += 1
        for nxt in graph[course]:
            indegree[nxt] -= 1
            if indegree[nxt] == 0:
                queue.append(nxt)
    return taken == num_courses
''', brute='''
def can_finish(num_courses, prerequisites):
    g = [[] for _ in range(num_courses)]
    for a, b in prerequisites:
        g[b].append(a)
    state = [0] * num_courses
    def cyc(u):
        state[u] = 1
        for v in g[u]:
            if state[v] == 1 or (state[v] == 0 and cyc(v)):
                return True
        state[u] = 2
        return False
    return not any(state[u] == 0 and cyc(u) for u in range(num_courses))
''', hint="Repeatedly take courses with no remaining prerequisites (Kahn's algorithm).",
      approach="Count incoming edges; start with courses at in-degree 0; taking a course lowers its dependants' in-degree. If every course gets taken there's no cycle.", time="O(V + E)", space="O(V + E)",
      cases=[(2, [[1, 0]]), (2, [[1, 0], [0, 1]]), (1, []), (3, [[0, 1], [0, 2], [1, 2]]), (3, [[0, 0]])],
      gen=lambda r, big: (lambda n: (n, [[r.randrange(n), r.randrange(n)] for _ in range(r.randint(0, 80 if big else 6))]))(r.randint(1, 40 if big else 6))),

    P(title="Minimum Spanning Tree Weight", topic="Graphs", sub="Kruskal's MST", diff="Hard", companies=PROD,
      fn="mst_weight", params=[("n", "int"), ("edges", "List[List[int]]")], ret="int",
      statement="An undirected weighted graph has nodes 0..n−1 and edges `[u, v, w]`. Return the total weight of a minimum spanning tree, or -1 if the graph is not connected.",
      constraints=["1 <= n <= 1000", "1 <= w <= 10^5"],
      solution='''
def mst_weight(n, edges):
    parent = list(range(n))

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    total = used = 0
    for u, v, w in sorted(edges, key=lambda e: e[2]):
        ru, rv = find(u), find(v)
        if ru != rv:
            parent[ru] = rv
            total += w
            used += 1
    return total if used == n - 1 else -1
''', brute='''
import heapq
def mst_weight(n, edges):
    g = [[] for _ in range(n)]
    for u, v, w in edges:
        g[u].append((w, v)); g[v].append((w, u))
    seen, total, heap = set(), 0, [(0, 0)]
    while heap:
        w, u = heapq.heappop(heap)
        if u in seen:
            continue
        seen.add(u); total += w
        for e in g[u]:
            heapq.heappush(heap, e)
    return total if len(seen) == n else -1
''', hint="Take edges from lightest to heaviest, skipping any that would form a cycle.",
      approach="Kruskal's algorithm: sort edges by weight and add each edge that connects two different union-find components. A spanning tree needs exactly n − 1 edges.", time="O(E log E)", space="O(V)",
      cases=[(4, [[0, 1, 1], [1, 2, 2], [2, 3, 1], [0, 3, 5], [0, 2, 3]]), (1, []), (3, [[0, 1, 4]]), (2, [[0, 1, 7], [0, 1, 3]]), (3, [[0, 1, 1], [1, 2, 1], [0, 2, 1]])],
      gen=lambda r, big: (lambda n: (n, graph_edges(r, n, r.randint(n - 1, n * 2), weighted=True, connected=r.random() < 0.8)))(r.randint(1, 60 if big else 7))),
]
