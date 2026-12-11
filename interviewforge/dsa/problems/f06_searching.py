from _fam import Fam, arr, code, sarr

T = "Searching"
SVC = ["Infosys", "TCS", "Wipro", "Accenture", "Cognizant"]
PROD = ["Amazon", "Microsoft", "Google", "Flipkart", "Adobe"]


def s1(title, fn, st, body, brute, sub, ret="int", params=None, **kw):
    sig = ", ".join(p for p, _ in (params or [("nums", "")]))
    d = dict(title=title, fn=fn, statement=st, solution=code(f"def {fn}({sig}):", body), brute=f"def {fn}({sig}):\n    return {brute}\n", sub=sub, ret=ret, **kw)
    if params:
        d["params"] = params
    return d


def gen1(r, big, v):
    if v.get("sorted"):
        return (sarr(r, big, v.get("lo", -6), v.get("hi", 6), 0, 14, 300),)
    if v.get("pos"):
        return (arr(r, big, 1, v.get("hi", 20), 1, 10, 200),)
    return (arr(r, big, v.get("lo", -2), v.get("hi", 8), 0, 14, 300),)


def cases1(v):
    if v.get("sorted"):
        return [([],), ([0, 0, 0],), ([-3, -1, 0, 2, 2, 2, 5],), ([4],), ([1, 2, 3, 4, 5, 6],)]
    if v.get("pos"):
        return [([3, 6, 7, 11],), ([30, 11, 23, 4, 20],), ([1],), ([5, 5, 5, 5],)]
    return [([],), ([3, 1, 4, 1, 5],), ([0],), ([2, 2, 7, 2],)]


def last_index(k):
    return s1(f"Last Index of {k}", f"last_index_of_{k}", f"Return the index of the last occurrence of {k} in `nums`, or -1. Scan from the end.",
              f"for i in range(len(nums) - 1, -1, -1):\n    if nums[i] == {k}:\n        return i\nreturn -1", f"max([i for i, x in enumerate(nums) if x == {k}] or [-1])", "Sequential scan")


def all_indices(k):
    return s1(f"All Indices of {k}", f"indices_of_{k}", f"Return the list of indices where `nums` equals {k}.",
              f"out = []\nfor i in range(len(nums)):\n    if nums[i] == {k}:\n        out.append(i)\nreturn out", f"[i for i, x in enumerate(nums) if x == {k}]", "Sequential scan", "List[int]")


def first_greater(k):
    return s1(f"First Value Greater Than {k}", f"first_greater_than_{k}", f"Return the index of the first element strictly greater than {k}, or -1 (the array is not sorted).",
              f"for i, x in enumerate(nums):\n    if x > {k}:\n        return i\nreturn -1", f"next((i for i, x in enumerate(nums) if x > {k}), -1)", "Sequential scan")


BASIC = [last_index(k) for k in range(0, 7)] + [all_indices(k) for k in range(0, 6)] + [first_greater(k) for k in range(0, 7)]


def first_occ(k):
    return s1(f"First Occurrence of {k} in a Sorted Array", f"first_occurrence_{k}" if k >= 0 else f"first_occurrence_neg{-k}", f"`nums` is sorted. Return the index of the first {k}, or -1, in O(log n).",
              f"lo, hi = 0, len(nums)\nwhile lo < hi:\n    mid = (lo + hi) // 2\n    if nums[mid] < {k}:\n        lo = mid + 1\n    else:\n        hi = mid\nreturn lo if lo < len(nums) and nums[lo] == {k} else -1", f"nums.index({k}) if {k} in nums else -1", "Lower bound", sorted=True)


def last_occ(k):
    return s1(f"Last Occurrence of {k} in a Sorted Array", f"last_occurrence_{k}" if k >= 0 else f"last_occurrence_neg{-k}", f"`nums` is sorted. Return the index of the last {k}, or -1, in O(log n).",
              f"lo, hi = 0, len(nums)\nwhile lo < hi:\n    mid = (lo + hi) // 2\n    if nums[mid] <= {k}:\n        lo = mid + 1\n    else:\n        hi = mid\nreturn lo - 1 if lo > 0 and nums[lo - 1] == {k} else -1", f"len(nums) - 1 - nums[::-1].index({k}) if {k} in nums else -1", "Upper bound", sorted=True)


def count_sorted(k):
    return s1(f"Count of {k} in a Sorted Array", f"count_sorted_{k}" if k >= 0 else f"count_sorted_neg{-k}", f"`nums` is sorted. Return how many times {k} appears, using two binary searches.",
              f"def bound(strict):\n    lo, hi = 0, len(nums)\n    while lo < hi:\n        mid = (lo + hi) // 2\n        if nums[mid] < {k} or (not strict and nums[mid] == {k}):\n            lo = mid + 1\n        else:\n            hi = mid\n    return lo\nreturn bound(False) - bound(True)", f"nums.count({k})", "Upper bound", sorted=True)


EASY = [first_occ(k) for k in range(-3, 7)] + [last_occ(k) for k in range(-3, 7)] + [count_sorted(k) for k in range(-2, 7)] + [
    s1("Integer Square Root", "my_sqrt", "Return ⌊√x⌋ for x ≥ 0 using binary search (no math.sqrt).", "lo, hi = 0, x\nwhile lo < hi:\n    mid = (lo + hi + 1) // 2\n    if mid * mid <= x:\n        lo = mid\n    else:\n        hi = mid - 1\nreturn lo", "__import__('math').isqrt(x)", "Binary search on answer", params=[("x", "int")],
       gen=lambda r, big, v: (r.randint(0, 10**12 if big else 10**4),), cases=lambda v: [(0,), (1,), (8,), (16,), (2147395599,)]),
    s1("Is Perfect Square", "is_perfect_square", "Return True if x (≥ 1) is a perfect square, using binary search.", "lo, hi = 1, x\nwhile lo <= hi:\n    mid = (lo + hi) // 2\n    sq = mid * mid\n    if sq == x:\n        return True\n    if sq < x:\n        lo = mid + 1\n    else:\n        hi = mid - 1\nreturn False", "__import__('math').isqrt(x) ** 2 == x", "Binary search on answer", "bool", params=[("x", "int")],
       gen=lambda r, big, v: (r.choice([r.randint(1, 10**6), r.randint(1, 1000) ** 2]),), cases=lambda v: [(16,), (14,), (1,), (808201,)]),
    s1("Peak Index in a Mountain Array", "peak_index_in_mountain", "`nums` strictly increases then strictly decreases (len ≥ 3). Return the index of the peak in O(log n).", "lo, hi = 0, len(nums) - 1\nwhile lo < hi:\n    mid = (lo + hi) // 2\n    if nums[mid] < nums[mid + 1]:\n        lo = mid + 1\n    else:\n        hi = mid\nreturn lo", "nums.index(max(nums))", "Modified binary search", mountain=True),
]


def smallest_divisor(t):
    return s1(f"Smallest Divisor With Threshold {t}", f"smallest_divisor_{t}", f"Find the smallest positive divisor d such that the sum of ⌈x / d⌉ over `nums` is ≤ {t}. Guaranteed: len(nums) ≤ {t}.",
              f"lo, hi = 1, max(nums)\nwhile lo < hi:\n    mid = (lo + hi) // 2\n    if sum((x + mid - 1) // mid for x in nums) <= {t}:\n        hi = mid\n    else:\n        lo = mid + 1\nreturn lo", f"next(d for d in range(1, max(nums) + 1) if sum(-(-x // d) for x in nums) <= {t})", "Binary search on answer", pos=True, maxlen=t)


def koko(extra):
    return s1(f"Koko Eating Bananas With {extra} Spare Hour{'s' if extra != 1 else ''}", f"min_eating_speed_spare_{extra}", f"Piles of bananas are `nums`; Koko has h = len(nums) + {extra} hours and eats from one pile per hour at speed k (bananas/hour). Return the minimum integer k to finish all piles.",
              f"h = len(nums) + {extra}\nlo, hi = 1, max(nums)\nwhile lo < hi:\n    mid = (lo + hi) // 2\n    if sum((p + mid - 1) // mid for p in nums) <= h:\n        hi = mid\n    else:\n        lo = mid + 1\nreturn lo", f"next(k for k in range(1, max(nums) + 1) if sum(-(-p // k) for p in nums) <= len(nums) + {extra})", "Binary search on answer", pos=True, hi=30)


def ship(days):
    return s1(f"Capacity to Ship Packages Within {days} Day{'s' if days > 1 else ''}", f"ship_within_{days}_days", f"Packages with weights `nums` must ship in order within {days} day{'s' if days > 1 else ''}; each day loads consecutive packages up to the ship's capacity. Return the least capacity that works.",
              f"def days_needed(cap):\n    days, load = 1, 0\n    for w in nums:\n        if load + w > cap:\n            days += 1\n            load = 0\n        load += w\n    return days\nlo, hi = max(nums), sum(nums)\nwhile lo < hi:\n    mid = (lo + hi) // 2\n    if days_needed(mid) <= {days}:\n        hi = mid\n    else:\n        lo = mid + 1\nreturn lo",
              f"next(c for c in range(max(nums), sum(nums) + 1) if (lambda c: (lambda f: f(f, 0, 1, 0))(lambda f, i, d, load: d if i == len(nums) else (f(f, i + 1, d + 1, nums[i]) if load + nums[i] > c else f(f, i + 1, d, load + nums[i]))))(c) <= {days})", "Binary search on answer", pos=True, hi=15)


def kth_root(k):
    return s1(f"Integer {k}th Root", f"integer_root_{k}", f"Return the largest integer r with r^{k} ≤ x (x ≥ 0), using binary search.",
              f"lo, hi = 0, max(1, x)\nwhile lo < hi:\n    mid = (lo + hi + 1) // 2\n    if mid ** {k} <= x:\n        lo = mid\n    else:\n        hi = mid - 1\nreturn lo", f"next(r for r in range(x + 2) if (r + 1) ** {k} > x)", "Binary search on answer", params=[("x", "int")],
              gen=lambda r, big, v: (r.randint(0, 10**5),), cases=lambda v: [(0,), (1,), (2 ** v["k"],), (2 ** v["k"] - 1,), (100000,)], k=k)


MED = [smallest_divisor(t) for t in range(10, 18)] + [koko(e) for e in range(0, 11)] + [ship(d) for d in range(1, 9)] + [kth_root(k) for k in range(3, 8)] + [
    s1("Find Minimum in a Rotated Sorted Array", "find_min_rotated", "A sorted array of distinct values was rotated. Return its minimum in O(log n).", "lo, hi = 0, len(nums) - 1\nwhile lo < hi:\n    mid = (lo + hi) // 2\n    if nums[mid] > nums[hi]:\n        lo = mid + 1\n    else:\n        hi = mid\nreturn nums[lo]", "min(nums)", "Modified binary search", rotated=True),
    s1("Rotation Count of a Sorted Array", "rotation_count", "A sorted array of distinct values was rotated right k times. Return k (the index of the minimum) in O(log n).", "lo, hi = 0, len(nums) - 1\nwhile lo < hi:\n    mid = (lo + hi) // 2\n    if nums[mid] > nums[hi]:\n        lo = mid + 1\n    else:\n        hi = mid\nreturn lo", "nums.index(min(nums))", "Modified binary search", rotated=True),
    s1("Search in a Rotated Array With Duplicates", "search_rotated_dups", "A sorted array (duplicates allowed) was rotated. Return True if `target` is in it, using a modified binary search.",
       "lo, hi = 0, len(nums) - 1\nwhile lo <= hi:\n    mid = (lo + hi) // 2\n    if nums[mid] == target:\n        return True\n    if nums[lo] == nums[mid] == nums[hi]:\n        lo += 1\n        hi -= 1\n    elif nums[lo] <= nums[mid]:\n        if nums[lo] <= target < nums[mid]:\n            hi = mid - 1\n        else:\n            lo = mid + 1\n    else:\n        if nums[mid] < target <= nums[hi]:\n            lo = mid + 1\n        else:\n            hi = mid - 1\nreturn False", "target in nums", "Modified binary search", "bool", params=[("nums", "List[int]"), ("target", "int")], rotdup=True),
    s1("Single Element in a Sorted Array", "single_non_duplicate", "Every value appears exactly twice except one, and the array is sorted. Return the single value in O(log n).", "lo, hi = 0, len(nums) - 1\nwhile lo < hi:\n    mid = (lo + hi) // 2\n    if mid % 2:\n        mid -= 1\n    if nums[mid] == nums[mid + 1]:\n        lo = mid + 2\n    else:\n        hi = mid\nreturn nums[lo]", "next(x for x in nums if nums.count(x) == 1)", "Modified binary search", single=True),
    s1("Search a Row-Major Sorted Matrix", "search_matrix", "Each row is sorted and each row's first value is greater than the previous row's last. Return True if `target` is present, in O(log(m·n)).",
       "rows, cols = len(matrix), len(matrix[0])\nlo, hi = 0, rows * cols - 1\nwhile lo <= hi:\n    mid = (lo + hi) // 2\n    v = matrix[mid // cols][mid % cols]\n    if v == target:\n        return True\n    if v < target:\n        lo = mid + 1\n    else:\n        hi = mid - 1\nreturn False", "any(target in row for row in matrix)", "Matrix search", "bool", params=[("matrix", "List[List[int]]"), ("target", "int")], matrix="rowmajor"),
    s1("Search a Row- and Column-Sorted Matrix", "search_matrix_ii", "Rows are sorted left to right and columns top to bottom. Return True if `target` is present, starting from the top-right corner.",
       "r, c = 0, len(matrix[0]) - 1\nwhile r < len(matrix) and c >= 0:\n    v = matrix[r][c]\n    if v == target:\n        return True\n    if v > target:\n        c -= 1\n    else:\n        r += 1\nreturn False", "any(target in row for row in matrix)", "Matrix search", "bool", params=[("matrix", "List[List[int]]"), ("target", "int")], matrix="sorted2d"),
    s1("Count Negatives in a Sorted Matrix", "count_negatives", "Rows and columns are sorted in non-increasing order. Return the number of negative values in O(m + n).",
       "r, c = len(matrix) - 1, 0\ncount = 0\nwhile r >= 0 and c < len(matrix[0]):\n    if matrix[r][c] < 0:\n        count += len(matrix[0]) - c\n        r -= 1\n    else:\n        c += 1\nreturn count", "sum(1 for row in matrix for x in row if x < 0)", "Matrix search", params=[("matrix", "List[List[int]]")], matrix="desc"),
    s1("Find K Closest Elements", "find_closest_elements", "`nums` is sorted. Return the k values closest to x (ties go to the smaller value), sorted ascending, using binary search for the window start.",
       "lo, hi = 0, len(nums) - k\nwhile lo < hi:\n    mid = (lo + hi) // 2\n    if x - nums[mid] > nums[mid + k] - x:\n        lo = mid + 1\n    else:\n        hi = mid\nreturn nums[lo:lo + k]", "sorted(sorted(nums, key=lambda y: (abs(y - x), y))[:k])", "Lower bound", "List[int]", params=[("nums", "List[int]"), ("k", "int"), ("x", "int")], closest=True),
]


def split_array(k):
    return s1(f"Split Array Into {k} Parts Minimizing the Largest Sum", f"split_array_{k}", f"Split `nums` (non-negative, len ≥ {k}) into {k} non-empty contiguous parts so the largest part sum is as small as possible. Return that sum.",
              f"def parts(cap):\n    count, total = 1, 0\n    for x in nums:\n        if total + x > cap:\n            count += 1\n            total = 0\n        total += x\n    return count\nlo, hi = max(nums), sum(nums)\nwhile lo < hi:\n    mid = (lo + hi) // 2\n    if parts(mid) <= {k}:\n        hi = mid\n    else:\n        lo = mid + 1\nreturn lo",
              f"min(max(sum(nums[a:b]) for a, b in zip((0,) + c, c + (len(nums),))) for c in __import__('itertools').combinations(range(1, len(nums)), {k} - 1))", "Binary search on answer", minlen=k, lo=0, hi=12)


def bouquets(m):
    return s1(f"Minimum Days to Make {m} Bouquet{'s' if m > 1 else ''} of 2 Flowers", f"min_days_bouquets_{m}", f"Flower i blooms on day nums[i]. A bouquet needs 2 adjacent bloomed flowers. Return the minimum day on which you can make {m} bouquet{'s' if m > 1 else ''}, or -1.",
              f"if {m} * 2 > len(nums):\n    return -1\ndef can(day):\n    made = run = 0\n    for d in nums:\n        run = run + 1 if d <= day else 0\n        if run == 2:\n            made += 1\n            run = 0\n    return made >= {m}\nlo, hi = min(nums), max(nums)\nwhile lo < hi:\n    mid = (lo + hi) // 2\n    if can(mid):\n        hi = mid\n    else:\n        lo = mid + 1\nreturn lo",
              f"next((d for d in sorted(set(nums)) if (lambda day: (lambda f: f(f, 0))(lambda f, i: 0 if i >= len(nums) - 1 else (1 + f(f, i + 2) if nums[i] <= day and nums[i + 1] <= day else f(f, i + 1))))(d) >= {m}), -1)", "Binary search on answer", pos=True, hi=20)


def cows(k):
    return s1(f"Aggressive Cows: Place {k} Cows", f"max_min_distance_{k}_cows", f"`nums` are distinct stall positions (len ≥ {k}). Place {k} cows in stalls to maximise the minimum distance between any two. Return that distance.",
              f"a = sorted(nums)\ndef fits(d):\n    count, last = 1, a[0]\n    for x in a[1:]:\n        if x - last >= d:\n            count += 1\n            last = x\n    return count >= {k}\nlo, hi = 0, a[-1] - a[0]\nwhile lo < hi:\n    mid = (lo + hi + 1) // 2\n    if fits(mid):\n        lo = mid\n    else:\n        hi = mid - 1\nreturn lo",
              f"max(min(b - a for a, b in zip(c, c[1:])) for c in __import__('itertools').combinations(sorted(nums), {k}))", "Binary search on answer", cows=k)


def kth_pair_distance(k):
    return s1(f"{k}th Smallest Pair Distance", f"kth_pair_distance_{k}", f"Return the {k}-th smallest value of |nums[i] − nums[j]| over index pairs i < j (there are at least {k} pairs).",
              f"a = sorted(nums)\ndef pairs_within(d):\n    count = left = 0\n    for right in range(len(a)):\n        while a[right] - a[left] > d:\n            left += 1\n        count += right - left\n    return count\nlo, hi = 0, a[-1] - a[0]\nwhile lo < hi:\n    mid = (lo + hi) // 2\n    if pairs_within(mid) >= {k}:\n        hi = mid\n    else:\n        lo = mid + 1\nreturn lo",
              f"sorted(abs(nums[i] - nums[j]) for i in range(len(nums)) for j in range(i + 1, len(nums)))[{k} - 1]", "Binary search on answer", pairsmin=k)


def trips(t):
    return s1(f"Minimum Time to Complete {t} Trips", f"minimum_time_{t}_trips", f"Bus i takes nums[i] time per trip and runs continuously. Return the minimum time for all buses together to complete at least {t} trips.",
              f"lo, hi = 1, min(nums) * {t}\nwhile lo < hi:\n    mid = (lo + hi) // 2\n    if sum(mid // x for x in nums) >= {t}:\n        hi = mid\n    else:\n        lo = mid + 1\nreturn lo", f"next(T for T in range(1, min(nums) * {t} + 1) if sum(T // x for x in nums) >= {t})", "Binary search on answer", pos=True, hi=10)


HARD = [split_array(k) for k in range(1, 8)] + [bouquets(m) for m in range(1, 6)] + [cows(k) for k in range(2, 8)] + [kth_pair_distance(k) for k in range(1, 6)] + [trips(t) for t in range(1, 7)] + [
    s1("Kth Smallest Element in a Sorted Matrix", "kth_smallest_matrix", "Rows and columns are sorted ascending. Return the k-th smallest value (1-based) by binary searching on the value range.",
       "n = len(matrix)\ndef count_le(v):\n    count, c = 0, len(matrix[0]) - 1\n    for row in matrix:\n        while c >= 0 and row[c] > v:\n            c -= 1\n        count += c + 1\n    return count\nlo, hi = matrix[0][0], matrix[-1][-1]\nwhile lo < hi:\n    mid = (lo + hi) // 2\n    if count_le(mid) >= k:\n        hi = mid\n    else:\n        lo = mid + 1\nreturn lo", "sorted(x for row in matrix for x in row)[k - 1]", "Matrix search", params=[("matrix", "List[List[int]]"), ("k", "int")], matrix="sorted2d_k"),
    s1("Median of a Row-wise Sorted Matrix", "matrix_median", "Every row is sorted and the total number of cells is odd. Return the median value.",
       "import bisect\nlo = min(row[0] for row in matrix)\nhi = max(row[-1] for row in matrix)\nneed = (len(matrix) * len(matrix[0]) + 1) // 2\nwhile lo < hi:\n    mid = (lo + hi) // 2\n    if sum(bisect.bisect_right(row, mid) for row in matrix) >= need:\n        hi = mid\n    else:\n        lo = mid + 1\nreturn lo", "sorted(x for row in matrix for x in row)[len(matrix) * len(matrix[0]) // 2]", "Matrix search", params=[("matrix", "List[List[int]]")], matrix="rows_odd"),
]


def pages(k):
    return s1(f"Allocate Minimum Pages to {k} Students", f"allocate_pages_{k}", f"Books with page counts `nums` (len ≥ {k}) are given in order to {k} students; each gets a contiguous, non-empty block. Minimise the maximum pages any student reads; return it.",
              f"def students(cap):\n    count, total = 1, 0\n    for x in nums:\n        if total + x > cap:\n            count += 1\n            total = 0\n        total += x\n    return count\nlo, hi = max(nums), sum(nums)\nwhile lo < hi:\n    mid = (lo + hi) // 2\n    if students(mid) <= {k}:\n        hi = mid\n    else:\n        lo = mid + 1\nreturn lo",
              f"min(max(sum(nums[a:b]) for a, b in zip((0,) + c, c + (len(nums),))) for c in __import__('itertools').combinations(range(1, len(nums)), {k} - 1))", "Binary search on answer", minlen=k, lo=1, hi=60)


def run_computers(n):
    return s1(f"Maximum Running Time of {n} Computer{'s' if n > 1 else ''}", f"max_run_time_{n}", f"You have {n} computer{'s' if n > 1 else ''} and batteries with charges `nums` (len ≥ {n}); batteries can be swapped between computers at any integer minute. Return the maximum minutes all {n} computer{'s' if n > 1 else ''} can run simultaneously.",
              f"lo, hi = 0, sum(nums) // {n}\nwhile lo < hi:\n    mid = (lo + hi + 1) // 2\n    if sum(min(b, mid) for b in nums) >= mid * {n}:\n        lo = mid\n    else:\n        hi = mid - 1\nreturn lo", f"max(T for T in range(sum(nums) // {n} + 1) if sum(min(b, T) for b in nums) >= T * {n})", "Binary search on answer", minlen=n, lo=1, hi=12)


ADV = [pages(k) for k in range(1, 7)] + [run_computers(n) for n in range(1, 6)] + [
    s1("Kth Smallest in a Multiplication Table", "find_kth_number", "In the m×n multiplication table (cell (i, j) = i·j, 1-based), return the k-th smallest value.", "lo, hi = 1, m * n\nwhile lo < hi:\n    mid = (lo + hi) // 2\n    if sum(min(mid // i, n) for i in range(1, m + 1)) >= k:\n        hi = mid\n    else:\n        lo = mid + 1\nreturn lo", "sorted(i * j for i in range(1, m + 1) for j in range(1, n + 1))[k - 1]", "Binary search on answer",
       params=[("m", "int"), ("n", "int"), ("k", "int")], gen=lambda r, big, v: (lambda m, n: (m, n, r.randint(1, m * n)))(r.randint(1, 30), r.randint(1, 30)), cases=lambda v: [(3, 3, 5), (2, 3, 6), (1, 1, 1), (9, 9, 81)]),
    s1("Kth Smallest Pair Sum From Two Sorted Arrays", "kth_smallest_pair_sum", "Both arrays are sorted and non-empty. Return the k-th smallest value of a[i] + b[j] over all pairs.", "import bisect\nlo, hi = a[0] + b[0], a[-1] + b[-1]\nwhile lo < hi:\n    mid = (lo + hi) // 2\n    if sum(bisect.bisect_right(b, mid - x) for x in a) >= k:\n        hi = mid\n    else:\n        lo = mid + 1\nreturn lo", "sorted(x + y for x in a for y in b)[k - 1]", "Binary search on answer",
       params=[("a", "List[int]"), ("b", "List[int]"), ("k", "int")], gen=lambda r, big, v: (lambda x, y: (x, y, r.randint(1, len(x) * len(y))))(sarr(r, big, -20, 20, 1, 8, 40), sarr(r, big, -20, 20, 1, 8, 40)), cases=lambda v: [([1, 7, 11], [2, 4, 6], 3), ([1], [1], 1), ([-2, 0], [3, 3], 4)]),
]


def _gen(r, big, v):
    if v.get("mountain"):
        n = r.randint(3, 200 if big else 9)
        p = r.randint(1, n - 2)
        up = sorted(r.sample(range(0, 1000), p + 1))
        down = sorted(r.sample(range(0, up[-1]), n - p - 1), reverse=True) if up[-1] >= n - p - 1 else list(range(n - p - 2, -1, -1))
        return (up + down,)
    if v.get("rotated") or v.get("rotdup"):
        n = r.randint(1, 200 if big else 9)
        xs = sorted(r.sample(range(-500, 500), n)) if v.get("rotated") else sorted(r.randint(0, 4) for _ in range(n))
        k = r.randrange(n)
        xs = xs[k:] + xs[:k]
        return (xs,) if v.get("rotated") else (xs, r.randint(-1, 5))
    if v.get("single"):
        n = r.randint(0, 100 if big else 5)
        vals = sorted(r.sample(range(-50, 50), n + 1))
        s = r.choice(vals)
        return (sorted([x for x in vals if x != s] * 2 + [s]),)
    if v.get("matrix"):
        kind = v["matrix"]
        R, C = (r.randint(1, 12), r.randint(1, 12)) if big else (r.randint(1, 4), r.randint(1, 4))
        if kind == "rows_odd":
            R, C = 2 * r.randint(0, 3) + 1, 2 * r.randint(0, 3) + 1
            return ([sorted(r.randint(0, 20) for _ in range(C)) for _ in range(R)],)
        if kind == "rowmajor":
            vals = sorted(r.sample(range(-60, 60), R * C))
            return ([vals[i * C:(i + 1) * C] for i in range(R)], r.choice(vals + [999, -999]))
        base = [[i + j + r.randint(0, 1) for j in range(C)] for i in range(R)]
        for i in range(R):
            for j in range(C):
                base[i][j] = max(base[i][j], base[i - 1][j] if i else -99, base[i][j - 1] if j else -99)
        if kind == "desc":
            return ([[3 - x for x in row] for row in base],)
        if kind == "sorted2d_k":
            return (base, r.randint(1, R * C))
        return (base, r.randint(-1, R + C))
    if v.get("closest"):
        nums = sarr(r, big, -9, 9, 1, 10, 100)
        return (nums, r.randint(1, len(nums)), r.randint(-12, 12))
    if v.get("cows"):
        return (r.sample(range(0, 60), r.randint(v["cows"], v["cows"] + 5)),)
    if v.get("pairsmin"):
        k = v["pairsmin"]
        n = 2
        while n * (n - 1) // 2 < k:
            n += 1
        return (arr(r, False, 0, 20, n, n + 6),)
    if v.get("minlen"):
        return (arr(r, False, v.get("lo", 1), v.get("hi", 12), v["minlen"], v["minlen"] + 5),)
    if v.get("maxlen"):
        return (arr(r, False, 1, 40, 1, min(v["maxlen"], 12)),)
    return gen1(r, big, v)


def _cases(v):
    if v.get("mountain"):
        return [([0, 1, 0],), ([0, 2, 1, 0],), ([0, 10, 5, 2],), ([3, 4, 5, 1],)]
    if v.get("rotated"):
        return [([4, 5, 6, 7, 0, 1, 2],), ([11, 13, 15, 17],), ([1],), ([2, 1],)]
    if v.get("rotdup"):
        return [([2, 5, 6, 0, 0, 1, 2], 0), ([2, 5, 6, 0, 0, 1, 2], 3), ([1, 0, 1, 1, 1], 0), ([1], 2)]
    if v.get("single"):
        return [([1, 1, 2, 3, 3, 4, 4, 8, 8],), ([3, 3, 7, 7, 10, 11, 11],), ([5],)]
    if v.get("matrix") == "rowmajor":
        return [([[1, 3, 5, 7], [10, 11, 16, 20], [23, 30, 34, 60]], 3), ([[1, 3, 5, 7], [10, 11, 16, 20], [23, 30, 34, 60]], 13), ([[1]], 1)]
    if v.get("matrix") == "sorted2d":
        return [([[1, 4, 7], [2, 5, 8], [3, 6, 9]], 5), ([[1, 4, 7], [2, 5, 8], [3, 6, 9]], 10), ([[-5]], -5)]
    if v.get("matrix") == "desc":
        return [([[4, 3, 2, -1], [3, 2, 1, -1], [1, 1, -1, -2], [-1, -1, -2, -3]],), ([[3, 2], [1, 0]],), ([[-1]],)]
    if v.get("matrix") == "sorted2d_k":
        return [([[1, 5, 9], [10, 11, 13], [12, 13, 15]], 8), ([[-5]], 1), ([[1, 2], [1, 3]], 2)]
    if v.get("matrix") == "rows_odd":
        return [([[1, 3, 5], [2, 6, 9], [3, 6, 9]],), ([[7]],), ([[1, 1, 3, 3, 4]],)]
    if v.get("closest"):
        return [([1, 2, 3, 4, 5], 4, 3), ([1, 2, 3, 4, 5], 4, -1), ([1, 1, 2, 3], 2, 2)]
    if v.get("cows"):
        k = v["cows"]
        return [([1, 2, 4, 8, 9, 12, 15][: max(k, 5)],), (list(range(0, 3 * k, 3)),)]
    if v.get("pairsmin"):
        return [([1, 3, 1, 6, 2],), ([1, 6, 1, 4, 9],)]
    if v.get("minlen"):
        k = v["minlen"]
        return [([7, 2, 5, 10, 8] + [1] * max(0, k - 5),), ([1] * k,), (list(range(1, k + 3)),)]
    if v.get("maxlen"):
        return [([1, 2, 5, 9],), ([44, 22, 33, 11, 1],), ([1],)]
    return cases1(v)


COMMON = dict(topic=T, hint="If you can test a candidate answer in O(n) and the test is monotonic, binary search the answer space.",
              approach="Halve the search range each step using the sorted order (or a monotonic feasibility check); the brute force scans every candidate.", time="O(log n) per query / O(n log range)", space="O(1)",
              params=[("nums", "List[int]")], ret="int", gen=_gen, cases=_cases, companies=SVC)

FAMILIES = [
    Fam("srch-basic", diff="Basic", variants=BASIC, **{**COMMON, "time": "O(n)"}, sub="Sequential scan"),
    Fam("srch-easy", diff="Easy", variants=EASY, **COMMON, sub="Halving"),
    Fam("srch-medium", diff="Medium", variants=MED, **{**COMMON, "companies": PROD + SVC[:2]}, sub="Binary search on answer"),
    Fam("srch-hard", diff="Hard", variants=HARD, **{**COMMON, "companies": PROD}, sub="Binary search on answer"),
    Fam("srch-adv", diff="Advanced", variants=ADV, **{**COMMON, "companies": PROD}, sub="Binary search on answer"),
]
