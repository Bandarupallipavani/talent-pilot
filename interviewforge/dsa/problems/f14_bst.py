"""BST problem families: ordered descent, bounds propagation, inorder order, construction, range queries."""
from _fam import Fam
from _lib import bst_list, tree_list

T = "BST"
SVC = ["Infosys", "TCS", "Wipro", "Accenture", "Cognizant"]
PROD = ["Amazon", "Microsoft", "Google", "Flipkart", "Adobe"]


def X(title, diff, sub, fn, params, ret, st, sol, hint, approach, time, space, cases, gen, brute=None, cons=(), comp=None, compare="exact"):
    return dict(title=title, diff=diff, sub=sub, fn=fn, params=params, ret=ret, statement=st, solution=sol, brute=(BH + brute) if brute else None,
                hint=hint, approach=approach, time=time, space=space, cases=cases, gen=(lambda r, big, v, g=gen: g(r, big)),
                constraints=list(cons), companies=comp or PROD, compare=compare)


# Brute-force helpers: they never use the BST ordering, only plain traversal / insertion / sorting.
BH = '''
def _vals(root):
    out, st = [], [root] if root else []
    while st:
        n = st.pop()
        out.append(n.val)
        if n.left:
            st.append(n.left)
        if n.right:
            st.append(n.right)
    return out

def _insert_all(seq):
    root = None
    for v in seq:
        node = TreeNode(v)
        if root is None:
            root = node
            continue
        cur = root
        while True:
            if v < cur.val:
                if cur.left is None:
                    cur.left = node
                    break
                cur = cur.left
            else:
                if cur.right is None:
                    cur.right = node
                    break
                cur = cur.right
    return root

def _level(root):
    out, q, i = [], [root], 0
    if root is None:
        return []
    while i < len(q):
        n = q[i]
        i += 1
        if n is None:
            out.append(None)
            continue
        out.append(n.val)
        q.append(n.left)
        q.append(n.right)
    while out and out[-1] is None:
        out.pop()
    return out

def _parents(root):
    par, st = {root.val: None} if root else {}, [root] if root else []
    while st:
        n = st.pop()
        for c in (n.left, n.right):
            if c:
                par[c.val] = n.val
                st.append(c)
    return par

def _path(par, v):
    out = []
    while v is not None:
        out.append(v)
        v = par[v]
    return out[::-1]

def _balanced(a):
    if not a:
        return None
    m = (len(a) - 1) // 2
    return TreeNode(a[m], _balanced(a[:m]), _balanced(a[m + 1:]))
'''


# ------------------------------------------------------------------ input helpers
def vals(t):
    return [x for x in t if x is not None]


def bst(r, big, mn=0, mx=12, large=600, lo=1, hi=99):
    return bst_list(r, large if big else r.randint(mn, mx), lo, hi)


def bst_dups(r, big, mx=12, large=500, lo=1, hi=9):
    """BST with duplicates: equal values go to the right subtree."""
    n = large if big else r.randint(1, mx)
    hi = max(hi, n // 4 + 1)
    seq = [r.randint(lo, hi) for _ in range(n)]
    nodes = []  # [val, left, right]
    for v in seq:
        nodes.append([v, None, None])
        if len(nodes) == 1:
            continue
        cur = 0
        while True:
            side = 1 if v < nodes[cur][0] else 2
            if nodes[cur][side] is None:
                nodes[cur][side] = len(nodes) - 1
                break
            cur = nodes[cur][side]
    out, q, i = [], [0], 0
    while i < len(q):
        x = q[i]
        i += 1
        if x is None:
            out.append(None)
            continue
        out.append(nodes[x][0])
        q += [nodes[x][1], nodes[x][2]]
    while out and out[-1] is None:
        out.pop()
    return out


def preorder_of(level):
    """Preorder of a tree given as a level-order list."""
    if not level:
        return []
    kids = {}
    q, i = [0], 1
    qi = 0
    while qi < len(q) and i < len(level):
        p = q[qi]
        qi += 1
        for side in (0, 1):
            if i < len(level) and level[i] is not None:
                kids[(p, side)] = i
                q.append(i)
            i += 1
    out = []

    def go(x):
        st = [x]
        while st:
            y = st.pop()
            out.append(level[y])
            for side in (1, 0):
                if (y, side) in kids:
                    st.append(kids[(y, side)])
    go(0)
    return out


def postorder_of(level):
    pre_mirror = preorder_of_mirror(level)
    return pre_mirror[::-1]


def preorder_of_mirror(level):
    if not level:
        return []
    kids = {}
    q, i, qi = [0], 1, 0
    while qi < len(q) and i < len(level):
        p = q[qi]
        qi += 1
        for side in (0, 1):
            if i < len(level) and level[i] is not None:
                kids[(p, side)] = i
                q.append(i)
            i += 1
    out, st = [], [0]
    while st:
        y = st.pop()
        out.append(level[y])
        for side in (0, 1):
            if (y, side) in kids:
                st.append(kids[(y, side)])
    return out


def key_in(r, t, miss=0.3, hi=120):
    vs = vals(t)
    if not vs or r.random() < miss:
        return r.randint(0, hi)
    return r.choice(vs)


def one_child_chain(r, n, lo=1, hi=2000):
    out, a, b = [], lo, hi
    for _ in range(n):
        if b - a < 2:
            break
        v = r.randint(a + 1, b - 1)
        out.append(v)
        if r.random() < 0.5:
            b = v
        else:
            a = v
    return out


def search_seq(r, big):
    if r.random() < 0.5:
        return one_child_chain(r, 300 if big else r.randint(1, 8), 0, 2000 if big else 40)
    n = 300 if big else r.randint(1, 7)
    return r.sample(range(1, 2000 if big else 30), n)


def ops_iter(r, big):
    t = bst(r, big, 0, 10, 500)
    n = len(vals(t))
    ops, left = [], n
    for _ in range((2 * n + 2) if not big else 1000):
        if left and r.random() < 0.6:
            ops.append("next")
            left -= 1
        else:
            ops.append("has_next")
    return (t, ops)


def bookings(r, big):
    n = 400 if big else r.randint(1, 10)
    out = []
    for _ in range(n):
        s = r.randint(0, 3000 if big else 40)
        out.append([s, s + r.randint(1, 40 if big else 10)])
    return (out,)


# ================================================================== Basic
BASIC = [
    X("Minimum Value in a BST", "Basic", "Ordered descent", "bst_min", [("root", "TreeNode")], "int",
      "Given the root of a non-empty binary search tree, return the smallest value stored in it.",
      '''
def bst_min(root):
    node = root
    while node.left:
        node = node.left
    return node.val
''', "Where does the BST property put values that are smaller than the root?",
      "1) Every value smaller than a node lives in its left subtree. 2) So the minimum is reached by stepping left from the root until there is no left child. 3) That last node holds the minimum; the right subtrees never need to be visited.",
      "O(h)", "O(1)", [([8, 3, 10, 1, 6, None, 14],), ([5],), ([5, None, 9, 7],), ([20, 10, None, 5, None, 2],)],
      lambda r, big: (bst(r, big, 1),), brute="def bst_min(root):\n    return min(_vals(root))\n", comp=SVC + PROD[:2],
      cons=["1 ≤ number of nodes ≤ 600", "values are distinct"]),
    X("Maximum Value in a BST", "Basic", "Ordered descent", "bst_max", [("root", "TreeNode")], "int",
      "Given the root of a non-empty binary search tree, return the largest value stored in it.",
      '''
def bst_max(root):
    node = root
    while node.right:
        node = node.right
    return node.val
''', "Larger values are always to the right.",
      "1) All values greater than a node sit in its right subtree. 2) Keep moving to the right child while one exists. 3) The rightmost node is the maximum.",
      "O(h)", "O(1)", [([8, 3, 10, 1, 6, None, 14],), ([5],), ([9, 4, None, 2, 6],), ([1, None, 2, None, 3],)],
      lambda r, big: (bst(r, big, 1),), brute="def bst_max(root):\n    return max(_vals(root))\n", comp=SVC + PROD[:2],
      cons=["1 ≤ number of nodes ≤ 600", "values are distinct"]),
    X("Floor in a BST", "Basic", "Ordered descent", "bst_floor", [("root", "TreeNode"), ("x", "int")], "int",
      "Return the **floor** of `x` in the BST: the largest stored value that is ≤ `x`. Return −1 if every value is larger than `x`.",
      '''
def bst_floor(root, x):
    ans = -1
    node = root
    while node:
        if node.val == x:
            return x
        if node.val < x:
            ans = node.val      # a candidate; a closer one can only be to the right
            node = node.right
        else:
            node = node.left
    return ans
''', "When the current value is ≤ x it is a candidate — but a better candidate may exist in its right subtree.",
      "1) Start at the root with answer −1. 2) If node.val == x, x itself is the floor. 3) If node.val < x, record it as the best so far and go right to look for something larger but still ≤ x. 4) If node.val > x, it is too big, so go left. 5) When you fall off the tree, the last recorded candidate is the floor.",
      "O(h)", "O(1)", [([8, 4, 12, 2, 6, 10, 14], 5), ([8, 4, 12, 2, 6, 10, 14], 1), ([8, 4, 12], 12), ([], 3), ([5, 3, 9], 100)],
      lambda r, big: (lambda t: (t, r.randint(0, 120)))(bst(r, big)), brute="def bst_floor(root, x):\n    return max([v for v in _vals(root) if v <= x], default=-1)\n", comp=SVC + PROD[:2],
      cons=["0 ≤ number of nodes ≤ 600", "1 ≤ values ≤ 10^4, distinct"]),
    X("Ceil in a BST", "Basic", "Ordered descent", "bst_ceil", [("root", "TreeNode"), ("x", "int")], "int",
      "Return the **ceil** of `x` in the BST: the smallest stored value that is ≥ `x`. Return −1 if every value is smaller than `x`.",
      '''
def bst_ceil(root, x):
    ans = -1
    node = root
    while node:
        if node.val == x:
            return x
        if node.val > x:
            ans = node.val      # a candidate; a closer one can only be to the left
            node = node.left
        else:
            node = node.right
    return ans
''', "Mirror image of the floor: a value ≥ x is a candidate, and a closer one can only be in its left subtree.",
      "1) Keep a candidate answer, initially −1. 2) At each node: equal to x → done; greater than x → record it and go left looking for a smaller value that is still ≥ x; smaller than x → go right. 3) The last candidate recorded is the ceil.",
      "O(h)", "O(1)", [([8, 4, 12, 2, 6, 10, 14], 7), ([8, 4, 12, 2, 6, 10, 14], 15), ([8, 4, 12], 4), ([], 3), ([5, 3, 9], 0)],
      lambda r, big: (lambda t: (t, r.randint(0, 120)))(bst(r, big)), brute="def bst_ceil(root, x):\n    return min([v for v in _vals(root) if v >= x], default=-1)\n", comp=SVC + PROD[:2],
      cons=["0 ≤ number of nodes ≤ 600", "1 ≤ values ≤ 10^4, distinct"]),
    X("Insert a Value Into a BST", "Basic", "Construction", "insert_into_bst", [("root", "TreeNode"), ("val", "int")], "TreeNode",
      "Insert `val` (not already in the tree) into the BST as a new **leaf**, at the place an unsuccessful search for it ends. Return the root of the tree.",
      '''
def insert_into_bst(root, val):
    new = TreeNode(val)
    if root is None:
        return new
    node = root
    while True:
        if val < node.val:
            if node.left is None:
                node.left = new
                return root
            node = node.left
        else:
            if node.right is None:
                node.right = new
                return root
            node = node.right
''', "Search for the value; the empty spot where the search falls off is exactly where it belongs.",
      "1) An empty tree becomes a single node. 2) Otherwise walk down like a search: go left if val is smaller, right if larger. 3) The first missing child on that path is where the new leaf is attached. 4) Nothing else moves, so the BST property still holds.",
      "O(h)", "O(1)", [([4, 2, 7, 1, 3], 5), ([], 9), ([40, 20, 60, 10, 30, 50, 70], 25), ([5], 1)],
      lambda r, big: (lambda t: (t, r.choice([x for x in range(1, 2500) if x not in set(vals(t))][:400])))(bst(r, big)),
      brute='''
def insert_into_bst(root, val):
    def ins(node):
        if node is None:
            return TreeNode(val)
        if val < node.val:
            node.left = ins(node.left)
        else:
            node.right = ins(node.right)
        return node
    return ins(root)
''', comp=SVC + PROD[:2], cons=["0 ≤ number of nodes ≤ 600", "val is not in the tree"]),
    X("Sorted Values of a BST", "Basic", "Inorder order", "bst_sorted_values", [("root", "TreeNode")], "List[int]",
      "Return all values of the BST in ascending order, without calling a sort function.",
      '''
def bst_sorted_values(root):
    out, stack, node = [], [], root
    while stack or node:
        while node:             # go as far left as possible
            stack.append(node)
            node = node.left
        node = stack.pop()      # smallest unvisited value
        out.append(node.val)
        node = node.right
    return out
''', "Which traversal visits left subtree, node, right subtree?",
      "1) An inorder traversal (left, node, right) of a BST visits values in increasing order, because everything in the left subtree is smaller and everything in the right is larger. 2) Do it iteratively: push nodes while going left, pop one, record it, then continue with its right child. 3) The recorded list is already sorted.",
      "O(n)", "O(h)", [([4, 2, 6, 1, 3, 5, 7],), ([],), ([10, 5, None, 2],), ([1, None, 3, 2],)],
      lambda r, big: (bst(r, big),), brute="def bst_sorted_values(root):\n    return sorted(_vals(root))\n", comp=SVC + PROD[:2],
      cons=["0 ≤ number of nodes ≤ 600"]),
    X("Search Path in a BST", "Basic", "Ordered descent", "bst_search_path", [("root", "TreeNode"), ("key", "int")], "List[int]",
      "Search the BST for `key`. Return the values of the nodes you visit, in order, from the root until you either find `key` or run out of tree.",
      '''
def bst_search_path(root, key):
    path, node = [], root
    while node:
        path.append(node.val)
        if node.val == key:
            break
        node = node.left if key < node.val else node.right
    return path
''', "At each node you make exactly one choice: stop, go left or go right.",
      "1) Start at the root. 2) Record the current value. 3) If it equals the key, stop; if the key is smaller, move left, otherwise move right. 4) Stop when you move to a missing child. The recorded values are the search path.",
      "O(h)", "O(h)", [([8, 4, 12, 2, 6, 10, 14], 6), ([8, 4, 12, 2, 6, 10, 14], 11), ([], 3), ([5], 5)],
      lambda r, big: (lambda t: (t, key_in(r, t)))(bst(r, big)),
      brute='''
def bst_search_path(root, key):
    if root is None:
        return []
    if root.val == key:
        return [root.val]
    return [root.val] + bst_search_path(root.left if key < root.val else root.right, key)
''', comp=SVC, cons=["0 ≤ number of nodes ≤ 600"]),
    X("Depth of a Key in a BST", "Basic", "Ordered descent", "bst_key_depth", [("root", "TreeNode"), ("key", "int")], "int",
      "Return the depth of the node holding `key` (the root has depth 0), or −1 if `key` is not in the BST.",
      '''
def bst_key_depth(root, key):
    depth, node = 0, root
    while node:
        if node.val == key:
            return depth
        node = node.left if key < node.val else node.right
        depth += 1
    return -1
''', "Count the steps of an ordinary BST search.",
      "1) Walk down from the root exactly like a search, counting edges. 2) If you reach the key, the count is its depth. 3) If the walk falls off the tree, the key is absent, so return −1. No need to visit any other branch.",
      "O(h)", "O(1)", [([8, 4, 12, 2, 6, 10, 14], 10), ([8, 4, 12], 8), ([8, 4, 12], 5), ([], 1)],
      lambda r, big: (lambda t: (t, key_in(r, t)))(bst(r, big)),
      brute='''
def bst_key_depth(root, key):
    q = [(root, 0)] if root else []
    for node, d in q:
        if node.val == key:
            return d
        for c in (node.left, node.right):
            if c:
                q.append((c, d + 1))
    return -1
''', comp=SVC, cons=["0 ≤ number of nodes ≤ 600"]),
    X("Range Sum of a BST", "Basic", "Range queries", "bst_range_sum", [("root", "TreeNode"), ("lo", "int"), ("hi", "int")], "int",
      "Return the sum of all values in the BST that lie in the inclusive range [`lo`, `hi`]. Skip subtrees that cannot contain such values.",
      '''
def bst_range_sum(root, lo, hi):
    total, stack = 0, [root] if root else []
    while stack:
        node = stack.pop()
        if lo <= node.val <= hi:
            total += node.val
        if node.left and node.val > lo:     # smaller values might still be >= lo
            stack.append(node.left)
        if node.right and node.val < hi:    # larger values might still be <= hi
            stack.append(node.right)
    return total
''', "If a node's value is below lo, can anything in its left subtree be in range?",
      "1) Visit nodes with a stack. 2) Add the node's value if it lies in [lo, hi]. 3) Only descend left when node.val > lo (otherwise the whole left subtree is < lo), and only descend right when node.val < hi. 4) The pruning keeps the work proportional to the nodes in range plus the tree height.",
      "O(h + k) for k values in range", "O(h)", [([10, 5, 15, 3, 7, None, 18], 7, 15), ([10, 5, 15, 3, 7, 13, 18, 1, None, 6], 6, 10), ([], 1, 5), ([4], 5, 9)],
      lambda r, big: (lambda t, a: (t, a, a + r.randint(0, 40)))(bst(r, big), r.randint(0, 100)),
      brute="def bst_range_sum(root, lo, hi):\n    return sum(v for v in _vals(root) if lo <= v <= hi)\n", comp=SVC + PROD[:2],
      cons=["0 ≤ number of nodes ≤ 600", "lo ≤ hi"]),
    X("Count Values Smaller Than X in a BST", "Basic", "Range queries", "bst_count_smaller", [("root", "TreeNode"), ("x", "int")], "int",
      "Return how many values in the BST are strictly smaller than `x`. Never explore a subtree whose values are all ≥ `x`.",
      '''
def bst_count_smaller(root, x):
    count, stack = 0, [root] if root else []
    while stack:
        node = stack.pop()
        if node.val < x:
            count += 1
            if node.right:
                stack.append(node.right)   # right side may still hold values < x
            if node.left:
                stack.append(node.left)    # everything here is < x
        elif node.left:
            stack.append(node.left)        # node and its right subtree are >= x
    return count
''', "When node.val ≥ x, the node and its entire right subtree can be ignored.",
      "1) Traverse with a stack. 2) If node.val < x, count it and look at both children. 3) If node.val ≥ x, the node and everything to its right are too large, so only its left child is explored. 4) The count of visited qualifying nodes is the answer.",
      "O(h + answer)", "O(h)", [([8, 4, 12, 2, 6, 10, 14], 9), ([8, 4, 12], 1), ([], 5), ([5, 3, 9, 1], 100)],
      lambda r, big: (bst(r, big), r.randint(0, 110)), brute="def bst_count_smaller(root, x):\n    return sum(v < x for v in _vals(root))\n", comp=SVC,
      cons=["0 ≤ number of nodes ≤ 600"]),
    X("Sum of the K Smallest Values in a BST", "Basic", "Inorder order", "bst_sum_k_smallest", [("root", "TreeNode"), ("k", "int")], "int",
      "Return the sum of the `k` smallest values of the BST (1 ≤ k ≤ number of nodes). Stop the traversal as soon as you have them.",
      '''
def bst_sum_k_smallest(root, k):
    total, stack, node = 0, [], root
    while k:
        while node:
            stack.append(node)
            node = node.left
        node = stack.pop()
        total += node.val
        k -= 1
        node = node.right
    return total
''', "Inorder visits values from smallest to largest — just stop after k of them.",
      "1) Run an iterative inorder traversal (push left spine, pop, go right). 2) Each pop yields the next smallest value; add it to the sum. 3) After k pops, stop — the rest of the tree is never touched.",
      "O(h + k)", "O(h)", [([8, 4, 12, 2, 6, 10, 14], 3), ([5], 1), ([5, 3, 9], 3), ([20, 10, 30, 5], 2)],
      lambda r, big: (lambda t: (t, r.randint(1, len(vals(t)))))(bst(r, big, 1)), brute="def bst_sum_k_smallest(root, k):\n    return sum(sorted(_vals(root))[:k])\n", comp=SVC,
      cons=["1 ≤ k ≤ number of nodes ≤ 600"]),
]

# ================================================================== Easy
EASY = [
    X("Sorted Array to Height-Balanced BST", "Easy", "Construction", "sorted_array_to_bst", [("nums", "List[int]")], "TreeNode",
      "`nums` is strictly increasing. Build a height-balanced BST from it: the root is the middle element (the left one of the two middles when the length is even), and the same rule is applied recursively to the left and right halves. Return the root.",
      '''
def sorted_array_to_bst(nums):
    def build(lo, hi):
        if lo > hi:
            return None
        mid = (lo + hi) // 2
        return TreeNode(nums[mid], build(lo, mid - 1), build(mid + 1, hi))
    return build(0, len(nums) - 1)
''', "The middle element splits the rest into two halves of (almost) equal size.",
      "1) Pick the middle index mid = (lo + hi) // 2 of the current range as the root. 2) Everything left of mid is smaller, so it forms the left subtree; build it recursively from nums[lo..mid−1]. 3) Likewise build the right subtree from nums[mid+1..hi]. 4) Because both halves differ in size by at most one at every level, the tree is height-balanced. Pass indices instead of slicing to avoid copying.",
      "O(n)", "O(log n) recursion", [([-10, -3, 0, 5, 9],), ([1, 3],), ([],), ([1, 2, 3, 4, 5, 6, 7],), ([7],)],
      lambda r, big: (sorted(r.sample(range(-2000, 2000), 600 if big else r.randint(0, 10))),),
      brute="def sorted_array_to_bst(nums):\n    return _balanced(list(nums))\n", cons=["0 ≤ len(nums) ≤ 600", "nums strictly increasing"]),
    X("Minimum Absolute Difference in a BST", "Easy", "Inorder order", "bst_min_diff", [("root", "TreeNode")], "int",
      "Return the smallest absolute difference between the values of any two different nodes of the BST (it has at least two nodes).",
      '''
def bst_min_diff(root):
    best, prev = float("inf"), None
    stack, node = [], root
    while stack or node:
        while node:
            stack.append(node)
            node = node.left
        node = stack.pop()
        if prev is not None:
            best = min(best, node.val - prev)
        prev = node.val
        node = node.right
    return best
''', "In sorted order, the closest pair is always adjacent.",
      "1) An inorder traversal produces the values in sorted order. 2) In a sorted list the minimum difference is between two neighbours, so compare each value with the previous one only. 3) Keep the smallest gap seen. This needs one pass and no extra list.",
      "O(n)", "O(h)", [([4, 2, 6, 1, 3],), ([1, 0, 48, None, None, 12, 49],), ([10, 5],), ([50, 20, 80, 10, 45, 60, 90],)],
      lambda r, big: (bst(r, big, 2, 12, 600, 1, 3000),),
      brute="def bst_min_diff(root):\n    v = _vals(root)\n    return min(abs(a - b) for i, a in enumerate(v) for b in v[i + 1:])\n", cons=["2 ≤ number of nodes ≤ 600"]),
    X("Two Sum in a BST", "Easy", "Inorder order", "bst_two_sum", [("root", "TreeNode"), ("k", "int")], "bool",
      "Return True if two **different** nodes of the BST have values that add up to `k`.",
      '''
def bst_two_sum(root, k):
    a, stack, node = [], [], root
    while stack or node:
        while node:
            stack.append(node)
            node = node.left
        node = stack.pop()
        a.append(node.val)
        node = node.right
    i, j = 0, len(a) - 1
    while i < j:
        s = a[i] + a[j]
        if s == k:
            return True
        if s < k:
            i += 1
        else:
            j -= 1
    return False
''', "The inorder traversal gives a sorted array — and two-sum on a sorted array is a two-pointer scan.",
      "1) Read the values in sorted order with an inorder traversal. 2) Put one pointer at the smallest and one at the largest value. 3) If their sum is too small, move the left pointer right; if too large, move the right pointer left; if equal, a pair exists. 4) The pointers meet after O(n) steps. (A hash set of seen values is an equally good alternative.)",
      "O(n)", "O(n)", [([5, 3, 6, 2, 4, None, 7], 9), ([5, 3, 6, 2, 4, None, 7], 28), ([1], 2), ([], 0), ([2, 1, 3], 4)],
      lambda r, big: (lambda t: (t, r.randint(0, 200)))(bst(r, big)),
      brute="def bst_two_sum(root, k):\n    v = _vals(root)\n    return any(v[i] + v[j] == k for i in range(len(v)) for j in range(i + 1, len(v)))\n", cons=["0 ≤ number of nodes ≤ 600"]),
    X("Closest Value in a BST", "Easy", "Ordered descent", "bst_closest_value", [("root", "TreeNode"), ("target", "int")], "int",
      "Return the value in the non-empty BST that is closest to `target`. If two values are equally close, return the smaller one.",
      '''
def bst_closest_value(root, target):
    best, node = root.val, root
    while node:
        if (abs(node.val - target), node.val) < (abs(best - target), best):
            best = node.val
        if target == node.val:
            break
        node = node.left if target < node.val else node.right
    return best
''', "The closest value is on the search path of the target.",
      "1) Walk down from the root as if searching for target. 2) Every node on this path is a candidate: keep the one with the smallest |val − target| (break ties toward the smaller value). 3) Any node off the path is farther away than a node on it, because the path always moves toward target. 4) Stop when you fall off the tree.",
      "O(h)", "O(1)", [([4, 2, 5, 1, 3], 4), ([8, 4, 12], 10), ([1], 100), ([10, 5, 15, 2, 7], 6)],
      lambda r, big: (bst(r, big, 1), r.randint(-5, 110)),
      brute="def bst_closest_value(root, target):\n    return min(_vals(root), key=lambda v: (abs(v - target), v))\n", cons=["1 ≤ number of nodes ≤ 600"]),
    X("Modes of a BST With Duplicates", "Easy", "Inorder order", "bst_modes", [("root", "TreeNode")], "List[int]",
      "The BST may contain duplicates: values smaller than a node are in its left subtree, values greater **or equal** are in its right subtree. Return the most frequent value(s) in ascending order, using O(1) extra space apart from the recursion/stack and the answer.",
      '''
def bst_modes(root):
    modes, best = [], 0
    prev, run = None, 0
    stack, node = [], root
    while stack or node:
        while node:
            stack.append(node)
            node = node.left
        node = stack.pop()
        run = run + 1 if node.val == prev else 1   # equal values are adjacent in inorder
        prev = node.val
        if run > best:
            best, modes = run, [node.val]
        elif run == best:
            modes.append(node.val)
        node = node.right
    return modes
''', "In inorder, equal values come out next to each other — count runs.",
      "1) Inorder traversal emits values in non-decreasing order, so all copies of a value are consecutive. 2) Track the current run length (reset to 1 when the value changes). 3) If the run beats the best count, the mode list becomes just this value; if it ties, append it. 4) No hash map is needed.",
      "O(n)", "O(h)", [([1, None, 2, 2],), ([0],), ([5, 3, 7, 3, 4, 7, 7],), ([2, 1, 2, None, None, 2, 3],)],
      lambda r, big: (bst_dups(r, big),),
      brute="def bst_modes(root):\n    from collections import Counter\n    c = Counter(_vals(root))\n    m = max(c.values())\n    return sorted(v for v in c if c[v] == m)\n", cons=["1 ≤ number of nodes ≤ 500"]),
    X("Flatten a BST Into an Increasing Chain", "Easy", "Inorder order", "increasing_bst", [("root", "TreeNode")], "TreeNode",
      "Rearrange the BST so that the smallest value is the root and every node has no left child and only one right child: the next larger value. Return the new root.",
      '''
def increasing_bst(root):
    dummy = tail = TreeNode(0)
    stack, node = [], root
    while stack or node:
        while node:
            stack.append(node)
            node = node.left
        node = stack.pop()
        node.left = None        # detach and append to the chain
        tail.right = node
        tail = node
        node = node.right
    return dummy.right
''', "Visit nodes in inorder and link each one to the right of the previous.",
      "1) Inorder traversal visits nodes smallest first. 2) Keep a tail pointer, starting at a dummy node. 3) For each visited node: clear its left pointer, attach it as tail.right, and advance the tail. 4) Reading node.right before relinking keeps the traversal correct. Return dummy.right.",
      "O(n)", "O(h)", [([5, 3, 6, 2, 4, None, 8, 1, None, None, None, 7, 9],), ([5, 1, 7],), ([],), ([2, 1],)],
      lambda r, big: (bst(r, big, 0, 10, 400),),
      brute='''
def increasing_bst(root):
    out = []
    for v in sorted(_vals(root)):
        out += [v, None]
    return out[:-1] if out else []
''', cons=["0 ≤ number of nodes ≤ 400"]),
    X("Second Largest Value in a BST", "Easy", "Inorder order", "bst_second_largest", [("root", "TreeNode")], "int",
      "Return the second largest value of a BST that has at least two nodes (values are distinct).",
      '''
def bst_second_largest(root):
    stack, node, seen = [], root, 0
    while stack or node:
        while node:                 # reverse inorder: right subtree first
            stack.append(node)
            node = node.right
        node = stack.pop()
        seen += 1
        if seen == 2:
            return node.val
        node = node.left
''', "Traverse right, node, left — the second node you visit is the answer.",
      "1) A reverse inorder traversal (right subtree, node, left subtree) visits values from largest to smallest. 2) Count visited nodes and stop at the second one. 3) This touches only O(h) nodes. A neat case analysis also works: the largest node's left subtree maximum, or else its parent.",
      "O(h)", "O(h)", [([5, 3, 8, 2, 4, 7, 9],), ([5, 3],), ([5, None, 8, 7],), ([10, 5, 20, None, None, 15],)],
      lambda r, big: (bst(r, big, 2),), brute="def bst_second_largest(root):\n    return sorted(_vals(root))[-2]\n", cons=["2 ≤ number of nodes ≤ 600"]),
    X("Values of a BST in a Range", "Easy", "Range queries", "bst_values_in_range", [("root", "TreeNode"), ("lo", "int"), ("hi", "int")], "List[int]",
      "Return, in ascending order, every value of the BST that lies in the inclusive range [`lo`, `hi`]. Avoid visiting subtrees that are entirely outside the range.",
      '''
def bst_values_in_range(root, lo, hi):
    out = []
    def go(node):
        if node is None:
            return
        if node.val > lo:
            go(node.left)
        if lo <= node.val <= hi:
            out.append(node.val)
        if node.val < hi:
            go(node.right)
    go(root)
    return out
''', "A pruned inorder traversal: skip the left side when node ≤ lo and the right side when node ≥ hi.",
      "1) Do an inorder traversal so values come out sorted. 2) Before going left, check node.val > lo — otherwise every left value is below the range. 3) Before going right, check node.val < hi. 4) Append the node itself when it is inside [lo, hi].",
      "O(h + k)", "O(h)", [([10, 5, 15, 3, 7, None, 18], 6, 15), ([8, 4, 12], 1, 3), ([], 0, 9), ([20, 10, 30, 5, 15, 25, 35], 10, 25)],
      lambda r, big: (lambda t, a: (t, a, a + r.randint(0, 50)))(bst(r, big), r.randint(0, 100)),
      brute="def bst_values_in_range(root, lo, hi):\n    return sorted(v for v in _vals(root) if lo <= v <= hi)\n", cons=["0 ≤ number of nodes ≤ 600", "lo ≤ hi"]),
    X("Do Two BSTs Hold the Same Values", "Easy", "Inorder order", "same_bst_values", [("a", "TreeNode"), ("b", "TreeNode")], "bool",
      "The two BSTs may have different shapes. Return True if they contain exactly the same set of values. Compare them in a single simultaneous pass.",
      '''
def same_bst_values(a, b):
    def inorder(root):
        stack, node = [], root
        while stack or node:
            while node:
                stack.append(node)
                node = node.left
            node = stack.pop()
            yield node.val
            node = node.right
    ga, gb = inorder(a), inorder(b)
    while True:
        x, y = next(ga, None), next(gb, None)
        if x != y:
            return False
        if x is None:
            return True
''', "Both inorder sequences are sorted, so the sets are equal exactly when the two sequences are equal.",
      "1) Run two inorder iterators side by side (generators or explicit stacks). 2) Pull one value from each; if they ever differ, the sets differ. 3) If both run out at the same time, they hold the same values. This stops at the first mismatch and needs only O(h) memory.",
      "O(n)", "O(h)", [([5, 3, 7], [3, None, 5, None, 7]), ([5, 3, 7], [5, 3, 8]), ([], []), ([2, 1], [1, None, 2, None, 3])],
      lambda r, big: (lambda vs: (lambda b: (bst_list_from(vs, r), b))(bst_list_from(vs, r) if r.random() < 0.6 else bst(r, big, 0, len(vs) + 1)))(r.sample(range(1, 2000) if big else range(1, 40), 500 if big else r.randint(0, 8))),
      brute="def same_bst_values(a, b):\n    return sorted(_vals(a)) == sorted(_vals(b))\n", cons=["0 ≤ nodes in each tree ≤ 500"]),
    X("Predecessor and Successor of a Key", "Easy", "Ordered descent", "bst_pred_succ", [("root", "TreeNode"), ("key", "int")], "List[int]",
      "Return `[pred, succ]`: the largest value strictly smaller than `key` and the smallest value strictly greater than `key` in the BST. Use −1 for a side that does not exist. `key` may or may not be in the tree.",
      '''
def bst_pred_succ(root, key):
    pred = succ = -1
    node = root
    while node:
        if node.val < key:
            pred = node.val
            node = node.right
        elif node.val > key:
            succ = node.val
            node = node.left
        else:
            # predecessor: max of left subtree, successor: min of right subtree
            if node.left:
                t = node.left
                while t.right:
                    t = t.right
                pred = t.val
            if node.right:
                t = node.right
                while t.left:
                    t = t.left
                succ = t.val
            break
    return [pred, succ]
''', "Every time you go right you pass a smaller value (a predecessor candidate); every time you go left you pass a larger one.",
      "1) Search for key from the root. 2) When node.val < key, it is the best predecessor so far; move right. When node.val > key, it is the best successor so far; move left. 3) If you find key itself, the predecessor is the maximum of its left subtree and the successor is the minimum of its right subtree (when those exist), which beat any ancestor candidates. 4) Return both, −1 where nothing was found.",
      "O(h)", "O(1)", [([50, 30, 70, 20, 40, 60, 80], 65), ([50, 30, 70, 20, 40, 60, 80], 50), ([50, 30, 70], 10), ([], 4), ([8], 8)],
      lambda r, big: (lambda t: (t, key_in(r, t, 0.5)))(bst(r, big)),
      brute="def bst_pred_succ(root, key):\n    v = _vals(root)\n    return [max([x for x in v if x < key], default=-1), min([x for x in v if x > key], default=-1)]\n", cons=["0 ≤ number of nodes ≤ 600"]),
    X("Lowest Common Ancestor in a BST", "Easy", "Ordered descent", "bst_lca", [("root", "TreeNode"), ("p", "int"), ("q", "int")], "int",
      "`p` and `q` are values present in the BST. Return the value of their lowest common ancestor — the deepest node that has both in its subtree (a node counts as its own descendant).",
      '''
def bst_lca(root, p, q):
    node = root
    while node:
        if p < node.val and q < node.val:
            node = node.left
        elif p > node.val and q > node.val:
            node = node.right
        else:
            return node.val     # p and q split here (or one of them is here)
''', "While both values are on the same side of the current node, the answer is on that side too.",
      "1) Start at the root. 2) If both p and q are smaller, the LCA is in the left subtree; if both are larger, it is in the right subtree. 3) Otherwise they split at this node (or one of them is this node), so it is the lowest common ancestor. 4) Unlike a general tree, no backtracking is needed.",
      "O(h)", "O(1)", [([6, 2, 8, 0, 4, 7, 9, None, None, 3, 5], 2, 8), ([6, 2, 8, 0, 4, 7, 9, None, None, 3, 5], 2, 4), ([2, 1], 2, 1), ([5], 5, 5)],
      lambda r, big: (lambda t: (t, r.choice(vals(t)), r.choice(vals(t))))(bst(r, big, 1)),
      brute='''
def bst_lca(root, p, q):
    par = _parents(root)
    a = _path(par, p)
    b = set(_path(par, q))
    return [x for x in a if x in b][-1]
''', cons=["1 ≤ number of nodes ≤ 600", "p and q are in the tree"]),
    X("Merge Two BSTs Into a Sorted List", "Easy", "Inorder order", "merge_two_bsts", [("a", "TreeNode"), ("b", "TreeNode")], "List[int]",
      "Return all values from both BSTs in one ascending list (keep duplicates that appear in both). Do it in linear time without sorting.",
      '''
def merge_two_bsts(a, b):
    def inorder(root, out):
        stack, node = [], root
        while stack or node:
            while node:
                stack.append(node)
                node = node.left
            node = stack.pop()
            out.append(node.val)
            node = node.right
        return out
    x, y = inorder(a, []), inorder(b, [])
    i = j = 0
    out = []
    while i < len(x) and j < len(y):
        if x[i] <= y[j]:
            out.append(x[i])
            i += 1
        else:
            out.append(y[j])
            j += 1
    return out + x[i:] + y[j:]
''', "Two sorted lists come out of the two inorder traversals — then merge them as in merge sort.",
      "1) Inorder traversal of each BST gives two sorted lists. 2) Merge them with two pointers, always taking the smaller head. 3) Append whatever remains. Total time is linear in the number of nodes.",
      "O(n + m)", "O(n + m)", [([2, 1, 4], [1, 0, 3]), ([], [5, 1, 7]), ([8], []), ([5, 3, 9], [5, 3, 9])],
      lambda r, big: (bst(r, big, 0, 10, 400), bst(r, big, 0, 10, 400)),
      brute="def merge_two_bsts(a, b):\n    return sorted(_vals(a) + _vals(b))\n", cons=["0 ≤ nodes in each tree ≤ 400"]),
    X("Preorder of a One-Child BST", "Easy", "Bounds propagation", "one_child_preorder", [("pre", "List[int]")], "bool",
      "`pre` is the preorder traversal of a BST with distinct values. Return True if every internal node of that BST has **exactly one** child — decided from the array alone, without building the tree.",
      '''
def one_child_preorder(pre):
    lo = hi = None                  # min and max of pre[i+1:]
    for i in range(len(pre) - 1, -1, -1):
        x = pre[i]
        if lo is not None and lo < x < hi:
            return False            # later values lie on both sides of x
        lo = x if lo is None else min(lo, x)
        hi = x if hi is None else max(hi, x)
    return True
''', "If a node has only one child, every value that comes after it in preorder is on the same side of it.",
      "1) In preorder, all nodes after pre[i] that belong to its subtree come right after it; when every node has one child, all later values are inside that one subtree. 2) So for each i, all of pre[i+1:] must be either all greater or all smaller than pre[i]. 3) Scan from the right keeping the minimum and maximum of the suffix: pre[i] fails exactly when suffix_min < pre[i] < suffix_max. 4) One right-to-left pass, O(1) extra space.",
      "O(n)", "O(1)", [([20, 10, 11, 13, 12],), ([8, 5, 4, 7, 9],), ([1],), ([],), ([10, 20, 15, 12, 14],)],
      lambda r, big: ((one_child_chain(r, 600 if big else r.randint(1, 8)) if r.random() < 0.6 else preorder_of(bst(r, big, 1))),),
      brute='''
def one_child_preorder(pre):
    root = _insert_all(pre)
    st = [root] if root else []
    while st:
        n = st.pop()
        if n.left and n.right:
            return False
        st += [c for c in (n.left, n.right) if c]
    return True
''', cons=["0 ≤ len(pre) ≤ 600", "pre is a valid BST preorder"]),
    X("Count Pairs Across Two BSTs With Sum X", "Easy", "Inorder order", "pairs_across_bsts", [("a", "TreeNode"), ("b", "TreeNode"), ("x", "int")], "int",
      "Count pairs (u, v) with u from the first BST and v from the second BST such that u + v == `x`. Values inside each tree are distinct.",
      '''
def pairs_across_bsts(a, b, x):
    def inorder(root, rev):
        stack, node = [], root
        while stack or node:
            while node:
                stack.append(node)
                node = node.right if rev else node.left
            node = stack.pop()
            yield node.val
            node = node.left if rev else node.right
    up, down = inorder(a, False), inorder(b, True)   # a ascending, b descending
    u, v = next(up, None), next(down, None)
    count = 0
    while u is not None and v is not None:
        s = u + v
        if s == x:
            count += 1
            u, v = next(up, None), next(down, None)
        elif s < x:
            u = next(up, None)
        else:
            v = next(down, None)
    return count
''', "Walk the first tree from smallest up and the second tree from largest down.",
      "1) An ascending inorder of the first tree and a descending (reverse) inorder of the second behave like two pointers at opposite ends. 2) If u + v is too small, advance the ascending side; if too big, advance the descending side; if equal, count it and advance both (values are distinct per tree). 3) Each value is consumed once, so it is linear time with O(h) memory.",
      "O(n + m)", "O(h1 + h2)", [([5, 3, 7, 2, 4, 6, 8], [10, 6, 15, 3, 8, 11, 18], 16), ([1, None, 3], [2, 1], 4), ([], [1], 1), ([5], [5], 10)],
      lambda r, big: (bst(r, big, 0, 10, 400, 1, 60), bst(r, big, 0, 10, 400, 1, 60), r.randint(2, 120)),
      brute="def pairs_across_bsts(a, b, x):\n    return sum(1 for u in _vals(a) for v in _vals(b) if u + v == x)\n", cons=["0 ≤ nodes in each tree ≤ 400"]),
    X("Is This a Valid BST Search Sequence", "Easy", "Bounds propagation", "valid_search_sequence", [("seq", "List[int]")], "bool",
      "`seq` lists distinct values claimed to be the nodes visited, in order, while searching some BST for the last value of `seq`. Return True if such a BST can exist.",
      '''
def valid_search_sequence(seq):
    lo, hi = float("-inf"), float("inf")
    for i in range(len(seq) - 1):
        cur, nxt = seq[i], seq[i + 1]
        if not lo < nxt < hi:
            return False
        if nxt > cur:
            lo = cur        # we went right: everything later must exceed cur
        else:
            hi = cur        # we went left: everything later must be below cur
    return True
''', "Each step left or right shrinks the window of values the rest of the search may visit.",
      "1) Keep an open interval (lo, hi) of allowed values, initially everything. 2) For each step from cur to nxt: nxt must lie inside the interval. 3) If the search went right (nxt > cur), every later value must also be > cur, so lo = cur; if it went left, hi = cur. 4) If all steps fit, a BST with exactly this search path exists.",
      "O(n)", "O(1)", [([50, 30, 40, 35],), ([50, 30, 40, 60],), ([7],), ([],), ([1, 10, 2, 9, 3],)],
      lambda r, big: (search_seq(r, big),),
      brute='''
def valid_search_sequence(seq):
    for i in range(len(seq) - 1):
        right = seq[i + 1] > seq[i]
        if any((v > seq[i]) != right for v in seq[i + 1:]):
            return False
    return True
''', cons=["0 ≤ len(seq) ≤ 300", "values are distinct"]),
    X("Sum of the K Largest Values in a BST", "Easy", "Inorder order", "bst_sum_k_largest", [("root", "TreeNode"), ("k", "int")], "int",
      "Return the sum of the `k` largest values of the BST (1 ≤ k ≤ number of nodes) by visiting as few nodes as possible.",
      '''
def bst_sum_k_largest(root, k):
    total, stack, node = 0, [], root
    while k:
        while node:
            stack.append(node)
            node = node.right       # reverse inorder
        node = stack.pop()
        total += node.val
        k -= 1
        node = node.left
    return total
''', "Reverse the inorder traversal so the largest values come out first.",
      "1) Traverse right subtree, node, left subtree — this yields values in decreasing order. 2) Add the first k values you pop. 3) Stop immediately afterwards; the work is O(h + k).",
      "O(h + k)", "O(h)", [([8, 4, 12, 2, 6, 10, 14], 3), ([5], 1), ([5, 3, 9], 2), ([20, 10, 30, None, 15], 4)],
      lambda r, big: (lambda t: (t, r.randint(1, len(vals(t)))))(bst(r, big, 1)), brute="def bst_sum_k_largest(root, k):\n    return sum(sorted(_vals(root))[-k:])\n",
      cons=["1 ≤ k ≤ number of nodes ≤ 600"], comp=SVC + PROD[:2]),
]


def bst_list_from(vs, r):
    """BST of the given values, inserted in a random order."""
    vs = list(vs)
    r.shuffle(vs)
    nodes = []
    for v in vs:
        nodes.append([v, None, None])
        if len(nodes) == 1:
            continue
        cur = 0
        while True:
            side = 1 if v < nodes[cur][0] else 2
            if nodes[cur][side] is None:
                nodes[cur][side] = len(nodes) - 1
                break
            cur = nodes[cur][side]
    if not nodes:
        return []
    out, q, i = [], [0], 0
    while i < len(q):
        x = q[i]
        i += 1
        if x is None:
            out.append(None)
            continue
        out.append(nodes[x][0])
        q += [nodes[x][1], nodes[x][2]]
    while out and out[-1] is None:
        out.pop()
    return out


def swapped_bst(r, big):
    t = bst(r, big, 2, 10, 500)
    vs = vals(t)
    a, b = r.sample(range(len(vs)), 2)
    pos = [i for i, x in enumerate(t) if x is not None]
    t = list(t)
    t[pos[a]], t[pos[b]] = t[pos[b]], t[pos[a]]
    return (t,)


def maybe_bst_tree(r, big, lo=-20, hi=40):
    n = 300 if big else r.randint(0, 11)
    if r.random() < 0.5:
        return bst_list(r, n, lo, hi) if n else []
    t = tree_list(r, n, lo, hi, unique=False)
    # graft a few BST-looking pieces in by sorting small subtrees is overkill; random trees are fine
    return t


def range_queries(r, big):
    t = bst(r, big)
    qs = []
    for _ in range(300 if big else r.randint(1, 6)):
        a = r.randint(0, 110)
        qs.append([a, a + r.randint(0, 40)])
    return (t, qs)


# ================================================================== Medium
MEDIUM = [
    X("Kth Smallest Element in a BST", "Medium", "Inorder order", "bst_kth_smallest", [("root", "TreeNode"), ("k", "int")], "int",
      "Return the `k`-th smallest value (1-indexed) in the BST. Aim for O(h + k) time.",
      '''
def bst_kth_smallest(root, k):
    stack, node = [], root
    while True:
        while node:
            stack.append(node)
            node = node.left
        node = stack.pop()
        k -= 1
        if k == 0:
            return node.val
        node = node.right
''', "The inorder traversal of a BST is sorted; stop at the k-th node it visits.",
      "1) Use an explicit stack for inorder: push the left spine, pop the smallest remaining node, then move to its right child. 2) Each pop is the next value in sorted order, so decrement k on every pop. 3) When k hits zero, the popped node is the answer. 4) Only the nodes up to the k-th plus one root-to-leaf path are touched. (If the tree changes often, store subtree sizes in every node and descend by size instead.)",
      "O(h + k)", "O(h)", [([3, 1, 4, None, 2], 1), ([5, 3, 6, 2, 4, None, None, 1], 3), ([7], 1), ([8, 4, 12, 2, 6, 10, 14], 7)],
      lambda r, big: (lambda t: (t, r.randint(1, len(vals(t)))))(bst(r, big, 1)),
      brute="def bst_kth_smallest(root, k):\n    return sorted(_vals(root))[k - 1]\n", cons=["1 ≤ k ≤ number of nodes ≤ 600"], comp=PROD + SVC[:2]),
    X("Kth Largest Element in a BST", "Medium", "Inorder order", "bst_kth_largest", [("root", "TreeNode"), ("k", "int")], "int",
      "Return the `k`-th largest value (1-indexed) in the BST without collecting all values first.",
      '''
def bst_kth_largest(root, k):
    stack, node = [], root
    while True:
        while node:
            stack.append(node)
            node = node.right
        node = stack.pop()
        k -= 1
        if k == 0:
            return node.val
        node = node.left
''', "Run the inorder traversal backwards: right, node, left.",
      "1) Reverse inorder (right subtree, node, left subtree) lists values from largest to smallest. 2) Do it with a stack: push the right spine, pop, then go to the left child. 3) The k-th popped node is the k-th largest. 4) Cost is O(h + k) instead of O(n).",
      "O(h + k)", "O(h)", [([5, 3, 6, 2, 4, None, None, 1], 3), ([3, 1, 4, None, 2], 1), ([7], 1), ([8, 4, 12, 2, 6, 10, 14], 7)],
      lambda r, big: (lambda t: (t, r.randint(1, len(vals(t)))))(bst(r, big, 1)),
      brute="def bst_kth_largest(root, k):\n    return sorted(_vals(root))[-k]\n", cons=["1 ≤ k ≤ number of nodes ≤ 600"]),
    X("Delete a Node From a BST", "Medium", "Construction", "bst_delete", [("root", "TreeNode"), ("key", "int")], "TreeNode",
      "Delete the node holding `key` from the BST (do nothing if it is absent) and return the root. If the node has two children, replace its value with its **inorder successor** (the smallest value in its right subtree) and delete that successor from the right subtree.",
      '''
def bst_delete(root, key):
    if root is None:
        return None
    if key < root.val:
        root.left = bst_delete(root.left, key)
    elif key > root.val:
        root.right = bst_delete(root.right, key)
    else:
        if root.left is None:
            return root.right
        if root.right is None:
            return root.left
        succ = root.right
        while succ.left:
            succ = succ.left
        root.val = succ.val
        root.right = bst_delete(root.right, succ.val)
    return root
''', "Three cases: a leaf, a node with one child, and a node with two children.",
      "1) Search for the key recursively, reassigning the child pointer on the way back up. 2) If the found node has no left child, replace it with its right child (this also covers leaves); if it has no right child, replace it with its left child. 3) With two children, copy the inorder successor's value (leftmost node of the right subtree) into the node, then delete that successor from the right subtree — it has no left child, so that deletion is an easy case. 4) Return the (possibly new) root.",
      "O(h)", "O(h)", [([5, 3, 6, 2, 4, None, 7], 3), ([5, 3, 6, 2, 4, None, 7], 0), ([], 0), ([5], 5), ([50, 30, 70, 20, 40, 60, 80], 50)],
      lambda r, big: (lambda t: (t, key_in(r, t, 0.2)))(bst(r, big)),
      brute='''
def bst_delete(root, key):
    # splice the successor node into the deleted node's place (same resulting tree)
    parent, node = None, root
    while node and node.val != key:
        parent, node = node, (node.left if key < node.val else node.right)
    if node is None:
        return root
    if node.left and node.right:
        sp, s = node, node.right
        while s.left:
            sp, s = s, s.left
        if sp is node:
            sp.right = s.right
        else:
            sp.left = s.right
        s.left, s.right = node.left, node.right
        repl = s
    else:
        repl = node.left or node.right
    if parent is None:
        return repl
    if parent.left is node:
        parent.left = repl
    else:
        parent.right = repl
    return root
''', cons=["0 ≤ number of nodes ≤ 600"], comp=PROD + SVC[:2]),
    X("Trim a BST to a Range", "Medium", "Bounds propagation", "trim_bst", [("root", "TreeNode"), ("lo", "int"), ("hi", "int")], "TreeNode",
      "Remove every node whose value is outside [`lo`, `hi`]. Remaining nodes must keep their relative ancestry (a kept node stays a descendant of its kept ancestors). Return the new root.",
      '''
def trim_bst(root, lo, hi):
    if root is None:
        return None
    if root.val < lo:
        return trim_bst(root.right, lo, hi)   # root and its left side are too small
    if root.val > hi:
        return trim_bst(root.left, lo, hi)    # root and its right side are too large
    root.left = trim_bst(root.left, lo, hi)
    root.right = trim_bst(root.right, lo, hi)
    return root
''', "If root.val < lo, the root and its whole left subtree disappear — the answer is the trimmed right subtree.",
      "1) Empty tree → empty. 2) If the root is below lo, everything in its left subtree is too, so return the trimmed right subtree. 3) Symmetrically, if the root is above hi, return the trimmed left subtree. 4) Otherwise keep the root and trim both children recursively. Each node is visited once.",
      "O(n)", "O(h)", [([1, 0, 2], 1, 2), ([3, 0, 4, None, 2, None, None, 1], 1, 3), ([], 1, 2), ([5, 3, 8, 1, 4, 7, 9], 4, 7)],
      lambda r, big: (lambda t, a: (t, a, a + r.randint(0, 50)))(bst(r, big), r.randint(0, 100)),
      brute='''
def trim_bst(root, lo, hi):
    # keep values in level order; re-inserting an ancestor-first order rebuilds the induced tree
    order, q = [], [root] if root else []
    for n in q:
        order.append(n.val)
        q += [c for c in (n.left, n.right) if c]
    return _insert_all([v for v in order if lo <= v <= hi])
''', cons=["0 ≤ number of nodes ≤ 600", "lo ≤ hi"]),
    X("Convert a BST to a Greater-Sum Tree", "Medium", "Inorder order", "bst_greater_sum", [("root", "TreeNode")], "TreeNode",
      "Replace every node's value by the sum of all values in the BST that are greater than or equal to it. Keep the tree shape and return the root.",
      '''
def bst_greater_sum(root):
    running = 0
    stack, node = [], root
    while stack or node:
        while node:
            stack.append(node)
            node = node.right        # largest values first
        node = stack.pop()
        running += node.val
        node.val = running
        node = node.left
    return root
''', "Visit nodes from largest to smallest and keep a running total.",
      "1) A reverse inorder traversal (right, node, left) visits values in decreasing order. 2) Keep a running sum of the values visited so far. 3) At each node, add its own value to the sum and write the sum into the node — that is exactly the sum of all values ≥ it. 4) The shape is untouched.",
      "O(n)", "O(h)", [([4, 1, 6, 0, 2, 5, 7, None, None, None, 3, None, None, None, 8],), ([0, None, 1],), ([],), ([5],)],
      lambda r, big: (bst(r, big),),
      brute='''
def bst_greater_sum(root):
    v = _vals(root)
    st = [root] if root else []
    while st:
        n = st.pop()
        n.val = sum(x for x in v if x >= n.val)
        st += [c for c in (n.left, n.right) if c]
    return root
''', cons=["0 ≤ number of nodes ≤ 600"]),
    X("Build a BST From Its Preorder", "Medium", "Construction", "bst_from_preorder", [("pre", "List[int]")], "TreeNode",
      "`pre` is the preorder traversal of a BST with distinct values. Rebuild the tree and return its root in O(n) time.",
      '''
def bst_from_preorder(pre):
    i = 0
    def build(bound):
        nonlocal i
        if i == len(pre) or pre[i] > bound:
            return None
        node = TreeNode(pre[i])
        i += 1
        node.left = build(node.val)     # left subtree: values below node
        node.right = build(bound)       # right subtree: values up to the parent's bound
        return node
    return build(float("inf"))
''', "Each subtree is a contiguous block of the preorder, bounded by the value of the ancestor where we turned left.",
      "1) Read the preorder left to right with a shared index. 2) build(bound) creates a node from the next value only if it is below bound; otherwise that value belongs higher up. 3) A node's left subtree uses its own value as the bound, its right subtree keeps the parent's bound. 4) Each value is consumed exactly once, giving O(n) — far better than inserting values one by one (O(n²) on a sorted input).",
      "O(n)", "O(h)", [([8, 5, 1, 7, 10, 12],), ([1, 3],), ([],), ([4, 2, 1, 3, 6, 5, 7],)],
      lambda r, big: (preorder_of(bst(r, big)),),
      brute="def bst_from_preorder(pre):\n    return _insert_all(pre)\n", cons=["0 ≤ len(pre) ≤ 600"], comp=PROD + SVC[:2]),
    X("Build a BST From Its Postorder", "Medium", "Construction", "bst_from_postorder", [("post", "List[int]")], "TreeNode",
      "`post` is the postorder traversal of a BST with distinct values. Rebuild the tree in O(n) and return the root.",
      '''
def bst_from_postorder(post):
    i = len(post) - 1
    def build(bound):
        nonlocal i
        if i < 0 or post[i] < bound:
            return None
        node = TreeNode(post[i])
        i -= 1
        node.right = build(node.val)    # right subtree comes just before the root
        node.left = build(bound)
        return node
    return build(float("-inf"))
''', "Read the postorder from the end: you meet the root first, then the right subtree, then the left.",
      "1) The last value of a postorder is the root; reading backwards gives root, right subtree, left subtree. 2) Use a shared index moving right to left. 3) build(bound) makes a node only if the next value is above bound; the right child is built with bound = node.val, the left child with the parent's bound. 4) Every value is used once, so the reconstruction is linear.",
      "O(n)", "O(h)", [([1, 7, 5, 50, 40, 10],), ([2, 1],), ([],), ([1, 3, 2, 5, 7, 6, 4],)],
      lambda r, big: (postorder_of(bst(r, big)),),
      brute="def bst_from_postorder(post):\n    return _insert_all(post[::-1])\n", cons=["0 ≤ len(post) ≤ 600"]),
    X("Sorted Linked List to Balanced BST", "Medium", "Construction", "sorted_list_to_bst", [("head", "ListNode")], "TreeNode",
      "The linked list is sorted strictly ascending. Build a height-balanced BST: the root is the element at index (n−1)//2, applied recursively to each half. Do it in O(n) time without copying the list into an array.",
      '''
def sorted_list_to_bst(head):
    n, p = 0, head
    while p:
        n += 1
        p = p.next
    cur = head
    def build(lo, hi):
        nonlocal cur
        if lo > hi:
            return None
        mid = (lo + hi) // 2
        left = build(lo, mid - 1)       # consumes exactly the left half of the list
        node = TreeNode(cur.val)
        cur = cur.next
        node.left = left
        node.right = build(mid + 1, hi)
        return node
    return build(0, n - 1)
''', "Build the tree in inorder: the list is consumed in the same order an inorder traversal visits the tree.",
      "1) Count the nodes n. 2) build(lo, hi) first builds the left subtree for indices lo..mid−1, which consumes exactly those list nodes. 3) The current list node is now the middle element: make it the root and advance the list pointer. 4) Build the right subtree from mid+1..hi. 5) The list is read once from left to right — O(n) time, O(log n) recursion, no array.",
      "O(n)", "O(log n)", [([-10, -3, 0, 5, 9],), ([1, 2],), ([],), ([1, 2, 3, 4, 5, 6, 7, 8],)],
      lambda r, big: (sorted(r.sample(range(-3000, 3000), 600 if big else r.randint(0, 10))),),
      brute='''
def sorted_list_to_bst(head):
    a = []
    while head:
        a.append(head.val)
        head = head.next
    return _balanced(a)
''', cons=["0 ≤ list length ≤ 600"]),
    X("Balance a BST", "Medium", "Construction", "balance_bst", [("root", "TreeNode")], "TreeNode",
      "Return a height-balanced BST with the same values: take the sorted values, make the element at index (n−1)//2 the root and repeat on each half.",
      '''
def balance_bst(root):
    a, stack, node = [], [], root
    while stack or node:
        while node:
            stack.append(node)
            node = node.left
        node = stack.pop()
        a.append(node.val)
        node = node.right
    def build(lo, hi):
        if lo > hi:
            return None
        mid = (lo + hi) // 2
        return TreeNode(a[mid], build(lo, mid - 1), build(mid + 1, hi))
    return build(0, len(a) - 1)
''', "Flatten, then rebuild from the middle.",
      "1) Inorder traversal gives the values sorted. 2) Rebuild recursively: the middle value is the root, the left part forms the left subtree, the right part the right subtree. 3) Each level halves the range, so the height becomes ⌈log₂(n+1)⌉. Both steps are linear.",
      "O(n)", "O(n)", [([1, None, 2, None, 3, None, 4],), ([2, 1, 3],), ([],), ([10, 5, None, 3, None, 1],)],
      lambda r, big: ((lambda vs: (bst_list_from_sorted_chain(vs, r),))(r.sample(range(1, 2000), 500 if big else r.randint(0, 10))) if r.random() < 0.5 else (bst(r, big, 0, 10, 500),)),
      brute="def balance_bst(root):\n    return _balanced(sorted(_vals(root)))\n", cons=["0 ≤ number of nodes ≤ 500"]),
    X("BST Iterator", "Medium", "Inorder order", "bst_iterator", [("root", "TreeNode"), ("ops", "List[str]")], "List[int]",
      "Simulate an iterator over the BST in ascending order. For each operation in `ops`: `\"next\"` returns the next smallest value (always valid when called), `\"has_next\"` returns 1 if another value exists, else 0. Return the results. Each operation must be amortised O(1) with O(h) memory.",
      '''
def bst_iterator(root, ops):
    stack = []
    def push_left(node):
        while node:
            stack.append(node)
            node = node.left
    push_left(root)
    out = []
    for op in ops:
        if op == "next":
            node = stack.pop()
            push_left(node.right)
            out.append(node.val)
        else:
            out.append(1 if stack else 0)
    return out
''', "Keep the left spine of the unvisited part on a stack.",
      "1) The stack holds the path of nodes whose value has not been returned yet, top = next smallest. 2) Initially push the left spine of the root. 3) next(): pop the top, then push the left spine of its right child — those are the next candidates. 4) has_next(): the stack is non-empty. Each node is pushed and popped once, so n calls cost O(n) total (amortised O(1)) and the stack never exceeds the height.",
      "O(1) amortised per op", "O(h)", [([7, 3, 15, None, None, 9, 20], ["next", "next", "has_next", "next", "has_next", "next", "has_next", "next", "has_next"]), ([], ["has_next"]), ([1], ["has_next", "next", "has_next"])],
      ops_iter,
      brute='''
def bst_iterator(root, ops):
    v = sorted(_vals(root))
    i, out = 0, []
    for op in ops:
        if op == "next":
            out.append(v[i])
            i += 1
        else:
            out.append(int(i < len(v)))
    return out
''', cons=["0 ≤ number of nodes ≤ 500", "1 ≤ len(ops) ≤ 1000"], comp=PROD + ["Uber"]),
    X("Verify a Preorder Sequence of a BST", "Medium", "Bounds propagation", "is_bst_preorder", [("pre", "List[int]")], "bool",
      "Given a list of distinct values, return True if it could be the preorder traversal of some BST.",
      '''
def is_bst_preorder(pre):
    low = float("-inf")
    stack = []
    for x in pre:
        if x < low:
            return False
        while stack and stack[-1] < x:
            low = stack.pop()     # we moved into the right subtree of low
        stack.append(x)
    return True
''', "Once you go right of some node, no later value may be smaller than that node.",
      "1) Keep a stack of the current path's 'open' ancestors and a lower bound low. 2) For each value x: if x < low it violates an ancestor we already passed on the right → invalid. 3) While the stack top is smaller than x, pop it: x is in the right subtree of that node, so everything from now on must exceed it — update low. 4) Push x. If no violation occurs, the sequence is a valid preorder. Each value is pushed and popped once.",
      "O(n)", "O(n)", [([5, 2, 1, 3, 6],), ([5, 2, 6, 1, 3],), ([],), ([2, 1, 3],), ([40, 30, 35, 80, 100],), ([40, 30, 35, 20, 80, 100],)],
      lambda r, big: ((preorder_of(bst(r, big, 0, 9)),) if r.random() < 0.5 else (r.sample(range(1, 2000), 300) if big else r.sample(range(1, 30), r.randint(0, 7)),)),
      brute='''
def is_bst_preorder(pre):
    root = _insert_all(pre)
    out, st = [], [root] if root else []
    while st:
        n = st.pop()
        out.append(n.val)
        st += [c for c in (n.right, n.left) if c]
    return out == list(pre)
''', cons=["0 ≤ len(pre) ≤ 300", "values are distinct"]),
    X("Distance Between Two Keys in a BST", "Medium", "Ordered descent", "bst_distance", [("root", "TreeNode"), ("a", "int"), ("b", "int")], "int",
      "Both `a` and `b` are in the BST. Return the number of edges on the path between their nodes.",
      '''
def bst_distance(root, a, b):
    if a > b:
        a, b = b, a
    node = root
    while not (a <= node.val <= b):       # descend to the split point (the LCA)
        node = node.left if b < node.val else node.right
    def depth_from(start, key):
        d, cur = 0, start
        while cur.val != key:
            cur = cur.left if key < cur.val else cur.right
            d += 1
        return d
    return depth_from(node, a) + depth_from(node, b)
''', "The path goes up to the lowest common ancestor and back down.",
      "1) Order the keys so a ≤ b. 2) From the root, move left while both are smaller and right while both are larger; the first node with a ≤ val ≤ b is their LCA. 3) The distance is depth(a below LCA) + depth(b below LCA); find each with an ordinary BST search starting at the LCA. 4) Everything uses only O(h) steps.",
      "O(h)", "O(1)", [([5, 2, 8, 1, 4, 6, 9, None, None, 3, None, None, 7], 3, 7), ([5, 2, 8, 1, 4, 6, 9], 1, 4), ([5, 2, 8], 5, 5), ([5, 2, 8], 2, 5)],
      lambda r, big: (lambda t: (t, r.choice(vals(t)), r.choice(vals(t))))(bst(r, big, 1)),
      brute='''
def bst_distance(root, a, b):
    par = _parents(root)
    pa, pb = _path(par, a), _path(par, b)
    common = sum(1 for x, y in zip(pa, pb) if x == y)
    return len(pa) + len(pb) - 2 * common
''', cons=["1 ≤ number of nodes ≤ 600"]),
    X("Maximum Value on the Path Between Two Keys", "Medium", "Ordered descent", "bst_path_max", [("root", "TreeNode"), ("a", "int"), ("b", "int")], "int",
      "Both `a` and `b` are in the BST. Return the largest value on the path between their two nodes (both endpoints included).",
      '''
def bst_path_max(root, a, b):
    lo, hi = min(a, b), max(a, b)
    node = root
    while not (lo <= node.val <= hi):     # find the LCA
        node = node.left if hi < node.val else node.right
    best = node.val
    cur = node
    while cur.val != hi:                  # only the path towards the larger key matters
        cur = cur.left if hi < cur.val else cur.right
        best = max(best, cur.val)
    return best
''', "Split at the LCA; on the way from the LCA to the smaller key, all values are ≤ the LCA's value.",
      "1) Find the LCA as the first node whose value lies between the two keys. 2) The path to the smaller key goes left first, so every value on it is ≤ the LCA's value — it can be ignored. 3) Walk from the LCA to the larger key, tracking the maximum value seen (it includes the LCA itself). 4) Return that maximum.",
      "O(h)", "O(1)", [([8, 3, 10, 1, 6, None, 14, None, None, 4, 7, 13], 4, 13), ([5, 2, 8, 1, 4, 6, 9], 1, 4), ([5, 2, 8, 1, 4, 6, 9], 6, 2), ([7], 7, 7)],
      lambda r, big: (lambda t: (t, r.choice(vals(t)), r.choice(vals(t))))(bst(r, big, 1)),
      brute='''
def bst_path_max(root, a, b):
    par = _parents(root)
    pa, pb = _path(par, a), _path(par, b)
    common = sum(1 for x, y in zip(pa, pb) if x == y)
    return max(pa[common - 1:] + pb[common:])
''', cons=["1 ≤ number of nodes ≤ 600"]),
    X("Dead End in a BST", "Medium", "Bounds propagation", "bst_has_dead_end", [("root", "TreeNode")], "bool",
      "The BST holds distinct positive integers. A **dead end** is a leaf below which no new positive integer could ever be inserted. Return True if the BST has a dead end.",
      '''
def bst_has_dead_end(root):
    def go(node, lo, hi):
        # every value inserted below node must lie strictly between lo and hi
        if node is None:
            return False
        if node.left is None and node.right is None:
            return hi - lo == 2         # only node.val itself fits in (lo, hi)
        return go(node.left, lo, node.val) or go(node.right, node.val, hi)
    return go(root, 0, float("inf"))
''', "Carry down the open interval of values that could be inserted under each node.",
      "1) A value inserted below a node must lie inside the open interval (lo, hi) inherited from its ancestors: going left sets hi = node.val, going right sets lo = node.val. Start with (0, ∞) since values are positive. 2) At a leaf, the only integer in (lo, hi) besides itself would be a new child; if hi − lo == 2, the leaf's value is the only integer that fits, so nothing more can go under it. 3) Return True if any leaf satisfies this.",
      "O(n)", "O(h)", [([8, 5, 9, 2, 7, None, None, 1],), ([8, 7, 10, 2, None, 9, 13],), ([1, None, 2],), ([5],), ([3, 2, 4, 1],)],
      lambda r, big: (bst(r, big, 1, 12, 600, 1, 14 if not big else 700),),
      brute='''
def bst_has_dead_end(root):
    s = set(_vals(root))
    st = [root] if root else []
    while st:
        n = st.pop()
        if not n.left and not n.right and (n.val == 1 or n.val - 1 in s) and n.val + 1 in s:
            return True
        st += [c for c in (n.left, n.right) if c]
    return False
''', cons=["1 ≤ number of nodes ≤ 600", "values are distinct positive integers"], comp=["Amazon", "Flipkart", "Samsung"]),
    X("Count Structurally Unique BSTs", "Medium", "Construction", "count_unique_bsts", [("n", "int")], "int",
      "Return how many structurally different BSTs can store the keys 1, 2, …, `n`.",
      '''
def count_unique_bsts(n):
    ways = [1] * (n + 1)           # ways[k] = number of BSTs with k keys
    for k in range(2, n + 1):
        ways[k] = sum(ways[root - 1] * ways[k - root] for root in range(1, k + 1))
    return ways[n]
''', "Fix the root: the smaller keys form the left subtree and the larger keys the right subtree, independently.",
      "1) If key r is the root, keys 1..r−1 must form its left subtree and r+1..k its right subtree. 2) The two sides are independent, so there are ways[r−1] × ways[k−r] trees for that root. 3) Sum over all choices of root: ways[k] = Σ ways[r−1]·ways[k−r], with ways[0] = ways[1] = 1. 4) These are the Catalan numbers; the DP is O(n²).",
      "O(n²)", "O(n)", [(3,), (1,), (0,), (5,), (19,)],
      lambda r, big: (19 if big else r.randint(0, 15),),
      brute="def count_unique_bsts(n):\n    from math import comb\n    return comb(2 * n, n) // (n + 1)\n", cons=["0 ≤ n ≤ 19"]),
    X("Median of a BST", "Medium", "Inorder order", "bst_median", [("root", "TreeNode")], "float",
      "Return the median of the values in the non-empty BST: the middle value for an odd count, the average of the two middle values for an even count. Use only O(h) extra memory.",
      '''
def bst_median(root):
    def inorder():
        stack, node = [], root
        while stack or node:
            while node:
                stack.append(node)
                node = node.left
            node = stack.pop()
            yield node.val
            node = node.right
    n = sum(1 for _ in inorder())
    prev = None
    for i, v in enumerate(inorder()):
        if i == n // 2:
            return float(v) if n % 2 else (prev + v) / 2
        prev = v
''', "Count the nodes first, then walk the inorder sequence to the middle.",
      "1) Pass one: count the nodes n with any traversal. 2) Pass two: run an inorder traversal (sorted order) and stop at position n // 2. 3) For odd n that value is the median; for even n average it with the value just before it. 4) Only the traversal stack is stored. (Morris traversal brings the memory down to O(1).)",
      "O(n)", "O(h)", [([6, 3, 8, 1, 4, 7, 9],), ([6, 3, 8, 1, 4, 7],), ([5],), ([2, 1],)],
      lambda r, big: (bst(r, big, 1),),
      brute="def bst_median(root):\n    v = sorted(_vals(root))\n    n = len(v)\n    return float(v[n // 2]) if n % 2 else (v[n // 2 - 1] + v[n // 2]) / 2\n", cons=["1 ≤ number of nodes ≤ 600"], compare="float"),
    X("Postorder From a BST Preorder", "Medium", "Bounds propagation", "bst_pre_to_post", [("pre", "List[int]")], "List[int]",
      "`pre` is the preorder traversal of a BST with distinct values. Return its postorder traversal without building tree nodes.",
      '''
def bst_pre_to_post(pre):
    out, i = [], 0
    def go(lo, hi):
        nonlocal i
        if i == len(pre) or not lo < pre[i] < hi:
            return
        root = pre[i]
        i += 1
        go(lo, root)        # left subtree values lie in (lo, root)
        go(root, hi)        # right subtree values lie in (root, hi)
        out.append(root)    # root comes last in postorder
    go(float("-inf"), float("inf"))
    return out
''', "Use the (lo, hi) bounds trick from 'BST from preorder', but emit the root after both subtrees.",
      "1) Read the preorder with a shared index; the current value is a subtree root only if it lies in the allowed range (lo, hi). 2) Recurse for the left subtree with range (lo, root) and for the right with (root, hi). 3) After both recursive calls, append the root — that ordering is exactly postorder. 4) Each value is consumed once: O(n).",
      "O(n)", "O(h)", [([40, 30, 35, 80, 100],), ([40, 30, 32, 35, 80, 90, 100, 120],), ([],), ([1],)],
      lambda r, big: (preorder_of(bst(r, big)),),
      brute='''
def bst_pre_to_post(pre):
    out = []
    def post(n):
        if n:
            post(n.left)
            post(n.right)
            out.append(n.val)
    post(_insert_all(pre))
    return out
''', cons=["0 ≤ len(pre) ≤ 600"]),
    X("Build a BST From Its Level Order", "Medium", "Construction", "bst_from_level_order", [("level", "List[int]")], "TreeNode",
      "`level` lists the values of a BST (distinct, no gaps) in level order. Rebuild the tree in O(n) time and return the root.",
      '''
def bst_from_level_order(level):
    if not level:
        return None
    from collections import deque
    root = TreeNode(level[0])
    q = deque([(root, float("-inf"), float("inf"))])
    i = 1
    while i < len(level):
        node, lo, hi = q.popleft()
        if i < len(level) and lo < level[i] < node.val:
            node.left = TreeNode(level[i])
            q.append((node.left, lo, node.val))
            i += 1
        if i < len(level) and node.val < level[i] < hi:
            node.right = TreeNode(level[i])
            q.append((node.right, node.val, hi))
            i += 1
    return root
''', "Process nodes in the same BFS order, each with the value range its children must fall in.",
      "1) The first value is the root. 2) Keep a queue of (node, lo, hi) where (lo, hi) is the range of values allowed in that node's subtree. 3) Pop the next node; the next unread value becomes its left child if it lies in (lo, node.val), and then the next one its right child if it lies in (node.val, hi). 4) Children are enqueued with narrowed ranges. Because the input is in level order, children always appear in the order their parents are dequeued, so one pass suffices.",
      "O(n)", "O(n)", [([7, 4, 12, 3, 6, 8, 1, 5, 10],), ([1, 2],), ([],), ([5, 3, 8, 2, 4, 9],)],
      lambda r, big: (vals(bst(r, big)),),
      brute="def bst_from_level_order(level):\n    return _insert_all(level)\n", cons=["0 ≤ len(level) ≤ 600"]),
    X("Range Sum Queries on a BST", "Medium", "Range queries", "bst_range_sum_queries", [("root", "TreeNode"), ("queries", "List[List[int]]")], "List[int]",
      "For each query `[lo, hi]`, return the sum of BST values in the inclusive range [lo, hi]. There can be many queries, so answer each in O(log n) after preprocessing.",
      '''
def bst_range_sum_queries(root, queries):
    from bisect import bisect_left, bisect_right
    a, stack, node = [], [], root
    while stack or node:
        while node:
            stack.append(node)
            node = node.left
        node = stack.pop()
        a.append(node.val)
        node = node.right
    pre = [0]
    for v in a:
        pre.append(pre[-1] + v)
    return [pre[bisect_right(a, hi)] - pre[bisect_left(a, lo)] for lo, hi in queries]
''', "Flatten the BST into a sorted array once, then use prefix sums and binary search.",
      "1) Inorder traversal gives the sorted values a. 2) Build prefix sums pre[i] = a[0] + … + a[i−1]. 3) For a query, bisect_left(a, lo) is the first index ≥ lo and bisect_right(a, hi) is one past the last index ≤ hi. 4) The sum is the difference of the two prefix sums. Preprocessing is O(n), each query O(log n).",
      "O(n + q log n)", "O(n)", [([10, 5, 15, 3, 7, None, 18], [[7, 15], [1, 4], [16, 100]]), ([], [[1, 2]]), ([5], [[5, 5], [6, 9]])],
      range_queries,
      brute="def bst_range_sum_queries(root, queries):\n    v = _vals(root)\n    return [sum(x for x in v if lo <= x <= hi) for lo, hi in queries]\n", cons=["0 ≤ number of nodes ≤ 600", "1 ≤ len(queries) ≤ 300"]),
    X("Calendar Booking Without Overlaps", "Medium", "Range queries", "calendar_bookings", [("events", "List[List[int]]")], "List[bool]",
      "Bookings arrive in order as half-open intervals `[start, end)`. Accept a booking only if it does not overlap any booking accepted earlier. Return True/False for each booking. Keep the accepted intervals in sorted order (as a BST / ordered set would).",
      '''
def calendar_bookings(events):
    from bisect import bisect_right, insort
    starts, ends = [], {}          # sorted starts of accepted bookings
    out = []
    for s, e in events:
        i = bisect_right(starts, s)
        ok = True
        if i > 0 and ends[starts[i - 1]] > s:      # previous booking runs into s
            ok = False
        if i < len(starts) and starts[i] < e:      # next booking starts before e
            ok = False
        if ok:
            insort(starts, s)
            ends[s] = e
        out.append(ok)
    return out
''', "Only the accepted booking just before and just after the new start can conflict with it.",
      "1) Keep accepted bookings ordered by start (a BST, TreeMap or a sorted list with binary search). 2) For a new [s, e), find the booking with the largest start ≤ s (the floor) and the one with the smallest start > s (the ceiling). 3) It overlaps the floor booking if that booking ends after s, and the ceiling booking if that one starts before e. 4) If neither conflicts, insert it. Accepted bookings never overlap, so checking the two neighbours is enough.",
      "O(n log n) with a balanced BST", "O(n)", [([[10, 20], [15, 25], [20, 30]],), ([[5, 10], [1, 5], [4, 6], [10, 12]],), ([[1, 2]],)],
      bookings,
      brute='''
def calendar_bookings(events):
    acc, out = [], []
    for s, e in events:
        ok = all(e <= a or b <= s for a, b in acc)
        if ok:
            acc.append((s, e))
        out.append(ok)
    return out
''', cons=["1 ≤ len(events) ≤ 400", "start < end"], comp=PROD + ["Uber"]),
    X("Binary Tree to BST Keeping Its Shape", "Medium", "Inorder order", "tree_to_bst_same_shape", [("root", "TreeNode")], "TreeNode",
      "Rewrite the values of an arbitrary binary tree (distinct values) so it becomes a BST **without changing its shape**. Return the root.",
      '''
def tree_to_bst_same_shape(root):
    vals = []
    def collect(n):
        if n:
            vals.append(n.val)
            collect(n.left)
            collect(n.right)
    collect(root)
    vals.sort()
    it = iter(vals)
    def fill(n):                # inorder positions receive values in sorted order
        if n:
            fill(n.left)
            n.val = next(it)
            fill(n.right)
    fill(root)
    return root
''', "In a BST the inorder traversal is sorted — so write the sorted values back in inorder.",
      "1) The shape is fixed, so the only question is which value goes into which node. 2) A tree is a BST exactly when its inorder sequence is increasing. 3) Collect all values, sort them, and do an inorder traversal assigning the next smallest value to each node. 4) Sorting dominates: O(n log n).",
      "O(n log n)", "O(n)", [([10, 2, 7, 8, 4],), ([10, 30, 15, 20, None, None, 5],), ([],), ([1, 2, 3],)],
      lambda r, big: (tree_list(r, 300 if big else r.randint(0, 10), 1, 99),),
      brute='''
def tree_to_bst_same_shape(root):
    order = []
    def ino(n):
        if n:
            ino(n.left)
            order.append(n)
            ino(n.right)
    ino(root)
    for node, v in zip(order, sorted(n.val for n in order)):
        node.val = v
    return root
''', cons=["0 ≤ number of nodes ≤ 300", "values are distinct"], comp=["Amazon", "Microsoft", "Samsung"]),
    X("Count Subtrees Whose Values Lie in a Range", "Medium", "Bounds propagation", "count_subtrees_in_range", [("root", "TreeNode"), ("lo", "int"), ("hi", "int")], "int",
      "Count the nodes of the BST whose **entire** subtree (the node and all its descendants) has values within [`lo`, `hi`].",
      '''
def count_subtrees_in_range(root, lo, hi):
    count = 0
    def ok(node):
        # returns True if the whole subtree of node lies in [lo, hi]
        nonlocal count
        if node is None:
            return True
        left, right = ok(node.left), ok(node.right)
        if left and right and lo <= node.val <= hi:
            count += 1
            return True
        return False
    ok(root)
    return count
''', "A subtree qualifies only if both child subtrees qualify and the node itself is in range — a post-order check.",
      "1) Process children before the parent (post-order). 2) A node's subtree is entirely in range iff its left subtree is, its right subtree is, and lo ≤ node.val ≤ hi (an empty subtree trivially qualifies). 3) Return that flag upward and count every node where it is True. 4) Every node is visited once.",
      "O(n)", "O(h)", [([10, 5, 50, 1, None, 40, 100], 5, 45), ([20, 8, 22, 4, 12, None, None, None, None, 10, 14], 10, 22), ([], 1, 2), ([5], 5, 5)],
      lambda r, big: (lambda t, a: (t, a, a + r.randint(0, 60)))(bst(r, big), r.randint(0, 80)),
      brute='''
def count_subtrees_in_range(root, lo, hi):
    st, c = [root] if root else [], 0
    while st:
        n = st.pop()
        if all(lo <= v <= hi for v in _vals(n)):
            c += 1
        st += [x for x in (n.left, n.right) if x]
    return c
''', cons=["0 ≤ number of nodes ≤ 600"]),
]


def bst_list_from_sorted_chain(vs, r):
    vs = sorted(vs) if r.random() < 0.5 else sorted(vs, reverse=True)
    out = []
    if not vs:
        return out
    asc = vs[0] < vs[-1] if len(vs) > 1 else True
    out = [vs[0]]
    for v in vs[1:]:
        out += ([None, v] if asc else [v, None])
    return out


def unique_vals_two(r, big):
    vs = r.sample(range(1, 3000), 600 if big else r.randint(0, 12))
    k = r.randint(0, len(vs))
    return (bst_list_from(vs[:k], r), bst_list_from(vs[k:], r))


def complete_tree_arr(r, big):
    n = 300 if big else r.randint(0, 9)
    return (r.sample(range(1, 3 * n + 2), n),)


def stream_vals(r, big):
    n = 400 if big else r.randint(1, 12)
    return ([r.randint(0, 2000 if big else 15) for _ in range(n)],)


# ================================================================== Hard
HARD = [
    X("Recover a BST With Two Swapped Values", "Hard", "Inorder order", "recover_bst", [("root", "TreeNode")], "TreeNode",
      "Exactly two nodes of a BST had their values swapped by mistake. Fix the tree by swapping those two values back (do not change the structure) and return the root. Use O(h) extra memory.",
      '''
def recover_bst(root):
    first = second = prev = None
    stack, node = [], root
    while stack or node:
        while node:
            stack.append(node)
            node = node.left
        node = stack.pop()
        if prev and prev.val > node.val:      # an inversion in the inorder sequence
            if first is None:
                first = prev
            second = node
        prev = node
        node = node.right
    first.val, second.val = second.val, first.val
    return root
''', "Swapping two values in a sorted sequence creates one or two 'drops' where a value is bigger than the next.",
      "1) Inorder traversal of a correct BST is increasing; after one swap it has either one inversion (adjacent nodes swapped) or two. 2) Walk inorder keeping the previous node. 3) At the first drop prev.val > node.val, the misplaced larger value is prev → first = prev; at every drop set second = node (the misplaced smaller value is the node of the last drop). 4) Swap first.val and second.val. The traversal stack is the only memory (Morris traversal makes it O(1)).",
      "O(n)", "O(h)", [([1, 3, None, None, 2],), ([3, 1, 4, None, None, 2],), ([2, 3, 1],), ([5, 3, 9, 1, 4, 7, 10, None, None, None, None, 8, 6],)],
      swapped_bst,
      brute='''
def recover_bst(root):
    order = []
    def ino(n):
        if n:
            ino(n.left)
            order.append(n)
            ino(n.right)
    ino(root)
    for n, v in zip(order, sorted(x.val for x in order)):
        n.val = v
    return root
''', cons=["2 ≤ number of nodes ≤ 500", "exactly two values are swapped"]),
    X("Largest BST Subtree", "Hard", "Bounds propagation", "largest_bst_subtree", [("root", "TreeNode")], "int",
      "Given an arbitrary binary tree, return the number of nodes in its largest subtree that is a valid BST (strictly smaller values on the left, strictly larger on the right). A subtree means a node together with **all** of its descendants.",
      '''
def largest_bst_subtree(root):
    best = 0
    def go(node):
        # returns (is_bst, size, min, max) of node's subtree
        nonlocal best
        if node is None:
            return True, 0, float("inf"), float("-inf")
        lb, ls, lmin, lmax = go(node.left)
        rb, rs, rmin, rmax = go(node.right)
        if lb and rb and lmax < node.val < rmin:
            size = ls + rs + 1
            best = max(best, size)
            return True, size, min(lmin, node.val), max(rmax, node.val)
        return False, 0, 0, 0
    go(root)
    return best
''', "Checking every subtree separately is O(n²). Let each subtree report its min, max and BST status to its parent.",
      "1) Post-order: compute the answer for both children first. 2) Each call returns (is_bst, size, min, max) of its subtree; an empty subtree is a BST with min = +∞ and max = −∞ so comparisons always pass. 3) A node roots a BST iff both children are BSTs and left.max < node.val < right.min; its size is the sum plus one and its min/max extend the children's. 4) Track the largest size found. One pass, O(n).",
      "O(n)", "O(h)", [([10, 5, 15, 1, 8, None, 7],), ([4, 2, 7, 2, 3, 5, None, 2, None, None, None, None, None, 1],), ([],), ([1],), ([3, 2, 4, 1],)],
      lambda r, big: (maybe_bst_tree(r, big),),
      brute='''
def largest_bst_subtree(root):
    def ino(n, out):
        if n:
            ino(n.left, out)
            out.append(n.val)
            ino(n.right, out)
        return out
    best, st = 0, [root] if root else []
    while st:
        n = st.pop()
        v = ino(n, [])
        if all(v[i] < v[i + 1] for i in range(len(v) - 1)):
            best = max(best, len(v))
        st += [c for c in (n.left, n.right) if c]
    return best
''', cons=["0 ≤ number of nodes ≤ 300"]),
    X("Closest K Values in a BST", "Hard", "Inorder order", "bst_closest_k", [("root", "TreeNode"), ("target", "int"), ("k", "int")], "List[int]",
      "Return the `k` values of the BST closest to `target`, in ascending order. When two values are equally close, the smaller one is preferred.",
      '''
def bst_closest_k(root, target, k):
    from bisect import bisect_left
    a, stack, node = [], [], root
    while stack or node:
        while node:
            stack.append(node)
            node = node.left
        node = stack.pop()
        a.append(node.val)
        node = node.right
    j = bisect_left(a, target)      # a[j] is the first value >= target
    i = j - 1
    for _ in range(k):              # expand outwards, taking the closer side each time
        if j >= len(a) or (i >= 0 and target - a[i] <= a[j] - target):
            i -= 1
        else:
            j += 1
    return a[i + 1:j]
''', "In sorted order the k closest values form one contiguous window around the target.",
      "1) Inorder traversal yields the sorted values. 2) Binary-search the first position j with a[j] ≥ target; i = j − 1 is the last value below it. 3) Grow a window outwards k times: take a[i] if it is at least as close as a[j] (ties prefer the smaller value), otherwise take a[j]. 4) The window a[i+1 : j] holds the answer, already sorted. (With two BST iterators — predecessor and successor stacks — this becomes O(h + k) time.)",
      "O(n)", "O(n)", [([4, 2, 5, 1, 3], 3, 2), ([8, 4, 12, 2, 6, 10, 14], 9, 3), ([1], 0, 1), ([10, 5, 15], 10, 3)],
      lambda r, big: (lambda t: (t, r.randint(-5, 110), r.randint(1, len(vals(t)))))(bst(r, big, 1)),
      brute="def bst_closest_k(root, target, k):\n    return sorted(sorted(_vals(root), key=lambda v: (abs(v - target), v))[:k])\n", cons=["1 ≤ k ≤ number of nodes ≤ 600"]),
    X("Generate All Structurally Unique BSTs", "Hard", "Construction", "all_unique_bsts", [("n", "int")], "List[TreeNode]",
      "Return every structurally different BST that stores exactly the keys 1 … `n` (in any order).",
      '''
def all_unique_bsts(n):
    from functools import lru_cache
    @lru_cache(None)
    def build(lo, hi):
        if lo > hi:
            return [None]
        out = []
        for root in range(lo, hi + 1):
            for left in build(lo, root - 1):
                for right in build(root + 1, hi):
                    out.append(TreeNode(root, left, right))
        return out
    return build(1, n) if n else []
''', "Choose the root, then pair every possible left subtree with every possible right subtree.",
      "1) For a key range [lo, hi], each key r can be the root. 2) Recursively generate all BSTs for [lo, r−1] and for [r+1, hi]; every combination of one left tree and one right tree gives a distinct tree with root r. 3) An empty range contributes exactly one option: no subtree. 4) Memoising each range lets subtrees be shared between results, which is safe because they are never modified. The output size is the Catalan number C(n).",
      "O(C(n) · n)", "O(C(n) · n)", [(3,), (1,), (2,), (4,), (6,)],
      lambda r, big: (8 if big else r.randint(1, 6),),
      brute='''
def all_unique_bsts(n):
    from itertools import permutations
    seen = {}
    for p in permutations(range(1, n + 1)):
        t = _level(_insert_all(p))
        seen[tuple(t)] = t
    return list(seen.values())
''', cons=["1 ≤ n ≤ 8"], compare="unordered"),
    X("Merge Two BSTs Into One Balanced BST", "Hard", "Construction", "merge_into_balanced", [("a", "TreeNode"), ("b", "TreeNode")], "TreeNode",
      "All values across both BSTs are distinct. Build one height-balanced BST containing all of them (root = element at index (n−1)//2 of the sorted values, recursively) in linear time.",
      '''
def merge_into_balanced(a, b):
    def inorder(root):
        out, stack, node = [], [], root
        while stack or node:
            while node:
                stack.append(node)
                node = node.left
            node = stack.pop()
            out.append(node.val)
            node = node.right
        return out
    x, y = inorder(a), inorder(b)
    merged, i, j = [], 0, 0
    while i < len(x) or j < len(y):
        if j == len(y) or (i < len(x) and x[i] < y[j]):
            merged.append(x[i])
            i += 1
        else:
            merged.append(y[j])
            j += 1
    def build(lo, hi):
        if lo > hi:
            return None
        mid = (lo + hi) // 2
        return TreeNode(merged[mid], build(lo, mid - 1), build(mid + 1, hi))
    return build(0, len(merged) - 1)
''', "Three linear steps: flatten both trees, merge the sorted lists, rebuild from the middle.",
      "1) Inorder traversal of each BST produces two sorted lists. 2) Merge them like in merge sort into one sorted list. 3) Build the balanced BST recursively: the middle element is the root, the halves become the subtrees. 4) Inserting one tree's nodes into the other would be O(n log n) at best and could leave the tree unbalanced; this is O(n + m).",
      "O(n + m)", "O(n + m)", [([3, 1, 5], [4, 2, 6]), ([], [2, 1, 3]), ([], []), ([10], [5, None, 20])],
      unique_vals_two,
      brute="def merge_into_balanced(a, b):\n    return _balanced(sorted(_vals(a) + _vals(b)))\n", cons=["0 ≤ total nodes ≤ 600"]),
    X("Verify a Postorder Sequence of a BST", "Hard", "Bounds propagation", "is_bst_postorder", [("post", "List[int]")], "bool",
      "Given distinct values, return True if they could be the postorder traversal of some BST. Aim for O(n).",
      '''
def is_bst_postorder(post):
    high = float("inf")
    stack = []
    for x in reversed(post):          # reversed postorder = root, right, left
        if x > high:
            return False
        while stack and stack[-1] > x:
            high = stack.pop()        # we moved into the left subtree of high
        stack.append(x)
    return True
''', "Reverse the postorder: it becomes root → right subtree → left subtree, a mirror image of preorder.",
      "1) Read the sequence backwards so each root appears before its subtrees, right subtree first. 2) Keep a stack and an upper bound high (initially +∞). 3) For each x: if x > high it would belong to the right of an ancestor whose left subtree we already entered → invalid. 4) While the top of the stack is larger than x, pop it into high: x is in that node's left subtree, so all later values must be smaller than it. 5) Push x. Linear time.",
      "O(n)", "O(n)", [([1, 3, 2, 5, 7, 6, 4],), ([1, 6, 3, 2, 5],), ([],), ([2, 1],), ([5, 2, 6, 1, 3],)],
      lambda r, big: ((postorder_of(bst(r, big, 0, 9)),) if r.random() < 0.5 else (r.sample(range(1, 2000), 300) if big else r.sample(range(1, 30), r.randint(0, 7)),)),
      brute='''
def is_bst_postorder(post):
    root = _insert_all(list(post)[::-1])
    out = []
    def go(n):
        if n:
            go(n.left)
            go(n.right)
            out.append(n.val)
    go(root)
    return out == list(post)
''', cons=["0 ≤ len(post) ≤ 300", "values are distinct"]),
    X("Nearby Almost-Duplicate Values", "Hard", "Range queries", "nearby_almost_duplicate", [("nums", "List[int]"), ("k", "int"), ("t", "int")], "bool",
      "Return True if there are two different indices i and j with |i − j| ≤ `k` and |nums[i] − nums[j]| ≤ `t`.",
      '''
def nearby_almost_duplicate(nums, k, t):
    from bisect import bisect_left, insort
    window = []                       # sorted values of the last k elements (an ordered set)
    for i, x in enumerate(nums):
        p = bisect_left(window, x - t)    # smallest value >= x - t
        if p < len(window) and window[p] <= x + t:
            return True
        insort(window, x)
        if len(window) > k:
            window.pop(bisect_left(window, nums[i - k]))
    return False
''', "Keep the last k values in an ordered structure and ask for the ceiling of x − t.",
      "1) Slide a window over the previous k elements, stored in sorted order (a balanced BST / TreeSet; a sorted list with binary search here). 2) For a new x, any partner must lie in [x − t, x + t]: look up the smallest window value ≥ x − t and check whether it is ≤ x + t. 3) Insert x, and remove nums[i − k] once the window holds more than k values. 4) With a balanced BST each step is O(log k). (A bucket of width t + 1 per value gives O(1) per step.)",
      "O(n log k)", "O(k)", [([1, 2, 3, 1], 3, 0), ([1, 5, 9, 1, 5, 9], 2, 3), ([1, 0, 1, 1], 1, 2), ([], 1, 1), ([4], 0, 5)],
      lambda r, big: (lambda a: (a, r.randint(0, 6 if not big else 30), r.randint(0, 4)))([r.randint(-60, 60) if not big else r.randint(-10**6, 10**6) for _ in range(800 if big else r.randint(0, 10))]),
      brute="def nearby_almost_duplicate(nums, k, t):\n    return any(abs(nums[i] - nums[j]) <= t for i in range(len(nums)) for j in range(i + 1, min(len(nums), i + k + 1)))\n",
      cons=["0 ≤ len(nums) ≤ 800", "0 ≤ k, t"]),
    X("Least Greater Element on the Right", "Hard", "Range queries", "least_greater_right", [("nums", "List[int]")], "List[int]",
      "For every index i, return the smallest value among nums[i+1:] that is strictly greater than nums[i], or −1 if there is none.",
      '''
def least_greater_right(nums):
    from bisect import bisect_right, insort
    seen, out = [], [0] * len(nums)      # seen: values to the right, kept sorted (ordered set)
    for i in range(len(nums) - 1, -1, -1):
        p = bisect_right(seen, nums[i])  # successor query
        out[i] = seen[p] if p < len(seen) else -1
        insort(seen, nums[i])
    return out
''', "Scan from the right, inserting into a BST; each element's answer is its successor among what is already inserted.",
      "1) Process indices from right to left so that, at index i, the structure contains exactly the values to its right. 2) Ask the structure for the successor of nums[i]: the smallest stored value strictly greater than it (−1 if none). 3) Insert nums[i]. 4) With a self-balancing BST (TreeSet) each query/insert is O(log n); a plain BST works the same way, as does a sorted list with binary search for moderate n.",
      "O(n log n)", "O(n)", [([8, 58, 71, 18, 31, 32, 63, 92, 43, 3, 91, 93, 25, 80, 28],), ([2, 6, 9, 1, 3, 2],), ([],), ([5, 5, 5],), ([1, 2, 3],)],
      stream_vals,
      brute="def least_greater_right(nums):\n    return [min([y for y in nums[i + 1:] if y > x], default=-1) for i, x in enumerate(nums)]\n", cons=["0 ≤ len(nums) ≤ 400"]),
    X("Minimum Swaps to Turn a Binary Tree Into a BST", "Hard", "Inorder order", "min_swaps_to_bst", [("arr", "List[int]")], "int",
      "`arr` stores a complete binary tree with distinct values (children of index i are 2i+1 and 2i+2). In one swap you exchange the values of any two nodes. Return the minimum number of swaps needed to make the tree a BST.",
      '''
def min_swaps_to_bst(arr):
    seq = []
    def ino(i):
        if i < len(arr):
            ino(2 * i + 1)
            seq.append(arr[i])
            ino(2 * i + 2)
    ino(0)
    pos = {v: i for i, v in enumerate(sorted(seq))}   # where each value must end up
    seen = [False] * len(seq)
    swaps = 0
    for i in range(len(seq)):
        length = 0
        j = i
        while not seen[j]:          # walk one cycle of the permutation
            seen[j] = True
            j = pos[seq[j]]
            length += 1
        if length:
            swaps += length - 1
    return swaps
''', "A tree is a BST exactly when its inorder sequence is sorted — so the question becomes 'minimum swaps to sort an array'.",
      "1) The shape is fixed, so only values move. Write down the inorder sequence of the tree. 2) The tree becomes a BST iff that sequence becomes sorted, and swapping two node values swaps two entries of the sequence. 3) Minimum swaps to sort a permutation = Σ (cycle length − 1) over the cycles of the mapping 'current position → sorted position'. 4) Find cycles with a visited array.",
      "O(n log n)", "O(n)", [([5, 6, 7, 8, 9, 10, 11],), ([1, 2, 3],), ([],), ([2, 1, 3],), ([4, 2, 6, 1, 3, 5, 7],)],
      complete_tree_arr,
      brute='''
def min_swaps_to_bst(arr):
    seq = []
    def ino(i):
        if i < len(arr):
            ino(2 * i + 1)
            seq.append(arr[i])
            ino(2 * i + 2)
    ino(0)
    target = sorted(seq)
    swaps = 0
    for i in range(len(seq)):          # selection-style: put the right value at i
        if seq[i] != target[i]:
            j = seq.index(target[i], i)
            seq[i], seq[j] = seq[j], seq[i]
            swaps += 1
    return swaps
''', cons=["0 ≤ len(arr) ≤ 300", "values are distinct"], comp=["Amazon", "Samsung", "Microsoft"]),
    X("Stream as Disjoint Intervals", "Hard", "Range queries", "stream_disjoint_intervals", [("nums", "List[int]")], "List[List[int]]",
      "Non-negative integers arrive one by one. After all of them have arrived, return the set of numbers seen as a sorted list of disjoint intervals `[start, end]`. Your structure should support adding a number in O(log n) by merging with its neighbouring intervals (as with a BST keyed by interval start).",
      '''
def stream_disjoint_intervals(nums):
    from bisect import bisect_right
    starts, end = [], {}             # sorted interval starts -> their ends
    for x in nums:
        i = bisect_right(starts, x) - 1          # interval with the largest start <= x
        if i >= 0 and end[starts[i]] >= x:
            continue                             # already covered
        left = i >= 0 and end[starts[i]] == x - 1
        right = i + 1 < len(starts) and starts[i + 1] == x + 1
        if left and right:                       # bridges two intervals
            end[starts[i]] = end.pop(starts.pop(i + 1))
        elif left:
            end[starts[i]] = x
        elif right:
            s = starts[i + 1]
            starts[i + 1] = x
            end[x] = end.pop(s)
        else:
            starts.insert(i + 1, x)
            end[x] = x
    return [[s, end[s]] for s in starts]
''', "For a new number only two intervals matter: the one starting at or before it (floor) and the one starting right after it.",
      "1) Keep intervals keyed by their start in sorted order (TreeMap / BST; a sorted list here). 2) For x, find the floor interval (largest start ≤ x). If it already covers x, ignore x. 3) Check whether x extends the floor interval (its end is x − 1) and/or the next interval (its start is x + 1). 4) Both → merge the two intervals into one; one side → extend it; neither → insert [x, x]. 5) Intervals stay disjoint and sorted, so the answer is simply read out in order.",
      "O(n log n) with a balanced BST", "O(n)", [([1, 3, 7, 2, 6],), ([5, 5, 5],), ([0],), ([4, 2, 3, 1, 9, 8, 10],)],
      stream_vals,
      brute='''
def stream_disjoint_intervals(nums):
    out = []
    for x in sorted(set(nums)):
        if out and out[-1][1] == x - 1:
            out[-1][1] = x
        else:
            out.append([x, x])
    return out
''', cons=["1 ≤ len(nums) ≤ 400", "0 ≤ nums[i] ≤ 10^4"]),
    X("Depths of BST Insertions", "Hard", "Ordered descent", "bst_insert_depths", [("nums", "List[int]")], "List[int]",
      "Distinct values are inserted one by one into an initially empty (unbalanced) BST. Return the depth of each newly inserted node (the first one has depth 0). Naive insertion takes O(n²) on sorted input — do better.",
      '''
def bst_insert_depths(nums):
    from bisect import bisect_left, insort
    keys, depth, out = [], {}, []
    for x in nums:
        p = bisect_left(keys, x)
        d = -1
        if p > 0:
            d = max(d, depth[keys[p - 1]])     # predecessor
        if p < len(keys):
            d = max(d, depth[keys[p]])         # successor
        depth[x] = d + 1
        out.append(d + 1)
        insort(keys, x)
    return out
''', "A new key becomes a child of either its current predecessor or its current successor — whichever is deeper.",
      "1) When x is inserted, its search path passes both its predecessor and its successor among the keys already present (one is an ancestor of the other). 2) x hangs below the deeper of the two: the predecessor's right slot or the successor's left slot is the empty one. 3) So depth(x) = 1 + max(depth(pred), depth(succ)), using −1 for a missing neighbour. 4) Find pred/succ with an ordered set (balanced BST, or a sorted list + binary search) in O(log n) instead of walking a possibly O(n)-deep tree.",
      "O(n log n)", "O(n)", [([4, 2, 6, 1, 3, 5, 7],), ([1, 2, 3, 4],), ([10],), ([5, 1, 9, 3, 7, 2],)],
      lambda r, big: ((sorted(r.sample(range(1, 5000), 800)) if r.random() < 0.5 else r.sample(range(1, 5000), 800)) if big else r.sample(range(1, 40), r.randint(1, 10)),),
      brute='''
def bst_insert_depths(nums):
    root, out = None, []
    for v in nums:
        if root is None:
            root = TreeNode(v)
            out.append(0)
            continue
        cur, d = root, 0
        while True:
            d += 1
            nxt = cur.left if v < cur.val else cur.right
            if nxt is None:
                if v < cur.val:
                    cur.left = TreeNode(v)
                else:
                    cur.right = TreeNode(v)
                break
            cur = nxt
        out.append(d)
    return out
''', cons=["1 ≤ len(nums) ≤ 800", "values are distinct"]),
    X("Floor Among Earlier Elements", "Hard", "Range queries", "floor_among_earlier", [("nums", "List[int]")], "List[int]",
      "For every index i, return the largest value among nums[:i] that is ≤ nums[i], or −1 if none exists.",
      '''
def floor_among_earlier(nums):
    from bisect import bisect_right, insort
    seen, out = [], []
    for x in nums:
        p = bisect_right(seen, x)        # values <= x are seen[:p]
        out.append(seen[p - 1] if p else -1)
        insort(seen, x)
    return out
''', "Insert elements left to right into an ordered set and ask for the floor before inserting.",
      "1) Scan left to right; the ordered set (BST) holds exactly the earlier elements. 2) Before inserting nums[i], query the floor: the largest stored value ≤ nums[i]. 3) Record it (−1 if none) and insert nums[i]. 4) With a balanced BST each step is O(log n).",
      "O(n log n)", "O(n)", [([5, 2, 8, 6, 1, 7],), ([3, 3, 1],), ([],), ([1, 2, 3, 4],)],
      stream_vals,
      brute="def floor_among_earlier(nums):\n    return [max([y for y in nums[:i] if y <= x], default=-1) for i, x in enumerate(nums)]\n", cons=["0 ≤ len(nums) ≤ 400"]),
    X("Same BST From Two Insertion Orders", "Hard", "Bounds propagation", "same_bst_orders", [("a", "List[int]"), ("b", "List[int]")], "bool",
      "Two arrays of distinct values are each inserted, left to right, into an empty BST. Return True if they produce identical trees — without building either tree.",
      '''
def same_bst_orders(a, b):
    def same(x, y):
        if len(x) != len(y):
            return False
        if not x:
            return True
        if x[0] != y[0]:
            return False                    # different roots
        r = x[0]
        # the left subtree is built from the smaller values in their original order, same for the right
        return (same([v for v in x if v < r], [v for v in y if v < r]) and
                same([v for v in x if v > r], [v for v in y if v > r]))
    return same(list(a), list(b))
''', "The first element is the root. Which elements end up in its left subtree, and in what order are they inserted there?",
      "1) Both arrays must start with the same value, since the first inserted value is the root. 2) The values smaller than the root build the left subtree, inserted in exactly the order they appear in the array; the larger values build the right subtree the same way. 3) So the trees are identical iff the roots match and, recursively, the 'smaller' subsequences give the same tree and the 'larger' subsequences give the same tree. 4) This costs O(n²) in the worst case but uses no tree nodes; an O(n) variant tracks (lo, hi) bounds and finds the next element inside the bounds in each array.",
      "O(n²)", "O(n)", [([2, 4, 1, 3], [2, 4, 3, 1]), ([8, 3, 6, 1, 4, 7, 10, 14, 13], [8, 10, 14, 3, 6, 4, 1, 7, 13]), ([2, 4, 1, 3], [2, 1, 4, 3, 5]), ([], []), ([3, 1], [1, 3])],
      lambda r, big: two_orders(r, big),
      brute="def same_bst_orders(a, b):\n    return _level(_insert_all(a)) == _level(_insert_all(b))\n", cons=["0 ≤ len(a), len(b) ≤ 300"]),
]

# ================================================================== Advanced
def two_orders(r, big):
    n = 300 if big else r.randint(0, 8)
    a = r.sample(range(1, 3 * n + 5), n)
    if r.random() < 0.35:
        b = list(a)
        r.shuffle(b)
        return (a, b)
    # another insertion order of the same BST: repeatedly insert any value whose ancestors are all inserted
    kids, root = {}, None
    for v in a:
        if root is None:
            root = v
            continue
        cur = root
        while True:
            side = v > cur
            if (cur, side) not in kids:
                kids[(cur, side)] = v
                break
            cur = kids[(cur, side)]
    b, frontier = [], [root] if a else []
    while frontier:
        v = frontier.pop(r.randrange(len(frontier)))
        b.append(v)
        frontier += [kids[(v, s)] for s in (False, True) if (v, s) in kids]
    if b and r.random() < 0.3:
        i, j = r.randrange(len(b)), r.randrange(len(b))
        b[i], b[j] = b[j], b[i]
    return (a, b)


def ost_ops(r, big):
    n = 600 if big else r.randint(1, 12)
    present, ops = [], []
    for _ in range(n):
        c = r.random()
        if c < 0.45 or not present:
            v = r.randint(1, 3000 if big else 30)
            ops.append(["insert", v])
            if v not in present:
                present.append(v)
        elif c < 0.6:
            v = r.choice(present)
            present.remove(v)
            ops.append(["delete", v])
        elif c < 0.8:
            ops.append(["kth", r.randint(1, len(present))])
        else:
            ops.append(["rank", r.randint(0, 3000 if big else 30)])
    return (ops,)


def range_module_ops(r, big):
    n = 300 if big else r.randint(1, 10)
    ops = []
    for _ in range(n):
        a = r.randint(0, 200 if big else 20)
        b = a + r.randint(1, 40 if big else 8)
        ops.append([r.choice(["add", "add", "remove", "query"]), a, b])
    return (ops,)


ADV = [
    X("Reorderings That Give the Same BST", "Advanced", "Construction", "same_bst_reorderings", [("nums", "List[int]")], "int",
      "`nums` is a permutation of 1 … n inserted in order into an empty BST. Count the **other** orderings of `nums` that produce exactly the same BST, modulo 1,000,000,007.",
      '''
def same_bst_reorderings(nums):
    MOD = 10**9 + 7
    n = len(nums)
    C = [[1] * (n + 1) for _ in range(n + 1)]       # Pascal's triangle
    for i in range(2, n + 1):
        for j in range(1, i):
            C[i][j] = (C[i - 1][j - 1] + C[i - 1][j]) % MOD
    def ways(seq):
        if len(seq) <= 2:
            return 1
        root = seq[0]
        left = [x for x in seq if x < root]
        right = [x for x in seq if x > root]
        # interleave left and right sequences in any way, keeping each one's internal order
        return C[len(left) + len(right)][len(left)] * ways(left) % MOD * ways(right) % MOD
    return (ways(nums) - 1) % MOD
''', "The root must come first; after that the left-subtree keys and right-subtree keys may be interleaved freely, as long as each group keeps a valid order of its own.",
      "1) The first element is the root and must stay first. 2) Split the rest into the keys smaller than the root (left subtree) and larger (right subtree), each keeping its relative order. 3) Any interleaving of the two groups builds the same tree, because left and right keys never meet on a search path: there are C(L + R, L) interleavings. 4) Multiply by the counts for each group recursively: ways(seq) = C(L+R, L) · ways(left) · ways(right). 5) Subtract 1 to exclude the original ordering; precompute binomials with Pascal's triangle mod p.",
      "O(n²)", "O(n²)", [([2, 1, 3],), ([3, 4, 5, 1, 2],), ([1, 2, 3],), ([1],), ([3, 1, 2, 5, 4, 6],)],
      lambda r, big: (lambda n: (r.sample(range(1, n + 1), n),))(300 if big else r.randint(1, 7)),
      brute='''
def same_bst_reorderings(nums):
    import sys
    from itertools import permutations
    if len(nums) > 8:
        # exact DP on insertion order (independent of the recursive split): count topological orders of the tree
        from math import comb
        root = _insert_all(nums)
        def go(n):
            if n is None:
                return 1, 0
            a, x = go(n.left)
            b, y = go(n.right)
            return a * b * comb(x + y, x), x + y + 1
        return (go(root)[0] - 1) % (10**9 + 7)
    target = _level(_insert_all(nums))
    return sum(1 for p in permutations(nums) if _level(_insert_all(p)) == target) - 1
''', cons=["1 ≤ n ≤ 300", "nums is a permutation of 1..n"]),
    X("Odd-Even Jumps", "Advanced", "Range queries", "odd_even_jumps", [("arr", "List[int]")], "int",
      "From index i you make jumps numbered 1, 2, 3, …. On an **odd** jump go to the index j > i with the smallest arr[j] ≥ arr[i]; on an **even** jump go to the index j > i with the largest arr[j] ≤ arr[i]. Ties go to the smallest such j; if no j exists, you are stuck. A start index is good if you can reach the last index. Count the good start indices.",
      '''
def odd_even_jumps(arr):
    from bisect import bisect_left, bisect_right, insort
    n = len(arr)
    odd, even = [False] * n, [False] * n      # can reach the end if the next jump is odd / even
    odd[-1] = even[-1] = True
    keys, first = [], {}                      # ordered set of values to the right, value -> leftmost index
    insort(keys, arr[-1])
    first[arr[-1]] = n - 1
    for i in range(n - 2, -1, -1):
        x = arr[i]
        p = bisect_left(keys, x)              # ceiling of x
        if p < len(keys):
            odd[i] = even[first[keys[p]]]
        q = bisect_right(keys, x) - 1         # floor of x
        if q >= 0:
            even[i] = odd[first[keys[q]]]
        if x not in first:
            insort(keys, x)
        first[x] = i                          # leftmost index wins ties
    return sum(odd)
''', "Process indices from right to left; each odd jump lands on the ceiling and each even jump on the floor among values to the right.",
      "1) Define odd[i] / even[i] = whether starting at i with an odd / even jump reaches the end; both are True at the last index. 2) Scan from right to left keeping an ordered map (BST / TreeMap) from value to its leftmost index seen so far. 3) The odd jump from i lands on the ceiling of arr[i] in that map, so odd[i] = even[ceiling index]; the even jump lands on the floor, so even[i] = odd[floor index]. 4) Insert arr[i] (overwriting with the smaller index). 5) Every start begins with jump 1 (odd), so the answer is the count of odd[i] = True.",
      "O(n log n)", "O(n)", [([10, 13, 12, 14, 15],), ([2, 3, 1, 1, 4],), ([5, 1, 3, 4, 2],), ([1],), ([1, 1, 1],)],
      lambda r, big: ([r.randint(0, 3000 if big else 9) for _ in range(800 if big else r.randint(1, 10))],),
      brute='''
def odd_even_jumps(arr):
    n = len(arr)
    nxt = {}
    for i in range(n):
        up = [(arr[j], j) for j in range(i + 1, n) if arr[j] >= arr[i]]
        down = [(-arr[j], j) for j in range(i + 1, n) if arr[j] <= arr[i]]
        nxt[i, 1] = min(up)[1] if up else None
        nxt[i, 0] = min(down)[1] if down else None
    good = 0
    for s in range(n):
        i, odd = s, 1
        while i is not None and i != n - 1:
            i, odd = nxt[i, odd], 1 - odd
        good += i == n - 1
    return good
''', cons=["1 ≤ len(arr) ≤ 800"]),
    X("Optimal Binary Search Tree Cost", "Advanced", "Construction", "optimal_bst_cost", [("freq", "List[int]")], "int",
      "Keys k₁ < k₂ < … < kₙ are searched `freq[i]` times each. The cost of a BST is Σ freq[i] × (depth of kᵢ + 1). Return the minimum cost over all BSTs on these keys.",
      '''
def optimal_bst_cost(freq):
    n = len(freq)
    pre = [0]
    for f in freq:
        pre.append(pre[-1] + f)
    # cost[i][j] = optimal cost for keys i..j-1 (half-open)
    cost = [[0] * (n + 1) for _ in range(n + 1)]
    for length in range(1, n + 1):
        for i in range(n - length + 1):
            j = i + length
            best = min(cost[i][r] + cost[r + 1][j] for r in range(i, j))
            cost[i][j] = best + pre[j] - pre[i]   # every key in the range moves one level deeper
    return cost[0][n]
''', "Choose a root for a key range; both sides become independent subproblems one level deeper.",
      "1) Let cost[i][j] be the best cost for keys i..j−1. 2) If key r is the root, the keys left of it form the left subtree and the keys right of it the right subtree. 3) Hanging both under r pushes every key in the range one level deeper, which adds the total frequency of the range: cost[i][j] = min over r (cost[i][r] + cost[r+1][j]) + sum(freq[i..j−1]). 4) Fill the table by increasing range length with prefix sums for the range totals. O(n³), or O(n²) with Knuth's optimisation.",
      "O(n³)", "O(n²)", [([34, 8, 50],), ([10, 12],), ([5],), ([],), ([4, 2, 6, 3],)],
      lambda r, big: ([r.randint(1, 50) for _ in range(35 if big else r.randint(0, 7))],),
      brute='''
def optimal_bst_cost(freq):
    from functools import lru_cache
    @lru_cache(None)
    def best(i, j, depth):          # keys i..j-1 hanging at the given depth
        if i >= j:
            return 0
        return min(freq[r] * depth + best(i, r, depth + 1) + best(r + 1, j, depth + 1) for r in range(i, j))
    return best(0, len(freq), 1)
''', cons=["0 ≤ n ≤ 35", "1 ≤ freq[i] ≤ 50"], comp=PROD + ["Samsung"]),
    X("Order-Statistic BST Operations", "Advanced", "Range queries", "order_statistic_ops", [("ops", "List[List]")], "List[int]",
      "Maintain a set of distinct integers under these operations: `[\"insert\", x]` (ignore if present), `[\"delete\", x]` (x is present), `[\"kth\", k]` returns the k-th smallest element (1 ≤ k ≤ size), `[\"rank\", x]` returns how many elements are < x. Return the answers of all kth/rank queries. Each operation should run in O(log n) — store a subtree size in every BST node.",
      '''
def order_statistic_ops(ops):
    import random
    rng = random.Random(7)
    class Node:
        __slots__ = ("key", "pri", "left", "right", "size")
        def __init__(self, key):
            self.key, self.pri, self.left, self.right, self.size = key, rng.random(), None, None, 1
    def sz(t):
        return t.size if t else 0
    def upd(t):
        t.size = 1 + sz(t.left) + sz(t.right)
    def split(t, key):              # (< key, >= key)
        if t is None:
            return None, None
        if t.key < key:
            a, b = split(t.right, key)
            t.right = a
            upd(t)
            return t, b
        a, b = split(t.left, key)
        t.left = b
        upd(t)
        return a, t
    def merge(a, b):                # all keys of a < all keys of b
        if not a or not b:
            return a or b
        if a.pri > b.pri:
            a.right = merge(a.right, b)
            upd(a)
            return a
        b.left = merge(a, b.left)
        upd(b)
        return b
    root, keys, out = None, set(), []
    for op, x in ops:
        if op == "insert" and x not in keys:
            keys.add(x)
            a, b = split(root, x)
            root = merge(merge(a, Node(x)), b)
        elif op == "delete":
            keys.discard(x)
            a, b = split(root, x)
            _, c = split(b, x + 1)
            root = merge(a, c)
        elif op == "kth":
            t, k = root, x
            while True:                         # descend using subtree sizes
                if k <= sz(t.left):
                    t = t.left
                elif k == sz(t.left) + 1:
                    out.append(t.key)
                    break
                else:
                    k -= sz(t.left) + 1
                    t = t.right
        elif op == "rank":
            t, r = root, 0
            while t:
                if t.key < x:
                    r += sz(t.left) + 1
                    t = t.right
                else:
                    t = t.left
            out.append(r)
    return out
''', "If each node knows the size of its subtree, you can find the k-th key or the rank of a key with one root-to-leaf walk.",
      "1) Augment every BST node with size = 1 + size(left) + size(right) and keep it correct after every structural change. 2) kth(k): at a node with L = size(left): if k ≤ L go left; if k = L + 1 this node is the answer; otherwise subtract L + 1 and go right. 3) rank(x): walk down; whenever you move right past a node with key < x, add size(left) + 1. 4) To keep the height O(log n) use a balanced BST — the reference uses a treap (random priorities) with split/merge, which makes insert and delete short to write.",
      "O(log n) expected per op", "O(n)", [([["insert", 5], ["insert", 1], ["insert", 9], ["kth", 2], ["rank", 6], ["delete", 5], ["kth", 2], ["rank", 5]],), ([["insert", 3], ["rank", 3], ["rank", 4]],), ([["insert", 2], ["insert", 2], ["kth", 1]],)],
      ost_ops,
      brute='''
def order_statistic_ops(ops):
    s, out = set(), []
    for op, x in ops:
        if op == "insert":
            s.add(x)
        elif op == "delete":
            s.discard(x)
        elif op == "kth":
            out.append(sorted(s)[x - 1])
        else:
            out.append(sum(1 for v in s if v < x))
    return out
''', cons=["1 ≤ len(ops) ≤ 600"]),
    X("Range Module", "Advanced", "Range queries", "range_module", [("ops", "List[List]")], "List[bool]",
      "Track a set of real numbers built from half-open ranges. `[\"add\", l, r]` adds every number in [l, r); `[\"remove\", l, r]` removes every number in [l, r); `[\"query\", l, r]` asks whether **every** number in [l, r) is currently tracked. Return the answers to the queries in order.",
      '''
def range_module(ops):
    from bisect import bisect_left, bisect_right
    pts = []      # sorted boundaries: tracked = [pts[0], pts[1]) U [pts[2], pts[3]) U ...
    out = []
    for op, l, r in ops:
        i, j = bisect_left(pts, l), bisect_right(pts, r)
        if op == "add":
            # keep l / r as new boundaries only if they fall outside an existing interval
            pts[i:j] = ([l] if i % 2 == 0 else []) + ([r] if j % 2 == 0 else [])
        elif op == "remove":
            pts[i:j] = ([l] if i % 2 == 1 else []) + ([r] if j % 2 == 1 else [])
        else:
            i, j = bisect_right(pts, l), bisect_left(pts, r)
            out.append(i == j and i % 2 == 1)
    return out
''', "Store the tracked set as a sorted list of interval boundaries; the parity of a position tells you whether you are inside or outside.",
      "1) Keep sorted boundaries b0 < b1 < b2 < …: the tracked set is [b0, b1) ∪ [b2, b3) ∪ …, so an insertion position with odd index means 'inside an interval'. 2) add(l, r): every boundary inside [l, r] disappears; l is kept as a boundary only if it lands outside an interval (even position), r only if its position is even too. 3) remove(l, r) is the mirror: keep l / r only if they land inside an interval (odd position). 4) query(l, r): [l, r) is fully tracked iff no boundary lies strictly inside and l is inside an interval (bisect_right(l) is odd and equals bisect_left(r)). 5) In a balanced BST / TreeMap each operation costs O(log n + boundaries removed).",
      "O(n) per update with a list, O(log n) amortised with a BST", "O(n)", [([["add", 10, 20], ["remove", 14, 16], ["query", 10, 14], ["query", 13, 15], ["query", 16, 17]],), ([["query", 1, 2], ["add", 1, 3], ["query", 1, 3], ["query", 2, 4]],), ([["add", 1, 5], ["add", 5, 9], ["query", 2, 8]],)],
      range_module_ops,
      brute='''
def range_module(ops):
    s, out = set(), []
    for op, l, r in ops:
        pts = set(x / 2 for x in range(2 * l, 2 * r))      # sample every half-integer in [l, r)
        if op == "add":
            s |= pts
        elif op == "remove":
            s -= pts
        else:
            out.append(pts <= s)
    return out
''', cons=["1 ≤ len(ops) ≤ 300", "0 ≤ l < r ≤ 10^9"], comp=["Google", "Amazon", "Uber"]),
    X("Count BSTs of Bounded Height", "Advanced", "Construction", "count_bsts_height_at_most", [("n", "int"), ("h", "int")], "int",
      "Return the number of structurally different BSTs on the keys 1 … `n` whose height (number of edges on the longest root-to-leaf path) is at most `h`, modulo 1,000,000,007. An empty tree has height −1.",
      '''
def count_bsts_height_at_most(n, h):
    MOD = 10**9 + 7
    # f[d][k] = number of BSTs with k keys and height <= d - 1  (d = allowed number of levels)
    f = [[0] * (n + 1) for _ in range(h + 2)]
    for d in range(h + 2):
        f[d][0] = 1
    for d in range(1, h + 2):
        for k in range(1, n + 1):
            f[d][k] = sum(f[d - 1][r - 1] * f[d - 1][k - r] for r in range(1, k + 1)) % MOD
    return f[h + 1][n]
''', "Extend the 'choose a root' count with one more parameter: how many levels the subtree may use.",
      "1) Let f[d][k] be the number of BSTs with k keys that fit in d levels (height ≤ d − 1); an empty tree always fits, so f[d][0] = 1. 2) Picking key r as the root leaves r − 1 keys on the left and k − r on the right, and both subtrees must fit in d − 1 levels. 3) So f[d][k] = Σ_r f[d−1][r−1] · f[d−1][k−r], with f[0][k] = 0 for k > 0. 4) The answer is f[h+1][n]. Time O(h·n²).",
      "O(h · n²)", "O(h · n)", [(3, 1), (3, 2), (0, 0), (1, 0), (7, 3)],
      lambda r, big: ((120, 12) if big else (r.randint(0, 9), r.randint(0, 8))),
      brute='''
def count_bsts_height_at_most(n, h):
    from functools import lru_cache
    @lru_cache(None)
    def at_most(k, d):              # BSTs with k keys and height <= d, by trying every root
        if k == 0:
            return 1
        if d < 0:
            return 0
        return sum(at_most(r - 1, d - 1) * at_most(k - r, d - 1) for r in range(1, k + 1))
    return at_most(n, h) % (10**9 + 7)
''', cons=["0 ≤ n ≤ 120", "0 ≤ h ≤ 12"]),
    X("Maximum Sum BST in a Binary Tree", "Advanced", "Bounds propagation", "max_sum_bst", [("root", "TreeNode")], "int",
      "Values may be negative. Return the maximum sum of all keys of any subtree (a node with all its descendants) that is a valid BST. The empty subtree counts, so the answer is at least 0.",
      '''
def max_sum_bst(root):
    best = 0
    def go(node):
        # returns (is_bst, sum, min, max)
        nonlocal best
        if node is None:
            return True, 0, float("inf"), float("-inf")
        lb, ls, lmin, lmax = go(node.left)
        rb, rs, rmin, rmax = go(node.right)
        if lb and rb and lmax < node.val < rmin:
            s = ls + rs + node.val
            best = max(best, s)
            return True, s, min(lmin, node.val), max(rmax, node.val)
        return False, 0, 0, 0
    go(root)
    return best
''', "Same post-order summary as 'largest BST subtree', but carry the subtree sum instead of its size — and remember sums can be negative.",
      "1) Post-order traversal; every call returns (is_bst, sum, min, max) of its subtree, with the empty subtree = (True, 0, +∞, −∞). 2) A node roots a BST iff both children do and left.max < node.val < right.min. 3) Then its sum is left.sum + right.sum + node.val; update the global best. 4) A non-BST child makes every ancestor non-BST, so return a 'False' summary. 5) Because values can be negative, a small BST can beat a larger one — that is why every BST subtree is considered, and the empty tree gives the floor of 0.",
      "O(n)", "O(h)", [([1, 4, 3, 2, 4, 2, 5, None, None, None, None, None, None, 4, 6],), ([4, 3, None, 1, 2],), ([-4, -2, -5],), ([2, 1, 3],), ([5, 4, 8, 3, None, 6, 3],)],
      lambda r, big: (maybe_bst_tree(r, big, -20, 30),),
      brute='''
def max_sum_bst(root):
    def ino(n, out):
        if n:
            ino(n.left, out)
            out.append(n.val)
            ino(n.right, out)
        return out
    best, st = 0, [root] if root else []
    while st:
        n = st.pop()
        v = ino(n, [])
        if all(v[i] < v[i + 1] for i in range(len(v) - 1)):
            best = max(best, sum(v))
        st += [c for c in (n.left, n.right) if c]
    return best
''', cons=["0 ≤ number of nodes ≤ 300", "−10^4 ≤ values ≤ 10^4"]),
]

FAMILIES = [
    Fam("bst-basic", variants=BASIC, topic=T),
    Fam("bst-easy", variants=EASY, topic=T),
    Fam("bst-medium", variants=MEDIUM, topic=T),
    Fam("bst-hard", variants=HARD, topic=T),
    Fam("bst-adv", variants=ADV, topic=T),
]
