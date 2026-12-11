from _fam import Fam, arr, code, grid

T = "Arrays"
SVC = ["Infosys", "TCS", "Wipro", "Accenture", "Cognizant"]
PROD = ["Amazon", "Microsoft", "Google", "Flipkart", "Adobe"]


def agg(title, fn, st, body, brute, nonempty=False, sub="Traversal", diff="Basic", lo=-20, hi=20):
    return dict(title=title, fn=fn, statement=st, solution=code(f"def {fn}(nums):", body), brute=f"def {fn}(nums):\n    return {brute}\n",
                nonempty=nonempty, sub=sub, diff=diff, lo=lo, hi=hi)


def _cases(v):
    base = [([5],), ([-3, -3, -3],), ([1, -2, 3, -4, 5, 0],), ([0, 0, 7, 7],)]
    return base if v.get("nonempty") else [([],)] + base


BASIC = [
    agg("Sum of Even Numbers", "sum_even", "Return the sum of the even numbers in `nums` (0 if there are none).", "total = 0\nfor x in nums:\n    if x % 2 == 0:\n        total += x\nreturn total", "sum(x for x in nums if x % 2 == 0)"),
    agg("Sum of Odd Numbers", "sum_odd", "Return the sum of the odd numbers in `nums` (0 if there are none).", "total = 0\nfor x in nums:\n    if x % 2 != 0:\n        total += x\nreturn total", "sum(x for x in nums if x % 2)"),
    agg("Count Positive Numbers", "count_positive", "Return how many numbers in `nums` are strictly greater than 0.", "count = 0\nfor x in nums:\n    if x > 0:\n        count += 1\nreturn count", "len([x for x in nums if x > 0])"),
    agg("Count Negative Numbers", "count_negative", "Return how many numbers in `nums` are strictly less than 0.", "count = 0\nfor x in nums:\n    if x < 0:\n        count += 1\nreturn count", "len([x for x in nums if x < 0])"),
    agg("Count Zeros", "count_zeros", "Return how many elements of `nums` are 0.", "count = 0\nfor x in nums:\n    if x == 0:\n        count += 1\nreturn count", "nums.count(0)"),
    agg("Smallest Element", "find_min", "Return the smallest number in the non-empty array `nums` without using `min`.", "best = nums[0]\nfor x in nums:\n    if x < best:\n        best = x\nreturn best", "min(nums)", True),
    agg("Range of an Array", "array_range", "Return the difference between the largest and smallest values of the non-empty array `nums`.", "lo = hi = nums[0]\nfor x in nums:\n    lo = min(lo, x)\n    hi = max(hi, x)\nreturn hi - lo", "max(nums) - min(nums)", True),
    agg("Sum of Squares", "sum_squares", "Return the sum of the squares of the numbers in `nums`.", "total = 0\nfor x in nums:\n    total += x * x\nreturn total", "sum(x * x for x in nums)"),
    agg("Sum at Even Indices", "sum_even_indices", "Return nums[0] + nums[2] + nums[4] + … (0 for an empty array).", "total = 0\nfor i in range(0, len(nums), 2):\n    total += nums[i]\nreturn total", "sum(nums[::2])"),
    agg("Sum at Odd Indices", "sum_odd_indices", "Return nums[1] + nums[3] + nums[5] + … (0 if there are none).", "total = 0\nfor i in range(1, len(nums), 2):\n    total += nums[i]\nreturn total", "sum(nums[1::2])"),
    agg("Alternating Sum", "alternating_sum", "Return nums[0] − nums[1] + nums[2] − nums[3] + … (0 for an empty array).", "total = 0\nfor i, x in enumerate(nums):\n    total += x if i % 2 == 0 else -x\nreturn total", "sum(nums[::2]) - sum(nums[1::2])"),
    agg("Count Multiples of Three", "count_multiples_of_three", "Return how many numbers in `nums` are divisible by 3 (0 counts).", "count = 0\nfor x in nums:\n    if x % 3 == 0:\n        count += 1\nreturn count", "len([x for x in nums if x % 3 == 0])"),
    agg("Count Elements Greater Than the First", "count_greater_than_first", "Return how many elements of the non-empty array `nums` are strictly greater than `nums[0]`.", "count = 0\nfor x in nums:\n    if x > nums[0]:\n        count += 1\nreturn count", "sum(1 for x in nums if x > nums[0])", True),
    agg("Index of the Maximum", "index_of_max", "Return the index of the first occurrence of the largest value in the non-empty array `nums`.", "best = 0\nfor i in range(1, len(nums)):\n    if nums[i] > nums[best]:\n        best = i\nreturn best", "nums.index(max(nums))", True),
    agg("Index of the Minimum", "index_of_min", "Return the index of the first occurrence of the smallest value in the non-empty array `nums`.", "best = 0\nfor i in range(1, len(nums)):\n    if nums[i] < nums[best]:\n        best = i\nreturn best", "nums.index(min(nums))", True),
    agg("Count Even Numbers", "count_even", "Return how many numbers in `nums` are even.", "count = 0\nfor x in nums:\n    if x % 2 == 0:\n        count += 1\nreturn count", "sum(1 for x in nums if x % 2 == 0)"),
    agg("Sign of the Product", "product_sign", "Return 1 if the product of all numbers in `nums` is positive, -1 if negative, 0 if zero (the empty product is 1).", "sign = 1\nfor x in nums:\n    if x == 0:\n        return 0\n    if x < 0:\n        sign = -sign\nreturn sign", "0 if 0 in nums else (-1) ** sum(1 for x in nums if x < 0)"),
    agg("Sum of Absolute Values", "sum_abs", "Return the sum of |x| over all x in `nums`.", "total = 0\nfor x in nums:\n    total += x if x >= 0 else -x\nreturn total", "sum(map(abs, nums))"),
    agg("Count Changes Between Neighbours", "count_changes", "Return how many indices i ≥ 1 have nums[i] ≠ nums[i − 1].", "count = 0\nfor i in range(1, len(nums)):\n    if nums[i] != nums[i - 1]:\n        count += 1\nreturn count", "sum(1 for a, b in zip(nums, nums[1:]) if a != b)"),
    agg("Floor of the Average", "floor_average", "Return the average of the non-empty array `nums`, rounded down (toward −∞).", "total = 0\nfor x in nums:\n    total += x\nreturn total // len(nums)", "sum(nums) // len(nums)", True),
    agg("Count Local Peaks", "count_peaks", "Return how many interior indices i (0 < i < n − 1) have nums[i] strictly greater than both neighbours.", "count = 0\nfor i in range(1, len(nums) - 1):\n    if nums[i] > nums[i - 1] and nums[i] > nums[i + 1]:\n        count += 1\nreturn count", "sum(1 for i in range(1, len(nums) - 1) if nums[i] > max(nums[i - 1], nums[i + 1]))"),
    agg("Count Elements Above the Average", "count_above_average", "Return how many elements are strictly greater than the average of `nums` (0 for an empty array).", "if not nums:\n    return 0\ntotal = 0\nfor x in nums:\n    total += x\ncount = 0\nfor x in nums:\n    if x * len(nums) > total:\n        count += 1\nreturn count", "sum(1 for x in nums if x * len(nums) > sum(nums))", sub="Counting"),
    agg("Count Distinct Values", "count_distinct", "Return the number of distinct values in `nums`.", "seen = set()\nfor x in nums:\n    seen.add(x)\nreturn len(seen)", "len(set(nums))", sub="Counting"),
]

EASY_SPECS = [
    # (title, fn, params, ret, statement, solution body, brute expression, gen, cases, sub)
    ("Running Sum", "running_sum", "Return a list whose i-th element is nums[0] + … + nums[i].", "out = []\ntotal = 0\nfor x in nums:\n    total += x\n    out.append(total)\nreturn out", "[sum(nums[:i + 1]) for i in range(len(nums))]", "Prefix sums"),
    ("Running Maximum", "running_max", "Return a list whose i-th element is the maximum of nums[0..i].", "out = []\nfor x in nums:\n    out.append(x if not out else max(out[-1], x))\nreturn out", "[max(nums[:i + 1]) for i in range(len(nums))]", "Prefix sums"),
    ("Running Minimum", "running_min", "Return a list whose i-th element is the minimum of nums[0..i].", "out = []\nfor x in nums:\n    out.append(x if not out else min(out[-1], x))\nreturn out", "[min(nums[:i + 1]) for i in range(len(nums))]", "Prefix sums"),
    ("Suffix Sums", "suffix_sums", "Return a list whose i-th element is nums[i] + nums[i + 1] + … + nums[n − 1].", "out = [0] * len(nums)\ntotal = 0\nfor i in range(len(nums) - 1, -1, -1):\n    total += nums[i]\n    out[i] = total\nreturn out", "[sum(nums[i:]) for i in range(len(nums))]", "Prefix sums"),
    ("Reverse an Array In Place", "reverse_in_place", "Reverse `nums` in place with two indices (no slicing or reverse()) and return it.", "i, j = 0, len(nums) - 1\nwhile i < j:\n    nums[i], nums[j] = nums[j], nums[i]\n    i += 1\n    j -= 1\nreturn nums", "nums[::-1]", "In-place"),
    ("Pivot Index", "pivot_index", "Return the first index where the sum of elements to its left equals the sum to its right, or -1.", "total = sum(nums)\nleft = 0\nfor i, x in enumerate(nums):\n    if left == total - left - x:\n        return i\n    left += x\nreturn -1", "next((i for i in range(len(nums)) if sum(nums[:i]) == sum(nums[i + 1:])), -1)", "Prefix sums"),
    ("Left and Right Sum Differences", "left_right_difference", "Return a list where answer[i] = |sum(nums[:i]) − sum(nums[i + 1:])|.", "total = sum(nums)\nleft = 0\nout = []\nfor x in nums:\n    out.append(abs(left - (total - left - x)))\n    left += x\nreturn out", "[abs(sum(nums[:i]) - sum(nums[i + 1:])) for i in range(len(nums))]", "Prefix sums"),
    ("Evens Before Odds (Stable)", "evens_first", "Return the array with all even numbers first and then all odd numbers, keeping the original relative order within each group.", "evens = [x for x in nums if x % 2 == 0]\nodds = [x for x in nums if x % 2 != 0]\nreturn evens + odds", "sorted(nums, key=lambda x: x % 2)", "Rearrangement"),
    ("Negatives Before Non-Negatives (Stable)", "negatives_first", "Return the array with all negative numbers first, keeping relative order within each group.", "neg = []\nrest = []\nfor x in nums:\n    (neg if x < 0 else rest).append(x)\nreturn neg + rest", "sorted(nums, key=lambda x: x >= 0)", "Rearrangement"),
    ("Leaders in an Array", "leaders", "An element is a leader if it is strictly greater than every element to its right (the last element is always a leader). Return the leaders in left-to-right order.", "out = []\nbest = None\nfor x in reversed(nums):\n    if best is None or x > best:\n        out.append(x)\n        best = x\nreturn out[::-1]", "[x for i, x in enumerate(nums) if all(x > y for y in nums[i + 1:])]", "Traversal"),
    ("Check If Sorted", "is_sorted", "Return True if `nums` is in non-decreasing order.", "for i in range(1, len(nums)):\n    if nums[i] < nums[i - 1]:\n        return False\nreturn True", "nums == sorted(nums)", "Traversal"),
    ("Longest Run of Equal Values", "longest_equal_run", "Return the length of the longest block of consecutive equal values (0 for an empty array).", "best = cur = 0\nfor i, x in enumerate(nums):\n    cur = cur + 1 if i and nums[i - 1] == x else 1\n    best = max(best, cur)\nreturn best", "max([len(list(g)) for _, g in __import__('itertools').groupby(nums)] or [0])", "Counting"),
    ("Frequency of the Maximum", "max_frequency", "Return how many times the largest value occurs in `nums` (0 for an empty array).", "if not nums:\n    return 0\nbest = max(nums)\ncount = 0\nfor x in nums:\n    if x == best:\n        count += 1\nreturn count", "nums.count(max(nums)) if nums else 0", "Counting"),
    ("Values Appearing More Than Once", "repeated_values", "Return the sorted list of distinct values that appear at least twice in `nums`.", "count = {}\nfor x in nums:\n    count[x] = count.get(x, 0) + 1\nreturn sorted(x for x, c in count.items() if c > 1)", "sorted({x for x in nums if nums.count(x) > 1})", "Counting"),
    ("Replace With Greatest Element on the Right", "replace_with_greatest_right", "Replace every element with the greatest element strictly to its right, and the last element with -1. Return the result.", "out = [0] * len(nums)\nbest = None\nfor i in range(len(nums) - 1, -1, -1):\n    out[i] = -1 if best is None else best\n    best = nums[i] if best is None else max(best, nums[i])\nreturn out", "[max(nums[i + 1:]) if i + 1 < len(nums) else -1 for i in range(len(nums))]", "Traversal"),
    ("Second Largest Value Index", "second_largest_index", "Return the index of the first occurrence of the second largest distinct value, or -1 if it doesn't exist.", "first = second = None\nfor x in nums:\n    if first is None or x > first:\n        first, second = x, first\n    elif x != first and (second is None or x > second):\n        second = x\nreturn -1 if second is None else nums.index(second)", "(lambda s: nums.index(s[-2]) if len(s) > 1 else -1)(sorted(set(nums)))", "Traversal"),
]


def easy(spec):
    title, fn, st, body, brute, sub = spec
    return dict(title=title, fn=fn, statement=st, solution=code(f"def {fn}(nums):", body), brute=f"def {fn}(nums):\n    return {brute}\n", sub=sub)


ROT = [
    dict(title="Rotate Array Right by K", fn="rotate_right", st="Rotate `nums` to the right by `k` steps (k may exceed the length) and return the result.",
         body="n = len(nums)\nif n == 0:\n    return nums\nk %= n\nreturn nums[n - k:] + nums[:n - k]", brute="[nums[(i - k) % len(nums)] for i in range(len(nums))]"),
    dict(title="Rotate Array Left by K", fn="rotate_left", st="Rotate `nums` to the left by `k` steps (k may exceed the length) and return the result.",
         body="n = len(nums)\nif n == 0:\n    return nums\nk %= n\nreturn nums[k:] + nums[:k]", brute="[nums[(i + k) % len(nums)] for i in range(len(nums))]"),
    dict(title="Rotate Right In Place by Reversals", fn="rotate_right_reversal", st="Rotate `nums` right by `k` steps in place using three reversals (no extra list), then return it.",
         body="n = len(nums)\nif n == 0:\n    return nums\nk %= n\ndef rev(i, j):\n    while i < j:\n        nums[i], nums[j] = nums[j], nums[i]\n        i += 1\n        j -= 1\nrev(0, n - 1)\nrev(0, k - 1)\nrev(k, n - 1)\nreturn nums", brute="[nums[(i - k) % len(nums)] for i in range(len(nums))]"),
    dict(title="Element at Index After K Right Rotations", fn="element_after_rotations", st="Return the element that ends up at index 0 after rotating the non-empty array right by `k` steps.",
         body="return nums[(-k) % len(nums)]", brute="(nums[-(k % len(nums)):] + nums[:-(k % len(nums))])[0] if k % len(nums) else nums[0]", nonempty=True),
    dict(title="Kth Element From the End", fn="kth_from_end", st="Return the k-th element from the end (k = 1 is the last element), or None if k exceeds the length.",
         body="if k < 1 or k > len(nums):\n    return None\nreturn nums[len(nums) - k]", brute="nums[-k] if 1 <= k <= len(nums) else None"),
]

MED = [
    # Kadane / prefix family
    dict(title="Maximum Product Subarray", fn="max_product_subarray", sub="Kadane", st="Return the largest product of a contiguous, non-empty subarray of `nums`.",
         body="best = hi = lo = nums[0]\nfor x in nums[1:]:\n    cand = (x, hi * x, lo * x)\n    hi, lo = max(cand), min(cand)\n    best = max(best, hi)\nreturn best",
         brute="max(__import__('math').prod(nums[i:j + 1]) for i in range(len(nums)) for j in range(i, len(nums)))", nonempty=True, lo=-4, hi=4),
    dict(title="Maximum Circular Subarray Sum", fn="max_circular_subarray", sub="Kadane", st="The array is circular. Return the largest sum of a non-empty contiguous subarray (it may wrap around the end).",
         body="best = cur = worst = cur_min = nums[0]\ntotal = nums[0]\nfor x in nums[1:]:\n    cur = max(x, cur + x)\n    best = max(best, cur)\n    cur_min = min(x, cur_min + x)\n    worst = min(worst, cur_min)\n    total += x\nreturn best if best < 0 else max(best, total - worst)",
         brute="max(sum((nums + nums)[i:i + L]) for i in range(len(nums)) for L in range(1, len(nums) + 1))", nonempty=True),
    dict(title="Minimum Subarray Sum", fn="min_subarray_sum", sub="Kadane", st="Return the smallest sum of a contiguous, non-empty subarray.",
         body="best = cur = nums[0]\nfor x in nums[1:]:\n    cur = min(x, cur + x)\n    best = min(best, cur)\nreturn best", brute="min(sum(nums[i:j + 1]) for i in range(len(nums)) for j in range(i, len(nums)))", nonempty=True),
    dict(title="Maximum Absolute Subarray Sum", fn="max_abs_subarray_sum", sub="Kadane", st="Return the maximum of |sum| over all contiguous, non-empty subarrays.",
         body="hi = lo = 0\nbest = 0\nfor x in nums:\n    hi = max(x, hi + x)\n    lo = min(x, lo + x)\n    best = max(best, hi, -lo)\nreturn best", brute="max(abs(sum(nums[i:j + 1])) for i in range(len(nums)) for j in range(i, len(nums)))", nonempty=True),
    dict(title="Maximum Difference With Later Larger Element", fn="max_later_difference", sub="Kadane", st="Return the maximum nums[j] − nums[i] with i < j and nums[i] < nums[j], or -1 if no such pair exists.",
         body="best = -1\nlow = nums[0]\nfor x in nums[1:]:\n    if x > low:\n        best = max(best, x - low)\n    low = min(low, x)\nreturn best", brute="max([nums[j] - nums[i] for i in range(len(nums)) for j in range(i + 1, len(nums)) if nums[i] < nums[j]] or [-1])", nonempty=True),
    dict(title="Majority Element", fn="majority_element", sub="Counting", st="Return the value that appears more than n/2 times, or None if there is no such value.",
         body="cand, count = None, 0\nfor x in nums:\n    if count == 0:\n        cand = x\n    count += 1 if x == cand else -1\nreturn cand if nums.count(cand) * 2 > len(nums) else None", brute="next((x for x in set(nums) if nums.count(x) * 2 > len(nums)), None)", lo=0, hi=3),
    dict(title="Elements Appearing More Than n/3 Times", fn="majority_third", sub="Counting", st="Return, in increasing order, every value that appears more than n/3 times.",
         body="c1 = c2 = None\nn1 = n2 = 0\nfor x in nums:\n    if x == c1:\n        n1 += 1\n    elif x == c2:\n        n2 += 1\n    elif n1 == 0:\n        c1, n1 = x, 1\n    elif n2 == 0:\n        c2, n2 = x, 1\n    else:\n        n1 -= 1\n        n2 -= 1\nreturn sorted(c for c in {c1, c2} if c is not None and nums.count(c) * 3 > len(nums))", brute="sorted(x for x in set(nums) if nums.count(x) * 3 > len(nums))", lo=0, hi=4),
    dict(title="Next Permutation", fn="next_permutation", sub="In-place", st="Rearrange `nums` into the next lexicographically greater permutation (or the smallest one if it's the last) and return it.",
         body="i = len(nums) - 2\nwhile i >= 0 and nums[i] >= nums[i + 1]:\n    i -= 1\nif i >= 0:\n    j = len(nums) - 1\n    while nums[j] <= nums[i]:\n        j -= 1\n    nums[i], nums[j] = nums[j], nums[i]\nnums[i + 1:] = reversed(nums[i + 1:])\nreturn nums",
         brute="(lambda ps: ps[(ps.index(tuple(nums)) + 1) % len(ps)])(sorted(set(__import__('itertools').permutations(nums))))", lo=0, hi=3, mx=6),
    dict(title="Count Subarrays With Even Sum", fn="count_even_sum_subarrays", sub="Prefix sums", st="Return the number of contiguous, non-empty subarrays whose sum is even.",
         body="even, odd = 1, 0\nprefix = 0\ncount = 0\nfor x in nums:\n    prefix += x\n    if prefix % 2 == 0:\n        count += even\n        even += 1\n    else:\n        count += odd\n        odd += 1\nreturn count", brute="sum(1 for i in range(len(nums)) for j in range(i, len(nums)) if sum(nums[i:j + 1]) % 2 == 0)"),
    dict(title="Count Subarrays With Odd Sum", fn="count_odd_sum_subarrays", sub="Prefix sums", st="Return the number of contiguous, non-empty subarrays whose sum is odd.",
         body="even, odd = 1, 0\nprefix = 0\ncount = 0\nfor x in nums:\n    prefix += x\n    if prefix % 2 == 0:\n        count += odd\n        even += 1\n    else:\n        count += even\n        odd += 1\nreturn count", brute="sum(1 for i in range(len(nums)) for j in range(i, len(nums)) if sum(nums[i:j + 1]) % 2)"),
    dict(title="Rearrange Positives and Negatives Alternately", fn="alternate_signs", sub="Rearrangement", st="`nums` has equally many positive and negative numbers (no zeros). Return them alternating positive, negative, positive, … keeping the original order within each sign.",
         body="pos = [x for x in nums if x > 0]\nneg = [x for x in nums if x < 0]\nout = []\nfor p, q in zip(pos, neg):\n    out += [p, q]\nreturn out", brute="[v for pair in zip([x for x in nums if x > 0], [x for x in nums if x < 0]) for v in pair]", signed=True),
    dict(title="Numbers Missing From 1 to n", fn="find_disappeared", sub="In-place", st="`nums` has n integers, each between 1 and n. Return, sorted, the numbers in [1, n] that don't appear. Use the array itself as a marker table.",
         body="for x in nums:\n    i = abs(x) - 1\n    nums[i] = -abs(nums[i])\nreturn [i + 1 for i, x in enumerate(nums) if x > 0]", brute="sorted(set(range(1, len(nums) + 1)) - set(nums))", oneton=True),
    dict(title="Find All Duplicates in 1 to n", fn="find_duplicates", sub="In-place", st="`nums` has n integers between 1 and n; each appears once or twice. Return the sorted values that appear twice, using the array as a marker table.",
         body="out = []\nfor x in nums:\n    i = abs(x) - 1\n    if nums[i] < 0:\n        out.append(abs(x))\n    else:\n        nums[i] = -nums[i]\nreturn sorted(out)", brute="sorted(x for x in set(nums) if nums.count(x) == 2)", oneton=True),
    dict(title="Range Addition (Difference Array)", fn="range_addition", sub="Difference array", st="Start from an array of `n` zeros. Each update `[l, r, v]` adds v to every index from l to r. Return the final array.",
         params=[("n", "int"), ("updates", "List[List[int]]")], ret="List[int]",
         solution=code("def range_addition(n, updates):", "diff = [0] * (n + 1)\nfor l, r, v in updates:\n    diff[l] += v\n    diff[r + 1] -= v\nout = []\nrun = 0\nfor i in range(n):\n    run += diff[i]\n    out.append(run)\nreturn out"),
         brute="def range_addition(n, updates):\n    a = [0] * n\n    for l, r, v in updates:\n        for i in range(l, r + 1):\n            a[i] += v\n    return a\n",
         gen=lambda r, big, v: (lambda n: (n, [sorted([r.randrange(n), r.randrange(n)]) + [r.randint(-9, 9)] for _ in range(r.randint(0, 60 if big else 6))]))(r.randint(1, 200 if big else 8)),
         cases=lambda v: [(5, [[1, 3, 2], [2, 4, 3], [0, 2, -2]]), (1, []), (3, [[0, 2, 5]]), (4, [[1, 1, 7], [1, 1, -7]])]),
    dict(title="Corporate Flight Bookings", fn="flight_bookings", sub="Difference array", st="There are `n` flights numbered 1..n. A booking `[first, last, seats]` reserves seats on every flight from first to last. Return the total seats reserved per flight.",
         params=[("bookings", "List[List[int]]"), ("n", "int")], ret="List[int]",
         solution=code("def flight_bookings(bookings, n):", "diff = [0] * (n + 2)\nfor a, b, s in bookings:\n    diff[a] += s\n    diff[b + 1] -= s\nout = []\nrun = 0\nfor i in range(1, n + 1):\n    run += diff[i]\n    out.append(run)\nreturn out"),
         brute="def flight_bookings(bookings, n):\n    a = [0] * n\n    for x, y, s in bookings:\n        for i in range(x - 1, y):\n            a[i] += s\n    return a\n",
         gen=lambda r, big, v: (lambda n: ([sorted([r.randint(1, n), r.randint(1, n)]) + [r.randint(1, 50)] for _ in range(r.randint(0, 60 if big else 6))], n))(r.randint(1, 200 if big else 8)),
         cases=lambda v: [([[1, 2, 10], [2, 3, 20], [2, 5, 25]], 5), ([], 3), ([[1, 1, 5]], 1), ([[1, 4, 1], [1, 4, 1]], 4)]),
    dict(title="Car Pooling", fn="car_pooling", sub="Difference array", st="Each trip `[passengers, from, to]` picks people up at `from` and drops them at `to` (exclusive). Return True if the car never holds more than `capacity` people.",
         params=[("trips", "List[List[int]]"), ("capacity", "int")], ret="bool",
         solution=code("def car_pooling(trips, capacity):", "diff = [0] * 1001\nfor p, a, b in trips:\n    diff[a] += p\n    diff[b] -= p\nload = 0\nfor d in diff:\n    load += d\n    if load > capacity:\n        return False\nreturn True"),
         brute="def car_pooling(trips, capacity):\n    return all(sum(p for p, a, b in trips if a <= t < b) <= capacity for t in range(1001))\n",
         gen=lambda r, big, v: ([[r.randint(1, 5)] + sorted(r.sample(range(0, 40), 2)) for _ in range(r.randint(0, 40 if big else 5))], r.randint(1, 12)),
         cases=lambda v: [([[2, 1, 5], [3, 3, 7]], 4), ([[2, 1, 5], [3, 3, 7]], 5), ([], 1), ([[3, 2, 7], [3, 7, 9], [8, 3, 9]], 11)]),
    dict(title="Dominant Index", fn="dominant_index", sub="Counting", st="Return the index of the largest element if it is at least twice every other element, else -1. (Returns 0 for a single element.)",
         body="best = max(range(len(nums)), key=lambda i: (nums[i], -i))\nfor i, x in enumerate(nums):\n    if i != best and nums[best] < 2 * x:\n        return -1\nreturn best", brute="(lambda m: nums.index(m) if all(m >= 2 * x for i, x in enumerate(nums) if i != nums.index(m)) else -1)(max(nums))", nonempty=True, lo=0, hi=20),
]

MED += [
    dict(title="Longest Mountain", fn="longest_mountain", sub="Traversal", st="A mountain is a subarray of length ≥ 3 that strictly increases then strictly decreases. Return the length of the longest mountain, or 0.",
         body="best = 0\nn = len(nums)\ni = 1\nwhile i < n - 1:\n    if nums[i - 1] < nums[i] > nums[i + 1]:\n        l = i - 1\n        while l > 0 and nums[l - 1] < nums[l]:\n            l -= 1\n        r = i + 1\n        while r < n - 1 and nums[r] > nums[r + 1]:\n            r += 1\n        best = max(best, r - l + 1)\n        i = r\n    else:\n        i += 1\nreturn best",
         brute="max([j - i + 1 for i in range(len(nums)) for j in range(i + 2, len(nums)) if any(all(nums[t] < nums[t + 1] for t in range(i, p)) and all(nums[t] > nums[t + 1] for t in range(p, j)) for p in range(i + 1, j))] or [0])", lo=0, hi=6),
    dict(title="Max Chunks To Make Sorted", fn="max_chunks_to_sorted", sub="Traversal", st="`nums` is a permutation of 0..n−1. Split it into the most chunks such that sorting each chunk and concatenating gives the sorted array. Return that number.",
         body="chunks = 0\nbest = -1\nfor i, x in enumerate(nums):\n    best = max(best, x)\n    if best == i:\n        chunks += 1\nreturn chunks", brute="sum(1 for i in range(len(nums)) if sorted(nums[:i + 1]) == list(range(i + 1)))", perm=True),
    dict(title="Minimum Moves to Equal Elements", fn="min_moves_to_equal", sub="Counting", st="In one move you may add or subtract 1 from any element. Return the minimum moves to make all elements equal.",
         body="a = sorted(nums)\nmid = a[len(a) // 2]\nreturn sum(abs(x - mid) for x in a)", brute="min(sum(abs(x - t) for x in nums) for t in range(min(nums), max(nums) + 1))", nonempty=True),
    dict(title="Shortest Unsorted Continuous Subarray", fn="find_unsorted_subarray", sub="Traversal", st="Return the length of the shortest subarray that, if sorted, makes the whole array sorted (0 if already sorted).",
         body="n = len(nums)\nend, best = -1, float('-inf')\nfor i in range(n):\n    if nums[i] < best:\n        end = i\n    best = max(best, nums[i])\nstart, low = 0, float('inf')\nfor i in range(n - 1, -1, -1):\n    if nums[i] > low:\n        start = i\n    low = min(low, nums[i])\nreturn end - start + 1 if end >= 0 else 0",
         brute="(lambda s, d: (len(d) and d[-1] - d[0] + 1) or 0)(sorted(nums), [i for i in range(len(nums)) if nums[i] != sorted(nums)[i]])", lo=0, hi=9),
    dict(title="Maximum Gap After Sorting", fn="maximum_gap", sub="Counting", st="Return the largest difference between successive elements in sorted order (0 if fewer than two elements). Aim for linear time with buckets.",
         body="if len(nums) < 2:\n    return 0\nlo, hi = min(nums), max(nums)\nif lo == hi:\n    return 0\nn = len(nums)\nsize = max(1, (hi - lo) // (n - 1))\ncount = (hi - lo) // size + 1\nmins = [None] * count\nmaxs = [None] * count\nfor x in nums:\n    b = (x - lo) // size\n    mins[b] = x if mins[b] is None else min(mins[b], x)\n    maxs[b] = x if maxs[b] is None else max(maxs[b], x)\nbest, prev = 0, lo\nfor b in range(count):\n    if mins[b] is not None:\n        best = max(best, mins[b] - prev)\n        prev = maxs[b]\nreturn best",
         brute="max([b - a for a, b in zip(sorted(nums), sorted(nums)[1:])] or [0])", lo=0, hi=100),
    dict(title="How Many Numbers Are Smaller Than the Current Number", fn="smaller_numbers_than_current", sub="Counting", st="For each element, count how many other elements are strictly smaller. Return the counts.",
         body="order = sorted(nums)\nfirst = {}\nfor i, x in enumerate(order):\n    first.setdefault(x, i)\nreturn [first[x] for x in nums]", brute="[sum(1 for y in nums if y < x) for x in nums]", lo=0, hi=10),
    dict(title="Pascal's Triangle Row", fn="pascal_row", sub="Traversal", st="Return row `k` of Pascal's triangle (row 0 is [1]).", params=[("k", "int")], ret="List[int]",
         solution=code("def pascal_row(k):", "row = [1]\nfor _ in range(k):\n    row = [1] + [row[i] + row[i + 1] for i in range(len(row) - 1)] + [1]\nreturn row"),
         brute="def pascal_row(k):\n    from math import comb\n    return [comb(k, i) for i in range(k + 1)]\n", gen=lambda r, big, v: (r.randint(0, 40 if big else 12),), cases=lambda v: [(0,), (1,), (4,), (10,)]),
]

TWO = [
    ("Merge Two Sorted Arrays", "merge_sorted", "Both arrays are sorted ascending. Return one sorted array containing all elements (keep duplicates).", "i = j = 0\nout = []\nwhile i < len(a) and j < len(b):\n    if a[i] <= b[j]:\n        out.append(a[i])\n        i += 1\n    else:\n        out.append(b[j])\n        j += 1\nreturn out + a[i:] + b[j:]", "sorted(a + b)", True),
    ("Union of Two Sorted Arrays", "sorted_union", "Both arrays are sorted. Return the sorted list of distinct values that appear in either.", "out = []\nfor x in sorted(a + b):\n    if not out or out[-1] != x:\n        out.append(x)\nreturn out", "sorted(set(a) | set(b))", True),
    ("Intersection of Two Sorted Arrays", "sorted_intersection", "Both arrays are sorted. Return the sorted list of distinct values that appear in both.", "i = j = 0\nout = []\nwhile i < len(a) and j < len(b):\n    if a[i] == b[j]:\n        if not out or out[-1] != a[i]:\n            out.append(a[i])\n        i += 1\n        j += 1\n    elif a[i] < b[j]:\n        i += 1\n    else:\n        j += 1\nreturn out", "sorted(set(a) & set(b))", True),
    ("Elements of A Not in B", "difference", "Return the sorted distinct values that are in `a` but not in `b`.", "seen = set(b)\nreturn sorted({x for x in a if x not in seen})", "sorted(set(a) - set(b))", False),
    ("Symmetric Difference", "symmetric_difference", "Return the sorted distinct values that are in exactly one of the two arrays.", "sa, sb = set(a), set(b)\nreturn sorted((sa - sb) | (sb - sa))", "sorted(set(a) ^ set(b))", False),
    ("Count Common Values", "count_common", "Return how many distinct values appear in both arrays.", "return len(set(a) & set(b))", "sum(1 for x in set(a) if x in b)", False),
    ("Interleave Two Arrays", "interleave", "Return a[0], b[0], a[1], b[1], … ; when one array runs out, append the rest of the other.", "out = []\nfor i in range(max(len(a), len(b))):\n    if i < len(a):\n        out.append(a[i])\n    if i < len(b):\n        out.append(b[i])\nreturn out", "[x for pair in __import__('itertools').zip_longest(a, b) for x in pair if x is not None]", False),
    ("Element-wise Maximum", "elementwise_max", "Return a list of max(a[i], b[i]) for the overlapping indices, followed by the leftover elements of the longer array.", "out = [max(x, y) for x, y in zip(a, b)]\nlonger = a if len(a) > len(b) else b\nreturn out + longer[len(out):]", "[max(p) if None not in p else (p[0] if p[1] is None else p[1]) for p in __import__('itertools').zip_longest(a, b)]", False),
    ("Is Subsequence of Numbers", "is_subsequence_nums", "Return True if `a` appears in `b` as a subsequence (same order, not necessarily contiguous).", "i = 0\nfor x in b:\n    if i < len(a) and a[i] == x:\n        i += 1\nreturn i == len(a)", "(lambda it: all(x in it for x in a))(iter(b))", False),
    ("Count Pairs Across Arrays With Equal Values", "count_equal_pairs", "Return the number of index pairs (i, j) with a[i] == b[j].", "count = {}\nfor x in b:\n    count[x] = count.get(x, 0) + 1\nreturn sum(count.get(x, 0) for x in a)", "sum(1 for x in a for y in b if x == y)", False),
]
TWO_RET = {"count_common": "int", "count_equal_pairs": "int", "is_subsequence_nums": "bool"}


def two(spec):
    title, fn, st, body, brute, sorted_in = spec
    return dict(title=title, fn=fn, statement=st, solution=code(f"def {fn}(a, b):", body), brute=f"def {fn}(a, b):\n    return {brute}\n",
                ret=TWO_RET.get(fn, "List[int]"), sorted_in=sorted_in, sub="Counting" if "Count" in title else "Traversal")


# Matrix operations (Medium)
MAT = [
    ("Spiral Order", "spiral_order", "Return the elements of the matrix in clockwise spiral order, starting at the top-left.", "List[int]",
     "out = []\nwhile matrix:\n    out += matrix.pop(0)\n    if matrix and matrix[0]:\n        for row in matrix:\n            out.append(row.pop())\n    if matrix:\n        out += matrix.pop()[::-1]\n    if matrix and matrix[0]:\n        for row in matrix[::-1]:\n            out.append(row.pop(0))\n    matrix = [r for r in matrix if r]\nreturn out",
     "def spiral_order(matrix):\n    out, m = [], [r[:] for r in matrix]\n    while m:\n        out += m[0]\n        m = [list(r) for r in zip(*m[1:])][::-1]\n    return out\n"),
    ("Rotate Matrix Clockwise", "rotate_clockwise", "Return the matrix rotated 90° clockwise.", "List[List[int]]", "return [list(row) for row in zip(*matrix[::-1])]",
     "def rotate_clockwise(matrix):\n    R, C = len(matrix), len(matrix[0])\n    return [[matrix[R - 1 - i][j] for i in range(R)] for j in range(C)]\n"),
    ("Rotate Matrix Anticlockwise", "rotate_anticlockwise", "Return the matrix rotated 90° anticlockwise.", "List[List[int]]", "return [list(row) for row in zip(*matrix)][::-1]",
     "def rotate_anticlockwise(matrix):\n    R, C = len(matrix), len(matrix[0])\n    return [[matrix[i][C - 1 - j] for i in range(R)] for j in range(C)]\n"),
    ("Transpose a Matrix", "transpose", "Return the transpose of the matrix (rows become columns).", "List[List[int]]", "rows, cols = len(matrix), len(matrix[0])\nreturn [[matrix[i][j] for i in range(rows)] for j in range(cols)]",
     "def transpose(matrix):\n    return [list(c) for c in zip(*matrix)]\n"),
    ("Flip Matrix Horizontally", "flip_horizontal", "Return the matrix with every row reversed.", "List[List[int]]", "return [row[::-1] for row in matrix]", "def flip_horizontal(matrix):\n    return [list(reversed(r)) for r in matrix]\n"),
    ("Flip Matrix Vertically", "flip_vertical", "Return the matrix with the order of rows reversed.", "List[List[int]]", "return matrix[::-1]", "def flip_vertical(matrix):\n    return [matrix[len(matrix) - 1 - i] for i in range(len(matrix))]\n"),
    ("Row Sums", "row_sums", "Return the sum of each row.", "List[int]", "return [sum(row) for row in matrix]", "def row_sums(matrix):\n    out = []\n    for r in matrix:\n        s = 0\n        for x in r:\n            s += x\n        out.append(s)\n    return out\n"),
    ("Column Sums", "column_sums", "Return the sum of each column.", "List[int]", "cols = len(matrix[0])\nreturn [sum(row[j] for row in matrix) for j in range(cols)]", "def column_sums(matrix):\n    return [sum(c) for c in zip(*matrix)]\n"),
    ("Set Matrix Zeroes", "set_zeroes", "If an element is 0, set its whole row and column to 0. Return the resulting matrix.", "List[List[int]]",
     "rows = {i for i, r in enumerate(matrix) for x in r if x == 0}\ncols = {j for r in matrix for j, x in enumerate(r) if x == 0}\nreturn [[0 if i in rows or j in cols else x for j, x in enumerate(r)] for i, r in enumerate(matrix)]",
     "def set_zeroes(matrix):\n    m = [r[:] for r in matrix]\n    for i, r in enumerate(matrix):\n        for j, x in enumerate(r):\n            if x == 0:\n                for k in range(len(r)):\n                    m[i][k] = 0\n                for k in range(len(matrix)):\n                    m[k][j] = 0\n    return m\n"),
    ("Sum of Both Diagonals", "diagonal_sum", "The matrix is square. Return the sum of the primary and secondary diagonals (count the centre once).", "int",
     "n = len(matrix)\ntotal = 0\nfor i in range(n):\n    total += matrix[i][i]\n    if i != n - 1 - i:\n        total += matrix[i][n - 1 - i]\nreturn total",
     "def diagonal_sum(matrix):\n    n = len(matrix)\n    return sum(matrix[i][j] for i in range(n) for j in range(n) if i == j or i + j == n - 1)\n", True),
    ("Matrix Max Row Index", "max_row_index", "Return the index of the first row with the largest sum.", "int", "sums = [sum(r) for r in matrix]\nreturn sums.index(max(sums))", "def max_row_index(matrix):\n    best = 0\n    for i in range(len(matrix)):\n        if sum(matrix[i]) > sum(matrix[best]):\n            best = i\n    return best\n"),
    ("Is Toeplitz Matrix", "is_toeplitz", "Return True if every top-left to bottom-right diagonal has equal elements.", "bool",
     "for i in range(1, len(matrix)):\n    for j in range(1, len(matrix[0])):\n        if matrix[i][j] != matrix[i - 1][j - 1]:\n            return False\nreturn True",
     "def is_toeplitz(matrix):\n    d = {}\n    for i, r in enumerate(matrix):\n        for j, x in enumerate(r):\n            d.setdefault(i - j, set()).add(x)\n    return all(len(s) == 1 for s in d.values())\n"),
    ("Lucky Numbers in a Matrix", "lucky_numbers", "Return, sorted, the elements that are the minimum of their row and the maximum of their column.", "List[int]",
     "mins = {min(r) for r in matrix}\nmaxs = {max(c) for c in zip(*matrix)}\nreturn sorted(mins & maxs)",
     "def lucky_numbers(matrix):\n    return sorted({x for i, r in enumerate(matrix) for j, x in enumerate(r) if x == min(r) and x == max(row[j] for row in matrix)})\n"),
]


def mat(spec):
    title, fn, st, ret, body, brute, *sq = spec
    square = bool(sq and sq[0])
    def gen(r, big, v):
        n = 15 if big else r.randint(1, 5)
        m = n if square else (15 if big else r.randint(1, 5))
        return ([[r.randint(-9, 9) if fn != "set_zeroes" else r.choice([0, 1, 2, 3, 4, 5, 6]) for _ in range(m)] for _ in range(n)],)
    cs = [([[1, 2, 3], [4, 5, 6], [7, 8, 9]],), ([[5]],), ([[1, 2], [3, 4]],)] if square else [([[1, 2, 3], [4, 5, 6], [7, 8, 9]],), ([[5]],), ([[1, 2, 3, 4]],), ([[1], [2], [3]],), ([[0, 2], [3, 0]],)]
    return dict(title=title, fn=fn, statement=st, ret=ret, params=[("matrix", "List[List[int]]")], solution=code(f"def {fn}(matrix):", body), brute=brute, gen=gen, cases=cs, sub="Matrix", viz="dp")


def subarr_mod(k):
    return dict(title=f"Count Subarrays With Sum Divisible by {k}", fn=f"count_divisible_by_{k}", k=k,
                statement=f"Return the number of contiguous, non-empty subarrays whose sum is divisible by {k}. Values can be negative.",
                solution=code(f"def count_divisible_by_{k}(nums):", f"seen = {{0: 1}}\nprefix = 0\ncount = 0\nfor x in nums:\n    prefix = (prefix + x) % {k}\n    count += seen.get(prefix, 0)\n    seen[prefix] = seen.get(prefix, 0) + 1\nreturn count"),
                brute=f"def count_divisible_by_{k}(nums):\n    return sum(1 for i in range(len(nums)) for j in range(i, len(nums)) if sum(nums[i:j + 1]) % {k} == 0)\n")


HARD = [
    dict(title="First Missing Positive", fn="first_missing_positive", st="Return the smallest positive integer not present in `nums`, in O(n) time and O(1) extra space.",
         solution=code("def first_missing_positive(nums):", "n = len(nums)\nfor i in range(n):\n    while 1 <= nums[i] <= n and nums[nums[i] - 1] != nums[i]:\n        j = nums[i] - 1\n        nums[i], nums[j] = nums[j], nums[i]\nfor i in range(n):\n    if nums[i] != i + 1:\n        return i + 1\nreturn n + 1"),
         brute="def first_missing_positive(nums):\n    s = set(nums)\n    k = 1\n    while k in s:\n        k += 1\n    return k\n", sub="In-place", lo=-3, hi=12),
    dict(title="Longest Subarray With Equal 0s and 1s", fn="longest_balanced_binary", st="`nums` contains only 0s and 1s. Return the length of the longest contiguous subarray with equally many 0s and 1s.",
         solution=code("def longest_balanced_binary(nums):", "first = {0: -1}\nbalance = 0\nbest = 0\nfor i, x in enumerate(nums):\n    balance += 1 if x == 1 else -1\n    if balance in first:\n        best = max(best, i - first[balance])\n    else:\n        first[balance] = i\nreturn best"),
         brute="def longest_balanced_binary(nums):\n    return max([j - i + 1 for i in range(len(nums)) for j in range(i, len(nums)) if nums[i:j + 1].count(0) * 2 == j - i + 1] or [0])\n", sub="Prefix sums", lo=0, hi=1),
    dict(title="Maximum Product of Three Numbers", fn="max_product_of_three", st="Return the maximum product of any three elements (len ≥ 3).",
         solution=code("def max_product_of_three(nums):", "a = sorted(nums)\nreturn max(a[-1] * a[-2] * a[-3], a[0] * a[1] * a[-1])"),
         brute="def max_product_of_three(nums):\n    from itertools import combinations\n    return max(x * y * z for x, y, z in combinations(nums, 3))\n", sub="Traversal", min3=True),
    dict(title="Minimum Swaps to Sort", fn="min_swaps_to_sort", st="`nums` has distinct values. Return the minimum number of swaps (of any two elements) needed to sort it ascending.",
         solution=code("def min_swaps_to_sort(nums):", "target = {v: i for i, v in enumerate(sorted(nums))}\nseen = [False] * len(nums)\nswaps = 0\nfor i in range(len(nums)):\n    j, cycle = i, 0\n    while not seen[j]:\n        seen[j] = True\n        j = target[nums[j]]\n        cycle += 1\n    swaps += max(0, cycle - 1)\nreturn swaps"),
         brute="def min_swaps_to_sort(nums):\n    from collections import deque\n    start, goal = tuple(nums), tuple(sorted(nums))\n    dist, q = {start: 0}, deque([start])\n    while q:\n        s = q.popleft()\n        if s == goal:\n            return dist[s]\n        for i in range(len(s)):\n            for j in range(i + 1, len(s)):\n                t = list(s)\n                t[i], t[j] = t[j], t[i]\n                t = tuple(t)\n                if t not in dist:\n                    dist[t] = dist[s] + 1\n                    q.append(t)\n",
         sub="Rearrangement", distinct=True, small=True),
    dict(title="Maximum Sum With At Most One Deletion", fn="max_sum_one_deletion", st="Return the maximum sum of a non-empty contiguous subarray after optionally deleting one element from it (the result must stay non-empty).",
         solution=code("def max_sum_one_deletion(nums):", "keep = nums[0]\ndrop = float('-inf')\nbest = nums[0]\nfor x in nums[1:]:\n    drop = max(drop + x, keep)\n    keep = max(keep + x, x)\n    best = max(best, keep, drop)\nreturn best"),
         brute="def max_sum_one_deletion(nums):\n    best = max(nums)\n    for i in range(len(nums)):\n        for j in range(i, len(nums)):\n            s = nums[i:j + 1]\n            best = max(best, sum(s))\n            if len(s) > 1:\n                best = max(best, sum(s) - min(s))\n    return best\n", sub="Kadane", nonempty=True),
    dict(title="Maximum Sum of Two Non-Overlapping Subarrays", fn="max_two_subarrays", st="Return the maximum total of two non-overlapping, non-empty contiguous subarrays (len ≥ 2).",
         solution=code("def max_two_subarrays(nums):", "n = len(nums)\nleft = [0] * n\ncur = best = nums[0]\nleft[0] = best\nfor i in range(1, n):\n    cur = max(nums[i], cur + nums[i])\n    best = max(best, cur)\n    left[i] = best\nright = [0] * n\ncur = best = nums[-1]\nright[-1] = best\nfor i in range(n - 2, -1, -1):\n    cur = max(nums[i], cur + nums[i])\n    best = max(best, cur)\n    right[i] = best\nreturn max(left[i] + right[i + 1] for i in range(n - 1))"),
         brute="def max_two_subarrays(nums):\n    n = len(nums)\n    best = None\n    for a in range(n):\n        for b in range(a, n):\n            for c in range(b + 1, n):\n                for d in range(c, n):\n                    s = sum(nums[a:b + 1]) + sum(nums[c:d + 1])\n                    best = s if best is None or s > best else best\n    return best\n", sub="Kadane", min2=True, small=True),
] + [subarr_mod(k) for k in range(2, 26)]


def maxsum_range(L, R):
    return dict(title=f"Maximum Sum of a Subarray With Length Between {L} and {R}", fn=f"max_sum_len_{L}_{R}", L=L, R=R,
                statement=f"Return the maximum sum of a contiguous subarray whose length is between {L} and {R} inclusive (len(nums) ≥ {L}).",
                solution=code(f"def max_sum_len_{L}_{R}(nums):", f"from collections import deque\nprefix = [0]\nfor x in nums:\n    prefix.append(prefix[-1] + x)\nbest = float('-inf')\ndq = deque()  # candidate start indices with increasing prefix values\nfor end in range({L}, len(nums) + 1):\n    start = end - {L}\n    while dq and prefix[dq[-1]] >= prefix[start]:\n        dq.pop()\n    dq.append(start)\n    while dq[0] < end - {R}:\n        dq.popleft()\n    best = max(best, prefix[end] - prefix[dq[0]])\nreturn best"),
                brute=f"def max_sum_len_{L}_{R}(nums):\n    return max(sum(nums[i:j]) for i in range(len(nums)) for j in range(i + {L}, min(len(nums), i + {R}) + 1))\n")


def count_range(lo, hi):
    return dict(title=f"Count Subarrays With Sum Between {lo} and {hi}", fn=f"count_sum_between_{abs(lo)}_{hi}" if lo >= 0 else f"count_sum_between_neg{abs(lo)}_{hi}", lo_=lo, hi_=hi,
                statement=f"Return how many contiguous, non-empty subarrays have a sum in [{lo}, {hi}]. Values can be negative; aim for O(n log n).",
                solution=code("def ${fn}(nums):", f"import bisect\nprefix = [0]\nfor x in nums:\n    prefix.append(prefix[-1] + x)\nseen = []\ncount = 0\nfor p in prefix:\n    count += bisect.bisect_right(seen, p - {lo}) - bisect.bisect_left(seen, p - {hi})\n    bisect.insort(seen, p)\nreturn count"),
                brute="def ${fn}(nums):\n" + f"    return sum(1 for i in range(len(nums)) for j in range(i, len(nums)) if {lo} <= sum(nums[i:j + 1]) <= {hi})\n")


ADV = [
    dict(title="Maximum Sum Rectangle in a Matrix", fn="max_sum_rectangle", params=[("matrix", "List[List[int]]")], st="Return the largest sum of any non-empty sub-rectangle of the matrix.",
         solution=code("def max_sum_rectangle(matrix):", "rows, cols = len(matrix), len(matrix[0])\nbest = matrix[0][0]\nfor top in range(rows):\n    acc = [0] * cols\n    for bottom in range(top, rows):\n        for c in range(cols):\n            acc[c] += matrix[bottom][c]\n        cur = acc[0]\n        best = max(best, cur)\n        for x in acc[1:]:\n            cur = max(x, cur + x)\n            best = max(best, cur)\nreturn best"),
         brute="def max_sum_rectangle(matrix):\n    R, C = len(matrix), len(matrix[0])\n    return max(sum(matrix[i][j] for i in range(a, b + 1) for j in range(c, d + 1)) for a in range(R) for b in range(a, R) for c in range(C) for d in range(c, C))\n",
         gen=lambda r, big, v: ([[r.randint(-9, 9) for _ in range(6 if big else r.randint(1, 4))] for _ in range(6 if big else r.randint(1, 4))],) if False else (lambda R, C: ([[r.randint(-9, 9) for _ in range(C)] for _ in range(R)],))(*((6, 6) if big else (r.randint(1, 4), r.randint(1, 4)))),
         cases=lambda v: [([[1, 2, -1, -4, -20], [-8, -3, 4, 2, 1], [3, 8, 10, 1, 3], [-4, -1, 1, 7, -6]],), ([[-5]],), ([[-1, -2], [-3, -4]],), ([[2, -1, 2]],)], sub="Matrix", viz="dp"),
] + [maxsum_range(L, R) for L, R in [(1, 2), (2, 3), (2, 4), (3, 5), (1, 4), (3, 3), (2, 6), (4, 7)]] + [count_range(lo, hi) for lo, hi in [(0, 0), (1, 3), (-2, 2), (2, 5), (-3, 0), (0, 4)]]


def _gen_default(r, big, v):
    lo, hi = v.get("lo", -20), v.get("hi", 20)
    if v.get("oneton"):
        m = 200 if big else r.randint(1, 10)
        if v["fn"] == "find_duplicates":
            t = r.randint(0, m // 2)
            vals = r.sample(range(1, m + 1), m - t)
            out = vals + r.sample(vals, t)
            r.shuffle(out)
            return (out,)
        return ([r.randint(1, m) for _ in range(m)],)
    if v.get("signed"):
        k = 100 if big else r.randint(0, 5)
        pos = [r.randint(1, 9) for _ in range(k)]
        neg = [-r.randint(1, 9) for _ in range(k)]
        mix = pos + neg
        r.shuffle(mix)
        return (mix,)
    if v.get("perm"):
        n = 200 if big else r.randint(1, 9)
        return (r.sample(range(n), n),)
    if v.get("distinct"):
        n = r.randint(1, 6)
        return (r.sample(range(-20, 20), n),)
    mn = 3 if v.get("min3") else 2 if v.get("min2") else 1 if v.get("nonempty") else 0
    if v.get("small"):
        return ([r.randint(lo, hi) for _ in range(r.randint(mn, 7))],)
    if "L" in v:
        n = r.randint(v["L"], 12) if not big else 300
        return ([r.randint(-20, 20) for _ in range(n)],)
    large = 300 if "mx" not in v else v["mx"]
    return (arr(r, big, lo, hi, mn, v.get("mx", 12), large),)


def _cases_default(v):
    if v.get("hi") == 1:
        return [([0, 1],), ([],), ([0, 0, 0],), ([1, 0, 1, 1, 0, 0, 1],), ([1],)]
    if "L" in v:
        return [([5, -2, 3, 1, -6, 4, 4][: max(v["L"], 7)],), ([-1] * v["L"],), (list(range(v["L"], 0, -1)),)]
    if "lo_" in v:
        return [([],), ([0],), ([1, -1, 2, -2, 3],), ([5, 5, 5],), ([-2, 2, -2, 2],)]
    if v.get("oneton"):
        return [([4, 3, 2, 7, 8, 2, 3, 1],), ([1],), ([1, 1],), ([2, 2],)] if v["fn"] == "find_duplicates" else [([4, 3, 2, 7, 8, 2, 3, 1],), ([1],), ([1, 1],), ([2, 2],)]
    if v.get("signed"):
        return [([1, 2, -3, -4],), ([],), ([-1, 1],), ([3, 1, -2, -5, 2, -4],)]
    if v.get("min3"):
        return [([1, 2, 3],), ([-10, -10, 5, 2],), ([-1, -2, -3],), ([0, 0, 0, 1],)]
    if v.get("min2"):
        return [([1, 2],), ([-1, -2, -3],), ([1, -5, 2, -1, 3],)]
    if v.get("distinct"):
        return [([4, 3, 2, 1],), ([1],), ([2, 1],), ([1, 5, 4, 3, 2],)]
    if v.get("perm"):
        return [([4, 3, 2, 1, 0],), ([0],), ([1, 0, 2, 3, 4],), ([0, 1, 2],)]
    return _cases(v)


def _std(variants):
    out = []
    for v in variants:
        v = dict(v)
        v.setdefault("params", [("nums", "List[int]")])
        v.setdefault("ret", "int")
        if "body" in v:
            v["solution"] = code(f"def {v['fn']}(nums):", v.pop("body"))
            if "brute" in v and not v["brute"].startswith("def "):
                v["brute"] = f"def {v['fn']}(nums):\n    return {v['brute']}\n"
        out.append(v)
    return out


RET = {"running_sum": "List[int]", "running_max": "List[int]", "running_min": "List[int]", "suffix_sums": "List[int]", "reverse_in_place": "List[int]",
       "left_right_difference": "List[int]", "evens_first": "List[int]", "negatives_first": "List[int]", "leaders": "List[int]", "is_sorted": "bool",
       "repeated_values": "List[int]", "replace_with_greatest_right": "List[int]", "next_permutation": "List[int]", "alternate_signs": "List[int]",
       "find_disappeared": "List[int]", "find_duplicates": "List[int]", "majority_third": "List[int]", "majority_element": "Optional[int]", "kth_from_end": "Optional[int]"}


def _ret(vs):
    for v in vs:
        if v["fn"] in RET:
            v["ret"] = RET[v["fn"]]
    return vs


COMMON = dict(topic=T, hint="Walk the array once and keep just the state you need.", approach="A single pass with a small amount of state; the brute-force version is in the hint-free answer check.",
              time="O(n)", space="O(1)", gen=_gen_default, cases=_cases_default, companies=SVC)

FAMILIES = [
    Fam("arr-basic", diff="Basic", variants=_ret(_std(BASIC)), **{**COMMON, "sub": "Traversal"}),
    Fam("arr-easy", diff="Easy", variants=_ret(_std([easy(s) for s in EASY_SPECS])), **{**COMMON, "sub": "Traversal", "space": "O(n) for the output"}),
    Fam("arr-rotate", diff="Easy", sub="Rotation", params=[("nums", "List[int]"), ("k", "int")], ret="int",
        variants=[dict(v, solution=code(f"def {v['fn']}(nums, k):", v["body"]), brute=f"def {v['fn']}(nums, k):\n    return {v['brute']}\n",
                       ret=("List[int]" if "Element" not in v["title"] and "Kth" not in v["title"] else "Optional[int]" if "Kth" in v["title"] else "int")) for v in ROT],
        gen=lambda r, big, v: (arr(r, big, -9, 9, 1 if v.get("nonempty") else 0), r.randint(0, 25)),
        cases=lambda v: [([1, 2, 3, 4, 5, 6, 7], 3), ([1, 2], 5), ([9], 0)] + ([] if v.get("nonempty") else [([], 2)]),
        **{k: COMMON[k] for k in ("topic", "hint", "approach", "time", "space", "companies")}),
    Fam("arr-two", diff="Easy", variants=[two(t) for t in TWO], params=[("a", "List[int]"), ("b", "List[int]")], ret="List[int]",
        gen=lambda r, big, v: tuple((sorted if v["sorted_in"] else list)(arr(r, big, -9, 9, 0, 10)) for _ in range(2)),
        cases=lambda v: [([1, 2, 2, 5], [2, 3, 5, 7]), ([], [1, 2]), ([4], []), ([1, 1, 1], [1, 1])],
        **{k: COMMON[k] for k in ("topic", "hint", "approach", "companies")}, time="O(n + m)", space="O(n + m)"),
    Fam("arr-medium", diff="Medium", variants=_ret(_std(MED)), **{**COMMON, "companies": PROD + SVC[:2], "time": "O(n)"}),
    Fam("arr-matrix", diff="Medium", variants=[mat(s) for s in MAT], params=[("matrix", "List[List[int]]")], ret="int",
        **{k: COMMON[k] for k in ("topic", "hint", "approach", "companies")}, time="O(rows × cols)", space="O(rows × cols)"),
    Fam("arr-hard", diff="Hard", variants=_ret(_std(HARD)), **{**COMMON, "companies": PROD, "sub": "Prefix sums", "approach": "Track prefix state (sums, remainders or best-so-far) so each element is processed once; the quadratic brute force is the fallback.", "space": "O(n)"}),
    Fam("arr-adv", diff="Advanced", variants=_std(ADV), **{**COMMON, "companies": PROD, "sub": "Prefix sums", "time": "O(n log n)", "space": "O(n)",
        "approach": "Turn subarray questions into questions about pairs of prefix sums, then answer them with a monotonic deque or a sorted structure."}),
]
