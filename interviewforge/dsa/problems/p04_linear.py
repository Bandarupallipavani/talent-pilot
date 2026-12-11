from _lib import P, ints, sorted_ints, size

SVC = ["Infosys", "TCS", "Wipro", "Accenture", "Cognizant", "Capgemini"]
PROD = ["Amazon", "Microsoft", "Google", "Flipkart", "Adobe"]

PROBLEMS = [
    # ================================================================== Linked List
    P(title="Length of a Linked List", topic="Linked List", sub="Traversal", diff="Basic", companies=SVC,
      fn="list_length", params=[("head", "ListNode")], ret="int",
      statement="Return the number of nodes in the singly linked list starting at `head`.",
      constraints=["0 <= number of nodes <= 10^4"],
      solution='''
def list_length(head):
    count = 0
    cur = head
    while cur:
        count += 1
        cur = cur.next
    return count
''', hint="Follow next pointers until you reach None.", approach="Walk the list with a cursor, counting nodes.", time="O(n)", space="O(1)",
      cases=[([1, 2, 3],), ([],), ([7],), ([5, 5, 5, 5],), ([-1, 0],)],
      gen=lambda r, big: (ints(r, size(r, big, (0, 12), 500), -9, 9),)),

    P(title="Reverse a Linked List", topic="Linked List", sub="Pointer reversal", diff="Easy", companies=SVC + PROD,
      fn="reverse_list", params=[("head", "ListNode")], ret="ListNode",
      statement="Reverse the singly linked list and return the new head.",
      constraints=["0 <= number of nodes <= 5000"],
      solution='''
def reverse_list(head):
    prev = None
    cur = head
    while cur:
        nxt = cur.next
        cur.next = prev
        prev = cur
        cur = nxt
    return prev
''', hint="Walk the list and point each node's next back at the previous node. Save the old next first!",
      approach="Three pointers — prev, cur, nxt. For each node: remember cur.next, redirect cur.next to prev, then advance prev and cur.", time="O(n)", space="O(1)",
      cases=[([1, 2, 3, 4, 5],), ([1, 2],), ([],), ([9],), ([3, 3, 1],)],
      gen=lambda r, big: (ints(r, size(r, big, (0, 12), 500), -9, 9),)),

    P(title="Middle of the Linked List", topic="Linked List", sub="Fast and slow pointers", diff="Easy", companies=SVC + PROD,
      fn="middle_node", params=[("head", "ListNode")], ret="ListNode",
      statement="Return the middle node of a non-empty list (the list from that node onward). With two middles, return the second one.",
      constraints=["1 <= number of nodes <= 100"],
      solution='''
def middle_node(head):
    slow = fast = head
    while fast and fast.next:
        slow = slow.next
        fast = fast.next.next
    return slow
''', hint="Move one pointer one step and another two steps at a time.",
      approach="When the fast pointer reaches the end, the slow pointer is at the middle.", time="O(n)", space="O(1)",
      cases=[([1, 2, 3, 4, 5],), ([1, 2, 3, 4, 5, 6],), ([1],), ([1, 2],), ([4, 4, 4],)],
      gen=lambda r, big: (ints(r, size(r, big, (1, 12), 100), -9, 9),)),

    P(title="Merge Two Sorted Lists", topic="Linked List", sub="Splicing", diff="Easy", companies=SVC + PROD,
      fn="merge_two_lists", params=[("l1", "ListNode"), ("l2", "ListNode")], ret="ListNode",
      statement="Merge two sorted linked lists into one sorted list by splicing their nodes, and return its head.",
      constraints=["0 <= nodes in each list <= 50"],
      solution='''
def merge_two_lists(l1, l2):
    dummy = ListNode(0)
    tail = dummy
    while l1 and l2:
        if l1.val <= l2.val:
            tail.next = l1
            l1 = l1.next
        else:
            tail.next = l2
            l2 = l2.next
        tail = tail.next
    tail.next = l1 or l2
    return dummy.next
''', hint="A dummy head node removes the special case for the first node.",
      approach="Keep a tail pointer on a dummy node; repeatedly attach the smaller front node, then attach whatever remains.", time="O(m + n)", space="O(1)",
      cases=[([1, 2, 4], [1, 3, 4]), ([], []), ([], [0]), ([5], [1, 2, 3]), ([-3, 0], [-3, 7])],
      gen=lambda r, big: (sorted_ints(r, r.randint(0, 50 if big else 6), -20, 20), sorted_ints(r, r.randint(0, 50 if big else 6), -20, 20))),

    P(title="Remove Nth Node From End", topic="Linked List", sub="Gap pointers", diff="Medium", companies=PROD,
      fn="remove_nth_from_end", params=[("head", "ListNode"), ("n", "int")], ret="ListNode",
      statement="Remove the n-th node from the end of the list (1 = last node) and return the head. `n` is always valid.",
      constraints=["1 <= n <= number of nodes <= 30"],
      solution='''
def remove_nth_from_end(head, n):
    dummy = ListNode(0, head)
    fast = slow = dummy
    for _ in range(n):
        fast = fast.next
    while fast.next:
        fast = fast.next
        slow = slow.next
    slow.next = slow.next.next
    return dummy.next
''', brute='''
def remove_nth_from_end(head, n):
    vals = []
    while head:
        vals.append(head.val)
        head = head.next
    del vals[len(vals) - n]
    dummy = cur = ListNode(0)
    for v in vals:
        cur.next = ListNode(v)
        cur = cur.next
    return dummy.next
''', hint="Keep two pointers exactly n nodes apart.",
      approach="Advance `fast` n steps from a dummy node, then move both until fast is on the last node; `slow` is just before the node to delete.", time="O(n)", space="O(1)",
      cases=[([1, 2, 3, 4, 5], 2), ([1], 1), ([1, 2], 1), ([1, 2], 2), ([7, 7, 7], 3)],
      gen=lambda r, big: (lambda xs: (xs, r.randint(1, len(xs))))(ints(r, r.randint(1, 30 if big else 8), 0, 9))),

    P(title="Add Two Numbers", topic="Linked List", sub="Carry propagation", diff="Medium", companies=PROD + SVC,
      fn="add_two_numbers", params=[("l1", "ListNode"), ("l2", "ListNode")], ret="ListNode",
      statement="Two non-negative integers are stored as linked lists of digits in **reverse** order (ones digit first). Return their sum as a list in the same format.",
      constraints=["1 <= nodes in each list <= 100", "no leading zeros except the number 0"],
      solution='''
def add_two_numbers(l1, l2):
    dummy = tail = ListNode(0)
    carry = 0
    while l1 or l2 or carry:
        total = carry
        if l1:
            total += l1.val
            l1 = l1.next
        if l2:
            total += l2.val
            l2 = l2.next
        carry, digit = divmod(total, 10)
        tail.next = ListNode(digit)
        tail = tail.next
    return dummy.next
''', brute='''
def add_two_numbers(l1, l2):
    def num(n):
        s, p = 0, 1
        while n:
            s += n.val * p
            p *= 10
            n = n.next
        return s
    total = num(l1) + num(l2)
    dummy = cur = ListNode(0)
    for d in reversed(str(total)):
        cur.next = ListNode(int(d))
        cur = cur.next
    return dummy.next
''', hint="Add digit by digit like on paper, carrying into the next node.",
      approach="Walk both lists together, summing digits plus carry; append total % 10 and carry total // 10. Continue while either list or the carry remains.", time="O(max(m, n))", space="O(max(m, n)) for the output",
      cases=[([2, 4, 3], [5, 6, 4]), ([0], [0]), ([9, 9, 9, 9, 9, 9, 9], [9, 9, 9, 9]), ([1], [9, 9]), ([5], [5])],
      gen=lambda r, big: tuple(([r.randint(0, 9) for _ in range(r.randint(0, 99 if big else 5))] + [r.randint(1, 9)]) for _ in range(2))),

    P(title="Reverse Nodes in k-Group", topic="Linked List", sub="Segment reversal", diff="Hard", companies=PROD,
      fn="reverse_k_group", params=[("head", "ListNode"), ("k", "int")], ret="ListNode",
      statement="Reverse the nodes of the list k at a time and return the new head. A final group with fewer than k nodes stays as it is.",
      constraints=["1 <= k <= number of nodes <= 5000"],
      solution='''
def reverse_k_group(head, k):
    dummy = ListNode(0, head)
    group_prev = dummy
    while True:
        kth = group_prev
        for _ in range(k):
            kth = kth.next
            if not kth:
                return dummy.next
        group_next = kth.next
        prev, cur = group_next, group_prev.next
        while cur is not group_next:
            nxt = cur.next
            cur.next = prev
            prev = cur
            cur = nxt
        first = group_prev.next
        group_prev.next = kth
        group_prev = first
''', brute='''
def reverse_k_group(head, k):
    vals = []
    while head:
        vals.append(head.val)
        head = head.next
    out = []
    for i in range(0, len(vals), k):
        chunk = vals[i:i + k]
        out += chunk[::-1] if len(chunk) == k else chunk
    dummy = cur = ListNode(0)
    for v in out:
        cur.next = ListNode(v)
        cur = cur.next
    return dummy.next
''', hint="Check that k nodes remain, reverse exactly those, then reconnect the reversed group to what comes before and after.",
      approach="With a pointer to the node before each group: find the k-th node (stop if missing), reverse the group so its first node points at the next group, then link the previous part to the new group head and move on.", time="O(n)", space="O(1)",
      cases=[([1, 2, 3, 4, 5], 2), ([1, 2, 3, 4, 5], 3), ([1], 1), ([1, 2], 2), ([1, 2, 3], 1)],
      gen=lambda r, big: (lambda xs: (xs, r.randint(1, len(xs))))(ints(r, r.randint(1, 300 if big else 10), 0, 9))),

    # ================================================================== Stack
    P(title="Valid Parentheses", topic="Stack", sub="Matching brackets", diff="Easy", companies=SVC + PROD + ["Zoho"],
      fn="is_valid", params=[("s", "str")], ret="bool",
      statement="`s` contains only the characters ()[]{}. Return True if every bracket is closed by the same type in the correct order.",
      constraints=["0 <= len(s) <= 10^4"],
      solution='''
def is_valid(s):
    pairs = {")": "(", "]": "[", "}": "{"}
    stack = []
    for ch in s:
        if ch in pairs:
            if not stack or stack[-1] != pairs[ch]:
                return False
            stack.pop()
        else:
            stack.append(ch)
    return not stack
''', brute='''
def is_valid(s):
    prev = None
    while prev != s:
        prev = s
        s = s.replace("()", "").replace("[]", "").replace("{}", "")
    return s == ""
''', hint="The most recent unmatched opening bracket must be the first one closed.",
      approach="Push opening brackets; on a closing bracket the stack top must be its partner. The string is valid if the stack ends empty.", time="O(n)", space="O(n)",
      cases=[("()[]{}",), ("(]",), ("",), ("([)]",), ("{[]}",), ("((",)],
      gen=lambda r, big: ("".join(r.choice("()[]{}") for _ in range(r.randint(0, 200 if big else 10))) if r.random() < 0.4 else (lambda n: "".join(r.choice(["()", "[]", "{}"]) for _ in range(n)))(r.randint(0, 100 if big else 5)),)),

    P(title="Evaluate Reverse Polish Notation", topic="Stack", sub="Expression evaluation", diff="Medium", companies=PROD,
      fn="eval_rpn", params=[("tokens", "List[str]")], ret="int",
      statement="Evaluate an arithmetic expression in Reverse Polish Notation. Operators are + - * /; division truncates toward zero. The expression is always valid.",
      constraints=["1 <= len(tokens) <= 10^4"],
      solution='''
def eval_rpn(tokens):
    stack = []
    for tok in tokens:
        if tok in ("+", "-", "*", "/"):
            b = stack.pop()
            a = stack.pop()
            if tok == "+":
                stack.append(a + b)
            elif tok == "-":
                stack.append(a - b)
            elif tok == "*":
                stack.append(a * b)
            else:
                stack.append(int(a / b))
        else:
            stack.append(int(tok))
    return stack[0]
''', hint="Numbers wait on a stack until an operator consumes the top two.",
      approach="Push numbers. For an operator, pop b then a (order matters for - and /), apply it, push the result. Use int(a / b) to truncate toward zero.", time="O(n)", space="O(n)",
      cases=[(["2", "1", "+", "3", "*"],), (["4", "13", "5", "/", "+"],), (["10", "6", "9", "3", "+", "-11", "*", "/", "*", "17", "+", "5", "+"],), (["7"],), (["-7", "2", "/"],)],
      gen=lambda r, big: ((lambda toks: toks)(_rpn(r, 30 if big else r.randint(1, 5))),)),

    P(title="Daily Temperatures", topic="Stack", sub="Monotonic stack", diff="Medium", companies=PROD,
      fn="daily_temperatures", params=[("temps", "List[int]")], ret="List[int]",
      statement="For each day, return how many days you must wait for a warmer temperature, or 0 if none comes.",
      constraints=["1 <= len(temps) <= 10^5", "30 <= temps[i] <= 100"],
      solution='''
def daily_temperatures(temps):
    answer = [0] * len(temps)
    stack = []  # indices with no warmer day yet, temperatures decreasing
    for i, t in enumerate(temps):
        while stack and temps[stack[-1]] < t:
            j = stack.pop()
            answer[j] = i - j
        stack.append(i)
    return answer
''', brute='''
def daily_temperatures(temps):
    out = []
    for i in range(len(temps)):
        out.append(next((j - i for j in range(i + 1, len(temps)) if temps[j] > temps[i]), 0))
    return out
''', hint="Keep a stack of days still waiting for a warmer one.",
      approach="Monotonic decreasing stack of indices: today's temperature resolves every colder day on top of the stack.", time="O(n)", space="O(n)",
      cases=[([73, 74, 75, 71, 69, 72, 76, 73],), ([30, 40, 50, 60],), ([30, 60, 90],), ([50],), ([70, 70, 70],)],
      gen=lambda r, big: (ints(r, size(r, big, (1, 12)), 30, 45),)),

    P(title="Largest Rectangle in Histogram", topic="Stack", sub="Monotonic stack", diff="Hard", companies=PROD + ["Goldman Sachs"],
      fn="largest_rectangle_area", params=[("heights", "List[int]")], ret="int",
      statement="Bars of width 1 have the given heights. Return the area of the largest rectangle that fits inside the histogram.",
      constraints=["1 <= len(heights) <= 10^5", "0 <= heights[i] <= 10^4"],
      solution='''
def largest_rectangle_area(heights):
    stack = []  # indices of bars with increasing heights
    best = 0
    for i in range(len(heights) + 1):
        h = heights[i] if i < len(heights) else 0
        while stack and heights[stack[-1]] >= h:
            height = heights[stack.pop()]
            left = stack[-1] + 1 if stack else 0
            best = max(best, height * (i - left))
        stack.append(i)
    return best
''', brute='''
def largest_rectangle_area(heights):
    best = 0
    for i in range(len(heights)):
        m = heights[i]
        for j in range(i, len(heights)):
            m = min(m, heights[j])
            best = max(best, m * (j - i + 1))
    return best
''', hint="When a shorter bar arrives, every taller bar on the stack has found its right boundary.",
      approach="Keep indices of increasing heights. When the current bar is lower, pop: the popped bar's rectangle extends from just after the new stack top to just before i. A sentinel 0 at the end flushes the stack.", time="O(n)", space="O(n)",
      cases=[([2, 1, 5, 6, 2, 3],), ([2, 4],), ([0],), ([3, 3, 3],), ([6, 2, 5, 4, 5, 1, 6],)],
      gen=lambda r, big: (ints(r, size(r, big, (1, 12), 600), 0, 9),)),

    # ================================================================== Queue
    P(title="Queue Using Two Stacks", topic="Queue", sub="Amortised design", diff="Easy", companies=SVC + PROD,
      fn="queue_ops", params=[("ops", "List[List]")], ret="List",
      statement="Implement a FIFO queue using only two stacks. Process `ops`: `[\"push\", x]` adds x, `[\"pop\"]` removes and returns the front, `[\"peek\"]` returns the front, `[\"empty\"]` returns whether the queue is empty. Return the outputs of every operation except push, in order. pop/peek are only called on a non-empty queue.",
      constraints=["1 <= len(ops) <= 100"],
      solution='''
def queue_ops(ops):
    inbox, outbox = [], []
    out = []

    def move():
        if not outbox:
            while inbox:
                outbox.append(inbox.pop())

    for op in ops:
        if op[0] == "push":
            inbox.append(op[1])
        elif op[0] == "pop":
            move()
            out.append(outbox.pop())
        elif op[0] == "peek":
            move()
            out.append(outbox[-1])
        else:
            out.append(not inbox and not outbox)
    return out
''', brute='''
def queue_ops(ops):
    q, out = [], []
    for op in ops:
        if op[0] == "push":
            q.append(op[1])
        elif op[0] == "pop":
            out.append(q.pop(0))
        elif op[0] == "peek":
            out.append(q[0])
        else:
            out.append(len(q) == 0)
    return out
''', hint="Pour the input stack into the output stack only when the output stack is empty.",
      approach="Push onto `inbox`. To pop/peek, if `outbox` is empty, move everything from inbox (reversing the order). Each element moves at most once, so operations are amortised O(1).", time="O(1) amortised per op", space="O(n)",
      cases=[([["push", 1], ["push", 2], ["peek"], ["pop"], ["empty"]],), ([["empty"]],), ([["push", 5], ["pop"], ["empty"]],), ([["push", 1], ["push", 2], ["pop"], ["push", 3], ["pop"], ["pop"]],), ([["push", -1], ["peek"], ["peek"]],)],
      gen=lambda r, big: (_queue_ops(r, 100 if big else r.randint(1, 10)),)),

    P(title="Rotting Oranges", topic="Queue", sub="Multi-source BFS", diff="Medium", companies=PROD,
      fn="oranges_rotting", params=[("grid", "List[List[int]]")], ret="int",
      statement="In the grid, 0 = empty, 1 = fresh orange, 2 = rotten orange. Each minute, fresh oranges next to (up/down/left/right) a rotten one rot. Return the minutes until no fresh orange remains, or -1 if that's impossible.",
      constraints=["1 <= rows, cols <= 10"],
      solution='''
from collections import deque

def oranges_rotting(grid):
    rows, cols = len(grid), len(grid[0])
    q = deque()
    fresh = 0
    for r in range(rows):
        for c in range(cols):
            if grid[r][c] == 2:
                q.append((r, c))
            elif grid[r][c] == 1:
                fresh += 1
    minutes = 0
    while q and fresh:
        for _ in range(len(q)):
            r, c = q.popleft()
            for dr, dc in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                nr, nc = r + dr, c + dc
                if 0 <= nr < rows and 0 <= nc < cols and grid[nr][nc] == 1:
                    grid[nr][nc] = 2
                    fresh -= 1
                    q.append((nr, nc))
        minutes += 1
    return minutes if fresh == 0 else -1
''', brute='''
def oranges_rotting(grid):
    g = [row[:] for row in grid]
    t = 0
    while True:
        rot = [(r, c) for r in range(len(g)) for c in range(len(g[0])) if g[r][c] == 1 and any(
            0 <= r + dr < len(g) and 0 <= c + dc < len(g[0]) and g[r + dr][c + dc] == 2 for dr, dc in ((1, 0), (-1, 0), (0, 1), (0, -1)))]
        if not rot:
            return t if not any(1 in row for row in g) else -1
        for r, c in rot:
            g[r][c] = 2
        t += 1
''', hint="Start a BFS from every rotten orange at once; each BFS layer is one minute.",
      approach="Queue all rotten oranges, count fresh ones, then BFS level by level, rotting fresh neighbours and decrementing the count. If fresh remain at the end, return -1.", time="O(rows × cols)", space="O(rows × cols)",
      cases=[([[2, 1, 1], [1, 1, 0], [0, 1, 1]],), ([[2, 1, 1], [0, 1, 1], [1, 0, 1]],), ([[0, 2]],), ([[1]],), ([[0]],)],
      gen=lambda r, big: (lambda rows, cols: ([[r.choice([0, 1, 1, 1, 2]) for _ in range(cols)] for _ in range(rows)],))(*((10, 10) if big else (r.randint(1, 5), r.randint(1, 5))))),
]


def _rpn(r, n_ops):
    """Random valid RPN with non-zero divisors (checked by evaluating)."""
    while True:
        stack, toks = [], []
        for _ in range(n_ops + 1):
            v = r.randint(-9, 9)
            toks.append(str(v))
            stack.append(v)
            while len(stack) >= 2 and (r.random() < 0.6 or len(toks) > 2 * n_ops):
                b, a = stack.pop(), stack.pop()
                op = r.choice("+-*/")
                if op == "/" and b == 0:
                    op = "+"
                toks.append(op)
                stack.append(a + b if op == "+" else a - b if op == "-" else a * b if op == "*" else int(a / b))
        while len(stack) >= 2:
            b, a = stack.pop(), stack.pop()
            toks.append("*")
            stack.append(a * b)
        return toks


def _queue_ops(r, n):
    ops, size_ = [], 0
    for _ in range(n):
        choice = r.random()
        if size_ == 0 or choice < 0.45:
            ops.append(["push", r.randint(-9, 9)])
            size_ += 1
        elif choice < 0.75:
            ops.append(["pop"])
            size_ -= 1
        elif choice < 0.9:
            ops.append(["peek"])
        else:
            ops.append(["empty"])
    return ops
