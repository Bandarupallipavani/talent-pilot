"""Dynamic programming, part 2 (Hard, Advanced): string matching, interval DP, stock with k transactions, LIS variants,
weighted scheduling, bitmask DP, digit DP and tree DP. Oracles: Python's own regex / fnmatch engines, exhaustive
enumeration of subsets, partitions, orders or paths on small inputs, or a different DP formulation."""
from _fam import Fam
from f17_graphs import X, PROD

T = "Dynamic Programming"
ALL = []
A = ALL.append


def rl(r, n, lo, hi):
    return [r.randint(lo, hi) for _ in range(n)]


# ====================================================================== Hard
A(X("Distinct Subsequences", "Hard", "String DP", "num_distinct", "s: str; t: str", "int",
    "Return the number of distinct ways (choices of index positions) in which `t` occurs as a subsequence of `s`.",
    '''
def num_distinct(s, t):
    ways = [1] + [0] * len(t)                  # ways[j] = ways to form t[:j] from the prefix of s seen so far
    for c in s:
        for j in range(len(t), 0, -1):         # backwards so each character of s is used once per subsequence
            if t[j - 1] == c:
                ways[j] += ways[j - 1]
    return ways[len(t)]
''', '''
from itertools import combinations

def num_distinct(s, t):
    return sum(1 for idx in combinations(range(len(s)), len(t)) if all(s[i] == t[k] for k, i in enumerate(idx)))
''', "dp[i][j] = ways to form t[:j] from s[:i]: skip s[i−1], or use it when it matches t[j−1].",
    "1) dp[i][j] = dp[i−1][j] (don't use s[i−1]) + (dp[i−1][j−1] if s[i−1] == t[j−1]). 2) dp[·][0] = 1: the empty string is formed one way. 3) A single row updated from right to left keeps the previous row's values.",
    "O(|s|·|t|)", "O(|t|)",
    [("rabbbit", "rabbit"), ("babgbag", "bag"), ("abc", ""), ("a", "b")],
    lambda r, big: ("".join(r.choice("ab") for _ in range(13 if big else r.randint(0, 10))), "".join(r.choice("ab") for _ in range(r.randint(0, 4)))),
    ["0 ≤ len(s), len(t) ≤ 1000", "the answer fits in a 32-bit integer"], PROD + ["Google"]))

A(X("Regular Expression Matching", "Hard", "String DP", "is_match_regex", "s: str; p: str", "bool",
    "Implement matching of the whole string `s` against pattern `p`, where '.' matches any single character and '*' matches zero or more of the preceding element. `p` is well-formed: '*' never comes first or right after another '*'.",
    '''
def is_match_regex(s, p):
    m, n = len(s), len(p)
    dp = [[False] * (n + 1) for _ in range(m + 1)]   # dp[i][j]: s[i:] matches p[j:]
    dp[m][n] = True
    for i in range(m, -1, -1):
        for j in range(n - 1, -1, -1):
            first = i < m and p[j] in (s[i], '.')
            if j + 1 < n and p[j + 1] == '*':
                dp[i][j] = dp[i][j + 2] or (first and dp[i + 1][j])   # use x* zero times, or consume one char
            else:
                dp[i][j] = first and dp[i + 1][j + 1]
    return dp[0][0]
''', '''
import re

def is_match_regex(s, p):
    return re.fullmatch(p, s) is not None
''', "Handle 'x*' as a unit: either skip it entirely or let it eat one matching character and stay on it.",
    "1) dp[i][j] = does s[i:] match p[j:]? 2) If p[j+1] is '*': skip 'x*' (dp[i][j+2]) or, if s[i] matches x, consume s[i] and stay (dp[i+1][j]). 3) Otherwise the characters must match and both advance. 4) Fill from the ends backwards; dp[m][n] = True.",
    "O(|s|·|p|)", "O(|s|·|p|)",
    [("aa", "a"), ("aa", "a*"), ("ab", ".*"), ("aab", "c*a*b"), ("mississippi", "mis*is*p*."), ("", "a*")],
    lambda r, big: ("".join(r.choice("ab") for _ in range(10 if big else r.randint(0, 6))), _regex(r)),
    ["0 ≤ len(s) ≤ 20", "0 ≤ len(p) ≤ 20", "s has lowercase letters; p has lowercase letters, '.' and '*'"], PROD + ["Meta", "Google"]))


def _regex(r):
    out = []
    for _ in range(r.randint(0, 5)):
        out.append(r.choice("ab."))
        if r.random() < 0.4:
            out.append("*")
    return "".join(out)


A(X("Wildcard Matching", "Hard", "String DP", "is_match_wildcard", "s: str; p: str", "bool",
    "Match the whole string `s` against pattern `p`, where '?' matches any single character and '*' matches any sequence of characters (including the empty one).",
    '''
def is_match_wildcard(s, p):
    m, n = len(s), len(p)
    dp = [False] * (n + 1)                     # dp[j]: s[:i] matches p[:j]
    dp[0] = True
    for j in range(1, n + 1):
        dp[j] = dp[j - 1] and p[j - 1] == '*'
    for i in range(1, m + 1):
        prev_diag, dp[0] = dp[0], False
        for j in range(1, n + 1):
            cur = dp[j]
            if p[j - 1] == '*':
                dp[j] = dp[j] or dp[j - 1]     # '*' eats s[i-1] (stay on '*') or matches empty
            else:
                dp[j] = prev_diag and p[j - 1] in (s[i - 1], '?')
            prev_diag = cur
    return dp[n]
''', '''
from fnmatch import fnmatchcase

def is_match_wildcard(s, p):
    return fnmatchcase(s, p)
''', "dp[i][j] = does s[:i] match p[:j]? A '*' either matches nothing or absorbs one more character.",
    "1) Empty pattern matches only the empty string; a prefix of '*'s matches the empty string. 2) For '*': dp[i][j] = dp[i][j−1] (matches empty) or dp[i−1][j] (absorbs s[i−1]). 3) For '?' or a letter: dp[i−1][j−1] and the character fits. 4) One row plus the saved diagonal value is enough.",
    "O(|s|·|p|)", "O(|p|)",
    [("aa", "a"), ("aa", "*"), ("cb", "?a"), ("adceb", "*a*b"), ("acdcb", "a*c?b"), ("", "**")],
    lambda r, big: ("".join(r.choice("ab") for _ in range(12 if big else r.randint(0, 7))), "".join(r.choice("ab?**") for _ in range(r.randint(0, 6)))),
    ["0 ≤ len(s), len(p) ≤ 2000", "s has lowercase letters; p has lowercase letters, '?' and '*'"], PROD + ["Google", "Microsoft"]))

A(X("Matrix Chain Multiplication", "Hard", "Interval DP", "matrix_chain_order", "dims: List[int]", "int",
    "Matrix i has size dims[i] × dims[i + 1] (so there are len(dims) − 1 matrices). Multiplying a p × q matrix by a q × r matrix costs p·q·r scalar multiplications. Return the minimum total cost to multiply the whole chain.",
    '''
def matrix_chain_order(dims):
    n = len(dims) - 1
    cost = [[0] * n for _ in range(n)]
    for length in range(2, n + 1):
        for i in range(n - length + 1):
            j = i + length - 1
            cost[i][j] = min(cost[i][k] + cost[k + 1][j] + dims[i] * dims[k + 1] * dims[j + 1] for k in range(i, j))
    return cost[0][n - 1]
''', '''
def matrix_chain_order(dims):
    def best(i, j):                          # exhaustive over every parenthesisation
        if i == j:
            return 0
        return min(best(i, k) + best(k + 1, j) + dims[i] * dims[k + 1] * dims[j + 1] for k in range(i, j))
    return best(0, len(dims) - 2)
''', "Choose where the last multiplication splits the chain; solve both sides optimally.",
    "1) cost[i][j] = cheapest way to multiply matrices i … j. 2) Try every split k: cost[i][k] + cost[k+1][j] + dims[i]·dims[k+1]·dims[j+1]. 3) Fill by increasing chain length so the parts are ready. O(n³).",
    "O(n³)", "O(n²)",
    [([10, 30, 5, 60],), ([40, 20, 30, 10, 30],), ([10, 20],), ([1, 2, 3, 4, 3],)],
    lambda r, big: (rl(r, 9 if big else r.randint(2, 7), 1, 30),), ["2 ≤ len(dims) ≤ 100", "1 ≤ dims[i] ≤ 100"], PROD + ["Amazon", "Microsoft"]))

A(X("Palindrome Partitioning: Minimum Cuts", "Hard", "Interval DP", "min_cut", "s: str", "int",
    "Return the minimum number of cuts needed to split `s` into pieces that are all palindromes.",
    '''
def min_cut(s):
    n = len(s)
    pal = [[False] * n for _ in range(n)]
    for i in range(n - 1, -1, -1):
        for j in range(i, n):
            pal[i][j] = s[i] == s[j] and (j - i < 2 or pal[i + 1][j - 1])
    cuts = [0] * n                           # cuts[j] = min cuts for s[:j+1]
    for j in range(n):
        if pal[0][j]:
            cuts[j] = 0
        else:
            cuts[j] = min(cuts[i - 1] + 1 for i in range(1, j + 1) if pal[i][j])
    return cuts[-1]
''', '''
def min_cut(s):
    n = len(s)
    best = n - 1
    for mask in range(1 << (n - 1)):         # bit i set = cut after position i
        pieces, start = [], 0
        for i in range(n - 1):
            if mask >> i & 1:
                pieces.append(s[start:i + 1])
                start = i + 1
        pieces.append(s[start:])
        if all(p == p[::-1] for p in pieces):
            best = min(best, len(pieces) - 1)
    return best
''', "Precompute which substrings are palindromes, then cuts[j] = min over palindromic last pieces s[i..j].",
    "1) pal[i][j] by interval DP. 2) If s[0..j] is a palindrome, no cut is needed. 3) Otherwise cuts[j] = 1 + min cuts[i − 1] over i where s[i..j] is a palindrome. 4) Both steps are O(n²).",
    "O(n²)", "O(n²)",
    [("aab",), ("a",), ("ab",), ("abacdc",)],
    lambda r, big: ("".join(r.choice("ab") for _ in range(13 if big else r.randint(1, 10))),), ["1 ≤ len(s) ≤ 2000"], PROD + ["Amazon"]))

A(X("Best Time to Buy and Sell Stock With At Most K Transactions", "Hard", "State machine DP", "max_profit_k", "k: int; prices: List[int]", "int",
    "You may complete at most `k` buy-sell transactions, holding at most one share at a time. Return the maximum profit.",
    '''
def max_profit_k(k, prices):
    if not prices or k == 0:
        return 0
    buy = [float("-inf")] * (k + 1)          # buy[t]: best balance holding a share in transaction t
    sell = [0] * (k + 1)                     # sell[t]: best balance after completing t transactions
    for p in prices:
        for t in range(1, k + 1):
            buy[t] = max(buy[t], sell[t - 1] - p)
            sell[t] = max(sell[t], buy[t] + p)
    return sell[k]
''', '''
def max_profit_k(k, prices):
    n = len(prices)
    def go(i, left, holding):
        if i == n:
            return 0
        best = go(i + 1, left, holding)
        if holding:
            best = max(best, prices[i] + go(i + 1, left, False))
        elif left > 0:
            best = max(best, -prices[i] + go(i + 1, left - 1, True))
        return best
    return go(0, k, False)
''', "Keep, for each transaction number t, the best balance while holding (buy[t]) and after selling (sell[t]).",
    "1) buy[t] = max(buy[t], sell[t−1] − price): start transaction t today. 2) sell[t] = max(sell[t], buy[t] + price): finish it today. 3) After all days, sell[k] is the answer. 4) If k ≥ n/2 the limit doesn't bind and it reduces to unlimited trading.",
    "O(n·k)", "O(k)",
    [(2, [2, 4, 1]), (2, [3, 2, 6, 5, 0, 3]), (1, [7, 1, 5, 3, 6, 4]), (0, [1, 3])],
    lambda r, big: (r.randint(0, 3), rl(r, 11 if big else r.randint(0, 8), 0, 12)), ["0 ≤ k ≤ 100", "0 ≤ n ≤ 1000"], PROD + ["Goldman Sachs", "Morgan Stanley"]))

A(X("Russian Doll Envelopes", "Hard", "LIS variants", "max_envelopes", "envelopes: List[List[int]]", "int",
    "envelopes[i] = [w, h]. One envelope fits inside another if both its width and height are strictly smaller. Return the maximum number of envelopes you can nest.",
    '''
from bisect import bisect_left

def max_envelopes(envelopes):
    envelopes = sorted(envelopes, key=lambda e: (e[0], -e[1]))   # equal widths: taller first, so they can't chain
    tails = []
    for _, h in envelopes:
        i = bisect_left(tails, h)            # strictly increasing LIS on heights
        if i == len(tails):
            tails.append(h)
        else:
            tails[i] = h
    return len(tails)
''', '''
def max_envelopes(envelopes):
    n = len(envelopes)
    best = 0
    for mask in range(1, 1 << n):
        chosen = sorted(envelopes[i] for i in range(n) if mask >> i & 1)
        if all(a[0] < b[0] and a[1] < b[1] for a, b in zip(chosen, chosen[1:])):
            best = max(best, len(chosen))
    return best
''', "Sort by width, then find the longest strictly increasing run of heights — with a twist for equal widths.",
    "1) Sort by width ascending and, for equal widths, height descending. 2) Now any increasing sequence of heights uses strictly increasing widths (equal widths can't both be chosen because their heights decrease). 3) Run the O(n log n) LIS with binary search over the heights.",
    "O(n log n)", "O(n)",
    [([[5, 4], [6, 4], [6, 7], [2, 3]],), ([[1, 1], [1, 1], [1, 1]],), ([[4, 5], [4, 6], [6, 7], [2, 3], [1, 1]],), ([[1, 2]],)],
    lambda r, big: ([[r.randint(1, 8), r.randint(1, 8)] for _ in range(13 if big else r.randint(1, 9))],), ["1 ≤ n ≤ 10^5"], PROD + ["Google"]))

A(X("Minimum Cost to Cut a Stick", "Hard", "Interval DP", "min_cost_cut", "n: int; cuts: List[int]", "int",
    "A stick of length `n` must be cut at every position in `cuts` (distinct, between 1 and n − 1), in any order you like. Each cut costs the length of the stick piece being cut. Return the minimum total cost.",
    '''
def min_cost_cut(n, cuts):
    pts = [0] + sorted(cuts) + [n]
    m = len(pts)
    cost = [[0] * m for _ in range(m)]
    for gap in range(2, m):
        for i in range(m - gap):
            j = i + gap
            cost[i][j] = pts[j] - pts[i] + min(cost[i][k] + cost[k][j] for k in range(i + 1, j))
    return cost[0][m - 1]
''', '''
from itertools import permutations

def min_cost_cut(n, cuts):
    best = float("inf")
    for order in permutations(cuts):
        pieces, total = [(0, n)], 0
        for c in order:
            for idx, (a, b) in enumerate(pieces):
                if a < c < b:
                    total += b - a
                    pieces[idx:idx + 1] = [(a, c), (c, b)]
                    break
        best = min(best, total)
    return best if cuts else 0
''', "Add the stick ends to the cut list; cost[i][j] = cheapest way to make every cut strictly between points i and j.",
    "1) Sort the cuts and add 0 and n. 2) For the piece between points i and j, the first cut k costs (pts[j] − pts[i]) and splits it into (i, k) and (k, j). 3) cost[i][j] = length + min over k of cost[i][k] + cost[k][j]. 4) Fill by increasing gap.",
    "O(c³)", "O(c²)",
    [(7, [1, 3, 4, 5]), (9, [5, 6, 1, 4, 2]), (2, [1]), (5, [])],
    lambda r, big: (lambda n: (n, r.sample(range(1, n), min(n - 1, 6 if big else r.randint(0, 5)))))(20 if big else r.randint(2, 12)),
    ["2 ≤ n ≤ 10^6", "1 ≤ len(cuts) ≤ min(n − 1, 100)"], PROD + ["Google"]))

A(X("Egg Drop", "Hard", "DP on answers", "super_egg_drop", "k: int; n: int", "int",
    "You have `k` identical eggs and a building with floors 1 … n. There is a floor f (0 ≤ f ≤ n) such that eggs dropped above f break and eggs dropped at or below f don't. Return the minimum number of drops that guarantees finding f in the worst case.",
    '''
def super_egg_drop(k, n):
    # floors[e] = most floors you can fully resolve with e eggs and the current number of moves
    floors = [0] * (k + 1)
    moves = 0
    while floors[k] < n:
        moves += 1
        for e in range(k, 0, -1):
            floors[e] = floors[e] + floors[e - 1] + 1    # egg breaks: below; survives: above; plus this floor
    return moves
''', '''
from functools import lru_cache

def super_egg_drop(k, n):
    @lru_cache(maxsize=None)
    def drops(e, f):                          # classic O(k n^2) recurrence: worst case over the first drop floor
        if f == 0:
            return 0
        if e == 1:
            return f
        return 1 + min(max(drops(e - 1, x - 1), drops(e, f - x)) for x in range(1, f + 1))
    return drops(k, n)
''', "Turn it around: with m moves and e eggs, how many floors can you handle? Increase m until that reaches n.",
    "1) f(m, e) = f(m−1, e−1) + f(m−1, e) + 1: drop once; if it breaks you have m−1 moves and e−1 eggs for the floors below, otherwise m−1 moves and e eggs for the floors above. 2) Increase m until f(m, k) ≥ n. 3) This is O(k log n)-ish, versus O(k n²) for the direct 'try every floor' DP.",
    "O(k · answer)", "O(k)",
    [(1, 2), (2, 6), (3, 14), (2, 100), (1, 0)],
    lambda r, big: (r.randint(1, 4), 60 if big else r.randint(0, 40)), ["1 ≤ k ≤ 100", "0 ≤ n ≤ 10^4"], PROD + ["Google", "Goldman Sachs"]))

A(X("Number of Longest Increasing Subsequences", "Hard", "LIS variants", "find_number_of_lis", "nums: List[int]", "int",
    "Return how many longest strictly increasing subsequences `nums` has (different index sets count separately).",
    '''
def find_number_of_lis(nums):
    n = len(nums)
    length = [1] * n
    count = [1] * n
    for i in range(n):
        for j in range(i):
            if nums[j] < nums[i]:
                if length[j] + 1 > length[i]:
                    length[i], count[i] = length[j] + 1, count[j]
                elif length[j] + 1 == length[i]:
                    count[i] += count[j]
    best = max(length)
    return sum(c for l, c in zip(length, count) if l == best)
''', '''
def find_number_of_lis(nums):
    n = len(nums)
    best, ways = 0, 0
    for mask in range(1, 1 << n):
        seq = [nums[i] for i in range(n) if mask >> i & 1]
        if all(a < b for a, b in zip(seq, seq[1:])):
            if len(seq) > best:
                best, ways = len(seq), 1
            elif len(seq) == best:
                ways += 1
    return ways
''', "Alongside the LIS length ending at each index, count how many subsequences achieve it.",
    "1) length[i] = longest increasing subsequence ending at i; count[i] = how many reach that length. 2) For each smaller earlier element j: a longer chain resets count[i] to count[j]; an equal-length chain adds count[j]. 3) Sum count over indices with the overall maximum length.",
    "O(n²)", "O(n)",
    [([1, 3, 5, 4, 7],), ([2, 2, 2, 2, 2],), ([1],), ([1, 2, 4, 3, 5, 4, 7, 2],)],
    lambda r, big: (rl(r, 13 if big else r.randint(1, 10), 0, 8),), ["1 ≤ n ≤ 2000"], PROD + ["Meta"]))

A(X("Longest Valid Parentheses", "Hard", "String DP", "longest_valid_parentheses", "s: str", "int",
    "`s` contains only '(' and ')'. Return the length of the longest substring that is a well-formed (balanced) parentheses string.",
    '''
def longest_valid_parentheses(s):
    n = len(s)
    dp = [0] * n                             # dp[i] = longest valid substring ending at i
    for i in range(1, n):
        if s[i] == ')':
            if s[i - 1] == '(':
                dp[i] = (dp[i - 2] if i >= 2 else 0) + 2
            else:
                j = i - dp[i - 1] - 1           # the char that should open this ')'
                if j >= 0 and s[j] == '(':
                    dp[i] = dp[i - 1] + 2 + (dp[j - 1] if j >= 1 else 0)
    return max(dp, default=0)
''', '''
def longest_valid_parentheses(s):
    def ok(t):
        bal = 0
        for c in t:
            bal += 1 if c == '(' else -1
            if bal < 0:
                return False
        return bal == 0
    return max([j - i for i in range(len(s)) for j in range(i + 2, len(s) + 1, 2) if ok(s[i:j])], default=0)
''', "dp[i] = length of the longest valid substring ending exactly at i; only ')' can end one.",
    "1) For '()' ending at i: dp[i] = dp[i−2] + 2. 2) For '))': the matching '(' would be at j = i − dp[i−1] − 1; if it is '(', dp[i] = dp[i−1] + 2 + dp[j−1] (joining a valid block just before it). 3) The answer is max(dp). A stack of indices is the other standard O(n) method.",
    "O(n)", "O(n)",
    [("(()",), (")()())",), ("",), ("()(())",), ("(()))())(",)],
    lambda r, big: ("".join(r.choice("()") for _ in range(40 if big else r.randint(0, 12))),), ["0 ≤ len(s) ≤ 3·10^4"], PROD + ["Amazon"]))

A(X("Maximum Profit in Job Scheduling", "Hard", "Weighted interval scheduling", "job_scheduling", "start_time: List[int]; end_time: List[int]; profit: List[int]", "int",
    "Job i runs from start_time[i] to end_time[i] and earns profit[i]. Choose jobs with no overlapping time ranges (a job may start exactly when another ends) to maximise total profit.",
    '''
from bisect import bisect_right

def job_scheduling(start_time, end_time, profit):
    jobs = sorted(zip(end_time, start_time, profit))
    ends = [e for e, _, _ in jobs]
    best = [0] * (len(jobs) + 1)             # best[i] = best profit using the first i jobs by end time
    for i, (e, s, p) in enumerate(jobs):
        j = bisect_right(ends, s, 0, i)      # jobs ending at or before this start
        best[i + 1] = max(best[i], best[j] + p)
    return best[-1]
''', '''
def job_scheduling(start_time, end_time, profit):
    n = len(profit)
    best = 0
    for mask in range(1 << n):
        chosen = sorted((start_time[i], end_time[i]) for i in range(n) if mask >> i & 1)
        if all(a[1] <= b[0] for a, b in zip(chosen, chosen[1:])):
            best = max(best, sum(profit[i] for i in range(n) if mask >> i & 1))
    return best
''', "Sort by end time; for each job either skip it or take it plus the best schedule of jobs ending before it starts.",
    "1) Sort jobs by end time. 2) best[i+1] = max(best[i] (skip job i), best[j] + profit (take it)), where j counts the jobs ending no later than job i starts. 3) Find j with binary search over end times.",
    "O(n log n)", "O(n)",
    [([1, 2, 3, 3], [3, 4, 5, 6], [50, 10, 40, 70]), ([1, 2, 3, 4, 6], [3, 5, 10, 6, 9], [20, 20, 100, 70, 60]), ([1, 1, 1], [2, 3, 4], [5, 6, 4]), ([5], [6], [9])],
    lambda r, big: _jobs(r, 12 if big else r.randint(1, 8)), ["1 ≤ n ≤ 5·10^4", "start_time[i] < end_time[i]"], PROD + ["Google", "Uber"]))


def _jobs(r, n):
    s = [r.randint(0, 15) for _ in range(n)]
    e = [x + r.randint(1, 6) for x in s]
    return s, e, [r.randint(1, 30) for _ in range(n)]


A(X("Dungeon Game", "Hard", "Grid DP", "calculate_minimum_hp", "dungeon: List[List[int]]", "int",
    "A knight starts at the top-left of `dungeon` and must reach the bottom-right, moving only right or down. Each cell changes his health by its value (negative = damage). If health ever drops to 0 or below he dies. Return the minimum initial health (at least 1) that lets him reach the end.",
    '''
def calculate_minimum_hp(dungeon):
    R, C = len(dungeon), len(dungeon[0])
    INF = float("inf")
    need = [[INF] * (C + 1) for _ in range(R + 1)]
    need[R][C - 1] = need[R - 1][C] = 1        # health needed after leaving the last cell
    for i in range(R - 1, -1, -1):
        for j in range(C - 1, -1, -1):
            need[i][j] = max(1, min(need[i + 1][j], need[i][j + 1]) - dungeon[i][j])
    return need[0][0]
''', '''
def calculate_minimum_hp(dungeon):
    R, C = len(dungeon), len(dungeon[0])
    best = float("inf")
    def walk(i, j, total, lowest):
        nonlocal best
        total += dungeon[i][j]
        lowest = min(lowest, total)
        if (i, j) == (R - 1, C - 1):
            best = min(best, max(1, 1 - lowest))
            return
        if i + 1 < R:
            walk(i + 1, j, total, lowest)
        if j + 1 < C:
            walk(i, j + 1, total, lowest)
    walk(0, 0, 0, 0)
    return best
''', "Work backwards from the princess: the health needed on entering a cell depends on the cheaper of the two cells after it.",
    "1) need[i][j] = minimum health on entering (i, j). 2) need = max(1, min(need below, need right) − dungeon[i][j]). 3) Forward DP fails because both the current health and the lowest point so far matter; going backwards needs only one number per cell.",
    "O(R·C)", "O(R·C)",
    [([[-2, -3, 3], [-5, -10, 1], [10, 30, -5]],), ([[0]],), ([[100]],), ([[-5]],)],
    lambda r, big: ([rl(r, c, -10, 8) for c in [6 if big else r.randint(1, 4)] for _ in range(6 if big else r.randint(1, 4))],), ["1 ≤ rows, cols ≤ 200"], PROD + ["Microsoft"]))

# ====================================================================== Advanced
A(X("Travelling Salesman Tour", "Advanced", "Bitmask DP", "tsp", "dist: List[List[int]]", "int",
    "`dist` is an n × n matrix of travel costs between cities (dist[i][i] = 0; it may be asymmetric). Return the cost of the cheapest tour that starts at city 0, visits every other city exactly once and returns to city 0.",
    '''
def tsp(dist):
    n = len(dist)
    if n == 1:
        return 0
    INF = float("inf")
    dp = [[INF] * n for _ in range(1 << n)]    # dp[mask][j]: cheapest path from 0 visiting mask, ending at j
    dp[1][0] = 0
    for mask in range(1 << n):
        if not mask & 1:
            continue
        for j in range(n):
            if dp[mask][j] == INF:
                continue
            for k in range(n):
                if not mask >> k & 1:
                    nm = mask | 1 << k
                    dp[nm][k] = min(dp[nm][k], dp[mask][j] + dist[j][k])
    full = (1 << n) - 1
    return min(dp[full][j] + dist[j][0] for j in range(1, n))
''', '''
from itertools import permutations

def tsp(dist):
    n = len(dist)
    if n == 1:
        return 0
    best = float("inf")
    for p in permutations(range(1, n)):
        route = (0,) + p + (0,)
        best = min(best, sum(dist[route[i]][route[i + 1]] for i in range(n)))
    return best
''', "Held-Karp: the state is (set of visited cities, current city).",
    "1) dp[mask][j] = cheapest way to start at 0, visit exactly the cities in mask and stand at j. 2) Extend to an unvisited k: dp[mask ∪ {k}][k] = min(…, dp[mask][j] + dist[j][k]). 3) Close the tour: min over j of dp[all][j] + dist[j][0]. 4) O(2^n · n²) instead of O(n!).",
    "O(2^n · n²)", "O(2^n · n)",
    [([[0, 10, 15, 20], [10, 0, 35, 25], [15, 35, 0, 30], [20, 25, 30, 0]],), ([[0]],), ([[0, 5], [7, 0]],), ([[0, 1, 9], [9, 0, 1], [1, 9, 0]],)],
    lambda r, big: (lambda n: ([[0 if i == j else r.randint(1, 20) for j in range(n)] for i in range(n)],))(8 if big else r.randint(1, 6)),
    ["1 ≤ n ≤ 16"], PROD + ["Google", "Uber"]))

A(X("Count Numbers With a Given Digit Sum", "Advanced", "Digit DP", "count_digit_sum", "n: int; s: int", "int",
    "Return how many integers x with 0 ≤ x ≤ n have a decimal digit sum equal to `s`.",
    '''
from functools import lru_cache

def count_digit_sum(n, s):
    digits = list(map(int, str(n)))
    @lru_cache(maxsize=None)
    def go(pos, left, tight):
        if left < 0:
            return 0
        if pos == len(digits):
            return 1 if left == 0 else 0
        top = digits[pos] if tight else 9
        return sum(go(pos + 1, left - d, tight and d == top) for d in range(top + 1))
    return go(0, s, True)
''', '''
def count_digit_sum(n, s):
    return sum(1 for x in range(n + 1) if sum(map(int, str(x))) == s)
''', "Build the number digit by digit, tracking the remaining sum and whether you're still bounded by n's prefix.",
    "1) State: position, remaining digit sum, and 'tight' = the prefix so far equals n's prefix. 2) While tight, the next digit can go up to n's digit; otherwise up to 9. 3) Count completions with remaining sum 0. 4) There are only O(digits · s · 2) states, so even n = 10^18 is instant.",
    "O(digits · s · 10)", "O(digits · s)",
    [(20, 2), (100, 1), (0, 0), (1000, 27), (99999, 45)],
    lambda r, big: (100000 if big else r.randint(0, 5000), r.randint(0, 30)), ["0 ≤ n ≤ 10^18", "0 ≤ s ≤ 162"], PROD + ["Google"]))

A(X("Maximum Weight Independent Set in a Tree", "Advanced", "Tree DP", "max_independent_set", "n: int; edges: List[List[int]]; weight: List[int]", "int",
    "A tree has `n` nodes (0 … n−1) with non-negative weights. Choose a set of nodes, no two of which are joined by an edge, with the largest total weight. Return that total.",
    '''
def max_independent_set(n, edges, weight):
    adj = [[] for _ in range(n)]
    for u, v in edges:
        adj[u].append(v)
        adj[v].append(u)
    order, parent = [0], [-1] * n
    for x in order:                          # BFS order; process children before parents by reversing it
        for y in adj[x]:
            if y != parent[x]:
                parent[y] = x
                order.append(y)
    take = weight[:]
    skip = [0] * n
    for x in reversed(order):
        for y in adj[x]:
            if y != parent[x]:
                take[x] += skip[y]                  # x taken: children must be skipped
                skip[x] += max(take[y], skip[y])    # x skipped: each child free
    return max(take[0], skip[0])
''', '''
def max_independent_set(n, edges, weight):
    best = 0
    for mask in range(1 << n):
        if all(not (mask >> u & 1 and mask >> v & 1) for u, v in edges):
            best = max(best, sum(weight[i] for i in range(n) if mask >> i & 1))
    return best
''', "For every node compute two values: best of its subtree if it is taken, and if it is not.",
    "1) take[x] = weight[x] + Σ skip[child]. 2) skip[x] = Σ max(take[child], skip[child]). 3) Process nodes children-first (reverse BFS order avoids deep recursion). 4) Answer max(take[root], skip[root]).",
    "O(n)", "O(n)",
    [(5, [[0, 1], [0, 2], [1, 3], [1, 4]], [1, 5, 3, 4, 4]), (1, [], [7]), (3, [[0, 1], [1, 2]], [4, 1, 4]), (2, [[0, 1]], [2, 9])],
    lambda r, big: (lambda n: (n, [[r.randint(0, i - 1), i] for i in range(1, n)], rl(r, n, 0, 15)))(14 if big else r.randint(1, 10)),
    ["1 ≤ n ≤ 10^5", "0 ≤ weight[i] ≤ 10^4"], PROD + ["Google"]))

A(X("Partition to K Equal Sum Subsets", "Advanced", "Bitmask DP", "can_partition_k_subsets", "nums: List[int]; k: int", "bool",
    "Return True if the positive integers in `nums` can be divided into `k` non-empty groups with equal sums (every number used exactly once).",
    '''
def can_partition_k_subsets(nums, k):
    total = sum(nums)
    if total % k or max(nums) > total // k:
        return False
    target, n = total // k, len(nums)
    fill = [-1] * (1 << n)                 # fill[mask] = sum in the current (partly filled) group, or -1 if unreachable
    fill[0] = 0
    for mask in range(1 << n):
        if fill[mask] < 0:
            continue
        for i in range(n):
            if not mask >> i & 1 and fill[mask] + nums[i] <= target:
                fill[mask | 1 << i] = (fill[mask] + nums[i]) % target
    return fill[-1] == 0
''', '''
from itertools import product

def can_partition_k_subsets(nums, k):
    for assign in product(range(k), repeat=len(nums)):
        sums = [0] * k
        for x, g in zip(nums, assign):
            sums[g] += x
        if len(set(sums)) == 1 and all(g in assign for g in range(k)):
            return True
    return False
''', "Fill groups one at a time: the state is the set of used numbers; the current group's sum follows from it.",
    "1) The target per group is total / k (impossible if it isn't an integer or a number exceeds it). 2) Over subsets in increasing order, add an unused number if it doesn't overflow the current group; taking the sum modulo target starts a new group when one fills. 3) Every number used and the last group exactly full ⇒ True. O(2^n · n).",
    "O(2^n · n)", "O(2^n)",
    [([4, 3, 2, 3, 5, 2, 1], 4), ([1, 2, 3, 4], 3), ([2, 2, 2, 2], 2), ([5], 1)],
    lambda r, big: _kpart(r, big), ["1 ≤ k ≤ n ≤ 16", "1 ≤ nums[i] ≤ 10^4"], PROD + ["LinkedIn"]))


def _kpart(r, big):
    k = r.randint(1, 3)
    groups = []
    target = r.randint(3, 9)
    for _ in range(k):                        # build a solvable instance, then sometimes perturb it
        left, g = target, []
        while left:
            x = r.randint(1, left)
            g.append(x)
            left -= x
        groups += g
    nums = groups[:8 if big else 7]
    if len(nums) < len(groups) or r.random() < 0.3:
        nums[r.randrange(len(nums))] += 1
    r.shuffle(nums)
    return nums, k


A(X("Cherry Pickup With Two Robots", "Advanced", "Multi-agent grid DP", "cherry_pickup_two", "grid: List[List[int]]", "int",
    "grid[i][j] is the number of cherries in a cell. Robot A starts at the top-left cell and robot B at the top-right cell. Each step both move to the next row, to the column left, same or right (staying inside the grid). Each robot collects the cherries of the cells it passes; if both are in the same cell, its cherries count once. Return the most cherries they can collect by the bottom row.",
    '''
def cherry_pickup_two(grid):
    R, C = len(grid), len(grid[0])
    NEG = float("-inf")
    dp = [[NEG] * C for _ in range(C)]           # dp[a][b]: best total with robots in columns a and b
    dp[0][C - 1] = grid[0][0] + (grid[0][C - 1] if C > 1 else 0)
    for i in range(1, R):
        nxt = [[NEG] * C for _ in range(C)]
        for a in range(C):
            for b in range(C):
                if dp[a][b] == NEG:
                    continue
                for na in (a - 1, a, a + 1):
                    for nb in (b - 1, b, b + 1):
                        if 0 <= na < C and 0 <= nb < C:
                            gain = grid[i][na] + (grid[i][nb] if na != nb else 0)
                            nxt[na][nb] = max(nxt[na][nb], dp[a][b] + gain)
        dp = nxt
    return max(max(row) for row in dp)
''', '''
from itertools import product

def cherry_pickup_two(grid):
    R, C = len(grid), len(grid[0])
    best = 0
    for moves in product(product((-1, 0, 1), repeat=2), repeat=R - 1):
        a, b = 0, C - 1
        total = grid[0][a] + (grid[0][b] if a != b else 0)
        ok = True
        for i, (da, db) in enumerate(moves, start=1):
            a, b = a + da, b + db
            if not (0 <= a < C and 0 <= b < C):
                ok = False
                break
            total += grid[i][a] + (grid[i][b] if a != b else 0)
        if ok:
            best = max(best, total)
    return best
''', "Move both robots together row by row; the state is just the pair of columns.",
    "1) Both robots are always on the same row, so the state is (column of A, column of B). 2) From each state try the 3 × 3 move combinations. 3) Add the new cells' cherries, counting a shared cell once. 4) O(R · C² · 9).",
    "O(R·C²)", "O(C²)",
    [([[3, 1, 1], [2, 5, 1], [1, 5, 5], [2, 1, 1]],), ([[1, 0, 0, 0, 0, 0, 1], [2, 0, 0, 0, 0, 3, 0], [2, 0, 9, 0, 0, 0, 0], [0, 3, 0, 5, 4, 0, 0], [1, 0, 2, 3, 0, 0, 6]],), ([[5]],)],
    lambda r, big: ([rl(r, c, 0, 9) for c in [5 if big else r.randint(1, 4)] for _ in range(5 if big else r.randint(1, 4))],),
    ["1 ≤ rows, cols ≤ 70"], PROD + ["Google"]))

A(X("Count Distinct Subsequences", "Advanced", "String DP", "distinct_subseq_ii", "s: str", "int",
    "Return the number of distinct non-empty subsequences of `s` (as strings, so equal strings count once), modulo 10^9 + 7.",
    '''
def distinct_subseq_ii(s):
    MOD = 10 ** 9 + 7
    ending = {}                        # ending[c] = distinct subsequences that end with character c
    for c in s:
        # every distinct subsequence so far (plus the empty one) extended by c; this replaces the old count for c
        ending[c] = (sum(ending.values()) + 1) % MOD
    return sum(ending.values()) % MOD
''', '''
def distinct_subseq_ii(s):
    n = len(s)
    seen = set()
    for mask in range(1, 1 << n):
        seen.add("".join(s[i] for i in range(n) if mask >> i & 1))
    return len(seen) % (10 ** 9 + 7)
''', "Group distinct subsequences by their last character; a new c re-creates every subsequence ending in c.",
    "1) Keep ending[c] for each character. 2) Reading c, the distinct subsequences ending in c are all distinct subsequences so far (and the empty one) with c appended — this set already contains the old ones ending in c, so assign, don't add. 3) The answer is the sum over characters.",
    "O(n · alphabet)", "O(alphabet)",
    [("abc",), ("aba",), ("aaa",), ("a",)],
    lambda r, big: ("".join(r.choice("abc") for _ in range(14 if big else r.randint(1, 10))),), ["1 ≤ len(s) ≤ 2000"], PROD + ["Google"]))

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
FAMILIES = [Fam(f"dp-{d.lower()}", variants=[v for v in ALL if v["diff"] == d], topic=T) for d in ("Hard", "Advanced")]
FAMILIES = [f for f in FAMILIES if f]
