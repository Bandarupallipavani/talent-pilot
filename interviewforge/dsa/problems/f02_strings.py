from _fam import Fam, code, text

T = "Strings"
SVC = ["Infosys", "TCS", "Wipro", "Accenture", "Zoho"]
PROD = ["Amazon", "Microsoft", "Google", "Adobe", "Flipkart"]
ALPHA = "aAbBe iOz9 "


def one(title, fn, st, body, brute, sub, ret="int", alphabet=ALPHA, diff=None, nonempty=False, extra=None):
    d = dict(title=title, fn=fn, statement=st, solution=code(f"def {fn}(s):", body), brute=f"def {fn}(s):\n    return {brute}\n",
             sub=sub, ret=ret, alphabet=alphabet, nonempty=nonempty)
    if diff:
        d["diff"] = diff
    if extra:
        d.update(extra)
    return d


def gen1(r, big, v):
    return (text(r, big, v.get("alphabet", ALPHA), 1 if v.get("nonempty") else 0, v.get("mx", 14), v.get("large", 300)),)


def cases1(v):
    base = [("Hello World 42",), ("a",), ("  aa  BB  ",), ("racecar",)]
    return base if v.get("nonempty") else [("",)] + base


BASIC = [
    one("Count Uppercase Letters", "count_upper", "Return how many characters of `s` are upper-case letters.", "count = 0\nfor ch in s:\n    if 'A' <= ch <= 'Z':\n        count += 1\nreturn count", "sum(1 for c in s if c.isupper())", "Counting"),
    one("Count Digits in a String", "count_digits", "Return how many characters of `s` are digits 0–9.", "count = 0\nfor ch in s:\n    if '0' <= ch <= '9':\n        count += 1\nreturn count", "sum(1 for c in s if c.isdigit())", "Counting"),
    one("Count Words", "count_words", "Return the number of words in `s`, where words are separated by one or more spaces.", "count = 0\nin_word = False\nfor ch in s:\n    if ch != ' ' and not in_word:\n        count += 1\n    in_word = ch != ' '\nreturn count", "len(s.split())", "Counting"),
    one("Count Consonants", "count_consonants", "Return how many characters are letters that are not vowels (a, e, i, o, u in either case).", "count = 0\nfor ch in s:\n    if ch.isalpha() and ch.lower() not in 'aeiou':\n        count += 1\nreturn count", "sum(1 for c in s if c.isalpha() and c.lower() not in 'aeiou')", "Counting"),
    one("Convert to Upper Case", "to_upper", "Return `s` with every lower-case letter converted to upper case, without using upper().", "out = []\nfor ch in s:\n    if 'a' <= ch <= 'z':\n        out.append(chr(ord(ch) - 32))\n    else:\n        out.append(ch)\nreturn ''.join(out)", "s.upper()", "Transformation", "str"),
    one("Toggle Case", "toggle_case", "Return `s` with upper-case letters made lower case and vice versa.", "out = []\nfor ch in s:\n    if ch.isupper():\n        out.append(ch.lower())\n    elif ch.islower():\n        out.append(ch.upper())\n    else:\n        out.append(ch)\nreturn ''.join(out)", "s.swapcase()", "Transformation", "str"),
    one("Remove Vowels", "remove_vowels", "Return `s` with every vowel (either case) removed.", "out = []\nfor ch in s:\n    if ch.lower() not in 'aeiou':\n        out.append(ch)\nreturn ''.join(out)", "''.join(c for c in s if c.lower() not in 'aeiou')", "Transformation", "str"),
    one("Remove Spaces", "remove_spaces", "Return `s` with all space characters removed.", "out = []\nfor ch in s:\n    if ch != ' ':\n        out.append(ch)\nreturn ''.join(out)", "s.replace(' ', '')", "Transformation", "str"),
    one("Length of the Last Word", "length_of_last_word", "Return the length of the last word in `s` (0 if there are no words).", "n = 0\ni = len(s) - 1\nwhile i >= 0 and s[i] == ' ':\n    i -= 1\nwhile i >= 0 and s[i] != ' ':\n    n += 1\n    i -= 1\nreturn n", "len(s.split()[-1]) if s.split() else 0", "Traversal"),
    one("Is All Digits", "is_all_digits", "Return True if `s` is non-empty and every character is a digit.", "if not s:\n    return False\nfor ch in s:\n    if not ('0' <= ch <= '9'):\n        return False\nreturn True", "s.isdigit() and s.isascii()", "Traversal", "bool", "12a 9"),
    one("Count Spaces", "count_spaces", "Return how many space characters `s` contains.", "count = 0\nfor ch in s:\n    if ch == ' ':\n        count += 1\nreturn count", "s.count(' ')", "Counting"),
    one("URLify Spaces", "urlify", "Replace every space in `s` with '%20' and return the result.", "out = []\nfor ch in s:\n    out.append('%20' if ch == ' ' else ch)\nreturn ''.join(out)", "s.replace(' ', '%20')", "Transformation", "str"),
    one("Capitalize Each Word", "capitalize_words", "Words are separated by single spaces. Upper-case the first letter of every word and lower-case the rest.", "out = []\nprev = ' '\nfor ch in s:\n    out.append(ch.upper() if prev == ' ' else ch.lower())\n    prev = ch\nreturn ''.join(out)", "' '.join(w[:1].upper() + w[1:].lower() for w in s.split(' '))", "Transformation", "str"),
    one("First Non-Space Index", "first_non_space", "Return the index of the first character that isn't a space, or -1.", "for i, ch in enumerate(s):\n    if ch != ' ':\n        return i\nreturn -1", "next((i for i, c in enumerate(s) if c != ' '), -1)", "Traversal"),
    one("Most Frequent Character", "most_frequent_char", "Return the character that occurs most often in the non-empty string; break ties by the smallest character.", "count = {}\nfor ch in s:\n    count[ch] = count.get(ch, 0) + 1\nbest = None\nfor ch in sorted(count):\n    if best is None or count[ch] > count[best]:\n        best = ch\nreturn best", "min(set(s), key=lambda c: (-s.count(c), c))", "Counting", "str", nonempty=True),
    one("Count Distinct Characters", "count_distinct_chars", "Return the number of distinct characters in `s`.", "seen = set()\nfor ch in s:\n    seen.add(ch)\nreturn len(seen)", "len(set(s))", "Counting"),
    one("Reverse Each Word", "reverse_each_word", "Words are separated by single spaces. Reverse the characters of each word, keeping word order and spaces.", "return ' '.join(w[::-1] for w in s.split(' '))", "' '.join(''.join(reversed(w)) for w in s.split(' '))", "Transformation", "str"),
    one("Reverse Word Order", "reverse_word_order", "Return the words of `s` in reverse order, joined by single spaces (extra spaces removed).", "words = s.split()\nout = []\nfor i in range(len(words) - 1, -1, -1):\n    out.append(words[i])\nreturn ' '.join(out)", "' '.join(s.split()[::-1])", "Transformation", "str"),
    one("Is Uppercase Only", "is_all_upper_letters", "Return True if every letter in `s` is upper case (a string with no letters returns True).", "for ch in s:\n    if 'a' <= ch <= 'z':\n        return False\nreturn True", "not any(c.islower() for c in s)", "Traversal", "bool"),
    one("Sum of Digits in a String", "sum_of_digit_chars", "Return the sum of all digit characters in `s` (e.g. 'a1b23' → 6).", "total = 0\nfor ch in s:\n    if ch.isdigit():\n        total += ord(ch) - ord('0')\nreturn total", "sum(int(c) for c in s if c.isdigit())", "Counting", alphabet="a1b2c3 9"),
    one("Character at Middle", "middle_chars", "Return the middle character of `s`, or the middle two characters if the length is even ('' for an empty string).", "n = len(s)\nif n == 0:\n    return ''\nreturn s[(n - 1) // 2: n // 2 + 1]", "s[(len(s) - 1) // 2: len(s) // 2 + 1] if s else ''", "Traversal", "str"),
]

EASY = [
    one("Is Palindrome Ignoring Case", "is_palindrome_case", "Return True if `s` reads the same forwards and backwards when case is ignored (all characters count).", "i, j = 0, len(s) - 1\nwhile i < j:\n    if s[i].lower() != s[j].lower():\n        return False\n    i += 1\n    j -= 1\nreturn True", "s.lower() == s.lower()[::-1]", "Palindromes", "bool", "aAb"),
    one("Reverse Only Letters", "reverse_only_letters", "Reverse the letters of `s` while keeping every non-letter in its original position.", "chars = list(s)\ni, j = 0, len(chars) - 1\nwhile i < j:\n    if not chars[i].isalpha():\n        i += 1\n    elif not chars[j].isalpha():\n        j -= 1\n    else:\n        chars[i], chars[j] = chars[j], chars[i]\n        i += 1\n        j -= 1\nreturn ''.join(chars)", "(lambda L: ''.join(L.pop() if c.isalpha() else c for c in s))([c for c in s if c.isalpha()])", "Transformation", "str"),
    one("Reverse Vowels", "reverse_vowels", "Reverse only the vowels of `s` (either case).", "chars = list(s)\nidx = [i for i, c in enumerate(chars) if c.lower() in 'aeiou']\nvals = [chars[i] for i in idx][::-1]\nfor i, c in zip(idx, vals):\n    chars[i] = c\nreturn ''.join(chars)", "(lambda V: ''.join(V.pop() if c.lower() in 'aeiou' else c for c in s))([c for c in s if c.lower() in 'aeiou'])", "Transformation", "str"),
    one("First Repeating Character", "first_repeating_char", "Return the first character that appears for the second time while scanning left to right, or '' if none repeats.", "seen = set()\nfor ch in s:\n    if ch in seen:\n        return ch\n    seen.add(ch)\nreturn ''", "next((s[j] for j in range(len(s)) if s[j] in s[:j]), '')", "Traversal", "str", "abcde"),
    one("Run-Length Decode", "rle_decode", "`s` is a run-length encoding like 'a3b1c2' (each letter followed by a count of 1–9). Return the decoded string.", "out = []\nfor i in range(0, len(s), 2):\n    out.append(s[i] * int(s[i + 1]))\nreturn ''.join(out)", "''.join(a * int(b) for a, b in zip(s[::2], s[1::2]))", "Parsing", "str", extra=dict(gen=lambda r, big, v: (''.join(r.choice('abc') + str(r.randint(1, 9)) for _ in range(60 if big else r.randint(0, 6))),), cases=lambda v: [("a3b1c2",), ("",), ("z9",), ("a1a1",)])),
    one("Check Pangram", "is_pangram", "Return True if `s` contains every letter a–z at least once (case-insensitive).", "seen = set()\nfor ch in s.lower():\n    if 'a' <= ch <= 'z':\n        seen.add(ch)\nreturn len(seen) == 26", "set('abcdefghijklmnopqrstuvwxyz') <= set(s.lower())", "Counting", "bool", "abcdefghijklmnopqrstuvwxyz ", extra=dict(cases=lambda v: [("The quick brown fox jumps over the lazy dog",), ("",), ("abc",), ("ABCDEFGHIJKLMNOPQRSTUVWXYZ",)], mx=40)),
    one("Balanced String Split Count", "balanced_split", "`s` contains only 'L' and 'R' with equal totals. Split it into the maximum number of balanced substrings (equal L and R) and return that number.", "count = bal = 0\nfor ch in s:\n    bal += 1 if ch == 'L' else -1\n    if bal == 0:\n        count += 1\nreturn count", "sum(1 for i in range(1, len(s) + 1) if s[:i].count('L') == s[:i].count('R'))", "Counting", extra=dict(gen=lambda r, big, v: (lambda k: (''.join(r.sample(['L'] * k + ['R'] * k, 2 * k)),))(100 if big else r.randint(0, 6)), cases=lambda v: [("RLRRLLRLRL",), ("",), ("LLRR",), ("RL",)])),
    one("Detect Capital Use", "detect_capital", "A word uses capitals correctly if it is all upper case, all lower case, or only the first letter is upper case. Return True if `s` does.", "if s.isupper() or s.islower():\n    return True\nreturn s[:1].isupper() and s[1:].islower()", "s == s.upper() or s == s.lower() or s == s[:1].upper() + s[1:].lower()", "Traversal", "bool", "aAbB", nonempty=True),
    one("Longest Run of Zeros", "longest_zero_run", "`s` is a binary string. Return the length of the longest run of '0's.", "best = cur = 0\nfor ch in s:\n    cur = cur + 1 if ch == '0' else 0\n    best = max(best, cur)\nreturn best", "max([len(x) for x in s.split('1')] or [0])", "Counting", alphabet="01", extra=dict(cases=lambda v: [("1001000",), ("",), ("1",), ("0",), ("0110",)])),
    one("Goat Latin Lite", "add_ay", "For each space-separated word: if it starts with a vowel append 'ma', otherwise move the first letter to the end and append 'ma'. Return the words joined by single spaces.", "out = []\nfor w in s.split():\n    if w[0].lower() in 'aeiou':\n        out.append(w + 'ma')\n    else:\n        out.append(w[1:] + w[0] + 'ma')\nreturn ' '.join(out)", "' '.join((w if w[0].lower() in 'aeiou' else w[1:] + w[0]) + 'ma' for w in s.split())", "Transformation", "str", "abeio "),
    one("Remove Adjacent Duplicates", "remove_adjacent_duplicates", "Repeatedly remove pairs of equal adjacent characters until none remain. Return the final string.", "stack = []\nfor ch in s:\n    if stack and stack[-1] == ch:\n        stack.pop()\n    else:\n        stack.append(ch)\nreturn ''.join(stack)", "(lambda f: f(f, s))(lambda f, t: next((f(f, t[:i] + t[i + 2:]) for i in range(len(t) - 1) if t[i] == t[i + 1]), t))", "Transformation", "str", "ab"),
    one("Maximum Nesting Depth of Parentheses", "max_paren_depth", "`s` is a valid parentheses expression with other characters. Return the maximum nesting depth.", "depth = best = 0\nfor ch in s:\n    if ch == '(':\n        depth += 1\n        best = max(best, depth)\n    elif ch == ')':\n        depth -= 1\nreturn best", "max([s[:i].count('(') - s[:i].count(')') for i in range(len(s) + 1)])", "Parsing", extra=dict(gen=lambda r, big, v: (_parens(r, 60 if big else r.randint(0, 6)),), cases=lambda v: [("(1+(2*3)+((8)/4))+1",), ("",), ("()",), ("((()))",)])),
]


def _parens(r, n):
    out, depth = [], 0
    for _ in range(n):
        if depth and r.random() < 0.45:
            out.append(")")
            depth -= 1
        else:
            out.append(r.choice(["(", "x"]))
            depth += out[-1] == "("
    return "".join(out) + ")" * depth


def two(title, fn, st, body, brute, sub, ret="bool", alphabet="abc", diff="Easy"):
    return dict(title=title, fn=fn, statement=st, solution=code(f"def {fn}(s, t):", body), brute=f"def {fn}(s, t):\n    return {brute}\n",
                sub=sub, ret=ret, alphabet=alphabet, params=[("s", "str"), ("t", "str")], diff=diff,
                gen=lambda r, big, v: (text(r, big, v["alphabet"], 0, 8, 200), text(r, big, v["alphabet"], 0, 8, 200)) if r.random() < 0.6 else (lambda a: (a, ''.join(r.sample(a, len(a)))))(text(r, big, v["alphabet"], 0, 8, 200)),
                cases=lambda v: [("anagram", "nagaram"), ("rat", "car"), ("", ""), ("a", "ab"), ("abc", "cba")])


TWO_EASY = [
    two("Valid Anagram", "is_anagram", "Return True if `t` is an anagram of `s`.", "if len(s) != len(t):\n    return False\ncount = {}\nfor ch in s:\n    count[ch] = count.get(ch, 0) + 1\nfor ch in t:\n    if count.get(ch, 0) == 0:\n        return False\n    count[ch] -= 1\nreturn True", "sorted(s) == sorted(t)", "Anagrams"),
    two("Isomorphic Strings", "is_isomorphic", "Return True if the characters of `s` can be replaced one-to-one to get `t` (order preserved).", "if len(s) != len(t):\n    return False\na, b = {}, {}\nfor x, y in zip(s, t):\n    if a.setdefault(x, y) != y or b.setdefault(y, x) != x:\n        return False\nreturn True", "len(s) == len(t) and len(set(s)) == len(set(t)) == len(set(zip(s, t)))", "Pattern matching"),
    two("Ransom Note", "can_construct", "Return True if `s` can be built using the letters of `t` (each letter of t used at most once).", "count = {}\nfor ch in t:\n    count[ch] = count.get(ch, 0) + 1\nfor ch in s:\n    if count.get(ch, 0) == 0:\n        return False\n    count[ch] -= 1\nreturn True", "all(s.count(c) <= t.count(c) for c in set(s))", "Counting"),
    two("Is Subsequence", "is_subsequence", "Return True if `s` is a subsequence of `t`.", "i = 0\nfor ch in t:\n    if i < len(s) and s[i] == ch:\n        i += 1\nreturn i == len(s)", "(lambda it: all(c in it for c in s))(iter(t))", "Pattern matching"),
    two("Is String Rotation", "is_rotation", "Return True if `t` can be obtained by rotating `s` (moving some prefix to the end).", "return len(s) == len(t) and t in s + s", "len(s) == len(t) and any(s[i:] + s[:i] == t for i in range(len(s) or 1))", "Pattern matching"),
    two("Find the Added Letter", "find_added_letter", "`t` is `s` shuffled with one extra letter added. Return the extra letter.", "x = 0\nfor ch in s + t:\n    x ^= ord(ch)\nreturn chr(x)", "next(c for c in set(t) if t.count(c) > s.count(c))", "Counting", "str"),
    two("Count Occurrences of a Substring", "count_occurrences", "Return how many times `t` occurs in `s`, counting overlapping occurrences (0 if t is empty).", "if not t:\n    return 0\nreturn sum(1 for i in range(len(s) - len(t) + 1) if s[i:i + len(t)] == t)", "sum(1 for i in range(len(s)) if t and s.startswith(t, i))", "Pattern matching", "int"),
    two("Minimum Steps to Make Anagram", "min_steps_anagram", "`s` and `t` have equal length. In one step you replace any character of `t`. Return the minimum steps to make `t` an anagram of `s`.", "count = {}\nfor ch in s:\n    count[ch] = count.get(ch, 0) + 1\nsteps = 0\nfor ch in t:\n    if count.get(ch, 0) > 0:\n        count[ch] -= 1\n    else:\n        steps += 1\nreturn steps", "sum(max(0, t.count(c) - s.count(c)) for c in set(t))", "Anagrams", "int"),
    two("Merge Strings Alternately", "merge_alternately", "Merge by taking characters alternately from `s` and `t`; append the rest of the longer string.", "out = []\nfor i in range(max(len(s), len(t))):\n    if i < len(s):\n        out.append(s[i])\n    if i < len(t):\n        out.append(t[i])\nreturn ''.join(out)", "''.join(a + b for a, b in __import__('itertools').zip_longest(s, t, fillvalue=''))", "Traversal", "str"),
    two("Close Strings", "close_strings", "Two strings are close if one becomes the other by swapping any two characters' positions and/or swapping all occurrences of two existing letters. Return True if `s` and `t` are close.", "from collections import Counter\na, b = Counter(s), Counter(t)\nreturn set(a) == set(b) and sorted(a.values()) == sorted(b.values())", "set(s) == set(t) and sorted(s.count(c) for c in set(s)) == sorted(t.count(c) for c in set(t))", "Anagrams", diff="Medium"),
]


def caesar(k):
    return dict(title=f"Caesar Cipher Shift by {k}", fn=f"caesar_shift_{k}", k=k, ret="str", alphabet="abcxyzABZ !", sub="Transformation",
                statement=f"Shift every letter of `s` forward by {k} positions in the alphabet (wrapping z→a, keeping case); leave other characters unchanged.",
                solution=code(f"def caesar_shift_{k}(s):", f"out = []\nfor ch in s:\n    if 'a' <= ch <= 'z':\n        out.append(chr((ord(ch) - 97 + {k}) % 26 + 97))\n    elif 'A' <= ch <= 'Z':\n        out.append(chr((ord(ch) - 65 + {k}) % 26 + 65))\n    else:\n        out.append(ch)\nreturn ''.join(out)"),
                brute=f"def caesar_shift_{k}(s):\n    import string\n    lo, up = string.ascii_lowercase, string.ascii_uppercase\n    table = str.maketrans(lo + up, lo[{k}:] + lo[:{k}] + up[{k}:] + up[:{k}])\n    return s.translate(table)\n")


def exactly_k_times(k):
    return dict(title=f"Characters Appearing Exactly {k} Time{'s' if k > 1 else ''}", fn=f"chars_appearing_{k}_times", k=k, ret="str", alphabet="aabbbcccd", sub="Counting",
                statement=f"Return, as a sorted string, the distinct characters that appear exactly {k} time{'s' if k > 1 else ''} in `s`.",
                solution=code(f"def chars_appearing_{k}_times(s):", f"count = {{}}\nfor ch in s:\n    count[ch] = count.get(ch, 0) + 1\nreturn ''.join(sorted(ch for ch, c in count.items() if c == {k}))"),
                brute=f"def chars_appearing_{k}_times(s):\n    return ''.join(sorted(c for c in set(s) if s.count(c) == {k}))\n")


MED_UNIQUE = [
    one("String to Integer (atoi)", "my_atoi", "Parse an integer like C's atoi: skip leading spaces, optional sign, then digits until a non-digit. Clamp to [−2^31, 2^31 − 1]. Return 0 if there are no digits.", "i, n = 0, len(s)\nwhile i < n and s[i] == ' ':\n    i += 1\nsign = 1\nif i < n and s[i] in '+-':\n    sign = -1 if s[i] == '-' else 1\n    i += 1\nnum = 0\nwhile i < n and s[i].isdigit():\n    num = num * 10 + int(s[i])\n    i += 1\nreturn max(-2**31, min(2**31 - 1, sign * num))", "(lambda m: max(-2**31, min(2**31 - 1, int(m.group()))) if m else 0)(__import__('re').match(r' *([+-]?\\d+)', s) and __import__('re').match(r'[+-]?\\d+', s.lstrip(' ')))", "Parsing", alphabet="  -+0123456789a", diff="Medium", extra=dict(brute="def my_atoi(s):\n    import re\n    m = re.match(r' *([+-]?\\d+)', s)\n    return max(-2**31, min(2**31 - 1, int(m.group(1)))) if m else 0\n", cases=lambda v: [("42",), ("   -42",), ("4193 with words",), ("",), ("-91283472332",), ("+-12",)])),
    one("Count Palindromic Substrings", "count_palindromic_substrings", "Return how many substrings of `s` (by position) are palindromes.", "count = 0\nfor c in range(len(s)):\n    for lo, hi in ((c, c), (c, c + 1)):\n        while lo >= 0 and hi < len(s) and s[lo] == s[hi]:\n            count += 1\n            lo -= 1\n            hi += 1\nreturn count", "sum(1 for i in range(len(s)) for j in range(i + 1, len(s) + 1) if s[i:j] == s[i:j][::-1])", "Palindromes", alphabet="ab", diff="Medium"),
    one("Repeated Substring Pattern", "repeated_substring_pattern", "Return True if `s` can be formed by repeating one of its substrings two or more times.", "return len(s) > 1 and s in (s + s)[1:-1]", "any(len(s) % k == 0 and s[:k] * (len(s) // k) == s for k in range(1, len(s) // 2 + 1))", "Pattern matching", "bool", "ab", diff="Medium", extra=dict(gen=lambda r, big, v: ((lambda u: u * r.randint(1, 4))(text(r, False, "ab", 1, 4)) if r.random() < 0.6 else text(r, big, "ab", 1, 10),))),
    one("Valid Palindrome With One Deletion", "valid_palindrome_one_deletion", "Return True if `s` can become a palindrome after deleting at most one character.", "def ok(i, j):\n    while i < j:\n        if s[i] != s[j]:\n            return False\n        i += 1\n        j -= 1\n    return True\ni, j = 0, len(s) - 1\nwhile i < j:\n    if s[i] != s[j]:\n        return ok(i + 1, j) or ok(i, j - 1)\n    i += 1\n    j -= 1\nreturn True", "s == s[::-1] or any((t := s[:i] + s[i + 1:]) == t[::-1] for i in range(len(s)))", "Palindromes", "bool", "abc", diff="Medium"),
    one("Roman to Integer", "roman_to_int", "Convert a valid Roman numeral (I, V, X, L, C, D, M; subtractive pairs like IV and CM) to an integer.", "val = {'I': 1, 'V': 5, 'X': 10, 'L': 50, 'C': 100, 'D': 500, 'M': 1000}\ntotal = 0\nfor i, ch in enumerate(s):\n    if i + 1 < len(s) and val[ch] < val[s[i + 1]]:\n        total -= val[ch]\n    else:\n        total += val[ch]\nreturn total", "next(n for n in range(1, 4000) if _roman(n) == s)", "Parsing", diff="Medium",
        extra=dict(brute="def roman_to_int(s):\n    def _roman(n):\n        out = ''\n        for v, sym in [(1000,'M'),(900,'CM'),(500,'D'),(400,'CD'),(100,'C'),(90,'XC'),(50,'L'),(40,'XL'),(10,'X'),(9,'IX'),(5,'V'),(4,'IV'),(1,'I')]:\n            while n >= v:\n                out += sym\n                n -= v\n        return out\n    return next(n for n in range(1, 4000) if _roman(n) == s)\n",
                   gen=lambda r, big, v: (_roman(r.randint(1, 3999)),), cases=lambda v: [("III",), ("LVIII",), ("MCMXCIV",), ("IV",), ("MMMCMXCIX",)])),
    one("Count and Say", "count_and_say", "The sequence starts '1'; each next term reads off the previous one ('1' → '11' → '21' → '1211' …). Return term `n` (n = int(s)).", "n = int(s)\nterm = '1'\nfor _ in range(n - 1):\n    out = []\n    i = 0\n    while i < len(term):\n        j = i\n        while j < len(term) and term[j] == term[i]:\n            j += 1\n        out.append(str(j - i) + term[i])\n        i = j\n    term = ''.join(out)\nreturn term", "(lambda f: f(f, int(s)))(lambda f, n: '1' if n == 1 else ''.join(str(len(list(g))) + k for k, g in __import__('itertools').groupby(f(f, n - 1))))", "Transformation", "str", diff="Medium", extra=dict(gen=lambda r, big, v: (str(r.randint(1, 15)),), cases=lambda v: [("1",), ("4",), ("6",), ("10",)])),
    one("Decode Ways", "num_decodings", "A message of digits is decoded with 'A' = 1 … 'Z' = 26. Return the number of ways to decode `s`.", "if not s:\n    return 0\nprev2, prev1 = 1, 0 if s[0] == '0' else 1\nfor i in range(1, len(s)):\n    cur = 0\n    if s[i] != '0':\n        cur += prev1\n    if 10 <= int(s[i - 1:i + 1]) <= 26:\n        cur += prev2\n    prev2, prev1 = prev1, cur\nreturn prev1", "(lambda f: f(f, s) if s else 0)(lambda f, t: 1 if not t else (0 if t[0] == '0' else f(f, t[1:]) + (f(f, t[2:]) if len(t) > 1 and int(t[:2]) <= 26 else 0)))", "Parsing", alphabet="0122612", diff="Medium", extra=dict(mx=14, large=18, cases=lambda v: [("12",), ("226",), ("06",), ("",), ("10",), ("2611055971756562",)])),
    one("Longest Word in a Sentence", "longest_word_in_sentence", "Return the longest space-separated word (the first one on ties), or '' if there are none.", "best = ''\nfor w in s.split():\n    if len(w) > len(best):\n        best = w\nreturn best", "max(s.split(), key=len, default='')", "Traversal", "str", diff="Medium"),
    one("Valid Word Abbreviation Count", "count_vowel_substrings", "Return how many substrings consist only of vowels and contain all five vowels a, e, i, o, u.", "count = 0\nfor i in range(len(s)):\n    seen = set()\n    for j in range(i, len(s)):\n        if s[j] not in 'aeiou':\n            break\n        seen.add(s[j])\n        if len(seen) == 5:\n            count += 1\nreturn count", "sum(1 for i in range(len(s)) for j in range(i + 1, len(s) + 1) if set(s[i:j]) == set('aeiou'))", "Substrings", alphabet="aeiouxa", diff="Medium"),
    one("Minimum Add to Make Parentheses Valid", "min_add_to_make_valid", "`s` has only '(' and ')'. Return the minimum number of parentheses to insert to make it valid.", "open_ = need = 0\nfor ch in s:\n    if ch == '(':\n        open_ += 1\n    elif open_:\n        open_ -= 1\n    else:\n        need += 1\nreturn need + open_", "(lambda f: f(f, s))(lambda f, t: len(t) if '()' not in t else f(f, t.replace('()', '')))", "Parsing", alphabet="()", diff="Medium", extra=dict(cases=lambda v: [("()",), ("(()",), ("",), ("())(()",), (")(",), ("((()))()",)])),
    one("Partition Labels", "partition_labels", "Split `s` into as many parts as possible so each letter appears in at most one part. Return the part sizes.", "last = {ch: i for i, ch in enumerate(s)}\nout = []\nstart = end = 0\nfor i, ch in enumerate(s):\n    end = max(end, last[ch])\n    if i == end:\n        out.append(end - start + 1)\n        start = i + 1\nreturn out", "(lambda cuts: [b - a for a, b in zip([0] + cuts, cuts)])([i + 1 for i in range(len(s)) if not set(s[:i + 1]) & set(s[i + 1:])])", "Substrings", "List[int]", "abcdab", diff="Medium"),
    one("Sort Characters by Frequency", "frequency_sort", "Return `s` with characters sorted by decreasing frequency; break ties by character (smaller first).", "from collections import Counter\ncount = Counter(s)\nreturn ''.join(ch * count[ch] for ch in sorted(count, key=lambda c: (-count[c], c)))", "''.join(sorted(s, key=lambda c: (-s.count(c), c)))", "Counting", "str", "aabccc", diff="Medium"),
    one("Longest Palindrome Buildable From Letters", "longest_palindrome_length", "Return the length of the longest palindrome that can be built using the letters of `s` (case-sensitive).", "from collections import Counter\nlength = 0\nodd = False\nfor c in Counter(s).values():\n    length += c // 2 * 2\n    odd |= c % 2 == 1\nreturn length + odd", "sum(s.count(c) // 2 * 2 for c in set(s)) + any(s.count(c) % 2 for c in set(s))", "Palindromes", alphabet="aAbcc", diff="Medium"),
    one("Reorganize String Feasibility", "can_reorganize", "Return True if the characters of `s` can be rearranged so that no two adjacent characters are equal.", "from collections import Counter\nreturn not s or max(Counter(s).values()) <= (len(s) + 1) // 2", "not s or any(all(p[i] != p[i + 1] for i in range(len(p) - 1)) for p in set(__import__('itertools').permutations(s)))", "Substrings", "bool", "aab", diff="Medium", extra=dict(mx=7, large=7, cases=lambda v: [("aab",), ("aaab",), ("",), ("a",), ("aabb",)])),
]


def _roman(n):
    out = ""
    for val, sym in [(1000, "M"), (900, "CM"), (500, "D"), (400, "CD"), (100, "C"), (90, "XC"), (50, "L"), (40, "XL"), (10, "X"), (9, "IX"), (5, "V"), (4, "IV"), (1, "I")]:
        while n >= val:
            out += sym
            n -= val
    return out


def zigzag(rows):
    return dict(title=f"Zigzag Conversion With {rows} Rows", fn=f"zigzag_{rows}", rows=rows, ret="str", alphabet="abcdefghij", sub="Transformation", diff="Medium",
                statement=f"Write `s` in a zigzag pattern on {rows} rows (down, then diagonally up, repeating) and return the rows read left to right, top to bottom.",
                solution=code(f"def zigzag_{rows}(s):", f"rows = [''] * {rows}\nr, step = 0, 1\nfor ch in s:\n    rows[r] += ch\n    if r == 0:\n        step = 1\n    elif r == {rows} - 1:\n        step = -1\n    r += step\nreturn ''.join(rows)"),
                brute=f"def zigzag_{rows}(s):\n    cycle = 2 * {rows} - 2\n    idx = [min(i % cycle, cycle - i % cycle) for i in range(len(s))]\n    return ''.join(s[i] for r in range({rows}) for i in range(len(s)) if idx[i] == r)\n")


def exact_k_distinct(k):
    return dict(title=f"Count Substrings With Exactly {k} Distinct Characters", fn=f"substrings_with_{k}_distinct", k=k, alphabet="abcd", sub="Substrings", diff="Medium",
                statement=f"Return how many substrings (by position) contain exactly {k} distinct characters.",
                solution=code(f"def substrings_with_{k}_distinct(s):", f"def at_most(k):\n    count = {{}}\n    left = total = 0\n    for right, ch in enumerate(s):\n        count[ch] = count.get(ch, 0) + 1\n        while len(count) > k:\n            count[s[left]] -= 1\n            if count[s[left]] == 0:\n                del count[s[left]]\n            left += 1\n        total += right - left + 1\n    return total\nreturn at_most({k}) - at_most({k - 1})"),
                brute=f"def substrings_with_{k}_distinct(s):\n    return sum(1 for i in range(len(s)) for j in range(i + 1, len(s) + 1) if len(set(s[i:j])) == {k})\n")


def distinct_len(L):
    return dict(title=f"Distinct Substrings of Length {L}", fn=f"distinct_substrings_len_{L}", L=L, alphabet="ab", sub="Substrings", diff="Hard",
                statement=f"Return how many distinct substrings of length {L} occur in `s`. Use a rolling hash so it stays linear for long strings.",
                solution=code(f"def distinct_substrings_len_{L}(s):", f"if len(s) < {L}:\n    return 0\nbase, mod = 131, (1 << 61) - 1\npower = pow(base, {L} - 1, mod)\nh = 0\nfor ch in s[:{L}]:\n    h = (h * base + ord(ch)) % mod\nseen = {{h}}\nfor i in range({L}, len(s)):\n    h = ((h - ord(s[i - {L}]) * power) * base + ord(s[i])) % mod\n    seen.add(h)\nreturn len(seen)"),
                brute=f"def distinct_substrings_len_{L}(s):\n    return len({{s[i:i + {L}] for i in range(len(s) - {L} + 1)}})\n")


def at_least_k(k):
    return dict(title=f"Longest Substring Where Every Character Repeats At Least {k} Times", fn=f"longest_substring_at_least_{k}", k=k, alphabet="aabbc", sub="Substrings", diff="Hard", large=80,
                statement=f"Return the length of the longest substring in which every character appears at least {k} times.",
                solution=code(f"def longest_substring_at_least_{k}(s):", f"if len(s) < {k}:\n    return 0\nfor ch in set(s):\n    if s.count(ch) < {k}:\n        return max(longest_substring_at_least_{k}(part) for part in s.split(ch))\nreturn len(s)"),
                brute=f"def longest_substring_at_least_{k}(s):\n    return max([j - i for i in range(len(s)) for j in range(i + 1, len(s) + 1) if all(s[i:j].count(c) >= {k} for c in set(s[i:j]))] or [0])\n")


HARD_UNIQUE = [
    two("Find Pattern Occurrences (KMP)", "find_occurrences", "Return all start indices where `t` occurs in `s` (overlaps allowed), in O(n + m) using the KMP failure function. Empty `t` → [].", "if not t:\n    return []\nfail = [0] * len(t)\nk = 0\nfor i in range(1, len(t)):\n    while k and t[i] != t[k]:\n        k = fail[k - 1]\n    if t[i] == t[k]:\n        k += 1\n    fail[i] = k\nout, k = [], 0\nfor i, ch in enumerate(s):\n    while k and ch != t[k]:\n        k = fail[k - 1]\n    if ch == t[k]:\n        k += 1\n    if k == len(t):\n        out.append(i - len(t) + 1)\n        k = fail[k - 1]\nreturn out", "[i for i in range(len(s)) if t and s.startswith(t, i)]", "Pattern matching", "List[int]", "ab", diff="Hard"),
    one("Longest Happy Prefix", "longest_happy_prefix", "Return the longest proper prefix of `s` that is also a suffix ('' if none).", "fail = [0] * len(s)\nk = 0\nfor i in range(1, len(s)):\n    while k and s[i] != s[k]:\n        k = fail[k - 1]\n    if s[i] == s[k]:\n        k += 1\n    fail[i] = k\nreturn s[:fail[-1]] if s else ''", "next((s[:k] for k in range(len(s) - 1, 0, -1) if s[:k] == s[-k:]), '')", "Pattern matching", "str", "ab", diff="Hard"),
    one("Shortest Palindrome by Adding in Front", "shortest_palindrome", "Return the shortest palindrome formed by adding characters only to the front of `s`.", "t = s + '#' + s[::-1]\nfail = [0] * len(t)\nk = 0\nfor i in range(1, len(t)):\n    while k and t[i] != t[k]:\n        k = fail[k - 1]\n    if t[i] == t[k]:\n        k += 1\n    fail[i] = k\nreturn s[fail[-1]:][::-1] + s", "next(s[k:][::-1] + s for k in range(len(s), -1, -1) if s[:k] == s[:k][::-1])", "Palindromes", "str", "ab", diff="Hard"),
    one("Longest Palindromic Subsequence", "longest_palindromic_subsequence", "Return the length of the longest palindromic subsequence of `s`.", "n = len(s)\nif n == 0:\n    return 0\ndp = [[0] * n for _ in range(n)]\nfor i in range(n - 1, -1, -1):\n    dp[i][i] = 1\n    for j in range(i + 1, n):\n        dp[i][j] = dp[i + 1][j - 1] + 2 if s[i] == s[j] else max(dp[i + 1][j], dp[i][j - 1])\nreturn dp[0][n - 1]", "max([len(t) for k in range(len(s) + 1) for t in map(''.join, __import__('itertools').combinations(s, k)) if t == t[::-1]] or [0])", "Palindromes", alphabet="abc", diff="Hard", extra=dict(mx=10, large=12)),
    one("Minimum Insertions to Make a Palindrome", "min_insertions_palindrome", "Return the minimum number of characters to insert anywhere in `s` to make it a palindrome.", "n = len(s)\ndp = [[0] * n for _ in range(n)]\nfor i in range(n - 2, -1, -1):\n    for j in range(i + 1, n):\n        dp[i][j] = dp[i + 1][j - 1] if s[i] == s[j] else 1 + min(dp[i + 1][j], dp[i][j - 1])\nreturn dp[0][n - 1] if n else 0", "len(s) - max([len(t) for k in range(len(s) + 1) for t in map(''.join, __import__('itertools').combinations(s, k)) if t == t[::-1]] or [0])", "Palindromes", alphabet="abc", diff="Hard", extra=dict(mx=10, large=12)),
    two("Longest Common Substring", "longest_common_substring", "Return the length of the longest string that is a contiguous substring of both `s` and `t`.", "best = 0\nprev = [0] * (len(t) + 1)\nfor i in range(1, len(s) + 1):\n    cur = [0] * (len(t) + 1)\n    for j in range(1, len(t) + 1):\n        if s[i - 1] == t[j - 1]:\n            cur[j] = prev[j - 1] + 1\n            best = max(best, cur[j])\n    prev = cur\nreturn best", "max([j - i for i in range(len(s)) for j in range(i + 1, len(s) + 1) if s[i:j] in t] or [0])", "Substrings", "int", "ab", diff="Hard"),
    one("Count Distinct Substrings", "count_distinct_substrings", "Return how many distinct non-empty substrings `s` has.", "seen = set()\nfor i in range(len(s)):\n    for j in range(i + 1, len(s) + 1):\n        seen.add(s[i:j])\nreturn len(seen)", "len({s[i:j] for j in range(len(s) + 1) for i in range(j)})", "Substrings", alphabet="ab", diff="Hard", extra=dict(large=60)),
    one("Minimum Window Containing All Characters", "smallest_window_all_chars", "Return the length of the smallest substring that contains every distinct character of `s`.", "need = len(set(s))\ncount = {}\nleft = 0\nbest = len(s)\nfor right, ch in enumerate(s):\n    count[ch] = count.get(ch, 0) + 1\n    while len(count) == need:\n        best = min(best, right - left + 1)\n        count[s[left]] -= 1\n        if count[s[left]] == 0:\n            del count[s[left]]\n        left += 1\nreturn best", "min([j - i for i in range(len(s)) for j in range(i + 1, len(s) + 1) if set(s[i:j]) == set(s)] or [0])", "Substrings", alphabet="abcd", diff="Hard"),
    one("Basic Calculator (+, −, Parentheses)", "calculate", "Evaluate an expression with non-negative integers, '+', '−', parentheses and spaces.", "stack = []\nresult, num, sign = 0, 0, 1\nfor ch in s:\n    if ch.isdigit():\n        num = num * 10 + int(ch)\n    elif ch in '+-':\n        result += sign * num\n        num, sign = 0, 1 if ch == '+' else -1\n    elif ch == '(':\n        stack.append((result, sign))\n        result, sign = 0, 1\n    elif ch == ')':\n        result += sign * num\n        num = 0\n        prev, prev_sign = stack.pop()\n        result = prev + prev_sign * result\nreturn result + sign * num", "eval(s)", "Parsing", diff="Hard", extra=dict(gen=lambda r, big, v: (_expr(r, 4 if big else r.randint(0, 2)),), cases=lambda v: [("1 + 1",), (" 2-1 + 2 ",), ("(1+(4+5+2)-3)+(6+8)",), ("7",), ("10 - (2 - (3 + 1))",)])),
    one("Valid Parentheses Strings With Stars", "check_valid_string", "`s` has '(', ')' and '*', where '*' can be '(', ')' or empty. Return True if it can be valid.", "lo = hi = 0\nfor ch in s:\n    lo += 1 if ch == '(' else -1\n    hi += 1 if ch != ')' else -1\n    if hi < 0:\n        return False\n    lo = max(lo, 0)\nreturn lo == 0", "any((lambda t: (lambda f: f(f, t))(lambda f, u: len(u) == 0 if '()' not in u else f(f, u.replace('()', ''))))(''.join(c if c != '*' else ch for c, ch in zip(s, choice)) if False else ''.join(choice)) for choice in __import__('itertools').product(*[('(', ')', '') if c == '*' else (c,) for c in s]))", "Parsing", "bool", "(*)", diff="Hard", extra=dict(mx=12, large=40, cases=lambda v: [("()",), ("(*)",), ("(*))",), ("",), (")(",), ("((*",)],
        brute="def check_valid_string(s):\n    from functools import lru_cache\n    @lru_cache(None)\n    def go(i, o):\n        if o < 0:\n            return False\n        if i == len(s):\n            return o == 0\n        c = s[i]\n        if c == '(':\n            return go(i + 1, o + 1)\n        if c == ')':\n            return go(i + 1, o - 1)\n        return go(i + 1, o + 1) or go(i + 1, o - 1) or go(i + 1, o)\n    return go(0, 0)\n")),
]


def _expr(r, depth):
    if depth == 0 or r.random() < 0.3:
        return str(r.randint(0, 20))
    parts = [_expr(r, depth - 1) for _ in range(r.randint(2, 3))]
    out = parts[0]
    for p in parts[1:]:
        out += r.choice([" + ", " - ", "+", "-"]) + p
    return "(" + out + ")" if r.random() < 0.5 else out


def count_subseq(t):
    return dict(title=f"Count Subsequences Equal to '{t}'", fn=f"count_subsequences_{t}", pat=t, alphabet="".join(sorted(set(t))) + "x", sub="Pattern matching", diff="Advanced",
                statement=f"Return how many subsequences of `s` (chosen by index positions) equal the string '{t}'.",
                solution=code(f"def count_subsequences_{t}(s):", f"t = '{t}'\ndp = [1] + [0] * len(t)\nfor ch in s:\n    for j in range(len(t), 0, -1):\n        if ch == t[j - 1]:\n            dp[j] += dp[j - 1]\nreturn dp[len(t)]"),
                brute=f"def count_subsequences_{t}(s):\n    from itertools import combinations\n    return sum(1 for c in combinations(range(len(s)), len('{t}')) if ''.join(s[i] for i in c) == '{t}')\n", mx=12, large=14)


def _wild(r, big, v):
    s_ = text(r, False, "ab", 0, 20 if big else 8)
    t_ = "".join(r.choice(["a", "b", "?", "*"]) for _ in range(r.randint(0, 10 if big else 6)))
    return (s_, t_)


def _regex(r, big, v):
    s_ = text(r, False, "ab", 0, 14 if big else 7)
    t_ = "".join(r.choice(["a", "b", ".", "a*", "b*", ".*"]) for _ in range(r.randint(0, 6 if big else 4)))
    return (s_, t_)


def _interleave(r, big, v):
    u = text(r, False, "ab", 0, 10 if big else 5)
    w = text(r, False, "ab", 0, 10 if big else 5)
    if r.random() < 0.6:
        i = j = 0
        t_ = []
        while i < len(u) or j < len(w):
            if j >= len(w) or (i < len(u) and r.random() < 0.5):
                t_.append(u[i]); i += 1
            else:
                t_.append(w[j]); j += 1
        t_ = "".join(t_)
    else:
        t_ = text(r, False, "ab", 0, len(u) + len(w))
    return (u + w if len(u) == len(w) or len(u) == len(w) - 1 else (u + w), t_)


ADV_UNIQUE = [
    two("Wildcard Matching", "wildcard_match", "Return True if pattern `t` matches all of `s`, where '?' matches one character and '*' matches any sequence (including empty).", "m, n = len(s), len(t)\ndp = [[False] * (n + 1) for _ in range(m + 1)]\ndp[0][0] = True\nfor j in range(1, n + 1):\n    dp[0][j] = dp[0][j - 1] and t[j - 1] == '*'\nfor i in range(1, m + 1):\n    for j in range(1, n + 1):\n        if t[j - 1] == '*':\n            dp[i][j] = dp[i][j - 1] or dp[i - 1][j]\n        else:\n            dp[i][j] = dp[i - 1][j - 1] and t[j - 1] in (s[i - 1], '?')\nreturn dp[m][n]", "__import__('fnmatch').fnmatchcase(s, t.replace('[', '[[]'))", "Pattern matching", "bool", "ab", diff="Advanced"),

    two("Regular Expression Matching", "regex_match", "Return True if pattern `t` matches all of `s`, where '.' matches any character and 'x*' matches zero or more of the preceding element.", "from functools import lru_cache\n@lru_cache(None)\ndef go(i, j):\n    if j == len(t):\n        return i == len(s)\n    first = i < len(s) and t[j] in (s[i], '.')\n    if j + 1 < len(t) and t[j + 1] == '*':\n        return go(i, j + 2) or (first and go(i + 1, j))\n    return first and go(i + 1, j + 1)\nreturn go(0, 0)", "__import__('re').fullmatch(t, s) is not None", "Pattern matching", "bool", "ab", diff="Advanced"),
    one("Longest Valid Parentheses", "longest_valid_parentheses", "`s` contains only '(' and ')'. Return the length of the longest valid (well-formed) parentheses substring.", "stack = [-1]\nbest = 0\nfor i, ch in enumerate(s):\n    if ch == '(':\n        stack.append(i)\n    else:\n        stack.pop()\n        if not stack:\n            stack.append(i)\n        else:\n            best = max(best, i - stack[-1])\nreturn best", "max([j - i for i in range(len(s)) for j in range(i + 2, len(s) + 1, 2) if (lambda u: (lambda f: f(f, u))(lambda f, w: w == '' if '()' not in w else f(f, w.replace('()', ''))))(s[i:j])] or [0])", "Parsing", alphabet="()", diff="Advanced", extra=dict(cases=lambda v: [("()",), ("(()",), ("",), ("())(()",), (")(",), ("((()))()",)], large=40)),
    one("Palindrome Partitioning Minimum Cuts", "min_cut_palindrome", "Return the minimum number of cuts so that every piece of `s` is a palindrome.", "n = len(s)\nif n == 0:\n    return 0\npal = [[False] * n for _ in range(n)]\ncuts = [0] * n\nfor j in range(n):\n    best = j\n    for i in range(j + 1):\n        if s[i] == s[j] and (j - i < 2 or pal[i + 1][j - 1]):\n            pal[i][j] = True\n            best = 0 if i == 0 else min(best, cuts[i - 1] + 1)\n    cuts[j] = best\nreturn cuts[-1]", "(lambda f: f(f, s))(lambda f, t: 0 if t == t[::-1] else min(1 + f(f, t[i:]) for i in range(1, len(t)) if t[:i] == t[:i][::-1]))", "Palindromes", alphabet="ab", diff="Advanced", extra=dict(mx=10, large=12)),
    two("Interleaving Strings Check", "is_interleave_half", "Let u = s[:len(s)//2] and w = s[len(s)//2:]. Return True if `t` is an interleaving of u and w (keeping each one's order).", "u, w = s[:len(s) // 2], s[len(s) // 2:]\nif len(u) + len(w) != len(t):\n    return False\ndp = [[False] * (len(w) + 1) for _ in range(len(u) + 1)]\ndp[0][0] = True\nfor i in range(len(u) + 1):\n    for j in range(len(w) + 1):\n        if i and u[i - 1] == t[i + j - 1] and dp[i - 1][j]:\n            dp[i][j] = True\n        if j and w[j - 1] == t[i + j - 1] and dp[i][j - 1]:\n            dp[i][j] = True\nreturn dp[len(u)][len(w)]", "(lambda u, w: len(u) + len(w) == len(t) and (lambda f: f(f, 0, 0))(lambda f, i, j: i + j == len(t) or (i < len(u) and u[i] == t[i + j] and f(f, i + 1, j)) or (j < len(w) and w[j] == t[i + j] and f(f, i, j + 1))))(s[:len(s) // 2], s[len(s) // 2:])", "Substrings", "bool", "ab", diff="Advanced"),
]

ADV_UNIQUE[0].update(gen=_wild, cases=lambda v: [("aa", "a"), ("aa", "*"), ("cb", "?a"), ("adceb", "*a*b"), ("acdcb", "a*c?b"), ("", "*")])
ADV_UNIQUE[1].update(gen=_regex, cases=lambda v: [("aa", "a"), ("aa", "a*"), ("ab", ".*"), ("aab", "c*a*b"), ("mississippi", "mis*is*p*."), ("", "a*")])
ADV_UNIQUE[4].update(gen=_interleave, cases=lambda v: [("aabcc", "aabcc"), ("ab", "ba"), ("", ""), ("abab", "aabb"), ("aabb", "abab")])


def k_anagram(k):
    return two(f"K-Anagrams With At Most {k} Change{'s' if k > 1 else ''}", f"is_{k}_anagram",
               f"Two strings are {k}-anagrams if they have equal length and you can change at most {k} character{'s' if k > 1 else ''} of `t` to make it an anagram of `s`. Return True if they are.",
               f"if len(s) != len(t):\n    return False\ncount = {{}}\nfor ch in s:\n    count[ch] = count.get(ch, 0) + 1\nfor ch in t:\n    count[ch] = count.get(ch, 0) - 1\nreturn sum(c for c in count.values() if c > 0) <= {k}",
               f"len(s) == len(t) and sum(max(0, s.count(c) - t.count(c)) for c in set(s)) <= {k}", "Anagrams", diff="Medium")


def at_most_k(k):
    return dict(title=f"Longest Substring With At Most {k} Distinct Characters", fn=f"longest_at_most_{k}_distinct", alphabet="abcde", sub="Substrings", diff="Medium",
                statement=f"Return the length of the longest substring of `s` containing at most {k} distinct characters.",
                solution=code(f"def longest_at_most_{k}_distinct(s):", f"count = {{}}\nleft = best = 0\nfor right, ch in enumerate(s):\n    count[ch] = count.get(ch, 0) + 1\n    while len(count) > {k}:\n        count[s[left]] -= 1\n        if count[s[left]] == 0:\n            del count[s[left]]\n        left += 1\n    best = max(best, right - left + 1)\nreturn best"),
                brute=f"def longest_at_most_{k}_distinct(s):\n    return max([j - i for i in range(len(s)) for j in range(i + 1, len(s) + 1) if len(set(s[i:j])) <= {k}] or [0])\n")


def replace_k(k):
    return dict(title=f"Longest Repeating Character Replacement With {k} Change{'s' if k != 1 else ''}", fn=f"character_replacement_{k}", alphabet="AAB", sub="Substrings", diff="Medium",
                statement=f"You may replace at most {k} character{'s' if k != 1 else ''} of `s` with any letter. Return the length of the longest substring of identical letters you can get.",
                solution=code(f"def character_replacement_{k}(s):", f"count = {{}}\nleft = top = best = 0\nfor right, ch in enumerate(s):\n    count[ch] = count.get(ch, 0) + 1\n    top = max(top, count[ch])\n    while right - left + 1 - top > {k}:\n        count[s[left]] -= 1\n        left += 1\n    best = max(best, right - left + 1)\nreturn best"),
                brute=f"def character_replacement_{k}(s):\n    return max([j - i for i in range(len(s)) for j in range(i + 1, len(s) + 1) if (j - i) - max(s[i:j].count(c) for c in set(s[i:j])) <= {k}] or [0])\n")


COMMON = dict(topic=T, hint="Walk the string once, tracking just the state you need (counts, an index, or a small stack).",
              approach="Process characters left to right with a counter, pointer or stack; the brute-force check enumerates directly.",
              time="O(n)", space="O(n)", params=[("s", "str")], ret="int", gen=gen1, cases=cases1, companies=SVC)

FAMILIES = [
    Fam("str-basic", diff="Basic", variants=BASIC, **COMMON, sub="Traversal"),
    Fam("str-easy", diff="Easy", variants=EASY + TWO_EASY[:9], **COMMON, sub="Traversal"),
    Fam("str-caesar", diff="Easy", variants=[caesar(k) for k in range(1, 26)], **COMMON, sub="Transformation"),
    Fam("str-ktimes", diff="Easy", variants=[exactly_k_times(k) for k in range(1, 6)], **COMMON, sub="Counting"),
    Fam("str-medium", diff="Medium", variants=MED_UNIQUE + TWO_EASY[9:], **{**COMMON, "companies": PROD + SVC[:2], "time": "O(n) to O(n²)"}, sub="Parsing"),
    Fam("str-kanagram", diff="Medium", variants=[k_anagram(k) for k in range(1, 6)], **COMMON, sub="Anagrams"),
    Fam("str-atmostk", diff="Medium", variants=[at_most_k(k) for k in range(1, 7)], **COMMON, sub="Substrings"),
    Fam("str-replacek", diff="Medium", variants=[replace_k(k) for k in range(0, 5)], **COMMON, sub="Substrings"),
    Fam("str-zigzag", diff="Medium", variants=[zigzag(k) for k in range(2, 9)], **COMMON, sub="Transformation"),
    Fam("str-kdistinct", diff="Medium", variants=[exact_k_distinct(k) for k in range(1, 5)], **{**COMMON, "approach": "exactly(k) = atMost(k) − atMost(k − 1), each computed with a sliding window."}, sub="Substrings"),
    Fam("str-hard", diff="Hard", variants=HARD_UNIQUE, **{**COMMON, "companies": PROD, "time": "O(n²) or better"}, sub="Pattern matching"),
    Fam("str-distinct-len", diff="Hard", variants=[distinct_len(L) for L in range(2, 14)], **{**COMMON, "approach": "Rolling (Rabin–Karp) hash of every window of length L, stored in a set."}, sub="Substrings"),
    Fam("str-atleastk", diff="Hard", variants=[at_least_k(k) for k in range(2, 8)], **{**COMMON, "approach": "Divide and conquer: a character occurring fewer than k times can't be in the answer, so split the string around it."}, sub="Substrings"),
    Fam("str-adv", diff="Advanced", variants=ADV_UNIQUE, **{**COMMON, "companies": PROD, "time": "O(n · m)"}, sub="Pattern matching"),
    Fam("str-subseq", diff="Advanced", variants=[count_subseq(t) for t in ["ab", "abc", "aab", "aba", "abab", "bca", "abba", "cab", "aabb", "bcab"]], **{**COMMON, "approach": "dp[j] = number of ways to form the first j pattern characters; scan s and update j from right to left."}, sub="Pattern matching"),
]
