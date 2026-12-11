from _fam import Fam, arr, code

T = "Linked List"
SVC = ["Infosys", "TCS", "Wipro", "Accenture", "Cognizant"]
PROD = ["Amazon", "Microsoft", "Google", "Flipkart", "Adobe"]

# Brute-force oracles work on plain Python lists: `vals(head)` and `build(values)` are defined in each oracle.
B = "def _vals(h):\n    out = []\n    while h:\n        out.append(h.val)\n        h = h.next\n    return out\n\ndef _build(xs):\n    d = c = ListNode(0)\n    for x in xs:\n        c.next = ListNode(x)\n        c = c.next\n    return d.next\n\n"


def L(title, fn, st, body, brute_expr, sub, ret="ListNode", params=None, **kw):
    params = params or [("head", "ListNode")]
    sig = ", ".join(p for p, _ in params)
    conv = "".join(f"    {p} = _vals({p})\n" if t == "ListNode" else f"    {p} = [_vals(x) for x in {p}]\n" for p, t in params if t in ("ListNode", "List[ListNode]"))
    wrap = "_build(" + brute_expr + ")" if ret == "ListNode" else brute_expr
    return dict(title=title, fn=fn, statement=st, solution=code(f"def {fn}({sig}):", body), brute=B + f"def {fn}({sig}):\n{conv}    return {wrap}\n",
                sub=sub, ret=ret, params=params, **kw)


def gen1(r, big, v):
    lo, hi = v.get("lo", -5), v.get("hi", 9)
    if v.get("sorted"):
        return (sorted(arr(r, big, lo, hi, v.get("mn", 0), 12, v.get("large", 300))),)
    return (arr(r, big, lo, hi, v.get("mn", 0), 12, v.get("large", 300)),)


def cases1(v):
    base = [([],), ([1],), ([1, 2, 3, 4, 5],), ([2, 2, 2],), ([5, -1, 3, 0],)]
    if v.get("sorted"):
        base = [([],), ([1],), ([1, 1, 2, 3, 3],), ([2, 2, 2],), ([-1, 0, 4],)]
    return [c for c in base if len(c[0]) >= v.get("mn", 0)]


def agg(title, fn, st, loop, init, final, brute, ret="int", **kw):
    body = f"{init}\ncur = head\nwhile cur:\n" + "\n".join("    " + l for l in loop.split("\n")) + f"\n    cur = cur.next\nreturn {final}"
    return L(title, fn, st, body, brute, "Traversal", ret, **kw)


BASIC = [
    agg("Sum of Linked List Values", "list_sum", "Return the sum of all node values.", "total += cur.val", "total = 0", "total", "sum(head)"),
    agg("Maximum Value in a Linked List", "list_max", "Return the largest value in the non-empty list.", "best = max(best, cur.val)", "best = head.val", "best", "max(head)", mn=1),
    agg("Minimum Value in a Linked List", "list_min", "Return the smallest value in the non-empty list.", "best = min(best, cur.val)", "best = head.val", "best", "min(head)", mn=1),
    agg("Count Even Values in a Linked List", "list_count_even", "Return how many nodes hold an even value.", "count += cur.val % 2 == 0", "count = 0", "count", "sum(1 for x in head if x % 2 == 0)"),
    agg("Linked List to Array", "list_to_array", "Return the node values in order as a Python list.", "out.append(cur.val)", "out = []", "out", "head", ret="List[int]"),
    agg("Count Nodes Greater Than the Head", "count_greater_than_head", "Return how many nodes hold a value strictly greater than the first node's (0 for an empty list).", "count += cur.val > first", "count = 0\nfirst = head.val if head else 0", "count", "sum(1 for x in head if x > head[0]) if head else 0"),
    agg("Value of the Last Node", "last_value", "Return the value of the last node, or None for an empty list.", "last = cur.val", "last = None", "last", "head[-1] if head else None", ret="Optional[int]"),
    agg("Is the Linked List Sorted", "is_list_sorted", "Return True if values never decrease along the list.", "ok = ok and (prev is None or prev <= cur.val)\nprev = cur.val", "ok = True\nprev = None", "ok", "head == sorted(head)", ret="bool"),
    agg("Count Sign Changes Along a Linked List", "count_sign_changes", "Count adjacent node pairs where one value is negative and the other is positive (zeros never count).", "if prev is not None and prev * cur.val < 0:\n    changes += 1\nprev = cur.val", "changes = 0\nprev = None", "changes", "sum(1 for a, b in zip(head, head[1:]) if a * b < 0)"),
    agg("Average of a Linked List (Floor)", "list_floor_average", "Return the floor of the average of the node values (non-empty list).", "total += cur.val\nn += 1", "total = n = 0", "total // n", "sum(head) // len(head)", mn=1),
] + [agg(f"Count Occurrences of {k} in a Linked List", f"count_value_{k}", f"Return how many nodes hold the value {k}.", f"count += cur.val == {k}", "count = 0", "count", f"head.count({k})", lo=0, hi=4) for k in range(0, 5)] + [
    agg(f"Linked List Contains {k}", f"list_contains_{k}", f"Return True if some node holds the value {k}.", f"found = found or cur.val == {k}", "found = False", "found", f"{k} in head", ret="bool", lo=0, hi=6) for k in range(1, 5)]


def delete_k(k):
    return L(f"Delete All Nodes With Value {k}", f"delete_value_{k}", f"Remove every node whose value is {k} and return the new head.",
             f"dummy = ListNode(0, head)\ncur = dummy\nwhile cur.next:\n    if cur.next.val == {k}:\n        cur.next = cur.next.next\n    else:\n        cur = cur.next\nreturn dummy.next", f"[x for x in head if x != {k}]", "Deletion", lo=0, hi=5)


def insert_tail(k):
    return L(f"Append {k} at the Tail", f"append_{k}", f"Append a new node with value {k} at the end of the list and return the head.",
             f"node = ListNode({k})\nif not head:\n    return node\ncur = head\nwhile cur.next:\n    cur = cur.next\ncur.next = node\nreturn head", f"head + [{k}]", "Insertion")


def insert_sorted(k):
    return L(f"Insert {k} Into a Sorted Linked List", f"insert_sorted_{k}", f"The list is sorted ascending. Insert a node with value {k} so it stays sorted (after any equal values) and return the head.",
             f"dummy = ListNode(0, head)\ncur = dummy\nwhile cur.next and cur.next.val <= {k}:\n    cur = cur.next\ncur.next = ListNode({k}, cur.next)\nreturn dummy.next", f"sorted(head + [{k}])", "Insertion", sorted=True, lo=0, hi=9)


def kth_end(k):
    return L(f"Value of the {k}{'st' if k == 1 else 'nd' if k == 2 else 'rd' if k == 3 else 'th'} Node From the End", f"kth_from_end_{k}", f"Return the value of the {k}-th node from the end (1 = last), or None if the list is shorter. Use two pointers {k} apart.",
             f"lead = head\nfor _ in range({k}):\n    if not lead:\n        return None\n    lead = lead.next\ntrail = head\nwhile lead:\n    lead = lead.next\n    trail = trail.next\nreturn trail.val", f"head[-{k}] if len(head) >= {k} else None", "Gap pointers", "Optional[int]")


EASY = [delete_k(k) for k in range(0, 6)] + [insert_tail(k) for k in range(1, 6)] + [insert_sorted(k) for k in range(0, 7)] + [kth_end(k) for k in range(1, 6)] + [
    L("Remove Duplicates From a Sorted List", "delete_duplicates", "The list is sorted. Delete nodes so each value appears once; return the head.", "cur = head\nwhile cur and cur.next:\n    if cur.next.val == cur.val:\n        cur.next = cur.next.next\n    else:\n        cur = cur.next\nreturn head", "[x for i, x in enumerate(head) if i == 0 or head[i - 1] != x]", "Deletion", sorted=True),
    L("Palindrome Linked List", "is_palindrome_list", "Return True if the values read the same forwards and backwards. Aim for O(1) extra space: find the middle, reverse the second half, compare.", "slow = fast = head\nwhile fast and fast.next:\n    slow = slow.next\n    fast = fast.next.next\nprev = None\nwhile slow:\n    slow.next, prev, slow = prev, slow, slow.next\nleft, right = head, prev\nwhile right:\n    if left.val != right.val:\n        return False\n    left, right = left.next, right.next\nreturn True", "head == head[::-1]", "Fast and slow pointers", "bool", lo=0, hi=2),
    L("Delete the Middle Node", "delete_middle", "Delete the middle node (index ⌊n/2⌋, 0-based) and return the head (an empty list if it had one node).", "if not head or not head.next:\n    return None\nslow, fast = head, head.next.next\nwhile fast and fast.next:\n    slow = slow.next\n    fast = fast.next.next\nslow.next = slow.next.next\nreturn head", "head[:len(head) // 2] + head[len(head) // 2 + 1:]", "Fast and slow pointers"),
    L("Binary Linked List to Integer", "binary_list_to_int", "Each node holds 0 or 1, most significant bit first. Return the number in decimal (0 for an empty list).", "num = 0\ncur = head\nwhile cur:\n    num = num * 2 + cur.val\n    cur = cur.next\nreturn num", "int(''.join(map(str, head)) or '0', 2)", "Traversal", "int", lo=0, hi=1, large=40, cases=lambda v: [([1, 0, 1],), ([],), ([0],), ([1, 1, 1, 1],), ([0, 0, 1],)]),
    L("Swap First and Last Values", "swap_first_last_values", "Swap the values stored in the first and last nodes; return the head.", "if not head:\n    return head\nlast = head\nwhile last.next:\n    last = last.next\nhead.val, last.val = last.val, head.val\nreturn head", "[head[-1]] + head[1:-1] + [head[0]] if len(head) > 1 else head", "Traversal"),
    L("Values at Even Positions", "even_position_values", "Return the values of nodes at positions 0, 2, 4, … as a list.", "out = []\ncur = head\nwhile cur:\n    out.append(cur.val)\n    cur = cur.next.next if cur.next else None\nreturn out", "head[::2]", "Traversal", "List[int]"),
    L("Twin Sum Maximum", "pair_sum_max", "The list has even length n. Node i and node n − 1 − i are twins. Return the maximum twin sum.", "vals = []\ncur = head\nwhile cur:\n    vals.append(cur.val)\n    cur = cur.next\nreturn max(vals[i] + vals[-1 - i] for i in range(len(vals) // 2))", "max(head[i] + head[-1 - i] for i in range(len(head) // 2))", "Fast and slow pointers", "int", even=True),
]


def rotate(k):
    return L(f"Rotate a Linked List Right by {k}", f"rotate_list_{k}", f"Rotate the list to the right by {k} places and return the new head.",
             f"if not head:\n    return head\nn, tail = 1, head\nwhile tail.next:\n    tail = tail.next\n    n += 1\nk = {k} % n\nif k == 0:\n    return head\nnew_tail = head\nfor _ in range(n - k - 1):\n    new_tail = new_tail.next\nnew_head = new_tail.next\nnew_tail.next = None\ntail.next = head\nreturn new_head",
             f"head[-({k} % len(head)):] + head[:-({k} % len(head))] if head and {k} % len(head) else head", "Pointer reversal")


def reverse_between(m, n):
    return L(f"Reverse Positions {m} to {n}", f"reverse_between_{m}_{n}", f"Reverse the nodes from position {m} to position {n} (1-based, clipped to the list length) and return the head.",
             f"dummy = ListNode(0, head)\nprev = dummy\nfor _ in range({m} - 1):\n    if not prev.next:\n        return head\n    prev = prev.next\ncur = prev.next\nfor _ in range({n} - {m}):\n    if not cur or not cur.next:\n        break\n    nxt = cur.next\n    cur.next = nxt.next\n    nxt.next = prev.next\n    prev.next = nxt\nreturn dummy.next",
             f"head[:{m} - 1] + head[{m} - 1:{n}][::-1] + head[{n}:]", "Pointer reversal")


def partition_x(x):
    return L(f"Partition a Linked List Around {x}", f"partition_list_{x}", f"Move all nodes with values less than {x} before the others, keeping the original relative order in both parts.",
             f"small = s = ListNode(0)\nbig = b = ListNode(0)\ncur = head\nwhile cur:\n    if cur.val < {x}:\n        s.next = cur\n        s = s.next\n    else:\n        b.next = cur\n        b = b.next\n    cur = cur.next\nb.next = None\ns.next = big.next\nreturn small.next",
             f"[v for v in head if v < {x}] + [v for v in head if v >= {x}]", "Splicing", lo=0, hi=8)


def delete_every(k):
    return L(f"Delete Every {k}th Node", f"delete_every_{k}th", f"Delete nodes at positions {k}, {2 * k}, {3 * k}, … (1-based) and return the head.",
             f"dummy = ListNode(0, head)\ncur = dummy\ni = 0\nwhile cur.next:\n    i += 1\n    if i % {k} == 0:\n        cur.next = cur.next.next\n    else:\n        cur = cur.next\nreturn dummy.next", f"[x for i, x in enumerate(head, 1) if i % {k}]", "Deletion")


def split_parts(k):
    return L(f"Split a Linked List Into {k} Parts", f"split_into_{k}_parts", f"Split the list into {k} consecutive parts whose sizes differ by at most one, earlier parts larger. Return the parts (some may be empty).",
             f"n, cur = 0, head\nwhile cur:\n    n += 1\n    cur = cur.next\nsize, extra = divmod(n, {k})\nparts = []\ncur = head\nfor i in range({k}):\n    part_head = cur\n    for _ in range(size + (i < extra) - 1):\n        cur = cur.next if cur else None\n    if cur:\n        cur.next, cur = None, cur.next\n    parts.append(part_head)\nreturn parts",
             f"[head[sum(len(head) // {k} + (j < len(head) % {k}) for j in range(i)):sum(len(head) // {k} + (j < len(head) % {k}) for j in range(i + 1))] for i in range({k})]", "Splicing", "List[ListNode]")


def swap_kth(k):
    return L(f"Swap the {k}th Node From the Start and End", f"swap_kth_{k}", f"Swap the values of the {k}-th node from the start and the {k}-th node from the end (1-based). If the list is shorter than {k}, return it unchanged.",
             f"first = head\nfor _ in range({k} - 1):\n    if not first:\n        return head\n    first = first.next\nif not first:\n    return head\nlead, second = first, head\nwhile lead.next:\n    lead = lead.next\n    second = second.next\nfirst.val, second.val = second.val, first.val\nreturn head",
             f"(lambda a: (a.__setitem__(slice(None), a[:{k} - 1] + [a[-{k}]] + a[{k}:len(a) - {k}] + [a[{k} - 1]] + a[len(a) - {k} + 1:]) if len(a) >= 2 * {k} else (a.__setitem__(slice(None), a) if len(a) < {k} else a.__setitem__({k} - 1, a[{k} - 1]) or a.__setitem__(slice(None), _swap(a, {k} - 1, len(a) - {k})))) or a)(list(head))", "Gap pointers")


MED = [rotate(k) for k in range(1, 7)] + [reverse_between(m, n) for m, n in [(1, 2), (2, 4), (1, 5), (3, 6), (2, 3), (4, 8)]] + [partition_x(x) for x in range(0, 6)] + [delete_every(k) for k in range(2, 7)] + [split_parts(k) for k in range(2, 6)] + [
    L("Swap Nodes in Pairs", "swap_pairs", "Swap every two adjacent nodes (by relinking, not by changing values) and return the head.", "dummy = ListNode(0, head)\nprev = dummy\nwhile prev.next and prev.next.next:\n    a, b = prev.next, prev.next.next\n    a.next = b.next\n    b.next = a\n    prev.next = b\n    prev = a\nreturn dummy.next", "[head[i ^ 1] if (i ^ 1) < len(head) else head[i] for i in range(len(head))]", "Pointer reversal"),
    L("Odd Even Linked List", "odd_even_list", "Group the nodes at odd positions (1st, 3rd, …) followed by those at even positions, keeping relative order. O(1) extra space.", "if not head:\n    return head\nodd, even = head, head.next\neven_head = even\nwhile even and even.next:\n    odd.next = even.next\n    odd = odd.next\n    even.next = odd.next\n    even = even.next\nodd.next = even_head\nreturn head", "head[::2] + head[1::2]", "Splicing"),
    L("Remove All Duplicated Values From a Sorted List", "delete_all_duplicates", "The list is sorted. Remove every value that appears more than once, keeping only values that appeared exactly once.", "dummy = ListNode(0, head)\nprev = dummy\ncur = head\nwhile cur:\n    if cur.next and cur.next.val == cur.val:\n        while cur.next and cur.next.val == cur.val:\n            cur = cur.next\n        prev.next = cur.next\n    else:\n        prev = prev.next\n    cur = cur.next\nreturn dummy.next", "[x for x in head if head.count(x) == 1]", "Deletion", sorted=True),
    L("Reorder List", "reorder_list", "Reorder L0 → L1 → … → Ln into L0 → Ln → L1 → Ln−1 → … in place and return the head.", "if not head:\n    return head\nslow = fast = head\nwhile fast.next and fast.next.next:\n    slow = slow.next\n    fast = fast.next.next\nsecond = slow.next\nslow.next = None\nprev = None\nwhile second:\n    second.next, prev, second = prev, second, second.next\nfirst, second = head, prev\nwhile second:\n    first.next, first = second, first.next\n    second.next, second = first, second.next\nreturn head", "[head[(i // 2) if i % 2 == 0 else len(head) - 1 - i // 2] for i in range(len(head))]", "Fast and slow pointers"),
    L("Add Two Numbers (Most Significant Digit First)", "add_two_numbers_forward", "Two non-negative numbers are stored most significant digit first. Return their sum in the same format.", "def to_int(node):\n    n = 0\n    while node:\n        n = n * 10 + node.val\n        node = node.next\n    return n\ntotal = to_int(l1) + to_int(l2)\ndummy = ListNode(0)\nfor d in str(total):\n    pass\nhead = None\nfor d in reversed(str(total)):\n    head = ListNode(int(d), head)\nreturn head", "[int(c) for c in str(int(''.join(map(str, l1)) or '0') + int(''.join(map(str, l2)) or '0'))]", "Carry propagation", params=[("l1", "ListNode"), ("l2", "ListNode")], digits=True),
    L("Sort a Linked List", "sort_list", "Sort the list ascending in O(n log n) with merge sort and return the head.", "if not head or not head.next:\n    return head\nslow, fast = head, head.next\nwhile fast and fast.next:\n    slow = slow.next\n    fast = fast.next.next\nmid, slow.next = slow.next, None\nleft, right = sort_list(head), sort_list(mid)\ndummy = tail = ListNode(0)\nwhile left and right:\n    if left.val <= right.val:\n        tail.next, left = left, left.next\n    else:\n        tail.next, right = right, right.next\n    tail = tail.next\ntail.next = left or right\nreturn dummy.next", "sorted(head)", "Splicing"),
    L("Insertion Sort a Linked List", "insertion_sort_list", "Sort the list ascending with insertion sort (splice each node into a growing sorted list).", "dummy = ListNode(0)\ncur = head\nwhile cur:\n    nxt = cur.next\n    p = dummy\n    while p.next and p.next.val <= cur.val:\n        p = p.next\n    cur.next = p.next\n    p.next = cur\n    cur = nxt\nreturn dummy.next", "sorted(head)", "Insertion"),
    L("Middle Value of a Linked List (First Middle)", "first_middle_value", "Return the value of the middle node; for even length return the first of the two middles (non-empty list).", "slow, fast = head, head\nwhile fast.next and fast.next.next:\n    slow = slow.next\n    fast = fast.next.next\nreturn slow.val", "head[(len(head) - 1) // 2]", "Fast and slow pointers", "int", mn=1),
] + [swap_kth(k) for k in range(1, 5)]


def reverse_alt(k):
    return L(f"Reverse Alternate Groups of {k}", f"reverse_alternate_{k}", f"Reverse the first {k} nodes, keep the next {k} as they are, reverse the next {k}, and so on (a short last group is reversed only if it falls on a 'reverse' turn).",
             f"vals = []\ncur = head\nwhile cur:\n    vals.append(cur.val)\n    cur = cur.next\nout = []\nfor i in range(0, len(vals), {k}):\n    block = vals[i:i + {k}]\n    out += block[::-1] if (i // {k}) % 2 == 0 else block\ncur = head\nfor v in out:\n    cur.val = v\n    cur = cur.next\nreturn head",
             f"[x for i in range(0, len(head), {k}) for x in (head[i:i + {k}][::-1] if (i // {k}) % 2 == 0 else head[i:i + {k}])]", "Pointer reversal")


def add_base(b):
    return L(f"Add Two Numbers in Base {b}", f"add_base_{b}", f"Two non-negative base-{b} numbers are stored as digit lists, least significant digit first. Return their sum in the same format.",
             f"dummy = tail = ListNode(0)\ncarry = 0\nwhile l1 or l2 or carry:\n    total = carry + (l1.val if l1 else 0) + (l2.val if l2 else 0)\n    carry, digit = divmod(total, {b})\n    tail.next = ListNode(digit)\n    tail = tail.next\n    l1 = l1.next if l1 else None\n    l2 = l2.next if l2 else None\nreturn dummy.next",
             f"(lambda n: [] if False else _digits(n, {b}))(sum(d * {b} ** i for i, d in enumerate(l1)) + sum(d * {b} ** i for i, d in enumerate(l2)))", "Carry propagation", params=[("l1", "ListNode"), ("l2", "ListNode")], base=b)


def multiply_k(k):
    return L(f"Multiply a Linked-List Number by {k}", f"multiply_by_{k}", f"A non-negative number is stored least significant digit first (base 10). Return the number multiplied by {k} in the same format.",
             f"dummy = tail = ListNode(0)\ncarry = 0\ncur = head\nwhile cur or carry:\n    total = carry + (cur.val * {k} if cur else 0)\n    carry, digit = divmod(total, 10)\n    tail.next = ListNode(digit)\n    tail = tail.next\n    cur = cur.next if cur else None\nreturn dummy.next",
             f"_digits(sum(d * 10 ** i for i, d in enumerate(head)) * {k}, 10) if head else []", "Carry propagation", base=10, single=True)


def delete_n_after_m(m, n):
    return L(f"Keep {m}, Delete {n}, Repeat", f"keep_{m}_delete_{n}", f"Walk the list keeping {m} nodes, then deleting the next {n} nodes, repeating until the end. Return the head.",
             f"cur = head\nwhile cur:\n    for _ in range({m} - 1):\n        if not cur:\n            break\n        cur = cur.next\n    if not cur:\n        break\n    gone = cur.next\n    for _ in range({n}):\n        if not gone:\n            break\n        gone = gone.next\n    cur.next = gone\n    cur = gone\nreturn head",
             f"[x for i, x in enumerate(head) if i % ({m} + {n}) < {m}]", "Deletion")


HARD = [reverse_alt(k) for k in range(2, 6)] + [add_base(b) for b in range(2, 10)] + [multiply_k(k) for k in range(2, 10)] + [delete_n_after_m(m, n) for m, n in [(1, 1), (2, 1), (2, 3), (3, 2)]] + [
    L("Merge K Sorted Linked Lists", "merge_k_lists", "Merge `lists` (each sorted) into one sorted list using a min-heap.", "import heapq\nheap = [(node.val, i, node) for i, node in enumerate(lists) if node]\nheapq.heapify(heap)\ndummy = tail = ListNode(0)\nwhile heap:\n    _, i, node = heapq.heappop(heap)\n    tail.next = node\n    tail = node\n    if node.next:\n        heapq.heappush(heap, (node.next.val, i, node.next))\nreturn dummy.next", "sorted(x for l in lists for x in l)", "Splicing", params=[("lists", "List[ListNode]")], klists=True),
    L("Next Greater Node in a Linked List", "next_larger_nodes", "For each node return the value of the first later node with a strictly larger value, or 0.", "vals = []\ncur = head\nwhile cur:\n    vals.append(cur.val)\n    cur = cur.next\nout = [0] * len(vals)\nstack = []\nfor i, v in enumerate(vals):\n    while stack and vals[stack[-1]] < v:\n        out[stack.pop()] = v\n    stack.append(i)\nreturn out", "[next((y for y in head[i + 1:] if y > x), 0) for i, x in enumerate(head)]", "Traversal", "List[int]"),
    L("Remove Zero-Sum Consecutive Nodes", "remove_zero_sum_sublists", "Repeatedly delete consecutive sequences of nodes summing to 0 until none remain (use prefix sums). Return the head.", "dummy = ListNode(0, head)\nlast = {}\nprefix, cur = 0, dummy\nwhile cur:\n    prefix += cur.val\n    last[prefix] = cur\n    cur = cur.next\nprefix, cur = 0, dummy\nwhile cur:\n    prefix += cur.val\n    cur.next = last[prefix].next\n    cur = cur.next\nreturn dummy.next",
      "_zero_sum(head)", "Traversal", lo=-3, hi=3),
]


def reverse_k_from_end(k):
    return L(f"Reverse Groups of {k} Counted From the End", f"reverse_groups_from_end_{k}", f"Split the list into groups of {k} counted from the end (the leftover short group is at the front and stays as is); reverse every full group. Return the head.",
             f"vals = []\ncur = head\nwhile cur:\n    vals.append(cur.val)\n    cur = cur.next\nr = len(vals) % {k}\nout = vals[:r]\nfor i in range(r, len(vals), {k}):\n    out += vals[i:i + {k}][::-1]\ncur = head\nfor v in out:\n    cur.val = v\n    cur = cur.next\nreturn head",
             f"head[:len(head) % {k}] + [x for i in range(len(head) % {k}, len(head), {k}) for x in head[i:i + {k}][::-1]]", "Pointer reversal")


def mod_rearrange(k):
    return L(f"Rearrange a Linked List by Position Modulo {k}", f"rearrange_mod_{k}", f"Relink the nodes so all nodes at positions ≡ 0 (mod {k}) come first, then ≡ 1, …, then ≡ {k - 1} (0-based positions), keeping relative order inside each group. O(1) extra space besides {k} pointers.",
             f"heads = [ListNode(0) for _ in range({k})]\ntails = list(heads)\ncur, i = head, 0\nwhile cur:\n    tails[i % {k}].next = cur\n    tails[i % {k}] = cur\n    cur = cur.next\n    i += 1\nfor t in tails:\n    t.next = None\nfor j in range({k} - 1):\n    tails[j].next = heads[j + 1].next\n    if tails[j + 1] is heads[j + 1]:\n        tails[j + 1] = tails[j]\nreturn heads[0].next",
             f"[x for m in range({k}) for x in head[m::{k}]]", "Splicing")


ADV = [reverse_k_from_end(k) for k in range(2, 7)] + [mod_rearrange(k) for k in range(2, 6)] + [
    L("Reverse Nodes in Even-Length Groups", "reverse_even_length_groups", "Group nodes into lengths 1, 2, 3, … (the last group may be shorter). Reverse every group whose actual length is even. Return the head.", "vals = []\ncur = head\nwhile cur:\n    vals.append(cur.val)\n    cur = cur.next\nout, i, size = [], 0, 1\nwhile i < len(vals):\n    block = vals[i:i + size]\n    out += block[::-1] if len(block) % 2 == 0 else block\n    i += size\n    size += 1\ncur = head\nfor v in out:\n    cur.val = v\n    cur = cur.next\nreturn head", "_even_groups(head)", "Pointer reversal"),
    L("Sort a List Sorted by Absolute Values", "sort_by_actual_values", "The list is sorted by absolute value. Return it sorted by actual value in one pass: move each negative node to the front.", "if not head:\n    return head\nprev, cur = head, head.next\nwhile cur:\n    if cur.val < 0:\n        prev.next = cur.next\n        cur.next = head\n        head = cur\n        cur = prev.next\n    else:\n        prev, cur = cur, cur.next\nreturn head", "sorted(head)", "Splicing", absorted=True),
    L("Merge a List In Between", "merge_in_between", "Remove the nodes of `list1` from index a to index b (0-based, inclusive, 1 ≤ a ≤ b < len − 1) and put `list2` in their place. Here a = 1 and b = len(list1) − 2.", "a, b = 1, None\nn, cur = 0, list1\nwhile cur:\n    n += 1\n    cur = cur.next\nb = n - 2\nbefore = list1\nfor _ in range(a - 1):\n    before = before.next\nafter = before\nfor _ in range(b - a + 2):\n    after = after.next\nbefore.next = list2\ntail = list2\nwhile tail and tail.next:\n    tail = tail.next\nif tail:\n    tail.next = after\nelse:\n    before.next = after\nreturn list1",
      "list1[:1] + list2 + list1[-1:]", "Splicing", params=[("list1", "ListNode"), ("list2", "ListNode")], between=True),
    L("Multiply Two Linked-List Numbers", "multiply_two_lists", "Two non-negative numbers are stored least significant digit first. Return their product in the same format (digit-by-digit long multiplication).", "a, b = [], []\nwhile l1:\n    a.append(l1.val)\n    l1 = l1.next\nwhile l2:\n    b.append(l2.val)\n    l2 = l2.next\nres = [0] * (len(a) + len(b) + 1)\nfor i, x in enumerate(a):\n    for j, y in enumerate(b):\n        res[i + j] += x * y\nfor i in range(len(res) - 1):\n    res[i + 1] += res[i] // 10\n    res[i] %= 10\nwhile len(res) > 1 and res[-1] == 0:\n    res.pop()\ndummy = tail = ListNode(0)\nfor d in res:\n    tail.next = ListNode(d)\n    tail = tail.next\nreturn dummy.next",
      "_digits(sum(d * 10 ** i for i, d in enumerate(l1)) * sum(d * 10 ** i for i, d in enumerate(l2)), 10)", "Carry propagation", params=[("l1", "ListNode"), ("l2", "ListNode")], base=10),
]

HELPERS = ("def _digits(n, b):\n    out = []\n    while True:\n        out.append(n % b)\n        n //= b\n        if n == 0:\n            return out\n\n"
           "def _swap(a, i, j):\n    a = list(a)\n    a[i], a[j] = a[j], a[i]\n    return a\n\n"
           "def _zero_sum(xs):\n    changed = True\n    xs = list(xs)\n    while changed:\n        changed = False\n        for i in range(len(xs)):\n            s = 0\n            for j in range(i, len(xs)):\n                s += xs[j]\n                if s == 0:\n                    xs = xs[:i] + xs[j + 1:]\n                    changed = True\n                    break\n            if changed:\n                break\n    return xs\n\n"
           "def _even_groups(xs):\n    out, i, size = [], 0, 1\n    while i < len(xs):\n        block = xs[i:i + size]\n        out += block[::-1] if len(block) % 2 == 0 else block\n        i += size\n        size += 1\n    return out\n\n")
for _v in BASIC + EASY + MED + HARD + ADV:
    _v["brute"] = HELPERS + _v["brute"]
# swap_kth brute, written plainly
for _v in MED:
    if _v["fn"].startswith("swap_kth_"):
        k = int(_v["fn"].rsplit("_", 1)[1])
        _v["brute"] = B + HELPERS + f"def {_v['fn']}(head):\n    a = _vals(head)\n    if len(a) >= {k}:\n        a = _swap(a, {k} - 1, len(a) - {k})\n    return _build(a)\n"
# the forward-add solution had a leftover loop; keep the reference clean
for _v in MED:
    if _v["fn"] == "add_two_numbers_forward":
        _v["solution"] = code("def add_two_numbers_forward(l1, l2):", "def to_int(node):\n    n = 0\n    while node:\n        n = n * 10 + node.val\n        node = node.next\n    return n\ntotal = to_int(l1) + to_int(l2)\nhead = None\nfor d in reversed(str(total)):\n    head = ListNode(int(d), head)\nreturn head")


def _gen(r, big, v):
    if v.get("base"):
        b = v["base"]
        num = lambda: [r.randint(0, b - 1) for _ in range(r.randint(0, 40 if big else 5))] + [r.randint(1, b - 1)]
        return (num(),) if v.get("single") else (num(), num())
    if v.get("digits"):
        num = lambda: [r.randint(1, 9)] + [r.randint(0, 9) for _ in range(r.randint(0, 30 if big else 5))]
        return (num(), num())
    if v.get("klists"):
        return ([sorted(arr(r, big, -9, 9, 0, 5, 40)) for _ in range(r.randint(0, 6))],)
    if v.get("even"):
        return (arr(r, False, 0, 9, 1, 1) * 0 + [r.randint(0, 9) for _ in range(2 * r.randint(1, 6 if not big else 100))],)
    if v.get("absorted"):
        return (sorted(arr(r, big, -9, 9, 0, 12), key=abs),)
    if v.get("between"):
        return (arr(r, False, 0, 9, 3, 9), arr(r, False, 10, 19, 0, 5))
    return gen1(r, big, v)


def _cases(v):
    if v.get("base"):
        if v.get("single"):
            return [([0],), ([9, 9, 9],), ([1, 2, 3],)]
        b = v["base"]
        return [([b - 1, b - 1], [1]), ([0], [0]), ([1, 0, 1], [b - 1])]
    if v.get("digits"):
        return [([7, 2, 4, 3], [5, 6, 4]), ([0], [0]), ([9, 9], [1])]
    if v.get("klists"):
        return [([[1, 4, 5], [1, 3, 4], [2, 6]],), ([],), ([[]],)]
    if v.get("even"):
        return [([5, 4, 2, 1],), ([4, 2, 2, 3],), ([1, 100000],)]
    if v.get("absorted"):
        return [([0, 2, -5, 5, 10, -10],), ([0, 1, 2],), ([1],), ([],)]
    if v.get("between"):
        return [([10, 1, 13, 6, 9, 5], [1000000, 1000001, 1000002]), ([0, 1, 2], []), ([3, 4, 5, 6], [7])]
    return cases1(v)


COMMON = dict(topic=T, hint="Draw the pointers. A dummy head node removes most edge cases at the front of the list.",
              approach="Walk the list once with one or two pointers, relinking `next` fields as you go; the brute force converts to a Python list, transforms it and rebuilds.", time="O(n)", space="O(1)",
              ret="ListNode", gen=_gen, cases=_cases, companies=SVC)

FAMILIES = [
    Fam("ll-basic", diff="Basic", variants=BASIC, **COMMON, sub="Traversal"),
    Fam("ll-easy", diff="Easy", variants=EASY, **COMMON, sub="Deletion"),
    Fam("ll-medium", diff="Medium", variants=MED, **{**COMMON, "companies": PROD + SVC[:2]}, sub="Pointer reversal"),
    Fam("ll-hard", diff="Hard", variants=HARD, **{**COMMON, "companies": PROD}, sub="Carry propagation"),
    Fam("ll-adv", diff="Advanced", variants=ADV, **{**COMMON, "companies": PROD}, sub="Splicing"),
]
