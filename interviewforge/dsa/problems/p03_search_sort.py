from _lib import P, ints, sorted_ints, size

SVC = ["Infosys", "TCS", "Wipro", "Accenture", "Cognizant", "Capgemini"]
PROD = ["Amazon", "Microsoft", "Google", "Flipkart", "Adobe"]


def _rotated(r, big):
    xs = sorted_ints(r, size(r, big, (1, 12)), -200, 200, unique=True)
    k = r.randrange(len(xs))
    xs = xs[k:] + xs[:k]
    target = r.choice(xs) if r.random() < 0.7 else r.randint(-210, 210)
    return (xs, target)


PROBLEMS = [
    # ================================================================== Searching
    P(title="Linear Search", topic="Searching", sub="Sequential scan", diff="Basic", companies=SVC,
      fn="linear_search", params=[("nums", "List[int]"), ("target", "int")], ret="int",
      statement="Return the index of the first occurrence of `target` in `nums`, or -1 if it isn't there.",
      constraints=["0 <= len(nums) <= 10^5"],
      solution='''
def linear_search(nums, target):
    for i in range(len(nums)):
        if nums[i] == target:
            return i
    return -1
''', brute="def linear_search(nums, target):\n    return nums.index(target) if target in nums else -1",
      hint="Check each position in order.", approach="Scan left to right and stop at the first match.", time="O(n)", space="O(1)",
      cases=[([4, 2, 7, 2], 2), ([], 1), ([5], 5), ([5], 6), ([-1, -2, -3], -3)],
      gen=lambda r, big: (ints(r, size(r, big), -10, 10), r.randint(-10, 10))),

    P(title="Binary Search", topic="Searching", sub="Halving", diff="Easy", companies=SVC + PROD,
      fn="binary_search", params=[("nums", "List[int]"), ("target", "int")], ret="int",
      statement="`nums` is sorted ascending with distinct values. Return the index of `target`, or -1 if absent. Aim for O(log n).",
      constraints=["0 <= len(nums) <= 10^4", "distinct values, sorted"],
      solution='''
def binary_search(nums, target):
    lo, hi = 0, len(nums) - 1
    while lo <= hi:
        mid = (lo + hi) // 2
        if nums[mid] == target:
            return mid
        if nums[mid] < target:
            lo = mid + 1
        else:
            hi = mid - 1
    return -1
''', brute="def binary_search(nums, target):\n    return nums.index(target) if target in nums else -1",
      hint="Compare with the middle element and discard the half that can't contain the target.",
      approach="Maintain [lo, hi]. Look at mid: equal → found; smaller → search right half; larger → left half. Stop when the range is empty.", time="O(log n)", space="O(1)",
      cases=[([-1, 0, 3, 5, 9, 12], 9), ([-1, 0, 3, 5, 9, 12], 2), ([], 4), ([7], 7), ([1, 3], 3)],
      gen=lambda r, big: (lambda xs: (xs, r.choice(xs + [999]) if xs else 1))(sorted_ints(r, size(r, big), -3000, 3000, unique=True))),

    P(title="Search Insert Position", topic="Searching", sub="Lower bound", diff="Easy", companies=PROD,
      fn="search_insert", params=[("nums", "List[int]"), ("target", "int")], ret="int",
      statement="`nums` is sorted ascending with distinct values. Return the index of `target` if present, otherwise the index where it would be inserted to keep the order.",
      constraints=["0 <= len(nums) <= 10^4"],
      solution='''
def search_insert(nums, target):
    lo, hi = 0, len(nums)
    while lo < hi:
        mid = (lo + hi) // 2
        if nums[mid] < target:
            lo = mid + 1
        else:
            hi = mid
    return lo
''', brute="def search_insert(nums, target):\n    return sum(1 for x in nums if x < target)",
      hint="You're looking for the first index whose value is ≥ target.",
      approach="Binary search on the half-open range [lo, hi): move lo past values smaller than target; the loop ends at the first value ≥ target.", time="O(log n)", space="O(1)",
      cases=[([1, 3, 5, 6], 5), ([1, 3, 5, 6], 2), ([1, 3, 5, 6], 7), ([], 0), ([1], 0)],
      gen=lambda r, big: (sorted_ints(r, size(r, big), -3000, 3000, unique=True), r.randint(-3100, 3100))),

    P(title="Search in Rotated Sorted Array", topic="Searching", sub="Modified binary search", diff="Medium", companies=PROD,
      fn="search_rotated", params=[("nums", "List[int]"), ("target", "int")], ret="int",
      statement="A sorted array of distinct values was rotated at an unknown pivot (e.g. [0,1,2,4,5,6,7] → [4,5,6,7,0,1,2]). Return the index of `target`, or -1. Aim for O(log n).",
      constraints=["1 <= len(nums) <= 5000", "distinct values"],
      solution='''
def search_rotated(nums, target):
    lo, hi = 0, len(nums) - 1
    while lo <= hi:
        mid = (lo + hi) // 2
        if nums[mid] == target:
            return mid
        if nums[lo] <= nums[mid]:  # left half is sorted
            if nums[lo] <= target < nums[mid]:
                hi = mid - 1
            else:
                lo = mid + 1
        else:  # right half is sorted
            if nums[mid] < target <= nums[hi]:
                lo = mid + 1
            else:
                hi = mid - 1
    return -1
''', brute="def search_rotated(nums, target):\n    return nums.index(target) if target in nums else -1",
      hint="At least one half around mid is always sorted. Is the target inside that sorted half?",
      approach="Find which half [lo..mid] or [mid..hi] is sorted, check whether the target lies in its range, and discard the other half.", time="O(log n)", space="O(1)",
      cases=[([4, 5, 6, 7, 0, 1, 2], 0), ([4, 5, 6, 7, 0, 1, 2], 3), ([1], 0), ([1], 1), ([3, 1], 1), ([5, 1, 3], 5)],
      gen=_rotated),

    P(title="Median of Two Sorted Arrays", topic="Searching", sub="Binary search on partition", diff="Advanced", companies=PROD + ["Goldman Sachs"],
      fn="find_median_sorted_arrays", params=[("a", "List[int]"), ("b", "List[int]")], ret="float", compare="float",
      statement="Return the median of the two sorted arrays combined. Aim for O(log(min(m, n))).",
      constraints=["0 <= len(a), len(b) <= 1000", "1 <= len(a) + len(b)"],
      solution='''
def find_median_sorted_arrays(a, b):
    if len(a) > len(b):
        a, b = b, a
    m, n = len(a), len(b)
    half = (m + n + 1) // 2
    lo, hi = 0, m
    while lo <= hi:
        i = (lo + hi) // 2          # elements taken from a
        j = half - i                # elements taken from b
        a_left = a[i - 1] if i > 0 else float("-inf")
        a_right = a[i] if i < m else float("inf")
        b_left = b[j - 1] if j > 0 else float("-inf")
        b_right = b[j] if j < n else float("inf")
        if a_left <= b_right and b_left <= a_right:
            if (m + n) % 2:
                return float(max(a_left, b_left))
            return (max(a_left, b_left) + min(a_right, b_right)) / 2
        if a_left > b_right:
            hi = i - 1
        else:
            lo = i + 1
    return 0.0
''', brute='''
def find_median_sorted_arrays(a, b):
    c = sorted(a + b)
    n = len(c)
    return float(c[n // 2]) if n % 2 else (c[n // 2 - 1] + c[n // 2]) / 2
''', hint="Binary-search how many elements of the shorter array go into the left half of the merged order.",
      approach="Partition both arrays so the left parts hold half the elements and every left value ≤ every right value. Binary search the cut in the shorter array; the median comes from the values around the cut.", time="O(log min(m, n))", space="O(1)",
      cases=[([1, 3], [2]), ([1, 2], [3, 4]), ([], [1]), ([2], []), ([1, 1, 1], [1, 1]), ([-5, 3, 6], [-2, 9])],
      gen=lambda r, big: (sorted_ints(r, r.randint(0, 300 if big else 7), -50, 50), sorted_ints(r, r.randint(1, 300 if big else 7), -50, 50))),

    # ================================================================== Sorting
    P(title="Bubble Sort", topic="Sorting", sub="Adjacent swaps", diff="Basic", companies=SVC,
      fn="bubble_sort", params=[("nums", "List[int]")], ret="List[int]",
      statement="Sort `nums` in ascending order using bubble sort (repeatedly swap adjacent elements that are out of order) and return it.",
      constraints=["0 <= len(nums) <= 500"],
      solution='''
def bubble_sort(nums):
    n = len(nums)
    for end in range(n - 1, 0, -1):
        swapped = False
        for i in range(end):
            if nums[i] > nums[i + 1]:
                nums[i], nums[i + 1] = nums[i + 1], nums[i]
                swapped = True
        if not swapped:
            break
    return nums
''', brute="def bubble_sort(nums):\n    return sorted(nums)",
      hint="After each pass, the largest remaining element has bubbled to the end.",
      approach="Repeat passes over the unsorted prefix, swapping adjacent out-of-order pairs. Stop early when a pass makes no swaps.", time="O(n²), O(n) if already sorted", space="O(1)",
      cases=[([5, 1, 4, 2, 8],), ([],), ([1],), ([3, 3, 1],), ([-2, -5, 0, -1],)],
      gen=lambda r, big: (ints(r, 300 if big else r.randint(0, 10), -20, 20),)),

    P(title="Insertion Sort", topic="Sorting", sub="Shifting", diff="Easy", companies=SVC,
      fn="insertion_sort", params=[("nums", "List[int]")], ret="List[int]",
      statement="Sort `nums` ascending using insertion sort and return it.",
      constraints=["0 <= len(nums) <= 1000"],
      solution='''
def insertion_sort(nums):
    for i in range(1, len(nums)):
        key = nums[i]
        j = i - 1
        while j >= 0 and nums[j] > key:
            nums[j + 1] = nums[j]
            j -= 1
        nums[j + 1] = key
    return nums
''', brute="def insertion_sort(nums):\n    return sorted(nums)",
      hint="Grow a sorted prefix; insert each new element into its place by shifting larger ones right.",
      approach="For each i, hold nums[i] aside, shift larger elements of the sorted prefix one step right, and drop it into the gap.", time="O(n²), O(n) on nearly sorted input", space="O(1)",
      cases=[([12, 11, 13, 5, 6],), ([],), ([2],), ([1, 2, 3],), ([4, -1, 4, 0],)],
      gen=lambda r, big: (ints(r, 300 if big else r.randint(0, 10), -20, 20),)),

    P(title="Merge Sort", topic="Sorting", sub="Divide and conquer", diff="Medium", companies=SVC + PROD,
      fn="merge_sort", params=[("nums", "List[int]")], ret="List[int]",
      statement="Return `nums` sorted ascending using merge sort.",
      constraints=["0 <= len(nums) <= 5 * 10^4"],
      solution='''
def merge_sort(nums):
    if len(nums) <= 1:
        return nums
    mid = len(nums) // 2
    left = merge_sort(nums[:mid])
    right = merge_sort(nums[mid:])
    out = []
    i = j = 0
    while i < len(left) and j < len(right):
        if left[i] <= right[j]:
            out.append(left[i])
            i += 1
        else:
            out.append(right[j])
            j += 1
    out.extend(left[i:])
    out.extend(right[j:])
    return out
''', brute="def merge_sort(nums):\n    return sorted(nums)",
      hint="Sort each half recursively, then merge two sorted lists with two pointers.",
      approach="Split in half, sort both halves recursively, and merge them by repeatedly taking the smaller front element. Using <= keeps the sort stable.", time="O(n log n)", space="O(n)",
      cases=[([38, 27, 43, 3, 9, 82, 10],), ([],), ([1],), ([2, 1],), ([5, -1, 5, 0, -1],)],
      gen=lambda r, big: (ints(r, size(r, big), -100, 100),)),

    P(title="Quick Sort", topic="Sorting", sub="Partitioning", diff="Medium", companies=SVC + PROD,
      fn="quick_sort", params=[("nums", "List[int]")], ret="List[int]",
      statement="Sort `nums` ascending in place using quicksort (Lomuto or Hoare partition) and return it.",
      constraints=["0 <= len(nums) <= 5 * 10^4"],
      solution='''
def quick_sort(nums):
    def partition(lo, hi):
        pivot = nums[hi]
        i = lo
        for j in range(lo, hi):
            if nums[j] < pivot:
                nums[i], nums[j] = nums[j], nums[i]
                i += 1
        nums[i], nums[hi] = nums[hi], nums[i]
        return i

    def sort(lo, hi):
        while lo < hi:
            mid = (lo + hi) // 2
            nums[mid], nums[hi] = nums[hi], nums[mid]  # middle element as pivot
            p = partition(lo, hi)
            # recurse into the smaller side to keep the stack shallow
            if p - lo < hi - p:
                sort(lo, p - 1)
                lo = p + 1
            else:
                sort(p + 1, hi)
                hi = p - 1

    sort(0, len(nums) - 1)
    return nums
''', brute="def quick_sort(nums):\n    return sorted(nums)",
      hint="Partition around a pivot so smaller values go left, then sort each side.",
      approach="Lomuto partition with the middle element as pivot (avoids worst case on sorted input). Recurse on the smaller part and loop on the larger to bound stack depth.", time="O(n log n) average, O(n²) worst", space="O(log n)",
      cases=[([10, 7, 8, 9, 1, 5],), ([],), ([1],), ([3, 3, 3],), ([5, 4, 3, 2, 1],)],
      gen=lambda r, big: (ints(r, size(r, big), -100, 100),)),

    P(title="Sort Colors (Dutch National Flag)", topic="Sorting", sub="Three-way partition", diff="Medium", companies=PROD + SVC,
      fn="sort_colors", params=[("nums", "List[int]")], ret="List[int]",
      statement="`nums` contains only 0s, 1s and 2s. Sort it in place in one pass without a library sort, and return it.",
      constraints=["1 <= len(nums) <= 300", "nums[i] in {0, 1, 2}"],
      solution='''
def sort_colors(nums):
    low, mid, high = 0, 0, len(nums) - 1
    while mid <= high:
        if nums[mid] == 0:
            nums[low], nums[mid] = nums[mid], nums[low]
            low += 1
            mid += 1
        elif nums[mid] == 1:
            mid += 1
        else:
            nums[mid], nums[high] = nums[high], nums[mid]
            high -= 1
    return nums
''', brute="def sort_colors(nums):\n    return sorted(nums)",
      hint="Keep three regions: 0s before low, 2s after high, and an unknown middle.",
      approach="Dijkstra's three-way partition: a 0 is swapped to the low boundary, a 2 to the high boundary (don't advance mid — the swapped-in value is unchecked), a 1 just advances mid.", time="O(n)", space="O(1)",
      cases=[([2, 0, 2, 1, 1, 0],), ([2, 0, 1],), ([0],), ([1, 1],), ([2, 2, 0, 0],)],
      gen=lambda r, big: (ints(r, 300 if big else r.randint(1, 12), 0, 2),)),

    P(title="Count Inversions", topic="Sorting", sub="Merge sort counting", diff="Hard", companies=PROD + ["Goldman Sachs"],
      fn="count_inversions", params=[("nums", "List[int]")], ret="int",
      statement="Count pairs (i, j) with i < j and nums[i] > nums[j]. Aim for O(n log n).",
      constraints=["0 <= len(nums) <= 10^5"],
      solution='''
def count_inversions(nums):
    def sort(xs):
        if len(xs) <= 1:
            return xs, 0
        mid = len(xs) // 2
        left, a = sort(xs[:mid])
        right, b = sort(xs[mid:])
        merged, count = [], a + b
        i = j = 0
        while i < len(left) and j < len(right):
            if left[i] <= right[j]:
                merged.append(left[i])
                i += 1
            else:
                merged.append(right[j])
                count += len(left) - i  # every remaining left element is > right[j]
                j += 1
        merged += left[i:] + right[j:]
        return merged, count

    return sort(list(nums))[1]
''', brute='''
def count_inversions(nums):
    return sum(1 for i in range(len(nums)) for j in range(i + 1, len(nums)) if nums[i] > nums[j])
''', hint="While merging two sorted halves, when you take from the right, how many left elements does it jump over?",
      approach="Merge sort. During a merge, taking right[j] before the remaining left elements means each of those len(left) − i elements forms an inversion with it.", time="O(n log n)", space="O(n)",
      cases=[([2, 4, 1, 3, 5],), ([],), ([1],), ([5, 4, 3, 2, 1],), ([1, 1, 1],), ([3, 1, 2, 1],)],
      gen=lambda r, big: (ints(r, size(r, big, (0, 12), 600), -20, 20),)),
]
