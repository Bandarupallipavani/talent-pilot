"""Greedy: the classic interview greedy problems, one idea per problem, each with an exhaustive / DP oracle."""
from _fam import Fam

T = "Greedy"
SVC = ["TCS", "Infosys", "Wipro", "Accenture", "Cognizant"]
PROD = ["Amazon", "Microsoft", "Google", "Flipkart", "Adobe"]
FIN = ["Goldman Sachs", "Morgan Stanley", "D. E. Shaw", "Amazon", "Uber"]


def pp(s):
    """'a: List[int], k: int' -> [('a', 'List[int]'), ('k', 'int')]"""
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


def ivs(r, n, lo=0, hi=30, ln=(1, 8)):
    out = []
    for _ in range(n):
        s = r.randint(lo, hi)
        out.append([s, s + r.randint(*ln)])
    return out


ALL = []
A = ALL.append

# ====================================================================== Basic
A(X("Assign Cookies", "Basic", "Sorting greedy", "assign_cookies", "greed: List[int]; sizes: List[int]", "int",
    "Child i is happy only with a cookie whose size is at least `greed[i]`. Each child gets at most one cookie and each cookie goes to at most one child. Return the maximum number of happy children.",
    '''
def assign_cookies(greed, sizes):
    greed, sizes = sorted(greed), sorted(sizes)
    child = 0                      # least greedy child still waiting
    for s in sizes:
        if child < len(greed) and s >= greed[child]:
            child += 1
    return child
''', '''
def assign_cookies(greed, sizes):
    match = [-1] * len(sizes)      # maximum bipartite matching (Kuhn)
    def place(i, seen):
        for j, s in enumerate(sizes):
            if s >= greed[i] and not seen[j]:
                seen[j] = True
                if match[j] == -1 or place(match[j], seen):
                    match[j] = i
                    return True
        return False
    return sum(place(i, [False] * len(sizes)) for i in range(len(greed)))
''', "Sort both lists. A cookie that can't satisfy the least greedy child can't satisfy anyone.",
    "1) Sort the greed factors and the cookie sizes. 2) Walk the cookies from smallest to largest, keeping a pointer to the least greedy child who is still unhappy. 3) If the current cookie is big enough for that child, hand it over and move the pointer; otherwise the cookie is too small for every remaining child, so throw it away. 4) The pointer position is the answer. Giving the smallest sufficient cookie to the least greedy child keeps the bigger cookies free for greedier children, so this is never worse than any other assignment.",
    "O(n log n + m log m)", "O(1) besides sorting",
    [([1, 2, 3], [1, 1]), ([1, 2], [1, 2, 3]), ([], [5]), ([4], []), ([5, 5], [4, 4, 6]), ([1, 1, 1], [1, 1, 1])],
    lambda r, big: (rl(r, 120 if big else r.randint(0, 8), 1, 20), rl(r, 120 if big else r.randint(0, 8), 1, 20)),
    ["0 <= len(greed), len(sizes) <= 3 * 10^4", "1 <= greed[i], sizes[j] <= 2^31 − 1"], SVC + PROD[:2]))

A(X("Lemonade Change", "Basic", "Exchange argument", "lemonade_change", "bills: List[int]", "bool",
    "A lemonade costs ₹5. Customers arrive in order and each pays with one note of ₹5, ₹10 or ₹20 (`bills[i]`). You start with no money and must give exact change to every customer. Return True if you can serve everyone.",
    '''
def lemonade_change(bills):
    fives = tens = 0
    for b in bills:
        if b == 5:
            fives += 1
        elif b == 10:
            if fives == 0:
                return False
            fives -= 1
            tens += 1
        else:                      # ₹20: change of ₹15
            if tens and fives:
                tens -= 1
                fives -= 1
            elif fives >= 3:
                fives -= 3
            else:
                return False
    return True
''', '''
def lemonade_change(bills):
    states = {(0, 0)}              # every reachable (fives, tens) wallet
    for b in bills:
        nxt = set()
        for f, t in states:
            if b == 5:
                nxt.add((f + 1, t))
            elif b == 10:
                if f:
                    nxt.add((f - 1, t + 1))
            else:
                if f and t:
                    nxt.add((f - 1, t - 1))
                if f >= 3:
                    nxt.add((f - 3, t))
        states = nxt
    return bool(states)
''', "When a ₹20 comes in, return ₹10 + ₹5 if you can — ₹5 notes are more useful later.",
    "1) Keep counts of the ₹5 and ₹10 notes in the drawer (₹20 notes are never useful as change). 2) ₹5: just keep it. ₹10: you must return one ₹5. 3) ₹20: you must return ₹15 — either ₹10 + ₹5 or three ₹5. Prefer ₹10 + ₹5: a ₹5 can make change for both ₹10 and ₹20 customers, a ₹10 only for ₹20 customers, so keeping ₹5 notes is never worse. 4) If the needed notes aren't there, return False.",
    "O(n)", "O(1)",
    [([5, 5, 5, 10, 20],), ([5, 5, 10, 10, 20],), ([10],), ([],), ([5, 5, 5, 20],), ([5, 10, 5, 20],)],
    lambda r, big: ([r.choice([5, 5, 5, 10, 10, 20]) for _ in range(120 if big else r.randint(0, 10))],),
    ["0 <= len(bills) <= 10^5", "bills[i] is 5, 10 or 20"], SVC + ["Amazon"]))

A(X("Maximum Units on a Truck", "Basic", "Sorting greedy", "maximum_units", "box_types: List[List[int]]; truck_size: int", "int",
    "`box_types[i] = [count, units]` means there are `count` boxes that each hold `units` units. The truck can carry at most `truck_size` boxes. Return the maximum total number of units it can carry.",
    '''
def maximum_units(box_types, truck_size):
    total = 0
    for count, units in sorted(box_types, key=lambda b: -b[1]):
        take = min(count, truck_size)
        total += take * units
        truck_size -= take
        if truck_size == 0:
            break
    return total
''', '''
def maximum_units(box_types, truck_size):
    best = [0] * (truck_size + 1)              # bounded knapsack over number of boxes
    for count, units in box_types:
        new = best[:]
        for cap in range(truck_size + 1):
            for k in range(1, min(count, cap) + 1):
                new[cap] = max(new[cap], best[cap - k] + k * units)
        best = new
    return best[truck_size]
''', "Every box costs the same (one slot), so load the boxes with the most units first.",
    "1) Every box uses exactly one slot of the truck, so a box's value is simply its units. 2) Sort the box types by units per box, largest first. 3) Take as many boxes as possible from each type in that order until the truck is full. Swapping any loaded box for a better unloaded one can only increase the total, so the greedy load is optimal.",
    "O(n log n)", "O(1) besides sorting",
    [([[1, 3], [2, 2], [3, 1]], 4), ([[5, 10], [2, 5], [4, 7], [3, 9]], 10), ([[2, 4]], 0), ([], 5), ([[1, 1]], 5)],
    lambda r, big: ([[r.randint(1, 10), r.randint(1, 20)] for _ in range(40 if big else r.randint(0, 6))], r.randint(0, 200 if big else 25)),
    ["0 <= len(box_types) <= 1000", "1 <= count, units <= 1000", "0 <= truck_size <= 10^6"], ["Amazon", "Flipkart", "TCS"]))

A(X("Fewest Indian Currency Notes", "Basic", "Sorting greedy", "fewest_notes", "amount: int", "int",
    "Indian currency has notes and coins of ₹1, ₹2, ₹5, ₹10, ₹20, ₹50, ₹100, ₹200, ₹500 and ₹2000, in unlimited supply. Return the minimum number of notes/coins that add up exactly to `amount`.",
    '''
def fewest_notes(amount):
    count = 0
    for d in (2000, 500, 200, 100, 50, 20, 10, 5, 2, 1):
        count += amount // d
        amount %= d
    return count
''', '''
def fewest_notes(amount):
    INF = float('inf')
    best = [0] + [INF] * amount               # coin-change DP
    for x in range(1, amount + 1):
        for d in (1, 2, 5, 10, 20, 50, 100, 200, 500, 2000):
            if d <= x and best[x - d] + 1 < best[x]:
                best[x] = best[x - d] + 1
    return best[amount]
''', "For this denomination system, always taking the largest note that fits is optimal.",
    "1) Go through the denominations from largest to smallest. 2) Use as many of the current note as fit (amount // d) and continue with the remainder (amount % d). 3) This works because the Indian system is 'canonical': each denomination is at least about double the previous one, so replacing a large note by smaller ones never reduces the count. (Greedy is NOT optimal for arbitrary coin sets such as {1, 3, 4} — there you need dynamic programming.)",
    "O(number of denominations)", "O(1)",
    [(0,), (1,), (2780,), (7,), (99,), (4000,)],
    lambda r, big: (r.randint(20000, 30000) if big else r.randint(0, 3000),),
    ["0 <= amount <= 10^9"], SVC))

A(X("Buy Candies With Every Third Free", "Basic", "Sorting greedy", "min_candy_cost", "cost: List[int]", "int",
    "A shop runs an offer: whenever you buy two candies you may take a third candy for free, as long as its price is at most the cheaper of the two you paid for. Return the minimum total amount needed to get all the candies.",
    '''
def min_candy_cost(cost):
    total = 0
    for i, c in enumerate(sorted(cost, reverse=True)):
        if i % 3 != 2:             # every third candy (in descending order) is free
            total += c
    return total
''', '''
def min_candy_cost(cost):
    from functools import lru_cache
    @lru_cache(maxsize=None)
    def go(rest):                  # rest is sorted descending; rest[0] must be paid for
        if not rest:
            return 0
        x, others = rest[0], rest[1:]
        best = x + go(others)                        # buy x alone
        for i in range(len(others)):
            y = others[i]
            rem = others[:i] + others[i + 1:]
            best = min(best, x + y + go(rem))        # buy x and y
            for j in range(len(rem)):
                if rem[j] <= y:                      # take rem[j] free with them
                    best = min(best, x + y + go(rem[:j] + rem[j + 1:]))
        return best
    return go(tuple(sorted(cost, reverse=True)))
''', "Sort prices from high to low; pay for two, get the next one free.",
    "1) The free candy in a group can cost at most the cheaper paid candy, so the best you can hope for is to make the most expensive possible candies free. 2) Sort the prices in descending order. 3) Pay for the 1st and 2nd, take the 3rd free, pay for the 4th and 5th, take the 6th free, and so on. 4) Any other grouping makes a cheaper candy free in at least one group, which never helps.",
    "O(n log n)", "O(1) besides sorting",
    [([1, 2, 3],), ([6, 5, 7, 9, 2, 2],), ([5, 5],), ([4],), ([3, 3, 3, 3],)],
    lambda r, big: (rl(r, 10 if big else r.randint(1, 7), 1, 30),),
    ["1 <= len(cost) <= 100", "1 <= cost[i] <= 100"], ["Amazon", "Flipkart", "Infosys"]))

A(X("Stock Trading With Unlimited Transactions", "Basic", "Exchange argument", "max_profit_unlimited", "prices: List[int]", "int",
    "`prices[i]` is a stock's price on day i. You may buy and sell as many times as you like, but you can hold at most one share at a time (you may sell and buy again on the same day). Return the maximum total profit.",
    '''
def max_profit_unlimited(prices):
    profit = 0
    for i in range(1, len(prices)):
        if prices[i] > prices[i - 1]:
            profit += prices[i] - prices[i - 1]   # collect every upward step
    return profit
''', '''
def max_profit_unlimited(prices):
    cash, hold = 0, float('-inf')            # DP over (no share, holding a share)
    for p in prices:
        cash, hold = max(cash, hold + p), max(hold, cash - p)
    return cash
''', "Any profitable trade from day i to day j equals the sum of the day-to-day rises in between.",
    "1) A trade bought on day i and sold on day j earns prices[j] − prices[i], which equals the sum of the daily changes between them. 2) Splitting it into one-day trades keeps all the rises and lets you skip the falls, so it is never worse. 3) Therefore the answer is the sum of every positive daily change prices[i] − prices[i−1].",
    "O(n)", "O(1)",
    [([7, 1, 5, 3, 6, 4],), ([1, 2, 3, 4, 5],), ([7, 6, 4, 3, 1],), ([5],), ([2, 2, 2],)],
    lambda r, big: (rl(r, 1000 if big else r.randint(1, 12), 0, 50),),
    ["1 <= len(prices) <= 3 * 10^4", "0 <= prices[i] <= 10^4"], PROD + FIN[:2]))

A(X("Can Place Flowers", "Basic", "Exchange argument", "can_place_flowers", "bed: List[int]; n: int", "bool",
    "`bed` is a row of plots: 1 means a flower is planted, 0 means empty; no two existing flowers are adjacent. Flowers may not be planted in adjacent plots. Return True if `n` new flowers can be planted.",
    '''
def can_place_flowers(bed, n):
    bed = bed[:]
    for i in range(len(bed)):
        if bed[i] == 0 and (i == 0 or bed[i - 1] == 0) and (i == len(bed) - 1 or bed[i + 1] == 0):
            bed[i] = 1             # plant as early as possible
            n -= 1
    return n <= 0
''', '''
def can_place_flowers(bed, n):
    NEG = float('-inf')            # DP: most new flowers from plot i on
    m = len(bed)
    best = {}
    def go(i, prev_filled):
        if i == m:
            return 0
        key = (i, prev_filled)
        if key in best:
            return best[key]
        res = NEG
        nxt_flower = i + 1 < m and bed[i + 1] == 1
        if bed[i] == 1:
            res = go(i + 1, True)
        else:
            res = go(i + 1, False)
            if not prev_filled and not nxt_flower:
                res = max(res, 1 + go(i + 1, True))
        best[key] = res
        return res
    return go(0, False) >= n
''', "Plant in the leftmost free spot whenever you can — waiting never creates more room.",
    "1) Scan the plots from left to right. 2) A plot can take a flower if it is empty and both neighbours are empty (missing neighbours at the ends count as empty). 3) Plant there immediately and count it. Planting at the earliest possible plot only blocks plots to its right that the later choice would have blocked anyway, so the greedy count is the maximum. 4) Return whether the count reaches n.",
    "O(len(bed))", "O(1) (O(len) here for the copy)",
    [([1, 0, 0, 0, 1], 1), ([1, 0, 0, 0, 1], 2), ([0], 1), ([0, 0, 1, 0, 0], 2), ([1], 0), ([0, 1, 0], 1)],
    lambda r, big: (lambda b: (b, r.randint(0, len(b) // 2 + 1)))(_bed(r, 300 if big else r.randint(1, 12))),
    ["1 <= len(bed) <= 2 * 10^4", "0 <= n <= len(bed)"], ["Amazon", "Microsoft", "TCS"]))


def _bed(r, n):
    b = []
    for i in range(n):
        b.append(1 if (not b or b[-1] == 0) and r.random() < 0.3 else 0)
    return b


A(X("Minimum Start Value for a Positive Running Sum", "Basic", "Running minimum", "min_start_value", "nums: List[int]", "int",
    "Choose a positive integer `start`, then add the elements of `nums` to it one by one from left to right. Return the smallest `start` for which the running total is never less than 1.",
    '''
def min_start_value(nums):
    running = lowest = 0
    for x in nums:
        running += x
        lowest = min(lowest, running)      # lowest prefix sum seen so far
    return 1 - lowest
''', '''
def min_start_value(nums):
    start = 1
    while True:
        total, ok = start, True
        for x in nums:
            total += x
            if total < 1:
                ok = False
                break
        if ok:
            return start
        start += 1
''', "Only the lowest prefix sum matters.",
    "1) With start value s, the running totals are s + prefix[i]. 2) They all stay ≥ 1 exactly when s + (lowest prefix sum) ≥ 1. 3) So track the minimum prefix sum in one pass (treat the empty prefix as 0, since s itself must be ≥ 1) and return 1 − minimum.",
    "O(n)", "O(1)",
    [([-3, 2, -3, 4, 2],), ([1, 2],), ([1, -2, -3],), ([0],), ([-1],)],
    lambda r, big: (rl(r, 200 if big else r.randint(1, 10), -10, 10),),
    ["1 <= len(nums) <= 10^5", "-100 <= nums[i] <= 100"], SVC))

A(X("Frog Crossing With a Maximum Hop", "Basic", "Reach tracking", "min_hops", "stones: List[int]; k: int", "int",
    "`stones` holds the positions of stones in a river in strictly increasing order. A frog sits on the first stone and can hop forward at most `k` units, landing only on stones. Return the minimum number of hops to reach the last stone, or -1 if it is impossible.",
    '''
def min_hops(stones, k):
    hops, i, n = 0, 0, len(stones)
    while i < n - 1:
        j = i
        while j + 1 < n and stones[j + 1] - stones[i] <= k:
            j += 1                 # furthest stone within reach
        if j == i:
            return -1
        i = j
        hops += 1
    return hops
''', '''
def min_hops(stones, k):
    from collections import deque
    dist = {0: 0}
    q = deque([0])
    while q:
        i = q.popleft()
        for j in range(i + 1, len(stones)):
            if stones[j] - stones[i] <= k and j not in dist:
                dist[j] = dist[i] + 1
                q.append(j)
    return dist.get(len(stones) - 1, -1)
''', "From each stone, hop to the furthest stone you can reach.",
    "1) Stand on the current stone and look at every stone within k units ahead. 2) Hop to the furthest one: any stone a shorter hop could reach, the furthest stone can reach too (its reach extends further), so going furthest never costs extra hops. 3) If no stone is within reach, return -1. 4) Count hops until you stand on the last stone.",
    "O(n)", "O(1)",
    [([0, 2, 3, 5, 8], 3), ([0, 4], 3), ([5], 2), ([0, 1, 2, 3], 10), ([0, 3, 6, 9], 3)],
    lambda r, big: (sorted(r.sample(range(0, 3000 if big else 40), 300 if big else r.randint(1, 10))), r.randint(1, 20 if big else 8)),
    ["1 <= len(stones) <= 10^5", "1 <= k <= 10^9"], SVC + ["Amazon"]))

A(X("Split a Balanced L/R String Into the Most Pieces", "Basic", "Exchange argument", "max_balanced_pieces", "s: str", "int",
    "`s` contains only 'L' and 'R', with equally many of each. Cut it into the largest possible number of contiguous pieces such that every piece also has equally many 'L' and 'R'. Return that number.",
    '''
def max_balanced_pieces(s):
    balance = pieces = 0
    for c in s:
        balance += 1 if c == 'L' else -1
        if balance == 0:           # cut as soon as the piece is balanced
            pieces += 1
    return pieces
''', '''
def max_balanced_pieces(s):
    n = len(s)
    pre = [0]
    for c in s:
        pre.append(pre[-1] + (1 if c == 'L' else -1))
    best = [0] + [-1] * n          # best[i]: most pieces for s[:i]
    for i in range(1, n + 1):
        for j in range(i):
            if best[j] >= 0 and pre[i] == pre[j]:
                best[i] = max(best[i], best[j] + 1)
    return best[n]
''', "Cut the moment the running L/R balance returns to zero.",
    "1) Keep a running balance: +1 for 'L', −1 for 'R'. 2) A piece s[j..i] is balanced exactly when the balance before j equals the balance after i. 3) Whenever the balance hits 0, cut there: a balanced prefix that is cut off early leaves the rest still balanced, so cutting early never removes options. 4) The number of times the balance returns to 0 is the answer.",
    "O(n)", "O(1)",
    [("RLRRLLRLRL",), ("RLLLLRRRLR",), ("LLLLRRRR",), ("",), ("LR",)],
    lambda r, big: (_lr(r, 150 if big else r.randint(0, 6)),),
    ["0 <= len(s) <= 1000", "s is balanced"], SVC + ["Amazon"]))


def _lr(r, m):
    a = list("L" * m + "R" * m)
    r.shuffle(a)
    return "".join(a)


# ====================================================================== Easy
A(X("Activity Selection", "Easy", "Interval scheduling", "max_activities", "start: List[int]; finish: List[int]", "int",
    "Activity i runs from `start[i]` to `finish[i]` (start < finish). One person can do only one activity at a time, but may begin an activity at the exact moment the previous one finishes. Return the maximum number of activities the person can do.",
    '''
def max_activities(start, finish):
    count, free_at = 0, float('-inf')
    for s, f in sorted(zip(start, finish), key=lambda p: p[1]):
        if s >= free_at:           # compatible with everything chosen so far
            count += 1
            free_at = f
    return count
''', '''
def max_activities(start, finish):
    acts = sorted(zip(start, finish), key=lambda p: p[1])
    best = []                      # best[i]: longest compatible chain ending with activity i
    for i, (s, f) in enumerate(acts):
        b = 1
        for j in range(i):
            if acts[j][1] <= s:
                b = max(b, best[j] + 1)
        best.append(b)
    return max(best, default=0)
''', "Always pick the activity that finishes first — it leaves the most time for the rest.",
    "1) Sort the activities by finishing time. 2) Keep the time at which the person becomes free (initially −∞). 3) Take each activity whose start is ≥ that time and move the free time to its finish. 4) Exchange argument: in any optimal plan, replace its first activity by the one that finishes earliest — nothing else is disturbed — and repeat on the remaining time, so the greedy plan is just as long.",
    "O(n log n)", "O(n) for the sorted pairs",
    [([1, 3, 0, 5, 8, 5], [2, 4, 6, 7, 9, 9]), ([10, 12, 20], [20, 25, 30]), ([], []), ([1], [2]), ([1, 1, 1], [5, 5, 5])],
    lambda r, big: (lambda iv: ([a for a, _ in iv], [b for _, b in iv]))(ivs(r, 400 if big else r.randint(0, 10), 0, 300 if big else 30, (1, 10))),
    ["0 <= n <= 10^5", "0 <= start[i] < finish[i] <= 10^9"], SVC + PROD[:3]))

A(X("Seat Students With the Fewest Moves", "Easy", "Sorting greedy", "min_moves_to_seat", "seats: List[int]; students: List[int]", "int",
    "There are n seats and n students on a line. `seats[i]` is the position of seat i and `students[j]` the position of student j (several may share a position). Moving one student by one unit costs 1 move. Return the minimum total number of moves so that every student sits in a different seat.",
    '''
def min_moves_to_seat(seats, students):
    # the k-th smallest student takes the k-th smallest seat
    return sum(abs(a - b) for a, b in zip(sorted(seats), sorted(students)))
''', '''
def min_moves_to_seat(seats, students):
    from itertools import permutations
    return min((sum(abs(s - t) for s, t in zip(p, students)) for p in permutations(seats)), default=0)
''', "Sort both lists and match them in order.",
    "1) Picture two students a ≤ b and two seats x ≤ y. Sending a→x and b→y never costs more than the crossed assignment a→y, b→x (draw the four points on a line to see it). 2) So any assignment with a crossing can be uncrossed without getting worse. 3) The assignment with no crossings at all matches the k-th smallest student to the k-th smallest seat. 4) Sort both arrays and add up |seat − student| position by position.",
    "O(n log n)", "O(1) besides sorting",
    [([3, 1, 5], [2, 7, 4]), ([4, 1, 5, 9], [1, 3, 2, 6]), ([2, 2, 6, 6], [1, 3, 2, 6]), ([5], [5]), ([], [])],
    lambda r, big: (lambda n: (rl(r, n, 1, 30), rl(r, n, 1, 30)))(7 if big else r.randint(0, 6)),
    ["0 <= n <= 100", "1 <= seats[i], students[j] <= 100"], SVC + ["Amazon"]))

A(X("Two City Scheduling", "Easy", "Exchange argument", "two_city_cost", "costs: List[List[int]]", "int",
    "A company is flying 2n people to interviews. `costs[i] = [a, b]` is the cost of flying person i to city A or city B. Exactly n people must go to each city. Return the minimum total cost.",
    '''
def two_city_cost(costs):
    order = sorted(costs, key=lambda c: c[0] - c[1])   # most 'A-friendly' first
    n = len(costs) // 2
    return sum(a for a, _ in order[:n]) + sum(b for _, b in order[n:])
''', '''
def two_city_cost(costs):
    n = len(costs) // 2
    INF = float('inf')
    dp = [0] + [INF] * n           # dp[j]: min cost so far with j people sent to A
    for i, (a, b) in enumerate(costs):
        nxt = [INF] * (n + 1)
        for j in range(n + 1):
            if dp[j] == INF:
                continue
            if j < n:
                nxt[j + 1] = min(nxt[j + 1], dp[j] + a)
            if i - j < n:
                nxt[j] = min(nxt[j], dp[j] + b)
        dp = nxt
    return dp[n]
''', "Imagine everyone goes to B first. Sending person i to A instead changes the cost by a − b.",
    "1) Start from the plan 'everyone flies to B', costing Σb. 2) Moving person i to A changes the total by a_i − b_i. 3) We must move exactly n people, so move the n people with the smallest a_i − b_i. 4) Equivalently: sort by a − b, send the first half to A and the second half to B. Swapping any A/B pair that breaks this order can only raise the cost.",
    "O(n log n)", "O(n)",
    [([[10, 20], [30, 200], [400, 50], [30, 20]],), ([],), ([[1, 2], [3, 1]],), ([[5, 5], [5, 5]],), ([[259, 770], [448, 54], [926, 667], [184, 139], [840, 118], [577, 469]],)],
    lambda r, big: ([[r.randint(1, 100), r.randint(1, 100)] for _ in range(2 * (150 if big else r.randint(0, 5)))],),
    ["0 <= n <= 100", "1 <= a, b <= 1000"], ["Bloomberg", "Amazon", "Microsoft"]))

A(X("Chocolate Distribution", "Easy", "Sorting greedy", "chocolate_distribution", "packets: List[int]; m: int", "int",
    "`packets[i]` is the number of chocolates in packet i. Give exactly one packet to each of `m` students so that the difference between the largest and the smallest packet handed out is as small as possible. Return that difference.",
    '''
def chocolate_distribution(packets, m):
    a = sorted(packets)
    return min(a[i + m - 1] - a[i] for i in range(len(a) - m + 1))
''', '''
def chocolate_distribution(packets, m):
    best = None
    for lo in packets:
        for hi in packets:
            if hi >= lo and sum(1 for x in packets if lo <= x <= hi) >= m:
                if best is None or hi - lo < best:
                    best = hi - lo
    return best
''', "After sorting, the best choice is always m consecutive packets.",
    "1) Sort the packets. 2) If a chosen set skips a packet whose size lies between its smallest and largest, swapping that packet in never increases the spread — so some optimal choice is m consecutive packets in sorted order. 3) Slide a window of size m and take the minimum of a[i + m − 1] − a[i].",
    "O(n log n)", "O(1) besides sorting",
    [([7, 3, 2, 4, 9, 12, 56], 3), ([3, 4, 1, 9, 56, 7, 9, 12], 5), ([5], 1), ([1, 1, 1], 2), ([10, 1], 2)],
    lambda r, big: (lambda a: (a, r.randint(1, len(a))))(rl(r, 70 if big else r.randint(1, 10), 1, 60)),
    ["1 <= m <= len(packets) <= 10^5", "0 <= packets[i] <= 10^9"], SVC + ["Flipkart"]))

A(X("Two Numbers From Digits With Minimum Sum", "Easy", "Sorting greedy", "min_sum_two_numbers", "digits: List[int]", "int",
    "Use every digit in `digits` exactly once to form two non-negative numbers (leading zeros are allowed; a number may be empty, meaning 0). Return the minimum possible sum of the two numbers.",
    '''
def min_sum_two_numbers(digits):
    a = b = 0
    for i, d in enumerate(sorted(digits)):
        if i % 2 == 0:             # deal the digits alternately, smallest first
            a = a * 10 + d
        else:
            b = b * 10 + d
    return a + b
''', '''
def min_sum_two_numbers(digits):
    n = len(digits)
    def smallest(ds):
        v = 0
        for d in sorted(ds):
            v = v * 10 + d
        return v
    return min(smallest([digits[i] for i in range(n) if m >> i & 1]) +
               smallest([digits[i] for i in range(n) if not m >> i & 1]) for m in range(1 << n))
''', "Keep both numbers as short as possible and put small digits in the high positions.",
    "1) The sum is smallest when both numbers have about the same number of digits (n/2 each, rounded), because every extra digit multiplies the leading digit by 10. 2) Within that shape, larger place values should get smaller digits. 3) Sort the digits and deal them alternately to the two numbers: the two smallest become the leading digits, the next two the second digits, and so on. 4) Return the sum.",
    "O(n log n)", "O(1)",
    [([6, 8, 4, 5, 2, 3],), ([5, 3, 0, 7, 4],), ([9],), ([0, 0],), ([1, 2],)],
    lambda r, big: (rl(r, 14 if big else r.randint(1, 8), 0, 9),),
    ["1 <= len(digits) <= 30", "0 <= digits[i] <= 9"], ["Amazon", "Paytm", "Infosys"]))

A(X("Largest Number With Given Digit Count and Digit Sum", "Easy", "Exchange argument", "largest_with_digit_sum", "n: int; s: int", "str",
    "Return the largest n-digit number (no leading zero; the single number 0 counts as a 1-digit number) whose digits add up to `s`, as a string. Return \"-1\" if no such number exists.",
    '''
def largest_with_digit_sum(n, s):
    if s == 0:
        return "0" if n == 1 else "-1"
    if s > 9 * n:
        return "-1"
    out = []
    for _ in range(n):
        d = min(9, s)              # make the current (most significant) digit as big as possible
        out.append(str(d))
        s -= d
    return "".join(out)
''', '''
def largest_with_digit_sum(n, s):
    lo = 0 if n == 1 else 10 ** (n - 1)
    for x in range(10 ** n - 1, lo - 1, -1):
        if sum(map(int, str(x))) == s:
            return str(x)
    return "-1"
''', "Fill digits from the left with 9s while the sum allows.",
    "1) If s = 0 only the number 0 works (so n must be 1); if s > 9n it is impossible. 2) Comparing two n-digit numbers, the first differing digit decides, so maximise digits from the left. 3) Put min(9, remaining sum) in each position from left to right; the leftover zeros go at the end. 4) Since s ≥ 1, the first digit is non-zero.",
    "O(n)", "O(n) for the output",
    [(2, 9), (3, 20), (1, 0), (2, 0), (2, 19), (3, 27)],
    lambda r, big: (lambda n: (n, r.randint(0, 9 * n + 3)))(5 if big else r.randint(1, 4)),
    ["1 <= n <= 10^4", "0 <= s <= 10^5"], ["Amazon", "Samsung", "Infosys"]))

A(X("Smallest Number With Given Digit Count and Digit Sum", "Easy", "Exchange argument", "smallest_with_digit_sum", "n: int; s: int", "str",
    "Return the smallest n-digit number (no leading zero; the single number 0 counts as a 1-digit number) whose digits add up to `s`, as a string. Return \"-1\" if no such number exists.",
    '''
def smallest_with_digit_sum(n, s):
    if s == 0:
        return "0" if n == 1 else "-1"
    if s > 9 * n:
        return "-1"
    digits = [0] * n
    s -= 1                         # reserve 1 so the leading digit is non-zero
    for i in range(n - 1, 0, -1):  # pile the rest onto the least significant digits
        d = min(9, s)
        digits[i] = d
        s -= d
    digits[0] = s + 1
    return "".join(map(str, digits))
''', '''
def smallest_with_digit_sum(n, s):
    lo = 0 if n == 1 else 10 ** (n - 1)
    for x in range(lo, 10 ** n):
        if sum(map(int, str(x))) == s:
            return str(x)
    return "-1"
''', "Fill from the right with 9s, but keep at least 1 for the leading digit.",
    "1) Handle the impossible cases: s = 0 needs n = 1, and s > 9n can't be reached. 2) To make the number small, the leading digit should be as small as possible, then the next, and so on. 3) The leading digit must be at least 1, so reserve 1 for it. 4) Put the remaining sum into the digits from the rightmost one, 9 at a time; whatever is left (plus the reserved 1) becomes the leading digit.",
    "O(n)", "O(n) for the output",
    [(2, 9), (3, 20), (1, 0), (3, 0), (1, 10), (4, 1)],
    lambda r, big: (lambda n: (n, r.randint(0, 9 * n + 3)))(5 if big else r.randint(1, 4)),
    ["1 <= n <= 10^4", "0 <= s <= 10^5"], ["Amazon", "Samsung", "Wipro"]))

A(X("Minimum Moves to Clear a Row of X Marks", "Easy", "Reach tracking", "min_moves_convert", "s: str", "int",
    "`s` (length at least 3) contains only 'X' and 'O'. One move picks three consecutive characters and turns all of them into 'O'. Return the minimum number of moves to make every character 'O'.",
    '''
def min_moves_convert(s):
    moves, i = 0, 0
    while i < len(s):
        if s[i] == 'X':
            moves += 1             # this move covers i, i + 1, i + 2
            i += 3
        else:
            i += 1
    return moves
''', '''
def min_moves_convert(s):
    from collections import deque
    n = len(s)
    start = sum(1 << i for i, c in enumerate(s) if c == 'X')
    dist = {start: 0}
    q = deque([start])
    while q:
        m = q.popleft()
        if m == 0:
            return dist[m]
        for i in range(n - 2):
            nm = m & ~(7 << i)
            if nm not in dist:
                dist[nm] = dist[m] + 1
                q.append(nm)
''', "The leftmost remaining X has to be covered by some move — start that move exactly at it.",
    "1) Scan from the left. 2) The leftmost 'X' must be covered by some move; starting the move exactly at that 'X' covers it and reaches as far right as possible (a move that starts earlier wastes cells that are already 'O'). 3) Count the move and jump three positions ahead. 4) Continue until the end of the string. (Near the right end the window can be shifted left to fit; it still covers the same X's.)",
    "O(n)", "O(1)",
    [("XXX",), ("XXOX",), ("OOOO",), ("XOOXOOX",), ("OXOOX",)],
    lambda r, big: ("".join(r.choice("XOO") for _ in range(16 if big else r.randint(3, 10))),),
    ["3 <= len(s) <= 1000"], ["Amazon", "Infosys"]))

A(X("Minimum Moves to Equalize by Incrementing n − 1 Elements", "Easy", "Running minimum", "min_moves_equalize", "nums: List[int]", "int",
    "In one move you add 1 to every element except one (you choose which). Return the minimum number of moves to make all elements equal.",
    '''
def min_moves_equalize(nums):
    low = min(nums)
    return sum(x - low for x in nums)
''', '''
def min_moves_equalize(nums):
    a = list(nums)
    moves = 0
    while max(a) != min(a):
        k = a.index(max(a))        # leave a maximum alone, raise the rest
        for i in range(len(a)):
            if i != k:
                a[i] += 1
        moves += 1
    return moves
''', "Adding 1 to everything except one element is the same, relatively, as subtracting 1 from that one element.",
    "1) Only differences between elements matter. Raising n − 1 elements by 1 changes the differences exactly like lowering the remaining element by 1. 2) So the question becomes: how many single-element decrements bring everything down to the minimum? 3) Each element x needs x − min decrements, giving Σ(x − min) = sum − n·min. Track the minimum in one pass.",
    "O(n)", "O(1)",
    [([1, 2, 3],), ([1, 1, 1],), ([5],), ([1, 10],), ([-2, 0, 4],)],
    lambda r, big: (rl(r, 50 if big else r.randint(1, 8), -10, 10),),
    ["1 <= len(nums) <= 10^5", "-10^9 <= nums[i] <= 10^9"], ["Amazon", "Microsoft", "Wipro"]))

A(X("Fractional Knapsack", "Easy", "Sorting greedy", "fractional_knapsack", "values: List[int]; weights: List[int]; capacity: int", "float",
    "Item i has value `values[i]` and weight `weights[i]` (≥ 1). You may take any fraction of an item and get the same fraction of its value. Return the maximum value that fits in a bag of the given `capacity` (answers within 1e-6 are accepted).",
    '''
def fractional_knapsack(values, weights, capacity):
    total = 0.0
    for v, w in sorted(zip(values, weights), key=lambda p: p[0] / p[1], reverse=True):
        if capacity <= 0:
            break
        take = min(w, capacity)    # whole item, or the fraction that still fits
        total += v * take / w
        capacity -= take
    return total
''', '''
def fractional_knapsack(values, weights, capacity):
    from itertools import permutations
    best = 0.0
    for order in permutations(range(len(values))):   # some fill order is optimal
        cap, total = capacity, 0.0
        for i in order:
            take = min(weights[i], cap)
            total += values[i] * take / weights[i]
            cap -= take
        best = max(best, total)
    return best
''', "Rank items by value per unit of weight.",
    "1) Because items can be split, each unit of capacity should hold the most valuable weight available. 2) Sort items by value/weight ratio, highest first. 3) Take whole items while they fit; when the next item doesn't fit, take the fraction capacity/weight of it and stop. 4) Any solution that leaves high-ratio weight out while using lower-ratio weight can be improved by swapping, so the greedy fill is optimal (unlike 0/1 knapsack, which needs DP).",
    "O(n log n)", "O(n)",
    [([60, 100, 120], [10, 20, 30], 50), ([10], [5], 0), ([500], [30], 10), ([], [], 5), ([1, 2], [1, 1], 5)],
    lambda r, big: (lambda n: (rl(r, n, 1, 100), rl(r, n, 1, 30), r.randint(0, 80)))(7 if big else r.randint(0, 6)),
    ["0 <= n <= 10^5", "1 <= weights[i]", "0 <= capacity <= 10^9"], SVC + ["Amazon", "Flipkart"], compare="float"))

A(X("Cost to Move Chips to the Same Position", "Easy", "Exchange argument", "min_cost_chips", "position: List[int]", "int",
    "`position[i]` is where chip i lies on a number line. Moving a chip by 2 in either direction is free; moving it by 1 costs 1. Return the minimum cost to bring all chips to the same position.",
    '''
def min_cost_chips(position):
    odd = sum(p % 2 for p in position)
    return min(odd, len(position) - odd)
''', '''
def min_cost_chips(position):
    return min(sum(abs(p - t) % 2 for p in position) for t in set(position))
''', "Free moves keep parity; only the odd/even split matters.",
    "1) Moves of 2 are free, so any chip can reach any position of the same parity at no cost. 2) A chip pays 1 only if it must change parity. 3) Gather everything on an even position (odd chips pay 1 each) or on an odd position (even chips pay 1 each). 4) Return the smaller of the two counts.",
    "O(n)", "O(1)",
    [([1, 2, 3],), ([2, 2, 2, 3, 3],), ([1, 1000000000],), ([7],), ([4, 6, 8],)],
    lambda r, big: (rl(r, 300 if big else r.randint(1, 10), 1, 50),),
    ["1 <= len(position) <= 100", "1 <= position[i] <= 10^9"], ["Amazon", "Morgan Stanley"]))

A(X("Minimum Increments to Make an Array Non-Decreasing", "Easy", "Running minimum", "min_increments_non_decreasing", "nums: List[int]", "int",
    "In one operation you add 1 to any element. Return the minimum number of operations needed to make `nums` non-decreasing.",
    '''
def min_increments_non_decreasing(nums):
    ops, need = 0, float('-inf')     # need = running maximum = smallest allowed value here
    for x in nums:
        if x < need:
            ops += need - x
        else:
            need = x
    return ops
''', '''
def min_increments_non_decreasing(nums):
    a = list(nums)
    ops = 0
    while True:
        bad = next((i for i in range(1, len(a)) if a[i] < a[i - 1]), None)
        if bad is None:
            return ops
        a[bad] += 1
        ops += 1
''', "Each element only needs to reach the running maximum of everything before it.",
    "1) Elements can only go up, so element i must end at least at the final value of element i − 1. 2) Raising an element higher than necessary only forces later elements higher, so raise it exactly to the running maximum. 3) Keep the running maximum while scanning: if x is smaller, pay (max − x); otherwise x becomes the new maximum.",
    "O(n)", "O(1)",
    [([1, 1, 1],), ([1, 5, 2, 4, 1],), ([8],), ([3, 2, 1],), ([-1, -5, 0],)],
    lambda r, big: (rl(r, 60 if big else r.randint(1, 10), 0, 20),),
    ["1 <= len(nums) <= 10^5", "-10^4 <= nums[i] <= 10^4"], SVC))

A(X("Rearrange to Maximize Positive Prefix Sums", "Easy", "Sorting greedy", "max_positive_prefixes", "nums: List[int]", "int",
    "You may reorder `nums` any way you like. Return the maximum possible number of prefix sums (nums[0], nums[0] + nums[1], …) that are strictly positive.",
    '''
def max_positive_prefixes(nums):
    total = count = 0
    for x in sorted(nums, reverse=True):   # biggest values first
        total += x
        if total <= 0:
            break
        count += 1
    return count
''', '''
def max_positive_prefixes(nums):
    from itertools import permutations, accumulate
    return max((sum(1 for s in accumulate(p) if s > 0) for p in permutations(nums)), default=0)
''', "Put the largest numbers first so the running total stays high for as long as possible.",
    "1) For any order, the k-th prefix sum is the sum of the first k chosen elements. 2) For a fixed k, that sum is largest when the first k elements are the k largest values. 3) So the descending order maximises every prefix sum simultaneously. 4) Sort descending and count prefix sums while they stay > 0 (once a prefix is ≤ 0 in this order, all later ones are too, because only non-positive numbers remain).",
    "O(n log n)", "O(n)",
    [([2, -1, 0, 1, -3, 3, -3],), ([-2, -3, 0],), ([5],), ([0],), ([1, -1, 1, -1],)],
    lambda r, big: (rl(r, 8 if big else r.randint(1, 7), -6, 6),),
    ["1 <= len(nums) <= 10^5", "-10^6 <= nums[i] <= 10^6"], ["Amazon", "Infosys"]))

A(X("Shortest Job First: Minimum Total Waiting Time", "Easy", "Exchange argument", "min_total_waiting", "durations: List[int]", "int",
    "One machine must run every job in `durations`, one after another, in an order you choose. A job's waiting time is the total duration of the jobs run before it. Return the minimum possible sum of all waiting times.",
    '''
def min_total_waiting(durations):
    total = elapsed = 0
    for d in sorted(durations):    # shortest job first
        total += elapsed
        elapsed += d
    return total
''', '''
def min_total_waiting(durations):
    from itertools import permutations
    best = None
    for p in permutations(durations):
        total = elapsed = 0
        for d in p:
            total += elapsed
            elapsed += d
        best = total if best is None else min(best, total)
    return best or 0
''', "A job's duration is added to the waiting time of every job after it.",
    "1) The job in position i (0-based) delays the n − 1 − i jobs that come after it, so its duration is counted n − 1 − i times. 2) To minimise the total, the most-counted positions (the early ones) should get the shortest jobs. 3) Exchange argument: if a longer job runs right before a shorter one, swapping them lowers the total. 4) Sort ascending and add up the running elapsed time before each job.",
    "O(n log n)", "O(1) besides sorting",
    [([3, 2, 1, 2, 6],), ([5],), ([],), ([4, 4, 4],), ([10, 1],)],
    lambda r, big: (rl(r, 8 if big else r.randint(0, 7), 1, 20),),
    ["0 <= len(durations) <= 10^5", "1 <= durations[i] <= 10^4"], SVC + ["Amazon"]))

A(X("Maximum Sum of Pairwise Products", "Easy", "Exchange argument", "max_product_sum", "a: List[int]; b: List[int]", "int",
    "`a` and `b` have the same length. You may reorder `b` however you like. Return the maximum possible value of a[0]·b[0] + a[1]·b[1] + … .",
    '''
def max_product_sum(a, b):
    return sum(x * y for x, y in zip(sorted(a), sorted(b)))   # pair large with large
''', '''
def max_product_sum(a, b):
    from itertools import permutations
    return max((sum(x * y for x, y in zip(a, p)) for p in permutations(b)), default=0)
''', "Pair the largest with the largest, the second largest with the second largest, and so on.",
    "1) Take two positions where a_i ≤ a_j but b_i > b_j. Swapping b_i and b_j changes the sum by (a_j − a_i)(b_i − b_j) ≥ 0, so it never hurts. 2) Repeating such swaps sorts b in the same order as a (the rearrangement inequality). 3) Sort both arrays ascending and sum the products of matching positions.",
    "O(n log n)", "O(n)",
    [([1, 3, -5], [-2, 4, 1]), ([1, 2], [3, 4]), ([], []), ([7], [-3]), ([0, 0, 1], [5, 5, 5])],
    lambda r, big: (lambda n: (rl(r, n, -10, 10), rl(r, n, -10, 10)))(8 if big else r.randint(0, 7)),
    ["0 <= n <= 10^5", "-10^5 <= a[i], b[i] <= 10^5"], ["Amazon", "Google"]))


# ====================================================================== Medium
def _gas(r, big):
    n = 300 if big else r.randint(1, 8)
    return (rl(r, n, 0, 10), rl(r, n, 0, 10))


A(X("Circular Petrol Pump Tour", "Medium", "Running minimum", "first_petrol_pump", "petrol: List[int]; distance: List[int]", "int",
    "Petrol pumps stand on a circular road. Pump i gives `petrol[i]` litres, and driving from pump i to pump i + 1 (the last pump leads back to pump 0) uses `distance[i]` litres. A truck with an empty tank picks a starting pump, refuels at every pump it reaches, and must drive the full circle. Return the smallest starting index that works, or -1 if none does.",
    '''
def first_petrol_pump(petrol, distance):
    start = tank = total = 0
    for i in range(len(petrol)):
        gain = petrol[i] - distance[i]
        tank += gain
        total += gain
        if tank < 0:               # can't get past pump i from `start`, nor from any pump in between
            start = i + 1
            tank = 0
    return start if total >= 0 else -1
''', '''
def first_petrol_pump(petrol, distance):
    n = len(petrol)
    for s in range(n):
        tank, ok = 0, True
        for k in range(n):
            i = (s + k) % n
            tank += petrol[i] - distance[i]
            if tank < 0:
                ok = False
                break
        if ok:
            return s
    return -1
''', "If the tank goes negative on the way from s to i, no pump between s and i can be a valid start either.",
    "1) Let gain[i] = petrol[i] − distance[i]. If the sum of all gains is negative, no start works. 2) Drive from a candidate start and keep the tank. 3) Suppose the tank first drops below zero right after pump i. Every pump between the start and i was reached with a non-negative tank, so starting at one of them only removes fuel you had — they fail at i too. 4) So jump the candidate to i + 1 and reset the tank. 5) If the total gain is ≥ 0, the last candidate is valid (the deficit before it is covered by the surplus after it), and every earlier index was ruled out, so it is the smallest valid start.",
    "O(n)", "O(1)",
    [([1, 2, 3, 4, 5], [3, 4, 5, 1, 2]), ([2, 3, 4], [3, 4, 3]), ([5], [5]), ([4, 6, 7, 4], [6, 5, 3, 5]), ([0, 0], [0, 0])],
    _gas, ["1 <= n <= 10^5", "0 <= petrol[i], distance[i] <= 10^4"], PROD + ["Zoho", "Paytm"]))

A(X("Minimum Jumps to Reach the Last Index", "Medium", "Reach tracking", "min_jumps", "nums: List[int]", "int",
    "You start at index 0 of `nums`; from index i you may jump forward to any index up to i + nums[i]. Return the minimum number of jumps needed to land on the last index, or -1 if it can't be reached.",
    '''
def min_jumps(nums):
    jumps, cur_end, furthest = 0, 0, 0
    for i in range(len(nums) - 1):
        if i > furthest:
            return -1
        furthest = max(furthest, i + nums[i])
        if i == cur_end:           # every index reachable with `jumps` jumps has been scanned
            jumps += 1
            cur_end = furthest
    return jumps if furthest >= len(nums) - 1 or len(nums) == 1 else -1
''', '''
def min_jumps(nums):
    INF = float('inf')
    n = len(nums)
    best = [INF] * n
    best[0] = 0
    for i in range(n):
        if best[i] == INF:
            continue
        for j in range(i + 1, min(n, i + nums[i] + 1)):
            best[j] = min(best[j], best[i] + 1)
    return best[-1] if best[-1] != INF else -1
''', "Think in layers: all indices reachable with one jump, then with two jumps, and so on.",
    "1) The indices reachable with exactly k jumps form a contiguous block (a BFS layer). 2) Scan left to right, keeping `cur_end` = the end of the current layer and `furthest` = the furthest index reachable from anything scanned so far. 3) When i reaches cur_end, the current layer is finished: one more jump is needed and the next layer ends at `furthest`. 4) If some index i lies beyond `furthest`, it can never be reached, so return -1. 5) Each index is scanned once, giving O(n).",
    "O(n)", "O(1)",
    [([2, 3, 1, 1, 4],), ([2, 3, 0, 1, 4],), ([0],), ([3, 2, 1, 0, 4],), ([1, 1, 1, 1],), ([5, 0, 0],)],
    lambda r, big: (rl(r, 600 if big else r.randint(1, 12), 0, 4),),
    ["1 <= len(nums) <= 10^4", "0 <= nums[i] <= 1000"], PROD + ["Paytm"]))

A(X("Minimum Railway Platforms", "Medium", "Interval scheduling", "min_platforms", "arrival: List[int]; departure: List[int]", "int",
    "Train i arrives at minute `arrival[i]` and departs at minute `departure[i]` (arrival ≤ departure). A platform is busy from the arrival minute to the departure minute inclusive, so a train arriving at the same minute another one departs needs a different platform. Return the minimum number of platforms so that no train waits.",
    '''
def min_platforms(arrival, departure):
    arr, dep = sorted(arrival), sorted(departure)
    i = j = busy = best = 0
    while i < len(arr):
        if arr[i] <= dep[j]:       # next event is an arrival (ties: arrival first, as the minute is shared)
            busy += 1
            best = max(best, busy)
            i += 1
        else:                      # a train has left
            busy -= 1
            j += 1
    return best
''', '''
def min_platforms(arrival, departure):
    best = 0
    for t in arrival:              # the peak is always reached at some arrival minute
        best = max(best, sum(1 for a, d in zip(arrival, departure) if a <= t <= d))
    return best
''', "Only the order of events matters: sort arrivals and departures separately and sweep through time.",
    "1) Sort the arrival times and the departure times independently — which train leaves doesn't matter, only how many are present. 2) Merge the two sorted lists like in merge sort. 3) An arrival that is not later than the next departure means one more train is present (when they tie, the arriving train still needs its own platform). Otherwise a train leaves and frees a platform. 4) The largest number of trains present at once is the answer.",
    "O(n log n)", "O(n)",
    [([900, 940, 950, 1100, 1500, 1800], [910, 1200, 1120, 1130, 1900, 2000]), ([900, 1100, 1235], [1000, 1200, 1240]), ([], []), ([100, 200], [200, 300]), ([5, 5, 5], [5, 5, 5])],
    lambda r, big: (lambda iv: ([a for a, _ in iv], [b for _, b in iv]))(ivs(r, 300 if big else r.randint(0, 9), 0, 1000 if big else 40, (0, 12))),
    ["0 <= n <= 5 * 10^4", "0 <= arrival[i] <= departure[i] <= 2359"], ["Amazon", "Walmart", "Paytm", "TCS", "Zoho"]))


def _jobs(r, big):
    n = 300 if big else r.randint(0, 9)
    return ([[r.randint(1, 60 if big else 6), r.randint(1, 100)] for _ in range(n)],)


A(X("Job Sequencing With Deadlines", "Medium", "Exchange argument", "job_sequencing", "jobs: List[List[int]]", "List[int]",
    "`jobs[i] = [deadline, profit]`. Every job takes exactly one unit of time, only one job can run at a time, time starts at 0, and job i earns its profit only if it finishes by time `deadline`. Return `[number of jobs done, maximum total profit]` for a schedule with the maximum profit.",
    '''
def job_sequencing(jobs):
    if not jobs:
        return [0, 0]
    horizon = max(d for d, _ in jobs)
    slot_taken = [False] * (horizon + 1)       # slot t is the time unit (t - 1, t]
    count = profit = 0
    for d, p in sorted(jobs, key=lambda j: -j[1]):   # most profitable first
        t = d
        while t > 0 and slot_taken[t]:         # latest free slot not after the deadline
            t -= 1
        if t > 0:
            slot_taken[t] = True
            count += 1
            profit += p
    return [count, profit]
''', '''
def job_sequencing(jobs):
    # a set of jobs fits iff, sorted by deadline, the c-th job has deadline >= c
    NEG = float('-inf')
    n = len(jobs)
    dp = [0] + [NEG] * n               # dp[c]: best profit choosing c jobs among those seen
    for d, p in sorted(jobs):
        for c in range(n - 1, -1, -1):
            if dp[c] != NEG and c + 1 <= d:
                dp[c + 1] = max(dp[c + 1], dp[c] + p)
    best = max(dp)
    return [max(c for c in range(n + 1) if dp[c] == best), best]
''', "Take jobs in decreasing order of profit and put each one in the latest free time slot before its deadline.",
    "1) Sort the jobs by profit, highest first. 2) For each job, look for the latest free unit slot t ≤ deadline; if there is one, book it. 3) Booking the latest possible slot keeps earlier slots free for jobs with tighter deadlines. 4) Exchange argument: if an optimal schedule skips a high-profit job that the greedy took, some lower-profit job occupies a slot the high one could use — swapping them never lowers the profit. 5) Report how many jobs were booked and their total profit. (With a disjoint-set 'next free slot' structure the search becomes almost O(1); the simple backward scan is fine here.)",
    "O(n log n + n·D)", "O(D) for the slots",
    [([[4, 20], [1, 10], [1, 40], [1, 30]],), ([[2, 100], [1, 19], [2, 27], [1, 25], [1, 15]],), ([],), ([[1, 5]],), ([[3, 1], [3, 1], [3, 1], [3, 1]],)],
    _jobs, ["0 <= n <= 10^5", "1 <= deadline <= n", "1 <= profit <= 500"], ["Amazon", "Microsoft", "Flipkart", "Infosys", "Accenture"]))

A(X("Minimum Arrows to Burst All Balloons", "Medium", "Interval scheduling", "min_arrows", "balloons: List[List[int]]", "int",
    "Each balloon is a horizontal segment `[x_start, x_end]`. An arrow shot straight up at position x bursts every balloon with x_start ≤ x ≤ x_end. Return the minimum number of arrows needed to burst every balloon.",
    '''
def min_arrows(balloons):
    arrows, last = 0, None
    for s, e in sorted(balloons, key=lambda b: b[1]):   # by right end
        if last is None or s > last:   # not hit by the previous arrow
            arrows += 1
            last = e                   # shoot as far right as this balloon allows
    return arrows
''', '''
def min_arrows(balloons):
    # different method: sort by start and keep the common part of the current group
    arrows, group_end = 0, None
    for s, e in sorted(balloons):
        if group_end is None or s > group_end:
            arrows += 1
            group_end = e
        else:
            group_end = min(group_end, e)
    return arrows
''', "Sort by right end; the balloon that ends first must be hit somewhere — hit it at its very end.",
    "1) Look at the balloon that ends first. Some arrow must hit it, at a position ≤ its end. 2) Moving that arrow right to exactly its end still hits it, and it can only hit more of the other balloons (they all end later). 3) So shoot at the first end, discard every balloon that covers that point, and repeat. 4) Implementation: sort by right end, keep the position of the last arrow, and shoot a new arrow (at the current balloon's end) whenever a balloon starts after it.",
    "O(n log n)", "O(1) besides sorting",
    [([[10, 16], [2, 8], [1, 6], [7, 12]],), ([[1, 2], [3, 4], [5, 6], [7, 8]],), ([[1, 2], [2, 3], [3, 4], [4, 5]],), ([],), ([[-5, 5]],)],
    lambda r, big: (ivs(r, 300 if big else r.randint(0, 7), -20, 1000 if big else 30, (0, 10)),),
    ["0 <= n <= 10^5", "-2^31 <= x_start <= x_end <= 2^31 − 1"], PROD))


def _queue(r, big):
    n = 300 if big else r.randint(0, 7)
    hs = [r.randint(1, 10) for _ in range(n)]
    people = [[h, sum(1 for g in hs[:i] if g >= h)] for i, h in enumerate(hs)]
    r.shuffle(people)
    return (people,)


A(X("Queue Reconstruction by Height", "Medium", "Sorting greedy", "reconstruct_queue", "people: List[List[int]]", "List[List[int]]",
    "People stood in a queue, but the order was lost. For each person you know `[h, k]`: their height h and the number k of people in front of them whose height is at least h. Return the queue (as a list of `[h, k]` pairs, front first). The input always describes a valid queue.",
    '''
def reconstruct_queue(people):
    queue = []
    for h, k in sorted(people, key=lambda p: (-p[0], p[1])):   # tallest first
        queue.insert(k, [h, k])   # everyone already placed is at least as tall
    return queue
''', '''
def reconstruct_queue(people):
    # different method: shortest first, each takes the (k)-th still-empty seat
    n = len(people)
    seats = [None] * n
    for h, k in sorted(people, key=lambda p: (p[0], -p[1])):
        empty = -1
        for i in range(n):
            if seats[i] is None:
                empty += 1
                if empty == k:
                    seats[i] = [h, k]
                    break
    return seats
''', "Place the tallest people first; shorter people inserted later don't change anyone's count.",
    "1) A shorter person is invisible to a taller person's k: inserting short people anywhere never changes the count of a tall person. 2) So process people from tallest to shortest (for equal heights, smaller k first). 3) When a person [h, k] is processed, everyone already in the queue is at least as tall, so they must stand at index k exactly — insert them there. 4) After all insertions every k is correct. Python list insertion makes it O(n²), which is fine for n ≤ 2000.",
    "O(n²)", "O(n)",
    [([[7, 0], [4, 4], [7, 1], [5, 0], [6, 1], [5, 2]],), ([[6, 0], [5, 0], [4, 0], [3, 2], [2, 2], [1, 4]],), ([],), ([[5, 0]],), ([[3, 0], [3, 1], [3, 2]],)],
    _queue, ["0 <= n <= 2000", "0 <= k < n", "the input is a valid queue"], ["Google", "Amazon", "Microsoft"]))


def _hand(r, big):
    if big:
        k = r.randint(1, 5)
        base = []
        for _ in range(60):
            s = r.randint(0, 40)
            base += list(range(s, s + k))
        if r.random() < 0.5:
            base.append(r.randint(0, 45))
        r.shuffle(base)
        return (base, k)
    k = r.randint(1, 4)
    if r.random() < 0.6:
        base = []
        for _ in range(r.randint(0, 3)):
            s = r.randint(0, 6)
            base += list(range(s, s + k))
        if base and r.random() < 0.4:
            base[r.randrange(len(base))] += r.choice([-1, 1])
        r.shuffle(base)
        return (base, k)
    return (rl(r, r.randint(0, 9), 0, 6), k)


A(X("Split Cards Into Straight Hands", "Medium", "Sorting greedy", "split_into_straights", "cards: List[int]; group_size: int", "bool",
    "Return True if the cards can be split into groups of exactly `group_size` cards each, where every group consists of consecutive values (for example 3, 4, 5).",
    '''
def split_into_straights(cards, group_size):
    from collections import Counter
    if len(cards) % group_size:
        return False
    count = Counter(cards)
    for x in sorted(count):
        need = count[x]                # the smallest remaining value must start this many groups
        if need == 0:
            continue
        for v in range(x, x + group_size):
            if count[v] < need:
                return False
            count[v] -= need
    return True
''', '''
def split_into_straights(cards, group_size):
    from functools import lru_cache
    @lru_cache(maxsize=None)
    def ok(rest):                      # rest: sorted tuple of remaining cards
        if not rest:
            return True
        for start in set(rest):        # try every value as the start of some group
            lst = list(rest)
            good = True
            for v in range(start, start + group_size):
                if v in lst:
                    lst.remove(v)
                else:
                    good = False
                    break
            if good and ok(tuple(lst)):
                return True
        return False
    return len(cards) % group_size == 0 and ok(tuple(sorted(cards)))
''', "The smallest card left can only be the lowest card of a group.",
    "1) If the number of cards is not a multiple of group_size, it's impossible. 2) Count each value. 3) Go through the values in increasing order. The smallest value x still present cannot be in the middle of a group (nothing smaller is left), so all count[x] copies must each start a group x, x + 1, …, x + group_size − 1. 4) Subtract count[x] from each of those values; if any of them doesn't have enough copies, return False. 5) If every value is used up, return True.",
    "O(n log n + n·k)", "O(n)",
    [([1, 2, 3, 6, 2, 3, 4, 7, 8], 3), ([1, 2, 3, 4, 5], 4), ([], 2), ([5], 1), ([1, 1, 2, 2, 3, 3], 3), ([1, 2, 4, 5], 2)],
    _hand, ["0 <= len(cards) <= 10^4", "1 <= group_size <= len(cards) (or 1 when empty)"], ["Google", "Amazon", "Uber"]))

A(X("Longest Wiggle Subsequence", "Medium", "Exchange argument", "wiggle_max_length", "nums: List[int]", "int",
    "A wiggle sequence is one whose consecutive differences strictly alternate between positive and negative (a sequence with one element, or two different elements, is a wiggle). Return the length of the longest subsequence of `nums` that is a wiggle sequence.",
    '''
def wiggle_max_length(nums):
    if not nums:
        return 0
    up = down = 1          # longest wiggle ending here with a last step up / down
    for i in range(1, len(nums)):
        if nums[i] > nums[i - 1]:
            up = down + 1
        elif nums[i] < nums[i - 1]:
            down = up + 1
    return max(up, down)
''', '''
def wiggle_max_length(nums):
    n = len(nums)
    if n == 0:
        return 0
    up, down = [1] * n, [1] * n
    for i in range(n):
        for j in range(i):
            if nums[j] < nums[i]:
                up[i] = max(up[i], down[j] + 1)
            elif nums[j] > nums[i]:
                down[i] = max(down[i], up[j] + 1)
    return max(max(up), max(down))
''', "Keep every peak and every valley of the sequence — those are exactly the turning points.",
    "1) Squash runs of equal values; they never help. 2) In a monotone run, only its two ends can be useful: keeping the most extreme element of each run leaves the most room for the next turn. 3) So the answer is the number of turning points (plus the ends). 4) Implementation: keep `up` = longest wiggle whose last step went up and `down` = last step went down. A rise extends a 'down' sequence (up = down + 1), a fall extends an 'up' one (down = up + 1); equal neighbours change nothing.",
    "O(n)", "O(1)",
    [([1, 7, 4, 9, 2, 5],), ([1, 17, 5, 10, 13, 15, 10, 5, 16, 8],), ([1, 2, 3, 4, 5, 6, 7, 8, 9],), ([],), ([3, 3, 3],), ([4],)],
    lambda r, big: (rl(r, 400 if big else r.randint(0, 12), 0, 9),),
    ["0 <= len(nums) <= 1000", "0 <= nums[i] <= 1000"], ["Amazon", "Google", "Adobe"]))

A(X("Largest Number With At Most One Swap", "Medium", "Exchange argument", "maximum_swap", "num: int", "int",
    "You may swap two digits of the non-negative integer `num` at most once. Return the largest number you can get.",
    '''
def maximum_swap(num):
    d = list(str(num))
    last = {c: i for i, c in enumerate(d)}       # last position of every digit
    for i, c in enumerate(d):
        for big in "9876543210":
            if big <= c:
                break
            if last.get(big, -1) > i:            # a bigger digit appears later: swap with its LAST copy
                j = last[big]
                d[i], d[j] = d[j], d[i]
                return int("".join(d))
    return num
''', '''
def maximum_swap(num):
    d = list(str(num))
    best = num
    for i in range(len(d)):
        for j in range(i + 1, len(d)):
            d[i], d[j] = d[j], d[i]
            best = max(best, int("".join(d)))
            d[i], d[j] = d[j], d[i]
    return best
''', "Fix the leftmost digit that can be improved, using the largest digit to its right (its last occurrence).",
    "1) The leftmost position matters most, so find the first index i where some later digit is bigger than d[i]. 2) Put there the biggest digit that appears after i — that makes position i as large as possible. 3) If that digit appears several times, take its last occurrence: the smaller digit d[i] then lands as far right as possible, where it hurts least. 4) If no position can be improved (the digits are non-increasing), return num unchanged. Recording the last index of each digit makes this O(10·n).",
    "O(n) for n digits", "O(n)",
    [(2736,), (9973,), (0,), (1993,), (98368,), (10,)],
    lambda r, big: (r.randint(0, 10**8),),
    ["0 <= num <= 10^8"], ["Google", "Amazon", "Meta"]))

A(X("Largest Monotone Increasing Digits", "Medium", "Exchange argument", "monotone_increasing_digits", "n: int", "int",
    "A number has monotone increasing digits if each digit is ≤ the digit to its right. Return the largest such number that is ≤ `n`.",
    '''
def monotone_increasing_digits(n):
    d = list(str(n))
    mark = len(d)                    # positions from `mark` on become 9
    for i in range(len(d) - 1, 0, -1):
        if d[i - 1] > d[i]:          # a drop: lower the left digit, fill the right with 9s
            d[i - 1] = str(int(d[i - 1]) - 1)
            mark = i
    for i in range(mark, len(d)):
        d[i] = '9'
    return int("".join(d))
''', '''
def monotone_increasing_digits(n):
    from itertools import combinations_with_replacement
    best = 0
    L = len(str(n))
    for length in (L - 1, L):
        if length <= 0:
            continue
        for ds in combinations_with_replacement("0123456789", length):   # every non-decreasing digit string
            v = int("".join(ds))
            if best < v <= n:
                best = v
    return best
''', "Scan from the right; whenever a digit is bigger than the digit after it, decrease it and turn everything after it into 9.",
    "1) If the digits are already non-decreasing, n is the answer. 2) Otherwise find a drop d[i−1] > d[i]. Any answer must be smaller than n at position i − 1 or earlier, so lower d[i−1] by one and make every later digit 9 (the biggest possible tail). 3) Lowering d[i−1] may create a new drop with its left neighbour, so scan from right to left and remember the leftmost position that was changed. 4) Finally set every digit from that position on to 9. Example: 332 → 3 2 9 → 2 9 9 = 299.",
    "O(number of digits)", "O(number of digits)",
    [(10,), (1234,), (332,), (0,), (100,), (987654321,)],
    lambda r, big: (r.choice([r.randint(0, 10**8), r.randint(0, 999), int("".join(r.choice("0123456789") for _ in range(8)))]),),
    ["0 <= n <= 10^9"], ["Amazon", "Google", "SAP Labs"]))

A(X("Broken Calculator", "Medium", "Exchange argument", "broken_calc", "start: int; target: int", "int",
    "A calculator shows `start` and only has two working buttons: double the number, or subtract 1. Return the minimum number of button presses to make it show `target`.",
    '''
def broken_calc(start, target):
    ops = 0
    while target > start:          # work backwards: halve when even, otherwise add 1
        target = target // 2 if target % 2 == 0 else target + 1
        ops += 1
    return ops + start - target    # then only "+1" steps (= subtract-1 presses) remain
''', '''
def broken_calc(start, target):
    from collections import deque
    limit = 2 * max(start, target) + 2
    dist = {start: 0}
    q = deque([start])
    while q:
        x = q.popleft()
        if x == target:
            return dist[x]
        for y in (x * 2, x - 1):
            if 0 < y <= limit and y not in dist:
                dist[y] = dist[x] + 1
                q.append(y)
''', "Work backwards from target: the reverse operations are halving and adding 1, and halving whenever possible is best.",
    "1) Reverse the process: from target, the inverse operations are 'divide by 2' (only when even) and 'add 1'. 2) While target > start: if target is even, halve it; if it's odd, you must add 1 first (it can't be halved). Halving as early as possible is optimal because one '+1' done before halving equals two done after it. 3) Once target ≤ start, the only sensible moves left are '+1' (in forward terms: subtract 1), start − target of them. 4) Add up the counts.",
    "O(log target)", "O(1)",
    [(2, 3), (5, 8), (3, 10), (1, 1), (10, 1), (1, 1000)],
    lambda r, big: (r.randint(1, 1000), r.randint(1, 1000)),
    ["1 <= start, target <= 10^9"], ["Amazon", "Microsoft", "Bloomberg"]))

A(X("Increasing Triplet Subsequence", "Medium", "Running minimum", "increasing_triplet", "nums: List[int]", "bool",
    "Return True if there are indices i < j < k with nums[i] < nums[j] < nums[k]. Aim for O(n) time and O(1) extra space.",
    '''
def increasing_triplet(nums):
    first = second = float('inf')   # smallest value; smallest value that has something smaller before it
    for x in nums:
        if x <= first:
            first = x
        elif x <= second:
            second = x
        else:                       # x > second > (some earlier first)
            return True
    return False
''', '''
def increasing_triplet(nums):
    n = len(nums)
    for j in range(n):
        if any(nums[i] < nums[j] for i in range(j)) and any(nums[k] > nums[j] for k in range(j + 1, n)):
            return True
    return False
''', "Keep the smallest value so far and the smallest value that can be the middle of a pair.",
    "1) Maintain `first` = the smallest number seen, and `second` = the smallest number seen that has some smaller number before it (the end of the best increasing pair). 2) For each x: if x ≤ first, it becomes the new smallest; else if x ≤ second, it becomes a better pair end; otherwise x is bigger than a valid pair end, so a triplet exists. 3) Updating `first` later doesn't break `second`: `second` still has its own smaller predecessor from earlier. Keeping both values as small as possible is what makes the greedy safe.",
    "O(n)", "O(1)",
    [([1, 2, 3, 4, 5],), ([5, 4, 3, 2, 1],), ([2, 1, 5, 0, 4, 6],), ([],), ([1, 1, 1, 1],), ([20, 100, 10, 12, 5, 13],)],
    lambda r, big: (sorted(rl(r, 500, 0, 300), reverse=True) + [r.randint(0, 300)] if big else rl(r, r.randint(0, 9), 0, 20),),
    ["0 <= len(nums) <= 5 * 10^5"], ["Meta", "Google", "Amazon"]))

A(X("Fewest Deletions for Unique Letter Frequencies", "Medium", "Sorting greedy", "min_deletions_unique_freq", "s: str", "int",
    "Delete characters from `s` so that no two different letters that remain occur the same number of times (letters that disappear completely don't count). Return the minimum number of deletions.",
    '''
def min_deletions_unique_freq(s):
    from collections import Counter
    deletions = 0
    allowed = float('inf')          # the highest frequency still free
    for f in sorted(Counter(s).values(), reverse=True):
        keep = min(f, allowed)
        deletions += f - keep
        allowed = max(keep - 1, 0)
    return deletions
''', '''
def min_deletions_unique_freq(s):
    from collections import Counter
    from itertools import product
    fs = list(Counter(s).values())
    best = sum(fs)
    for target in product(*[range(f + 1) for f in fs]):
        nz = [t for t in target if t]
        if len(nz) == len(set(nz)):
            best = min(best, sum(fs) - sum(target))
    return best
''', "Handle the most frequent letters first; each letter may keep at most one less than the previous one.",
    "1) Only the frequency values matter. Sort them in decreasing order. 2) The largest frequency can stay as it is. 3) Each next letter may keep at most min(its frequency, previous kept − 1) occurrences, and never fewer than 0. Keeping as many as allowed is best, because lowering a letter more than needed only costs extra deletions and frees nothing useful. 4) Sum the deletions f − keep.",
    "O(n + σ log σ)", "O(σ) for σ distinct letters",
    [("aab",), ("aaabbbcc",), ("ceabaacb",), ("",), ("abcd",), ("aaaa",)],
    lambda r, big: ("".join(r.choice("aaabbbccd") for _ in range(16 if big else r.randint(0, 12))),),
    ["0 <= len(s) <= 10^5", "s contains lowercase English letters"], ["Microsoft", "Amazon", "Google"]))

A(X("Bag of Tokens", "Medium", "Sorting greedy", "bag_of_tokens", "tokens: List[int]; power: int", "int",
    "You start with `power` and score 0. Each token can be played at most once, in either of two ways: face up — pay `tokens[i]` power (you need at least that much) and gain 1 score; or face down — pay 1 score (you need at least 1) and gain `tokens[i]` power. Return the largest score you can have at any moment.",
    '''
def bag_of_tokens(tokens, power):
    t = sorted(tokens)
    lo, hi = 0, len(t) - 1
    score = best = 0
    while lo <= hi:
        if power >= t[lo]:          # buy score with the cheapest token
            power -= t[lo]
            lo += 1
            score += 1
            best = max(best, score)
        elif score > 0 and lo < hi:  # sell one score for the most power
            power += t[hi]
            hi -= 1
            score -= 1
        else:
            break
    return best
''', '''
def bag_of_tokens(tokens, power):
    n = len(tokens)
    best = 0
    seen = set()
    stack = [(0, power, 0)]                 # (used mask, power, score)
    while stack:
        m, p, s = stack.pop()
        if (m, p, s) in seen:
            continue
        seen.add((m, p, s))
        best = max(best, s)
        for i in range(n):
            if not m >> i & 1:
                if p >= tokens[i]:
                    stack.append((m | 1 << i, p - tokens[i], s + 1))
                if s >= 1:
                    stack.append((m | 1 << i, p + tokens[i], s - 1))
    return best
''', "Buy score with the cheapest tokens and, when stuck, sell one score for the most expensive token.",
    "1) Every face-up play gains exactly 1 score, so it should cost as little power as possible: use the cheapest unused token. 2) Every face-down play loses exactly 1 score, so it should gain as much power as possible: use the most expensive unused token. 3) Sort the tokens and use two pointers. While you can afford the cheapest token, play it face up and record the best score. Otherwise, if you have score and at least two tokens are left, play the most expensive face down. 4) Stop when neither move helps; the best score seen is the answer.",
    "O(n log n)", "O(1) besides sorting",
    [([100], 50), ([200, 100], 150), ([100, 200, 300, 400], 200), ([], 10), ([71, 55, 82], 54), ([5, 5, 5], 15)],
    lambda r, big: (rl(r, 8 if big else r.randint(0, 6), 1, 30), r.randint(0, 40)),
    ["0 <= len(tokens) <= 1000", "0 <= tokens[i], power < 10^4"], ["Google", "Amazon"]))

A(X("Maximum Wins by Reordering Your Team", "Medium", "Sorting greedy", "max_wins", "mine: List[int]; theirs: List[int]", "int",
    "Two teams of equal size face off in pairs. `theirs[i]` is the strength of their i-th player (their order is fixed); you may arrange your players `mine` in any order. Pair i is a win if your player is strictly stronger. Return the maximum number of wins.",
    '''
def max_wins(mine, theirs):
    a, b = sorted(mine), sorted(theirs)
    wins = 0
    j = 0                               # weakest opponent not yet beaten
    for x in a:                         # weakest of my players first
        if j < len(b) and x > b[j]:
            wins += 1                   # beat the weakest remaining opponent
            j += 1
        # otherwise x can't beat anyone left; sacrifice it against a strong opponent
    return wins
''', '''
def max_wins(mine, theirs):
    match = [-1] * len(theirs)          # maximum bipartite matching on "mine[i] beats theirs[j]"
    def place(i, seen):
        for j, y in enumerate(theirs):
            if mine[i] > y and not seen[j]:
                seen[j] = True
                if match[j] == -1 or place(match[j], seen):
                    match[j] = i
                    return True
        return False
    return sum(place(i, [False] * len(theirs)) for i in range(len(mine)))
''', "Beat each opponent with the weakest player that can still beat them; sacrifice players who can't beat anyone.",
    "1) Sort both teams. 2) Walk through your players from weakest to strongest, keeping a pointer to the weakest opponent you haven't beaten yet. 3) If your current player beats that opponent, count a win and move the pointer. If not, this player can't beat anyone remaining (they're all at least as strong), so they're used up against some opponent you won't beat anyway. 4) Using the weakest sufficient player for each win keeps the strong players for strong opponents — the same idea as the classic 'horse racing' puzzle. (Only the count is asked; the actual order follows from the same matching.)",
    "O(n log n)", "O(n)",
    [([2, 7, 11, 15], [1, 10, 4, 11]), ([12, 24, 8, 32], [13, 25, 32, 11]), ([], []), ([5], [5]), ([3, 3, 3], [2, 2, 4])],
    lambda r, big: (lambda n: (rl(r, n, 1, 30), rl(r, n, 1, 30)))(150 if big else r.randint(0, 8)),
    ["0 <= n <= 10^5", "0 <= strengths <= 10^9"], ["Google", "Amazon", "Goldman Sachs"]))

A(X("Minimum Moves to Make All Elements Equal", "Medium", "Exchange argument", "min_moves_to_equal", "nums: List[int]", "int",
    "In one move you add 1 to or subtract 1 from a single element. Return the minimum number of moves to make all elements of the non-empty array equal.",
    '''
def min_moves_to_equal(nums):
    a = sorted(nums)
    median = a[len(a) // 2]            # any median minimises the sum of distances
    return sum(abs(x - median) for x in a)
''', '''
def min_moves_to_equal(nums):
    return min(sum(abs(x - t) for x in nums) for t in range(min(nums), max(nums) + 1))
''', "The total distance to a meeting point is smallest at the median.",
    "1) The cost of making everything equal to t is Σ|x − t|. 2) Move t one step to the right: every element left of t gets 1 farther and every element right of t gets 1 closer. So moving right helps while more elements lie to the right than to the left. 3) The balance point — where at most half the elements are on each side — is the median. 4) Sort, take the middle element, and add up the distances (equivalently, pair the smallest with the largest and add their gaps).",
    "O(n log n)", "O(n)",
    [([1, 2, 3],), ([1, 10, 2, 9],), ([5],), ([1, 1, 1, 100],), ([-3, 0, 3],)],
    lambda r, big: (rl(r, 300 if big else r.randint(1, 9), -50, 50),),
    ["1 <= len(nums) <= 10^5", "-10^9 <= nums[i] <= 10^9"], ["Amazon", "Microsoft", "Uber"]))


def _bin_grid(r, big):
    rows, cols = (5, 5) if big else (r.randint(1, 4), r.randint(1, 4))
    return ([[r.randint(0, 1) for _ in range(cols)] for _ in range(rows)],)


A(X("Score After Flipping a Binary Matrix", "Medium", "Exchange argument", "matrix_score", "grid: List[List[int]]", "int",
    "`grid` contains 0s and 1s. A move toggles every cell of one row or of one column. After any number of moves, each row is read as a binary number (leftmost cell is the most significant bit). Return the largest possible sum of the row numbers.",
    '''
def matrix_score(grid):
    rows, cols = len(grid), len(grid[0])
    total = 0
    for c in range(cols):
        # after flipping every row that starts with 0, cell (r, c) is grid[r][c] ^ grid[r][0] ^ 1
        ones = sum(grid[r][c] ^ grid[r][0] ^ 1 for r in range(rows))
        ones = max(ones, rows - ones)          # flip the column if that gives more 1s
        total += ones << (cols - 1 - c)
    return total
''', '''
def matrix_score(grid):
    rows, cols = len(grid), len(grid[0])
    best = 0
    for rm in range(1 << rows):
        for cm in range(1 << cols):
            s = 0
            for r in range(rows):
                v = 0
                for c in range(cols):
                    v = v * 2 + (grid[r][c] ^ (rm >> r & 1) ^ (cm >> c & 1))
                s += v
            best = max(best, s)
    return best
''', "The leading bit is worth more than all the bits after it together — make every row start with 1 first.",
    "1) The order of moves doesn't matter, and doing a move twice cancels it, so each row and column is either flipped or not. 2) A 1 in the first column is worth 2^(cols−1), more than all the other bits of that row combined. So every row must start with 1: flip exactly the rows that start with 0. 3) The first column is now settled. For every other column, count its 1s; if fewer than half the rows have a 1, flip the column. 4) Add each column's count of 1s times its place value.",
    "O(rows · cols)", "O(1)",
    [([[0, 0, 1, 1], [1, 0, 1, 0], [1, 1, 0, 0]],), ([[0]],), ([[1, 1], [1, 1]],), ([[0, 1], [1, 0], [0, 0]],), ([[1, 0, 1]],)],
    _bin_grid, ["1 <= rows, cols <= 20"], ["IBM", "Amazon"]))


def _monsters(r, big):
    n = 7 if big else r.randint(1, 6)
    return (rl(r, n, 1, 40), rl(r, n, 1, 8))


A(X("Eliminate the Most Monsters", "Medium", "Sorting greedy", "eliminate_maximum", "dist: List[int]; speed: List[int]", "int",
    "Monster i starts `dist[i]` km from your city and walks towards it at `speed[i]` km per minute. Your weapon can kill one monster at minutes 0, 1, 2, … (it recharges for one minute after each shot). If a monster reaches the city — including at the very minute your weapon becomes ready — you lose. Return how many monsters you can kill before losing (or all of them).",
    '''
def eliminate_maximum(dist, speed):
    # minute by which monster i must be shot: it arrives at dist/speed, shots happen at integer minutes
    deadline = sorted((d + s - 1) // s for d, s in zip(dist, speed))   # = ceil(dist / speed)
    for minute, t in enumerate(deadline):
        if minute >= t:            # this monster arrives before (or exactly when) the weapon is ready
            return minute
    return len(dist)
''', '''
def eliminate_maximum(dist, speed):
    from itertools import permutations
    best = 0
    for order in permutations(range(len(dist))):
        alive = set(order)
        k = 0
        for i in order:
            if any(dist[j] <= k * speed[j] for j in alive):
                break
            alive.discard(i)
            k += 1
        best = max(best, k)
    return best
''', "Turn each monster into a deadline and shoot in order of deadlines.",
    "1) Monster i reaches the city at time dist/speed, so it must be shot at an integer minute strictly before that, i.e. at a minute < ceil(dist/speed). 2) This is scheduling unit jobs with deadlines: shooting the most urgent monster first is never worse (swapping two shots that are out of deadline order can't make either one late). 3) Sort the deadlines; at minute k shoot the k-th monster. The first k with k ≥ deadline[k] is when you lose, and k monsters were killed. 4) Integer ceiling (d + s − 1) // s avoids floating-point issues.",
    "O(n log n)", "O(n)",
    [([1, 3, 4], [1, 1, 1]), ([1, 1, 2, 3], [1, 1, 1, 1]), ([3, 2, 4], [5, 3, 2]), ([5], [10]), ([4, 2, 3], [2, 1, 1])],
    _monsters, ["1 <= n <= 10^5", "1 <= dist[i], speed[i] <= 10^5"], ["Google", "Amazon"]))

A(X("Minimise the Maximum Lateness", "Medium", "Exchange argument", "min_max_lateness", "jobs: List[List[int]]", "int",
    "`jobs[i] = [duration, deadline]`. One machine runs all the jobs back to back, starting at time 0, in an order you choose. A job that finishes at time f is late by max(0, f − deadline). Return the smallest possible value of the largest lateness.",
    '''
def min_max_lateness(jobs):
    time = worst = 0
    for duration, deadline in sorted(jobs, key=lambda j: j[1]):   # earliest deadline first
        time += duration
        worst = max(worst, time - deadline)
    return worst
''', '''
def min_max_lateness(jobs):
    from itertools import permutations
    best = None
    for order in permutations(jobs):
        time = worst = 0
        for duration, deadline in order:
            time += duration
            worst = max(worst, time - deadline)
        best = worst if best is None else min(best, worst)
    return best or 0
''', "Earliest deadline first.",
    "1) Never leave the machine idle — gaps only make jobs finish later. 2) Suppose job A runs right before job B but B's deadline is earlier. Swap them: B now finishes earlier, and A now finishes at the time B used to finish — but A's deadline is later than B's, so A's lateness is at most B's old lateness. The maximum never increases. 3) Repeating such swaps reaches the order sorted by deadline, so that order is optimal. 4) Run the jobs in that order and track the largest finish − deadline (at least 0).",
    "O(n log n)", "O(n)",
    [([[3, 6], [2, 8], [1, 9], [4, 9], [3, 14], [2, 15]],), ([[1, 1]],), ([],), ([[5, 2], [1, 1]],), ([[2, 10], [2, 10]],)],
    lambda r, big: ([[r.randint(1, 6), r.randint(1, 20)] for _ in range(7 if big else r.randint(0, 6))],),
    ["0 <= n <= 10^5", "1 <= duration, deadline <= 10^4"], ["Amazon", "Microsoft", "Goldman Sachs"]))

A(X("Make Array Values Distinct With Fewest Increments", "Medium", "Sorting greedy", "min_increment_for_unique", "nums: List[int]", "int",
    "In one move you add 1 to any element. Return the minimum number of moves needed so that all values in `nums` are different.",
    '''
def min_increment_for_unique(nums):
    moves, need = 0, float('-inf')     # need = smallest value still free
    for x in sorted(nums):
        if x < need:
            moves += need - x          # raise x up to the next free value
            need += 1
        else:
            need = x + 1
    return moves
''', '''
def min_increment_for_unique(nums):
    from itertools import permutations
    best = None
    for order in permutations(nums):
        used, cost = set(), 0
        for x in order:                # each value takes the smallest free value >= itself
            y = x
            while y in used:
                y += 1
            used.add(y)
            cost += y - x
        best = cost if best is None else min(best, cost)
    return best or 0
''', "Sort, then each value must be at least one more than the value before it.",
    "1) In sorted order, the i-th value must end strictly above the (i−1)-th final value. 2) Raising a value more than necessary only pushes the later values up, so give each value the smallest final value allowed: max(x, previous final + 1). 3) Keep `need` = previous final + 1 while scanning; when x < need pay need − x. 4) The sum of those payments is the answer. (A counting-sort version runs in O(n + max).)",
    "O(n log n)", "O(1) besides sorting",
    [([1, 2, 2],), ([3, 2, 1, 2, 1, 7],), ([],), ([5],), ([0, 0, 0, 0],)],
    lambda r, big: (rl(r, 7 if big else r.randint(0, 6), 0, 6),),
    ["0 <= len(nums) <= 10^5", "0 <= nums[i] <= 10^5"], ["Amazon", "Uber", "Coursera"]))


# ====================================================================== Hard
A(X("Candy Distribution by Ratings", "Hard", "Exchange argument", "min_candies", "ratings: List[int]", "int",
    "Children stand in a line and `ratings[i]` is child i's rating. Give every child at least one candy, and give each child more candies than any neighbour with a strictly lower rating. Return the minimum total number of candies.",
    '''
def min_candies(ratings):
    n = len(ratings)
    candy = [1] * n
    for i in range(1, n):                  # satisfy every "left neighbour is lower" rule
        if ratings[i] > ratings[i - 1]:
            candy[i] = candy[i - 1] + 1
    for i in range(n - 2, -1, -1):         # then every "right neighbour is lower" rule
        if ratings[i] > ratings[i + 1]:
            candy[i] = max(candy[i], candy[i + 1] + 1)
    return sum(candy)
''', '''
def min_candies(ratings):
    n = len(ratings)
    candy = [1] * n
    changed = True
    while changed:                         # raise any child that breaks a rule until nothing changes
        changed = False
        for i in range(n):
            for j in (i - 1, i + 1):
                if 0 <= j < n and ratings[i] > ratings[j] and candy[i] <= candy[j]:
                    candy[i] = candy[j] + 1
                    changed = True
    return sum(candy)
''', "Handle the two directions separately: one pass for left neighbours, one for right neighbours, then take the larger requirement.",
    "1) Each child's requirement comes from two independent chains: the increasing run that ends at it from the left, and the one that ends at it from the right. 2) Left pass: if ratings[i] > ratings[i−1], child i needs candy[i−1] + 1; otherwise 1 is enough for this side. 3) Right pass: if ratings[i] > ratings[i+1], child i needs at least candy[i+1] + 1, so take the maximum with what the left pass gave. 4) Every value is the smallest one that satisfies both chains, so the total is minimal. Two linear passes.",
    "O(n)", "O(n)",
    [([1, 0, 2],), ([1, 2, 2],), ([1, 3, 4, 5, 2],), ([],), ([5],), ([3, 2, 1, 1, 2, 3],)],
    lambda r, big: (rl(r, 120 if big else r.randint(0, 10), 0, 6),),
    ["0 <= n <= 2 * 10^4", "0 <= ratings[i] <= 2 * 10^4"], ["Amazon", "Microsoft", "Flipkart", "Adobe"]))


def _patch(r, big):
    n = r.randint(1, 20)
    return (sorted(rl(r, r.randint(0, 5), 1, 20)), n)


A(X("Patching Array", "Hard", "Reach tracking", "min_patches", "nums: List[int]; n: int", "int",
    "`nums` is sorted and contains positive integers. Add as few numbers as possible to it so that every integer from 1 to `n` can be written as the sum of some elements of the array (each element used at most once). Return how many numbers you must add.",
    '''
def min_patches(nums, n):
    patches, reach, i = 0, 0, 0        # every value in [1, reach] is already formable
    while reach < n:
        if i < len(nums) and nums[i] <= reach + 1:
            reach += nums[i]           # extends the formable range to [1, reach + nums[i]]
            i += 1
        else:
            reach += reach + 1         # patch with reach + 1, the number that helps most
            patches += 1
    return patches
''', '''
def min_patches(nums, n):
    from itertools import combinations_with_replacement
    def covers(arr):
        sums = 1                       # bitset of formable sums
        for x in arr:
            sums |= sums << x
        return all(sums >> v & 1 for v in range(1, n + 1))
    k = 0
    while True:
        for extra in combinations_with_replacement(range(1, n + 1), k):
            if covers(list(nums) + list(extra)):
                return k
        k += 1
''', "Track the largest `reach` such that every number 1..reach is formable; the first gap reach + 1 must be patched.",
    "1) Suppose every number in [1, reach] can be formed. Adding a value x ≤ reach + 1 makes every number in [1, reach + x] formable; a value bigger than reach + 1 leaves reach + 1 impossible. 2) Walk through nums in sorted order while the next number is ≤ reach + 1 and extend reach. 3) When the next number is too big (or the array is used up) and reach < n, some patch must supply reach + 1. Patching with exactly reach + 1 is best: it is the largest value that still closes the gap, and it doubles the range to [1, 2·reach + 1]. 4) Count patches until reach ≥ n. Because each patch doubles the range, there are only O(log n) of them.",
    "O(len(nums) + log n)", "O(1)",
    [([1, 3], 6), ([1, 5, 10], 20), ([1, 2, 2], 5), ([], 7), ([2], 1), ([1, 2, 4, 8], 15)],
    _patch, ["0 <= len(nums) <= 1000", "1 <= nums[i] <= 10^4, sorted", "1 <= n <= 2^31 − 1"], ["Google", "Amazon"]))

A(X("Smallest Subsequence With Every Letter Once", "Hard", "Exchange argument", "smallest_distinct_subsequence", "s: str", "str",
    "Return the lexicographically smallest subsequence of `s` that contains every distinct letter of `s` exactly once.",
    '''
def smallest_distinct_subsequence(s):
    last = {c: i for i, c in enumerate(s)}
    stack, used = [], set()
    for i, c in enumerate(s):
        if c in used:
            continue
        # drop bigger letters that will appear again later
        while stack and stack[-1] > c and last[stack[-1]] > i:
            used.discard(stack.pop())
        stack.append(c)
        used.add(c)
    return "".join(stack)
''', '''
def smallest_distinct_subsequence(s):
    need = len(set(s))
    best = None
    n = len(s)
    for m in range(1 << n):
        t = "".join(s[i] for i in range(n) if m >> i & 1)
        if len(t) == need and len(set(t)) == need and (best is None or t < best):
            best = t
    return best or ""
''', "Keep a stack; pop a bigger letter when it will appear again later and the current letter is smaller.",
    "1) Build the answer left to right in a stack. 2) Skip a letter that is already in the stack — its earlier copy is at least as good a position. 3) Otherwise, while the top of the stack is bigger than the current letter AND that top letter appears again later, pop it: putting the smaller letter earlier makes the string smaller, and the popped letter can be picked up again later. 4) Push the current letter. 5) A letter whose last occurrence has passed is never popped, so every letter ends up in the answer exactly once.",
    "O(n)", "O(σ) for σ distinct letters",
    [("bcabc",), ("cbacdcbc",), ("",), ("a",), ("abacb",), ("ecbacba",)],
    lambda r, big: ("".join(r.choice("abcd") for _ in range(12 if big else r.randint(0, 10))),),
    ["0 <= len(s) <= 10^4", "s contains lowercase letters"], ["Google", "Amazon", "Bloomberg"]))


def _runs(r, big):
    n = 11 if big else r.randint(1, 10)
    return (sorted(rl(r, n, 1, 6)),)


A(X("Split a Sorted Array Into Runs of Length at Least 3", "Hard", "Sorting greedy", "split_into_runs", "nums: List[int]", "bool",
    "`nums` is sorted in non-decreasing order. Return True if it can be split into one or more subsequences, each made of consecutive increasing integers (like 3, 4, 5) and each of length at least 3. Every element must go into exactly one subsequence.",
    '''
def split_into_runs(nums):
    from collections import Counter
    left = Counter(nums)        # elements not yet placed
    ending = Counter()          # ending[v]: runs (length >= 3) that currently end at v
    for x in nums:
        if left[x] == 0:
            continue
        left[x] -= 1
        if ending[x - 1]:               # extend an existing run first
            ending[x - 1] -= 1
            ending[x] += 1
        elif left[x + 1] and left[x + 2]:   # otherwise start a new run x, x+1, x+2
            left[x + 1] -= 1
            left[x + 2] -= 1
            ending[x + 2] += 1
        else:
            return False
    return True
''', '''
def split_into_runs(nums):
    from functools import lru_cache
    @lru_cache(maxsize=None)
    def go(i, runs):             # runs: sorted tuple of (end value, length) of open runs
        if i == len(nums):
            return all(l >= 3 for _, l in runs)
        x = nums[i]
        options = set()
        for k, (e, l) in enumerate(runs):
            if e == x - 1:
                options.add(tuple(sorted(runs[:k] + ((x, l + 1),) + runs[k + 1:])))
        options.add(tuple(sorted(runs + ((x, 1),))))
        for nr in options:
            if all(l >= 3 or e >= x - 1 for e, l in nr) and go(i + 1, nr):
                return True
        return False
    return len(nums) > 0 and go(0, ())
''', "For each number, first try to append it to a run that ends just before it; only if none exists, start a new run of three.",
    "1) Count the remaining copies of each value, and for every value v count the valid runs (length ≥ 3) that currently end at v. 2) Process the numbers in order. For x: if some run ends at x − 1, append x to it — extending can only help, because a new run would need x + 1 and x + 2 as well. 3) Otherwise x must start a new run, which needs one copy each of x + 1 and x + 2 right away; take them. 4) If neither is possible, the split fails. 5) Starting runs only with three elements guarantees every run reaches length 3.",
    "O(n)", "O(n)",
    [([1, 2, 3, 3, 4, 5],), ([1, 2, 3, 3, 4, 4, 5, 5],), ([1, 2, 3, 4, 4, 5],), ([1, 2],), ([4, 5, 6, 7],), ([1, 1, 2, 2, 3, 3],)],
    _runs, ["1 <= len(nums) <= 10^4", "nums is sorted"], ["Google", "Amazon"]))


def _taps(r, big):
    n = 10 if big else r.randint(1, 9)
    return (n, rl(r, n + 1, 0, 3))


A(X("Minimum Taps to Water a Garden", "Hard", "Reach tracking", "min_taps", "n: int; ranges: List[int]", "int",
    "A garden runs along the x-axis from 0 to `n`. There are n + 1 taps at positions 0, 1, …, n, and tap i, when open, waters the segment [i − ranges[i], i + ranges[i]]. Return the minimum number of taps to open so that the whole garden [0, n] is watered, or -1 if it's impossible.",
    '''
def min_taps(n, ranges):
    best_reach = [0] * (n + 1)         # best_reach[x]: furthest point watered by a tap whose segment starts at <= x
    for i, w in enumerate(ranges):
        left, right = max(0, i - w), min(n, i + w)
        best_reach[left] = max(best_reach[left], right)
    taps = cur_end = furthest = 0
    for x in range(n):                 # same layering as "minimum jumps"
        furthest = max(furthest, best_reach[x])
        if x == cur_end:
            if furthest <= x:
                return -1
            taps += 1
            cur_end = furthest
    return taps
''', '''
def min_taps(n, ranges):
    best = None
    for m in range(1 << (n + 1)):
        covered = [False] * n           # covered[j]: unit piece [j, j + 1] watered
        for i in range(n + 1):
            if m >> i & 1:
                for j in range(max(0, i - ranges[i]), min(n, i + ranges[i])):
                    covered[j] = True
        if all(covered):
            c = bin(m).count("1")
            best = c if best is None else min(best, c)
    return -1 if best is None else best
''', "Turn every tap into an interval; then it's covering [0, n] with the fewest intervals — like jumping as far as possible each time.",
    "1) Tap i covers [i − r, i + r], clipped to [0, n]. 2) For every left end x, keep only the furthest right end of a tap that starts at x — that converts the problem into 'minimum jumps': from any point you can jump to best_reach. 3) Sweep x from 0 to n − 1, tracking `furthest` (the best right end among taps starting at or before x) and `cur_end` (how far the taps chosen so far water). 4) When x reaches cur_end you must open another tap; pick the one reaching `furthest`. If furthest doesn't go beyond x, there is a dry spot and the answer is -1.",
    "O(n)", "O(n)",
    [(5, [3, 4, 1, 1, 0, 0]), (3, [0, 0, 0, 0]), (7, [1, 2, 1, 0, 2, 1, 0, 1]), (1, [1, 0]), (4, [0, 0, 4, 0, 0])],
    _taps, ["1 <= n <= 10^4", "len(ranges) == n + 1", "0 <= ranges[i] <= 100"], ["Google", "Amazon", "Microsoft"]))

A(X("Fewest Range Increments to Build a Target Array", "Hard", "Running minimum", "min_number_operations", "target: List[int]", "int",
    "Start with an array of zeros of the same length as `target`. In one operation choose any contiguous subarray and add 1 to each of its elements. Return the minimum number of operations to turn the zeros into `target` (all values are non-negative).",
    '''
def min_number_operations(target):
    ops, prev = 0, 0
    for x in target:
        if x > prev:               # each rise needs that many new operations to start here
            ops += x - prev
        prev = x
    return ops
''', '''
def min_number_operations(target):
    def solve(lo, hi, base):       # cost for target[lo:hi], everything already raised to `base`
        if lo >= hi:
            return 0
        m = min(target[lo:hi])
        total = m - base           # raise the whole block to its minimum
        i = lo
        while i < hi:              # then solve each part that is still above the minimum
            if target[i] == m:
                i += 1
                continue
            j = i
            while j < hi and target[j] != m:
                j += 1
            total += solve(i, j, m)
            i = j
        return total
    return solve(0, len(target), 0)
''', "An operation that covers position i but not i − 1 must start at i. Count how many operations have to start at each position.",
    "1) Think of each operation as a horizontal bar. At position i, target[i] bars must cover it. 2) Bars that cover i − 1 can simply continue to i. If target[i] > target[i−1], the extra target[i] − target[i−1] bars must start exactly at i. If target[i] ≤ target[i−1], no new bar is needed (some bars just end). 3) So the minimum is the sum of all positive rises, counting a rise from 0 before the first element. 4) This bound is reachable: start bars exactly at the rises and end them at the falls.",
    "O(n)", "O(1)",
    [([1, 2, 3, 2, 1],), ([3, 1, 1, 2],), ([3, 1, 5, 4, 2],), ([],), ([0, 0],), ([7],)],
    lambda r, big: (rl(r, 300 if big else r.randint(0, 10), 0, 8),),
    ["0 <= len(target) <= 10^5", "0 <= target[i] <= 10^5"], ["Google", "Amazon"]))

A(X("Earliest Day When Every Flower Blooms", "Hard", "Exchange argument", "earliest_full_bloom", "plant_time: List[int]; grow_time: List[int]", "int",
    "You have n seeds. Planting seed i takes `plant_time[i]` full days of your work (not necessarily consecutive, but you can work on only one seed per day). Once fully planted, seed i grows for `grow_time[i]` days and blooms at the end of that time. Day 0 is the first day. Return the earliest day by which all flowers have bloomed.",
    '''
def earliest_full_bloom(plant_time, grow_time):
    done = finish = 0
    for p, g in sorted(zip(plant_time, grow_time), key=lambda x: -x[1]):   # longest growing first
        done += p                  # day this seed is fully planted
        finish = max(finish, done + g)
    return finish
''', '''
def earliest_full_bloom(plant_time, grow_time):
    from itertools import permutations
    best = None
    for order in permutations(range(len(plant_time))):
        done = finish = 0
        for i in order:
            done += plant_time[i]
            finish = max(finish, done + grow_time[i])
        best = finish if best is None else min(best, finish)
    return best or 0
''', "Planting time is a fixed total; what you control is which seeds finish planting early — give that to the slowest growers.",
    "1) Splitting a seed's planting across non-consecutive days never helps, so plant seeds one after another. 2) The total planting time is fixed; a seed's bloom day is (when its planting ends) + grow time. 3) Exchange argument: if seed A is planted just before seed B but grows faster (g_A < g_B), swapping them makes B finish planting earlier and A finish exactly when B used to — but A grows faster, so neither bloom is later than B's old bloom day. 4) Therefore plant in decreasing order of grow time and take the maximum of planting end + grow time.",
    "O(n log n)", "O(n)",
    [([1, 4, 3], [2, 3, 1]), ([1, 2, 3, 2], [2, 1, 2, 1]), ([1], [1]), ([3, 3], [1, 10]), ([2, 2, 2], [0, 0, 0])],
    lambda r, big: (lambda n: (rl(r, n, 1, 10), rl(r, n, 0, 10)))(7 if big else r.randint(1, 6)),
    ["1 <= n <= 10^5", "1 <= plant_time[i], grow_time[i] <= 10^4"], ["Google", "Amazon"]))

A(X("Minimum Initial Energy to Finish All Tasks", "Hard", "Exchange argument", "minimum_effort", "tasks: List[List[int]]", "int",
    "`tasks[i] = [actual, minimum]`: you can start task i only if your energy is at least `minimum`, and doing it costs `actual` energy (actual ≤ minimum). You may do the tasks in any order. Return the minimum initial energy needed to finish all of them.",
    '''
def minimum_effort(tasks):
    need = 0
    # do the tasks with the biggest (minimum - actual) slack first; build the answer backwards
    for actual, minimum in sorted(tasks, key=lambda t: t[1] - t[0]):
        need = max(need + actual, minimum)     # energy needed before this task and all later ones
    return need
''', '''
def minimum_effort(tasks):
    from itertools import permutations
    best = None
    for order in permutations(tasks):
        need = 0
        for actual, minimum in reversed(order):
            need = max(need + actual, minimum)
        best = need if best is None else min(best, need)
    return best or 0
''', "Sort by minimum − actual: tasks that leave the most energy behind relative to their entry requirement should come first.",
    "1) For a fixed order, the needed start energy can be computed backwards: before the last task you need its minimum; before task i you need max(minimum_i, actual_i + need after it). 2) Exchange argument: for two adjacent tasks A then B, compare with B then A. The order is better when A has the larger slack minimum − actual (it 'returns' more headroom for the later task). 3) So the optimal order is decreasing slack. 4) Process the tasks in increasing slack (that is, the optimal order reversed) and apply the backwards formula; the final value is the answer.",
    "O(n log n)", "O(n)",
    [([[1, 2], [2, 4], [4, 8]],), ([[1, 3], [2, 4], [10, 11], [10, 12], [8, 9]],), ([[1, 7], [2, 8], [3, 9], [4, 10], [5, 11], [6, 12]],), ([[5, 5]],), ([],)],
    lambda r, big: ([(lambda a: [a, a + r.randint(0, 6)])(r.randint(1, 8)) for _ in range(7 if big else r.randint(0, 6))],),
    ["0 <= n <= 10^5", "1 <= actual <= minimum <= 10^4"], ["Google", "Amazon"]))


def _couples(r, big):
    n = 150 if big else r.randint(1, 6)
    row = list(range(2 * n))
    r.shuffle(row)
    return (row,)


A(X("Couples Holding Hands", "Hard", "Exchange argument", "min_swaps_couples", "row: List[int]", "int",
    "2n people sit in a row of 2n seats; `row[i]` is the person in seat i. Persons 2k and 2k + 1 are a couple. Seats (0, 1), (2, 3), … are bench pairs. A swap exchanges any two people. Return the minimum number of swaps so that every couple shares a bench.",
    '''
def min_swaps_couples(row):
    row = row[:]
    pos = {p: i for i, p in enumerate(row)}
    swaps = 0
    for i in range(0, len(row), 2):
        partner = row[i] ^ 1                   # 2k <-> 2k + 1
        if row[i + 1] != partner:
            j = pos[partner]                   # bring the partner next to row[i]
            pos[row[i + 1]], pos[partner] = j, i + 1
            row[i + 1], row[j] = row[j], row[i + 1]
            swaps += 1
    return swaps
''', '''
def min_swaps_couples(row):
    n = len(row) // 2
    parent = list(range(n))                    # union-find over couples sharing a bench
    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x
    for i in range(0, len(row), 2):
        a, b = find(row[i] // 2), find(row[i + 1] // 2)
        if a != b:
            parent[a] = b
    return n - sum(1 for c in range(n) if find(c) == c)   # each cycle of k couples needs k - 1 swaps
''', "Fix the benches left to right: if the person on the right isn't the partner of the person on the left, swap the partner in.",
    "1) Look at bench (i, i + 1). The partner of row[i] is row[i] XOR 1. 2) If row[i + 1] is already the partner, move on. Otherwise swap the partner into seat i + 1 (keep a position map so you can find them in O(1)). 3) Each swap seats one couple for good and never breaks a completed bench. 4) Why is this minimal? Draw a graph with one node per couple and an edge for every bench, joining the two couples sitting there. It splits into cycles; a cycle with k couples needs exactly k − 1 swaps, and the greedy uses exactly that many.",
    "O(n)", "O(n)",
    [([0, 2, 1, 3],), ([3, 2, 0, 1],), ([0, 1],), ([5, 4, 2, 6, 3, 1, 0, 7],), ([1, 2, 3, 0],)],
    _couples, ["2 <= len(row) <= 2 * 10^4, even", "row is a permutation of 0 .. len(row) − 1"], ["Google", "Amazon"]))

A(X("Smallest Range After Adding Plus or Minus K", "Hard", "Sorting greedy", "smallest_range_pm_k", "nums: List[int]; k: int", "int",
    "For every element you must either add `k` to it or subtract `k` from it. Return the smallest possible difference between the maximum and minimum of the resulting array.",
    '''
def smallest_range_pm_k(nums, k):
    a = sorted(nums)
    best = a[-1] - a[0]                    # everyone moves the same way
    for i in range(len(a) - 1):            # a[0..i] go up, a[i+1..] go down
        high = max(a[i] + k, a[-1] - k)
        low = min(a[0] + k, a[i + 1] - k)
        best = min(best, high - low)
    return best
''', '''
def smallest_range_pm_k(nums, k):
    n = len(nums)
    best = None
    for m in range(1 << n):
        b = [x + k if m >> i & 1 else x - k for i, x in enumerate(nums)]
        d = max(b) - min(b)
        best = d if best is None else min(best, d)
    return best
''', "After sorting, some prefix goes up by k and the rest goes down by k.",
    "1) Sort the array. If a larger element goes up while a smaller one goes down, swapping their choices never widens the range — so in some optimal answer the small elements go up and the large ones go down. 2) That means there is a split point i: a[0..i] get +k and a[i+1..] get −k. 3) For a split, the maximum is max(a[i] + k, a[n−1] − k) and the minimum is min(a[0] + k, a[i+1] − k). 4) Try every split (and the case where all move the same way, giving a[n−1] − a[0]) and keep the smallest range.",
    "O(n log n)", "O(1) besides sorting",
    [([1], 0), ([0, 10], 2), ([1, 3, 6], 3), ([7, 8, 8], 5), ([4, 1, 8, 10], 3)],
    lambda r, big: (rl(r, 12 if big else r.randint(1, 8), 0, 20), r.randint(0, 10)),
    ["1 <= len(nums) <= 10^4", "0 <= nums[i], k <= 10^4"], ["Google", "Amazon", "Adobe"]))

A(X("Minimum Cost Tree From Leaf Values", "Hard", "Exchange argument", "mct_from_leaf_values", "arr: List[int]", "int",
    "Consider binary trees where every node has 0 or 2 children, whose leaves, read left to right, are exactly `arr`. Each internal node's value is (largest leaf in its left subtree) × (largest leaf in its right subtree). Return the smallest possible sum of the internal nodes' values.",
    '''
def mct_from_leaf_values(arr):
    stack = [float('inf')]                 # decreasing stack
    cost = 0
    for x in arr:
        while stack[-1] <= x:              # the smaller leaf is removed, paired with its smaller neighbour
            mid = stack.pop()
            cost += mid * min(stack[-1], x)
        stack.append(x)
    while len(stack) > 2:
        cost += stack.pop() * stack[-1]
    return cost
''', '''
def mct_from_leaf_values(arr):
    from functools import lru_cache
    @lru_cache(maxsize=None)
    def best(i, j):                        # leaves arr[i..j]
        if i == j:
            return 0
        return min(best(i, k) + best(k + 1, j) + max(arr[i:k + 1]) * max(arr[k + 1:j + 1]) for k in range(i, j))
    return best(0, len(arr) - 1)
''', "Each internal node 'removes' the smaller of two adjacent values at a cost of their product. Remove the smallest leaf first, pairing it with its smaller neighbour.",
    "1) Building the tree bottom-up is like repeatedly merging two adjacent values a, b: you pay a·b and the merged node keeps max(a, b). So each merge deletes the smaller value. 2) The smallest leaf has to be deleted by some merge, and the cheapest one multiplies it by its smaller neighbour. 3) Doing this greedily is optimal; a decreasing stack does it in O(n): when the incoming x is at least the top, the top is a local minimum — pay top × min(new top, x) and pop. 4) At the end, the stack is decreasing; merge from the right end, paying each neighbouring product.",
    "O(n)", "O(n)",
    [([6, 2, 4],), ([4, 11],), ([5],), ([1, 2, 3, 4],), ([3, 1, 3],)],
    lambda r, big: (rl(r, 40 if big else r.randint(1, 8), 1, 15),),
    ["1 <= len(arr) <= 40", "1 <= arr[i] <= 15"], ["Amazon", "Google"]))


def _events(r, big):
    n = 100 if big else r.randint(0, 8)
    return ([(lambda s: [s, s + r.randint(0, 4)])(r.randint(1, 80 if big else 8)) for _ in range(n)],)


A(X("Attend the Most One-Day Events", "Hard", "Interval scheduling", "max_events", "events: List[List[int]]", "int",
    "`events[i] = [start, end]` means event i can be attended on any single day d with start ≤ d ≤ end. You can attend at most one event per day. Return the maximum number of events you can attend.",
    '''
def max_events(events):
    import heapq
    events = sorted(events)
    open_ends = []                         # end days of events that have started
    i, day, attended = 0, 0, 0
    while i < len(events) or open_ends:
        if not open_ends:
            day = max(day, events[i][0])   # jump over idle days
        while i < len(events) and events[i][0] <= day:
            heapq.heappush(open_ends, events[i][1])
            i += 1
        while open_ends and open_ends[0] < day:
            heapq.heappop(open_ends)       # expired
        if open_ends:
            heapq.heappop(open_ends)       # attend the event that ends soonest
            attended += 1
        day += 1
    return attended
''', '''
def max_events(events):
    match = {}                             # day -> event (maximum bipartite matching)
    def place(i, seen):
        s, e = events[i]
        for d in range(s, e + 1):
            if d not in seen:
                seen.add(d)
                if d not in match or place(match[d], seen):
                    match[d] = i
                    return True
        return False
    return sum(place(i, set()) for i in range(len(events)))
''', "Each day, attend the available event that ends soonest.",
    "1) Sort events by start day and sweep the days in order. 2) Push the end day of every event that has started into a min-heap, and throw away events whose end day has passed. 3) On each day, attend the event with the smallest end day: it is the most urgent, and any other choice can be swapped for it without losing an event (the classic exchange argument). 4) If nothing is open, jump straight to the next start day. Each event is pushed and popped once.",
    "O(n log n + D) where D is the span of days", "O(n)",
    [([[1, 2], [2, 3], [3, 4]],), ([[1, 2], [2, 3], [3, 4], [1, 2]],), ([[1, 1], [1, 1], [1, 1]],), ([],), ([[1, 5], [1, 5], [1, 5], [2, 3], [2, 3]],)],
    _events, ["0 <= n <= 10^5", "1 <= start <= end <= 10^5"], ["Google", "Amazon"]))


def _board(r, big):
    m, n = (6, 6) if big else (r.randint(1, 5), r.randint(1, 5))
    return (rl(r, m - 1, 1, 9), rl(r, n - 1, 1, 9))


A(X("Minimum Cost to Cut a Board Into Squares", "Hard", "Sorting greedy", "min_cut_cost", "horizontal: List[int]; vertical: List[int]", "int",
    "A board of m × n unit squares must be cut into its m·n unit squares. `horizontal[i]` is the cost of cutting along horizontal line i (there are m − 1 such lines) and `vertical[j]` the cost along vertical line j (n − 1 lines). A cut goes through one piece at a time, so a line that crosses k pieces is paid k times. Return the minimum total cost.",
    '''
def min_cut_cost(horizontal, vertical):
    cuts = sorted([(c, 'h') for c in horizontal] + [(c, 'v') for c in vertical], reverse=True)
    rows = cols = 1                    # current number of horizontal / vertical pieces
    cost = 0
    for c, kind in cuts:               # most expensive line first, while it crosses few pieces
        if kind == 'h':
            cost += c * cols           # a horizontal line crosses every column of pieces
            rows += 1
        else:
            cost += c * rows
            cols += 1
    return cost
''', '''
def min_cut_cost(horizontal, vertical):
    from functools import lru_cache
    @lru_cache(maxsize=None)
    def best(r1, r2, c1, c2):          # piece made of rows r1..r2-1 and columns c1..c2-1
        options = []
        for h in range(r1 + 1, r2):    # horizontal line h separates row h-1 from row h
            options.append(horizontal[h - 1] + best(r1, h, c1, c2) + best(h, r2, c1, c2))
        for v in range(c1 + 1, c2):
            options.append(vertical[v - 1] + best(r1, r2, c1, v) + best(r1, r2, v, c2))
        return min(options) if options else 0
    return best(0, len(horizontal) + 1, 0, len(vertical) + 1)
''', "Every line must be cut eventually; make the expensive lines go first, while they cross the fewest pieces.",
    "1) A horizontal line is paid once for every vertical strip that exists when it is cut, and vice versa. 2) So the cost of a line is its price times the number of pieces in the other direction at that moment, which only grows over time. 3) Exchange argument: if a cheaper line is cut right before a more expensive line of the other direction, swapping them lowers (or keeps) the total. 4) Hence sort all lines by cost, most expensive first, and keep counters of horizontal and vertical pieces: a horizontal cut costs c × (vertical pieces), a vertical cut costs c × (horizontal pieces).",
    "O((m + n) log(m + n))", "O(m + n)",
    [([2, 1, 3, 1, 4], [4, 1, 2]), ([1, 1, 1], [1, 1, 1]), ([], []), ([5], []), ([2], [3])],
    _board, ["1 <= m, n <= 10^5", "1 <= costs <= 10^3"], ["Amazon", "Microsoft", "Samsung"]))


# ====================================================================== Advanced
def _maxnum(r, big):
    a, b = rl(r, r.randint(0, 5), 0, 9), rl(r, r.randint(0, 5), 0, 9)
    return (a, b, r.randint(0, len(a) + len(b)))


A(X("Create the Maximum Number From Two Arrays", "Advanced", "Exchange argument", "max_number", "nums1: List[int]; nums2: List[int]; k: int", "List[int]",
    "`nums1` and `nums2` hold digits. Build a number of exactly `k` digits (k ≤ len(nums1) + len(nums2)) by picking digits from both arrays, keeping the relative order of the digits taken from each array. Return the largest such number as a list of digits.",
    '''
def max_number(nums1, nums2, k):
    def best_subseq(a, t):             # largest subsequence of length t (monotonic stack)
        drop = len(a) - t
        st = []
        for x in a:
            while drop and st and st[-1] < x:
                st.pop()
                drop -= 1
            st.append(x)
        return st[:t]
    def merge(a, b):                   # take from the lexicographically larger remainder
        out = []
        while a or b:
            if a > b:
                out.append(a.pop(0))
            else:
                out.append(b.pop(0))
        return out
    best = []
    for i in range(max(0, k - len(nums2)), min(k, len(nums1)) + 1):
        cand = merge(best_subseq(nums1, i), best_subseq(nums2, k - i))
        best = max(best, cand)
    return best
''', '''
def max_number(nums1, nums2, k):
    from itertools import combinations
    def merges(a, b):
        if not a:
            yield list(b)
            return
        if not b:
            yield list(a)
            return
        for rest in merges(a[1:], b):
            yield [a[0]] + rest
        for rest in merges(a, b[1:]):
            yield [b[0]] + rest
    best = []
    for i in range(0, k + 1):
        if i > len(nums1) or k - i > len(nums2):
            continue
        for ia in combinations(range(len(nums1)), i):
            for ib in combinations(range(len(nums2)), k - i):
                for m in merges([nums1[x] for x in ia], [nums2[x] for x in ib]):
                    best = max(best, m)
    return best
''', "Split k as i digits from nums1 and k − i from nums2; for a fixed split, take the best subsequence of each and merge them greedily.",
    "1) Try every split i + (k − i) = k that the array lengths allow. 2) For one array and a length t, the largest subsequence of length t comes from a monotonic stack: pop smaller digits while you can still afford to drop digits, then push. 3) Merge the two subsequences into the largest interleaving: at each step take from the array whose remaining part is lexicographically larger (comparing the whole remainder breaks ties between equal leading digits correctly). 4) Keep the largest result over all splits. Python's list comparison does the lexicographic compare.",
    "O(k · (m + n)²) with the simple merge", "O(m + n)",
    [([3, 4, 6, 5], [9, 1, 2, 5, 8, 3], 5), ([6, 7], [6, 0, 4], 5), ([3, 9], [8, 9], 3), ([], [], 0), ([1], [], 1), ([2, 5, 6, 4, 4, 0], [7, 3, 8, 0, 6, 5, 7, 6, 2], 15)],
    _maxnum, ["0 <= m, n <= 500", "0 <= k <= m + n"], ["Google", "Amazon"]))


def _wash(r, big):
    n = r.randint(1, 4)
    if r.random() < 0.8:
        avg = r.randint(0, 2)
        a = [avg] * n
        for _ in range(r.randint(0, 4)):
            i, j = r.randrange(n), r.randrange(n)
            if a[i]:
                a[i] -= 1
                a[j] += 1
        return (a,)
    return (rl(r, n, 0, 3),)


A(X("Super Washing Machines", "Advanced", "Exchange argument", "find_min_moves", "machines: List[int]", "int",
    "Washing machines stand in a row and `machines[i]` is the number of dresses in machine i. In one move you choose any set of machines, and each chosen machine passes one of its dresses to one of its neighbours (all at the same time). Return the minimum number of moves to make every machine hold the same number of dresses, or -1 if that's impossible.",
    '''
def find_min_moves(machines):
    total, n = sum(machines), len(machines)
    if total % n:
        return -1
    avg = total // n
    flow = best = 0
    for x in machines:
        extra = x - avg
        flow += extra                       # dresses that must cross the boundary to the right of this machine
        best = max(best, abs(flow), extra)  # a boundary carries one per move; a machine gives one per move
    return best
''', '''
def find_min_moves(machines):
    from collections import deque
    from itertools import product
    n, total = len(machines), sum(machines)
    if total % n:
        return -1
    goal = tuple([total // n] * n)
    start = tuple(machines)
    dist = {start: 0}
    q = deque([start])
    while q:
        s = q.popleft()
        if s == goal:
            return dist[s]
        for choice in product((0, -1, 1), repeat=n):   # each machine: pass nothing, left or right
            t = list(s)
            ok = True
            for i, c in enumerate(choice):
                if c == 0:
                    continue
                j = i + c
                if not 0 <= j < n or s[i] == 0:
                    ok = False
                    break
                t[i] -= 1
                t[j] += 1
            if ok:
                t = tuple(t)
                if t not in dist:
                    dist[t] = dist[s] + 1
                    q.append(t)
''', "Look at each boundary between machines: how many dresses must cross it? Also a machine with a big surplus can give away only one dress per move.",
    "1) If the total isn't divisible by n, return -1. Otherwise every machine must end with avg = total / n. 2) Let extra_i = machines[i] − avg and let flow_i be the prefix sum of extras up to i: exactly |flow_i| dresses must cross the boundary between machine i and i + 1, and at most one crosses it per move, so the answer is at least |flow_i|. 3) A machine with a surplus extra_i > 0 can hand out only one dress per move (to either side), so the answer is at least extra_i. (A deficit can be filled from both sides at once, so it gives no extra bound.) 4) The maximum of all these lower bounds is achievable, which is the known result for this problem; one pass computes it.",
    "O(n)", "O(1)",
    [([1, 0, 5],), ([0, 3, 0],), ([0, 2, 0],), ([4],), ([0, 0, 11, 5],), ([2, 2, 2],)],
    _wash, ["1 <= n <= 10^4", "0 <= machines[i] <= 10^5"], ["Google", "Amazon"]))


def _pills(r, big):
    n, m = r.randint(0, 6), r.randint(0, 6)
    return (rl(r, n, 1, 12), rl(r, m, 1, 12), r.randint(0, m), r.randint(0, 6))


A(X("Maximum Tasks Assignable With Strength Pills", "Advanced", "Sorting greedy", "max_task_assign", "tasks: List[int]; workers: List[int]; pills: int; strength: int", "int",
    "Task i needs strength `tasks[i]`, worker j has strength `workers[j]`. Each worker can do at most one task, and only one whose requirement is ≤ their strength. You have `pills` magic pills; a worker who takes one (at most one each) gains `strength`. Return the maximum number of tasks that can be completed.",
    '''
def max_task_assign(tasks, workers, pills, strength):
    from collections import deque
    tasks, workers = sorted(tasks), sorted(workers)
    def can(k):                        # easiest k tasks with the strongest k workers?
        if k > len(workers):
            return False
        avail = deque()                # tasks (ascending) that the current worker could do with a pill
        left = pills
        t = 0
        for w in workers[len(workers) - k:]:       # weakest of the chosen workers first
            while t < k and tasks[t] <= w + strength:
                avail.append(tasks[t])
                t += 1
            if not avail:
                return False
            if avail[0] <= w:          # can do the easiest open task without a pill
                avail.popleft()
            elif left:                 # with a pill, take the hardest task it allows
                avail.pop()
                left -= 1
            else:
                return False
        return True
    lo, hi = 0, min(len(tasks), len(workers))
    while lo < hi:                     # feasibility is monotone in k
        mid = (lo + hi + 1) // 2
        if can(mid):
            lo = mid
        else:
            hi = mid - 1
    return lo
''', '''
def max_task_assign(tasks, workers, pills, strength):
    from itertools import combinations
    def matching(ws):
        match = [-1] * len(tasks)
        def place(i, seen):
            for j, t in enumerate(tasks):
                if t <= ws[i] and not seen[j]:
                    seen[j] = True
                    if match[j] == -1 or place(match[j], seen):
                        match[j] = i
                        return True
            return False
        return sum(place(i, [False] * len(tasks)) for i in range(len(ws)))
    best = 0
    m = len(workers)
    for p in range(0, min(pills, m) + 1):
        for chosen in combinations(range(m), p):
            ws = [w + (strength if j in chosen else 0) for j, w in enumerate(workers)]
            best = max(best, matching(ws))
    return best
''', "Binary search on the answer k: it's always best to try the k easiest tasks with the k strongest workers.",
    "1) If k tasks can be done, the k easiest tasks can be done by the k strongest workers, and fewer tasks are also possible — so binary search on k. 2) To test k: go through the chosen workers from weakest to strongest. Keep a deque of tasks (in increasing order) that this worker could do with a pill, adding new tasks as the worker strength grows. 3) If the worker can do the easiest open task without a pill, do it (the easiest task is the one nobody else needs more). 4) Otherwise use a pill (if any is left) and do the HARDEST task the pill allows — a pill is precious, so spend it where it matters most. 5) If neither works, k is infeasible.",
    "O(n log n + m log m + (n + m) log n)", "O(n)",
    [([3, 2, 1], [0, 3, 3], 1, 1), ([5, 4], [0, 0, 0], 1, 5), ([10, 15, 30], [0, 10, 10, 10, 10], 3, 10), ([5, 9, 8, 5, 9], [1, 6, 4, 2, 6], 1, 5), ([], [3], 0, 0)],
    _pills, ["0 <= n, m <= 5 * 10^4", "0 <= pills <= m", "0 <= tasks[i], workers[j], strength <= 10^9"], ["Google", "Amazon"]))


def _pal(r, big):
    n = r.randint(0, 4) if not big else 4
    half = [r.choice("abc") for _ in range(n)]
    mid = [r.choice("abc")] if r.random() < 0.5 else []
    s = half + mid + half[::-1]
    r.shuffle(s)
    return ("".join(s),)


A(X("Minimum Adjacent Swaps to Make a Palindrome", "Advanced", "Exchange argument", "min_moves_to_palindrome", "s: str", "int",
    "`s` can be rearranged into a palindrome. In one move you swap two adjacent characters. Return the minimum number of moves to turn `s` into a palindrome.",
    '''
def min_moves_to_palindrome(s):
    s = list(s)
    moves = 0
    while len(s) > 1:
        j = len(s) - 1 - s[::-1].index(s[0])   # last occurrence of the first character
        if j == 0:                             # s[0] is the odd one out: it belongs in the middle
            moves += len(s) // 2
            s.pop(0)
            continue
        moves += len(s) - 1 - j                # bring that copy to the right end
        s.pop(j)
        s.pop(0)
    return moves
''', '''
def min_moves_to_palindrome(s):
    from collections import deque
    dist = {s: 0}
    q = deque([s])
    while q:
        t = q.popleft()
        if t == t[::-1]:
            return dist[t]
        for i in range(len(t) - 1):
            u = t[:i] + t[i + 1] + t[i] + t[i + 2:]
            if u not in dist:
                dist[u] = dist[t] + 1
                q.append(u)
''', "Match the leftmost character with its closest copy from the right end, peel both off, and repeat.",
    "1) Look at the first character c. It must end up paired with some copy of c at the mirrored position. 2) Use the copy that is closest to the right end: moving it to the end costs (distance to the end) swaps, and choosing a farther copy would cost more without helping the rest. 3) Remove both ends and repeat on the middle part. 4) If the first character has no other copy, it is the single middle character: account for the n // 2 moves needed to shift it to the centre and continue without it (equivalently, deal with it later — the count is the same). 5) Summing the moves gives the minimum; the order of the remaining characters is unchanged by the removals.",
    "O(n²)", "O(n)",
    [("aabb",), ("letelt",), ("",), ("a",), ("abcba",), ("bba",)],
    _pal, ["0 <= len(s) <= 2000", "s can be rearranged into a palindrome"], ["Google", "Amazon"]))


def _fuel(r, big):
    n = 200 if big else r.randint(0, 6)
    target = r.randint(1, 3000 if big else 60)
    pos = sorted(r.sample(range(1, target), min(n, target - 1))) if target > 1 else []
    return (target, r.randint(1, 300 if big else 25), [[p, r.randint(1, 300 if big else 25)] for p in pos])


A(X("Fewest Refuelling Stops to Reach the Destination", "Advanced", "Reach tracking", "min_refuel_stops", "target: int; start_fuel: int; stations: List[List[int]]", "int",
    "A car drives east from position 0 to position `target`, using one litre per kilometre, and starts with `start_fuel` litres in an unlimited tank. `stations[i] = [position, fuel]` (positions strictly increasing) — stopping there adds all of that station's fuel. Return the minimum number of stops needed to reach `target`, or -1 if it can't be reached. Arriving with exactly 0 fuel counts as arriving.",
    '''
def min_refuel_stops(target, start_fuel, stations):
    import heapq
    passed = []                         # fuel of stations we drove past (max-heap via negatives)
    fuel, stops, i = start_fuel, 0, 0
    while fuel < target:                # fuel = how far we can get
        while i < len(stations) and stations[i][0] <= fuel:
            heapq.heappush(passed, -stations[i][1])
            i += 1
        if not passed:
            return -1
        fuel += -heapq.heappop(passed)  # pretend we stopped at the best station we passed
        stops += 1
    return stops
''', '''
def min_refuel_stops(target, start_fuel, stations):
    n = len(stations)
    reach = [start_fuel] + [0] * n      # reach[k]: furthest position reachable with k stops
    for pos, fuel in stations:
        for k in range(n - 1, -1, -1):
            if reach[k] >= pos:
                reach[k + 1] = max(reach[k + 1], reach[k] + fuel)
    for k in range(n + 1):
        if reach[k] >= target:
            return k
    return -1
''', "Drive as far as you can; when you run dry, retroactively stop at the biggest station you passed.",
    "1) Keep `fuel` as the furthest position you can reach with the stops chosen so far. 2) Every station at or before that position could have been used, so push its fuel into a max-heap. 3) If you can't reach the target, you need one more stop — and the best choice is the station with the most fuel among those you passed (any stop gives +1 to the count, so take the biggest gain). 4) Pop it, add its fuel, count a stop, and continue. 5) If the heap is empty while you're stuck, the target is unreachable.",
    "O(n log n)", "O(n)",
    [(1, 1, []), (100, 1, [[10, 100]]), (100, 10, [[10, 60], [20, 30], [30, 30], [60, 40]]), (50, 50, [[25, 25]]), (100, 25, [[25, 25], [50, 25], [75, 25]])],
    _fuel, ["1 <= target, start_fuel <= 10^9", "0 <= n <= 500"], ["Google", "Amazon", "Flipkart"]))

A(X("Maximum Running Time of N Computers", "Advanced", "Sorting greedy", "max_run_time", "n: int; batteries: List[int]", "int",
    "You want to run `n` computers at the same time. `batteries[i]` is the number of minutes battery i can power a computer. Each computer uses one battery at a time; at any whole minute you may move batteries between computers instantly (a battery may be used by different computers over time, but by only one at a time). Return the maximum number of minutes all n computers can run simultaneously.",
    '''
def max_run_time(n, batteries):
    b = sorted(batteries)
    total = sum(b)
    while b[-1] > total // n:           # a battery bigger than the average can't be fully used
        total -= b.pop()                # give it its own computer for the whole time
        n -= 1
    return total // n
''', '''
def max_run_time(n, batteries):
    # T minutes are possible iff the batteries can supply n * T minutes with each giving at most T
    t = sum(batteries) // n
    while t > 0 and sum(min(x, t) for x in batteries) < n * t:
        t -= 1
    return t
''', "A battery can contribute at most T minutes to a run of T minutes. Very large batteries should simply be dedicated to one computer.",
    "1) Running for T minutes needs n·T battery-minutes, and one battery can contribute at most T of them (it can't power two computers at once). Conversely, if Σ min(b, T) ≥ n·T, the batteries can be scheduled. 2) If the largest battery is larger than the current average total/n, it can power one computer for the entire run by itself, so remove it and one computer. 3) Repeat until every remaining battery is at most the average. 4) Then the batteries can be shared perfectly, so the answer is ⌊remaining total / remaining computers⌋.",
    "O(m log m)", "O(m)",
    [(2, [3, 3, 3]), (2, [1, 1, 1, 1]), (1, [5]), (3, [10, 10, 3, 5]), (2, [100, 1, 1])],
    lambda r, big: (lambda b: (r.randint(1, len(b)), b))(rl(r, 300 if big else r.randint(1, 8), 1, 50)),
    ["1 <= n <= len(batteries) <= 10^5", "1 <= batteries[i] <= 10^9"], ["Google", "Amazon"]))

A(X("Two-Machine Flow Shop Scheduling", "Advanced", "Exchange argument", "min_makespan_two_machines", "jobs: List[List[int]]", "int",
    "Every job `[a, b]` must first be processed on machine 1 for a minutes and then on machine 2 for b minutes. Each machine handles one job at a time, and both machines process the jobs in the same order, which you choose. Return the minimum time at which the last job finishes on machine 2.",
    '''
def min_makespan_two_machines(jobs):
    # Johnson's rule: jobs with a < b first by increasing a, then the rest by decreasing b
    first = sorted((j for j in jobs if j[0] < j[1]), key=lambda j: j[0])
    last = sorted((j for j in jobs if j[0] >= j[1]), key=lambda j: -j[1])
    t1 = t2 = 0
    for a, b in first + last:
        t1 += a                     # machine 1 finishes this job
        t2 = max(t2, t1) + b        # machine 2 starts when both it and the job are ready
    return t2
''', '''
def min_makespan_two_machines(jobs):
    from itertools import permutations
    best = None
    for order in permutations(jobs):
        t1 = t2 = 0
        for a, b in order:
            t1 += a
            t2 = max(t2, t1) + b
        best = t2 if best is None else min(best, t2)
    return best or 0
''', "Johnson's rule: jobs that are quick on machine 1 should go early, jobs that are quick on machine 2 should go late.",
    "1) Machine 2 idles at the start until the first job leaves machine 1, and machine 1 is useless after its last job — so put short first-stage jobs at the front and short second-stage jobs at the back. 2) Johnson's rule makes this precise: split the jobs into those with a < b (sort them by increasing a, put them first) and the rest (sort by decreasing b, put them last). 3) An exchange argument shows that swapping any adjacent pair that violates min(a_i, b_j) ≤ min(a_j, b_i) never increases the makespan, so this order is optimal. 4) Simulate: machine 1 finishes at the running sum of a; machine 2 starts each job at max(its own free time, the time machine 1 finished it).",
    "O(n log n)", "O(n)",
    [([[3, 2], [1, 4], [5, 3]],), ([[5, 2], [1, 6], [9, 7], [3, 8], [10, 4]],), ([],), ([[4, 4]],), ([[2, 1], [2, 1], [1, 2]],)],
    lambda r, big: ([[r.randint(1, 10), r.randint(1, 10)] for _ in range(7 if big else r.randint(0, 6))],),
    ["0 <= n <= 10^5", "1 <= a, b <= 10^4"], ["Amazon", "Goldman Sachs", "Microsoft"]))


def _moore(r, big):
    n = 200 if big else r.randint(0, 8)
    return ([[r.randint(1, 10), r.randint(1, 200 if big else 25)] for _ in range(n)],)


A(X("Most Jobs Finished Before Their Deadlines", "Advanced", "Exchange argument", "max_on_time_jobs", "jobs: List[List[int]]", "int",
    "`jobs[i] = [duration, deadline]`. One machine processes jobs one at a time, starting at time 0; job i counts only if it finishes by its deadline. Jobs you don't schedule are simply skipped. Return the maximum number of jobs that can finish on time.",
    '''
def max_on_time_jobs(jobs):
    import heapq
    taken = []                          # durations of scheduled jobs (max-heap)
    time = 0
    for duration, deadline in sorted(jobs, key=lambda j: j[1]):   # earliest deadline first
        heapq.heappush(taken, -duration)
        time += duration
        if time > deadline:             # too late: drop the longest job so far
            time += heapq.heappop(taken)
    return len(taken)
''', '''
def max_on_time_jobs(jobs):
    INF = float('inf')
    n = len(jobs)
    least = [0] + [INF] * n             # least[c]: smallest total time of c on-time jobs (EDF order)
    for duration, deadline in sorted(jobs, key=lambda j: j[1]):
        for c in range(n - 1, -1, -1):
            if least[c] + duration <= deadline:
                least[c + 1] = min(least[c + 1], least[c] + duration)
    return max(c for c in range(n + 1) if least[c] < INF)
''', "Process jobs by deadline; when the current schedule becomes late, throw out its longest job.",
    "1) Any set of on-time jobs can be run in earliest-deadline order, so process jobs sorted by deadline. 2) Add each job to the schedule. If the total time now exceeds this job's deadline, one job must go — remove the one with the longest duration (keep durations in a max-heap). 3) Removing the longest job keeps the count the same as removing any other, but frees the most time for the future, so it is never worse (this is the Moore–Hodgson algorithm). 4) The jobs left in the heap all finish on time; their number is the answer.",
    "O(n log n)", "O(n)",
    [([[100, 200], [200, 1300], [1000, 1250], [2000, 3200]],), ([[1, 2]],), ([[3, 2], [4, 3]],), ([],), ([[5, 5], [4, 6], [2, 6]],)],
    _moore, ["0 <= n <= 10^4", "1 <= duration, deadline <= 10^4"], ["Google", "Amazon", "Microsoft"]))


# ====================================================================== families
FAMILIES = [Fam(f"greedy-{d.lower()}", variants=[v for v in ALL if v["diff"] == d], topic=T) for d in ("Basic", "Easy", "Medium", "Hard", "Advanced")]
FAMILIES = [f for f in FAMILIES if f]
