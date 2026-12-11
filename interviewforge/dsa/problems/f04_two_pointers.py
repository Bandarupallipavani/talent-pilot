from _fam import Fam, arr, code, sarr

T = "Two pointers"
SVC = ["Infosys", "TCS", "Wipro", "Accenture", "Cognizant"]
PROD = ["Amazon", "Microsoft", "Google", "Flipkart", "Adobe"]


def gen1(r, big, v):
    lo, hi = v.get("lo", -9), v.get("hi", 9)
    if v.get("sorted"):
        return (sarr(r, big, lo, hi, 0, 12, 300),)
    return (arr(r, big, lo, hi, v.get("mn", 0), 12, 300),)


def cases1(v):
    if v.get("sorted"):
        return [([],), ([-4, -1, 0, 3, 10],), ([2, 2, 2],), ([-7, -3, 2, 3, 11],), ([1],)]
    return [([],), ([1, 2, 3, 2, 1],), ([4],), ([3, 3, 0, 3, -1],), ([1, 2, 2, 1],)]


def b(title, fn, st, body, brute, sub, ret="int", **kw):
    return dict(title=title, fn=fn, statement=st, solution=code(f"def {fn}(nums):", body), brute=f"def {fn}(nums):\n    return {brute}\n", sub=sub, ret=ret, **kw)


def remove_k(k):
    return b(f"Remove All Occurrences of {k}", f"remove_all_{k}", f"Remove every {k} from `nums` in place (keep the order of the rest) using a read and a write pointer; return the kept prefix.",
             f"write = 0\nfor read in range(len(nums)):\n    if nums[read] != {k}:\n        nums[write] = nums[read]\n        write += 1\nreturn nums[:write]", f"[x for x in nums if x != {k}]", "Read/write pointers", "List[int]", lo=0, hi=9)


def move_front(k):
    return b(f"Move Every {k} to the Front", f"move_{k}_to_front", f"Move every {k} to the front of `nums`, keeping the relative order of the other values. Return the array.",
             f"write = len(nums) - 1\nfor read in range(len(nums) - 1, -1, -1):\n    if nums[read] != {k}:\n        nums[write] = nums[read]\n        write -= 1\nfor i in range(write + 1):\n    nums[i] = {k}\nreturn nums", f"[x for x in nums if x == {k}] + [x for x in nums if x != {k}]", "Read/write pointers", "List[int]", lo=0, hi=5)


BASIC = [remove_k(k) for k in range(0, 10)] + [move_front(k) for k in range(1, 6)] + [
    b("Palindromic Array", "is_palindrome_array", "Return True if `nums` reads the same forwards and backwards.", "i, j = 0, len(nums) - 1\nwhile i < j:\n    if nums[i] != nums[j]:\n        return False\n    i += 1\n    j -= 1\nreturn True", "nums == nums[::-1]", "Opposite ends", "bool", lo=0, hi=2),
    b("Count Mirrored Positions", "count_mirrored", "Return how many indices i < n − 1 − i satisfy nums[i] == nums[n − 1 − i].", "i, j = 0, len(nums) - 1\ncount = 0\nwhile i < j:\n    count += nums[i] == nums[j]\n    i += 1\n    j -= 1\nreturn count", "sum(1 for i in range(len(nums) // 2) if nums[i] == nums[-1 - i])", "Opposite ends", lo=0, hi=2),
    b("Sum of Mirrored Pairs", "mirrored_pair_sums", "Return [nums[0] + nums[n−1], nums[1] + nums[n−2], …] for the first ⌊n/2⌋ pairs.", "out = []\ni, j = 0, len(nums) - 1\nwhile i < j:\n    out.append(nums[i] + nums[j])\n    i += 1\n    j -= 1\nreturn out", "[nums[i] + nums[-1 - i] for i in range(len(nums) // 2)]", "Opposite ends", "List[int]"),
    b("Minimum Pair Sum From Both Ends", "min_end_pair_sum", "Pair the first with the last element, the second with the second last, and so on. Return the smallest pair sum (len ≥ 2).", "best = None\ni, j = 0, len(nums) - 1\nwhile i < j:\n    s = nums[i] + nums[j]\n    best = s if best is None else min(best, s)\n    i += 1\n    j -= 1\nreturn best", "min(nums[i] + nums[-1 - i] for i in range(len(nums) // 2))", "Opposite ends", mn=2),
]


def pairs_less(k, sorted_input=True):
    return b(f"Count Pairs With Sum Less Than {k}", f"pairs_sum_less_{k}" if k >= 0 else f"pairs_sum_less_neg{-k}", f"`nums` is sorted. Return the number of index pairs i < j with nums[i] + nums[j] < {k}, using two pointers.",
             f"left, right = 0, len(nums) - 1\ncount = 0\nwhile left < right:\n    if nums[left] + nums[right] < {k}:\n        count += right - left\n        left += 1\n    else:\n        right -= 1\nreturn count", f"sum(1 for i in range(len(nums)) for j in range(i + 1, len(nums)) if nums[i] + nums[j] < {k})", "Opposite ends", sorted=True)


def pairs_greater(k):
    return b(f"Count Pairs With Sum Greater Than {k}", f"pairs_sum_greater_{k}" if k >= 0 else f"pairs_sum_greater_neg{-k}", f"`nums` is sorted. Return the number of index pairs i < j with nums[i] + nums[j] > {k}, using two pointers.",
             f"left, right = 0, len(nums) - 1\ncount = 0\nwhile left < right:\n    if nums[left] + nums[right] > {k}:\n        count += right - left\n        right -= 1\n    else:\n        left += 1\nreturn count", f"sum(1 for i in range(len(nums)) for j in range(i + 1, len(nums)) if nums[i] + nums[j] > {k})", "Opposite ends", sorted=True)


def at_most_k_dups(k):
    return b(f"Remove Duplicates Keeping At Most {k} Copies", f"keep_at_most_{k}", f"`nums` is sorted. Remove extra duplicates in place so each value appears at most {k} time{'s' if k > 1 else ''}; return the kept prefix.",
             f"write = 0\nfor x in nums:\n    if write < {k} or nums[write - {k}] != x:\n        nums[write] = x\n        write += 1\nreturn nums[:write]", f"[x for i, x in enumerate(nums) if nums[:i].count(x) < {k}]", "Read/write pointers", "List[int]", sorted=True, lo=-3, hi=3)


EASY = [
    b("Squares of a Sorted Array", "sorted_squares", "`nums` is sorted. Return the squares of every number, sorted ascending, in O(n) with two pointers.", "n = len(nums)\nout = [0] * n\ni, j = 0, n - 1\nfor k in range(n - 1, -1, -1):\n    if abs(nums[i]) > abs(nums[j]):\n        out[k] = nums[i] * nums[i]\n        i += 1\n    else:\n        out[k] = nums[j] * nums[j]\n        j -= 1\nreturn out", "sorted(x * x for x in nums)", "Opposite ends", "List[int]", sorted=True),
    b("Count Distinct Squares in a Sorted Array", "count_distinct_squares", "`nums` is sorted. Return how many distinct values x² there are, with two pointers.", "i, j = 0, len(nums) - 1\ncount = 0\nprev = None\nwhile i <= j:\n    a, b = abs(nums[i]), abs(nums[j])\n    if a > b:\n        cur = a\n        i += 1\n    else:\n        cur = b\n        j -= 1\n    if cur != prev:\n        count += 1\n        prev = cur\nreturn count", "len({x * x for x in nums})", "Opposite ends", sorted=True),
    dict(title="Backspace String Compare", fn="backspace_compare", params=[("s", "str"), ("t", "str")], ret="bool", sub="Opposite ends",
         statement="'#' means backspace. Return True if `s` and `t` are equal after typing them into empty editors. Use O(1) extra space by scanning from the end.",
         solution=code("def backspace_compare(s, t):", "def step(x, i):\n    skip = 0\n    while i >= 0:\n        if x[i] == '#':\n            skip += 1\n        elif skip:\n            skip -= 1\n        else:\n            break\n        i -= 1\n    return i\ni, j = len(s) - 1, len(t) - 1\nwhile True:\n    i, j = step(s, i), step(t, j)\n    if i < 0 or j < 0:\n        return i < 0 and j < 0\n    if s[i] != t[j]:\n        return False\n    i -= 1\n    j -= 1"),
         brute="def backspace_compare(s, t):\n    def typed(x):\n        out = []\n        for c in x:\n            if c == '#':\n                if out:\n                    out.pop()\n            else:\n                out.append(c)\n        return out\n    return typed(s) == typed(t)\n",
         gen=lambda r, big, v: tuple("".join(r.choice("ab#") for _ in range(r.randint(0, 60 if big else 8))) for _ in range(2)), cases=lambda v: [("ab#c", "ad#c"), ("ab##", "c#d#"), ("a#c", "b"), ("", "#")]),
    dict(title="Multiset Intersection of Sorted Arrays", fn="multiset_intersection", params=[("a", "List[int]"), ("b", "List[int]")], ret="List[int]", sub="Merging",
         statement="Both arrays are sorted. Return their intersection including duplicates (each element used once), sorted, using two pointers.",
         solution=code("def multiset_intersection(a, b):", "i = j = 0\nout = []\nwhile i < len(a) and j < len(b):\n    if a[i] == b[j]:\n        out.append(a[i])\n        i += 1\n        j += 1\n    elif a[i] < b[j]:\n        i += 1\n    else:\n        j += 1\nreturn out"),
         brute="def multiset_intersection(a, b):\n    from collections import Counter\n    return sorted((Counter(a) & Counter(b)).elements())\n",
         gen=lambda r, big, v: (sarr(r, big, -5, 5), sarr(r, big, -5, 5)), cases=lambda v: [([1, 2, 2, 3], [2, 2, 4]), ([], [1]), ([1, 1], [1]), ([4, 9], [4, 9])]),
    dict(title="Merge Sorted Array Into the First", fn="merge_into_first", params=[("a", "List[int]"), ("m", "int"), ("b", "List[int]")], ret="List[int]", sub="Merging",
         statement="`a` has length m + len(b): its first m values are sorted and the rest are 0 placeholders; `b` is sorted. Merge b into a in place, filling from the back, and return a.",
         solution=code("def merge_into_first(a, m, b):", "i, j, k = m - 1, len(b) - 1, len(a) - 1\nwhile j >= 0:\n    if i >= 0 and a[i] > b[j]:\n        a[k] = a[i]\n        i -= 1\n    else:\n        a[k] = b[j]\n        j -= 1\n    k -= 1\nreturn a"),
         brute="def merge_into_first(a, m, b):\n    return sorted(a[:m] + b)\n",
         gen=lambda r, big, v: (lambda x, y: (x + [0] * len(y), len(x), y))(sarr(r, big, -9, 9), sarr(r, big, -9, 9)), cases=lambda v: [([1, 2, 3, 0, 0, 0], 3, [2, 5, 6]), ([1], 1, []), ([0], 0, [1]), ([4, 0, 0], 1, [1, 2])]),
    b("Is Array a Valid Mountain", "valid_mountain", "Return True if `nums` strictly increases to a peak and then strictly decreases (len ≥ 3, peak not at either end). Walk up from the left and down from the right.", "n = len(nums)\ni, j = 0, n - 1\nwhile i + 1 < n and nums[i] < nums[i + 1]:\n    i += 1\nwhile j > 0 and nums[j - 1] > nums[j]:\n    j -= 1\nreturn n >= 3 and 0 < i == j < n - 1", "len(nums) >= 3 and any(all(nums[t] < nums[t + 1] for t in range(p)) and all(nums[t] > nums[t + 1] for t in range(p, len(nums) - 1)) for p in range(1, len(nums) - 1))", "Opposite ends", "bool", lo=0, hi=5),
] + [at_most_k_dups(k) for k in range(1, 6)]


def three_closest(k):
    return b(f"Three Sum Closest to {k}", f"three_sum_closest_{k}", f"Return the sum of three elements (len ≥ 3) that is closest to {k}; if two sums are equally close, return the smaller one.",
             f"a = sorted(nums)\nbest = None\nfor i in range(len(a) - 2):\n    left, right = i + 1, len(a) - 1\n    while left < right:\n        s = a[i] + a[left] + a[right]\n        if best is None or (abs(s - {k}), s) < (abs(best - {k}), best):\n            best = s\n        if s < {k}:\n            left += 1\n        elif s > {k}:\n            right -= 1\n        else:\n            return s\nreturn best",
             f"min((x + y + z for x, y, z in __import__('itertools').combinations(nums, 3)), key=lambda s: (abs(s - {k}), s))", "Sort + two pointers", mn=3)


def triplets_less(k):
    return b(f"Count Triplets With Sum Less Than {k}", f"triplets_sum_less_{k}", f"Return the number of index triplets i < j < l with nums[i] + nums[j] + nums[l] < {k}.",
             f"a = sorted(nums)\ncount = 0\nfor i in range(len(a) - 2):\n    left, right = i + 1, len(a) - 1\n    while left < right:\n        if a[i] + a[left] + a[right] < {k}:\n            count += right - left\n            left += 1\n        else:\n            right -= 1\nreturn count",
             f"sum(1 for c in __import__('itertools').combinations(nums, 3) if sum(c) < {k})", "Sort + two pointers")


def partition_pivot(k):
    return b(f"Partition Around Pivot {k}", f"partition_around_{k}", f"Rearrange so that values less than {k} come first, then values equal to {k}, then greater values; keep the original relative order inside each group. Return the result.",
             f"less = [x for x in nums if x < {k}]\nequal = [x for x in nums if x == {k}]\nmore = [x for x in nums if x > {k}]\nreturn less + equal + more", f"sorted(nums, key=lambda x: (x > {k}) - (x < {k}))", "Partitioning", "List[int]", lo=0, hi=9)


def boats(limit):
    return b(f"Boats to Save People With Limit {limit}", f"num_rescue_boats_{limit}", f"Each boat carries at most two people with total weight ≤ {limit}. `nums` are weights (each ≤ {limit}). Return the minimum number of boats.",
             f"a = sorted(nums)\nleft, right = 0, len(a) - 1\nboats = 0\nwhile left <= right:\n    if a[left] + a[right] <= {limit}:\n        left += 1\n    right -= 1\n    boats += 1\nreturn boats",
             f"(lambda f: f(f, tuple(sorted(nums))))(lambda f, t: 0 if not t else 1 + min([f(f, t[1:])] + [f(f, t[1:j] + t[j + 1:]) for j in range(1, len(t)) if t[0] + t[j] <= {limit}]))", "Sort + two pointers", lo=1, hi=limit, small=True)


def max_pairs(k):
    return b(f"Max Number of Pairs With Sum {k}", f"max_pairs_sum_{k}", f"In one operation remove two elements whose sum is {k}. Return the maximum number of operations.",
             f"a = sorted(nums)\nleft, right = 0, len(a) - 1\nops = 0\nwhile left < right:\n    s = a[left] + a[right]\n    if s == {k}:\n        ops += 1\n        left += 1\n        right -= 1\n    elif s < {k}:\n        left += 1\n    else:\n        right -= 1\nreturn ops",
             f"sum(min(nums.count(x), nums.count({k} - x)) for x in set(nums) if x < {k} - x) + nums.count({k} / 2) // 2 if {k} % 2 == 0 else sum(min(nums.count(x), nums.count({k} - x)) for x in set(nums) if x < {k} - x)", "Sort + two pointers", lo=0, hi=8)


MED = [
    b("Find the Duplicate Number (Floyd)", "find_duplicate", "`nums` has n + 1 values in [1, n] with exactly one value repeated (possibly many times). Return it without modifying the array, in O(1) space, using fast and slow pointers.",
      "slow = fast = nums[0]\nwhile True:\n    slow = nums[slow]\n    fast = nums[nums[fast]]\n    if slow == fast:\n        break\nslow = nums[0]\nwhile slow != fast:\n    slow = nums[slow]\n    fast = nums[fast]\nreturn slow", "next(x for x in nums if nums.count(x) > 1)", "Fast and slow", dup=True),
    dict(title="Happy Number via Cycle Detection", fn="is_happy_floyd", params=[("n", "int")], ret="bool", sub="Fast and slow",
         statement="Replace n by the sum of the squares of its digits repeatedly. Return True if it reaches 1. Detect the cycle with fast and slow pointers instead of a set.",
         solution=code("def is_happy_floyd(n):", "def nxt(x):\n    return sum(int(d) ** 2 for d in str(x))\nslow, fast = n, nxt(n)\nwhile fast != 1 and slow != fast:\n    slow = nxt(slow)\n    fast = nxt(nxt(fast))\nreturn fast == 1"),
         brute="def is_happy_floyd(n):\n    seen = set()\n    while n != 1 and n not in seen:\n        seen.add(n)\n        n = sum(int(d) ** 2 for d in str(n))\n    return n == 1\n", gen=lambda r, big, v: (r.randint(1, 10**6),), cases=lambda v: [(19,), (2,), (1,), (7,), (4,)]),
    b("Minimize Maximum Pair Sum", "min_max_pair_sum", "Pair up the elements of the even-length array so that the largest pair sum is as small as possible. Return that value.", "a = sorted(nums)\nreturn max(a[i] + a[-1 - i] for i in range(len(a) // 2))",
      "min(max(p[i] + p[i + 1] for i in range(0, len(p), 2)) for p in __import__('itertools').permutations(nums))", "Sort + two pointers", even=True),
    dict(title="Closest Pair Across Two Sorted Arrays", fn="closest_pair_sum", params=[("a", "List[int]"), ("b", "List[int]"), ("target", "int")], sub="Merging",
         statement="Both arrays are sorted and non-empty. Return the smallest |a[i] + b[j] − target|.",
         solution=code("def closest_pair_sum(a, b, target):", "i, j = 0, len(b) - 1\nbest = None\nwhile i < len(a) and j >= 0:\n    s = a[i] + b[j]\n    d = abs(s - target)\n    best = d if best is None else min(best, d)\n    if s < target:\n        i += 1\n    else:\n        j -= 1\nreturn best"),
         brute="def closest_pair_sum(a, b, target):\n    return min(abs(x + y - target) for x in a for y in b)\n", gen=lambda r, big, v: (sarr(r, big, -20, 20, 1), sarr(r, big, -20, 20, 1), r.randint(-30, 30)),
         cases=lambda v: [([1, 4, 5, 7], [10, 20, 30, 40], 32), ([1], [1], 0), ([-5, 0], [3, 9], 4)]),
] + [three_closest(k) for k in range(0, 10)] + [triplets_less(k) for k in range(0, 10)] + [partition_pivot(k) for k in range(0, 6)] + [boats(L) for L in range(3, 9)] + [max_pairs(k) for k in range(2, 9)]


def four_sum(k):
    return b(f"Four Sum Quadruplets With Target {k}", f"four_sum_{k}" if k >= 0 else f"four_sum_neg{-k}", f"Return all unique quadruplets [a, b, c, d] of values (distinct indices) with a + b + c + d == {k}. Order doesn't matter.",
             f"a = sorted(nums)\nn = len(a)\nout = []\nfor i in range(n - 3):\n    if i and a[i] == a[i - 1]:\n        continue\n    for j in range(i + 1, n - 2):\n        if j > i + 1 and a[j] == a[j - 1]:\n            continue\n        left, right = j + 1, n - 1\n        while left < right:\n            s = a[i] + a[j] + a[left] + a[right]\n            if s == {k}:\n                out.append([a[i], a[j], a[left], a[right]])\n                left += 1\n                while left < right and a[left] == a[left - 1]:\n                    left += 1\n                right -= 1\n            elif s < {k}:\n                left += 1\n            else:\n                right -= 1\nreturn out",
             f"[list(t) for t in {{tuple(sorted(c)) for c in __import__('itertools').combinations(nums, 4) if sum(c) == {k}}}]", "Sort + two pointers", "List[List[int]]", compare="unordered_nested", lo=-5, hi=5, small=True)


def min_max_subseq(k):
    return b(f"Subsequences With Min + Max At Most {k}", f"subsequences_min_max_{k}", f"Return the number of non-empty subsequences whose minimum plus maximum is ≤ {k}, modulo 1,000,000,007.",
             f"MOD = 10**9 + 7\na = sorted(nums)\npow2 = [1] * (len(a) + 1)\nfor i in range(1, len(a) + 1):\n    pow2[i] = pow2[i - 1] * 2 % MOD\nleft, right = 0, len(a) - 1\ncount = 0\nwhile left <= right:\n    if a[left] + a[right] <= {k}:\n        count = (count + pow2[right - left]) % MOD\n        left += 1\n    else:\n        right -= 1\nreturn count",
             f"sum(1 for m in range(1, 1 << len(nums)) if (lambda c: min(c) + max(c) <= {k})([nums[i] for i in range(len(nums)) if m >> i & 1])) % (10**9 + 7)", "Sort + two pointers", lo=1, hi=8, small=True)


HARD = [four_sum(k) for k in range(-3, 9)] + [min_max_subseq(k) for k in range(2, 13)] + [
    b("Valid Triangle Number", "triangle_number", "Return how many index triplets can be the side lengths of a triangle (non-negative values).", "a = sorted(nums)\ncount = 0\nfor k in range(len(a) - 1, 1, -1):\n    left, right = 0, k - 1\n    while left < right:\n        if a[left] + a[right] > a[k]:\n            count += right - left\n            right -= 1\n        else:\n            left += 1\nreturn count", "sum(1 for x, y, z in __import__('itertools').combinations(nums, 3) if x + y > z and x + z > y and y + z > x)", "Sort + two pointers", lo=0, hi=9),
    dict(title="Smallest Difference Between Two Arrays", fn="smallest_difference", params=[("a", "List[int]"), ("b", "List[int]")], sub="Merging",
         statement="Return the smallest |a[i] − b[j]| (both arrays non-empty). Sort both and walk them together.",
         solution=code("def smallest_difference(a, b):", "a, b = sorted(a), sorted(b)\ni = j = 0\nbest = abs(a[0] - b[0])\nwhile i < len(a) and j < len(b):\n    best = min(best, abs(a[i] - b[j]))\n    if a[i] < b[j]:\n        i += 1\n    else:\n        j += 1\nreturn best"),
         brute="def smallest_difference(a, b):\n    return min(abs(x - y) for x in a for y in b)\n", gen=lambda r, big, v: (arr(r, big, -50, 50, 1), arr(r, big, -50, 50, 1)), cases=lambda v: [([1, 3, 15, 11, 2], [23, 127, 235, 19, 8]), ([5], [5]), ([-1, 4], [10])]),
    dict(title="Minimum Window Subsequence Length", fn="min_window_subsequence", params=[("s", "str"), ("t", "str")], sub="Fast and slow",
         statement="Return the length of the shortest substring of `s` that contains `t` as a subsequence, or 0 if none exists (t non-empty).",
         solution=code("def min_window_subsequence(s, t):", "best = 0\ni = 0\nwhile i < len(s):\n    j = 0\n    while i < len(s):\n        if s[i] == t[j]:\n            j += 1\n            if j == len(t):\n                break\n        i += 1\n    if i == len(s):\n        break\n    end = i\n    j = len(t) - 1\n    while j >= 0:\n        if s[i] == t[j]:\n            j -= 1\n        i -= 1\n    i += 1\n    if not best or end - i + 1 < best:\n        best = end - i + 1\n    i += 1\nreturn best"),
         brute="def min_window_subsequence(s, t):\n    def sub(x):\n        it = iter(x)\n        return all(c in it for c in t)\n    return min([j - i for i in range(len(s)) for j in range(i + 1, len(s) + 1) if sub(s[i:j])] or [0])\n",
         gen=lambda r, big, v: ("".join(r.choice("abc") for _ in range(r.randint(0, 40 if big else 10))), "".join(r.choice("abc") for _ in range(r.randint(1, 3)))), cases=lambda v: [("abcdebdde", "bde"), ("a", "b"), ("ab", "ab"), ("aaa", "aa")]),
]


def max_min_window(k):
    return b(f"Count Subarrays With Max − Min At Most {k}", f"subarrays_range_at_most_{k}", f"Return the number of contiguous, non-empty subarrays whose maximum minus minimum is at most {k}.",
             f"from collections import deque\nmax_q, min_q = deque(), deque()\nleft = total = 0\nfor right, x in enumerate(nums):\n    while max_q and nums[max_q[-1]] <= x:\n        max_q.pop()\n    max_q.append(right)\n    while min_q and nums[min_q[-1]] >= x:\n        min_q.pop()\n    min_q.append(right)\n    while nums[max_q[0]] - nums[min_q[0]] > {k}:\n        left += 1\n        if max_q[0] < left:\n            max_q.popleft()\n        if min_q[0] < left:\n            min_q.popleft()\n    total += right - left + 1\nreturn total",
             f"sum(1 for i in range(len(nums)) for j in range(i, len(nums)) if max(nums[i:j + 1]) - min(nums[i:j + 1]) <= {k})", "Opposite ends", lo=0, hi=9)


ADV = [max_min_window(k) for k in range(0, 9)] + [
    b("Shortest Subarray to Remove to Make Sorted", "shortest_removal_to_sort", "Remove one contiguous subarray (possibly empty) so the rest is non-decreasing. Return the minimum length to remove.",
      "n = len(nums)\nright = n - 1\nwhile right > 0 and nums[right - 1] <= nums[right]:\n    right -= 1\nif right <= 0:\n    return 0\nbest = right\nleft = 0\nwhile left < n and (left == 0 or nums[left - 1] <= nums[left]):\n    while right < n and nums[right] < nums[left]:\n        right += 1\n    best = min(best, right - left - 1)\n    left += 1\nreturn best",
      "min(j - i for i in range(len(nums) + 1) for j in range(i, len(nums) + 1) if (lambda t: all(t[k] <= t[k + 1] for k in range(len(t) - 1)))(nums[:i] + nums[j:]))", "Opposite ends", lo=0, hi=6),
    dict(title="Maximum Score of a Good Subarray", fn="maximum_score", params=[("nums", "List[int]"), ("k", "int")], sub="Opposite ends",
         statement="The score of subarray [i, j] is min(nums[i..j]) × (j − i + 1). A good subarray contains index k. Return the maximum score of a good subarray.",
         solution=code("def maximum_score(nums, k):", "i = j = k\nlow = nums[k]\nbest = low\nn = len(nums)\nwhile i > 0 or j < n - 1:\n    if i == 0 or (j < n - 1 and nums[j + 1] > nums[i - 1]):\n        j += 1\n    else:\n        i -= 1\n    low = min(low, nums[i], nums[j])\n    best = max(best, low * (j - i + 1))\nreturn best"),
         brute="def maximum_score(nums, k):\n    return max(min(nums[i:j + 1]) * (j - i + 1) for i in range(k + 1) for j in range(k, len(nums)))\n",
         gen=lambda r, big, v: (lambda a: (a, r.randrange(len(a))))(arr(r, big, 1, 20, 1)), cases=lambda v: [([1, 4, 3, 7, 4, 5], 3), ([5, 5, 4, 5, 4, 1, 1, 1], 0), ([7], 0)]),
    dict(title="Count Pairs With Sum in a Range", fn="count_pairs_in_range", params=[("nums", "List[int]"), ("lower", "int"), ("upper", "int")], sub="Sort + two pointers",
         statement="Return the number of index pairs i < j with lower ≤ nums[i] + nums[j] ≤ upper, in O(n log n).",
         solution=code("def count_pairs_in_range(nums, lower, upper):", "a = sorted(nums)\ndef at_most(t):\n    left, right = 0, len(a) - 1\n    count = 0\n    while left < right:\n        if a[left] + a[right] <= t:\n            count += right - left\n            left += 1\n        else:\n            right -= 1\n    return count\nreturn at_most(upper) - at_most(lower - 1)"),
         brute="def count_pairs_in_range(nums, lower, upper):\n    return sum(1 for i in range(len(nums)) for j in range(i + 1, len(nums)) if lower <= nums[i] + nums[j] <= upper)\n",
         gen=lambda r, big, v: (lambda lo: (arr(r, big, -10, 10), lo, lo + r.randint(0, 8)))(r.randint(-10, 10)), cases=lambda v: [([0, 1, 7, 4, 4, 5], 3, 6), ([1, 7, 9, 2, 5], 11, 11), ([], 0, 1)]),
]


def _gen(r, big, v):
    if v.get("dup"):
        n = 200 if big else r.randint(1, 8)
        rep = r.randint(1, n)
        vals = list(range(1, n + 1))
        extra = r.randint(1, n)  # how many copies of rep in total minus one
        out = vals + [rep] * extra
        out = out[: n + 1] if len(out) > n + 1 else out
        # make length exactly n+1 with values in [1, n], only `rep` repeated
        pool = [x for x in vals if x != rep]
        r.shuffle(pool)
        keep = pool[: n + 1 - (extra + 1)] if extra + 1 <= n + 1 else []
        res = keep + [rep] * (n + 1 - len(keep))
        r.shuffle(res)
        return (res,)
    if v.get("even"):
        n = 2 * r.randint(1, 3)
        return ([r.randint(1, 9) for _ in range(n)],)
    if v.get("small"):
        return ([r.randint(v.get("lo", -5), v.get("hi", 5)) for _ in range(r.randint(v.get("mn", 0), 7))],)
    return gen1(r, big, v)


def _cases(v):
    if v.get("dup"):
        return [([1, 3, 4, 2, 2],), ([3, 1, 3, 4, 2],), ([1, 1],), ([2, 2, 2, 2, 2],)]
    if v.get("even"):
        return [([3, 5, 2, 3],), ([3, 5, 4, 2, 4, 6],), ([1, 1],)]
    if v.get("mn") == 3:
        return [([-1, 2, 1, -4],), ([0, 0, 0],), ([1, 1, 1, 0],)]
    if v.get("mn") == 2:
        return [([1, 2],), ([5, -5, 3, 3],), ([0, 0, 0],)]
    if v.get("small") and v.get("lo", 0) >= 1:
        return [([v["hi"]],), ([1, 2],), ([1, 1, 1, 1],)]
    return cases1(v)


COMMON = dict(topic=T, hint="Use two indices that move toward each other (or one chasing the other) so each element is visited a constant number of times.",
              approach="Two pointers over the (sorted) array; the brute-force check tries every pair, triple or subarray directly.", time="O(n) after sorting", space="O(1)",
              params=[("nums", "List[int]")], ret="int", gen=_gen, cases=_cases, companies=SVC)

FAMILIES = [
    Fam("tp-basic", diff="Basic", variants=BASIC, **COMMON, sub="Opposite ends"),
    Fam("tp-easy", diff="Easy", variants=EASY, **COMMON, sub="Opposite ends"),
    Fam("tp-pairs-less", diff="Easy", variants=[pairs_less(k) for k in range(-5, 11)], **COMMON, sub="Opposite ends"),
    Fam("tp-pairs-greater", diff="Easy", variants=[pairs_greater(k) for k in range(-5, 11)], **COMMON, sub="Opposite ends"),
    Fam("tp-medium", diff="Medium", variants=MED, **{**COMMON, "companies": PROD + SVC[:2], "time": "O(n²) after sorting"}, sub="Sort + two pointers"),
    Fam("tp-hard", diff="Hard", variants=HARD, **{**COMMON, "companies": PROD, "time": "O(n³) for 4-sum, O(n log n) otherwise"}, sub="Sort + two pointers"),
    Fam("tp-adv", diff="Advanced", variants=ADV, **{**COMMON, "companies": PROD, "time": "O(n)"}, sub="Opposite ends"),
]
