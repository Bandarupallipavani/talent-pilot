"""Intervals: overlap tests, merging, insertion, sweep lines, calendars, covering and the skyline.

Oracles mark unit cells on a small integer line or grid (or simulate step by step), so they share no code with the
sort-and-sweep solutions. Intervals are closed [start, end] unless the statement says half-open."""
from _fam import Fam
from f17_graphs import X, PROD

T = "Intervals"
SVC = ["TCS", "Infosys", "Wipro", "Accenture", "Cognizant"]
ALL = []
A = ALL.append


def iv(r, lo=0, hi=20, maxlen=6):
    a = r.randint(lo, hi)
    return [a, a + r.randint(0, maxlen)]


def ivs(r, big, n_small=(0, 7), n_big=40, lo=0, hi=30, maxlen=6):
    n = n_big if big else r.randint(*n_small)
    return [iv(r, lo, hi, maxlen) for _ in range(n)]


def disjoint_sorted(r, k, lo=0, step=(1, 5), length=(0, 4)):
    out, x = [], lo
    for _ in range(k):
        x += r.randint(*step)
        e = x + r.randint(*length)
        out.append([x, e])
        x = e + 1
    return out


# ====================================================================== Basic
A(X("Do Two Intervals Overlap?", "Basic", "Overlap counting", "intervals_overlap", "a: List[int]; b: List[int]", "bool",
    "Given two closed intervals a = [s1, e1] and b = [s2, e2], return True if they share at least one point.",
    '''
def intervals_overlap(a, b):
    return max(a[0], b[0]) <= min(a[1], b[1])
''', '''
def intervals_overlap(a, b):
    return any(b[0] <= x <= b[1] for x in range(a[0], a[1] + 1))
''', "Two intervals overlap when the later start is not after the earlier end.",
    "1) The overlap, if any, starts at max(s1, s2) and ends at min(e1, e2). 2) It exists exactly when that start ≤ that end. 3) Touching endpoints count as overlapping for closed intervals.",
    "O(1)", "O(1)",
    [([1, 3], [2, 6]), ([1, 2], [3, 4]), ([1, 5], [5, 9]), ([4, 4], [1, 10])],
    lambda r, big: (iv(r), iv(r)), ["0 ≤ s ≤ e ≤ 10^9"], SVC + ["Amazon"]))

A(X("Intersection of Two Intervals", "Basic", "Overlap counting", "interval_intersection_pair", "a: List[int]; b: List[int]", "List[int]",
    "Return the intersection of the closed intervals `a` and `b` as [start, end], or an empty list if they don't overlap.",
    '''
def interval_intersection_pair(a, b):
    lo, hi = max(a[0], b[0]), min(a[1], b[1])
    return [lo, hi] if lo <= hi else []
''', '''
def interval_intersection_pair(a, b):
    common = [x for x in range(a[0], a[1] + 1) if b[0] <= x <= b[1]]
    return [common[0], common[-1]] if common else []
''', "The intersection runs from the later start to the earlier end.",
    "1) lo = max of the starts, hi = min of the ends. 2) If lo ≤ hi that's the intersection; otherwise it's empty.",
    "O(1)", "O(1)",
    [([1, 5], [3, 9]), ([1, 2], [4, 5]), ([2, 2], [2, 7])],
    lambda r, big: (iv(r), iv(r)), ["0 ≤ s ≤ e ≤ 10^9"], SVC))

A(X("Count Intervals Containing a Point", "Basic", "Overlap counting", "count_containing", "intervals: List[List[int]]; point: int", "int",
    "Return how many of the closed `intervals` contain `point`.",
    '''
def count_containing(intervals, point):
    return sum(1 for s, e in intervals if s <= point <= e)
''', '''
def count_containing(intervals, point):
    c = 0
    for s, e in intervals:
        if point in range(s, e + 1):
            c += 1
    return c
''', "Check s ≤ point ≤ e for each interval.",
    "1) A closed interval [s, e] contains p when s ≤ p ≤ e. 2) Count them. For many queries, sort starts and ends and binary search instead.",
    "O(n)", "O(1)",
    [([[1, 4], [2, 3], [5, 8]], 3), ([[1, 4], [2, 3], [5, 8]], 9), ([], 0)],
    lambda r, big: (ivs(r, big), r.randint(0, 35)), ["0 ≤ n ≤ 10^5"], SVC))

A(X("Longest Interval", "Basic", "Sort and sweep", "longest_interval", "intervals: List[List[int]]", "List[int]",
    "Return the interval with the largest length (end − start). On a tie return the one that appears first.",
    '''
def longest_interval(intervals):
    best = intervals[0]
    for s, e in intervals[1:]:
        if e - s > best[1] - best[0]:
            best = [s, e]
    return best
''', '''
def longest_interval(intervals):
    lengths = [e - s for s, e in intervals]
    return intervals[lengths.index(max(lengths))]
''', "Track the best interval while scanning; only replace it on a strictly longer one.",
    "1) Start with the first interval. 2) Replace the best only when a strictly longer interval appears, so ties keep the earliest.",
    "O(n)", "O(1)",
    [([[1, 3], [2, 7], [4, 9]],), ([[5, 5]],), ([[0, 2], [3, 5]],)],
    lambda r, big: (ivs(r, big, (1, 7)),), ["1 ≤ n ≤ 10^5"], SVC))

A(X("Union of Two Intervals", "Basic", "Merging", "union_two", "a: List[int]; b: List[int]", "List[List[int]]",
    "Return the union of two closed intervals as a sorted list of disjoint intervals: one interval if they overlap or touch at a point, otherwise both, ordered by start.",
    '''
def union_two(a, b):
    x, y = sorted([a, b])
    if y[0] <= x[1]:
        return [[x[0], max(x[1], y[1])]]
    return [x, y]
''', '''
def union_two(a, b):
    if any(b[0] <= x <= b[1] for x in range(a[0], a[1] + 1)):      # they share a point
        return [[min(a[0], b[0]), max(a[1], b[1])]]
    return sorted([a, b])
''', "Sort the two intervals by start; they merge if the second starts no later than the first ends.",
    "1) Put the interval with the smaller start first. 2) If the second starts at or before the first's end, return one interval ending at the larger end. 3) Otherwise return both in order.",
    "O(1)", "O(1)",
    [([1, 3], [2, 6]), ([5, 8], [1, 2]), ([1, 4], [4, 5]), ([1, 2], [3, 4])],
    lambda r, big: (iv(r), iv(r)), ["0 ≤ s ≤ e ≤ 10^9"], SVC))

A(X("Total Free Time in a Day", "Basic", "Sort and sweep", "free_minutes", "day_end: int; meetings: List[List[int]]", "int",
    "A workday runs from minute 0 to `day_end` (half-open: minutes 0 … day_end − 1). `meetings` are half-open intervals [start, end) inside the day that may overlap. Return the number of minutes with no meeting.",
    '''
def free_minutes(day_end, meetings):
    busy, cur_s, cur_e = 0, None, None
    for s, e in sorted(meetings):
        if cur_e is None or s > cur_e:
            if cur_e is not None:
                busy += cur_e - cur_s
            cur_s, cur_e = s, e
        else:
            cur_e = max(cur_e, e)
    if cur_e is not None:
        busy += cur_e - cur_s
    return day_end - busy
''', '''
def free_minutes(day_end, meetings):
    taken = [False] * day_end
    for s, e in meetings:
        for m in range(s, e):
            taken[m] = True
    return taken.count(False)
''', "Merge the meetings, add up the busy time, subtract from the day length.",
    "1) Sort meetings by start. 2) Merge overlapping ones (half-open: [1, 3) and [3, 5) don't overlap but their lengths simply add). 3) Busy time = sum of merged lengths; free = day_end − busy.",
    "O(n log n)", "O(1)",
    [(10, [[1, 3], [2, 5], [7, 8]]), (5, []), (6, [[0, 6]]), (8, [[1, 3], [3, 5]])],
    lambda r, big: (30, [[a, a + r.randint(1, 6)] for a in [r.randint(0, 23) for _ in range(20 if big else r.randint(0, 6))]]), ["1 ≤ day_end ≤ 10^9"], SVC))

# ====================================================================== Easy
A(X("Can Attend All Meetings", "Easy", "Sort and sweep", "can_attend_meetings", "intervals: List[List[int]]", "bool",
    "Meetings are half-open intervals [start, end). Return True if one person can attend all of them (no two overlap; one may start exactly when another ends).",
    '''
def can_attend_meetings(intervals):
    intervals = sorted(intervals)
    return all(intervals[i][1] <= intervals[i + 1][0] for i in range(len(intervals) - 1))
''', '''
def can_attend_meetings(intervals):
    for i in range(len(intervals)):
        for j in range(i + 1, len(intervals)):
            a, b = intervals[i], intervals[j]
            if max(a[0], b[0]) < min(a[1], b[1]):
                return False
    return True
''', "After sorting by start, only neighbours can conflict.",
    "1) Sort by start time. 2) If any meeting starts before the previous one ends, there's a clash. 3) Comparing only neighbours suffices once sorted.",
    "O(n log n)", "O(1)",
    [([[0, 30], [5, 10], [15, 20]],), ([[7, 10], [2, 4]],), ([],), ([[1, 5], [5, 8]],)],
    lambda r, big: ([[a, a + r.randint(1, 5)] for a in [r.randint(0, 40) for _ in range(30 if big else r.randint(0, 5))]],), ["0 ≤ n ≤ 10^4"], PROD + ["Meta"]))

A(X("Insert Interval", "Easy", "Insertion", "insert_interval", "intervals: List[List[int]]; new_interval: List[int]", "List[List[int]]",
    "`intervals` are disjoint, sorted by start and non-touching (there's a gap of at least 1 between consecutive ones). Insert the closed interval `new_interval`, merging where needed, and return the sorted disjoint list.",
    '''
def insert_interval(intervals, new_interval):
    s, e = new_interval
    out, i, n = [], 0, len(intervals)
    while i < n and intervals[i][1] < s:          # entirely before
        out.append(intervals[i]); i += 1
    while i < n and intervals[i][0] <= e:         # overlapping: absorb
        s, e = min(s, intervals[i][0]), max(e, intervals[i][1]); i += 1
    out.append([s, e])
    out.extend(intervals[i:])                      # entirely after
    return out
''', '''
def insert_interval(intervals, new_interval):
    allv = sorted(intervals + [new_interval])
    out = []
    for s, e in allv:
        if out and s <= out[-1][1]:
            out[-1][1] = max(out[-1][1], e)
        else:
            out.append([s, e])
    return out
''', "Three phases: copy intervals that end before the new one, absorb the overlapping ones, copy the rest.",
    "1) Copy every interval that ends before new_interval starts. 2) While intervals start at or before its end, merge them in (extend start and end). 3) Append the merged interval, then the remaining ones. One pass, O(n).",
    "O(n)", "O(n)",
    [([[1, 3], [6, 9]], [2, 5]), ([[1, 2], [3, 5], [6, 7], [8, 10], [12, 16]], [4, 8]), ([], [5, 7]), ([[1, 5]], [6, 8])],
    lambda r, big: (disjoint_sorted(r, 20 if big else r.randint(0, 5), step=(2, 5)), iv(r, 0, 40, 10)), ["0 ≤ n ≤ 10^4"], PROD + ["Google", "LinkedIn"]))

A(X("Summary Ranges", "Easy", "Merging", "summary_ranges", "nums: List[int]", "List[str]",
    "`nums` is sorted and has distinct integers. Return the smallest list of ranges covering exactly these numbers, written \"a->b\" for a range of several numbers or \"a\" for a single number.",
    '''
def summary_ranges(nums):
    out, i = [], 0
    while i < len(nums):
        j = i
        while j + 1 < len(nums) and nums[j + 1] == nums[j] + 1:
            j += 1
        out.append(str(nums[i]) if i == j else f"{nums[i]}->{nums[j]}")
        i = j + 1
    return out
''', '''
def summary_ranges(nums):
    groups = []
    for x in nums:
        if groups and x == groups[-1][-1] + 1:
            groups[-1].append(x)
        else:
            groups.append([x])
    return [str(g[0]) if len(g) == 1 else str(g[0]) + "->" + str(g[-1]) for g in groups]
''', "Extend a run while the next number is exactly one more.",
    "1) Start a run at index i. 2) Advance j while nums[j + 1] = nums[j] + 1. 3) Output a single number or a range, then start the next run after j.",
    "O(n)", "O(1)",
    [([0, 1, 2, 4, 5, 7],), ([0, 2, 3, 4, 6, 8, 9],), ([],), ([-1],)],
    lambda r, big: (sorted(r.sample(range(-10, 40), 30 if big else r.randint(0, 10))),), ["0 ≤ n ≤ 20"], PROD + ["Google"]))

A(X("Total Length Covered by Intervals", "Easy", "Merging", "covered_length", "intervals: List[List[int]]", "int",
    "Intervals are half-open [start, end) on a line. Return the total length covered by at least one interval (overlaps counted once).",
    '''
def covered_length(intervals):
    total, cur_s, cur_e = 0, None, None
    for s, e in sorted(intervals):
        if cur_e is None or s > cur_e:
            if cur_e is not None:
                total += cur_e - cur_s
            cur_s, cur_e = s, e
        else:
            cur_e = max(cur_e, e)
    return total + (cur_e - cur_s if cur_e is not None else 0)
''', '''
def covered_length(intervals):
    cells = set()
    for s, e in intervals:
        cells.update(range(s, e))
    return len(cells)
''', "Merge first, then add the merged lengths.",
    "1) Sort by start. 2) Keep a current merged block; extend it while the next interval starts inside it. 3) When a gap appears, add the block's length and start a new block.",
    "O(n log n)", "O(1)",
    [([[1, 3], [2, 5], [6, 7]],), ([],), ([[0, 10], [2, 3]],), ([[1, 2], [2, 3]],)],
    lambda r, big: ([[a, a + r.randint(0, 7)] for a in [r.randint(0, 30) for _ in range(40 if big else r.randint(0, 7))]],), ["0 ≤ n ≤ 10^5"], PROD))

A(X("Missing Ranges", "Easy", "Sort and sweep", "find_missing_ranges", "nums: List[int]; lower: int; upper: int", "List[List[int]]",
    "`nums` is a sorted list of distinct integers inside [lower, upper]. Return the sorted list of closed ranges [a, b] of integers in [lower, upper] that are missing from nums.",
    '''
def find_missing_ranges(nums, lower, upper):
    out, prev = [], lower - 1
    for x in nums + [upper + 1]:
        if x - prev >= 2:
            out.append([prev + 1, x - 1])
        prev = x
    return out
''', '''
def find_missing_ranges(nums, lower, upper):
    have = set(nums)
    out = []
    for x in range(lower, upper + 1):
        if x not in have:
            if out and out[-1][1] == x - 1:
                out[-1][1] = x
            else:
                out.append([x, x])
    return out
''', "Walk through the numbers with sentinels lower − 1 and upper + 1; every gap of 2 or more is a missing range.",
    "1) Treat lower − 1 as the previous number and append upper + 1 as a final number. 2) Between consecutive numbers p and x, the integers p + 1 … x − 1 are missing if x − p ≥ 2. 3) Collect those ranges.",
    "O(n)", "O(1)",
    [([0, 1, 3, 50, 75], 0, 99), ([-1], -1, -1), ([], 1, 1), ([2, 3], 1, 5)],
    lambda r, big: (lambda lo, hi: (sorted(r.sample(range(lo, hi + 1), r.randint(0, min(10, hi - lo + 1)))), lo, hi))(*sorted([r.randint(-5, 30), r.randint(-5, 30)])),
    ["−10^9 ≤ lower ≤ upper ≤ 10^9"], PROD + ["Google"]))

A(X("Remove Covered Intervals", "Easy", "Sort and sweep", "remove_covered_intervals", "intervals: List[List[int]]", "int",
    "Interval [a, b] is covered by [c, d] if c ≤ a and b ≤ d. Remove every interval covered by another interval in the list and return how many remain. All intervals are distinct.",
    '''
def remove_covered_intervals(intervals):
    remaining, max_end = 0, -1
    for s, e in sorted(intervals, key=lambda x: (x[0], -x[1])):   # same start: longer first
        if e > max_end:
            remaining += 1
            max_end = e
    return remaining
''', '''
def remove_covered_intervals(intervals):
    return sum(1 for i, (a, b) in enumerate(intervals)
               if not any(j != i and c <= a and b <= d for j, (c, d) in enumerate(intervals)))
''', "Sort by start ascending and end descending; an interval is covered exactly when its end doesn't exceed the largest end seen so far.",
    "1) Sort by (start, −end) so for equal starts the longest comes first. 2) Scan, tracking the maximum end so far. 3) An interval whose end is ≤ that maximum starts no earlier and ends no later than some previous interval, so it's covered.",
    "O(n log n)", "O(1)",
    [([[1, 4], [3, 6], [2, 8]],), ([[1, 4], [2, 3]],), ([[0, 10], [5, 12]],), ([[3, 10], [4, 10], [5, 11]],)],
    lambda r, big: (list(map(list, {tuple(iv(r, 0, 25, 8)) for _ in range(30 if big else r.randint(1, 7))})),), ["1 ≤ n ≤ 1000", "intervals are distinct"], PROD + ["Google"]))

A(X("Count Days Without Meetings", "Easy", "Merging", "count_free_days", "days: int; meetings: List[List[int]]", "int",
    "An employee is available on days 1 … `days`. meetings[i] = [start, end] means a meeting on every day from start to end inclusive (meetings may overlap). Return the number of days with no meeting.",
    '''
def count_free_days(days, meetings):
    busy, end = 0, 0
    for s, e in sorted(meetings):
        if e <= end:
            continue
        busy += e - max(s, end + 1) + 1       # only the part after what's already counted
        end = e
    return days - busy
''', '''
def count_free_days(days, meetings):
    busy = set()
    for s, e in meetings:
        busy.update(range(s, e + 1))
    return days - len(busy)
''', "Sort meetings by start and count each busy day once while sweeping.",
    "1) Sort by start. 2) Keep end = last busy day counted. 3) For each meeting, count only the days after end: e − max(s, end + 1) + 1, then move end forward. 4) Free days = days − busy.",
    "O(n log n)", "O(1)",
    [(10, [[5, 7], [1, 3], [9, 10]]), (5, [[2, 4], [1, 3]]), (6, [[1, 6]]), (3, [])],
    lambda r, big: (30, [sorted([r.randint(1, 30), r.randint(1, 30)]) for _ in range(20 if big else r.randint(0, 6))]), ["1 ≤ days ≤ 10^9"], PROD))

A(X("Teemo Attacking", "Easy", "Merging", "find_poisoned_duration", "time_series: List[int]; duration: int", "int",
    "Each attack at time t poisons the target for the half-open interval [t, t + duration); a new attack during poisoning resets the timer. Given attack times in non-decreasing order, return the total number of seconds the target is poisoned.",
    '''
def find_poisoned_duration(time_series, duration):
    total = 0
    for a, b in zip(time_series, time_series[1:]):
        total += min(duration, b - a)           # cut short by the next attack
    return total + (duration if time_series else 0)
''', '''
def find_poisoned_duration(time_series, duration):
    poisoned = set()
    for t in time_series:
        poisoned.update(range(t, t + duration))
    return len(poisoned)
''', "Each attack contributes either the full duration or the time until the next attack, whichever is smaller.",
    "1) For consecutive attacks a, b, the first poisons min(duration, b − a) seconds before the timer resets. 2) The last attack contributes the full duration. 3) Sum it up.",
    "O(n)", "O(1)",
    [([1, 4], 2), ([1, 2], 2), ([], 5), ([1, 2, 3, 4, 5], 5)],
    lambda r, big: (sorted(r.randint(0, 40) for _ in range(30 if big else r.randint(0, 6))), r.randint(0, 6)), ["0 ≤ n ≤ 10^4"], PROD))

A(X("Number of Overlap Groups", "Easy", "Merging", "count_overlap_groups", "intervals: List[List[int]]", "int",
    "Two closed intervals are in the same group if they overlap, directly or through a chain of overlapping intervals. Return the number of groups.",
    '''
def count_overlap_groups(intervals):
    groups, end = 0, None
    for s, e in sorted(intervals):
        if end is None or s > end:
            groups += 1
            end = e
        else:
            end = max(end, e)
    return groups
''', '''
def count_overlap_groups(intervals):
    n = len(intervals)
    parent = list(range(n))
    def find(x):
        while parent[x] != x:
            x = parent[x]
        return x
    for i in range(n):
        for j in range(i + 1, n):
            a, b = intervals[i], intervals[j]
            if max(a[0], b[0]) <= min(a[1], b[1]):
                parent[find(i)] = find(j)
    return len({find(i) for i in range(n)})
''', "After sorting, a new group starts whenever an interval begins after everything so far has ended.",
    "1) Sort by start. 2) Track the furthest end of the current group. 3) An interval starting after it begins a new group; otherwise extend the end. Note chains: [1,3], [2,6], [5,9] are one group even though [1,3] and [5,9] don't touch.",
    "O(n log n)", "O(1)",
    [([[1, 3], [2, 6], [8, 10], [9, 12]],), ([[1, 3], [2, 6], [5, 9]],), ([],), ([[1, 2], [3, 4]],)],
    lambda r, big: (ivs(r, big),), ["0 ≤ n ≤ 10^5"], PROD))

A(X("Free Gaps Between Intervals", "Easy", "Sort and sweep", "free_gaps", "intervals: List[List[int]]", "List[List[int]]",
    "Given closed integer intervals, return the sorted list of maximal closed integer ranges [a, b] that lie strictly between the smallest start and the largest end but are not covered by any interval.",
    '''
def free_gaps(intervals):
    out, end = [], None
    for s, e in sorted(intervals):
        if end is not None and s > end + 1:
            out.append([end + 1, s - 1])
        end = e if end is None else max(end, e)
    return out
''', '''
def free_gaps(intervals):
    if not intervals:
        return []
    lo, hi = min(s for s, _ in intervals), max(e for _, e in intervals)
    covered = set()
    for s, e in intervals:
        covered.update(range(s, e + 1))
    out = []
    for x in range(lo, hi + 1):
        if x not in covered:
            if out and out[-1][1] == x - 1:
                out[-1][1] = x
            else:
                out.append([x, x])
    return out
''', "Sweep in start order keeping the furthest end; a start more than one past it opens a gap.",
    "1) Sort by start. 2) Track the furthest end covered so far. 3) If the next interval starts at end + 2 or later, the integers end + 1 … start − 1 form a gap. 4) Extend end.",
    "O(n log n)", "O(n)",
    [([[1, 3], [6, 7], [2, 4], [10, 12]],), ([[1, 5]],), ([],), ([[1, 2], [3, 4]],)],
    lambda r, big: (ivs(r, big, maxlen=4),), ["0 ≤ n ≤ 10^5"], PROD))

# ====================================================================== Medium
A(X("Interval List Intersections", "Medium", "Sort and sweep", "interval_intersection", "first: List[List[int]]; second: List[List[int]]", "List[List[int]]",
    "Each list holds pairwise-disjoint closed intervals sorted by start. Return the intersection of the two lists as a sorted list of closed intervals.",
    '''
def interval_intersection(first, second):
    i = j = 0
    out = []
    while i < len(first) and j < len(second):
        lo = max(first[i][0], second[j][0])
        hi = min(first[i][1], second[j][1])
        if lo <= hi:
            out.append([lo, hi])
        if first[i][1] < second[j][1]:          # the one ending first can't meet anything later
            i += 1
        else:
            j += 1
    return out
''', '''
def interval_intersection(first, second):
    a = {x for s, e in first for x in range(s, e + 1)}
    b = {x for s, e in second for x in range(s, e + 1)}
    pts = sorted(a & b)
    # rebuild maximal runs, but split where the original intervals split (e.g. [1,1] and [2,2] stay separate)
    out = []
    for x in pts:
        cont = out and out[-1][1] == x - 1 and any(s <= x - 1 and x <= e for s, e in first) and any(s <= x - 1 and x <= e for s, e in second)
        if cont:
            out[-1][1] = x
        else:
            out.append([x, x])
    return out
''', "Two pointers: intersect the current pair, then advance whichever interval ends first.",
    "1) Compare first[i] and second[j]; their overlap is [max start, min end] if non-empty. 2) The interval that ends first cannot overlap anything further in the other list, so advance it. 3) Repeat until one list is exhausted. O(m + n).",
    "O(m + n)", "O(1)",
    [([[0, 2], [5, 10], [13, 23], [24, 25]], [[1, 5], [8, 12], [15, 24], [25, 26]]), ([[1, 3], [5, 9]], []), ([[1, 7]], [[3, 10]])],
    lambda r, big: (disjoint_sorted(r, 15 if big else r.randint(0, 5)), disjoint_sorted(r, 15 if big else r.randint(0, 5))), ["0 ≤ m, n ≤ 1000"], PROD + ["Meta", "Uber"]))

A(X("Non-overlapping Intervals", "Medium", "Sort and sweep", "erase_overlap_intervals", "intervals: List[List[int]]", "int",
    "Intervals are half-open [start, end). Return the minimum number of intervals to remove so that the rest don't overlap (intervals that only touch, like [1, 2) and [2, 3), are fine).",
    '''
def erase_overlap_intervals(intervals):
    kept, end = 0, float("-inf")
    for s, e in sorted(intervals, key=lambda x: x[1]):   # keep the interval that ends earliest
        if s >= end:
            kept += 1
            end = e
    return len(intervals) - kept
''', '''
def erase_overlap_intervals(intervals):
    n = len(intervals)
    best = 0
    for mask in range(1 << n):
        chosen = sorted(intervals[i] for i in range(n) if mask >> i & 1)
        if all(a[1] <= b[0] for a, b in zip(chosen, chosen[1:])):
            best = max(best, len(chosen))
    return n - best
''', "Maximise the intervals you keep: greedily keep the one that ends first.",
    "1) Sort by end. 2) Keep an interval if it starts at or after the end of the last kept one. 3) Ending earliest leaves the most room for the rest (exchange argument). 4) Answer = total − kept.",
    "O(n log n)", "O(1)",
    [([[1, 2], [2, 3], [3, 4], [1, 3]],), ([[1, 2], [1, 2], [1, 2]],), ([[1, 2], [2, 3]],), ([],)],
    lambda r, big: ([[a, a + r.randint(1, 6)] for a in [r.randint(0, 20) for _ in range(13 if big else r.randint(0, 9))]],), ["0 ≤ n ≤ 10^5"], PROD + ["Meta", "Amazon"]))

A(X("Employee Free Time", "Medium", "Merging", "employee_free_time", "schedule: List[List[List[int]]]", "List[List[int]]",
    "schedule[i] is employee i's list of busy half-open intervals [start, end), each list sorted and disjoint. Return the sorted list of finite half-open intervals during which every employee is free (positive length only).",
    '''
def employee_free_time(schedule):
    allv = sorted(iv for emp in schedule for iv in emp)
    out = []
    end = None
    for s, e in allv:
        if end is not None and s > end:
            out.append([end, s])
        end = e if end is None else max(end, e)
    return out
''', '''
def employee_free_time(schedule):
    allv = [iv for emp in schedule for iv in emp]
    if not allv:
        return []
    lo, hi = min(s for s, _ in allv), max(e for _, e in allv)
    busy = [any(s <= t < e for s, e in allv) for t in range(lo, hi)]
    out = []
    for k, b in enumerate(busy):
        t = lo + k
        if not b:
            if out and out[-1][1] == t:
                out[-1][1] = t + 1
            else:
                out.append([t, t + 1])
    return out
''', "Pool everyone's busy intervals, sort, and sweep: any gap after the furthest end so far is common free time.",
    "1) Flatten all busy intervals and sort by start. 2) Track the furthest end seen. 3) When the next start is beyond it, [end, start) is free for everyone. 4) A heap merging the k sorted lists gives O(N log k).",
    "O(N log N)", "O(N)",
    [([[[1, 2], [5, 6]], [[1, 3]], [[4, 10]]],), ([[[1, 3], [6, 7]], [[2, 4]], [[2, 5], [9, 12]]],), ([[[1, 5]]],)],
    lambda r, big: ([disjoint_sorted(r, r.randint(1, 4), step=(1, 4), length=(1, 4)) for _ in range(6 if big else r.randint(1, 4))],), ["1 ≤ employees, intervals ≤ 50"], PROD + ["Airbnb", "Google"]))

A(X("Remove Interval", "Medium", "Insertion", "remove_interval", "intervals: List[List[int]]; to_be_removed: List[int]", "List[List[int]]",
    "`intervals` is a sorted list of disjoint half-open intervals [a, b) representing a set of real numbers. Remove the half-open interval `to_be_removed` from the set and return what remains, sorted and disjoint.",
    '''
def remove_interval(intervals, to_be_removed):
    rs, re_ = to_be_removed
    out = []
    for a, b in intervals:
        if b <= rs or a >= re_:          # no overlap: keep as is
            out.append([a, b])
            continue
        if a < rs:
            out.append([a, rs])          # left part survives
        if b > re_:
            out.append([re_, b])         # right part survives
    return out
''', '''
def remove_interval(intervals, to_be_removed):
    rs, re_ = to_be_removed
    keep = sorted(t for a, b in intervals for t in range(a, b) if not (rs <= t < re_))
    out = []
    for t in keep:
        if out and out[-1][1] == t and any(a <= t - 1 and t < b for a, b in intervals):
            out[-1][1] = t + 1
        else:
            out.append([t, t + 1])
    return out
''', "Each interval either misses the removed range, or loses its middle and keeps a left and/or right piece.",
    "1) Non-overlapping intervals are kept whole. 2) Otherwise keep [a, rs) if a < rs and [re, b) if b > re. 3) The output stays sorted because the input was.",
    "O(n)", "O(n)",
    [([[0, 2], [3, 4], [5, 7]], [1, 6]), ([[0, 5]], [2, 3]), ([[-5, -4], [-3, -2], [1, 2], [3, 5], [8, 9]], [-1, 4])],
    lambda r, big: (disjoint_sorted(r, 12 if big else r.randint(1, 5), step=(1, 4), length=(1, 4)), sorted(r.sample(range(0, 40), 2))), ["1 ≤ n ≤ 10^4"], PROD + ["Google"]))

A(X("Partition Labels", "Medium", "Merging", "partition_labels", "s: str", "List[int]",
    "Split `s` into as many parts as possible so that each letter appears in at most one part. Return the sizes of the parts in order.",
    '''
def partition_labels(s):
    last = {c: i for i, c in enumerate(s)}
    sizes, start, end = [], 0, 0
    for i, c in enumerate(s):
        end = max(end, last[c])           # the part must reach this letter's last occurrence
        if i == end:
            sizes.append(i - start + 1)
            start = i + 1
    return sizes
''', '''
def partition_labels(s):
    spans = {}
    for i, c in enumerate(s):
        spans[c] = [spans.get(c, [i, i])[0], i]
    merged = []
    for a, b in sorted(spans.values()):
        if merged and a <= merged[-1][1]:
            merged[-1][1] = max(merged[-1][1], b)
        else:
            merged.append([a, b])
    return [b - a + 1 for a, b in merged]
''', "Each letter spans from its first to its last occurrence; a part ends where all the spans opened so far have closed.",
    "1) Record each letter's last index. 2) Scan, extending the current part's end to the last occurrence of every letter seen. 3) When the index reaches that end, close the part. This is merging the letters' spans.",
    "O(n)", "O(alphabet)",
    [("ababcbacadefegdehijhklij",), ("eccbbbbdec",), ("a",), ("abc",)],
    lambda r, big: ("".join(r.choice("abcdefg") for _ in range(40 if big else r.randint(1, 15))),), ["1 ≤ len(s) ≤ 500"], PROD + ["Amazon"]))

A(X("Point of Maximum Overlap", "Medium", "Sweep line", "max_overlap_point", "intervals: List[List[int]]", "List[int]",
    "Given closed integer intervals, return [point, count] where `point` is the smallest integer covered by the largest number of intervals and `count` is that number.",
    '''
def max_overlap_point(intervals):
    events = []
    for s, e in intervals:
        events.append((s, 0))        # starts before ends at the same coordinate: closed intervals
        events.append((e, 1))
    events.sort()
    cur = best = 0
    point = None
    for x, kind in events:
        if kind == 0:
            cur += 1
            if cur > best:
                best, point = cur, x
        else:
            cur -= 1
    return [point, best]
''', '''
def max_overlap_point(intervals):
    lo = min(s for s, _ in intervals)
    hi = max(e for _, e in intervals)
    best = max(range(lo, hi + 1), key=lambda p: (sum(1 for s, e in intervals if s <= p <= e), -p))
    return [best, sum(1 for s, e in intervals if s <= best <= e)]
''', "Turn intervals into +1 / −1 events and sweep left to right.",
    "1) Each interval gives a start event (+1) and an end event (−1). 2) Sort by coordinate, starts before ends at the same coordinate because the intervals are closed. 3) Sweep, tracking the running count; the first time it reaches a new maximum, record the coordinate.",
    "O(n log n)", "O(n)",
    [([[1, 4], [2, 6], [5, 8], [3, 5]],), ([[1, 1]],), ([[1, 2], [3, 4]],), ([[1, 5], [5, 9]],)],
    lambda r, big: (ivs(r, big, (1, 8)),), ["1 ≤ n ≤ 10^5"], PROD + ["Microsoft"]))

A(X("My Calendar I", "Medium", "Insertion", "book_calendar", "bookings: List[List[int]]", "List[bool]",
    "Process `bookings` of half-open intervals [start, end) in order. A booking is accepted if it doesn't overlap any previously accepted booking. Return, for each booking, whether it was accepted.",
    '''
from bisect import bisect_right

def book_calendar(bookings):
    starts, ends, out = [], [], []
    for s, e in bookings:
        i = bisect_right(starts, s)               # accepted bookings are disjoint and kept sorted
        ok = (i == 0 or ends[i - 1] <= s) and (i == len(starts) or e <= starts[i])
        if ok:
            starts.insert(i, s)
            ends.insert(i, e)
        out.append(ok)
    return out
''', '''
def book_calendar(bookings):
    taken, out = set(), []
    for s, e in bookings:
        slots = set(range(s, e))
        ok = not (slots & taken)
        if ok:
            taken |= slots
        out.append(ok)
    return out
''', "Keep accepted bookings sorted; a new one only needs checking against its neighbours.",
    "1) Accepted bookings are disjoint, so keep them sorted by start. 2) Binary search the insertion point. 3) The new booking fits if the previous booking ends by its start and the next starts after its end. A balanced tree makes inserts O(log n).",
    "O(n log n) with a tree", "O(n)",
    [([[10, 20], [15, 25], [20, 30]],), ([[5, 6]],), ([[1, 5], [5, 6], [0, 2], [6, 7]],)],
    lambda r, big: ([[a, a + r.randint(1, 5)] for a in [r.randint(0, 30) for _ in range(30 if big else r.randint(1, 7))]],), ["1 ≤ bookings ≤ 1000"], PROD + ["Google"]))

A(X("My Calendar II", "Medium", "Overlap counting", "book_calendar_two", "bookings: List[List[int]]", "List[bool]",
    "Process half-open bookings [start, end) in order. A booking is accepted unless accepting it would make some moment triple-booked (covered by three accepted bookings). Return, for each booking, whether it was accepted.",
    '''
def book_calendar_two(bookings):
    booked, overlaps, out = [], [], []
    for s, e in bookings:
        if any(max(s, a) < min(e, b) for a, b in overlaps):    # would hit a double-booked range
            out.append(False)
            continue
        for a, b in booked:
            if max(s, a) < min(e, b):
                overlaps.append((max(s, a), min(e, b)))
        booked.append((s, e))
        out.append(True)
    return out
''', '''
def book_calendar_two(bookings):
    count, out = {}, []
    for s, e in bookings:
        ok = all(count.get(t, 0) < 2 for t in range(s, e))
        if ok:
            for t in range(s, e):
                count[t] = count.get(t, 0) + 1
        out.append(ok)
    return out
''', "Keep two lists: everything booked, and the parts that are already double-booked.",
    "1) Reject a booking that overlaps any double-booked range. 2) Otherwise record its overlaps with existing bookings as new double-booked ranges, then add it. 3) O(n²) overall, fine for 1000 bookings; a sweep over a sorted map of +1/−1 deltas is the general alternative.",
    "O(n²)", "O(n)",
    [([[10, 20], [50, 60], [10, 40], [5, 15], [5, 10], [25, 55]],), ([[1, 2]],), ([[1, 5], [1, 5], [1, 5]],)],
    lambda r, big: ([[a, a + r.randint(1, 6)] for a in [r.randint(0, 25) for _ in range(30 if big else r.randint(1, 8))]],), ["1 ≤ bookings ≤ 1000"], PROD + ["Google"]))

A(X("Data Stream as Disjoint Intervals", "Medium", "Insertion", "stream_to_intervals", "nums: List[int]", "List[List[int]]",
    "Numbers arrive one by one (duplicates possible). Return the summary of all numbers seen as a sorted list of disjoint closed intervals of consecutive integers.",
    '''
from bisect import bisect_left

def stream_to_intervals(nums):
    ivs = []                                   # sorted disjoint [lo, hi]
    for x in nums:
        i = bisect_left(ivs, [x, x])
        if i > 0 and ivs[i - 1][1] >= x or i < len(ivs) and ivs[i][0] == x:
            continue                           # already covered
        join_left = i > 0 and ivs[i - 1][1] == x - 1
        join_right = i < len(ivs) and ivs[i][0] == x + 1
        if join_left and join_right:
            ivs[i - 1][1] = ivs[i][1]
            ivs.pop(i)
        elif join_left:
            ivs[i - 1][1] = x
        elif join_right:
            ivs[i][0] = x
        else:
            ivs.insert(i, [x, x])
    return ivs
''', '''
def stream_to_intervals(nums):
    out = []
    for x in sorted(set(nums)):
        if out and out[-1][1] == x - 1:
            out[-1][1] = x
        else:
            out.append([x, x])
    return out
''', "Insert each number into a sorted list of intervals, joining with the neighbour on the left, right, or both.",
    "1) Binary search where x would go. 2) Skip it if an existing interval already covers it. 3) Otherwise it may extend the left neighbour (ends at x − 1), the right neighbour (starts at x + 1), bridge both, or start a new [x, x]. 4) A balanced tree keeps each insert O(log n).",
    "O(n log n) with a tree", "O(n)",
    [([1, 3, 7, 2, 6],), ([5, 5, 5],), ([],), ([4, 2, 3, 1],)],
    lambda r, big: ([r.randint(0, 30) for _ in range(40 if big else r.randint(0, 10))],), ["0 ≤ nums[i] ≤ 10^4"], PROD + ["Google"]))

A(X("Ways to Split Overlapping Ranges Into Two Groups", "Medium", "Merging", "count_ways_groups", "ranges: List[List[int]]", "int",
    "Split the closed `ranges` into two groups (either may be empty) so that any two overlapping ranges end up in the same group. Return the number of ways modulo 10^9 + 7.",
    '''
def count_ways_groups(ranges):
    components, end = 0, None
    for s, e in sorted(ranges):
        if end is None or s > end:
            components += 1
            end = e
        else:
            end = max(end, e)
    return pow(2, components, 10 ** 9 + 7)       # each connected block goes to either group
''', '''
def count_ways_groups(ranges):
    n = len(ranges)
    ways = 0
    for mask in range(1 << n):
        ok = True
        for i in range(n):
            for j in range(i + 1, n):
                a, b = ranges[i], ranges[j]
                if max(a[0], b[0]) <= min(a[1], b[1]) and (mask >> i & 1) != (mask >> j & 1):
                    ok = False
        ways += ok
    return ways % (10 ** 9 + 7)
''', "Overlapping ranges are chained into blocks that must stay together; each block independently picks a group.",
    "1) Merge the ranges into connected blocks (sort and sweep). 2) Every block can go to group 1 or group 2. 3) Answer 2^blocks mod 10^9 + 7.",
    "O(n log n)", "O(1)",
    [([[6, 10], [5, 15]],), ([[1, 3], [10, 20], [2, 5], [4, 8]],), ([[1, 1]],)],
    lambda r, big: (ivs(r, False, (1, 12 if big else 8)),), ["1 ≤ n ≤ 10^5"], PROD))

A(X("Video Stitching", "Medium", "Sort and sweep", "video_stitching", "clips: List[List[int]]; time: int", "int",
    "clips[i] = [start, end] is a video clip covering seconds start to end. Clips can be cut into segments. Return the minimum number of clips needed to cover the whole event [0, time], or −1 if impossible.",
    '''
def video_stitching(clips, time):
    furthest = [0] * (time + 1)            # furthest end reachable by a clip starting at t
    for s, e in clips:
        if s <= time:
            furthest[s] = max(furthest[s], e)
    count = covered = reach = 0
    for t in range(time):
        reach = max(reach, furthest[t])
        if t == covered:                   # must pick a new clip to go past `covered`
            if reach <= t:
                return -1
            count += 1
            covered = reach
            if covered >= time:
                return count
    return count if covered >= time else -1
''', '''
def video_stitching(clips, time):
    INF = float("inf")
    best = [0] + [INF] * time              # best[t] = fewest clips covering [0, t]
    for t in range(1, time + 1):
        for s, e in clips:
            if s < t <= e:
                best[t] = min(best[t], best[s] + 1)
    return best[time] if best[time] < INF else -1
''', "Greedy like jump game: from what's covered, take the clip that reaches furthest.",
    "1) For each start second, keep the furthest end of a clip beginning there. 2) Sweep t; track the furthest reachable end among clips starting by t. 3) When t reaches the current covered boundary, take one more clip (extend to the reach). 4) If the reach can't move past t, there's a gap: −1.",
    "O(n + time)", "O(time)",
    [([[0, 2], [4, 6], [8, 10], [1, 9], [1, 5], [5, 9]], 10), ([[0, 1], [1, 2]], 5), ([[0, 4], [2, 8]], 5), ([[0, 5]], 0)],
    lambda r, big: ([sorted([r.randint(0, 20), r.randint(0, 20)]) for _ in range(30 if big else r.randint(1, 8))], r.randint(0, 20)), ["1 ≤ clips ≤ 100", "0 ≤ time ≤ 100"], PROD))

A(X("Maximum Length of Pair Chain", "Medium", "Sort and sweep", "find_longest_chain", "pairs: List[List[int]]", "int",
    "Pair [c, d] can follow pair [a, b] if b < c. Return the length of the longest chain you can form (pairs can be used in any order, each at most once).",
    '''
def find_longest_chain(pairs):
    length, end = 0, float("-inf")
    for a, b in sorted(pairs, key=lambda p: p[1]):
        if a > end:
            length += 1
            end = b
    return length
''', '''
def find_longest_chain(pairs):
    n = len(pairs)
    best = 0
    for mask in range(1, 1 << n):
        chosen = sorted(pairs[i] for i in range(n) if mask >> i & 1)
        if all(x[1] < y[0] for x, y in zip(chosen, chosen[1:])):
            best = max(best, len(chosen))
    return best
''', "Same as activity selection with strict inequality: pick the pair that ends earliest each time.",
    "1) Sort by second element. 2) Take a pair if its first element is greater than the last taken pair's second element. 3) The earliest-ending choice is always safe (exchange argument).",
    "O(n log n)", "O(1)",
    [([[1, 2], [2, 3], [3, 4]],), ([[1, 2], [7, 8], [4, 5]],), ([[5, 6]],), ([[1, 10], [2, 3], [4, 5]],)],
    lambda r, big: ([sorted([r.randint(0, 20), r.randint(0, 20)]) for _ in range(13 if big else r.randint(1, 9))],), ["1 ≤ n ≤ 1000"], PROD + ["Amazon"]))

# ====================================================================== Hard
A(X("Minimum Interval to Include Each Query", "Hard", "Sweep line", "min_interval", "intervals: List[List[int]]; queries: List[int]", "List[int]",
    "For each query q, return the size (end − start + 1) of the smallest closed interval that contains q, or −1 if none does.",
    '''
import heapq

def min_interval(intervals, queries):
    intervals = sorted(intervals)
    ans = {}
    heap, i = [], 0
    for q in sorted(set(queries)):
        while i < len(intervals) and intervals[i][0] <= q:     # add intervals that have started
            s, e = intervals[i]
            heapq.heappush(heap, (e - s + 1, e))
            i += 1
        while heap and heap[0][1] < q:                         # drop intervals that already ended
            heapq.heappop(heap)
        ans[q] = heap[0][0] if heap else -1
    return [ans[q] for q in queries]
''', '''
def min_interval(intervals, queries):
    return [min([e - s + 1 for s, e in intervals if s <= q <= e], default=-1) for q in queries]
''', "Answer the queries in sorted order, keeping a min-heap (by size) of intervals that have started.",
    "1) Sort intervals by start and queries by value. 2) For each query, push every interval starting at or before it, keyed by size. 3) Pop intervals from the top that end before the query (they can't help later queries either). 4) The heap top is the answer. Map answers back to the original query order.",
    "O((n + q) log n)", "O(n + q)",
    [([[1, 4], [2, 4], [3, 6], [4, 4]], [2, 3, 4, 5]), ([[2, 3], [2, 5], [1, 8], [20, 25]], [2, 19, 5, 22]), ([], [1])],
    lambda r, big: (ivs(r, big, (0, 8)), [r.randint(0, 35) for _ in range(20 if big else r.randint(1, 6))]), ["1 ≤ n, q ≤ 10^5"], PROD + ["Google"]))

A(X("Meeting Rooms III", "Hard", "Sweep line", "most_booked", "n: int; meetings: List[List[int]]", "int",
    "There are `n` rooms (0 … n−1). Meetings are half-open [start, end) with distinct starts. In order of start time, each meeting takes the free room with the lowest number; if none is free, it waits for the room that frees up first (lowest number on a tie) and keeps its original duration. Return the room that held the most meetings (lowest number on a tie).",
    '''
import heapq

def most_booked(n, meetings):
    free = list(range(n))
    busy = []                                   # (time it frees up, room)
    count = [0] * n
    for s, e in sorted(meetings):
        while busy and busy[0][0] <= s:
            heapq.heappush(free, heapq.heappop(busy)[1])
        if free:
            room = heapq.heappop(free)
            heapq.heappush(busy, (e, room))
        else:
            t, room = heapq.heappop(busy)       # delayed: starts when this room frees up
            heapq.heappush(busy, (t + e - s, room))
        count[room] += 1
    return count.index(max(count))
''', '''
def most_booked(n, meetings):
    free_at = [0] * n
    count = [0] * n
    for s, e in sorted(meetings):
        avail = [r for r in range(n) if free_at[r] <= s]
        if avail:
            room = avail[0]
            free_at[room] = e
        else:
            room = min(range(n), key=lambda r: (free_at[r], r))
            free_at[room] += e - s
        count[room] += 1
    return max(range(n), key=lambda r: (count[r], -r))
''', "Two heaps: free rooms by number, busy rooms by the time they free up.",
    "1) Process meetings by start. 2) Move every room that's free by now from the busy heap to the free heap. 3) Use the lowest free room; if none, take the room that frees first and push the meeting's end back by the wait. 4) Count meetings per room.",
    "O(m log n)", "O(n)",
    [(2, [[0, 10], [1, 5], [2, 7], [3, 4]]), (3, [[1, 20], [2, 10], [3, 5], [4, 9], [6, 8]]), (1, [[5, 6]])],
    lambda r, big: (r.randint(1, 4), [[s, s + r.randint(1, 8)] for s in r.sample(range(0, 40), 20 if big else r.randint(1, 8))]), ["1 ≤ n ≤ 100", "starts are distinct"], PROD + ["Google"]))

A(X("Range Module", "Hard", "Insertion", "range_module", "ops: List[str]; args: List[List[int]]", "List[bool]",
    "Simulate a range module over half-open ranges [left, right). ops[i] is \"add\", \"remove\" or \"query\" applied to args[i] = [left, right]: add tracks every number in the range, remove stops tracking them, and query asks whether every number in the range is currently tracked. Return the answers of the queries in order.",
    '''
from bisect import bisect_left, bisect_right

def range_module(ops, args):
    pts = []                                    # sorted boundaries; [pts[0], pts[1]), [pts[2], pts[3]), ... are tracked
    out = []
    for op, (l, r) in zip(ops, args):
        if op == "query":
            i, j = bisect_right(pts, l), bisect_left(pts, r)
            out.append(i == j and i % 2 == 1)   # l and r fall inside the same tracked block
            continue
        i, j = bisect_left(pts, l), bisect_right(pts, r)
        new = []
        if op == "add":
            if i % 2 == 0:
                new.append(l)
            if j % 2 == 0:
                new.append(r)
        else:
            if i % 2 == 1:
                new.append(l)
            if j % 2 == 1:
                new.append(r)
        pts[i:j] = new
    return out
''', '''
def range_module(ops, args):
    tracked, out = set(), []
    for op, (l, r) in zip(ops, args):
        if op == "add":
            tracked.update(range(l, r))
        elif op == "remove":
            tracked.difference_update(range(l, r))
        else:
            out.append(all(x in tracked for x in range(l, r)))
    return out
''', "Store the tracked set as a sorted list of boundaries; parity of a position tells whether it's inside.",
    "1) Keep boundaries [a1, b1, a2, b2, …]: an index with odd count before it is inside a tracked block. 2) add/remove replace all boundaries within [l, r] by l and/or r depending on whether l and r fall inside or outside existing blocks. 3) query: l and r must fall in the same tracked block, with no boundary between them.",
    "O(n) per update, O(log n) per query", "O(n)",
    [(["add", "remove", "query", "query", "query"], [[10, 20], [14, 16], [10, 14], [13, 15], [16, 17]]), (["query"], [[1, 2]]), (["add", "add", "query", "remove", "query"], [[1, 3], [3, 5], [1, 5], [2, 3], [1, 2]])],
    lambda r, big: _rm(r, 30 if big else r.randint(1, 10)), ["1 ≤ left < right ≤ 10^9", "at most 10^4 operations"], PROD + ["Google"]))


def _rm(r, k):
    ops = [r.choice(["add", "add", "remove", "query", "query"]) for _ in range(k)]
    args = [sorted(r.sample(range(0, 25), 2)) for _ in range(k)]
    return ops, args


A(X("The Skyline Problem", "Hard", "Sweep line", "get_skyline", "buildings: List[List[int]]", "List[List[int]]",
    "buildings[i] = [left, right, height] is a rectangle on flat ground covering x in [left, right). Return the skyline's key points [x, y], sorted by x: each is the left end of a horizontal segment of the outline, and consecutive key points have different heights. The last key point has height 0.",
    '''
import heapq

def get_skyline(buildings):
    events = sorted({x for l, r, _ in buildings for x in (l, r)})
    bs = sorted(buildings)
    heap, i, out = [], 0, []                   # heap of (-height, right)
    for x in events:
        while i < len(bs) and bs[i][0] <= x:
            heapq.heappush(heap, (-bs[i][2], bs[i][1]))
            i += 1
        while heap and heap[0][1] <= x:         # building no longer covers x
            heapq.heappop(heap)
        h = -heap[0][0] if heap else 0
        if not out or out[-1][1] != h:
            out.append([x, h])
    return out
''', '''
def get_skyline(buildings):
    xs = sorted({x for l, r, _ in buildings for x in (l, r)})
    out = []
    for x in xs:
        h = max([b[2] for b in buildings if b[0] <= x < b[1]], default=0)
        if not out or out[-1][1] != h:
            out.append([x, h])
    return out
''', "The outline only changes at building edges; at each edge the height is the tallest building covering that x.",
    "1) Candidate x values are all left and right edges. 2) Sweep them in order with a max-heap of active buildings (by height), adding buildings that start and lazily removing those that ended. 3) The heap top (or 0) is the height at x; output a key point when it changes.",
    "O(n log n)", "O(n)",
    [([[2, 9, 10], [3, 7, 15], [5, 12, 12], [15, 20, 10], [19, 24, 8]],), ([[0, 2, 3], [2, 5, 3]],), ([[1, 2, 1]],)],
    lambda r, big: ([[l, l + r.randint(1, 8), r.randint(1, 10)] for l in [r.randint(0, 25) for _ in range(25 if big else r.randint(1, 6))]],), ["1 ≤ n ≤ 10^4"], PROD + ["Google", "Microsoft"]))

A(X("Area Covered by Rectangles", "Hard", "Sweep line", "rectangle_area_union", "rectangles: List[List[int]]", "int",
    "rectangles[i] = [x1, y1, x2, y2] is an axis-aligned rectangle with bottom-left (x1, y1) and top-right (x2, y2). Return the total area covered by at least one rectangle (overlaps counted once).",
    '''
def rectangle_area_union(rectangles):
    xs = sorted({x for a, _, c, _ in rectangles for x in (a, c)})
    total = 0
    for x0, x1 in zip(xs, xs[1:]):                       # vertical strips between consecutive x edges
        spans = sorted((b, d) for a, b, c, d in rectangles if a <= x0 and x1 <= c)
        covered, cur_s, cur_e = 0, None, None
        for s, e in spans:                               # merge the y-intervals in this strip
            if cur_e is None or s > cur_e:
                if cur_e is not None:
                    covered += cur_e - cur_s
                cur_s, cur_e = s, e
            else:
                cur_e = max(cur_e, e)
        if cur_e is not None:
            covered += cur_e - cur_s
        total += covered * (x1 - x0)
    return total
''', '''
def rectangle_area_union(rectangles):
    cells = set()
    for a, b, c, d in rectangles:
        for x in range(a, c):
            for y in range(b, d):
                cells.add((x, y))
    return len(cells)
''', "Cut the plane into vertical strips at every x edge; inside a strip the covered y-length is a 1-D interval union.",
    "1) Collect all x edges and sort them. 2) For each strip between consecutive edges, gather the y-ranges of rectangles spanning it. 3) Merge them to get the covered length, multiply by the strip width. 4) O(n² log n); a segment tree over y makes it O(n log n).",
    "O(n² log n)", "O(n)",
    [([[0, 0, 2, 2], [1, 0, 2, 3], [1, 0, 3, 1]],), ([[0, 0, 1, 1]],), ([[0, 0, 2, 2], [0, 0, 2, 2]],), ([[0, 0, 1, 1], [2, 2, 3, 3]],)],
    lambda r, big: ([(lambda x, y: [x, y, x + r.randint(1, 6), y + r.randint(1, 6)])(r.randint(0, 15), r.randint(0, 15)) for _ in range(20 if big else r.randint(1, 5))],),
    ["1 ≤ n ≤ 200", "0 ≤ coordinates ≤ 10^9"], PROD + ["Google"]))

A(X("My Calendar III", "Hard", "Sweep line", "book_calendar_three", "bookings: List[List[int]]", "List[int]",
    "Bookings are half-open [start, end) and are all accepted. After each booking, return the maximum number of bookings that overlap at some moment (the largest k-booking so far).",
    '''
def book_calendar_three(bookings):
    delta, out = {}, []
    for s, e in bookings:
        delta[s] = delta.get(s, 0) + 1
        delta[e] = delta.get(e, 0) - 1
        cur = best = 0
        for x in sorted(delta):              # sweep the +1 / -1 boundaries
            cur += delta[x]
            best = max(best, cur)
        out.append(best)
    return out
''', '''
def book_calendar_three(bookings):
    count, out, best = {}, [], 0
    for s, e in bookings:
        for t in range(s, e):
            count[t] = count.get(t, 0) + 1
            best = max(best, count[t])
        out.append(best)
    return out
''', "Record +1 at each start and −1 at each end; the maximum running sum is the answer.",
    "1) Keep a sorted map of boundary deltas. 2) After each booking, sweep the map in order, tracking the running sum and its maximum. 3) O(n) per booking; a lazy segment tree over coordinates gives O(log C).",
    "O(n²)", "O(n)",
    [([[10, 20], [50, 60], [10, 40], [5, 15], [5, 10], [25, 55]],), ([[1, 2]],), ([[1, 5], [2, 3], [2, 4]],)],
    lambda r, big: ([[a, a + r.randint(1, 6)] for a in [r.randint(0, 25) for _ in range(30 if big else r.randint(1, 8))]],), ["1 ≤ bookings ≤ 400"], PROD + ["Google"]))

A(X("Count Integers Covered After Each Add", "Hard", "Merging", "count_after_adds", "adds: List[List[int]]", "List[int]",
    "Start with an empty set. Each element of `adds` is a closed interval [l, r] whose integers are added to the set. After each add, report how many distinct integers the set contains.",
    '''
from bisect import bisect_left

def count_after_adds(adds):
    ivs, total, out = [], 0, []               # sorted disjoint closed intervals
    for l, r in adds:
        i = bisect_left(ivs, [l, l])
        if i > 0 and ivs[i - 1][1] >= l - 1:  # may merge with the previous interval (touching integers merge too)
            i -= 1
        j = i
        while j < len(ivs) and ivs[j][0] <= r + 1:
            l, r = min(l, ivs[j][0]), max(r, ivs[j][1])
            total -= ivs[j][1] - ivs[j][0] + 1
            j += 1
        ivs[i:j] = [[l, r]]
        total += r - l + 1
        out.append(total)
    return out
''', '''
def count_after_adds(adds):
    s, out = set(), []
    for l, r in adds:
        s.update(range(l, r + 1))
        out.append(len(s))
    return out
''', "Keep disjoint intervals and a running total; merging an interval removes the old lengths and adds the merged one.",
    "1) Find where the new interval goes among the sorted disjoint intervals. 2) Absorb every interval it overlaps or touches, subtracting their lengths from the total. 3) Insert the merged interval and add its length. Each interval is absorbed at most once overall, so the merging cost is amortised.",
    "O(n log n) amortised with a tree", "O(n)",
    [([[2, 3], [7, 10], [5, 8]],), ([[1, 1]],), ([[1, 3], [4, 6], [2, 5]],)],
    lambda r, big: ([sorted([r.randint(0, 40), r.randint(0, 40)]) for _ in range(30 if big else r.randint(1, 8))],), ["1 ≤ adds ≤ 10^5", "1 ≤ l ≤ r ≤ 10^9"], PROD + ["Google"]))

A(X("Maximum Value of At Most K Events", "Hard", "Sort and sweep", "max_value_events", "events: List[List[int]]; k: int", "int",
    "events[i] = [start, end, value] is an event on days start … end (inclusive). You can attend at most `k` events and can't attend two that share a day. Return the maximum total value.",
    '''
from bisect import bisect_right

def max_value_events(events, k):
    events = sorted(events, key=lambda e: e[1])
    ends = [e[1] for e in events]
    n = len(events)
    dp = [[0] * (k + 1) for _ in range(n + 1)]   # dp[i][t]: best using the first i events (by end), at most t of them
    for i, (s, e, v) in enumerate(events, 1):
        p = bisect_right(ends, s - 1, 0, i - 1)    # events ending before day s
        for t in range(1, k + 1):
            dp[i][t] = max(dp[i - 1][t], dp[p][t - 1] + v)
    return dp[n][k]
''', '''
def max_value_events(events, k):
    n = len(events)
    best = 0
    for mask in range(1 << n):
        chosen = sorted(events[i] for i in range(n) if mask >> i & 1)
        if len(chosen) <= k and all(a[1] < b[0] for a, b in zip(chosen, chosen[1:])):
            best = max(best, sum(c[2] for c in chosen))
    return best
''', "Weighted interval scheduling with a count limit: dp over events sorted by end, plus how many you've used.",
    "1) Sort by end day. 2) For event i, binary search the last event ending before it starts. 3) dp[i][t] = max(skip it, take it + dp[previous][t − 1]). 4) The answer is dp[n][k]. Note the strict inequality: an event ending on day d conflicts with one starting on day d.",
    "O(n log n + n·k)", "O(n·k)",
    [([[1, 2, 4], [3, 4, 3], [2, 3, 1]], 2), ([[1, 2, 4], [3, 4, 3], [2, 3, 10]], 2), ([[1, 1, 1], [2, 2, 2], [3, 3, 3], [4, 4, 4]], 3), ([[1, 5, 3]], 1)],
    lambda r, big: ([(lambda s: [s, s + r.randint(0, 4), r.randint(1, 15)])(r.randint(1, 20)) for _ in range(12 if big else r.randint(1, 8))], r.randint(1, 4)), ["1 ≤ k·n ≤ 10^6"], PROD + ["Google"]))

# ====================================================================== Advanced
A(X("Falling Squares", "Advanced", "Overlap counting", "falling_squares", "positions: List[List[int]]", "List[int]",
    "Squares are dropped one by one: positions[i] = [left, side] drops a square with its left edge at x = left and side length `side`, covering the half-open range [left, left + side). It falls until it lands on the ground or on top of a square it overlaps (touching edges don't count). After each drop, return the height of the tallest stack.",
    '''
def falling_squares(positions):
    placed, out, best = [], [], 0          # (left, right, top height)
    for left, side in positions:
        right = left + side
        base = max([h for l, r, h in placed if l < right and left < r], default=0)
        placed.append((left, right, base + side))
        best = max(best, base + side)
        out.append(best)
    return out
''', '''
def falling_squares(positions):
    height = {}
    out, best = [], 0
    for left, side in positions:
        cols = range(left, left + side)
        top = max(height.get(c, 0) for c in cols) + side
        for c in cols:
            height[c] = top
        best = max(best, top)
        out.append(best)
    return out
''', "Each square lands on the highest square it overlaps; record its top and keep the running maximum.",
    "1) For a new square [left, left + side), find the maximum top among previous squares that overlap it (strictly). 2) Its top is that plus its side. 3) Record it and update the overall maximum. O(n²); coordinate compression plus a segment tree with range-assign gives O(n log n).",
    "O(n²)", "O(n)",
    [([[1, 2], [2, 3], [6, 1]],), ([[100, 100], [200, 100]],), ([[1, 2], [3, 2], [2, 2]],)],
    lambda r, big: ([[r.randint(0, 20), r.randint(1, 5)] for _ in range(30 if big else r.randint(1, 8))],), ["1 ≤ n ≤ 1000"], PROD + ["Google"]))

A(X("Smallest Range Covering Elements From K Lists", "Advanced", "Sweep line", "smallest_range", "nums: List[List[int]]", "List[int]",
    "nums holds k sorted, non-empty integer lists. Find the smallest range [a, b] that includes at least one number from each list. A range is smaller if b − a is smaller, or if b − a is equal and a is smaller.",
    '''
import heapq

def smallest_range(nums):
    heap = [(lst[0], i, 0) for i, lst in enumerate(nums)]
    heapq.heapify(heap)
    hi = max(lst[0] for lst in nums)
    best = [heap[0][0], hi]
    while True:
        lo, i, j = heapq.heappop(heap)                 # the window is [current minimum, current maximum]
        if hi - lo < best[1] - best[0] or (hi - lo == best[1] - best[0] and lo < best[0]):
            best = [lo, hi]
        if j + 1 == len(nums[i]):
            return best
        nxt = nums[i][j + 1]
        hi = max(hi, nxt)
        heapq.heappush(heap, (nxt, i, j + 1))
''', '''
def smallest_range(nums):
    values = sorted({x for lst in nums for x in lst})
    best = None
    for a in values:
        for b in values:
            if b >= a and all(any(a <= x <= b for x in lst) for lst in nums):
                if best is None or (b - a, a) < (best[1] - best[0], best[0]):
                    best = [a, b]
                break
    return best
''', "Keep one pointer per list; the window spans the smallest and largest current values. Always advance the smallest.",
    "1) Put the first element of every list in a min-heap and track the maximum. 2) The window [heap min, max] covers every list; compare it to the best. 3) Advance the list that supplied the minimum (that's the only way to shrink the window). 4) Stop when that list runs out.",
    "O(N log k)", "O(k)",
    [([[4, 10, 15, 24, 26], [0, 9, 12, 20], [5, 18, 22, 30]],), ([[1, 2, 3], [1, 2, 3], [1, 2, 3]],), ([[5]],)],
    lambda r, big: ([sorted(r.sample(range(0, 40), r.randint(1, 5))) for _ in range(6 if big else r.randint(1, 4))],), ["1 ≤ k ≤ 3500", "lists are sorted ascending"], PROD + ["Google"]))

A(X("Amount of New Area Painted Each Day", "Advanced", "Merging", "amount_painted", "paint: List[List[int]]", "List[int]",
    "On day i you paint the half-open range [start, end) of a long wall, but you never repaint an area already painted. Return the amount of new area painted on each day.",
    '''
def amount_painted(paint):
    jump = {}                                    # jump[x] = first position >= x that might be unpainted
    def find(x):
        path = []
        while x in jump:
            path.append(x)
            x = jump[x]
        for p in path:
            jump[p] = x                          # path compression
        return x
    out = []
    for s, e in paint:
        x, new = find(s), 0
        while x < e:
            new += 1
            jump[x] = x + 1                      # painted: skip it from now on
            x = find(x + 1)
        out.append(new)
    return out
''', '''
def amount_painted(paint):
    done, out = set(), []
    for s, e in paint:
        fresh = set(range(s, e)) - done
        out.append(len(fresh))
        done |= fresh
    return out
''', "Each unit cell is painted at most once; make the scan jump over painted cells with a union-find-style 'next unpainted' pointer.",
    "1) Keep jump[x] pointing to a later position whenever x is painted. 2) For each day, start at find(start) and walk only over unpainted cells, painting them and linking them forward. 3) With path compression the total work is nearly linear in the wall length.",
    "O((n + W) α)", "O(W)",
    [([[1, 4], [4, 7], [5, 8]],), ([[1, 4], [5, 8], [4, 7]],), ([[1, 5], [2, 4]],)],
    lambda r, big: ([[a, a + r.randint(1, 8)] for a in [r.randint(0, 30) for _ in range(30 if big else r.randint(1, 7))]],), ["1 ≤ n ≤ 10^5", "0 ≤ start < end ≤ 5·10^4"], PROD + ["Google"]))

A(X("Perfect Rectangle", "Advanced", "Sweep line", "is_rectangle_cover", "rectangles: List[List[int]]", "bool",
    "rectangles[i] = [x1, y1, x2, y2] are axis-aligned rectangles with positive area. Return True if together they exactly cover one rectangular region with no overlaps and no gaps.",
    '''
def is_rectangle_cover(rectangles):
    area = 0
    corners = set()
    for a, b, c, d in rectangles:
        area += (c - a) * (d - b)
        for p in ((a, b), (a, d), (c, b), (c, d)):
            corners ^= {p}                       # interior corners cancel out in pairs (or fours)
    xs = [r[0] for r in rectangles] + [r[2] for r in rectangles]
    ys = [r[1] for r in rectangles] + [r[3] for r in rectangles]
    lo_x, hi_x, lo_y, hi_y = min(xs), max(xs), min(ys), max(ys)
    return (area == (hi_x - lo_x) * (hi_y - lo_y)
            and corners == {(lo_x, lo_y), (lo_x, hi_y), (hi_x, lo_y), (hi_x, hi_y)})
''', '''
def is_rectangle_cover(rectangles):
    count = {}
    for a, b, c, d in rectangles:
        for x in range(a, c):
            for y in range(b, d):
                count[(x, y)] = count.get((x, y), 0) + 1
    if any(v > 1 for v in count.values()):
        return False
    xs = [x for x, _ in count]
    ys = [y for _, y in count]
    return len(count) == (max(xs) - min(xs) + 1) * (max(ys) - min(ys) + 1)
''', "Two checks suffice: total area equals the bounding box area, and only the four outer corners appear an odd number of times.",
    "1) Sum the areas; it must equal the bounding rectangle's area (no gaps if there's no overlap). 2) Toggle each rectangle's corners in a set; interior corners are shared by 2 or 4 rectangles and cancel. 3) Exactly the bounding box's four corners must remain — this rules out overlaps that happen to balance the area.",
    "O(n)", "O(n)",
    [([[1, 1, 3, 3], [3, 1, 4, 2], [3, 2, 4, 4], [1, 3, 2, 4], [2, 3, 3, 4]],), ([[1, 1, 2, 3], [1, 3, 2, 4], [3, 1, 4, 2], [3, 2, 4, 4]],), ([[1, 1, 3, 3], [3, 1, 4, 2], [1, 3, 2, 4], [2, 2, 4, 4]],), ([[0, 0, 1, 1]],)],
    lambda r, big: (_tiles(r, big),), ["1 ≤ n ≤ 2·10^4"], PROD + ["Google"]))


def _tiles(r, big):
    """Split a small rectangle into tiles (a perfect cover), then sometimes break it."""
    W, H = r.randint(1, 6), r.randint(1, 6)
    tiles = [[0, 0, W, H]]
    for _ in range(8 if big else r.randint(0, 4)):
        t = tiles.pop(r.randrange(len(tiles)))
        a, b, c, d = t
        if c - a > 1 and (d - b == 1 or r.random() < 0.5):
            m = r.randint(a + 1, c - 1)
            tiles += [[a, b, m, d], [m, b, c, d]]
        elif d - b > 1:
            m = r.randint(b + 1, d - 1)
            tiles += [[a, b, c, m], [a, m, c, d]]
        else:
            tiles.append(t)
    roll = r.random()
    if roll < 0.25 and len(tiles) > 1:
        tiles.pop(r.randrange(len(tiles)))            # gap
    elif roll < 0.5:
        a, b, c, d = r.choice(tiles)
        tiles.append([a, b, c, d])                     # overlap
    r.shuffle(tiles)
    return tiles


# Map descriptive subtopics onto the pattern list in _lib.SUBTOPICS (all already are).
# ---- END
FAMILIES = [Fam(f"intervals-{d.lower()}", variants=[v for v in ALL if v["diff"] == d], topic=T) for d in ("Basic", "Easy", "Medium", "Hard", "Advanced")]
FAMILIES = [f for f in FAMILIES if f]
