from _fam import Fam, arr, code, text

T = "Recursion"
SVC = ["Infosys", "TCS", "Wipro", "Accenture", "Cognizant"]
PROD = ["Amazon", "Microsoft", "Google", "Flipkart", "Adobe"]


def R(title, fn, st, body, brute, sub, ret="int", params=None, **kw):
    params = params or [("n", "int")]
    sig = ", ".join(p for p, _ in params)
    bb = brute if brute.startswith("def ") else f"def {fn}({sig}):\n    return {brute}\n"
    return dict(title=title, fn=fn, statement=st, solution=code(f"def {fn}({sig}):", body), brute=bb, sub=sub, ret=ret, params=params, **kw)


NUMS = [("nums", "List[int]")]
STR = [("s", "str")]

BASIC = [
    R("Recursive Sum of an Array", "recursive_sum", "Return the sum of `nums` using recursion (no loops).", "if not nums:\n    return 0\nreturn nums[0] + recursive_sum(nums[1:])", "sum(nums)", "Base case + recursive case", params=NUMS, kind="arr"),
    R("Recursive Maximum", "recursive_max", "Return the largest element of the non-empty array using recursion.", "if len(nums) == 1:\n    return nums[0]\nrest = recursive_max(nums[1:])\nreturn nums[0] if nums[0] > rest else rest", "max(nums)", "Base case + recursive case", params=NUMS, kind="arr1"),
    R("Count Digits Recursively", "count_digits_rec", "Return how many decimal digits the non-negative integer n has (0 has one digit).", "if n < 10:\n    return 1\nreturn 1 + count_digits_rec(n // 10)", "len(str(n))", "Peeling digits", kind="n"),
    R("Recursive Power", "recursive_power", "Return x**n for an integer x and n ≥ 0, recursively (n − 1 at a time).", "if n == 0:\n    return 1\nreturn x * recursive_power(x, n - 1)", "x ** n", "Base case + recursive case", params=[("x", "int"), ("n", "int")], kind="pow"),
    R("Count Up From 1 to n", "count_up", "Return the list [1, 2, …, n] built recursively (an empty list for n = 0).", "if n == 0:\n    return []\nreturn count_up(n - 1) + [n]", "list(range(1, n + 1))", "Base case + recursive case", "List[int]", kind="small"),
    R("Count Down From n to 1", "count_down", "Return the list [n, n − 1, …, 1] built recursively.", "if n == 0:\n    return []\nreturn [n] + count_down(n - 1)", "list(range(n, 0, -1))", "Base case + recursive case", "List[int]", kind="small"),
    R("Sum of 1 to n Recursively", "sum_to_n", "Return 1 + 2 + … + n recursively (0 for n = 0).", "if n == 0:\n    return 0\nreturn n + sum_to_n(n - 1)", "n * (n + 1) // 2", "Base case + recursive case", kind="small"),
    R("Product of Digits Recursively", "product_of_digits", "Return the product of the decimal digits of n ≥ 0.", "if n < 10:\n    return n\nreturn (n % 10) * product_of_digits(n // 10)", "__import__('math').prod(int(d) for d in str(n))", "Peeling digits", kind="n"),
    R("Is Palindrome Recursively", "is_palindrome_rec", "Return True if `s` is a palindrome, checking the ends and recursing on the middle.", "if len(s) <= 1:\n    return True\nreturn s[0] == s[-1] and is_palindrome_rec(s[1:-1])", "s == s[::-1]", "String recursion", "bool", STR, kind="str"),
    R("String Length Recursively", "length_rec", "Return the length of `s` recursively, without len().", "if s == '':\n    return 0\nreturn 1 + length_rec(s[1:])", "len(s)", "String recursion", "int", STR, kind="str"),
    R("Count 'a' Recursively", "count_a_rec", "Return how many times the letter 'a' appears in `s`, recursively.", "if not s:\n    return 0\nreturn (s[0] == 'a') + count_a_rec(s[1:])", "s.count('a')", "String recursion", "int", STR, kind="str"),
    R("Recursive GCD", "gcd_rec", "Return gcd(a, b) for non-negative integers using Euclid's algorithm recursively.", "if b == 0:\n    return a\nreturn gcd_rec(b, a % b)", "__import__('math').gcd(a, b)", "Base case + recursive case", params=[("a", "int"), ("b", "int")], kind="ab"),
    R("Binary Representation Recursively", "to_binary_rec", "Return the binary representation of n ≥ 0 as a string, recursively.", "if n < 2:\n    return str(n)\nreturn to_binary_rec(n // 2) + str(n % 2)", "bin(n)[2:]", "Peeling digits", "str", kind="n"),
    R("Reverse Digits Recursively", "reverse_digits_rec", "Return the number formed by reversing the decimal digits of n ≥ 0 (e.g. 1200 → 21).", "def go(m, acc):\n    if m == 0:\n        return acc\n    return go(m // 10, acc * 10 + m % 10)\nreturn go(n, 0)", "int(str(n)[::-1])", "Peeling digits", kind="n"),
    R("Sum of Even Digits", "sum_even_digits", "Return the sum of the even decimal digits of n ≥ 0, recursively.", "if n == 0:\n    return 0\nd = n % 10\nreturn (d if d % 2 == 0 else 0) + sum_even_digits(n // 10)", "sum(int(d) for d in str(n) if int(d) % 2 == 0)", "Peeling digits", kind="n"),
    R("Array Is Sorted Recursively", "is_sorted_rec", "Return True if `nums` is non-decreasing, checking recursively.", "if len(nums) < 2:\n    return True\nreturn nums[0] <= nums[1] and is_sorted_rec(nums[1:])", "nums == sorted(nums)", "Base case + recursive case", "bool", NUMS, kind="arr"),
    R("Recursive Minimum Index", "min_index_rec", "Return the index of the first occurrence of the minimum of the non-empty array, recursively.", "def go(i):\n    if i == len(nums) - 1:\n        return i\n    j = go(i + 1)\n    return i if nums[i] <= nums[j] else j\nreturn go(0)", "nums.index(min(nums))", "Base case + recursive case", "int", NUMS, kind="arr1"),
]


def digit_sum_base(b):
    return R(f"Digit Sum in Base {b}", f"digit_sum_base_{b}", f"Return the sum of the digits of n ≥ 0 written in base {b}, peeling one digit per recursive call.", f"if n < {b}:\n    return n\nreturn n % {b} + digit_sum_base_{b}(n // {b})",
             f"def digit_sum_base_{b}(n):\n    s = 0\n    while n:\n        s += n % {b}\n        n //= {b}\n    return s\n", "Peeling digits", kind="n")


def climb_k(k):
    return R(f"Ways to Climb n Stairs With Steps 1 to {k}", f"climb_steps_upto_{k}", f"You can climb 1 to {k} steps at a time. Return the number of ways to reach step n (n ≥ 0), using recursion with memoisation.",
             f"from functools import lru_cache\n@lru_cache(None)\ndef ways(m):\n    if m == 0:\n        return 1\n    return sum(ways(m - s) for s in range(1, {k} + 1) if s <= m)\nreturn ways(n)",
             f"def climb_steps_upto_{k}(n):\n    w = [1] + [0] * n\n    for i in range(1, n + 1):\n        w[i] = sum(w[i - s] for s in range(1, {k} + 1) if s <= i)\n    return w[n]\n", "Memoisation", kind="mid")


def kbonacci(k):
    return R(f"n-th Term of the {k}-bonacci Sequence", f"kbonacci_{k}", f"The first {k} terms are 0, …, 0, 1 ({k - 1} zeros then a 1); each later term is the sum of the previous {k}. Return term n (0-based), recursively with memoisation.",
             f"from functools import lru_cache\n@lru_cache(None)\ndef t(i):\n    if i < {k} - 1:\n        return 0\n    if i == {k} - 1:\n        return 1\n    return sum(t(i - j) for j in range(1, {k} + 1))\nreturn t(n)",
             f"def kbonacci_{k}(n):\n    seq = [0] * ({k} - 1) + [1]\n    while len(seq) <= n:\n        seq.append(sum(seq[-{k}:]))\n    return seq[n]\n", "Memoisation", kind="mid")


def first_index(k):
    return R(f"Recursive First Index of {k}", f"first_index_rec_{k}", f"Return the first index of {k} in `nums` using recursion, or -1.", f"def go(i):\n    if i == len(nums):\n        return -1\n    if nums[i] == {k}:\n        return i\n    return go(i + 1)\nreturn go(0)", f"nums.index({k}) if {k} in nums else -1", "Base case + recursive case", "int", NUMS, kind="arr09")


def last_index(k):
    return R(f"Recursive Last Index of {k}", f"last_index_rec_{k}", f"Return the last index of {k} in `nums` using recursion, or -1.", f"def go(i):\n    if i < 0:\n        return -1\n    if nums[i] == {k}:\n        return i\n    return go(i - 1)\nreturn go(len(nums) - 1)", f"max([i for i, x in enumerate(nums) if x == {k}] or [-1])", "Base case + recursive case", "int", NUMS, kind="arr09")


EASY = [digit_sum_base(b) for b in range(2, 12)] + [climb_k(k) for k in range(2, 7)] + [kbonacci(k) for k in range(3, 7)] + [first_index(k) for k in range(1, 5)] + [last_index(k) for k in range(1, 5)] + [
    R("Fast Power by Squaring", "fast_power", "Return x**n for integer x and 0 ≤ n ≤ 60 in O(log n) recursive calls (square the half power).", "if n == 0:\n    return 1\nhalf = fast_power(x, n // 2)\nreturn half * half * (x if n % 2 else 1)", "x ** n", "Divide into subproblems", params=[("x", "int"), ("n", "int")], kind="powsmall"),
    R("Reverse a String Recursively", "reverse_rec", "Return `s` reversed, using recursion.", "if len(s) <= 1:\n    return s\nreturn reverse_rec(s[1:]) + s[0]", "s[::-1]", "String recursion", "str", STR, kind="str"),
    R("Remove Every 'x' Recursively", "remove_x_rec", "Return `s` with every 'x' removed, recursively.", "if not s:\n    return ''\nreturn ('' if s[0] == 'x' else s[0]) + remove_x_rec(s[1:])", "s.replace('x', '')", "String recursion", "str", STR, kind="strx"),
    R("Replace 'pi' With '3.14'", "replace_pi", "Replace every occurrence of 'pi' in `s` with '3.14', recursively, scanning left to right.", "if len(s) < 2:\n    return s\nif s[:2] == 'pi':\n    return '3.14' + replace_pi(s[2:])\nreturn s[0] + replace_pi(s[1:])", "s.replace('pi', '3.14')", "String recursion", "str", STR, kind="strpi"),
    R("Move Every 'x' to the End", "move_x_end", "Move every 'x' in `s` to the end, keeping the other characters' order, recursively.", "if not s:\n    return ''\nrest = move_x_end(s[1:])\nreturn rest + 'x' if s[0] == 'x' else s[0] + rest", "s.replace('x', '') + 'x' * s.count('x')", "String recursion", "str", STR, kind="strx"),
    R("Insert '*' Between Identical Neighbours", "pair_star", "Insert '*' between every two adjacent identical characters, recursively (e.g. 'hello' → 'hel*lo').", "if len(s) < 2:\n    return s\nreturn s[0] + ('*' if s[0] == s[1] else '') + pair_star(s[1:])", "''.join(c + ('*' if i + 1 < len(s) and s[i + 1] == c else '') for i, c in enumerate(s))", "String recursion", "str", STR, kind="str"),
]


def partitions_at_most(k):
    return R(f"Partitions of n Into Parts At Most {k}", f"partitions_parts_upto_{k}", f"Return how many ways n ≥ 0 can be written as a sum of positive integers each at most {k}, ignoring order. Recursion with memo on (n, largest part).",
             f"from functools import lru_cache\n@lru_cache(None)\ndef p(m, largest):\n    if m == 0:\n        return 1\n    if largest == 0:\n        return 0\n    return p(m, largest - 1) + (p(m - largest, largest) if largest <= m else 0)\nreturn p(n, {k})",
             f"def partitions_parts_upto_{k}(n):\n    ways = [1] + [0] * n\n    for part in range(1, {k} + 1):\n        for v in range(part, n + 1):\n            ways[v] += ways[v - part]\n    return ways[n]\n", "Memoisation", kind="mid")


def ackermann(m):
    return R(f"Ackermann Function A({m}, n)", f"ackermann_{m}", f"Return A({m}, n), where A(0, n) = n + 1, A(m, 0) = A(m − 1, 1), A(m, n) = A(m − 1, A(m, n − 1)). Inputs are small enough to compute with memoised recursion.",
             f"import sys\nfrom functools import lru_cache\nsys.setrecursionlimit(10000)\n@lru_cache(None)\ndef A(m, k):\n    if m == 0:\n        return k + 1\n    if k == 0:\n        return A(m - 1, 1)\n    return A(m - 1, A(m, k - 1))\nreturn A({m}, n)",
             f"def ackermann_{m}(n):\n    return [n + 1, n + 2, 2 * n + 3, 2 ** (n + 3) - 3][{m}]\n", "Divide into subproblems", kind=f"ack{m}")


def no_adjacent(k):
    return R(f"Strings Over {k} Letters With No Equal Neighbours", f"no_equal_neighbours_{k}", f"Return how many strings of length n ≥ 1 over an alphabet of {k} letters have no two equal adjacent letters, by recursion on the length.",
             f"def count(length):\n    if length == 1:\n        return {k}\n    return count(length - 1) * ({k} - 1)\nreturn count(n)",
             f"def no_equal_neighbours_{k}(n):\n    from itertools import product\n    return sum(1 for s in product(range({k}), repeat=n) if all(a != b for a, b in zip(s, s[1:])))\n", "Base case + recursive case", kind="tiny1")


def recurrence(c):
    return R(f"Recurrence a(n) = a(n − 1) + {c}·a(n − 2)", f"recurrence_c{c}", f"With a(0) = 0 and a(1) = 1, return a(n) where a(n) = a(n − 1) + {c}·a(n − 2). Use memoised recursion.",
             f"from functools import lru_cache\n@lru_cache(None)\ndef a(i):\n    if i < 2:\n        return i\n    return a(i - 1) + {c} * a(i - 2)\nreturn a(n)",
             f"def recurrence_c{c}(n):\n    x, y = 0, 1\n    for _ in range(n):\n        x, y = y, y + {c} * x\n    return x\n", "Memoisation", kind="mid30")


def score_ways(steps):
    st = ", ".join(map(str, steps))
    return R(f"Ordered Ways to Score n With Moves {{{st}}}", f"score_ways_{'_'.join(map(str, steps))}", f"Each move scores one of {st} points. Return the number of ordered move sequences that total exactly n, using memoised recursion.",
             f"from functools import lru_cache\n@lru_cache(None)\ndef ways(m):\n    if m == 0:\n        return 1\n    return sum(ways(m - s) for s in ({st},) if s <= m)\nreturn ways(n)",
             f"def score_ways_{'_'.join(map(str, steps))}(n):\n    w = [1] + [0] * n\n    for i in range(1, n + 1):\n        w[i] = sum(w[i - s] for s in ({st},) if s <= i)\n    return w[n]\n", "Memoisation", kind="mid")


MED = [partitions_at_most(k) for k in range(2, 9)] + [ackermann(m) for m in range(0, 4)] + [no_adjacent(k) for k in range(2, 7)] + [recurrence(c) for c in range(1, 7)] + [score_ways(s) for s in [(1, 2, 3), (2, 3, 5), (3, 5, 10), (1, 4, 7)]] + [
    R("Count Grid Paths With Memoisation", "grid_paths", "Return the number of paths from the top-left to the bottom-right of an r×c grid moving only right or down, using memoised recursion.", "from functools import lru_cache\n@lru_cache(None)\ndef go(i, j):\n    if i == r - 1 or j == c - 1:\n        return 1\n    return go(i + 1, j) + go(i, j + 1)\nreturn go(0, 0)", "__import__('math').comb(r + c - 2, r - 1)", "Memoisation", params=[("r", "int"), ("c", "int")], kind="rc"),
    R("Grid Paths With Diagonal Moves", "delannoy_paths", "Moving right, down or diagonally down-right, count the paths from the top-left to the bottom-right of an r×c grid (memoised recursion).", "from functools import lru_cache\n@lru_cache(None)\ndef go(i, j):\n    if i == r - 1 and j == c - 1:\n        return 1\n    total = 0\n    if i + 1 < r:\n        total += go(i + 1, j)\n    if j + 1 < c:\n        total += go(i, j + 1)\n    if i + 1 < r and j + 1 < c:\n        total += go(i + 1, j + 1)\n    return total\nreturn go(0, 0)",
      "def delannoy_paths(r, c):\n    d = [[0] * c for _ in range(r)]\n    for i in range(r):\n        for j in range(c):\n            d[i][j] = 1 if i == 0 or j == 0 else d[i - 1][j] + d[i][j - 1] + d[i - 1][j - 1]\n    return d[r - 1][c - 1]\n", "Memoisation", params=[("r", "int"), ("c", "int")], kind="rc"),
    R("K-th Symbol in Grammar", "kth_grammar", "Row 1 is '0'; each row replaces 0 → '01' and 1 → '10'. Return the k-th symbol (1-based) of row n, recursively without building rows.", "if n == 1:\n    return 0\nparent = kth_grammar(n - 1, (k + 1) // 2)\nreturn parent if k % 2 else 1 - parent", "def kth_grammar(n, k):\n    row = '0'\n    for _ in range(n - 1):\n        row = ''.join('01' if ch == '0' else '10' for ch in row)\n    return int(row[k - 1])\n", "Divide into subproblems", params=[("n", "int"), ("k", "int")], kind="grammar"),
    R("Tile a 2×n Board With Dominoes", "domino_tilings", "Return the number of ways to tile a 2×n board with 1×2 dominoes (n ≥ 0), recursively with memoisation.", "from functools import lru_cache\n@lru_cache(None)\ndef t(m):\n    if m <= 1:\n        return 1\n    return t(m - 1) + t(m - 2)\nreturn t(n)", "def domino_tilings(n):\n    a, b = 1, 1\n    for _ in range(n):\n        a, b = b, a + b\n    return a\n", "Memoisation", kind="mid"),
    R("Sum of All Subset Sums", "sum_of_subset_sums", "Return the total of sum(S) over every subset S of `nums` (including the empty one), recursively: each element is either in or out.", "def go(i):\n    # returns (number of subsets, total of their sums) for nums[i:]\n    if i == len(nums):\n        return 1, 0\n    count, total = go(i + 1)\n    return 2 * count, 2 * total + nums[i] * count\nreturn go(0)[1]", "sum(sum(nums[i] for i in range(len(nums)) if m >> i & 1) for m in range(1 << len(nums)))", "Divide into subproblems", params=NUMS, kind="arr_small"),
    R("Gray Code Sequence", "gray_code", "Return the n-bit Gray code sequence starting at 0 (each value differs from the previous one in one bit), built recursively by reflecting the (n − 1)-bit sequence.", "if n == 0:\n    return [0]\nprev = gray_code(n - 1)\nreturn prev + [x | (1 << (n - 1)) for x in reversed(prev)]", "[i ^ (i >> 1) for i in range(1 << n)]", "Divide into subproblems", "List[int]", kind="bits"),
    R("Collatz Steps Recursively", "collatz_steps", "Return how many steps the Collatz process takes to reach 1 from n ≥ 1 (n → n/2 if even, 3n + 1 if odd).", "if n == 1:\n    return 0\nreturn 1 + collatz_steps(n // 2 if n % 2 == 0 else 3 * n + 1)", "def collatz_steps(n):\n    s = 0\n    while n != 1:\n        n = n // 2 if n % 2 == 0 else 3 * n + 1\n        s += 1\n    return s\n", "Base case + recursive case", kind="n1"),
    R("Flatten a Nested List", "flatten", "`items` is a list whose elements are integers or nested lists. Return all integers in order, flattened, recursively.", "out = []\nfor x in items:\n    if isinstance(x, list):\n        out += flatten(x)\n    else:\n        out.append(x)\nreturn out", "def flatten(items):\n    s = str(items).replace('[', ' ').replace(']', ' ').replace(',', ' ')\n    return [int(t) for t in s.split()]\n", "Divide into subproblems", "List[int]", [("items", "List")], kind="nested"),
    R("Depth of a Nested List", "nesting_depth", "Return the maximum nesting depth of `items` (a flat list has depth 1; [] has depth 1).", "best = 1\nfor x in items:\n    if isinstance(x, list):\n        best = max(best, 1 + nesting_depth(x))\nreturn best", "def nesting_depth(items):\n    d = best = 0\n    for ch in str(items):\n        if ch == '[':\n            d += 1\n            best = max(best, d)\n        elif ch == ']':\n            d -= 1\n    return best\n", "Divide into subproblems", "int", [("items", "List")], kind="nested"),
    R("Depth-Weighted Sum of a Nested List", "depth_sum", "Return the sum of each integer multiplied by its depth (top level = 1).", "def go(lst, depth):\n    return sum(go(x, depth + 1) if isinstance(x, list) else x * depth for x in lst)\nreturn go(items, 1)", "def depth_sum(items):\n    import re\n    total, d = 0, 0\n    for tok in re.findall(r'\\[|\\]|-?\\d+', str(items)):\n        if tok == '[':\n            d += 1\n        elif tok == ']':\n            d -= 1\n        else:\n            total += int(tok) * d\n    return total\n", "Divide into subproblems", "int", [("items", "List")], kind="nested"),
    R("Catalan Number: Count Binary Trees", "num_trees", "Return how many structurally unique binary trees have n nodes (n ≥ 0), via memoised recursion over the root's left-subtree size.", "from functools import lru_cache\n@lru_cache(None)\ndef c(m):\n    if m <= 1:\n        return 1\n    return sum(c(i) * c(m - 1 - i) for i in range(m))\nreturn c(n)", "__import__('math').comb(2 * n, n) // (n + 1)", "Memoisation", kind="mid"),
    R("Integer Break", "integer_break", "Split n ≥ 2 into at least two positive integers and maximise their product. Return the maximum product (memoised recursion).", "from functools import lru_cache\n@lru_cache(None)\ndef best(m):\n    return max(max(k, best(k)) * (m - k) for k in range(1, m)) if m > 1 else 1\nreturn best(n)", "def integer_break(n):\n    from itertools import combinations_with_replacement\n    import math\n    best = 0\n    def rec(rem, mn, prod, parts):\n        nonlocal best\n        if rem == 0:\n            if parts >= 2:\n                best = max(best, prod)\n            return\n        for p in range(mn, rem + 1):\n            rec(rem - p, p, prod * p, parts + 1)\n    rec(n, 1, 1, 0)\n    return best\n", "Memoisation", kind="brk"),
    R("Partitions Into Distinct Parts", "distinct_partitions", "Return how many ways n ≥ 0 can be written as a sum of distinct positive integers (order ignored).", "from functools import lru_cache\n@lru_cache(None)\ndef p(m, largest):\n    if m == 0:\n        return 1\n    if largest == 0:\n        return 0\n    return p(m, largest - 1) + (p(m - largest, largest - 1) if largest <= m else 0)\nreturn p(n, n)", "def distinct_partitions(n):\n    ways = [1] + [0] * n\n    for part in range(1, n + 1):\n        for v in range(n, part - 1, -1):\n            ways[v] += ways[v - part]\n    return ways[n]\n", "Memoisation", kind="mid"),
    R("Russian Peasant Multiplication", "multiply_rec", "Multiply non-negative integers a and b using only halving, doubling and addition, recursively.", "if b == 0:\n    return 0\nhalf = multiply_rec(a, b // 2)\nreturn half + half + (a if b % 2 else 0)", "a * b", "Divide into subproblems", params=[("a", "int"), ("b", "int")], kind="ab"),
]


def digit_sum_count(s):
    return R(f"Count Numbers Up to N With Digit Sum {s}", f"count_digit_sum_{s}", f"Return how many integers x in [1, N] have a digit sum of exactly {s}. Recurse over digits with a 'tight' flag and memoisation (digit DP).",
             f"from functools import lru_cache\ndigits = list(map(int, str(N)))\n@lru_cache(None)\ndef go(i, total, tight):\n    if total > {s}:\n        return 0\n    if i == len(digits):\n        return int(total == {s})\n    top = digits[i] if tight else 9\n    return sum(go(i + 1, total + d, tight and d == top) for d in range(top + 1))\nreturn go(0, 0, True)",
             f"sum(1 for x in range(1, N + 1) if sum(map(int, str(x))) == {s})", "Peeling digits", params=[("N", "int")], kind="bigN")


def without_digit(d):
    return R(f"Count Numbers Up to N Without the Digit {d}", f"count_without_digit_{d}", f"Return how many integers in [1, N] contain no digit {d}, using digit-by-digit recursion with memoisation.",
             f"from functools import lru_cache\ndigits = list(map(int, str(N)))\n@lru_cache(None)\ndef go(i, tight, started):\n    if i == len(digits):\n        return int(started)\n    top = digits[i] if tight else 9\n    total = 0\n    for x in range(top + 1):\n        if x == {d} and (started or x != 0):\n            continue\n        total += go(i + 1, tight and x == top, started or x != 0)\n    return total\nreturn go(0, True, False)",
             f"sum(1 for x in range(1, N + 1) if '{d}' not in str(x))", "Peeling digits", params=[("N", "int")], kind="bigN")


def paren_depth(dmax):
    return R(f"Balanced Parentheses Strings With Depth At Most {dmax}", f"paren_strings_depth_{dmax}", f"Return how many balanced strings of n pairs of parentheses never nest deeper than {dmax}. Recurse on (remaining opens, remaining closes, depth) with memoisation.",
             f"from functools import lru_cache\n@lru_cache(None)\ndef go(opens, closes, depth):\n    if opens == 0 and closes == 0:\n        return 1\n    total = 0\n    if opens and depth < {dmax}:\n        total += go(opens - 1, closes, depth + 1)\n    if closes > opens:\n        total += go(opens, closes - 1, depth - 1)\n    return total\nreturn go(n, n, 0)",
             f"def paren_strings_depth_{dmax}(n):\n    from itertools import product\n    count = 0\n    for s in product('()', repeat=2 * n):\n        d, ok = 0, True\n        for ch in s:\n            d += 1 if ch == '(' else -1\n            if d < 0 or d > {dmax}:\n                ok = False\n                break\n        count += ok and d == 0\n    return count\n", "String recursion", kind="pairs")


HARD = [digit_sum_count(s) for s in range(1, 10)] + [without_digit(d) for d in range(1, 10)] + [paren_depth(d) for d in range(1, 7)] + [
    R("Strobogrammatic Numbers of Length n", "find_strobogrammatic", "A strobogrammatic number looks the same rotated 180° (digits 0, 1, 6, 8, 9). Return all of length n (no leading zero unless n = 1), sorted, built recursively from the outside in.", "pairs = [('0', '0'), ('1', '1'), ('6', '9'), ('8', '8'), ('9', '6')]\ndef build(m):\n    if m == 0:\n        return ['']\n    if m == 1:\n        return ['0', '1', '8']\n    return [a + mid + b for mid in build(m - 2) for a, b in pairs]\nreturn sorted(x for x in build(n) if n == 1 or x[0] != '0')", "sorted(str(x) for x in range(10 ** (n - 1) if n > 1 else 0, 10 ** n) if str(x).translate(str.maketrans('01689', '01986'))[::-1] == str(x) and all(c in '01689' for c in str(x)))", "String recursion", "List[str]", kind="strobo"),
    R("Different Ways to Add Parentheses", "diff_ways_to_compute", "`s` is an expression of non-negative integers with + - *. Return all possible results of adding parentheses in every way, sorted (with duplicates).", "from functools import lru_cache\n@lru_cache(None)\ndef go(expr):\n    if expr.isdigit():\n        return [int(expr)]\n    out = []\n    for i, ch in enumerate(expr):\n        if ch in '+-*':\n            for a in go(expr[:i]):\n                for b in go(expr[i + 1:]):\n                    out.append(a + b if ch == '+' else a - b if ch == '-' else a * b)\n    return out\nreturn sorted(go(s))",
      "def diff_ways_to_compute(s):\n    import re\n    toks = re.findall(r'\\d+|[-+*]', s)\n    nums, ops = [int(t) for t in toks[::2]], toks[1::2]\n    from functools import lru_cache\n    @lru_cache(None)\n    def go(i, j):\n        if i == j:\n            return (nums[i],)\n        out = []\n        for k in range(i, j):\n            for a in go(i, k):\n                for b in go(k + 1, j):\n                    o = ops[k]\n                    out.append(a + b if o == '+' else a - b if o == '-' else a * b)\n        return tuple(out)\n    return sorted(go(0, len(nums) - 1))\n", "Divide into subproblems", "List[int]", STR, kind="expr"),
    R("Elimination Game", "last_remaining", "From 1..n, remove every other number left to right starting with the first, then right to left, alternating, until one number remains. Return it (recursive formula).", "if n == 1:\n    return 1\nreturn 2 * (n // 2 + 1 - last_remaining(n // 2))", "def last_remaining(n):\n    a, left = list(range(1, n + 1)), True\n    while len(a) > 1:\n        a = a[1::2] if left else a[::-1][1::2][::-1]\n        left = not left\n    return a[0]\n", "Divide into subproblems", kind="n1"),
]


def egg_drop(k):
    return R(f"Egg Drop With {k} Egg{'s' if k > 1 else ''}", f"egg_drop_{k}", f"With {k} egg{'s' if k > 1 else ''} and a building of n floors, return the minimum number of drops that guarantees finding the highest safe floor. Use recursion: with m drops and e eggs you can cover f(m, e) = f(m − 1, e − 1) + f(m − 1, e) + 1 floors.",
             f"from functools import lru_cache\n@lru_cache(None)\ndef covered(m, e):\n    if m == 0 or e == 0:\n        return 0\n    return covered(m - 1, e - 1) + covered(m - 1, e) + 1\nm = 0\nwhile covered(m, {k}) < n:\n    m += 1\nreturn m",
             f"def egg_drop_{k}(n):\n    from functools import lru_cache\n    @lru_cache(None)\n    def drops(e, f):\n        if f == 0 or e == 1:\n            return f\n        return 1 + min(max(drops(e - 1, x - 1), drops(e, f - x)) for x in range(1, f + 1))\n    return drops({k}, n)\n", "Memoisation", kind="eggs")


def count_digit(d):
    return R(f"Count Occurrences of Digit {d} From 1 to N", f"count_digit_{d}_upto_N", f"Return how many times the digit {d} is written when listing all integers from 1 to N, using recursion on the leading digit.",
             f"from functools import lru_cache\ndigits = list(map(int, str(N)))\n@lru_cache(None)\ndef go(i, tight, count):\n    if i == len(digits):\n        return count\n    top = digits[i] if tight else 9\n    return sum(go(i + 1, tight and x == top, count + (x == {d})) for x in range(top + 1))\nreturn go(0, True, 0)",
             f"sum(str(x).count('{d}') for x in range(1, N + 1))", "Peeling digits", params=[("N", "int")], kind="bigN")


def only_digits(ds):
    allowed = "".join(map(str, ds))
    return R(f"Count Numbers Up to N Using Only Digits {{{', '.join(allowed)}}}", f"count_only_digits_{allowed}", f"Return how many integers in [1, N] use only the digits {', '.join(allowed)}, recursing over digit positions with a tight flag.",
             f"from functools import lru_cache\nallowed = {sorted(ds)}\ndigits = list(map(int, str(N)))\n@lru_cache(None)\ndef go(i, tight, started):\n    if i == len(digits):\n        return int(started)\n    top = digits[i] if tight else 9\n    total = 0\n    if not started:\n        total += go(i + 1, tight and 0 == top, False) if 0 <= top else 0\n    for x in allowed:\n        if x > top or (x == 0 and not started):\n            continue\n        total += go(i + 1, tight and x == top, True)\n    return total\nreturn go(0, True, False)",
             f"sum(1 for x in range(1, N + 1) if set(str(x)) <= set('{allowed}'))", "Peeling digits", params=[("N", "int")], kind="bigN")


ADV = [egg_drop(k) for k in range(1, 6)] + [count_digit(d) for d in range(1, 6)] + [only_digits(s) for s in [(1, 3, 5), (0, 2, 4, 8), (1, 7), (0, 9)]] + [
    R("Scramble String", "is_scramble", "A scramble splits a string into two non-empty parts, optionally swaps them, and recursively scrambles each part. Return True if `t` is a scramble of `s` (equal lengths).", "from functools import lru_cache\n@lru_cache(None)\ndef go(a, b):\n    if a == b:\n        return True\n    if sorted(a) != sorted(b):\n        return False\n    n = len(a)\n    for i in range(1, n):\n        if go(a[:i], b[:i]) and go(a[i:], b[i:]):\n            return True\n        if go(a[:i], b[n - i:]) and go(a[i:], b[:n - i]):\n            return True\n    return False\nreturn go(s, t)",
      "def is_scramble(s, t):\n    def all_scrambles(x):\n        if len(x) == 1:\n            return {x}\n        out = set()\n        for i in range(1, len(x)):\n            for a in all_scrambles(x[:i]):\n                for b in all_scrambles(x[i:]):\n                    out.add(a + b)\n                    out.add(b + a)\n        return out\n    return t in all_scrambles(s) if s else t == s\n", "String recursion", "bool", [("s", "str"), ("t", "str")], kind="scramble"),
    R("Numbers With Repeated Digits", "num_dup_digits", "Return how many integers in [1, N] have at least one repeated digit (digit recursion over used-digit masks).", "from functools import lru_cache\ndigits = list(map(int, str(N)))\n@lru_cache(None)\ndef unique(i, mask, tight, started):\n    if i == len(digits):\n        return int(started)\n    top = digits[i] if tight else 9\n    total = 0\n    for x in range(top + 1):\n        if started or x:\n            if mask >> x & 1:\n                continue\n            total += unique(i + 1, mask | 1 << x, tight and x == top, True)\n        else:\n            total += unique(i + 1, mask, tight and x == top, False)\n    return total\nreturn N - unique(0, 0, True, False)", "sum(1 for x in range(1, N + 1) if len(set(str(x))) < len(str(x)))", "Peeling digits", params=[("N", "int")], kind="bigN"),
    R("Count Numbers With Non-Decreasing Digits", "count_monotone_digits", "Return how many integers in [1, N] have digits that never decrease from left to right.", "from functools import lru_cache\ndigits = list(map(int, str(N)))\n@lru_cache(None)\ndef go(i, last, tight, started):\n    if i == len(digits):\n        return int(started)\n    top = digits[i] if tight else 9\n    total = 0\n    for x in range(top + 1):\n        if not started and x == 0:\n            total += go(i + 1, 0, tight and x == top, False)\n        elif x >= last:\n            total += go(i + 1, x, tight and x == top, True)\n    return total\nreturn go(0, 0, True, False)", "sum(1 for x in range(1, N + 1) if list(str(x)) == sorted(str(x)))", "Peeling digits", params=[("N", "int")], kind="bigN"),
]


def _gen(r, big, v):
    k = v.get("kind")
    if k == "arr":
        return (arr(r, False, -20, 20, 0, 12),)
    if k == "arr1":
        return (arr(r, False, -20, 20, 1, 12),)
    if k == "arr09":
        return (arr(r, False, 0, 6, 0, 12),)
    if k == "arr_small":
        return (arr(r, False, -9, 9, 0, 10),)
    if k == "n":
        return (r.randint(0, 10**12 if big else 10**6),)
    if k == "n1":
        return (r.randint(1, 10**5 if big else 300),)
    if k == "small":
        return (r.randint(0, 200 if big else 15),)
    if k == "mid":
        return (r.randint(0, 40 if big else 15),)
    if k == "mid30":
        return (r.randint(0, 30 if big else 12),)
    if k == "tiny1":
        return (r.randint(1, 7),)
    if k == "pow":
        return (r.randint(-6, 6), r.randint(0, 12))
    if k == "powsmall":
        return (r.randint(-2, 2), r.randint(0, 50)) if big else (r.randint(-5, 5), r.randint(0, 12))
    if k == "ab":
        return (r.randint(0, 10**6), r.randint(0, 10**6 if big else 300))
    if k == "rc":
        return (r.randint(1, 12 if big else 6), r.randint(1, 12 if big else 6))
    if k == "grammar":
        n = r.randint(1, 20 if big else 8)
        return (n, r.randint(1, 2 ** (n - 1)))
    if k == "bits":
        return (r.randint(0, 10 if big else 5),)
    if k == "nested":
        def nest(d):
            out = []
            for _ in range(r.randint(0, 4)):
                out.append(nest(d - 1) if d and r.random() < 0.35 else r.randint(-9, 9))
            return out
        return (nest(4 if big else 3),)
    if k == "brk":
        return (r.randint(2, 40 if big else 15),)
    if k and k.startswith("ack"):
        m = int(k[3:])
        return (r.randint(0, [500, 500, 300, 8][m] if big else [20, 20, 20, 5][m]),)
    if k == "bigN":
        return (r.randint(1, 10**5 if big else 3000),)
    if k == "pairs":
        return (r.randint(0, 9 if big else 6),)
    if k == "strobo":
        return (r.randint(1, 5),)
    if k == "expr":
        toks = [str(r.randint(0, 9))]
        for _ in range(r.randint(0, 4 if big else 3)):
            toks += [r.choice("+-*"), str(r.randint(0, 9))]
        return ("".join(toks),)
    if k == "eggs":
        return (r.randint(0, 120 if big else 30),)
    if k == "scramble":
        s = text(r, False, "abc", 1, 6)
        if r.random() < 0.5:
            t = "".join(r.sample(s, len(s)))
        else:
            def scr(x):
                if len(x) < 2:
                    return x
                i = r.randint(1, len(x) - 1)
                a, b = scr(x[:i]), scr(x[i:])
                return b + a if r.random() < 0.5 else a + b
            t = scr(s)
        return (s, t)
    if k == "str":
        return (text(r, big, "aba", 0, 12, 200),)
    if k == "strx":
        return (text(r, big, "axbx", 0, 12, 200),)
    if k == "strpi":
        return (text(r, big, "pix", 0, 12, 200),)
    return (r.randint(0, 20),)


def _cases(v):
    k = v.get("kind")
    table = {
        "arr": [([],), ([5],), ([3, -1, 4, 1, 5],), ([2, 2, 2],)],
        "arr1": [([5],), ([3, -1, 4, 1, 5],), ([-7, -7],)],
        "arr09": [([],), ([1, 2, 3, 2, 1],), ([4, 4],), ([0],)],
        "arr_small": [([],), ([1, 2, 3],), ([-4],)],
        "n": [(0,), (7,), (1200,), (987654321,)],
        "n1": [(1,), (6,), (27,), (9,)],
        "small": [(0,), (1,), (5,)],
        "mid": [(0,), (1,), (4,), (10,)],
        "mid30": [(0,), (1,), (2,), (10,)],
        "tiny1": [(1,), (2,), (3,)],
        "pow": [(2, 10), (-3, 3), (0, 0), (5, 1)],
        "powsmall": [(2, 10), (-3, 3), (0, 0), (2, 50)],
        "ab": [(48, 18), (0, 7), (7, 0), (0, 0)],
        "rc": [(1, 1), (3, 7), (3, 2), (5, 5)],
        "grammar": [(1, 1), (2, 1), (2, 2), (4, 5)],
        "bits": [(0,), (1,), (2,), (3,)],
        "nested": [([1, [2, [3, 4]], 5],), ([],), ([[[]]],), ([[1, 1], 2, [1, 1]],)],
        "brk": [(2,), (10,), (3,), (58,)],
        "bigN": [(1,), (9,), (100,), (2024,)],
        "pairs": [(0,), (1,), (3,), (4,)],
        "strobo": [(1,), (2,), (3,)],
        "expr": [("2-1-1",), ("2*3-4*5",), ("7",)],
        "eggs": [(0,), (1,), (2,), (10,), (100,)],
        "scramble": [("great", "rgeat"), ("abcde", "caebd"), ("a", "a"), ("ab", "ba")],
        "str": [("",), ("a",), ("racecar",), ("hello",), ("aab",)],
        "strx": [("",), ("xxabxcx",), ("abc",), ("x",)],
        "strpi": [("",), ("pippi",), ("pip",), ("xpix",)],
    }
    if k and k.startswith("ack"):
        return [(0,), (1,), (3,)]
    return table.get(k, [(0,), (1,), (5,)])


COMMON = dict(topic=T, hint="Write the base case first, then express the answer for n using the answer for a smaller input. Cache repeated subproblems.",
              approach="Recursion that shrinks the problem each call (with memoisation where subproblems repeat); the brute force uses a loop, a library call or exhaustive enumeration.", time="O(n) with memoisation", space="O(n) call stack",
              gen=_gen, cases=_cases, companies=SVC)

FAMILIES = [
    Fam("rec-basic", diff="Basic", variants=BASIC, **COMMON, sub="Base case + recursive case", params=[("n", "int")], ret="int"),
    Fam("rec-easy", diff="Easy", variants=EASY, **COMMON, sub="Peeling digits", params=[("n", "int")], ret="int"),
    Fam("rec-medium", diff="Medium", variants=MED, **{**COMMON, "companies": PROD + SVC[:2]}, sub="Memoisation", params=[("n", "int")], ret="int"),
    Fam("rec-hard", diff="Hard", variants=HARD, **{**COMMON, "companies": PROD, "time": "O(digits × states)"}, sub="Peeling digits", params=[("n", "int")], ret="int"),
    Fam("rec-adv", diff="Advanced", variants=ADV, **{**COMMON, "companies": PROD}, sub="Memoisation", params=[("n", "int")], ret="int"),
]
