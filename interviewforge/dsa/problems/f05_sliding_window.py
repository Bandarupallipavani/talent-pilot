from _fam import Fam, arr, code, text

T = "Sliding window"
SVC = ["Infosys", "TCS", "Wipro", "Accenture", "Cognizant"]
PROD = ["Amazon", "Microsoft", "Google", "Flipkart", "Adobe"]


def w(title, fn, st, body, brute, sub, ret="int", params=None, **kw):
    sig = ", ".join(p for p, _ in (params or [("nums", "")]))
    d = dict(title=title, fn=fn, statement=st, solution=code(f"def {fn}({sig}):", body), brute=f"def {fn}({sig}):\n    return {brute}\n", sub=sub, ret=ret, **kw)
    if params:
        d["params"] = params
    return d


def gen1(r, big, v):
    if v.get("str"):
        return (text(r, big, v["str"], 0, 14, 300),)
    lo, hi = v.get("lo", -9), v.get("hi", 9)
    return (arr(r, big, lo, hi, 0, 14, 300),)


def cases1(v):
    if v.get("str"):
        a = v["str"]
        return [("",), (a[0],), (a * 3,), ((a[::-1] + a) * 2,)]
    lo = v.get("lo", -9)
    if lo >= 0:
        return [([],), ([v.get("hi", 9)],), ([1, 2, 3, 4, 5, 6],), ([lo] * 5,), ([3, 1, 4, 1, 5, 9, 2, 6],)]
    return [([],), ([4],), ([1, -2, 3, -4, 5, 6],), ([-1, -1, -1],), ([3, 1, 4, 1, 5, 9, 2, 6],)]


def min_sum(k):
    return w(f"Minimum Sum of {k} Consecutive Elements", f"min_sum_window_{k}", f"Return the smallest sum of {k} consecutive elements, or None if len(nums) < {k}.",
             f"if len(nums) < {k}:\n    return None\nwindow = sum(nums[:{k}])\nbest = window\nfor i in range({k}, len(nums)):\n    window += nums[i] - nums[i - {k}]\n    best = min(best, window)\nreturn best",
             f"min([sum(nums[i:i + {k}]) for i in range(len(nums) - {k} + 1)] or [None]) if len(nums) >= {k} else None", "Fixed window", "Optional[int]")


def window_sums(k):
    return w(f"Window Sums of Size {k}", f"window_sums_{k}", f"Return the sum of every window of {k} consecutive elements, left to right.",
             f"out = []\nwindow = 0\nfor i, x in enumerate(nums):\n    window += x\n    if i >= {k}:\n        window -= nums[i - {k}]\n    if i >= {k} - 1:\n        out.append(window)\nreturn out", f"[sum(nums[i:i + {k}]) for i in range(len(nums) - {k} + 1)]", "Fixed window", "List[int]")


def window_avg(k):
    return w(f"Floor Average of Every Window of Size {k}", f"window_floor_avg_{k}", f"Return ⌊sum / {k}⌋ (rounded toward −∞) for every window of {k} consecutive elements.",
             f"out = []\nwindow = 0\nfor i, x in enumerate(nums):\n    window += x\n    if i >= {k}:\n        window -= nums[i - {k}]\n    if i >= {k} - 1:\n        out.append(window // {k})\nreturn out", f"[sum(nums[i:i + {k}]) // {k} for i in range(len(nums) - {k} + 1)]", "Fixed window", "List[int]")


def count_pos(k):
    return w(f"Count Windows of Size {k} With Positive Sum", f"positive_windows_{k}", f"Return how many windows of {k} consecutive elements have a sum greater than 0.",
             f"count = 0\nwindow = 0\nfor i, x in enumerate(nums):\n    window += x\n    if i >= {k}:\n        window -= nums[i - {k}]\n    if i >= {k} - 1 and window > 0:\n        count += 1\nreturn count", f"sum(1 for i in range(len(nums) - {k} + 1) if sum(nums[i:i + {k}]) > 0)", "Fixed window")


BASIC = [min_sum(k) for k in range(2, 7)] + [window_sums(k) for k in range(2, 7)] + [window_avg(k) for k in range(2, 7)] + [count_pos(k) for k in range(2, 8)]


def distinct_windows(k):
    return w(f"Count Windows of Size {k} With All Distinct Values", f"distinct_windows_{k}", f"Return how many windows of {k} consecutive elements contain no repeated value.",
             f"count = {{}}\ngood = 0\nfor i, x in enumerate(nums):\n    count[x] = count.get(x, 0) + 1\n    if i >= {k}:\n        old = nums[i - {k}]\n        count[old] -= 1\n        if count[old] == 0:\n            del count[old]\n    if i >= {k} - 1 and len(count) == {k}:\n        good += 1\nreturn good", f"sum(1 for i in range(len(nums) - {k} + 1) if len(set(nums[i:i + {k}])) == {k})", "Counting window", lo=0, hi=5)


def first_negative(k):
    return w(f"First Negative in Every Window of Size {k}", f"first_negative_{k}", f"For every window of {k} consecutive elements, return its first negative number, or 0 if it has none.",
             f"from collections import deque\nneg = deque()\nout = []\nfor i, x in enumerate(nums):\n    if x < 0:\n        neg.append(i)\n    if neg and neg[0] <= i - {k}:\n        neg.popleft()\n    if i >= {k} - 1:\n        out.append(nums[neg[0]] if neg else 0)\nreturn out", f"[next((y for y in nums[i:i + {k}] if y < 0), 0) for i in range(len(nums) - {k} + 1)]", "Fixed window", "List[int]")


def max_vowels(k):
    return w(f"Maximum Vowels in a Substring of Length {k}", f"max_vowels_{k}", f"Return the maximum number of vowels in any substring of `s` of length {k} (0 if s is shorter).",
             f"best = cur = 0\nfor i, ch in enumerate(s):\n    cur += ch in 'aeiou'\n    if i >= {k}:\n        cur -= s[i - {k}] in 'aeiou'\n    best = max(best, cur)\nreturn best if len(s) >= {k} else 0", f"max([sum(c in 'aeiou' for c in s[i:i + {k}]) for i in range(len(s) - {k} + 1)] or [0])", "Fixed window", params=[("s", "str")], str="abeiu")


def recolors(k):
    return w(f"Minimum Recolors to Get {k} Consecutive Black Blocks", f"min_recolors_{k}", f"`s` has 'W' (white) and 'B' (black) blocks. Return the minimum whites to repaint so that some window of {k} consecutive blocks is all black (len(s) ≥ {k}).",
             f"white = s[:{k}].count('W')\nbest = white\nfor i in range({k}, len(s)):\n    white += (s[i] == 'W') - (s[i - {k}] == 'W')\n    best = min(best, white)\nreturn best", f"min(s[i:i + {k}].count('W') for i in range(len(s) - {k} + 1))", "Fixed window", params=[("s", "str")], str="WB", minlen=k)


def good_substrings(k):
    return w(f"Count Substrings of Size {k} With Distinct Characters", f"good_substrings_{k}", f"Return how many substrings of length {k} have no repeated character.",
             f"count = {{}}\ngood = 0\nfor i, ch in enumerate(s):\n    count[ch] = count.get(ch, 0) + 1\n    if i >= {k}:\n        old = s[i - {k}]\n        count[old] -= 1\n        if count[old] == 0:\n            del count[old]\n    if i >= {k} - 1 and len(count) == {k}:\n        good += 1\nreturn good", f"sum(1 for i in range(len(s) - {k} + 1) if len(set(s[i:i + {k}])) == {k})", "Counting window", params=[("s", "str")], str="abcdefg"[: max(k, 4)])


def max_ones(k):
    return w(f"Most Ones in Any Window of Size {k}", f"most_ones_window_{k}", f"`nums` is binary. Return the largest number of 1s in any window of {k} consecutive elements (0 if len(nums) < {k}).",
             f"best = cur = 0\nfor i, x in enumerate(nums):\n    cur += x\n    if i >= {k}:\n        cur -= nums[i - {k}]\n    if i >= {k} - 1:\n        best = max(best, cur)\nreturn best", f"max([sum(nums[i:i + {k}]) for i in range(len(nums) - {k} + 1)] or [0])", "Fixed window", lo=0, hi=1)


EASY = [distinct_windows(k) for k in range(2, 8)] + [first_negative(k) for k in range(2, 8)] + [max_vowels(k) for k in range(2, 8)] + [recolors(k) for k in range(2, 8)] + [good_substrings(k) for k in range(3, 9)] + [max_ones(k) for k in range(2, 6)]


def flip_zeros(k):
    return w(f"Longest Run of 1s After Flipping At Most {k} Zero{'s' if k != 1 else ''}", f"longest_ones_flip_{k}", f"`nums` is binary. You may flip at most {k} zero{'s' if k != 1 else ''} to 1. Return the length of the longest run of 1s.",
             f"left = zeros = best = 0\nfor right, x in enumerate(nums):\n    zeros += x == 0\n    while zeros > {k}:\n        zeros -= nums[left] == 0\n        left += 1\n    best = max(best, right - left + 1)\nreturn best", f"max([j - i for i in range(len(nums)) for j in range(i + 1, len(nums) + 1) if nums[i:j].count(0) <= {k}] or [0])", "At most K", lo=0, hi=1)


def at_most_distinct(k):
    return w(f"Longest Subarray With At Most {k} Distinct Values", f"longest_subarray_at_most_{k}_distinct", f"Return the length of the longest contiguous subarray containing at most {k} distinct values.",
             f"count = {{}}\nleft = best = 0\nfor right, x in enumerate(nums):\n    count[x] = count.get(x, 0) + 1\n    while len(count) > {k}:\n        count[nums[left]] -= 1\n        if count[nums[left]] == 0:\n            del count[nums[left]]\n        left += 1\n    best = max(best, right - left + 1)\nreturn best", f"max([j - i for i in range(len(nums)) for j in range(i + 1, len(nums) + 1) if len(set(nums[i:j])) <= {k}] or [0])", "At most K", lo=0, hi=4)


def shortest_at_least(k):
    return w(f"Shortest Subarray With Sum At Least {k} (Positive Values)", f"shortest_sum_at_least_{k}", f"All values are positive. Return the length of the shortest contiguous subarray with sum ≥ {k}, or 0 if none exists.",
             f"left = total = 0\nbest = 0\nfor right, x in enumerate(nums):\n    total += x\n    while total >= {k}:\n        if not best or right - left + 1 < best:\n            best = right - left + 1\n        total -= nums[left]\n        left += 1\nreturn best", f"min([j - i for i in range(len(nums)) for j in range(i + 1, len(nums) + 1) if sum(nums[i:j]) >= {k}] or [0])", "Variable window", lo=1, hi=6)


def product_less(k):
    return w(f"Subarrays With Product Less Than {k}", f"product_less_than_{k}", f"All values are positive. Return the number of contiguous subarrays whose product is strictly less than {k}.",
             f"left = 0\nprod = 1\ncount = 0\nfor right, x in enumerate(nums):\n    prod *= x\n    while prod >= {k} and left <= right:\n        prod //= nums[left]\n        left += 1\n    count += right - left + 1\nreturn count", f"sum(1 for i in range(len(nums)) for j in range(i, len(nums)) if __import__('math').prod(nums[i:j + 1]) < {k})", "Variable window", lo=1, hi=5)


def longest_sum_at_most(k):
    return w(f"Longest Subarray With Sum At Most {k} (Non-Negative Values)", f"longest_sum_at_most_{k}", f"All values are non-negative. Return the length of the longest contiguous subarray with sum ≤ {k}.",
             f"left = total = best = 0\nfor right, x in enumerate(nums):\n    total += x\n    while total > {k}:\n        total -= nums[left]\n        left += 1\n    best = max(best, right - left + 1)\nreturn best", f"max([j - i for i in range(len(nums)) for j in range(i + 1, len(nums) + 1) if sum(nums[i:j]) <= {k}] or [0])", "Variable window", lo=0, hi=5)


MED = [flip_zeros(k) for k in range(0, 7)] + [at_most_distinct(k) for k in range(1, 7)] + [shortest_at_least(k) for k in range(5, 15)] + [product_less(k) for k in range(2, 12)] + [longest_sum_at_most(k) for k in range(4, 10)] + [
    w("Fruit Into Baskets", "total_fruit", "Each value is a fruit type. Starting anywhere, pick one fruit per tree moving right; you have two baskets, each holding one type. Return the most fruit you can pick.",
      "count = {}\nleft = best = 0\nfor right, x in enumerate(nums):\n    count[x] = count.get(x, 0) + 1\n    while len(count) > 2:\n        count[nums[left]] -= 1\n        if count[nums[left]] == 0:\n            del count[nums[left]]\n        left += 1\n    best = max(best, right - left + 1)\nreturn best", "max([j - i for i in range(len(nums)) for j in range(i + 1, len(nums) + 1) if len(set(nums[i:j])) <= 2] or [0])", "Variable window", lo=0, hi=4),
]


def distinct_sum(k):
    return w(f"Maximum Sum of Distinct Subarrays of Length {k}", f"max_distinct_window_sum_{k}", f"Return the maximum sum of a window of {k} consecutive elements whose values are all distinct, or 0 if there is none.",
             f"count = {{}}\nwindow = best = 0\nfor i, x in enumerate(nums):\n    count[x] = count.get(x, 0) + 1\n    window += x\n    if i >= {k}:\n        old = nums[i - {k}]\n        count[old] -= 1\n        if count[old] == 0:\n            del count[old]\n        window -= old\n    if i >= {k} - 1 and len(count) == {k}:\n        best = max(best, window)\nreturn best", f"max([sum(nums[i:i + {k}]) for i in range(len(nums) - {k} + 1) if len(set(nums[i:i + {k}])) == {k}] or [0])", "Counting window", lo=1, hi=6)


def window_median(k):
    return w(f"Sliding Window Median of Size {k}", f"window_median_{k}", f"Return the median of every window of {k} consecutive elements (for even {k}, the average of the two middle values).",
             f"import bisect\nwindow = sorted(nums[:{k}])\nout = []\nfor i in range({k}, len(nums) + 1):\n    m = {k} // 2\n    out.append(float(window[m]) if {k} % 2 else (window[m - 1] + window[m]) / 2)\n    if i == len(nums):\n        break\n    window.pop(bisect.bisect_left(window, nums[i - {k}]))\n    bisect.insort(window, nums[i])\nreturn out if len(nums) >= {k} else []",
             f"[(lambda s: float(s[{k} // 2]) if {k} % 2 else (s[{k} // 2 - 1] + s[{k} // 2]) / 2)(sorted(nums[i:i + {k}])) for i in range(len(nums) - {k} + 1)]", "Monotonic deque", "List[float]", compare="float")


def max_appears(k):
    return w(f"Subarrays Where the Maximum Appears At Least {k} Times", f"max_appears_{k}_times", f"Let M be the maximum of `nums`. Return the number of contiguous subarrays in which M appears at least {k} time{'s' if k > 1 else ''}.",
             f"if not nums:\n    return 0\nM = max(nums)\nleft = seen = total = 0\nfor right, x in enumerate(nums):\n    seen += x == M\n    while seen >= {k}:\n        seen -= nums[left] == M\n        left += 1\n    total += left\nreturn total", f"(lambda M: sum(1 for i in range(len(nums)) for j in range(i, len(nums)) if nums[i:j + 1].count(M) >= {k}))(max(nums) if nums else 0)", "Counting window", lo=0, hi=3)


def window_min(k):
    return w(f"Sliding Window Minimum of Size {k}", f"window_min_{k}", f"Return the minimum of every window of {k} consecutive elements, in O(n) with a monotonic deque.",
             f"from collections import deque\ndq = deque()\nout = []\nfor i, x in enumerate(nums):\n    while dq and nums[dq[-1]] >= x:\n        dq.pop()\n    dq.append(i)\n    if dq[0] <= i - {k}:\n        dq.popleft()\n    if i >= {k} - 1:\n        out.append(nums[dq[0]])\nreturn out", f"[min(nums[i:i + {k}]) for i in range(len(nums) - {k} + 1)]", "Monotonic deque", "List[int]")


HARD = [distinct_sum(k) for k in range(2, 9)] + [window_median(k) for k in range(2, 8)] + [max_appears(k) for k in range(1, 7)] + [window_min(k) for k in range(2, 8)] + [
    w("Minimum Swaps to Group All 1s (Circular)", "min_swaps_circular", "`nums` is a binary circular array. Return the minimum number of swaps needed to bring all 1s together.",
      "ones = sum(nums)\nif ones == 0:\n    return 0\nn = len(nums)\ncur = sum(nums[:ones])\nbest = cur\nfor i in range(1, n):\n    cur += nums[(i + ones - 1) % n] - nums[i - 1]\n    best = max(best, cur)\nreturn ones - best", "(lambda k: 0 if k == 0 else k - max(sum((nums + nums)[i:i + k]) for i in range(len(nums))))(sum(nums))", "Fixed window", lo=0, hi=1),
]


def shortest_neg(k):
    return w(f"Shortest Subarray With Sum At Least {k} (Negatives Allowed)", f"shortest_subarray_at_least_{k}", f"Values can be negative. Return the length of the shortest non-empty contiguous subarray with sum ≥ {k}, or -1. Use a monotonic deque of prefix sums.",
             f"from collections import deque\nprefix = [0]\nfor x in nums:\n    prefix.append(prefix[-1] + x)\nbest = len(nums) + 1\ndq = deque()\nfor i, p in enumerate(prefix):\n    while dq and p - prefix[dq[0]] >= {k}:\n        best = min(best, i - dq.popleft())\n    while dq and prefix[dq[-1]] >= p:\n        dq.pop()\n    dq.append(i)\nreturn best if best <= len(nums) else -1",
             f"min([j - i for i in range(len(nums)) for j in range(i + 1, len(nums) + 1) if sum(nums[i:j]) >= {k}] or [-1])", "Monotonic deque", lo=-5, hi=6)


def constrained(k):
    return w(f"Constrained Subsequence Sum With Gap {k}", f"constrained_subset_sum_{k}", f"Choose a non-empty subsequence such that any two consecutive chosen indices are at most {k} apart. Return the maximum possible sum.",
             f"from collections import deque\ndp = []\ndq = deque()\nfor i, x in enumerate(nums):\n    while dq and dq[0] < i - {k}:\n        dq.popleft()\n    best_prev = dp[dq[0]] if dq else 0\n    dp.append(x + max(0, best_prev))\n    while dq and dp[dq[-1]] <= dp[i]:\n        dq.pop()\n    dq.append(i)\nreturn max(dp)",
             f"max(sum(nums[i] for i in c) for L in range(1, len(nums) + 1) for c in __import__('itertools').combinations(range(len(nums)), L) if all(c[t + 1] - c[t] <= {k} for t in range(L - 1)))", "Monotonic deque", nonempty=True, small=True)


ADV = [shortest_neg(k) for k in range(1, 9)] + [constrained(k) for k in range(1, 6)]


def _gen(r, big, v):
    if v.get("small"):
        return (arr(r, False, -6, 6, 1, 9),)
    if v.get("minlen"):
        return (text(r, big, "WB", v["minlen"], v["minlen"] + 10, 300),)
    return gen1(r, big, v)


def _cases(v):
    if v.get("minlen"):
        k = v["minlen"]
        return [("W" * k,), ("B" * k,), (("WB" * k)[: k + 3],)]
    if v.get("small"):
        return [([10, 2, -10, 5, 20],), ([-1, -2, -3],), ([10, -2, -10, -5, 20],)]
    return cases1(v)


COMMON = dict(topic=T, hint="Maintain a window [left, right]; extend right one step at a time and shrink left only when the window breaks the rule.",
              approach="Sliding window: every element enters and leaves the window once, so the work is linear; the brute force checks every window.", time="O(n)", space="O(k)",
              params=[("nums", "List[int]")], ret="int", gen=_gen, cases=_cases, companies=SVC)

FAMILIES = [
    Fam("sw-basic", diff="Basic", variants=BASIC, **COMMON, sub="Fixed window"),
    Fam("sw-easy", diff="Easy", variants=EASY, **COMMON, sub="Fixed window"),
    Fam("sw-medium", diff="Medium", variants=MED, **{**COMMON, "companies": PROD + SVC[:2]}, sub="Variable window"),
    Fam("sw-hard", diff="Hard", variants=HARD, **{**COMMON, "companies": PROD}, sub="Monotonic deque"),
    Fam("sw-adv", diff="Advanced", variants=ADV, **{**COMMON, "companies": PROD}, sub="Monotonic deque"),
]
