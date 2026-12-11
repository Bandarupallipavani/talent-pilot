"""Authoring helpers for DSA problems.

A problem is declared with P(...). Tests are produced by the builder:
  * `cases`  — hand-picked inputs (tuples of arguments). The first `visible` of them are shown to the user;
               always include edge cases: empty input, a single element, duplicates, negatives.
  * `gen`    — gen(rng, big) -> tuple of arguments; random hidden tests, `big=True` for one max-size test.
Expected outputs are computed by running `brute` (an independent, obviously-correct oracle) when given,
otherwise the reference `solution`. With a brute oracle the builder also cross-checks the solution on
extra random inputs.
"""
import random

TOPICS = [
    "Arrays", "Strings", "Hashing", "Two pointers", "Sliding window", "Searching", "Sorting", "Linked List",
    "Stack", "Queue", "Recursion", "Backtracking", "Trees", "BST", "Heap", "Trie", "Graphs",
    "Dynamic Programming", "Greedy", "Bit manipulation", "Math", "Intervals", "Segment tree / Fenwick",
]
DIFFICULTIES = ["Basic", "Easy", "Medium", "Hard", "Advanced"]
VIZ_BY_TOPIC = {
    "Arrays": "bars", "Strings": "bars", "Hashing": "bars", "Two pointers": "pointers", "Sliding window": "window",
    "Searching": "pointers", "Sorting": "bars", "Linked List": "linkedlist", "Stack": "bars", "Queue": "bars",
    "Recursion": "recursion", "Backtracking": "recursion", "Trees": "tree", "BST": "tree", "Heap": "bars",
    "Trie": "vars", "Graphs": "graph", "Dynamic Programming": "dp", "Greedy": "bars", "Bit manipulation": "vars",
    "Math": "vars", "Intervals": "bars", "Segment tree / Fenwick": "bars",
}


def P(*, title, topic, sub, diff, fn, params, ret, statement, solution, hint, approach, time, space,
      cases, gen=None, brute=None, constraints=(), companies=(), compare="exact", visible=3, n_tests=8, viz=None):
    assert topic in TOPICS, topic
    assert diff in DIFFICULTIES, diff
    return dict(
        title=title, topic=topic, subtopic=sub, difficulty=diff, fn=fn, params=list(params), ret=ret,
        statement=statement.strip(), solution=solution.strip("\n") + "\n", brute=(brute.strip("\n") + "\n") if brute else None,
        hint=hint, approach=approach.strip(), complexity={"time": time, "space": space}, cases=list(cases), gen=gen,
        constraints=list(constraints), companies=list(companies), compare=compare, visible=visible, n_tests=n_tests,
        viz=viz or VIZ_BY_TOPIC[topic],
    )


# ------------------------------------------------------------------ random input helpers
def ints(rng: random.Random, n, lo=-50, hi=50):
    return [rng.randint(lo, hi) for _ in range(n)]


def sorted_ints(rng, n, lo=-50, hi=50, unique=False):
    if unique:
        return sorted(rng.sample(range(lo, hi + 1), min(n, hi - lo + 1)))
    return sorted(ints(rng, n, lo, hi))


def word(rng, n, alphabet="abcde"):
    return "".join(rng.choice(alphabet) for _ in range(n))


def size(rng, big, small=(1, 12), large=1000):
    return large if big else rng.randint(*small)


def tree_list(rng, n, lo=1, hi=99, unique=True):
    """Random binary tree as a level-order list (None for gaps)."""
    if n == 0:
        return []
    if unique and hi - lo + 1 < n:
        hi = lo + 3 * n
    vals = rng.sample(range(lo, hi + 1), n) if unique else [rng.randint(lo, hi) for _ in range(n)]
    out = [vals[0]]
    slots, i = 1, 1  # open child slots of placed nodes
    while i < n:
        if rng.random() < 0.8 or slots == 1:
            out.append(vals[i])
            i += 1
            slots += 1
        else:
            out.append(None)
        slots -= 1
        if slots == 0:
            break
    while out and out[-1] is None:
        out.pop()
    return out


def bst_list(rng, n, lo=1, hi=99):
    """Random BST (insertion order random) as a level-order list."""
    if hi - lo + 1 < n:
        hi = lo + 3 * n
    vals = rng.sample(range(lo, hi + 1), n)
    root = None

    class N:
        __slots__ = ("v", "l", "r")

        def __init__(self, v):
            self.v, self.l, self.r = v, None, None

    def ins(node, v):
        if node is None:
            return N(v)
        if v < node.v:
            node.l = ins(node.l, v)
        else:
            node.r = ins(node.r, v)
        return node

    for v in vals:
        root = ins(root, v)
    out, q, qi = [], [root], 0
    while qi < len(q):
        x = q[qi]
        qi += 1
        if x is None:
            out.append(None)
            continue
        out.append(x.v)
        q += [x.l, x.r]
    while out and out[-1] is None:
        out.pop()
    return out


def graph_edges(rng, n, m, weighted=False, connected=False, wlo=1, whi=20):
    edges, seen = [], set()
    if connected:
        for v in range(1, n):
            u = rng.randrange(v)
            seen.add((u, v))
            edges.append([u, v] + ([rng.randint(wlo, whi)] if weighted else []))
    tries = 0
    while len(edges) < m and tries < m * 20:
        tries += 1
        u, v = rng.randrange(n), rng.randrange(n)
        if u == v or (min(u, v), max(u, v)) in seen:
            continue
        seen.add((min(u, v), max(u, v)))
        edges.append([u, v] + ([rng.randint(wlo, whi)] if weighted else []))
    return edges

# Every topic must cover each of these subtopic areas (validate.py enforces it and REPORT.md lists the counts).
SUBTOPICS = {
    "Arrays": ["Traversal", "Prefix sums", "In-place", "Kadane", "Rotation", "Matrix", "Difference array", "Rearrangement", "Counting"],
    "Strings": ["Traversal", "Counting", "Palindromes", "Pattern matching", "Parsing", "Anagrams", "Substrings", "Transformation"],
    "Hashing": ["Frequency count", "Complement lookup", "Set lookups", "Prefix sums", "Canonical keys", "Grouping"],
    "Two pointers": ["Opposite ends", "Read/write pointers", "Fast and slow", "Merging", "Sort + two pointers", "Partitioning"],
    "Sliding window": ["Fixed window", "Variable window", "Counting window", "Monotonic deque", "At most K"],
    "Searching": ["Sequential scan", "Halving", "Lower bound", "Upper bound", "Modified binary search", "Binary search on answer", "Matrix search"],
    "Sorting": ["Adjacent swaps", "Shifting", "Selection", "Divide and conquer", "Partitioning", "Counting sort", "Custom comparator", "Merge sort counting"],
    "Linked List": ["Traversal", "Pointer reversal", "Fast and slow pointers", "Splicing", "Gap pointers", "Deletion", "Insertion", "Carry propagation"],
    "Stack": ["Matching brackets", "Expression evaluation", "Monotonic stack", "Simulation", "Next greater"],
    "Queue": ["Simulation", "BFS", "Monotonic deque", "Circular queue", "Amortised design"],
    "Recursion": ["Base case + recursive case", "Memoisation", "Divide into subproblems", "Peeling digits", "String recursion"],
    "Backtracking": ["Include / exclude", "Permutations", "Combinations", "Constraint pruning", "Grid DFS", "Partitioning"],
    "Trees": ["Traversals", "DFS", "BFS", "Views", "Paths", "Construction", "Height with side result"],
    "BST": ["Ordered descent", "Bounds propagation", "Inorder order", "Construction", "Range queries"],
    "Heap": ["Size-k heap", "Two heaps", "K-way merge", "Scheduling", "Counting + heap"],
    "Trie": ["Prefix tree", "Prefix counting", "Autocomplete", "Trie + DFS"],
    "Graphs": ["BFS", "DFS", "Shortest path", "MST", "Topological sort", "Union-find", "Grid graphs"],
    "Dynamic Programming": ["1-D recurrence", "Take / skip", "Knapsack", "2-D table", "String alignment", "LIS", "Interval DP", "Grid paths"],
    "Greedy": ["Sorting greedy", "Running minimum", "Reach tracking", "Interval scheduling", "Exchange argument"],
    "Bit manipulation": ["Bit counting", "Masks", "XOR tricks", "Subsets via bits", "Shifts"],
    "Math": ["Number theory", "Primes", "Modular arithmetic", "Combinatorics", "Digits", "Series"],
    "Intervals": ["Sort and sweep", "Sweep line", "Merging", "Insertion", "Overlap counting"],
    "Segment tree / Fenwick": ["Prefix sums", "Fenwick tree", "Segment tree", "Range updates", "Fenwick over ranks"],
}

# Hand-written problems name their technique more specifically; map each onto its canonical pattern so
# progress, weak-pattern detection and pattern guides group them correctly.
PATTERN_ALIASES = {
    ("Arrays", "Prefix products"): "Prefix sums",
    ("Strings", "Two-pointer swap"): "Transformation",
    ("Strings", "Two pointers"): "Palindromes",
    ("Strings", "Vertical scan"): "Traversal",
    ("Strings", "Run counting"): "Counting",
    ("Strings", "Expand around centre"): "Palindromes",
    ("Two pointers", "Greedy shrink"): "Opposite ends",
    ("Two pointers", "Left/right maxima"): "Opposite ends",
    ("Sliding window", "Shrinking window"): "Variable window",
    ("Searching", "Binary search on partition"): "Modified binary search",
    ("Sorting", "Three-way partition"): "Partitioning",
    ("Linked List", "Segment reversal"): "Pointer reversal",
    ("Queue", "Multi-source BFS"): "BFS",
    ("Backtracking", "Used flags"): "Permutations",
    ("Backtracking", "Unbounded choices"): "Combinations",
    ("Trees", "Mirror"): "DFS",
    ("Trees", "Post-order search"): "Paths",
    ("Trees", "Gain propagation"): "Height with side result",
    ("Heap", "Size-k min-heap"): "Size-k heap",
    ("Graphs", "Kruskal's MST"): "MST",
    ("Dynamic Programming", "Unbounded knapsack"): "Knapsack",
    ("Dynamic Programming", "Capacity table"): "Knapsack",
    ("Dynamic Programming", "Patience sorting"): "LIS",
    ("Bit manipulation", "Brian Kernighan"): "Bit counting",
    ("Bit manipulation", "Single set bit"): "Masks",
    ("Bit manipulation", "XOR cancellation"): "XOR tricks",
    ("Bit manipulation", "Bitwise trie / greedy prefixes"): "XOR tricks",
    ("Math", "Euclid's algorithm"): "Number theory",
    ("Math", "Trial division"): "Primes",
}


def canonical_pattern(topic, sub):
    return PATTERN_ALIASES.get((topic, sub), sub)
