"""Bit manipulation: bit counting, masks, XOR tricks, subsets via bits and shifts — classic interview problems with brute-force oracles."""
from _fam import Fam

T = "Bit manipulation"
SVC = ["TCS", "Infosys", "Wipro", "Accenture", "Cognizant"]
PROD = ["Amazon", "Microsoft", "Google", "Flipkart", "Adobe"]
FIN = ["Goldman Sachs", "Morgan Stanley", "D. E. Shaw", "Qualcomm", "Nvidia"]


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


def u32(r):
    return r.choice([r.randint(0, 2**31 - 1), r.randint(0, 2**32 - 1), r.randint(0, 255), 2 ** r.randint(0, 31)])


ALL = []
A = ALL.append

# ====================================================================== Basic
A(X("Check Whether the i-th Bit Is Set", "Basic", "Masks", "is_bit_set", "n: int; i: int", "bool",
    "Return True if bit `i` of the non-negative integer `n` is 1 (bit 0 is the least significant bit).",
    '''
def is_bit_set(n, i):
    return (n >> i) & 1 == 1        # or: n & (1 << i) != 0
''', '''
def is_bit_set(n, i):
    b = bin(n)[2:][::-1]
    return i < len(b) and b[i] == '1'
''', "Shift the bit you care about down to position 0, or build a mask with a single 1 at position i.",
    "1) The mask 1 << i has a single 1 at position i. 2) n & mask keeps only that bit of n, so it is non-zero exactly when the bit is set. 3) Equivalently, n >> i moves bit i to position 0 and & 1 isolates it.",
    "O(1)", "O(1)",
    [(5, 0), (5, 1), (0, 3), (8, 3), (2**31 - 1, 30), (1, 31)],
    lambda r, big: (u32(r), r.randint(0, 31)),
    ["0 <= n < 2^32", "0 <= i <= 31"], SVC + ["Qualcomm"]))

A(X("Set, Clear or Toggle a Bit", "Basic", "Masks", "change_bit", "n: int; i: int; op: str", "int",
    "Apply `op` to bit `i` of the non-negative integer `n` and return the result: \"set\" makes the bit 1, \"clear\" makes it 0 and \"toggle\" flips it.",
    '''
def change_bit(n, i, op):
    mask = 1 << i
    if op == "set":
        return n | mask         # OR with 1 forces a 1
    if op == "clear":
        return n & ~mask        # AND with 0 forces a 0
    return n ^ mask             # XOR with 1 flips
''', '''
def change_bit(n, i, op):
    b = list(bin(n)[2:].zfill(i + 1)[::-1])
    if op == "set":
        b[i] = '1'
    elif op == "clear":
        b[i] = '0'
    else:
        b[i] = '1' if b[i] == '0' else '0'
    return int("".join(b[::-1]), 2)
''', "Build the mask 1 << i, then pick the operator: OR sets, AND with the inverted mask clears, XOR flips.",
    "1) Make a mask with a 1 only at position i: 1 << i. 2) Set: n | mask — OR with 1 gives 1, OR with 0 leaves bits unchanged. 3) Clear: n & ~mask — the inverted mask has a 0 only at position i. 4) Toggle: n ^ mask — XOR with 1 flips a bit, XOR with 0 leaves it.",
    "O(1)", "O(1)",
    [(10, 0, "set"), (10, 1, "clear"), (10, 3, "toggle"), (0, 5, "toggle"), (7, 2, "set"), (7, 6, "clear")],
    lambda r, big: (u32(r), r.randint(0, 31), r.choice(["set", "clear", "toggle"])),
    ["0 <= n < 2^32", "0 <= i <= 31", "op is set, clear or toggle"], SVC + ["Qualcomm", "Samsung"]))

A(X("Hamming Distance Between Two Integers", "Basic", "XOR tricks", "hamming_distance", "x: int; y: int", "int",
    "The Hamming distance of two non-negative integers is the number of bit positions where they differ. Return it.",
    '''
def hamming_distance(x, y):
    d = x ^ y                   # 1 exactly where the bits differ
    count = 0
    while d:
        d &= d - 1              # drop the lowest set bit
        count += 1
    return count
''', '''
def hamming_distance(x, y):
    a, b = bin(x)[2:].zfill(64), bin(y)[2:].zfill(64)
    return sum(p != q for p, q in zip(a, b))
''', "XOR marks every position where the two numbers differ.",
    "1) x ^ y has a 1 in every position where x and y have different bits, and 0 where they agree. 2) So the answer is the number of 1 bits of x ^ y. 3) Count them with Brian Kernighan's trick: d & (d − 1) removes the lowest set bit, so the loop runs once per set bit.",
    "O(number of differing bits)", "O(1)",
    [(1, 4), (3, 1), (0, 0), (2**31 - 1, 0), (255, 256)],
    lambda r, big: (u32(r), u32(r)),
    ["0 <= x, y < 2^32"], SVC + ["Meta"]))

A(X("Swap Two Numbers Without a Temporary Variable", "Basic", "XOR tricks", "xor_swap", "a: int; b: int", "List[int]",
    "Swap the values of `a` and `b` using only XOR operations (no third variable, no tuple swap) and return `[a, b]` after the swap.",
    '''
def xor_swap(a, b):
    a = a ^ b       # a holds a^b
    b = a ^ b       # (a^b)^b = a
    a = a ^ b       # (a^b)^a = b
    return [a, b]
''', '''
def xor_swap(a, b):
    return [b, a]
''', "x ^ x = 0 and x ^ 0 = x, so XOR-ing with the same value twice undoes it.",
    "1) After a = a ^ b, the variable a stores the combination of both values. 2) b = a ^ b = (a ^ b) ^ b = a, so b now holds the original a. 3) a = a ^ b = (a ^ b) ^ a = b, so a now holds the original b. 4) This works for any integers, including negatives and zero; it only fails if a and b are the same memory location, which can't happen with two variables.",
    "O(1)", "O(1)",
    [(3, 7), (0, 5), (-4, 9), (6, 6), (2**31 - 1, -2**31)],
    lambda r, big: (r.randint(-10**9, 10**9), r.randint(-10**9, 10**9)),
    ["-2^31 <= a, b < 2^31"], SVC))

A(X("Multiply and Divide by a Power of Two With Shifts", "Basic", "Shifts", "shift_mul_div", "n: int; k: int", "List[int]",
    "For a non-negative integer `n`, return `[n × 2^k, ⌊n / 2^k⌋]` using only shift operators.",
    '''
def shift_mul_div(n, k):
    return [n << k, n >> k]     # each left shift doubles, each right shift halves (rounding down)
''', '''
def shift_mul_div(n, k):
    return [n * 2 ** k, n // 2 ** k]
''', "A left shift by one doubles the number; a right shift by one halves it, dropping the remainder.",
    "1) In binary, shifting left by one appends a 0 at the end, which multiplies the value by 2. Shifting by k multiplies by 2^k. 2) Shifting right by one drops the last bit, which is integer division by 2. Shifting by k divides by 2^k and rounds down. 3) Shifts are among the cheapest CPU operations, which is why compilers use them for powers of two.",
    "O(1)", "O(1)",
    [(5, 1), (5, 3), (0, 10), (1000, 0), (12345, 7)],
    lambda r, big: (r.randint(0, 10**6), r.randint(0, 20)),
    ["0 <= n <= 10^6", "0 <= k <= 20"], SVC))

A(X("Power of Four", "Basic", "Masks", "is_power_of_four", "n: int", "bool",
    "Return True if `n` is a power of four (1, 4, 16, 64, …) without using loops or logarithms.",
    '''
def is_power_of_four(n):
    # exactly one set bit, and it sits at an even position (mask 0x55555555 has 1s at even positions)
    return n > 0 and n & (n - 1) == 0 and n & 0x55555555 != 0
''', '''
def is_power_of_four(n):
    p = 1
    while p < n:
        p *= 4
    return p == n
''', "A power of four is a power of two whose single 1 bit is at an even position.",
    "1) Powers of two have exactly one set bit, which n & (n − 1) == 0 checks (for n > 0). 2) 4^k = 2^(2k), so the set bit must be at an even position 0, 2, 4, …. 3) The mask 0x55555555 = 0101…0101 in binary has 1s exactly at the even positions, so n & 0x55555555 is non-zero iff the bit is at an even position.",
    "O(1)", "O(1)",
    [(16,), (5,), (1,), (0,), (8,), (-4,), (1073741824,)],
    lambda r, big: (r.choice([4 ** r.randint(0, 15), 2 ** r.randint(0, 30), r.randint(-20, 2**31 - 1)]),),
    ["-2^31 <= n < 2^31"], SVC + ["Two Sigma"]))

A(X("Value of the Lowest Set Bit", "Basic", "Masks", "lowest_set_bit", "n: int", "int",
    "Return the value of the lowest 1 bit of the positive integer `n` (for example 12 = 1100₂ gives 4).",
    '''
def lowest_set_bit(n):
    return n & -n               # two's complement: -n = ~n + 1 keeps only the lowest 1 in common
''', '''
def lowest_set_bit(n):
    p = 1
    while not n & p:
        p <<= 1
    return p
''', "In two's complement, −n flips every bit above the lowest 1 bit and keeps that bit.",
    "1) −n equals ~n + 1. Inverting n turns its trailing 0s into 1s and its lowest 1 into 0; adding 1 carries through those 1s and sets the lowest-1 position back to 1. 2) Above that position, −n has the inverted bits of n, so n & −n is 0 there. Below it, n has only 0s. 3) So n & −n keeps exactly the lowest set bit. This expression is the heart of the Fenwick tree.",
    "O(1)", "O(1)",
    [(12,), (1,), (7,), (40,), (2**30,)],
    lambda r, big: (r.randint(1, 2**31 - 1),),
    ["1 <= n < 2^31"], SVC + ["Microsoft"]))

A(X("Number of Bits Needed to Write n", "Basic", "Shifts", "bit_length", "n: int", "int",
    "Return how many binary digits the non-negative integer `n` has without using `bin`, `format` or `int.bit_length` (0 needs 0 bits).",
    '''
def bit_length(n):
    bits = 0
    while n:
        n >>= 1                 # drop one binary digit
        bits += 1
    return bits
''', '''
def bit_length(n):
    return len(bin(n)) - 2 if n else 0
''', "Count how many times you can shift right before the number becomes 0.",
    "1) Every right shift removes the last binary digit. 2) The number becomes 0 exactly when all its digits are gone. 3) So count the shifts until n is 0. For n > 0 the result is ⌊log₂ n⌋ + 1.",
    "O(log n)", "O(1)",
    [(0,), (1,), (5,), (8,), (2**31 - 1,)],
    lambda r, big: (u32(r),),
    ["0 <= n < 2^32"], SVC))

A(X("Steps to Reduce a Number to Zero", "Basic", "Shifts", "steps_to_zero", "n: int", "int",
    "Starting from the non-negative integer `n`, repeat: if it is even, halve it; if it is odd, subtract 1. Return the number of steps until it becomes 0. Solve it without simulating step by step.",
    '''
def steps_to_zero(n):
    if n == 0:
        return 0
    ones = bits = 0
    while n:
        ones += n & 1
        bits += 1
        n >>= 1
    # every bit costs one halving (except the last), every 1 costs one subtraction
    return bits - 1 + ones
''', '''
def steps_to_zero(n):
    steps = 0
    while n:
        n = n // 2 if n % 2 == 0 else n - 1
        steps += 1
    return steps
''', "Halving drops a 0 bit; subtracting 1 turns the last 1 into 0. Count the bits and the 1s.",
    "1) In binary, halving an even number removes its trailing 0; subtracting 1 from an odd number clears its trailing 1. 2) So every 1 bit costs one subtraction, and every bit position except the last costs one halving. 3) The answer is (number of bits − 1) + (number of 1 bits), and 0 for n = 0.",
    "O(log n)", "O(1)",
    [(14,), (8,), (123,), (0,), (1,)],
    lambda r, big: (r.randint(0, 10**9),),
    ["0 <= n <= 10^9"], SVC + ["Amazon"]))

A(X("Do Two Integers Have Opposite Signs", "Basic", "XOR tricks", "opposite_signs", "a: int; b: int", "bool",
    "Return True if exactly one of `a` and `b` is negative, using a single XOR and comparison (0 counts as non-negative).",
    '''
def opposite_signs(a, b):
    return (a ^ b) < 0          # the sign bit of a ^ b is 1 iff the sign bits differ
''', '''
def opposite_signs(a, b):
    return (a < 0) != (b < 0)
''', "The sign bit of a ^ b tells whether the sign bits of a and b differ.",
    "1) In two's complement, the highest bit is the sign bit: 1 for negative numbers. 2) XOR gives 1 in a position exactly when the bits differ. 3) So a ^ b is negative exactly when one number is negative and the other is not.",
    "O(1)", "O(1)",
    [(5, -3), (-2, -9), (0, -1), (0, 0), (7, 8)],
    lambda r, big: (r.randint(-10**9, 10**9), r.randint(-10**9, 10**9)),
    ["-2^31 <= a, b < 2^31"], SVC))

# ====================================================================== Easy
A(X("Counting Bits for Every Number up to n", "Easy", "Bit counting", "count_bits", "n: int", "List[int]",
    "Return a list `ans` of length n + 1 where ans[i] is the number of 1 bits of i, in O(n) total time.",
    '''
def count_bits(n):
    ans = [0] * (n + 1)
    for i in range(1, n + 1):
        ans[i] = ans[i >> 1] + (i & 1)   # i has the bits of i // 2 plus its last bit
    return ans
''', '''
def count_bits(n):
    return [bin(i).count('1') for i in range(n + 1)]
''', "i >> 1 is i without its last bit, and you already know its count.",
    "1) Shifting i right drops its last bit, so popcount(i) = popcount(i >> 1) + (i & 1). 2) i >> 1 < i, so its value is already computed when you reach i. 3) Fill the table from 1 to n in one pass. (Another valid recurrence: ans[i] = ans[i & (i − 1)] + 1.)",
    "O(n)", "O(n) for the output",
    [(2,), (5,), (0,), (16,), (1,)],
    lambda r, big: (10**4 if big else r.randint(0, 40),),
    ["0 <= n <= 10^5"], PROD + SVC[:2]))


def _missing(r, big):
    n = 500 if big else r.randint(0, 10)
    a = list(range(n + 1))
    a.remove(r.randint(0, n))
    r.shuffle(a)
    return (a,)


A(X("Missing Number Using XOR", "Easy", "XOR tricks", "missing_number", "nums: List[int]", "int",
    "`nums` contains n distinct numbers from the range 0..n, so exactly one number of the range is missing. Return it in O(n) time and O(1) extra space, without summing (which can overflow in fixed-width languages).",
    '''
def missing_number(nums):
    x = len(nums)                # start with n, the one index that has no slot
    for i, v in enumerate(nums):
        x ^= i ^ v               # every present value cancels with its index
    return x
''', '''
def missing_number(nums):
    s = set(nums)
    return next(v for v in range(len(nums) + 1) if v not in s)
''', "XOR all indices 0..n and all values; everything that appears twice cancels.",
    "1) XOR has x ^ x = 0 and x ^ 0 = x, and the order doesn't matter. 2) XOR together every number 0, 1, …, n and every element of nums. 3) Each present number appears twice (once as a range number, once in the array) and cancels; the missing number appears once and survives. 4) Using the indices 0..n−1 plus the initial n gives the whole range in one loop.",
    "O(n)", "O(1)",
    [([3, 0, 1],), ([0, 1],), ([9, 6, 4, 2, 3, 5, 7, 0, 1],), ([],), ([1],), ([0],)],
    _missing, ["0 <= n <= 10^4", "all numbers are distinct, in 0..n"], PROD + SVC[:2]))

A(X("Reverse the Bits of a 32-bit Number", "Easy", "Shifts", "reverse_bits", "n: int", "int",
    "Treat `n` as an unsigned 32-bit integer and return the integer whose 32-bit binary form is n's 32 bits in reverse order.",
    '''
def reverse_bits(n):
    out = 0
    for _ in range(32):
        out = (out << 1) | (n & 1)   # move the lowest bit of n to the next spot of out
        n >>= 1
    return out
''', '''
def reverse_bits(n):
    return int(bin(n)[2:].zfill(32)[::-1], 2)
''', "Pop bits off the right end of n and push them onto the right end of the result.",
    "1) Do exactly 32 steps — leading zeros matter, they become trailing zeros. 2) In each step shift the result left to make room, copy n's lowest bit into it with OR, and shift n right. 3) After 32 steps, bit i of n has become bit 31 − i of the result. (A faster version swaps halves, then quarters, … with masks in 5 steps.)",
    "O(32)", "O(1)",
    [(43261596,), (4294967293,), (0,), (1,), (2**31,)],
    lambda r, big: (u32(r),),
    ["0 <= n < 2^32"], ["Apple", "Amazon", "Qualcomm", "Nvidia"]))

A(X("Complement of a Number", "Easy", "Masks", "bitwise_complement", "n: int", "int",
    "Flip every bit in the binary representation of the non-negative integer `n` (only the significant bits, without leading zeros; the complement of 0 is 1) and return the result.",
    '''
def bitwise_complement(n):
    mask = 1
    while mask < n:            # smallest all-ones mask that covers every bit of n
        mask = (mask << 1) | 1
    return n ^ mask if n else 1
''', '''
def bitwise_complement(n):
    b = bin(n)[2:]
    return int("".join('1' if c == '0' else '0' for c in b), 2)
''', "XOR with an all-ones mask of the same length flips exactly the significant bits.",
    "1) Build a mask 11…1 with as many bits as n: start with 1 and keep appending 1s while the mask is ≤ n. 2) XOR with 1 flips a bit, so n ^ mask flips every significant bit and nothing beyond. 3) Handle n = 0 separately: its single bit 0 flips to 1.",
    "O(log n)", "O(1)",
    [(5,), (7,), (10,), (0,), (1,), (2**30,)],
    lambda r, big: (r.randint(0, 2**31 - 1),),
    ["0 <= n < 2^31"], SVC + ["Cloudera"]))

A(X("Longest Binary Gap", "Easy", "Shifts", "binary_gap", "n: int", "int",
    "Return the longest distance between two consecutive 1 bits of the positive integer `n` (the distance between bit positions i and j is |i − j|). Return 0 if n has fewer than two 1 bits.",
    '''
def binary_gap(n):
    last, best, pos = -1, 0, 0
    while n:
        if n & 1:
            if last >= 0:
                best = max(best, pos - last)
            last = pos
        n >>= 1
        pos += 1
    return best
''', '''
def binary_gap(n):
    b = bin(n)[2:]
    ones = [i for i, c in enumerate(b) if c == '1']
    return max([ones[i + 1] - ones[i] for i in range(len(ones) - 1)], default=0)
''', "Walk through the bits from the right, remembering the position of the previous 1.",
    "1) Examine the bits from least significant to most significant with n & 1 and n >>= 1, tracking the current position. 2) Whenever the bit is 1 and an earlier 1 exists, the distance is pos − last; keep the largest. 3) Update last to the current position. 4) With fewer than two 1s, best stays 0.",
    "O(log n)", "O(1)",
    [(22,), (8,), (5,), (1,), (2**30 + 1,)],
    lambda r, big: (r.randint(1, 2**31 - 1),),
    ["1 <= n < 2^31"], ["Twitter", "Amazon", "eBay"]))

A(X("Number Has Alternating Bits", "Easy", "XOR tricks", "has_alternating_bits", "n: int", "bool",
    "Return True if the binary representation of the positive integer `n` has alternating bits, i.e. no two adjacent bits are equal (like 101 or 1010).",
    '''
def has_alternating_bits(n):
    x = n ^ (n >> 1)            # all ones exactly when neighbours always differ
    return x & (x + 1) == 0     # x is of the form 0...0111...1
''', '''
def has_alternating_bits(n):
    b = bin(n)[2:]
    return all(b[i] != b[i + 1] for i in range(len(b) - 1))
''', "Compare n with itself shifted by one: alternating bits always differ from their neighbour.",
    "1) n >> 1 lines up every bit with its left neighbour. 2) XOR is 1 where they differ, so for alternating bits n ^ (n >> 1) is all ones (as long as n). 3) A number x is all ones (2^k − 1) exactly when x & (x + 1) == 0, because adding 1 turns 0111…1 into 1000…0.",
    "O(1)", "O(1)",
    [(5,), (7,), (11,), (10,), (1,), (2,)],
    lambda r, big: (r.choice([int("10" * r.randint(1, 15), 2), int("10" * r.randint(1, 15) + "1", 2), r.randint(1, 2**31 - 1)]),),
    ["1 <= n < 2^31"], ["Yahoo", "Amazon"]))


def _extra(r, big):
    s = "".join(r.choice("abcxyz") for _ in range(300 if big else r.randint(0, 8)))
    t = list(s + r.choice("abcxyz"))
    r.shuffle(t)
    return (s, "".join(t))


A(X("Find the Extra Letter", "Easy", "XOR tricks", "find_the_difference", "s: str; t: str", "str",
    "`t` was made by shuffling `s` and inserting one more letter at a random position. Return that extra letter using O(1) extra space.",
    '''
def find_the_difference(s, t):
    x = 0
    for c in s + t:
        x ^= ord(c)             # every letter of s appears once more in t and cancels
    return chr(x)
''', '''
def find_the_difference(s, t):
    from collections import Counter
    return next(iter((Counter(t) - Counter(s)).keys()))
''', "Treat the letters as numbers and XOR everything together.",
    "1) Convert every character to its code with ord. 2) XOR all codes of s and t. 3) Each letter of s also appears in t, so its two codes cancel (x ^ x = 0). The extra letter appears an odd number of times overall, so its code remains. 4) Convert it back with chr.",
    "O(n)", "O(1)",
    [("abcd", "abcde"), ("", "y"), ("aa", "aaa"), ("xyz", "zxay")],
    _extra, ["0 <= len(s) <= 1000", "len(t) == len(s) + 1"], ["Google", "Amazon"]))

A(X("Count Numbers With a Prime Number of Set Bits", "Easy", "Bit counting", "count_prime_set_bits", "left: int; right: int", "int",
    "Return how many integers in the inclusive range [`left`, `right`] have a prime number of 1 bits in their binary representation.",
    '''
def count_prime_set_bits(left, right):
    primes = {2, 3, 5, 7, 11, 13, 17, 19}   # popcounts possible below 2^20
    count = 0
    for x in range(left, right + 1):
        c = 0
        while x:
            x &= x - 1
            c += 1
        count += c in primes
    return count
''', '''
def count_prime_set_bits(left, right):
    def prime(k):
        return k >= 2 and all(k % d for d in range(2, k))
    return sum(1 for x in range(left, right + 1) if prime(bin(x).count('1')))
''', "Numbers below 2^20 have at most 20 set bits, so only a handful of primes can occur.",
    "1) For every x in the range, count its 1 bits with x &= x − 1. 2) Since right < 2^20, the count is at most 20, so the only possible primes are 2, 3, 5, 7, 11, 13, 17, 19 — keep them in a set. 3) Count the x whose popcount is in the set.",
    "O((right − left) · log right)", "O(1)",
    [(6, 10), (10, 15), (1, 1), (0, 0), (100, 200)],
    lambda r, big: (lambda a: (a, a + (10**4 if big else r.randint(0, 50))))(r.randint(0, 10**5)),
    ["0 <= left <= right <= 10^6", "right − left <= 10^4"], ["Amazon"]))

A(X("All Subsets Using a Bitmask", "Easy", "Subsets via bits", "subsets_by_mask", "nums: List[int]", "List[List[int]]",
    "Return all 2^n subsets of `nums` (distinct values). List them in the order of the bitmask 0, 1, …, 2^n − 1, where bit i of the mask means nums[i] is included; inside a subset keep the elements in index order.",
    '''
def subsets_by_mask(nums):
    n = len(nums)
    out = []
    for mask in range(1 << n):
        out.append([nums[i] for i in range(n) if mask >> i & 1])
    return out
''', '''
def subsets_by_mask(nums):
    def build(i):                          # subsets of nums[i:], as (mask, subset) pairs
        if i == len(nums):
            return [(0, [])]
        rest = build(i + 1)
        return [(m << 1, s) for m, s in rest] + [((m << 1) | 1, [nums[i]] + s) for m, s in rest]
    # nums[i] is added as the lowest bit when the recursion unwinds to level i, so bit i of m means nums[i] is in
    return [s for _, s in sorted(build(0), key=lambda p: p[0])]
''', "Each integer from 0 to 2^n − 1 is one subset: its 1 bits say which elements are in.",
    "1) A subset of n elements is a yes/no choice for each element — exactly the n bits of an integer. 2) Loop mask from 0 to 2^n − 1. 3) For each mask, include nums[i] whenever bit i is set (mask >> i & 1). 4) This lists every subset exactly once, 2^n in total.",
    "O(n · 2^n)", "O(n · 2^n) for the output",
    [([1, 2, 3],), ([0],), ([],), ([5, -1],)],
    lambda r, big: (r.sample(range(-20, 20), 10 if big else r.randint(0, 4)),),
    ["0 <= n <= 10", "values are distinct"], PROD + ["Meta"]))


def _xor_upto():
    return '''
def range_xor(left, right):
    def upto(n):                 # 0 ^ 1 ^ ... ^ n repeats with period 4
        return [n, 1, n + 1, 0][n % 4]
    return upto(right) ^ (upto(left - 1) if left > 0 else 0)
'''


A(X("XOR of All Integers in a Range", "Easy", "XOR tricks", "range_xor", "left: int; right: int", "int",
    "Return left ^ (left + 1) ^ … ^ right for 0 ≤ left ≤ right, in O(1) time.",
    _xor_upto(), '''
def range_xor(left, right):
    x = 0
    for v in range(left, right + 1):
        x ^= v
    return x
''', "XOR from 0 to n follows a pattern with period 4: n, 1, n + 1, 0.",
    "1) Let F(n) = 0 ^ 1 ^ … ^ n. Writing out the first values shows F(n) = n when n % 4 == 0, 1 when n % 4 == 1, n + 1 when n % 4 == 2 and 0 when n % 4 == 3 (each block 4k, 4k+1, 4k+2, 4k+3 XORs to 0). 2) XOR is its own inverse, so the XOR of left..right is F(right) ^ F(left − 1). 3) Take F(−1) = 0 for left = 0.",
    "O(1)", "O(1)",
    [(3, 9), (0, 0), (5, 5), (0, 7), (1, 4)],
    lambda r, big: (lambda a: (a, a + r.randint(0, 3000)))(r.randint(0, 10**6)),
    ["0 <= left <= right <= 10^9"], SVC + ["Amazon"]))


def _encoded(r, big):
    a = rl(r, 300 if big else r.randint(1, 8), 0, 1000)
    return ([a[i] ^ a[i + 1] for i in range(len(a) - 1)], a[0])


A(X("Decode an XOR-Encoded Array", "Easy", "XOR tricks", "decode_xor", "encoded: List[int]; first: int", "List[int]",
    "A hidden array `arr` was encoded as `encoded[i] = arr[i] ^ arr[i + 1]`. Given `encoded` and `first` = arr[0], return arr.",
    '''
def decode_xor(encoded, first):
    arr = [first]
    for e in encoded:
        arr.append(arr[-1] ^ e)     # arr[i+1] = arr[i] ^ (arr[i] ^ arr[i+1])
    return arr
''', '''
def decode_xor(encoded, first):
    out = [first]
    for i in range(len(encoded)):
        out.append(next(v for v in range(1 << 11) if out[-1] ^ v == encoded[i]))
    return out
''', "If e = a ^ b, then b = a ^ e.",
    "1) XOR is its own inverse: from e = a ^ b you get a ^ e = a ^ a ^ b = b. 2) Start with arr[0] = first. 3) Each next element is the previous element XOR the next encoded value. 4) One pass rebuilds the whole array.",
    "O(n)", "O(n) for the output",
    [([1, 2, 3], 1), ([6, 2, 7, 3], 4), ([], 9), ([0, 0], 5)],
    _encoded, ["0 <= len(encoded) <= 10^4", "0 <= values < 2^10"], ["Amazon", "Uber"]))

A(X("Smallest Power of Two Not Less Than n", "Easy", "Shifts", "next_power_of_two", "n: int", "int",
    "Return the smallest power of two that is ≥ `n` (n ≥ 1), using bit operations only.",
    '''
def next_power_of_two(n):
    x = n - 1
    for s in (1, 2, 4, 8, 16, 32):
        x |= x >> s              # smear the highest 1 bit into every lower position
    return x + 1
''', '''
def next_power_of_two(n):
    p = 1
    while p < n:
        p *= 2
    return p
''', "Turn n − 1 into all ones below its highest bit, then add 1.",
    "1) If n is already a power of two the answer is n, so work with n − 1. 2) OR-ing x with x >> 1, x >> 2, x >> 4, … copies the highest set bit into every position below it, giving 0…011…1. 3) Adding 1 turns that into the next power of two. 4) For n = 1, n − 1 = 0 stays 0 and the result is 1.",
    "O(log bits)", "O(1)",
    [(5,), (8,), (1,), (2,), (1000,), (2**40 + 1,)],
    lambda r, big: (r.choice([r.randint(1, 2**50), 2 ** r.randint(0, 50), r.randint(1, 100)]),),
    ["1 <= n <= 2^50"], ["Qualcomm", "Nvidia", "Microsoft"]))

A(X("Gray Code Sequence", "Easy", "Shifts", "gray_code", "n: int", "List[int]",
    "The reflected n-bit Gray code is built like this: for 0 bits it is [0]; to get n bits, take the (n − 1)-bit list followed by the same list in reverse order with bit n − 1 set in every number of the reversed half. Return the n-bit Gray code (consecutive numbers differ in exactly one bit).",
    '''
def gray_code(n):
    return [i ^ (i >> 1) for i in range(1 << n)]   # closed form of the reflected code
''', '''
def gray_code(n):
    code = [0]
    for b in range(n):
        code = code + [x | (1 << b) for x in reversed(code)]
    return code
''', "The i-th reflected Gray code is i XOR (i >> 1).",
    "1) The reflection construction produces a famous closed form: the i-th code word is i ^ (i >> 1). 2) Why: bit k of the code is 1 exactly when bits k and k + 1 of i differ — which is how the reflection flips the lower half when the top bit changes. 3) Consecutive i differ in a carry chain, and the XOR with the shifted copy cancels all but one changed bit. 4) Generate the list in one pass.",
    "O(2^n)", "O(2^n) for the output",
    [(2,), (1,), (0,), (3,)],
    lambda r, big: (12 if big else r.randint(0, 6),),
    ["0 <= n <= 16"], ["Amazon", "Google"]))

A(X("Binary String Without Using bin()", "Easy", "Shifts", "to_binary", "n: int", "str",
    "Return the binary representation of the non-negative integer `n` as a string (\"0\" for 0) without using `bin`, `format` or f-string conversions.",
    '''
def to_binary(n):
    if n == 0:
        return "0"
    digits = []
    while n:
        digits.append('1' if n & 1 else '0')   # lowest bit first
        n >>= 1
    return "".join(reversed(digits))
''', '''
def to_binary(n):
    return bin(n)[2:]
''', "Read the bits from the right with n & 1 and n >>= 1, then reverse.",
    "1) n & 1 is the last binary digit. 2) n >>= 1 removes it. 3) Collect digits until n becomes 0 — they come out from least to most significant, so reverse them at the end. 4) Special-case 0, which has no 1 bits but is written \"0\".",
    "O(log n)", "O(log n)",
    [(5,), (0,), (1,), (1024,), (2**31 - 1,)],
    lambda r, big: (u32(r),),
    ["0 <= n < 2^32"], SVC))

A(X("Sum of XOR Totals of All Subsets", "Easy", "Subsets via bits", "subset_xor_sum", "nums: List[int]", "int",
    "The XOR total of a subset is the XOR of its elements (0 for the empty subset). Return the sum of the XOR totals of all 2^n subsets of `nums`.",
    '''
def subset_xor_sum(nums):
    if not nums:
        return 0
    bits = 0
    for x in nums:
        bits |= x                   # a bit appears in some element <=> it is on in half of all subset XORs
    return bits << (len(nums) - 1)
''', '''
def subset_xor_sum(nums):
    n = len(nums)
    total = 0
    for m in range(1 << n):
        x = 0
        for i in range(n):
            if m >> i & 1:
                x ^= nums[i]
        total += x
    return total
''', "Look at one bit at a time: in how many subsets is it switched on in the XOR?",
    "1) Fix a bit b. If no element has bit b, it never appears. 2) If some element y has it, pair every subset S not containing y with S ∪ {y}: exactly one of the two has bit b set in its XOR. So bit b is on in exactly half of the 2^n subsets, i.e. 2^(n−1) of them. 3) Therefore the total is (OR of all elements) · 2^(n−1). 4) The brute force enumerates every mask and XORs its elements.",
    "O(n)", "O(1)",
    [([1, 3],), ([5, 1, 6],), ([3, 4, 5, 6, 7, 8],), ([],), ([0, 0],)],
    lambda r, big: (rl(r, 14 if big else r.randint(0, 6), 0, 20),),
    ["0 <= n <= 30", "0 <= nums[i] <= 20"], ["Amazon", "Google"]))

A(X("32-bit Hexadecimal Form of a Signed Integer", "Easy", "Masks", "to_hex", "num: int", "str",
    "Return the lowercase hexadecimal form of the 32-bit signed integer `num`; negative numbers use two's complement (so -1 is \"ffffffff\"). No leading zeros (0 is \"0\"), and don't use built-in conversions such as `hex` or `format`.",
    '''
def to_hex(num):
    if num == 0:
        return "0"
    num &= 0xFFFFFFFF               # reinterpret as unsigned 32-bit
    digits = "0123456789abcdef"
    out = []
    while num:
        out.append(digits[num & 15])   # lowest 4 bits = one hex digit
        num >>= 4
    return "".join(reversed(out))
''', '''
def to_hex(num):
    return format(num % (1 << 32), 'x')
''', "Mask the number to 32 bits, then peel off 4 bits at a time.",
    "1) num & 0xFFFFFFFF turns a negative number into its 32-bit two's-complement pattern as a non-negative integer (in Python integers have no fixed width, so this masking step is essential). 2) Each hex digit is 4 bits: num & 15 gives the lowest digit, num >>= 4 removes it. 3) Collect digits until num is 0 and reverse them.",
    "O(8)", "O(1)",
    [(26,), (-1,), (0,), (-2147483648,), (255,), (2147483647,)],
    lambda r, big: (r.randint(-2**31, 2**31 - 1),),
    ["-2^31 <= num < 2^31"], ["Amazon", "Microsoft"]))


# ====================================================================== families
FAMILIES = [Fam(f"bits-{d.lower()}", variants=[v for v in ALL if v["diff"] == d], topic=T) for d in ("Basic", "Easy", "Medium", "Hard", "Advanced")]
FAMILIES = [f for f in FAMILIES if f]
