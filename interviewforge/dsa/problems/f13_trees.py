from _fam import Fam, code
from _lib import tree_list

T = "Trees"
SVC = ["Infosys", "TCS", "Wipro", "Accenture", "Cognizant"]
PROD = ["Amazon", "Microsoft", "Google", "Flipkart", "Adobe"]

# Oracles work on a level-order list with explicit child indices, independent of the TreeNode solution.
H = '''
def _idx(root):
    """Return (vals, left, right) arrays from a TreeNode, by BFS."""
    vals, left, right = [], [], []
    if root is None:
        return vals, left, right
    q = [root]
    pos = {id(root): 0}
    i = 0
    while i < len(q):
        n = q[i]
        vals.append(n.val)
        left.append(None)
        right.append(None)
        i += 1
    i = 0
    while i < len(q):
        n = q[i]
        for side, child in (("l", n.left), ("r", n.right)):
            if child is not None:
                pos[id(child)] = len(q)
                q.append(child)
                vals.append(child.val)
                left.append(None)
                right.append(None)
                (left if side == "l" else right)[i] = pos[id(child)]
        i += 1
    return vals, left, right

def _depths(L, R):
    d = [0] * len(L)
    for i in range(len(L)):
        for c in (L[i], R[i]):
            if c is not None:
                d[c] = d[i] + 1
    return d

def _parents(L, R):
    p = [None] * len(L)
    for i in range(len(L)):
        for c in (L[i], R[i]):
            if c is not None:
                p[c] = i
    return p

def _leaves(L, R):
    return [i for i in range(len(L)) if L[i] is None and R[i] is None]

def _path_to_root(i, P):
    out = []
    while i is not None:
        out.append(i)
        i = P[i]
    return out
'''


def TR(title, fn, st, body, brute_body, sub, ret="int", params=None, **kw):
    params = params or [("root", "TreeNode")]
    sig = ", ".join(p for p, _ in params)
    first = params[0][0]
    bb = H + f"def {fn}({sig}):\n    V, L, R = _idx({first})\n" + "\n".join("    " + l for l in brute_body.split("\n")) + "\n"
    return dict(title=title, fn=fn, statement=st, solution=code(f"def {fn}({sig}):", body), brute=bb, sub=sub, ret=ret, params=params, **kw)


def count_greater(k):
    return TR(f"Count Nodes Greater Than {k}", f"count_nodes_greater_{k}", f"Return how many nodes hold a value strictly greater than {k}.", f"if not root:\n    return 0\nreturn (root.val > {k}) + count_nodes_greater_{k}(root.left) + count_nodes_greater_{k}(root.right)", f"return sum(1 for x in V if x > {k})", "DFS", kind="small_vals")


BASIC = [count_greater(k) for k in range(0, 5)] + [
    TR("Count Tree Nodes", "count_nodes", "Return the number of nodes in the tree.", "if not root:\n    return 0\nreturn 1 + count_nodes(root.left) + count_nodes(root.right)", "return len(V)", "DFS"),
    TR("Sum of All Tree Values", "tree_sum", "Return the sum of all node values (0 for an empty tree).", "if not root:\n    return 0\nreturn root.val + tree_sum(root.left) + tree_sum(root.right)", "return sum(V)", "DFS", kind="neg_vals"),
    TR("Maximum Value in a Tree", "tree_max", "Return the largest value in the non-empty tree.", "best = root.val\nfor child in (root.left, root.right):\n    if child:\n        best = max(best, tree_max(child))\nreturn best", "return max(V)", "DFS", kind="nonempty"),
    TR("Minimum Value in a Tree", "tree_min", "Return the smallest value in the non-empty tree.", "best = root.val\nfor child in (root.left, root.right):\n    if child:\n        best = min(best, tree_min(child))\nreturn best", "return min(V)", "DFS", kind="nonempty"),
    TR("Count Leaves", "count_leaves", "Return the number of leaf nodes (nodes with no children).", "if not root:\n    return 0\nif not root.left and not root.right:\n    return 1\nreturn count_leaves(root.left) + count_leaves(root.right)", "return len(_leaves(L, R))", "DFS"),
    TR("Count Internal Nodes", "count_internal", "Return the number of nodes that have at least one child.", "if not root or (not root.left and not root.right):\n    return 0\nreturn 1 + count_internal(root.left) + count_internal(root.right)", "return len(V) - len(_leaves(L, R))", "DFS"),
    TR("Sum of Leaf Values", "sum_of_leaves", "Return the sum of the values stored in leaves.", "if not root:\n    return 0\nif not root.left and not root.right:\n    return root.val\nreturn sum_of_leaves(root.left) + sum_of_leaves(root.right)", "return sum(V[i] for i in _leaves(L, R))", "DFS"),
    TR("Count Nodes With One Child", "count_one_child", "Return how many nodes have exactly one child.", "if not root:\n    return 0\nhere = (root.left is None) != (root.right is None)\nreturn here + count_one_child(root.left) + count_one_child(root.right)", "return sum(1 for i in range(len(V)) if (L[i] is None) != (R[i] is None))", "DFS"),
    TR("Count Nodes With Two Children", "count_full_nodes", "Return how many nodes have both a left and a right child.", "if not root:\n    return 0\nhere = root.left is not None and root.right is not None\nreturn here + count_full_nodes(root.left) + count_full_nodes(root.right)", "return sum(1 for i in range(len(V)) if L[i] is not None and R[i] is not None)", "DFS"),
    TR("Sum of Left Leaves", "sum_of_left_leaves", "Return the sum of all leaves that are the left child of their parent.", "if not root:\n    return 0\ntotal = 0\nif root.left and not root.left.left and not root.left.right:\n    total += root.left.val\nelse:\n    total += sum_of_left_leaves(root.left)\nreturn total + sum_of_left_leaves(root.right)", "return sum(V[L[i]] for i in range(len(V)) if L[i] is not None and L[L[i]] is None and R[L[i]] is None)", "DFS"),
    TR("Count Even Values in a Tree", "count_even_nodes", "Return how many nodes hold an even value.", "if not root:\n    return 0\nreturn (root.val % 2 == 0) + count_even_nodes(root.left) + count_even_nodes(root.right)", "return sum(1 for x in V if x % 2 == 0)", "DFS"),
    TR("Is the Tree a Single Value", "is_unival_tree", "Return True if every node holds the same value (True for an empty tree).", "def same(node, v):\n    return not node or (node.val == v and same(node.left, v) and same(node.right, v))\nreturn same(root, root.val) if root else True", "return len(set(V)) <= 1", "DFS", "bool", kind="dup_vals"),
    TR("Value of the Deepest Leftmost Node", "find_bottom_left_value", "Return the value of the leftmost node on the deepest level (non-empty tree).", "from collections import deque\nq = deque([root])\nwhile q:\n    leftmost = q[0].val\n    for _ in range(len(q)):\n        n = q.popleft()\n        if n.left:\n            q.append(n.left)\n        if n.right:\n            q.append(n.right)\nreturn leftmost", "D = _depths(L, R)\nreturn V[D.index(max(D))]", "BFS", kind="nonempty"),
    TR("Root-to-Leaf Path Count", "count_root_leaf_paths", "Return the number of root-to-leaf paths (equal to the number of leaves; 0 for an empty tree).", "if not root:\n    return 0\nif not root.left and not root.right:\n    return 1\nreturn count_root_leaf_paths(root.left) + count_root_leaf_paths(root.right)", "return len(_leaves(L, R))", "Paths"),
]


def path_sum(t):
    return TR(f"Root-to-Leaf Path With Sum {t}", f"has_path_sum_{t}", f"Return True if some root-to-leaf path has values adding up to {t}.", f"def go(node, remaining):\n    if not node:\n        return False\n    remaining -= node.val\n    if not node.left and not node.right:\n        return remaining == 0\n    return go(node.left, remaining) or go(node.right, remaining)\nreturn go(root, {t})",
              f"P = _parents(L, R)\nreturn any(sum(V[j] for j in _path_to_root(i, P)) == {t} for i in _leaves(L, R))", "Paths", "bool", kind="small_vals")


def count_depth(d):
    return TR(f"Count Nodes at Depth {d}", f"count_at_depth_{d}", f"Return how many nodes are at depth {d} (the root is at depth 0).", f"def go(node, depth):\n    if not node:\n        return 0\n    if depth == {d}:\n        return 1\n    return go(node.left, depth + 1) + go(node.right, depth + 1)\nreturn go(root, 0)", f"return _depths(L, R).count({d})", "BFS")


def sum_depth(d):
    return TR(f"Sum of Values at Depth {d}", f"sum_at_depth_{d}", f"Return the sum of the values of all nodes at depth {d} (root = 0).", f"from collections import deque\nq = deque([root] if root else [])\ndepth = 0\nwhile q and depth < {d}:\n    for _ in range(len(q)):\n        n = q.popleft()\n        if n.left:\n            q.append(n.left)\n        if n.right:\n            q.append(n.right)\n    depth += 1\nreturn sum(n.val for n in q) if depth == {d} else 0", f"D = _depths(L, R)\nreturn sum(V[i] for i in range(len(V)) if D[i] == {d})", "BFS")


EASY = [path_sum(t) for t in range(0, 8)] + [count_depth(d) for d in range(1, 5)] + [sum_depth(d) for d in range(0, 5)] + [
    TR("Preorder Traversal", "preorder", "Return the node values in preorder (node, left, right).", "out, stack = [], [root] if root else []\nwhile stack:\n    n = stack.pop()\n    out.append(n.val)\n    if n.right:\n        stack.append(n.right)\n    if n.left:\n        stack.append(n.left)\nreturn out", "def go(i):\n    return [] if i is None else [V[i]] + go(L[i]) + go(R[i])\nreturn go(0) if V else []", "Traversals", "List[int]"),
    TR("Postorder Traversal", "postorder", "Return the node values in postorder (left, right, node).", "out, stack = [], [root] if root else []\nwhile stack:\n    n = stack.pop()\n    out.append(n.val)\n    if n.left:\n        stack.append(n.left)\n    if n.right:\n        stack.append(n.right)\nreturn out[::-1]", "def go(i):\n    return [] if i is None else go(L[i]) + go(R[i]) + [V[i]]\nreturn go(0) if V else []", "Traversals", "List[int]"),
    TR("Largest Value in Each Row", "largest_values", "Return the largest value on each level, top to bottom.", "from collections import deque\nout, q = [], deque([root] if root else [])\nwhile q:\n    out.append(max(n.val for n in q))\n    for _ in range(len(q)):\n        n = q.popleft()\n        if n.left:\n            q.append(n.left)\n        if n.right:\n            q.append(n.right)\nreturn out", "D = _depths(L, R)\nreturn [max(V[i] for i in range(len(V)) if D[i] == d) for d in range(max(D) + 1)] if V else []", "BFS", "List[int]"),
    TR("Average of Levels", "average_of_levels", "Return the average value of the nodes on each level.", "from collections import deque\nout, q = [], deque([root] if root else [])\nwhile q:\n    out.append(sum(n.val for n in q) / len(q))\n    for _ in range(len(q)):\n        n = q.popleft()\n        if n.left:\n            q.append(n.left)\n        if n.right:\n            q.append(n.right)\nreturn out", "D = _depths(L, R)\nreturn [sum(V[i] for i in range(len(V)) if D[i] == d) / D.count(d) for d in range(max(D) + 1)] if V else []", "BFS", "List[float]", compare="float"),
    TR("Symmetric Tree", "is_symmetric", "Return True if the tree is a mirror of itself around its centre.", "def mirror(a, b):\n    if not a or not b:\n        return a is b\n    return a.val == b.val and mirror(a.left, b.right) and mirror(a.right, b.left)\nreturn mirror(root.left, root.right) if root else True", "def ser(i, flip):\n    if i is None:\n        return '#'\n    a, b = (R[i], L[i]) if flip else (L[i], R[i])\n    return f'({V[i]} {ser(a, flip)} {ser(b, flip)})'\nreturn ser(0, False) == ser(0, True) if V else True", "DFS", "bool", kind="sym"),
    TR("Minimum Depth", "min_depth", "Return the number of nodes on the shortest root-to-leaf path (0 for an empty tree).", "from collections import deque\nif not root:\n    return 0\nq = deque([(root, 1)])\nwhile q:\n    n, d = q.popleft()\n    if not n.left and not n.right:\n        return d\n    for c in (n.left, n.right):\n        if c:\n            q.append((c, d + 1))", "D = _depths(L, R)\nreturn min(D[i] for i in _leaves(L, R)) + 1 if V else 0", "BFS"),
    TR("Right Side View", "right_side_view", "Return the values visible from the right side: the last node of each level.", "from collections import deque\nout, q = [], deque([root] if root else [])\nwhile q:\n    out.append(q[-1].val)\n    for _ in range(len(q)):\n        n = q.popleft()\n        if n.left:\n            q.append(n.left)\n        if n.right:\n            q.append(n.right)\nreturn out", "D = _depths(L, R)\nreturn [V[max(i for i in range(len(V)) if D[i] == d)] for d in range(max(D) + 1)] if V else []", "Views", "List[int]"),
    TR("Left Side View", "left_side_view", "Return the first node of each level, from the top.", "from collections import deque\nout, q = [], deque([root] if root else [])\nwhile q:\n    out.append(q[0].val)\n    for _ in range(len(q)):\n        n = q.popleft()\n        if n.left:\n            q.append(n.left)\n        if n.right:\n            q.append(n.right)\nreturn out", "D = _depths(L, R)\nreturn [V[min(i for i in range(len(V)) if D[i] == d)] for d in range(max(D) + 1)] if V else []", "Views", "List[int]"),
    TR("Leaf Values Left to Right", "leaf_values", "Return the values of the leaves from left to right.", "if not root:\n    return []\nif not root.left and not root.right:\n    return [root.val]\nreturn leaf_values(root.left) + leaf_values(root.right)", "def go(i):\n    if i is None:\n        return []\n    if L[i] is None and R[i] is None:\n        return [V[i]]\n    return go(L[i]) + go(R[i])\nreturn go(0) if V else []", "Traversals", "List[int]"),
    TR("Same Tree", "is_same_tree", "Return True if trees `p` and `q` have the same shape and values.", "if not p or not q:\n    return p is q\nreturn p.val == q.val and is_same_tree(p.left, q.left) and is_same_tree(p.right, q.right)", "V2, L2, R2 = _idx(q)\nreturn (V, [x is None for x in L], [x is None for x in R]) == (V2, [x is None for x in L2], [x is None for x in R2])", "DFS", "bool", [("p", "TreeNode"), ("q", "TreeNode")], kind="pair"),
    TR("Level Sums", "level_sums", "Return the sum of each level, top to bottom.", "from collections import deque\nout, q = [], deque([root] if root else [])\nwhile q:\n    out.append(sum(n.val for n in q))\n    for _ in range(len(q)):\n        n = q.popleft()\n        if n.left:\n            q.append(n.left)\n        if n.right:\n            q.append(n.right)\nreturn out", "D = _depths(L, R)\nreturn [sum(V[i] for i in range(len(V)) if D[i] == d) for d in range(max(D) + 1)] if V else []", "BFS", "List[int]"),
]


def path_sum_list(t):
    return TR(f"All Root-to-Leaf Paths With Sum {t}", f"path_sum_paths_{t}", f"Return every root-to-leaf path (as a list of values) whose sum is {t}, in left-to-right order of their leaves.", f"out, path = [], []\ndef go(node, remaining):\n    if not node:\n        return\n    path.append(node.val)\n    remaining -= node.val\n    if not node.left and not node.right and remaining == 0:\n        out.append(path[:])\n    go(node.left, remaining)\n    go(node.right, remaining)\n    path.pop()\ngo(root, {t})\nreturn out",
              f"P = _parents(L, R)\ndef order(i):\n    if i is None:\n        return []\n    return ([i] if L[i] is None and R[i] is None else []) + order(L[i]) + order(R[i])\nreturn [[V[j] for j in reversed(_path_to_root(i, P))] for i in (order(0) if V else []) if sum(V[j] for j in _path_to_root(i, P)) == {t}]", "Paths", "List[List[int]]", kind="small_vals")


def count_paths(t):
    return TR(f"Count Downward Paths With Sum {t}", f"count_paths_sum_{t}", f"Count paths going downward (parent to child, starting and ending anywhere) whose values sum to {t}. Use prefix sums along the current root path.", f"from collections import defaultdict\nseen = defaultdict(int)\nseen[0] = 1\ndef go(node, prefix):\n    if not node:\n        return 0\n    prefix += node.val\n    total = seen[prefix - {t}]\n    seen[prefix] += 1\n    total += go(node.left, prefix) + go(node.right, prefix)\n    seen[prefix] -= 1\n    return total\nreturn go(root, 0)",
              f"P = _parents(L, R)\ncount = 0\nfor i in range(len(V)):\n    s = 0\n    for j in _path_to_root(i, P):\n        s += V[j]\n        count += s == {t}\nreturn count", "Paths", kind="neg_small")


def dist_k(k):
    return TR(f"All Nodes at Distance {k} From a Target", f"distance_k_{k}", f"Values are unique. Return, sorted, the values of all nodes exactly {k} edges away from the node with value `target`.", f"parent = {{}}\nstack = [root]\nfound = None\nwhile stack:\n    n = stack.pop()\n    if n.val == target:\n        found = n\n    for c in (n.left, n.right):\n        if c:\n            parent[c] = n\n            stack.append(c)\nfrom collections import deque\nq, seen = deque([(found, 0)]), {{found}}\nout = []\nwhile q:\n    n, d = q.popleft()\n    if d == {k}:\n        out.append(n.val)\n        continue\n    for m in (n.left, n.right, parent.get(n)):\n        if m and m not in seen:\n            seen.add(m)\n            q.append((m, d + 1))\nreturn sorted(out)",
              f"P = _parents(L, R)\nt = V.index(target)\ndef dist(a, b):\n    pa, pb = _path_to_root(a, P), _path_to_root(b, P)\n    common = set(pa) & set(pb)\n    lca = next(x for x in pa if x in common)\n    return pa.index(lca) + pb.index(lca)\nreturn sorted(V[i] for i in range(len(V)) if dist(i, t) == {k})", "BFS", "List[int]", [("root", "TreeNode"), ("target", "int")], kind="target")


def delete_leaves(x):
    return TR(f"Delete Leaves With Value {x}", f"remove_leaf_nodes_{x}", f"Repeatedly delete leaves whose value is {x} (a parent that becomes such a leaf is deleted too). Return the remaining tree.", f"if not root:\n    return None\nroot.left = remove_leaf_nodes_{x}(root.left)\nroot.right = remove_leaf_nodes_{x}(root.right)\nif not root.left and not root.right and root.val == {x}:\n    return None\nreturn root",
              f"alive = [True] * len(V)\nchanged = True\nwhile changed:\n    changed = False\n    for i in range(len(V)):\n        if alive[i] and V[i] == {x} and not (L[i] is not None and alive[L[i]]) and not (R[i] is not None and alive[R[i]]):\n            alive[i] = False\n            changed = True\nif not V or not alive[0]:\n    return None\ndef build(i):\n    if i is None or not alive[i]:\n        return None\n    return TreeNode(V[i], build(L[i]), build(R[i]))\nreturn build(0)", "DFS", "TreeNode", kind="dup_vals")


MED = [path_sum_list(t) for t in range(3, 8)] + [count_paths(t) for t in range(0, 8)] + [dist_k(k) for k in range(1, 5)] + [delete_leaves(x) for x in range(1, 4)] + [
    TR("Zigzag Level Order", "zigzag_level_order", "Return level values alternating left-to-right and right-to-left, starting left-to-right.", "from collections import deque\nout, q, flip = [], deque([root] if root else []), False\nwhile q:\n    level = [n.val for n in q]\n    out.append(level[::-1] if flip else level)\n    flip = not flip\n    for _ in range(len(q)):\n        n = q.popleft()\n        if n.left:\n            q.append(n.left)\n        if n.right:\n            q.append(n.right)\nreturn out", "D = _depths(L, R)\nreturn [([V[i] for i in range(len(V)) if D[i] == d])[::-1 if d % 2 else 1] for d in range(max(D) + 1)] if V else []", "BFS", "List[List[int]]"),
    TR("Top View", "top_view", "Columns: root 0, left child −1, right child +1. Return, left to right, the value of the highest node in each column (the first met in level order).", "from collections import deque\nfirst = {}\nq = deque([(root, 0)] if root else [])\nwhile q:\n    n, c = q.popleft()\n    first.setdefault(c, n.val)\n    if n.left:\n        q.append((n.left, c - 1))\n    if n.right:\n        q.append((n.right, c + 1))\nreturn [first[c] for c in sorted(first)]", "col = [0] * len(V)\nfor i in range(len(V)):\n    if L[i] is not None:\n        col[L[i]] = col[i] - 1\n    if R[i] is not None:\n        col[R[i]] = col[i] + 1\nreturn [V[min(i for i in range(len(V)) if col[i] == c)] for c in sorted(set(col))]", "Views", "List[int]"),
    TR("Bottom View", "bottom_view", "Columns: root 0, left −1, right +1. Return, left to right, the value of the lowest node in each column (the last met in level order).", "from collections import deque\nlast = {}\nq = deque([(root, 0)] if root else [])\nwhile q:\n    n, c = q.popleft()\n    last[c] = n.val\n    if n.left:\n        q.append((n.left, c - 1))\n    if n.right:\n        q.append((n.right, c + 1))\nreturn [last[c] for c in sorted(last)]", "col = [0] * len(V)\nfor i in range(len(V)):\n    if L[i] is not None:\n        col[L[i]] = col[i] - 1\n    if R[i] is not None:\n        col[R[i]] = col[i] + 1\nreturn [V[max(i for i in range(len(V)) if col[i] == c)] for c in sorted(set(col))]", "Views", "List[int]"),
    TR("Sum of Root-to-Leaf Numbers", "sum_numbers", "Each root-to-leaf path of digits 0–9 forms a number. Return the sum of all such numbers.", "def go(node, cur):\n    if not node:\n        return 0\n    cur = cur * 10 + node.val\n    if not node.left and not node.right:\n        return cur\n    return go(node.left, cur) + go(node.right, cur)\nreturn go(root, 0)", "P = _parents(L, R)\nreturn sum(int(''.join(str(V[j]) for j in reversed(_path_to_root(i, P)))) for i in _leaves(L, R))", "Paths", kind="digits"),
    TR("Maximum Width of a Binary Tree", "width_of_binary_tree", "The width of a level is the distance between its leftmost and rightmost nodes counting the missing positions in between (as in a complete tree). Return the maximum width.", "from collections import deque\nbest, q = 0, deque([(root, 0)] if root else [])\nwhile q:\n    best = max(best, q[-1][1] - q[0][1] + 1)\n    base = q[0][1]\n    for _ in range(len(q)):\n        n, p = q.popleft()\n        p -= base\n        if n.left:\n            q.append((n.left, 2 * p))\n        if n.right:\n            q.append((n.right, 2 * p + 1))\nreturn best", "pos = [0] * len(V)\nfor i in range(len(V)):\n    if L[i] is not None:\n        pos[L[i]] = 2 * pos[i]\n    if R[i] is not None:\n        pos[R[i]] = 2 * pos[i] + 1\nD = _depths(L, R)\nreturn max(max(pos[i] for i in range(len(V)) if D[i] == d) - min(pos[i] for i in range(len(V)) if D[i] == d) + 1 for d in set(D)) if V else 0", "BFS", kind="width"),
    TR("Construct a Tree From Preorder and Inorder", "build_tree_pre_in", "Values are distinct. Build the binary tree from its preorder and inorder traversals and return it.", "index = {v: i for i, v in enumerate(inorder)}\nit = iter(preorder)\ndef build(lo, hi):\n    if lo > hi:\n        return None\n    v = next(it)\n    node = TreeNode(v)\n    node.left = build(lo, index[v] - 1)\n    node.right = build(index[v] + 1, hi)\n    return node\nreturn build(0, len(inorder) - 1)",
       "def build(pre, ino):\n    if not pre:\n        return None\n    k = ino.index(pre[0])\n    return TreeNode(pre[0], build(pre[1:k + 1], ino[:k]), build(pre[k + 1:], ino[k + 1:]))\nreturn build(preorder, inorder)", "Construction", "TreeNode", [("preorder", "List[int]"), ("inorder", "List[int]")], kind="prein", raw=True),
    TR("Construct a Tree From Inorder and Postorder", "build_tree_in_post", "Values are distinct. Build the binary tree from its inorder and postorder traversals and return it.", "index = {v: i for i, v in enumerate(inorder)}\npost = list(postorder)\ndef build(lo, hi):\n    if lo > hi:\n        return None\n    v = post.pop()\n    node = TreeNode(v)\n    node.right = build(index[v] + 1, hi)\n    node.left = build(lo, index[v] - 1)\n    return node\nreturn build(0, len(inorder) - 1)",
       "def build(ino, post):\n    if not post:\n        return None\n    k = ino.index(post[-1])\n    return TreeNode(post[-1], build(ino[:k], post[:k]), build(ino[k + 1:], post[k:-1]))\nreturn build(inorder, postorder)", "Construction", "TreeNode", [("inorder", "List[int]"), ("postorder", "List[int]")], kind="inpost", raw=True),
    TR("Count Good Nodes", "good_nodes", "A node is good if no node on the path from the root to it has a greater value. Return the number of good nodes.", "def go(node, best):\n    if not node:\n        return 0\n    good = node.val >= best\n    best = max(best, node.val)\n    return good + go(node.left, best) + go(node.right, best)\nreturn go(root, float('-inf'))", "P = _parents(L, R)\nreturn sum(1 for i in range(len(V)) if all(V[j] <= V[i] for j in _path_to_root(i, P)))", "DFS", kind="dup_vals"),
    TR("Maximum Difference Between a Node and Its Ancestor", "max_ancestor_diff", "Return the largest |a.val − b.val| where a is an ancestor of b (0 for fewer than two nodes).", "def go(node, lo, hi):\n    if not node:\n        return hi - lo\n    lo, hi = min(lo, node.val), max(hi, node.val)\n    return max(go(node.left, lo, hi), go(node.right, lo, hi))\nreturn go(root, root.val, root.val) if root else 0", "P = _parents(L, R)\nreturn max([abs(V[i] - V[j]) for i in range(len(V)) for j in _path_to_root(i, P)] or [0])", "DFS"),
    TR("Sum of Nodes With an Even-Valued Grandparent", "sum_even_grandparent", "Return the sum of the values of nodes whose grandparent has an even value.", "def go(node, parent, grand):\n    if not node:\n        return 0\n    here = node.val if grand is not None and grand % 2 == 0 else 0\n    return here + go(node.left, node.val, parent) + go(node.right, node.val, parent)\nreturn go(root, None, None)", "P = _parents(L, R)\nreturn sum(V[i] for i in range(len(V)) if P[i] is not None and P[P[i]] is not None and V[P[P[i]]] % 2 == 0)", "DFS"),
    TR("Deepest Leaves Sum", "deepest_leaves_sum", "Return the sum of the values on the deepest level.", "from collections import deque\nq, total = deque([root] if root else []), 0\nwhile q:\n    total = sum(n.val for n in q)\n    for _ in range(len(q)):\n        n = q.popleft()\n        if n.left:\n            q.append(n.left)\n        if n.right:\n            q.append(n.right)\nreturn total", "D = _depths(L, R)\nreturn sum(V[i] for i in range(len(V)) if D[i] == max(D)) if V else 0", "BFS"),
    TR("Cousins in a Binary Tree", "is_cousins", "Values are unique. Return True if nodes x and y are at the same depth but have different parents.", "from collections import deque\nq = deque([(root, None, 0)])\ninfo = {}\nwhile q:\n    n, p, d = q.popleft()\n    if n.val in (x, y):\n        info[n.val] = (p, d)\n    for c in (n.left, n.right):\n        if c:\n            q.append((c, n.val, d + 1))\nif x not in info or y not in info:\n    return False\n(px, dx), (py, dy) = info[x], info[y]\nreturn dx == dy and px != py", "P = _parents(L, R)\nD = _depths(L, R)\nif x not in V or y not in V:\n    return False\na, b = V.index(x), V.index(y)\nreturn D[a] == D[b] and P[a] != P[b]", "BFS", "bool", [("root", "TreeNode"), ("x", "int"), ("y", "int")], kind="xy"),
    TR("Check Completeness of a Binary Tree", "is_complete_tree", "Return True if every level except possibly the last is full and the last level's nodes are as far left as possible.", "from collections import deque\nq, gap = deque([root]), False\nwhile q:\n    n = q.popleft()\n    if n is None:\n        gap = True\n        continue\n    if gap:\n        return False\n    q.append(n.left)\n    q.append(n.right)\nreturn True", "pos = [1] * len(V)\nfor i in range(len(V)):\n    if L[i] is not None:\n        pos[L[i]] = 2 * pos[i]\n    if R[i] is not None:\n        pos[R[i]] = 2 * pos[i] + 1\nreturn sorted(pos) == list(range(1, len(V) + 1))", "BFS", "bool", kind="complete"),
    TR("Balanced Binary Tree", "is_balanced", "Return True if, for every node, the heights of its two subtrees differ by at most 1.", "def height(node):\n    if not node:\n        return 0\n    a, b = height(node.left), height(node.right)\n    if a < 0 or b < 0 or abs(a - b) > 1:\n        return -1\n    return 1 + max(a, b)\nreturn height(root) >= 0", "def h(i):\n    return 0 if i is None else 1 + max(h(L[i]), h(R[i]))\nreturn all(abs(h(L[i]) - h(R[i])) <= 1 for i in range(len(V)))", "Height with side result", "bool"),
    TR("Count Univalue Subtrees", "count_unival_subtrees", "Return how many subtrees have all nodes with the same value.", "count = 0\ndef go(node):\n    nonlocal count\n    if not node:\n        return True\n    a, b = go(node.left), go(node.right)\n    if a and b and all(c is None or c.val == node.val for c in (node.left, node.right)):\n        count += 1\n        return True\n    return False\ngo(root)\nreturn count", "def vals(i):\n    return [] if i is None else [V[i]] + vals(L[i]) + vals(R[i])\nreturn sum(1 for i in range(len(V)) if len(set(vals(i))) == 1)", "Height with side result", kind="dup_vals"),
]


def subtree_sum(s):
    return TR(f"Count Subtrees With Sum {s}", f"count_subtrees_sum_{s}", f"Return how many nodes have a subtree (the node and all its descendants) whose values add up to {s}.", f"count = 0\ndef total(node):\n    nonlocal count\n    if not node:\n        return 0\n    t = node.val + total(node.left) + total(node.right)\n    count += t == {s}\n    return t\ntotal(root)\nreturn count",
              f"def st(i):\n    return 0 if i is None else V[i] + st(L[i]) + st(R[i])\nreturn sum(1 for i in range(len(V)) if st(i) == {s})", "Height with side result", kind="neg_small")


def leaf_pairs(d):
    return TR(f"Good Leaf Pairs Within Distance {d}", f"count_leaf_pairs_{d}", f"Return how many pairs of distinct leaves are connected by a path of at most {d} edges.", f"pairs = 0\ndef go(node):\n    nonlocal pairs\n    if not node:\n        return []\n    if not node.left and not node.right:\n        return [1]\n    a, b = go(node.left), go(node.right)\n    pairs += sum(1 for x in a for y in b if x + y <= {d})\n    return [x + 1 for x in a + b if x + 1 <= {d}]\ngo(root)\nreturn pairs",
              f"P = _parents(L, R)\nLv = _leaves(L, R)\ndef dist(a, b):\n    pa, pb = _path_to_root(a, P), _path_to_root(b, P)\n    common = set(pa) & set(pb)\n    lca = next(x for x in pa if x in common)\n    return pa.index(lca) + pb.index(lca)\nreturn sum(1 for i in range(len(Lv)) for j in range(i + 1, len(Lv)) if dist(Lv[i], Lv[j]) <= {d})", "Paths")


def kth_level(k):
    return TR(f"Kth Largest Level Sum (k = {k})", f"kth_largest_level_sum_{k}", f"Return the {k}-th largest of the level sums, or -1 if the tree has fewer than {k} levels.", f"from collections import deque\nsums, q = [], deque([root] if root else [])\nwhile q:\n    sums.append(sum(n.val for n in q))\n    for _ in range(len(q)):\n        n = q.popleft()\n        if n.left:\n            q.append(n.left)\n        if n.right:\n            q.append(n.right)\nreturn sorted(sums, reverse=True)[{k} - 1] if len(sums) >= {k} else -1",
              f"D = _depths(L, R)\nsums = sorted((sum(V[i] for i in range(len(V)) if D[i] == d) for d in set(D)), reverse=True)\nreturn sums[{k} - 1] if len(sums) >= {k} else -1", "BFS")


HARD = [subtree_sum(s) for s in range(0, 6)] + [leaf_pairs(d) for d in range(2, 8)] + [kth_level(k) for k in range(1, 5)] + [
    TR("Binary Tree Cameras", "min_camera_cover", "A camera at a node watches itself, its parent and its children. Return the minimum number of cameras to watch every node.", "cameras = 0\ndef go(node):\n    # 0 = not covered, 1 = covered without camera, 2 = has camera\n    nonlocal cameras\n    if not node:\n        return 1\n    a, b = go(node.left), go(node.right)\n    if a == 0 or b == 0:\n        cameras += 1\n        return 2\n    return 1 if a == 2 or b == 2 else 0\nreturn cameras + (go(root) == 0) if root else 0",
       "n = len(V)\nif n == 0:\n    return 0\nP = _parents(L, R)\nnb = [[j for j in (P[i], L[i], R[i]) if j is not None] + [i] for i in range(n)]\nfrom itertools import combinations\nfor k in range(1, n + 1):\n    for cams in combinations(range(n), k):\n        cov = set()\n        for c in cams:\n            cov.update(nb[c])\n        if len(cov) == n:\n            return k", "Height with side result", kind="small_tree"),
    TR("Distribute Coins in a Binary Tree", "distribute_coins", "Each node holds node.val coins and the total equals the number of nodes. One move passes a coin along an edge. Return the minimum moves so every node has exactly one coin.", "moves = 0\ndef excess(node):\n    nonlocal moves\n    if not node:\n        return 0\n    a, b = excess(node.left), excess(node.right)\n    moves += abs(a) + abs(b)\n    return node.val + a + b - 1\nexcess(root)\nreturn moves", "def size(i):\n    return 0 if i is None else 1 + size(L[i]) + size(R[i])\ndef coins(i):\n    return 0 if i is None else V[i] + coins(L[i]) + coins(R[i])\nreturn sum(abs(coins(c) - size(c)) for i in range(len(V)) for c in (L[i], R[i]) if c is not None)", "Height with side result", kind="coins"),
    TR("House Robber III", "rob_tree", "You can't rob two directly linked houses (parent and child). Return the most you can rob from the tree.", "def go(node):\n    if not node:\n        return 0, 0\n    a, b = go(node.left), go(node.right)\n    take = node.val + a[1] + b[1]\n    skip = max(a) + max(b)\n    return take, skip\nreturn max(go(root))", "P = _parents(L, R)\nn = len(V)\nbest = 0\nfor m in range(1 << n):\n    if all(not (m >> i & 1 and P[i] is not None and m >> P[i] & 1) for i in range(n)):\n        best = max(best, sum(V[i] for i in range(n) if m >> i & 1))\nreturn best", "Height with side result", kind="small_tree"),
    TR("Longest ZigZag Path", "longest_zigzag", "A zigzag path alternates left and right moves going down. Return the most edges in a zigzag path.", "best = 0\ndef go(node, left_len, right_len):\n    nonlocal best\n    if not node:\n        return\n    best = max(best, left_len, right_len)\n    go(node.left, right_len + 1, 0)\n    go(node.right, 0, left_len + 1)\ngo(root, 0, 0)\nreturn best", "best = 0\nfor s in range(len(V)):\n    for first in (L, R):\n        i, d, cur = s, first, 0\n        while d[i] is not None:\n            i = d[i]\n            cur += 1\n            d = R if d is L else L\n        best = max(best, cur)\nreturn best", "Paths"),
    TR("Longest Univalue Path", "longest_univalue_path", "Return the most edges in a path (any direction) whose nodes all have the same value.", "best = 0\ndef arm(node):\n    nonlocal best\n    if not node:\n        return 0\n    a, b = arm(node.left), arm(node.right)\n    a = a + 1 if node.left and node.left.val == node.val else 0\n    b = b + 1 if node.right and node.right.val == node.val else 0\n    best = max(best, a + b)\n    return max(a, b)\narm(root)\nreturn best", "P = _parents(L, R)\nn = len(V)\nadj = [[j for j in (P[i], L[i], R[i]) if j is not None] for i in range(n)]\nbest = 0\ndef walk(i, prev, length):\n    nonlocal best\n    best = max(best, length)\n    for j in adj[i]:\n        if j != prev and V[j] == V[i]:\n            walk(j, i, length + 1)\nfor i in range(n):\n    walk(i, None, 0)\nreturn best", "Paths", kind="dup_vals"),
    TR("Maximum Product of a Split Tree", "max_product_split", "Remove one edge to split the tree into two. Return the maximum product of the two parts' sums (no modulo).", "sums = []\ndef total(node):\n    if not node:\n        return 0\n    s = node.val + total(node.left) + total(node.right)\n    sums.append(s)\n    return s\nT = total(root)\nreturn max((s * (T - s) for s in sums[:-1]), default=0)", "def st(i):\n    return 0 if i is None else V[i] + st(L[i]) + st(R[i])\nT = st(0) if V else 0\nreturn max([st(i) * (T - st(i)) for i in range(1, len(V))] or [0])", "Height with side result"),
    TR("Recover a Tree From Preorder Dashes", "recover_from_preorder", "The string lists a preorder traversal where each node is written as D dashes (its depth) followed by its value; a single child is always a left child. Rebuild and return the tree.", "stack, i = [], 0\nwhile i < len(s):\n    depth = 0\n    while s[i] == '-':\n        depth += 1\n        i += 1\n    j = i\n    while j < len(s) and s[j].isdigit():\n        j += 1\n    node = TreeNode(int(s[i:j]))\n    i = j\n    while len(stack) > depth:\n        stack.pop()\n    if stack:\n        if stack[-1].left is None:\n            stack[-1].left = node\n        else:\n            stack[-1].right = node\n    stack.append(node)\nreturn stack[0]",
       "import re\ntoks = [(len(d), int(v)) for d, v in re.findall(r'(-*)(\\d+)', s)]\npos = 0\ndef build(depth):\n    nonlocal pos\n    if pos >= len(toks) or toks[pos][0] != depth:\n        return None\n    node = TreeNode(toks[pos][1])\n    pos += 1\n    node.left = build(depth + 1)\n    node.right = build(depth + 1)\n    return node\nreturn build(0)", "Construction", "TreeNode", [("s", "str")], kind="dashes", raw=True),
    TR("Maximum Sum BST Inside a Binary Tree", "max_sum_bst", "Return the maximum sum of all keys of any subtree that is a valid BST (0 if every BST subtree has a negative sum; empty subtrees count as 0).", "best = 0\ndef go(node):\n    # returns (is_bst, lo, hi, total)\n    nonlocal best\n    if not node:\n        return True, float('inf'), float('-inf'), 0\n    a, b = go(node.left), go(node.right)\n    if a[0] and b[0] and a[2] < node.val < b[1]:\n        total = a[3] + b[3] + node.val\n        best = max(best, total)\n        return True, min(a[1], node.val), max(b[2], node.val), total\n    return False, 0, 0, 0\ngo(root)\nreturn best", "def ino(i):\n    return [] if i is None else ino(L[i]) + [V[i]] + ino(R[i])\nbest = 0\nfor i in range(len(V)):\n    xs = ino(i)\n    if all(a < b for a, b in zip(xs, xs[1:])):\n        best = max(best, sum(xs))\nreturn best", "Height with side result", kind="neg_vals"),
]


def kth_ancestor(k):
    return TR(f"Ancestor {k} Level{'s' if k > 1 else ''} Up", f"kth_ancestor_{k}", f"Values are unique. Return the value of the ancestor {k} level{'s' if k > 1 else ''} above the node with value `node`, or -1 if it doesn't exist.", f"path = []\ndef find(n):\n    if not n:\n        return False\n    path.append(n.val)\n    if n.val == node or find(n.left) or find(n.right):\n        return True\n    path.pop()\n    return False\nfind(root)\nreturn path[-1 - {k}] if len(path) > {k} else -1",
              f"P = _parents(L, R)\nif node not in V:\n    return -1\np = _path_to_root(V.index(node), P)\nreturn V[p[{k}]] if len(p) > {k} else -1", "Paths", params=[("root", "TreeNode"), ("node", "int")], kind="target")


ADV = [kth_ancestor(k) for k in range(1, 5)] + [
    TR("Vertical Order Traversal", "vertical_traversal", "Column of root is 0, left child col − 1, right child col + 1; row = depth. Return the columns left to right; within a column sort by row, then by value.", "cells = []\ndef go(node, r, c):\n    if node:\n        cells.append((c, r, node.val))\n        go(node.left, r + 1, c - 1)\n        go(node.right, r + 1, c + 1)\ngo(root, 0, 0)\ncells.sort()\nout, last = [], None\nfor c, r, v in cells:\n    if c != last:\n        out.append([])\n        last = c\n    out[-1].append(v)\nreturn out", "col = [0] * len(V)\nfor i in range(len(V)):\n    if L[i] is not None:\n        col[L[i]] = col[i] - 1\n    if R[i] is not None:\n        col[R[i]] = col[i] + 1\nD = _depths(L, R)\nreturn [[V[i] for i in sorted((i for i in range(len(V)) if col[i] == c), key=lambda i: (D[i], V[i]))] for c in sorted(set(col))]", "Views", "List[List[int]]", kind="dup_vals"),
    TR("Serialize and Deserialize a Tree", "serialize_roundtrip", "Write serialize (tree → string with '#' for empty) and deserialize (string → tree) using preorder, then return deserialize(serialize(root)).", "def ser(node):\n    return '#' if not node else f'{node.val},{ser(node.left)},{ser(node.right)}'\ndef de(tokens):\n    t = next(tokens)\n    if t == '#':\n        return None\n    node = TreeNode(int(t))\n    node.left = de(tokens)\n    node.right = de(tokens)\n    return node\nreturn de(iter(ser(root).split(',')))", "def build(i):\n    return None if i is None else TreeNode(V[i], build(L[i]), build(R[i]))\nreturn build(0) if V else None", "Construction", "TreeNode", kind="neg_vals"),
    TR("Smallest String Starting From a Leaf", "smallest_from_leaf", "Values 0–25 stand for 'a'–'z'. Return the lexicographically smallest string that starts at a leaf and ends at the root.", "best = None\ndef go(node, suffix):\n    nonlocal best\n    if not node:\n        return\n    s = chr(97 + node.val) + suffix\n    if not node.left and not node.right:\n        if best is None or s < best:\n            best = s\n    go(node.left, s)\n    go(node.right, s)\ngo(root, '')\nreturn best or ''", "P = _parents(L, R)\nreturn min(''.join(chr(97 + V[j]) for j in _path_to_root(i, P)) for i in _leaves(L, R)) if V else ''", "Paths", "str", kind="letters"),
    TR("Step-by-Step Directions Between Nodes", "get_directions", "Values are unique. Return the shortest path from `start` to `dest` as a string of 'U' (to parent), 'L' and 'R' moves.", "def path(node, target, acc):\n    if not node:\n        return None\n    if node.val == target:\n        return acc\n    return path(node.left, target, acc + 'L') or path(node.right, target, acc + 'R')\na, b = path(root, start, '') or '', path(root, dest, '') or ''\ni = 0\nwhile i < len(a) and i < len(b) and a[i] == b[i]:\n    i += 1\nreturn 'U' * (len(a) - i) + b[i:]",
       "P = _parents(L, R)\ns, d = V.index(start), V.index(dest)\npa, pb = _path_to_root(s, P), _path_to_root(d, P)\ncommon = set(pa) & set(pb)\nlca = next(x for x in pa if x in common)\ndown = list(reversed(pb[:pb.index(lca) + 1]))\nmoves = ''.join('L' if L[a] == b else 'R' for a, b in zip(down, down[1:]))\nreturn 'U' * pa.index(lca) + moves", "Paths", "str", [("root", "TreeNode"), ("start", "int"), ("dest", "int")], kind="twonodes"),
    TR("Time for an Infection to Spread", "amount_of_time", "Values are unique. An infection starts at the node with value `start` and spreads to adjacent nodes (parent/children) each minute. Return the minutes until every node is infected.", "graph = {}\nstack = [(root, None)]\nwhile stack:\n    n, p = stack.pop()\n    graph[n.val] = [x.val for x in (n.left, n.right) if x] + ([p] if p is not None else [])\n    for c in (n.left, n.right):\n        if c:\n            stack.append((c, n.val))\nfrom collections import deque\nq, seen, minutes = deque([start]), {start}, -1\nwhile q:\n    minutes += 1\n    for _ in range(len(q)):\n        u = q.popleft()\n        for v in graph[u]:\n            if v not in seen:\n                seen.add(v)\n                q.append(v)\nreturn minutes",
       "P = _parents(L, R)\ns = V.index(start)\ndef dist(a, b):\n    pa, pb = _path_to_root(a, P), _path_to_root(b, P)\n    common = set(pa) & set(pb)\n    lca = next(x for x in pa if x in common)\n    return pa.index(lca) + pb.index(lca)\nreturn max(dist(s, i) for i in range(len(V)))", "BFS", "int", [("root", "TreeNode"), ("start", "int")], kind="target_any"),
    TR("Minimum Swaps to Sort Each Level", "minimum_level_swaps", "Values are unique. Return the minimum total number of swaps needed to sort every level in increasing order (swaps are within a level).", "from collections import deque\ntotal, q = 0, deque([root] if root else [])\nwhile q:\n    vals = [n.val for n in q]\n    order = sorted(range(len(vals)), key=lambda i: vals[i])\n    seen = [False] * len(vals)\n    for i in range(len(vals)):\n        j, cycle = i, 0\n        while not seen[j]:\n            seen[j] = True\n            j = order[j]\n            cycle += 1\n        total += max(0, cycle - 1)\n    for _ in range(len(q)):\n        n = q.popleft()\n        if n.left:\n            q.append(n.left)\n        if n.right:\n            q.append(n.right)\nreturn total",
       "D = _depths(L, R)\ntotal = 0\nfor d in set(D):\n    lv = [V[i] for i in range(len(V)) if D[i] == d]\n    a, sw = list(lv), 0\n    for i in range(len(a)):\n        m = min(range(i, len(a)), key=lambda t: a[t])\n        if m != i:\n            a[i], a[m] = a[m], a[i]\n            sw += 1\n    total += sw\nreturn total", "BFS"),
    TR("Replace Each Value With the Sum of Its Cousins", "replace_value_in_tree", "Replace every node's value with the sum of its cousins' values (nodes on the same level with a different parent). Return the tree.", "from collections import deque\nroot.val = 0\nq = deque([root])\nwhile q:\n    level = list(q)\n    child_sum = sum((c.val for n in level for c in (n.left, n.right) if c))\n    q.clear()\n    for n in level:\n        sib = sum(c.val for c in (n.left, n.right) if c)\n        for c in (n.left, n.right):\n            if c:\n                c.val = child_sum - sib\n                q.append(c)\nreturn root",
       "P = _parents(L, R)\nD = _depths(L, R)\nnew = [sum(V[j] for j in range(len(V)) if D[j] == D[i] and P[j] != P[i]) for i in range(len(V))]\ndef build(i):\n    return None if i is None else TreeNode(new[i], build(L[i]), build(R[i]))\nreturn build(0)", "BFS", "TreeNode", kind="nonempty"),
    TR("Create a Tree From Descriptions", "create_binary_tree", "Each description [parent, child, isLeft] says child is parent's left (1) or right (0) child. Values are unique and form one tree. Return its root.", "nodes, children = {}, set()\nfor p, c, left in descriptions:\n    nodes.setdefault(p, TreeNode(p))\n    nodes.setdefault(c, TreeNode(c))\n    if left:\n        nodes[p].left = nodes[c]\n    else:\n        nodes[p].right = nodes[c]\n    children.add(c)\nreturn next(n for v, n in nodes.items() if v not in children)",
       "kids = {}\nfor p, c, left in descriptions:\n    kids.setdefault(p, [None, None])[0 if left else 1] = c\nroot = ({p for p, _, _ in descriptions} - {c for _, c, _ in descriptions}).pop()\ndef build(v):\n    if v is None:\n        return None\n    l, r = kids.get(v, [None, None])\n    return TreeNode(v, build(l), build(r))\nreturn build(root)", "Construction", "TreeNode", [("descriptions", "List[List[int]]")], kind="desc", raw=True),
    TR("Construct a Tree From Preorder and Postorder", "construct_pre_post", "Values are distinct and every internal node has exactly two children (a full binary tree). Rebuild it from its preorder and postorder traversals.", "index = {v: i for i, v in enumerate(postorder)}\ndef build(a, b, c):\n    # preorder[a..b], postorder starting at c\n    if a > b:\n        return None\n    node = TreeNode(preorder[a])\n    if a == b:\n        return node\n    k = index[preorder[a + 1]] - c + 1\n    node.left = build(a + 1, a + k, c)\n    node.right = build(a + k + 1, b, c + k)\n    return node\nreturn build(0, len(preorder) - 1, 0)",
       "def build(pre, post):\n    if not pre:\n        return None\n    if len(pre) == 1:\n        return TreeNode(pre[0])\n    k = post.index(pre[1]) + 1\n    return TreeNode(pre[0], build(pre[1:k + 1], post[:k]), build(pre[k + 1:], post[k:-1]))\nreturn build(preorder, postorder)", "Construction", "TreeNode", [("preorder", "List[int]"), ("postorder", "List[int]")], kind="prepost", raw=True),
]

# Problems whose first parameter isn't a tree use their own oracle text (no _idx conversion).
for _v in MED + HARD + ADV:
    if _v.get("raw"):
        params = _v["params"]
        sig = ", ".join(p for p, _ in params)
        body = _v["brute"].split(f"def {_v['fn']}(")[1].split("\n", 2)[2]
        _v["brute"] = H + f"def {_v['fn']}({sig}):\n" + body


def _to_tree(vals):
    """Level-order list (with None) → (preorder, inorder, postorder, nodes-with-structure) helper for generators."""
    if not vals:
        return None
    nodes = [None if v is None else [v, None, None] for v in vals]
    kids = [n for n in nodes]
    q, i = [nodes[0]], 1
    qi = 0
    while qi < len(q) and i < len(nodes):
        cur = q[qi]
        qi += 1
        for side in (1, 2):
            if i < len(nodes):
                if nodes[i] is not None:
                    cur[side] = nodes[i]
                    q.append(nodes[i])
                i += 1
    return nodes[0]


def _orders(t):
    pre, ino, post = [], [], []
    def go(n):
        if n is None:
            return
        pre.append(n[0])
        go(n[1])
        ino.append(n[0])
        go(n[2])
        post.append(n[0])
    go(t)
    return pre, ino, post


def _full_tree(r, n_internal):
    vals = r.sample(range(1, 99), 2 * n_internal + 1)
    it = iter(vals)
    def build(k):
        node = [next(it), None, None]
        if k:
            left = r.randint(0, k - 1)
            node[1] = build(left)
            node[2] = build(k - 1 - left)
        return node
    return build(n_internal)


def _gen(r, big, v):
    k = v.get("kind")
    n = r.randint(0, 120 if big else 10)
    if k == "small_vals":
        return (tree_list(r, n, 0, 6, unique=False),)
    if k == "neg_vals":
        return (tree_list(r, n, -9, 9, unique=False),)
    if k == "neg_small":
        return (tree_list(r, n, -3, 4, unique=False),)
    if k == "nonempty":
        return (tree_list(r, max(1, n), 1, 99),)
    if k == "dup_vals":
        return (tree_list(r, n, 1, 3, unique=False),)
    if k == "digits":
        return (tree_list(r, r.randint(0, 12 if big else 8), 0, 9, unique=False),)
    if k == "width":
        return (tree_list(r, r.randint(0, 40 if big else 10), 1, 99),)
    if k == "sym":
        if r.random() < 0.5:
            half = _to_tree(tree_list(r, r.randint(0, 6), 1, 4, unique=False))
            def mirror(t):
                return None if t is None else [t[0], mirror(t[2]), mirror(t[1])]
            root = [r.randint(1, 4), half, mirror(half)]
            out, q = [], [root]
            while q:
                x = q.pop(0)
                out.append(None if x is None else x[0])
                if x is not None:
                    q += [x[1], x[2]]
            while out and out[-1] is None:
                out.pop()
            return (out,)
        return (tree_list(r, n, 1, 3, unique=False),)
    if k == "pair":
        a = tree_list(r, r.randint(0, 8), 1, 3, unique=False)
        return (a, list(a) if r.random() < 0.5 else tree_list(r, r.randint(0, 8), 1, 3, unique=False))
    if k == "target":
        t = tree_list(r, max(1, n), 1, 99)
        return (t, r.choice([x for x in t if x is not None]))
    if k == "target_any":
        t = tree_list(r, max(1, n), 1, 99)
        return (t, r.choice([x for x in t if x is not None]))
    if k == "xy":
        t = tree_list(r, max(2, n), 1, 99)
        vals = [x for x in t if x is not None]
        a, b = r.sample(vals, 2) if len(vals) > 1 else (vals[0], vals[0])
        return (t, a, b)
    if k == "twonodes":
        t = tree_list(r, max(2, n), 1, 99)
        vals = [x for x in t if x is not None]
        a, b = r.sample(vals, 2)
        return (t, a, b)
    if k == "complete":
        m = r.randint(0, 30 if big else 10)
        vals = list(range(1, m + 1))
        if m and r.random() < 0.5:
            vals[r.randrange(m)] = None
        while vals and vals[-1] is None:
            vals.pop()
        return (vals,)
    if k == "small_tree":
        return (tree_list(r, r.randint(0, 9), 1, 9, unique=False),)
    if k == "coins":
        t = tree_list(r, r.randint(1, 12 if big else 7), 1, 99)
        m = sum(1 for x in t if x is not None)
        coins = [0] * m
        for _ in range(m):
            coins[r.randrange(m)] += 1
        it = iter(coins)
        return ([None if x is None else next(it) for x in t],)
    if k == "letters":
        return (tree_list(r, max(1, n), 0, 3, unique=False),)
    if k == "prein" or k == "inpost":
        t = _to_tree(tree_list(r, n, 1, 99))
        pre, ino, post = _orders(t)
        return (pre, ino) if k == "prein" else (ino, post)
    if k == "prepost":
        t = _full_tree(r, r.randint(0, 6))
        pre, _, post = _orders(t)
        return (pre, post)
    if k == "dashes":
        t = _to_tree([x for x in tree_list(r, max(1, n), 1, 99)])
        # single children must be left children
        def fix(node):
            if node is None:
                return None
            node[1], node[2] = fix(node[1]), fix(node[2])
            if node[1] is None and node[2] is not None:
                node[1], node[2] = node[2], None
            return node
        t = fix(t)
        out = []
        def go(node, d):
            if node is None:
                return
            out.append("-" * d + str(node[0]))
            go(node[1], d + 1)
            go(node[2], d + 1)
        go(t, 0)
        return ("".join(out),)
    if k == "desc":
        t = _to_tree(tree_list(r, max(2, n), 1, 99))
        out = []
        def go(node):
            if node is None:
                return
            for side, flag in ((1, 1), (2, 0)):
                if node[side] is not None:
                    out.append([node[0], node[side][0], flag])
                    go(node[side])
        go(t)
        r.shuffle(out)
        return (out,)
    return (tree_list(r, n, 1, 99),)


def _cases(v):
    k = v.get("kind")
    base = [([],), ([1],), ([3, 9, 20, None, None, 15, 7],), ([1, 2, 3, 4, 5, 6, 7],), ([1, 2, None, 3, None, 4],)]
    t = {
        "nonempty": base[1:],
        "small_vals": [([],), ([5, 4, 8, 1, None, 3, 4, 6, 2],), ([1, 2, 3],), ([0],)],
        "neg_vals": [([],), ([-3],), ([1, -2, 3, 4, None, -5],), ([10, 5, -3, 3, 2, None, 11],)],
        "neg_small": [([],), ([10, 5, -3, 3, 2, None, 11, 3, -2, None, 1],), ([1],), ([0, 1, 1],)],
        "dup_vals": [([],), ([1, 1, 1, 1, 1, None, 1],), ([2, 2, 2, 5, 2],), ([1, 2, 1],)],
        "digits": [([1, 2, 3],), ([4, 9, 0, 5, 1],), ([],), ([0],)],
        "width": [([1, 3, 2, 5, 3, None, 9],), ([1, 3, 2, 5, None, None, 9, 6, None, 7],), ([],), ([1],)],
        "sym": [([1, 2, 2, 3, 4, 4, 3],), ([1, 2, 2, None, 3, None, 3],), ([],), ([1],)],
        "pair": [([1, 2, 3], [1, 2, 3]), ([1, 2], [1, None, 2]), ([], []), ([1], [])],
        "target": [([3, 5, 1, 6, 2, 0, 8, None, None, 7, 4], 5), ([1], 1), ([1, 2, 3], 3)],
        "target_any": [([1, 5, 3, None, 4, 10, 6, 9, 2], 3), ([1], 1), ([1, 2, 3], 2)],
        "xy": [([1, 2, 3, 4], 4, 3), ([1, 2, 3, None, 4, None, 5], 5, 4), ([1, 2, 3, None, 4], 2, 3)],
        "twonodes": [([5, 1, 2, 3, None, 6, 4], 3, 6), ([2, 1], 2, 1), ([1, 2, 3], 2, 3)],
        "complete": [([1, 2, 3, 4, 5, 6],), ([1, 2, 3, 4, 5, None, 7],), ([],), ([1],)],
        "small_tree": [([0, 0, None, 0, 0],), ([0, 0, None, 0, None, 0, None, None, 0],), ([],), ([3, 2, 3, None, 3, None, 1],)],
        "coins": [([3, 0, 0],), ([0, 3, 0],), ([1],), ([1, 0, 2],)],
        "letters": [([0, 1, 2, 3, 3, 3, 3],), ([2, 2, 1, None, 1, 0, None, 0],), ([0],)],
        "prein": [([3, 9, 20, 15, 7], [9, 3, 15, 20, 7]), ([], []), ([1], [1])],
        "inpost": [([9, 3, 15, 20, 7], [9, 15, 7, 20, 3]), ([], []), ([2, 1], [2, 1])],
        "prepost": [([1, 2, 4, 5, 3, 6, 7], [4, 5, 2, 6, 7, 3, 1]), ([1], [1])],
        "dashes": [("1-2--3--4-5--6--7",), ("1-2--3---4-5--6---7",), ("1-401--349---90--88",)],
        "desc": [([[20, 15, 1], [20, 17, 0], [50, 20, 1], [50, 80, 0], [80, 19, 1]],), ([[1, 2, 1], [2, 3, 0], [3, 4, 1]],)],
    }
    return t.get(k, base)


COMMON = dict(topic=T, hint="Most tree problems are 'solve for the children, then combine at the node' (DFS) or 'process one level at a time' (BFS with a queue).",
              approach="Recursive DFS returning what the parent needs (or a level-by-level BFS); the brute force rebuilds the tree as index arrays and checks each node or path directly.", time="O(n)", space="O(height)",
              gen=_gen, cases=_cases, companies=SVC, viz="tree")

FAMILIES = [
    Fam("tree-basic", diff="Basic", variants=BASIC, **COMMON, sub="DFS", params=[("root", "TreeNode")], ret="int"),
    Fam("tree-easy", diff="Easy", variants=EASY, **COMMON, sub="Traversals", params=[("root", "TreeNode")], ret="int"),
    Fam("tree-medium", diff="Medium", variants=MED, **{**COMMON, "companies": PROD + SVC[:2]}, sub="Paths", params=[("root", "TreeNode")], ret="int"),
    Fam("tree-hard", diff="Hard", variants=HARD, **{**COMMON, "companies": PROD}, sub="Height with side result", params=[("root", "TreeNode")], ret="int"),
    Fam("tree-adv", diff="Advanced", variants=ADV, **{**COMMON, "companies": PROD}, sub="Construction", params=[("root", "TreeNode")], ret="int"),
]
