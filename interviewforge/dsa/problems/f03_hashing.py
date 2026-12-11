from _fam import Fam, arr, code

T = "Hashing"
SVC = ["Infosys", "TCS", "Wipro", "Accenture", "Cognizant"]
PROD = ["Amazon", "Microsoft", "Google", "Flipkart", "Adobe"]


def h1(title, fn, st, body, brute, sub, ret="int", nonempty=False, lo=-6, hi=6):
    return dict(title=title, fn=fn, statement=st, solution=code(f"def {fn}(nums):", body), brute=f"def {fn}(nums):\n    return {brute}\n",
                sub=sub, ret=ret, nonempty=nonempty, lo=lo, hi=hi)


def gen1(r, big, v):
    return (arr(r, big, v.get("lo", -6), v.get("hi", 6), 1 if v.get("nonempty") else 0, 12, 300),)


def cases1(v):
    base = [([7],), ([2, 2, 2],), ([1, 2, 3, 2, 1, 4],), ([-1, 0, 1, -1, 5, 5, 5],)]
    return base if v.get("nonempty") else [([],)] + base


BASIC = [
    h1("Contains Duplicate", "contains_duplicate", "Return True if any value appears at least twice.", "seen = set()\nfor x in nums:\n    if x in seen:\n        return True\n    seen.add(x)\nreturn False", "len(set(nums)) < len(nums)", "Set lookups", "bool"),
    h1("Count Values That Appear Once", "count_singletons", "Return how many values appear exactly once.", "count = {}\nfor x in nums:\n    count[x] = count.get(x, 0) + 1\nreturn sum(1 for c in count.values() if c == 1)", "sum(1 for x in set(nums) if nums.count(x) == 1)", "Frequency count"),
    h1("Sum of Unique Elements", "sum_of_unique", "Return the sum of the values that appear exactly once.", "count = {}\nfor x in nums:\n    count[x] = count.get(x, 0) + 1\nreturn sum(x for x, c in count.items() if c == 1)", "sum(x for x in set(nums) if nums.count(x) == 1)", "Frequency count"),
    h1("Highest Frequency", "highest_frequency", "Return the largest number of times any single value appears (0 for an empty array).", "count = {}\nbest = 0\nfor x in nums:\n    count[x] = count.get(x, 0) + 1\n    best = max(best, count[x])\nreturn best", "max([nums.count(x) for x in nums] or [0])", "Frequency count"),
    h1("Mode of an Array", "mode", "Return the most frequent value; break ties by the smaller value.", "count = {}\nfor x in nums:\n    count[x] = count.get(x, 0) + 1\nreturn min(count, key=lambda x: (-count[x], x))", "min(set(nums), key=lambda x: (-nums.count(x), x))", "Frequency count", nonempty=True),
    h1("Least Frequent Value", "least_frequent", "Return the least frequent value; break ties by the smaller value.", "count = {}\nfor x in nums:\n    count[x] = count.get(x, 0) + 1\nreturn min(count, key=lambda x: (count[x], x))", "min(set(nums), key=lambda x: (nums.count(x), x))", "Frequency count", nonempty=True),
    h1("Number of Good Pairs", "num_identical_pairs", "Return the number of index pairs i < j with nums[i] == nums[j].", "count = {}\npairs = 0\nfor x in nums:\n    pairs += count.get(x, 0)\n    count[x] = count.get(x, 0) + 1\nreturn pairs", "sum(1 for i in range(len(nums)) for j in range(i + 1, len(nums)) if nums[i] == nums[j])", "Frequency count"),
    h1("First Value Seen Twice", "first_seen_twice", "Scanning left to right, return the first value whose second occurrence comes earliest, or None.", "seen = set()\nfor x in nums:\n    if x in seen:\n        return x\n    seen.add(x)\nreturn None", "next((nums[j] for j in range(len(nums)) if nums[j] in nums[:j]), None)", "Set lookups", "Optional[int]"),
    h1("All Values Distinct", "all_distinct", "Return True if no value repeats.", "return len(set(nums)) == len(nums)", "all(nums.count(x) == 1 for x in nums)", "Set lookups", "bool"),
    h1("Count Values Appearing Exactly Twice", "count_pairs_of_values", "Return how many distinct values appear exactly twice.", "count = {}\nfor x in nums:\n    count[x] = count.get(x, 0) + 1\nreturn sum(1 for c in count.values() if c == 2)", "sum(1 for x in set(nums) if nums.count(x) == 2)", "Frequency count"),
    h1("Count Elements With a Successor", "count_with_successor", "Count elements x (with duplicates) such that x + 1 also appears in the array.", "values = set(nums)\nreturn sum(1 for x in nums if x + 1 in values)", "sum(1 for x in nums if (x + 1) in nums)", "Set lookups"),
    h1("Check If a Double Exists", "double_exists", "Return True if there are indices i ≠ j with nums[i] == 2 * nums[j].", "seen = set()\nfor x in nums:\n    if 2 * x in seen or (x % 2 == 0 and x // 2 in seen):\n        return True\n    seen.add(x)\nreturn False", "any(i != j and nums[i] == 2 * nums[j] for i in range(len(nums)) for j in range(len(nums)))", "Complement lookup", "bool"),
    h1("Count Distinct Absolute Values", "count_distinct_abs", "Return how many distinct values |x| occur.", "return len({abs(x) for x in nums})", "len(set(map(abs, nums)))", "Set lookups"),
    h1("Degree of an Array", "degree", "The degree is the maximum frequency of any value. Return it (0 for an empty array).", "count = {}\nfor x in nums:\n    count[x] = count.get(x, 0) + 1\nreturn max(count.values(), default=0)", "max([nums.count(x) for x in set(nums)] or [0])", "Frequency count"),
    h1("Unique Number of Occurrences", "unique_occurrences", "Return True if the number of occurrences of each value is unique.", "count = {}\nfor x in nums:\n    count[x] = count.get(x, 0) + 1\nreturn len(set(count.values())) == len(count)", "len({nums.count(x) for x in set(nums)}) == len(set(nums))", "Frequency count", "bool"),
    h1("Missing Numbers From the Range", "count_missing_in_range", "Return how many integers between min(nums) and max(nums) (inclusive) don't appear in `nums`.", "values = set(nums)\nreturn sum(1 for x in range(min(nums), max(nums) + 1) if x not in values)", "max(nums) - min(nums) + 1 - len(set(nums))", "Set lookups", nonempty=True),
    h1("Count Pairs Summing to Zero", "count_zero_sum_pairs", "Return the number of index pairs i < j with nums[i] + nums[j] == 0.", "count = {}\npairs = 0\nfor x in nums:\n    pairs += count.get(-x, 0)\n    count[x] = count.get(x, 0) + 1\nreturn pairs", "sum(1 for i in range(len(nums)) for j in range(i + 1, len(nums)) if nums[i] + nums[j] == 0)", "Complement lookup"),
    h1("Majority Value Check", "has_majority", "Return True if some value appears in more than half of the positions.", "count = {}\nfor x in nums:\n    count[x] = count.get(x, 0) + 1\n    if count[x] * 2 > len(nums):\n        return True\nreturn False", "any(nums.count(x) * 2 > len(nums) for x in nums)", "Frequency count", "bool", lo=0, hi=2),
    h1("Smallest Missing Non-Negative", "smallest_missing_non_negative", "Return the smallest non-negative integer not in `nums`.", "values = set(nums)\nk = 0\nwhile k in values:\n    k += 1\nreturn k", "min(set(range(len(nums) + 1)) - set(nums))", "Set lookups", lo=0, hi=8),
    h1("Element With Value Equal to Its Frequency", "largest_lucky", "A lucky number's frequency equals its value. Return the largest lucky number, or -1.", "count = {}\nfor x in nums:\n    count[x] = count.get(x, 0) + 1\nreturn max([x for x, c in count.items() if x == c], default=-1)", "max([x for x in set(nums) if nums.count(x) == x] or [-1])", "Frequency count", lo=1, hi=4),
    h1("Count Distinct After Removing Duplicates of the First", "distinct_excluding_first", "Return how many distinct values remain after deleting every occurrence of nums[0].", "first = nums[0]\nreturn len({x for x in nums if x != first})", "len(set(nums) - {nums[0]})", "Set lookups", nonempty=True),
]


def pairs_diff(k):
    return dict(title=f"Count Pairs With Difference {k}", fn=f"count_pairs_diff_{k}", k=k, sub="Complement lookup",
                statement=f"Return the number of index pairs i < j with |nums[i] − nums[j]| == {k}.",
                solution=code(f"def count_pairs_diff_{k}(nums):", f"count = {{}}\npairs = 0\nfor x in nums:\n    pairs += count.get(x - {k}, 0)\n    {'' if k == 0 else f'pairs += count.get(x + {k}, 0)'}\n    count[x] = count.get(x, 0) + 1\nreturn pairs"),
                brute=f"def count_pairs_diff_{k}(nums):\n    return sum(1 for i in range(len(nums)) for j in range(i + 1, len(nums)) if abs(nums[i] - nums[j]) == {k})\n")


def pairs_sum(k):
    return dict(title=f"Count Pairs With Sum {k}", fn=f"count_pairs_sum_{k}" if k >= 0 else f"count_pairs_sum_neg{-k}", k=k, sub="Complement lookup",
                statement=f"Return the number of index pairs i < j with nums[i] + nums[j] == {k}.",
                solution=code("def ${fn}(nums):", f"count = {{}}\npairs = 0\nfor x in nums:\n    pairs += count.get({k} - x, 0)\n    count[x] = count.get(x, 0) + 1\nreturn pairs"),
                brute="def ${fn}(nums):\n" + f"    return sum(1 for i in range(len(nums)) for j in range(i + 1, len(nums)) if nums[i] + nums[j] == {k})\n")


def two(title, fn, st, body, brute, sub, ret="int"):
    return dict(title=title, fn=fn, statement=st, solution=code(f"def {fn}(a, b):", body), brute=f"def {fn}(a, b):\n    return {brute}\n", sub=sub, ret=ret,
                params=[("a", "List[str]"), ("b", "List[str]")], gen=lambda r, big, v: tuple([r.choice(["cat", "dog", "ant", "bee", "owl", "fox"]) for _ in range(r.randint(0, 40 if big else 6))] for _ in range(2)),
                cases=lambda v: [(["cat", "dog", "cat"], ["dog", "owl"]), ([], ["cat"]), (["ant"], ["ant"]), (["bee", "bee"], ["fox"])])


EASY = [
    dict(title="Happy Number", fn="is_happy", params=[("n", "int")], ret="bool", sub="Set lookups", statement="Replace n by the sum of the squares of its digits repeatedly. Return True if this reaches 1, False if it loops forever.",
         solution=code("def is_happy(n):", "seen = set()\nwhile n != 1 and n not in seen:\n    seen.add(n)\n    n = sum(int(d) ** 2 for d in str(n))\nreturn n == 1"),
         brute="def is_happy(n):\n    for _ in range(1000):\n        n = sum(int(d) ** 2 for d in str(n))\n        if n == 1:\n            return True\n    return False\n", gen=lambda r, big, v: (r.randint(1, 10**6),), cases=lambda v: [(19,), (2,), (1,), (7,), (100,)]),
    dict(title="Jewels and Stones", fn="num_jewels_in_stones", params=[("jewels", "str"), ("stones", "str")], sub="Set lookups", statement="Each character of `jewels` is a jewel type. Return how many characters of `stones` are jewels (case-sensitive).",
         solution=code("def num_jewels_in_stones(jewels, stones):", "kinds = set(jewels)\nreturn sum(1 for s in stones if s in kinds)"), brute="def num_jewels_in_stones(jewels, stones):\n    return sum(stones.count(c) for c in set(jewels))\n",
         gen=lambda r, big, v: ("".join(r.sample("aAbBcC", r.randint(0, 4))), "".join(r.choice("aAbBcCz") for _ in range(r.randint(0, 200 if big else 10)))), cases=lambda v: [("aA", "aAAbbbb"), ("z", "ZZ"), ("", "abc"), ("abc", "")]),
    dict(title="Word Pattern", fn="word_pattern", params=[("pattern", "str"), ("s", "str")], ret="bool", sub="Canonical keys", statement="Return True if the space-separated words of `s` follow `pattern` with a one-to-one mapping between letters and words.",
         solution=code("def word_pattern(pattern, s):", "words = s.split()\nif len(words) != len(pattern):\n    return False\na, b = {}, {}\nfor p, w in zip(pattern, words):\n    if a.setdefault(p, w) != w or b.setdefault(w, p) != p:\n        return False\nreturn True"),
         brute="def word_pattern(pattern, s):\n    w = s.split()\n    return len(w) == len(pattern) and len(set(pattern)) == len(set(w)) == len(set(zip(pattern, w)))\n",
         gen=lambda r, big, v: (lambda p: (p, " ".join(r.choice(["dog", "cat", "fish"]) if r.random() < 0.3 else {"a": "dog", "b": "cat", "c": "fish"}[c] for c in p)))("".join(r.choice("abc") for _ in range(r.randint(0, 40 if big else 5)))), cases=lambda v: [("abba", "dog cat cat dog"), ("abba", "dog cat cat fish"), ("aaaa", "dog cat cat dog"), ("", "")]),
    two("Uncommon Words From Two Sentences", "uncommon_from_lists", "A word is uncommon if it appears exactly once in total across both lists. Return the uncommon words sorted.", "count = {}\nfor w in a + b:\n    count[w] = count.get(w, 0) + 1\nreturn sorted(w for w, c in count.items() if c == 1)", "sorted(w for w in set(a + b) if (a + b).count(w) == 1)", "Frequency count", "List[str]"),
    two("Minimum Index Sum of Two Lists", "min_index_sum_common", "Return the common words with the smallest i + j where a[i] == b[j] (first occurrences), sorted. Return [] if none are common.", "pos = {}\nfor i, w in enumerate(a):\n    pos.setdefault(w, i)\nbest, out = None, []\nseen = set()\nfor j, w in enumerate(b):\n    if w in pos and w not in seen:\n        seen.add(w)\n        s = pos[w] + j\n        if best is None or s < best:\n            best, out = s, [w]\n        elif s == best:\n            out.append(w)\nreturn sorted(out)", "(lambda c: sorted(w for w in c if a.index(w) + b.index(w) == min(a.index(x) + b.index(x) for x in c)))(set(a) & set(b))", "Complement lookup", "List[str]"),
    two("Words Common to Both Lists", "common_words_count", "Return how many distinct words appear in both lists.", "return len(set(a) & set(b))", "sum(1 for w in set(a) if w in b)", "Set lookups"),
    h1("Max Number of Balloons From Digits", "max_pairs_formed", "Pair up equal values (each value can be used in one pair). Return [number of pairs, number of leftover elements].", "count = {}\nfor x in nums:\n    count[x] = count.get(x, 0) + 1\npairs = sum(c // 2 for c in count.values())\nreturn [pairs, len(nums) - 2 * pairs]", "[sum(nums.count(x) // 2 for x in set(nums)), len(nums) - 2 * sum(nums.count(x) // 2 for x in set(nums))]", "Frequency count", "List[int]"),
    h1("Shortest Subarray With the Array's Degree", "find_shortest_subarray_degree", "Return the length of the shortest contiguous subarray with the same degree (max frequency) as the whole array.", "first, last, count = {}, {}, {}\nfor i, x in enumerate(nums):\n    first.setdefault(x, i)\n    last[x] = i\n    count[x] = count.get(x, 0) + 1\ndeg = max(count.values())\nreturn min(last[x] - first[x] + 1 for x in count if count[x] == deg)", "min(j - i + 1 for i in range(len(nums)) for j in range(i, len(nums)) if max(nums[i:j + 1].count(x) for x in nums[i:j + 1]) == max(nums.count(x) for x in nums))", "Frequency count", nonempty=True),
    h1("Distribute Candies", "distribute_candies", "`nums` (even length) are candy types. You may eat half of them. Return the maximum number of different types you can eat.", "return min(len(set(nums)), len(nums) // 2)", "min(len(set(nums)), len(nums) // 2)", "Set lookups"),
    h1("Find Lucky Integer Count", "count_value_frequency_matches", "Return how many distinct values x have frequency equal to x.", "count = {}\nfor x in nums:\n    count[x] = count.get(x, 0) + 1\nreturn sum(1 for x, c in count.items() if x == c)", "sum(1 for x in set(nums) if nums.count(x) == x)", "Frequency count", lo=1, hi=4),
]

for v in EASY:
    v.setdefault("params", [("nums", "List[int]")])


def longest_sum_k(k):
    return dict(title=f"Longest Subarray With Sum {k}", fn=f"longest_sum_{k}" if k >= 0 else f"longest_sum_neg{-k}", k=k, sub="Prefix sums",
                statement=f"Return the length of the longest contiguous subarray whose sum equals {k} (0 if none). Values can be negative.",
                solution=code("def ${fn}(nums):", f"first = {{0: -1}}\nprefix = 0\nbest = 0\nfor i, x in enumerate(nums):\n    prefix += x\n    if prefix - ({k}) in first:\n        best = max(best, i - first[prefix - ({k})])\n    first.setdefault(prefix, i)\nreturn best"),
                brute="def ${fn}(nums):\n" + f"    return max([j - i + 1 for i in range(len(nums)) for j in range(i, len(nums)) if sum(nums[i:j + 1]) == {k}] or [0])\n")


def pairs_div(k):
    return dict(title=f"Count Pairs With Sum Divisible by {k}", fn=f"count_pairs_div_{k}", k=k, sub="Frequency count",
                statement=f"Return the number of index pairs i < j with (nums[i] + nums[j]) divisible by {k}.",
                solution=code(f"def count_pairs_div_{k}(nums):", f"count = {{}}\npairs = 0\nfor x in nums:\n    pairs += count.get((-x) % {k}, 0)\n    count[x % {k}] = count.get(x % {k}, 0) + 1\nreturn pairs"),
                brute=f"def count_pairs_div_{k}(nums):\n    return sum(1 for i in range(len(nums)) for j in range(i + 1, len(nums)) if (nums[i] + nums[j]) % {k} == 0)\n", lo=-20, hi=20)


def window_distinct(k):
    return dict(title=f"Distinct Values in Every Window of Size {k}", fn=f"distinct_in_windows_{k}", k=k, sub="Frequency count", ret="List[int]",
                statement=f"For every contiguous window of size {k}, return the number of distinct values it contains (an empty list if len(nums) < {k}).",
                solution=code(f"def distinct_in_windows_{k}(nums):", f"count = {{}}\nout = []\nfor i, x in enumerate(nums):\n    count[x] = count.get(x, 0) + 1\n    if i >= {k}:\n        old = nums[i - {k}]\n        count[old] -= 1\n        if count[old] == 0:\n            del count[old]\n    if i >= {k} - 1:\n        out.append(len(count))\nreturn out"),
                brute=f"def distinct_in_windows_{k}(nums):\n    return [len(set(nums[i:i + {k}])) for i in range(len(nums) - {k} + 1)]\n")


MED = [
    dict(title="Four Sum Count", fn="four_sum_count", params=[("a", "List[int]"), ("b", "List[int]"), ("c", "List[int]"), ("d", "List[int]")], sub="Complement lookup",
         statement="Return the number of tuples (i, j, k, l) with a[i] + b[j] + c[k] + d[l] == 0.",
         solution=code("def four_sum_count(a, b, c, d):", "sums = {}\nfor x in a:\n    for y in b:\n        sums[x + y] = sums.get(x + y, 0) + 1\nreturn sum(sums.get(-(x + y), 0) for x in c for y in d)"),
         brute="def four_sum_count(a, b, c, d):\n    return sum(1 for w in a for x in b for y in c for z in d if w + x + y + z == 0)\n",
         gen=lambda r, big, v: tuple(arr(r, False, -4, 4, 0, 6) for _ in range(4)), cases=lambda v: [([1, 2], [-2, -1], [-1, 2], [0, 2]), ([0], [0], [0], [0]), ([], [1], [1], [1])]),
    dict(title="Brick Wall", fn="least_bricks", params=[("wall", "List[List[int]]")], sub="Frequency count",
         statement="Each row of the wall lists brick widths; all rows have the same total width. Draw a vertical line top to bottom crossing the fewest bricks (edges don't count; not at the two outer edges). Return that number.",
         solution=code("def least_bricks(wall):", "edges = {}\nfor row in wall:\n    x = 0\n    for w in row[:-1]:\n        x += w\n        edges[x] = edges.get(x, 0) + 1\nreturn len(wall) - max(edges.values(), default=0)"),
         brute="def least_bricks(wall):\n    W = sum(wall[0])\n    if W == 1:\n        return len(wall)\n    best = len(wall)\n    for x in range(1, W):\n        crossed = 0\n        for row in wall:\n            s = 0\n            for w in row:\n                if s < x < s + w:\n                    crossed += 1\n                s += w\n        best = min(best, crossed)\n    return best\n",
         gen=lambda r, big, v: (lambda W: ([_split(r, W) for _ in range(r.randint(1, 30 if big else 5))],))(r.randint(1, 12)), cases=lambda v: [([[1, 2, 2, 1], [3, 1, 2], [1, 3, 2], [2, 4], [3, 1, 2], [1, 3, 1, 1]],), ([[1], [1], [1]],), ([[2, 1], [1, 2]],)]),
    dict(title="Equal Row and Column Pairs", fn="equal_pairs", params=[("grid", "List[List[int]]")], sub="Canonical keys",
         statement="The grid is n×n. Return the number of pairs (row i, column j) where row i and column j are equal as sequences.",
         solution=code("def equal_pairs(grid):", "rows = {}\nfor r in grid:\n    rows[tuple(r)] = rows.get(tuple(r), 0) + 1\nreturn sum(rows.get(tuple(c), 0) for c in zip(*grid))"),
         brute="def equal_pairs(grid):\n    n = len(grid)\n    return sum(1 for i in range(n) for j in range(n) if all(grid[i][k] == grid[k][j] for k in range(n)))\n",
         gen=lambda r, big, v: (lambda n: ([[r.randint(1, 2) for _ in range(n)] for _ in range(n)],))(r.randint(1, 10 if big else 4)), cases=lambda v: [([[3, 2, 1], [1, 7, 6], [2, 7, 7]],), ([[1]],), ([[1, 1], [1, 1]],)]),
    dict(title="Count Anagram Groups", fn="count_anagram_groups", params=[("words", "List[str]")], sub="Grouping", statement="Return the number of groups the words fall into when anagrams are grouped together.",
         solution=code("def count_anagram_groups(words):", "return len({''.join(sorted(w)) for w in words})"),
         brute="def count_anagram_groups(words):\n    groups = []\n    for w in words:\n        if not any(sorted(g) == sorted(w) for g in groups):\n            groups.append(w)\n    return len(groups)\n",
         gen=lambda r, big, v: (["".join(r.choice("abc") for _ in range(r.randint(0, 3))) for _ in range(r.randint(0, 60 if big else 8))],), cases=lambda v: [(["eat", "tea", "tan", "ate", "nat", "bat"],), ([],), ([""],), (["ab", "ba", "abc"],)]),
    dict(title="Largest Anagram Group Size", fn="largest_anagram_group", params=[("words", "List[str]")], sub="Grouping", statement="Return the size of the largest group of words that are anagrams of each other (0 for no words).",
         solution=code("def largest_anagram_group(words):", "groups = {}\nfor w in words:\n    key = ''.join(sorted(w))\n    groups[key] = groups.get(key, 0) + 1\nreturn max(groups.values(), default=0)"),
         brute="def largest_anagram_group(words):\n    return max([sum(1 for x in words if sorted(x) == sorted(w)) for w in words] or [0])\n",
         gen=lambda r, big, v: (["".join(r.choice("abc") for _ in range(r.randint(0, 3))) for _ in range(r.randint(0, 60 if big else 8))],), cases=lambda v: [(["eat", "tea", "tan", "ate", "nat", "bat"],), ([],), (["a"],)]),
    dict(title="Group Words by Length and Sort", fn="group_by_length", params=[("words", "List[str]")], ret="List[List[str]]", sub="Grouping", statement="Group the words by length. Return the groups ordered by length, each group's words sorted alphabetically (duplicates kept).",
         solution=code("def group_by_length(words):", "groups = {}\nfor w in words:\n    groups.setdefault(len(w), []).append(w)\nreturn [sorted(groups[k]) for k in sorted(groups)]"),
         brute="def group_by_length(words):\n    return [sorted(w for w in words if len(w) == L) for L in sorted({len(w) for w in words})]\n",
         gen=lambda r, big, v: (["".join(r.choice("abc") for _ in range(r.randint(0, 4))) for _ in range(r.randint(0, 60 if big else 8))],), cases=lambda v: [(["a", "bb", "c", "dd", "eee"],), ([],), ([""],)]),
    dict(title="Max Sum of a Pair With Equal Digit Sum", fn="max_equal_digit_sum_pair", sub="Grouping", statement="Return the maximum nums[i] + nums[j] (i ≠ j) over pairs whose digit sums are equal, or -1 if there is no such pair. All values are non-negative.",
         solution=code("def max_equal_digit_sum_pair(nums):", "best_by_sum = {}\nbest = -1\nfor x in nums:\n    d = sum(int(c) for c in str(x))\n    if d in best_by_sum:\n        best = max(best, best_by_sum[d] + x)\n        best_by_sum[d] = max(best_by_sum[d], x)\n    else:\n        best_by_sum[d] = x\nreturn best"),
         brute="def max_equal_digit_sum_pair(nums):\n    ds = lambda x: sum(map(int, str(x)))\n    return max([nums[i] + nums[j] for i in range(len(nums)) for j in range(i + 1, len(nums)) if ds(nums[i]) == ds(nums[j])] or [-1])\n", lo=0, hi=99),
    dict(title="Count Complete Subarrays", fn="count_complete_subarrays", sub="Frequency count", statement="A subarray is complete if it contains as many distinct values as the whole array. Return the number of complete subarrays.",
         solution=code("def count_complete_subarrays(nums):", "need = len(set(nums))\ncount = {}\nleft = total = 0\nfor right, x in enumerate(nums):\n    count[x] = count.get(x, 0) + 1\n    while len(count) == need:\n        count[nums[left]] -= 1\n        if count[nums[left]] == 0:\n            del count[nums[left]]\n        left += 1\n    total += left\nreturn total"),
         brute="def count_complete_subarrays(nums):\n    need = len(set(nums))\n    return sum(1 for i in range(len(nums)) for j in range(i, len(nums)) if len(set(nums[i:j + 1])) == need)\n", lo=0, hi=3),
    dict(title="Find Pairs With Unique Differences", fn="find_pairs_diff_k", params=[("nums", "List[int]"), ("k", "int")], sub="Complement lookup", statement="Return the number of unique value pairs (a, b) with a ≤ b and b − a == k (k ≥ 0).",
         solution=code("def find_pairs_diff_k(nums, k):", "from collections import Counter\nc = Counter(nums)\nif k == 0:\n    return sum(1 for v in c.values() if v > 1)\nreturn sum(1 for x in c if x + k in c)"),
         brute="def find_pairs_diff_k(nums, k):\n    return len({(nums[i], nums[j]) if nums[i] <= nums[j] else (nums[j], nums[i]) for i in range(len(nums)) for j in range(len(nums)) if i != j and abs(nums[i] - nums[j]) == k})\n",
         gen=lambda r, big, v: (arr(r, big, -6, 6), r.randint(0, 4)), cases=lambda v: [([3, 1, 4, 1, 5], 2), ([1, 2, 3, 4, 5], 1), ([1, 3, 1, 5, 4], 0), ([], 1)]),
    dict(title="Check Arithmetic Progression After Rearranging", fn="can_make_arithmetic", sub="Set lookups", ret="bool", statement="Return True if `nums` (len ≥ 2) can be rearranged into an arithmetic progression. Aim for O(n) with a set.",
         solution=code("def can_make_arithmetic(nums):", "lo, hi, n = min(nums), max(nums), len(nums)\nif (hi - lo) % (n - 1):\n    return False\nd = (hi - lo) // (n - 1)\nif d == 0:\n    return len(set(nums)) == 1\nvalues = set(nums)\nreturn len(values) == n and all(lo + i * d in values for i in range(n))"),
         brute="def can_make_arithmetic(nums):\n    a = sorted(nums)\n    return len({a[i + 1] - a[i] for i in range(len(a) - 1)}) == 1\n",
         gen=lambda r, big, v: ([r.randint(-5, 5) for _ in range(r.randint(2, 6))] if r.random() < 0.5 else (lambda a, d, n: r.sample([a + i * d for i in range(n)], n))(r.randint(-9, 9), r.randint(-3, 3), r.randint(2, 40 if big else 6)),), cases=lambda v: [([3, 5, 1],), ([1, 2, 4],), ([7, 7],), ([1, 1, 2],)]),
]


def _split(r, W):
    out, left = [], W
    while left:
        w = r.randint(1, left)
        out.append(w)
        left -= w
    return out


for v in MED:
    v.setdefault("params", [("nums", "List[int]")])


def odd_k(k):
    return dict(title=f"Count Subarrays With Exactly {k} Odd Number{'s' if k > 1 else ''}", fn=f"subarrays_with_{k}_odds", k=k, sub="Prefix sums", lo=0, hi=9,
                statement=f"Return the number of contiguous subarrays containing exactly {k} odd number{'s' if k > 1 else ''}.",
                solution=code(f"def subarrays_with_{k}_odds(nums):", f"count = {{0: 1}}\nodds = total = 0\nfor x in nums:\n    odds += x % 2\n    total += count.get(odds - {k}, 0)\n    count[odds] = count.get(odds, 0) + 1\nreturn total"),
                brute=f"def subarrays_with_{k}_odds(nums):\n    return sum(1 for i in range(len(nums)) for j in range(i, len(nums)) if sum(x % 2 for x in nums[i:j + 1]) == {k})\n")


def longest_div(k):
    return dict(title=f"Longest Subarray With Sum Divisible by {k}", fn=f"longest_divisible_by_{k}", k=k, sub="Prefix sums", lo=-20, hi=20,
                statement=f"Return the length of the longest contiguous subarray whose sum is divisible by {k} (0 if none).",
                solution=code(f"def longest_divisible_by_{k}(nums):", f"first = {{0: -1}}\nprefix = best = 0\nfor i, x in enumerate(nums):\n    prefix = (prefix + x) % {k}\n    if prefix in first:\n        best = max(best, i - first[prefix])\n    else:\n        first[prefix] = i\nreturn best"),
                brute=f"def longest_divisible_by_{k}(nums):\n    return max([j - i + 1 for i in range(len(nums)) for j in range(i, len(nums)) if sum(nums[i:j + 1]) % {k} == 0] or [0])\n")


def xor_k(k):
    return dict(title=f"Count Subarrays With XOR {k}", fn=f"subarrays_xor_{k}", k=k, sub="Prefix sums", lo=0, hi=7,
                statement=f"Return the number of contiguous, non-empty subarrays whose XOR of elements equals {k}.",
                solution=code(f"def subarrays_xor_{k}(nums):", f"count = {{0: 1}}\nprefix = total = 0\nfor x in nums:\n    prefix ^= x\n    total += count.get(prefix ^ {k}, 0)\n    count[prefix] = count.get(prefix, 0) + 1\nreturn total"),
                brute=f"def subarrays_xor_{k}(nums):\n    from functools import reduce\n    return sum(1 for i in range(len(nums)) for j in range(i, len(nums)) if reduce(lambda a, b: a ^ b, nums[i:j + 1]) == {k})\n")


HARD = [
    h1("Largest Zero-Sum Subarray Length", "longest_zero_sum", "Return the length of the longest contiguous subarray with sum 0.", "first = {0: -1}\nprefix = best = 0\nfor i, x in enumerate(nums):\n    prefix += x\n    if prefix in first:\n        best = max(best, i - first[prefix])\n    else:\n        first[prefix] = i\nreturn best", "max([j - i + 1 for i in range(len(nums)) for j in range(i, len(nums)) if sum(nums[i:j + 1]) == 0] or [0])", "Prefix sums"),
    h1("Count Zero-Sum Subarrays", "count_zero_sum_subarrays", "Return the number of contiguous, non-empty subarrays with sum 0.", "count = {0: 1}\nprefix = total = 0\nfor x in nums:\n    prefix += x\n    total += count.get(prefix, 0)\n    count[prefix] = count.get(prefix, 0) + 1\nreturn total", "sum(1 for i in range(len(nums)) for j in range(i, len(nums)) if sum(nums[i:j + 1]) == 0)", "Prefix sums", lo=-3, hi=3),
    h1("Count Nice Pairs", "count_nice_pairs", "rev(x) reverses the digits of x. A pair i < j is nice if nums[i] + rev(nums[j]) == nums[j] + rev(nums[i]). Return the number of nice pairs (values are non-negative).", "count = {}\ntotal = 0\nfor x in nums:\n    key = x - int(str(x)[::-1])\n    total += count.get(key, 0)\n    count[key] = count.get(key, 0) + 1\nreturn total", "sum(1 for i in range(len(nums)) for j in range(i + 1, len(nums)) if nums[i] + int(str(nums[j])[::-1]) == nums[j] + int(str(nums[i])[::-1]))", "Canonical keys", lo=0, hi=120),
    h1("Count Subarrays With Equal 0s, 1s and 2s", "count_equal_012", "`nums` contains only 0, 1 and 2. Return how many contiguous subarrays have equally many 0s, 1s and 2s.", "count = {(0, 0): 1}\nz = o = t = total = 0\nfor x in nums:\n    z += x == 0\n    o += x == 1\n    t += x == 2\n    key = (z - o, o - t)\n    total += count.get(key, 0)\n    count[key] = count.get(key, 0) + 1\nreturn total", "sum(1 for i in range(len(nums)) for j in range(i, len(nums)) if nums[i:j + 1].count(0) == nums[i:j + 1].count(1) == nums[i:j + 1].count(2))", "Canonical keys", lo=0, hi=2),
    h1("Longest Well-Performing Interval", "longest_wpi", "A day is tiring if hours > 8. Return the length of the longest interval where tiring days strictly outnumber non-tiring days (nums are hours).", "score = 0\nfirst = {}\nbest = 0\nfor i, h in enumerate(nums):\n    score += 1 if h > 8 else -1\n    if score > 0:\n        best = i + 1\n    else:\n        first.setdefault(score, i)\n        if score - 1 in first:\n            best = max(best, i - first[score - 1])\nreturn best", "max([j - i + 1 for i in range(len(nums)) for j in range(i, len(nums)) if sum(1 if h > 8 else -1 for h in nums[i:j + 1]) > 0] or [0])", "Prefix sums", lo=6, hi=10),
    h1("Contiguous Array of Even and Odd", "longest_balanced_parity", "Return the length of the longest contiguous subarray with equally many even and odd numbers.", "first = {0: -1}\nbal = best = 0\nfor i, x in enumerate(nums):\n    bal += 1 if x % 2 else -1\n    if bal in first:\n        best = max(best, i - first[bal])\n    else:\n        first[bal] = i\nreturn best", "max([j - i + 1 for i in range(len(nums)) for j in range(i, len(nums)) if sum(1 if x % 2 else -1 for x in nums[i:j + 1]) == 0] or [0])", "Prefix sums"),
]


def k_distinct(k):
    return dict(title=f"Subarrays With Exactly {k} Different Integers", fn=f"subarrays_with_{k}_distinct", k=k, sub="Frequency count", lo=1, hi=4,
                statement=f"Return the number of contiguous subarrays that contain exactly {k} different integers.",
                solution=code(f"def subarrays_with_{k}_distinct(nums):", f"def at_most(k):\n    count = {{}}\n    left = total = 0\n    for right, x in enumerate(nums):\n        count[x] = count.get(x, 0) + 1\n        while len(count) > k:\n            count[nums[left]] -= 1\n            if count[nums[left]] == 0:\n                del count[nums[left]]\n            left += 1\n        total += right - left + 1\n    return total\nreturn at_most({k}) - at_most({k - 1})"),
                brute=f"def subarrays_with_{k}_distinct(nums):\n    return sum(1 for i in range(len(nums)) for j in range(i, len(nums)) if len(set(nums[i:j + 1])) == {k})\n")


def freq_after_inc(k):
    return dict(title=f"Maximum Frequency After {k} Increments", fn=f"max_frequency_{k}_increments", k=k, sub="Frequency count", lo=1, hi=12, nonempty=True,
                statement=f"In one operation you may increase any element by 1. Using at most {k} operations, return the maximum possible frequency of any value.",
                solution=code(f"def max_frequency_{k}_increments(nums):", f"a = sorted(nums)\nleft = total = best = 0\nfor right, x in enumerate(a):\n    total += x\n    while x * (right - left + 1) - total > {k}:\n        total -= a[left]\n        left += 1\n    best = max(best, right - left + 1)\nreturn best"),
                brute=f"def max_frequency_{k}_increments(nums):\n    best = 0\n    for t in set(nums):\n        costs = sorted(t - x for x in nums if x <= t)\n        used, cnt = 0, 0\n        for c in costs:\n            if used + c <= {k}:\n                used += c\n                cnt += 1\n        best = max(best, cnt)\n    return best\n")


NONNEG = lambda v: [([51, 71, 17, 42],), ([],), ([7],), ([18, 43, 36, 13, 7],), ([42, 11, 1, 97],)]
for _v in MED + HARD:
    if _v["fn"] in ("max_equal_digit_sum_pair", "count_nice_pairs"):
        _v["cases"] = NONNEG

COMMON = dict(topic=T, hint="A dictionary (value → count / first index) or a set turns repeated searching into O(1) lookups.",
              approach="One pass with a hash map or set; the brute force compares all pairs or subarrays directly.", time="O(n)", space="O(n)",
              params=[("nums", "List[int]")], ret="int", gen=gen1, cases=cases1, companies=SVC)

FAMILIES = [
    Fam("hash-basic", diff="Basic", variants=BASIC, **COMMON, sub="Frequency count"),
    Fam("hash-easy", diff="Easy", variants=EASY, **COMMON, sub="Frequency count"),
    Fam("hash-pairs-diff", diff="Easy", variants=[pairs_diff(k) for k in range(0, 10)], **COMMON, sub="Complement lookup"),
    Fam("hash-pairs-sum", diff="Easy", variants=[pairs_sum(k) for k in range(-4, 11)], **COMMON, sub="Complement lookup"),
    Fam("hash-medium", diff="Medium", variants=MED, **{**COMMON, "companies": PROD + SVC[:2]}, sub="Frequency count"),
    Fam("hash-longest-k", diff="Medium", variants=[longest_sum_k(k) for k in range(-3, 9)], **{**COMMON, "approach": "Store the first index of each prefix sum; a subarray (i, j] has sum k when prefix[j] − prefix[i] = k."}, sub="Prefix sums"),
    Fam("hash-pairs-div", diff="Medium", variants=[pairs_div(k) for k in range(2, 14)], **{**COMMON, "approach": "Count remainders; a pair works when the remainders add up to 0 mod k."}, sub="Frequency count"),
    Fam("hash-window", diff="Medium", variants=[window_distinct(k) for k in range(2, 9)], **{**COMMON, "approach": "Slide a window of size k, keeping a count per value; the number of keys is the distinct count."}, sub="Frequency count"),
    Fam("hash-hard", diff="Hard", variants=HARD, **{**COMMON, "companies": PROD}, sub="Prefix sums"),
    Fam("hash-odd-k", diff="Hard", variants=[odd_k(k) for k in range(1, 8)], **{**COMMON, "companies": PROD, "approach": "Prefix count of odd numbers + a map of how often each prefix count has occurred."}, sub="Prefix sums"),
    Fam("hash-longest-div", diff="Hard", variants=[longest_div(k) for k in range(2, 11)], **{**COMMON, "companies": PROD, "approach": "Store the first index of each prefix remainder mod k; equal remainders bound a divisible subarray."}, sub="Prefix sums"),
    Fam("hash-xor", diff="Hard", variants=[xor_k(k) for k in range(0, 8)], **{**COMMON, "companies": PROD, "approach": "prefix ^ k must be a previously seen prefix XOR; count how often each prefix XOR occurred."}, sub="Prefix sums"),
    Fam("hash-k-distinct", diff="Advanced", variants=[k_distinct(k) for k in range(1, 9)], **{**COMMON, "companies": PROD, "time": "O(n)", "approach": "exactly(k) = atMost(k) − atMost(k − 1); atMost uses a sliding window with a frequency map."}, sub="Frequency count"),
    Fam("hash-freq-inc", diff="Advanced", variants=[freq_after_inc(k) for k in range(1, 9)], **{**COMMON, "companies": PROD, "time": "O(n log n)", "approach": "Sort, then grow a window whose elements can all be raised to its largest value within the budget: x·len − sum ≤ k."}, sub="Frequency count"),
]
