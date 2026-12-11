from _lib import P, ints, sorted_ints, word, size

SVC = ["Infosys", "TCS", "Wipro", "Accenture", "Cognizant"]
PROD = ["Amazon", "Microsoft", "Google", "Flipkart", "Adobe"]


def _two_sum_case(r, big):
    """Exactly one valid pair: every value is a multiple of 4 except the answer pair (≡1 and ≡2 mod 4),
    so only that pair can sum to a target ≡ 3 (mod 4)."""
    n = size(r, big, (2, 12))
    span = 5000 if big else 200
    others = [4 * v for v in r.sample(range(-span, span), n - 2)]
    a, b = 4 * r.randint(-span, span) + 1, 4 * r.randint(-span, span) + 2
    nums = others[:]
    nums.insert(r.randint(0, len(nums)), a)
    nums.insert(r.randint(0, len(nums)), b)
    return (nums, a + b)


PROBLEMS = [
    # ================================================================== Hashing
    P(title="Two Sum", topic="Hashing", sub="Complement lookup", diff="Easy", companies=PROD + SVC,
      fn="two_sum", params=[("nums", "List[int]"), ("target", "int")], ret="List[int]",
      statement="Return the indices `[i, j]` (i < j) of the two numbers in `nums` that add up to `target`. Exactly one valid pair exists and all values are distinct.",
      constraints=["2 <= len(nums) <= 10^4", "values are distinct", "exactly one answer exists"],
      solution='''
def two_sum(nums, target):
    seen = {}
    for j, x in enumerate(nums):
        if target - x in seen:
            return [seen[target - x], j]
        seen[x] = j
    return []
''', brute='''
def two_sum(nums, target):
    for i in range(len(nums)):
        for j in range(i + 1, len(nums)):
            if nums[i] + nums[j] == target:
                return [i, j]
    return []
''', hint="For each number, the partner you need is target − x. Have you seen it already?",
      approach="Walk once, storing value → index in a hash map. Before storing x, check whether target − x is already in the map.", time="O(n)", space="O(n)",
      cases=[([2, 7, 11, 15], 9), ([3, 2, 4], 6), ([-3, 4, 3, 90], 0), ([1, 5], 6), ([0, -1, 8, 4], 4)],
      gen=_two_sum_case),

    P(title="First Unique Character", topic="Hashing", sub="Frequency count", diff="Easy", companies=PROD + ["Zoho"],
      fn="first_unique_char", params=[("s", "str")], ret="int",
      statement="Return the index of the first character in `s` that appears exactly once, or -1 if every character repeats.",
      constraints=["0 <= len(s) <= 10^5", "lower-case letters"],
      solution='''
def first_unique_char(s):
    count = {}
    for ch in s:
        count[ch] = count.get(ch, 0) + 1
    for i, ch in enumerate(s):
        if count[ch] == 1:
            return i
    return -1
''', brute="def first_unique_char(s):\n    for i, c in enumerate(s):\n        if s.count(c) == 1:\n            return i\n    return -1",
      hint="Count first, then scan again.", approach="Two passes: build a frequency map, then return the first index whose character has count 1.", time="O(n)", space="O(1) (26 letters)",
      cases=[("leetcode",), ("loveleetcode",), ("aabb",), ("",), ("z",)],
      gen=lambda r, big: (word(r, size(r, big), "abcdefg"),)),

    P(title="Group Anagrams", topic="Hashing", sub="Canonical keys", diff="Medium", companies=PROD,
      fn="group_anagrams", params=[("words", "List[str]")], ret="List[List[str]]", compare="unordered_nested",
      statement="Group the words that are anagrams of each other. Return the groups in any order; words inside a group may be in any order.",
      constraints=["1 <= len(words) <= 10^4", "0 <= len(words[i]) <= 100"],
      solution='''
def group_anagrams(words):
    groups = {}
    for w in words:
        key = "".join(sorted(w))
        groups.setdefault(key, []).append(w)
    return list(groups.values())
''', brute='''
def group_anagrams(words):
    out = []
    for w in words:
        for g in out:
            if sorted(g[0]) == sorted(w):
                g.append(w)
                break
        else:
            out.append([w])
    return out
''', hint="Anagrams become identical when their letters are sorted.",
      approach="Use the sorted letters (or a 26-letter count tuple) as a hash key and collect words under it.", time="O(n · k log k)", space="O(n · k)",
      cases=[(["eat", "tea", "tan", "ate", "nat", "bat"],), ([""],), (["a"],), (["ab", "ba", "ab"],), (["abc", "def"],)],
      gen=lambda r, big: ([word(r, r.randint(0, 4), "abc") for _ in range(size(r, big, (1, 10), 300))],)),

    P(title="Longest Consecutive Sequence", topic="Hashing", sub="Set lookups", diff="Hard", companies=PROD,
      fn="longest_consecutive", params=[("nums", "List[int]")], ret="int",
      statement="Return the length of the longest run of consecutive integers that can be formed from the values in `nums` (in any order). Your algorithm should run in O(n).",
      constraints=["0 <= len(nums) <= 10^5", "-10^9 <= nums[i] <= 10^9"],
      solution='''
def longest_consecutive(nums):
    values = set(nums)
    best = 0
    for x in values:
        if x - 1 not in values:
            y = x
            while y + 1 in values:
                y += 1
            best = max(best, y - x + 1)
    return best
''', brute='''
def longest_consecutive(nums):
    s = sorted(set(nums))
    best = cur = 0
    for i, x in enumerate(s):
        cur = cur + 1 if i and s[i - 1] == x - 1 else 1
        best = max(best, cur)
    return best
''', hint="Only start counting from numbers that begin a run (x − 1 is absent).",
      approach="Put everything in a set. For each x whose predecessor isn't present, walk upward while x+1, x+2… exist. Each number is visited a constant number of times.", time="O(n)", space="O(n)",
      cases=[([100, 4, 200, 1, 3, 2],), ([],), ([7],), ([1, 2, 0, 1],), ([9, 1, 4, 7, 3, -1, 0, 5, 8, -1, 6],)],
      gen=lambda r, big: (ints(r, size(r, big), -30, 30),)),

    P(title="Subarray Sum Equals K", topic="Hashing", sub="Prefix sums", diff="Hard", companies=PROD + ["Goldman Sachs"],
      fn="subarray_sum", params=[("nums", "List[int]"), ("k", "int")], ret="int",
      statement="Return the number of contiguous, non-empty subarrays of `nums` whose sum equals `k`. Values can be negative.",
      constraints=["1 <= len(nums) <= 2 * 10^4", "-1000 <= nums[i] <= 1000"],
      solution='''
def subarray_sum(nums, k):
    count = 0
    prefix = 0
    seen = {0: 1}
    for x in nums:
        prefix += x
        count += seen.get(prefix - k, 0)
        seen[prefix] = seen.get(prefix, 0) + 1
    return count
''', brute='''
def subarray_sum(nums, k):
    c = 0
    for i in range(len(nums)):
        s = 0
        for j in range(i, len(nums)):
            s += nums[j]
            c += s == k
    return c
''', hint="sum(i..j) = prefix[j] − prefix[i−1]. How many earlier prefixes equal prefix − k?",
      approach="Keep a running prefix sum and a count of each prefix seen so far (starting with {0: 1}). At each step add the number of earlier prefixes equal to prefix − k.", time="O(n)", space="O(n)",
      cases=[([1, 1, 1], 2), ([1, 2, 3], 3), ([1], 0), ([-1, -1, 1], 0), ([0, 0, 0], 0)],
      gen=lambda r, big: (ints(r, 600 if big else r.randint(1, 14), -3, 3), r.randint(-3, 3))),

    # ================================================================== Two pointers
    P(title="Remove Duplicates from Sorted Array", topic="Two pointers", sub="Read/write pointers", diff="Basic", companies=SVC,
      fn="remove_duplicates", params=[("nums", "List[int]")], ret="List[int]",
      statement="`nums` is sorted in non-decreasing order. Remove duplicates in place so each value appears once, and return the de-duplicated prefix as a list.",
      constraints=["0 <= len(nums) <= 3 * 10^4", "nums is sorted"],
      solution='''
def remove_duplicates(nums):
    if not nums:
        return []
    write = 1
    for read in range(1, len(nums)):
        if nums[read] != nums[write - 1]:
            nums[write] = nums[read]
            write += 1
    return nums[:write]
''', brute="def remove_duplicates(nums):\n    return sorted(set(nums))",
      hint="Because the array is sorted, duplicates sit next to each other.",
      approach="A write pointer marks the end of the unique prefix; copy each value that differs from the last unique one.", time="O(n)", space="O(1)",
      cases=[([1, 1, 2],), ([0, 0, 1, 1, 1, 2, 2, 3, 3, 4],), ([],), ([5],), ([-3, -3, -3],)],
      gen=lambda r, big: (sorted_ints(r, size(r, big), -10, 10),)),

    P(title="Pair With Target Sum (Sorted)", topic="Two pointers", sub="Opposite ends", diff="Easy", companies=SVC + ["Amazon"],
      fn="pair_sum_sorted", params=[("nums", "List[int]"), ("target", "int")], ret="List[int]",
      statement="`nums` is sorted ascending. Return the 0-based indices `[i, j]` (i < j) of the first pair (smallest i, then smallest j) whose values add to `target`, or `[-1, -1]` if none exists.",
      constraints=["0 <= len(nums) <= 10^5", "nums is sorted"],
      solution='''
def pair_sum_sorted(nums, target):
    best = [-1, -1]
    left, right = 0, len(nums) - 1
    while left < right:
        s = nums[left] + nums[right]
        if s == target:
            # smallest i first; for that i, the smallest j with the same value
            j = right
            while j - 1 > left and nums[j - 1] == nums[right]:
                j -= 1
            return [left, j]
        if s < target:
            left += 1
        else:
            right -= 1
    return best
''', brute='''
def pair_sum_sorted(nums, target):
    for i in range(len(nums)):
        for j in range(i + 1, len(nums)):
            if nums[i] + nums[j] == target:
                return [i, j]
    return [-1, -1]
''', hint="If the sum is too small, move the left pointer right; too big, move the right pointer left.",
      approach="Start at both ends. Each comparison discards one element that can't be part of any answer, so one pass suffices. The first match found by moving `left` monotonically has the smallest i.", time="O(n)", space="O(1)",
      cases=[([1, 2, 4, 7, 11, 15], 15), ([2, 7, 11, 15], 9), ([], 3), ([5], 10), ([1, 1, 3, 3], 4), ([-4, -1, 0, 3], 10)],
      gen=lambda r, big: (sorted_ints(r, size(r, big), -20, 20), r.randint(-25, 25))),

    P(title="Container With Most Water", topic="Two pointers", sub="Greedy shrink", diff="Medium", companies=PROD,
      fn="max_area", params=[("height", "List[int]")], ret="int",
      statement="Lines are drawn at x = i with height `height[i]`. Choose two lines that, with the x-axis, hold the most water. Return that maximum area.",
      constraints=["2 <= len(height) <= 10^5", "0 <= height[i] <= 10^4"],
      solution='''
def max_area(height):
    left, right = 0, len(height) - 1
    best = 0
    while left < right:
        h = min(height[left], height[right])
        best = max(best, h * (right - left))
        if height[left] < height[right]:
            left += 1
        else:
            right -= 1
    return best
''', brute='''
def max_area(height):
    best = 0
    for i in range(len(height)):
        for j in range(i + 1, len(height)):
            best = max(best, min(height[i], height[j]) * (j - i))
    return best
''', hint="The shorter line limits the area — moving the taller one inward can never help.",
      approach="Start with the widest container. Always move the pointer at the shorter line inward, since that's the only move that might find a taller limiting line.", time="O(n)", space="O(1)",
      cases=[([1, 8, 6, 2, 5, 4, 8, 3, 7],), ([1, 1],), ([4, 3, 2, 1, 4],), ([0, 0, 0],), ([1, 2, 1],)],
      gen=lambda r, big: (ints(r, size(r, big, (2, 12)), 0, 30),)),

    P(title="Three Sum", topic="Two pointers", sub="Sort + two pointers", diff="Hard", companies=PROD,
      fn="three_sum", params=[("nums", "List[int]")], ret="List[List[int]]", compare="unordered_nested",
      statement="Return all unique triplets `[a, b, c]` from `nums` (different indices) with a + b + c = 0. The order of triplets and of numbers inside a triplet doesn't matter.",
      constraints=["3 <= len(nums) <= 3000", "-10^5 <= nums[i] <= 10^5"],
      solution='''
def three_sum(nums):
    nums = sorted(nums)
    out = []
    for i in range(len(nums) - 2):
        if i and nums[i] == nums[i - 1]:
            continue
        left, right = i + 1, len(nums) - 1
        while left < right:
            s = nums[i] + nums[left] + nums[right]
            if s < 0:
                left += 1
            elif s > 0:
                right -= 1
            else:
                out.append([nums[i], nums[left], nums[right]])
                left += 1
                while left < right and nums[left] == nums[left - 1]:
                    left += 1
                right -= 1
    return out
''', brute='''
def three_sum(nums):
    found = set()
    n = len(nums)
    for i in range(n):
        for j in range(i + 1, n):
            for k in range(j + 1, n):
                if nums[i] + nums[j] + nums[k] == 0:
                    found.add(tuple(sorted((nums[i], nums[j], nums[k]))))
    return [list(t) for t in found]
''', hint="Sort first; fix one number and solve two-sum on the rest with two pointers. Skip equal neighbours to avoid duplicates.",
      approach="Sort. For each i (skipping duplicates), run two pointers on i+1..n−1 looking for −nums[i]; after a hit, skip repeated values on the left.", time="O(n²)", space="O(1) extra (besides sorting)",
      cases=[([-1, 0, 1, 2, -1, -4],), ([0, 1, 1],), ([0, 0, 0],), ([0, 0, 0, 0],), ([-2, 0, 1, 1, 2],)],
      gen=lambda r, big: (ints(r, 60 if big else r.randint(3, 12), -6, 6),)),

    P(title="Trapping Rain Water", topic="Two pointers", sub="Left/right maxima", diff="Advanced", companies=PROD + ["Goldman Sachs"],
      fn="trap", params=[("height", "List[int]")], ret="int",
      statement="Given bar heights of width 1, compute how much rain water is trapped between the bars.",
      constraints=["0 <= len(height) <= 2 * 10^4", "0 <= height[i] <= 10^5"],
      solution='''
def trap(height):
    left, right = 0, len(height) - 1
    left_max = right_max = 0
    water = 0
    while left < right:
        if height[left] < height[right]:
            left_max = max(left_max, height[left])
            water += left_max - height[left]
            left += 1
        else:
            right_max = max(right_max, height[right])
            water += right_max - height[right]
            right -= 1
    return water
''', brute='''
def trap(height):
    w = 0
    for i in range(len(height)):
        w += max(0, min(max(height[:i + 1]), max(height[i:])) - height[i])
    return w
''', hint="Water above bar i = min(tallest bar to its left, tallest to its right) − height[i].",
      approach="Two pointers: the side with the smaller bar is bounded by its own running maximum, so its water can be settled immediately. Move that side inward.", time="O(n)", space="O(1)",
      cases=[([0, 1, 0, 2, 1, 0, 1, 3, 2, 1, 2, 1],), ([4, 2, 0, 3, 2, 5],), ([],), ([3],), ([1, 2, 3, 4],), ([5, 0, 5],)],
      gen=lambda r, big: (ints(r, size(r, big, (0, 14), 400), 0, 8),)),

    # ================================================================== Sliding window
    P(title="Maximum Sum of K Consecutive Elements", topic="Sliding window", sub="Fixed window", diff="Easy", companies=SVC + ["Amazon"],
      fn="max_sum_k", params=[("nums", "List[int]"), ("k", "int")], ret="int",
      statement="Return the maximum sum of any `k` consecutive elements of `nums`.",
      constraints=["1 <= k <= len(nums) <= 10^5"],
      solution='''
def max_sum_k(nums, k):
    window = sum(nums[:k])
    best = window
    for right in range(k, len(nums)):
        window += nums[right] - nums[right - k]
        best = max(best, window)
    return best
''', brute="def max_sum_k(nums, k):\n    return max(sum(nums[i:i + k]) for i in range(len(nums) - k + 1))",
      hint="When the window slides by one, only two elements change.",
      approach="Compute the first window's sum, then slide: add the entering element, subtract the leaving one, track the best.", time="O(n)", space="O(1)",
      cases=[([2, 1, 5, 1, 3, 2], 3), ([5], 1), ([-1, -2, -3], 2), ([4, 4, 4, 4], 4), ([1, -1, 5, -2, 3], 2)],
      gen=lambda r, big: (lambda xs: (xs, r.randint(1, len(xs))))(ints(r, size(r, big), -20, 20))),

    P(title="Longest Substring Without Repeating Characters", topic="Sliding window", sub="Variable window", diff="Medium", companies=PROD + SVC,
      fn="length_of_longest_substring", params=[("s", "str")], ret="int",
      statement="Return the length of the longest substring of `s` with no repeated characters.",
      constraints=["0 <= len(s) <= 5 * 10^4"],
      solution='''
def length_of_longest_substring(s):
    last = {}
    left = 0
    best = 0
    for right in range(len(s)):
        ch = s[right]
        if ch in last and last[ch] >= left:
            left = last[ch] + 1
        last[ch] = right
        best = max(best, right - left + 1)
    return best
''', brute='''
def length_of_longest_substring(s):
    best = 0
    for i in range(len(s)):
        for j in range(i, len(s)):
            if len(set(s[i:j + 1])) == j - i + 1:
                best = max(best, j - i + 1)
    return best
''', hint="Grow the window to the right; when a character repeats, jump the left edge past its previous position.",
      approach="Keep the last index of each character. If s[right] was seen inside the window, move left to one past it. The window is always duplicate-free.", time="O(n)", space="O(alphabet)",
      cases=[("abcabcbb",), ("bbbbb",), ("pwwkew",), ("",), (" ",), ("dvdf",)],
      gen=lambda r, big: (word(r, 300 if big else r.randint(0, 14), "abcdef"),)),

    P(title="Minimum Size Subarray Sum", topic="Sliding window", sub="Shrinking window", diff="Medium", companies=PROD,
      fn="min_subarray_len", params=[("target", "int"), ("nums", "List[int]")], ret="int",
      statement="`nums` contains positive integers. Return the minimal length of a contiguous subarray whose sum is at least `target`, or 0 if there is none.",
      constraints=["1 <= target <= 10^9", "1 <= nums[i] <= 10^4"],
      solution='''
def min_subarray_len(target, nums):
    left = 0
    total = 0
    best = float("inf")
    for right in range(len(nums)):
        total += nums[right]
        while total >= target:
            best = min(best, right - left + 1)
            total -= nums[left]
            left += 1
    return 0 if best == float("inf") else best
''', brute='''
def min_subarray_len(target, nums):
    best = 0
    for i in range(len(nums)):
        s = 0
        for j in range(i, len(nums)):
            s += nums[j]
            if s >= target:
                if best == 0 or j - i + 1 < best:
                    best = j - i + 1
                break
    return best
''', hint="All numbers are positive, so shrinking the window always lowers the sum.",
      approach="Expand right; while the sum meets the target, record the length and shrink from the left.", time="O(n)", space="O(1)",
      cases=[(7, [2, 3, 1, 2, 4, 3]), (4, [1, 4, 4]), (11, [1, 1, 1, 1, 1, 1, 1, 1]), (5, [5]), (100, [])],
      gen=lambda r, big: (r.randint(1, 40), ints(r, size(r, big, (0, 14)), 1, 9))),

    P(title="Sliding Window Maximum", topic="Sliding window", sub="Monotonic deque", diff="Hard", companies=PROD,
      fn="max_sliding_window", params=[("nums", "List[int]"), ("k", "int")], ret="List[int]",
      statement="A window of size `k` slides from the left to the right of `nums`. Return the maximum of each window.",
      constraints=["1 <= k <= len(nums) <= 10^5"],
      solution='''
from collections import deque

def max_sliding_window(nums, k):
    dq = deque()  # indices, values decreasing
    out = []
    for i in range(len(nums)):
        while dq and nums[dq[-1]] <= nums[i]:
            dq.pop()
        dq.append(i)
        if dq[0] <= i - k:
            dq.popleft()
        if i >= k - 1:
            out.append(nums[dq[0]])
    return out
''', brute="def max_sliding_window(nums, k):\n    return [max(nums[i:i + k]) for i in range(len(nums) - k + 1)]",
      hint="Keep candidate indices in a deque whose values are decreasing; the front is the window maximum.",
      approach="Before pushing i, pop smaller values from the back (they can never be a maximum again). Drop the front if it left the window. The front is each window's maximum.", time="O(n)", space="O(k)",
      cases=[([1, 3, -1, -3, 5, 3, 6, 7], 3), ([1], 1), ([9, 8, 7, 6], 2), ([4, 4, 4], 3), ([1, -1], 1)],
      gen=lambda r, big: (lambda xs: (xs, r.randint(1, len(xs))))(ints(r, size(r, big), -30, 30))),

    P(title="Minimum Window Substring", topic="Sliding window", sub="Counting window", diff="Advanced", companies=PROD,
      fn="min_window", params=[("s", "str"), ("t", "str")], ret="str",
      statement="Return the shortest substring of `s` that contains every character of `t` (with multiplicity). If several have the same length, return the leftmost. Return an empty string if none exists.",
      constraints=["1 <= len(s), len(t) <= 10^5"],
      solution='''
def min_window(s, t):
    need = {}
    for ch in t:
        need[ch] = need.get(ch, 0) + 1
    missing = len(t)
    left = 0
    best = (float("inf"), 0, 0)
    for right, ch in enumerate(s):
        if need.get(ch, 0) > 0:
            missing -= 1
        need[ch] = need.get(ch, 0) - 1
        while missing == 0:
            if right - left + 1 < best[0]:
                best = (right - left + 1, left, right + 1)
            need[s[left]] += 1
            if need[s[left]] > 0:
                missing += 1
            left += 1
    return s[best[1]:best[2]] if best[0] != float("inf") else ""
''', brute='''
from collections import Counter
def min_window(s, t):
    need = Counter(t)
    best = ""
    for i in range(len(s)):
        for j in range(i, len(s)):
            if not need - Counter(s[i:j + 1]):
                if not best or j - i + 1 < len(best):
                    best = s[i:j + 1]
                break
    return best
''', hint="Expand right until the window covers t, then shrink from the left while it still does.",
      approach="Track how many characters of t are still missing. Expand right; once nothing is missing, shrink left as far as possible, recording the best window.", time="O(|s| + |t|)", space="O(alphabet)",
      cases=[("ADOBECODEBANC", "ABC"), ("a", "a"), ("a", "aa"), ("ab", "b"), ("aaflslflsldkalskaaa", "aaa")],
      gen=lambda r, big: (word(r, 120 if big else r.randint(1, 14), "abc"), word(r, r.randint(1, 3), "abc"))),
]
