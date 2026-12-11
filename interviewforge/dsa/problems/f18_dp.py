"""Dynamic programming, part 1 (Basic, Easy, Medium): 1-D recurrences, grid paths, knapsack-style counting, strings,
stock state machines. Oracles are mostly exhaustive enumeration on small inputs (all subsets, all colourings, all paths),
or a closed formula, so they share no code path with the DP being checked."""
from _fam import Fam
from f17_graphs import X, PROD

T = "Dynamic Programming"
SVC = ["TCS", "Infosys", "Wipro", "Accenture", "Cognizant"]
ALL = []
A = ALL.append


def rl(r, n, lo, hi):
    return [r.randint(lo, hi) for _ in range(n)]


# ====================================================================== Basic
A(X("Fibonacci Number", "Basic", "1-D recurrences", "fib", "n: int", "int",
    "Return the n-th Fibonacci number, where F(0) = 0, F(1) = 1 and F(n) = F(n − 1) + F(n − 2).",
    '''
def fib(n):
    a, b = 0, 1
    for _ in range(n):
        a, b = b, a + b
    return a
''', '''
from functools import lru_cache

def fib(n):
    @lru_cache(maxsize=None)
    def f(k):
        return k if k < 2 else f(k - 1) + f(k - 2)
    return f(n)
''', "Plain recursion recomputes the same values exponentially often; keep only the last two values.",
    "1) The recurrence only needs the previous two numbers. 2) Iterate n times, shifting (a, b) → (b, a + b). 3) This is O(n) time and O(1) space, compared with O(φ^n) for naive recursion. Memoised recursion is the top-down version of the same DP.",
    "O(n)", "O(1)",
    [(0,), (1,), (2,), (10,), (50,)],
    lambda r, big: (70 if big else r.randint(0, 40),), ["0 ≤ n ≤ 70"], SVC + ["Amazon"]))

A(X("N-th Tribonacci Number", "Basic", "1-D recurrences", "tribonacci", "n: int", "int",
    "T(0) = 0, T(1) = 1, T(2) = 1 and T(n) = T(n − 1) + T(n − 2) + T(n − 3). Return T(n).",
    '''
def tribonacci(n):
    a, b, c = 0, 1, 1
    for _ in range(n):
        a, b, c = b, c, a + b + c
    return a
''', '''
from functools import lru_cache

def tribonacci(n):
    @lru_cache(maxsize=None)
    def t(k):
        return [0, 1, 1][k] if k < 3 else t(k - 1) + t(k - 2) + t(k - 3)
    return t(n)
''', "Same idea as Fibonacci, keeping the last three values.",
    "1) Keep a sliding window (a, b, c) = (T(i), T(i+1), T(i+2)). 2) Shift it n times. 3) a is T(n).",
    "O(n)", "O(1)",
    [(0,), (4,), (25,), (2,)],
    lambda r, big: (37 if big else r.randint(0, 30),), ["0 ≤ n ≤ 37"], SVC))

A(X("Climbing Stairs With 1, 2 or 3 Steps", "Basic", "1-D recurrences", "count_ways_3", "n: int", "int",
    "You can climb 1, 2 or 3 steps at a time. Return the number of distinct ways to climb a staircase of `n` steps (the order of steps matters; n = 0 has one way: do nothing).",
    '''
def count_ways_3(n):
    ways = [1] + [0] * n
    for i in range(1, n + 1):
        ways[i] = sum(ways[i - s] for s in (1, 2, 3) if i - s >= 0)
    return ways[n]
''', '''
from functools import lru_cache

def count_ways_3(n):
    @lru_cache(maxsize=None)
    def go(left):
        if left == 0:
            return 1
        return sum(go(left - s) for s in (1, 2, 3) if s <= left)
    return go(n)
''', "The last step was 1, 2 or 3 stairs, so ways(n) = ways(n−1) + ways(n−2) + ways(n−3).",
    "1) ways[0] = 1 (the empty climb). 2) For each i, add the ways to reach i − 1, i − 2 and i − 3. 3) Return ways[n].",
    "O(n)", "O(n)",
    [(0,), (3,), (4,), (10,)],
    lambda r, big: (35 if big else r.randint(0, 25),), ["0 ≤ n ≤ 35"], SVC + ["Amazon"]))

A(X("Min Cost Climbing Stairs", "Basic", "1-D recurrences", "min_cost_climbing_stairs", "cost: List[int]", "int",
    "cost[i] is the price of stepping on stair i. You can start on stair 0 or stair 1 and climb 1 or 2 stairs at a time. Return the minimum cost to reach the top (just past the last stair).",
    '''
def min_cost_climbing_stairs(cost):
    a = b = 0                        # cheapest cost to stand on stair i-2 and i-1 (before paying)
    for c in cost:
        a, b = b, min(a, b) + c
    return min(a, b)
''', '''
def min_cost_climbing_stairs(cost):
    n = len(cost)
    def go(i):                        # exhaustive: pay for stair i, then try both moves
        if i >= n:
            return 0
        return cost[i] + min(go(i + 1), go(i + 2))
    return min(go(0), go(1))
''', "To stand on stair i you must pay cost[i] and come from i − 1 or i − 2.",
    "1) Let best[i] = cost[i] + min(best[i−1], best[i−2]). 2) The top can be reached from either of the last two stairs, so the answer is min(best[n−1], best[n−2]). 3) Two rolling variables are enough.",
    "O(n)", "O(1)",
    [([10, 15, 20],), ([1, 100, 1, 1, 1, 100, 1, 1, 100, 1],), ([0, 0],), ([5, 3],)],
    lambda r, big: (rl(r, 18 if big else r.randint(2, 12), 0, 20),), ["2 ≤ n ≤ 1000", "0 ≤ cost[i] ≤ 999"], SVC + ["Amazon"]))

A(X("Unique Grid Paths", "Basic", "Grid DP", "unique_paths", "m: int; n: int", "int",
    "A robot starts at the top-left of an m × n grid and moves only right or down. Return the number of distinct paths to the bottom-right cell.",
    '''
def unique_paths(m, n):
    row = [1] * n
    for _ in range(1, m):
        for j in range(1, n):
            row[j] += row[j - 1]       # paths from above + paths from the left
    return row[-1]
''', '''
from math import comb

def unique_paths(m, n):
    return comb(m + n - 2, m - 1)      # choose which of the moves go down
''', "Paths into a cell = paths into the cell above + paths into the cell on the left.",
    "1) The first row and column have exactly one path each. 2) Every other cell sums the cell above and the cell to the left. 3) A single row array is enough, updated left to right. (The closed form is C(m + n − 2, m − 1).)",
    "O(m·n)", "O(n)",
    [(3, 7), (3, 2), (1, 1), (1, 5)],
    lambda r, big: ((15, 15) if big else (r.randint(1, 10), r.randint(1, 10))), ["1 ≤ m, n ≤ 15"], SVC + ["Amazon", "Google"]))

A(X("Binary Strings Without Consecutive Ones", "Basic", "1-D recurrences", "count_binary_strings", "n: int", "int",
    "Return how many binary strings of length `n` contain no two adjacent 1s (the empty string counts when n = 0).",
    '''
def count_binary_strings(n):
    end0, end1 = 1, 0                # strings of the current length ending in 0 / in 1 (start: the empty string)
    for _ in range(n):
        end0, end1 = end0 + end1, end0
    return end0 + end1
''', '''
def count_binary_strings(n):
    return sum(1 for x in range(1 << n) if x & (x >> 1) == 0)
''', "Track how many valid strings end in 0 and how many end in 1.",
    "1) A string ending in 0 can be extended by 0 or 1; one ending in 1 only by 0. 2) So new_end0 = end0 + end1 and new_end1 = end0. 3) The totals follow the Fibonacci sequence.",
    "O(n)", "O(1)",
    [(0,), (1,), (2,), (3,), (10,)],
    lambda r, big: (16 if big else r.randint(0, 14),), ["0 ≤ n ≤ 40"], SVC))

A(X("Domino Tiling of a 2 × n Board", "Basic", "1-D recurrences", "domino_tilings", "n: int", "int",
    "Return the number of ways to tile a 2 × n board with 2 × 1 dominoes (each placed vertically or horizontally).",
    '''
def domino_tilings(n):
    a, b = 1, 1                      # tilings of widths 0 and 1
    for _ in range(n - 1):
        a, b = b, a + b
    return b if n >= 1 else 1
''', '''
from functools import lru_cache

def domino_tilings(n):
    @lru_cache(maxsize=None)
    def t(w):
        if w < 0:
            return 0
        if w == 0:
            return 1
        return t(w - 1) + t(w - 2)   # one vertical domino, or two stacked horizontal ones
    return t(n)
''', "Look at the right edge: it's either one vertical domino or two horizontal ones stacked.",
    "1) A vertical domino leaves a 2 × (n − 1) board; two horizontal dominoes leave 2 × (n − 2). 2) So T(n) = T(n − 1) + T(n − 2) with T(0) = T(1) = 1. 3) Iterate with two variables.",
    "O(n)", "O(1)",
    [(0,), (1,), (3,), (5,)],
    lambda r, big: (60 if big else r.randint(0, 30),), ["0 ≤ n ≤ 60"], SVC + ["Samsung"]))

A(X("Minimum Steps to Reduce a Number to 1", "Basic", "1-D recurrences", "min_steps_to_one", "n: int", "int",
    "From a positive integer you may subtract 1, divide by 2 if it's even, or divide by 3 if it's divisible by 3. Return the minimum number of operations to reach 1.",
    '''
def min_steps_to_one(n):
    dp = [0] * (n + 1)
    for i in range(2, n + 1):
        dp[i] = dp[i - 1] + 1
        if i % 2 == 0:
            dp[i] = min(dp[i], dp[i // 2] + 1)
        if i % 3 == 0:
            dp[i] = min(dp[i], dp[i // 3] + 1)
    return dp[n]
''', '''
from collections import deque

def min_steps_to_one(n):
    dist = {n: 0}
    q = deque([n])
    while q:
        x = q.popleft()
        if x == 1:
            return dist[x]
        for y in [x - 1] + ([x // 2] if x % 2 == 0 else []) + ([x // 3] if x % 3 == 0 else []):
            if y >= 1 and y not in dist:
                dist[y] = dist[x] + 1
                q.append(y)
''', "Greedy (always divide when you can) fails, e.g. for 10. Build the answer for every value up to n.",
    "1) dp[1] = 0. 2) dp[i] = 1 + min of dp[i − 1], dp[i / 2] (if even), dp[i / 3] (if divisible). 3) Greedy dividing fails: 10 → 5 → 4 → 2 → 1 takes 4 steps, but 10 → 9 → 3 → 1 takes 3.",
    "O(n)", "O(n)",
    [(1,), (10,), (7,), (6,)],
    lambda r, big: (5000 if big else r.randint(1, 200),), ["1 ≤ n ≤ 10^5"], SVC + ["Amazon"]))

A(X("N-th Catalan Number", "Basic", "1-D recurrences", "catalan", "n: int", "int",
    "Return the n-th Catalan number: C(0) = 1 and C(n) = Σ C(i) · C(n − 1 − i) for i = 0 … n − 1. (It counts, for example, balanced parenthesis strings with n pairs.)",
    '''
def catalan(n):
    c = [1] + [0] * n
    for k in range(1, n + 1):
        c[k] = sum(c[i] * c[k - 1 - i] for i in range(k))
    return c[n]
''', '''
from math import comb

def catalan(n):
    return comb(2 * n, n) // (n + 1)
''', "Build the values from 0 up using the convolution recurrence.",
    "1) c[0] = 1. 2) For k = 1 … n, c[k] = Σ c[i]·c[k−1−i] (split around the first pair / root). 3) O(n²) time; the closed form C(2n, n)/(n + 1) is a good check.",
    "O(n²)", "O(n)",
    [(0,), (3,), (5,), (10,)],
    lambda r, big: (30 if big else r.randint(0, 20),), ["0 ≤ n ≤ 30"], SVC + ["Microsoft"]))

A(X("Binomial Coefficient", "Basic", "Counting DP", "binomial", "n: int; k: int", "int",
    "Return C(n, k), the number of ways to choose k items from n, using Pascal's rule C(n, k) = C(n − 1, k − 1) + C(n − 1, k). Return 0 if k > n.",
    '''
def binomial(n, k):
    if k > n:
        return 0
    row = [1] + [0] * k
    for i in range(1, n + 1):
        for j in range(min(i, k), 0, -1):    # right to left so row[j-1] is still the previous row's value
            row[j] += row[j - 1]
    return row[k]
''', '''
from math import comb

def binomial(n, k):
    return comb(n, k)
''', "One row of Pascal's triangle, updated right to left, is all you need.",
    "1) Start with row = [1, 0, …]. 2) For each new row, update entries from right to left with row[j] += row[j − 1]. 3) Going right to left keeps the previous row's values available.",
    "O(n·k)", "O(k)",
    [(5, 2), (10, 0), (3, 4), (20, 10)],
    lambda r, big: (lambda n: (n, r.randint(0, n + 2)))(50 if big else r.randint(0, 25)), ["0 ≤ k, n ≤ 50"], SVC))

# ====================================================================== Easy
A(X("Unique Paths With Obstacles", "Easy", "Grid DP", "unique_paths_with_obstacles", "grid: List[List[int]]", "int",
    "A robot moves only right or down from the top-left to the bottom-right of `grid`; cells with 1 are obstacles. Return the number of distinct paths.",
    '''
def unique_paths_with_obstacles(grid):
    C = len(grid[0])
    row = [0] * C
    row[0] = 1
    for r in grid:
        for j in range(C):
            if r[j] == 1:
                row[j] = 0
            elif j > 0:
                row[j] += row[j - 1]
    return row[-1]
''', '''
def unique_paths_with_obstacles(grid):
    R, C = len(grid), len(grid[0])
    def walk(i, j):
        if i >= R or j >= C or grid[i][j] == 1:
            return 0
        if (i, j) == (R - 1, C - 1):
            return 1
        return walk(i + 1, j) + walk(i, j + 1)
    return walk(0, 0)
''', "Same as unique paths, but an obstacle cell has 0 paths into it.",
    "1) row[j] holds the paths into cell (i, j). 2) An obstacle sets it to 0. 3) Otherwise add the value from the left. 4) If the start is an obstacle, everything stays 0.",
    "O(R·C)", "O(C)",
    [([[0, 0, 0], [0, 1, 0], [0, 0, 0]],), ([[0, 1], [0, 0]],), ([[1]],), ([[0]],)],
    lambda r, big: ([[1 if r.random() < 0.2 else 0 for _ in range(c)] for c in [7 if big else r.randint(1, 5)] for _ in range(7 if big else r.randint(1, 5))],),
    ["1 ≤ rows, cols ≤ 100"], PROD + ["Google"]))

A(X("Minimum Path Sum", "Easy", "Grid DP", "min_path_sum", "grid: List[List[int]]", "int",
    "Return the minimum sum of the numbers on a path from the top-left to the bottom-right of `grid`, moving only right or down.",
    '''
def min_path_sum(grid):
    R, C = len(grid), len(grid[0])
    dp = [float("inf")] * C
    dp[0] = 0
    for i in range(R):
        for j in range(C):
            left = dp[j - 1] if j > 0 else float("inf")
            dp[j] = grid[i][j] + min(dp[j], left)
    return dp[-1]
''', '''
def min_path_sum(grid):
    R, C = len(grid), len(grid[0])
    def walk(i, j):
        if (i, j) == (R - 1, C - 1):
            return grid[i][j]
        opts = []
        if i + 1 < R:
            opts.append(walk(i + 1, j))
        if j + 1 < C:
            opts.append(walk(i, j + 1))
        return grid[i][j] + min(opts)
    return walk(0, 0)
''', "The best way into a cell comes from the better of its top and left neighbours.",
    "1) dp[i][j] = grid[i][j] + min(dp[i−1][j], dp[i][j−1]). 2) Edges have only one neighbour. 3) Keep one row, updated left to right.",
    "O(R·C)", "O(C)",
    [([[1, 3, 1], [1, 5, 1], [4, 2, 1]],), ([[1, 2, 3], [4, 5, 6]],), ([[7]],)],
    lambda r, big: ([rl(r, c, 0, 9) for c in [7 if big else r.randint(1, 5)] for _ in range(7 if big else r.randint(1, 5))],),
    ["1 ≤ rows, cols ≤ 200", "0 ≤ grid[i][j] ≤ 200"], PROD + ["Goldman Sachs"]))

A(X("Triangle Minimum Path Sum", "Easy", "Grid DP", "minimum_total", "triangle: List[List[int]]", "int",
    "Return the minimum path sum from top to bottom of `triangle`. From index j in one row you may move to index j or j + 1 in the next row.",
    '''
def minimum_total(triangle):
    best = triangle[-1][:]
    for row in reversed(triangle[:-1]):          # bottom-up: each cell picks the cheaper child
        best = [v + min(best[j], best[j + 1]) for j, v in enumerate(row)]
    return best[0]
''', '''
def minimum_total(triangle):
    def go(i, j):
        if i == len(triangle) - 1:
            return triangle[i][j]
        return triangle[i][j] + min(go(i + 1, j), go(i + 1, j + 1))
    return go(0, 0)
''', "Work from the bottom row up: each cell adds the smaller of its two children.",
    "1) Start with the bottom row as the best costs. 2) For each row going up, best[j] = value + min(best[j], best[j + 1]). 3) The top cell holds the answer; going bottom-up avoids edge cases at the row ends.",
    "O(n²)", "O(n)",
    [([[2], [3, 4], [6, 5, 7], [4, 1, 8, 3]],), ([[-10]],), ([[1], [2, 3]],)],
    lambda r, big: ([rl(r, i + 1, -9, 9) for i in range(12 if big else r.randint(1, 7))],), ["1 ≤ rows ≤ 200"], PROD))

A(X("Coin Change: Number of Ways", "Easy", "Knapsack (unbounded)", "coin_change_ways", "amount: int; coins: List[int]", "int",
    "Return the number of combinations of coins (unlimited supply of each distinct denomination) that add up to `amount`. Combinations that differ only in order count once.",
    '''
def coin_change_ways(amount, coins):
    ways = [1] + [0] * amount
    for c in coins:                       # coins in the outer loop: each combination counted once
        for a in range(c, amount + 1):
            ways[a] += ways[a - c]
    return ways[amount]
''', '''
def coin_change_ways(amount, coins):
    def go(i, left):                      # use coins[i:] only, so order is fixed
        if left == 0:
            return 1
        if i == len(coins) or left < 0:
            return 0
        return go(i, left - coins[i]) + go(i + 1, left)
    return go(0, amount)
''', "Loop over coins outside and amounts inside so each combination is built in one fixed order.",
    "1) ways[0] = 1. 2) For each coin c, for a from c to amount: ways[a] += ways[a − c]. 3) Putting coins in the outer loop counts {1, 2} and {2, 1} once; swapping the loops would count orderings (that's a different problem).",
    "O(amount · coins)", "O(amount)",
    [(5, [1, 2, 5]), (3, [2]), (10, [10]), (0, [7])],
    lambda r, big: (40 if big else r.randint(0, 30), sorted(r.sample(range(1, 11), r.randint(1, 4)))), ["0 ≤ amount ≤ 5000", "distinct coins"], PROD + ["Microsoft"]))

A(X("Decode Ways", "Easy", "String DP", "num_decodings", "s: str", "int",
    "A message of letters A–Z is encoded as 'A' → \"1\", …, 'Z' → \"26\". Given a digit string `s`, return the number of ways to decode it. Codes can't have leading zeros (\"06\" is invalid).",
    '''
def num_decodings(s):
    prev2, prev1 = 1, 1 if s[0] != '0' else 0     # ways for s[:i-1] and s[:i]
    for i in range(1, len(s)):
        cur = 0
        if s[i] != '0':
            cur += prev1
        if s[i - 1] == '1' or (s[i - 1] == '2' and s[i] <= '6'):
            cur += prev2
        prev2, prev1 = prev1, cur
    return prev1
''', '''
def num_decodings(s):
    def go(i):
        if i == len(s):
            return 1
        if s[i] == '0':
            return 0
        total = go(i + 1)
        if i + 1 < len(s) and 10 <= int(s[i:i + 2]) <= 26:
            total += go(i + 2)
        return total
    return go(0)
''', "At each position the last code used was one digit (1–9) or two digits (10–26).",
    "1) ways(i) = ways(i−1) if s[i] isn't '0', plus ways(i−2) if s[i−1..i] is between 10 and 26. 2) A '0' can only be the second digit of 10 or 20. 3) Two rolling variables suffice.",
    "O(n)", "O(1)",
    [("12",), ("226",), ("06",), ("10",), ("11106",)],
    lambda r, big: ("".join(r.choice("0121226739") for _ in range(16 if big else r.randint(1, 10))),), ["1 ≤ len(s) ≤ 100"], PROD + ["Meta", "Uber"]))

A(X("Jump Game", "Easy", "1-D reachability", "can_jump", "nums: List[int]", "bool",
    "You start at index 0; nums[i] is the maximum jump length from index i. Return True if you can reach the last index.",
    '''
def can_jump(nums):
    reach = 0
    for i, n in enumerate(nums):
        if i > reach:
            return False                 # this index can't be reached
        reach = max(reach, i + n)
    return True
''', '''
def can_jump(nums):
    ok = [False] * len(nums)
    ok[0] = True
    for i in range(len(nums)):
        if ok[i]:
            for j in range(i + 1, min(len(nums), i + nums[i] + 1)):
                ok[j] = True
    return ok[-1]
''', "Track the furthest index reachable so far; if you ever stand beyond it, you're stuck.",
    "1) reach = furthest index reachable. 2) Scan left to right; if i > reach, index i is unreachable. 3) Otherwise extend reach with i + nums[i]. The O(n²) DP 'can I reach j' gives the same answer.",
    "O(n)", "O(1)",
    [([2, 3, 1, 1, 4],), ([3, 2, 1, 0, 4],), ([0],), ([1, 0, 1],)],
    lambda r, big: (rl(r, 40 if big else r.randint(1, 10), 0, 3),), ["1 ≤ n ≤ 10^4"], PROD + ["Microsoft"]))

A(X("Perfect Squares", "Easy", "Knapsack (unbounded)", "num_squares", "n: int", "int",
    "Return the least number of perfect squares (1, 4, 9, …) that sum to `n`.",
    '''
def num_squares(n):
    dp = [0] + [float("inf")] * n
    squares = [k * k for k in range(1, int(n ** 0.5) + 1)]
    for i in range(1, n + 1):
        for s in squares:
            if s > i:
                break
            dp[i] = min(dp[i], dp[i - s] + 1)
    return dp[n]
''', '''
from collections import deque

def num_squares(n):
    dist = {n: 0}
    q = deque([n])
    while q:
        x = q.popleft()
        if x == 0:
            return dist[0]
        k = 1
        while k * k <= x:
            if x - k * k not in dist:
                dist[x - k * k] = dist[x] + 1
                q.append(x - k * k)
            k += 1
''', "dp[i] = 1 + min dp[i − s] over squares s ≤ i.",
    "1) dp[0] = 0. 2) For each i, try every square s ≤ i as the last term. 3) O(n√n). (Lagrange: the answer is never more than 4.)",
    "O(n√n)", "O(n)",
    [(12,), (13,), (1,), (7,)],
    lambda r, big: (1500 if big else r.randint(1, 200),), ["1 ≤ n ≤ 10^4"], PROD + ["Google"]))

A(X("Integer Break", "Easy", "1-D recurrences", "integer_break", "n: int", "int",
    "Break the integer n ≥ 2 into the sum of at least two positive integers and maximise the product of those integers. Return the maximum product.",
    '''
def integer_break(n):
    best = [0, 1] + [0] * (n - 1)
    for i in range(2, n + 1):
        for j in range(1, i):
            # either stop splitting the rest (j * (i - j)) or keep splitting it (j * best[i - j])
            best[i] = max(best[i], j * (i - j), j * best[i - j])
    return best[n]
''', '''
from functools import lru_cache

def integer_break(n):
    @lru_cache(maxsize=None)
    def most(m, must_split):
        out = 0 if must_split else m
        for first in range(1, m):
            out = max(out, first * most(m - first, False))
        return out
    return most(n, True)
''', "For each first piece j, the rest is either left whole or split further — take the better.",
    "1) best[i] = max over j of max(j·(i − j), j·best[i − j]). 2) The first option is needed because best[k] requires at least two parts, but the remainder may stay whole. 3) (Math insight: use as many 3s as possible.)",
    "O(n²)", "O(n)",
    [(2,), (10,), (3,), (8,)],
    lambda r, big: (58 if big else r.randint(2, 40),), ["2 ≤ n ≤ 58"], PROD))

A(X("Paint Fence", "Easy", "Counting DP", "num_ways_fence", "n: int; k: int", "int",
    "Paint `n` fence posts with `k` colours so that no three consecutive posts have the same colour. Return the number of ways.",
    '''
def num_ways_fence(n, k):
    if n == 0:
        return 0
    same, diff = 0, k                     # colourings of the posts so far, by whether the last two match
    for _ in range(n - 1):
        same, diff = diff, (same + diff) * (k - 1)
    return same + diff
''', '''
from itertools import product

def num_ways_fence(n, k):
    if n == 0:
        return 0
    return sum(1 for c in product(range(k), repeat=n)
               if all(not (c[i] == c[i + 1] == c[i + 2]) for i in range(n - 2)))
''', "Split colourings by whether the last two posts share a colour.",
    "1) diff = colourings whose last two posts differ, same = whose last two match. 2) Adding a post with the same colour is only allowed after a 'diff' ending; a different colour (k − 1 choices) is allowed after either. 3) So same' = diff, diff' = (same + diff)(k − 1).",
    "O(n)", "O(1)",
    [(3, 2), (1, 1), (7, 2), (0, 3)],
    lambda r, big: ((8, 3) if big else (r.randint(0, 6), r.randint(1, 3))), ["0 ≤ n ≤ 50", "1 ≤ k ≤ 10^5"], PROD))

A(X("Paint House", "Easy", "State machine DP", "min_cost_paint", "costs: List[List[int]]", "int",
    "costs[i] = [red, blue, green] is the price of painting house i each colour. Adjacent houses must have different colours. Return the minimum total cost.",
    '''
def min_cost_paint(costs):
    a = b = c = 0
    for r, g, bl in costs:
        a, b, c = r + min(b, c), g + min(a, c), bl + min(a, b)
    return min(a, b, c)
''', '''
from itertools import product

def min_cost_paint(costs):
    n = len(costs)
    return min(sum(costs[i][p[i]] for i in range(n)) for p in product(range(3), repeat=n)
               if all(p[i] != p[i + 1] for i in range(n - 1)))
''', "For each house keep the cheapest total ending in each colour.",
    "1) best_colour = cost of that colour + min of the other two colours' bests for the previous house. 2) Three rolling variables. 3) Answer = min of the three after the last house.",
    "O(n)", "O(1)",
    [([[17, 2, 17], [16, 16, 5], [14, 3, 19]],), ([[7, 6, 2]],), ([[1, 5, 3], [2, 9, 4]],)],
    lambda r, big: ([rl(r, 3, 1, 20) for _ in range(8 if big else r.randint(1, 6))],), ["1 ≤ n ≤ 100"], PROD + ["LinkedIn"]))

A(X("Minimum Falling Path Sum", "Easy", "Grid DP", "min_falling_path_sum", "matrix: List[List[int]]", "int",
    "A falling path starts at any cell in the first row of the n × n `matrix` and moves to the next row directly below or diagonally left or right. Return the minimum sum of a falling path.",
    '''
def min_falling_path_sum(matrix):
    n = len(matrix)
    best = matrix[0][:]
    for i in range(1, n):
        best = [matrix[i][j] + min(best[max(j - 1, 0):j + 2]) for j in range(n)]
    return min(best)
''', '''
def min_falling_path_sum(matrix):
    n = len(matrix)
    def fall(i, j):
        if i == n - 1:
            return matrix[i][j]
        return matrix[i][j] + min(fall(i + 1, k) for k in (j - 1, j, j + 1) if 0 <= k < n)
    return min(fall(0, j) for j in range(n))
''', "Each cell's best = its value + the best of the up to three cells above it.",
    "1) Start with the first row. 2) For each next row, best[j] = value + min(previous best[j−1], best[j], best[j+1]) within bounds. 3) Answer = min of the last row.",
    "O(n²)", "O(n)",
    [([[2, 1, 3], [6, 5, 4], [7, 8, 9]],), ([[-19, 57], [-40, -5]],), ([[5]],)],
    lambda r, big: (lambda n: ([rl(r, n, -9, 9) for _ in range(n)],))(6 if big else r.randint(1, 5)), ["1 ≤ n ≤ 100"], PROD + ["Google"]))

A(X("Ways to Reach a Score With 3, 5 and 10", "Easy", "Knapsack (unbounded)", "score_ways", "n: int", "int",
    "In a game a move scores 3, 5 or 10 points. Return the number of distinct combinations of moves (order doesn't matter) that give a total score of exactly `n`.",
    '''
def score_ways(n):
    ways = [1] + [0] * n
    for p in (3, 5, 10):
        for s in range(p, n + 1):
            ways[s] += ways[s - p]
    return ways[n]
''', '''
def score_ways(n):
    return sum(1 for a in range(n // 3 + 1) for b in range(n // 5 + 1)
               if 3 * a + 5 * b <= n and (n - 3 * a - 5 * b) % 10 == 0)
''', "Unbounded knapsack counting combinations: point values in the outer loop.",
    "1) ways[0] = 1. 2) For each point value p, for s from p to n: ways[s] += ways[s − p]. 3) Point values outside means each multiset is counted once.",
    "O(n)", "O(n)",
    [(8,), (20,), (13,), (0,)],
    lambda r, big: (500 if big else r.randint(0, 60),), ["0 ≤ n ≤ 1000"], SVC))

A(X("Grid Paths With Diagonal Moves", "Easy", "Grid DP", "delannoy", "m: int; n: int", "int",
    "On an m × n grid of points you start at (0, 0) and may move right, down, or diagonally down-right one step. Return the number of paths to (m − 1, n − 1).",
    '''
def delannoy(m, n):
    prev = [1] * n
    for _ in range(1, m):
        cur = [1] * n
        for j in range(1, n):
            cur[j] = cur[j - 1] + prev[j] + prev[j - 1]
        prev = cur
    return prev[-1]
''', '''
from functools import lru_cache

def delannoy(m, n):
    @lru_cache(maxsize=None)
    def go(i, j):
        if i == m - 1 and j == n - 1:
            return 1
        return sum(go(a, b) for a, b in ((i + 1, j), (i, j + 1), (i + 1, j + 1)) if a < m and b < n)
    return go(0, 0)
''', "Paths into a cell = from the left + from above + from the upper-left diagonal.",
    "1) The first row and column have 1 path each. 2) cell = left + up + up-left. 3) Two rows of memory suffice. (These are the Delannoy numbers.)",
    "O(m·n)", "O(n)",
    [(3, 3), (1, 4), (2, 2), (4, 3)],
    lambda r, big: ((12, 12) if big else (r.randint(1, 8), r.randint(1, 8))), ["1 ≤ m, n ≤ 12"], SVC))

A(X("Pascal's Triangle", "Easy", "Counting DP", "generate_pascal", "num_rows: int", "List[List[int]]",
    "Return the first `num_rows` rows of Pascal's triangle; each number is the sum of the two numbers directly above it.",
    '''
def generate_pascal(num_rows):
    rows = []
    for i in range(num_rows):
        row = [1] * (i + 1)
        for j in range(1, i):
            row[j] = rows[-1][j - 1] + rows[-1][j]
        rows.append(row)
    return rows
''', '''
from math import comb

def generate_pascal(num_rows):
    return [[comb(i, j) for j in range(i + 1)] for i in range(num_rows)]
''', "Each row starts and ends with 1; inner entries add the two entries above.",
    "1) Row i has i + 1 entries, the ends being 1. 2) row[j] = previous[j − 1] + previous[j]. 3) Entry j of row i is C(i, j).",
    "O(n²)", "O(n²)",
    [(5,), (1,), (0,), (2,)],
    lambda r, big: (30 if big else r.randint(0, 12),), ["0 ≤ num_rows ≤ 30"], SVC + ["Amazon"]))

A(X("N-th Ugly Number", "Easy", "Multiple pointers DP", "nth_ugly_number", "n: int", "int",
    "Ugly numbers are positive integers whose only prime factors are 2, 3 and 5 (1 is the first). Return the n-th ugly number.",
    '''
def nth_ugly_number(n):
    ugly = [1]
    i2 = i3 = i5 = 0
    while len(ugly) < n:
        nxt = min(ugly[i2] * 2, ugly[i3] * 3, ugly[i5] * 5)
        ugly.append(nxt)
        if nxt == ugly[i2] * 2:            # advance every pointer that produced nxt, to skip duplicates
            i2 += 1
        if nxt == ugly[i3] * 3:
            i3 += 1
        if nxt == ugly[i5] * 5:
            i5 += 1
    return ugly[n - 1]
''', '''
import heapq

def nth_ugly_number(n):
    heap, seen = [1], {1}
    for _ in range(n - 1):
        x = heapq.heappop(heap)
        for f in (2, 3, 5):
            if x * f not in seen:
                seen.add(x * f)
                heapq.heappush(heap, x * f)
    return heap[0]
''', "Every ugly number is a smaller ugly number times 2, 3 or 5: merge three sorted streams.",
    "1) Keep pointers into the ugly list for the 2-, 3- and 5-multiples. 2) The next ugly number is the smallest of the three candidates. 3) Advance every pointer that produced it, so 6 (2·3 and 3·2) is added once.",
    "O(n)", "O(n)",
    [(10,), (1,), (11,), (15,)],
    lambda r, big: (1690 if big else r.randint(1, 300),), ["1 ≤ n ≤ 1690"], PROD + ["Google"]))

A(X("Count Sorted Vowel Strings", "Easy", "Counting DP", "count_vowel_strings", "n: int", "int",
    "Return the number of strings of length `n` made of vowels (a, e, i, o, u) that are lexicographically sorted (each character is the same as or comes after the previous one).",
    '''
def count_vowel_strings(n):
    dp = [1] * 5                     # dp[v] = sorted strings of the current length starting with vowel v or later
    for _ in range(n - 1):
        for v in range(3, -1, -1):
            dp[v] += dp[v + 1]
    return sum(dp)
''', '''
from math import comb

def count_vowel_strings(n):
    return comb(n + 4, 4)             # multisets of size n from 5 vowels
''', "A sorted string is just a multiset of vowels; count them with a suffix-sum DP.",
    "1) For length 1, each vowel starts exactly one string. 2) Extending to the left: a string starting with vowel v can be followed by any string starting with v or later, so dp[v] += dp[v + 1] processed right to left. 3) The closed form is C(n + 4, 4).",
    "O(n)", "O(1)",
    [(1,), (2,), (33,), (5,)],
    lambda r, big: (50 if big else r.randint(1, 30),), ["1 ≤ n ≤ 50"], PROD))

# ====================================================================== Medium
A(X("House Robber in a Circle", "Medium", "1-D recurrences", "rob_circle", "nums: List[int]", "int",
    "Houses are arranged in a circle; nums[i] is the money in house i. You can't rob two adjacent houses (the first and last are adjacent). Return the most money you can rob.",
    '''
def rob_circle(nums):
    def line(a):
        take = skip = 0
        for x in a:
            take, skip = skip + x, max(take, skip)
        return max(take, skip)
    if len(nums) == 1:
        return nums[0]
    return max(line(nums[1:]), line(nums[:-1]))    # either the first or the last house is left out
''', '''
def rob_circle(nums):
    n = len(nums)
    best = 0
    for mask in range(1 << n):
        if n > 1 and any(mask >> i & 1 and mask >> ((i + 1) % n) & 1 for i in range(n)):
            continue
        best = max(best, sum(nums[i] for i in range(n) if mask >> i & 1))
    return best
''', "The first and last houses can't both be robbed, so solve two straight-line problems and take the better.",
    "1) Case A: skip the first house; case B: skip the last house. 2) Each is the linear house-robber problem: take = skip + x, skip = max(take, skip). 3) Return the better case; a single house is its own answer.",
    "O(n)", "O(1)",
    [([2, 3, 2],), ([1, 2, 3, 1],), ([1, 2, 3],), ([5],)],
    lambda r, big: (rl(r, 14 if big else r.randint(1, 10), 0, 20),), ["1 ≤ n ≤ 100"], PROD + ["Microsoft"]))

A(X("Delete and Earn", "Medium", "1-D recurrences", "delete_and_earn", "nums: List[int]", "int",
    "Pick any nums[i] to earn nums[i] points; you must then delete every element equal to nums[i] − 1 and nums[i] + 1. Repeat as often as you like. Return the maximum points.",
    '''
def delete_and_earn(nums):
    total = {}
    for x in nums:
        total[x] = total.get(x, 0) + x
    take = skip = 0
    prev = None
    for v in sorted(total):
        best_before = max(take, skip)
        if prev is not None and v == prev + 1:
            take, skip = skip + total[v], best_before     # adjacent value: can't take both
        else:
            take, skip = best_before + total[v], best_before
        prev = v
    return max(take, skip)
''', '''
def delete_and_earn(nums):
    vals = sorted(set(nums))
    best = 0
    for mask in range(1 << len(vals)):
        chosen = [vals[i] for i in range(len(vals)) if mask >> i & 1]
        if all(b - a != 1 for a, b in zip(chosen, chosen[1:])):
            best = max(best, sum(x for x in nums if x in chosen))
    return best
''', "Taking value v means taking every copy of v and none of v − 1 or v + 1: it's house robber on the values.",
    "1) Sum points per distinct value. 2) Walk the values in sorted order; consecutive values are 'adjacent houses'. 3) Apply the take/skip recurrence, resetting the adjacency constraint when there's a gap between values.",
    "O(n log n)", "O(n)",
    [([3, 4, 2],), ([2, 2, 3, 3, 3, 4],), ([1],), ([1, 1, 1, 2, 4, 5, 5, 5, 6],)],
    lambda r, big: (rl(r, 30 if big else r.randint(1, 10), 1, 12),), ["1 ≤ n ≤ 2·10^4"], PROD))

A(X("Longest Palindromic Subsequence", "Medium", "Interval DP", "longest_palindrome_subseq", "s: str", "int",
    "Return the length of the longest subsequence of `s` that reads the same forwards and backwards.",
    '''
def longest_palindrome_subseq(s):
    n = len(s)
    dp = [[0] * n for _ in range(n)]
    for i in range(n - 1, -1, -1):
        dp[i][i] = 1
        for j in range(i + 1, n):
            dp[i][j] = dp[i + 1][j - 1] + 2 if s[i] == s[j] else max(dp[i + 1][j], dp[i][j - 1])
    return dp[0][n - 1]
''', '''
def longest_palindrome_subseq(s):
    n = len(s)
    best = 0
    for mask in range(1, 1 << n):
        t = [s[i] for i in range(n) if mask >> i & 1]
        if t == t[::-1]:
            best = max(best, len(t))
    return best
''', "dp[i][j] = best for s[i..j]: matching ends add 2, otherwise drop one end.",
    "1) Single characters are palindromes of length 1. 2) If s[i] == s[j], both ends can wrap the best inside: dp[i+1][j−1] + 2. 3) Otherwise drop one end: max(dp[i+1][j], dp[i][j−1]). 4) Fill i from the end so inner intervals are ready. (Equivalently, the LCS of s and its reverse.)",
    "O(n²)", "O(n²)",
    [("bbbab",), ("cbbd",), ("a",), ("abcde",)],
    lambda r, big: ("".join(r.choice("abc") for _ in range(13 if big else r.randint(1, 10))),), ["1 ≤ len(s) ≤ 1000"], PROD + ["Amazon"]))

A(X("Longest Palindromic Substring Length", "Medium", "Interval DP", "longest_palindrome_length", "s: str", "int",
    "Return the length of the longest contiguous substring of `s` that is a palindrome.",
    '''
def longest_palindrome_length(s):
    n, best = len(s), 1
    for center in range(2 * n - 1):              # n odd centres and n - 1 even centres
        lo, hi = center // 2, (center + 1) // 2
        while lo >= 0 and hi < n and s[lo] == s[hi]:
            lo -= 1
            hi += 1
        best = max(best, hi - lo - 1)
    return best
''', '''
def longest_palindrome_length(s):
    return max(j - i for i in range(len(s)) for j in range(i + 1, len(s) + 1) if s[i:j] == s[i:j][::-1])
''', "Every palindrome has a centre (a character or a gap); expand around all 2n − 1 centres.",
    "1) For each centre, expand while both ends match. 2) The palindrome found has length hi − lo − 1. 3) O(n²) time, O(1) space. The DP table pal[i][j] = (s[i] == s[j] and pal[i+1][j−1]) is the textbook alternative.",
    "O(n²)", "O(1)",
    [("babad",), ("cbbd",), ("a",), ("forgeeksskeegfor",)],
    lambda r, big: ("".join(r.choice("ab") for _ in range(60 if big else r.randint(1, 12))),), ["1 ≤ len(s) ≤ 1000"], PROD + ["Microsoft", "Amazon"]))

A(X("Count Palindromic Substrings", "Medium", "Interval DP", "count_substrings", "s: str", "int",
    "Return the number of palindromic substrings of `s` (substrings at different positions count separately).",
    '''
def count_substrings(s):
    n, count = len(s), 0
    pal = [[False] * n for _ in range(n)]
    for i in range(n - 1, -1, -1):
        for j in range(i, n):
            pal[i][j] = s[i] == s[j] and (j - i < 2 or pal[i + 1][j - 1])
            count += pal[i][j]
    return count
''', '''
def count_substrings(s):
    return sum(1 for i in range(len(s)) for j in range(i + 1, len(s) + 1) if s[i:j] == s[i:j][::-1])
''', "s[i..j] is a palindrome if its ends match and s[i+1..j−1] is one.",
    "1) pal[i][j] = s[i] == s[j] and (length ≤ 2 or pal[i+1][j−1]). 2) Fill i from right to left so the inner interval is known. 3) Count the True entries.",
    "O(n²)", "O(n²)",
    [("abc",), ("aaa",), ("a",), ("abba",)],
    lambda r, big: ("".join(r.choice("ab") for _ in range(60 if big else r.randint(1, 12))),), ["1 ≤ len(s) ≤ 1000"], PROD + ["Meta"]))

A(X("Partition Equal Subset Sum", "Medium", "Knapsack (0/1)", "can_partition", "nums: List[int]", "bool",
    "Return True if `nums` (positive integers) can be split into two subsets with equal sums.",
    '''
def can_partition(nums):
    total = sum(nums)
    if total % 2:
        return False
    target = total // 2
    can = [True] + [False] * target
    for x in nums:
        for s in range(target, x - 1, -1):      # backwards so each number is used at most once
            can[s] = can[s] or can[s - x]
    return can[target]
''', '''
def can_partition(nums):
    total = sum(nums)
    return any(2 * sum(nums[i] for i in range(len(nums)) if mask >> i & 1) == total for mask in range(1 << len(nums)))
''', "Find a subset summing to half the total: 0/1 knapsack on sums.",
    "1) An odd total can't be split. 2) can[s] = some subset sums to s. 3) For each number, update sums from high to low so it's used at most once. 4) Answer can[total / 2].",
    "O(n · sum)", "O(sum)",
    [([1, 5, 11, 5],), ([1, 2, 3, 5],), ([2],), ([3, 3],)],
    lambda r, big: (rl(r, 14 if big else r.randint(1, 10), 1, 12),), ["1 ≤ n ≤ 200", "1 ≤ nums[i] ≤ 100"], PROD + ["Meta"]))

A(X("Target Sum", "Medium", "Knapsack (0/1)", "find_target_sum_ways", "nums: List[int]; target: int", "int",
    "Put '+' or '−' before every number in `nums` and evaluate. Return how many sign assignments give `target`.",
    '''
def find_target_sum_ways(nums, target):
    ways = {0: 1}
    for x in nums:
        nxt = {}
        for s, c in ways.items():
            nxt[s + x] = nxt.get(s + x, 0) + c
            nxt[s - x] = nxt.get(s - x, 0) + c
        ways = nxt
    return ways.get(target, 0)
''', '''
from itertools import product

def find_target_sum_ways(nums, target):
    return sum(1 for signs in product((1, -1), repeat=len(nums)) if sum(s * x for s, x in zip(signs, nums)) == target)
''', "Track how many ways each running total can be reached after each number.",
    "1) Start with {0: 1}. 2) For each number, every reachable sum s branches to s + x and s − x, carrying its count. 3) The count at target is the answer. (Or: count subsets with sum (total + target) / 2.)",
    "O(n · sum)", "O(sum)",
    [([1, 1, 1, 1, 1], 3), ([1], 1), ([1], 2), ([0, 0, 1], 1)],
    lambda r, big: (lambda a: (a, r.randint(-sum(a), sum(a))))(rl(r, 14 if big else r.randint(1, 9), 0, 6)), ["1 ≤ n ≤ 20", "0 ≤ nums[i] ≤ 1000"], PROD + ["Meta"]))

A(X("Word Break", "Medium", "String DP", "word_break", "s: str; word_dict: List[str]", "bool",
    "Return True if `s` can be segmented into a sequence of one or more words from `word_dict` (words may be reused).",
    '''
def word_break(s, word_dict):
    words = set(word_dict)
    lens = {len(w) for w in words}
    ok = [True] + [False] * len(s)
    for i in range(1, len(s) + 1):
        ok[i] = any(L <= i and ok[i - L] and s[i - L:i] in words for L in lens)
    return ok[len(s)]
''', '''
def word_break(s, word_dict):
    def go(i):
        if i == len(s):
            return True
        return any(s.startswith(w, i) and go(i + len(w)) for w in word_dict)
    return go(0)
''', "ok[i] = some dictionary word ends at i and the text before it can be segmented.",
    "1) ok[0] = True (empty prefix). 2) For each end i, try each word length L: if ok[i − L] and s[i−L:i] is a word, then ok[i] = True. 3) Plain recursion re-explores the same suffixes exponentially; the table makes it O(n · distinct lengths).",
    "O(n · L)", "O(n)",
    [("leetcode", ["leet", "code"]), ("applepenapple", ["apple", "pen"]), ("catsandog", ["cats", "dog", "sand", "and", "cat"]), ("a", ["b"])],
    lambda r, big: ("".join(r.choice("ab") for _ in range(12 if big else r.randint(1, 9))), list({"".join(r.choice("ab") for _ in range(r.randint(1, 3))) for _ in range(r.randint(1, 4))})),
    ["1 ≤ len(s) ≤ 300"], PROD + ["Meta", "Google"]))

A(X("Combination Sum IV", "Medium", "Knapsack (unbounded)", "combination_sum4", "nums: List[int]; target: int", "int",
    "Given distinct positive integers `nums`, return the number of ordered sequences of them (repetition allowed) that sum to `target`. Different orders count as different sequences.",
    '''
def combination_sum4(nums, target):
    ways = [1] + [0] * target
    for t in range(1, target + 1):          # target in the outer loop: orderings are counted
        for x in nums:
            if x <= t:
                ways[t] += ways[t - x]
    return ways[target]
''', '''
from functools import lru_cache

def combination_sum4(nums, target):
    @lru_cache(maxsize=None)
    def go(left):
        if left == 0:
            return 1
        return sum(go(left - x) for x in nums if x <= left)   # choose the first element of the sequence
    return go(target)
''', "Choose the last number of the sequence: ways[t] = Σ ways[t − x].",
    "1) ways[0] = 1. 2) For each total t (outer loop), add ways[t − x] for every x ≤ t. 3) Putting totals in the outer loop counts different orders separately — the opposite loop order to Coin Change: Number of Ways.",
    "O(target · n)", "O(target)",
    [([1, 2, 3], 4), ([9], 3), ([2, 3], 7), ([1], 1)],
    lambda r, big: (sorted(r.sample(range(1, 8), r.randint(1, 4))), 30 if big else r.randint(1, 20)), ["1 ≤ target ≤ 1000"], PROD + ["Meta"]))

A(X("Maximal Square", "Medium", "Grid DP", "maximal_square", "matrix: List[List[int]]", "int",
    "Return the area of the largest square containing only 1s in a binary matrix.",
    '''
def maximal_square(matrix):
    R, C = len(matrix), len(matrix[0])
    side = [[0] * (C + 1) for _ in range(R + 1)]
    best = 0
    for i in range(1, R + 1):
        for j in range(1, C + 1):
            if matrix[i - 1][j - 1] == 1:
                side[i][j] = 1 + min(side[i - 1][j], side[i][j - 1], side[i - 1][j - 1])
                best = max(best, side[i][j])
    return best * best
''', '''
def maximal_square(matrix):
    R, C = len(matrix), len(matrix[0])
    best = 0
    for i in range(R):
        for j in range(C):
            k = 1
            while i + k <= R and j + k <= C and all(matrix[a][b] == 1 for a in range(i, i + k) for b in range(j, j + k)):
                best = max(best, k)
                k += 1
    return best * best
''', "side[i][j] = largest square with bottom-right corner (i, j) = 1 + min of its top, left and top-left neighbours.",
    "1) A 1-cell extends the squares ending above, left and diagonally; the smallest of the three limits it. 2) side = 1 + min(top, left, top-left). 3) Track the largest side and return its square.",
    "O(R·C)", "O(R·C)",
    [([[1, 0, 1, 0, 0], [1, 0, 1, 1, 1], [1, 1, 1, 1, 1], [1, 0, 0, 1, 0]],), ([[0, 1], [1, 0]],), ([[0]],), ([[1, 1], [1, 1]],)],
    lambda r, big: ([[1 if r.random() < 0.7 else 0 for _ in range(c)] for c in [10 if big else r.randint(1, 6)] for _ in range(10 if big else r.randint(1, 6))],),
    ["1 ≤ rows, cols ≤ 300"], PROD + ["Microsoft", "Adobe"]))

A(X("Count Square Submatrices With All Ones", "Medium", "Grid DP", "count_squares", "matrix: List[List[int]]", "int",
    "Return how many square submatrices (of any size) contain only 1s.",
    '''
def count_squares(matrix):
    R, C = len(matrix), len(matrix[0])
    side = [row[:] for row in matrix]
    for i in range(1, R):
        for j in range(1, C):
            if side[i][j]:
                side[i][j] = 1 + min(side[i - 1][j], side[i][j - 1], side[i - 1][j - 1])
    return sum(map(sum, side))
''', '''
def count_squares(matrix):
    R, C = len(matrix), len(matrix[0])
    return sum(1 for i in range(R) for j in range(C) for k in range(1, min(R - i, C - j) + 1)
               if all(matrix[a][b] == 1 for a in range(i, i + k) for b in range(j, j + k)))
''', "A cell whose largest all-ones square has side s is the bottom-right corner of exactly s squares.",
    "1) Compute side[i][j] as in Maximal Square. 2) The squares ending at (i, j) have sides 1 … side[i][j]. 3) Summing every side value counts every square once.",
    "O(R·C)", "O(R·C)",
    [([[0, 1, 1, 1], [1, 1, 1, 1], [0, 1, 1, 1]],), ([[1, 0, 1], [1, 1, 0], [1, 1, 0]],), ([[1]],)],
    lambda r, big: ([[1 if r.random() < 0.75 else 0 for _ in range(c)] for c in [9 if big else r.randint(1, 6)] for _ in range(9 if big else r.randint(1, 6))],),
    ["1 ≤ rows, cols ≤ 300"], PROD))

A(X("Best Time to Buy and Sell Stock With Cooldown", "Medium", "State machine DP", "max_profit_cooldown", "prices: List[int]", "int",
    "prices[i] is a stock's price on day i. You may complete as many buy-sell transactions as you like, holding at most one share at a time, but after selling you must wait one day before buying again. Return the maximum profit.",
    '''
def max_profit_cooldown(prices):
    hold, sold, rest = float("-inf"), 0, 0       # holding a share / just sold today / free to buy
    for p in prices:
        hold, sold, rest = max(hold, rest - p), hold + p, max(rest, sold)
    return max(sold, rest)
''', '''
def max_profit_cooldown(prices):
    n = len(prices)
    def go(i, holding):
        if i >= n:
            return 0
        if holding:
            return max(go(i + 1, True), prices[i] + go(i + 2, False))    # sell, then skip a day
        return max(go(i + 1, False), -prices[i] + go(i + 1, True))
    return go(0, False)
''', "Model three states per day: holding, just sold (cooldown next), and resting.",
    "1) hold = max(keep holding, buy from rest). 2) sold = hold + price (sell today). 3) rest = max(rest, sold from yesterday). 4) Answer = max(sold, rest) after the last day. The cooldown is enforced because buying only happens from rest.",
    "O(n)", "O(1)",
    [([1, 2, 3, 0, 2],), ([1],), ([5, 4, 3],), ([1, 4, 2, 7],)],
    lambda r, big: (rl(r, 13 if big else r.randint(1, 10), 1, 12),), ["1 ≤ n ≤ 5000"], PROD + ["Goldman Sachs"]))

A(X("Best Time to Buy and Sell Stock With Transaction Fee", "Medium", "State machine DP", "max_profit_fee", "prices: List[int]; fee: int", "int",
    "You may buy and sell a stock as often as you like (holding at most one share), paying `fee` for each completed transaction. Return the maximum profit.",
    '''
def max_profit_fee(prices, fee):
    cash, hold = 0, -prices[0]
    for p in prices[1:]:
        cash, hold = max(cash, hold + p - fee), max(hold, cash - p)
    return cash
''', '''
def max_profit_fee(prices, fee):
    n = len(prices)
    def go(i, holding):
        if i == n:
            return 0
        if holding:
            return max(go(i + 1, True), prices[i] - fee + go(i + 1, False))
        return max(go(i + 1, False), -prices[i] + go(i + 1, True))
    return go(0, False)
''', "Two states: cash (no share) and hold (one share); pay the fee when you sell.",
    "1) cash = max(cash, hold + price − fee). 2) hold = max(hold, cash − price). 3) Return cash at the end (never end holding a share).",
    "O(n)", "O(1)",
    [([1, 3, 2, 8, 4, 9], 2), ([1, 3, 7, 5, 10, 3], 3), ([5], 1), ([1, 2], 5)],
    lambda r, big: (rl(r, 13 if big else r.randint(1, 10), 1, 15), r.randint(0, 4)), ["1 ≤ n ≤ 5·10^4"], PROD + ["Goldman Sachs"]))

A(X("Unique Binary Search Trees", "Medium", "Counting DP", "num_trees", "n: int", "int",
    "Return the number of structurally unique binary search trees that store the values 1 … n.",
    '''
def num_trees(n):
    g = [1, 1] + [0] * (n - 1)
    for nodes in range(2, n + 1):
        for root in range(1, nodes + 1):
            g[nodes] += g[root - 1] * g[nodes - root]   # left subtree sizes × right subtree sizes
    return g[n]
''', '''
from math import comb

def num_trees(n):
    return comb(2 * n, n) // (n + 1)
''', "Pick the root; the left and right subtrees are independent smaller BST counts.",
    "1) With root r, values 1 … r−1 form the left subtree and r+1 … n the right. 2) g(n) = Σ g(r − 1)·g(n − r). 3) These are the Catalan numbers.",
    "O(n²)", "O(n)",
    [(3,), (1,), (4,), (19,)],
    lambda r, big: (19 if big else r.randint(1, 15),), ["1 ≤ n ≤ 19"], PROD + ["Amazon"]))

A(X("Interleaving String", "Medium", "String DP", "is_interleave", "s1: str; s2: str; s3: str", "bool",
    "Return True if `s3` is formed by interleaving `s1` and `s2` — that is, s3 uses all characters of both, keeping each string's characters in their original order.",
    '''
def is_interleave(s1, s2, s3):
    a, b = len(s1), len(s2)
    if a + b != len(s3):
        return False
    dp = [False] * (b + 1)
    for i in range(a + 1):
        for j in range(b + 1):
            if i == 0 and j == 0:
                dp[j] = True
            else:
                from_s1 = i > 0 and dp[j] and s1[i - 1] == s3[i + j - 1]
                from_s2 = j > 0 and dp[j - 1] and s2[j - 1] == s3[i + j - 1]
                dp[j] = from_s1 or from_s2
    return dp[b]
''', '''
def is_interleave(s1, s2, s3):
    def go(i, j):
        k = i + j
        if k == len(s3):
            return i == len(s1) and j == len(s2)
        return (i < len(s1) and s1[i] == s3[k] and go(i + 1, j)) or (j < len(s2) and s2[j] == s3[k] and go(i, j + 1))
    return len(s1) + len(s2) == len(s3) and go(0, 0)
''', "dp[i][j] = can the first i chars of s1 and first j of s2 form the first i + j chars of s3?",
    "1) The last character of s3[:i+j] came from s1 or from s2. 2) dp[i][j] = (dp[i−1][j] and s1[i−1] matches) or (dp[i][j−1] and s2[j−1] matches). 3) Check the lengths first. A greedy choice fails when both strings offer the same next character.",
    "O(a·b)", "O(b)",
    [("aabcc", "dbbca", "aadbbcbcac"), ("aabcc", "dbbca", "aadbbbaccc"), ("", "", ""), ("a", "", "a")],
    lambda r, big: _inter(r, big), ["0 ≤ len(s1), len(s2) ≤ 100"], PROD + ["Google"]))


def _inter(r, big):
    s1 = "".join(r.choice("ab") for _ in range(6 if big else r.randint(0, 5)))
    s2 = "".join(r.choice("ab") for _ in range(6 if big else r.randint(0, 5)))
    i = j = 0
    out = []
    while i < len(s1) or j < len(s2):
        if j == len(s2) or (i < len(s1) and r.random() < 0.5):
            out.append(s1[i]); i += 1
        else:
            out.append(s2[j]); j += 1
    s3 = "".join(out)
    if r.random() < 0.4 and s3:
        k = r.randrange(len(s3))
        s3 = s3[:k] + ("a" if s3[k] == "b" else "b") + s3[k + 1:]
    return s1, s2, s3


A(X("Number of Dice Rolls With Target Sum", "Medium", "Counting DP", "num_rolls_to_target", "n: int; k: int; target: int", "int",
    "You roll `n` dice, each with faces 1 … k. Return the number of ways (out of k^n ordered outcomes) to get a total of `target`, modulo 10^9 + 7.",
    '''
def num_rolls_to_target(n, k, target):
    MOD = 10 ** 9 + 7
    ways = [1] + [0] * target
    for _ in range(n):
        nxt = [0] * (target + 1)
        for s in range(target + 1):
            if ways[s]:
                for f in range(1, k + 1):
                    if s + f > target:
                        break
                    nxt[s + f] = (nxt[s + f] + ways[s]) % MOD
        ways = nxt
    return ways[target]
''', '''
from itertools import product

def num_rolls_to_target(n, k, target):
    return sum(1 for roll in product(range(1, k + 1), repeat=n) if sum(roll) == target) % (10 ** 9 + 7)
''', "Add one die at a time: ways after d dice for each total.",
    "1) Start with one way to reach total 0 with 0 dice. 2) For each die, every total s spreads to s + 1 … s + k. 3) After n dice, read the target. Take everything mod 10^9 + 7.",
    "O(n · target · k)", "O(target)",
    [(1, 6, 3), (2, 6, 7), (2, 5, 10), (3, 2, 7)],
    lambda r, big: (lambda n, k: (n, k, r.randint(1, n * k + 1)))(*((5, 6) if big else (r.randint(1, 4), r.randint(1, 6)))), ["1 ≤ n, k ≤ 30", "1 ≤ target ≤ 1000"], PROD))

A(X("Rod Cutting", "Medium", "Knapsack (unbounded)", "rod_cutting", "prices: List[int]; n: int", "int",
    "prices[i] is the price of a rod piece of length i + 1. Cut a rod of length `n` into pieces (or leave it whole) to maximise the total price.",
    '''
def rod_cutting(prices, n):
    best = [0] * (n + 1)
    for length in range(1, n + 1):
        best[length] = max(prices[c - 1] + best[length - c] for c in range(1, min(length, len(prices)) + 1))
    return best[n]
''', '''
def rod_cutting(prices, n):
    def go(left):                       # exhaustive: choose the first piece
        if left == 0:
            return 0
        return max(prices[c - 1] + go(left - c) for c in range(1, min(left, len(prices)) + 1))
    return go(n)
''', "Choose the length of the first piece; the rest is the same problem on a shorter rod.",
    "1) best[0] = 0. 2) best[L] = max over first-piece length c of prices[c − 1] + best[L − c]. 3) Each length is solved once: O(n²).",
    "O(n²)", "O(n)",
    [([1, 5, 8, 9, 10, 17, 17, 20], 8), ([3, 5, 8, 9, 10, 17, 17, 20], 8), ([2], 3), ([1, 5], 1)],
    lambda r, big: (lambda n: (rl(r, n, 1, 20), n))(14 if big else r.randint(1, 10)), ["1 ≤ n ≤ 1000", "len(prices) ≥ 1"], SVC + ["Amazon"]))

A(X("Last Stone Weight II", "Medium", "Knapsack (0/1)", "last_stone_weight_ii", "stones: List[int]", "int",
    "Each turn you smash two stones of weights x ≤ y: if equal both are destroyed, otherwise a stone of weight y − x remains. Return the smallest possible weight of the last stone (0 if none is left).",
    '''
def last_stone_weight_ii(stones):
    total = sum(stones)
    half = total // 2
    can = [True] + [False] * half
    for s in stones:
        for w in range(half, s - 1, -1):
            can[w] = can[w] or can[w - s]
    best = max(w for w in range(half + 1) if can[w])
    return total - 2 * best
''', '''
from itertools import product

def last_stone_weight_ii(stones):
    return min(abs(sum(s * x for s, x in zip(signs, stones))) for signs in product((1, -1), repeat=len(stones)))
''', "Every smash sequence amounts to giving each stone a + or − sign; minimise |sum|.",
    "1) The final weight is |sum of one group − sum of the other|. 2) So find the subset sum closest to total / 2 from below (0/1 knapsack on sums). 3) Answer = total − 2·best.",
    "O(n · sum)", "O(sum)",
    [([2, 7, 4, 1, 8, 1],), ([31, 26, 33, 21, 40],), ([1],), ([3, 3],)],
    lambda r, big: (rl(r, 14 if big else r.randint(1, 10), 1, 30),), ["1 ≤ n ≤ 30", "1 ≤ stones[i] ≤ 100"], PROD))

A(X("Minimum Cost for Tickets", "Medium", "1-D recurrences", "mincost_tickets", "days: List[int]; costs: List[int]", "int",
    "You travel on the strictly increasing days in `days` (1 … 365). Passes cost costs[0] for 1 day, costs[1] for 7 consecutive days and costs[2] for 30 consecutive days. Return the minimum cost to cover every travel day.",
    '''
def mincost_tickets(days, costs):
    travel = set(days)
    last = days[-1]
    dp = [0] * (last + 1)
    for d in range(1, last + 1):
        if d not in travel:
            dp[d] = dp[d - 1]
        else:
            dp[d] = min(dp[d - 1] + costs[0], dp[max(0, d - 7)] + costs[1], dp[max(0, d - 30)] + costs[2])
    return dp[last]
''', '''
def mincost_tickets(days, costs):
    def go(i):                            # cheapest way to cover days[i:]
        if i == len(days):
            return 0
        best = float("inf")
        for span, c in zip((1, 7, 30), costs):
            j = i
            while j < len(days) and days[j] < days[i] + span:
                j += 1
            best = min(best, c + go(j))
        return best
    return go(0)
''', "dp[d] = cheapest cost covering all travel days up to day d; the pass covering day d started 1, 7 or 30 days back.",
    "1) On a non-travel day, dp[d] = dp[d − 1]. 2) On a travel day, try each pass ending today: dp[d − 1] + 1-day, dp[d − 7] + 7-day, dp[d − 30] + 30-day (clamped at 0). 3) Return dp[last travel day].",
    "O(365)", "O(365)",
    [([1, 4, 6, 7, 8, 20], [2, 7, 15]), ([1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 30, 31], [2, 7, 15]), ([5], [3, 2, 10])],
    lambda r, big: (sorted(r.sample(range(1, 60), 11 if big else r.randint(1, 8))), [r.randint(1, 5), r.randint(4, 15), r.randint(10, 40)]),
    ["1 ≤ len(days) ≤ 365", "days strictly increasing"], PROD + ["Google"]))

A(X("Longest Common Substring", "Medium", "String DP", "longest_common_substring", "a: str; b: str", "int",
    "Return the length of the longest string that appears contiguously in both `a` and `b`.",
    '''
def longest_common_substring(a, b):
    best = 0
    prev = [0] * (len(b) + 1)
    for i in range(1, len(a) + 1):
        cur = [0] * (len(b) + 1)
        for j in range(1, len(b) + 1):
            if a[i - 1] == b[j - 1]:
                cur[j] = prev[j - 1] + 1           # extend the common run ending at i-1, j-1
                best = max(best, cur[j])
        prev = cur
    return best
''', '''
def longest_common_substring(a, b):
    return max([j - i for i in range(len(a)) for j in range(i + 1, len(a) + 1) if a[i:j] in b], default=0)
''', "Like LCS, but a mismatch resets the run to 0 instead of carrying the best so far.",
    "1) cur[j] = length of the common substring ending exactly at a[i−1] and b[j−1]. 2) Equal characters extend the diagonal value by 1; unequal ones reset to 0. 3) The answer is the largest value seen.",
    "O(|a|·|b|)", "O(|b|)",
    [("abcde", "abfce"), ("zxabcdezy", "yzabcdezx"), ("a", "b"), ("", "abc")],
    lambda r, big: tuple("".join(r.choice("abc") for _ in range(40 if big else r.randint(0, 10))) for _ in range(2)), ["0 ≤ len(a), len(b) ≤ 1000"], PROD + ["Amazon"]))

# Map descriptive subtopics onto the pattern list in _lib.SUBTOPICS (each pattern has a study guide).
_SUB = {"1-D recurrences": "1-D recurrence", "Grid DP": "Grid paths", "Counting DP": "1-D recurrence",
        "Knapsack (unbounded)": "Knapsack", "Knapsack (0/1)": "Knapsack", "String DP": "String alignment",
        "1-D reachability": "1-D recurrence", "State machine DP": "Take / skip", "Multiple pointers DP": "1-D recurrence",
        "LIS variants": "LIS", "DP on answers": "2-D table", "Weighted interval scheduling": "Take / skip",
        "Bitmask DP": "2-D table", "Digit DP": "2-D table", "Tree DP": "Take / skip", "Multi-agent grid DP": "Grid paths"}
_BY_TITLE = {"House Robber in a Circle": "Take / skip", "Delete and Earn": "Take / skip", "Maximal Square": "2-D table",
             "Count Square Submatrices With All Ones": "2-D table", "Binomial Coefficient": "2-D table", "Pascal's Triangle": "2-D table",
             "Word Break": "1-D recurrence", "Decode Ways": "1-D recurrence", "Longest Valid Parentheses": "1-D recurrence",
             "Count Distinct Subsequences": "1-D recurrence", "Unique Binary Search Trees": "Interval DP"}
for _v in ALL:
    _v["sub"] = _BY_TITLE.get(_v["title"], _SUB.get(_v["sub"], _v["sub"]))

# ---- END
FAMILIES = [Fam(f"dp-{d.lower()}", variants=[v for v in ALL if v["diff"] == d], topic=T) for d in ("Basic", "Easy", "Medium")]
FAMILIES = [f for f in FAMILIES if f]
