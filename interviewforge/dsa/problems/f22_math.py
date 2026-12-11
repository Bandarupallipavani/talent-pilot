"""Math: number theory, primes, modular arithmetic, combinatorics, digits and series.

Oracles are deliberately naive (trial division, direct enumeration, Python's math.comb / pow) so they share no
code path with the efficient solutions (sieves, fast exponentiation, Fermat inverses, CRT, digit counting)."""
from _fam import Fam
from f17_graphs import X, PROD

T = "Math"
SVC = ["TCS", "Infosys", "Wipro", "Accenture", "Cognizant", "Capgemini"]
ALL = []
A = ALL.append

# ====================================================================== Basic
A(X("Least Common Multiple", "Basic", "Number theory", "lcm", "a: int; b: int", "int",
    "Return the least common multiple of two positive integers.",
    '''
def lcm(a, b):
    x, y = a, b
    while y:
        x, y = y, x % y              # Euclid: x ends as gcd(a, b)
    return a // x * b                # divide first to keep numbers small
''', '''
def lcm(a, b):
    m = max(a, b)
    while m % a or m % b:
        m += max(a, b)
    return m
''', "lcm(a, b) = a · b / gcd(a, b), and Euclid's algorithm finds the gcd fast.",
    "1) Compute g = gcd(a, b) with Euclid: replace (x, y) by (y, x mod y) until y = 0. 2) lcm = a / g · b (dividing first avoids overflow in fixed-width languages).",
    "O(log min(a, b))", "O(1)",
    [(4, 6), (7, 3), (12, 12), (1, 9)],
    lambda r, big: (r.randint(1, 3000 if big else 60), r.randint(1, 3000 if big else 60)), ["1 ≤ a, b ≤ 10^9"], SVC))

A(X("Sum of Digits", "Basic", "Digits", "digit_sum", "n: int", "int",
    "Return the sum of the decimal digits of the non-negative integer `n`.",
    '''
def digit_sum(n):
    total = 0
    while n:
        total += n % 10
        n //= 10
    return total
''', '''
def digit_sum(n):
    return sum(int(c) for c in str(n))
''', "n % 10 is the last digit; n // 10 drops it.",
    "1) Repeatedly add n % 10 and set n = n // 10. 2) Stop at 0. The number of steps is the number of digits.",
    "O(log n)", "O(1)",
    [(0,), (12345,), (9,), (1000000,)],
    lambda r, big: (r.randint(0, 10 ** (15 if big else 6)),), ["0 ≤ n ≤ 10^15"], SVC))

A(X("Count Digits", "Basic", "Digits", "count_digits", "n: int", "int",
    "Return the number of decimal digits of the non-negative integer `n` (0 has one digit).",
    '''
def count_digits(n):
    count = 1
    while n >= 10:
        n //= 10
        count += 1
    return count
''', '''
def count_digits(n):
    return len(str(n))
''', "Divide by 10 until a single digit remains.",
    "1) Every division by 10 removes one digit. 2) Count divisions until n < 10, plus one. 3) Using floor(log10(n)) + 1 also works but needs care at 0 and with floating point.",
    "O(log n)", "O(1)",
    [(0,), (7,), (10,), (999,), (123456789,)],
    lambda r, big: (r.randint(0, 10 ** r.randint(0, 15 if big else 9)),), ["0 ≤ n ≤ 10^15"], SVC))

A(X("Factorial", "Basic", "Combinatorics", "factorial", "n: int", "int",
    "Return n! = 1 · 2 · … · n (0! = 1).",
    '''
def factorial(n):
    out = 1
    for k in range(2, n + 1):
        out *= k
    return out
''', '''
import math

def factorial(n):
    return math.factorial(n)
''', "Multiply 1 · 2 · … · n; 0! is the empty product, 1.",
    "1) Start at 1. 2) Multiply by every integer from 2 to n. 3) n! grows very fast: 18! already needs a 64-bit integer.",
    "O(n)", "O(1)",
    [(0,), (1,), (5,), (10,)],
    lambda r, big: (18 if big else r.randint(0, 15),), ["0 ≤ n ≤ 18"], SVC))

A(X("Armstrong Number", "Basic", "Digits", "is_armstrong", "n: int", "bool",
    "An Armstrong number with k digits equals the sum of its digits each raised to the power k (e.g. 153 = 1³ + 5³ + 3³). Return True if the non-negative integer `n` is one.",
    '''
def is_armstrong(n):
    digits = []
    x = n
    while True:
        digits.append(x % 10)
        x //= 10
        if x == 0:
            break
    k = len(digits)
    return sum(d ** k for d in digits) == n
''', '''
def is_armstrong(n):
    s = str(n)
    return sum(int(c) ** len(s) for c in s) == n
''', "Extract the digits, count them (k), and compare the sum of d^k with n.",
    "1) Peel the digits off with % 10 and // 10. 2) k = how many digits. 3) Compare Σ d^k with n.",
    "O(log n)", "O(log n)",
    [(153,), (370,), (123,), (0,), (9474,)],
    lambda r, big: (r.choice([r.randint(0, 99999), r.choice([153, 370, 371, 407, 1634, 8208, 9474, 54748])]),), ["0 ≤ n ≤ 10^9"], SVC))

A(X("Perfect Number", "Basic", "Number theory", "is_perfect", "n: int", "bool",
    "A perfect number equals the sum of its positive divisors other than itself (e.g. 28 = 1 + 2 + 4 + 7 + 14). Return True if `n` is perfect.",
    '''
def is_perfect(n):
    if n < 2:
        return False
    total, d = 1, 2
    while d * d <= n:
        if n % d == 0:
            total += d
            if d != n // d:
                total += n // d          # divisors come in pairs (d, n / d)
        d += 1
    return total == n
''', '''
def is_perfect(n):
    return n > 1 and sum(d for d in range(1, n) if n % d == 0) == n
''', "Divisors come in pairs d and n / d, so you only need to test d up to √n.",
    "1) Start the sum at 1 (n > 1). 2) For d from 2 while d² ≤ n, add d and n / d when d divides n (once if they're equal). 3) Compare with n.",
    "O(√n)", "O(1)",
    [(28,), (6,), (12,), (1,), (496,)],
    lambda r, big: (r.choice([r.randint(1, 20000 if big else 600), 6, 28, 496, 8128]),), ["1 ≤ n ≤ 10^8"], SVC))

# ====================================================================== Easy
A(X("Count Primes Below n", "Easy", "Primes", "count_primes", "n: int", "int",
    "Return the number of prime numbers strictly less than `n`.",
    '''
def count_primes(n):
    if n < 3:
        return 0
    is_p = bytearray([1]) * n
    is_p[0] = is_p[1] = 0
    p = 2
    while p * p < n:
        if is_p[p]:
            is_p[p * p::p] = bytearray(len(range(p * p, n, p)))   # cross out multiples from p²
        p += 1
    return sum(is_p)
''', '''
def count_primes(n):
    def prime(k):
        return k > 1 and all(k % d for d in range(2, int(k ** 0.5) + 1))
    return sum(1 for k in range(n) if prime(k))
''', "Sieve of Eratosthenes: cross out multiples of each prime, starting from its square.",
    "1) Mark every number as prime, then 0 and 1 as not. 2) For each p with p² < n that is still marked, cross out p², p² + p, … (smaller multiples were crossed out by smaller primes). 3) Count what's left. O(n log log n).",
    "O(n log log n)", "O(n)",
    [(10,), (0,), (2,), (100,)],
    lambda r, big: (20000 if big else r.randint(0, 500),), ["0 ≤ n ≤ 5·10^6"], PROD + SVC[:2]))

A(X("Prime Factorisation", "Easy", "Primes", "prime_factors", "n: int", "List[int]",
    "Return the prime factors of `n` ≥ 2 in non-decreasing order, with multiplicity (e.g. 12 → [2, 2, 3]).",
    '''
def prime_factors(n):
    out, d = [], 2
    while d * d <= n:
        while n % d == 0:
            out.append(d)
            n //= d
        d += 1
    if n > 1:
        out.append(n)                # what remains is a prime larger than √(original n)
    return out
''', '''
def prime_factors(n):
    out = []
    while n > 1:
        d = next(k for k in range(2, n + 1) if n % k == 0)   # smallest divisor is prime
        out.append(d)
        n //= d
    return out
''', "Divide out each candidate as long as it divides; stop at √n — anything left over is prime.",
    "1) For d = 2, 3, … while d² ≤ n: while d divides n, record d and divide. 2) Because smaller factors are already removed, every recorded d is prime. 3) If n > 1 at the end, it's a prime factor larger than the square root.",
    "O(√n)", "O(log n)",
    [(12,), (2,), (97,), (360,), (1024,)],
    lambda r, big: (r.randint(2, 10 ** 6 if big else 5000),), ["2 ≤ n ≤ 10^12"], SVC + ["Amazon"]))

A(X("Number of Divisors", "Easy", "Number theory", "count_divisors", "n: int", "int",
    "Return how many positive integers divide `n`.",
    '''
def count_divisors(n):
    count, d = 0, 1
    while d * d <= n:
        if n % d == 0:
            count += 1 if d * d == n else 2
        d += 1
    return count
''', '''
def count_divisors(n):
    return sum(1 for d in range(1, n + 1) if n % d == 0)
''', "Divisors pair up as d and n / d; only a perfect square has an unpaired one.",
    "1) Test d from 1 while d² ≤ n. 2) Each divisor d < √n pairs with n / d, so count 2; d = √n counts once. 3) Alternatively, from n = Π p^a, the count is Π (a + 1).",
    "O(√n)", "O(1)",
    [(1,), (12,), (16,), (97,)],
    lambda r, big: (r.randint(1, 10 ** 5 if big else 3000),), ["1 ≤ n ≤ 10^12"], SVC))

A(X("Fast Modular Exponentiation", "Easy", "Modular arithmetic", "mod_pow", "base: int; exp: int; mod: int", "int",
    "Return base^exp mod `mod` without computing the huge power directly.",
    '''
def mod_pow(base, exp, mod):
    result = 1 % mod
    base %= mod
    while exp:
        if exp & 1:
            result = result * base % mod
        base = base * base % mod        # square for the next bit
        exp >>= 1
    return result
''', '''
def mod_pow(base, exp, mod):
    return pow(base, exp, mod)
''', "Use the binary digits of the exponent: square the base each step, multiply it in when the bit is 1.",
    "1) Write exp in binary. 2) base^(2^i) is obtained by repeated squaring. 3) Multiply together the powers whose bit is set, reducing mod at every step. O(log exp) multiplications instead of exp.",
    "O(log exp)", "O(1)",
    [(2, 10, 1000), (3, 0, 7), (5, 3, 1), (7, 222, 13)],
    lambda r, big: (r.randint(0, 10 ** 6), r.randint(0, 10 ** (12 if big else 4)), r.randint(1, 10 ** 6)), ["0 ≤ base ≤ 10^9", "0 ≤ exp ≤ 10^18", "1 ≤ mod ≤ 10^9"], PROD + SVC[:2]))

A(X("Add Digits Until One Remains", "Easy", "Digits", "add_digits", "num: int", "int",
    "Repeatedly replace `num` by the sum of its digits until it has a single digit; return that digit (the digital root).",
    '''
def add_digits(num):
    return 0 if num == 0 else 1 + (num - 1) % 9     # digit sums keep the value mod 9
''', '''
def add_digits(num):
    while num >= 10:
        num = sum(int(c) for c in str(num))
    return num
''', "A number and its digit sum leave the same remainder mod 9.",
    "1) 10 ≡ 1 (mod 9), so a number is congruent to its digit sum mod 9. 2) Repeating keeps the residue, ending at a single digit 1–9 (or 0 for 0). 3) Therefore the answer is 1 + (num − 1) mod 9 for num > 0.",
    "O(1)", "O(1)",
    [(38,), (0,), (9,), (10,), (999999999,)],
    lambda r, big: (r.randint(0, 10 ** (15 if big else 6)),), ["0 ≤ num ≤ 2^31 − 1"], SVC + ["Adobe"]))

A(X("Trailing Zeros of n!", "Easy", "Number theory", "trailing_zeroes", "n: int", "int",
    "Return the number of trailing zeros in the decimal representation of n!.",
    '''
def trailing_zeroes(n):
    count = 0
    while n:
        n //= 5
        count += n                       # multiples of 5, 25, 125, ...
    return count
''', '''
import math

def trailing_zeroes(n):
    s = str(math.factorial(n))
    return len(s) - len(s.rstrip('0'))
''', "Each trailing zero needs a factor 10 = 2 · 5; fives are the scarce factor.",
    "1) Count factors of 5 in n!: ⌊n/5⌋ numbers contribute one, ⌊n/25⌋ contribute another, and so on. 2) Sum them by repeatedly dividing n by 5. 3) Twos are always more plentiful.",
    "O(log n)", "O(1)",
    [(3,), (5,), (25,), (0,), (100,)],
    lambda r, big: (r.randint(0, 3000 if big else 300),), ["0 ≤ n ≤ 10^9"], PROD + ["Microsoft"]))

A(X("Happy Number", "Easy", "Digits", "is_happy", "n: int", "bool",
    "Replace `n` by the sum of the squares of its digits, repeatedly. n is happy if this process reaches 1; otherwise it loops forever. Return True if n is happy.",
    '''
def is_happy(n):
    def step(x):
        s = 0
        while x:
            x, d = divmod(x, 10)
            s += d * d
        return s
    slow, fast = n, step(n)
    while fast != 1 and slow != fast:     # Floyd's cycle detection
        slow, fast = step(slow), step(step(fast))
    return fast == 1
''', '''
def is_happy(n):
    seen = set()
    while n != 1 and n not in seen:
        seen.add(n)
        n = sum(int(c) ** 2 for c in str(n))
    return n == 1
''', "The sequence either reaches 1 or enters a cycle; detect the cycle with a set or two pointers.",
    "1) Define step(x) = sum of squared digits. 2) Run a slow and a fast pointer (Floyd). 3) If fast reaches 1, n is happy; if they meet elsewhere, it's in a cycle. The values quickly drop below a few hundred, so a seen-set also works.",
    "O(log n)", "O(1)",
    [(19,), (2,), (1,), (7,)],
    lambda r, big: (r.randint(1, 10 ** (9 if big else 4)),), ["1 ≤ n ≤ 2^31 − 1"], PROD + SVC[:2]))

A(X("Ugly Number Check", "Easy", "Primes", "is_ugly", "n: int", "bool",
    "An ugly number is a positive integer whose prime factors are only 2, 3 and 5. Return True if `n` is ugly (1 counts as ugly).",
    '''
def is_ugly(n):
    if n <= 0:
        return False
    for p in (2, 3, 5):
        while n % p == 0:
            n //= p
    return n == 1
''', '''
def is_ugly(n):
    if n <= 0:
        return False
    d, x = 2, n
    while x > 1:
        if x % d == 0:
            if d not in (2, 3, 5):
                return False
            x //= d
        else:
            d += 1
    return True
''', "Divide out every 2, 3 and 5; an ugly number ends at 1.",
    "1) Non-positive numbers aren't ugly. 2) Divide by 2 while possible, then 3, then 5. 3) If 1 remains, there were no other prime factors.",
    "O(log n)", "O(1)",
    [(6,), (1,), (14,), (0,), (-6,)],
    lambda r, big: (r.choice([r.randint(-5, 5000), 2 ** r.randint(0, 9) * 3 ** r.randint(0, 5) * 5 ** r.randint(0, 3)]),), ["−2^31 ≤ n ≤ 2^31 − 1"], SVC))

A(X("GCD of an Array", "Easy", "Number theory", "gcd_array", "nums: List[int]", "int",
    "Return the greatest common divisor of all numbers in `nums` (positive integers).",
    '''
def gcd_array(nums):
    def gcd(a, b):
        while b:
            a, b = b, a % b
        return a
    g = 0
    for x in nums:
        g = gcd(g, x)                    # gcd(0, x) = x
        if g == 1:
            break
    return g
''', '''
def gcd_array(nums):
    return max(d for d in range(1, min(nums) + 1) if all(x % d == 0 for x in nums))
''', "gcd is associative: fold it over the array.",
    "1) Start from 0 (gcd(0, x) = x). 2) Fold g = gcd(g, x) across the numbers. 3) Stop early if g becomes 1.",
    "O(n log max)", "O(1)",
    [([12, 18, 24],), ([7],), ([5, 9],), ([100, 1000, 50],)],
    lambda r, big: (lambda g: ([g * r.randint(1, 40) for _ in range(30 if big else r.randint(1, 6))],))(r.randint(1, 30)), ["1 ≤ nums[i] ≤ 10^9"], SVC))

A(X("Reverse an Integer", "Easy", "Digits", "reverse_integer", "x: int", "int",
    "Reverse the decimal digits of the signed 32-bit integer `x` (e.g. −123 → −321, 120 → 21). If the result is outside the signed 32-bit range [−2^31, 2^31 − 1], return 0.",
    '''
def reverse_integer(x):
    sign = -1 if x < 0 else 1
    x = abs(x)
    out = 0
    while x:
        out = out * 10 + x % 10
        x //= 10
    out *= sign
    return out if -2 ** 31 <= out <= 2 ** 31 - 1 else 0
''', '''
def reverse_integer(x):
    s = str(abs(x))[::-1]
    v = int(s) * (-1 if x < 0 else 1)
    return v if -2 ** 31 <= v < 2 ** 31 else 0
''', "Build the reversed number digit by digit, then check the 32-bit range.",
    "1) Remember the sign and work with |x|. 2) out = out · 10 + last digit, then drop the digit. 3) Reapply the sign and return 0 if outside the 32-bit range. In languages with fixed-width ints, check before multiplying to avoid overflow.",
    "O(log x)", "O(1)",
    [(123,), (-123,), (120,), (0,), (1534236469,)],
    lambda r, big: (r.choice([r.randint(-2 ** 31, 2 ** 31 - 1), r.randint(-99999, 99999)]),), ["−2^31 ≤ x ≤ 2^31 − 1"], PROD + SVC[:2]))

# ====================================================================== Medium
A(X("nCr Modulo a Prime", "Medium", "Modular arithmetic", "ncr_mod", "n: int; r: int", "int",
    "Return C(n, r) modulo 10^9 + 7 (a prime). Return 0 if r > n.",
    '''
def ncr_mod(n, r):
    MOD = 10 ** 9 + 7
    if r < 0 or r > n:
        return 0
    num = den = 1
    for i in range(r):
        num = num * (n - i) % MOD
        den = den * (i + 1) % MOD
    return num * pow(den, MOD - 2, MOD) % MOD      # Fermat: den^(p-2) is den's inverse mod p
''', '''
from math import comb

def ncr_mod(n, r):
    return comb(n, r) % (10 ** 9 + 7) if 0 <= r <= n else 0
''', "Division isn't allowed mod p directly — multiply by the modular inverse, which Fermat's little theorem gives as x^(p−2).",
    "1) C(n, r) = n(n−1)…(n−r+1) / r!. 2) Compute numerator and denominator mod p. 3) Since p is prime, den^(p−2) mod p is the inverse of den. 4) For many queries, precompute factorials and inverse factorials up to n.",
    "O(r + log p)", "O(1)",
    [(5, 2), (10, 0), (3, 4), (1000, 500)],
    lambda r, big: (lambda n: (n, r.randint(0, n + 1)))(r.randint(0, 3000 if big else 60)), ["0 ≤ r, n ≤ 10^6"], PROD + ["Codenation"]))

A(X("Euler's Totient Function", "Medium", "Number theory", "phi", "n: int", "int",
    "Return φ(n): how many integers in 1 … n are coprime to n.",
    '''
def phi(n):
    result, p = n, 2
    while p * p <= n:
        if n % p == 0:
            while n % p == 0:
                n //= p
            result -= result // p        # multiply by (1 - 1/p)
        p += 1
    if n > 1:
        result -= result // n
    return result
''', '''
from math import gcd

def phi(n):
    return sum(1 for k in range(1, n + 1) if gcd(k, n) == 1)
''', "φ(n) = n · Π (1 − 1/p) over the distinct primes p dividing n.",
    "1) Factorise n by trial division. 2) For each distinct prime p, multiply the running result by (1 − 1/p), done exactly as result −= result // p. 3) A leftover n > 1 is one more prime.",
    "O(√n)", "O(1)",
    [(1,), (9,), (10,), (13,), (36,)],
    lambda r, big: (r.randint(1, 50000 if big else 2000),), ["1 ≤ n ≤ 10^12"], PROD))

A(X("Modular Multiplicative Inverse", "Medium", "Modular arithmetic", "mod_inverse", "a: int; m: int", "int",
    "Return the smallest positive x with a·x ≡ 1 (mod m), or −1 if no inverse exists (when gcd(a, m) ≠ 1). m ≥ 2.",
    '''
def mod_inverse(a, m):
    # extended Euclid keeps old_s with old_r = a*old_s (mod m)
    old_r, r = a % m, m
    old_s, s = 1, 0
    while r:
        q = old_r // r
        old_r, r = r, old_r - q * r
        old_s, s = s, old_s - q * s
    return old_s % m if old_r == 1 else -1
''', '''
def mod_inverse(a, m):
    for x in range(1, m):
        if a * x % m == 1:
            return x
    return -1
''', "The extended Euclidean algorithm finds x, y with a·x + m·y = gcd(a, m).",
    "1) Run Euclid on (a, m), tracking coefficients so each remainder is written as a·s + m·t. 2) If the gcd is 1, its coefficient s is an inverse; normalise it into 1 … m − 1. 3) If the gcd isn't 1, no inverse exists. For prime m, a^(m−2) mod m also works.",
    "O(log m)", "O(1)",
    [(3, 11), (10, 17), (6, 9), (1, 2)],
    lambda r, big: (r.randint(0, 10 ** 4), r.randint(2, 5000 if big else 200)), ["0 ≤ a ≤ 10^9", "2 ≤ m ≤ 10^9"], PROD + ["Goldman Sachs"]))

A(X("Count Coprime Pairs", "Medium", "Number theory", "count_coprime_pairs", "nums: List[int]", "int",
    "Return the number of index pairs i < j with gcd(nums[i], nums[j]) = 1.",
    '''
from math import gcd

def count_coprime_pairs(nums):
    counts = {}
    for x in nums:
        counts[x] = counts.get(x, 0) + 1
    vals = sorted(counts)
    total = 0
    for i, a in enumerate(vals):                 # compare distinct values, multiply by their counts
        if a == 1:
            total += counts[a] * (counts[a] - 1) // 2
        for b in vals[i + 1:]:
            if gcd(a, b) == 1:
                total += counts[a] * counts[b]
    return total
''', '''
from math import gcd

def count_coprime_pairs(nums):
    n = len(nums)
    return sum(1 for i in range(n) for j in range(i + 1, n) if gcd(nums[i], nums[j]) == 1)
''', "Group equal values; a value pairs with itself only if it is 1.",
    "1) Count occurrences of each value. 2) For distinct values a < b that are coprime, add count[a]·count[b]. 3) A value is coprime with itself only when it's 1: add C(count[1], 2). 4) With many small values, Möbius inversion over divisors scales better.",
    "O(d² log V) for d distinct values", "O(d)",
    [([2, 3, 4],), ([1, 1, 2],), ([6, 10, 15],), ([7],)],
    lambda r, big: ([r.randint(1, 30) for _ in range(60 if big else r.randint(1, 10))],), ["1 ≤ n ≤ 10^5"], PROD))

A(X("Largest Prime Factor", "Medium", "Primes", "largest_prime_factor", "n: int", "int",
    "Return the largest prime factor of `n` ≥ 2.",
    '''
def largest_prime_factor(n):
    last, d = 1, 2
    while d * d <= n:
        while n % d == 0:
            last = d
            n //= d
        d += 1 if d == 2 else 2          # after 2, only odd candidates
    return n if n > 1 else last
''', '''
def largest_prime_factor(n):
    def prime(k):
        return all(k % d for d in range(2, int(k ** 0.5) + 1))
    return max(d for d in range(2, n + 1) if n % d == 0 and prime(d))
''', "Strip factors from smallest up; whatever remains above 1 at the end is the largest prime factor.",
    "1) Divide out each d while it divides n (2, then odd numbers). 2) Once d² > n, any remaining n > 1 is prime and larger than every factor removed. 3) Otherwise the last factor removed is the answer.",
    "O(√n)", "O(1)",
    [(13195,), (2,), (17,), (10403,)],
    lambda r, big: (r.randint(2, 20000 if big else 3000),), ["2 ≤ n ≤ 10^12"], PROD))

A(X("Count Numbers With Unique Digits", "Medium", "Combinatorics", "count_numbers_with_unique_digits", "n: int", "int",
    "Return how many integers x with 0 ≤ x < 10^n have no repeated decimal digit.",
    '''
def count_numbers_with_unique_digits(n):
    total, choices = 1, 9                         # 0 itself, then lengths 1..n
    for length in range(1, min(n, 10) + 1):
        total += choices
        choices *= 10 - length                     # next digit avoids the ones used
    return total
''', '''
def count_numbers_with_unique_digits(n):
    return sum(1 for x in range(10 ** n) if len(set(str(x))) == len(str(x)))
''', "Count by length: the first digit has 9 choices, then 9, 8, 7, … for the following ones.",
    "1) Length 1: 10 numbers (including 0). 2) Length k ≥ 2: 9 · 9 · 8 · … (k factors): no leading zero, then each next digit avoids the used ones. 3) Sum over lengths up to n; beyond 10 digits nothing new is possible.",
    "O(n)", "O(1)",
    [(0,), (1,), (2,), (3,)],
    lambda r, big: (r.randint(0, 6 if big else 4),), ["0 ≤ n ≤ 8"], PROD + ["Google"]))

A(X("N-th Digit of the Integer Sequence", "Medium", "Series", "find_nth_digit", "n: int", "int",
    "Write the positive integers one after another: 123456789101112… Return the n-th digit (1-indexed).",
    '''
def find_nth_digit(n):
    length, count, start = 1, 9, 1          # 9 one-digit numbers, 90 two-digit, ...
    while n > length * count:
        n -= length * count
        length += 1
        count *= 10
        start *= 10
    num = start + (n - 1) // length
    return int(str(num)[(n - 1) % length])
''', '''
def find_nth_digit(n):
    s, k = [], 1
    total = 0
    while total < n:
        t = str(k)
        s.append(t)
        total += len(t)
        k += 1
    return int("".join(s)[n - 1])
''', "Skip whole blocks of 1-digit, 2-digit, 3-digit numbers until n falls inside one.",
    "1) There are 9 numbers with 1 digit, 90 with 2, 900 with 3, … 2) Subtract block sizes (length × count) until n fits. 3) The number is start + (n − 1) / length, and the digit is at position (n − 1) mod length.",
    "O(log n)", "O(1)",
    [(3,), (11,), (10,), (1000,)],
    lambda r, big: (r.randint(1, 50000 if big else 2000),), ["1 ≤ n ≤ 2^31 − 1"], PROD + ["Google"]))

A(X("K-th Permutation Sequence", "Medium", "Combinatorics", "get_permutation", "n: int; k: int", "str",
    "The permutations of the digits 1 … n, listed in lexicographic order, are numbered 1 … n!. Return the k-th one as a string.",
    '''
def get_permutation(n, k):
    fact = [1] * (n + 1)
    for i in range(1, n + 1):
        fact[i] = fact[i - 1] * i
    digits = [str(d) for d in range(1, n + 1)]
    k -= 1
    out = []
    for pos in range(n, 0, -1):
        idx, k = divmod(k, fact[pos - 1])         # each leading digit owns a block of (pos-1)! permutations
        out.append(digits.pop(idx))
    return "".join(out)
''', '''
from itertools import islice, permutations

def get_permutation(n, k):
    return "".join(map(str, next(islice(permutations(range(1, n + 1)), k - 1, None))))
''', "Each choice of first digit covers (n − 1)! permutations, so divide to pick digits one at a time.",
    "1) Use zero-based k. 2) The first digit is the (k / (n−1)!)-th remaining digit; keep k mod (n−1)!. 3) Repeat with (n−2)!, … 4) O(n²) with a list (O(n log n) with a Fenwick tree), versus O(n!) to enumerate.",
    "O(n²)", "O(n)",
    [(3, 3), (4, 9), (3, 1), (1, 1)],
    lambda r, big: (lambda n: (n, r.randint(1, __import__('math').factorial(n))))(r.randint(1, 8 if big else 6)), ["1 ≤ n ≤ 9", "1 ≤ k ≤ n!"], PROD + ["Microsoft"]))

A(X("Fraction to Recurring Decimal", "Medium", "Number theory", "fraction_to_decimal", "numerator: int; denominator: int", "str",
    "Return the fraction numerator / denominator as a decimal string, putting a repeating part in parentheses (e.g. 1/3 → \"0.(3)\", 1/6 → \"0.1(6)\", 2/1 → \"2\").",
    '''
def fraction_to_decimal(numerator, denominator):
    if numerator == 0:
        return "0"
    sign = "-" if (numerator < 0) != (denominator < 0) else ""
    n, d = abs(numerator), abs(denominator)
    whole, rem = divmod(n, d)
    if rem == 0:
        return sign + str(whole)
    digits, seen = [], {}
    while rem and rem not in seen:
        seen[rem] = len(digits)                  # a repeated remainder means the digits repeat from here
        rem *= 10
        digits.append(str(rem // d))
        rem %= d
    if rem:
        i = seen[rem]
        return sign + str(whole) + "." + "".join(digits[:i]) + "(" + "".join(digits[i:]) + ")"
    return sign + str(whole) + "." + "".join(digits)
''', '''
from fractions import Fraction

def fraction_to_decimal(numerator, denominator):
    f = Fraction(numerator, denominator)
    sign = "-" if f < 0 else ""
    f = abs(f)
    whole = f.numerator // f.denominator
    rest = f - whole
    if rest == 0:
        return sign + str(whole)
    d = f.denominator
    k2 = k5 = 0
    while d % 2 == 0:
        d //= 2; k2 += 1
    while d % 5 == 0:
        d //= 5; k5 += 1
    pre = max(k2, k5)                          # length of the non-repeating part
    period = 0
    if d > 1:
        period, x = 1, 10 % d
        while x != 1:
            x = x * 10 % d
            period += 1
    digits = []
    r = rest
    for _ in range(pre + period):
        r *= 10
        digits.append(str(r.numerator // r.denominator))
        r -= r.numerator // r.denominator
    s = "".join(digits)
    return sign + str(whole) + "." + (s[:pre] + "(" + s[pre:] + ")" if period else s)
''', "Do long division; when a remainder repeats, the digits since its first appearance repeat forever.",
    "1) Handle the sign and the integer part. 2) Long division: remainder × 10, next digit = quotient, keep the remainder. 3) Record where each remainder first appeared; seeing it again marks the start of the repeating block. 4) Remainder 0 means the decimal terminates.",
    "O(denominator)", "O(denominator)",
    [(1, 2), (2, 1), (4, 333), (1, 6), (-50, 8), (0, 3)],
    lambda r, big: (r.randint(-200, 200), r.choice([1, -1]) * r.randint(1, 400 if big else 60)), ["−2^31 ≤ numerator, denominator ≤ 2^31 − 1", "denominator ≠ 0"], PROD + ["Google"]))

A(X("Sum of Two Squares", "Medium", "Number theory", "judge_square_sum", "c: int", "bool",
    "Return True if there are non-negative integers a and b with a² + b² = c.",
    '''
from math import isqrt

def judge_square_sum(c):
    lo, hi = 0, isqrt(c)
    while lo <= hi:                          # two pointers over the possible square roots
        s = lo * lo + hi * hi
        if s == c:
            return True
        if s < c:
            lo += 1
        else:
            hi -= 1
    return False
''', '''
def judge_square_sum(c):
    squares = {k * k for k in range(int(c ** 0.5) + 2)}
    return any(c - s in squares for s in squares if s <= c)
''', "Two pointers from 0 and √c, or use the theorem about primes ≡ 3 (mod 4).",
    "1) a starts at 0, b at ⌊√c⌋. 2) If a² + b² is too small, increase a; too big, decrease b. 3) Stop when they cross. (Fermat: c is a sum of two squares iff every prime ≡ 3 mod 4 divides it an even number of times.)",
    "O(√c)", "O(1)",
    [(5,), (3,), (0,), (2,), (1000000,)],
    lambda r, big: (r.randint(0, 10 ** (8 if big else 4)),), ["0 ≤ c ≤ 2^31 − 1"], PROD))

A(X("Next Palindromic Number", "Medium", "Digits", "next_palindrome", "n: int", "int",
    "Return the smallest palindromic integer strictly greater than the non-negative integer `n`.",
    '''
def next_palindrome(n):
    s = str(n)
    L = len(s)
    half = s[:(L + 1) // 2]
    def build(h):
        return int(h + h[:L // 2][::-1])
    cand = build(half)
    if cand > n:
        return cand                               # mirroring the left half already beats n
    h = str(int(half) + 1)
    if len(h) > len(half):                        # 999... rolls over: next is 100...001
        return 10 ** L + 1
    return build(h)
''', '''
def next_palindrome(n):
    x = n + 1
    while str(x) != str(x)[::-1]:
        x += 1
    return x
''', "Mirror the left half; if that isn't larger, increment the left half (including the middle digit) and mirror again.",
    "1) Take the left half (with the middle digit for odd lengths) and mirror it. 2) If the result exceeds n, it's the answer. 3) Otherwise add 1 to the left half and mirror. 4) If that overflows (all 9s), the answer is 10^L + 1.",
    "O(log n)", "O(log n)",
    [(123,), (99,), (0,), (808,), (1991,)],
    lambda r, big: (r.randint(0, 10 ** (7 if big else 4)),), ["0 ≤ n ≤ 10^15"], PROD + ["Amazon"]))

A(X("Count Primes in a Range", "Medium", "Primes", "count_primes_range", "lo: int; hi: int", "int",
    "Return the number of primes p with lo ≤ p ≤ hi.",
    '''
from math import isqrt

def count_primes_range(lo, hi):
    lo = max(lo, 2)
    if lo > hi:
        return 0
    limit = isqrt(hi)
    base = bytearray([1]) * (limit + 1)
    primes = []
    for p in range(2, limit + 1):                 # small sieve up to sqrt(hi)
        if base[p]:
            primes.append(p)
            base[p * p::p] = bytearray(len(range(p * p, limit + 1, p)))
    seg = bytearray([1]) * (hi - lo + 1)         # segmented sieve on [lo, hi]
    for p in primes:
        start = max(p * p, (lo + p - 1) // p * p)
        seg[start - lo::p] = bytearray(len(range(start, hi + 1, p)))
    return sum(seg)
''', '''
def count_primes_range(lo, hi):
    def prime(k):
        return k > 1 and all(k % d for d in range(2, int(k ** 0.5) + 1))
    return sum(1 for k in range(lo, hi + 1) if prime(k))
''', "Segmented sieve: sieve primes up to √hi, then cross out their multiples inside [lo, hi] only.",
    "1) Every composite ≤ hi has a prime factor ≤ √hi, so sieve those first. 2) For each such prime p, cross out multiples in [lo, hi] starting from max(p², first multiple ≥ lo). 3) Count what remains. Memory is O(hi − lo + √hi), which works even when hi is ~10^12 and the range is short.",
    "O((hi − lo) log log hi + √hi)", "O(hi − lo + √hi)",
    [(1, 10), (10, 20), (2, 2), (14, 16)],
    lambda r, big: (lambda lo: (lo, lo + r.randint(0, 20000 if big else 300)))(r.randint(0, 10 ** 5)), ["1 ≤ lo ≤ hi ≤ 10^12", "hi − lo ≤ 10^6"], PROD + ["Codenation"]))

A(X("Integer to Roman", "Medium", "Digits", "int_to_roman", "num: int", "str",
    "Convert an integer between 1 and 3999 to a Roman numeral (I=1, V=5, X=10, L=50, C=100, D=500, M=1000, with subtractive forms IV, IX, XL, XC, CD, CM).",
    '''
def int_to_roman(num):
    table = [(1000, "M"), (900, "CM"), (500, "D"), (400, "CD"), (100, "C"), (90, "XC"),
             (50, "L"), (40, "XL"), (10, "X"), (9, "IX"), (5, "V"), (4, "IV"), (1, "I")]
    out = []
    for value, sym in table:                   # greedy works because the table includes the subtractive pairs
        count, num = divmod(num, value)
        out.append(sym * count)
    return "".join(out)
''', '''
def int_to_roman(num):
    ones = ["", "I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX"]
    tens = ["", "X", "XX", "XXX", "XL", "L", "LX", "LXX", "LXXX", "XC"]
    hund = ["", "C", "CC", "CCC", "CD", "D", "DC", "DCC", "DCCC", "CM"]
    return "M" * (num // 1000) + hund[num // 100 % 10] + tens[num // 10 % 10] + ones[num % 10]
''', "Greedily take the largest value that fits, with the six subtractive forms as extra 'coins'.",
    "1) List values from 1000 down to 1, including 900, 400, 90, 40, 9, 4. 2) For each value, append its symbol as many times as it fits and subtract. 3) The subtractive entries make greedy correct.",
    "O(1)", "O(1)",
    [(3,), (58,), (1994,), (3999,), (4,)],
    lambda r, big: (r.randint(1, 3999),), ["1 ≤ num ≤ 3999"], PROD + SVC[:2]))

# ====================================================================== Hard
A(X("Chinese Remainder Theorem", "Hard", "Modular arithmetic", "crt", "remainders: List[int]; moduli: List[int]", "int",
    "Given pairwise coprime moduli m_i and remainders r_i (0 ≤ r_i < m_i), return the smallest non-negative x with x ≡ r_i (mod m_i) for every i.",
    '''
def crt(remainders, moduli):
    x, M = 0, 1
    for r, m in zip(remainders, moduli):
        # find t with x + M*t ≡ r (mod m): t = (r - x) * M^-1 mod m
        inv = pow(M, -1, m) if m > 1 else 0
        t = (r - x) * inv % m if m > 1 else 0
        x += M * t
        M *= m
    return x % M
''', '''
def crt(remainders, moduli):
    M = 1
    for m in moduli:
        M *= m
    return next(x for x in range(M) if all(x % m == r for r, m in zip(remainders, moduli)))
''', "Merge the congruences one at a time: keep x mod M, then adjust x by a multiple of M to fix the next congruence.",
    "1) Start with x = 0 (mod 1). 2) For the next (r, m), find t so that x + M·t ≡ r (mod m): t = (r − x)·M⁻¹ mod m, which exists because M and m are coprime. 3) Update x += M·t and M *= m. 4) The final x mod M is the unique solution.",
    "O(k log M)", "O(1)",
    [([2, 3, 2], [3, 5, 7]), ([1], [2]), ([0, 0], [4, 9]), ([3, 1], [4, 5])],
    lambda r, big: _crt(r, big), ["1 ≤ k ≤ 10", "moduli pairwise coprime", "product of moduli ≤ 10^15"], PROD + ["Codenation"]))


def _crt(r, big):
    from math import gcd
    pool = [2, 3, 4, 5, 7, 9, 11, 13, 17, 19, 23, 25, 27, 29]
    mods = []
    want = 4 if big else r.randint(1, 3)
    for m in r.sample(pool, len(pool)):
        if all(gcd(m, x) == 1 for x in mods):
            mods.append(m)
        if len(mods) == want:
            break
    return [r.randrange(m) for m in mods], mods


A(X("N-th Fibonacci Number Modulo 10^9 + 7", "Hard", "Modular arithmetic", "fib_mod", "n: int", "int",
    "Return F(n) mod 10^9 + 7, where F(0) = 0, F(1) = 1, for n up to 10^18.",
    '''
def fib_mod(n):
    MOD = 10 ** 9 + 7
    def mul(A, B):
        return [[(A[0][0] * B[0][0] + A[0][1] * B[1][0]) % MOD, (A[0][0] * B[0][1] + A[0][1] * B[1][1]) % MOD],
                [(A[1][0] * B[0][0] + A[1][1] * B[1][0]) % MOD, (A[1][0] * B[0][1] + A[1][1] * B[1][1]) % MOD]]
    result, base = [[1, 0], [0, 1]], [[1, 1], [1, 0]]
    while n:                                   # [[1,1],[1,0]]^n = [[F(n+1), F(n)], [F(n), F(n-1)]]
        if n & 1:
            result = mul(result, base)
        base = mul(base, base)
        n >>= 1
    return result[0][1]
''', '''
def fib_mod(n):
    MOD = 10 ** 9 + 7
    a, b = 0, 1
    for _ in range(n):
        a, b = b, (a + b) % MOD
    return a
''', "Raise the matrix [[1, 1], [1, 0]] to the n-th power by repeated squaring.",
    "1) [[1, 1], [1, 0]]^n = [[F(n+1), F(n)], [F(n), F(n−1)]]. 2) Compute the power with binary exponentiation, reducing mod 10^9 + 7. 3) O(log n) 2 × 2 multiplications instead of n additions. (Fast doubling is an equivalent trick.)",
    "O(log n)", "O(1)",
    [(0,), (1,), (10,), (100,), (1000,)],
    lambda r, big: (r.randint(0, 200000 if big else 5000),), ["0 ≤ n ≤ 10^18"], PROD + ["Google"]))

A(X("Derangements", "Hard", "Combinatorics", "count_derangements", "n: int", "int",
    "Return the number of permutations of n items in which no item stays in its original position, modulo 10^9 + 7.",
    '''
def count_derangements(n):
    MOD = 10 ** 9 + 7
    if n == 0:
        return 1
    a, b = 1, 0                    # D(0), D(1)
    for k in range(2, n + 1):
        a, b = b, (k - 1) * (a + b) % MOD
    return b
''', '''
from itertools import permutations

def count_derangements(n):
    return sum(1 for p in permutations(range(n)) if all(p[i] != i for i in range(n))) % (10 ** 9 + 7)
''', "D(n) = (n − 1)(D(n − 1) + D(n − 2)): item 1 goes to some position k; then either k swaps back or it doesn't.",
    "1) Item 1 goes to one of n − 1 other positions, say k. 2) If item k goes to position 1, the rest form a derangement of n − 2 items; otherwise it's equivalent to a derangement of n − 1 items. 3) So D(n) = (n − 1)(D(n−1) + D(n−2)), D(0) = 1, D(1) = 0.",
    "O(n)", "O(1)",
    [(0,), (1,), (2,), (3,), (4,)],
    lambda r, big: (r.randint(0, 8 if big else 6),), ["0 ≤ n ≤ 10^6"], PROD))

A(X("Stars and Bars", "Hard", "Combinatorics", "count_distributions", "n: int; k: int", "int",
    "Return the number of ways to distribute `n` identical items among `k` distinct boxes (boxes may be empty), modulo 10^9 + 7.",
    '''
def count_distributions(n, k):
    MOD = 10 ** 9 + 7
    # C(n + k - 1, k - 1): choose positions of the k - 1 bars among n + k - 1 slots
    top, r = n + k - 1, k - 1
    num = den = 1
    for i in range(r):
        num = num * (top - i) % MOD
        den = den * (i + 1) % MOD
    return num * pow(den, MOD - 2, MOD) % MOD
''', '''
from functools import lru_cache

def count_distributions(n, k):
    @lru_cache(maxsize=None)
    def ways(items, boxes):
        if boxes == 1:
            return 1
        return sum(ways(items - first, boxes - 1) for first in range(items + 1))   # how many go in the first box
    return ways(n, k) % (10 ** 9 + 7)
''', "Line up the n items and k − 1 dividers: every arrangement is one distribution.",
    "1) A distribution is a sequence of n stars and k − 1 bars. 2) Choose which of the n + k − 1 positions are bars: C(n + k − 1, k − 1). 3) Compute it mod p with a Fermat inverse for the denominator.",
    "O(k + log p)", "O(1)",
    [(5, 3), (0, 4), (7, 1), (10, 10)],
    lambda r, big: (r.randint(0, 40 if big else 15), r.randint(1, 8 if big else 5)), ["0 ≤ n ≤ 10^6", "1 ≤ k ≤ 10^6"], PROD))

A(X("Sum of Floor Divisions", "Hard", "Number theory", "sum_floor_div", "n: int", "int",
    "Return Σ ⌊n / i⌋ for i = 1 … n (equivalently, the total number of divisors of all integers 1 … n).",
    '''
def sum_floor_div(n):
    total, i = 0, 1
    while i <= n:
        q = n // i
        j = n // q                      # every i' in [i, j] gives the same quotient q
        total += q * (j - i + 1)
        i = j + 1
    return total
''', '''
def sum_floor_div(n):
    return sum(n // i for i in range(1, n + 1))
''', "⌊n / i⌋ takes only about 2√n distinct values; sum each value over its whole block of i at once.",
    "1) For a given i, q = ⌊n / i⌋ stays the same for all i up to j = ⌊n / q⌋. 2) Add q × (block size) and jump to j + 1. 3) There are O(√n) blocks, so even n = 10^12 is fast.",
    "O(√n)", "O(1)",
    [(1,), (5,), (10,), (100,)],
    lambda r, big: (r.randint(1, 200000 if big else 5000),), ["1 ≤ n ≤ 10^12"], PROD))

A(X("Count the Digit One", "Hard", "Digits", "count_digit_one", "n: int", "int",
    "Return the total number of digit 1 appearing in all integers from 0 to n.",
    '''
def count_digit_one(n):
    count, p = 0, 1
    while p <= n:
        high, cur, low = n // (p * 10), n // p % 10, n % p
        if cur == 0:
            count += high * p
        elif cur == 1:
            count += high * p + low + 1
        else:
            count += (high + 1) * p
        p *= 10
    return count
''', '''
def count_digit_one(n):
    return sum(str(x).count('1') for x in range(n + 1))
''', "Count, for each digit position separately, how often it shows a 1.",
    "1) For position p (1, 10, 100, …), split n into high, current digit, low. 2) If the current digit is 0, the position is 1 in high·p numbers; if it's 1, high·p + low + 1; if it's more, (high + 1)·p. 3) Sum over positions.",
    "O(log n)", "O(1)",
    [(13,), (0,), (1,), (100,), (1000,)],
    lambda r, big: (r.randint(0, 200000 if big else 5000),), ["0 ≤ n ≤ 10^9"], PROD + ["Google", "Microsoft"]))

A(X("Catalan Number Modulo a Prime", "Hard", "Combinatorics", "catalan_mod", "n: int", "int",
    "Return the n-th Catalan number C(2n, n) / (n + 1) modulo 10^9 + 7, for n up to 10^6.",
    '''
def catalan_mod(n):
    MOD = 10 ** 9 + 7
    num = den = 1
    for i in range(1, n + 1):
        num = num * (n + i) % MOD           # (2n)! / n! = (n+1)(n+2)...(2n)
        den = den * i % MOD                 # n!
    den = den * (n + 1) % MOD
    return num * pow(den, MOD - 2, MOD) % MOD
''', '''
def catalan_mod(n):
    c = [1] + [0] * n
    for k in range(1, n + 1):
        c[k] = sum(c[i] * c[k - 1 - i] for i in range(k))
    return c[n] % (10 ** 9 + 7)
''', "Use the closed form with a modular inverse instead of the O(n²) recurrence.",
    "1) Catalan(n) = (n+1)(n+2)…(2n) / (n! · (n + 1)). 2) Compute numerator and denominator mod p. 3) Multiply by the denominator's Fermat inverse.",
    "O(n + log p)", "O(1)",
    [(0,), (3,), (10,), (35,)],
    lambda r, big: (r.randint(0, 300 if big else 60),), ["0 ≤ n ≤ 10^6"], PROD))

A(X("Super Power", "Hard", "Modular arithmetic", "super_pow", "a: int; b: List[int]", "int",
    "Return a^b mod 1337, where the exponent b is given as a list of decimal digits (most significant first) and may be enormous.",
    '''
def super_pow(a, b):
    MOD = 1337
    result = 1
    for d in b:                                     # a^(10x + d) = (a^x)^10 · a^d
        result = pow(result, 10, MOD) * pow(a, d, MOD) % MOD
    return result
''', '''
def super_pow(a, b):
    e = int("".join(map(str, b)))
    return pow(a, e, 1337)
''', "Process the exponent digit by digit: a^(10x + d) = (a^x)^10 · a^d.",
    "1) Start with result = a^0 = 1. 2) For each next digit d, the exponent becomes 10·x + d, so result = result^10 · a^d (mod 1337). 3) Every step uses small exponents, so the huge exponent never has to be built.",
    "O(len(b))", "O(1)",
    [(2, [3]), (2, [1, 0]), (1, [4, 3, 3, 8, 5, 2]), (2147483647, [2, 0, 0])],
    lambda r, big: (r.randint(1, 2 ** 31 - 1), [r.randint(1, 9)] + [r.randint(0, 9) for _ in range(30 if big else r.randint(0, 6))]), ["1 ≤ a ≤ 2^31 − 1", "1 ≤ len(b) ≤ 2000"], PROD))

# ====================================================================== Advanced
A(X("Deterministic Primality Test", "Advanced", "Primes", "is_prime_mr", "n: int", "bool",
    "Return True if `n` is prime, for n up to 9 × 10^15. Trial division up to √n would need ~10^8 steps; do better.",
    '''
def is_prime_mr(n):
    if n < 2:
        return False
    small = (2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37)
    for p in small:
        if n % p == 0:
            return n == p
    d, s = n - 1, 0
    while d % 2 == 0:
        d //= 2
        s += 1
    for a in small:                           # these bases are deterministic for n < 3.3 * 10^24
        x = pow(a, d, n)
        if x in (1, n - 1):
            continue
        for _ in range(s - 1):
            x = x * x % n
            if x == n - 1:
                break
        else:
            return False                      # a is a witness that n is composite
    return True
''', '''
def is_prime_mr(n):
    if n < 2:
        return False
    d = 2
    while d * d <= n:
        if n % d == 0:
            return False
        d += 1
    return True
''', "Miller-Rabin: write n − 1 = d · 2^s and check a few fixed bases; for 64-bit sizes the first 12 primes as bases make it exact.",
    "1) Handle small primes and even numbers. 2) Write n − 1 = d · 2^s with d odd. 3) For each base a, compute a^d mod n and square up to s − 1 times; a prime n must hit 1 or n − 1 in the right way. 4) Any failure proves n composite. With bases 2 … 37, the test is deterministic for n < 3.3 × 10^24. O(k log³ n).",
    "O(k log³ n)", "O(1)",
    [(2,), (1,), (97,), (561,), (1000000007,), (999999999989,)],
    lambda r, big: (r.choice([r.randint(0, 10 ** 6), r.randint(10 ** 6, 10 ** 10 if big else 10 ** 8) | 1, 1000003 * r.choice([3, 1000033])]),),
    ["0 ≤ n ≤ 9·10^15"], PROD + ["Google"]))

A(X("Count Numbers Divisible by Any Given Prime", "Advanced", "Number theory", "count_divisible_any", "n: int; primes: List[int]", "int",
    "Return how many integers in 1 … n are divisible by at least one of the distinct primes in `primes`.",
    '''
def count_divisible_any(n, primes):
    total = 0
    k = len(primes)
    for mask in range(1, 1 << k):               # inclusion-exclusion over non-empty subsets
        prod, bits = 1, 0
        for i in range(k):
            if mask >> i & 1:
                prod *= primes[i]
                bits += 1
                if prod > n:
                    break
        if prod <= n:
            total += n // prod if bits % 2 else -(n // prod)
    return total
''', '''
def count_divisible_any(n, primes):
    return sum(1 for x in range(1, n + 1) if any(x % p == 0 for p in primes))
''', "Inclusion-exclusion: add multiples of each prime, subtract multiples of each pair, add triples, …",
    "1) For a subset of primes, ⌊n / product⌋ numbers are divisible by all of them. 2) Add for odd-size subsets and subtract for even-size ones. 3) Skip subsets whose product exceeds n (they contribute 0). O(2^k) for k primes, independent of n.",
    "O(2^k · k)", "O(1)",
    [(10, [2, 3]), (100, [2, 3, 5]), (1, [2]), (30, [7])],
    lambda r, big: (r.randint(1, 200000 if big else 3000), r.sample([2, 3, 5, 7, 11, 13, 17, 19, 23], r.randint(1, 6))), ["1 ≤ n ≤ 10^18", "1 ≤ len(primes) ≤ 15"], PROD))

A(X("nCr Modulo a Small Prime (Lucas)", "Advanced", "Combinatorics", "ncr_lucas", "n: int; r: int; p: int", "int",
    "Return C(n, r) mod p for a small prime p, where n and r can be far larger than p (so n! mod p is 0 and Fermat inverses don't directly work).",
    '''
def ncr_lucas(n, r, p):
    def small(a, b):                       # C(a, b) mod p for a, b < p
        if b < 0 or b > a:
            return 0
        num = den = 1
        for i in range(b):
            num = num * (a - i) % p
            den = den * (i + 1) % p
        return num * pow(den, p - 2, p) % p
    result = 1
    while n or r:                          # Lucas: multiply C(n_i, r_i) over base-p digits
        result = result * small(n % p, r % p) % p
        n //= p
        r //= p
    return result
''', '''
from math import comb

def ncr_lucas(n, r, p):
    return comb(n, r) % p if 0 <= r <= n else 0
''', "Lucas' theorem: write n and r in base p; C(n, r) ≡ Π C(n_i, r_i) (mod p).",
    "1) Split n and r into base-p digits. 2) For each digit pair compute C(n_i, r_i) mod p with a Fermat inverse (digits are < p, so no factorial is 0 mod p). 3) Multiply them. A digit with r_i > n_i makes the whole result 0.",
    "O(p log_p n)", "O(1)",
    [(10, 3, 11), (12, 5, 13), (100, 37, 19), (1000, 500, 13), (3, 5, 2)],
    lambda r, big: (lambda n: (n, r.randint(1, n - 1), r.choice([7, 11, 13, 17, 19])))(r.randint(2, 2000 if big else 60)),
    ["0 ≤ r, n ≤ 10^18", "p is a prime ≤ 10^5"], PROD))

A(X("Count Coprime Pairs up to n", "Advanced", "Number theory", "coprime_pairs_upto", "n: int", "int",
    "Return the number of ordered pairs (a, b) with 1 ≤ a, b ≤ n and gcd(a, b) = 1.",
    '''
def coprime_pairs_upto(n):
    # sum of Euler's phi with a sieve: pairs with a < b coprime = Σ_{b=2..n} φ(b); double it and add (1, 1)
    phi = list(range(n + 1))
    for p in range(2, n + 1):
        if phi[p] == p:                         # p is prime
            for m in range(p, n + 1, p):
                phi[m] -= phi[m] // p
    return 2 * sum(phi[2:]) + (1 if n >= 1 else 0)
''', '''
from math import gcd

def coprime_pairs_upto(n):
    return sum(1 for a in range(1, n + 1) for b in range(1, n + 1) if gcd(a, b) == 1)
''', "For a fixed larger element b, exactly φ(b) smaller values are coprime with it.",
    "1) Count unordered pairs a < b: for each b, φ(b) choices of a. 2) Compute φ for all b ≤ n with a sieve (for each prime p, multiply its multiples' values by (1 − 1/p)). 3) Ordered pairs = 2·Σ φ(b) for b ≥ 2, plus the pair (1, 1).",
    "O(n log log n)", "O(n)",
    [(1,), (2,), (3,), (10,)],
    lambda r, big: (r.randint(0, 300 if big else 60),), ["0 ≤ n ≤ 10^7"], PROD))

# Map descriptive subtopics onto the pattern list in _lib.SUBTOPICS (all already are).
# ---- END
FAMILIES = [Fam(f"math-{d.lower()}", variants=[v for v in ALL if v["diff"] == d], topic=T) for d in ("Basic", "Easy", "Medium", "Hard", "Advanced")]
FAMILIES = [f for f in FAMILIES if f]
