from _lib import P, ints, word, size

SVC = ["Infosys", "TCS", "Wipro", "Accenture", "Cognizant"]

PROBLEMS = [
    # ================================================================== Arrays
    P(title="Sum of Array", topic="Arrays", sub="Traversal", diff="Basic", companies=SVC,
      fn="array_sum", params=[("nums", "List[int]")], ret="int",
      statement="Return the sum of all numbers in `nums`. An empty array has sum 0.",
      constraints=["0 <= len(nums) <= 10^5", "-10^4 <= nums[i] <= 10^4"],
      solution='''
def array_sum(nums):
    total = 0
    for x in nums:
        total += x
    return total
''', brute="def array_sum(nums):\n    return sum(nums)",
      hint="Keep a running total while you walk the array once.",
      approach="Walk the array once, adding each element to an accumulator that starts at 0.", time="O(n)", space="O(1)",
      cases=[([1, 2, 3, 4],), ([],), ([-5],), ([3, -3, 7, 7],), ([0, 0, 0],)],
      gen=lambda r, big: (ints(r, size(r, big), -10**4, 10**4),)),

    P(title="Largest Element", topic="Arrays", sub="Traversal", diff="Basic", companies=SVC,
      fn="find_max", params=[("nums", "List[int]")], ret="int",
      statement="Return the largest number in the non-empty array `nums` without using the built-in `max`.",
      constraints=["1 <= len(nums) <= 10^5", "-10^9 <= nums[i] <= 10^9"],
      solution='''
def find_max(nums):
    best = nums[0]
    for i in range(1, len(nums)):
        if nums[i] > best:
            best = nums[i]
    return best
''', brute="def find_max(nums):\n    return max(nums)",
      hint="Start with the first element as the best so far.",
      approach="Track the best value seen so far, replacing it whenever a larger element appears.", time="O(n)", space="O(1)",
      cases=[([3, 9, 2, 7],), ([-4],), ([-8, -3, -10],), ([5, 5, 5],), ([1, 2, 3, 4, 100],)],
      gen=lambda r, big: (ints(r, size(r, big), -10**9, 10**9),)),

    P(title="Second Largest Distinct", topic="Arrays", sub="Traversal", diff="Easy", companies=SVC + ["Capgemini"],
      fn="second_largest", params=[("nums", "List[int]")], ret="int",
      statement="Return the second largest **distinct** value in `nums`. If it doesn't exist (fewer than two distinct values), return -1.",
      constraints=["0 <= len(nums) <= 10^5", "0 <= nums[i] <= 10^9"],
      solution='''
def second_largest(nums):
    first = second = -1
    for x in nums:
        if x > first:
            first, second = x, first
        elif first > x > second:
            second = x
    return second
''', brute="def second_largest(nums):\n    s = sorted(set(nums))\n    return s[-2] if len(s) >= 2 else -1",
      hint="Track the largest and second largest in one pass; skip values equal to the largest.",
      approach="Maintain `first` and `second`. A new maximum pushes the old one into `second`; a value strictly between them updates `second`. Duplicates of the maximum are ignored.",
      time="O(n)", space="O(1)",
      cases=[([12, 35, 1, 10, 34, 1],), ([10, 10, 10],), ([],), ([7],), ([5, 9],), ([9, 9, 4, 4],)],
      gen=lambda r, big: (ints(r, size(r, big), 0, 30),)),

    P(title="Move Zeroes to End", topic="Arrays", sub="In-place", diff="Easy", companies=SVC + ["Amazon"],
      fn="move_zeroes", params=[("nums", "List[int]")], ret="List[int]",
      statement="Move every 0 in `nums` to the end while keeping the relative order of the non-zero elements. Modify the list in place and return it.",
      constraints=["0 <= len(nums) <= 10^4"],
      solution='''
def move_zeroes(nums):
    write = 0
    for read in range(len(nums)):
        if nums[read] != 0:
            nums[write], nums[read] = nums[read], nums[write]
            write += 1
    return nums
''', brute="def move_zeroes(nums):\n    nz = [x for x in nums if x != 0]\n    return nz + [0] * (len(nums) - len(nz))",
      hint="Use a write pointer for the next position of a non-zero element.",
      approach="Scan with a read pointer; whenever it sees a non-zero, swap it into the write position and advance write. Zeros drift to the end and order is preserved.",
      time="O(n)", space="O(1)",
      cases=[([0, 1, 0, 3, 12],), ([0],), ([],), ([1, 2, 3],), ([0, 0, 1],), ([4, 0, -2, 0, 0, 7],)],
      gen=lambda r, big: ([r.choice([0, 0, r.randint(-9, 9)]) for _ in range(size(r, big))],)),

    P(title="Maximum Subarray Sum", topic="Arrays", sub="Kadane", diff="Medium", companies=["Amazon", "Microsoft", "Infosys", "Flipkart"],
      fn="max_subarray", params=[("nums", "List[int]")], ret="int",
      statement="Find the contiguous, non-empty subarray with the largest sum and return that sum.",
      constraints=["1 <= len(nums) <= 10^5", "-10^4 <= nums[i] <= 10^4"],
      solution='''
def max_subarray(nums):
    best = cur = nums[0]
    for i in range(1, len(nums)):
        cur = max(nums[i], cur + nums[i])
        best = max(best, cur)
    return best
''', brute='''
def max_subarray(nums):
    best = nums[0]
    for i in range(len(nums)):
        s = 0
        for j in range(i, len(nums)):
            s += nums[j]
            best = max(best, s)
    return best
''', hint="At each index, decide: extend the previous subarray, or start fresh here?",
      approach="Kadane's algorithm: `cur` is the best sum of a subarray ending at i — either nums[i] alone or cur + nums[i]. The answer is the best `cur` seen.",
      time="O(n)", space="O(1)",
      cases=[([-2, 1, -3, 4, -1, 2, 1, -5, 4],), ([1],), ([-3, -1, -2],), ([5, 4, -1, 7, 8],), ([0, 0],)],
      gen=lambda r, big: (ints(r, 400 if big else r.randint(1, 15), -20, 20),)),

    P(title="Product of Array Except Self", topic="Arrays", sub="Prefix products", diff="Medium", companies=["Amazon", "Microsoft", "Adobe"],
      fn="product_except_self", params=[("nums", "List[int]")], ret="List[int]",
      statement="Return an array `answer` where `answer[i]` is the product of all elements of `nums` except `nums[i]`. Do it in O(n) without using division.",
      constraints=["2 <= len(nums) <= 10^5", "-30 <= nums[i] <= 30"],
      solution='''
def product_except_self(nums):
    n = len(nums)
    answer = [1] * n
    prefix = 1
    for i in range(n):
        answer[i] = prefix
        prefix *= nums[i]
    suffix = 1
    for i in range(n - 1, -1, -1):
        answer[i] *= suffix
        suffix *= nums[i]
    return answer
''', brute='''
def product_except_self(nums):
    out = []
    for i in range(len(nums)):
        p = 1
        for j in range(len(nums)):
            if j != i:
                p *= nums[j]
        out.append(p)
    return out
''', hint="answer[i] = (product of everything left of i) × (product of everything right of i).",
      approach="First pass stores the prefix product before each index; second pass multiplies in the suffix product after each index. No division, so zeros are handled naturally.",
      time="O(n)", space="O(1) extra (output excluded)",
      cases=[([1, 2, 3, 4],), ([-1, 1, 0, -3, 3],), ([0, 0],), ([2, 3],), ([1, -1, 1, -1],)],
      gen=lambda r, big: (ints(r, 300 if big else r.randint(2, 10), -3, 3),)),

    # ================================================================== Strings
    P(title="Reverse a String", topic="Strings", sub="Two-pointer swap", diff="Basic", companies=SVC,
      fn="reverse_string", params=[("s", "str")], ret="str",
      statement="Return the string `s` reversed.",
      constraints=["0 <= len(s) <= 10^5"],
      solution='''
def reverse_string(s):
    chars = list(s)
    i, j = 0, len(chars) - 1
    while i < j:
        chars[i], chars[j] = chars[j], chars[i]
        i += 1
        j -= 1
    return "".join(chars)
''', brute="def reverse_string(s):\n    return s[::-1]",
      hint="Swap characters from both ends moving inward.",
      approach="Convert to a list (strings are immutable), swap s[i] and s[j] while i < j, then join.", time="O(n)", space="O(n)",
      cases=[("hello",), ("",), ("a",), ("racecar",), ("ab cd!",)],
      gen=lambda r, big: (word(r, size(r, big), "abcxyz "),)),

    P(title="Count Vowels", topic="Strings", sub="Counting", diff="Basic", companies=SVC,
      fn="count_vowels", params=[("s", "str")], ret="int",
      statement="Return how many vowels (a, e, i, o, u — upper or lower case) appear in `s`.",
      constraints=["0 <= len(s) <= 10^5"],
      solution='''
def count_vowels(s):
    count = 0
    for ch in s:
        if ch.lower() in "aeiou":
            count += 1
    return count
''', brute="def count_vowels(s):\n    return sum(1 for c in s.lower() if c in 'aeiou')",
      hint="Check each character against the set of vowels, ignoring case.",
      approach="One pass; lower-case each character and test membership in 'aeiou'.", time="O(n)", space="O(1)",
      cases=[("Hello World",), ("",), ("rhythm",), ("AEIOUaeiou",), ("x",)],
      gen=lambda r, big: (word(r, size(r, big), "aAbEciOuzZ "),)),

    P(title="Valid Palindrome", topic="Strings", sub="Two pointers", diff="Easy", companies=SVC + ["Amazon", "Zoho"],
      fn="is_palindrome", params=[("s", "str")], ret="bool",
      statement="After converting to lower case and removing every non-alphanumeric character, does `s` read the same forwards and backwards?",
      constraints=["0 <= len(s) <= 2 * 10^5"],
      solution='''
def is_palindrome(s):
    i, j = 0, len(s) - 1
    while i < j:
        if not s[i].isalnum():
            i += 1
        elif not s[j].isalnum():
            j -= 1
        elif s[i].lower() != s[j].lower():
            return False
        else:
            i += 1
            j -= 1
    return True
''', brute="def is_palindrome(s):\n    t = [c.lower() for c in s if c.isalnum()]\n    return t == t[::-1]",
      hint="Skip non-alphanumeric characters from both ends instead of building a new string.",
      approach="Two pointers from both ends; skip characters that aren't letters/digits and compare the rest case-insensitively.", time="O(n)", space="O(1)",
      cases=[("A man, a plan, a canal: Panama",), ("race a car",), ("",), (" ",), ("0P",), ("ab_a",)],
      gen=lambda r, big: ((lambda w: w + w[::-1] if r.random() < 0.5 else w)(word(r, size(r, big, large=900), "abAB,. 1")),)),

    P(title="Longest Common Prefix", topic="Strings", sub="Vertical scan", diff="Easy", companies=SVC + ["Amazon"],
      fn="longest_common_prefix", params=[("words", "List[str]")], ret="str",
      statement="Return the longest prefix shared by every string in `words`. Return an empty string if there is none.",
      constraints=["1 <= len(words) <= 200", "0 <= len(words[i]) <= 200"],
      solution='''
def longest_common_prefix(words):
    prefix = words[0]
    for w in words[1:]:
        i = 0
        while i < len(prefix) and i < len(w) and prefix[i] == w[i]:
            i += 1
        prefix = prefix[:i]
        if not prefix:
            break
    return prefix
''', brute='''
def longest_common_prefix(words):
    out = ""
    for chars in zip(*words):
        if len(set(chars)) != 1:
            break
        out += chars[0]
    return out
''', hint="Shrink a candidate prefix as you compare it against each word.",
      approach="Start with the first word as the prefix and trim it to the matching length against every other word.", time="O(total characters)", space="O(1) extra",
      cases=[(["flower", "flow", "flight"],), (["dog", "racecar", "car"],), ([""],), (["single"],), (["ab", "ab", "ab"],), (["abc", "ab", "a"],)],
      gen=lambda r, big: ((lambda base: [base[: r.randint(0, len(base))] + word(r, r.randint(0, 3), "xy") for _ in range(r.randint(1, 6))])(word(r, 8, "ab")),)),

    P(title="Run-Length Compression", topic="Strings", sub="Run counting", diff="Easy", companies=SVC + ["Zoho"],
      fn="compress", params=[("s", "str")], ret="str",
      statement="Compress `s` by replacing each run of identical characters with the character followed by the run length, e.g. `aaabcc` → `a3b1c2`.",
      constraints=["0 <= len(s) <= 10^5", "s contains only letters"],
      solution='''
def compress(s):
    out = []
    i = 0
    while i < len(s):
        j = i
        while j < len(s) and s[j] == s[i]:
            j += 1
        out.append(s[i] + str(j - i))
        i = j
    return "".join(out)
''', brute="from itertools import groupby\ndef compress(s):\n    return ''.join(k + str(len(list(g))) for k, g in groupby(s))",
      hint="Find where each run of the same character ends.",
      approach="Two indices: i marks the start of a run, j advances while the character repeats; emit s[i] and j - i, then jump i to j.", time="O(n)", space="O(n)",
      cases=[("aaabcc",), ("",), ("a",), ("abc",), ("zzzzzzzzzzzz",)],
      gen=lambda r, big: ("".join(r.choice("abc") * r.randint(1, 4) for _ in range(size(r, big, large=500))),)),

    P(title="Longest Palindromic Substring", topic="Strings", sub="Expand around centre", diff="Medium", companies=["Amazon", "Microsoft", "Adobe"],
      fn="longest_palindrome", params=[("s", "str")], ret="int",
      statement="Return the **length** of the longest palindromic substring of `s`.",
      constraints=["0 <= len(s) <= 1000"],
      solution='''
def longest_palindrome(s):
    best = 0
    for centre in range(len(s)):
        for lo, hi in ((centre, centre), (centre, centre + 1)):
            while lo >= 0 and hi < len(s) and s[lo] == s[hi]:
                lo -= 1
                hi += 1
            best = max(best, hi - lo - 1)
    return best
''', brute='''
def longest_palindrome(s):
    best = 0
    for i in range(len(s)):
        for j in range(i, len(s)):
            t = s[i:j + 1]
            if t == t[::-1]:
                best = max(best, len(t))
    return best
''', hint="Every palindrome has a centre — one character or the gap between two.",
      approach="Try all 2n−1 centres and expand outwards while both ends match. The longest expansion wins.", time="O(n²)", space="O(1)",
      cases=[("babad",), ("cbbd",), ("",), ("a",), ("aaaa",), ("abcde",)],
      gen=lambda r, big: (word(r, 150 if big else r.randint(1, 14), "ab"),)),
]
