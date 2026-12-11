from _lib import P, ints, word, size

SVC = ["Infosys", "TCS", "Wipro", "Accenture", "Cognizant", "Capgemini"]
PROD = ["Amazon", "Microsoft", "Google", "Flipkart", "Adobe"]


def _intervals(r, n, lo=0, hi=60):
    out = []
    for _ in range(n):
        a = r.randint(lo, hi)
        out.append([a, a + r.randint(0, 12)])
    return out


def _fenwick_queries(r, n, q):
    nums = ints(r, n, -20, 20)
    qs = []
    for _ in range(q):
        if r.random() < 0.4:
            qs.append(["update", r.randrange(n), r.randint(-20, 20)])
        else:
            a, b = sorted((r.randrange(n), r.randrange(n)))
            qs.append(["sum", a, b])
    return nums, qs


PROBLEMS = [
    # ================================================================== Dynamic Programming
    P(title="Climbing Stairs", topic="Dynamic Programming", sub="1-D recurrence", diff="Easy", companies=SVC + PROD,
      fn="climb_stairs", params=[("n", "int")], ret="int",
      statement="You can climb 1 or 2 steps at a time. In how many distinct ways can you reach the top of a staircase with n steps?",
      constraints=["1 <= n <= 45"],
      solution='''
def climb_stairs(n):
    dp = [0] * (n + 1)
    dp[0] = 1
    dp[1] = 1
    for i in range(2, n + 1):
        dp[i] = dp[i - 1] + dp[i - 2]
    return dp[n]
''', brute='''
from functools import lru_cache
def climb_stairs(n):
    @lru_cache(None)
    def ways(k):
        return 1 if k <= 1 else ways(k - 1) + ways(k - 2)
    return ways(n)
''', hint="The last move is either 1 step or 2 steps.", approach="dp[i] = dp[i−1] + dp[i−2] with dp[0] = dp[1] = 1 (it's the Fibonacci sequence). Two variables suffice for O(1) space.", time="O(n)", space="O(n), or O(1) with two variables",
      cases=[(2,), (3,), (1,), (5,), (45,)], gen=lambda r, big: (r.randint(1, 45),)),

    P(title="House Robber", topic="Dynamic Programming", sub="Take / skip", diff="Medium", companies=PROD,
      fn="rob", params=[("nums", "List[int]")], ret="int",
      statement="Houses in a row hold `nums[i]` money. You can't rob two adjacent houses. Return the maximum amount you can rob.",
      constraints=["1 <= len(nums) <= 100", "0 <= nums[i] <= 400"],
      solution='''
def rob(nums):
    dp = [0] * (len(nums) + 1)
    dp[1] = nums[0]
    for i in range(2, len(nums) + 1):
        dp[i] = max(dp[i - 1], dp[i - 2] + nums[i - 1])
    return dp[len(nums)]
''', brute='''
def rob(nums):
    best = 0
    n = len(nums)
    for mask in range(1 << n):
        if mask & (mask >> 1) == 0:
            best = max(best, sum(nums[i] for i in range(n) if mask >> i & 1))
    return best
''', hint="For each house: skip it (keep the previous best) or rob it (best from two houses back + this one).",
      approach="dp[i] = best using the first i houses = max(dp[i−1], dp[i−2] + nums[i−1]).", time="O(n)", space="O(n), or O(1)",
      cases=[([1, 2, 3, 1],), ([2, 7, 9, 3, 1],), ([5],), ([2, 1, 1, 2],), ([0, 0, 0],)],
      gen=lambda r, big: (ints(r, r.randint(1, 16), 0, 40),)),

    P(title="Coin Change (Fewest Coins)", topic="Dynamic Programming", sub="Unbounded knapsack", diff="Medium", companies=PROD + SVC,
      fn="coin_change", params=[("coins", "List[int]"), ("amount", "int")], ret="int",
      statement="Return the fewest coins needed to make `amount` using unlimited coins of the given denominations, or -1 if it can't be made.",
      constraints=["1 <= len(coins) <= 12", "1 <= coins[i] <= 2^31 − 1", "0 <= amount <= 10^4"],
      solution='''
def coin_change(coins, amount):
    INF = amount + 1
    dp = [0] + [INF] * amount
    for a in range(1, amount + 1):
        for c in coins:
            if c <= a and dp[a - c] + 1 < dp[a]:
                dp[a] = dp[a - c] + 1
    return dp[amount] if dp[amount] != INF else -1
''', brute='''
from collections import deque
def coin_change(coins, amount):
    seen, q = {0}, deque([(0, 0)])
    while q:
        s, k = q.popleft()
        if s == amount:
            return k
        for c in coins:
            if s + c <= amount and s + c not in seen:
                seen.add(s + c); q.append((s + c, k + 1))
    return -1
''', hint="Greedy (largest coin first) fails for coins like [1, 3, 4] and amount 6.",
      approach="dp[a] = fewest coins for amount a = 1 + min over coins c ≤ a of dp[a − c]. Fill a from 0 to amount.", time="O(amount × coins)", space="O(amount)",
      cases=[([1, 2, 5], 11), ([2], 3), ([1], 0), ([1, 3, 4], 6), ([186, 419, 83, 408], 6249)],
      gen=lambda r, big: (r.sample(range(1, 30), r.randint(1, 4)), r.randint(0, 2000 if big else 60))),

    P(title="Longest Common Subsequence", topic="Dynamic Programming", sub="2-D table", diff="Hard", companies=PROD + SVC,
      fn="longest_common_subsequence", params=[("a", "str"), ("b", "str")], ret="int",
      statement="Return the length of the longest subsequence common to both strings (characters in order, not necessarily contiguous).",
      constraints=["1 <= len(a), len(b) <= 1000"],
      solution='''
def longest_common_subsequence(a, b):
    m, n = len(a), len(b)
    dp = [[0] * (n + 1) for _ in range(m + 1)]
    for i in range(1, m + 1):
        for j in range(1, n + 1):
            if a[i - 1] == b[j - 1]:
                dp[i][j] = dp[i - 1][j - 1] + 1
            else:
                dp[i][j] = max(dp[i - 1][j], dp[i][j - 1])
    return dp[m][n]
''', brute='''
from functools import lru_cache
def longest_common_subsequence(a, b):
    @lru_cache(None)
    def go(i, j):
        if i == len(a) or j == len(b):
            return 0
        if a[i] == b[j]:
            return 1 + go(i + 1, j + 1)
        return max(go(i + 1, j), go(i, j + 1))
    return go(0, 0)
''', hint="Compare the last characters: equal → extend the diagonal; different → drop one character from either string.",
      approach="dp[i][j] = LCS of a[:i] and b[:j]. If a[i−1] == b[j−1] it's dp[i−1][j−1] + 1, else max(dp[i−1][j], dp[i][j−1]).", time="O(m·n)", space="O(m·n), O(min(m, n)) with rolling rows",
      cases=[("abcde", "ace"), ("abc", "abc"), ("abc", "def"), ("a", "a"), ("bl", "yby")],
      gen=lambda r, big: (word(r, 60 if big else r.randint(1, 9), "abc"), word(r, 60 if big else r.randint(1, 9), "abc"))),

    P(title="0/1 Knapsack", topic="Dynamic Programming", sub="Capacity table", diff="Hard", companies=PROD + SVC,
      fn="knapsack", params=[("weights", "List[int]"), ("values", "List[int]"), ("capacity", "int")], ret="int",
      statement="Each item i has `weights[i]` and `values[i]` and can be taken at most once. Return the maximum total value with total weight ≤ `capacity`.",
      constraints=["1 <= n <= 100", "1 <= capacity <= 1000"],
      solution='''
def knapsack(weights, values, capacity):
    n = len(weights)
    dp = [[0] * (capacity + 1) for _ in range(n + 1)]
    for i in range(1, n + 1):
        w, v = weights[i - 1], values[i - 1]
        for c in range(capacity + 1):
            dp[i][c] = dp[i - 1][c]
            if w <= c and dp[i - 1][c - w] + v > dp[i][c]:
                dp[i][c] = dp[i - 1][c - w] + v
    return dp[n][capacity]
''', brute='''
def knapsack(weights, values, capacity):
    best, n = 0, len(weights)
    for mask in range(1 << n):
        w = sum(weights[i] for i in range(n) if mask >> i & 1)
        if w <= capacity:
            best = max(best, sum(values[i] for i in range(n) if mask >> i & 1))
    return best
''', hint="For each item and each capacity: skip the item, or take it if it fits.",
      approach="dp[i][c] = best value using the first i items with capacity c = max(dp[i−1][c], dp[i−1][c − w] + v).", time="O(n · capacity)", space="O(n · capacity), O(capacity) with a reversed 1-D loop",
      cases=[([1, 3, 4, 5], [1, 4, 5, 7], 7), ([10], [5], 5), ([1, 1, 1], [2, 3, 4], 2), ([2, 3], [3, 4], 0), ([5, 4, 6, 3], [10, 40, 30, 50], 10)],
      gen=lambda r, big: (lambda n: (ints(r, n, 1, 10), ints(r, n, 1, 30), r.randint(0, 30)))(r.randint(1, 14))),

    P(title="Longest Increasing Subsequence", topic="Dynamic Programming", sub="Patience sorting", diff="Hard", companies=PROD,
      fn="length_of_lis", params=[("nums", "List[int]")], ret="int",
      statement="Return the length of the longest strictly increasing subsequence. Aim for O(n log n).",
      constraints=["1 <= len(nums) <= 2500"],
      solution='''
from bisect import bisect_left

def length_of_lis(nums):
    tails = []   # tails[k] = smallest tail of an increasing subsequence of length k + 1
    for x in nums:
        i = bisect_left(tails, x)
        if i == len(tails):
            tails.append(x)
        else:
            tails[i] = x
    return len(tails)
''', brute='''
def length_of_lis(nums):
    dp = [1] * len(nums)
    for i in range(len(nums)):
        for j in range(i):
            if nums[j] < nums[i]:
                dp[i] = max(dp[i], dp[j] + 1)
    return max(dp)
''', hint="Keep, for every length, the smallest possible tail; a binary search finds where each number goes.",
      approach="Maintain `tails`, which is always sorted. Each x either extends the longest subsequence or replaces the first tail ≥ x (a better, smaller tail for that length). The answer is len(tails).", time="O(n log n)", space="O(n)",
      cases=[([10, 9, 2, 5, 3, 7, 101, 18],), ([0, 1, 0, 3, 2, 3],), ([7, 7, 7, 7],), ([5],), ([-2, -1],)],
      gen=lambda r, big: (ints(r, 500 if big else r.randint(1, 14), -20, 20),)),

    P(title="Edit Distance", topic="Dynamic Programming", sub="String alignment", diff="Advanced", companies=PROD,
      fn="min_distance", params=[("a", "str"), ("b", "str")], ret="int",
      statement="Return the minimum number of single-character inserts, deletes or replacements to turn `a` into `b`.",
      constraints=["0 <= len(a), len(b) <= 500"],
      solution='''
def min_distance(a, b):
    m, n = len(a), len(b)
    dp = [[0] * (n + 1) for _ in range(m + 1)]
    for i in range(m + 1):
        dp[i][0] = i
    for j in range(n + 1):
        dp[0][j] = j
    for i in range(1, m + 1):
        for j in range(1, n + 1):
            if a[i - 1] == b[j - 1]:
                dp[i][j] = dp[i - 1][j - 1]
            else:
                dp[i][j] = 1 + min(dp[i - 1][j],      # delete
                                   dp[i][j - 1],      # insert
                                   dp[i - 1][j - 1])  # replace
    return dp[m][n]
''', brute='''
from functools import lru_cache
def min_distance(a, b):
    @lru_cache(None)
    def go(i, j):
        if i == len(a):
            return len(b) - j
        if j == len(b):
            return len(a) - i
        if a[i] == b[j]:
            return go(i + 1, j + 1)
        return 1 + min(go(i + 1, j), go(i, j + 1), go(i + 1, j + 1))
    return go(0, 0)
''', hint="dp[i][j] = cost to turn a[:i] into b[:j]; think about what happens to the last characters.",
      approach="Base cases: turning a prefix into an empty string costs its length. If the last characters match, carry the diagonal; otherwise 1 + min(delete, insert, replace).", time="O(m·n)", space="O(m·n)",
      cases=[("horse", "ros"), ("intention", "execution"), ("", "abc"), ("abc", ""), ("same", "same")],
      gen=lambda r, big: (word(r, 50 if big else r.randint(0, 8), "abc"), word(r, 50 if big else r.randint(0, 8), "abc"))),

    P(title="Burst Balloons", topic="Dynamic Programming", sub="Interval DP", diff="Advanced", companies=PROD,
      fn="max_coins", params=[("nums", "List[int]")], ret="int",
      statement="Bursting balloon i earns nums[left] × nums[i] × nums[right], where left and right are its current neighbours (out-of-range neighbours count as 1). Burst all balloons; return the maximum coins.",
      constraints=["1 <= len(nums) <= 300", "0 <= nums[i] <= 100"],
      solution='''
def max_coins(nums):
    vals = [1] + nums + [1]
    n = len(vals)
    dp = [[0] * n for _ in range(n)]   # dp[l][r]: best for balloons strictly between l and r
    for length in range(2, n):
        for l in range(0, n - length):
            r = l + length
            for k in range(l + 1, r):          # k is the LAST balloon burst between l and r
                dp[l][r] = max(dp[l][r], dp[l][k] + vals[l] * vals[k] * vals[r] + dp[k][r])
    return dp[0][n - 1]
''', brute='''
from functools import lru_cache
def max_coins(nums):
    @lru_cache(None)
    def go(t):
        if not t:
            return 0
        best = 0
        for i in range(len(t)):
            left = t[i - 1] if i > 0 else 1
            right = t[i + 1] if i + 1 < len(t) else 1
            best = max(best, left * t[i] * right + go(t[:i] + t[i + 1:]))
        return best
    return go(tuple(nums))
''', hint="Instead of the first balloon to burst, think about the LAST one in a range — its neighbours are then fixed.",
      approach="Pad with 1s. dp[l][r] = max over k in (l, r) of dp[l][k] + vals[l]·vals[k]·vals[r] + dp[k][r], where k is the last balloon burst between l and r. Fill by increasing interval length.", time="O(n³)", space="O(n²)",
      cases=[([3, 1, 5, 8],), ([1, 5],), ([7],), ([0, 2],), ([2, 2, 2],)],
      gen=lambda r, big: (ints(r, r.randint(1, 7), 0, 9),)),

    # ================================================================== Greedy
    P(title="Best Time to Buy and Sell Stock", topic="Greedy", sub="Running minimum", diff="Easy", companies=PROD + SVC,
      fn="max_profit", params=[("prices", "List[int]")], ret="int",
      statement="`prices[i]` is a stock's price on day i. Choose one day to buy and a later day to sell. Return the maximum profit, or 0 if no profit is possible.",
      constraints=["1 <= len(prices) <= 10^5"],
      solution='''
def max_profit(prices):
    lowest = prices[0]
    best = 0
    for p in prices[1:]:
        best = max(best, p - lowest)
        lowest = min(lowest, p)
    return best
''', brute="def max_profit(prices):\n    return max([0] + [prices[j] - prices[i] for i in range(len(prices)) for j in range(i + 1, len(prices))])",
      hint="For each day, the best sale is today's price minus the lowest price seen before today.",
      approach="One pass, tracking the minimum price so far and the best difference.", time="O(n)", space="O(1)",
      cases=[([7, 1, 5, 3, 6, 4],), ([7, 6, 4, 3, 1],), ([5],), ([2, 4, 1],), ([3, 3, 3],)],
      gen=lambda r, big: (ints(r, size(r, big, (1, 12), 600), 1, 50),)),

    P(title="Jump Game", topic="Greedy", sub="Reach tracking", diff="Medium", companies=PROD,
      fn="can_jump", params=[("nums", "List[int]")], ret="bool",
      statement="You start at index 0; `nums[i]` is the maximum jump length from i. Return True if you can reach the last index.",
      constraints=["1 <= len(nums) <= 10^4", "0 <= nums[i] <= 10^5"],
      solution='''
def can_jump(nums):
    reach = 0
    for i, step in enumerate(nums):
        if i > reach:
            return False
        reach = max(reach, i + step)
    return True
''', brute='''
def can_jump(nums):
    ok = [False] * len(nums)
    ok[-1] = True
    for i in range(len(nums) - 2, -1, -1):
        ok[i] = any(ok[j] for j in range(i + 1, min(len(nums), i + nums[i] + 1)))
    return ok[0]
''', hint="Track the furthest index you can reach so far.",
      approach="Walk left to right; if the current index is beyond the furthest reach you're stuck, otherwise extend the reach with i + nums[i].", time="O(n)", space="O(1)",
      cases=[([2, 3, 1, 1, 4],), ([3, 2, 1, 0, 4],), ([0],), ([1, 0],), ([0, 1],)],
      gen=lambda r, big: (ints(r, size(r, big, (1, 12), 600), 0, 3),)),

    # ================================================================== Bit manipulation
    P(title="Count Set Bits", topic="Bit manipulation", sub="Brian Kernighan", diff="Basic", companies=SVC,
      fn="count_set_bits", params=[("n", "int")], ret="int",
      statement="Return the number of 1 bits in the binary representation of the non-negative integer n.",
      constraints=["0 <= n <= 2^31 − 1"],
      solution='''
def count_set_bits(n):
    count = 0
    while n:
        n &= n - 1   # clears the lowest set bit
        count += 1
    return count
''', brute="def count_set_bits(n):\n    return bin(n).count('1')",
      hint="n & (n − 1) removes the lowest 1 bit.", approach="Repeatedly clear the lowest set bit and count how many times you can do it.", time="O(number of set bits)", space="O(1)",
      cases=[(11,), (0,), (1,), (128,), (2**31 - 1,)], gen=lambda r, big: (r.randint(0, 2**31 - 1),)),

    P(title="Power of Two", topic="Bit manipulation", sub="Single set bit", diff="Basic", companies=SVC,
      fn="is_power_of_two", params=[("n", "int")], ret="bool",
      statement="Return True if n is a power of two (1, 2, 4, 8, …).",
      constraints=["-2^31 <= n <= 2^31 − 1"],
      solution='''
def is_power_of_two(n):
    return n > 0 and n & (n - 1) == 0
''', brute="def is_power_of_two(n):\n    return n > 0 and bin(n).count('1') == 1",
      hint="A power of two has exactly one 1 bit.", approach="For n > 0, n & (n − 1) clears the only set bit of a power of two, giving 0.", time="O(1)", space="O(1)",
      cases=[(1,), (16,), (3,), (0,), (-8,)], gen=lambda r, big: (r.choice([2 ** r.randint(0, 30), r.randint(-50, 2**31 - 1)]),)),

    P(title="Single Number", topic="Bit manipulation", sub="XOR cancellation", diff="Easy", companies=SVC + PROD,
      fn="single_number", params=[("nums", "List[int]")], ret="int",
      statement="Every element appears twice except one. Return the one that appears once, in O(n) time and O(1) extra space.",
      constraints=["1 <= len(nums) <= 3 * 10^4", "len(nums) is odd"],
      solution='''
def single_number(nums):
    result = 0
    for x in nums:
        result ^= x
    return result
''', brute="from collections import Counter\ndef single_number(nums):\n    return next(k for k, v in Counter(nums).items() if v == 1)",
      hint="x ^ x = 0 and x ^ 0 = x.", approach="XOR all numbers: pairs cancel out, leaving the single one.", time="O(n)", space="O(1)",
      cases=[([2, 2, 1],), ([4, 1, 2, 1, 2],), ([1],), ([-3, 7, 7],), ([0, 5, 5],)],
      gen=lambda r, big: (lambda vals: (r.sample(vals[1:] * 2 + [vals[0]], 2 * len(vals) - 1),))(r.sample(range(-500, 500), r.randint(1, 300 if big else 6)))),

    P(title="Maximum XOR of Two Numbers", topic="Bit manipulation", sub="Bitwise trie / greedy prefixes", diff="Advanced", companies=PROD,
      fn="find_maximum_xor", params=[("nums", "List[int]")], ret="int",
      statement="Return the maximum value of nums[i] XOR nums[j] over all pairs (i may equal j).",
      constraints=["1 <= len(nums) <= 2 * 10^5", "0 <= nums[i] <= 2^31 − 1"],
      solution='''
def find_maximum_xor(nums):
    best = 0
    mask = 0
    for bit in range(30, -1, -1):
        mask |= 1 << bit
        prefixes = {x & mask for x in nums}
        candidate = best | (1 << bit)
        # is there a pair of prefixes whose XOR is `candidate`?
        if any(candidate ^ p in prefixes for p in prefixes):
            best = candidate
    return best
''', brute="def find_maximum_xor(nums):\n    return max(a ^ b for a in nums for b in nums)",
      hint="Build the answer bit by bit from the top: can this bit be 1 given the bits already fixed?",
      approach="Greedy over bits from high to low. With the prefixes of all numbers masked to the bits decided so far, try setting the next bit: it's achievable if two prefixes XOR to the candidate (a ^ b = c ⇔ a ^ c = b).", time="O(31 · n)", space="O(n)",
      cases=[([3, 10, 5, 25, 2, 8],), ([0],), ([14, 70, 53, 83, 49, 91, 36, 80, 92, 51, 66, 70],), ([8, 8],), ([1, 2],)],
      gen=lambda r, big: (ints(r, 300 if big else r.randint(1, 10), 0, 2**31 - 1),)),

    # ================================================================== Math
    P(title="Greatest Common Divisor", topic="Math", sub="Euclid's algorithm", diff="Basic", companies=SVC,
      fn="gcd", params=[("a", "int"), ("b", "int")], ret="int",
      statement="Return the greatest common divisor of two non-negative integers (gcd(0, 0) = 0) without using math.gcd.",
      constraints=["0 <= a, b <= 10^12"],
      solution='''
def gcd(a, b):
    while b:
        a, b = b, a % b
    return a
''', brute="import math\ndef gcd(a, b):\n    return math.gcd(a, b)",
      hint="gcd(a, b) = gcd(b, a mod b).", approach="Euclid's algorithm: replace (a, b) with (b, a % b) until b is 0.", time="O(log min(a, b))", space="O(1)",
      cases=[(48, 18), (0, 0), (0, 7), (17, 5), (10**12, 10**6)], gen=lambda r, big: (r.randint(0, 10**12), r.randint(0, 10**12))),

    P(title="Prime Check", topic="Math", sub="Trial division", diff="Basic", companies=SVC,
      fn="is_prime", params=[("n", "int")], ret="bool",
      statement="Return True if n is a prime number.",
      constraints=["-10^6 <= n <= 10^12"],
      solution='''
def is_prime(n):
    if n < 2:
        return False
    if n % 2 == 0:
        return n == 2
    d = 3
    while d * d <= n:
        if n % d == 0:
            return False
        d += 2
    return True
''', brute="def is_prime(n):\n    return n >= 2 and all(n % d for d in range(2, int(n ** 0.5) + 1))",
      hint="You only need to test divisors up to √n.", approach="Handle n < 2 and even numbers, then try odd divisors while d² ≤ n.", time="O(√n)", space="O(1)",
      cases=[(7,), (1,), (2,), (0,), (-7,), (999999999989,)], gen=lambda r, big: (r.randint(-10, 10**6),)),

    # ================================================================== Intervals
    P(title="Merge Intervals", topic="Intervals", sub="Sort and sweep", diff="Medium", companies=PROD + SVC,
      fn="merge_intervals", params=[("intervals", "List[List[int]]")], ret="List[List[int]]",
      statement="Merge all overlapping intervals `[start, end]` (touching intervals like [1,4] and [4,5] overlap) and return the result sorted by start.",
      constraints=["1 <= len(intervals) <= 10^4"],
      solution='''
def merge_intervals(intervals):
    intervals = sorted(intervals)
    merged = [intervals[0][:]]
    for start, end in intervals[1:]:
        if start <= merged[-1][1]:
            merged[-1][1] = max(merged[-1][1], end)
        else:
            merged.append([start, end])
    return merged
''', brute='''
def merge_intervals(intervals):
    pts = sorted(intervals)
    changed = True
    while changed:
        changed = False
        for i in range(len(pts)):
            for j in range(i + 1, len(pts)):
                a, b = pts[i], pts[j]
                if a[0] <= b[1] and b[0] <= a[1]:
                    pts[i] = [min(a[0], b[0]), max(a[1], b[1])]
                    del pts[j]
                    changed = True
                    break
            if changed:
                break
    return sorted(pts)
''', hint="After sorting by start, an interval overlaps the previous merged one iff it starts before that one ends.",
      approach="Sort by start; extend the last merged interval when the next one starts within it, otherwise start a new merged interval.", time="O(n log n)", space="O(n)",
      cases=[([[1, 3], [2, 6], [8, 10], [15, 18]],), ([[1, 4], [4, 5]],), ([[5, 5]],), ([[1, 10], [2, 3], [4, 5]],), ([[6, 8], [1, 2], [3, 5]],)],
      gen=lambda r, big: (_intervals(r, r.randint(1, 200 if big else 8)),)),

    P(title="Minimum Meeting Rooms", topic="Intervals", sub="Sweep line", diff="Hard", companies=PROD,
      fn="min_meeting_rooms", params=[("intervals", "List[List[int]]")], ret="int",
      statement="Meetings run over half-open time ranges `[start, end)`. Return the minimum number of rooms needed so no two overlapping meetings share a room.",
      constraints=["0 <= len(intervals) <= 10^4", "start <= end"],
      solution='''
import heapq

def min_meeting_rooms(intervals):
    ends = []   # min-heap of end times of meetings in progress
    for start, end in sorted(intervals):
        if ends and ends[0] <= start:
            heapq.heapreplace(ends, end)   # reuse the room that frees up first
        else:
            heapq.heappush(ends, end)
    return len(ends)
''', brute='''
def min_meeting_rooms(intervals):
    best = 0
    for s, e in intervals:
        if s < e:
            best = max(best, sum(1 for a, b in intervals if a <= s < b))
    return best
''', hint="Sort by start time and keep the end times of ongoing meetings in a min-heap.",
      approach="For each meeting in start order: if the earliest-ending room is free by now, reuse it; otherwise open a new room. The heap size at the end is the answer.", time="O(n log n)", space="O(n)",
      cases=[([[0, 30], [5, 10], [15, 20]],), ([[7, 10], [2, 4]],), ([],), ([[1, 5], [5, 10]],), ([[1, 2], [1, 2], [1, 2]],)],
      gen=lambda r, big: ([iv for iv in _intervals(r, r.randint(0, 200 if big else 8)) if iv[0] < iv[1]],)),

    # ================================================================== Segment tree / Fenwick
    P(title="Range Sum Queries with Updates", topic="Segment tree / Fenwick", sub="Fenwick tree", diff="Advanced", companies=PROD + ["Goldman Sachs"],
      fn="range_sum_queries", params=[("nums", "List[int]"), ("queries", "List[List]")], ret="List[int]",
      statement="Process `queries` on `nums`: `[\"update\", i, v]` sets nums[i] = v; `[\"sum\", l, r]` returns nums[l] + … + nums[r]. Return the answers to the sum queries in order. Each operation should be O(log n).",
      constraints=["1 <= len(nums) <= 3 * 10^4", "1 <= len(queries) <= 3 * 10^4"],
      solution='''
def range_sum_queries(nums, queries):
    n = len(nums)
    tree = [0] * (n + 1)          # Fenwick tree, 1-indexed
    vals = [0] * n

    def add(i, delta):
        i += 1
        while i <= n:
            tree[i] += delta
            i += i & -i

    def prefix(i):                # sum of vals[0..i]
        i += 1
        total = 0
        while i > 0:
            total += tree[i]
            i -= i & -i
        return total

    for i, x in enumerate(nums):
        vals[i] = x
        add(i, x)
    out = []
    for q in queries:
        if q[0] == "update":
            _, i, v = q
            add(i, v - vals[i])
            vals[i] = v
        else:
            _, l, r = q
            out.append(prefix(r) - (prefix(l - 1) if l > 0 else 0))
    return out
''', brute='''
def range_sum_queries(nums, queries):
    a, out = list(nums), []
    for q in queries:
        if q[0] == "update":
            a[q[1]] = q[2]
        else:
            out.append(sum(a[q[1]:q[2] + 1]))
    return out
''', hint="A Fenwick (binary indexed) tree stores partial sums so both updates and prefix sums take O(log n).",
      approach="Store values in a Fenwick tree. An update adds the difference along i += i & −i; a range sum is prefix(r) − prefix(l − 1), each walking i −= i & −i.", time="O((n + q) log n)", space="O(n)",
      cases=[([1, 3, 5], [["sum", 0, 2], ["update", 1, 2], ["sum", 0, 2]]), ([5], [["sum", 0, 0]]), ([-1, -2], [["update", 0, 4], ["sum", 0, 1], ["sum", 1, 1]]), ([0, 0, 0, 0], [["sum", 1, 2], ["update", 3, 9], ["sum", 2, 3]]), ([2, 4, 6, 8], [["sum", 1, 3], ["sum", 0, 0]])],
      gen=lambda r, big: _fenwick_queries(r, 300 if big else r.randint(1, 8), 200 if big else r.randint(1, 8))),

    P(title="Count of Smaller Numbers After Self", topic="Segment tree / Fenwick", sub="Fenwick over ranks", diff="Advanced", companies=PROD,
      fn="count_smaller", params=[("nums", "List[int]")], ret="List[int]",
      statement="Return `counts` where counts[i] is the number of elements to the right of nums[i] that are strictly smaller than it.",
      constraints=["1 <= len(nums) <= 10^5", "-10^4 <= nums[i] <= 10^4"],
      solution='''
def count_smaller(nums):
    ranks = {v: i + 1 for i, v in enumerate(sorted(set(nums)))}   # coordinate compression
    size = len(ranks)
    tree = [0] * (size + 1)

    def add(i):
        while i <= size:
            tree[i] += 1
            i += i & -i

    def prefix(i):
        total = 0
        while i > 0:
            total += tree[i]
            i -= i & -i
        return total

    out = []
    for x in reversed(nums):
        out.append(prefix(ranks[x] - 1))   # how many already-seen values are smaller
        add(ranks[x])
    return out[::-1]
''', brute="def count_smaller(nums):\n    return [sum(1 for y in nums[i + 1:] if y < x) for i, x in enumerate(nums)]",
      hint="Scan from the right and ask: how many values seen so far are smaller than this one?",
      approach="Compress values to ranks 1..k. Walk from the right; a Fenwick tree over ranks counts how many seen values have a smaller rank, then the current rank is added.", time="O(n log n)", space="O(n)",
      cases=[([5, 2, 6, 1],), ([-1],), ([-1, -1],), ([1, 2, 3],), ([3, 2, 1],)],
      gen=lambda r, big: (ints(r, size(r, big, (1, 12), 600), -20, 20),)),
]
