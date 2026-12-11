from _fam import Fam, arr, code, text

T = "Backtracking"
SVC = ["Infosys", "TCS", "Wipro", "Accenture", "Cognizant"]
PROD = ["Amazon", "Microsoft", "Google", "Flipkart", "Adobe"]


def B(title, fn, st, body, brute, sub, ret="int", params=None, **kw):
    params = params or [("n", "int")]
    sig = ", ".join(p for p, _ in params)
    bb = brute if brute.startswith("def ") else f"def {fn}({sig}):\n    return {brute}\n"
    return dict(title=title, fn=fn, statement=st, solution=code(f"def {fn}({sig}):", body), brute=bb, sub=sub, ret=ret, params=params, **kw)


NUMS = [("nums", "List[int]")]
IT = "__import__('itertools')"


def strings_over(alpha):
    return B(f"All Strings of Length n Over '{alpha}'", f"strings_over_{alpha}", f"Return every string of length n (0 ≤ n ≤ 5) using letters from '{alpha}', in lexicographic order, built by backtracking.",
             f"out = []\npath = []\ndef go():\n    if len(path) == n:\n        out.append(''.join(path))\n        return\n    for ch in '{alpha}':\n        path.append(ch)\n        go()\n        path.pop()\ngo()\nreturn out",
             f"[''.join(p) for p in {IT}.product('{alpha}', repeat=n)]", "Permutations", "List[str]", kind="len5" if len(alpha) <= 3 else "len4")


def exactly_k_ones(k):
    return B(f"Binary Strings With Exactly {k} One{'s' if k > 1 else ''}", f"binary_with_{k}_ones", f"Return all binary strings of length n (0 ≤ n ≤ 10) with exactly {k} '1'{'s' if k > 1 else ''}, in lexicographic order.",
             f"out, path = [], []\ndef go(ones):\n    if len(path) == n:\n        if ones == {k}:\n            out.append(''.join(path))\n        return\n    for ch in '01':\n        if ch == '1' and ones == {k}:\n            continue\n        path.append(ch)\n        go(ones + (ch == '1'))\n        path.pop()\ngo(0)\nreturn out",
             f"[''.join(p) for p in {IT}.product('01', repeat=n) if p.count('1') == {k}]", "Combinations", "List[str]", kind="len10")


def subset_sum_count(s):
    return B(f"Count Subsets With Sum {s}", f"count_subsets_sum_{s}", f"Return how many subsets (by index) of `nums` have sum exactly {s}; each element is either taken or skipped.",
             f"def go(i, total):\n    if i == len(nums):\n        return int(total == {s})\n    return go(i + 1, total + nums[i]) + go(i + 1, total)\nreturn go(0, 0)",
             f"sum(1 for m in range(1 << len(nums)) if sum(nums[i] for i in range(len(nums)) if m >> i & 1) == {s})", "Include / exclude", params=NUMS, kind="small_nums")


BASIC = [B("All Binary Strings of Length n", "binary_strings", "Return every binary string of length n (0 ≤ n ≤ 10) in lexicographic order, by choosing 0 or 1 at each position.", "out, path = [], []\ndef go():\n    if len(path) == n:\n        out.append(''.join(path))\n        return\n    for ch in '01':\n        path.append(ch)\n        go()\n        path.pop()\ngo()\nreturn out", f"[''.join(p) for p in {IT}.product('01', repeat=n)]", "Include / exclude", "List[str]", kind="len10")] + \
    [strings_over(a) for a in ["abc", "abcd", "xyz"]] + [exactly_k_ones(k) for k in range(1, 5)] + [subset_sum_count(s) for s in range(0, 7)] + [
    B("Permutations of the First n Letters", "letter_permutations", "Return all permutations of the first n lowercase letters (1 ≤ n ≤ 5) in lexicographic order.", "letters = [chr(97 + i) for i in range(n)]\nout, path, used = [], [], [False] * n\ndef go():\n    if len(path) == n:\n        out.append(''.join(path))\n        return\n    for i in range(n):\n        if not used[i]:\n            used[i] = True\n            path.append(letters[i])\n            go()\n            path.pop()\n            used[i] = False\ngo()\nreturn out", f"[''.join(p) for p in {IT}.permutations('abcde'[:n])]", "Permutations", "List[str]", kind="len5_1"),
    B("All Pairs of Distinct Elements", "all_pairs", "`nums` has distinct values. Return every pair [a, b] with a < b, sorted lexicographically.", "a = sorted(nums)\nout = []\ndef go(start, path):\n    if len(path) == 2:\n        out.append(path[:])\n        return\n    for i in range(start, len(a)):\n        path.append(a[i])\n        go(i + 1, path)\n        path.pop()\ngo(0, [])\nreturn out", f"[list(c) for c in {IT}.combinations(sorted(nums), 2)]", "Combinations", "List[List[int]]", NUMS, kind="distinct"),
    B("All Subset Sums", "all_subset_sums", "Return the sums of all 2^n subsets of `nums` (including the empty subset), sorted ascending.", "out = []\ndef go(i, total):\n    if i == len(nums):\n        out.append(total)\n        return\n    go(i + 1, total + nums[i])\n    go(i + 1, total)\ngo(0, 0)\nreturn sorted(out)", "sorted(sum(nums[i] for i in range(len(nums)) if m >> i & 1) for m in range(1 << len(nums)))", "Include / exclude", "List[int]", NUMS, kind="small_nums"),
    B("Letter Case Permutation", "letter_case_permutation", "Return every string obtainable by changing the case of letters in `s` (digits stay), sorted.", "out = []\nchars = list(s)\ndef go(i):\n    if i == len(chars):\n        out.append(''.join(chars))\n        return\n    go(i + 1)\n    if chars[i].isalpha():\n        chars[i] = chars[i].swapcase()\n        go(i + 1)\n        chars[i] = chars[i].swapcase()\ngo(0)\nreturn sorted(out)", f"sorted({{''.join(p) for p in {IT}.product(*[(c.lower(), c.upper()) if c.isalpha() else (c,) for c in s])}})", "Include / exclude", "List[str]", [("s", "str")], kind="case"),
]


def combine(k):
    return B(f"Combinations: Choose {k} From 1 to n", f"combine_{k}", f"Return all combinations of {k} distinct numbers from 1..n (n ≤ 9), each sorted ascending, listed in lexicographic order.",
             f"out, path = [], []\ndef go(start):\n    if len(path) == {k}:\n        out.append(path[:])\n        return\n    for x in range(start, n + 1):\n        if n - x + 1 < {k} - len(path):\n            break\n        path.append(x)\n        go(x + 1)\n        path.pop()\ngo(1)\nreturn out",
             f"[list(c) for c in {IT}.combinations(range(1, n + 1), {k})]", "Combinations", "List[List[int]]", kind="n9")


def combo_sum3(k):
    return B(f"Combination Sum III With {k} Numbers", f"combination_sum3_{k}", f"Return all sets of {k} distinct numbers from 1–9 that add up to n, each sorted, in lexicographic order.",
             f"out, path = [], []\ndef go(start, remaining):\n    if len(path) == {k}:\n        if remaining == 0:\n            out.append(path[:])\n        return\n    for x in range(start, 10):\n        if x > remaining:\n            break\n        path.append(x)\n        go(x + 1, remaining - x)\n        path.pop()\ngo(1, n)\nreturn out",
             f"[list(c) for c in {IT}.combinations(range(1, 10), {k}) if sum(c) == n]", "Combinations", "List[List[int]]", kind="sum45")


def binary_watch(leds):
    return B(f"Binary Watch With {leds} LED{'s' if leds != 1 else ''} On", f"read_binary_watch_{leds}", f"A binary watch has 4 hour LEDs (0–11) and 6 minute LEDs (0–59). Return all valid times 'h:mm' with exactly {leds} LED{'s' if leds != 1 else ''} lit, sorted by hour then minute.",
             f"out = []\nbits = [8, 4, 2, 1, 32, 16, 8, 4, 2, 1]\ndef go(i, left, h, m):\n    if h > 11 or m > 59:\n        return\n    if left == 0:\n        out.append((h, m))\n        return\n    for j in range(i, 10):\n        if j < 4:\n            go(j + 1, left - 1, h + bits[j], m)\n        else:\n            go(j + 1, left - 1, h, m + bits[j])\ngo(0, {leds}, 0, 0)\nreturn [f'{{h}}:{{m:02d}}' for h, m in sorted(out)]",
             f"def read_binary_watch_{leds}():\n    return [f'{{h}}:{{m:02d}}' for h in range(12) for m in range(60) if bin(h).count('1') + bin(m).count('1') == {leds}]\n", "Combinations", "List[str]", [], kind="none")


def target_sum(t):
    return B(f"Target Sum With Signs Equal to {t}", f"target_sum_{t}", f"Assign '+' or '−' to every number in `nums` (non-negative). Return how many assignments make the total equal {t}.",
             f"def go(i, total):\n    if i == len(nums):\n        return int(total == {t})\n    return go(i + 1, total + nums[i]) + go(i + 1, total - nums[i])\nreturn go(0, 0)",
             f"sum(1 for signs in {IT}.product((1, -1), repeat=len(nums)) if sum(s * x for s, x in zip(signs, nums)) == {t})", "Include / exclude", params=NUMS, kind="nonneg_small")


def inc_subseq(k):
    return B(f"Increasing Subsequences of Length {k}", f"increasing_subsequences_{k}", f"Return all strictly increasing subsequences of length {k} (as value lists, chosen by index; duplicates by value removed), sorted.",
             f"out = set()\npath = []\ndef go(start):\n    if len(path) == {k}:\n        out.add(tuple(path))\n        return\n    for i in range(start, len(nums)):\n        if not path or nums[i] > path[-1]:\n            path.append(nums[i])\n            go(i + 1)\n            path.pop()\ngo(0)\nreturn [list(t) for t in sorted(out)]",
             f"[list(t) for t in sorted({{c for c in {IT}.combinations(nums, {k}) if all(a < b for a, b in zip(c, c[1:]))}})]", "Combinations", "List[List[int]]", NUMS, kind="small_nums")


EASY = [combine(k) for k in range(1, 7)] + [combo_sum3(k) for k in range(2, 6)] + [target_sum(t) for t in range(0, 9)] + [inc_subseq(k) for k in range(2, 5)] + [
    B("Binary Watch", "read_binary_watch", "A binary watch has 4 hour LEDs (0–11) and 6 minute LEDs (0–59). Return all valid times 'h:mm' with exactly `turned_on` LEDs lit, sorted by hour then minute.", "out = []\nbits = [8, 4, 2, 1, 32, 16, 8, 4, 2, 1]\ndef go(i, left, h, m):\n    if h > 11 or m > 59:\n        return\n    if left == 0:\n        out.append((h, m))\n        return\n    for j in range(i, 10):\n        if j < 4:\n            go(j + 1, left - 1, h + bits[j], m)\n        else:\n            go(j + 1, left - 1, h, m + bits[j])\ngo(0, turned_on, 0, 0)\nreturn [f'{h}:{m:02d}' for h, m in sorted(out)]",
      "[f'{h}:{m:02d}' for h in range(12) for m in range(60) if bin(h).count('1') + bin(m).count('1') == turned_on]", "Combinations", "List[str]", [("turned_on", "int")], kind="leds"),
    B("Generate Parentheses", "generate_parenthesis", "Return all combinations of n pairs of well-formed parentheses (0 ≤ n ≤ 6), sorted.", "out = []\ndef go(path, opened, closed):\n    if len(path) == 2 * n:\n        out.append(path)\n        return\n    if opened < n:\n        go(path + '(', opened + 1, closed)\n    if closed < opened:\n        go(path + ')', opened, closed + 1)\ngo('', 0, 0)\nreturn sorted(out)", f"sorted(''.join(p) for p in {IT}.product('()', repeat=2 * n) if all(''.join(p)[:i].count('(') >= ''.join(p)[:i].count(')') for i in range(2 * n + 1)) and p.count('(') == n)", "Constraint pruning", "List[str]", kind="len6"),
    B("Letter Combinations of a Phone Number", "letter_combinations", "Digits 2–9 map to letters like a phone keypad. Return all letter combinations for `digits`, sorted ([] for an empty string).", "if not digits:\n    return []\npad = {'2': 'abc', '3': 'def', '4': 'ghi', '5': 'jkl', '6': 'mno', '7': 'pqrs', '8': 'tuv', '9': 'wxyz'}\nout = []\ndef go(i, path):\n    if i == len(digits):\n        out.append(path)\n        return\n    for ch in pad[digits[i]]:\n        go(i + 1, path + ch)\ngo(0, '')\nreturn sorted(out)", f"sorted(''.join(p) for p in {IT}.product(*[{{'2': 'abc', '3': 'def', '4': 'ghi', '5': 'jkl', '6': 'mno', '7': 'pqrs', '8': 'tuv', '9': 'wxyz'}}[d] for d in digits])) if digits else []", "Combinations", "List[str]", [("digits", "str")], kind="phone"),
    B("Distinct Permutations of a String", "unique_permutations", "Return all distinct permutations of `s` (letters may repeat), sorted. Skip a letter at a position if the same letter was already tried there.", "chars = sorted(s)\nout, used, path = [], [False] * len(chars), []\ndef go():\n    if len(path) == len(chars):\n        out.append(''.join(path))\n        return\n    for i, ch in enumerate(chars):\n        if used[i] or (i and chars[i] == chars[i - 1] and not used[i - 1]):\n            continue\n        used[i] = True\n        path.append(ch)\n        go()\n        path.pop()\n        used[i] = False\ngo()\nreturn out", f"sorted({{''.join(p) for p in {IT}.permutations(s)}})", "Permutations", "List[str]", [("s", "str")], kind="perm_str"),
    B("Subsets With Duplicates", "subsets_with_dup", "`nums` may contain duplicates. Return all distinct subsets (each sorted ascending), listed in lexicographic order.", "a = sorted(nums)\nout = []\ndef go(start, path):\n    out.append(path[:])\n    for i in range(start, len(a)):\n        if i > start and a[i] == a[i - 1]:\n            continue\n        path.append(a[i])\n        go(i + 1, path)\n        path.pop()\ngo(0, [])\nreturn sorted(out)", f"sorted(list(t) for t in {{tuple(sorted(c)) for k in range(len(nums) + 1) for c in {IT}.combinations(nums, k)}})", "Include / exclude", "List[List[int]]", NUMS, kind="dups"),
    B("All Paths From Source to Target", "all_paths_source_target", "`graph` is a DAG as an adjacency list on nodes 0..n−1. Return every path from 0 to n − 1, sorted.", "out = []\ndef go(u, path):\n    if u == len(graph) - 1:\n        out.append(path[:])\n        return\n    for v in graph[u]:\n        path.append(v)\n        go(v, path)\n        path.pop()\ngo(0, [0])\nreturn sorted(out)", "def all_paths_source_target(graph):\n    n = len(graph)\n    paths = [[0]]\n    done = []\n    while paths:\n        p = paths.pop()\n        if p[-1] == n - 1:\n            done.append(p)\n        else:\n            paths += [p + [v] for v in graph[p[-1]]]\n    return sorted(done)\n", "Grid DFS", "List[List[int]]", [("graph", "List[List[int]]")], kind="dag"),
    B("Restore IP Addresses", "restore_ip_addresses", "Insert three dots into the digit string to form valid IPv4 addresses (each part 0–255, no leading zeros). Return all of them, sorted.", "out = []\ndef go(start, parts):\n    if len(parts) == 4:\n        if start == len(s):\n            out.append('.'.join(parts))\n        return\n    for length in (1, 2, 3):\n        seg = s[start:start + length]\n        if len(seg) < length or (seg[0] == '0' and length > 1) or int(seg) > 255:\n            continue\n        go(start + length, parts + [seg])\ngo(0, [])\nreturn sorted(out)", "def restore_ip_addresses(s):\n    out = []\n    for a in range(1, 4):\n        for b in range(a + 1, a + 4):\n            for c in range(b + 1, b + 4):\n                parts = [s[:a], s[a:b], s[b:c], s[c:]]\n                if all(p and p == str(int(p)) and int(p) <= 255 for p in parts) and c < len(s):\n                    out.append('.'.join(parts))\n    return sorted(set(out))\n", "Partitioning", "List[str]", [("s", "str")], kind="ip"),
    B("Beautiful Arrangements", "count_arrangement", "Count permutations p of 1..n (n ≤ 9) where for every position i (1-based) p[i] is divisible by i or i is divisible by p[i].", "used = [False] * (n + 1)\ndef go(i):\n    if i > n:\n        return 1\n    total = 0\n    for x in range(1, n + 1):\n        if not used[x] and (x % i == 0 or i % x == 0):\n            used[x] = True\n            total += go(i + 1)\n            used[x] = False\n    return total\nreturn go(1)", f"sum(1 for p in {IT}.permutations(range(1, n + 1)) if all(x % i == 0 or i % x == 0 for i, x in enumerate(p, 1)))", "Constraint pruning", kind="n9small"),
    B("Numbers With Unique Digits", "count_unique_digit_numbers", "Return how many integers x with 0 ≤ x < 10^n have all distinct digits (0 ≤ n ≤ 6), counting by backtracking over digit choices.", "def go(length, used):\n    if length == n:\n        return 1\n    total = 1\n    for d in range(10):\n        if (length == 0 and d == 0) or used >> d & 1:\n            continue\n        total += go(length + 1, used | 1 << d) - 1 + 1 if False else 0\n    return total\ncount = 1\ndef build(length, used):\n    nonlocal count\n    if length == n:\n        return\n    for d in range(10):\n        if (length == 0 and d == 0) or used >> d & 1:\n            continue\n        count += 1\n        build(length + 1, used | 1 << d)\nbuild(0, 0)\nreturn count", "sum(1 for x in range(10 ** n) if len(set(str(x))) == len(str(x)))", "Constraint pruning", kind="n6"),
    B("Split a String Into the Most Unique Substrings", "max_unique_split", "Split `s` into non-empty substrings that are all distinct. Return the maximum number of pieces.", "best = 0\nseen = set()\ndef go(start):\n    nonlocal best\n    if start == len(s):\n        best = max(best, len(seen))\n        return\n    if len(seen) + (len(s) - start) <= best:\n        return\n    for end in range(start + 1, len(s) + 1):\n        piece = s[start:end]\n        if piece not in seen:\n            seen.add(piece)\n            go(end)\n            seen.remove(piece)\ngo(0)\nreturn best", f"max(len(parts) for parts in (lambda f: f(f, s))(lambda f, t: [[t]] + [[t[:i]] + rest for i in range(1, len(t)) for rest in f(f, t[i:])] if t else [[]]) if len(set(parts)) == len(parts)) if s else 0", "Partitioning", "int", [("s", "str")], kind="split"),
    B("Longest Concatenation With Unique Characters", "max_length_unique_concat", "Choose a subsequence of `words` whose concatenation has all distinct characters. Return the maximum possible length.", "masks = []\nfor w in words:\n    m = 0\n    for ch in w:\n        b = 1 << (ord(ch) - 97)\n        if m & b:\n            m = -1\n            break\n        m |= b\n    if m != -1:\n        masks.append((m, len(w)))\nbest = 0\ndef go(i, used, length):\n    nonlocal best\n    best = max(best, length)\n    for j in range(i, len(masks)):\n        m, L = masks[j]\n        if not used & m:\n            go(j + 1, used | m, length + L)\ngo(0, 0, 0)\nreturn best", f"max(len(''.join(c)) for k in range(len(words) + 1) for c in {IT}.combinations(words, k) if len(set(''.join(c))) == len(''.join(c)))", "Include / exclude", "int", [("words", "List[str]")], kind="words"),
]


def k_partition(k):
    return B(f"Partition Into {k} Equal-Sum Subsets", f"can_partition_{k}_subsets", f"Return True if `nums` (positive) can be split into {k} non-empty subsets with equal sums. Fill buckets by backtracking, largest numbers first.",
             f"total = sum(nums)\nif total % {k} or len(nums) < {k}:\n    return False\ntarget = total // {k}\na = sorted(nums, reverse=True)\nif a[0] > target:\n    return False\nbuckets = [0] * {k}\ndef go(i):\n    if i == len(a):\n        return True\n    seen = set()\n    for b in range({k}):\n        if buckets[b] + a[i] <= target and buckets[b] not in seen:\n            seen.add(buckets[b])\n            buckets[b] += a[i]\n            if go(i + 1):\n                return True\n            buckets[b] -= a[i]\n    return False\nreturn go(0)",
             f"def can_partition_{k}_subsets(nums):\n    from itertools import product\n    if len(nums) < {k}:\n        return False\n    for assign in product(range({k}), repeat=len(nums)):\n        sums = [0] * {k}\n        for g, x in zip(assign, nums):\n            sums[g] += x\n        if len(set(sums)) == 1 and len(set(assign)) == {k}:\n            return True\n    return False\n", "Partitioning", "bool", NUMS, kind="pos_tiny")


def rooks(k):
    return B(f"Place {k} Non-Attacking Rook{'s' if k > 1 else ''}", f"place_{k}_rooks", f"Return how many ways to place {k} identical rook{'s' if k > 1 else ''} on an n×n board (1 ≤ n ≤ 6) so that no two share a row or column, by backtracking row by row.",
             f"cols = set()\ndef go(row, left):\n    if left == 0:\n        return 1\n    if n - row < left:\n        return 0\n    total = go(row + 1, left)\n    for c in range(n):\n        if c not in cols:\n            cols.add(c)\n            total += go(row + 1, left - 1)\n            cols.remove(c)\n    return total\nreturn go(0, {k})",
             f"sum(1 for cells in {IT}.combinations(range(n * n), {k}) if len({{c // n for c in cells}}) == {k} and len({{c % n for c in cells}}) == {k})", "Constraint pruning", kind="n6_1")


def subsets_div(k):
    return B(f"Count Non-Empty Subsets With Sum Divisible by {k}", f"subsets_divisible_by_{k}", f"Return how many non-empty subsets (by index) of `nums` have a sum divisible by {k}.",
             f"def go(i, rem, taken):\n    if i == len(nums):\n        return int(taken and rem == 0)\n    return go(i + 1, (rem + nums[i]) % {k}, True) + go(i + 1, rem, taken)\nreturn go(0, 0, False)",
             f"sum(1 for m in range(1, 1 << len(nums)) if sum(nums[i] for i in range(len(nums)) if m >> i & 1) % {k} == 0)", "Include / exclude", params=NUMS, kind="small_nums")


def pal_split(k):
    return B(f"Ways to Split a String Into {k} Palindromes", f"split_into_{k}_palindromes", f"Return how many ways `s` can be cut into exactly {k} non-empty palindromic pieces.",
             f"def go(start, left):\n    if left == 0:\n        return int(start == len(s))\n    total = 0\n    for end in range(start + 1, len(s) + 1):\n        piece = s[start:end]\n        if piece == piece[::-1]:\n            total += go(end, left - 1)\n    return total\nreturn go(0, {k})",
             f"sum(1 for cuts in {IT}.combinations(range(1, len(s)), {k} - 1) if all((p := s[a:b]) == p[::-1] for a, b in zip((0,) + cuts, cuts + (len(s),))))", "Partitioning", params=[("s", "str")], kind="palstr")


def adj_diff(d):
    return B(f"Permutations With Neighbours At Least {d} Apart", f"perms_gap_{d}", f"Count permutations of 1..n (n ≤ 8) in which every two adjacent values differ by at least {d}.",
             f"used = [False] * (n + 1)\ndef go(prev, placed):\n    if placed == n:\n        return 1\n    total = 0\n    for x in range(1, n + 1):\n        if not used[x] and (prev is None or abs(x - prev) >= {d}):\n            used[x] = True\n            total += go(x, placed + 1)\n            used[x] = False\n    return total\nreturn go(None, 0)",
             f"sum(1 for p in {IT}.permutations(range(1, n + 1)) if all(abs(a - b) >= {d} for a, b in zip(p, p[1:])))", "Permutations", kind="n8")


def prod_at_most(p):
    return B(f"Count Subsets With Product At Most {p}", f"subsets_product_at_most_{p}", f"`nums` are positive. Return how many non-empty subsets have a product ≤ {p}, pruning branches whose product already exceeds {p}.",
             f"a = sorted(nums)\ndef go(i, prod):\n    count = 0\n    for j in range(i, len(a)):\n        if prod * a[j] > {p}:\n            break\n        count += 1 + go(j + 1, prod * a[j])\n    return count\nreturn go(0, 1)",
             f"sum(1 for m in range(1, 1 << len(nums)) if __import__('math').prod(nums[i] for i in range(len(nums)) if m >> i & 1) <= {p})", "Constraint pruning", params=NUMS, kind="pos_small")


def runs_limit(k):
    return B(f"Binary Strings With No Run Longer Than {k}", f"binary_runs_at_most_{k}", f"Count binary strings of length n (0 ≤ n ≤ 14) whose runs of equal characters are all at most {k} long, by backtracking with the current run length.",
             f"def go(length, last, run):\n    if length == n:\n        return 1\n    total = 0\n    for ch in '01':\n        r = run + 1 if ch == last else 1\n        if r <= {k}:\n            total += go(length + 1, ch, r)\n    return total\nreturn go(0, '', 0)",
             f"sum(1 for p in {IT}.product('01', repeat=n) if all(len(list(g)) <= {k} for _, g in {IT}.groupby(p)))", "Constraint pruning", kind="n14")


MED = [k_partition(k) for k in range(2, 6)] + [rooks(k) for k in range(1, 5)] + [subsets_div(k) for k in range(2, 8)] + [pal_split(k) for k in range(2, 5)] + [adj_diff(d) for d in range(1, 5)] + [prod_at_most(p) for p in [10, 20, 50, 100]] + [runs_limit(k) for k in range(1, 6)] + [
    B("N-Queens Boards", "solve_n_queens", "Return every N-Queens solution for an n×n board (1 ≤ n ≤ 7), each as a list of strings ('Q' and '.'), all sorted.", "cols, d1, d2 = set(), set(), set()\nboard = [['.'] * n for _ in range(n)]\nout = []\ndef go(r):\n    if r == n:\n        out.append([''.join(row) for row in board])\n        return\n    for c in range(n):\n        if c in cols or r - c in d1 or r + c in d2:\n            continue\n        cols.add(c); d1.add(r - c); d2.add(r + c)\n        board[r][c] = 'Q'\n        go(r + 1)\n        board[r][c] = '.'\n        cols.remove(c); d1.remove(r - c); d2.remove(r + c)\ngo(0)\nreturn sorted(out)", f"sorted([['.' * c + 'Q' + '.' * (n - c - 1) for c in p] for p in {IT}.permutations(range(n)) if len({{p[i] - i for i in range(n)}}) == n and len({{p[i] + i for i in range(n)}}) == n])", "Constraint pruning", "List[List[str]]", kind="n7"),
    B("Solve a 4×4 Sudoku", "solve_sudoku_4", "Fill the 4×4 grid (0 = empty) with 1–4 so every row, column and 2×2 box holds each digit once. The puzzle has a unique solution; return the solved grid.", "def ok(r, c, v):\n    if v in grid[r] or any(grid[i][c] == v for i in range(4)):\n        return False\n    br, bc = r // 2 * 2, c // 2 * 2\n    return all(grid[br + i][bc + j] != v for i in range(2) for j in range(2))\ndef go(pos):\n    if pos == 16:\n        return True\n    r, c = divmod(pos, 4)\n    if grid[r][c]:\n        return go(pos + 1)\n    for v in range(1, 5):\n        if ok(r, c, v):\n            grid[r][c] = v\n            if go(pos + 1):\n                return True\n            grid[r][c] = 0\n    return False\ngo(0)\nreturn grid",
      "def solve_sudoku_4(grid):\n    from itertools import permutations\n    rows = [list(p) for p in permutations(range(1, 5))]\n    def fits(row, given):\n        return all(g == 0 or g == x for g, x in zip(given, row))\n    for a in rows:\n        if not fits(a, grid[0]): continue\n        for b in rows:\n            if not fits(b, grid[1]): continue\n            for c in rows:\n                if not fits(c, grid[2]): continue\n                for d in rows:\n                    if not fits(d, grid[3]): continue\n                    g = [a, b, c, d]\n                    if all(len({g[i][j] for i in range(4)}) == 4 for j in range(4)) and all(len({g[br + i][bc + j] for i in range(2) for j in range(2)}) == 4 for br in (0, 2) for bc in (0, 2)):\n                        return g\n", "Constraint pruning", "List[List[int]]", [("grid", "List[List[int]]")], kind="sudoku4"),
    B("Palindrome Partitioning", "palindrome_partitions", "Return every way to split `s` into palindromic pieces, as lists of strings, sorted.", "out, path = [], []\ndef go(start):\n    if start == len(s):\n        out.append(path[:])\n        return\n    for end in range(start + 1, len(s) + 1):\n        piece = s[start:end]\n        if piece == piece[::-1]:\n            path.append(piece)\n            go(end)\n            path.pop()\ngo(0)\nreturn sorted(out)", f"sorted([[s[a:b] for a, b in zip((0,) + cuts, cuts + (len(s),))] for k in range(len(s)) for cuts in {IT}.combinations(range(1, len(s)), k) if all((p := s[a:b]) == p[::-1] for a, b in zip((0,) + cuts, cuts + (len(s),)))]) if s else [[]]", "Partitioning", "List[List[str]]", [("s", "str")], kind="palstr"),
    B("Combination Sum II", "combination_sum2", "Each number in `candidates` (may repeat) can be used once. Return all unique combinations summing to `target`, each sorted, listed in lexicographic order.", "a = sorted(candidates)\nout = []\ndef go(start, remaining, path):\n    if remaining == 0:\n        out.append(path[:])\n        return\n    for i in range(start, len(a)):\n        if i > start and a[i] == a[i - 1]:\n            continue\n        if a[i] > remaining:\n            break\n        path.append(a[i])\n        go(i + 1, remaining - a[i], path)\n        path.pop()\ngo(0, target, [])\nreturn out", f"sorted(list(t) for t in {{tuple(sorted(c)) for k in range(len(candidates) + 1) for c in {IT}.combinations(candidates, k) if sum(c) == target}})", "Combinations", "List[List[int]]", [("candidates", "List[int]"), ("target", "int")], kind="cand"),
    B("Matchsticks to Square", "makesquare", "Return True if all matchsticks (positive lengths) can form a square, using each exactly once.", "total = sum(nums)\nif len(nums) < 4 or total % 4:\n    return False\nside = total // 4\na = sorted(nums, reverse=True)\nsides = [0] * 4\ndef go(i):\n    if i == len(a):\n        return True\n    for s in range(4):\n        if sides[s] + a[i] <= side:\n            sides[s] += a[i]\n            if go(i + 1):\n                return True\n            sides[s] -= a[i]\n        if sides[s] == 0:\n            break\n    return False\nreturn go(0)", "def makesquare(nums):\n    from itertools import product\n    if len(nums) < 4:\n        return False\n    for assign in product(range(4), repeat=len(nums)):\n        s = [0] * 4\n        for g, x in zip(assign, nums):\n            s[g] += x\n        if len(set(s)) == 1 and min(s) > 0:\n            return True\n    return False\n", "Partitioning", "bool", NUMS, kind="pos_tiny"),
    B("Letter Tile Possibilities", "num_tile_possibilities", "Return the number of distinct non-empty sequences you can make from the letter tiles in `s`.", "from collections import Counter\ncount = Counter(s)\ndef go():\n    total = 0\n    for ch in count:\n        if count[ch]:\n            count[ch] -= 1\n            total += 1 + go()\n            count[ch] += 1\n    return total\nreturn go()", f"len({{''.join(p) for k in range(1, len(s) + 1) for p in {IT}.permutations(s, k)}})", "Permutations", "int", [("s", "str")], kind="tiles"),
    B("Count Derangements", "count_derangements", "Return how many permutations of 1..n (0 ≤ n ≤ 8) leave no element in its original position.", "used = [False] * (n + 1)\ndef go(i):\n    if i > n:\n        return 1\n    total = 0\n    for x in range(1, n + 1):\n        if not used[x] and x != i:\n            used[x] = True\n            total += go(i + 1)\n            used[x] = False\n    return total\nreturn go(1)", f"sum(1 for p in {IT}.permutations(range(1, n + 1)) if all(x != i for i, x in enumerate(p, 1)))", "Permutations", kind="n8"),
    B("Split Into Descending Consecutive Values", "split_descending", "Return True if the digit string `s` can be split into ≥ 2 numbers whose values decrease by exactly 1 each step (e.g. '050043' → 50, 49? no; '1009998' → 100, 99, 98).", "def go(start, prev):\n    if start == len(s):\n        return True\n    for end in range(start + 1, len(s) + 1):\n        v = int(s[start:end])\n        if v == prev - 1 and go(end, v):\n            return True\n    return False\nreturn any(go(i, int(s[:i])) for i in range(1, len(s)))", f"any(all(int(s[a:b]) - int(s[b:c]) == 1 for a, b, c in zip((0,) + cuts, cuts, cuts[1:] + (len(s),))) for k in range(1, len(s)) for cuts in {IT}.combinations(range(1, len(s)), k))", "Partitioning", "bool", [("s", "str")], kind="desc"),
    B("Path With Maximum Gold", "get_maximum_gold", "Start at any cell with gold (> 0) and move up/down/left/right, never revisiting a cell or entering a 0 cell. Return the most gold you can collect.", "rows, cols = len(grid), len(grid[0])\ndef dfs(r, c):\n    if not (0 <= r < rows and 0 <= c < cols) or grid[r][c] == 0:\n        return 0\n    gold = grid[r][c]\n    grid[r][c] = 0\n    best = max(dfs(r + 1, c), dfs(r - 1, c), dfs(r, c + 1), dfs(r, c - 1))\n    grid[r][c] = gold\n    return gold + best\nreturn max(dfs(r, c) for r in range(rows) for c in range(cols))", "def get_maximum_gold(grid):\n    R, C = len(grid), len(grid[0])\n    best = 0\n    def walk(r, c, seen, total):\n        nonlocal best\n        best = max(best, total)\n        for a, b in ((r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1)):\n            if 0 <= a < R and 0 <= b < C and grid[a][b] and (a, b) not in seen:\n                walk(a, b, seen | {(a, b)}, total + grid[a][b])\n    for r in range(R):\n        for c in range(C):\n            if grid[r][c]:\n                walk(r, c, {(r, c)}, grid[r][c])\n    return best\n", "Grid DFS", "int", [("grid", "List[List[int]]")], kind="gold"),
]


def add_ops(t):
    return B(f"Expression Add Operators: Count for Target {t}", f"add_operators_{t}", f"Insert '+', '-' or '*' (or nothing) between the digits of `s` (no operand may have a leading zero). Return how many expressions evaluate to {t}.",
             f"count = 0\ndef go(i, value, last):\n    nonlocal count\n    if i == len(s):\n        count += value == {t}\n        return\n    for j in range(i + 1, len(s) + 1):\n        piece = s[i:j]\n        if len(piece) > 1 and piece[0] == '0':\n            break\n        x = int(piece)\n        if i == 0:\n            go(j, x, x)\n        else:\n            go(j, value + x, x)\n            go(j, value - x, -x)\n            go(j, value - last + last * x, last * x)\ngo(0, 0, 0)\nreturn count",
             f"def add_operators_{t}(s):\n    from itertools import product\n    count = 0\n    for ops in product(['', '+', '-', '*'], repeat=len(s) - 1):\n        expr = s[0] + ''.join(o + d for o, d in zip(ops, s[1:]))\n        import re\n        if any(len(tok) > 1 and tok[0] == '0' for tok in re.split(r'[-+*]', expr)):\n            continue\n        count += eval(expr) == {t}\n    return count\n", "Include / exclude", params=[("s", "str")], kind="digits")


def color_graph(k):
    return B(f"Count Proper {k}-Colourings of a Graph", f"count_colourings_{k}", f"Colour nodes 0..n−1 with {k} colours so that no edge joins two nodes of the same colour. Return the number of colourings, by backtracking node by node.",
             f"adj = [[] for _ in range(n)]\nfor u, v in edges:\n    adj[u].append(v)\n    adj[v].append(u)\ncolour = [-1] * n\ndef go(u):\n    if u == n:\n        return 1\n    total = 0\n    for c in range({k}):\n        if all(colour[v] != c for v in adj[u]):\n            colour[u] = c\n            total += go(u + 1)\n            colour[u] = -1\n    return total\nreturn go(0)",
             f"sum(1 for col in {IT}.product(range({k}), repeat=n) if all(col[u] != col[v] for u, v in edges))", "Constraint pruning", params=[("n", "int"), ("edges", "List[List[int]]")], kind="graph")


def tilings(rows):
    return B(f"Domino Tilings of a {rows}×n Board", f"domino_tilings_{rows}xn", f"Count the ways to tile a {rows}×n board (0 ≤ n ≤ 8) with 1×2 dominoes, filling cells in order by backtracking.",
             f"filled = [[False] * n for _ in range({rows})]\ndef go(pos):\n    while pos < {rows} * n and filled[pos % {rows}][pos // {rows}]:\n        pos += 1\n    if pos == {rows} * n:\n        return 1\n    r, c = pos % {rows}, pos // {rows}\n    total = 0\n    filled[r][c] = True\n    if r + 1 < {rows} and not filled[r + 1][c]:\n        filled[r + 1][c] = True\n        total += go(pos + 1)\n        filled[r + 1][c] = False\n    if c + 1 < n and not filled[r][c + 1]:\n        filled[r][c + 1] = True\n        total += go(pos + 1)\n        filled[r][c + 1] = False\n    filled[r][c] = False\n    return total\nreturn go(0)",
             f"def domino_tilings_{rows}xn(n):\n    from functools import lru_cache\n    R = {rows}\n    @lru_cache(None)\n    def col(c, mask):\n        if c == n:\n            return int(mask == 0)\n        total = 0\n        def fill(r, cur, nxt):\n            nonlocal total\n            if r == R:\n                total += col(c + 1, nxt)\n                return\n            if cur >> r & 1:\n                fill(r + 1, cur, nxt)\n                return\n            fill(r + 1, cur, nxt | 1 << r)\n            if r + 1 < R and not cur >> (r + 1) & 1:\n                fill(r + 2, cur, nxt)\n        fill(0, mask, 0)\n        return total\n    return col(0, 0)\n", "Grid DFS", kind="n8_0")


def min_max_partition(k):
    return B(f"Split Into {k} Groups Minimising the Largest Sum", f"min_largest_group_{k}", f"Assign every element of `nums` (positive) to one of {k} groups (groups may be empty). Return the smallest possible maximum group sum, by backtracking with pruning.",
             f"a = sorted(nums, reverse=True)\nloads = [0] * {k}\nbest = sum(a)\ndef go(i):\n    nonlocal best\n    if i == len(a):\n        best = min(best, max(loads))\n        return\n    seen = set()\n    for g in range({k}):\n        if loads[g] in seen or loads[g] + a[i] >= best:\n            continue\n        seen.add(loads[g])\n        loads[g] += a[i]\n        go(i + 1)\n        loads[g] -= a[i]\ngo(0)\nreturn best",
             f"min(max(sum(x for g, x in zip(assign, nums) if g == j) for j in range({k})) for assign in {IT}.product(range({k}), repeat=len(nums))) if nums else 0", "Partitioning", params=NUMS, kind="pos_tiny")


HARD = [add_ops(t) for t in range(0, 9)] + [color_graph(k) for k in range(2, 6)] + [tilings(r) for r in range(3, 6)] + [min_max_partition(k) for k in range(2, 5)] + [
    B("Unique Paths III", "unique_paths_iii", "1 = start, 2 = end, 0 = empty, −1 = obstacle. Return the number of 4-directional walks from start to end that visit every non-obstacle cell exactly once.", "rows, cols = len(grid), len(grid[0])\nempty = sum(row.count(0) for row in grid) + 1\nsr, sc = next((r, c) for r in range(rows) for c in range(cols) if grid[r][c] == 1)\ndef go(r, c, left):\n    if not (0 <= r < rows and 0 <= c < cols) or grid[r][c] == -1:\n        return 0\n    if grid[r][c] == 2:\n        return int(left == 0)\n    keep = grid[r][c]\n    grid[r][c] = -1\n    total = sum(go(r + dr, c + dc, left - 1) for dr, dc in ((1, 0), (-1, 0), (0, 1), (0, -1)))\n    grid[r][c] = keep\n    return total\nreturn go(sr, sc, empty)",
      "def unique_paths_iii(grid):\n    R, C = len(grid), len(grid[0])\n    cells = [(r, c) for r in range(R) for c in range(C) if grid[r][c] != -1]\n    start = next(p for p in cells if grid[p[0]][p[1]] == 1)\n    count = 0\n    def walk(p, seen):\n        nonlocal count\n        if grid[p[0]][p[1]] == 2:\n            count += len(seen) == len(cells)\n            return\n        for q in ((p[0] + 1, p[1]), (p[0] - 1, p[1]), (p[0], p[1] + 1), (p[0], p[1] - 1)):\n            if q in cells and q not in seen:\n                walk(q, seen | {q})\n    walk(start, {start})\n    return count\n", "Grid DFS", "int", [("grid", "List[List[int]]")], kind="paths3"),
    B("Number of Squareful Permutations", "num_squareful_perms", "Count distinct permutations of `nums` in which every pair of adjacent values sums to a perfect square.", "import math\na = sorted(nums)\nused = [False] * len(a)\ndef square(x):\n    r = math.isqrt(x)\n    return r * r == x\ndef go(prev, placed):\n    if placed == len(a):\n        return 1\n    total = 0\n    for i in range(len(a)):\n        if used[i] or (i and a[i] == a[i - 1] and not used[i - 1]):\n            continue\n        if prev is not None and not square(prev + a[i]):\n            continue\n        used[i] = True\n        total += go(a[i], placed + 1)\n        used[i] = False\n    return total\nreturn go(None, 0)", f"len({{p for p in {IT}.permutations(nums) if all(__import__('math').isqrt(x + y) ** 2 == x + y for x, y in zip(p, p[1:]))}})", "Permutations", "int", NUMS, kind="squareful"),
    B("Word Break II", "word_break_sentences", "Return every way to segment `s` into a space-separated sequence of words from `words` (reusable), sorted.", "wordset = set(words)\nout = []\ndef go(start, path):\n    if start == len(s):\n        out.append(' '.join(path))\n        return\n    for end in range(start + 1, len(s) + 1):\n        if s[start:end] in wordset:\n            path.append(s[start:end])\n            go(end, path)\n            path.pop()\ngo(0, [])\nreturn sorted(out)", f"sorted(' '.join(s[a:b] for a, b in zip((0,) + cuts, cuts + (len(s),))) for k in range(len(s)) for cuts in {IT}.combinations(range(1, len(s)), k) if all(s[a:b] in words for a, b in zip((0,) + cuts, cuts + (len(s),)))) if s else ['']", "Partitioning", "List[str]", [("s", "str"), ("words", "List[str]")], kind="wordbreak"),
    B("Maximum Compatibility Score Sum", "max_compatibility_sum", "students[i] and mentors[j] are equal-length 0/1 answer lists. Pair each student with a distinct mentor to maximise the total number of matching answers. Return the maximum.", "n = len(students)\nscore = [[sum(a == b for a, b in zip(s, m)) for m in mentors] for s in students]\nused = [False] * n\nbest = 0\ndef go(i, total):\n    nonlocal best\n    if i == n:\n        best = max(best, total)\n        return\n    for j in range(n):\n        if not used[j]:\n            used[j] = True\n            go(i + 1, total + score[i][j])\n            used[j] = False\ngo(0, 0)\nreturn best", f"max(sum(sum(a == b for a, b in zip(students[i], mentors[p[i]])) for i in range(len(students))) for p in {IT}.permutations(range(len(mentors))))", "Permutations", "int", [("students", "List[List[int]]"), ("mentors", "List[List[int]]")], kind="mentors"),
    B("Count Hamiltonian Paths", "count_hamiltonian_paths", "Count the simple paths that visit every node of the undirected graph (nodes 0..n−1) exactly once (a path and its reverse count separately).", "adj = [set() for _ in range(n)]\nfor u, v in edges:\n    adj[u].add(v)\n    adj[v].add(u)\nseen = [False] * n\ndef go(u, count):\n    if count == n:\n        return 1\n    total = 0\n    for v in adj[u]:\n        if not seen[v]:\n            seen[v] = True\n            total += go(v, count + 1)\n            seen[v] = False\n    return total\ntotal = 0\nfor s in range(n):\n    seen[s] = True\n    total += go(s, 1)\n    seen[s] = False\nreturn total", f"sum(1 for p in {IT}.permutations(range(n)) if all((a, b) in {{(u, v) for u, v in edges}} | {{(v, u) for u, v in edges}} for a, b in zip(p, p[1:])))", "Constraint pruning", params=[("n", "int"), ("edges", "List[List[int]]")], kind="graph"),
]


def sessions(t):
    return B(f"Minimum Work Sessions of Length {t}", f"min_sessions_{t}", f"Tasks take `nums` hours each (each ≤ {t}). A session lasts at most {t} hours and tasks can't be split. Return the minimum number of sessions.",
             f"a = sorted(nums, reverse=True)\nbest = len(a)\nloads = []\ndef go(i):\n    nonlocal best\n    if len(loads) >= best:\n        return\n    if i == len(a):\n        best = len(loads)\n        return\n    for s in range(len(loads)):\n        if loads[s] + a[i] <= {t}:\n            loads[s] += a[i]\n            go(i + 1)\n            loads[s] -= a[i]\n    loads.append(a[i])\n    go(i + 1)\n    loads.pop()\ngo(0)\nreturn best",
             f"def min_sessions_{t}(nums):\n    from itertools import product\n    n = len(nums)\n    if n == 0:\n        return 0\n    for k in range(1, n + 1):\n        for assign in product(range(k), repeat=n):\n            loads = [0] * k\n            for g, x in zip(assign, nums):\n                loads[g] += x\n            if max(loads) <= {t}:\n                return k\n", "Partitioning", params=NUMS, kind="tasks", t=t)


def cookies(k):
    return B(f"Fair Distribution of Cookies to {k} Children", f"distribute_cookies_{k}", f"Each bag in `nums` must go entirely to one of {k} children. The unfairness is the largest total any child gets. Return the minimum unfairness.",
             f"loads = [0] * {k}\nbest = sum(nums)\ndef go(i):\n    nonlocal best\n    if i == len(nums):\n        best = min(best, max(loads))\n        return\n    seen = set()\n    for c in range({k}):\n        if loads[c] in seen or loads[c] + nums[i] >= best:\n            continue\n        seen.add(loads[c])\n        loads[c] += nums[i]\n        go(i + 1)\n        loads[c] -= nums[i]\ngo(0)\nreturn best",
             f"min(max(sum(x for g, x in zip(a, nums) if g == j) for j in range({k})) for a in {IT}.product(range({k}), repeat=len(nums)))", "Partitioning", params=NUMS, kind="cookies")


ADV = [sessions(t) for t in range(5, 11)] + [cookies(k) for k in range(2, 7)] + [
    B("Count 4×4 Sudoku Completions", "count_sudoku_4", "Return how many ways the partially filled 4×4 grid (0 = empty) can be completed into a valid 4×4 Sudoku.", "def ok(r, c, v):\n    if v in grid[r] or any(grid[i][c] == v for i in range(4)):\n        return False\n    br, bc = r // 2 * 2, c // 2 * 2\n    return all(grid[br + i][bc + j] != v for i in range(2) for j in range(2))\ndef go(pos):\n    if pos == 16:\n        return 1\n    r, c = divmod(pos, 4)\n    if grid[r][c]:\n        return go(pos + 1)\n    total = 0\n    for v in range(1, 5):\n        if ok(r, c, v):\n            grid[r][c] = v\n            total += go(pos + 1)\n            grid[r][c] = 0\n    return total\nreturn go(0)",
      "def count_sudoku_4(grid):\n    from itertools import permutations\n    rows = [list(p) for p in permutations(range(1, 5))]\n    fits = lambda row, given: all(g == 0 or g == x for g, x in zip(given, row))\n    count = 0\n    for a in rows:\n        if not fits(a, grid[0]): continue\n        for b in rows:\n            if not fits(b, grid[1]): continue\n            for c in rows:\n                if not fits(c, grid[2]): continue\n                for d in rows:\n                    if not fits(d, grid[3]): continue\n                    g = [a, b, c, d]\n                    if all(len({g[i][j] for i in range(4)}) == 4 for j in range(4)) and all(len({g[br + i][bc + j] for i in range(2) for j in range(2)}) == 4 for br in (0, 2) for bc in (0, 2)):\n                        count += 1\n    return count\n", "Constraint pruning", "int", [("grid", "List[List[int]]")], kind="sudoku4any"),
    B("Maximum Achievable Transfer Requests", "maximum_requests", "There are n buildings; requests[i] = [from, to] asks to move one employee. Choose the most requests such that every building's net change is zero. Return that count.", "change = [0] * n\nbest = 0\ndef go(i, taken):\n    nonlocal best\n    if i == len(requests):\n        if not any(change):\n            best = max(best, taken)\n        return\n    if taken + len(requests) - i <= best:\n        return\n    a, b = requests[i]\n    change[a] -= 1\n    change[b] += 1\n    go(i + 1, taken + 1)\n    change[a] += 1\n    change[b] -= 1\n    go(i + 1, taken)\ngo(0, 0)\nreturn best", "def maximum_requests(n, requests):\n    best = 0\n    for m in range(1 << len(requests)):\n        net = [0] * n\n        for i, (a, b) in enumerate(requests):\n            if m >> i & 1:\n                net[a] -= 1\n                net[b] += 1\n        if not any(net):\n            best = max(best, bin(m).count('1'))\n    return best\n", "Include / exclude", "int", [("n", "int"), ("requests", "List[List[int]]")], kind="requests"),
]

# a clean reference for the unique-digit counter (the generated one above had a leftover branch)
for _v in EASY:
    if _v["fn"] == "count_unique_digit_numbers":
        _v["solution"] = code("def count_unique_digit_numbers(n):", "count = 1  # the number 0\ndef build(length, used):\n    nonlocal count\n    if length == n:\n        return\n    for d in range(10):\n        if (length == 0 and d == 0) or used >> d & 1:\n            continue\n        count += 1\n        build(length + 1, used | 1 << d)\nbuild(0, 0)\nreturn count")


def _gen(r, big, v):
    k = v.get("kind")
    if k == "len10":
        return (r.randint(0, 10 if big else 6),)
    if k == "len5":
        return (r.randint(0, 5),)
    if k == "len4":
        return (r.randint(0, 4),)
    if k == "len5_1":
        return (r.randint(1, 5),)
    if k == "len6":
        return (r.randint(0, 6 if big else 4),)
    if k == "small_nums":
        return (arr(r, False, -3, 6, 0, 12 if big else 8),)
    if k == "nonneg_small":
        return (arr(r, False, 0, 3, 0, 14 if big else 8),)
    if k == "distinct":
        return (r.sample(range(-20, 20), r.randint(0, 10 if big else 6)),)
    if k == "dups":
        return (arr(r, False, 0, 3, 0, 9 if big else 6),)
    if k == "case":
        return ("".join(r.choice("aB1c") for _ in range(r.randint(0, 8 if big else 4))),)
    if k == "n9":
        return (r.randint(0, 9 if big else 6),)
    if k == "n9small":
        return (r.randint(1, 9 if big else 6),)
    if k == "sum45":
        return (r.randint(1, 45),)
    if k == "leds":
        return (r.randint(0, 9),)
    if k == "phone":
        return ("".join(r.choice("23456789") for _ in range(r.randint(0, 4 if big else 3))),)
    if k == "perm_str":
        return ("".join(r.choice("aab") for _ in range(r.randint(0, 7 if big else 5))),)
    if k == "dag":
        n = r.randint(2, 9 if big else 6)
        return ([sorted(r.sample(range(i + 1, n), r.randint(0, min(3, n - i - 1)))) if i < n - 1 else [] for i in range(n)],)
    if k == "ip":
        return ("".join(r.choice("0125") for _ in range(r.randint(4, 12))),)
    if k == "n6":
        return (r.randint(0, 6 if big else 4),)
    if k == "split":
        return ("".join(r.choice("ab") for _ in range(r.randint(0, 12 if big else 8))),)
    if k == "words":
        return (["".join(r.sample("abcdefgh", r.randint(1, 4))) if r.random() < 0.8 else r.choice(["aa", "abca"]) for _ in range(r.randint(0, 10 if big else 6))],)
    if k == "pos_tiny":
        return (arr(r, False, 1, 6, 1, 9 if big else 7),)
    if k == "n6_1":
        return (r.randint(1, 6),)
    if k == "palstr":
        return ("".join(r.choice("aab") for _ in range(r.randint(0, 12 if big else 8))),)
    if k == "n8":
        return (r.randint(0, 8 if big else 6),)
    if k == "pos_small":
        return (arr(r, False, 1, 9, 0, 14 if big else 9),)
    if k == "n14":
        return (r.randint(0, 14 if big else 8),)
    if k == "n7":
        return (r.randint(1, 7 if big else 5),)
    if k in ("sudoku4", "sudoku4any"):
        base = [[1, 2, 3, 4], [3, 4, 1, 2], [2, 1, 4, 3], [4, 3, 2, 1]]
        perm = r.sample([1, 2, 3, 4], 4)
        g = [[perm[x - 1] for x in row] for row in base]
        if r.random() < 0.5:
            g = [list(col) for col in zip(*g)]
        holes = r.randint(4, 9 if k == "sudoku4" else 12)
        cells = r.sample(range(16), holes)
        for c in cells:
            g[c // 4][c % 4] = 0
        if k == "sudoku4":
            # keep only puzzles with a unique solution (checked by brute force in the builder; regenerate otherwise)
            pass
        return (g,)
    if k == "cand":
        return (arr(r, False, 1, 7, 0, 10 if big else 7), r.randint(1, 14))
    if k == "tiles":
        return ("".join(r.choice("AAB") for _ in range(r.randint(1, 6 if big else 5))),)
    if k == "desc":
        start = r.randint(2, 120)
        parts = [str(start - i) for i in range(r.randint(1, 4))]
        s = "".join(parts)
        if r.random() < 0.4:
            s = "".join(r.choice("0123456789") for _ in range(r.randint(1, 8)))
        return (s,)
    if k == "gold":
        R, C = (4, 4) if big else (r.randint(1, 4), r.randint(1, 4))
        return ([[r.choice([0, 0, r.randint(1, 9)]) for _ in range(C)] for _ in range(R)],)
    if k == "digits":
        return ("".join(r.choice("0123456789") for _ in range(r.randint(1, 7 if big else 5))),)
    if k == "graph":
        n = r.randint(1, 7 if big else 5)
        edges = [[a, b] for a in range(n) for b in range(a + 1, n) if r.random() < 0.4]
        return (n, edges)
    if k == "n8_0":
        return (r.randint(0, 8 if big else 5),)
    if k == "paths3":
        R, C = r.randint(1, 4), r.randint(1, 4)
        g = [[r.choice([0, 0, 0, -1]) for _ in range(C)] for _ in range(R)]
        cells = r.sample(range(R * C), 2) if R * C >= 2 else [0, 0]
        g[cells[0] // C][cells[0] % C] = 1
        if R * C >= 2:
            g[cells[1] // C][cells[1] % C] = 2
        return (g,)
    if k == "squareful":
        return ([r.choice([1, 3, 8, 17, 2, 7, 0, 9]) for _ in range(r.randint(1, 7 if big else 5))],)
    if k == "wordbreak":
        words = r.sample(["a", "ab", "b", "ba", "aab", "bb", "abb"], r.randint(1, 5))
        s = "".join(r.choice(words) for _ in range(r.randint(0, 4))) if r.random() < 0.7 else "".join(r.choice("ab") for _ in range(r.randint(0, 7)))
        return (s, words)
    if k == "mentors":
        n, m = r.randint(1, 6 if big else 4), r.randint(1, 6)
        return ([[r.randint(0, 1) for _ in range(m)] for _ in range(n)], [[r.randint(0, 1) for _ in range(m)] for _ in range(n)])
    if k == "tasks":
        return ([r.randint(1, v["t"]) for _ in range(r.randint(0, 8 if big else 6))],)
    if k == "cookies":
        return (arr(r, False, 1, 20, 2, 7 if big else 6),)
    if k == "requests":
        n = r.randint(1, 5)
        return (n, [[r.randrange(n), r.randrange(n)] for _ in range(r.randint(0, 10 if big else 7))])
    return (r.randint(0, 5),)


def _cases(v):
    k = v.get("kind")
    t = {
        "len10": [(0,), (1,), (3,)], "len5": [(0,), (1,), (2,)], "len4": [(0,), (1,), (2,)], "len5_1": [(1,), (2,), (3,)], "len6": [(0,), (1,), (3,)],
        "small_nums": [([],), ([1, 2, 3],), ([2, 2, 2],), ([-1, 1, 0],)], "nonneg_small": [([1, 1, 1, 1, 1],), ([1],), ([],), ([0, 0, 1],)],
        "distinct": [([1, 2, 3],), ([],), ([5],)], "dups": [([1, 2, 2],), ([0],), ([],), ([4, 4, 4, 1, 4],)], "case": [("a1b2",), ("3z4",), ("",)],
        "n9": [(4,), (0,), (1,)], "n9small": [(2,), (1,), (3,)], "sum45": [(7,), (9,), (1,), (45,)], "leds": [(0,), (1,), (9,), (2,)],
        "phone": [("23",), ("",), ("2",)], "perm_str": [("aab",), ("",), ("abc",)], "dag": [([[1, 2], [3], [3], []],), ([[4, 3, 1], [3, 2, 4], [3], [4], []],), ([[1], []],)],
        "ip": [("25525511135",), ("0000",), ("101023",)], "n6": [(0,), (2,), (3,)], "split": [("ababccc",), ("aba",), ("aa",), ("",)],
        "words": [(["un", "iq", "ue"],), (["cha", "r", "act", "ers"],), (["abcdefghijklmnopqrstuvwxyz"],), ([],)],
        "pos_tiny": [([4, 3, 2, 3, 5, 2, 1],), ([1, 2, 3, 4],), ([1, 1, 2, 2, 2],), ([5],)], "n6_1": [(1,), (2,), (3,)],
        "palstr": [("aab",), ("a",), ("",), ("aaaa",)], "n8": [(0,), (1,), (4,)], "pos_small": [([1, 2, 3],), ([],), ([5, 5],)], "n14": [(0,), (3,), (5,)],
        "n7": [(1,), (4,), (5,)], "sudoku4": [([[1, 0, 0, 0], [0, 0, 1, 0], [0, 1, 0, 0], [0, 0, 0, 1]],)] if False else [([[1, 2, 3, 4], [3, 4, 1, 2], [2, 1, 4, 3], [4, 3, 2, 0]],), ([[0, 2, 3, 4], [3, 4, 0, 2], [2, 0, 4, 3], [4, 3, 2, 0]],)],
        "sudoku4any": [([[0] * 4 for _ in range(4)],), ([[1, 2, 3, 4], [3, 4, 1, 2], [2, 1, 4, 3], [4, 3, 2, 1]],), ([[1, 1, 0, 0], [0] * 4, [0] * 4, [0] * 4],)],
        "cand": [([10, 1, 2, 7, 6, 1, 5], 8), ([2, 5, 2, 1, 2], 5), ([], 3)], "tiles": [("AAB",), ("AAABBC",), ("V",)],
        "desc": [("1234",), ("050043",), ("9080701",), ("10009998",)], "gold": [([[0, 6, 0], [5, 8, 7], [0, 9, 0]],), ([[1, 0, 7], [2, 0, 6], [3, 4, 5], [0, 3, 0], [9, 0, 20]],), ([[0]],)],
        "digits": [("123",), ("232",), ("105",), ("00",), ("3456237490",)], "graph": [(3, [[0, 1], [1, 2]]), (3, [[0, 1], [1, 2], [0, 2]]), (1, []), (4, [])],
        "n8_0": [(0,), (1,), (2,), (4,)], "paths3": [([[1, 0, 0, 0], [0, 0, 0, 0], [0, 0, 2, -1]],), ([[0, 1], [2, 0]],), ([[1, 2]],)],
        "squareful": [([1, 17, 8],), ([2, 2, 2],), ([1],)], "wordbreak": [("catsanddog", ["cat", "cats", "and", "sand", "dog"]), ("pineapplepenapple", ["apple", "pen", "applepen", "pine", "pineapple"]), ("catsandog", ["cats", "dog", "sand", "and", "cat"])],
        "mentors": [([[1, 1, 0], [1, 0, 1], [0, 0, 1]], [[1, 0, 0], [0, 0, 1], [1, 1, 0]]), ([[0, 0], [0, 0], [0, 0]], [[1, 1], [1, 1], [1, 1]])],
        "tasks": [([1, 2, 3],), ([3, 1, 3, 1, 1],), ([],)], "cookies": [([8, 15, 10, 20, 8],), ([6, 1, 3, 2, 2, 4, 1, 2],)],
        "requests": [(5, [[0, 1], [1, 0], [0, 1], [1, 2], [2, 0], [3, 4]]), (3, [[0, 0], [1, 2], [2, 1]]), (4, [[0, 3], [3, 1], [1, 2], [2, 0]])],
    }
    out = t.get(k, [(1,), (2,)])
    if k == "tasks":
        out = [c for c in out if all(x <= v["t"] for x in c[0])]
    return out


COMMON = dict(topic=T, hint="Build the answer one choice at a time; undo each choice when you return (backtrack), and prune branches that can't succeed.",
              approach="Depth-first search over choices with an explicit undo step and pruning; the brute force enumerates every candidate with itertools and filters.", time="Exponential (pruned)", space="O(depth)",
              gen=_gen, cases=_cases, companies=SVC, viz="recursion")

FAMILIES = [
    Fam("bt-basic", diff="Basic", variants=BASIC, **COMMON, sub="Include / exclude", params=[("n", "int")], ret="int"),
    Fam("bt-easy", diff="Easy", variants=EASY, **COMMON, sub="Combinations", params=[("n", "int")], ret="int"),
    Fam("bt-medium", diff="Medium", variants=MED, **{**COMMON, "companies": PROD + SVC[:2]}, sub="Constraint pruning", params=[("n", "int")], ret="int"),
    Fam("bt-hard", diff="Hard", variants=HARD, **{**COMMON, "companies": PROD}, sub="Constraint pruning", params=[("n", "int")], ret="int"),
    Fam("bt-adv", diff="Advanced", variants=ADV, **{**COMMON, "companies": PROD}, sub="Partitioning", params=[("n", "int")], ret="int"),
]
