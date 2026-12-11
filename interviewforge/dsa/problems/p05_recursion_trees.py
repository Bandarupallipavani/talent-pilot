from _lib import P, ints, word, tree_list, bst_list

SVC = ["Infosys", "TCS", "Wipro", "Accenture", "Cognizant", "Capgemini"]
PROD = ["Amazon", "Microsoft", "Google", "Flipkart", "Adobe"]


def _lca_case(r, big):
    n = r.randint(2, 60 if big else 9)
    t = tree_list(r, n, 1, 99)
    vals = [v for v in t if v is not None]
    p, q = r.sample(vals, 2) if len(vals) > 1 else (vals[0], vals[0])
    return (t, p, q)


def _maybe_bst(r, big):
    n = r.randint(0, 40 if big else 8)
    if r.random() < 0.5:
        return (bst_list(r, n),)
    return (tree_list(r, n, 1, 99),)


PROBLEMS = [
    # ================================================================== Recursion
    P(title="Factorial", topic="Recursion", sub="Base case + recursive case", diff="Basic", companies=SVC,
      fn="factorial", params=[("n", "int")], ret="int",
      statement="Return n! (with 0! = 1) using recursion.",
      constraints=["0 <= n <= 18"],
      solution='''
def factorial(n):
    if n <= 1:
        return 1
    return n * factorial(n - 1)
''', brute="import math\ndef factorial(n):\n    return math.factorial(n)",
      hint="n! = n × (n − 1)!, and the recursion must stop at 0 or 1.",
      approach="Base case n ≤ 1 returns 1; otherwise multiply n by factorial(n − 1).", time="O(n)", space="O(n) call stack",
      cases=[(5,), (0,), (1,), (10,), (18,)], gen=lambda r, big: (r.randint(0, 18),)),

    P(title="Fibonacci Number", topic="Recursion", sub="Memoisation", diff="Basic", companies=SVC,
      fn="fib", params=[("n", "int")], ret="int",
      statement="Return the n-th Fibonacci number, where fib(0) = 0, fib(1) = 1 and fib(n) = fib(n − 1) + fib(n − 2). Make it fast enough for n = 78.",
      constraints=["0 <= n <= 78"],
      solution='''
def fib(n, memo=None):
    if memo is None:
        memo = {}
    if n < 2:
        return n
    if n not in memo:
        memo[n] = fib(n - 1, memo) + fib(n - 2, memo)
    return memo[n]
''', brute="def fib(n):\n    a, b = 0, 1\n    for _ in range(n):\n        a, b = b, a + b\n    return a",
      hint="Plain recursion recomputes the same values exponentially often — cache them.",
      approach="Recursion with a memo dictionary: each fib(k) is computed once, so the work is linear.", time="O(n)", space="O(n)",
      cases=[(10,), (0,), (1,), (2,), (78,)], gen=lambda r, big: (r.randint(0, 78),)),

    P(title="Sum of Digits", topic="Recursion", sub="Peeling digits", diff="Basic", companies=SVC,
      fn="sum_digits", params=[("n", "int")], ret="int",
      statement="Return the sum of the decimal digits of the non-negative integer `n`, using recursion.",
      constraints=["0 <= n <= 10^15"],
      solution='''
def sum_digits(n):
    if n < 10:
        return n
    return n % 10 + sum_digits(n // 10)
''', brute="def sum_digits(n):\n    return sum(map(int, str(n)))",
      hint="The last digit is n % 10; the rest of the number is n // 10.", approach="Base case: a single digit is its own sum. Otherwise add the last digit to the digit sum of the rest.",
      time="O(number of digits)", space="O(number of digits)",
      cases=[(1234,), (0,), (9,), (1000000,), (999999999999999,)], gen=lambda r, big: (r.randint(0, 10**15),)),

    P(title="Tower of Hanoi Moves", topic="Recursion", sub="Divide into subproblems", diff="Medium", companies=SVC + ["Amazon"],
      fn="hanoi", params=[("n", "int")], ret="List[List[int]]",
      statement="Move n disks from peg 1 to peg 3 (peg 2 is spare) without ever placing a larger disk on a smaller one. Return the optimal list of moves as `[from_peg, to_peg]` pairs.",
      constraints=["0 <= n <= 10"],
      solution='''
def hanoi(n, src=1, dst=3, via=2, moves=None):
    if moves is None:
        moves = []
    if n == 0:
        return moves
    hanoi(n - 1, src, via, dst, moves)
    moves.append([src, dst])
    hanoi(n - 1, via, dst, src, moves)
    return moves
''', hint="To move n disks, first move the top n − 1 out of the way.",
      approach="Move n−1 disks to the spare peg, move the largest disk to the target, then move the n−1 disks onto it. That gives 2ⁿ − 1 moves, the minimum.", time="O(2ⁿ)", space="O(n) recursion",
      cases=[(2,), (0,), (1,), (3,), (4,)], gen=lambda r, big: (r.randint(5, 10) if big else r.randint(0, 6),)),

    # ================================================================== Backtracking
    P(title="Subsets", topic="Backtracking", sub="Include / exclude", diff="Medium", companies=PROD,
      fn="subsets", params=[("nums", "List[int]")], ret="List[List[int]]", compare="unordered_nested",
      statement="`nums` has distinct values. Return all possible subsets (the power set), in any order.",
      constraints=["0 <= len(nums) <= 10", "distinct values"],
      solution='''
def subsets(nums):
    out = []
    path = []

    def backtrack(i):
        if i == len(nums):
            out.append(path[:])
            return
        backtrack(i + 1)          # skip nums[i]
        path.append(nums[i])      # take nums[i]
        backtrack(i + 1)
        path.pop()

    backtrack(0)
    return out
''', brute='''
def subsets(nums):
    return [[nums[i] for i in range(len(nums)) if mask >> i & 1] for mask in range(1 << len(nums))]
''', hint="Each element is either in or out — that's a binary decision tree of depth n.",
      approach="Recursively decide for each index whether to include it; record the path at the leaves. Undo the choice (pop) when backtracking.", time="O(n · 2ⁿ)", space="O(n) besides the output",
      cases=[([1, 2, 3],), ([],), ([0],), ([5, -1],), ([4, 1, 7, 2],)],
      gen=lambda r, big: (r.sample(range(-9, 10), r.randint(0, 10 if big else 4)),)),

    P(title="Permutations", topic="Backtracking", sub="Used flags", diff="Medium", companies=PROD + SVC,
      fn="permute", params=[("nums", "List[int]")], ret="List[List[int]]", compare="unordered",
      statement="`nums` has distinct values. Return all permutations, in any order.",
      constraints=["1 <= len(nums) <= 7"],
      solution='''
def permute(nums):
    out, path = [], []
    used = [False] * len(nums)

    def backtrack():
        if len(path) == len(nums):
            out.append(path[:])
            return
        for i in range(len(nums)):
            if not used[i]:
                used[i] = True
                path.append(nums[i])
                backtrack()
                path.pop()
                used[i] = False

    backtrack()
    return out
''', brute="from itertools import permutations\ndef permute(nums):\n    return [list(p) for p in permutations(nums)]",
      hint="Build the permutation one position at a time, marking which values are already used.",
      approach="At each depth try every unused value, recurse, then undo. Leaves at depth n are complete permutations.", time="O(n · n!)", space="O(n)",
      cases=[([1, 2, 3],), ([0, 1],), ([1],), ([3, -1, 2],), ([4, 5, 6, 7],)],
      gen=lambda r, big: (r.sample(range(-9, 10), r.randint(1, 6 if big else 4)),)),

    P(title="Combination Sum", topic="Backtracking", sub="Unbounded choices", diff="Hard", companies=PROD,
      fn="combination_sum", params=[("candidates", "List[int]"), ("target", "int")], ret="List[List[int]]", compare="unordered_nested",
      statement="Return all unique combinations of `candidates` (distinct positive integers) that sum to `target`. Each number may be used any number of times. Combinations differing only in order are the same.",
      constraints=["1 <= len(candidates) <= 30", "2 <= candidates[i] <= 40", "1 <= target <= 40"],
      solution='''
def combination_sum(candidates, target):
    candidates = sorted(candidates)
    out, path = [], []

    def backtrack(start, remaining):
        if remaining == 0:
            out.append(path[:])
            return
        for i in range(start, len(candidates)):
            c = candidates[i]
            if c > remaining:
                break
            path.append(c)
            backtrack(i, remaining - c)   # i, not i + 1: reuse allowed
            path.pop()

    backtrack(0, target)
    return out
''', brute='''
def combination_sum(candidates, target):
    res = set()
    def go(rem, combo):
        if rem == 0:
            res.add(tuple(sorted(combo)))
            return
        for c in candidates:
            if c <= rem:
                go(rem - c, combo + [c])
    go(target, [])
    return [list(t) for t in res]
''', hint="To avoid duplicates, only allow choosing candidates at or after the last index you used.",
      approach="Sort, then backtrack with a start index; recurse with the same index to allow reuse and stop early when a candidate exceeds the remainder.", time="Exponential in target / min(candidates)", space="O(target) recursion",
      cases=[([2, 3, 6, 7], 7), ([2, 3, 5], 8), ([2], 1), ([7], 7), ([3, 4, 5], 2)],
      gen=lambda r, big: (r.sample(range(2, 12), r.randint(1, 5)), r.randint(1, 18))),

    P(title="N-Queens Count", topic="Backtracking", sub="Constraint pruning", diff="Hard", companies=PROD,
      fn="total_n_queens", params=[("n", "int")], ret="int",
      statement="Return the number of ways to place n queens on an n×n board so that no two attack each other.",
      constraints=["1 <= n <= 9"],
      solution='''
def total_n_queens(n):
    cols, diag, anti = set(), set(), set()

    def place(row):
        if row == n:
            return 1
        count = 0
        for c in range(n):
            if c in cols or row - c in diag or row + c in anti:
                continue
            cols.add(c); diag.add(row - c); anti.add(row + c)
            count += place(row + 1)
            cols.remove(c); diag.remove(row - c); anti.remove(row + c)
        return count

    return place(0)
''', brute='''
from itertools import permutations
def total_n_queens(n):
    return sum(1 for p in permutations(range(n)) if len({p[i] - i for i in range(n)}) == n and len({p[i] + i for i in range(n)}) == n)
''', hint="Place one queen per row; track used columns and both diagonals (row − col and row + col).",
      approach="Backtrack row by row, skipping columns and diagonals already attacked; count complete placements.", time="O(n!)", space="O(n)",
      cases=[(4,), (1,), (2,), (3,), (8,)], gen=lambda r, big: (r.randint(1, 8),)),

    P(title="Word Search", topic="Backtracking", sub="Grid DFS", diff="Hard", companies=PROD,
      fn="exist", params=[("board", "List[List[str]]"), ("word", "str")], ret="bool",
      statement="Return True if `word` can be traced in the letter grid by moving between horizontally or vertically adjacent cells, using each cell at most once.",
      constraints=["1 <= rows, cols <= 6", "1 <= len(word) <= 15"],
      solution='''
def exist(board, word):
    rows, cols = len(board), len(board[0])

    def dfs(r, c, i):
        if i == len(word):
            return True
        if r < 0 or c < 0 or r >= rows or c >= cols or board[r][c] != word[i]:
            return False
        saved = board[r][c]
        board[r][c] = "#"   # mark visited
        found = dfs(r + 1, c, i + 1) or dfs(r - 1, c, i + 1) or dfs(r, c + 1, i + 1) or dfs(r, c - 1, i + 1)
        board[r][c] = saved
        return found

    return any(dfs(r, c, 0) for r in range(rows) for c in range(cols))
''', hint="DFS from every cell matching the first letter; mark cells as used and unmark when backtracking.",
      approach="Try each start cell; recursively match the next letter in the four neighbours, temporarily overwriting visited cells and restoring them afterwards.", time="O(rows · cols · 4^len(word))", space="O(len(word))",
      cases=[([["A", "B", "C", "E"], ["S", "F", "C", "S"], ["A", "D", "E", "E"]], "ABCCED"), ([["A", "B", "C", "E"], ["S", "F", "C", "S"], ["A", "D", "E", "E"]], "ABCB"), ([["a"]], "a"), ([["a", "b"]], "ba"), ([["a", "a"]], "aaa")],
      gen=lambda r, big: (lambda rows, cols: ([[r.choice("ab") for _ in range(cols)] for _ in range(rows)], word(r, r.randint(1, 6), "ab")))(r.randint(1, 4), r.randint(1, 4))),

    # ================================================================== Trees
    P(title="Maximum Depth of Binary Tree", topic="Trees", sub="DFS", diff="Easy", companies=SVC + PROD,
      fn="max_depth", params=[("root", "TreeNode")], ret="int",
      statement="Return the maximum depth (number of nodes on the longest root-to-leaf path). An empty tree has depth 0.",
      constraints=["0 <= nodes <= 10^4"],
      solution='''
def max_depth(root):
    if root is None:
        return 0
    return 1 + max(max_depth(root.left), max_depth(root.right))
''', hint="Depth of a tree = 1 + the deeper of its two subtrees.", approach="Post-order recursion: an empty tree has depth 0; otherwise 1 plus the maximum child depth.", time="O(n)", space="O(height)",
      cases=[([3, 9, 20, None, None, 15, 7],), ([],), ([1],), ([1, None, 2],), ([1, 2, None, 3, None, 4],)],
      gen=lambda r, big: (tree_list(r, r.randint(0, 200 if big else 10)),)),

    P(title="Binary Tree Inorder Traversal", topic="Trees", sub="Traversals", diff="Easy", companies=SVC + PROD,
      fn="inorder_traversal", params=[("root", "TreeNode")], ret="List[int]",
      statement="Return the values of the tree in in-order (left subtree, node, right subtree).",
      constraints=["0 <= nodes <= 100"],
      solution='''
def inorder_traversal(root):
    out, stack = [], []
    node = root
    while node or stack:
        while node:
            stack.append(node)
            node = node.left
        node = stack.pop()
        out.append(node.val)
        node = node.right
    return out
''', brute='''
def inorder_traversal(root):
    if not root:
        return []
    return inorder_traversal(root.left) + [root.val] + inorder_traversal(root.right)
''', hint="Recursion is easy; try the iterative version with an explicit stack.",
      approach="Go left as far as possible pushing nodes, pop one, visit it, then continue with its right subtree.", time="O(n)", space="O(height)",
      cases=[([1, None, 2, 3],), ([],), ([1],), ([4, 2, 6, 1, 3, 5, 7],), ([1, 2],)],
      gen=lambda r, big: (tree_list(r, r.randint(0, 100 if big else 10)),)),

    P(title="Invert Binary Tree", topic="Trees", sub="Mirror", diff="Easy", companies=PROD,
      fn="invert_tree", params=[("root", "TreeNode")], ret="TreeNode",
      statement="Mirror the tree (swap every node's left and right children) and return its root.",
      constraints=["0 <= nodes <= 100"],
      solution='''
def invert_tree(root):
    if root:
        root.left, root.right = invert_tree(root.right), invert_tree(root.left)
    return root
''', hint="Inverting a tree = swap the children, after inverting each of them.", approach="Recursively invert both subtrees and swap them.", time="O(n)", space="O(height)",
      cases=[([4, 2, 7, 1, 3, 6, 9],), ([2, 1, 3],), ([],), ([1],), ([1, 2],)],
      gen=lambda r, big: (tree_list(r, r.randint(0, 100 if big else 10)),)),

    P(title="Binary Tree Level Order Traversal", topic="Trees", sub="BFS", diff="Medium", companies=SVC + PROD,
      fn="level_order", params=[("root", "TreeNode")], ret="List[List[int]]",
      statement="Return the node values level by level, left to right.",
      constraints=["0 <= nodes <= 2000"],
      solution='''
from collections import deque

def level_order(root):
    if not root:
        return []
    out = []
    q = deque([root])
    while q:
        level = []
        for _ in range(len(q)):
            node = q.popleft()
            level.append(node.val)
            if node.left:
                q.append(node.left)
            if node.right:
                q.append(node.right)
        out.append(level)
    return out
''', brute='''
def level_order(root):
    out = []
    def go(n, d):
        if not n:
            return
        if d == len(out):
            out.append([])
        out[d].append(n.val)
        go(n.left, d + 1)
        go(n.right, d + 1)
    go(root, 0)
    return out
''', hint="A queue processes nodes level by level; the queue length at the start of a round is the level's size.",
      approach="BFS with a queue: for each level, pop exactly len(queue) nodes, collect their values and enqueue their children.", time="O(n)", space="O(width)",
      cases=[([3, 9, 20, None, None, 15, 7],), ([1],), ([],), ([1, 2, 3, 4, None, None, 5],), ([1, None, 2, None, 3],)],
      gen=lambda r, big: (tree_list(r, r.randint(0, 200 if big else 10)),)),

    P(title="Diameter of Binary Tree", topic="Trees", sub="Height with side result", diff="Medium", companies=PROD,
      fn="diameter_of_binary_tree", params=[("root", "TreeNode")], ret="int",
      statement="Return the length (number of edges) of the longest path between any two nodes. The path may not pass through the root.",
      constraints=["1 <= nodes <= 10^4"],
      solution='''
def diameter_of_binary_tree(root):
    best = 0

    def height(node):
        nonlocal best
        if not node:
            return 0
        left, right = height(node.left), height(node.right)
        best = max(best, left + right)
        return 1 + max(left, right)

    height(root)
    return best
''', brute='''
def diameter_of_binary_tree(root):
    def h(n):
        return 0 if not n else 1 + max(h(n.left), h(n.right))
    def d(n):
        if not n:
            return 0
        return max(h(n.left) + h(n.right), d(n.left), d(n.right))
    return d(root)
''', hint="The longest path through a node = left height + right height.",
      approach="Compute heights bottom-up; at every node update the best diameter with left + right before returning 1 + max(left, right).", time="O(n)", space="O(height)",
      cases=[([1, 2, 3, 4, 5],), ([1, 2],), ([1],), ([1, 2, None, 3, None, 4],), ([1, 2, 3, 4, 5, None, None, 6, None, None, 7],)],
      gen=lambda r, big: (tree_list(r, r.randint(1, 200 if big else 12)),)),

    P(title="Lowest Common Ancestor", topic="Trees", sub="Post-order search", diff="Hard", companies=PROD,
      fn="lowest_common_ancestor", params=[("root", "TreeNode"), ("p", "int"), ("q", "int")], ret="int",
      statement="All values are unique and both `p` and `q` are in the tree. Return the value of their lowest common ancestor (a node can be an ancestor of itself).",
      constraints=["2 <= nodes <= 10^5", "unique values"],
      solution='''
def lowest_common_ancestor(root, p, q):
    def find(node):
        if node is None or node.val == p or node.val == q:
            return node
        left = find(node.left)
        right = find(node.right)
        if left and right:
            return node
        return left or right

    return find(root).val
''', brute='''
def lowest_common_ancestor(root, p, q):
    def path(n, t):
        if not n:
            return None
        if n.val == t:
            return [n.val]
        rest = path(n.left, t) or path(n.right, t)
        return [n.val] + rest if rest else None
    a, b = path(root, p), path(root, q)
    lca = None
    for x, y in zip(a, b):
        if x != y:
            break
        lca = x
    return lca
''', hint="If p and q are found in different subtrees of a node, that node is the answer.",
      approach="Recursively search: a subtree returns p or q if it contains one of them. The first node receiving non-empty results from both sides is the LCA.", time="O(n)", space="O(height)",
      cases=[([3, 5, 1, 6, 2, 0, 8, None, None, 7, 4], 5, 1), ([3, 5, 1, 6, 2, 0, 8, None, None, 7, 4], 5, 4), ([1, 2], 1, 2), ([2, None, 1], 1, 2), ([6, 2, 8, 0, 4, 7, 9], 7, 9)],
      gen=_lca_case),

    P(title="Binary Tree Maximum Path Sum", topic="Trees", sub="Gain propagation", diff="Advanced", companies=PROD,
      fn="max_path_sum", params=[("root", "TreeNode")], ret="int",
      statement="A path is any sequence of connected nodes (each node used at most once, not necessarily through the root). Return the maximum sum of node values on any non-empty path. Values can be negative.",
      constraints=["1 <= nodes <= 3 * 10^4", "-1000 <= node.val <= 1000"],
      solution='''
def max_path_sum(root):
    best = float("-inf")

    def gain(node):
        nonlocal best
        if not node:
            return 0
        left = max(gain(node.left), 0)    # drop negative branches
        right = max(gain(node.right), 0)
        best = max(best, node.val + left + right)
        return node.val + max(left, right)

    gain(root)
    return best
''', brute='''
def max_path_sum(root):
    adj, vals, stack = {}, {}, [root]
    while stack:
        n = stack.pop()
        vals[id(n)] = n.val
        adj.setdefault(id(n), [])
        for c in (n.left, n.right):
            if c:
                adj[id(n)].append(id(c)); adj.setdefault(id(c), []).append(id(n)); stack.append(c)
    best = max(vals.values())
    def dfs(u, parent, s):
        nonlocal best
        best = max(best, s)
        for v in adj[u]:
            if v != parent:
                dfs(v, u, s + vals[v])
    for u in vals:
        dfs(u, None, vals[u])
    return best
''', hint="For each node, the best path that turns there = node + best downward gain on the left + on the right (ignoring negative gains).",
      approach="Post-order: each call returns the best downward path starting at the node; meanwhile it updates the global answer with the path that bends at the node.", time="O(n)", space="O(height)",
      cases=[([1, 2, 3],), ([-10, 9, 20, None, None, 15, 7],), ([-3],), ([2, -1],), ([-2, -1],), ([5, 4, 8, 11, None, 13, 4, 7, 2, None, None, None, 1],)],
      gen=lambda r, big: (tree_list(r, r.randint(1, 60 if big else 10), -20, 20, unique=False),)),

    # ================================================================== BST
    P(title="Search in a BST", topic="BST", sub="Ordered descent", diff="Easy", companies=SVC + PROD,
      fn="search_bst", params=[("root", "TreeNode"), ("val", "int")], ret="bool",
      statement="Return True if `val` is in the binary search tree.",
      constraints=["0 <= nodes <= 5000"],
      solution='''
def search_bst(root, val):
    node = root
    while node:
        if val == node.val:
            return True
        node = node.left if val < node.val else node.right
    return False
''', brute='''
def search_bst(root, val):
    if not root:
        return False
    return root.val == val or search_bst(root.left, val) or search_bst(root.right, val)
''', hint="Compare with the current node and go left or right — never both.",
      approach="Walk down from the root using the BST ordering; each step discards a whole subtree.", time="O(height)", space="O(1)",
      cases=[([4, 2, 7, 1, 3], 2), ([4, 2, 7, 1, 3], 5), ([], 1), ([8], 8), ([5, 3, 9, None, 4], 4)],
      gen=lambda r, big: (lambda t: (t, r.choice([v for v in t if v is not None] + [100]) if t else 1))(bst_list(r, r.randint(0, 200 if big else 10)))),

    P(title="Validate Binary Search Tree", topic="BST", sub="Bounds propagation", diff="Medium", companies=PROD,
      fn="is_valid_bst", params=[("root", "TreeNode")], ret="bool",
      statement="Return True if the tree is a valid BST: every node's left subtree contains only smaller values, its right subtree only larger values, and both subtrees are BSTs.",
      constraints=["0 <= nodes <= 10^4"],
      solution='''
def is_valid_bst(root, low=float("-inf"), high=float("inf")):
    if root is None:
        return True
    if not low < root.val < high:
        return False
    return is_valid_bst(root.left, low, root.val) and is_valid_bst(root.right, root.val, high)
''', brute='''
def is_valid_bst(root):
    vals = []
    def go(n):
        if n:
            go(n.left); vals.append(n.val); go(n.right)
    go(root)
    return all(vals[i] < vals[i + 1] for i in range(len(vals) - 1))
''', hint="Comparing a node only with its children isn't enough — pass down the allowed (low, high) range.",
      approach="Recurse with bounds: the left child must be in (low, node.val), the right child in (node.val, high).", time="O(n)", space="O(height)",
      cases=[([2, 1, 3],), ([5, 1, 4, None, None, 3, 6],), ([],), ([5, 4, 6, None, None, 3, 7],), ([1, 1],)],
      gen=_maybe_bst),
]
