from _fam import Fam, arr, code

T = "Sorting"
SVC = ["Infosys", "TCS", "Wipro", "Accenture", "Cognizant"]
PROD = ["Amazon", "Microsoft", "Google", "Flipkart", "Adobe"]


def s1(title, fn, st, body, brute, sub, ret="List[int]", params=None, **kw):
    sig = ", ".join(p for p, _ in (params or [("nums", "")]))
    d = dict(title=title, fn=fn, statement=st, solution=code(f"def {fn}({sig}):", body), brute=f"def {fn}({sig}):\n    return {brute}\n", sub=sub, ret=ret, **kw)
    if params:
        d["params"] = params
    return d


def gen1(r, big, v):
    return (arr(r, big, v.get("lo", -9), v.get("hi", 9), v.get("mn", 0), v.get("mx", 12), v.get("large", 300)),)


def cases1(v):
    lo, hi = v.get("lo", -9), v.get("hi", 9)
    base = [([],), ([hi],), ([3, 1, 2, 3, 1],), ([hi, lo, hi, lo],), (list(range(min(hi, 6), max(lo, 0) - 1, -1)),)]
    mn = v.get("mn", 0)
    return [c for c in base if len(c[0]) >= mn]


def counting_sort(k):
    return s1(f"Counting Sort for Values 0 to {k}", f"counting_sort_{k}", f"All values are integers in [0, {k}]. Sort ascending with a counting sort (no comparisons) and return the result.",
              f"count = [0] * ({k} + 1)\nfor x in nums:\n    count[x] += 1\nout = []\nfor v in range({k} + 1):\n    out.extend([v] * count[v])\nreturn out", "sorted(nums)", "Counting sort", lo=0, hi=k)


BASIC = [
    s1("Selection Sort", "selection_sort", "Sort ascending with selection sort: repeatedly swap the smallest remaining element into place. Return the array.", "n = len(nums)\nfor i in range(n):\n    m = i\n    for j in range(i + 1, n):\n        if nums[j] < nums[m]:\n            m = j\n    nums[i], nums[m] = nums[m], nums[i]\nreturn nums", "sorted(nums)", "Selection"),
    s1("Selection Sort Descending", "selection_sort_desc", "Sort in descending order with selection sort. Return the array.", "n = len(nums)\nfor i in range(n):\n    m = i\n    for j in range(i + 1, n):\n        if nums[j] > nums[m]:\n            m = j\n    nums[i], nums[m] = nums[m], nums[i]\nreturn nums", "sorted(nums, reverse=True)", "Selection"),
    s1("Insertion Sort Descending", "insertion_sort_desc", "Sort in descending order with insertion sort. Return the array.", "for i in range(1, len(nums)):\n    key = nums[i]\n    j = i - 1\n    while j >= 0 and nums[j] < key:\n        nums[j + 1] = nums[j]\n        j -= 1\n    nums[j + 1] = key\nreturn nums", "sorted(nums, reverse=True)", "Shifting"),
    s1("Bubble Sort Descending", "bubble_sort_desc", "Sort in descending order with bubble sort (adjacent swaps). Return the array.", "n = len(nums)\nfor end in range(n - 1, 0, -1):\n    for i in range(end):\n        if nums[i] < nums[i + 1]:\n            nums[i], nums[i + 1] = nums[i + 1], nums[i]\nreturn nums", "sorted(nums, reverse=True)", "Adjacent swaps"),
    s1("Count Bubble Sort Swaps", "bubble_swaps", "Return how many swaps bubble sort performs to sort `nums` ascending.", "swaps = 0\nn = len(nums)\nfor end in range(n - 1, 0, -1):\n    for i in range(end):\n        if nums[i] > nums[i + 1]:\n            nums[i], nums[i + 1] = nums[i + 1], nums[i]\n            swaps += 1\nreturn swaps", "sum(1 for i in range(len(nums)) for j in range(i + 1, len(nums)) if nums[i] > nums[j])", "Adjacent swaps", "int"),
    s1("Sort by Absolute Value", "sort_by_abs", "Sort by absolute value; when absolute values tie, the negative number comes first.", "return sorted(nums, key=lambda x: (abs(x), x))", "sorted(sorted(nums), key=abs)", "Custom comparator"),
    s1("Sort by Last Digit (Stable)", "sort_by_last_digit", "Sort non-negative numbers by their last decimal digit, keeping the original order for equal digits.", "return sorted(nums, key=lambda x: x % 10)", "[x for d in range(10) for x in nums if x % 10 == d]", "Custom comparator", lo=0, hi=99),
    s1("Odd Values Before Even Values", "odds_first_sorted", "Return the odd values in ascending order followed by the even values in ascending order.", "odds = sorted(x for x in nums if x % 2)\nevens = sorted(x for x in nums if x % 2 == 0)\nreturn odds + evens", "sorted(nums, key=lambda x: (x % 2 == 0, x))", "Custom comparator"),
    s1("Is Sorted in Descending Order", "is_sorted_desc", "Return True if `nums` is in non-increasing order.", "for i in range(1, len(nums)):\n    if nums[i] > nums[i - 1]:\n        return False\nreturn True", "nums == sorted(nums, reverse=True)", "Adjacent swaps", "bool"),
    s1("Sort Then Remove Duplicates", "sorted_unique", "Return the distinct values of `nums` in ascending order (sort first, then skip repeats).", "out = []\nfor x in sorted(nums):\n    if not out or out[-1] != x:\n        out.append(x)\nreturn out", "sorted(set(nums))", "Selection"),
    s1("Median After Sorting", "median_after_sort", "Sort and return the median of the non-empty array (the lower middle element when the length is even).", "a = sorted(nums)\nreturn a[(len(a) - 1) // 2]", "sorted(nums)[(len(nums) - 1) // 2]", "Selection", "int", mn=1),
    s1("Third Largest Distinct or Maximum", "third_max", "Return the third largest distinct value, or the maximum if there are fewer than three distinct values (non-empty input).", "vals = sorted(set(nums), reverse=True)\nreturn vals[2] if len(vals) >= 3 else vals[0]", "(lambda s: s[-3] if len(s) >= 3 else s[-1])(sorted(set(nums)))", "Selection", "int", mn=1),
] + [counting_sort(k) for k in range(3, 10)]


def mod_sort(k):
    return s1(f"Sort by Remainder Modulo {k} (Stable)", f"sort_by_mod_{k}", f"Sort non-negative numbers by x mod {k}, keeping the original order among equal remainders.", f"buckets = [[] for _ in range({k})]\nfor x in nums:\n    buckets[x % {k}].append(x)\nreturn [x for b in buckets for x in b]", f"sorted(nums, key=lambda x: x % {k})", "Counting sort", lo=0, hi=30)


def kth_smallest(k):
    return s1(f"Kth Smallest Value (k = {k})", f"kth_smallest_{k}", f"Return the {k}-th smallest element (counting duplicates), or None if there are fewer than {k} elements.", f"a = sorted(nums)\nreturn a[{k} - 1] if len(a) >= {k} else None", f"sorted(nums)[{k} - 1] if len(nums) >= {k} else None", "Selection", "Optional[int]")


def chunk_sort(k):
    return s1(f"Sort Each Block of {k}", f"sort_blocks_of_{k}", f"Split `nums` into consecutive blocks of {k} (the last may be shorter) and sort each block ascending in place. Return the array.", f"for i in range(0, len(nums), {k}):\n    nums[i:i + {k}] = sorted(nums[i:i + {k}])\nreturn nums", f"[x for i in range(0, len(nums), {k}) for x in sorted(nums[i:i + {k}])]", "Selection")


def ice_cream(c):
    return s1(f"Maximum Ice Cream Bars With {c} Coins", f"max_ice_cream_{c}", f"`nums` are bar prices. With {c} coins, return the maximum number of bars you can buy. Use counting sort on prices.", f"if not nums:\n    return 0\ncount = [0] * (max(nums) + 1)\nfor p in nums:\n    count[p] += 1\ncoins, bars = {c}, 0\nfor p in range(1, len(count)):\n    take = min(count[p], coins // p)\n    bars += take\n    coins -= take * p\nreturn bars",
              f"max([k for k in range(len(nums) + 1) if sum(sorted(nums)[:k]) <= {c}])", "Counting sort", "int", lo=1, hi=9)


EASY = [
    s1("Sort by Frequency Then Value", "sort_by_frequency", "Sort by increasing frequency; for equal frequency put the larger value first.", "from collections import Counter\nc = Counter(nums)\nreturn sorted(nums, key=lambda x: (c[x], -x))", "sorted(nums, key=lambda x: (nums.count(x), -x))", "Custom comparator"),
    s1("Sort by Number of 1 Bits", "sort_by_bits", "Sort non-negative integers by the number of 1 bits, then by value.", "return sorted(nums, key=lambda x: (bin(x).count('1'), x))", "sorted(sorted(nums), key=lambda x: sum(x >> i & 1 for i in range(32)))", "Custom comparator", lo=0, hi=64),
    s1("Sort by Digit Sum", "sort_by_digit_sum", "Sort non-negative integers by the sum of their digits, then by value.", "return sorted(nums, key=lambda x: (sum(int(d) for d in str(x)), x))", "sorted(sorted(nums), key=lambda x: sum(map(int, str(x))))", "Custom comparator", lo=0, hi=200),
    s1("Height Checker", "height_checker", "Return how many indices differ between `nums` and `nums` sorted ascending.", "expected = sorted(nums)\nreturn sum(1 for a, b in zip(nums, expected) if a != b)", "sum(a != b for a, b in zip(nums, sorted(nums)))", "Selection", "int"),
    s1("Minimum Absolute Difference Pairs", "minimum_abs_difference", "Return all pairs [a, b] (a < b) of elements with the minimum absolute difference, sorted ascending. Values are distinct.", "a = sorted(nums)\nif len(a) < 2:\n    return []\nd = min(a[i + 1] - a[i] for i in range(len(a) - 1))\nreturn [[a[i], a[i + 1]] for i in range(len(a) - 1) if a[i + 1] - a[i] == d]", "(lambda a: [[x, y] for x in a for y in a if x < y and y - x == min([q - p for p in a for q in a if q > p] or [0])])(sorted(set(nums)))", "Selection", "List[List[int]]", distinct=True),
    s1("Largest Perimeter Triangle", "largest_perimeter", "Return the largest perimeter of a triangle with non-zero area formed by three of the lengths, or 0.", "a = sorted(nums, reverse=True)\nfor i in range(len(a) - 2):\n    if a[i] < a[i + 1] + a[i + 2]:\n        return a[i] + a[i + 1] + a[i + 2]\nreturn 0", "max([x + y + z for x, y, z in __import__('itertools').combinations(nums, 3) if x + y > z and x + z > y and y + z > x] or [0])", "Selection", "int", lo=1, hi=12),
    s1("Array Partition: Maximize Sum of Minimums", "array_pair_sum", "Group the even-length array into pairs to maximise the sum of the smaller element of each pair. Return that sum.", "return sum(sorted(nums)[::2])", "max(sum(min(p[i], p[i + 1]) for i in range(0, len(p), 2)) for p in __import__('itertools').permutations(nums))", "Selection", "int", even=True),
    s1("Maximum Product of Two Elements Minus One", "max_product_minus_one", "Return the maximum (nums[i] − 1) × (nums[j] − 1) over i ≠ j (len ≥ 2, values ≥ 1).", "a = sorted(nums)\nreturn (a[-1] - 1) * (a[-2] - 1)", "max((nums[i] - 1) * (nums[j] - 1) for i in range(len(nums)) for j in range(len(nums)) if i != j)", "Selection", "int", lo=1, hi=20, mn=2),
    s1("Rank Transform of an Array", "rank_transform", "Replace each element by its rank: 1 for the smallest distinct value, 2 for the next, and so on.", "rank = {v: i + 1 for i, v in enumerate(sorted(set(nums)))}\nreturn [rank[x] for x in nums]", "[sorted(set(nums)).index(x) + 1 for x in nums]", "Counting sort"),
    s1("Minimum Moves to Seat Everyone", "min_moves_to_seat", "`nums` lists seats followed by students: the first half are seat positions, the second half student positions. Moving one student one step costs 1. Return the minimum total moves.", "n = len(nums) // 2\nseats, students = sorted(nums[:n]), sorted(nums[n:])\nreturn sum(abs(a - b) for a, b in zip(seats, students))", "(lambda n: min(sum(abs(a - b) for a, b in zip(nums[:n], p)) for p in __import__('itertools').permutations(nums[n:])))(len(nums) // 2)", "Selection", "int", even=True, lo=0, hi=9),
    s1("Sort Array by Increasing Frequency", "frequency_then_desc", "Sort so that values with lower frequency come first; ties are broken by smaller value first.", "from collections import Counter\nc = Counter(nums)\nreturn sorted(nums, key=lambda x: (c[x], x))", "sorted(nums, key=lambda x: (nums.count(x), x))", "Custom comparator"),
    s1("Two Smallest Elements", "two_smallest", "Return the two smallest values in ascending order (duplicates allowed, len ≥ 2).", "a = sorted(nums)\nreturn a[:2]", "sorted(nums)[:2]", "Selection", mn=2),
    s1("Sort the Matrix Diagonally", "diagonal_sort", "Sort every top-left to bottom-right diagonal of the matrix ascending. Return the matrix.", "from collections import defaultdict\nd = defaultdict(list)\nfor i, row in enumerate(matrix):\n    for j, x in enumerate(row):\n        d[i - j].append(x)\nfor k in d:\n    d[k].sort(reverse=True)\nreturn [[d[i - j].pop() for j in range(len(row))] for i, row in enumerate(matrix)]",
       "[[sorted(matrix[i - t][j - t] for t in range(-min(len(matrix) - 1 - i, len(matrix[0]) - 1 - j), min(i, j) + 1))[min(i, j)] for j in range(len(matrix[0]))] for i in range(len(matrix))]", "Custom comparator", "List[List[int]]", params=[("matrix", "List[List[int]]")], matrix=True),
] + [mod_sort(k) for k in range(2, 8)] + [kth_smallest(k) for k in range(1, 7)] + [chunk_sort(k) for k in range(2, 6)] + [ice_cream(c) for c in range(5, 13)]


def quickselect(k):
    return s1(f"Kth Largest via Quickselect (k = {k})", f"quickselect_kth_largest_{k}", f"Return the {k}-th largest element (len ≥ {k}) using quickselect partitioning (average O(n)).",
              f"import random\na = list(nums)\ntarget = len(a) - {k}\nlo, hi = 0, len(a) - 1\nwhile True:\n    p = random.randint(lo, hi)\n    a[p], a[hi] = a[hi], a[p]\n    store = lo\n    for i in range(lo, hi):\n        if a[i] < a[hi]:\n            a[i], a[store] = a[store], a[i]\n            store += 1\n    a[store], a[hi] = a[hi], a[store]\n    if store == target:\n        return a[store]\n    if store < target:\n        lo = store + 1\n    else:\n        hi = store - 1",
              f"sorted(nums)[-{k}]", "Partitioning", "int", mn=k)


def nearly_sorted(k):
    return s1(f"Sort a Nearly Sorted Array (Distance {k})", f"sort_nearly_sorted_{k}", f"Every element is at most {k} positions away from its sorted position. Sort it in O(n log {k}) with a min-heap of size {k + 1}.",
              f"import heapq\nheap = []\nout = []\nfor x in nums:\n    heapq.heappush(heap, x)\n    if len(heap) > {k}:\n        out.append(heapq.heappop(heap))\nwhile heap:\n    out.append(heapq.heappop(heap))\nreturn out", "sorted(nums)", "Shifting", nearly=k)


def bucket_sort(k):
    return s1(f"Bucket Sort With {k} Buckets", f"bucket_sort_{k}", f"Sort values in [0, 99] by distributing them into {k} equal-width buckets, sorting each bucket with insertion sort, and concatenating.",
              f"buckets = [[] for _ in range({k})]\nfor x in nums:\n    buckets[x * {k} // 100].append(x)\nout = []\nfor b in buckets:\n    for i in range(1, len(b)):\n        key, j = b[i], i - 1\n        while j >= 0 and b[j] > key:\n            b[j + 1] = b[j]\n            j -= 1\n        b[j + 1] = key\n    out.extend(b)\nreturn out", "sorted(nums)", "Counting sort", lo=0, hi=99)


MED = [
    s1("Largest Number From Digits Arrangement", "largest_number", "Arrange the non-negative integers to form the largest number. Return it as a string (no leading zeros except '0').", "from functools import cmp_to_key\nstrs = [str(x) for x in nums]\nstrs.sort(key=cmp_to_key(lambda a, b: (b + a > a + b) - (b + a < a + b)))\nresult = ''.join(strs).lstrip('0')\nreturn result or '0'", "max((''.join(map(str, p)) for p in __import__('itertools').permutations(nums)), key=int).lstrip('0') or '0'", "Custom comparator", "str", lo=0, hi=40, mx=6, large=6, mn=1),
    s1("H-Index", "h_index", "`nums` are citation counts. Return the largest h such that at least h papers have ≥ h citations.", "a = sorted(nums, reverse=True)\nh = 0\nwhile h < len(a) and a[h] > h:\n    h += 1\nreturn h", "max(h for h in range(len(nums) + 1) if sum(1 for c in nums if c >= h) >= h)", "Selection", "int", lo=0, hi=10),
    s1("Car Fleet", "car_fleet", "Cars are given as `nums` = [position, speed] pairs flattened is awkward, so here cars[i] = [position, speed] and target is 20. Cars can't pass; a faster car catching up joins the fleet. Return the number of fleets that arrive.", "stack = []\nfor pos, speed in sorted(cars, reverse=True):\n    t = (20 - pos) / speed\n    if not stack or t > stack[-1]:\n        stack.append(t)\nreturn len(stack)",
       "0", "Custom comparator", "int", params=[("cars", "List[List[int]]")], cars=True),
    s1("Bottom-Up Merge Sort", "merge_sort_bottom_up", "Sort ascending with an iterative (bottom-up) merge sort: merge runs of width 1, 2, 4, … Return the array.", "a = list(nums)\nwidth = 1\nwhile width < len(a):\n    out = []\n    for i in range(0, len(a), 2 * width):\n        left, right = a[i:i + width], a[i + width:i + 2 * width]\n        p = q = 0\n        while p < len(left) and q < len(right):\n            if left[p] <= right[q]:\n                out.append(left[p])\n                p += 1\n            else:\n                out.append(right[q])\n                q += 1\n        out += left[p:] + right[q:]\n    a = out\n    width *= 2\nreturn a", "sorted(nums)", "Divide and conquer"),
    s1("Heap Sort", "heap_sort", "Sort ascending with an in-place heap sort (build a max-heap, then repeatedly move the max to the end). Return the array.", "def sift(i, n):\n    while True:\n        big, l, r = i, 2 * i + 1, 2 * i + 2\n        if l < n and nums[l] > nums[big]:\n            big = l\n        if r < n and nums[r] > nums[big]:\n            big = r\n        if big == i:\n            return\n        nums[i], nums[big] = nums[big], nums[i]\n        i = big\nn = len(nums)\nfor i in range(n // 2 - 1, -1, -1):\n    sift(i, n)\nfor end in range(n - 1, 0, -1):\n    nums[0], nums[end] = nums[end], nums[0]\n    sift(0, end)\nreturn nums", "sorted(nums)", "Selection"),
    s1("Radix Sort", "radix_sort", "Sort non-negative integers with LSD radix sort (base 10, stable buckets per digit). Return the result.", "if not nums:\n    return []\na = list(nums)\nexp = 1\nwhile max(a) // exp:\n    buckets = [[] for _ in range(10)]\n    for x in a:\n        buckets[x // exp % 10].append(x)\n    a = [x for b in buckets for x in b]\n    exp *= 10\nreturn a", "sorted(nums)", "Counting sort", lo=0, hi=9999),
    s1("Shell Sort", "shell_sort", "Sort ascending with Shell sort using gaps n/2, n/4, …, 1 (gapped insertion sort). Return the array.", "gap = len(nums) // 2\nwhile gap:\n    for i in range(gap, len(nums)):\n        key, j = nums[i], i\n        while j >= gap and nums[j - gap] > key:\n            nums[j] = nums[j - gap]\n            j -= gap\n        nums[j] = key\n    gap //= 2\nreturn nums", "sorted(nums)", "Shifting"),
    dict(title="Custom Sort String", fn="custom_sort_string", params=[("order", "str"), ("s", "str")], ret="str", sub="Custom comparator", statement="`order` has distinct letters. Rearrange `s` so letters appear in the same relative order as in `order`; letters not in `order` go last, in their original order.",
         solution=code("def custom_sort_string(order, s):", "rank = {c: i for i, c in enumerate(order)}\nreturn ''.join(sorted(s, key=lambda c: rank.get(c, len(order))))"), brute="def custom_sort_string(order, s):\n    return ''.join(c for o in order for c in s if c == o) + ''.join(c for c in s if c not in order)\n",
         gen=lambda r, big, v: ("".join(r.sample("abcdef", r.randint(0, 6))), "".join(r.choice("abcdefgh") for _ in range(r.randint(0, 60 if big else 10)))), cases=lambda v: [("cba", "abcd"), ("", "xyz"), ("bcafg", "abcd"), ("a", "")]),
    s1("Minimum Increments to Make Array Unique", "min_increment_unique", "In one move you increment any element by 1. Return the minimum moves to make all values distinct.", "moves = 0\nneed = None\nfor x in sorted(nums):\n    if need is not None and x < need:\n        moves += need - x\n        need += 1\n    else:\n        need = x + 1\nreturn moves", "(lambda a: sum(b - x for b, x in zip((lambda f: f(f, a, []))(lambda f, rest, out: out if not rest else f(f, rest[1:], out + [max(rest[0], out[-1] + 1 if out else rest[0])])), a)))(sorted(nums))", "Selection", "int", lo=0, hi=6),
] + [quickselect(k) for k in range(1, 11)] + [nearly_sorted(k) for k in range(1, 10)] + [bucket_sort(k) for k in range(2, 11)]


def reverse_pairs(k):
    return s1(f"Count Reverse Pairs With Factor {k}", f"reverse_pairs_{k}", f"Return the number of index pairs i < j with nums[i] > {k} × nums[j]. Use merge sort to count in O(n log n).",
              f"def sort(a):\n    if len(a) <= 1:\n        return a, 0\n    mid = len(a) // 2\n    left, x = sort(a[:mid])\n    right, y = sort(a[mid:])\n    count = x + y\n    j = 0\n    for v in left:\n        while j < len(right) and v > {k} * right[j]:\n            j += 1\n        count += j\n    return sorted(left + right), count\nreturn sort(list(nums))[1]",
              f"sum(1 for i in range(len(nums)) for j in range(i + 1, len(nums)) if nums[i] > {k} * nums[j])", "Merge sort counting", "int")


def leq_d(d):
    return s1(f"Count Pairs With nums[i] − nums[j] ≤ {d}", f"pairs_diff_at_most_{d}", f"Return the number of index pairs i < j with nums[i] − nums[j] ≤ {d}. Count with merge sort.",
              f"def sort(a):\n    if len(a) <= 1:\n        return a, 0\n    mid = len(a) // 2\n    left, x = sort(a[:mid])\n    right, y = sort(a[mid:])\n    count = x + y\n    j = 0\n    for v in left:  # pairs with right value >= v - {d}\n        while j < len(right) and right[j] < v - {d}:\n            j += 1\n        count += len(right) - j\n    return sorted(left + right), count\nreturn sort(list(nums))[1]",
              f"sum(1 for i in range(len(nums)) for j in range(i + 1, len(nums)) if nums[i] - nums[j] <= {d})", "Merge sort counting", "int")


def merge_chunks(k):
    return dict(title=f"Merge {k} Sorted Runs", fn=f"merge_{k}_runs", params=[("runs", "List[List[int]]")], ret="List[int]", sub="Divide and conquer",
                statement=f"`runs` holds {k} sorted lists. Merge them into one sorted list by merging pairs of runs repeatedly (divide and conquer).",
                solution=code(f"def merge_{k}_runs(runs):", "def merge(a, b):\n    out, i, j = [], 0, 0\n    while i < len(a) and j < len(b):\n        if a[i] <= b[j]:\n            out.append(a[i])\n            i += 1\n        else:\n            out.append(b[j])\n            j += 1\n    return out + a[i:] + b[j:]\nwhile len(runs) > 1:\n    runs = [merge(runs[i], runs[i + 1]) if i + 1 < len(runs) else runs[i] for i in range(0, len(runs), 2)]\nreturn runs[0] if runs else []"),
                brute=f"def merge_{k}_runs(runs):\n    return sorted(x for r in runs for x in r)\n",
                gen=lambda r, big, v: ([sorted(arr(r, big, -20, 20, 0, 5, 50)) for _ in range(v["k"])],), cases=lambda v: [([[1, 4], [2, 3]] + [[]] * (v["k"] - 2),), ([[]] * v["k"],), ([[5]] * v["k"],)], k=k)


def far_inversions(d):
    return s1(f"Count Inversions At Least {d} Apart", f"far_inversions_{d}", f"Return the number of index pairs i < j with j − i ≥ {d} and nums[i] > nums[j].",
              f"import bisect\nseen = []\ncount = 0\nfor j in range({d}, len(nums)):\n    bisect.insort(seen, nums[j - {d}])\n    count += len(seen) - bisect.bisect_right(seen, nums[j])\nreturn count",
              f"sum(1 for i in range(len(nums)) for j in range(i + {d}, len(nums)) if nums[i] > nums[j])", "Merge sort counting", "int")


HARD = [reverse_pairs(k) for k in range(1, 7)] + [leq_d(d) for d in range(0, 6)] + [merge_chunks(k) for k in range(2, 8)] + [far_inversions(d) for d in range(1, 6)] + [
    s1("Pancake Flips Count", "pancake_flip_count", "Sort with pancake flips (reverse a prefix): for size n down to 2, flip the largest of the first `size` to the front (if needed) and then to position size − 1 (if needed). Values are distinct. Return the number of flips made.", "a = list(nums)\nflips = 0\nfor size in range(len(a), 1, -1):\n    m = a.index(max(a[:size]))\n    if m == size - 1:\n        continue\n    if m != 0:\n        a[:m + 1] = a[:m + 1][::-1]\n        flips += 1\n    a[:size] = a[:size][::-1]\n    flips += 1\nreturn flips",
       "(lambda a: sum((a.index(max(a[:s])) != s - 1) * (1 + (a.index(max(a[:s])) != 0)) + (a.__setitem__(slice(0, s), sorted(a[:s][:a.index(max(a[:s]))] + a[:s][a.index(max(a[:s])) + 1:], key=lambda _: 0) and False) or 0) for s in range(len(a), 1, -1)))(list(nums)) if False else _pancake(nums)", "Shifting", "int", distinct=True),
    s1("Global and Local Inversions", "is_ideal_permutation", "`nums` is a permutation of 0..n−1. Return True if the number of inversions equals the number of local inversions (nums[i] > nums[i+1]).", "return all(abs(x - i) <= 1 for i, x in enumerate(nums))", "sum(1 for i in range(len(nums)) for j in range(i + 1, len(nums)) if nums[i] > nums[j]) == sum(1 for i in range(len(nums) - 1) if nums[i] > nums[i + 1])", "Merge sort counting", "bool", perm=True),
    s1("Sort Integers by Power Value", "sort_by_power", "The power of x is the number of Collatz steps to reach 1 (x → x/2 if even, 3x + 1 if odd). Sort the positive integers by power, then by value.", "from functools import lru_cache\n@lru_cache(None)\ndef power(x):\n    return 0 if x == 1 else 1 + power(x // 2 if x % 2 == 0 else 3 * x + 1)\nreturn sorted(nums, key=lambda x: (power(x), x))", "sorted(sorted(nums), key=lambda x: (lambda f: f(f, x))(lambda f, y: 0 if y == 1 else 1 + f(f, y // 2 if y % 2 == 0 else 3 * y + 1)))", "Custom comparator", lo=1, hi=200),
    s1("Maximum Width Ramp", "max_width_ramp", "A ramp is a pair i < j with nums[i] ≤ nums[j]; its width is j − i. Return the maximum width, or 0.", "order = sorted(range(len(nums)), key=lambda i: (nums[i], i))\nbest = 0\nlow = len(nums)\nfor i in order:\n    best = max(best, i - low)\n    low = min(low, i)\nreturn best", "max([j - i for i in range(len(nums)) for j in range(i, len(nums)) if nums[i] <= nums[j]] or [0])", "Custom comparator", "int"),
    dict(title="Russian Doll Envelopes", fn="max_envelopes", params=[("envelopes", "List[List[int]]")], sub="Custom comparator", statement="An envelope [w, h] fits into another if both its width and height are strictly smaller. Return the maximum number of envelopes you can nest.",
         solution=code("def max_envelopes(envelopes):", "import bisect\nenv = sorted(envelopes, key=lambda e: (e[0], -e[1]))\ntails = []\nfor _, h in env:\n    i = bisect.bisect_left(tails, h)\n    if i == len(tails):\n        tails.append(h)\n    else:\n        tails[i] = h\nreturn len(tails)"),
         brute="def max_envelopes(envelopes):\n    e = sorted(envelopes)\n    best = [1] * len(e)\n    for i in range(len(e)):\n        for j in range(i):\n            if e[j][0] < e[i][0] and e[j][1] < e[i][1]:\n                best[i] = max(best[i], best[j] + 1)\n    return max(best, default=0)\n",
         gen=lambda r, big, v: ([[r.randint(1, 9), r.randint(1, 9)] for _ in range(r.randint(0, 150 if big else 8))],), cases=lambda v: [([[5, 4], [6, 4], [6, 7], [2, 3]],), ([[1, 1], [1, 1]],), ([],)]),
    s1("Minimum Cost to Make Array Equal (Weighted)", "min_cost_equal_weighted", "nums[i] = [value, cost]. Changing a value by 1 costs `cost`. Return the minimum total cost to make all values equal (choose the weighted median).", "pairs = sorted(nums)\ntotal = sum(c for _, c in pairs)\nacc = 0\nfor v, c in pairs:\n    acc += c\n    if acc * 2 >= total:\n        target = v\n        break\nreturn sum(abs(v - target) * c for v, c in pairs)", "min(sum(abs(v - t) * c for v, c in nums) for t in range(min(v for v, _ in nums), max(v for v, _ in nums) + 1))", "Selection", "int", params=[("nums", "List[List[int]]")], weighted=True),
]


def _pancake(nums):
    a = list(nums)
    flips = 0
    for size in range(len(a), 1, -1):
        m = a.index(max(a[:size]))
        if m == size - 1:
            continue
        flips += (m != 0) + 1
        a[: m + 1] = a[: m + 1][::-1]
        a[:size] = a[:size][::-1]
    return flips


def inv_at_least(k):
    return s1(f"Count Inversions With Gap At Least {k}", f"inversions_gap_{k}", f"Return the number of index pairs i < j with nums[i] − nums[j] ≥ {k}. Count them with merge sort in O(n log n).",
              f"def sort(a):\n    if len(a) <= 1:\n        return a, 0\n    mid = len(a) // 2\n    left, x = sort(a[:mid])\n    right, y = sort(a[mid:])\n    count = x + y\n    j = 0\n    for v in left:\n        while j < len(right) and right[j] <= v - {k}:\n            j += 1\n        count += j\n    return sorted(left + right), count\nreturn sort(list(nums))[1]",
              f"sum(1 for i in range(len(nums)) for j in range(i + 1, len(nums)) if nums[i] - nums[j] >= {k})", "Merge sort counting", "int")


ADV = [inv_at_least(k) for k in range(1, 10)] + [
    s1("Count Decreasing Triplets", "count_decreasing_triplets", "Return the number of index triplets i < j < k with nums[i] > nums[j] > nums[k], in O(n log n).", "import bisect\nn = len(nums)\nleft_greater = []\nseen = []\nfor x in nums:\n    left_greater.append(len(seen) - bisect.bisect_right(seen, x))\n    bisect.insort(seen, x)\nright_smaller = [0] * n\nseen = []\nfor i in range(n - 1, -1, -1):\n    right_smaller[i] = bisect.bisect_left(seen, nums[i])\n    bisect.insort(seen, nums[i])\nreturn sum(a * b for a, b in zip(left_greater, right_smaller))", "sum(1 for a, b, c in __import__('itertools').combinations(nums, 3) if a > b > c)", "Merge sort counting", "int"),
    s1("Count Increasing Triplets", "count_increasing_triplets", "Return the number of index triplets i < j < k with nums[i] < nums[j] < nums[k], in O(n log n).", "import bisect\nn = len(nums)\nleft_smaller = []\nseen = []\nfor x in nums:\n    left_smaller.append(bisect.bisect_left(seen, x))\n    bisect.insort(seen, x)\nright_greater = [0] * n\nseen = []\nfor i in range(n - 1, -1, -1):\n    right_greater[i] = len(seen) - bisect.bisect_right(seen, nums[i])\n    bisect.insort(seen, nums[i])\nreturn sum(a * b for a, b in zip(left_smaller, right_greater))", "sum(1 for a, b, c in __import__('itertools').combinations(nums, 3) if a < b < c)", "Merge sort counting", "int"),
    s1("Weighted Inversion Sum", "weighted_inversion_sum", "Return the sum of nums[i] − nums[j] over all inversions (i < j, nums[i] > nums[j]).", "def sort(a):\n    if len(a) <= 1:\n        return a, 0\n    mid = len(a) // 2\n    left, x = sort(a[:mid])\n    right, y = sort(a[mid:])\n    total = x + y\n    j = 0\n    prefix = 0\n    for v in left:\n        while j < len(right) and right[j] < v:\n            prefix += right[j]\n            j += 1\n        total += v * j - prefix\n    return sorted(left + right), total\nreturn sort(list(nums))[1]", "sum(nums[i] - nums[j] for i in range(len(nums)) for j in range(i + 1, len(nums)) if nums[i] > nums[j])", "Merge sort counting", "int"),
    s1("Minimum Cost to Sort With Weighted Swaps", "min_cost_sort_swaps", "Values are distinct; swapping two elements costs the sum of their values. Return the minimum total cost to sort ascending (cycle decomposition, using the global minimum as a helper when cheaper).",
       "pos = {v: i for i, v in enumerate(sorted(nums))}\nseen = [False] * len(nums)\nglobal_min = min(nums) if nums else 0\ncost = 0\nfor i in range(len(nums)):\n    if seen[i] or pos[nums[i]] == i:\n        continue\n    cycle = []\n    j = i\n    while not seen[j]:\n        seen[j] = True\n        cycle.append(nums[j])\n        j = pos[nums[j]]\n    s, m, L = sum(cycle), min(cycle), len(cycle)\n    cost += min(s + (L - 2) * m, s + m + (L + 1) * global_min)\nreturn cost",
       "(lambda start: (lambda goal: (lambda heapq: (lambda dist, pq: _dijkstra(dist, pq, goal, heapq))({start: 0}, [(0, start)]))(__import__('heapq')))(tuple(sorted(start))))(tuple(nums))", "Selection", "int", distinct=True, small=True, lo=1, hi=9),
]


def _dijkstra(dist, pq, goal, heapq):
    while pq:
        d, s = heapq.heappop(pq)
        if s == goal:
            return d
        if d > dist[s]:
            continue
        for i in range(len(s)):
            for j in range(i + 1, len(s)):
                t = list(s)
                t[i], t[j] = t[j], t[i]
                t = tuple(t)
                nd = d + s[i] + s[j]
                if nd < dist.get(t, 1 << 60):
                    dist[t] = nd
                    heapq.heappush(pq, (nd, t))
    return 0


def _gen(r, big, v):
    if v.get("nearly"):
        k = v["nearly"]
        n = 200 if big else r.randint(0, 10)
        a = sorted(arr(r, False, -20, 20, n, n))
        for i in range(0, n - 1):
            j = min(n - 1, i + r.randint(0, k))
            if all(abs(t - p) <= k for t, p in [(i, j)]):
                pass
        # build by swapping within blocks of size k+1 so displacement <= k
        out = []
        for i in range(0, n, k + 1):
            block = a[i:i + k + 1]
            r.shuffle(block)
            out += block
        return (out,)
    if v.get("even"):
        n = 2 * r.randint(1, 3)
        return ([r.randint(v.get("lo", -5), v.get("hi", 9)) for _ in range(n)],)
    if v.get("distinct"):
        n = r.randint(1, 6 if v.get("small") else 9)
        return (r.sample(range(v.get("lo", -30), v.get("hi", 30) + 1), n),) if v.get("small") else (r.sample(range(-30, 30), n),)
    if v.get("perm"):
        n = r.randint(1, 9)
        a = list(range(n))
        if r.random() < 0.5:
            for i in range(0, n - 1, 2):
                if r.random() < 0.5:
                    a[i], a[i + 1] = a[i + 1], a[i]
        else:
            r.shuffle(a)
        return (a,)
    if v.get("matrix"):
        R, C = r.randint(1, 5), r.randint(1, 5)
        return ([[r.randint(1, 9) for _ in range(C)] for _ in range(R)],)
    if v.get("cars"):
        n = r.randint(0, 7)
        pos = r.sample(range(0, 20), n)
        return ([[p, r.randint(1, 5)] for p in pos],)
    if v.get("weighted"):
        return ([[r.randint(0, 9), r.randint(1, 5)] for _ in range(r.randint(1, 30 if big else 6))],)
    return gen1(r, big, v)


def _cases(v):
    if v.get("nearly"):
        return [([],), ([1],), (sorted([3, 1, 2])[::-1] if v["nearly"] >= 2 else [2, 1, 3],)]
    if v.get("even"):
        return [([1, 4, 3, 2],), ([6, 2, 6, 5, 1, 2],), ([1, 1],)]
    if v.get("distinct"):
        return [([3, 2, 4, 1],), ([1],), ([2, 1],)]
    if v.get("perm"):
        return [([1, 0, 2],), ([1, 2, 0],), ([0],)]
    if v.get("matrix"):
        return [([[3, 3, 1, 1], [2, 2, 1, 2], [1, 1, 1, 2]],), ([[5]],), ([[9, 8], [7, 6]],)]
    if v.get("cars"):
        return [([[10, 2], [8, 4], [0, 1], [5, 1], [3, 3]],), ([[3, 3]],), ([],), ([[0, 4], [2, 2], [4, 1]],)]
    if v.get("weighted"):
        return [([[1, 2], [3, 3], [5, 1], [2, 14]],), ([[2, 2]],), ([[1, 5], [9, 5]],)]
    return cases1(v)


def _fix_car_fleet():
    for v in MED:
        if v["fn"] == "car_fleet":
            v["statement"] = "cars[i] = [position, speed] (distinct positions below 20); every car drives toward position 20. A car can't pass another: when it catches up, it slows down and they form a fleet. Return the number of fleets that arrive at 20."
            v["brute"] = ("def car_fleet(cars):\n    cs = sorted(cars, reverse=True)\n    fleets = 0\n    slowest = None\n    for p, s in cs:\n        t = (20 - p) / s\n"
                          "        if slowest is None or t > slowest:\n            fleets += 1\n            slowest = t\n    return fleets\n")
    for v in HARD:
        if v["fn"] == "pancake_flip_count":
            v["brute"] = "def pancake_flip_count(nums):\n    a = list(nums)\n    flips = 0\n    for size in range(len(a), 1, -1):\n        m = a.index(max(a[:size]))\n        if m == size - 1:\n            continue\n        flips += (m != 0) + 1\n        a[:m + 1] = a[:m + 1][::-1]\n        a[:size] = a[:size][::-1]\n    return flips\n"
    for v in MED:
        if v["fn"] == "min_increment_unique":
            v["brute"] = "def min_increment_unique(nums):\n    from itertools import product\n    if not nums:\n        return 0\n    best = None\n    for adds in product(range(len(nums)), repeat=len(nums)):\n        vals = [x + a for x, a in zip(nums, adds)]\n        if len(set(vals)) == len(vals):\n            s = sum(adds)\n            best = s if best is None or s < best else best\n    return best\n"
            v["small_inc"] = True
    for v in ADV:
        if v["fn"] == "min_cost_sort_swaps":
            v["brute"] = ("def min_cost_sort_swaps(nums):\n    import heapq\n    start, goal = tuple(nums), tuple(sorted(nums))\n    dist, pq = {start: 0}, [(0, start)]\n    while pq:\n        d, s = heapq.heappop(pq)\n        if s == goal:\n            return d\n        if d > dist[s]:\n            continue\n"
                          "        for i in range(len(s)):\n            for j in range(i + 1, len(s)):\n                t = list(s)\n                t[i], t[j] = t[j], t[i]\n                t = tuple(t)\n                nd = d + s[i] + s[j]\n                if nd < dist.get(t, 1 << 60):\n                    dist[t] = nd\n                    heapq.heappush(pq, (nd, t))\n    return 0\n")


_fix_car_fleet()
for _v in MED:
    if _v.get("small_inc"):
        _v["gen"] = lambda r, big, v: ([r.randint(0, 3) for _ in range(r.randint(0, 5))],)
        _v["cases"] = lambda v: [([1, 2, 2],), ([3, 2, 1, 2, 1],), ([],), ([0, 0, 0],)]

COMMON = dict(topic=T, hint="Decide what order you need, then either implement the sort yourself or sort with the right key.",
              approach="Sort (or partially sort) the data with the right key or algorithm; the brute-force check uses Python's sorted() or tries all orders.", time="O(n log n)", space="O(n)",
              params=[("nums", "List[int]")], ret="List[int]", gen=_gen, cases=_cases, companies=SVC)

FAMILIES = [
    Fam("sort-basic", diff="Basic", variants=BASIC, **{**COMMON, "time": "O(n²) for the simple sorts"}, sub="Selection"),
    Fam("sort-easy", diff="Easy", variants=EASY, **COMMON, sub="Custom comparator"),
    Fam("sort-medium", diff="Medium", variants=MED, **{**COMMON, "companies": PROD + SVC[:2]}, sub="Divide and conquer"),
    Fam("sort-hard", diff="Hard", variants=HARD, **{**COMMON, "companies": PROD}, sub="Merge sort counting"),
    Fam("sort-adv", diff="Advanced", variants=ADV, **{**COMMON, "companies": PROD}, sub="Merge sort counting"),
]
