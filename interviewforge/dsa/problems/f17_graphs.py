"""Graphs, part 1 (Basic, Easy, Medium): representation, BFS/DFS, grids, components, topological sort, cycles, union-find.

Every problem has an independent oracle (a different algorithm, e.g. union-find vs BFS, Floyd-Warshall closure vs DFS,
exhaustive colouring vs BFS 2-colouring) that the builder cross-checks the reference solution against.
"""
from _fam import Fam

T = "Graphs"
SVC = ["TCS", "Infosys", "Wipro", "Accenture", "Cognizant"]
PROD = ["Amazon", "Microsoft", "Google", "Flipkart", "Adobe"]
MIX = ["Amazon", "Microsoft", "Uber", "Walmart", "Samsung"]


def pp(s):
    out = []
    for part in s.split(";"):
        n, t = part.split(":", 1)
        out.append((n.strip(), t.strip()))
    return out


def X(title, diff, sub, fn, params, ret, st, sol, brute, hint, appr, time, space, cases, gen, cons=(), comp=None, **kw):
    return dict(title=title, diff=diff, sub=sub, fn=fn, params=pp(params), ret=ret, statement=st, solution=sol, brute=brute,
                hint=hint, approach=appr, time=time, space=space, cases=list(cases), gen=(lambda r, big, v, g=gen: g(r, big)),
                constraints=list(cons), companies=list(comp or PROD), **kw)


# ------------------------------------------------------------------ generators
def edges_u(r, n, m):
    """Up to m distinct undirected edges (u < v) on n nodes, random orientation in the output."""
    allp = [(a, b) for a in range(n) for b in range(a + 1, n)]
    r.shuffle(allp)
    return [[a, b] if r.random() < 0.5 else [b, a] for a, b in allp[:m]]


def edges_d(r, n, m, loops=False):
    allp = [(a, b) for a in range(n) for b in range(n) if loops or a != b]
    r.shuffle(allp)
    return [[a, b] for a, b in allp[:m]]


def ug(r, big, nmax=9, bign=60, dens=1.2):
    n = bign if big else r.randint(1, nmax)
    m = int(n * dens) if big else r.randint(0, n * (n - 1) // 2)
    return n, edges_u(r, n, m)


def dg(r, big, nmax=8, bign=60, dens=1.5):
    n = bign if big else r.randint(1, nmax)
    m = int(n * dens) if big else r.randint(0, n * (n - 1))
    return n, edges_d(r, n, m)


def tree(r, n):
    return [[r.randint(0, i - 1), i] for i in range(1, n)]


def bgrid(r, big, p=0.5, mx=6, large=30):
    rows = large if big else r.randint(1, mx)
    cols = large if big else r.randint(1, mx)
    return [[1 if r.random() < p else 0 for _ in range(cols)] for _ in range(rows)]


ALL = []
A = ALL.append

# ====================================================================== Basic
A(X("Node Degrees", "Basic", "Representation", "node_degrees", "n: int; edges: List[List[int]]", "List[int]",
    "An undirected graph has `n` nodes labelled 0 … n−1 and a list of distinct edges [u, v] (no self-loops). Return a list whose i-th entry is the degree of node i (the number of edges touching it).",
    '''
def node_degrees(n, edges):
    deg = [0] * n
    for u, v in edges:
        deg[u] += 1
        deg[v] += 1
    return deg
''', '''
def node_degrees(n, edges):
    mat = [[0] * n for _ in range(n)]
    for u, v in edges:
        mat[u][v] = mat[v][u] = 1
    return [sum(row) for row in mat]
''', "Every edge adds one to the degree of each of its two endpoints.",
    "1) Start every node at degree 0. 2) For each edge [u, v], increase both deg[u] and deg[v]. 3) The sum of all degrees is 2 × the number of edges (handshake lemma), a handy self-check.",
    "O(n + m)", "O(n)",
    [(4, [[0, 1], [1, 2], [1, 3]]), (1, []), (3, [[0, 1], [1, 2], [2, 0]]), (5, [[4, 0]])],
    lambda r, big: ug(r, big), ["1 ≤ n ≤ 1000", "no duplicate edges, no self-loops"], SVC + ["Amazon"]))

A(X("Find the Center of a Star Graph", "Basic", "Representation", "find_center", "edges: List[List[int]]", "int",
    "A star graph with n ≥ 3 nodes labelled 1 … n has one centre node connected to every other node, and no other edges. Given its n − 1 edges in any order, return the centre.",
    '''
def find_center(edges):
    a, b = edges[0]
    return a if a in edges[1] else b      # the centre is in every edge, so in the first two
''', '''
def find_center(edges):
    deg = {}
    for u, v in edges:
        deg[u] = deg.get(u, 0) + 1
        deg[v] = deg.get(v, 0) + 1
    return max(deg, key=deg.get)
''', "The centre appears in every edge, so it is the node shared by the first two edges.",
    "1) Every edge touches the centre. 2) So the centre is whichever endpoint of edges[0] also appears in edges[1]. 3) That is O(1); counting degrees (the centre has degree n − 1) is the general alternative.",
    "O(1)", "O(1)",
    [([[1, 2], [2, 3], [4, 2]],), ([[1, 2], [5, 1], [1, 3], [1, 4]],), ([[3, 1], [2, 3]],)],
    lambda r, big: _star(r, 400 if big else r.randint(3, 9)), ["3 ≤ n ≤ 10^5", "the input is a valid star"], SVC))


def _star(r, n):
    c = r.randint(1, n)
    es = [[c, x] if r.random() < 0.5 else [x, c] for x in range(1, n + 1) if x != c]
    r.shuffle(es)
    return (es,)


A(X("Find the Town Judge", "Basic", "Representation", "find_judge", "n: int; trust: List[List[int]]", "int",
    "In a town of `n` people labelled 1 … n, trust[i] = [a, b] means person a trusts person b. The town judge trusts nobody and is trusted by everybody else. Return the judge's label, or −1 if there is no judge.",
    '''
def find_judge(n, trust):
    score = [0] * (n + 1)               # in-degree minus out-degree
    for a, b in trust:
        score[a] -= 1
        score[b] += 1
    for p in range(1, n + 1):
        if score[p] == n - 1:
            return p
    return -1
''', '''
def find_judge(n, trust):
    s = set(map(tuple, trust))
    for p in range(1, n + 1):
        if all((p, q) not in s for q in range(1, n + 1)) and all((q, p) in s for q in range(1, n + 1) if q != p):
            return p
    return -1
''', "The judge has in-degree n − 1 and out-degree 0, so in-degree minus out-degree is exactly n − 1.",
    "1) Treat trust as directed edges. 2) For each person keep in-degree minus out-degree. 3) Only the judge can reach n − 1 (everyone else trusts them and they trust nobody). 4) Return that person or −1.",
    "O(n + m)", "O(n)",
    [(2, [[1, 2]]), (3, [[1, 3], [2, 3]]), (3, [[1, 3], [2, 3], [3, 1]]), (1, []), (4, [[1, 3], [1, 4], [2, 3], [2, 4], [4, 3]])],
    lambda r, big: _judge(r, big), ["1 ≤ n ≤ 1000", "pairs are distinct, a ≠ b"], SVC + ["Amazon"]))


def _judge(r, big):
    n = 60 if big else r.randint(1, 6)
    s = set()
    if n > 1 and r.random() < 0.6:
        j = r.randint(1, n)
        s |= {(q, j) for q in range(1, n + 1) if q != j and r.random() < 0.95}
    for _ in range(r.randint(0, n * 2)):
        a, b = r.randint(1, n), r.randint(1, n)
        if a != b:
            s.add((a, b))
    t = [list(x) for x in s]
    r.shuffle(t)
    return n, t


A(X("Build an Adjacency List", "Basic", "Representation", "adjacency_list", "n: int; edges: List[List[int]]", "List[List[int]]",
    "Convert an undirected graph with `n` nodes (0 … n−1) and distinct edges into an adjacency list: entry i is the sorted list of neighbours of node i.",
    '''
def adjacency_list(n, edges):
    adj = [[] for _ in range(n)]
    for u, v in edges:
        adj[u].append(v)
        adj[v].append(u)
    return [sorted(a) for a in adj]
''', '''
def adjacency_list(n, edges):
    mat = [[False] * n for _ in range(n)]
    for u, v in edges:
        mat[u][v] = mat[v][u] = True
    return [[j for j in range(n) if mat[i][j]] for i in range(n)]
''', "Each undirected edge is stored twice, once in each endpoint's list.",
    "1) Create n empty lists. 2) For [u, v] append v to u's list and u to v's list. 3) Sort each list. An adjacency list uses O(n + m) memory, versus O(n²) for a matrix, which is why it's the default for sparse graphs.",
    "O(n + m log m)", "O(n + m)",
    [(3, [[0, 1], [0, 2]]), (4, [[3, 0], [1, 2]]), (1, [])],
    lambda r, big: ug(r, big), ["1 ≤ n ≤ 1000"], SVC))

A(X("Is There an Edge?", "Basic", "Representation", "has_edge", "n: int; edges: List[List[int]]; u: int; v: int", "bool",
    "Given an undirected graph with `n` nodes and a list of edges, return True if nodes `u` and `v` are directly connected by an edge.",
    '''
def has_edge(n, edges, u, v):
    s = {(a, b) for a, b in edges} | {(b, a) for a, b in edges}
    return (u, v) in s
''', '''
def has_edge(n, edges, u, v):
    for a, b in edges:
        if (a == u and b == v) or (a == v and b == u):
            return True
    return False
''', "An undirected edge [a, b] connects u and v if it equals [u, v] or [v, u].",
    "1) Put both orientations of every edge into a set. 2) Look up (u, v) in O(1). For a single query a linear scan is just as good; the set pays off with many queries.",
    "O(m)", "O(m)",
    [(3, [[0, 1], [1, 2]], 2, 1), (3, [[0, 1], [1, 2]], 0, 2), (2, [], 0, 1)],
    lambda r, big: (lambda n, e: (n, e, r.randint(0, n - 1), r.randint(0, n - 1)))(*ug(r, big)), ["1 ≤ n ≤ 1000"], SVC))

A(X("Sink Nodes", "Basic", "Representation", "sink_nodes", "n: int; edges: List[List[int]]", "List[int]",
    "A directed graph has `n` nodes and edges [u, v] meaning u → v. Return, in increasing order, every node with no outgoing edges.",
    '''
def sink_nodes(n, edges):
    out = [0] * n
    for u, _ in edges:
        out[u] += 1
    return [i for i in range(n) if out[i] == 0]
''', '''
def sink_nodes(n, edges):
    return [i for i in range(n) if not any(u == i for u, _ in edges)]
''', "Count out-degrees; a sink has out-degree 0.",
    "1) For each edge u → v increase out[u]. 2) Collect nodes whose out-degree stayed 0, in order.",
    "O(n + m)", "O(n)",
    [(3, [[0, 1], [1, 2]]), (4, [[0, 1], [2, 1], [3, 2]]), (2, [[0, 1], [1, 0]])],
    lambda r, big: dg(r, big), ["1 ≤ n ≤ 1000", "no duplicate edges"], SVC))

A(X("Find All Source Nodes", "Basic", "Representation", "source_nodes", "n: int; edges: List[List[int]]", "List[int]",
    "In a directed graph with `n` nodes and edges u → v, return in increasing order the nodes with no incoming edges. (In a DAG these are exactly the nodes a topological order can start from.)",
    '''
def source_nodes(n, edges):
    has_in = [False] * n
    for _, v in edges:
        has_in[v] = True
    return [i for i in range(n) if not has_in[i]]
''', '''
def source_nodes(n, edges):
    return [i for i in range(n) if all(v != i for _, v in edges)]
''', "A source has in-degree 0.",
    "1) Mark every node that is the target of some edge. 2) The unmarked nodes are sources. In a DAG these are exactly where a topological order can start.",
    "O(n + m)", "O(n)",
    [(6, [[0, 1], [0, 2], [2, 5], [3, 4], [4, 2]]), (5, [[0, 1], [2, 1], [3, 1], [1, 4], [2, 4]]), (1, [])],
    lambda r, big: dg(r, big), ["1 ≤ n ≤ 1000"], SVC + ["Amazon"]))

A(X("Count Isolated Vertices", "Basic", "Representation", "count_isolated", "n: int; edges: List[List[int]]", "int",
    "Return how many of the `n` nodes of an undirected graph touch no edge at all.",
    '''
def count_isolated(n, edges):
    seen = set()
    for u, v in edges:
        seen.add(u)
        seen.add(v)
    return n - len(seen)
''', '''
def count_isolated(n, edges):
    return sum(1 for i in range(n) if all(i not in e for e in edges))
''', "Collect every node that appears in some edge; the rest are isolated.",
    "1) Add both endpoints of every edge to a set. 2) Isolated nodes = n − size of that set.",
    "O(n + m)", "O(n)",
    [(5, [[0, 1]]), (3, []), (3, [[0, 1], [1, 2]])],
    lambda r, big: ug(r, big, dens=0.4), ["1 ≤ n ≤ 1000"], SVC))

A(X("Node With Maximum Degree", "Basic", "Representation", "max_degree_node", "n: int; edges: List[List[int]]", "int",
    "Return the node with the largest degree in an undirected graph with `n` nodes; on a tie return the smallest label.",
    '''
def max_degree_node(n, edges):
    deg = [0] * n
    for u, v in edges:
        deg[u] += 1
        deg[v] += 1
    best = 0
    for i in range(1, n):
        if deg[i] > deg[best]:
            best = i
    return best
''', '''
def max_degree_node(n, edges):
    d = [sum(1 for e in edges if i in e) for i in range(n)]
    return d.index(max(d))
''', "Compute degrees, then pick the first index of the maximum.",
    "1) Count degrees. 2) Scan left to right keeping the best index, replacing it only on a strictly larger degree so ties keep the smaller label.",
    "O(n + m)", "O(n)",
    [(4, [[0, 1], [1, 2], [1, 3]]), (3, []), (4, [[0, 1], [2, 3]])],
    lambda r, big: ug(r, big), ["1 ≤ n ≤ 1000"], SVC))

A(X("Adjacency Matrix From an Edge List", "Basic", "Representation", "adjacency_matrix", "n: int; edges: List[List[int]]", "List[List[int]]",
    "Return the n × n adjacency matrix of an undirected graph: cell [i][j] is 1 if there is an edge between i and j, else 0.",
    '''
def adjacency_matrix(n, edges):
    m = [[0] * n for _ in range(n)]
    for u, v in edges:
        m[u][v] = 1
        m[v][u] = 1
    return m
''', '''
def adjacency_matrix(n, edges):
    s = {frozenset(e) for e in edges}
    return [[1 if frozenset((i, j)) in s and i != j else 0 for j in range(n)] for i in range(n)]
''', "Set both [u][v] and [v][u]; the matrix of an undirected graph is symmetric.",
    "1) Create an n × n grid of zeros. 2) For every edge set both symmetric cells to 1. A matrix gives O(1) edge lookups but costs O(n²) memory.",
    "O(n² + m)", "O(n²)",
    [(3, [[0, 1], [1, 2]]), (2, []), (1, [])],
    lambda r, big: ug(r, big, bign=40), ["1 ≤ n ≤ 200"], SVC))

# ====================================================================== Easy
A(X("Find if Path Exists in Graph", "Easy", "BFS / DFS", "valid_path", "n: int; edges: List[List[int]]; source: int; destination: int", "bool",
    "Given an undirected graph with `n` nodes and edges, return True if there is a path from `source` to `destination`.",
    '''
from collections import deque

def valid_path(n, edges, source, destination):
    adj = [[] for _ in range(n)]
    for u, v in edges:
        adj[u].append(v)
        adj[v].append(u)
    seen = {source}
    q = deque([source])
    while q:
        x = q.popleft()
        if x == destination:
            return True
        for y in adj[x]:
            if y not in seen:
                seen.add(y)
                q.append(y)
    return False
''', '''
def valid_path(n, edges, source, destination):
    parent = list(range(n))
    def find(x):
        while parent[x] != x:
            x = parent[x]
        return x
    for u, v in edges:
        parent[find(u)] = find(v)
    return find(source) == find(destination)
''', "Explore from the source with BFS or DFS and see whether you reach the destination.",
    "1) Build an adjacency list. 2) BFS from source, marking nodes as seen when they are queued so each is processed once. 3) Return True as soon as destination is dequeued. Union-find answers the same question if there are many queries.",
    "O(n + m)", "O(n + m)",
    [(3, [[0, 1], [1, 2], [2, 0]], 0, 2), (6, [[0, 1], [0, 2], [3, 5], [5, 4], [4, 3]], 0, 5), (1, [], 0, 0)],
    lambda r, big: (lambda n, e: (n, e, r.randint(0, n - 1), r.randint(0, n - 1)))(*ug(r, big, dens=0.8)),
    ["1 ≤ n ≤ 2·10^5"], PROD + ["Meta"]))

A(X("BFS Traversal Order", "Easy", "BFS / DFS", "bfs_order", "n: int; edges: List[List[int]]; start: int", "List[int]",
    "Return the order in which breadth-first search visits the nodes reachable from `start` in an undirected graph, visiting each node's neighbours in increasing label order.",
    '''
from collections import deque

def bfs_order(n, edges, start):
    adj = [[] for _ in range(n)]
    for u, v in edges:
        adj[u].append(v)
        adj[v].append(u)
    for a in adj:
        a.sort()
    order, seen, q = [], {start}, deque([start])
    while q:
        x = q.popleft()
        order.append(x)
        for y in adj[x]:
            if y not in seen:
                seen.add(y)
                q.append(y)
    return order
''', '''
def bfs_order(n, edges, start):
    nb = lambda x: sorted({v for u, v in edges if u == x} | {u for u, v in edges if v == x})
    order, seen, frontier = [start], {start}, [start]
    while frontier:
        nxt = []
        for x in frontier:
            for y in nb(x):
                if y not in seen:
                    seen.add(y)
                    nxt.append(y)
        order += nxt
        frontier = nxt
    return order
''', "Use a queue; mark nodes as visited when you enqueue them, not when you dequeue them.",
    "1) Sort each adjacency list so ties are broken by label. 2) Push start, mark it seen. 3) Pop the front, record it, push each unseen neighbour and mark it. 4) Nodes come out level by level, in order of distance from start.",
    "O(n + m log m)", "O(n + m)",
    [(5, [[0, 1], [0, 2], [1, 3], [2, 4]], 0), (4, [[0, 3], [3, 1], [1, 2]], 2), (3, [], 1)],
    lambda r, big: (lambda n, e: (n, e, r.randint(0, n - 1)))(*ug(r, big, bign=50)), ["1 ≤ n ≤ 1000"], SVC + PROD[:2]))

A(X("DFS Traversal Order", "Easy", "BFS / DFS", "dfs_order", "n: int; edges: List[List[int]]; start: int", "List[int]",
    "Return the preorder in which depth-first search visits the nodes reachable from `start` in an undirected graph, exploring each node's neighbours in increasing label order.",
    '''
def dfs_order(n, edges, start):
    adj = [[] for _ in range(n)]
    for u, v in edges:
        adj[u].append(v)
        adj[v].append(u)
    seen, order, stack = set(), [], [start]
    while stack:
        x = stack.pop()
        if x in seen:
            continue
        seen.add(x)
        order.append(x)
        for y in sorted(adj[x], reverse=True):   # reversed so the smallest is popped first
            if y not in seen:
                stack.append(y)
    return order
''', '''
import sys

def dfs_order(n, edges, start):
    sys.setrecursionlimit(10000)
    adj = [sorted({v for u, v in edges if u == i} | {u for u, v in edges if v == i}) for i in range(n)]
    order, seen = [], set()
    def go(x):
        seen.add(x)
        order.append(x)
        for y in adj[x]:
            if y not in seen:
                go(y)
    go(start)
    return order
''', "Recursion is the natural form; with an explicit stack, push neighbours in reverse order.",
    "1) Visit a node, record it, then recurse into each unvisited neighbour in increasing order. 2) Iteratively: pop a node, skip it if already seen, record it, push its neighbours in decreasing order so the smallest is explored next. 3) A node is marked when it is visited (popped), which keeps the preorder identical to the recursive version.",
    "O(n + m log m)", "O(n + m)",
    [(5, [[0, 1], [0, 2], [1, 3], [2, 4]], 0), (4, [[0, 1], [0, 2], [1, 2], [2, 3]], 0), (2, [], 0)],
    lambda r, big: (lambda n, e: (n, e, r.randint(0, n - 1)))(*ug(r, big, bign=50)), ["1 ≤ n ≤ 1000"], SVC + PROD[:2]))

A(X("Count Connected Components", "Easy", "Connected components", "count_components", "n: int; edges: List[List[int]]", "int",
    "Return the number of connected components in an undirected graph with `n` nodes and the given edges.",
    '''
def count_components(n, edges):
    adj = [[] for _ in range(n)]
    for u, v in edges:
        adj[u].append(v)
        adj[v].append(u)
    seen = [False] * n
    count = 0
    for s in range(n):
        if not seen[s]:
            count += 1
            seen[s] = True
            stack = [s]
            while stack:
                x = stack.pop()
                for y in adj[x]:
                    if not seen[y]:
                        seen[y] = True
                        stack.append(y)
    return count
''', '''
def count_components(n, edges):
    parent = list(range(n))
    def find(x):
        while parent[x] != x:
            x = parent[x]
        return x
    for u, v in edges:
        parent[find(u)] = find(v)
    return len({find(i) for i in range(n)})
''', "Start a traversal from every unvisited node; each start is a new component.",
    "1) Build an adjacency list. 2) For each node not yet seen, increment the count and flood its whole component with DFS/BFS. 3) Alternatively union the endpoints of every edge and count distinct roots.",
    "O(n + m)", "O(n + m)",
    [(5, [[0, 1], [1, 2], [3, 4]]), (5, [[0, 1], [1, 2], [2, 3], [3, 4]]), (3, [])],
    lambda r, big: ug(r, big, dens=0.7), ["1 ≤ n ≤ 2000"], PROD + ["LinkedIn"]))

A(X("Number of Islands", "Easy", "Grid graphs", "num_islands", "grid: List[List[int]]", "int",
    "`grid` is a map of 1s (land) and 0s (water). An island is a group of land cells connected horizontally or vertically. Return the number of islands.",
    '''
def num_islands(grid):
    R, C = len(grid), len(grid[0])
    seen = [[False] * C for _ in range(R)]
    count = 0
    for i in range(R):
        for j in range(C):
            if grid[i][j] == 1 and not seen[i][j]:
                count += 1
                seen[i][j] = True
                stack = [(i, j)]
                while stack:
                    x, y = stack.pop()
                    for a, b in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                        if 0 <= a < R and 0 <= b < C and grid[a][b] == 1 and not seen[a][b]:
                            seen[a][b] = True
                            stack.append((a, b))
    return count
''', '''
def num_islands(grid):
    R, C = len(grid), len(grid[0])
    parent = {(i, j): (i, j) for i in range(R) for j in range(C) if grid[i][j] == 1}
    def find(x):
        while parent[x] != x:
            x = parent[x]
        return x
    for (i, j) in list(parent):
        for a, b in ((i + 1, j), (i, j + 1)):
            if (a, b) in parent:
                parent[find((i, j))] = find((a, b))
    return len({find(p) for p in parent})
''', "Each time you find unvisited land, flood-fill its whole island and count one.",
    "1) Scan every cell. 2) On unvisited land, increment the count and flood the island with DFS/BFS over the four neighbours, marking cells as seen. 3) Use a separate visited grid (or copy) rather than overwriting the caller's grid.",
    "O(R·C)", "O(R·C)",
    [([[1, 1, 0, 0, 0], [1, 1, 0, 0, 0], [0, 0, 1, 0, 0], [0, 0, 0, 1, 1]],), ([[1, 1, 1], [0, 1, 0], [1, 1, 1]],), ([[0]],), ([[1, 0, 1, 0, 1]],)],
    lambda r, big: (bgrid(r, big),), ["1 ≤ rows, cols ≤ 300"], PROD + ["Uber", "Samsung"]))

A(X("Flood Fill", "Easy", "Grid graphs", "flood_fill", "image: List[List[int]]; sr: int; sc: int; color: int", "List[List[int]]",
    "Starting from pixel (sr, sc), recolour it and every pixel connected to it (4-directionally) through pixels of the same original colour with `color`. Return the new image (don't modify the input).",
    '''
def flood_fill(image, sr, sc, color):
    img = [row[:] for row in image]
    old = img[sr][sc]
    if old == color:
        return img
    R, C = len(img), len(img[0])
    stack = [(sr, sc)]
    img[sr][sc] = color
    while stack:
        x, y = stack.pop()
        for a, b in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if 0 <= a < R and 0 <= b < C and img[a][b] == old:
                img[a][b] = color
                stack.append((a, b))
    return img
''', '''
from collections import deque

def flood_fill(image, sr, sc, color):
    R, C = len(image), len(image[0])
    old = image[sr][sc]
    region, q = {(sr, sc)}, deque([(sr, sc)])
    while q:
        x, y = q.popleft()
        for a, b in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if 0 <= a < R and 0 <= b < C and image[a][b] == old and (a, b) not in region:
                region.add((a, b))
                q.append((a, b))
    return [[color if (i, j) in region else image[i][j] for j in range(C)] for i in range(R)]
''', "DFS from the start pixel through pixels of the original colour; watch out when the new colour equals the old one.",
    "1) Copy the image. 2) Remember the original colour; if it already equals the new colour, return the copy (otherwise the fill never terminates). 3) DFS/BFS from (sr, sc), recolouring each same-coloured neighbour as you push it.",
    "O(R·C)", "O(R·C)",
    [([[1, 1, 1], [1, 1, 0], [1, 0, 1]], 1, 1, 2), ([[0, 0, 0], [0, 0, 0]], 0, 0, 0), ([[5]], 0, 0, 7)],
    lambda r, big: (lambda g: (g, r.randrange(len(g)), r.randrange(len(g[0])), r.randint(0, 2)))([[r.randint(0, 2) for _ in range(c)] for c in [40 if big else r.randint(1, 6)] for _ in range(40 if big else r.randint(1, 6))]),
    ["1 ≤ rows, cols ≤ 50"], SVC + ["Amazon", "Adobe"]))

A(X("Max Area of Island", "Easy", "Grid graphs", "max_area_of_island", "grid: List[List[int]]", "int",
    "Return the area (number of cells) of the largest island of 1s in `grid` (4-directional connectivity), or 0 if there is no land.",
    '''
def max_area_of_island(grid):
    R, C = len(grid), len(grid[0])
    seen = [[False] * C for _ in range(R)]
    best = 0
    for i in range(R):
        for j in range(C):
            if grid[i][j] == 1 and not seen[i][j]:
                seen[i][j] = True
                stack, area = [(i, j)], 0
                while stack:
                    x, y = stack.pop()
                    area += 1
                    for a, b in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                        if 0 <= a < R and 0 <= b < C and grid[a][b] == 1 and not seen[a][b]:
                            seen[a][b] = True
                            stack.append((a, b))
                best = max(best, area)
    return best
''', '''
def max_area_of_island(grid):
    R, C = len(grid), len(grid[0])
    parent = {(i, j): (i, j) for i in range(R) for j in range(C) if grid[i][j] == 1}
    def find(x):
        while parent[x] != x:
            x = parent[x]
        return x
    for (i, j) in list(parent):
        for a, b in ((i + 1, j), (i, j + 1)):
            if (a, b) in parent:
                parent[find((i, j))] = find((a, b))
    size = {}
    for p in parent:
        size[find(p)] = size.get(find(p), 0) + 1
    return max(size.values(), default=0)
''', "Flood-fill each island and count its cells while you go.",
    "1) Scan the grid. 2) For each unvisited land cell, flood its island, counting cells. 3) Keep the maximum.",
    "O(R·C)", "O(R·C)",
    [([[0, 0, 1, 0], [1, 1, 1, 0], [0, 0, 0, 1]],), ([[0, 0]],), ([[1]],)],
    lambda r, big: (bgrid(r, big),), ["1 ≤ rows, cols ≤ 50"], PROD + ["Uber"]))

A(X("Island Perimeter", "Easy", "Grid graphs", "island_perimeter", "grid: List[List[int]]", "int",
    "`grid` contains land (1) and water (0); the area outside the grid is water. Return the total perimeter of all land: the number of land-cell sides that face water or the grid edge.",
    '''
def island_perimeter(grid):
    land = shared = 0
    R, C = len(grid), len(grid[0])
    for i in range(R):
        for j in range(C):
            if grid[i][j]:
                land += 1
                if i + 1 < R and grid[i + 1][j]:
                    shared += 1
                if j + 1 < C and grid[i][j + 1]:
                    shared += 1
    return 4 * land - 2 * shared
''', '''
def island_perimeter(grid):
    R, C = len(grid), len(grid[0])
    cell = lambda i, j: grid[i][j] if 0 <= i < R and 0 <= j < C else 0
    return sum(1 for i in range(R) for j in range(C) if grid[i][j]
               for a, b in ((i + 1, j), (i - 1, j), (i, j + 1), (i, j - 1)) if not cell(a, b))
''', "Each land cell contributes 4 sides; every pair of adjacent land cells hides 2 of them.",
    "1) Count land cells (4 sides each). 2) Count adjacent land pairs, looking only down and right so each pair is counted once. 3) Perimeter = 4·land − 2·shared.",
    "O(R·C)", "O(1)",
    [([[0, 1, 0, 0], [1, 1, 1, 0], [0, 1, 0, 0], [1, 1, 0, 0]],), ([[1]],), ([[1, 0]],), ([[0]],)],
    lambda r, big: (bgrid(r, big),), ["1 ≤ rows, cols ≤ 100"], SVC + ["Google"]))

A(X("Shortest Path in an Unweighted Graph", "Easy", "Shortest paths", "shortest_path_length", "n: int; edges: List[List[int]]; s: int; t: int", "int",
    "Return the minimum number of edges on a path from `s` to `t` in an undirected graph, or −1 if t is unreachable.",
    '''
from collections import deque

def shortest_path_length(n, edges, s, t):
    adj = [[] for _ in range(n)]
    for u, v in edges:
        adj[u].append(v)
        adj[v].append(u)
    dist = [-1] * n
    dist[s] = 0
    q = deque([s])
    while q:
        x = q.popleft()
        for y in adj[x]:
            if dist[y] == -1:
                dist[y] = dist[x] + 1
                q.append(y)
    return dist[t]
''', '''
def shortest_path_length(n, edges, s, t):
    INF = float("inf")
    d = [[0 if i == j else INF for j in range(n)] for i in range(n)]
    for u, v in edges:
        d[u][v] = d[v][u] = 1
    for k in range(n):
        for i in range(n):
            for j in range(n):
                if d[i][k] + d[k][j] < d[i][j]:
                    d[i][j] = d[i][k] + d[k][j]
    return d[s][t] if d[s][t] < INF else -1
''', "In an unweighted graph BFS reaches nodes in order of distance.",
    "1) BFS from s, setting dist[y] = dist[x] + 1 the first time y is discovered. 2) Because BFS processes nodes level by level, that first distance is the shortest. 3) dist[t] stays −1 if t is never reached.",
    "O(n + m)", "O(n)",
    [(5, [[0, 1], [1, 2], [2, 3], [0, 4], [4, 3]], 0, 3), (3, [[0, 1]], 0, 2), (2, [], 1, 1)],
    lambda r, big: (lambda n, e: (n, e, r.randint(0, n - 1), r.randint(0, n - 1)))(*ug(r, big, bign=50, dens=1.0)),
    ["1 ≤ n ≤ 10^4"], PROD + ["Meta"]))

A(X("Distances From a Source", "Easy", "Shortest paths", "bfs_distances", "n: int; edges: List[List[int]]; src: int", "List[int]",
    "Return a list with the edge-count distance from `src` to every node of an undirected graph (−1 for unreachable nodes).",
    '''
from collections import deque

def bfs_distances(n, edges, src):
    adj = [[] for _ in range(n)]
    for u, v in edges:
        adj[u].append(v)
        adj[v].append(u)
    dist = [-1] * n
    dist[src] = 0
    q = deque([src])
    while q:
        x = q.popleft()
        for y in adj[x]:
            if dist[y] < 0:
                dist[y] = dist[x] + 1
                q.append(y)
    return dist
''', '''
def bfs_distances(n, edges, src):
    INF = 10 ** 9
    d = [INF] * n
    d[src] = 0
    for _ in range(n):                         # Bellman-Ford with unit weights
        for u, v in edges:
            if d[u] + 1 < d[v]:
                d[v] = d[u] + 1
            if d[v] + 1 < d[u]:
                d[u] = d[v] + 1
    return [x if x < INF else -1 for x in d]
''', "One BFS from the source gives every distance at once.",
    "1) BFS from src. 2) The first time a node is discovered, its distance is its parent's distance + 1. 3) Undiscovered nodes keep −1.",
    "O(n + m)", "O(n)",
    [(4, [[0, 1], [1, 2]], 0), (5, [[0, 1], [0, 2], [1, 3], [2, 3], [3, 4]], 4), (1, [], 0)],
    lambda r, big: (lambda n, e: (n, e, r.randint(0, n - 1)))(*ug(r, big, bign=50, dens=1.0)), ["1 ≤ n ≤ 10^4"], SVC + PROD[:2]))

A(X("Is Graph Bipartite?", "Easy", "Bipartite graphs", "is_bipartite", "graph: List[List[int]]", "bool",
    "`graph[i]` lists the neighbours of node i in an undirected graph (symmetric, no self-loops). Return True if the nodes can be split into two groups so that every edge connects the two groups.",
    '''
from collections import deque

def is_bipartite(graph):
    color = [-1] * len(graph)
    for s in range(len(graph)):
        if color[s] != -1:
            continue
        color[s] = 0
        q = deque([s])
        while q:
            x = q.popleft()
            for y in graph[x]:
                if color[y] == -1:
                    color[y] = 1 - color[x]
                    q.append(y)
                elif color[y] == color[x]:
                    return False
    return True
''', '''
def is_bipartite(graph):
    n = len(graph)
    for mask in range(1 << n):
        if all((mask >> u & 1) != (mask >> v & 1) for u in range(n) for v in graph[u]):
            return True
    return False
''', "Try to 2-colour the graph with BFS: neighbours get the opposite colour.",
    "1) For each uncoloured node (the graph may be disconnected) colour it 0 and BFS. 2) Give every uncoloured neighbour the opposite colour. 3) If a neighbour already has the same colour, there is an odd cycle and the graph is not bipartite.",
    "O(n + m)", "O(n)",
    [([[1, 2, 3], [0, 2], [0, 1, 3], [0, 2]],), ([[1, 3], [0, 2], [1, 3], [0, 2]],), ([[]],), ([[1], [0], [3], [2]],)],
    lambda r, big: (_adj(*ug(r, False, nmax=12 if big else 8)),), ["1 ≤ n ≤ 100"], PROD + ["Meta"]))


def _adj(n, edges):
    a = [[] for _ in range(n)]
    for u, v in edges:
        a[u].append(v)
        a[v].append(u)
    return [sorted(x) for x in a]


A(X("Nodes Reachable From a Source", "Easy", "BFS / DFS", "reachable_nodes", "n: int; edges: List[List[int]]; src: int", "List[int]",
    "In a directed graph (edges u → v), return in increasing order every node reachable from `src`, including src itself.",
    '''
def reachable_nodes(n, edges, src):
    adj = [[] for _ in range(n)]
    for u, v in edges:
        adj[u].append(v)
    seen = {src}
    stack = [src]
    while stack:
        x = stack.pop()
        for y in adj[x]:
            if y not in seen:
                seen.add(y)
                stack.append(y)
    return sorted(seen)
''', '''
def reachable_nodes(n, edges, src):
    reach = [[i == j for j in range(n)] for i in range(n)]
    for u, v in edges:
        reach[u][v] = True
    for k in range(n):
        for i in range(n):
            if reach[i][k]:
                for j in range(n):
                    if reach[k][j]:
                        reach[i][j] = True
    return [j for j in range(n) if reach[src][j]]
''', "Follow edges only in their direction with DFS.",
    "1) Build an out-neighbour list. 2) DFS from src, collecting every node you reach. 3) Return them sorted.",
    "O(n + m)", "O(n)",
    [(4, [[0, 1], [1, 2], [3, 0]], 0), (4, [[0, 1], [1, 2], [3, 0]], 3), (3, [], 2)],
    lambda r, big: (lambda n, e: (n, e, r.randint(0, n - 1)))(*dg(r, big, bign=50, dens=1.2)), ["1 ≤ n ≤ 10^4"], SVC + ["Amazon"]))

A(X("Number of Enclaves", "Easy", "Grid graphs", "num_enclaves", "grid: List[List[int]]", "int",
    "In a grid of land (1) and sea (0), you can walk between 4-directionally adjacent land cells or off the edge of the grid. Return the number of land cells from which you cannot walk off the grid.",
    '''
def num_enclaves(grid):
    R, C = len(grid), len(grid[0])
    seen = [[False] * C for _ in range(R)]
    stack = [(i, j) for i in range(R) for j in range(C) if (i in (0, R - 1) or j in (0, C - 1)) and grid[i][j] == 1]
    for i, j in stack:
        seen[i][j] = True
    while stack:
        x, y = stack.pop()
        for a, b in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if 0 <= a < R and 0 <= b < C and grid[a][b] == 1 and not seen[a][b]:
                seen[a][b] = True
                stack.append((a, b))
    return sum(1 for i in range(R) for j in range(C) if grid[i][j] == 1 and not seen[i][j])
''', '''
def num_enclaves(grid):
    R, C = len(grid), len(grid[0])
    def escapes(i, j):
        seen, stack = {(i, j)}, [(i, j)]
        while stack:
            x, y = stack.pop()
            if x in (0, R - 1) or y in (0, C - 1):
                return True
            for a, b in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                if grid[a][b] == 1 and (a, b) not in seen:
                    seen.add((a, b))
                    stack.append((a, b))
        return False
    return sum(1 for i in range(R) for j in range(C) if grid[i][j] == 1 and not escapes(i, j))
''', "Instead of testing every cell, flood from the border land inwards; whatever land is not reached is enclosed.",
    "1) Push every land cell on the border. 2) Flood-fill from them; all those cells can walk off. 3) Count land cells that were never reached.",
    "O(R·C)", "O(R·C)",
    [([[0, 0, 0, 0], [1, 0, 1, 0], [0, 1, 1, 0], [0, 0, 0, 0]],), ([[0, 1, 1, 0], [0, 0, 1, 0], [0, 0, 1, 0], [0, 0, 0, 0]],), ([[1]],)],
    lambda r, big: (bgrid(r, big, p=0.6, large=18),), ["1 ≤ rows, cols ≤ 500"], PROD))

A(X("Number of Closed Islands", "Easy", "Grid graphs", "closed_islands", "grid: List[List[int]]", "int",
    "In a grid of land (1) and water (0), a closed island is an island (4-directionally connected land) none of whose cells is on the border of the grid. Return the number of closed islands.",
    '''
def closed_islands(grid):
    R, C = len(grid), len(grid[0])
    seen = [[False] * C for _ in range(R)]
    count = 0
    for i in range(R):
        for j in range(C):
            if grid[i][j] == 1 and not seen[i][j]:
                seen[i][j] = True
                stack, closed = [(i, j)], True
                while stack:
                    x, y = stack.pop()
                    if x in (0, R - 1) or y in (0, C - 1):
                        closed = False                # keep flooding so the whole island is marked
                    for a, b in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                        if 0 <= a < R and 0 <= b < C and grid[a][b] == 1 and not seen[a][b]:
                            seen[a][b] = True
                            stack.append((a, b))
                count += closed
    return count
''', '''
def closed_islands(grid):
    R, C = len(grid), len(grid[0])
    parent = {(i, j): (i, j) for i in range(R) for j in range(C) if grid[i][j] == 1}
    def find(x):
        while parent[x] != x:
            x = parent[x]
        return x
    for (i, j) in list(parent):
        for a, b in ((i + 1, j), (i, j + 1)):
            if (a, b) in parent:
                parent[find((i, j))] = find((a, b))
    roots = {find(p) for p in parent}
    border = {find((i, j)) for (i, j) in parent if i in (0, R - 1) or j in (0, C - 1)}
    return len(roots - border)
''', "Flood each island and remember whether any of its cells touches the border.",
    "1) For each unvisited land cell, flood its island. 2) While flooding, note whether any cell lies on the border — but don't stop early, or part of the island stays unvisited and is miscounted later. 3) Count islands that never touched the border.",
    "O(R·C)", "O(R·C)",
    [([[0, 0, 0, 0, 0], [0, 1, 1, 0, 0], [0, 1, 0, 0, 1], [0, 0, 0, 0, 0]],), ([[1, 1, 1], [1, 0, 1], [1, 1, 1]],), ([[0, 0, 0], [0, 1, 0], [0, 0, 0]],)],
    lambda r, big: (bgrid(r, big, p=0.45, mx=7),), ["1 ≤ rows, cols ≤ 100"], PROD + ["Google"]))

A(X("Keys and Rooms", "Easy", "BFS / DFS", "can_visit_all_rooms", "rooms: List[List[int]]", "bool",
    "There are n rooms; only room 0 is unlocked. rooms[i] lists the keys found in room i (each key opens the room with that number). Return True if you can enter every room.",
    '''
def can_visit_all_rooms(rooms):
    seen = {0}
    stack = [0]
    while stack:
        for k in rooms[stack.pop()]:
            if k not in seen:
                seen.add(k)
                stack.append(k)
    return len(seen) == len(rooms)
''', '''
def can_visit_all_rooms(rooms):
    opened = {0}
    while True:                     # keep collecting keys until nothing new opens
        keys = {k for r in opened for k in rooms[r]}
        if keys <= opened:
            break
        opened |= keys
    return len(opened) == len(rooms)
''', "Rooms are nodes, keys are directed edges: can you reach every node from room 0?",
    "1) DFS from room 0. 2) Every key in a visited room leads to a room; visit it if new. 3) Compare the number of visited rooms with n.",
    "O(n + keys)", "O(n)",
    [([[1], [2], [3], []],), ([[1, 3], [3, 0, 1], [2], [0]],), ([[]],)],
    lambda r, big: (lambda n: ([[r.randrange(n) for _ in range(r.randint(0, 2))] for _ in range(n)],))(60 if big else r.randint(1, 7)),
    ["1 ≤ n ≤ 1000"], PROD))

A(X("Number of Provinces", "Easy", "Connected components", "find_circle_num", "is_connected: List[List[int]]", "int",
    "`is_connected` is an n × n symmetric matrix where is_connected[i][j] = 1 if cities i and j are directly connected (the diagonal is 1). A province is a group of directly or indirectly connected cities. Return the number of provinces.",
    '''
def find_circle_num(is_connected):
    n = len(is_connected)
    seen = [False] * n
    count = 0
    for s in range(n):
        if not seen[s]:
            count += 1
            seen[s] = True
            stack = [s]
            while stack:
                x = stack.pop()
                for y in range(n):
                    if is_connected[x][y] and not seen[y]:
                        seen[y] = True
                        stack.append(y)
    return count
''', '''
def find_circle_num(is_connected):
    n = len(is_connected)
    reach = [[bool(is_connected[i][j]) or i == j for j in range(n)] for i in range(n)]
    for k in range(n):
        for i in range(n):
            for j in range(n):
                reach[i][j] = reach[i][j] or (reach[i][k] and reach[k][j])
    return len({tuple(row) for row in reach})
''', "Same as counting connected components, with the graph given as an adjacency matrix.",
    "1) For each city not yet seen, start a new province. 2) DFS through every j with is_connected[x][j] = 1. 3) Each start is one province; the matrix makes this O(n²).",
    "O(n²)", "O(n)",
    [([[1, 1, 0], [1, 1, 0], [0, 0, 1]],), ([[1, 0, 0], [0, 1, 0], [0, 0, 1]],), ([[1]],)],
    lambda r, big: (lambda n, e: ([[1 if i == j or [i, j] in e or [j, i] in e else 0 for j in range(n)] for i in range(n)],))(*ug(r, big, bign=40, dens=0.6)),
    ["1 ≤ n ≤ 200"], PROD + ["Goldman Sachs"]))

# ====================================================================== Medium
A(X("Rotting Oranges", "Medium", "Multi-source BFS", "oranges_rotting", "grid: List[List[int]]", "int",
    "Each cell is 0 (empty), 1 (fresh orange) or 2 (rotten). Every minute, fresh oranges 4-directionally adjacent to a rotten one become rotten. Return the minutes until no fresh orange remains, or −1 if that never happens.",
    '''
from collections import deque

def oranges_rotting(grid):
    R, C = len(grid), len(grid[0])
    g = [row[:] for row in grid]
    q = deque((i, j, 0) for i in range(R) for j in range(C) if g[i][j] == 2)
    fresh = sum(row.count(1) for row in g)
    t = 0
    while q:
        x, y, t = q.popleft()
        for a, b in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if 0 <= a < R and 0 <= b < C and g[a][b] == 1:
                g[a][b] = 2
                fresh -= 1
                q.append((a, b, t + 1))
    return t if fresh == 0 else -1
''', '''
def oranges_rotting(grid):
    g = [row[:] for row in grid]
    R, C = len(g), len(g[0])
    minutes = 0
    while True:
        new = [(i, j) for i in range(R) for j in range(C) if g[i][j] == 1 and any(
            0 <= a < R and 0 <= b < C and g[a][b] == 2 for a, b in ((i + 1, j), (i - 1, j), (i, j + 1), (i, j - 1)))]
        if not new:
            break
        for i, j in new:
            g[i][j] = 2
        minutes += 1
    return -1 if any(1 in row for row in g) else minutes
''', "Start BFS from all rotten oranges at once; the BFS level is the minute.",
    "1) Put every rotten orange in the queue with time 0 (multi-source BFS). 2) Pop, rot each fresh neighbour, push it with time + 1. 3) The last time popped is the answer. 4) If any fresh orange remains, return −1. With no fresh oranges at the start, the answer is 0.",
    "O(R·C)", "O(R·C)",
    [([[2, 1, 1], [1, 1, 0], [0, 1, 1]],), ([[2, 1, 1], [0, 1, 1], [1, 0, 1]],), ([[0, 2]],), ([[1]],)],
    lambda r, big: ([[r.choice([0, 1, 1, 2]) for _ in range(c)] for c in [25 if big else r.randint(1, 6)] for _ in range(25 if big else r.randint(1, 6))],),
    ["1 ≤ rows, cols ≤ 10"], PROD + ["Microsoft", "Swiggy"]))

A(X("01 Matrix", "Medium", "Multi-source BFS", "update_matrix", "mat: List[List[int]]", "List[List[int]]",
    "Given a binary matrix with at least one 0, return a matrix where each cell holds the distance (in 4-directional steps) to the nearest 0.",
    '''
from collections import deque

def update_matrix(mat):
    R, C = len(mat), len(mat[0])
    dist = [[-1] * C for _ in range(R)]
    q = deque()
    for i in range(R):
        for j in range(C):
            if mat[i][j] == 0:
                dist[i][j] = 0
                q.append((i, j))
    while q:
        x, y = q.popleft()
        for a, b in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if 0 <= a < R and 0 <= b < C and dist[a][b] == -1:
                dist[a][b] = dist[x][y] + 1
                q.append((a, b))
    return dist
''', '''
def update_matrix(mat):
    zeros = [(i, j) for i, row in enumerate(mat) for j, v in enumerate(row) if v == 0]
    return [[min(abs(i - a) + abs(j - b) for a, b in zeros) for j in range(len(mat[0]))] for i in range(len(mat))]
''', "Run one BFS starting from every 0 at the same time.",
    "1) Push all zeros with distance 0. 2) BFS outward; the first time a cell is reached is its distance to the nearest zero. 3) Starting from each 1 separately would cost O((R·C)²); multi-source BFS is O(R·C).",
    "O(R·C)", "O(R·C)",
    [([[0, 0, 0], [0, 1, 0], [0, 0, 0]],), ([[0, 0, 0], [0, 1, 0], [1, 1, 1]],), ([[0]],)],
    lambda r, big: (_with_zero(r, [[r.choice([0, 1, 1, 1]) for _ in range(c)] for c in [20 if big else r.randint(1, 6)] for _ in range(20 if big else r.randint(1, 6))]),),
    ["1 ≤ rows·cols ≤ 10^4", "at least one 0"], PROD + ["Google"]))


def _with_zero(r, g):
    if not any(0 in row for row in g):
        g[r.randrange(len(g))][r.randrange(len(g[0]))] = 0
    return g


A(X("Course Schedule", "Medium", "Topological sort", "can_finish", "num_courses: int; prerequisites: List[List[int]]", "bool",
    "There are `num_courses` courses (0 … n−1). prerequisites[i] = [a, b] means you must take b before a. Return True if you can finish all courses.",
    '''
from collections import deque

def can_finish(num_courses, prerequisites):
    adj = [[] for _ in range(num_courses)]
    indeg = [0] * num_courses
    for a, b in prerequisites:
        adj[b].append(a)
        indeg[a] += 1
    q = deque(i for i in range(num_courses) if indeg[i] == 0)
    done = 0
    while q:
        x = q.popleft()
        done += 1
        for y in adj[x]:
            indeg[y] -= 1
            if indeg[y] == 0:
                q.append(y)
    return done == num_courses
''', '''
def can_finish(num_courses, prerequisites):
    n = num_courses
    reach = [[False] * n for _ in range(n)]
    for a, b in prerequisites:
        reach[b][a] = True
    for k in range(n):
        for i in range(n):
            if reach[i][k]:
                for j in range(n):
                    if reach[k][j]:
                        reach[i][j] = True
    return not any(reach[i][i] for i in range(n))
''', "It is possible exactly when the prerequisite graph has no cycle; Kahn's algorithm detects that.",
    "1) Edge b → a for each pair. 2) Start with every course of in-degree 0. 3) Remove a course, decrement its dependants' in-degrees, enqueue those that reach 0. 4) If all courses get removed there is no cycle.",
    "O(n + m)", "O(n + m)",
    [(2, [[1, 0]]), (2, [[1, 0], [0, 1]]), (3, []), (4, [[1, 0], [2, 1], [3, 2], [1, 3]])],
    lambda r, big: _prereq(r, big), ["1 ≤ n ≤ 2000"], PROD + ["Meta", "Uber"]))


def _prereq(r, big, nmax=7):
    n = 40 if big else r.randint(1, nmax)
    order = list(range(n))
    r.shuffle(order)
    pos = {x: i for i, x in enumerate(order)}
    pairs = set()
    for _ in range(r.randint(0, n * 2)):
        a, b = r.randrange(n), r.randrange(n)
        if a != b:
            pairs.add((a, b) if pos[a] > pos[b] else (b, a))     # acyclic: b comes before a
    if r.random() < 0.4 and n > 1:
        a, b = r.sample(range(n), 2)
        pairs.add((a, b))
    p = [list(x) for x in pairs]
    r.shuffle(p)
    return n, p


A(X("Course Schedule: Smallest Valid Order", "Medium", "Topological sort", "find_order", "num_courses: int; prerequisites: List[List[int]]", "List[int]",
    "There are `num_courses` courses; [a, b] means b must be taken before a. Return the lexicographically smallest order in which all courses can be taken, or an empty list if it's impossible.",
    '''
import heapq

def find_order(num_courses, prerequisites):
    adj = [[] for _ in range(num_courses)]
    indeg = [0] * num_courses
    for a, b in prerequisites:
        adj[b].append(a)
        indeg[a] += 1
    heap = [i for i in range(num_courses) if indeg[i] == 0]
    heapq.heapify(heap)
    order = []
    while heap:
        x = heapq.heappop(heap)
        order.append(x)
        for y in adj[x]:
            indeg[y] -= 1
            if indeg[y] == 0:
                heapq.heappush(heap, y)
    return order if len(order) == num_courses else []
''', '''
from itertools import permutations

def find_order(num_courses, prerequisites):
    for p in permutations(range(num_courses)):          # generated in lexicographic order
        pos = {c: i for i, c in enumerate(p)}
        if all(pos[b] < pos[a] for a, b in prerequisites):
            return list(p)
    return []
''', "Kahn's algorithm with a min-heap instead of a queue always takes the smallest available course.",
    "1) Compute in-degrees. 2) Keep the available courses (in-degree 0) in a min-heap. 3) Repeatedly take the smallest, append it, and release its dependants. 4) Greedy smallest-first gives the lexicographically smallest topological order. 5) If fewer than n courses come out, there is a cycle: return [].",
    "O((n + m) log n)", "O(n + m)",
    [(4, [[1, 0], [2, 0], [3, 1], [3, 2]]), (2, [[0, 1], [1, 0]]), (3, [[0, 2]]), (1, [])],
    lambda r, big: _prereq(r, False, nmax=8 if big else 6), ["1 ≤ n ≤ 2000"], PROD + ["Meta"]))

A(X("Detect a Cycle in an Undirected Graph", "Medium", "Cycle detection", "has_cycle_undirected", "n: int; edges: List[List[int]]", "bool",
    "Return True if the undirected graph with `n` nodes and these distinct edges (no self-loops) contains a cycle.",
    '''
def has_cycle_undirected(n, edges):
    parent = list(range(n))
    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x
    for u, v in edges:
        a, b = find(u), find(v)
        if a == b:
            return True                 # u and v were already connected: this edge closes a cycle
        parent[a] = b
    return False
''', '''
def has_cycle_undirected(n, edges):
    adj = [[] for _ in range(n)]
    for u, v in edges:
        adj[u].append(v)
        adj[v].append(u)
    seen, comps = set(), 0
    for s in range(n):
        if s not in seen:
            comps += 1
            stack = [s]
            seen.add(s)
            while stack:
                for y in adj[stack.pop()]:
                    if y not in seen:
                        seen.add(y)
                        stack.append(y)
    return len(edges) > n - comps          # a forest has exactly n - components edges
''', "Union-find: an edge whose endpoints are already in the same set closes a cycle.",
    "1) Start with every node in its own set. 2) For each edge, find both roots. 3) Same root ⇒ the endpoints were already connected ⇒ cycle. 4) Otherwise union them. With DFS instead, a cycle is a visited neighbour that isn't the parent.",
    "O(m α(n))", "O(n)",
    [(3, [[0, 1], [1, 2], [2, 0]]), (4, [[0, 1], [1, 2], [2, 3]]), (1, []), (5, [[0, 1], [2, 3], [3, 4], [4, 2]])],
    lambda r, big: ug(r, big, dens=0.9), ["1 ≤ n ≤ 10^5"], SVC + PROD[:3]))

A(X("Detect a Cycle in a Directed Graph", "Medium", "Cycle detection", "has_cycle_directed", "n: int; edges: List[List[int]]", "bool",
    "Return True if the directed graph with `n` nodes and edges u → v (no self-loops, no duplicates) contains a directed cycle.",
    '''
def has_cycle_directed(n, edges):
    adj = [[] for _ in range(n)]
    for u, v in edges:
        adj[u].append(v)
    state = [0] * n                      # 0 = new, 1 = on the current path, 2 = finished
    for s in range(n):
        if state[s]:
            continue
        stack = [(s, 0)]
        state[s] = 1
        while stack:
            x, i = stack.pop()
            if i < len(adj[x]):
                stack.append((x, i + 1))
                y = adj[x][i]
                if state[y] == 1:
                    return True          # back edge to a node on the current path
                if state[y] == 0:
                    state[y] = 1
                    stack.append((y, 0))
            else:
                state[x] = 2
    return False
''', '''
def has_cycle_directed(n, edges):
    reach = [[False] * n for _ in range(n)]
    for u, v in edges:
        reach[u][v] = True
    for k in range(n):
        for i in range(n):
            if reach[i][k]:
                for j in range(n):
                    if reach[k][j]:
                        reach[i][j] = True
    return any(reach[i][i] for i in range(n))
''', "DFS with three colours: reaching a node that is still on the current path means a cycle.",
    "1) Mark nodes new / on-path / finished. 2) DFS; when you meet an on-path node you found a back edge ⇒ cycle. 3) Meeting a finished node is fine (it's a cross edge). 4) A plain visited flag is not enough in directed graphs — two paths can reach the same node without a cycle.",
    "O(n + m)", "O(n)",
    [(3, [[0, 1], [1, 2], [2, 0]]), (3, [[0, 1], [0, 2], [1, 2]]), (4, [[0, 1], [2, 3], [3, 2]]), (1, [])],
    lambda r, big: dg(r, big, nmax=7, bign=40, dens=1.0), ["1 ≤ n ≤ 10^4"], PROD + ["Samsung"]))

A(X("Shortest Path in a Binary Matrix", "Medium", "Grid graphs", "shortest_path_binary_matrix", "grid: List[List[int]]", "int",
    "In an n × n grid of 0s (open) and 1s (blocked), return the number of cells on the shortest path from the top-left to the bottom-right cell moving in any of the 8 directions through open cells, or −1 if no path exists.",
    '''
from collections import deque

def shortest_path_binary_matrix(grid):
    n = len(grid)
    if grid[0][0] or grid[n - 1][n - 1]:
        return -1
    dist = {(0, 0): 1}
    q = deque([(0, 0)])
    while q:
        x, y = q.popleft()
        if (x, y) == (n - 1, n - 1):
            return dist[(x, y)]
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                a, b = x + dx, y + dy
                if 0 <= a < n and 0 <= b < n and not grid[a][b] and (a, b) not in dist:
                    dist[(a, b)] = dist[(x, y)] + 1
                    q.append((a, b))
    return -1
''', '''
def shortest_path_binary_matrix(grid):
    n = len(grid)
    INF = 10 ** 9
    d = [[INF] * n for _ in range(n)]
    if grid[0][0] == 0:
        d[0][0] = 1
    changed = True
    while changed:
        changed = False
        for x in range(n):
            for y in range(n):
                if grid[x][y] or d[x][y] == INF:
                    continue
                for a in range(max(0, x - 1), min(n, x + 2)):
                    for b in range(max(0, y - 1), min(n, y + 2)):
                        if not grid[a][b] and d[x][y] + 1 < d[a][b]:
                            d[a][b] = d[x][y] + 1
                            changed = True
    return d[n - 1][n - 1] if d[n - 1][n - 1] < INF else -1
''', "BFS over open cells with 8 neighbours; count cells, so the start has length 1.",
    "1) If the start or end is blocked, return −1. 2) BFS from (0, 0) with distance 1. 3) Explore all 8 neighbours that are open and unvisited. 4) The first time the bottom-right is dequeued, its distance is the answer.",
    "O(n²)", "O(n²)",
    [([[0, 1], [1, 0]],), ([[0, 0, 0], [1, 1, 0], [1, 1, 0]],), ([[1, 0, 0], [1, 1, 0], [1, 1, 0]],), ([[0]],)],
    lambda r, big: ([[0 if r.random() < 0.7 else 1 for _ in range(n)] for n in [18 if big else r.randint(1, 6)] for _ in range(n)],),
    ["1 ≤ n ≤ 100"], PROD + ["Meta"]))

A(X("Surrounded Regions", "Medium", "Grid graphs", "solve_regions", "board: List[List[str]]", "List[List[str]]",
    "`board` contains 'X' and 'O'. Capture every region of 'O's (4-directionally connected) that is completely surrounded by 'X' — i.e. that has no cell on the border — by turning it into 'X'. Return the resulting board.",
    '''
def solve_regions(board):
    R, C = len(board), len(board[0])
    b = [row[:] for row in board]
    safe = set()
    stack = [(i, j) for i in range(R) for j in range(C) if (i in (0, R - 1) or j in (0, C - 1)) and b[i][j] == 'O']
    safe.update(stack)
    while stack:
        x, y = stack.pop()
        for a, c in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if 0 <= a < R and 0 <= c < C and b[a][c] == 'O' and (a, c) not in safe:
                safe.add((a, c))
                stack.append((a, c))
    return [['O' if (i, j) in safe else 'X' for j in range(C)] for i in range(R)]
''', '''
def solve_regions(board):
    R, C = len(board), len(board[0])
    parent = {(i, j): (i, j) for i in range(R) for j in range(C) if board[i][j] == 'O'}
    def find(x):
        while parent[x] != x:
            x = parent[x]
        return x
    for (i, j) in list(parent):
        for a, b in ((i + 1, j), (i, j + 1)):
            if (a, b) in parent:
                parent[find((i, j))] = find((a, b))
    border = {find((i, j)) for (i, j) in parent if i in (0, R - 1) or j in (0, C - 1)}
    return [['O' if (i, j) in parent and find((i, j)) in border else 'X' for j in range(C)] for i in range(R)]
''', "It's easier to find the 'O's that survive: those connected to the border.",
    "1) Flood-fill from every border 'O'; all reached cells are safe. 2) Every other 'O' is surrounded and becomes 'X'. 3) This avoids checking each region separately.",
    "O(R·C)", "O(R·C)",
    [([["X", "X", "X", "X"], ["X", "O", "O", "X"], ["X", "X", "O", "X"], ["X", "O", "X", "X"]],), ([["X"]],), ([["O", "O"], ["O", "O"]],)],
    lambda r, big: ([[r.choice("XXO") for _ in range(c)] for c in [25 if big else r.randint(1, 6)] for _ in range(25 if big else r.randint(1, 6))],),
    ["1 ≤ rows, cols ≤ 200"], PROD + ["Google"]))

A(X("Pacific Atlantic Water Flow", "Medium", "Grid graphs", "pacific_atlantic", "heights: List[List[int]]", "List[List[int]]",
    "Rain water flows from a cell to a 4-directional neighbour with height less than or equal to its own. The Pacific touches the top and left edges, the Atlantic the bottom and right edges. Return, in row-major order, the cells [r, c] from which water can reach both oceans.",
    '''
def pacific_atlantic(heights):
    R, C = len(heights), len(heights[0])
    def climb(starts):
        seen = set(starts)
        stack = list(starts)
        while stack:
            x, y = stack.pop()
            for a, b in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                if 0 <= a < R and 0 <= b < C and (a, b) not in seen and heights[a][b] >= heights[x][y]:
                    seen.add((a, b))
                    stack.append((a, b))
        return seen
    pac = climb([(0, j) for j in range(C)] + [(i, 0) for i in range(R)])
    atl = climb([(R - 1, j) for j in range(C)] + [(i, C - 1) for i in range(R)])
    return [[i, j] for i in range(R) for j in range(C) if (i, j) in pac and (i, j) in atl]
''', '''
def pacific_atlantic(heights):
    R, C = len(heights), len(heights[0])
    def oceans(i, j):
        seen, stack, p, a = {(i, j)}, [(i, j)], False, False
        while stack:
            x, y = stack.pop()
            p = p or x == 0 or y == 0
            a = a or x == R - 1 or y == C - 1
            for u, v in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                if 0 <= u < R and 0 <= v < C and (u, v) not in seen and heights[u][v] <= heights[x][y]:
                    seen.add((u, v))
                    stack.append((u, v))
        return p and a
    return [[i, j] for i in range(R) for j in range(C) if oceans(i, j)]
''', "Search backwards from each ocean, climbing to cells of equal or greater height.",
    "1) Flood from all Pacific border cells, moving only to neighbours at least as high (water could flow down that path). 2) Do the same from the Atlantic border. 3) Return cells reached by both, in row-major order. Two floods cost O(R·C) instead of one search per cell.",
    "O(R·C)", "O(R·C)",
    [([[1, 2, 2, 3, 5], [3, 2, 3, 4, 4], [2, 4, 5, 3, 1], [6, 7, 1, 4, 5], [5, 1, 1, 2, 4]],), ([[1]],), ([[2, 1], [1, 2]],)],
    lambda r, big: ([[r.randint(0, 5) for _ in range(c)] for c in [14 if big else r.randint(1, 5)] for _ in range(14 if big else r.randint(1, 5))],),
    ["1 ≤ rows, cols ≤ 200"], PROD + ["Google"]))

A(X("Number of Distinct Islands", "Medium", "Grid graphs", "num_distinct_islands", "grid: List[List[int]]", "int",
    "Return the number of distinct island shapes in a 0/1 grid (4-directional islands). Two islands have the same shape if one can be translated (not rotated or reflected) to equal the other.",
    '''
def num_distinct_islands(grid):
    R, C = len(grid), len(grid[0])
    seen = set()
    shapes = set()
    for i in range(R):
        for j in range(C):
            if grid[i][j] == 1 and (i, j) not in seen:
                seen.add((i, j))
                stack, cells = [(i, j)], []
                while stack:
                    x, y = stack.pop()
                    cells.append((x - i, y - j))          # relative to the first cell found (its top-left in scan order)
                    for a, b in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                        if 0 <= a < R and 0 <= b < C and grid[a][b] == 1 and (a, b) not in seen:
                            seen.add((a, b))
                            stack.append((a, b))
                shapes.add(tuple(sorted(cells)))
    return len(shapes)
''', '''
def num_distinct_islands(grid):
    R, C = len(grid), len(grid[0])
    parent = {(i, j): (i, j) for i in range(R) for j in range(C) if grid[i][j] == 1}
    def find(x):
        while parent[x] != x:
            x = parent[x]
        return x
    for (i, j) in list(parent):
        for a, b in ((i + 1, j), (i, j + 1)):
            if (a, b) in parent:
                parent[find((i, j))] = find((a, b))
    groups = {}
    for p in parent:
        groups.setdefault(find(p), []).append(p)
    def norm(cells):
        mi, mj = min(c[0] for c in cells), min(c[1] for c in cells)
        return frozenset((a - mi, b - mj) for a, b in cells)
    return len({norm(g) for g in groups.values()})
''', "Describe each island by its cells' positions relative to a fixed anchor cell, then count distinct descriptions.",
    "1) Flood each island. 2) Record each cell's offset from the island's first cell in scan order (the same anchor for equal shapes). 3) Sort the offsets into a tuple and put it in a set. 4) The set's size is the answer.",
    "O(R·C log(R·C))", "O(R·C)",
    [([[1, 1, 0, 0, 0], [1, 1, 0, 0, 0], [0, 0, 0, 1, 1], [0, 0, 0, 1, 1]],), ([[1, 1, 0, 1, 1], [1, 0, 0, 0, 0], [0, 0, 0, 0, 1], [1, 1, 0, 1, 1]],), ([[0]],)],
    lambda r, big: (bgrid(r, big, p=0.4, mx=7, large=25),), ["1 ≤ rows, cols ≤ 50"], PROD))

A(X("Redundant Connection", "Medium", "Union-find", "find_redundant_connection", "edges: List[List[int]]", "List[int]",
    "A tree with n nodes (labelled 1 … n) had one extra edge added, so `edges` has n edges. Return an edge that can be removed so the result is a tree; if several work, return the one that appears last in `edges`.",
    '''
def find_redundant_connection(edges):
    parent = list(range(len(edges) + 1))
    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x
    for u, v in edges:
        a, b = find(u), find(v)
        if a == b:
            return [u, v]
        parent[a] = b
    return []
''', '''
def find_redundant_connection(edges):
    n = len(edges)
    def is_tree(es):
        adj = {i: [] for i in range(1, n + 1)}
        for u, v in es:
            adj[u].append(v)
            adj[v].append(u)
        seen, stack = {1}, [1]
        while stack:
            for y in adj[stack.pop()]:
                if y not in seen:
                    seen.add(y)
                    stack.append(y)
        return len(seen) == n
    for k in range(n - 1, -1, -1):
        if is_tree(edges[:k] + edges[k + 1:]):
            return edges[k]
    return []
''', "Add edges one by one with union-find; the first edge joining two already-connected nodes is the answer.",
    "1) Process edges in order with union-find. 2) The first edge whose endpoints are already connected closes the only cycle. 3) Every other edge of that cycle appears earlier, so this is also the cycle edge that appears last — exactly what's asked.",
    "O(n α(n))", "O(n)",
    [([[1, 2], [1, 3], [2, 3]],), ([[1, 2], [2, 3], [3, 4], [1, 4], [1, 5]],), ([[3, 4], [1, 2], [2, 4], [3, 5], [2, 5]],)],
    lambda r, big: (_tree_plus_one(r, 60 if big else r.randint(3, 8)),), ["3 ≤ n ≤ 1000"], PROD + ["Google"]))


def _tree_plus_one(r, n):
    es = [[r.randint(1, i - 1), i] for i in range(2, n + 1)]
    have = {frozenset(e) for e in es}
    while True:
        a, b = r.sample(range(1, n + 1), 2)
        if frozenset((a, b)) not in have:
            es.append([a, b])
            break
    r.shuffle(es)
    return [e if r.random() < 0.5 else e[::-1] for e in es]


A(X("Graph Valid Tree", "Medium", "Union-find", "valid_tree", "n: int; edges: List[List[int]]", "bool",
    "Given `n` nodes (0 … n−1) and a list of undirected edges, return True if the edges form a valid tree (connected and without cycles).",
    '''
def valid_tree(n, edges):
    if len(edges) != n - 1:
        return False
    parent = list(range(n))
    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x
    for u, v in edges:
        a, b = find(u), find(v)
        if a == b:
            return False
        parent[a] = b
    return True
''', '''
def valid_tree(n, edges):
    adj = [[] for _ in range(n)]
    for u, v in edges:
        adj[u].append(v)
        adj[v].append(u)
    seen, stack = {0}, [0]
    while stack:
        for y in adj[stack.pop()]:
            if y not in seen:
                seen.add(y)
                stack.append(y)
    return len(seen) == n and len({frozenset(e) for e in edges}) == len(edges) == n - 1
''', "A graph with n nodes is a tree exactly when it has n − 1 edges and no cycle (equivalently, n − 1 edges and connected).",
    "1) If the edge count isn't n − 1, it can't be a tree. 2) Union the edges; if any edge joins nodes already connected, there's a cycle. 3) n − 1 edges with no cycle means the graph is connected, so it's a tree.",
    "O(n α(n))", "O(n)",
    [(5, [[0, 1], [0, 2], [0, 3], [1, 4]]), (5, [[0, 1], [1, 2], [2, 3], [1, 3], [1, 4]]), (1, []), (4, [[0, 1], [2, 3]])],
    lambda r, big: (lambda n: (n, [e for e in tree(r, n) if r.random() < 0.9] + ([] if r.random() < 0.6 or n < 3 else edges_u(r, n, 1))))(60 if big else r.randint(1, 7)),
    ["1 ≤ n ≤ 2000", "no self-loops"], PROD + ["LinkedIn"]))

A(X("Possible Bipartition", "Medium", "Bipartite graphs", "possible_bipartition", "n: int; dislikes: List[List[int]]", "bool",
    "Split `n` people (labelled 1 … n) into two groups so that no pair in `dislikes` ends up in the same group. Return True if that is possible.",
    '''
def possible_bipartition(n, dislikes):
    adj = [[] for _ in range(n + 1)]
    for a, b in dislikes:
        adj[a].append(b)
        adj[b].append(a)
    color = [0] * (n + 1)
    for s in range(1, n + 1):
        if color[s]:
            continue
        color[s] = 1
        stack = [s]
        while stack:
            x = stack.pop()
            for y in adj[x]:
                if color[y] == color[x]:
                    return False
                if not color[y]:
                    color[y] = -color[x]
                    stack.append(y)
    return True
''', '''
def possible_bipartition(n, dislikes):
    for mask in range(1 << n):
        if all((mask >> (a - 1) & 1) != (mask >> (b - 1) & 1) for a, b in dislikes):
            return True
    return False
''', "Dislikes are edges; the question is whether the graph is bipartite.",
    "1) Build the dislike graph. 2) 2-colour each component with DFS/BFS. 3) A neighbour with the same colour means an odd cycle ⇒ impossible.",
    "O(n + m)", "O(n + m)",
    [(4, [[1, 2], [1, 3], [2, 4]]), (3, [[1, 2], [1, 3], [2, 3]]), (1, [])],
    lambda r, big: (lambda n, e: (n, [[a + 1, b + 1] for a, b in e]))(*ug(r, False, nmax=12 if big else 8, dens=0.8)),
    ["1 ≤ n ≤ 2000"], PROD))

A(X("Find Eventual Safe States", "Medium", "Topological sort", "eventual_safe_nodes", "graph: List[List[int]]", "List[int]",
    "`graph[i]` lists the nodes that node i has directed edges to. A node is safe if every path starting from it ends at a terminal node (one with no outgoing edges) — i.e. no path from it can reach a cycle. Return all safe nodes in increasing order.",
    '''
from collections import deque

def eventual_safe_nodes(graph):
    n = len(graph)
    rev = [[] for _ in range(n)]
    out = [len(g) for g in graph]
    for u in range(n):
        for v in graph[u]:
            rev[v].append(u)
    q = deque(i for i in range(n) if out[i] == 0)
    safe = [False] * n
    while q:
        x = q.popleft()
        safe[x] = True
        for p in rev[x]:
            out[p] -= 1
            if out[p] == 0:
                q.append(p)
    return [i for i in range(n) if safe[i]]
''', '''
def eventual_safe_nodes(graph):
    n = len(graph)
    reach = [[False] * n for _ in range(n)]
    for u in range(n):
        for v in graph[u]:
            reach[u][v] = True
    for k in range(n):
        for i in range(n):
            if reach[i][k]:
                for j in range(n):
                    if reach[k][j]:
                        reach[i][j] = True
    on_cycle = [reach[i][i] for i in range(n)]
    return [i for i in range(n) if not on_cycle[i] and not any(reach[i][j] and on_cycle[j] for j in range(n))]
''', "Work backwards from terminal nodes: a node is safe once all of its out-edges lead to safe nodes.",
    "1) Reverse the edges and count each node's remaining out-degree. 2) Start from terminal nodes (out-degree 0). 3) When a node becomes safe, decrement the count of every node pointing to it; a count reaching 0 means all its edges lead to safe nodes. 4) Nodes never released can reach a cycle.",
    "O(n + m)", "O(n + m)",
    [([[1, 2], [2, 3], [5], [0], [5], [], []],), ([[1, 2, 3, 4], [1, 2], [3, 4], [0, 4], []],), ([[]],)],
    lambda r, big: (lambda n: ([sorted(r.sample(range(n), r.randint(0, min(2, n)))) for _ in range(n)],))(40 if big else r.randint(1, 7)),
    ["1 ≤ n ≤ 10^4", "self-loops are allowed (a self-loop is a cycle)"], PROD + ["Google"]))

A(X("Minimum Height Trees", "Medium", "Trees as graphs", "find_min_height_trees", "n: int; edges: List[List[int]]", "List[int]",
    "Given a tree with `n` nodes (0 … n−1), choosing any node as root gives a rooted tree of some height. Return, in increasing order, every node that gives the minimum height.",
    '''
def find_min_height_trees(n, edges):
    if n <= 2:
        return list(range(n))
    adj = [set() for _ in range(n)]
    for u, v in edges:
        adj[u].add(v)
        adj[v].add(u)
    leaves = [i for i in range(n) if len(adj[i]) == 1]
    remaining = n
    while remaining > 2:                 # peel leaves layer by layer; the centre is what's left
        remaining -= len(leaves)
        nxt = []
        for x in leaves:
            y = adj[x].pop()
            adj[y].discard(x)
            if len(adj[y]) == 1:
                nxt.append(y)
        leaves = nxt
    return sorted(leaves)
''', '''
from collections import deque

def find_min_height_trees(n, edges):
    adj = [[] for _ in range(n)]
    for u, v in edges:
        adj[u].append(v)
        adj[v].append(u)
    def height(s):
        d = [-1] * n
        d[s] = 0
        q = deque([s])
        while q:
            x = q.popleft()
            for y in adj[x]:
                if d[y] < 0:
                    d[y] = d[x] + 1
                    q.append(y)
        return max(d)
    h = [height(i) for i in range(n)]
    return [i for i in range(n) if h[i] == min(h)]
''', "The best roots are the centre(s) of the tree's longest path; peel leaves until 1 or 2 nodes remain.",
    "1) Repeatedly remove all current leaves (degree 1) at once. 2) Each round shrinks every longest path by 2 from both ends. 3) When at most two nodes remain, they are the centres — the roots with minimum height. A tree always has one or two centres.",
    "O(n)", "O(n)",
    [(4, [[1, 0], [1, 2], [1, 3]]), (6, [[3, 0], [3, 1], [3, 2], [3, 4], [5, 4]]), (1, []), (2, [[0, 1]])],
    lambda r, big: (lambda n: (n, tree(r, n)))(80 if big else r.randint(1, 9)), ["1 ≤ n ≤ 2·10^4", "the edges form a tree"], PROD + ["Google"]))

A(X("Nearest Exit From Entrance in Maze", "Medium", "Grid graphs", "nearest_exit", "maze: List[List[str]]; entrance: List[int]", "int",
    "`maze` has empty cells '.' and walls '+'. From `entrance` [r, c] you move one step up, down, left or right through empty cells. An exit is an empty border cell other than the entrance. Return the number of steps to the nearest exit, or −1 if none can be reached.",
    '''
from collections import deque

def nearest_exit(maze, entrance):
    R, C = len(maze), len(maze[0])
    sr, sc = entrance
    seen = {(sr, sc)}
    q = deque([(sr, sc, 0)])
    while q:
        x, y, d = q.popleft()
        if (x, y) != (sr, sc) and (x in (0, R - 1) or y in (0, C - 1)):
            return d
        for a, b in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if 0 <= a < R and 0 <= b < C and maze[a][b] == '.' and (a, b) not in seen:
                seen.add((a, b))
                q.append((a, b, d + 1))
    return -1
''', '''
def nearest_exit(maze, entrance):
    R, C = len(maze), len(maze[0])
    INF = 10 ** 9
    d = [[INF] * C for _ in range(R)]
    d[entrance[0]][entrance[1]] = 0
    for _ in range(R * C):
        for x in range(R):
            for y in range(C):
                if maze[x][y] == '.' and d[x][y] < INF:
                    for a, b in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                        if 0 <= a < R and 0 <= b < C and maze[a][b] == '.' and d[x][y] + 1 < d[a][b]:
                            d[a][b] = d[x][y] + 1
    best = min([d[i][j] for i in range(R) for j in range(C) if (i in (0, R - 1) or j in (0, C - 1))
                and maze[i][j] == '.' and [i, j] != list(entrance)], default=INF)
    return best if best < INF else -1
''', "BFS from the entrance; the first border cell you dequeue (other than the entrance) is the nearest exit.",
    "1) BFS from the entrance over empty cells. 2) When you pop a border cell that isn't the entrance, return its distance. 3) The entrance itself never counts as an exit, even when it's on the border.",
    "O(R·C)", "O(R·C)",
    [([["+", "+", ".", "+"], [".", ".", ".", "+"], ["+", "+", "+", "."]], [1, 2]), ([["+", "+", "+"], [".", ".", "."], ["+", "+", "+"]], [1, 0]), ([[".", "+"]], [0, 0])],
    lambda r, big: _maze(r, 9 if big else r.randint(1, 6), 9 if big else r.randint(1, 6)), ["1 ≤ rows, cols ≤ 100", "the entrance is an empty cell"], PROD))


def _maze(r, R, C):
    m = [[r.choice("..+") for _ in range(C)] for _ in range(R)]
    i, j = r.randrange(R), r.randrange(C)
    m[i][j] = '.'
    return m, [i, j]


A(X("Minimum Knight Moves", "Medium", "Shortest paths", "min_knight_moves", "n: int; start: List[int]; target: List[int]", "int",
    "On an n × n chessboard, return the minimum number of knight moves from `start` [r, c] to `target` [r, c], or −1 if the target can't be reached (possible on very small boards).",
    '''
from collections import deque

def min_knight_moves(n, start, target):
    moves = ((1, 2), (2, 1), (-1, 2), (-2, 1), (1, -2), (2, -1), (-1, -2), (-2, -1))
    s, t = tuple(start), tuple(target)
    dist = {s: 0}
    q = deque([s])
    while q:
        x, y = q.popleft()
        if (x, y) == t:
            return dist[t]
        for dx, dy in moves:
            a, b = x + dx, y + dy
            if 0 <= a < n and 0 <= b < n and (a, b) not in dist:
                dist[(a, b)] = dist[(x, y)] + 1
                q.append((a, b))
    return -1
''', '''
def min_knight_moves(n, start, target):
    INF = 10 ** 9
    d = [[INF] * n for _ in range(n)]
    d[start[0]][start[1]] = 0
    changed = True
    while changed:
        changed = False
        for x in range(n):
            for y in range(n):
                if d[x][y] == INF:
                    continue
                for dx, dy in ((1, 2), (2, 1), (-1, 2), (-2, 1), (1, -2), (2, -1), (-1, -2), (-2, -1)):
                    a, b = x + dx, y + dy
                    if 0 <= a < n and 0 <= b < n and d[x][y] + 1 < d[a][b]:
                        d[a][b] = d[x][y] + 1
                        changed = True
    return d[target[0]][target[1]] if d[target[0]][target[1]] < INF else -1
''', "Squares are nodes and knight moves are edges; BFS gives the fewest moves.",
    "1) BFS from the start square. 2) From each square try the 8 knight moves that stay on the board. 3) The first time the target is popped, its distance is the minimum number of moves.",
    "O(n²)", "O(n²)",
    [(8, [0, 0], [7, 7]), (3, [0, 0], [1, 1]), (5, [2, 2], [2, 2]), (1, [0, 0], [0, 0])],
    lambda r, big: (lambda n: (n, [r.randrange(n), r.randrange(n)], [r.randrange(n), r.randrange(n)]))(20 if big else r.randint(1, 8)),
    ["1 ≤ n ≤ 300"], PROD + ["Goldman Sachs"]))

A(X("Word Ladder", "Medium", "Shortest paths", "ladder_length", "begin_word: str; end_word: str; word_list: List[str]", "int",
    "Transform `begin_word` into `end_word` by changing one letter at a time; every intermediate word (and end_word) must be in `word_list`. Return the number of words in the shortest transformation sequence (including both ends), or 0 if none exists.",
    '''
from collections import deque

def ladder_length(begin_word, end_word, word_list):
    words = set(word_list)
    if end_word not in words:
        return 0
    buckets = {}
    for w in words | {begin_word}:
        for i in range(len(w)):
            buckets.setdefault(w[:i] + '*' + w[i + 1:], []).append(w)
    dist = {begin_word: 1}
    q = deque([begin_word])
    while q:
        w = q.popleft()
        if w == end_word:
            return dist[w]
        for i in range(len(w)):
            for nxt in buckets[w[:i] + '*' + w[i + 1:]]:
                if nxt not in dist and nxt in words:
                    dist[nxt] = dist[w] + 1
                    q.append(nxt)
    return 0
''', '''
def ladder_length(begin_word, end_word, word_list):
    nodes = list(dict.fromkeys([begin_word] + word_list))
    if end_word not in word_list:
        return 0
    one = lambda a, b: len(a) == len(b) and sum(x != y for x, y in zip(a, b)) == 1
    INF = 10 ** 9
    d = {w: INF for w in nodes}
    d[begin_word] = 1
    for _ in range(len(nodes)):
        for a in nodes:
            for b in word_list:
                if d[a] < INF and one(a, b) and d[a] + 1 < d[b]:
                    d[b] = d[a] + 1
    return 0 if d[end_word] == INF else d[end_word]
''', "Words are nodes; words that differ by one letter are connected. BFS finds the shortest ladder.",
    "1) Group words by wildcard patterns (h*t, *ot, ...) so neighbours are found without comparing every pair. 2) BFS from begin_word, counting words. 3) Stop when end_word is reached; return 0 if it's not in the list or unreachable.",
    "O(N · L²)", "O(N · L²)",
    [("hit", "cog", ["hot", "dot", "dog", "lot", "log", "cog"]), ("hit", "cog", ["hot", "dot", "dog", "lot", "log"]), ("a", "c", ["a", "b", "c"])],
    lambda r, big: _ladder(r, big), ["1 ≤ word length ≤ 10", "all words have the same length, lowercase"], PROD + ["Meta", "LinkedIn"]))


def _ladder(r, big):
    L = 3
    alpha = "abcd"
    pool = list({"".join(r.choice(alpha) for _ in range(L)) for _ in range(40 if big else r.randint(3, 14))})
    b = "".join(r.choice(alpha) for _ in range(L))
    e = r.choice(pool)
    return b, e, pool


A(X("Count Sub Islands", "Medium", "Grid graphs", "count_sub_islands", "grid1: List[List[int]]; grid2: List[List[int]]", "int",
    "Two binary grids of the same size contain islands of 1s (4-directional). An island in grid2 is a sub-island if every one of its cells is also land in grid1. Return the number of sub-islands in grid2.",
    '''
def count_sub_islands(grid1, grid2):
    R, C = len(grid2), len(grid2[0])
    seen = [[False] * C for _ in range(R)]
    count = 0
    for i in range(R):
        for j in range(C):
            if grid2[i][j] == 1 and not seen[i][j]:
                seen[i][j] = True
                stack, ok = [(i, j)], True
                while stack:
                    x, y = stack.pop()
                    if grid1[x][y] == 0:
                        ok = False                  # keep flooding to mark the whole island
                    for a, b in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                        if 0 <= a < R and 0 <= b < C and grid2[a][b] == 1 and not seen[a][b]:
                            seen[a][b] = True
                            stack.append((a, b))
                count += ok
    return count
''', '''
def count_sub_islands(grid1, grid2):
    R, C = len(grid2), len(grid2[0])
    parent = {(i, j): (i, j) for i in range(R) for j in range(C) if grid2[i][j] == 1}
    def find(x):
        while parent[x] != x:
            x = parent[x]
        return x
    for (i, j) in list(parent):
        for a, b in ((i + 1, j), (i, j + 1)):
            if (a, b) in parent:
                parent[find((i, j))] = find((a, b))
    bad = {find(p) for p in parent if grid1[p[0]][p[1]] == 0}
    return len({find(p) for p in parent} - bad)
''', "Flood each island of grid2 and check that grid1 is land under every one of its cells.",
    "1) Flood each island in grid2. 2) If any of its cells is water in grid1, it isn't a sub-island — but finish the flood so it isn't revisited. 3) Count islands that passed.",
    "O(R·C)", "O(R·C)",
    [([[1, 1, 1, 0, 0], [0, 1, 1, 1, 1], [0, 0, 0, 0, 0], [1, 0, 0, 0, 0], [1, 1, 0, 1, 1]], [[1, 1, 1, 0, 0], [0, 0, 1, 1, 1], [0, 1, 0, 0, 0], [1, 0, 1, 1, 0], [0, 1, 0, 1, 0]]), ([[1]], [[1]]), ([[0]], [[1]])],
    lambda r, big: (lambda R, C: ([[r.choice([0, 1, 1]) for _ in range(C)] for _ in range(R)], [[r.choice([0, 1]) for _ in range(C)] for _ in range(R)]))(*( (25, 25) if big else (r.randint(1, 6), r.randint(1, 6)))),
    ["1 ≤ rows, cols ≤ 500"], PROD + ["Google"]))

A(X("All Paths From Source to Target", "Medium", "BFS / DFS", "all_paths_source_target", "graph: List[List[int]]", "List[List[int]]",
    "`graph` is a directed acyclic graph of n nodes: graph[i] lists the nodes reachable from i by one edge. Return every path from node 0 to node n − 1 (any order of paths).",
    '''
def all_paths_source_target(graph):
    target = len(graph) - 1
    out, path = [], [0]
    def dfs(x):
        if x == target:
            out.append(path[:])
            return
        for y in graph[x]:
            path.append(y)
            dfs(y)
            path.pop()
    dfs(0)
    return out
''', '''
from collections import deque

def all_paths_source_target(graph):
    target = len(graph) - 1
    out, q = [], deque([[0]])
    while q:
        p = q.popleft()
        if p[-1] == target:
            out.append(p)
            continue
        for y in graph[p[-1]]:
            q.append(p + [y])
    return out
''', "Backtracking DFS: extend the current path along every edge, record it when you hit the target.",
    "1) DFS from 0 with the current path. 2) At the target, save a copy of the path. 3) Otherwise extend along each edge and undo after the recursive call (backtrack). 4) No visited set is needed because the graph is acyclic.",
    "O(2^n · n)", "O(n)",
    [([[1, 2], [3], [3], []],), ([[4, 3, 1], [3, 2, 4], [3], [4], []],), ([[1], []],)],
    lambda r, big: (lambda n: ([sorted(r.sample(range(i + 1, n), r.randint(0, min(3, n - i - 1)))) for i in range(n)],))(10 if big else r.randint(2, 7)),
    ["2 ≤ n ≤ 15", "the graph is a DAG"], PROD, compare="unordered"))

A(X("Operations to Make the Network Connected", "Medium", "Union-find", "make_connected", "n: int; connections: List[List[int]]", "int",
    "There are `n` computers and a list of cables connections[i] = [a, b]. You may unplug any cable and plug it between any two computers. Return the minimum number of moves to connect all computers, or −1 if there aren't enough cables.",
    '''
def make_connected(n, connections):
    if len(connections) < n - 1:
        return -1
    parent = list(range(n))
    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x
    components = n
    for a, b in connections:
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[ra] = rb
            components -= 1
    return components - 1
''', '''
def make_connected(n, connections):
    adj = [[] for _ in range(n)]
    for a, b in connections:
        adj[a].append(b)
        adj[b].append(a)
    seen, comps = set(), 0
    for s in range(n):
        if s not in seen:
            comps += 1
            seen.add(s)
            stack = [s]
            while stack:
                for y in adj[stack.pop()]:
                    if y not in seen:
                        seen.add(y)
                        stack.append(y)
    spare = len(connections) - (n - comps)            # cables not needed to keep components connected
    return comps - 1 if spare >= comps - 1 else -1
''', "With c components you need c − 1 moves, and at least n − 1 cables in total.",
    "1) If there are fewer than n − 1 cables, connecting n computers is impossible. 2) Otherwise count components with union-find. 3) Each redundant cable (one inside a component that already is connected) can join two components, so the answer is components − 1.",
    "O(m α(n))", "O(n)",
    [(4, [[0, 1], [0, 2], [1, 2]]), (6, [[0, 1], [0, 2], [0, 3], [1, 2], [1, 3]]), (6, [[0, 1], [0, 2], [0, 3], [1, 2]]), (1, [])],
    lambda r, big: ug(r, big, dens=1.0), ["1 ≤ n ≤ 10^5"], PROD + ["Microsoft"]))

# Map descriptive subtopics onto the pattern list in _lib.SUBTOPICS (each pattern has a study guide).
_SUB = {"Representation": "BFS", "BFS / DFS": "DFS", "Connected components": "DFS", "Shortest paths": "Shortest path",
        "Bipartite graphs": "BFS", "Multi-source BFS": "BFS", "Cycle detection": "DFS", "Trees as graphs": "Topological sort",
        "Dijkstra": "Shortest path", "Bellman-Ford": "Shortest path", "Floyd-Warshall": "Shortest path", "0-1 BFS": "Shortest path",
        "Minimum spanning tree": "MST", "Bridges": "DFS", "Articulation points": "DFS", "Strongly connected components": "DFS",
        "DAG / memoised DFS": "DFS", "BFS on routes": "BFS", "BFS on states (bitmask)": "BFS", "Euler path": "DFS"}
_BY_TITLE = {"Find if Path Exists in Graph": "BFS", "BFS Traversal Order": "BFS", "Detect a Cycle in an Undirected Graph": "Union-find",
             "Count Connected Components": "Union-find", "Number of Provinces": "Union-find"}
for _v in ALL:
    _v["sub"] = _BY_TITLE.get(_v["title"], _SUB.get(_v["sub"], _v["sub"]))

# ---- END
FAMILIES = [Fam(f"graphs-{d.lower()}", variants=[v for v in ALL if v["diff"] == d], topic=T) for d in ("Basic", "Easy", "Medium")]
FAMILIES = [f for f in FAMILIES if f]
