"""Heap: the classic priority-queue interview problems (size-k heaps, two heaps, k-way merge, scheduling,
counting + heap). One idea per problem; every problem has an independent brute-force / simulation oracle."""
from _fam import Fam

T = "Heap"
SVC = ["TCS", "Infosys", "Wipro", "Accenture", "Cognizant"]
PROD = ["Amazon", "Microsoft", "Google", "Flipkart", "Adobe"]
FIN = ["Goldman Sachs", "Morgan Stanley", "D. E. Shaw", "Amazon", "Uber"]


def pp(s):
    """'a: List[int]; k: int' -> [('a', 'List[int]'), ('k', 'int')]"""
    out = []
    for part in s.split(";"):
        n, t = part.split(":", 1)
        out.append((n.strip(), t.strip()))
    return out


def X(title, diff, sub, fn, params, ret, st, sol, brute, hint, appr, time, space, cases, gen, cons=(), comp=None, **kw):
    return dict(title=title, diff=diff, sub=sub, fn=fn, params=pp(params), ret=ret, statement=st, solution=sol, brute=brute,
                hint=hint, approach=appr, time=time, space=space, cases=list(cases), gen=(lambda r, big, v, g=gen: g(r, big)),
                constraints=list(cons), companies=list(comp or PROD), **kw)


def rl(r, n, lo, hi):
    return [r.randint(lo, hi) for _ in range(n)]


def sz(r, big, large, lo=1, hi=10):
    return large if big else r.randint(lo, hi)


def sorted_lists(r, k, ln, lo=-50, hi=50):
    return [sorted(rl(r, r.randint(0, ln), lo, hi)) for _ in range(k)]


ALL = []
A = ALL.append

# ====================================================================== Basic
A(X("K Smallest Elements in Sorted Order", "Basic", "Size-k heap", "k_smallest", "nums: List[int]; k: int", "List[int]",
    "Given an integer array `nums` and an integer `k`, return the `k` smallest values of `nums` in ascending order (duplicates count separately).",
    '''
import heapq

def k_smallest(nums, k):
    heap = []                      # max-heap (values negated) holding the k smallest seen so far
    for x in nums:
        heapq.heappush(heap, -x)
        if len(heap) > k:
            heapq.heappop(heap)    # drop the largest of the k + 1
    return sorted(-x for x in heap)
''', "def k_smallest(nums, k):\n    return sorted(nums)[:k]\n",
    "Keep a heap that never holds more than k values. Which value should be thrown out when it overflows?",
    "1) Walk through the array keeping a max-heap of the k smallest values seen so far (Python only has a min-heap, so store negated values). "
    "2) Push each value; if the heap now holds k + 1 values, pop the largest — it can never be among the k smallest. "
    "3) After the scan the heap holds exactly the k smallest values; sort them for the answer. "
    "This costs O(n log k) instead of O(n log n) for a full sort, which matters when k is much smaller than n.",
    "O(n log k)", "O(k)",
    [([7, 10, 4, 3, 20, 15], 3), ([5], 1), ([2, 2, 1, 2], 2), ([-1, -3, 0], 0), ([4, -2, 9, -2], 4)],
    lambda r, big: (lambda n: (rl(r, n, -1000, 1000), r.randint(0, n)))(sz(r, big, 3000, 1, 12)),
    cons=["1 ≤ len(nums) ≤ 3000", "0 ≤ k ≤ len(nums)", "−10^4 ≤ nums[i] ≤ 10^4"], comp=SVC + PROD[:2]))

A(X("Sum of the K Largest Elements", "Basic", "Size-k heap", "k_largest_sum", "nums: List[int]; k: int", "int",
    "Return the sum of the `k` largest values in `nums` (duplicates count separately).",
    '''
import heapq

def k_largest_sum(nums, k):
    heap = []                      # min-heap of the k largest values seen so far
    for x in nums:
        if len(heap) < k:
            heapq.heappush(heap, x)
        elif heap and x > heap[0]:
            heapq.heapreplace(heap, x)
    return sum(heap)
''', "def k_largest_sum(nums, k):\n    return sum(sorted(nums, reverse=True)[:k])\n",
    "A min-heap of size k always exposes the smallest of the current 'top k' — the one to replace.",
    "1) Keep a min-heap of at most k values: the k largest seen so far. "
    "2) While it has fewer than k values, just push. "
    "3) Otherwise compare the new value with the heap top (the smallest of the top k); if the new value is bigger, replace the top. "
    "4) At the end the heap holds the k largest values; return their sum.",
    "O(n log k)", "O(k)",
    [([1, 23, 12, 9, 30, 2, 50], 3), ([4], 1), ([-5, -1, -3], 2), ([6, 6, 6], 0), ([0, 5, 5, 2], 3)],
    lambda r, big: (lambda n: (rl(r, n, -1000, 1000), r.randint(0, n)))(sz(r, big, 3000, 1, 12)),
    cons=["1 ≤ len(nums) ≤ 3000", "0 ≤ k ≤ len(nums)"], comp=SVC + PROD[:2]))

A(X("Kth Smallest Element in an Array", "Basic", "Size-k heap", "kth_smallest", "nums: List[int]; k: int", "int",
    "Return the `k`-th smallest value of `nums` in sorted order (1-based; duplicates count separately).",
    '''
import heapq

def kth_smallest(nums, k):
    heap = []                      # max-heap (negated) of the k smallest values
    for x in nums:
        heapq.heappush(heap, -x)
        if len(heap) > k:
            heapq.heappop(heap)
    return -heap[0]
''', "def kth_smallest(nums, k):\n    return sorted(nums)[k - 1]\n",
    "Mirror of the k-th largest trick: keep the k smallest values in a max-heap.",
    "1) Maintain a max-heap (store −x in Python's min-heap) containing the k smallest values seen so far. "
    "2) Push every value; when the size exceeds k, pop the maximum. "
    "3) After the scan the heap holds the k smallest values and its top — the largest of them — is the k-th smallest.",
    "O(n log k)", "O(k)",
    [([7, 10, 4, 3, 20, 15], 3), ([1], 1), ([3, 3, 1, 2], 3), ([-2, -8, 0, 5], 1), ([9, 8, 7, 6], 4)],
    lambda r, big: (lambda n: (rl(r, n, -1000, 1000), r.randint(1, n)))(sz(r, big, 3000, 1, 12)),
    cons=["1 ≤ k ≤ len(nums) ≤ 3000"], comp=SVC + PROD[:2]))

A(X("Last Stone Weight", "Basic", "Scheduling", "last_stone_weight", "stones: List[int]", "int",
    "Each turn, take the two heaviest stones x ≤ y and smash them: if x == y both are destroyed, otherwise only one stone of weight y − x remains. "
    "Repeat until at most one stone is left and return its weight (0 if none is left).",
    '''
import heapq

def last_stone_weight(stones):
    heap = [-s for s in stones]
    heapq.heapify(heap)
    while len(heap) > 1:
        y = -heapq.heappop(heap)
        x = -heapq.heappop(heap)
        if y != x:
            heapq.heappush(heap, -(y - x))
    return -heap[0] if heap else 0
''', '''
def last_stone_weight(stones):
    s = list(stones)
    while len(s) > 1:
        s.sort()
        y, x = s.pop(), s.pop()
        if y != x:
            s.append(y - x)
    return s[0] if s else 0
''', "You need the two largest values again and again while values keep changing — a max-heap.",
    "1) Put all weights into a max-heap (negate for Python's heapq). "
    "2) While at least two stones remain, pop the two largest y ≥ x. "
    "3) If they differ, push y − x back; otherwise both disappear. "
    "4) Return the remaining weight, or 0 if the heap is empty. Each round removes at least one stone, so there are at most n rounds of O(log n) work.",
    "O(n log n)", "O(n)",
    [([2, 7, 4, 1, 8, 1],), ([1],), ([3, 3],), ([10, 4],), ([5, 5, 5],)],
    lambda r, big: (rl(r, sz(r, big, 2000, 1, 10), 1, 1000),),
    cons=["1 ≤ len(stones) ≤ 2000", "1 ≤ stones[i] ≤ 1000"], comp=PROD + SVC[:2]))

A(X("Shrink the Richest Pile K Times", "Basic", "Scheduling", "pick_gifts", "gifts: List[int]; k: int", "int",
    "`gifts[i]` is the number of gifts in pile i. Each second you pick the pile with the most gifts (any one of them if tied) and leave only ⌊√x⌋ gifts in it, where x was its size. "
    "Return the total number of gifts left after `k` seconds.",
    '''
import heapq, math

def pick_gifts(gifts, k):
    heap = [-g for g in gifts]
    heapq.heapify(heap)
    for _ in range(k):
        x = -heapq.heappop(heap)
        heapq.heappush(heap, -math.isqrt(x))
    return -sum(heap)
''', '''
import math

def pick_gifts(gifts, k):
    g = list(gifts)
    for _ in range(k):
        i = g.index(max(g))
        g[i] = math.isqrt(g[i])
    return sum(g)
''', "Every second needs the current maximum — keep the piles in a max-heap.",
    "1) Build a max-heap of the pile sizes (negated values in heapq). "
    "2) Repeat k times: pop the largest pile x and push back ⌊√x⌋ (math.isqrt avoids floating-point error). "
    "3) Return the sum of what is left. Ties don't matter because tied piles have the same size.",
    "O(n + k log n)", "O(n)",
    [([25, 64, 9, 4, 100], 4), ([1, 1, 1, 1], 4), ([5], 0), ([16], 3), ([2, 3], 1)],
    lambda r, big: (rl(r, sz(r, big, 1000, 1, 10), 1, 10**6), r.randint(0, 1000 if big else 12)),
    cons=["1 ≤ len(gifts) ≤ 1000", "1 ≤ gifts[i] ≤ 10^6", "0 ≤ k ≤ 1000"]))

A(X("Minimum Cost to Connect Ropes", "Basic", "Scheduling", "connect_ropes", "ropes: List[int]", "int",
    "You have ropes of the given lengths. Joining two ropes of lengths a and b costs a + b and produces one rope of length a + b. "
    "Return the minimum total cost to join all ropes into one (0 if there is only one rope).",
    '''
import heapq

def connect_ropes(ropes):
    heap = list(ropes)
    heapq.heapify(heap)
    cost = 0
    while len(heap) > 1:
        a = heapq.heappop(heap)
        b = heapq.heappop(heap)
        cost += a + b
        heapq.heappush(heap, a + b)
    return cost
''', '''
def connect_ropes(ropes):
    s, cost = sorted(ropes), 0
    while len(s) > 1:
        a, b = s[0], s[1]
        s = sorted(s[2:] + [a + b])
        cost += a + b
    return cost
''', "A rope's length is paid again every time the rope takes part in a later join. Which ropes should be joined first?",
    "1) Long ropes should take part in as few joins as possible, so always join the two shortest ropes available (the same reasoning as Huffman coding). "
    "2) Keep all lengths in a min-heap. "
    "3) Pop the two smallest, add their sum to the cost, and push the joined rope back. "
    "4) Stop when one rope is left.",
    "O(n log n)", "O(n)",
    [([4, 3, 2, 6],), ([5],), ([1, 1],), ([4, 2, 7, 6, 9],), ([10, 10, 10],)],
    lambda r, big: (rl(r, sz(r, big, 400, 1, 10), 1, 1000),),
    cons=["1 ≤ len(ropes) ≤ 10^4", "1 ≤ ropes[i] ≤ 1000"], comp=SVC + PROD[:3]))

A(X("First M Values of Merged Sorted Arrays", "Basic", "K-way merge", "first_m_merged", "arrays: List[List[int]]; m: int", "List[int]",
    "You are given several arrays, each sorted in ascending order. Return the `m` smallest values of all arrays together, in ascending order, without merging everything.",
    '''
import heapq

def first_m_merged(arrays, m):
    heap = [(a[0], i, 0) for i, a in enumerate(arrays) if a]
    heapq.heapify(heap)
    out = []
    while heap and len(out) < m:
        val, i, j = heapq.heappop(heap)
        out.append(val)
        if j + 1 < len(arrays[i]):
            heapq.heappush(heap, (arrays[i][j + 1], i, j + 1))
    return out
''', "def first_m_merged(arrays, m):\n    return sorted(x for a in arrays for x in a)[:m]\n",
    "The next smallest value overall is always the smallest of the arrays' current front elements.",
    "1) Push the first element of every non-empty array into a min-heap as (value, array index, position). "
    "2) Pop the minimum, append it to the answer, and push the next element of that same array (if any). "
    "3) Stop after m pops. Only k entries are ever in the heap, so each step is O(log k) and you never touch elements beyond the first m.",
    "O(k + m log k)", "O(k)",
    [([[1, 4, 7], [2, 5], [3, 6, 9]], 5), ([[5]], 1), ([[], [1, 1]], 2), ([[-3, 0], [-3, 2]], 0), ([[2, 2], [2]], 3)],
    lambda r, big: (lambda a: (a, r.randint(0, sum(map(len, a)))))(sorted_lists(r, 50 if big else r.randint(1, 4), 60 if big else 5)),
    cons=["1 ≤ k ≤ 50 arrays", "0 ≤ m ≤ total number of elements"]))

A(X("Median of an Array With Two Heaps", "Basic", "Two heaps", "median_two_heaps", "nums: List[int]", "float",
    "Return the median of the non-empty array `nums` (the middle value after sorting, or the average of the two middle values when the length is even). "
    "Practise the two-heap split: a max-heap for the smaller half and a min-heap for the larger half.",
    '''
import heapq

def median_two_heaps(nums):
    low, high = [], []             # low: max-heap (negated) of the smaller half, high: min-heap of the larger half
    for x in nums:
        heapq.heappush(low, -x)
        heapq.heappush(high, -heapq.heappop(low))   # move low's largest to high
        if len(high) > len(low):
            heapq.heappush(low, -heapq.heappop(high))
    if len(low) > len(high):
        return float(-low[0])
    return (-low[0] + high[0]) / 2
''', '''
def median_two_heaps(nums):
    s = sorted(nums)
    n = len(s)
    return float(s[n // 2]) if n % 2 else (s[n // 2 - 1] + s[n // 2]) / 2
''', "If every value in `low` is ≤ every value in `high` and their sizes differ by at most one, where is the median?",
    "1) Keep two heaps: `low` (max-heap) holds the smaller half and `high` (min-heap) holds the larger half. "
    "2) Insert each value into `low`, then move `low`'s maximum into `high` — this keeps every value of `low` ≤ every value of `high`. "
    "3) If `high` became bigger than `low`, move its minimum back, so `low` has the same size or one more. "
    "4) Odd count: the median is `low`'s top. Even count: the average of both tops. "
    "This same structure answers the median after every insertion, which is why it is worth learning on a simple case first.",
    "O(n log n)", "O(n)",
    [([3, 1, 2],), ([4, 1, 3, 2],), ([7],), ([5, 5],), ([-1, -10, 4, 0, 8, 8],)],
    lambda r, big: (rl(r, sz(r, big, 3000, 1, 12), -1000, 1000),),
    compare="float", cons=["1 ≤ len(nums) ≤ 3000"], comp=SVC + PROD[:2]))

A(X("Sort Array by Increasing Frequency", "Basic", "Counting + heap", "frequency_sort_values", "nums: List[int]", "List[int]",
    "Sort `nums` so that values that occur less often come first. Values with the same frequency are ordered from largest to smallest. Return the sorted array.",
    '''
import heapq
from collections import Counter

def frequency_sort_values(nums):
    count = Counter(nums)
    heap = [(c, -v) for v, c in count.items()]   # rarest first, then larger value first
    heapq.heapify(heap)
    out = []
    while heap:
        c, neg_v = heapq.heappop(heap)
        out.extend([-neg_v] * c)
    return out
''', '''
def frequency_sort_values(nums):
    return sorted(nums, key=lambda x: (nums.count(x), -x))
''', "Count each value first; then order the distinct values by (frequency, −value).",
    "1) Count occurrences with a hash map. "
    "2) Push one entry per distinct value into a min-heap keyed by (frequency, −value): low frequency first, and for equal frequency the larger value first. "
    "3) Pop entries in order and write each value `frequency` times. "
    "Sorting the distinct values by the same key works too — the heap just makes the ordering rule explicit.",
    "O(n + d log d)", "O(d)",
    [([1, 1, 2, 2, 2, 3],), ([2, 3, 1, 3, 2],), ([-1, 1, -6, 4, 5, -6, 1, 4, 1],), ([9],), ([4, 4, 4],)],
    lambda r, big: (rl(r, sz(r, big, 1500, 1, 12), -30, 30),),
    cons=["1 ≤ len(nums) ≤ 1500", "−100 ≤ nums[i] ≤ 100"]))

A(X("Kth Largest Element in a Stream", "Basic", "Size-k heap", "kth_largest_stream", "k: int; nums: List[int]; adds: List[int]", "List[int]",
    "A stream starts with the values in `nums`. Then the values in `adds` arrive one at a time. After each arrival, record the `k`-th largest value seen so far (duplicates count separately). "
    "Return the recorded values. It is guaranteed that at least k values exist after the first arrival.",
    '''
import heapq

def kth_largest_stream(k, nums, adds):
    heap = []                     # min-heap holding the k largest values so far
    def add(x):
        heapq.heappush(heap, x)
        if len(heap) > k:
            heapq.heappop(heap)
    for x in nums:
        add(x)
    out = []
    for x in adds:
        add(x)
        out.append(heap[0])
    return out
''', '''
def kth_largest_stream(k, nums, adds):
    seen, out = list(nums), []
    for x in adds:
        seen.append(x)
        out.append(sorted(seen, reverse=True)[k - 1])
    return out
''', "You only ever need the top k values; the k-th largest is the smallest of them.",
    "1) Keep a min-heap containing the k largest values seen so far. "
    "2) Adding a value: push it, and if the heap now has k + 1 values pop the smallest — it can never become the k-th largest again because values are never removed from the stream. "
    "3) After each arrival the heap top is the k-th largest. Each arrival costs O(log k).",
    "O((n + q) log k)", "O(k)",
    [(3, [4, 5, 8, 2], [3, 5, 10, 9, 4]), (1, [], [-3, -2, -4]), (2, [0], [-1, 1, -2]), (3, [5, 5], [5, 1]), (1, [7], [])],
    lambda r, big: (lambda k: (k, rl(r, r.randint(k - 1, k + (300 if big else 5)), -100, 100), rl(r, 400 if big else r.randint(0, 8), -100, 100)))(r.randint(1, 50 if big else 4)),
    cons=["1 ≤ k ≤ 10^4", "0 ≤ len(nums), len(adds) ≤ 10^4", "len(nums) ≥ k − 1"], comp=PROD + SVC[:1]))

# ====================================================================== Easy
def k_sorted(r, big):
    n = sz(r, big, 3000, 0, 12)
    k = r.randint(0, 30 if big else 4)
    s = sorted(rl(r, n, -500, 500))
    for i in range(0, n, k + 1):                    # shuffling inside blocks of k + 1 moves each value ≤ k places
        block = s[i:i + k + 1]
        r.shuffle(block)
        s[i:i + k + 1] = block
    return (s, k)


A(X("Sort a K-Sorted Array", "Easy", "Size-k heap", "sort_k_sorted", "nums: List[int]; k: int", "List[int]",
    "Every value of `nums` is at most `k` positions away from where it would be in the sorted array. Return the sorted array in O(n log k) time.",
    '''
import heapq

def sort_k_sorted(nums, k):
    heap, out = [], []
    for x in nums:
        heapq.heappush(heap, x)
        if len(heap) > k:            # the smallest of a window of k + 1 values is final
            out.append(heapq.heappop(heap))
    while heap:
        out.append(heapq.heappop(heap))
    return out
''', "def sort_k_sorted(nums, k):\n    return sorted(nums)\n",
    "The value that belongs at position 0 must be among the first k + 1 elements. What about position 1?",
    "1) The value that belongs at sorted position i sits somewhere in nums[i − k .. i + k]. "
    "2) So once k + 1 values have been read, the smallest of them is definitely the next value of the sorted output. "
    "3) Keep a min-heap of at most k + 1 values: push the next value, and whenever the heap holds more than k values pop its minimum to the output. "
    "4) After the input ends, pop the rest. The heap never exceeds k + 1 values, giving O(n log k).",
    "O(n log k)", "O(k)",
    [([6, 5, 3, 2, 8, 10, 9], 3), ([], 2), ([1], 0), ([2, 1, 4, 3], 1), ([3, 3, 1, 1], 2)],
    k_sorted, cons=["0 ≤ len(nums) ≤ 3000", "0 ≤ k < max(1, len(nums))"], comp=PROD + SVC[:2]))


def pts(r, big):
    n = sz(r, big, 2000, 1, 10)
    p = [[r.randint(-20, 20), r.randint(-20, 20)] for _ in range(n)]
    return (p, r.randint(1, n))


A(X("K Closest Points to the Origin", "Easy", "Size-k heap", "k_closest_points", "points: List[List[int]]; k: int", "List[List[int]]",
    "Given points `[x, y]` on a plane, return the `k` points closest to the origin (Euclidean distance). "
    "List them from closest to farthest; break distance ties by smaller x, then smaller y.",
    '''
import heapq

def k_closest_points(points, k):
    heap = []                                   # max-heap of the k best, keyed by negated (dist, x, y)
    for x, y in points:
        key = (-(x * x + y * y), -x, -y)
        if len(heap) < k:
            heapq.heappush(heap, key)
        elif key > heap[0]:                     # strictly better than the worst kept point
            heapq.heapreplace(heap, key)
    best = sorted((-d, -x, -y) for d, x, y in heap)
    return [[x, y] for _, x, y in best]
''', '''
def k_closest_points(points, k):
    s = sorted(points, key=lambda p: (p[0] * p[0] + p[1] * p[1], p[0], p[1]))
    return [list(p) for p in s[:k]]
''', "Compare squared distances (no square roots needed) and keep only the k best in a max-heap.",
    "1) The rank of a point is the tuple (x² + y², x, y); smaller is better. Squared distance keeps everything in integers. "
    "2) Keep a max-heap of the k best tuples seen so far (negate the tuple so heapq's min-heap acts as a max-heap). "
    "3) For each point, push while the heap has fewer than k entries; otherwise replace the worst kept point if the new one ranks better. "
    "4) Sort the k survivors by rank for the output. Total O(n log k), which beats sorting when k ≪ n.",
    "O(n log k)", "O(k)",
    [([[1, 3], [-2, 2]], 1), ([[3, 3], [5, -1], [-2, 4]], 2), ([[0, 0]], 1), ([[1, 0], [0, 1], [-1, 0], [0, -1]], 3), ([[2, 2], [2, 2], [1, 1]], 2)],
    pts, cons=["1 ≤ k ≤ len(points) ≤ 2000", "−10^4 ≤ x, y ≤ 10^4"]))


def close_x(r, big):
    n = sz(r, big, 2000, 1, 10)
    return (sorted(rl(r, n, -100, 100)), r.randint(1, n), r.randint(-120, 120))


A(X("K Closest Numbers to X in a Sorted Array", "Easy", "Size-k heap", "find_closest_elements", "arr: List[int]; k: int; x: int", "List[int]",
    "`arr` is sorted in ascending order. Return the `k` values closest to `x`, in ascending order. "
    "Value a is closer than b if |a − x| < |b − x|, or the distances are equal and a < b.",
    '''
import heapq

def find_closest_elements(arr, k, x):
    heap = []                              # max-heap of the k closest, keyed by (distance, value) negated
    for a in arr:
        key = (-abs(a - x), -a)
        if len(heap) < k:
            heapq.heappush(heap, key)
        elif key > heap[0]:
            heapq.heapreplace(heap, key)
    return sorted(-a for _, a in heap)
''', '''
def find_closest_elements(arr, k, x):
    return sorted(sorted(arr, key=lambda a: (abs(a - x), a))[:k])
''', "Rank every value by (|a − x|, a). You need the k best ranks — a classic size-k heap.",
    "1) Each value has a rank (|a − x|, a); smaller rank means closer, with ties going to the smaller value. "
    "2) Keep a max-heap of the k best ranks seen so far; replace its worst element whenever a better value appears. "
    "3) Return the surviving values sorted ascending. "
    "Follow-up: because `arr` is sorted, the answer is a contiguous window, so a binary search for the window's left end gives O(log n + k).",
    "O(n log k)", "O(k)",
    [([1, 2, 3, 4, 5], 4, 3), ([1, 2, 3, 4, 5], 4, -1), ([1, 1, 2, 3, 3, 3], 2, 2), ([5], 1, 100), ([-4, 0, 4], 2, 2)],
    close_x, cons=["1 ≤ k ≤ len(arr) ≤ 2000", "arr is sorted ascending"], comp=PROD + ["Uber"]))

A(X("Third Distinct Maximum", "Easy", "Size-k heap", "third_max", "nums: List[int]", "int",
    "Return the third largest **distinct** value in `nums`. If fewer than three distinct values exist, return the largest value.",
    '''
import heapq

def third_max(nums):
    heap, inside = [], set()            # min-heap of at most 3 distinct values
    for x in nums:
        if x in inside:
            continue
        heapq.heappush(heap, x)
        inside.add(x)
        if len(heap) > 3:
            inside.discard(heapq.heappop(heap))
    return heap[0] if len(heap) == 3 else max(heap)
''', '''
def third_max(nums):
    d = sorted(set(nums), reverse=True)
    return d[2] if len(d) >= 3 else d[0]
''', "A size-3 min-heap of distinct values — just make sure the same value is not pushed twice.",
    "1) Keep a min-heap with at most 3 distinct values plus a set of the values currently inside it. "
    "2) Skip values already in the heap. Otherwise push; if the heap grows to 4, pop its minimum (and remove it from the set). "
    "3) At the end, if the heap has 3 values its top is the third distinct maximum; otherwise return the largest value in the heap.",
    "O(n)", "O(1)",
    [([3, 2, 1],), ([1, 2],), ([2, 2, 3, 1],), ([5, 5, 5],), ([-1, -2, -3, -4],)],
    lambda r, big: (rl(r, sz(r, big, 3000, 1, 10), -6 if not big else -2000, 6 if not big else 2000),),
    cons=["1 ≤ len(nums) ≤ 10^4"], comp=PROD[:3] + SVC[:2]))

A(X("Sort Characters by Frequency", "Easy", "Counting + heap", "frequency_sort", "s: str", "str",
    "Rearrange the characters of `s` so that more frequent characters come first, with all copies of a character next to each other. "
    "If two characters are equally frequent, the one with the smaller character code comes first. Return the new string.",
    '''
import heapq
from collections import Counter

def frequency_sort(s):
    heap = [(-c, ch) for ch, c in Counter(s).items()]
    heapq.heapify(heap)
    parts = []
    while heap:
        c, ch = heapq.heappop(heap)
        parts.append(ch * -c)
    return "".join(parts)
''', '''
def frequency_sort(s):
    return "".join(sorted(s, key=lambda ch: (-s.count(ch), ch)))
''', "Count first; then repeatedly take the character with the highest count.",
    "1) Count every character with a hash map. "
    "2) Push (−count, character) for each distinct character into a min-heap, so the most frequent (and, on ties, the smallest character) comes out first. "
    "3) Pop entries in order and append each character `count` times. "
    "With at most 62 distinct characters the heap part is tiny; the counting pass dominates.",
    "O(n + d log d)", "O(n)",
    [("tree",), ("cccaaa",), ("Aabb",), ("",), ("z",)],
    lambda r, big: ("".join(r.choice("aabbbcDE1") for _ in range(sz(r, big, 5000, 0, 14))),),
    cons=["0 ≤ len(s) ≤ 5·10^5", "letters and digits"]))

A(X("Fewest Distinct Values After Removing K Elements", "Easy", "Counting + heap", "find_least_num_unique", "arr: List[int]; k: int", "int",
    "Remove exactly `k` elements from `arr`. Return the smallest possible number of distinct values left.",
    '''
import heapq
from collections import Counter

def find_least_num_unique(arr, k):
    heap = list(Counter(arr).values())     # min-heap of frequencies
    heapq.heapify(heap)
    while heap and k >= heap[0]:
        k -= heapq.heappop(heap)           # wipe out the rarest value completely
    return len(heap)
''', '''
from itertools import combinations

def find_least_num_unique(arr, k):
    c = {}
    for x in arr:
        c[x] = c.get(x, 0) + 1
    vals = list(c)
    best = len(vals)
    for size in range(len(vals) + 1):
        for group in combinations(vals, size):
            if sum(c[v] for v in group) <= k:
                best = min(best, len(vals) - size)
    return best
''', "Removing some copies of a value doesn't help unless you remove all of them. Which values are cheapest to wipe out?",
    "1) Count each value. A value only stops counting as distinct when every copy is removed, so partial removals are wasted (left-over removals can go to any value). "
    "2) To eliminate as many values as possible with k removals, eliminate the rarest ones first. "
    "3) Put the frequencies in a min-heap and pop while k ≥ the smallest frequency, subtracting it from k. "
    "4) The values still in the heap are the distinct values that remain.",
    "O(n + d log d)", "O(d)",
    [([5, 5, 4], 1), ([4, 3, 1, 1, 3, 3, 2], 3), ([1], 1), ([2, 2, 2], 0), ([1, 2, 3, 4], 2)],
    lambda r, big: (lambda a: (a, r.randint(0, len(a))))(rl(r, sz(r, big, 3000, 1, 12), 1, 9)),
    cons=["1 ≤ len(arr) ≤ 10^5", "0 ≤ k ≤ len(arr)"]))

A(X("Remove Values Until Half the Array Is Gone", "Easy", "Counting + heap", "min_set_size", "arr: List[int]", "int",
    "Choose a set of values and delete every occurrence of each chosen value from `arr`. Return the minimum size of a set whose deletion removes at least half of the elements (at least ⌈n / 2⌉ of them).",
    '''
import heapq
from collections import Counter

def min_set_size(arr):
    heap = [-c for c in Counter(arr).values()]
    heapq.heapify(heap)
    need, removed, chosen = (len(arr) + 1) // 2, 0, 0
    while removed < need:
        removed -= heapq.heappop(heap)          # take the most frequent remaining value
        chosen += 1
    return chosen
''', '''
from itertools import combinations

def min_set_size(arr):
    c = {}
    for x in arr:
        c[x] = c.get(x, 0) + 1
    need = (len(arr) + 1) // 2
    for size in range(len(c) + 1):
        if any(sum(c[v] for v in g) >= need for g in combinations(c, size)):
            return size
''', "Each chosen value should remove as many elements as possible.",
    "1) Count every value. "
    "2) To reach the target with the fewest values, always pick the value with the highest remaining count — any other choice removes fewer elements per pick. "
    "3) Use a max-heap of counts and pop until the removed total reaches ⌈n / 2⌉; the number of pops is the answer. "
    "(Sorting counts in descending order or bucket sorting by count works equally well.)",
    "O(n + d log d)", "O(d)",
    [([3, 3, 3, 3, 5, 5, 5, 2, 2, 7],), ([7, 7, 7, 7, 7, 7],), ([1],), ([1, 2, 3, 4],), ([1, 9, 9, 1, 2],)],
    lambda r, big: (rl(r, sz(r, big, 3000, 1, 12), 1, 9),),
    cons=["1 ≤ len(arr) ≤ 10^5"], comp=PROD[:2] + ["Uber"]))

A(X("Maximize Sum After K Negations", "Easy", "Scheduling", "largest_sum_after_k_negations", "nums: List[int]; k: int", "int",
    "Exactly `k` times, pick an index i and replace nums[i] with −nums[i] (the same index may be picked several times). Return the largest possible sum of the array.",
    '''
import heapq

def largest_sum_after_k_negations(nums, k):
    heap = list(nums)
    heapq.heapify(heap)
    for _ in range(k):
        x = heapq.heappop(heap)        # negating the smallest value gains the most
        heapq.heappush(heap, -x)
    return sum(heap)
''', '''
def largest_sum_after_k_negations(nums, k):
    a = sorted(nums)
    for i in range(len(a)):
        if k and a[i] < 0:
            a[i] = -a[i]
            k -= 1
    if k % 2:
        return sum(a) - 2 * min(abs(x) for x in a)
    return sum(a)
''', "Which single negation increases the sum the most?",
    "1) Negating x changes the sum by −2x, so the best move is always to negate the current smallest value. "
    "2) Keep the values in a min-heap and repeat k times: pop the minimum, push its negation. "
    "3) Once all negatives are gone the heap keeps flipping the smallest absolute value back and forth, which is exactly the optimal way to burn the remaining moves. "
    "4) Return the heap's sum.",
    "O(n + k log n)", "O(n)",
    [([4, 2, 3], 1), ([3, -1, 0, 2], 3), ([2, -3, -1, 5, -4], 2), ([-5], 2), ([-2, -2], 3)],
    lambda r, big: (rl(r, sz(r, big, 2000, 1, 10), -100, 100), r.randint(1, 2000 if big else 8)),
    cons=["1 ≤ len(nums), k ≤ 10^4", "−100 ≤ nums[i] ≤ 100"], comp=SVC + PROD[:2]))

A(X("Minimum Seconds to Fill Water Cups", "Easy", "Scheduling", "fill_cups", "amount: List[int]", "int",
    "A dispenser fills cold, warm and hot water cups. Each second it can fill either two cups of **different** types or one cup of any type. "
    "`amount = [cold, warm, hot]` is how many cups of each type you need. Return the minimum number of seconds.",
    '''
import heapq

def fill_cups(amount):
    heap = [-a for a in amount if a > 0]
    heapq.heapify(heap)
    seconds = 0
    while heap:
        a = -heapq.heappop(heap)
        if heap:
            b = -heapq.heappop(heap)          # pair the two largest remaining types
            if b > 1:
                heapq.heappush(heap, -(b - 1))
        if a > 1:
            heapq.heappush(heap, -(a - 1))
        seconds += 1
    return seconds
''', '''
def fill_cups(amount):
    from functools import lru_cache
    @lru_cache(None)
    def go(a, b, c):
        if a == b == c == 0:
            return 0
        best = float("inf")
        for x, y, z in ((a - 1, b - 1, c), (a - 1, b, c - 1), (a, b - 1, c - 1), (a - 1, b, c), (a, b - 1, c), (a, b, c - 1)):
            if min(x, y, z) >= 0:
                best = min(best, 1 + go(*sorted((x, y, z))))
        return best
    return go(*sorted(amount))
''', "Always pairing the two types with the most cups left keeps the dispenser from idling on single cups.",
    "1) A second spent filling two cups is better than one spent on a single cup, so pair cups whenever possible. "
    "2) Greedy: each second, fill one cup of each of the two types with the most cups remaining (a max-heap of the three amounts). "
    "3) Taking from the two largest piles keeps them balanced, so a single pile is never left over while pairing was still possible. "
    "4) Count the seconds until the heap is empty. (The closed form is max(max(amount), ⌈sum / 2⌉).)",
    "O(sum · log 3)", "O(1)",
    [([1, 4, 2],), ([5, 4, 4],), ([5, 0, 0],), ([0, 0, 0],), ([3, 3, 3],)],
    lambda r, big: ([r.randint(0, 30 if big else 8) for _ in range(3)],),
    cons=["amount.length == 3", "0 ≤ amount[i] ≤ 100"]))

A(X("Maximum Product After K Increments", "Easy", "Scheduling", "maximum_product", "nums: List[int]; k: int", "int",
    "You may increase any element of the non-negative array `nums` by 1, at most `k` times in total. Return the largest possible product of all elements, modulo 10^9 + 7.",
    '''
import heapq

def maximum_product(nums, k):
    heap = list(nums)
    heapq.heapify(heap)
    for _ in range(k):
        heapq.heapreplace(heap, heap[0] + 1)   # increment the current minimum
    prod = 1
    for x in heap:
        prod = prod * x % (10**9 + 7)
    return prod
''', '''
def maximum_product(nums, k):
    a = list(nums)
    for _ in range(k):
        i = a.index(min(a))
        a[i] += 1
    p = 1
    for x in a:
        p *= x
    return p % (10**9 + 7)
''', "Adding 1 to the smallest factor multiplies the product by the largest ratio (x + 1) / x.",
    "1) Increasing x to x + 1 multiplies the product by (x + 1) / x, which is largest when x is smallest. "
    "2) So spend every increment on the current minimum; spending all k never hurts since the values are non-negative. "
    "3) Keep a min-heap and apply heapreplace(heap, heap[0] + 1) k times. "
    "4) Multiply the final values together, reducing modulo 10^9 + 7 as you go. Do the greedy on exact values — never compare values after taking the modulus.",
    "O(n + k log n)", "O(n)",
    [([0, 4], 5), ([6, 3, 3, 2], 2), ([1], 3), ([0, 0, 0], 1), ([5, 5], 0)],
    lambda r, big: (rl(r, 800 if big else r.randint(1, 4), 0, 10**6 if big else 6), 1000 if big else r.randint(0, 5)),
    cons=["1 ≤ len(nums), k ≤ 10^5", "0 ≤ nums[i] ≤ 10^6"]))

A(X("Distinct Values of K Sorted Arrays in Order", "Easy", "K-way merge", "merge_distinct", "arrays: List[List[int]]", "List[int]",
    "Each array in `arrays` is sorted in ascending order and may contain repeated values. Return every value that appears in at least one array, once each, in ascending order.",
    '''
import heapq

def merge_distinct(arrays):
    heap = [(a[0], i, 0) for i, a in enumerate(arrays) if a]
    heapq.heapify(heap)
    out = []
    while heap:
        val, i, j = heapq.heappop(heap)
        if not out or out[-1] != val:          # values come out in order, so duplicates are adjacent
            out.append(val)
        if j + 1 < len(arrays[i]):
            heapq.heappush(heap, (arrays[i][j + 1], i, j + 1))
    return out
''', "def merge_distinct(arrays):\n    return sorted({x for a in arrays for x in a})\n",
    "A k-way merge produces values in sorted order, so equal values come out next to each other.",
    "1) Run a standard k-way merge: a min-heap holds the current front (value, array, position) of every array. "
    "2) Pop the smallest, then push the next element of the same array. "
    "3) Because pops come out in non-decreasing order, a duplicate is always equal to the last value written — skip it. "
    "Space stays O(k) beyond the output, which matters when the arrays are huge or streamed.",
    "O(N log k)", "O(k)",
    [([[1, 3, 5], [1, 2, 3], [5, 6]],), ([],), ([[], []],), ([[2, 2, 2]],), ([[-1, 4], [-1, -1, 0], [4]],)],
    lambda r, big: (sorted_lists(r, 40 if big else r.randint(0, 4), 60 if big else 5, -20, 20),),
    cons=["0 ≤ k ≤ 500", "total elements ≤ 10^5"]))

A(X("Smallest Common Element in Sorted Rows", "Easy", "K-way merge", "smallest_common_element", "mat: List[List[int]]", "int",
    "Every row of `mat` is sorted in strictly increasing order. Return the smallest value that appears in every row, or −1 if there is none.",
    '''
import heapq

def smallest_common_element(mat):
    k = len(mat)
    heap = [(row[0], i, 0) for i, row in enumerate(mat)]
    heapq.heapify(heap)
    run_val, run_len = None, 0
    while heap:
        val, i, j = heapq.heappop(heap)
        if val == run_val:
            run_len += 1
        else:
            run_val, run_len = val, 1
        if run_len == k:                 # rows are strictly increasing, so k equal pops = k different rows
            return val
        if j + 1 < len(mat[i]):
            heapq.heappush(heap, (mat[i][j + 1], i, j + 1))
    return -1
''', '''
def smallest_common_element(mat):
    common = set(mat[0])
    for row in mat[1:]:
        common &= set(row)
    return min(common) if common else -1
''', "Merge the rows; a value that appears in all k rows will come out of the merge k times in a row.",
    "1) Run a k-way merge with a min-heap of the rows' current fronts. "
    "2) Values pop out in sorted order, so equal values pop consecutively. Track the current value and how many times in a row it has popped. "
    "3) Rows are strictly increasing, so each row contributes a value at most once: k consecutive pops of the same value mean it is in every row, and the first such value is the smallest. "
    "4) If the merge finishes without that happening, return −1. (Alternative: count values with a hash map.)",
    "O(N log k)", "O(k)",
    [([[1, 2, 3, 4, 5], [2, 4, 5, 8, 10], [3, 5, 7, 9, 11], [1, 3, 5, 7, 9]],), ([[1, 2, 3], [2, 3, 4], [2, 3, 5]],), ([[7]],), ([[1, 2], [3, 4]],), ([[-5, 0], [-5, 1], [-5]],)],
    lambda r, big: ([sorted(r.sample(range(1, 60 if big else 12), r.randint(1, 40 if big else 5))) for _ in range(r.randint(1, 30 if big else 4))],),
    cons=["1 ≤ rows, columns ≤ 500", "each row strictly increasing"], comp=["Microsoft", "Google", "Amazon"]))


def seat_ops(r, big):
    n = r.randint(1, 300 if big else 8)
    taken, ops = set(), []
    for _ in range(2000 if big else r.randint(1, 12)):
        if taken and (len(taken) == n or r.random() < 0.4):
            s = r.choice(sorted(taken))
            taken.discard(s)
            ops.append(s)
        else:
            s = min(set(range(1, n + 1)) - taken)
            taken.add(s)
            ops.append(0)
    return (n, ops)


A(X("Seat Reservation Manager", "Easy", "Scheduling", "seat_manager", "n: int; ops: List[int]", "List[int]",
    "A hall has seats 1..n, all free at the start. Process `ops` in order: `0` means *reserve* — take the smallest-numbered free seat and record its number; "
    "a positive value s means *unreserve* seat s (it is guaranteed to be reserved). A reserve is only requested when some seat is free. Return the recorded seat numbers.",
    '''
import heapq

def seat_manager(n, ops):
    free = list(range(1, n + 1))       # already a valid min-heap
    out = []
    for op in ops:
        if op == 0:
            out.append(heapq.heappop(free))
        else:
            heapq.heappush(free, op)
    return out
''', '''
def seat_manager(n, ops):
    taken, out = [False] * (n + 1), []
    for op in ops:
        if op == 0:
            s = taken.index(False, 1)
            taken[s] = True
            out.append(s)
        else:
            taken[op] = False
    return out
''', "The question is always 'what is the smallest free seat?' while seats come and go — a min-heap of free seats.",
    "1) Keep every free seat number in a min-heap. A sorted list 1..n is already a valid heap, so no heapify is needed. "
    "2) Reserve: pop the minimum and record it. "
    "3) Unreserve s: push s back. "
    "Each operation is O(log n). (A memory-saving variant keeps a counter for 'never used' seats and only heaps the returned ones.)",
    "O((n + q) log n)", "O(n)",
    [(5, [0, 0, 2, 0, 0, 0, 0]), (1, [0, 1, 0]), (3, [0, 0, 0, 2, 1, 0, 0]), (4, [0]), (2, [0, 1, 0, 0, 2, 0])],
    seat_ops, cons=["1 ≤ n ≤ 10^5", "1 ≤ len(ops) ≤ 10^5"], comp=["Amazon", "Microsoft", "Flipkart", "Swiggy"]))


def soldiers(r, big):
    m, n = (100, 100) if big else (r.randint(1, 6), r.randint(1, 6))
    mat = [[1] * c + [0] * (n - c) for c in (r.randint(0, n) for _ in range(m))]
    return (mat, r.randint(1, m))


A(X("The K Weakest Rows in a Matrix", "Easy", "Size-k heap", "k_weakest_rows", "mat: List[List[int]]; k: int", "List[int]",
    "Each row of the binary matrix `mat` has all its 1s (soldiers) before its 0s. Row i is weaker than row j if it has fewer soldiers, or the same number and i < j. "
    "Return the indices of the `k` weakest rows, weakest first.",
    '''
import heapq

def k_weakest_rows(mat, k):
    def soldiers(row):                  # binary search for the first 0
        lo, hi = 0, len(row)
        while lo < hi:
            mid = (lo + hi) // 2
            if row[mid] == 1:
                lo = mid + 1
            else:
                hi = mid
        return lo
    heap = []                           # max-heap of the k weakest (negated keys)
    for i, row in enumerate(mat):
        key = (-soldiers(row), -i)
        if len(heap) < k:
            heapq.heappush(heap, key)
        elif key > heap[0]:
            heapq.heapreplace(heap, key)
    return [-i for _, i in sorted(heap, reverse=True)]
''', '''
def k_weakest_rows(mat, k):
    return sorted(range(len(mat)), key=lambda i: (sum(mat[i]), i))[:k]
''', "Count soldiers per row (binary search works because 1s come first), then keep the k smallest (count, index) pairs.",
    "1) Strength of a row = (number of 1s, row index). Because the 1s are at the front, a binary search for the first 0 counts them in O(log n). "
    "2) Keep a max-heap of the k weakest (count, index) pairs seen so far; a stronger row replaces nothing, a weaker one replaces the heap's strongest. "
    "3) Sort the k survivors from weakest to strongest and return their indices.",
    "O(m log n + m log k)", "O(k)",
    [([[1, 1, 0, 0, 0], [1, 1, 1, 1, 0], [1, 0, 0, 0, 0], [1, 1, 0, 0, 0], [1, 1, 1, 1, 1]], 3), ([[1, 0], [0, 0]], 1), ([[1]], 1), ([[0, 0], [0, 0], [1, 0]], 3), ([[1, 1], [1, 1]], 2)],
    soldiers, cons=["1 ≤ k ≤ m ≤ 100", "1 ≤ n ≤ 100"]))

A(X("Maximum Score From Three Stone Piles", "Easy", "Scheduling", "maximum_score", "a: int; b: int; c: int", "int",
    "There are three piles of stones of sizes a, b and c. Each turn, take one stone from each of two **different** non-empty piles and score 1 point. "
    "The game ends when fewer than two piles are non-empty. Return the maximum score.",
    '''
import heapq

def maximum_score(a, b, c):
    heap = [-x for x in (a, b, c) if x > 0]
    heapq.heapify(heap)
    score = 0
    while len(heap) >= 2:
        x = -heapq.heappop(heap)
        y = -heapq.heappop(heap)            # always use the two biggest piles
        score += 1
        if x > 1:
            heapq.heappush(heap, -(x - 1))
        if y > 1:
            heapq.heappush(heap, -(y - 1))
    return score
''', '''
def maximum_score(a, b, c):
    from functools import lru_cache
    @lru_cache(None)
    def go(x, y, z):
        best = 0
        for p, q, s in ((x - 1, y - 1, z), (x - 1, y, z - 1), (x, y - 1, z - 1)):
            if min(p, q, s) >= 0:
                best = max(best, 1 + go(*sorted((p, q, s))))
        return best
    return go(*sorted((a, b, c)))
''', "Taking from the two largest piles keeps the piles balanced, so you don't run out of partners early.",
    "1) A turn needs two non-empty piles, so you want to avoid ending with one big pile and two empty ones. "
    "2) Greedy: each turn take a stone from the two largest piles (pop twice from a max-heap, decrement, push back the non-empty ones). "
    "3) Count turns until fewer than two piles remain. "
    "4) The result equals min(⌊(a + b + c) / 2⌋, a + b + c − max(a, b, c)) — useful to check your answer or as an O(1) solution.",
    "O((a + b + c) log 3)", "O(1)",
    [(2, 4, 6), (4, 4, 6), (1, 8, 8), (0, 0, 5), (1, 1, 1)],
    lambda r, big: tuple(r.randint(0, 25) for _ in range(3)),
    cons=["0 ≤ a, b, c ≤ 10^5"]))


def sub_sum_gen(r, big):
    n = sz(r, big, 200, 1, 9)
    return (lambda a: (a, r.randint(1, len(a) * (len(a) + 1) // 2)))(rl(r, n, -50, 50))


A(X("Kth Largest Sum of a Contiguous Subarray", "Easy", "Size-k heap", "kth_largest_subarray_sum", "nums: List[int]; k: int", "int",
    "Consider the sums of all n(n + 1)/2 contiguous non-empty subarrays of `nums`. Return the `k`-th largest of these sums (duplicates count separately).",
    '''
import heapq

def kth_largest_subarray_sum(nums, k):
    heap = []                                  # min-heap of the k largest sums
    for i in range(len(nums)):
        s = 0
        for j in range(i, len(nums)):
            s += nums[j]
            if len(heap) < k:
                heapq.heappush(heap, s)
            elif s > heap[0]:
                heapq.heapreplace(heap, s)
    return heap[0]
''', '''
def kth_largest_subarray_sum(nums, k):
    sums = [sum(nums[i:j + 1]) for i in range(len(nums)) for j in range(i, len(nums))]
    return sorted(sums, reverse=True)[k - 1]
''', "Enumerate subarray sums with a running total, but don't store them all — keep only the k largest.",
    "1) Fix a start i and extend the end j, maintaining the running sum, so every subarray sum costs O(1). "
    "2) Feed each sum into a min-heap that keeps only the k largest sums seen so far (replace the top when a bigger sum arrives). "
    "3) The heap top at the end is the k-th largest. Memory is O(k) instead of O(n²).",
    "O(n² log k)", "O(k)",
    [([20, -5, -1], 3), ([10, -10, 20, -40], 6), ([5], 1), ([1, 1, 1], 6), ([-2, -3], 1)],
    sub_sum_gen, cons=["1 ≤ len(nums) ≤ 200", "1 ≤ k ≤ n(n + 1)/2"], comp=["Amazon", "Microsoft", "Samsung"] + SVC[:1]))

# ====================================================================== Medium
def vocab_words(r, big):
    vocab = sorted({"".join(r.choice("abcd") for _ in range(r.randint(1, 4))) for _ in range(150 if big else 6)})
    w = [r.choice(vocab) for _ in range(3000 if big else r.randint(1, 12))]
    return (w, r.randint(1, len(set(w))))


A(X("Top K Frequent Words", "Medium", "Counting + heap", "top_k_frequent_words", "words: List[str]; k: int", "List[str]",
    "Return the `k` most frequent words in `words`, from most to least frequent. Words with the same frequency are listed in alphabetical order.",
    '''
import heapq
from collections import Counter

def top_k_frequent_words(words, k):
    count = Counter(words)
    heap = [(-c, w) for w, c in count.items()]   # most frequent first, then alphabetical
    heapq.heapify(heap)
    return [heapq.heappop(heap)[1] for _ in range(k)]
''', '''
def top_k_frequent_words(words, k):
    return sorted(set(words), key=lambda w: (-words.count(w), w))[:k]
''', "Count first. Then you need the k best (count, word) pairs under the order 'higher count, then smaller word'.",
    "1) Count every word with a hash map — O(n). "
    "2) Each distinct word gets the key (−count, word): a smaller key means 'more frequent', and for equal counts the alphabetically smaller word wins because strings compare alphabetically. "
    "3) Heapify all keys (O(d)) and pop k times (O(k log d)); the pops come out in exactly the required order. "
    "4) Alternative: keep a size-k heap with the *reversed* order so memory is O(k) — useful when d is huge, but then you must reverse the result at the end.",
    "O(n + k log d)", "O(d)",
    [(["i", "love", "leetcode", "i", "love", "coding"], 2), (["the", "day", "is", "sunny", "the", "the", "the", "sunny", "is", "is"], 4), (["a"], 1), (["b", "a", "c"], 3), (["x", "y", "x", "y"], 1)],
    vocab_words, cons=["1 ≤ len(words) ≤ 500", "1 ≤ k ≤ number of distinct words"], comp=PROD + ["Uber", "Yelp"]))

A(X("Task Scheduler With Cooldown", "Medium", "Scheduling", "least_interval", "tasks: str; n: int", "int",
    "A CPU runs tasks labelled by the uppercase letters in `tasks`, one task per time unit, in any order. Two runs of the **same** label must be at least `n` units apart "
    "(there must be at least n other units — tasks or idle — between them). Return the minimum number of time units needed to run every task.",
    '''
import heapq
from collections import Counter, deque

def least_interval(tasks, n):
    heap = [-c for c in Counter(tasks).values()]   # remaining runs per label, most first
    heapq.heapify(heap)
    cooling = deque()                              # (last time unit it must wait for, remaining runs negated)
    time = 0
    while heap or cooling:
        time += 1
        if heap:
            c = heapq.heappop(heap) + 1            # run the label with the most runs left
            if c:
                cooling.append((time + n, c))
        else:
            time = cooling[0][0]                   # nothing ready: idle until the next label is ready
        if cooling and cooling[0][0] == time:
            heapq.heappush(heap, cooling.popleft()[1])
    return time
''', '''
def least_interval(tasks, n):
    counts = [tasks.count(ch) for ch in set(tasks)]
    top = max(counts)
    return max(len(tasks), (top - 1) * (n + 1) + counts.count(top))
''', "Greedy: at each time unit run the available label with the most runs left. Labels that just ran wait in a queue for n units.",
    "1) Count runs per label and put the counts in a max-heap. "
    "2) Each time unit, pop the label with the most remaining runs (it is the one most likely to cause idle time later), run it once, and if it still has runs left put it in a FIFO cooldown queue with the time it becomes ready again. "
    "3) When a queued label's wait is over, push it back into the heap. If the heap is empty, the CPU must idle — jump straight to the time the next queued label is ready. "
    "4) The final time is the answer. "
    "Why most-frequent-first? The label with the most runs dictates the length: (maxCount − 1) blocks of n + 1 units plus the labels tied for the max; filling gaps with other labels never makes it longer. That closed form max(len, (max − 1)(n + 1) + ties) is a good way to check your simulation.",
    "O(T log 26)", "O(26)",
    [("AAABBB", 2), ("ACABDB", 1), ("AAABBB", 0), ("A", 5), ("AAAAAABCDEFG", 2)],
    lambda r, big: ("".join(r.choice("AAABBCDEFZ" if r.random() < 0.5 else "AB") for _ in range(sz(r, big, 3000, 1, 12))), r.randint(0, 50 if big else 4)),
    cons=["1 ≤ len(tasks) ≤ 10^4", "0 ≤ n ≤ 100"], comp=PROD + ["Meta", "Uber"]))

A(X("Reorganize String So No Neighbours Match", "Medium", "Counting + heap", "reorganize_string", "s: str", "str",
    "Rearrange the lowercase string `s` so that no two adjacent characters are equal. Build the answer one position at a time: always place the character with the **most remaining copies** that differs from the character just placed "
    "(ties go to the alphabetically smaller character). Return the result, or an empty string if no valid arrangement exists.",
    '''
import heapq
from collections import Counter

def reorganize_string(s):
    count = Counter(s)
    if count and max(count.values()) > (len(s) + 1) // 2:
        return ""                                   # some character would have to touch itself
    heap = [(-c, ch) for ch, c in count.items()]
    heapq.heapify(heap)
    out = []
    while heap:
        c, ch = heapq.heappop(heap)
        if out and out[-1] == ch:                   # best choice is blocked: use the runner-up
            c2, ch2 = heapq.heappop(heap)
            out.append(ch2)
            if c2 + 1:
                heapq.heappush(heap, (c2 + 1, ch2))
            heapq.heappush(heap, (c, ch))
        else:
            out.append(ch)
            if c + 1:
                heapq.heappush(heap, (c + 1, ch))
    return "".join(out)
''', '''
def reorganize_string(s):
    cnt = {}
    for ch in s:
        cnt[ch] = cnt.get(ch, 0) + 1
    if cnt and max(cnt.values()) > (len(s) + 1) // 2:
        return ""
    out = []
    for _ in range(len(s)):
        best = None
        for ch in sorted(cnt):
            if cnt[ch] and (not out or out[-1] != ch) and (best is None or cnt[ch] > cnt[best]):
                best = ch
        if best is None:
            return ""
        out.append(best)
        cnt[best] -= 1
    return "".join(out)
''', "First decide whether it is possible at all (look at the most frequent character). Then a max-heap of counts tells you which character to place next.",
    "1) Count characters. If some character occurs more than ⌈n / 2⌉ times, two copies must be adjacent — return \"\". "
    "2) Otherwise put (−count, char) for every character in a heap; the top is the most frequent character, ties broken alphabetically. "
    "3) Each step pop the top. If it equals the last placed character, pop the runner-up instead, place that, and push the first one back untouched. "
    "4) After placing a character, push it back with one copy fewer (if any copies remain). "
    "5) Placing the most frequent available character first is what keeps the arrangement possible: it stops one character from piling up at the end. With at most 26 letters each step is O(log 26).",
    "O(n log 26)", "O(26)",
    [("aab",), ("aaab",), ("vvvlo",), ("",), ("abcabc",)],
    lambda r, big: ("".join(r.choice(r.choice(["aaabc", "abcde", "aab"])) for _ in range(sz(r, big, 3000, 0, 12))),),
    cons=["0 ≤ len(s) ≤ 500", "lowercase letters"], comp=PROD + ["Uber"]))


def prime_frac(r, big):
    ps = [p for p in range(2, 3000) if all(p % d for d in range(2, int(p ** 0.5) + 1))]
    arr = [1] + sorted(r.sample(ps, 150 if big else r.randint(1, 8)))
    n = len(arr)
    return (arr, r.randint(1, n * (n - 1) // 2))


A(X("Kth Smallest Prime Fraction", "Medium", "K-way merge", "kth_smallest_prime_fraction", "arr: List[int]; k: int", "List[int]",
    "`arr` is sorted in strictly increasing order and contains 1 followed by distinct primes. Every pair i < j gives the fraction arr[i] / arr[j]. "
    "Return the `k`-th smallest of these fractions as `[numerator, denominator]`.",
    '''
import heapq

def kth_smallest_prime_fraction(arr, k):
    n = len(arr)
    # one sorted "list" per denominator j: arr[0]/arr[j] < arr[1]/arr[j] < ... < arr[j-1]/arr[j]
    heap = [(arr[0] / arr[j], 0, j) for j in range(1, n)]
    heapq.heapify(heap)
    for _ in range(k - 1):
        _, i, j = heapq.heappop(heap)
        if i + 1 < j:
            heapq.heappush(heap, (arr[i + 1] / arr[j], i + 1, j))
    _, i, j = heap[0]
    return [arr[i], arr[j]]
''', '''
from fractions import Fraction

def kth_smallest_prime_fraction(arr, k):
    fr = sorted((Fraction(arr[i], arr[j]), arr[i], arr[j]) for i in range(len(arr)) for j in range(i + 1, len(arr)))
    return [fr[k - 1][1], fr[k - 1][2]]
''', "For a fixed denominator the fractions are already sorted by numerator. That's n − 1 sorted lists — merge them.",
    "1) Fix the denominator arr[j]: the fractions arr[0]/arr[j], arr[1]/arr[j], …, arr[j−1]/arr[j] increase. So the fractions form n − 1 sorted lists, one per denominator. "
    "2) Run a k-way merge: start the heap with the first fraction of every list (numerator arr[0] = 1). "
    "3) Pop the smallest fraction k − 1 times; after each pop push the next fraction from the same list (numerator index + 1), if it is still below the denominator. "
    "4) The heap top is now the k-th smallest. Fractions of distinct primes are all different, so floats compare them safely here. "
    "(An O(n log W) alternative binary-searches the fraction value and counts fractions below it with two pointers.)",
    "O((n + k) log n)", "O(n)",
    [([1, 2, 3, 5], 3), ([1, 7], 1), ([1, 2, 3, 5], 6), ([1, 3, 7, 11], 4), ([1, 2], 1)],
    prime_frac, cons=["2 ≤ len(arr) ≤ 1000", "1 ≤ k ≤ n(n − 1)/2"], comp=["Amazon", "Google", "Pony.ai"]))


def sorted_matrix(r, big):
    n = 120 if big else r.randint(1, 5)
    m = [[0] * n for _ in range(n)]
    for i in range(n):
        for j in range(n):
            base = max(m[i - 1][j] if i else -30, m[i][j - 1] if j else -30)
            m[i][j] = base + r.randint(0, 3)
    return (m, r.randint(1, n * n))


A(X("Kth Smallest Element in a Sorted Matrix", "Medium", "K-way merge", "kth_smallest_matrix", "matrix: List[List[int]]; k: int", "int",
    "In the n × n `matrix` every row and every column is sorted in non-decreasing order. Return the `k`-th smallest value of the matrix (counting duplicates).",
    '''
import heapq

def kth_smallest_matrix(matrix, k):
    n = len(matrix)
    heap = [(matrix[i][0], i, 0) for i in range(min(n, k))]   # front of each row
    heapq.heapify(heap)
    for _ in range(k - 1):
        _, i, j = heapq.heappop(heap)
        if j + 1 < n:
            heapq.heappush(heap, (matrix[i][j + 1], i, j + 1))
    return heap[0][0]
''', "def kth_smallest_matrix(matrix, k):\n    return sorted(x for row in matrix for x in row)[k - 1]\n",
    "Each row is a sorted list. The k-th smallest of n sorted lists is a k-way merge stopped after k pops.",
    "1) Treat every row as a sorted list and push the first element of each row (only the first k rows can matter) into a min-heap as (value, row, column). "
    "2) Pop the minimum k − 1 times; each time push the next element of the same row. "
    "3) The heap top is the k-th smallest value. "
    "4) Cost O(k log n) — fine for small k. The column order is not needed here; the follow-up uses both orders with a binary search on the value range plus a staircase count, giving O(n log(max − min)).",
    "O(n + k log n)", "O(n)",
    [([[1, 5, 9], [10, 11, 13], [12, 13, 15]], 8), ([[-5]], 1), ([[1, 2], [1, 3]], 2), ([[1, 1], [1, 1]], 4), ([[2, 4, 6], [3, 5, 7], [8, 9, 10]], 5)],
    sorted_matrix, cons=["1 ≤ n ≤ 300", "1 ≤ k ≤ n²"], comp=PROD + ["Uber"]))


def two_sorted(r, big):
    a = sorted(rl(r, 300 if big else r.randint(1, 6), -50, 50))
    b = sorted(rl(r, 300 if big else r.randint(1, 6), -50, 50))
    return (a, b, r.randint(1, min(len(a) * len(b), 1000 if big else 40)))


A(X("Find K Pairs With the Smallest Sums", "Medium", "K-way merge", "k_smallest_pairs", "nums1: List[int]; nums2: List[int]; k: int", "List[List[int]]",
    "`nums1` and `nums2` are sorted in non-decreasing order. A pair takes one value from each array. Return the `k` pairs `[nums1[i], nums2[j]]` with the smallest sums. "
    "List pairs by increasing sum; for equal sums the smaller i comes first, then the smaller j.",
    '''
import heapq

def k_smallest_pairs(nums1, nums2, k):
    heap = [(nums1[i] + nums2[0], i, 0) for i in range(min(k, len(nums1)))]
    heapq.heapify(heap)
    out = []
    while heap and len(out) < k:
        _, i, j = heapq.heappop(heap)
        out.append([nums1[i], nums2[j]])
        if j + 1 < len(nums2):                      # next pair in row i
            heapq.heappush(heap, (nums1[i] + nums2[j + 1], i, j + 1))
    return out
''', '''
def k_smallest_pairs(nums1, nums2, k):
    allp = sorted((nums1[i] + nums2[j], i, j) for i in range(len(nums1)) for j in range(len(nums2)))
    return [[nums1[i], nums2[j]] for _, i, j in allp[:k]]
''', "Picture a grid where cell (i, j) holds nums1[i] + nums2[j]. Each row is sorted, so it's a k-way merge of rows.",
    "1) For a fixed i, the sums nums1[i] + nums2[0], nums1[i] + nums2[1], … increase — row i is a sorted list. "
    "2) Seed a min-heap with the first cell (sum, i, 0) of the first min(k, n1) rows; rows beyond k can't contribute to the k smallest. "
    "3) Pop the smallest cell, record its pair, and push the next cell of the same row (i, j + 1). "
    "4) The tuple (sum, i, j) also enforces the tie order. Stop after k pops. Only O(k) cells ever enter the heap.",
    "O(k log k)", "O(k)",
    [([1, 7, 11], [2, 4, 6], 3), ([1, 1, 2], [1, 2, 3], 2), ([1, 2], [3], 3), ([-1, 0], [-1, 0], 4), ([5], [5], 1)],
    two_sorted, cons=["1 ≤ len(nums1), len(nums2) ≤ 10^5", "1 ≤ k ≤ min(10^4, n1·n2)"], comp=PROD + ["Uber", "LinkedIn"]))

SMOOTH = '''
def _smooth(primes, n):
    """All products of the given primes in increasing order, enough to have n of them (independent enumeration)."""
    bound = 2
    while True:
        vals = []
        def gen(i, v):
            if i == len(primes):
                vals.append(v)
                return
            while v <= bound:
                gen(i + 1, v)
                v *= primes[i]
        gen(0, 1)
        if len(vals) >= n:
            return sorted(vals)
        bound *= 2
'''

A(X("Ugly Number II", "Medium", "K-way merge", "nth_ugly_number", "n: int", "int",
    "An *ugly number* is a positive integer whose only prime factors are 2, 3 and 5 (1 counts as ugly). Return the `n`-th ugly number.",
    '''
import heapq

def nth_ugly_number(n):
    heap, seen = [1], {1}
    for _ in range(n - 1):
        x = heapq.heappop(heap)                 # the next ugly number in increasing order
        for p in (2, 3, 5):
            if x * p not in seen:
                seen.add(x * p)
                heapq.heappush(heap, x * p)
    return heap[0]
''', SMOOTH + "\ndef nth_ugly_number(n):\n    return _smooth([2, 3, 5], n)[n - 1]\n",
    "Every ugly number except 1 is a smaller ugly number times 2, 3 or 5. Generate them in increasing order.",
    "1) Every ugly number > 1 equals (smaller ugly number) × 2, × 3 or × 5. So the ugly numbers are the merge of three sorted streams: 2·U, 3·U and 5·U. "
    "2) Heap version: start with 1 in a min-heap. Pop the smallest x — it is the next ugly number — and push 2x, 3x and 5x, skipping values already pushed (6 = 2·3 = 3·2 would otherwise appear twice). "
    "3) After n − 1 pops, the heap top is the n-th ugly number. "
    "4) The O(n) version keeps three pointers into the answer array, one per prime, and each step takes the minimum of the three candidates — the same merge without a heap.",
    "O(n log n)", "O(n)",
    [(10,), (1,), (7,), (11,), (15,)],
    lambda r, big: (1690 if big else r.randint(1, 60),),
    cons=["1 ≤ n ≤ 1690"], comp=["Amazon", "Microsoft", "Google", "Adobe"]))

A(X("Nth Number With Only Given Prime Factors", "Medium", "K-way merge", "nth_super_ugly", "n: int; primes: List[int]", "int",
    "`primes` is a sorted list of distinct primes. A positive integer is *super ugly* if all its prime factors are in `primes` (1 counts). Return the `n`-th super ugly number.",
    '''
import heapq

def nth_super_ugly(n, primes):
    ugly = [1]
    heap = [(p, p, 0) for p in primes]          # (candidate, prime, index into ugly it multiplies)
    heapq.heapify(heap)
    while len(ugly) < n:
        val, p, i = heapq.heappop(heap)
        if val != ugly[-1]:                     # equal candidates from different primes appear once
            ugly.append(val)
        heapq.heappush(heap, (p * ugly[i + 1], p, i + 1))
    return ugly[-1]
''', SMOOTH + "\ndef nth_super_ugly(n, primes):\n    return _smooth(list(primes), n)[n - 1]\n",
    "Like ugly numbers with 3 primes, but now k streams p·U — one per prime. Keep the head of each stream in a heap.",
    "1) The answer list U is built in increasing order. For each prime p there is a stream p·U[0], p·U[1], …, which is sorted because U is. "
    "2) Keep one heap entry per prime: (p · U[i], p, i), the current head of that stream. "
    "3) Pop the smallest head. If it is larger than the last element of U, append it (equal values from different primes, like 2·3 and 3·2, are added only once). "
    "4) Advance that prime's stream: push p · U[i + 1]. "
    "5) Stop when U has n numbers. The heap has k entries, so each step costs O(log k).",
    "O(n log k)", "O(n + k)",
    [(12, [2, 7, 13, 19]), (1, [2, 3, 5]), (5, [2, 3]), (10, [3, 5, 7]), (6, [2, 5])],
    lambda r, big: (200 if big else r.randint(1, 30), sorted(r.sample([2, 3, 5, 7], r.randint(2, 3)) + r.sample([11, 13, 17, 19, 23], r.randint(0, 2)))),
    cons=["1 ≤ n ≤ 200", "2 ≤ len(primes) ≤ 5", "the answer fits in a 53-bit integer"], comp=["Google", "Amazon"]))


def cpu_tasks(r, big):
    n = sz(r, big, 1500, 1, 8)
    return ([[r.randint(1, 3000 if big else 15), r.randint(1, 10)] for _ in range(n)],)


A(X("Single-Threaded CPU Order", "Medium", "Scheduling", "get_order", "tasks: List[List[int]]", "List[int]",
    "`tasks[i] = [enqueue_time, processing_time]`. A single-threaded CPU starts at time 0. Whenever it is idle and some tasks have arrived (enqueue_time ≤ current time), "
    "it runs the arrived task with the shortest processing time (ties: smallest index) to completion. If nothing has arrived it waits for the next arrival. Return the order in which task indices are run.",
    '''
import heapq

def get_order(tasks):
    order = sorted(range(len(tasks)), key=lambda i: tasks[i][0])
    heap, out, t, i = [], [], 0, 0
    while len(out) < len(tasks):
        if not heap and t < tasks[order[i]][0]:
            t = tasks[order[i]][0]                         # idle: jump to the next arrival
        while i < len(order) and tasks[order[i]][0] <= t:
            j = order[i]
            heapq.heappush(heap, (tasks[j][1], j))         # arrived: (processing time, index)
            i += 1
        p, j = heapq.heappop(heap)
        out.append(j)
        t += p
    return out
''', '''
def get_order(tasks):
    n = len(tasks)
    done, t, out = [False] * n, 0, []
    while len(out) < n:
        avail = [i for i in range(n) if not done[i] and tasks[i][0] <= t]
        if not avail:
            t = min(tasks[i][0] for i in range(n) if not done[i])
            continue
        j = min(avail, key=lambda i: (tasks[i][1], i))
        done[j] = True
        out.append(j)
        t += tasks[j][1]
    return out
''', "Sort by arrival. Keep the arrived-but-not-run tasks in a min-heap keyed by (processing time, index).",
    "1) Sort task indices by enqueue time so arrivals can be fed in order with a pointer. "
    "2) Loop: if the heap is empty and the next task hasn't arrived, move the clock forward to its arrival time. "
    "3) Push every task with enqueue_time ≤ clock into a min-heap keyed (processing_time, index). "
    "4) Pop the top, append its index, and advance the clock by its processing time — tasks arriving meanwhile are pushed on the next round. "
    "Every task is pushed and popped once: O(n log n).",
    "O(n log n)", "O(n)",
    [([[1, 2], [2, 4], [3, 2], [4, 1]],), ([[7, 10], [7, 12], [7, 5], [7, 4], [7, 2]],), ([[5, 3]],), ([[1, 1], [10, 1], [10, 1]],), ([[2, 5], [1, 5], [1, 4]],)],
    cpu_tasks, cons=["1 ≤ n ≤ 10^5", "1 ≤ enqueue_time, processing_time ≤ 10^9"], comp=PROD + ["Uber"]))

A(X("Process Tasks Using Servers", "Medium", "Scheduling", "assign_tasks", "servers: List[int]; tasks: List[int]", "List[int]",
    "`servers[i]` is the weight of server i and `tasks[j]` is the duration of task j, which arrives at time j. Tasks are assigned in order of arrival: when a task is next in line and at least one server is free, "
    "it goes to the free server with the smallest weight (ties: smallest index) and that server is busy for the task's duration. If no server is free, the task waits until one becomes free. "
    "Return the index of the server each task is given to.",
    '''
import heapq

def assign_tasks(servers, tasks):
    free = [(w, i) for i, w in enumerate(servers)]
    heapq.heapify(free)
    busy = []                                  # (time it becomes free, weight, index)
    out, t = [], 0
    for j, d in enumerate(tasks):
        t = max(t, j)                          # a task can't start before it arrives or before earlier tasks
        if not free:
            t = max(t, busy[0][0])             # wait for the first server to finish
        while busy and busy[0][0] <= t:
            _, w, i = heapq.heappop(busy)
            heapq.heappush(free, (w, i))
        w, i = heapq.heappop(free)
        heapq.heappush(busy, (t + d, w, i))
        out.append(i)
    return out
''', '''
def assign_tasks(servers, tasks):
    free_at, out, t = [0] * len(servers), [], 0
    for j, d in enumerate(tasks):
        t = max(t, j)
        if all(f > t for f in free_at):
            t = min(free_at)
        i = min((s for s in range(len(servers)) if free_at[s] <= t), key=lambda s: (servers[s], s))
        free_at[i] = t + d
        out.append(i)
    return out
''', "Two heaps: free servers keyed by (weight, index), busy servers keyed by the time they become free.",
    "1) `free` is a min-heap of (weight, index); `busy` is a min-heap of (free_time, weight, index). "
    "2) For task j the assignment time t is max(previous assignment time, j) — tasks are served in order. "
    "3) If no server is free, advance t to the earliest finishing time in `busy`. "
    "4) Move every busy server whose free_time ≤ t back into `free`, then pop the best free server, record it, and push it into `busy` with free_time t + duration. "
    "Each server moves between the heaps once per task: O((n + m) log n).",
    "O((n + m) log n)", "O(n)",
    [([3, 3, 2], [1, 2, 3, 2, 1, 2]), ([5, 1, 4, 3, 2], [2, 1, 2, 4, 5, 2, 1]), ([1], [5, 1, 1]), ([2, 2], [3, 3, 3, 3]), ([1, 2], [1])],
    lambda r, big: (rl(r, 80 if big else r.randint(1, 4), 1, 10), rl(r, 2000 if big else r.randint(1, 10), 1, 40 if big else 6)),
    cons=["1 ≤ len(servers), len(tasks) ≤ 2·10^5"], comp=["Amazon", "Google", "Microsoft"]))


def climbs(r, big):
    h = rl(r, sz(r, big, 1000, 1, 10), 1, 50)
    return (h, r.randint(0, 300 if big else 30), r.randint(0, 40 if big else 3))


A(X("Furthest Building With Bricks and Ladders", "Medium", "Size-k heap", "furthest_building", "heights: List[int]; bricks: int; ladders: int", "int",
    "You walk from building 0 to the right. Moving from building i to i + 1 is free if heights[i + 1] ≤ heights[i]; otherwise you must cover the climb d = heights[i + 1] − heights[i] with either one ladder or d bricks. "
    "Return the index of the furthest building you can reach when you use your `bricks` and `ladders` optimally.",
    '''
import heapq

def furthest_building(heights, bricks, ladders):
    heap = []                                   # climbs currently covered by ladders (min-heap)
    for i in range(len(heights) - 1):
        d = heights[i + 1] - heights[i]
        if d > 0:
            heapq.heappush(heap, d)
            if len(heap) > ladders:             # too many: pay the smallest ladder climb with bricks
                bricks -= heapq.heappop(heap)
                if bricks < 0:
                    return i
    return len(heights) - 1
''', '''
def furthest_building(heights, bricks, ladders):
    best = 0
    for i in range(1, len(heights)):
        climbs = sorted(max(0, heights[j + 1] - heights[j]) for j in range(i))
        paid = climbs[:max(0, len(climbs) - ladders)]   # ladders go on the biggest climbs
        if sum(paid) > bricks:
            break
        best = i
    return best
''', "Ladders are worth most on the biggest climbs. Keep the `ladders` largest climbs so far in a min-heap; everything else is paid in bricks.",
    "1) Looking back over the climbs made so far, the best plan always puts the ladders on the largest climbs and bricks on the rest. "
    "2) Maintain a min-heap of the climbs assigned to ladders. On each new climb push it; if the heap now holds more than `ladders` climbs, the smallest of them should be paid with bricks instead — pop it and subtract from bricks. "
    "3) If bricks go negative, the current climb can't be made: return the current index. "
    "4) If the loop finishes, the last building is reachable. Heap size ≤ ladders + 1, so O(n log L).",
    "O(n log L)", "O(L)",
    [([4, 2, 7, 6, 9, 14, 12], 5, 1), ([4, 12, 2, 7, 3, 18, 20, 3, 19], 10, 2), ([14, 3, 19, 3], 17, 0), ([1], 0, 0), ([1, 5, 1, 5, 1], 0, 1)],
    climbs, cons=["1 ≤ len(heights) ≤ 10^5", "0 ≤ bricks ≤ 10^9", "0 ≤ ladders ≤ len(heights)"], comp=PROD + ["Uber"]))


def events_gen(r, big):
    n = sz(r, big, 800, 1, 9)
    out = []
    for _ in range(n):
        s = r.randint(1, 600 if big else 8)
        out.append([s, s + r.randint(0, 20 if big else 3)])
    return (out,)


A(X("Maximum Number of Events You Can Attend", "Medium", "Scheduling", "max_events", "events: List[List[int]]", "int",
    "`events[i] = [start, end]` means event i can be attended on any single day d with start ≤ d ≤ end. You can attend at most one event per day. Return the maximum number of events you can attend.",
    '''
import heapq

def max_events(events):
    events = sorted(events)
    heap, i, day, attended = [], 0, 0, 0       # heap: end days of events that have started
    while i < len(events) or heap:
        if not heap:
            day = max(day, events[i][0])
        while i < len(events) and events[i][0] <= day:
            heapq.heappush(heap, events[i][1])
            i += 1
        while heap and heap[0] < day:           # expired events can no longer be attended
            heapq.heappop(heap)
        if heap:
            heapq.heappop(heap)                 # attend the open event that ends soonest
            attended += 1
            day += 1
    return attended
''', '''
def max_events(events):
    left = [list(e) for e in events]
    used = [False] * len(left)
    count = 0
    for d in range(1, max(e for _, e in left) + 1):
        best = -1
        for i, (s, e) in enumerate(left):
            if not used[i] and s <= d <= e and (best < 0 or e < left[best][1]):
                best = i
        if best >= 0:
            used[best] = True
            count += 1
    return count
''', "On each day, of all events that are open, which one is the most urgent?",
    "1) Exchange argument: on any day, attending the open event with the earliest end day is never worse — any other choice can be swapped with it. "
    "2) Sort events by start. Sweep the days; when a day starts, push the end days of all events that have started into a min-heap. "
    "3) Pop and discard ends that are already in the past. "
    "4) If the heap is non-empty, attend the event with the smallest end (pop it) and count it; move to the next day. When the heap is empty, jump straight to the next event's start day so long gaps cost nothing.",
    "O(n log n)", "O(n)",
    [([[1, 2], [2, 3], [3, 4]],), ([[1, 2], [2, 3], [3, 4], [1, 2]],), ([[1, 1], [1, 1], [1, 1]],), ([[1, 5]],), ([[1, 10], [2, 2], [2, 2], [2, 2], [2, 2]],)],
    events_gen, cons=["1 ≤ len(events) ≤ 10^5", "1 ≤ start ≤ end ≤ 10^5"], comp=PROD + ["Uber"]))


def backlog_gen(r, big):
    return ([[r.randint(1, 30), r.randint(1, 10**9 if big else 9), r.randint(0, 1)] for _ in range(sz(r, big, 1500, 1, 8))],)


A(X("Number of Orders in the Backlog", "Medium", "Two heaps", "orders_in_backlog", "orders: List[List[int]]", "int",
    "`orders[i] = [price, amount, type]` arrive in order; type 0 is a batch of `amount` buy orders and type 1 a batch of sell orders, all at `price`. "
    "A new buy order matches the cheapest sell order in the backlog if that sell price ≤ the buy price; a new sell order matches the most expensive buy order if that buy price ≥ the sell price. "
    "Matched orders are removed one for one; whatever can't be matched joins the backlog. Return the total number of orders left in the backlog, modulo 10^9 + 7.",
    '''
import heapq

def orders_in_backlog(orders):
    buys, sells = [], []                      # buys: max-heap (negated price), sells: min-heap
    for price, amount, kind in orders:
        if kind == 0:
            while amount and sells and sells[0][0] <= price:
                take = min(amount, sells[0][1])
                amount -= take
                sells[0][1] -= take
                if sells[0][1] == 0:
                    heapq.heappop(sells)
            if amount:
                heapq.heappush(buys, [-price, amount])
        else:
            while amount and buys and -buys[0][0] >= price:
                take = min(amount, buys[0][1])
                amount -= take
                buys[0][1] -= take
                if buys[0][1] == 0:
                    heapq.heappop(buys)
            if amount:
                heapq.heappush(sells, [price, amount])
    return (sum(a for _, a in buys) + sum(a for _, a in sells)) % (10**9 + 7)
''', '''
def orders_in_backlog(orders):
    book = []                                 # [price, amount, kind]
    for price, amount, kind in orders:
        while amount:
            if kind == 0:
                opp = [o for o in book if o[2] == 1 and o[0] <= price and o[1]]
                best = min(opp, key=lambda o: o[0]) if opp else None
            else:
                opp = [o for o in book if o[2] == 0 and o[0] >= price and o[1]]
                best = max(opp, key=lambda o: o[0]) if opp else None
            if best is None:
                book.append([price, amount, kind])
                break
            take = min(amount, best[1])
            amount -= take
            best[1] -= take
    return sum(o[1] for o in book) % (10**9 + 7)
''', "Buy side wants the highest buy price on top; sell side wants the lowest sell price on top. That's a max-heap and a min-heap.",
    "1) Keep the backlog as two heaps: buy batches in a max-heap by price, sell batches in a min-heap by price. Store [price, amount] so a batch can be partly consumed. "
    "2) A buy batch matches the top of the sell heap while that sell price ≤ its price; take min(remaining, top amount) from both, popping the sell batch when it is used up. "
    "3) A sell batch does the mirror image against the buy heap. "
    "4) Leftover amount is pushed into its own side's heap. "
    "5) At the end add up all amounts and take the modulus once (Python integers don't overflow; in Java/C++ keep the sum in a long). Each batch is pushed and popped at most once.",
    "O(n log n)", "O(n)",
    [([[10, 5, 0], [15, 2, 1], [25, 1, 1], [30, 4, 0]],), ([[7, 1000000000, 1], [15, 3, 0], [5, 999999995, 0], [5, 1, 1]],), ([[5, 3, 0]],), ([[5, 3, 0], [5, 3, 1]],), ([[5, 3, 1], [4, 2, 0], [6, 1, 0]],)],
    backlog_gen, cons=["1 ≤ len(orders) ≤ 10^5", "1 ≤ price, amount ≤ 10^9", "type ∈ {0, 1}"], comp=["Robinhood", "Goldman Sachs", "Amazon"]))


def right_iv(r, big):
    n = sz(r, big, 1500, 1, 8)
    starts = r.sample(range(-50 if not big else -5000, 50 if not big else 5000), n)
    return ([[s, s + r.randint(0, 20 if not big else 300)] for s in starts],)


A(X("Find Right Interval", "Medium", "Two heaps", "find_right_interval", "intervals: List[List[int]]", "List[int]",
    "Each `intervals[i] = [start, end]` has a distinct start. The *right interval* of interval i is the interval j with the smallest start such that start_j ≥ end_i (j may equal i). "
    "Return, for every interval, the index of its right interval, or −1 if none exists.",
    '''
import heapq

def find_right_interval(intervals):
    by_end = [(-e, i) for i, (s, e) in enumerate(intervals)]     # max-heap of ends
    by_start = [(-s, i) for i, (s, e) in enumerate(intervals)]   # max-heap of starts
    heapq.heapify(by_end)
    heapq.heapify(by_start)
    ans = [-1] * len(intervals)
    cand = -1                                  # interval with the smallest start ≥ current end, so far
    while by_end:
        neg_e, i = heapq.heappop(by_end)       # ends are processed from largest to smallest
        while by_start and -by_start[0][0] >= -neg_e:
            cand = heapq.heappop(by_start)[1]  # every popped start fits all later (smaller) ends too
        ans[i] = cand
    return ans
''', '''
def find_right_interval(intervals):
    out = []
    for s, e in intervals:
        best = -1
        for j, (s2, _) in enumerate(intervals):
            if s2 >= e and (best < 0 or s2 < intervals[best][0]):
                best = j
        out.append(best)
    return out
''', "Process intervals from the largest end to the smallest. A start that is ≥ some end stays valid for all smaller ends.",
    "1) Put all intervals in a max-heap keyed by end and another max-heap keyed by start. "
    "2) Pop ends from largest to smallest. For the current end e, pop starts from the start-heap while they are ≥ e; the last start popped is the smallest start ≥ e popped so far. "
    "3) Because later ends are smaller, starts already popped remain valid candidates, and the most recently popped one is still the smallest valid start — so record it as the answer (or −1 if nothing has been popped). "
    "4) Each interval enters and leaves each heap once. "
    "(The same idea with sorting + binary search is the other standard solution.)",
    "O(n log n)", "O(n)",
    [([[1, 2]],), ([[3, 4], [2, 3], [1, 2]],), ([[1, 4], [2, 3], [3, 4]],), ([[5, 5], [1, 9]],), ([[-1, 0], [0, 1], [2, 2]],)],
    right_iv, cons=["1 ≤ len(intervals) ≤ 2·10^4", "starts are distinct"], comp=["Amazon", "Google"]))


def hire_gen(r, big):
    n = sz(r, big, 1500, 1, 10)
    return (rl(r, n, 1, 20), r.randint(1, n), r.randint(1, n))


A(X("Total Cost to Hire K Workers", "Medium", "Two heaps", "total_cost", "costs: List[int]; k: int; candidates: int", "int",
    "`costs[i]` is the cost of hiring worker i. Run k hiring sessions. In each session, look only at the first `candidates` and the last `candidates` workers still available "
    "(if fewer than 2·candidates remain, look at all of them) and hire the cheapest one; ties go to the smaller index. Return the total cost.",
    '''
import heapq

def total_cost(costs, k, candidates):
    left, right = [], []                       # (cost, index) of the front and back candidates
    i, j = 0, len(costs) - 1
    while i <= j and len(left) < candidates:
        heapq.heappush(left, (costs[i], i)); i += 1
    while i <= j and len(right) < candidates:
        heapq.heappush(right, (costs[j], j)); j -= 1
    total = 0
    for _ in range(k):
        if right and (not left or right[0] < left[0]):   # on equal cost the left index is smaller
            total += heapq.heappop(right)[0]
            if i <= j:
                heapq.heappush(right, (costs[j], j)); j -= 1
        else:
            total += heapq.heappop(left)[0]
            if i <= j:
                heapq.heappush(left, (costs[i], i)); i += 1
    return total
''', '''
def total_cost(costs, k, candidates):
    rem, total = list(range(len(costs))), 0
    for _ in range(k):
        pool = set(rem[:candidates] + rem[-candidates:])
        best = min(pool, key=lambda i: (costs[i], i))
        total += costs[best]
        rem.remove(best)
    return total
''', "Keep the front window and the back window in two min-heaps; refill whichever side you hired from with the next untouched worker.",
    "1) Two min-heaps of (cost, index): one for the first `candidates` workers, one for the last `candidates`. Pointers i and j mark the untouched middle part so no worker ends up in both heaps. "
    "2) Each session compares the two tops and hires the cheaper; on equal cost the left one has the smaller index. "
    "3) Refill the side you hired from with the next worker from the middle (if any remain). Once the middle is empty the two heaps together hold everyone left, which matches the 'look at all of them' rule. "
    "Each session is O(log c).",
    "O((c + k) log c)", "O(c)",
    [([17, 12, 10, 2, 7, 2, 11, 20, 8], 3, 4), ([1, 2, 4, 1], 3, 3), ([5], 1, 1), ([3, 3, 3], 2, 1), ([10, 1, 1, 10], 4, 1)],
    hire_gen, cons=["1 ≤ k, candidates ≤ len(costs) ≤ 10^5"], comp=["Amazon", "Microsoft"]))


def pass_gen(r, big):
    cl = []
    for _ in range(sz(r, big, 300, 1, 5)):
        t = r.randint(1, 50)
        cl.append([r.randint(0, t), t])
    return (cl, r.randint(1, 2000 if big else 10))


A(X("Maximum Average Pass Ratio", "Medium", "Scheduling", "max_average_ratio", "classes: List[List[int]]; extra_students: int", "float",
    "`classes[i] = [pass_i, total_i]`: in class i, pass_i of total_i students will pass. You have `extra_students` brilliant students who will pass any class they join; assign each to some class. "
    "Return the maximum possible average, over all classes, of pass_i / total_i.",
    '''
import heapq

def max_average_ratio(classes, extra_students):
    def gain(p, t):                                # how much one more passing student helps
        return (p + 1) / (t + 1) - p / t
    heap = [(-gain(p, t), p, t) for p, t in classes]
    heapq.heapify(heap)
    for _ in range(extra_students):
        _, p, t = heapq.heappop(heap)
        heapq.heappush(heap, (-gain(p + 1, t + 1), p + 1, t + 1))
    return sum(p / t for _, p, t in heap) / len(classes)
''', '''
def max_average_ratio(classes, extra_students):
    cl = [list(c) for c in classes]
    for _ in range(extra_students):
        i = max(range(len(cl)), key=lambda i: (cl[i][0] + 1) / (cl[i][1] + 1) - cl[i][0] / cl[i][1])
        cl[i][0] += 1
        cl[i][1] += 1
    return sum(p / t for p, t in cl) / len(cl)
''', "Give each extra student to the class whose ratio improves the most from one more passing student.",
    "1) Adding a passing student to class (p, t) raises its ratio by (p + 1)/(t + 1) − p/t. This gain shrinks as more students join the same class (diminishing returns). "
    "2) Because gains only shrink, the greedy choice — always give the next student to the class with the largest current gain — is optimal. "
    "3) Keep classes in a max-heap keyed by gain. Pop the best, add the student, push it back with its new gain; repeat for every extra student. "
    "4) Return the average of the final ratios.",
    "O((n + e) log n)", "O(n)",
    [([[1, 2], [3, 5], [2, 2]], 2), ([[2, 4], [3, 9], [4, 5], [2, 10]], 4), ([[1, 1]], 3), ([[0, 3]], 1), ([[0, 1], [0, 1]], 1)],
    pass_gen, compare="float", cons=["1 ≤ len(classes) ≤ 10^5", "1 ≤ pass ≤ total ≤ 10^5 (pass may be 0)", "1 ≤ extra_students ≤ 10^5"], comp=["Amazon", "Google"]))


def hand_gen(r, big):
    g = r.randint(1, 5)
    if r.random() < 0.6:                                   # build a valid hand, maybe perturb it
        hand = []
        for _ in range(200 if big else r.randint(1, 3)):
            s = r.randint(0, 60 if big else 8)
            hand += list(range(s, s + g))
        if r.random() < 0.4 and hand:
            hand[r.randrange(len(hand))] += 1
        r.shuffle(hand)
    else:
        hand = rl(r, sz(r, big, 1000, 1, 10), 0, 9)
    return (hand, g)


A(X("Hand of Straights", "Medium", "Counting + heap", "is_n_straight_hand", "hand: List[int]; group_size: int", "bool",
    "Can the cards in `hand` be split into groups of exactly `group_size` cards, where each group is a run of consecutive values (like 3, 4, 5)? Return True or False.",
    '''
import heapq
from collections import Counter

def is_n_straight_hand(hand, group_size):
    if len(hand) % group_size:
        return False
    count = Counter(hand)
    heap = list(count)                    # distinct values, smallest on top
    heapq.heapify(heap)
    while heap:
        first = heap[0]                   # the smallest card must start a group
        for x in range(first, first + group_size):
            if count[x] == 0:
                return False
            count[x] -= 1
            if count[x] == 0:
                if x != heap[0]:          # a value runs out while a smaller one still needs it
                    return False
                heapq.heappop(heap)
    return True
''', '''
def is_n_straight_hand(hand, group_size):
    cards = sorted(hand)
    while cards:
        start = cards[0]
        for x in range(start, start + group_size):
            if x not in cards:
                return False
            cards.remove(x)
    return True
''', "The smallest card left can only be the start of a group. So the group is forced.",
    "1) If the count of cards isn't divisible by group_size, it's impossible. "
    "2) The smallest remaining card can't be in the middle or end of a run (nothing smaller is left), so it must start a run: first, first + 1, …, first + group_size − 1. "
    "3) Count cards with a hash map and keep the distinct values in a min-heap to find the smallest value quickly. "
    "4) Use one copy of each value in the run; a missing value means False. When a value's count reaches 0 it must be the heap top — otherwise a smaller value still has copies that now can never be completed — so pop it. "
    "5) If the heap empties, every card was placed: True.",
    "O(n log n)", "O(n)",
    [([1, 2, 3, 6, 2, 3, 4, 7, 8], 3), ([1, 2, 3, 4, 5], 4), ([5], 1), ([1, 1, 2, 2, 3, 3], 3), ([1, 2, 2, 3, 3, 4], 3)],
    hand_gen, cons=["1 ≤ len(hand) ≤ 10^4", "1 ≤ group_size ≤ len(hand)"], comp=PROD + ["Uber"]))


def score_gen(r, big):
    n = sz(r, big, 500, 1, 9)
    return (rl(r, n, 0, 100 if not big else 10**5), rl(r, n, 0, 100 if not big else 10**5), r.randint(1, n))


A(X("Maximum Subsequence Score", "Medium", "Size-k heap", "max_score", "nums1: List[int]; nums2: List[int]; k: int", "int",
    "Choose exactly `k` indices. Their score is (sum of nums1 at those indices) × (minimum of nums2 at those indices). Return the maximum possible score.",
    '''
import heapq

def max_score(nums1, nums2, k):
    pairs = sorted(zip(nums2, nums1), reverse=True)   # consider multipliers from large to small
    heap, s, best = [], 0, 0                          # heap: the k largest nums1 values so far
    for m, a in pairs:
        heapq.heappush(heap, a)
        s += a
        if len(heap) > k:
            s -= heapq.heappop(heap)
        if len(heap) == k:
            best = max(best, s * m)                   # m is the smallest nums2 among the chosen
    return best
''', '''
def max_score(nums1, nums2, k):
    n, best = len(nums1), 0
    for i in range(n):                                 # i holds the minimum of nums2
        others = sorted((nums1[j] for j in range(n) if j != i and (nums2[j], j) > (nums2[i], i)), reverse=True)
        if len(others) >= k - 1:
            best = max(best, (nums1[i] + sum(others[:k - 1])) * nums2[i])
    return best
''', "Fix which index supplies the minimum of nums2. Then you just want the largest nums1 values among indices with nums2 at least that big.",
    "1) Sort indices by nums2 in decreasing order. When you reach index i, every index seen so far has nums2 ≥ nums2[i]. "
    "2) If i's nums2 is the minimum of the group, the rest of the group should be the largest nums1 values among the indices already seen. "
    "3) Keep a min-heap of the k largest nums1 values seen (and their running sum): push the current nums1, and pop the smallest if the heap exceeds k. "
    "4) Whenever the heap holds exactly k values, s × nums2[i] is a candidate. If the current index was just popped, the candidate uses a larger minimum than claimed — it is only an underestimate, so the maximum is still correct.",
    "O(n log n)", "O(n)",
    [([1, 3, 3, 2], [2, 1, 3, 4], 3), ([4, 2, 3, 1, 1], [7, 5, 10, 9, 6], 1), ([5], [3], 1), ([0, 0], [5, 5], 2), ([2, 1, 14, 12], [11, 7, 13, 6], 3)],
    score_gen, cons=["1 ≤ k ≤ n ≤ 10^5", "0 ≤ nums1[i], nums2[i] ≤ 10^5"], comp=["Amazon", "Microsoft", "Google"]))

# ====================================================================== Hard
def window_gen(r, big):
    n = sz(r, big, 2000, 1, 12)
    return (rl(r, n, -50 if not big else -10**6, 50 if not big else 10**6) if r.random() < 0.7 else rl(r, n, 0, 3), r.randint(1, min(n, 150 if big else n)))


A(X("Sliding Window Median", "Hard", "Two heaps", "median_sliding_window", "nums: List[int]; k: int", "List[float]",
    "For every window of `k` consecutive elements of `nums` (from left to right), report the window's median: the middle value when k is odd, or the average of the two middle values when k is even. Return the list of medians.",
    '''
import heapq

def median_sliding_window(nums, k):
    low, high = [], []          # low: max-heap of (value, index) stored negated; high: min-heap of (value, index)
    gone = set()                # indices that left the window; deleted lazily when they reach a heap top
    ls = hs = 0                 # number of live elements in low / high

    def top_low():
        while low and -low[0][1] in gone:
            heapq.heappop(low)
        return (-low[0][0], -low[0][1]) if low else None

    def top_high():
        while high and high[0][1] in gone:
            heapq.heappop(high)
        return high[0] if high else None

    def rebalance():            # keep ls == hs or ls == hs + 1
        nonlocal ls, hs
        if ls > hs + 1:
            v, j = top_low(); heapq.heappop(low); heapq.heappush(high, (v, j)); ls -= 1; hs += 1
        elif hs > ls:
            v, j = top_high(); heapq.heappop(high); heapq.heappush(low, (-v, -j)); hs -= 1; ls += 1

    out = []
    for i, x in enumerate(nums):
        t = top_low()
        if t is None or (x, i) < t:
            heapq.heappush(low, (-x, -i)); ls += 1
        else:
            heapq.heappush(high, (x, i)); hs += 1
        rebalance()
        if i >= k:                                  # element i - k leaves the window
            j = i - k
            if (nums[j], j) <= top_low():
                ls -= 1
            else:
                hs -= 1
            gone.add(j)
            rebalance()
        if i >= k - 1:
            a = top_low()[0]
            out.append(float(a) if k % 2 else (a + top_high()[0]) / 2)
    return out
''', '''
def median_sliding_window(nums, k):
    out = []
    for i in range(len(nums) - k + 1):
        w = sorted(nums[i:i + k])
        out.append(float(w[k // 2]) if k % 2 else (w[k // 2 - 1] + w[k // 2]) / 2)
    return out
''', "Two heaps give the median of a set. The new problem is deleting the element that leaves the window — heaps can't delete from the middle, so delete lazily.",
    "1) As in the running median, `low` (max-heap) holds the smaller half and `high` (min-heap) the larger half, with |low| = |high| or |high| + 1, so the median comes from the tops. "
    "2) Store (value, index) pairs so every element is unique; the order 'all of low < all of high' is kept on these pairs. "
    "3) Insert: compare with low's top and push into the right heap, then rebalance by moving one top across. "
    "4) Delete the element leaving the window lazily: mark its index as gone and only fix the *live* size counter of the heap it belongs to (it is in low exactly when its pair ≤ low's top). Dead entries are physically popped only when they reach a heap top. "
    "5) Rebalance again using the live counts, then read the median from the (cleaned) tops. Each element is pushed and popped O(1) times, so the total is O(n log n).",
    "O(n log n)", "O(n)",
    [([1, 3, -1, -3, 5, 3, 6, 7], 3), ([1, 2, 3, 4, 2, 3, 1, 4, 2], 3), ([5], 1), ([2, 2, 2, 2], 2), ([1, 4, 2, 3], 4)],
    window_gen, compare="float", cons=["1 ≤ k ≤ len(nums) ≤ 10^5", "−2^31 ≤ nums[i] < 2^31"], comp=PROD + ["Meta"]))


def ipo_gen(r, big):
    n = sz(r, big, 1500, 1, 8)
    return (r.randint(1, 300 if big else n + 1), r.randint(0, 5), rl(r, n, 0, 30), rl(r, n, 0, 40))


A(X("IPO: Maximize Capital With K Projects", "Hard", "Two heaps", "find_maximized_capital", "k: int; w: int; profits: List[int]; capital: List[int]", "int",
    "You start with capital `w` and may finish at most `k` distinct projects, one after another. Project i can be started only if your current capital is at least capital[i]; finishing it adds profits[i] to your capital (the capital is not spent). "
    "Return the largest capital you can end with.",
    '''
import heapq

def find_maximized_capital(k, w, profits, capital):
    projects = sorted(zip(capital, profits))    # by required capital
    affordable, i = [], 0                       # max-heap of profits we can start now
    for _ in range(k):
        while i < len(projects) and projects[i][0] <= w:
            heapq.heappush(affordable, -projects[i][1])
            i += 1
        if not affordable:
            break                               # nothing can be started: we are stuck
        w -= heapq.heappop(affordable)          # take the most profitable affordable project
    return w
''', '''
def find_maximized_capital(k, w, profits, capital):
    used = [False] * len(profits)
    for _ in range(k):
        best = -1
        for i in range(len(profits)):
            if not used[i] and capital[i] <= w and (best < 0 or profits[i] > profits[best]):
                best = i
        if best < 0:
            break
        used[best] = True
        w += profits[best]
    return w
''', "Capital only grows. So once a project is affordable it stays affordable — move it into a 'can start' max-heap and always take the best one.",
    "1) Doing a project never decreases capital, so the set of affordable projects only grows. Among affordable projects the most profitable one is always the best next choice: it raises capital the most, which can only unlock more projects. "
    "2) Sort projects by required capital (a min-heap by capital works too). "
    "3) Repeat up to k times: move every project whose requirement ≤ w into a max-heap of profits; if that heap is empty you're stuck, otherwise pop the largest profit and add it to w. "
    "Each project is moved once and popped at most once — the two structures act like the two heaps of the pattern: 'locked' ordered by capital, 'unlocked' ordered by profit.",
    "O(n log n)", "O(n)",
    [(2, 0, [1, 2, 3], [0, 1, 1]), (3, 0, [1, 2, 3], [0, 1, 2]), (1, 0, [5], [1]), (10, 2, [1, 1], [0, 3]), (2, 5, [3, 2, 9], [6, 5, 8])],
    ipo_gen, cons=["1 ≤ k ≤ 10^5", "0 ≤ w ≤ 10^9", "1 ≤ n ≤ 10^5"], comp=PROD + ["Meta"]))


def range_gen(r, big):
    k = 40 if big else r.randint(1, 4)
    return ([sorted(rl(r, r.randint(1, 50 if big else 5), -100, 100)) for _ in range(k)],)


A(X("Smallest Range Covering Elements From K Lists", "Hard", "K-way merge", "smallest_range", "nums: List[List[int]]", "List[int]",
    "You are given k non-empty lists, each sorted in non-decreasing order. Find the smallest range [a, b] that contains at least one number from every list. "
    "Range [a, b] is smaller than [c, d] if b − a < d − c, or the widths are equal and a < c. Return [a, b].",
    '''
import heapq

def smallest_range(nums):
    heap = [(lst[0], i, 0) for i, lst in enumerate(nums)]
    heapq.heapify(heap)
    hi = max(lst[0] for lst in nums)          # largest current front
    best = None
    while True:
        lo, i, j = heap[0]                    # smallest current front
        if best is None or hi - lo < best[1] - best[0]:
            best = [lo, hi]
        if j + 1 == len(nums[i]):
            return best                       # this list is exhausted: lo can't increase any more
        nxt = nums[i][j + 1]
        heapq.heapreplace(heap, (nxt, i, j + 1))
        hi = max(hi, nxt)
''', '''
import bisect

def smallest_range(nums):
    best = None
    for a in sorted({x for lst in nums for x in lst}):
        b = a
        for lst in nums:
            p = bisect.bisect_left(lst, a)
            if p == len(lst):
                return best
            b = max(b, lst[p])
        if best is None or b - a < best[1] - best[0]:
            best = [a, b]
    return best
''', "Hold one 'front' element from every list. The range they span is [min front, max front]. Which front should move to make the range smaller?",
    "1) Keep one pointer per list; the chosen elements always cover every list, and they span [min, max] of the fronts. "
    "2) To shrink the range the only useful move is to advance the list that holds the minimum (advancing any other front can only raise the max). "
    "3) So: min-heap of (front value, list, index) plus a variable tracking the max front. Record [heap min, max] if it beats the best (strictly smaller width — values are visited in increasing order, so ties automatically keep the smaller a). "
    "4) Pop the min, push the next element of that list and update the max. When the list holding the min runs out, no larger minimum is possible — stop. "
    "This is a k-way merge with a moving window over the merged order: O(N log k).",
    "O(N log k)", "O(k)",
    [([[4, 10, 15, 24, 26], [0, 9, 12, 20], [5, 18, 22, 30]],), ([[1, 2, 3], [1, 2, 3], [1, 2, 3]],), ([[7]],), ([[1, 5], [2, 6]],), ([[-3, 10], [4, 20], [-2, 15]],)],
    range_gen, cons=["1 ≤ k ≤ 3500", "1 ≤ len(list) ≤ 50", "lists sorted non-decreasing"], comp=PROD + ["Lyft", "Snap"]))


def mat_rows(r, big):
    m, n = (12, 40) if big else (r.randint(1, 4), r.randint(1, 4))
    return ([sorted(rl(r, n, 1, 60)) for _ in range(m)], r.randint(1, min(200, n ** m)))


A(X("Kth Smallest Sum Picking One Value per Row", "Hard", "K-way merge", "kth_smallest_row_sum", "mat: List[List[int]]; k: int", "int",
    "Each row of the m × n matrix `mat` is sorted in non-decreasing order. Build an array by picking exactly one element from every row and add them up. Return the `k`-th smallest of all n^m possible sums (duplicates count).",
    '''
import heapq

def kth_smallest_row_sum(mat, k):
    m = len(mat)
    start = (0,) * m
    heap = [(sum(row[0] for row in mat), start)]
    seen = {start}
    for _ in range(k - 1):
        s, idx = heapq.heappop(heap)
        for r in range(m):                      # neighbours: advance one row's pick by one
            if idx[r] + 1 < len(mat[r]):
                nxt = idx[:r] + (idx[r] + 1,) + idx[r + 1:]
                if nxt not in seen:
                    seen.add(nxt)
                    heapq.heappush(heap, (s - mat[r][idx[r]] + mat[r][idx[r] + 1], nxt))
    return heap[0][0]
''', '''
def kth_smallest_row_sum(mat, k):
    sums = [0]
    for row in mat:                             # keep only the k smallest partial sums after each row
        sums = sorted(a + b for a in sums for b in row)[:k]
    return sums[k - 1]
''', "The smallest sum picks column 0 everywhere. Every other selection can be reached from a smaller one by moving one row's pick one step right.",
    "1) A selection is a tuple of column indices, one per row. Its sum never decreases when one row's index moves one step right, so the selections form a 'sorted' graph rooted at (0, 0, …, 0). "
    "2) Best-first search: a min-heap of (sum, tuple), starting with the all-zeros tuple. "
    "3) Pop the smallest; push each of its m neighbours (advance one row by one), using a seen-set so a tuple is pushed only once. "
    "4) After k − 1 pops the heap top is the k-th smallest sum. Each pop pushes ≤ m tuples of length m: O(k · m² log(k·m)). "
    "Alternative: merge rows two at a time, keeping only the k smallest partial sums after each row (k smallest pairs, repeated).",
    "O(k · m² · log(k·m))", "O(k · m²)",
    [([[1, 3, 11], [2, 4, 6]], 5), ([[1, 3, 11], [2, 4, 6]], 9), ([[1, 10, 10], [1, 4, 5], [2, 3, 6]], 7), ([[5]], 1), ([[1, 1], [1, 1]], 3)],
    mat_rows, cons=["1 ≤ m, n ≤ 40", "1 ≤ k ≤ min(200, n^m)"], comp=["Google", "Amazon"]))


def course_gen(r, big):
    n = sz(r, big, 300, 1, 9)
    out = []
    for _ in range(n):
        d = r.randint(1, 40 if big else 6)
        out.append([d, r.randint(d, 3000 if big else 20)])
    return (out,)


A(X("Course Schedule III", "Hard", "Scheduling", "schedule_course", "courses: List[List[int]]", "int",
    "`courses[i] = [duration, last_day]`: the course takes `duration` consecutive days and must be finished by day `last_day`. You start on day 1 and can take only one course at a time. "
    "Return the maximum number of courses you can complete.",
    '''
import heapq

def schedule_course(courses):
    taken, time = [], 0                       # max-heap of durations of the courses kept so far
    for d, last in sorted(courses, key=lambda c: c[1]):
        heapq.heappush(taken, -d)
        time += d
        if time > last:                       # over the deadline: drop the longest course kept
            time += heapq.heappop(taken)
    return len(taken)
''', '''
def schedule_course(courses):
    cs = sorted(courses, key=lambda c: c[1])
    T = max([c[1] for c in cs] + [0])
    NEG = -1
    best = [NEG] * (T + 1)                    # best[t] = most courses finishing exactly at time t
    best[0] = 0
    for d, last in cs:
        for t in range(last, d - 1, -1):
            if best[t - d] != NEG and best[t - d] + 1 > best[t]:
                best[t] = best[t - d] + 1
    return max(best)
''', "Take courses in deadline order. If the schedule becomes late, which already-chosen course is the best one to throw away?",
    "1) Exchange argument: any feasible set of courses can be run in order of last_day, so process courses sorted by deadline. "
    "2) Add each course to the plan (push its duration into a max-heap and add it to the total time). "
    "3) If the total time now exceeds this course's deadline, remove the longest course in the plan (pop the max). The count is unchanged by this swap, the total time drops as much as possible, and every earlier deadline stays satisfied because the plan only got shorter. "
    "4) The heap size at the end is the answer. A knapsack-style DP over time also works but costs O(n · maxDay).",
    "O(n log n)", "O(n)",
    [([[100, 200], [200, 1300], [1000, 1250], [2000, 3200]],), ([[1, 2]],), ([[3, 2], [4, 3]],), ([[5, 5], [4, 6], [2, 6]],), ([[2, 3], [2, 3], [2, 4]],)],
    course_gen, cons=["1 ≤ len(courses) ≤ 10^4", "1 ≤ duration ≤ last_day ≤ 10^4"], comp=["Google", "Amazon", "WeWork"]))


def refuel_gen(r, big):
    target = r.randint(1, 5000 if big else 60)
    n = 400 if big else r.randint(0, 6)
    pos = sorted(r.sample(range(1, target), min(n, max(target - 1, 0)))) if target > 1 else []
    return (target, r.randint(1, 200 if big else 25), [[p, r.randint(1, 60 if big else 25)] for p in pos])


A(X("Minimum Number of Refueling Stops", "Hard", "Scheduling", "min_refuel_stops", "target: int; start_fuel: int; stations: List[List[int]]", "int",
    "A car drives east from position 0 to position `target` and uses one litre of fuel per unit of distance. It starts with `start_fuel` litres and an unlimited tank. "
    "`stations[i] = [position, fuel]` (sorted by position) — stopping there adds all of that station's fuel. Return the minimum number of stops needed to reach `target`, or −1 if it's impossible.",
    '''
import heapq

def min_refuel_stops(target, start_fuel, stations):
    passed = []                                 # max-heap of fuel at stations we drove past
    reach, stops, i = start_fuel, 0, 0
    while reach < target:
        while i < len(stations) and stations[i][0] <= reach:
            heapq.heappush(passed, -stations[i][1])
            i += 1
        if not passed:
            return -1
        reach -= heapq.heappop(passed)          # 'retroactively' stop at the best passed station
        stops += 1
    return stops
''', '''
def min_refuel_stops(target, start_fuel, stations):
    n = len(stations)
    far = [start_fuel] + [0] * n                # far[s] = furthest reach using s stops
    for i, (pos, fuel) in enumerate(stations):
        for s in range(i, -1, -1):
            if far[s] >= pos:
                far[s + 1] = max(far[s + 1], far[s] + fuel)
    for s in range(n + 1):
        if far[s] >= target:
            return s
    return -1
''', "Drive as far as you can. When you run dry, pretend you had stopped at the best station you already passed.",
    "1) Fuel is never wasted with an unlimited tank, so the only question is *which* stations to stop at, not when. "
    "2) Keep driving; push the fuel of every station within reach into a max-heap — these are stations you could have stopped at. "
    "3) When the current reach is short of the target, take the largest fuel in the heap (one more stop) and extend the reach. Choosing the largest is optimal: any plan with the same number of stops reaches no further. "
    "4) If the heap is empty while you're still short, the target is unreachable (−1). "
    "The O(n²) DP 'furthest reach with s stops' gives the same answer and is a good check.",
    "O(n log n)", "O(n)",
    [(1, 1, []), (100, 1, [[10, 100]]), (100, 10, [[10, 60], [20, 30], [30, 30], [60, 40]]), (50, 20, [[10, 5], [20, 30]]), (10, 5, [[5, 5]])],
    refuel_gen, cons=["1 ≤ target, start_fuel ≤ 10^9", "0 ≤ len(stations) ≤ 500", "0 < position < target, strictly increasing"], comp=PROD + ["Uber"]))


def freq_ops(r, big):
    ops, size = [], 0
    for _ in range(3000 if big else r.randint(1, 14)):
        if size and r.random() < 0.4:
            ops.append(0)
            size -= 1
        else:
            ops.append(r.randint(1, 20 if big else 4))
            size += 1
    return (ops,)


A(X("Maximum Frequency Stack", "Hard", "Counting + heap", "freq_stack", "ops: List[int]", "List[int]",
    "Simulate a stack that pops by frequency. Each operation in `ops` is either a positive value x — *push x* — or 0 — *pop*: remove and return the most frequent value currently in the stack; "
    "if several values are tied for most frequent, remove the one pushed most recently. Pops only happen when the stack is non-empty. Return the popped values in order.",
    '''
import heapq
from collections import Counter

def freq_stack(ops):
    freq, heap, t, out = Counter(), [], 0, []
    for op in ops:
        if op:
            freq[op] += 1
            t += 1
            heapq.heappush(heap, (-freq[op], -t, op))   # highest frequency first, then most recent
        else:
            _, _, v = heapq.heappop(heap)
            freq[v] -= 1
            out.append(v)
    return out
''', '''
def freq_stack(ops):
    st, out = [], []
    for op in ops:
        if op:
            st.append(op)
        else:
            top = max(st.count(v) for v in st)
            for i in range(len(st) - 1, -1, -1):
                if st.count(st[i]) == top:
                    out.append(st.pop(i))
                    break
    return out
''', "Tag every push with (frequency of that value at the moment of the push, push time). The entry to pop is the max of those tags.",
    "1) When x is pushed for the c-th time, record the entry (c, time, x). The c-th copy of x will be the one removed when x is the most frequent and is popped — the copies come off in reverse order. "
    "2) Pop rule = largest c, then largest time. So keep all entries in a heap keyed by (−c, −time). "
    "3) Pop: take the top entry, decrement freq[x]. The heap still contains x's lower-frequency entries, which become correct the moment x's count drops — no fix-up needed. "
    "4) Each operation is O(log n). (The O(1) version keeps a stack per frequency level plus the current max frequency.)",
    "O(q log q)", "O(q)",
    [([5, 7, 5, 7, 4, 5, 0, 0, 0, 0],), ([1, 0],), ([1, 2, 3, 0, 0, 0],), ([2, 2, 1, 0, 1, 0, 0],), ([4, 4, 4, 0, 4, 0],)],
    freq_ops, cons=["1 ≤ len(ops) ≤ 2·10^4", "1 ≤ x ≤ 10^9"], comp=PROD + ["Apple"]))


def worker_gen(r, big):
    n = sz(r, big, 300, 1, 8)
    return (rl(r, n, 1, 30), rl(r, n, 1, 60), r.randint(1, n))


A(X("Minimum Cost to Hire K Workers", "Hard", "Size-k heap", "mincost_to_hire_workers", "quality: List[int]; wage: List[int]; k: int", "float",
    "Worker i has quality[i] and a minimum wage[i]. Hire exactly `k` workers so that (1) everyone is paid at least their minimum wage and (2) pay is proportional to quality within the group "
    "(a worker with twice the quality of another is paid twice as much). Return the least total amount of money needed.",
    '''
import heapq

def mincost_to_hire_workers(quality, wage, k):
    workers = sorted((w / q, q) for q, w in zip(quality, wage))   # by wage-per-quality ratio
    heap, qsum, best = [], 0, float("inf")       # heap: the k smallest qualities (max-heap)
    for ratio, q in workers:
        heapq.heappush(heap, -q)
        qsum += q
        if len(heap) > k:
            qsum += heapq.heappop(heap)          # drop the largest quality
        if len(heap) == k:
            best = min(best, ratio * qsum)       # everyone paid at this (highest) ratio
    return best
''', '''
def mincost_to_hire_workers(quality, wage, k):
    n, best = len(quality), float("inf")
    for i in range(n):                           # worker i sets the pay ratio
        r = wage[i] / quality[i]
        qs = sorted(quality[j] for j in range(n) if wage[j] / quality[j] <= r)
        if len(qs) >= k:
            best = min(best, r * sum(qs[:k]))
    return best
''', "In any group, everyone is paid (group's highest wage/quality ratio) × quality. Fix the ratio; then you want the k smallest qualities.",
    "1) With pay proportional to quality, the group's pay rate per unit of quality must be at least every member's wage/quality ratio — so it equals the largest ratio in the group, and the cost is ratio_max × (sum of qualities). "
    "2) Sort workers by ratio. When you reach worker i, everyone before has a smaller or equal ratio, so ratio_i can be the group's rate. "
    "3) With the rate fixed, choose the k smallest qualities among the workers seen so far: keep them in a max-heap of size k with a running sum, evicting the largest quality whenever the heap exceeds k. "
    "4) Each time the heap holds k workers, ratio_i × sum is a candidate; take the minimum. (If worker i itself was evicted, the candidate overpays a group that is checked again at its own ratio, so the minimum stays correct.)",
    "O(n log n)", "O(n)",
    [([10, 20, 5], [70, 50, 30], 2), ([3, 1, 10, 10, 1], [4, 8, 2, 2, 7], 3), ([4], [8], 1), ([1, 1], [5, 3], 2), ([2, 4, 8], [2, 4, 8], 2)],
    worker_gen, compare="float", cons=["1 ≤ k ≤ n ≤ 10^4", "1 ≤ quality[i], wage[i] ≤ 10^4"], comp=["Google", "Amazon"]))


def team_gen(r, big):
    n = sz(r, big, 400, 1, 8)
    return (n, rl(r, n, 1, 10**5 if big else 20), rl(r, n, 1, 10**5 if big else 20), r.randint(1, n))


A(X("Maximum Performance of a Team", "Hard", "Size-k heap", "max_performance", "n: int; speed: List[int]; efficiency: List[int]; k: int", "int",
    "There are n engineers with the given `speed` and `efficiency`. Choose **at most** k of them (at least one). A team's performance is (sum of speeds) × (minimum efficiency in the team). "
    "Return the maximum performance modulo 10^9 + 7 (maximise the true value, then take the modulus).",
    '''
import heapq

def max_performance(n, speed, efficiency, k):
    engineers = sorted(zip(efficiency, speed), reverse=True)   # by efficiency, high to low
    heap, total, best = [], 0, 0                               # heap: the largest speeds so far (≤ k)
    for eff, spd in engineers:
        heapq.heappush(heap, spd)
        total += spd
        if len(heap) > k:
            total -= heapq.heappop(heap)                       # drop the slowest
        best = max(best, total * eff)                          # eff is the team minimum
    return best % (10**9 + 7)
''', '''
def max_performance(n, speed, efficiency, k):
    best = 0
    for i in range(n):                                         # engineer i has the minimum efficiency
        others = sorted((speed[j] for j in range(n) if j != i and efficiency[j] >= efficiency[i]), reverse=True)
        best = max(best, (speed[i] + sum(others[:k - 1])) * efficiency[i])
    return best % (10**9 + 7)
''', "Sweep engineers from most to least efficient; the current one fixes the minimum. Who else should be on the team?",
    "1) Fix the engineer with the minimum efficiency. Every other member must have efficiency at least that, and with the minimum fixed you want the largest speeds. "
    "2) Sort by efficiency descending; at engineer i, all engineers already seen are allowed partners. "
    "3) Keep a min-heap of at most k speeds with their running sum: push speed_i, and if the heap exceeds k pop the smallest speed. "
    "4) Candidate = sum × efficiency_i. Speeds are positive, so using up to k members never hurts. Take the maximum over all i and apply the modulus only at the end — reducing earlier would break the comparison.",
    "O(n log n)", "O(n)",
    [(6, [2, 10, 3, 1, 5, 8], [5, 4, 3, 9, 7, 2], 2), (6, [2, 10, 3, 1, 5, 8], [5, 4, 3, 9, 7, 2], 3), (6, [2, 10, 3, 1, 5, 8], [5, 4, 3, 9, 7, 2], 4), (1, [7], [3], 1), (3, [1, 1, 1], [5, 5, 5], 2)],
    team_gen, cons=["1 ≤ k ≤ n ≤ 10^5", "1 ≤ speed[i], efficiency[i] ≤ 10^5"], comp=PROD + ["Meta"]))


def miq_gen(r, big):
    iv = []
    for _ in range(sz(r, big, 1200, 1, 7)):
        a = r.randint(1, 1000 if big else 30)
        iv.append([a, a + r.randint(0, 80 if big else 8)])
    return (iv, rl(r, 1200 if big else r.randint(1, 7), 1, 1080 if big else 40))


A(X("Minimum Interval to Include Each Query", "Hard", "Scheduling", "min_interval", "intervals: List[List[int]]; queries: List[int]", "List[int]",
    "`intervals[i] = [left, right]` covers every integer from left to right inclusive; its size is right − left + 1. For each query q, return the size of the smallest interval that contains q, or −1 if no interval does.",
    '''
import heapq

def min_interval(intervals, queries):
    iv = sorted(intervals)
    ans = [-1] * len(queries)
    heap, i = [], 0                                       # (size, right) of intervals that have started
    for qi in sorted(range(len(queries)), key=lambda j: queries[j]):
        q = queries[qi]
        while i < len(iv) and iv[i][0] <= q:
            heapq.heappush(heap, (iv[i][1] - iv[i][0] + 1, iv[i][1]))
            i += 1
        while heap and heap[0][1] < q:                    # ended before q (and before every later query)
            heapq.heappop(heap)
        if heap:
            ans[qi] = heap[0][0]
    return ans
''', '''
def min_interval(intervals, queries):
    out = []
    for q in queries:
        sizes = [r - l + 1 for l, r in intervals if l <= q <= r]
        out.append(min(sizes) if sizes else -1)
    return out
''', "Answer the queries offline in increasing order. Then intervals 'open' as you sweep right, and the ones that have closed can be thrown away for good.",
    "1) Sort intervals by left end and process query values in increasing order (remember original positions). "
    "2) For query q, push every interval with left ≤ q into a min-heap keyed by (size, right). "
    "3) Pop from the top while its right < q: it can't contain q, and since later queries are larger it can't contain them either. "
    "4) The heap top is now the smallest interval that started at or before q and ends at or after q — exactly the answer. "
    "Every interval is pushed and popped once: O((n + q) log n) instead of O(n·q).",
    "O((n + q) log n)", "O(n + q)",
    [([[1, 4], [2, 4], [3, 6], [4, 4]], [2, 3, 4, 5]), ([[2, 3], [2, 5], [1, 8], [20, 25]], [2, 19, 5, 22]), ([[5, 5]], [5, 4]), ([[1, 10]], [1, 10, 11]), ([[1, 2], [1, 2]], [2, 2])],
    miq_gen, cons=["1 ≤ len(intervals), len(queries) ≤ 10^5", "1 ≤ left ≤ right ≤ 10^7"], comp=["Google", "Amazon"]))


def rooms_gen(r, big):
    m = sz(r, big, 1500, 1, 8)
    starts = r.sample(range(0, 5000 if big else 30), m)
    return (r.randint(1, 30 if big else 3), [[s, s + r.randint(1, 60 if big else 8)] for s in starts])


A(X("Meeting Rooms III", "Hard", "Scheduling", "most_booked", "n: int; meetings: List[List[int]]", "int",
    "There are n rooms numbered 0..n−1. `meetings[i] = [start, end]` is a half-open interval [start, end); all starts are distinct. Meetings are handled in order of start time: "
    "a meeting takes the free room with the lowest number; if no room is free it waits until a room frees up (the earliest-freed room, lowest number on ties) and then runs for its original duration. "
    "Return the room that hosted the most meetings (lowest number on ties).",
    '''
import heapq

def most_booked(n, meetings):
    free = list(range(n))                     # free room numbers (already a valid heap)
    busy = []                                 # (end time, room)
    count = [0] * n
    for s, e in sorted(meetings):
        while busy and busy[0][0] <= s:       # release rooms that finished by now
            heapq.heappush(free, heapq.heappop(busy)[1])
        if free:
            room = heapq.heappop(free)
            heapq.heappush(busy, (e, room))
        else:                                 # wait for the earliest room; keep the duration
            t, room = heapq.heappop(busy)
            heapq.heappush(busy, (t + e - s, room))
        count[room] += 1
    return count.index(max(count))
''', '''
def most_booked(n, meetings):
    free_at, count = [0] * n, [0] * n
    for s, e in sorted(meetings):
        avail = [r for r in range(n) if free_at[r] <= s]
        if avail:
            room = avail[0]
            free_at[room] = e
        else:
            room = min(range(n), key=lambda r: (free_at[r], r))
            free_at[room] += e - s
        count[room] += 1
    return count.index(max(count))
''', "Two heaps again: free rooms by number, busy rooms by (end time, number).",
    "1) Sort meetings by start. Keep a min-heap of free room numbers and a min-heap of busy rooms keyed by (end time, room). "
    "2) Before placing a meeting that starts at s, move every busy room with end ≤ s back to the free heap. "
    "3) If a room is free, take the lowest-numbered one; the meeting ends at e. "
    "4) Otherwise pop the busy room that frees first (ties → lower number) — the delayed meeting starts then and ends at that time + (e − s). "
    "5) Count meetings per room and return the first room with the maximum count. Times can grow beyond the input values, so use 64-bit integers in other languages.",
    "O(m log m + m log n)", "O(n)",
    [(2, [[0, 10], [1, 5], [2, 7], [3, 4]]), (3, [[1, 20], [2, 10], [3, 5], [4, 9], [6, 8]]), (1, [[0, 1]]), (2, [[0, 5], [5, 6], [6, 7]]), (3, [[0, 2], [1, 2], [2, 3]])],
    rooms_gen, cons=["1 ≤ n ≤ 100", "1 ≤ len(meetings) ≤ 10^5", "0 ≤ start < end ≤ 5·10^5, distinct starts"], comp=["Google", "Microsoft", "Amazon"]))


def free_gen(r, big):
    emps = []
    for _ in range(40 if big else r.randint(1, 4)):
        m = r.randint(1, 10 if big else 3)
        pts = sorted(r.sample(range(0, 2000 if big else 30), 2 * m))
        emps.append([[pts[2 * i], pts[2 * i + 1]] for i in range(m)])
    return (emps,)


A(X("Employee Free Time", "Hard", "K-way merge", "employee_free_time", "schedule: List[List[List[int]]]", "List[List[int]]",
    "`schedule[i]` lists employee i's working intervals `[start, end]` (start < end), sorted and non-overlapping. Return the finite intervals of positive length during which **every** employee is free, in increasing order. "
    "Ignore time before the first interval starts and after the last one ends.",
    '''
import heapq

def employee_free_time(schedule):
    heap = [(emp[0][0], emp[0][1], i, 0) for i, emp in enumerate(schedule) if emp]
    heapq.heapify(heap)
    out, covered = [], None                 # covered: end of the busy time merged so far
    while heap:
        s, e, i, j = heapq.heappop(heap)    # next interval in global start order
        if covered is not None and s > covered:
            out.append([covered, s])        # a gap nobody is working in
        covered = e if covered is None else max(covered, e)
        if j + 1 < len(schedule[i]):
            ns, ne = schedule[i][j + 1]
            heapq.heappush(heap, (ns, ne, i, j + 1))
    return out
''', '''
def employee_free_time(schedule):
    ivs = [iv for emp in schedule for iv in emp]
    lo, hi = min(s for s, _ in ivs), max(e for _, e in ivs)
    out = []
    for t in range(lo, hi):                 # unit segment [t, t + 1]
        busy = any(s <= t and t + 1 <= e for s, e in ivs)
        if not busy:
            if out and out[-1][1] == t:
                out[-1][1] = t + 1
            else:
                out.append([t, t + 1])
    return out
''', "Every employee's list is sorted. Merge all lists by start time and watch for gaps in the merged busy time.",
    "1) Common free time = gaps in the union of everybody's busy intervals. "
    "2) Each employee's list is sorted, so run a k-way merge: a min-heap holds the next interval (by start) of every employee. "
    "3) Track `covered` = the furthest end of all intervals popped so far. When the next popped interval starts after `covered`, the gap [covered, start] is free for everyone. "
    "4) Update covered = max(covered, end) and push that employee's next interval. "
    "The heap holds one interval per employee: O(N log k), and you never build one big sorted list.",
    "O(N log k)", "O(k)",
    [([[[1, 2], [5, 6]], [[1, 3]], [[4, 10]]],), ([[[1, 3], [6, 7]], [[2, 4]], [[2, 5], [9, 12]]],), ([[[1, 5]]],), ([[[1, 2]], [[3, 4]]],), ([[[0, 2], [4, 6]], [[2, 4]]],)],
    free_gen, cons=["1 ≤ employees ≤ 50", "1 ≤ intervals per employee ≤ 50", "0 ≤ start < end ≤ 10^8"], comp=["Google", "Airbnb", "Pinterest"]))

# ====================================================================== Advanced
def sky_gen(r, big):
    b = []
    for _ in range(sz(r, big, 300, 1, 6)):
        l = r.randint(0, 2000 if big else 20)
        b.append([l, l + r.randint(1, 200 if big else 8), r.randint(1, 100 if big else 6)])
    return (sorted(b),)


A(X("The Skyline Problem", "Advanced", "Scheduling", "get_skyline", "buildings: List[List[int]]", "List[List[int]]",
    "Each building is `[left, right, height]` — a rectangle on flat ground from x = left to x = right (left < right). Buildings are sorted by left. "
    "Return the skyline as key points `[x, h]`: each marks where the outline's height changes to h, sorted by x. The last key point has height 0; there must be no two consecutive points with the same height.",
    '''
import heapq

def get_skyline(buildings):
    # start events carry -height (taller first at the same x); end events carry 0
    events = sorted([(l, -h, r) for l, r, h in buildings] + [(r, 0, 0) for _, r, _ in buildings])
    live = [(0, float("inf"))]                    # max-heap of (-height, right); ground never ends
    out = []
    for x, neg_h, r in events:
        while live[0][1] <= x:                    # lazily drop buildings that ended at or before x
            heapq.heappop(live)
        if neg_h:
            heapq.heappush(live, (neg_h, r))
        h = -live[0][0]
        if not out or out[-1][1] != h:
            out.append([x, h])
    return out
''', '''
def get_skyline(buildings):
    xs = sorted({x for l, r, _ in buildings for x in (l, r)})
    out = []
    for x in xs:
        h = max([b[2] for b in buildings if b[0] <= x < b[1]] + [0])
        if not out or out[-1][1] != h:
            out.append([x, h])
    return out
''', "The outline can only change at a building's left or right edge. At each such x the height is the tallest building still standing — a max-heap.",
    "1) The skyline height at x is the max height of buildings with left ≤ x < right, so it can only change at the 2n edge coordinates. "
    "2) Sweep the edges in order. Starts add a building to a max-heap keyed by height (also remember its right edge); ends don't remove anything directly. "
    "3) Lazy deletion: before reading the height at x, pop heap tops whose right edge ≤ x — buried buildings that have ended don't matter until they surface. "
    "4) Sort events so that at the same x the starts come first, tallest first; then only the first event at each x can change the height and duplicate points don't appear. "
    "5) Emit [x, current max] whenever the height differs from the last key point. O(n log n).",
    "O(n log n)", "O(n)",
    [([[2, 9, 10], [3, 7, 15], [5, 12, 12], [15, 20, 10], [19, 24, 8]],), ([[0, 2, 3], [2, 5, 3]],), ([[1, 2, 1]],), ([[1, 5, 3], [1, 5, 3], [2, 3, 5]],), ([[0, 3, 2], [1, 2, 2], [3, 4, 2]],)],
    sky_gen, cons=["1 ≤ len(buildings) ≤ 10^4", "0 ≤ left < right ≤ 2^31 − 1", "1 ≤ height ≤ 2^31 − 1"], comp=PROD + ["Meta", "Uber"]))


def rain_gen(r, big):
    m, n = (40, 40) if big else (r.randint(1, 6), r.randint(1, 6))
    return ([rl(r, n, 0, 9 if r.random() < 0.6 else 30) for _ in range(m)],)


A(X("Trapping Rain Water II", "Advanced", "Scheduling", "trap_rain_water", "height_map: List[List[int]]", "int",
    "`height_map` is an m × n grid of block heights. After heavy rain, water can pool on cells as long as it can't flow off the edge of the grid (water flows to the 4 side neighbours). "
    "Return the total volume of water trapped.",
    '''
import heapq

def trap_rain_water(height_map):
    m, n = len(height_map), len(height_map[0])
    seen = [[False] * n for _ in range(m)]
    heap = []                                       # the current boundary, lowest wall first
    for i in range(m):
        for j in range(n):
            if i in (0, m - 1) or j in (0, n - 1):
                heapq.heappush(heap, (height_map[i][j], i, j))
                seen[i][j] = True
    water = 0
    while heap:
        level, i, j = heapq.heappop(heap)           # the weakest point of the wall around the unvisited area
        for a, b in ((i + 1, j), (i - 1, j), (i, j + 1), (i, j - 1)):
            if 0 <= a < m and 0 <= b < n and not seen[a][b]:
                seen[a][b] = True
                water += max(0, level - height_map[a][b])
                heapq.heappush(heap, (max(level, height_map[a][b]), a, b))
    return water
''', '''
def trap_rain_water(height_map):
    m, n = len(height_map), len(height_map[0])
    INF = float("inf")
    lvl = [[height_map[i][j] if i in (0, m - 1) or j in (0, n - 1) else INF for j in range(n)] for i in range(m)]
    changed = True
    while changed:                                  # water level = max(height, lowest neighbouring level), iterated to a fixed point
        changed = False
        for i in range(1, m - 1):
            for j in range(1, n - 1):
                v = max(height_map[i][j], min(lvl[i - 1][j], lvl[i + 1][j], lvl[i][j - 1], lvl[i][j + 1]))
                if v < lvl[i][j]:
                    lvl[i][j] = v
                    changed = True
    return sum(lvl[i][j] - height_map[i][j] for i in range(m) for j in range(n))
''', "Water escapes through the lowest point of the surrounding wall. Start with the grid border as the wall and always grow it from its lowest cell.",
    "1) The border cells hold no water; they form the initial 'wall'. Put them in a min-heap by height. "
    "2) Pop the lowest wall cell (level L). Any unvisited neighbour is enclosed by a wall whose weakest point is L — water can't rise above L there without spilling through this cell, and it can reach L because every lower route out has already been processed. "
    "3) So the neighbour holds max(0, L − its height) water. Mark it visited and push it with level max(L, its height) — it becomes part of the wall. "
    "4) Repeat until the heap is empty. This is Dijkstra-like: the heap always expands the region from its lowest boundary, so each cell's water level is final when first reached. O(mn log(mn)).",
    "O(mn log(mn))", "O(mn)",
    [([[1, 4, 3, 1, 3, 2], [3, 2, 1, 3, 2, 4], [2, 3, 3, 2, 3, 1]],), ([[3, 3, 3, 3, 3], [3, 2, 2, 2, 3], [3, 2, 1, 2, 3], [3, 2, 2, 2, 3], [3, 3, 3, 3, 3]],), ([[5]],), ([[1, 2], [3, 4]],), ([[5, 5, 5], [5, 1, 5], [5, 5, 5]],)],
    rain_gen, cons=["1 ≤ m, n ≤ 200", "0 ≤ height ≤ 2·10^4"], comp=PROD + ["Twitter"]))


def thirds_gen(r, big):
    n = 200 if big else r.randint(1, 4)
    return (rl(r, 3 * n, 1, 100 if big else 20),)


A(X("Minimum Difference in Sums After Removing a Third", "Advanced", "Two heaps", "minimum_difference", "nums: List[int]", "int",
    "`nums` has 3n elements. Remove any n of them (any positions). The remaining 2n elements keep their order; split them into the first n (sum_first) and the last n (sum_second). "
    "Return the minimum possible value of sum_first − sum_second.",
    '''
import heapq

def minimum_difference(nums):
    n = len(nums) // 3
    # left[i]: smallest possible sum of n values chosen from nums[:n + i]
    heap = [-x for x in nums[:n]]
    heapq.heapify(heap)
    s = sum(nums[:n])
    left = [s]
    for x in nums[n:2 * n]:
        heapq.heappush(heap, -x)
        s += x + heapq.heappop(heap)             # drop the largest value
        left.append(s)
    # right[i]: largest possible sum of n values chosen from nums[n + i:]
    heap = list(nums[2 * n:])
    heapq.heapify(heap)
    s = sum(heap)
    right = [s]
    for x in reversed(nums[n:2 * n]):
        heapq.heappush(heap, x)
        s += x - heapq.heappop(heap)             # drop the smallest value
        right.append(s)
    right.reverse()
    return min(l - r for l, r in zip(left, right))
''', '''
def minimum_difference(nums):
    n = len(nums) // 3
    best = None
    for cut in range(n, 2 * n + 1):              # first part comes from nums[:cut], second from nums[cut:]
        a = sum(sorted(nums[:cut])[:n])
        b = sum(sorted(nums[cut:], reverse=True)[:n])
        if best is None or a - b < best:
            best = a - b
    return best
''', "Some cut position separates the n kept 'first' elements from the n kept 'second' elements. For each cut you want the n smallest on the left and the n largest on the right.",
    "1) After removal, the last kept element of the first half sits at some index < cut ≤ the first kept element of the second half, with n ≤ cut ≤ 2n. "
    "2) For a fixed cut, the best choice is the n smallest values of nums[:cut] and the n largest of nums[cut:]. "
    "3) Prefix pass: a max-heap of size n over nums[:cut] keeps the n smallest values and their sum as cut grows from n to 2n (push new value, pop the max). "
    "4) Suffix pass: a min-heap of size n over nums[cut:] keeps the n largest values as cut shrinks from 2n to n. "
    "5) Answer = min over cuts of left_sum − right_sum. Two heap sweeps make it O(n log n) instead of re-sorting for every cut.",
    "O(n log n)", "O(n)",
    [([3, 1, 2],), ([7, 9, 5, 8, 1, 3],), ([1, 1, 1, 1, 1, 1],), ([10, 1, 1, 1, 10, 10],), ([5, 4, 3, 2, 1, 6, 7, 8, 9],)],
    thirds_gen, cons=["len(nums) == 3n", "1 ≤ n ≤ 10^5", "1 ≤ nums[i] ≤ 10^5"], comp=["Google", "Amazon"]))


def ksum_gen(r, big):
    n = 16 if big else r.randint(1, 8)
    return (rl(r, n, -50, 50), r.randint(1, min(2000, 2 ** n)))


A(X("K-th Largest Subsequence Sum", "Advanced", "K-way merge", "k_sum", "nums: List[int]; k: int", "int",
    "A subsequence of `nums` is any subset of its elements (the empty subsequence has sum 0). Of all 2^n subsequence sums (duplicates count), return the `k`-th largest.",
    '''
import heapq

def k_sum(nums, k):
    best = sum(x for x in nums if x > 0)       # the largest sum: take every positive value
    a = sorted(abs(x) for x in nums)           # every other sum = best − (sum of a subset of a)
    if k == 1:
        return best
    heap = [(a[0], 0)]                         # (subset sum, index of its largest element)
    for _ in range(k - 2):
        s, i = heapq.heappop(heap)
        if i + 1 < len(a):
            heapq.heappush(heap, (s + a[i + 1], i + 1))          # add the next element
            heapq.heappush(heap, (s - a[i] + a[i + 1], i + 1))   # swap the last element for the next
    return best - heap[0][0]
''', '''
def k_sum(nums, k):
    sums = [0]
    for x in nums:
        sums += [s + x for s in sums]
    return sorted(sums, reverse=True)[k - 1]
''', "The largest sum takes all positives. Dropping a positive or adding a negative x costs |x|. So you need the k-th smallest subset sum of the absolute values.",
    "1) Max sum M = sum of positive values. Any other subsequence differs from it by removing some positives / adding some negatives, each costing |x|. So answer = M − (k-th smallest subset sum of |nums|), counting the empty subset as the first. "
    "2) Sort the absolute values a. Enumerate subset sums in increasing order with a heap of (sum, i) where i is the largest index used. "
    "3) From (s, i) there are exactly two children: add a[i + 1], or replace a[i] with a[i + 1]. Every non-empty subset is generated exactly once by this rule, and children are never smaller than their parent — so heap pops come out in sorted order. "
    "4) Start from ({a[0]}, 0); after k − 2 pops the top is the k-th smallest subset sum (the empty subset was the 1st). O(n log n + k log k) instead of 2^n.",
    "O(n log n + k log k)", "O(k)",
    [([2, 4, -2], 5), ([1, -2, 3, 4, -10, 12], 16), ([5], 2), ([-3], 1), ([0, 0, 0], 8)],
    ksum_gen, cons=["1 ≤ n ≤ 10^5", "−10^9 ≤ nums[i] ≤ 10^9", "1 ≤ k ≤ min(2000, 2^n)"], comp=["Amazon", "Google"]))


def dev_gen(r, big):
    return (rl(r, sz(r, big, 300, 2, 8), 1, 10**6 if big else 40),)


A(X("Minimize Deviation in Array", "Advanced", "Scheduling", "minimum_deviation", "nums: List[int]", "int",
    "You may apply these operations any number of times: if an element is even, divide it by 2; if an element is odd, multiply it by 2. "
    "The deviation of the array is (maximum − minimum). Return the minimum deviation you can reach.",
    '''
import heapq

def minimum_deviation(nums):
    heap = [-(x * 2 if x % 2 else x) for x in nums]   # raise every value to its largest reachable form
    heapq.heapify(heap)
    lo = -max(heap)                                   # current minimum
    best = float("inf")
    while True:
        hi = -heapq.heappop(heap)
        best = min(best, hi - lo)
        if hi % 2:                                    # odd maximum can't be lowered any further
            return best
        heapq.heappush(heap, -(hi // 2))              # halve the maximum
        lo = min(lo, hi // 2)
''', '''
import bisect

def minimum_deviation(nums):
    options = []                                      # all values each element can become, sorted
    for x in nums:
        if x % 2:
            options.append([x, 2 * x])
        else:
            v, opts = x, []
            while v % 2 == 0:
                opts.append(v)
                v //= 2
            opts.append(v)
            options.append(sorted(opts))
    best = None
    for lo in sorted({v for o in options for v in o}):
        hi = lo
        for o in options:
            p = bisect.bisect_left(o, lo)
            if p == len(o):
                return best
            hi = max(hi, o[p])
        best = hi - lo if best is None else min(best, hi - lo)
    return best
''', "Normalise first: double every odd value once, so from now on values can only go down (by halving). Then repeatedly shrink the maximum.",
    "1) An odd value can become 2x once; an even value can be halved until odd. If you first double every odd value, every element is at its largest reachable value and the only remaining moves are halvings. "
    "2) Now the only way to reduce max − min is to lower the maximum (raising the minimum is impossible). "
    "3) Keep a max-heap and the current minimum. Repeatedly: record max − min; if the max is odd, stop — it can't move and nothing else helps; otherwise halve it, push it back and update the minimum. "
    "4) Each value is halved at most log(value) times: O(n log n log W). This is the 'smallest range covering one option per element' problem solved greedily.",
    "O(n log n log W)", "O(n)",
    [([1, 2, 3, 4],), ([4, 1, 5, 20, 3],), ([2, 10, 8],), ([3, 5],), ([7, 7],)],
    dev_gen, cons=["2 ≤ n ≤ 5·10^4", "1 ≤ nums[i] ≤ 10^9"], comp=["Samsung", "Amazon"]))

# ---- END
FAMILIES = [Fam(f"heap-{d.lower()}", variants=[v for v in ALL if v["diff"] == d], topic=T)
            for d in ("Basic", "Easy", "Medium", "Hard", "Advanced")]
