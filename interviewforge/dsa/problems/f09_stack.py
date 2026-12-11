from _fam import Fam, arr, code, text

T = "Stack"
SVC = ["Infosys", "TCS", "Wipro", "Accenture", "Cognizant", "Zoho"]
PROD = ["Amazon", "Microsoft", "Google", "Flipkart", "Adobe"]


def S(title, fn, st, body, brute, sub, ret="int", params=None, **kw):
    params = params or [("nums", "List[int]")]
    sig = ", ".join(p for p, _ in params)
    bb = brute if brute.startswith("def ") else f"def {fn}({sig}):\n    return {brute}\n"
    return dict(title=title, fn=fn, statement=st, solution=code(f"def {fn}({sig}):", body), brute=bb, sub=sub, ret=ret, params=params, **kw)


STR = [("s", "str")]


def gen1(r, big, v):
    if v.get("alpha") is not None:
        return (text(r, big, v["alpha"], 0, v.get("mx", 12), v.get("large", 200)),)
    if v.get("ops"):
        return (_ops(r, 150 if big else r.randint(1, 10)),)
    if v.get("grid"):
        R, C = (r.randint(1, 8), r.randint(1, 8)) if big else (r.randint(1, 4), r.randint(1, 4))
        return ([[r.randint(v.get("lo", 0), v.get("hi", 1)) for _ in range(C)] for _ in range(R)],)
    if v.get("num"):
        return (r.randint(0, 10**6),)
    return (arr(r, big, v.get("lo", 0), v.get("hi", 9), v.get("mn", 0), 12, 300),)


def cases1(v):
    if v.get("alpha") is not None:
        return v.get("cs", [("",), (v["alpha"][:1],), (v["alpha"] * 2,)])
    if v.get("ops"):
        return [([["push", 3], ["push", 5], ["top"], ["pop"], ["top"]],), ([["empty"]],), ([["push", -1], ["empty"], ["pop"], ["empty"]],)]
    if v.get("grid"):
        return [([[1, 0, 1, 0, 0], [1, 0, 1, 1, 1], [1, 1, 1, 1, 1], [1, 0, 0, 1, 0]],), ([[0]],), ([[1]],), ([[1, 1], [1, 1]],)]
    if v.get("num"):
        return [(0,), (1,), (10,), (255,), (1000000,)]
    base = [([],), ([4],), ([2, 1, 5, 6, 2, 3],), ([3, 3, 3],), ([1, 2, 3, 4],), ([5, 4, 3, 2, 1],)]
    return [c for c in base if len(c[0]) >= v.get("mn", 0)]


def _ops(r, n):
    out, size = [], 0
    for _ in range(n):
        x = r.random()
        if size == 0 or x < 0.45:
            out.append(["push", r.randint(-9, 9)])
            size += 1
        elif x < 0.7:
            out.append(["pop"])
            size -= 1
        elif x < 0.9:
            out.append(["top"])
        else:
            out.append(["empty"])
    return out


def brackets(pair):
    o, c = pair
    return S(f"Balanced '{o}{c}' Brackets", f"balanced_{'round' if o == '(' else 'square' if o == '[' else 'curly' if o == '{' else 'angle'}", f"`s` contains only '{o}' and '{c}'. Return True if every opening bracket is closed in order.",
             f"stack = []\nfor ch in s:\n    if ch == '{o}':\n        stack.append(ch)\n    elif not stack:\n        return False\n    else:\n        stack.pop()\nreturn not stack", f"(lambda f: f(f, s))(lambda f, t: t == '' if '{o}{c}' not in t else f(f, t.replace('{o}{c}', '')))", "Matching brackets", "bool", STR, alpha=pair, cs=[("",), (pair,), (o + o + c + c,), (c + o,), (o + c + c + o,)])


def to_base(b):
    return S(f"Convert to Base {b} Using a Stack", f"to_base_{b}", f"Convert the non-negative integer n to base {b} using a stack of remainders. Return the digits as a string.",
             f"if n == 0:\n    return '0'\nstack = []\nwhile n:\n    stack.append(str(n % {b}))\n    n //= {b}\nout = []\nwhile stack:\n    out.append(stack.pop())\nreturn ''.join(out)",
             f"def to_base_{b}(n):\n    import numpy as _np\n    return _np.base_repr(n, {b}) if False else (lambda f: f(f, n))(lambda f, m: str(m) if m < {b} else f(f, m // {b}) + str(m % {b}))\n", "Simulation", "str", [("n", "int")], num=True)


BASIC = [brackets(p) for p in ["()", "[]", "{}", "<>"]] + [to_base(b) for b in range(2, 10)] + [
    S("Stack Operations", "stack_ops", "Process `ops`: [\"push\", x], [\"pop\"] (returns the removed value), [\"top\"] (returns the top), [\"empty\"] (returns a bool). Return the outputs of every non-push operation. pop/top are only called on a non-empty stack.",
      "stack, out = [], []\nfor op in ops:\n    if op[0] == 'push':\n        stack.append(op[1])\n    elif op[0] == 'pop':\n        out.append(stack.pop())\n    elif op[0] == 'top':\n        out.append(stack[-1])\n    else:\n        out.append(len(stack) == 0)\nreturn out",
      "def stack_ops(ops):\n    a, out = [], []\n    for op in ops:\n        if op[0] == 'push':\n            a = a + [op[1]]\n        elif op[0] == 'pop':\n            out.append(a[-1])\n            a = a[:-1]\n        elif op[0] == 'top':\n            out.append(a[len(a) - 1])\n        else:\n            out.append(not a)\n    return out\n", "Simulation", "List", [("ops", "List[List]")], ops=True),
    S("Reverse an Array Using a Stack", "reverse_array_with_stack", "Push every element onto a stack and pop them all to return the array reversed.", "stack = []\nfor x in nums:\n    stack.append(x)\nout = []\nwhile stack:\n    out.append(stack.pop())\nreturn out", "nums[::-1]", "Simulation", "List[int]"),
    S("Sort a Stack Using Another Stack", "sort_stack", "`nums` is a stack (last element = top). Sort it so the smallest value ends on top, using only one extra stack. Return the sorted stack (bottom to top).", "tmp = []\nstack = list(nums)\nwhile stack:\n    x = stack.pop()\n    while tmp and tmp[-1] < x:\n        stack.append(tmp.pop())\n    tmp.append(x)\nreturn tmp", "sorted(nums, reverse=True)", "Simulation", "List[int]"),
    S("Reverse a String Using a Stack", "reverse_with_stack", "Push every character onto a stack, then pop them all to build the reversed string.", "stack = list(s)\nout = []\nwhile stack:\n    out.append(stack.pop())\nreturn ''.join(out)", "s[::-1]", "Simulation", "str", STR, alpha="abc d"),
    S("Baseball Game", "cal_points", "Each op is an integer (record it), '+' (record the sum of the previous two), 'D' (double the previous) or 'C' (remove the previous). Return the sum of the final record.", "stack = []\nfor op in ops:\n    if op == '+':\n        stack.append(stack[-1] + stack[-2])\n    elif op == 'D':\n        stack.append(2 * stack[-1])\n    elif op == 'C':\n        stack.pop()\n    else:\n        stack.append(int(op))\nreturn sum(stack)",
      "def cal_points(ops):\n    rec = []\n    for op in ops:\n        rec = rec + [rec[-1] + rec[-2]] if op == '+' else rec + [2 * rec[-1]] if op == 'D' else rec[:-1] if op == 'C' else rec + [int(op)]\n    return sum(rec)\n", "Simulation", "int", [("ops", "List[str]")], baseball=True),
    S("Remove Stars From a String", "remove_stars", "Each '*' deletes itself and the closest non-star character to its left (one always exists). Return the final string.", "stack = []\nfor ch in s:\n    if ch == '*':\n        stack.pop()\n    else:\n        stack.append(ch)\nreturn ''.join(stack)", "(lambda f: f(f, s))(lambda f, t: t if '*' not in t else f(f, t[:t.index('*') - 1] + t[t.index('*') + 1:]))", "Simulation", "str", STR, alpha=None, stars=True),
    S("Crawler Log Folder", "min_operations_logs", "Logs are '../' (go up, not above the main folder), './' (stay) or 'x/' (enter folder x). Return how deep you end up (the number of '../' needed to get back).", "depth = 0\nfor log in logs:\n    if log == '../':\n        depth = max(0, depth - 1)\n    elif log != './':\n        depth += 1\nreturn depth", "def min_operations_logs(logs):\n    stack = []\n    for log in logs:\n        if log == '../':\n            stack = stack[:-1]\n        elif log != './':\n            stack = stack + [log]\n    return len(stack)\n", "Simulation", "int", [("logs", "List[str]")], logs=True),
    S("Make the String Great", "make_good", "Repeatedly remove two adjacent characters that are the same letter in different cases (like 'aA'). Return the final string.", "stack = []\nfor ch in s:\n    if stack and stack[-1] != ch and stack[-1].lower() == ch.lower():\n        stack.pop()\n    else:\n        stack.append(ch)\nreturn ''.join(stack)", "(lambda f: f(f, s))(lambda f, t: next((f(f, t[:i] + t[i + 2:]) for i in range(len(t) - 1) if t[i] != t[i + 1] and t[i].lower() == t[i + 1].lower()), t))", "Simulation", "str", STR, alpha="aAbB"),
    S("Maximum Stack Depth During Operations", "max_stack_depth", "`ops` are 'push' or 'pop' strings (pops never underflow). Return the maximum stack size reached.", "depth = best = 0\nfor op in ops:\n    depth += 1 if op == 'push' else -1\n    best = max(best, depth)\nreturn best", "max([sum(1 if o == 'push' else -1 for o in ops[:i]) for i in range(len(ops) + 1)])", "Simulation", "int", [("ops", "List[str]")], pushpop=True),
]


def nxt(title, fn, st, cmp, from_right, brute):
    loop = f"for i in range(len(nums) - 1, -1, -1):" if from_right else "for i in range(len(nums)):"
    body = f"out = [-1] * len(nums)\nstack = []\n{loop}\n    while stack and not ({cmp}):\n        stack.pop()\n    if stack:\n        out[i] = stack[-1]\n    stack.append(nums[i])\nreturn out"
    return S(title, fn, st, body, brute, "Next greater", "List[int]")


EASY = [
    nxt("Next Greater Element to the Right", "next_greater_right", "For each element return the first strictly greater element to its right, or -1.", "stack[-1] > nums[i]", True, "[next((y for y in nums[i + 1:] if y > x), -1) for i, x in enumerate(nums)]"),
    nxt("Next Smaller Element to the Right", "next_smaller_right", "For each element return the first strictly smaller element to its right, or -1.", "stack[-1] < nums[i]", True, "[next((y for y in nums[i + 1:] if y < x), -1) for i, x in enumerate(nums)]"),
    nxt("Previous Greater Element", "previous_greater", "For each element return the nearest strictly greater element to its left, or -1.", "stack[-1] > nums[i]", False, "[next((y for y in reversed(nums[:i]) if y > x), -1) for i, x in enumerate(nums)]"),
    nxt("Previous Smaller Element", "previous_smaller", "For each element return the nearest strictly smaller element to its left, or -1.", "stack[-1] < nums[i]", False, "[next((y for y in reversed(nums[:i]) if y < x), -1) for i, x in enumerate(nums)]"),
    nxt("Next Greater or Equal Element", "next_greater_or_equal", "For each element return the first element to its right that is ≥ it, or -1.", "stack[-1] >= nums[i]", True, "[next((y for y in nums[i + 1:] if y >= x), -1) for i, x in enumerate(nums)]"),
    S("Final Prices With a Special Discount", "final_prices", "Each item gets a discount equal to the price of the first later item with a price ≤ its own (or no discount). Return the final prices.", "out = list(nums)\nstack = []\nfor i, p in enumerate(nums):\n    while stack and nums[stack[-1]] >= p:\n        out[stack.pop()] -= p\n    stack.append(i)\nreturn out", "[x - next((y for y in nums[i + 1:] if y <= x), 0) for i, x in enumerate(nums)]", "Monotonic stack", "List[int]"),
    S("Evaluate Postfix (Single Digits)", "eval_postfix_digits", "`s` is a postfix expression of single digits and the operators + - *. Evaluate it.", "stack = []\nfor ch in s:\n    if ch.isdigit():\n        stack.append(int(ch))\n    else:\n        b, a = stack.pop(), stack.pop()\n        stack.append(a + b if ch == '+' else a - b if ch == '-' else a * b)\nreturn stack[0]", "def eval_postfix_digits(s):\n    import re\n    return _eval_postfix(s)\n", "Expression evaluation", "int", STR, postfix=True),
    S("Evaluate Prefix (Single Digits)", "eval_prefix_digits", "`s` is a prefix (Polish) expression of single digits and + - *. Evaluate it by scanning from the right with a stack.", "stack = []\nfor ch in reversed(s):\n    if ch.isdigit():\n        stack.append(int(ch))\n    else:\n        a, b = stack.pop(), stack.pop()\n        stack.append(a + b if ch == '+' else a - b if ch == '-' else a * b)\nreturn stack[0]", "def eval_prefix_digits(s):\n    return _eval_prefix(s)\n", "Expression evaluation", "int", STR, prefix=True),
    S("Min Stack Operations", "min_stack_ops", "Process ops [\"push\", x], [\"pop\"], [\"min\"]. Return the result of every 'min' (the current minimum), each in O(1). pop/min only on a non-empty stack.", "stack, mins, out = [], [], []\nfor op in ops:\n    if op[0] == 'push':\n        stack.append(op[1])\n        mins.append(op[1] if not mins else min(mins[-1], op[1]))\n    elif op[0] == 'pop':\n        stack.pop()\n        mins.pop()\n    else:\n        out.append(mins[-1])\nreturn out",
      "def min_stack_ops(ops):\n    a, out = [], []\n    for op in ops:\n        if op[0] == 'push':\n            a.append(op[1])\n        elif op[0] == 'pop':\n            a.pop()\n        else:\n            out.append(min(a))\n    return out\n", "Simulation", "List[int]", [("ops", "List[List]")], minops=True),
    S("Max Stack Operations", "max_stack_ops", "Process ops [\"push\", x], [\"pop\"], [\"max\"]. Return the result of every 'max', each in O(1). pop/max only on a non-empty stack.", "stack, maxs, out = [], [], []\nfor op in ops:\n    if op[0] == 'push':\n        stack.append(op[1])\n        maxs.append(op[1] if not maxs else max(maxs[-1], op[1]))\n    elif op[0] == 'pop':\n        stack.pop()\n        maxs.pop()\n    else:\n        out.append(maxs[-1])\nreturn out",
      "def max_stack_ops(ops):\n    a, out = [], []\n    for op in ops:\n        if op[0] == 'push':\n            a.append(op[1])\n        elif op[0] == 'pop':\n            a.pop()\n        else:\n            out.append(max(a))\n    return out\n", "Simulation", "List[int]", [("ops", "List[List]")], maxops=True),
    S("Text After Backspaces", "apply_backspaces", "'#' deletes the previous character (if any). Return the text after typing `s`.", "stack = []\nfor ch in s:\n    if ch == '#':\n        if stack:\n            stack.pop()\n    else:\n        stack.append(ch)\nreturn ''.join(stack)", "(lambda f: f(f, s))(lambda f, t: t if '#' not in t else f(f, t[:max(0, t.index('#') - 1)] + t[t.index('#') + 1:]))", "Simulation", "str", STR, alpha="ab#"),
    S("Remove Outermost Parentheses", "remove_outer_parentheses", "`s` is a valid parentheses string. Remove the outermost pair of every primitive part and return the result.", "out, depth = [], 0\nfor ch in s:\n    if ch == '(':\n        if depth:\n            out.append(ch)\n        depth += 1\n    else:\n        depth -= 1\n        if depth:\n            out.append(ch)\nreturn ''.join(out)", "def remove_outer_parentheses(s):\n    out, start, d = '', 0, 0\n    for i, c in enumerate(s):\n        d += 1 if c == '(' else -1\n        if d == 0:\n            out += s[start + 1:i]\n            start = i + 1\n    return out\n", "Matching brackets", "str", STR, valid=True),
    S("Minimum Length After Removing 'AB' and 'CD'", "min_length_after_removals", "Repeatedly delete any occurrence of 'AB' or 'CD'. Return the minimum possible final length.", "stack = []\nfor ch in s:\n    if stack and stack[-1] + ch in ('AB', 'CD'):\n        stack.pop()\n    else:\n        stack.append(ch)\nreturn len(stack)", "(lambda f: f(f, s))(lambda f, t: len(t) if 'AB' not in t and 'CD' not in t else f(f, t.replace('AB', '', 1) if 'AB' in t else t.replace('CD', '', 1)))", "Simulation", "int", STR, alpha="ABCD"),
]


def reverse_groups(k):
    return S(f"Reverse Every Group of {k} With a Stack", f"reverse_groups_{k}", f"Reverse each consecutive block of {k} elements (the last block may be shorter) by pushing it onto a stack and popping it back.", f"out = []\nfor i in range(0, len(nums), {k}):\n    stack = nums[i:i + {k}]\n    while stack:\n        out.append(stack.pop())\nreturn out", f"[x for i in range(0, len(nums), {k}) for x in nums[i:i + {k}][::-1]]", "Simulation", "List[int]")


def remove_groups(k, diff):
    return S(f"Remove Adjacent Runs of {k} Equal Characters", f"remove_runs_of_{k}", f"Repeatedly remove {k} adjacent equal characters until no such run remains. Return the final string.", f"stack = []  # [char, count]\nfor ch in s:\n    if stack and stack[-1][0] == ch:\n        stack[-1][1] += 1\n        if stack[-1][1] == {k}:\n            stack.pop()\n    else:\n        stack.append([ch, 1])\nreturn ''.join(c * n for c, n in stack)",
             f"(lambda f: f(f, s))(lambda f, t: next((f(f, t[:i] + t[i + {k}:]) for i in range(len(t) - {k} + 1) if len(set(t[i:i + {k}])) == 1), t))", "Simulation", "str", STR, alpha="ab", diff=diff, mx=14)


def depth_limit(d):
    return S(f"Balanced Parentheses With Depth At Most {d}", f"balanced_depth_{d}", f"Return True if `s` (only '(' and ')') is balanced and never nests deeper than {d}.", f"depth = 0\nfor ch in s:\n    depth += 1 if ch == '(' else -1\n    if depth < 0 or depth > {d}:\n        return False\nreturn depth == 0",
             f"all(s[:i].count('(') >= s[:i].count(')') for i in range(len(s) + 1)) and s.count('(') == s.count(')') and max([s[:i].count('(') - s[:i].count(')') for i in range(len(s) + 1)]) <= {d}", "Matching brackets", "bool", STR, alpha="()")


EASY += [reverse_groups(k) for k in range(2, 11)] + [remove_groups(2, "Easy")] + [depth_limit(d) for d in range(1, 9)] + [
    S("Count Matched Parentheses Pairs", "count_matched_pairs", "`s` contains '(' and ')'. Return how many pairs get matched when each ')' closes the nearest unmatched '(' before it.", "open_ = pairs = 0\nfor ch in s:\n    if ch == '(':\n        open_ += 1\n    elif open_:\n        open_ -= 1\n        pairs += 1\nreturn pairs", "(lambda f: f(f, s, 0))(lambda f, t, n: n if '()' not in t else f(f, t.replace('()', '', 1), n + 1))", "Matching brackets", "int", STR, alpha="()"),
    S("Distance to the Next Greater Element", "distance_to_next_greater", "For each element return how many positions to the right the next strictly greater element is, or 0 if there is none.", "out = [0] * len(nums)\nstack = []\nfor i, x in enumerate(nums):\n    while stack and nums[stack[-1]] < x:\n        j = stack.pop()\n        out[j] = i - j\n    stack.append(i)\nreturn out", "[next((j - i for j in range(i + 1, len(nums)) if nums[j] > x), 0) for i, x in enumerate(nums)]", "Next greater", "List[int]"),
]


def remove_k_digits(k, largest=False):
    word = "Largest" if largest else "Smallest"
    cmp = "<" if largest else ">"
    return S(f"Remove {k} Digit{'s' if k > 1 else ''} for the {word} Number", f"remove_{k}_digits_{word.lower()}", f"Remove exactly {k} digit{'s' if k > 1 else ''} from the digit string `s` (len > {k}) to make the {word.lower()} possible number. Return it without leading zeros ('0' if empty).",
             f"stack = []\nk = {k}\nfor ch in s:\n    while k and stack and stack[-1] {cmp} ch:\n        stack.pop()\n        k -= 1\n    stack.append(ch)\nstack = stack[:len(stack) - k]\nreturn ''.join(stack).lstrip('0') or '0'",
             f"{'max' if largest else 'min'}((''.join(c) for c in __import__('itertools').combinations(s, len(s) - {k})), key=int).lstrip('0') or '0'", "Monotonic stack", "str", STR, digits_min=k + 1, diff="Hard" if largest else "Medium")


def win_min_max(k):
    return S(f"Maximum of Minimums of Windows of Size {k}", f"max_of_window_mins_{k}", f"Return the maximum over all windows of {k} consecutive elements of the window's minimum (None if len(nums) < {k}). Use previous/next smaller elements to find each element's span.",
             f"n = len(nums)\nif n < {k}:\n    return None\nleft, right, stack = [-1] * n, [n] * n, []\nfor i in range(n):\n    while stack and nums[stack[-1]] >= nums[i]:\n        right[stack.pop()] = i\n    left[i] = stack[-1] if stack else -1\n    stack.append(i)\nreturn max(nums[i] for i in range(n) if right[i] - left[i] - 1 >= {k})",
             f"max([min(nums[i:i + {k}]) for i in range(len(nums) - {k} + 1)] or [None]) if len(nums) >= {k} else None", "Monotonic stack", "Optional[int]")


MED = [remove_k_digits(k) for k in range(1, 11)] + [remove_groups(k, "Medium") for k in range(3, 8)] + [win_min_max(k) for k in range(1, 9)] + [
    S("Asteroid Collision", "asteroid_collision", "Positive values move right, negative move left, same speed; |x| is the size. When two meet, the smaller explodes (both if equal). Return the asteroids left.", "stack = []\nfor a in nums:\n    alive = True\n    while alive and a < 0 and stack and stack[-1] > 0:\n        if stack[-1] < -a:\n            stack.pop()\n        elif stack[-1] == -a:\n            stack.pop()\n            alive = False\n        else:\n            alive = False\n    if alive:\n        stack.append(a)\nreturn stack",
      "def asteroid_collision(nums):\n    a = list(nums)\n    changed = True\n    while changed:\n        changed = False\n        for i in range(len(a) - 1):\n            if a[i] > 0 > a[i + 1]:\n                if a[i] > -a[i + 1]:\n                    a = a[:i + 1] + a[i + 2:]\n                elif a[i] < -a[i + 1]:\n                    a = a[:i] + a[i + 1:]\n                else:\n                    a = a[:i] + a[i + 2:]\n                changed = True\n                break\n    return a\n", "Simulation", "List[int]", nonzero=True),
    S("Decode String", "decode_string", "Decode strings like '3[a2[c]]' → 'accaccacc' (k[encoded] repeats encoded k times; k is 1–9).", "stack = [['', 1]]\nfor ch in s:\n    if ch.isdigit():\n        num = int(ch)\n    elif ch == '[':\n        stack.append(['', num])\n    elif ch == ']':\n        part, k = stack.pop()\n        stack[-1][0] += part * k\n    else:\n        stack[-1][0] += ch\nreturn stack[0][0]", "def decode_string(s):\n    import re\n    while '[' in s:\n        s = re.sub(r'(\\d)\\[([a-z]*)\\]', lambda m: m.group(2) * int(m.group(1)), s)\n    return s\n", "Expression evaluation", "str", STR, encoded=True),
    S("Simplify a Unix Path", "simplify_path", "Simplify an absolute Unix path: handle '.', '..' and repeated slashes. Return the canonical path.", "stack = []\nfor part in s.split('/'):\n    if part == '..':\n        if stack:\n            stack.pop()\n    elif part and part != '.':\n        stack.append(part)\nreturn '/' + '/'.join(stack)", "__import__('posixpath').normpath('/' + s).replace('//', '/') if not __import__('posixpath').normpath('/' + s).startswith('//') else '/' + __import__('posixpath').normpath('/' + s).lstrip('/')", "Simulation", "str", STR, path=True),
    S("Score of Parentheses", "score_of_parentheses", "`s` is balanced. '()' scores 1, AB scores A + B, (A) scores 2·A. Return the score.", "stack = [0]\nfor ch in s:\n    if ch == '(':\n        stack.append(0)\n    else:\n        v = stack.pop()\n        stack[-1] += max(2 * v, 1)\nreturn stack[0]", "def score_of_parentheses(s):\n    if not s:\n        return 0\n    d = 0\n    for i, c in enumerate(s):\n        d += 1 if c == '(' else -1\n        if d == 0:\n            inner = s[1:i]\n            head = 1 if inner == '' else 2 * score_of_parentheses(inner)\n            return head + score_of_parentheses(s[i + 1:])\n", "Matching brackets", "int", STR, valid=True),
    S("Validate Stack Sequences", "validate_stack_sequences", "`pushed` and `popped` are permutations of distinct values. Return True if `popped` could result from pushing `pushed` in order with pops in between.", "stack, j = [], 0\nfor x in pushed:\n    stack.append(x)\n    while stack and stack[-1] == popped[j]:\n        stack.pop()\n        j += 1\nreturn not stack",
      "def validate_stack_sequences(pushed, popped):\n    from functools import lru_cache\n    @lru_cache(None)\n    def go(i, j, st):\n        if j == len(popped):\n            return True\n        if st and st[-1] == popped[j] and go(i, j + 1, st[:-1]):\n            return True\n        return i < len(pushed) and go(i + 1, j, st + (pushed[i],))\n    return go(0, 0, ())\n", "Simulation", "bool", [("pushed", "List[int]"), ("popped", "List[int]")], seqs=True),
    S("Smallest Subsequence of Distinct Characters", "smallest_subsequence", "Return the lexicographically smallest subsequence of `s` that contains every distinct character exactly once.", "last = {c: i for i, c in enumerate(s)}\nstack, seen = [], set()\nfor i, c in enumerate(s):\n    if c in seen:\n        continue\n    while stack and stack[-1] > c and last[stack[-1]] > i:\n        seen.remove(stack.pop())\n    stack.append(c)\n    seen.add(c)\nreturn ''.join(stack)", "min((''.join(c) for k in range(len(set(s)), len(set(s)) + 1) for c in __import__('itertools').combinations(s, k) if len(set(c)) == len(set(s))), default='')", "Monotonic stack", "str", STR, alpha="cbad", mx=9, large=10),
    S("Stock Span", "stock_spans", "The span of day i is the number of consecutive days ending at i (including i) with price ≤ price[i]. Return all spans.", "out, stack = [], []\nfor i, p in enumerate(nums):\n    while stack and nums[stack[-1]] <= p:\n        stack.pop()\n    out.append(i - stack[-1] if stack else i + 1)\n    stack.append(i)\nreturn out", "[next((i - j for j in range(i - 1, -1, -1) if nums[j] > x), i + 1) for i, x in enumerate(nums)]", "Monotonic stack", "List[int]"),
    S("Sum of Subarray Minimums", "sum_subarray_mins", "Return the sum of min(sub) over all contiguous subarrays, modulo 1,000,000,007.", "MOD = 10**9 + 7\nn = len(nums)\nleft, right, stack = [0] * n, [0] * n, []\nfor i in range(n):\n    while stack and nums[stack[-1]] > nums[i]:\n        stack.pop()\n    left[i] = i - (stack[-1] if stack else -1)\n    stack.append(i)\nstack = []\nfor i in range(n - 1, -1, -1):\n    while stack and nums[stack[-1]] >= nums[i]:\n        stack.pop()\n    right[i] = (stack[-1] if stack else n) - i\n    stack.append(i)\nreturn sum(nums[i] * left[i] * right[i] for i in range(n)) % MOD", "sum(min(nums[i:j + 1]) for i in range(len(nums)) for j in range(i, len(nums))) % (10**9 + 7)", "Monotonic stack"),
    S("Sum of Subarray Maximums", "sum_subarray_maxs", "Return the sum of max(sub) over all contiguous subarrays.", "n = len(nums)\nleft, right, stack = [0] * n, [0] * n, []\nfor i in range(n):\n    while stack and nums[stack[-1]] < nums[i]:\n        stack.pop()\n    left[i] = i - (stack[-1] if stack else -1)\n    stack.append(i)\nstack = []\nfor i in range(n - 1, -1, -1):\n    while stack and nums[stack[-1]] <= nums[i]:\n        stack.pop()\n    right[i] = (stack[-1] if stack else n) - i\n    stack.append(i)\nreturn sum(nums[i] * left[i] * right[i] for i in range(n))", "sum(max(nums[i:j + 1]) for i in range(len(nums)) for j in range(i, len(nums)))", "Monotonic stack"),
    S("132 Pattern", "find132pattern", "Return True if there are indices i < j < k with nums[i] < nums[k] < nums[j].", "third = float('-inf')\nstack = []\nfor x in reversed(nums):\n    if x < third:\n        return True\n    while stack and stack[-1] < x:\n        third = stack.pop()\n    stack.append(x)\nreturn False", "any(a < c < b for a, b, c in __import__('itertools').combinations(nums, 3))", "Monotonic stack", "bool"),
    S("Next Greater Element in a Circular Array", "next_greater_circular", "The array is circular. For each element return the first strictly greater element found by moving right (wrapping), or -1.", "n = len(nums)\nout, stack = [-1] * n, []\nfor i in range(2 * n):\n    x = nums[i % n]\n    while stack and nums[stack[-1]] < x:\n        out[stack.pop()] = x\n    if i < n:\n        stack.append(i)\nreturn out", "[next((nums[(i + d) % len(nums)] for d in range(1, len(nums)) if nums[(i + d) % len(nums)] > x), -1) for i, x in enumerate(nums)]", "Next greater", "List[int]"),
    S("Basic Calculator II", "calculate_ii", "Evaluate an expression with non-negative integers, + - * / (integer division truncating toward zero) and spaces; no parentheses.", "stack, num, op = [], 0, '+'\nfor i, ch in enumerate(s + '+'):\n    if ch.isdigit():\n        num = num * 10 + int(ch)\n    elif ch in '+-*/':\n        if op == '+':\n            stack.append(num)\n        elif op == '-':\n            stack.append(-num)\n        elif op == '*':\n            stack.append(stack.pop() * num)\n        else:\n            stack.append(int(stack.pop() / num))\n        op, num = ch, 0\nreturn sum(stack)", "def calculate_ii(s):\n    return _calc2(s)\n", "Expression evaluation", "int", STR, infix=True),
    S("Smallest Number From a DI String", "smallest_number_di", "Given a pattern of 'I' (increase) and 'D' (decrease) of length n, return the smallest number using digits 1..n+1 once each that follows it, as a string.", "out, stack = [], []\nfor i in range(len(s) + 1):\n    stack.append(str(i + 1))\n    if i == len(s) or s[i] == 'I':\n        while stack:\n            out.append(stack.pop())\nreturn ''.join(out)", "min(''.join(map(str, p)) for p in __import__('itertools').permutations(range(1, len(s) + 2)) if all((p[i] < p[i + 1]) == (c == 'I') for i, c in enumerate(s)))", "Monotonic stack", "str", STR, alpha="ID", mx=6, large=7),
    S("Reverse Substrings Between Parentheses", "reverse_parentheses", "`s` has lowercase letters and balanced parentheses. Reverse the strings inside each pair, innermost first, and return the result without brackets.", "stack = [[]]\nfor ch in s:\n    if ch == '(':\n        stack.append([])\n    elif ch == ')':\n        inner = stack.pop()\n        stack[-1].extend(reversed(inner))\n    else:\n        stack[-1].append(ch)\nreturn ''.join(stack[0])", "def reverse_parentheses(s):\n    while '(' in s:\n        j = s.index(')')\n        i = s.rindex('(', 0, j)\n        s = s[:i] + s[i + 1:j][::-1] + s[j + 1:]\n    return s\n", "Matching brackets", "str", STR, letters_parens=True),
    S("Minimum Insertions to Balance a String With '))'", "min_insertions_double", "'(' must be closed by '))' (two consecutive). Return the minimum insertions of '(' or ')' to balance `s`.", "need = res = 0\nfor ch in s:\n    if ch == '(':\n        need += 2\n        if need % 2:\n            res += 1\n            need -= 1\n    else:\n        need -= 1\n        if need < 0:\n            res += 1\n            need += 2\nreturn res + need", "def min_insertions_double(s):\n    from functools import lru_cache\n    @lru_cache(None)\n    def go(i, need):\n        # need = number of ')' still required\n        if i == len(s):\n            return need\n        if s[i] == '(':\n            return (go(i + 1, need + 2) if need % 2 == 0 else 1 + go(i + 1, need + 1))\n        if need > 0:\n            return go(i + 1, need - 1)\n        return 1 + go(i + 1, 1)\n    return go(0, 0)\n", "Matching brackets", "int", STR, alpha="()"),
]


def cap_hist(c):
    return S(f"Largest Rectangle With Heights Capped at {c}", f"largest_rectangle_cap_{c}", f"First cap every bar height at {c} (h = min(h, {c})), then return the area of the largest rectangle in the histogram.",
             f"h = [min(x, {c}) for x in nums] + [0]\nstack, best = [], 0\nfor i, x in enumerate(h):\n    while stack and h[stack[-1]] >= x:\n        height = h[stack.pop()]\n        left = stack[-1] + 1 if stack else 0\n        best = max(best, height * (i - left))\n    stack.append(i)\nreturn best",
             f"max([min(min(x, {c}) for x in nums[i:j + 1]) * (j - i + 1) for i in range(len(nums)) for j in range(i, len(nums))] or [0])", "Monotonic stack")


def min_sum_len(L):
    return S(f"Sum of Minimums of Subarrays of Length At Most {L}", f"sum_mins_len_at_most_{L}", f"Return the sum of min(sub) over all contiguous subarrays of length 1 to {L}.",
             f"from collections import deque\ntotal = 0\nfor start in range(len(nums)):\n    m = nums[start]\n    for end in range(start, min(len(nums), start + {L})):\n        m = min(m, nums[end])\n        total += m\nreturn total",
             f"sum(min(nums[i:j + 1]) for i in range(len(nums)) for j in range(i, min(len(nums), i + {L})))", "Monotonic stack")


HARD = [remove_k_digits(k, True) for k in range(1, 7)] + [cap_hist(c) for c in range(2, 8)] + [min_sum_len(L) for L in range(2, 8)] + [
    S("Trapping Rain Water With a Stack", "trap_with_stack", "Compute trapped rain water using a stack of bar indices (fill water layer by layer between bounding bars).", "stack, water = [], 0\nfor i, h in enumerate(nums):\n    while stack and nums[stack[-1]] < h:\n        bottom = stack.pop()\n        if not stack:\n            break\n        width = i - stack[-1] - 1\n        water += width * (min(h, nums[stack[-1]]) - nums[bottom])\n    stack.append(i)\nreturn water", "sum(max(0, min(max(nums[:i + 1]), max(nums[i:])) - nums[i]) for i in range(len(nums)))", "Monotonic stack"),
    S("Maximal Rectangle of 1s", "maximal_rectangle", "Return the area of the largest rectangle containing only 1s in the binary matrix.", "best = 0\nheights = [0] * len(matrix[0])\nfor row in matrix:\n    heights = [h + 1 if x else 0 for h, x in zip(heights, row)]\n    h = heights + [0]\n    stack = []\n    for i, x in enumerate(h):\n        while stack and h[stack[-1]] >= x:\n            height = h[stack.pop()]\n            left = stack[-1] + 1 if stack else 0\n            best = max(best, height * (i - left))\n        stack.append(i)\nreturn best",
      "def maximal_rectangle(matrix):\n    R, C = len(matrix), len(matrix[0])\n    return max([(b - a + 1) * (d - c + 1) for a in range(R) for b in range(a, R) for c in range(C) for d in range(c, C) if all(matrix[i][j] for i in range(a, b + 1) for j in range(c, d + 1))] or [0])\n", "Monotonic stack", "int", [("matrix", "List[List[int]]")], grid=True),
    S("Visible People in a Queue", "can_see_persons", "Heights are distinct. Person i can see person j > i if everyone between them is shorter than both. Return how many people each person can see to their right.", "out = [0] * len(nums)\nstack = []\nfor i in range(len(nums) - 1, -1, -1):\n    while stack and stack[-1] < nums[i]:\n        stack.pop()\n        out[i] += 1\n    if stack:\n        out[i] += 1\n    stack.append(nums[i])\nreturn out", "[sum(1 for j in range(i + 1, len(nums)) if all(nums[k] < min(nums[i], nums[j]) for k in range(i + 1, j))) for i in range(len(nums))]", "Monotonic stack", "List[int]", distinct=True),
    S("Maximum Min-Product of a Subarray", "max_min_product", "The min-product of a subarray is min(sub) × sum(sub). Return the maximum min-product over all non-empty subarrays (values ≥ 1; no modulo).", "n = len(nums)\nprefix = [0]\nfor x in nums:\n    prefix.append(prefix[-1] + x)\nleft, right, stack = [-1] * n, [n] * n, []\nfor i in range(n):\n    while stack and nums[stack[-1]] >= nums[i]:\n        right[stack.pop()] = i\n    left[i] = stack[-1] if stack else -1\n    stack.append(i)\nreturn max(nums[i] * (prefix[right[i]] - prefix[left[i] + 1]) for i in range(n))", "max(min(nums[i:j + 1]) * sum(nums[i:j + 1]) for i in range(len(nums)) for j in range(i, len(nums)))", "Monotonic stack", lo=1, hi=9, mn=1),
    S("Steps to Make Array Non-decreasing", "total_steps", "In one step, remove every nums[i] with nums[i − 1] > nums[i] (simultaneously). Return the number of steps until the array is non-decreasing.", "stack = []  # (value, steps to be removed)\nbest = 0\nfor x in nums:\n    steps = 0\n    while stack and stack[-1][0] <= x:\n        steps = max(steps, stack.pop()[1])\n    steps = steps + 1 if stack else 0\n    best = max(best, steps)\n    stack.append((x, steps))\nreturn best", "def total_steps(nums):\n    a, steps = list(nums), 0\n    while any(a[i - 1] > a[i] for i in range(1, len(a))):\n        a = [a[0]] + [a[i] for i in range(1, len(a)) if a[i - 1] <= a[i]]\n        steps += 1\n    return steps\n", "Simulation"),
    S("Second Greater Element", "second_greater", "For each element return the second element to its right that is strictly greater than it, or -1.", "n = len(nums)\nout = [-1] * n\nfirst, second = [], []\nfor i, x in enumerate(nums):\n    while second and nums[second[-1]] < x:\n        out[second.pop()] = x\n    moved = []\n    while first and nums[first[-1]] < x:\n        moved.append(first.pop())\n    second.extend(reversed(moved))\n    first.append(i)\nreturn out", "[([y for y in nums[i + 1:] if y > x] + [-1, -1])[1] for i, x in enumerate(nums)]", "Next greater", "List[int]"),
    S("Maximum Frequency Stack", "freq_stack_ops", "Ops are [\"push\", x] or [\"pop\"]. 'pop' removes and returns the most frequent value in the stack; ties go to the value pushed most recently. Return the popped values.", "from collections import defaultdict\nfreq = defaultdict(int)\ngroups = defaultdict(list)\ntop = 0\nout = []\nfor op in ops:\n    if op[0] == 'push':\n        x = op[1]\n        freq[x] += 1\n        top = max(top, freq[x])\n        groups[freq[x]].append(x)\n    else:\n        x = groups[top].pop()\n        freq[x] -= 1\n        if not groups[top]:\n            top -= 1\n        out.append(x)\nreturn out",
      "def freq_stack_ops(ops):\n    st, out = [], []\n    for op in ops:\n        if op[0] == 'push':\n            st.append(op[1])\n        else:\n            best = max(st.count(v) for v in st)\n            i = max(i for i, v in enumerate(st) if st.count(v) == best)\n            out.append(st.pop(i))\n    return out\n", "Simulation", "List[int]", [("ops", "List[List]")], freqops=True),
]


def rect_value(v, label):
    pred = f"x == {v}" if isinstance(v, int) else ("x % 2 == 0" if v == "even" else "x % 2 == 1")
    return S(f"Largest Rectangle Filled With {label}", f"largest_rectangle_{str(v)}", f"Return the area of the largest rectangle of cells whose values are all {label.lower()} (values 0–3).",
             f"best = 0\nheights = [0] * len(matrix[0])\nfor row in matrix:\n    heights = [h + 1 if ({pred.replace('x', 'x')}) else 0 for h, x in zip(heights, row)]\n    h = heights + [0]\n    stack = []\n    for i, x in enumerate(h):\n        while stack and h[stack[-1]] >= x:\n            height = h[stack.pop()]\n            left = stack[-1] + 1 if stack else 0\n            best = max(best, height * (i - left))\n        stack.append(i)\nreturn best",
             f"def largest_rectangle_{str(v)}(matrix):\n    R, C = len(matrix), len(matrix[0])\n    ok = lambda x: {pred}\n    return max([(b - a + 1) * (d - c + 1) for a in range(R) for b in range(a, R) for c in range(C) for d in range(c, C) if all(ok(matrix[i][j]) for i in range(a, b + 1) for j in range(c, d + 1))] or [0])\n",
             "Monotonic stack", "int", [("matrix", "List[List[int]]")], grid=True, lo=0, hi=3)


def count_rects(v, label):
    pred = f"x == {v}" if isinstance(v, int) else ("x % 2 == 0" if v == "even" else "x % 2 == 1")
    return S(f"Count Rectangles Filled With {label}", f"count_rectangles_{str(v)}", f"Return how many sub-rectangles have all cells {label.lower()} (values 0–3). Use per-row heights and a monotonic stack.",
             f"total = 0\nheights = [0] * len(matrix[0])\nfor row in matrix:\n    heights = [h + 1 if ({pred}) else 0 for h, x in zip(heights, row)]\n    stack, acc = [], [0] * len(heights)\n    for i, h in enumerate(heights):\n        while stack and heights[stack[-1]] >= h:\n            stack.pop()\n        prev = stack[-1] if stack else -1\n        acc[i] = h * (i - prev) + (acc[prev] if prev >= 0 else 0)\n        total += acc[i]\n        stack.append(i)\nreturn total",
             f"def count_rectangles_{str(v)}(matrix):\n    R, C = len(matrix), len(matrix[0])\n    ok = lambda x: {pred}\n    return sum(1 for a in range(R) for b in range(a, R) for c in range(C) for d in range(c, C) if all(ok(matrix[i][j]) for i in range(a, b + 1) for j in range(c, d + 1)))\n",
             "Monotonic stack", "int", [("matrix", "List[List[int]]")], grid=True, lo=0, hi=3)


LABELS = [(0, "Zeros"), (1, "Ones"), (2, "Twos"), (3, "Threes"), ("even", "Even Values"), ("odd", "Odd Values")]
ADV = [rect_value(v, l) for v, l in LABELS] + [count_rects(v, l) for v, l in LABELS] + [
    S("Number of Atoms", "count_of_atoms", "Given a chemical formula like 'K4(ON(SO3)2)2', return the count of each atom as 'name' + count (count omitted when 1), atoms in sorted order.", "from collections import Counter\nstack = [Counter()]\ni, n = 0, len(s)\nwhile i < n:\n    if s[i] == '(':\n        stack.append(Counter())\n        i += 1\n    elif s[i] == ')':\n        i += 1\n        j = i\n        while i < n and s[i].isdigit():\n            i += 1\n        mult = int(s[j:i] or 1)\n        top = stack.pop()\n        for k, v in top.items():\n            stack[-1][k] += v * mult\n    else:\n        j = i + 1\n        while j < n and s[j].islower():\n            j += 1\n        name = s[i:j]\n        i = j\n        while i < n and s[i].isdigit():\n            i += 1\n        stack[-1][name] += int(s[j:i] or 1)\nc = stack[0]\nreturn ''.join(k + (str(c[k]) if c[k] > 1 else '') for k in sorted(c))",
      "def count_of_atoms(s):\n    return _atoms(s)\n", "Expression evaluation", "str", STR, formula=True),
]

HELP = '''
def _eval_postfix(s):
    st = []
    for c in s:
        if c.isdigit():
            st.append(int(c))
        else:
            b, a = st.pop(), st.pop()
            st.append(eval(f"{a}{c}{b}"))
    return st[0]

def _eval_prefix(s):
    def go(i):
        c = s[i]
        if c.isdigit():
            return int(c), i + 1
        a, j = go(i + 1)
        b, k = go(j)
        return eval(f"({a}){c}({b})"), k
    return go(0)[0]

def _calc2(s):
    import re
    toks = re.findall(r"\\d+|[-+*/]", s)
    vals, ops = [int(toks[0])], []
    for op, num in zip(toks[1::2], toks[2::2]):
        n = int(num)
        if op == '*':
            vals[-1] = vals[-1] * n
        elif op == '/':
            vals[-1] = int(vals[-1] / n)
        else:
            ops.append(op)
            vals.append(n)
    total = vals[0]
    for op, v in zip(ops, vals[1:]):
        total = total + v if op == '+' else total - v
    return total

def _atoms(s):
    import re
    from collections import Counter
    def parse(i):
        c = Counter()
        while i < len(s) and s[i] != ')':
            if s[i] == '(':
                inner, i = parse(i + 1)
                i += 1
                m = re.match(r"\\d*", s[i:]).group()
                i += len(m)
                for k, v in inner.items():
                    c[k] += v * int(m or 1)
            else:
                m = re.match(r"([A-Z][a-z]*)(\\d*)", s[i:])
                c[m.group(1)] += int(m.group(2) or 1)
                i += len(m.group(0))
        return c, i
    c, _ = parse(0)
    return ''.join(k + (str(c[k]) if c[k] > 1 else '') for k in sorted(c))
'''
for _v in BASIC + EASY + MED + HARD + ADV:
    if "_eval_" in _v["brute"] or "_calc2" in _v["brute"] or "_atoms" in _v["brute"]:
        _v["brute"] = HELP + "\n" + _v["brute"]
# to_base: simple, obviously-correct oracle
for _v in BASIC:
    if _v["fn"].startswith("to_base_"):
        b = int(_v["fn"].rsplit("_", 1)[1])
        _v["brute"] = f"def {_v['fn']}(n):\n    digits = ''\n    while True:\n        digits = str(n % {b}) + digits\n        n //= {b}\n        if n == 0:\n            return digits\n"


def _rpn(r, n, prefix=False):
    def build(d):
        if d == 0 or r.random() < 0.3:
            return str(r.randint(0, 9))
        a, b = build(d - 1), build(d - 1)
        op = r.choice("+-*")
        return op + a + b if prefix else a + b + op
    return build(n)


def _gen(r, big, v):
    if v.get("postfix") or v.get("prefix"):
        return (_rpn(r, 6 if big else r.randint(0, 3), bool(v.get("prefix"))),)
    if v.get("stars"):
        out, letters = [], 0
        for _ in range(120 if big else r.randint(0, 10)):
            if letters and r.random() < 0.4:
                out.append("*")
                letters -= 1
            else:
                out.append(r.choice("abc"))
                letters += 1
        return ("".join(out),)
    if v.get("baseball"):
        ops, size = [], 0
        for _ in range(100 if big else r.randint(1, 8)):
            choice = r.random()
            if size >= 2 and choice < 0.2:
                ops.append("+"); size += 1
            elif size >= 1 and choice < 0.35:
                ops.append("D"); size += 1
            elif size >= 1 and choice < 0.5:
                ops.append("C"); size -= 1
            else:
                ops.append(str(r.randint(-30, 30))); size += 1
        return (ops,)
    if v.get("logs"):
        return ([r.choice(["../", "./", "d1/", "d2/", "x/"]) for _ in range(100 if big else r.randint(0, 8))],)
    if v.get("pushpop"):
        ops, size = [], 0
        for _ in range(100 if big else r.randint(0, 10)):
            if size and r.random() < 0.45:
                ops.append("pop"); size -= 1
            else:
                ops.append("push"); size += 1
        return (ops,)
    if v.get("minops") or v.get("maxops"):
        ops, size = [], 0
        word = "min" if v.get("minops") else "max"
        for _ in range(100 if big else r.randint(1, 10)):
            x = r.random()
            if size == 0 or x < 0.45:
                ops.append(["push", r.randint(-9, 9)]); size += 1
            elif x < 0.7:
                ops.append(["pop"]); size -= 1
            else:
                ops.append([word])
        return (ops,)
    if v.get("freqops"):
        ops, size = [], 0
        for _ in range(60 if big else r.randint(1, 10)):
            if size == 0 or r.random() < 0.6:
                ops.append(["push", r.randint(1, 4)]); size += 1
            else:
                ops.append(["pop"]); size -= 1
        return (ops,)
    if v.get("valid") or v.get("letters_parens"):
        def bal(d):
            if d == 0 or r.random() < 0.3:
                return "" if not v.get("letters_parens") else r.choice(["", "a", "bc"])
            return "(" + bal(d - 1) + ")" + bal(d - 1)
        return (bal(6 if big else 3),)
    if v.get("encoded"):
        def enc(d):
            if d == 0 or r.random() < 0.4:
                return r.choice(["a", "bc", ""])
            return enc(d - 1) + str(r.randint(1, 4)) + "[" + enc(d - 1) + "]" + enc(d - 1)
        return (enc(3 if big else 2),)
    if v.get("path"):
        parts = [r.choice(["a", "b", "..", ".", "", "c"]) for _ in range(40 if big else r.randint(0, 6))]
        return ("/" + "/".join(parts),)
    if v.get("seqs"):
        n = r.randint(0, 7)
        pushed = r.sample(range(1, 20), n)
        if r.random() < 0.5:
            popped, st, i = [], [], 0
            while len(popped) < n:
                if i < n and (not st or r.random() < 0.5):
                    st.append(pushed[i]); i += 1
                else:
                    popped.append(st.pop())
        else:
            popped = r.sample(pushed, n)
        return (pushed, popped)
    if v.get("infix"):
        toks = [str(r.randint(1, 20))]
        for _ in range(r.randint(0, 6)):
            toks += [r.choice(["+", "-", "*", "/"]), str(r.randint(1, 20))]
        return (" ".join(toks) if r.random() < 0.5 else "".join(toks),)
    if v.get("digits_min"):
        n = r.randint(v["digits_min"], v["digits_min"] + (4 if not big else 6))
        return ("".join(r.choice("0123456789") for _ in range(n)),)
    if v.get("nonzero"):
        return ([r.choice([-1, 1]) * r.randint(1, 9) for _ in range(150 if big else r.randint(0, 9))],)
    if v.get("distinct"):
        return (r.sample(range(1, 200), 150 if big else r.randint(0, 9)),)
    if v.get("formula"):
        def form(d):
            parts = []
            for _ in range(r.randint(1, 3)):
                if d and r.random() < 0.3:
                    parts.append("(" + form(d - 1) + ")" + r.choice(["", "2", "3"]))
                else:
                    parts.append(r.choice(["H", "O", "Mg", "K", "S", "Na"]) + r.choice(["", "2", "3", "4"]))
            return "".join(parts)
        return (form(2),)
    return gen1(r, big, v)


def _cases(v):
    if v.get("postfix"):
        return [("23+",), ("231*+9-",), ("5",)]
    if v.get("prefix"):
        return [("+23",), ("-+8*23 4".replace(" ", ""),), ("7",)]
    if v.get("stars"):
        return [("leet**cod*e",), ("erase*****",), ("",)]
    if v.get("baseball"):
        return [(["5", "2", "C", "D", "+"],), (["5", "-2", "4", "C", "D", "9", "+", "+"],), (["1"],)]
    if v.get("logs"):
        return [(["d1/", "d2/", "../", "d21/", "./"],), (["../", "../"],), ([],)]
    if v.get("pushpop"):
        return [(["push", "push", "pop", "push"],), ([],), (["push", "pop", "push", "pop"],)]
    if v.get("minops"):
        return [([["push", -2], ["push", 0], ["push", -3], ["min"], ["pop"], ["min"]],), ([["push", 1], ["min"]],)]
    if v.get("maxops"):
        return [([["push", 5], ["push", 1], ["max"], ["push", 7], ["max"], ["pop"], ["max"]],), ([["push", -4], ["max"]],)]
    if v.get("freqops"):
        return [([["push", 5], ["push", 7], ["push", 5], ["push", 7], ["push", 4], ["push", 5], ["pop"], ["pop"], ["pop"], ["pop"]],), ([["push", 1], ["pop"]],)]
    if v.get("valid"):
        return [("()",), ("(())",), ("()()",), ("(()(()))",), ("",)]
    if v.get("letters_parens"):
        return [("(abcd)",), ("(u(love)i)",), ("(ed(et(oc))el)",), ("a",)]
    if v.get("encoded"):
        return [("3[a]2[bc]",), ("3[a2[c]]",), ("2[abc]3[cd]ef",), ("",)]
    if v.get("path"):
        return [("/home/",), ("/../",), ("/home//foo/",), ("/a/./b/../../c/",)]
    if v.get("seqs"):
        return [([1, 2, 3, 4, 5], [4, 5, 3, 2, 1]), ([1, 2, 3, 4, 5], [4, 3, 5, 1, 2]), ([], [])]
    if v.get("infix"):
        return [("3+2*2",), (" 3/2 ",), (" 3+5 / 2 ",), ("14-3/2",)]
    if v.get("digits_min"):
        k = v["digits_min"] - 1
        return [("1432219" if len("1432219") > k else "1432219" + "0" * k,), ("10200" + "0" * max(0, k - 4),), ("9" * (k + 1),)]
    if v.get("nonzero"):
        return [([5, 10, -5],), ([8, -8],), ([10, 2, -5],), ([-2, -1, 1, 2],), ([],)]
    if v.get("distinct"):
        return [([10, 6, 8, 5, 11, 9],), ([5, 1, 2, 3, 10],), ([],)]
    if v.get("formula"):
        return [("H2O",), ("Mg(OH)2",), ("K4(ON(SO3)2)2",)]
    return cases1(v)


COMMON = dict(topic=T, hint="A stack remembers the most recent unfinished item — exactly what brackets, expressions and 'next greater' questions need.",
              approach="Push and pop as you scan; each element enters and leaves the stack once, so the scan is linear. The brute force simulates the definition directly.", time="O(n)", space="O(n)",
              gen=_gen, cases=_cases, companies=SVC)

FAMILIES = [
    Fam("st-basic", diff="Basic", variants=BASIC, **COMMON, sub="Simulation", params=[("nums", "List[int]")], ret="int"),
    Fam("st-easy", diff="Easy", variants=EASY, **COMMON, sub="Next greater", params=[("nums", "List[int]")], ret="int"),
    Fam("st-medium", diff="Medium", variants=MED, **{**COMMON, "companies": PROD + SVC[:2]}, sub="Monotonic stack", params=[("nums", "List[int]")], ret="int"),
    Fam("st-hard", diff="Hard", variants=HARD, **{**COMMON, "companies": PROD}, sub="Monotonic stack", params=[("nums", "List[int]")], ret="int"),
    Fam("st-adv", diff="Advanced", variants=ADV, **{**COMMON, "companies": PROD, "time": "O(rows × cols)"}, sub="Monotonic stack", params=[("nums", "List[int]")], ret="int"),
]
