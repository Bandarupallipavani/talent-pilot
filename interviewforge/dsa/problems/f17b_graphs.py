"""Graphs, part 2 (Hard, Advanced): weighted shortest paths, MST, bridges and articulation points, SCCs, ordering,
state-space BFS and Euler paths. Oracles use a different algorithm from the reference solution (Bellman-Ford vs Dijkstra,
Prim vs Kruskal, edge/vertex removal vs Tarjan, permutations vs Kahn, path enumeration vs DP)."""
from _fam import Fam
from f17_graphs import X, edges_u, edges_d, PROD, MIX

T = "Graphs"
ALL = []
A = ALL.append


def wedges_u(r, n, m, wlo=1, whi=9):
    return [[a, b, r.randint(wlo, whi)] for a, b in edges_u(r, n, m)]


def wedges_d(r, n, m, wlo=1, whi=9):
    return [[a, b, r.randint(wlo, whi)] for a, b in edges_d(r, n, m)]


def connected_u(r, n, extra):
    """Random connected undirected simple graph: a random tree plus `extra` more edges."""
    es = {frozenset((r.randint(0, i - 1), i)) for i in range(1, n)}
    tries = 0
    while len(es) < n - 1 + extra and tries < 500:
        tries += 1
        a, b = r.sample(range(n), 2) if n > 1 else (0, 0)
        if a != b:
            es.add(frozenset((a, b)))
    out = [sorted(e) for e in es]
    r.shuffle(out)
    return [e if r.random() < 0.5 else e[::-1] for e in out]


# ====================================================================== Hard
A(X("Network Delay Time", "Hard", "Dijkstra", "network_delay_time", "times: List[List[int]]; n: int; k: int", "int",
    "A network has `n` nodes labelled 1 … n. times[i] = [u, v, w] is a directed edge u → v taking w time (w ≥ 0). A signal is sent from node `k`. Return the time until every node has received it, or −1 if some node never does.",
    '''
import heapq

def network_delay_time(times, n, k):
    adj = [[] for _ in range(n + 1)]
    for u, v, w in times:
        adj[u].append((v, w))
    dist = {}
    heap = [(0, k)]
    while heap:
        d, x = heapq.heappop(heap)
        if x in dist:
            continue
        dist[x] = d
        for y, w in adj[x]:
            if y not in dist:
                heapq.heappush(heap, (d + w, y))
    return max(dist.values()) if len(dist) == n else -1
''', '''
def network_delay_time(times, n, k):
    INF = float("inf")
    d = [INF] * (n + 1)
    d[k] = 0
    for _ in range(n - 1):
        for u, v, w in times:
            if d[u] + w < d[v]:
                d[v] = d[u] + w
    worst = max(d[1:])
    return -1 if worst == INF else worst
''', "Shortest times from one source with non-negative weights: Dijkstra. The answer is the largest of them.",
    "1) Build an adjacency list. 2) Dijkstra from k with a min-heap of (time, node); the first time a node is popped its time is final. 3) If fewer than n nodes are finalised, some node is unreachable: −1. 4) Otherwise return the maximum shortest time.",
    "O((n + m) log n)", "O(n + m)",
    [([[2, 1, 1], [2, 3, 1], [3, 4, 1]], 4, 2), ([[1, 2, 1]], 2, 1), ([[1, 2, 1]], 2, 2), ([], 1, 1)],
    lambda r, big: (lambda n: ([[a + 1, b + 1, w] for a, b, w in wedges_d(r, n, n * 3 if big else r.randint(0, n * (n - 1)), 0, 9)], n, r.randint(1, n)))(60 if big else r.randint(1, 7)),
    ["1 ≤ n ≤ 100", "0 ≤ w ≤ 100", "no duplicate (u, v) pairs"], PROD + ["Uber"]))

A(X("Cheapest Flights Within K Stops", "Hard", "Bellman-Ford", "find_cheapest_price", "n: int; flights: List[List[int]]; src: int; dst: int; k: int", "int",
    "There are `n` cities and flights[i] = [from, to, price]. Return the cheapest price from `src` to `dst` using at most `k` stops (k + 1 flights), or −1 if there is no such route.",
    '''
def find_cheapest_price(n, flights, src, dst, k):
    INF = float("inf")
    cost = [INF] * n
    cost[src] = 0
    for _ in range(k + 1):              # round i allows paths with at most i flights
        nxt = cost[:]
        for u, v, p in flights:
            if cost[u] + p < nxt[v]:    # read from the previous round only
                nxt[v] = cost[u] + p
        cost = nxt
    return cost[dst] if cost[dst] < INF else -1
''', '''
def find_cheapest_price(n, flights, src, dst, k):
    adj = [[] for _ in range(n)]
    for u, v, p in flights:
        adj[u].append((v, p))
    best = [float("inf")]
    def dfs(x, spent, used, seen):
        if x == dst:
            best[0] = min(best[0], spent)
            return
        if used == k + 1:
            return
        for y, p in adj[x]:
            if y not in seen:
                seen.add(y)
                dfs(y, spent + p, used + 1, seen)
                seen.discard(y)
    dfs(src, 0, 0, {src})
    return best[0] if best[0] < float("inf") else -1
''', "Plain Dijkstra ignores the stop limit. Bellman-Ford run exactly k + 1 rounds counts flights naturally.",
    "1) cost[v] = cheapest price to v using at most i flights after round i. 2) In each round relax every flight, reading only the previous round's costs (copy the array) so a round never chains two flights. 3) After k + 1 rounds, cost[dst] is the answer. Dijkstra on (city, stops) states also works.",
    "O(k · m)", "O(n)",
    [(4, [[0, 1, 100], [1, 2, 100], [2, 0, 100], [1, 3, 600], [2, 3, 200]], 0, 3, 1), (3, [[0, 1, 100], [1, 2, 100], [0, 2, 500]], 0, 2, 1), (3, [[0, 1, 100], [1, 2, 100], [0, 2, 500]], 0, 2, 0), (2, [], 0, 1, 1)],
    lambda r, big: (lambda n: (n, wedges_d(r, n, r.randint(0, n * (n - 1)), 1, 20), r.randrange(n), r.randrange(n), r.randint(0, 3)))(8 if big else r.randint(2, 6)),
    ["1 ≤ n ≤ 100", "0 ≤ k < n", "src ≠ dst is not required"], PROD + ["Microsoft", "MakeMyTrip"]))

A(X("Path With Minimum Effort", "Hard", "Dijkstra", "minimum_effort_path", "heights: List[List[int]]", "int",
    "You walk from the top-left to the bottom-right cell of `heights`, moving up, down, left or right. A route's effort is the largest absolute height difference between two consecutive cells on it. Return the minimum effort.",
    '''
import heapq

def minimum_effort_path(heights):
    R, C = len(heights), len(heights[0])
    best = [[float("inf")] * C for _ in range(R)]
    best[0][0] = 0
    heap = [(0, 0, 0)]
    while heap:
        e, x, y = heapq.heappop(heap)
        if (x, y) == (R - 1, C - 1):
            return e
        if e > best[x][y]:
            continue
        for a, b in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if 0 <= a < R and 0 <= b < C:
                ne = max(e, abs(heights[a][b] - heights[x][y]))
                if ne < best[a][b]:
                    best[a][b] = ne
                    heapq.heappush(heap, (ne, a, b))
    return 0
''', '''
def minimum_effort_path(heights):
    R, C = len(heights), len(heights[0])
    def ok(limit):
        seen, stack = {(0, 0)}, [(0, 0)]
        while stack:
            x, y = stack.pop()
            for a, b in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                if 0 <= a < R and 0 <= b < C and (a, b) not in seen and abs(heights[a][b] - heights[x][y]) <= limit:
                    seen.add((a, b))
                    stack.append((a, b))
        return (R - 1, C - 1) in seen
    for limit in sorted({0} | {abs(heights[i][j] - heights[a][b]) for i in range(R) for j in range(C)
                               for a, b in ((i + 1, j), (i, j + 1)) if a < R and b < C}):
        if ok(limit):
            return limit
''', "Dijkstra where a path's cost is the maximum step instead of the sum.",
    "1) best[cell] = smallest effort found so far to reach it. 2) Pop the cell with the smallest effort; moving to a neighbour costs max(current effort, height difference). 3) The first time the target is popped, its effort is minimal. Binary search on the effort plus BFS is an alternative.",
    "O(R·C log(R·C))", "O(R·C)",
    [([[1, 2, 2], [3, 8, 2], [5, 3, 5]],), ([[1, 2, 3], [3, 8, 4], [5, 3, 5]],), ([[1, 2, 1, 1, 1], [1, 2, 1, 2, 1], [1, 2, 1, 2, 1], [1, 2, 1, 2, 1], [1, 1, 1, 2, 1]],), ([[7]],)],
    lambda r, big: ([[r.randint(1, 20) for _ in range(c)] for c in [12 if big else r.randint(1, 5)] for _ in range(12 if big else r.randint(1, 5))],),
    ["1 ≤ rows, cols ≤ 100", "1 ≤ heights[i][j] ≤ 10^6"], PROD + ["Google"]))

A(X("Swim in Rising Water", "Hard", "Dijkstra", "swim_in_water", "grid: List[List[int]]", "int",
    "`grid` is an n × n permutation of 0 … n²−1 giving each cell's elevation. At time t the water depth everywhere is t, and you can swim between adjacent cells (4 directions) if both elevations are ≤ t. Return the least time at which you can swim from the top-left to the bottom-right.",
    '''
import heapq

def swim_in_water(grid):
    n = len(grid)
    seen = {(0, 0)}
    heap = [(grid[0][0], 0, 0)]
    t = 0
    while heap:
        h, x, y = heapq.heappop(heap)
        t = max(t, h)                       # the highest cell on the best path so far
        if (x, y) == (n - 1, n - 1):
            return t
        for a, b in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if 0 <= a < n and 0 <= b < n and (a, b) not in seen:
                seen.add((a, b))
                heapq.heappush(heap, (grid[a][b], a, b))
    return t
''', '''
def swim_in_water(grid):
    n = len(grid)
    for t in range(n * n):
        if grid[0][0] > t:
            continue
        seen, stack = {(0, 0)}, [(0, 0)]
        while stack:
            x, y = stack.pop()
            for a, b in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                if 0 <= a < n and 0 <= b < n and (a, b) not in seen and grid[a][b] <= t:
                    seen.add((a, b))
                    stack.append((a, b))
        if (n - 1, n - 1) in seen:
            return t
''', "The answer is the smallest possible maximum elevation along a path: expand the lowest reachable cell first.",
    "1) Keep a min-heap of frontier cells keyed by elevation. 2) Always expand the lowest one; track the highest elevation popped so far. 3) When the target is popped, that maximum is the earliest time the path is open.",
    "O(n² log n)", "O(n²)",
    [([[0, 2], [1, 3]],), ([[0, 1, 2, 3, 4], [24, 23, 22, 21, 5], [12, 13, 14, 15, 16], [11, 17, 18, 19, 20], [10, 9, 8, 7, 6]],), ([[0]],)],
    lambda r, big: (lambda n: (lambda v: ([v[i * n:(i + 1) * n] for i in range(n)],))(r.sample(range(n * n), n * n)))(9 if big else r.randint(1, 5)),
    ["1 ≤ n ≤ 50", "values are a permutation of 0 … n²−1"], PROD + ["Google"]))

A(X("Min Cost to Connect All Points", "Hard", "Minimum spanning tree", "min_cost_connect_points", "points: List[List[int]]", "int",
    "Given distinct points [x, y], connecting two points costs their Manhattan distance |x1 − x2| + |y1 − y2|. Return the minimum total cost to connect all points (so there is exactly one path between any two).",
    '''
def min_cost_connect_points(points):
    n = len(points)
    INF = float("inf")
    dist = [INF] * n               # cheapest edge from each point to the growing tree (Prim, O(n²))
    dist[0] = 0
    used = [False] * n
    total = 0
    for _ in range(n):
        u = min((i for i in range(n) if not used[i]), key=lambda i: dist[i])
        used[u] = True
        total += dist[u]
        for v in range(n):
            if not used[v]:
                d = abs(points[u][0] - points[v][0]) + abs(points[u][1] - points[v][1])
                if d < dist[v]:
                    dist[v] = d
    return total
''', '''
def min_cost_connect_points(points):
    n = len(points)
    es = sorted((abs(points[i][0] - points[j][0]) + abs(points[i][1] - points[j][1]), i, j)
                for i in range(n) for j in range(i + 1, n))
    parent = list(range(n))
    def find(x):
        while parent[x] != x:
            x = parent[x]
        return x
    total = 0
    for w, i, j in es:                 # Kruskal
        a, b = find(i), find(j)
        if a != b:
            parent[a] = b
            total += w
    return total
''', "It's a minimum spanning tree on the complete graph; Prim's O(n²) version fits dense graphs best.",
    "1) Every pair of points is an edge, so the graph is dense (n² edges). 2) Prim: keep, for each point outside the tree, the cheapest edge into the tree. 3) Repeatedly add the closest outside point and update the others. O(n²) without a heap beats sorting n² edges for Kruskal.",
    "O(n²)", "O(n)",
    [([[0, 0], [2, 2], [3, 10], [5, 2], [7, 0]],), ([[3, 12], [-2, 5], [-4, 1]],), ([[0, 0]],)],
    lambda r, big: ([list(p) for p in r.sample([(x, y) for x in range(-15, 16) for y in range(-15, 16)], 60 if big else r.randint(1, 8))],),
    ["1 ≤ n ≤ 1000", "−10^6 ≤ x, y ≤ 10^6", "points are distinct"], PROD + ["Microsoft"]))

A(X("Minimum Spanning Tree Weight", "Hard", "Minimum spanning tree", "mst_weight", "n: int; edges: List[List[int]]", "int",
    "An undirected weighted graph has `n` nodes and edges [u, v, w]. Return the total weight of a minimum spanning tree, or −1 if the graph is not connected.",
    '''
def mst_weight(n, edges):
    parent = list(range(n))
    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x
    total = used = 0
    for u, v, w in sorted(edges, key=lambda e: e[2]):     # Kruskal
        a, b = find(u), find(v)
        if a != b:
            parent[a] = b
            total += w
            used += 1
    return total if used == n - 1 else -1
''', '''
import heapq

def mst_weight(n, edges):
    adj = [[] for _ in range(n)]
    for u, v, w in edges:
        adj[u].append((w, v))
        adj[v].append((w, u))
    seen, total, heap = set(), 0, [(0, 0)]          # Prim
    while heap:
        w, x = heapq.heappop(heap)
        if x in seen:
            continue
        seen.add(x)
        total += w
        for e in adj[x]:
            if e[1] not in seen:
                heapq.heappush(heap, e)
    return total if len(seen) == n else -1
''', "Kruskal: take edges from lightest to heaviest, skipping any that would close a cycle.",
    "1) Sort edges by weight. 2) Use union-find to add an edge only if it joins two different components. 3) An MST of a connected graph has exactly n − 1 edges; fewer means the graph is disconnected, so return −1.",
    "O(m log m)", "O(n)",
    [(4, [[0, 1, 1], [1, 2, 2], [2, 3, 1], [0, 3, 4], [0, 2, 3]]), (3, [[0, 1, 5]]), (1, []), (3, [[0, 1, 2], [1, 2, 2], [0, 2, 2]])],
    lambda r, big: (lambda n: (n, wedges_u(r, n, int(n * 1.5) if big else r.randint(0, n * (n - 1) // 2), 1, 15)))(60 if big else r.randint(1, 7)),
    ["1 ≤ n ≤ 10^4", "1 ≤ w ≤ 10^4"], PROD + ["Cisco"]))

A(X("Critical Connections in a Network", "Hard", "Bridges", "critical_connections", "n: int; connections: List[List[int]]", "List[List[int]]",
    "A connected undirected network has `n` servers and cables `connections`. A critical connection is a cable whose removal disconnects some servers (a bridge). Return all critical connections as [a, b] with a < b, sorted.",
    '''
def critical_connections(n, connections):
    adj = [[] for _ in range(n)]
    for i, (u, v) in enumerate(connections):
        adj[u].append((v, i))
        adj[v].append((u, i))
    disc = [-1] * n
    low = [0] * n
    out, timer = [], 0
    for s in range(n):
        if disc[s] != -1:
            continue
        disc[s] = low[s] = timer; timer += 1
        stack = [(s, -1, 0)]                 # (node, edge id used to enter it, next neighbour index)
        while stack:
            x, pe, i = stack.pop()
            if i < len(adj[x]):
                stack.append((x, pe, i + 1))
                y, eid = adj[x][i]
                if eid == pe:
                    continue
                if disc[y] == -1:
                    disc[y] = low[y] = timer; timer += 1
                    stack.append((y, eid, 0))
                else:
                    low[x] = min(low[x], disc[y])
            elif stack:
                p = stack[-1][0]
                low[p] = min(low[p], low[x])
                if low[x] > disc[p]:
                    out.append(sorted((p, x)))
    return sorted(out)
''', '''
def critical_connections(n, connections):
    def comps(es):
        parent = list(range(n))
        def find(x):
            while parent[x] != x:
                x = parent[x]
            return x
        for u, v in es:
            parent[find(u)] = find(v)
        return len({find(i) for i in range(n)})
    base = comps(connections)
    return sorted(sorted(e) for i, e in enumerate(connections) if comps(connections[:i] + connections[i + 1:]) > base)
''', "Tarjan's bridge algorithm: edge (p, x) is a bridge if nothing in x's DFS subtree can reach p or above without it.",
    "1) DFS, recording each node's discovery time disc and low = the earliest discovery time reachable from its subtree using at most one back edge. 2) Ignore the tree edge you came in on (track it by edge id, not parent node). 3) After finishing child x of p, update low[p]; if low[x] > disc[p], the edge p–x is a bridge. 4) The iterative form avoids recursion limits on large inputs.",
    "O(n + m)", "O(n + m)",
    [(4, [[0, 1], [1, 2], [2, 0], [1, 3]]), (2, [[0, 1]]), (5, [[0, 1], [1, 2], [2, 3], [3, 4], [4, 0]]), (6, [[0, 1], [1, 2], [2, 0], [2, 3], [3, 4], [4, 5], [5, 3]])],
    lambda r, big: (lambda n: (n, connected_u(r, n, n // 3 if big else r.randint(0, n))))(60 if big else r.randint(2, 8)),
    ["2 ≤ n ≤ 10^5", "the network is connected, no repeated cables"], PROD + ["Amazon", "Meta"]))

A(X("Articulation Points", "Hard", "Articulation points", "articulation_points", "n: int; edges: List[List[int]]", "List[int]",
    "In a connected undirected graph with `n` nodes, an articulation point is a node whose removal (with its edges) disconnects the remaining graph. Return all articulation points in increasing order.",
    '''
def articulation_points(n, edges):
    adj = [[] for _ in range(n)]
    for u, v in edges:
        adj[u].append(v)
        adj[v].append(u)
    disc = [-1] * n
    low = [0] * n
    cut = set()
    timer = 0
    disc[0] = low[0] = timer; timer += 1
    root_children = 0
    stack = [(0, -1, 0)]
    while stack:
        x, parent, i = stack.pop()
        if i < len(adj[x]):
            stack.append((x, parent, i + 1))
            y = adj[x][i]
            if y == parent:
                continue
            if disc[y] == -1:
                disc[y] = low[y] = timer; timer += 1
                if x == 0:
                    root_children += 1
                stack.append((y, x, 0))
            else:
                low[x] = min(low[x], disc[y])
        elif stack:
            p = stack[-1][0]
            low[p] = min(low[p], low[x])
            if p != 0 and low[x] >= disc[p]:
                cut.add(p)
    if root_children > 1:
        cut.add(0)
    return sorted(cut)
''', '''
def articulation_points(n, edges):
    def connected_without(skip):
        nodes = [i for i in range(n) if i != skip]
        if not nodes:
            return True
        adj = {i: [] for i in nodes}
        for u, v in edges:
            if skip not in (u, v):
                adj[u].append(v)
                adj[v].append(u)
        seen, stack = {nodes[0]}, [nodes[0]]
        while stack:
            for y in adj[stack.pop()]:
                if y not in seen:
                    seen.add(y)
                    stack.append(y)
        return len(seen) == len(nodes)
    return [v for v in range(n) if not connected_without(v)]
''', "Tarjan again: a non-root node p is a cut vertex if some child's subtree can't reach above p; the root is one if it has 2+ DFS children.",
    "1) DFS computing disc and low as for bridges. 2) For a non-root p with child x: if low[x] ≥ disc[p], removing p cuts x's subtree off. 3) The root is a cut vertex only if it has more than one DFS child. 4) Note ≥ here versus > for bridges.",
    "O(n + m)", "O(n)",
    [(5, [[0, 1], [1, 2], [2, 0], [1, 3], [3, 4]]), (3, [[0, 1], [1, 2], [2, 0]]), (1, []), (4, [[0, 1], [1, 2], [2, 3]])],
    lambda r, big: (lambda n: (n, connected_u(r, n, n // 3 if big else r.randint(0, n))))(50 if big else r.randint(1, 8)),
    ["1 ≤ n ≤ 10^4", "the graph is connected, simple"], PROD + ["Google"]))

A(X("Count Strongly Connected Components", "Hard", "Strongly connected components", "count_scc", "n: int; edges: List[List[int]]", "int",
    "In a directed graph with `n` nodes and edges u → v, a strongly connected component is a maximal set of nodes where every node can reach every other. Return the number of SCCs.",
    '''
def count_scc(n, edges):
    adj = [[] for _ in range(n)]
    radj = [[] for _ in range(n)]
    for u, v in edges:
        adj[u].append(v)
        radj[v].append(u)
    order, seen = [], [False] * n
    for s in range(n):                        # pass 1: finishing order (iterative DFS)
        if seen[s]:
            continue
        seen[s] = True
        stack = [(s, 0)]
        while stack:
            x, i = stack.pop()
            if i < len(adj[x]):
                stack.append((x, i + 1))
                y = adj[x][i]
                if not seen[y]:
                    seen[y] = True
                    stack.append((y, 0))
            else:
                order.append(x)
    comp = [-1] * n
    count = 0
    for s in reversed(order):                 # pass 2: DFS on the reversed graph
        if comp[s] != -1:
            continue
        comp[s] = count
        stack = [s]
        while stack:
            x = stack.pop()
            for y in radj[x]:
                if comp[y] == -1:
                    comp[y] = count
                    stack.append(y)
        count += 1
    return count
''', '''
def count_scc(n, edges):
    reach = [[i == j for j in range(n)] for i in range(n)]
    for u, v in edges:
        reach[u][v] = True
    for k in range(n):
        for i in range(n):
            if reach[i][k]:
                for j in range(n):
                    if reach[k][j]:
                        reach[i][j] = True
    return len({frozenset(j for j in range(n) if reach[i][j] and reach[j][i]) for i in range(n)})
''', "Kosaraju: finish order on the graph, then DFS on the reversed graph in reverse finish order.",
    "1) DFS the graph and record nodes as they finish. 2) Reverse every edge. 3) Take nodes in reverse finishing order; each DFS on the reversed graph from an unassigned node collects exactly one SCC. 4) Tarjan's single-pass algorithm with low-links is the common alternative.",
    "O(n + m)", "O(n + m)",
    [(5, [[1, 0], [0, 2], [2, 1], [0, 3], [3, 4]]), (3, [[0, 1], [1, 2], [2, 0]]), (3, []), (4, [[0, 1], [1, 0], [2, 3]])],
    lambda r, big: (lambda n: (n, edges_d(r, n, int(n * 1.3) if big else r.randint(0, n * (n - 1)))))(50 if big else r.randint(1, 7)),
    ["1 ≤ n ≤ 10^5"], PROD + ["Google"]))

A(X("Alien Dictionary", "Hard", "Topological sort", "alien_order", "words: List[str]", "str",
    "`words` is sorted lexicographically by the rules of an alien language that uses English lowercase letters in an unknown order. Return the lexicographically smallest string (in normal English order) containing each distinct letter in `words` exactly once, ordered by an alien alphabet consistent with the sorting. Return an empty string if no ordering is consistent.",
    '''
import heapq

def alien_order(words):
    letters = sorted({c for w in words for c in w})
    adj = {c: set() for c in letters}
    indeg = {c: 0 for c in letters}
    for a, b in zip(words, words[1:]):
        for x, y in zip(a, b):
            if x != y:
                if y not in adj[x]:
                    adj[x].add(y)
                    indeg[y] += 1
                break
        else:
            if len(a) > len(b):          # "abc" before "ab" can never be sorted
                return ""
    heap = [c for c in letters if indeg[c] == 0]
    heapq.heapify(heap)
    out = []
    while heap:
        c = heapq.heappop(heap)
        out.append(c)
        for d in adj[c]:
            indeg[d] -= 1
            if indeg[d] == 0:
                heapq.heappush(heap, d)
    return "".join(out) if len(out) == len(letters) else ""
''', '''
from itertools import permutations

def alien_order(words):
    letters = sorted({c for w in words for c in w})
    for p in permutations(letters):                     # lexicographic order
        rank = {c: i for i, c in enumerate(p)}
        keys = [[rank[c] for c in w] for w in words]
        if all(keys[i] <= keys[i + 1] for i in range(len(keys) - 1)):
            return "".join(p)
    return ""
''', "Each adjacent pair of words gives at most one ordering rule (their first differing letters); topologically sort the letters.",
    "1) Compare neighbouring words; the first position where they differ gives an edge x → y. 2) If a word is followed by its own proper prefix, no order works: return an empty string. 3) Kahn's algorithm with a min-heap gives the smallest valid order. 4) If a cycle remains, return an empty string.",
    "O(total characters + 26 log 26)", "O(26²)",
    [(["wrt", "wrf", "er", "ett", "rftt"],), (["z", "x"],), (["z", "x", "z"],), (["abc", "ab"],), (["ab", "adc"],)],
    lambda r, big: _alien(r, big), ["1 ≤ len(words) ≤ 100", "1 ≤ len(word) ≤ 100"], PROD + ["Airbnb", "Meta"]))


def _alien(r, big):
    alpha = r.sample("abcdef", r.randint(2, 6) if not big else 6)
    rank = {c: i for i, c in enumerate(alpha)}
    words = ["".join(r.choice(alpha) for _ in range(r.randint(1, 4))) for _ in range(12 if big else r.randint(1, 6))]
    words.sort(key=lambda w: [rank[c] for c in w])
    if r.random() < 0.3 and len(words) > 1:
        i = r.randrange(len(words) - 1)
        words[i], words[i + 1] = words[i + 1], words[i]
    return (words,)


A(X("Longest Increasing Path in a Matrix", "Hard", "DAG / memoised DFS", "longest_increasing_path", "matrix: List[List[int]]", "int",
    "Return the length (number of cells) of the longest strictly increasing path in `matrix`, moving up, down, left or right.",
    '''
def longest_increasing_path(matrix):
    R, C = len(matrix), len(matrix[0])
    memo = {}
    def best(x, y):
        if (x, y) not in memo:
            memo[(x, y)] = 1 + max([best(a, b) for a, b in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1))
                                    if 0 <= a < R and 0 <= b < C and matrix[a][b] > matrix[x][y]], default=0)
        return memo[(x, y)]
    return max(best(i, j) for i in range(R) for j in range(C))
''', '''
def longest_increasing_path(matrix):
    R, C = len(matrix), len(matrix[0])
    cells = sorted(((matrix[i][j], i, j) for i in range(R) for j in range(C)), reverse=True)
    dp = [[1] * C for _ in range(R)]
    for v, x, y in cells:                    # higher cells are finished before lower ones
        for a, b in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if 0 <= a < R and 0 <= b < C and matrix[a][b] > v:
                dp[x][y] = max(dp[x][y], dp[a][b] + 1)
    return max(max(row) for row in dp)
''', "Strictly increasing moves can never cycle, so the grid is a DAG: memoise the longest path starting at each cell.",
    "1) best(cell) = 1 + max best(neighbour) over strictly larger neighbours. 2) Because values strictly increase, there are no cycles, so memoisation is safe. 3) Each cell is computed once: O(R·C). Processing cells from highest to lowest value is an equivalent bottom-up order.",
    "O(R·C)", "O(R·C)",
    [([[9, 9, 4], [6, 6, 8], [2, 1, 1]],), ([[3, 4, 5], [3, 2, 6], [2, 2, 1]],), ([[1]],)],
    lambda r, big: ([[r.randint(0, 9) for _ in range(c)] for c in [12 if big else r.randint(1, 5)] for _ in range(12 if big else r.randint(1, 5))],),
    ["1 ≤ rows, cols ≤ 200"], PROD + ["Google", "Meta"]))

A(X("Shortest Paths With Negative Edges", "Hard", "Bellman-Ford", "bellman_ford", "n: int; edges: List[List[int]]; src: int", "List[Optional[int]]",
    "A directed graph has `n` nodes and weighted edges [u, v, w], where w may be negative. Return the shortest distance from `src` to every node (None for unreachable nodes). If a negative-weight cycle is reachable from src, return an empty list.",
    '''
def bellman_ford(n, edges, src):
    INF = float("inf")
    d = [INF] * n
    d[src] = 0
    for _ in range(n - 1):
        changed = False
        for u, v, w in edges:
            if d[u] != INF and d[u] + w < d[v]:
                d[v] = d[u] + w
                changed = True
        if not changed:
            break
    for u, v, w in edges:                    # one more round: any improvement means a negative cycle
        if d[u] != INF and d[u] + w < d[v]:
            return []
    return [None if x == INF else x for x in d]
''', '''
def bellman_ford(n, edges, src):
    INF = float("inf")
    d = [[0 if i == j else INF for j in range(n)] for i in range(n)]
    for u, v, w in edges:
        d[u][v] = min(d[u][v], w)
    for k in range(n):
        for i in range(n):
            for j in range(n):
                if d[i][k] + d[k][j] < d[i][j]:
                    d[i][j] = d[i][k] + d[k][j]
    if any(d[src][k] < INF and d[k][k] < 0 for k in range(n)):
        return []
    return [None if d[src][j] == INF else d[src][j] for j in range(n)]
''', "Bellman-Ford: n − 1 rounds of relaxing every edge, then one more round to detect a negative cycle.",
    "1) A shortest simple path has at most n − 1 edges, so n − 1 rounds of relaxing all edges find every shortest distance. 2) If any edge can still be relaxed in an extra round, a negative cycle is reachable. 3) Dijkstra is wrong with negative edges because a finalised node can later get cheaper.",
    "O(n · m)", "O(n)",
    [(4, [[0, 1, 4], [0, 2, 5], [1, 2, -3], [2, 3, 2]], 0), (3, [[0, 1, 1], [1, 2, -2], [2, 1, 1]], 0), (3, [[1, 2, -5], [2, 1, 1]], 0), (1, [], 0)],
    lambda r, big: (lambda n: (n, wedges_d(r, n, n * 2 if big else r.randint(0, n * (n - 1)), -3, 9), r.randrange(n)))(30 if big else r.randint(1, 6)),
    ["1 ≤ n ≤ 500", "−10^4 ≤ w ≤ 10^4"], PROD + ["Goldman Sachs"]))

A(X("Number of Ways to Arrive at Destination", "Hard", "Dijkstra", "count_paths", "n: int; roads: List[List[int]]", "int",
    "A city has `n` intersections (0 … n−1) and two-way roads [u, v, time] with positive times. Return the number of different shortest-time routes from 0 to n − 1, modulo 10^9 + 7.",
    '''
import heapq

def count_paths(n, roads):
    MOD = 10 ** 9 + 7
    adj = [[] for _ in range(n)]
    for u, v, t in roads:
        adj[u].append((v, t))
        adj[v].append((u, t))
    dist = [float("inf")] * n
    ways = [0] * n
    dist[0], ways[0] = 0, 1
    heap = [(0, 0)]
    while heap:
        d, x = heapq.heappop(heap)
        if d > dist[x]:
            continue
        for y, t in adj[x]:
            if d + t < dist[y]:
                dist[y], ways[y] = d + t, ways[x]
                heapq.heappush(heap, (dist[y], y))
            elif d + t == dist[y]:
                ways[y] = (ways[y] + ways[x]) % MOD
    return ways[n - 1]
''', '''
def count_paths(n, roads):
    adj = [[] for _ in range(n)]
    for u, v, t in roads:
        adj[u].append((v, t))
        adj[v].append((u, t))
    lengths = []
    def dfs(x, total, seen):
        if x == n - 1:
            lengths.append(total)
            return
        for y, t in adj[x]:
            if y not in seen:
                seen.add(y)
                dfs(y, total + t, seen)
                seen.discard(y)
    dfs(0, 0, {0})
    return lengths.count(min(lengths)) % (10 ** 9 + 7) if lengths else 0
''', "Run Dijkstra and, alongside each distance, count how many shortest routes reach it.",
    "1) ways[0] = 1. 2) When relaxing x → y: a strictly shorter distance resets ways[y] to ways[x]; an equal distance adds ways[x]. 3) Because nodes are finalised in distance order, ways[x] is final before x relaxes its neighbours. 4) Take everything modulo 10^9 + 7.",
    "O((n + m) log n)", "O(n + m)",
    [(7, [[0, 6, 7], [0, 1, 2], [1, 2, 3], [1, 3, 3], [6, 3, 3], [3, 5, 1], [6, 5, 1], [2, 5, 1], [0, 4, 5], [4, 6, 2]]), (2, [[1, 0, 10]]), (1, []), (4, [[0, 1, 1], [0, 2, 1], [1, 3, 1], [2, 3, 1]])],
    lambda r, big: (lambda n: (n, [[a, b, w] for a, b, w in (lambda es: es)(_conn_w(r, n))]))(9 if big else r.randint(1, 7)),
    ["1 ≤ n ≤ 200", "the graph is connected", "1 ≤ time ≤ 10^9"], PROD + ["Google"]))


def _conn_w(r, n):
    return [[a, b, r.randint(1, 3)] for a, b in connected_u(r, n, r.randint(0, n))] if n > 1 else []


# ====================================================================== Advanced
A(X("City With the Fewest Reachable Neighbours", "Advanced", "Floyd-Warshall", "find_the_city", "n: int; edges: List[List[int]]; distance_threshold: int", "int",
    "There are `n` cities and weighted two-way roads [u, v, w]. For each city count the other cities reachable with total distance ≤ `distance_threshold`. Return the city with the smallest count; on a tie return the city with the greatest label.",
    '''
def find_the_city(n, edges, distance_threshold):
    INF = float("inf")
    d = [[0 if i == j else INF for j in range(n)] for i in range(n)]
    for u, v, w in edges:
        d[u][v] = d[v][u] = min(d[u][v], w)
    for k in range(n):                       # Floyd-Warshall: all pairs
        for i in range(n):
            for j in range(n):
                if d[i][k] + d[k][j] < d[i][j]:
                    d[i][j] = d[i][k] + d[k][j]
    best, ans = INF, -1
    for i in range(n):
        c = sum(1 for j in range(n) if j != i and d[i][j] <= distance_threshold)
        if c <= best:                        # <= so later (larger) labels win ties
            best, ans = c, i
    return ans
''', '''
import heapq

def find_the_city(n, edges, distance_threshold):
    adj = [[] for _ in range(n)]
    for u, v, w in edges:
        adj[u].append((v, w))
        adj[v].append((u, w))
    def reach(s):
        dist = {}
        heap = [(0, s)]
        while heap:
            d, x = heapq.heappop(heap)
            if x in dist or d > distance_threshold:
                continue
            dist[x] = d
            for y, w in adj[x]:
                if y not in dist:
                    heapq.heappush(heap, (d + w, y))
        return len(dist) - 1
    counts = [reach(i) for i in range(n)]
    m = min(counts)
    return max(i for i in range(n) if counts[i] == m)
''', "You need distances between all pairs: Floyd-Warshall in O(n³) is simplest for small n.",
    "1) Initialise d with direct road lengths. 2) For each intermediate city k, try improving every i → j route via k. 3) For each city count others within the threshold. 4) Iterate in increasing label with ≤ so the largest label wins ties.",
    "O(n³)", "O(n²)",
    [(4, [[0, 1, 3], [1, 2, 1], [1, 3, 4], [2, 3, 1]], 4), (5, [[0, 1, 2], [0, 4, 8], [1, 2, 3], [1, 4, 2], [2, 3, 1], [3, 4, 1]], 2), (2, [], 5)],
    lambda r, big: (lambda n: (n, wedges_u(r, n, n * 2 if big else r.randint(0, n * (n - 1) // 2), 1, 9), r.randint(1, 12)))(40 if big else r.randint(2, 7)),
    ["2 ≤ n ≤ 100", "1 ≤ w, threshold ≤ 10^4"], PROD + ["Uber"]))

A(X("Bus Routes", "Advanced", "BFS on routes", "num_buses_to_destination", "routes: List[List[int]]; source: int; target: int", "int",
    "routes[i] is the list of stops bus i visits in a loop. Starting at stop `source` (not on a bus), return the fewest buses you must take to reach stop `target`, or −1 if it's impossible.",
    '''
from collections import deque

def num_buses_to_destination(routes, source, target):
    if source == target:
        return 0
    by_stop = {}
    for i, route in enumerate(routes):
        for s in route:
            by_stop.setdefault(s, []).append(i)
    used_bus, seen_stop = set(), {source}
    q = deque([(source, 0)])
    while q:
        stop, buses = q.popleft()
        for b in by_stop.get(stop, []):
            if b in used_bus:
                continue
            used_bus.add(b)                     # each bus is expanded once
            for nxt in routes[b]:
                if nxt == target:
                    return buses + 1
                if nxt not in seen_stop:
                    seen_stop.add(nxt)
                    q.append((nxt, buses + 1))
    return -1
''', '''
def num_buses_to_destination(routes, source, target):
    INF = 10 ** 9
    stops = {s for r in routes for s in r} | {source, target}
    d = {s: INF for s in stops}
    d[source] = 0
    for _ in range(len(routes) + 1):            # each round lets one more bus be taken
        nd = dict(d)
        for r in routes:
            best = min(d[s] for s in r)
            for s in r:
                nd[s] = min(nd[s], best + 1)
        d = nd
    return d[target] if d[target] < INF else -1
''', "BFS where one step is one bus ride: from a stop you can reach every stop of every bus that serves it.",
    "1) Map each stop to the buses serving it. 2) BFS over stops; from a stop, board each unused bus and enqueue all its stops with count + 1. 3) Mark buses as used so each route is scanned once — otherwise large routes make it quadratic. 4) source == target needs 0 buses.",
    "O(total stops in routes)", "O(total stops in routes)",
    [([[1, 2, 7], [3, 6, 7]], 1, 6), ([[7, 12], [4, 5, 15], [6], [15, 19], [9, 12, 13]], 15, 12), ([[1, 2]], 3, 3), ([[1, 2]], 1, 3)],
    lambda r, big: (lambda k: ([sorted(r.sample(range(12), r.randint(1, 4))) for _ in range(k)], r.randrange(12), r.randrange(12)))(20 if big else r.randint(1, 6)),
    ["1 ≤ routes.length ≤ 500", "stops in a route are distinct"], PROD + ["Uber", "Google"]))

A(X("Shortest Path Visiting All Nodes", "Advanced", "BFS on states (bitmask)", "shortest_path_length_all", "graph: List[List[int]]", "int",
    "`graph` is a connected undirected graph given as adjacency lists (graph[i] = neighbours of i). Return the length of the shortest walk that visits every node at least once; you may start and end anywhere and revisit nodes and edges.",
    '''
from collections import deque

def shortest_path_length_all(graph):
    n = len(graph)
    full = (1 << n) - 1
    q = deque((i, 1 << i) for i in range(n))     # start from every node at once
    dist = {(i, 1 << i): 0 for i in range(n)}
    while q:
        x, mask = q.popleft()
        if mask == full:
            return dist[(x, mask)]
        for y in graph[x]:
            state = (y, mask | (1 << y))
            if state not in dist:
                dist[state] = dist[(x, mask)] + 1
                q.append(state)
    return 0
''', '''
from collections import deque
from itertools import permutations

def shortest_path_length_all(graph):
    n = len(graph)
    def bfs(s):
        d = [-1] * n
        d[s] = 0
        q = deque([s])
        while q:
            x = q.popleft()
            for y in graph[x]:
                if d[y] < 0:
                    d[y] = d[x] + 1
                    q.append(y)
        return d
    D = [bfs(i) for i in range(n)]
    return min(sum(D[p[i]][p[i + 1]] for i in range(n - 1)) for p in permutations(range(n)))
''', "The state is (current node, set of visited nodes); BFS over these states from every start node at once.",
    "1) Encode visited nodes as a bitmask. 2) Start BFS from all (i, {i}) states with distance 0. 3) Each move goes to a neighbour and adds it to the mask. 4) The first state with all bits set gives the answer. There are n·2^n states, fine for n ≤ 12.",
    "O(n² · 2^n)", "O(n · 2^n)",
    [([[1, 2, 3], [0], [0], [0]],), ([[1], [0, 2, 4], [1, 3, 4], [2], [1, 2]],), ([[]],)],
    lambda r, big: (lambda n: (_adj_from(n, connected_u(r, n, r.randint(0, n))),))(8 if big else r.randint(1, 6)),
    ["1 ≤ n ≤ 12", "the graph is connected"], PROD + ["Google"]))


def _adj_from(n, edges):
    a = [[] for _ in range(n)]
    for u, v in edges:
        a[u].append(v)
        a[v].append(u)
    return [sorted(x) for x in a]


A(X("Minimum Edge Reversals to Reach the Last Node", "Advanced", "0-1 BFS", "min_reversals", "n: int; edges: List[List[int]]", "int",
    "A directed graph has `n` nodes and edges u → v. You may reverse any edge at a cost of 1. Return the minimum number of reversals needed so that there is a directed path from node 0 to node n − 1, or −1 if that's impossible even with reversals.",
    '''
from collections import deque

def min_reversals(n, edges):
    adj = [[] for _ in range(n)]
    for u, v in edges:
        adj[u].append((v, 0))        # use as is: free
        adj[v].append((u, 1))        # use reversed: costs 1
    INF = float("inf")
    d = [INF] * n
    d[0] = 0
    dq = deque([0])
    while dq:                         # 0-1 BFS: 0-cost edges to the front, 1-cost to the back
        x = dq.popleft()
        for y, w in adj[x]:
            if d[x] + w < d[y]:
                d[y] = d[x] + w
                (dq.appendleft if w == 0 else dq.append)(y)
    return d[n - 1] if d[n - 1] < INF else -1
''', '''
def min_reversals(n, edges):
    INF = float("inf")
    d = [INF] * n
    d[0] = 0
    for _ in range(n):
        for u, v in edges:
            d[v] = min(d[v], d[u])
            d[u] = min(d[u], d[v] + 1)
    return d[n - 1] if d[n - 1] < INF else -1
''', "Give each original edge weight 0 and its reverse weight 1, then find a shortest path with 0-1 BFS.",
    "1) For every edge u → v add u → v with cost 0 and v → u with cost 1. 2) With only 0/1 weights, a deque replaces Dijkstra's heap: push 0-cost neighbours to the front and 1-cost ones to the back. 3) The distance to n − 1 is the minimum number of reversals.",
    "O(n + m)", "O(n + m)",
    [(4, [[0, 1], [2, 1], [3, 2]]), (3, [[0, 1], [1, 2]]), (3, [[1, 0]]), (1, [])],
    lambda r, big: (lambda n: (n, edges_d(r, n, int(n * 1.2) if big else r.randint(0, n * 2))))(60 if big else r.randint(1, 7)),
    ["1 ≤ n ≤ 10^5"], PROD + ["Amazon"]))

A(X("Reconstruct Itinerary", "Advanced", "Euler path", "find_itinerary", "tickets: List[List[str]]", "List[str]",
    "tickets[i] = [from, to] are airline tickets. All of them belong to a traveller who departs from 'JFK' and uses every ticket exactly once. Return the itinerary; if several are valid, return the lexicographically smallest one (comparing the lists of airport codes). At least one valid itinerary exists.",
    '''
def find_itinerary(tickets):
    adj = {}
    for a, b in sorted(tickets, reverse=True):
        adj.setdefault(a, []).append(b)          # reverse-sorted so pop() gives the smallest
    route, stack = [], ["JFK"]
    while stack:                                  # Hierholzer's algorithm
        while adj.get(stack[-1]):
            stack.append(adj[stack[-1]].pop())
        route.append(stack.pop())
    return route[::-1]
''', '''
def find_itinerary(tickets):
    tickets = sorted(tickets)
    used = [False] * len(tickets)
    path = ["JFK"]
    def go():
        if len(path) == len(tickets) + 1:
            return True
        for i, (a, b) in enumerate(tickets):
            if not used[i] and a == path[-1] and (i == 0 or tickets[i - 1] != tickets[i] or used[i - 1]):
                used[i] = True
                path.append(b)
                if go():
                    return True
                path.pop()
                used[i] = False
        return False
    go()
    return path
''', "Using every ticket once is an Euler path. Hierholzer's algorithm, visiting smallest destinations first, gives the smallest one.",
    "1) Build adjacency lists sorted so the smallest destination is taken first. 2) Walk from JFK, always taking the smallest unused ticket; when stuck, the current airport is finished — add it to the route and back up. 3) Reverse the route at the end. 4) Dead ends get placed at the end automatically, which is why greedy-plus-backtrack ordering works without trying alternatives.",
    "O(E log E)", "O(E)",
    [([["MUC", "LHR"], ["JFK", "MUC"], ["SFO", "SJC"], ["LHR", "SFO"]],), ([["JFK", "SFO"], ["JFK", "ATL"], ["SFO", "ATL"], ["ATL", "JFK"], ["ATL", "SFO"]],), ([["JFK", "KUL"], ["JFK", "NRT"], ["NRT", "JFK"]],)],
    lambda r, big: (_walk(r, 10 if big else r.randint(1, 7)),), ["1 ≤ tickets.length ≤ 300", "codes are 3 uppercase letters"], PROD + ["Google", "Uber"]))


def _walk(r, k):
    airports = ["JFK", "ATL", "SFO", "LHR", "DEL"]
    cur, t = "JFK", []
    for _ in range(k):
        nxt = r.choice([a for a in airports if a != cur])
        t.append([cur, nxt])
        cur = nxt
    r.shuffle(t)
    return t


A(X("Making a Large Island", "Advanced", "Grid graphs", "largest_island", "grid: List[List[int]]", "int",
    "In an n × n binary grid you may change at most one 0 to 1. Return the size of the largest island (4-directionally connected 1s) you can get.",
    '''
def largest_island(grid):
    n = len(grid)
    label = [[0] * n for _ in range(n)]
    size = {}
    nxt = 2
    for i in range(n):
        for j in range(n):
            if grid[i][j] == 1 and not label[i][j]:
                label[i][j] = nxt
                stack, cnt = [(i, j)], 0
                while stack:
                    x, y = stack.pop()
                    cnt += 1
                    for a, b in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                        if 0 <= a < n and 0 <= b < n and grid[a][b] == 1 and not label[a][b]:
                            label[a][b] = nxt
                            stack.append((a, b))
                size[nxt] = cnt
                nxt += 1
    best = max(size.values(), default=0)
    for i in range(n):
        for j in range(n):
            if grid[i][j] == 0:
                ids = {label[a][b] for a, b in ((i + 1, j), (i - 1, j), (i, j + 1), (i, j - 1))
                       if 0 <= a < n and 0 <= b < n and label[a][b]}
                best = max(best, 1 + sum(size[k] for k in ids))     # distinct islands only
    return best
''', '''
def largest_island(grid):
    n = len(grid)
    def biggest(g):
        seen, best = set(), 0
        for i in range(n):
            for j in range(n):
                if g[i][j] and (i, j) not in seen:
                    seen.add((i, j))
                    stack, c = [(i, j)], 0
                    while stack:
                        x, y = stack.pop()
                        c += 1
                        for a, b in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                            if 0 <= a < n and 0 <= b < n and g[a][b] and (a, b) not in seen:
                                seen.add((a, b))
                                stack.append((a, b))
                    best = max(best, c)
        return best
    best = biggest(grid)
    for i in range(n):
        for j in range(n):
            if grid[i][j] == 0:
                g = [row[:] for row in grid]
                g[i][j] = 1
                best = max(best, biggest(g))
    return best
''', "Label each island with an id and size once; then for each 0, add up the sizes of the distinct islands around it.",
    "1) Flood-fill each island, giving it an id and recording its size. 2) For each 0 cell, collect the ids of its up to 4 neighbours in a set (the same island may touch it twice). 3) Candidate = 1 + sum of those sizes. 4) Also consider the largest existing island, for grids with no 0.",
    "O(n²)", "O(n²)",
    [([[1, 0], [0, 1]],), ([[1, 1], [1, 0]],), ([[1, 1], [1, 1]],), ([[0]],)],
    lambda r, big: ([[r.choice([0, 1]) for _ in range(n)] for n in [7 if big else r.randint(1, 5)] for _ in range(n)],),
    ["1 ≤ n ≤ 500"], PROD + ["Uber", "Google"]))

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
FAMILIES = [Fam(f"graphs-{d.lower()}", variants=[v for v in ALL if v["diff"] == d], topic=T) for d in ("Hard", "Advanced")]
FAMILIES = [f for f in FAMILIES if f]
